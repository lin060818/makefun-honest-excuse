// MFlashKV 手机版原型（原创实现，只借鉴公开设计思想：4KiB块+批量波次+LRU）
// 服务器版: GPU kernel 直驱 NVMe 队列。手机没有 NVMe/HBM，CPU/GPU/NPU 共用 LPDDR，
// 存储是 UFS。等价映射: LPDDR热层(LRU) + UFS冷层(普通文件,4KiB对齐块) +
// 多线程批量预取(submit/finish波次)。用途: 会话KV持久化/前缀缓存恢复/长上下文冷块。
use std::collections::{HashMap, VecDeque};
use std::fs::{File, OpenOptions};
use std::os::unix::fs::FileExt; // pread/pwrite: 无锁并行, 对应多 IoLink 队列 (安卓同样可用)
use std::sync::Arc;
use std::time::Instant;

pub const BLOCK: usize = 4096; // 与 MFlashKV 相同的 4KiB 块

fn checksum(b: &[u8]) -> u64 { // FNV-1a
    let mut h = 0xcbf29ce484222325u64;
    for &x in b { h ^= x as u64; h = h.wrapping_mul(0x100000001b3); }
    h
}

/// UFS 冷层：一个预分配文件，按 4KiB 块随机读写（安卓上放 App 私有目录）
pub struct ColdStore { f: File, pub blocks: u64 }
impl ColdStore {
    pub fn open(path: &str, blocks: u64) -> std::io::Result<Self> {
        let f = OpenOptions::new().read(true).write(true).create(true).open(path)?;
        f.set_len(blocks * BLOCK as u64)?;
        Ok(Self { f, blocks })
    }
    pub fn write_block(&self, id: u64, data: &[u8]) -> std::io::Result<()> {
        assert_eq!(data.len(), BLOCK);
        self.f.write_all_at(data, id * BLOCK as u64)
    }
    pub fn read_block(&self, id: u64, out: &mut [u8]) -> std::io::Result<()> {
        self.f.read_exact_at(out, id * BLOCK as u64)
    }
    pub fn sync(&self) { let _ = self.f.sync_data(); }
}

/// PureLRU 手机版：热层槽位管理（命中留原地，miss 占最久未用槽，返回被逐出 key）
pub struct Lru { cap: usize, slot_of: HashMap<u64, usize>, key_at: Vec<Option<u64>>, order: VecDeque<u64> }
impl Lru {
    pub fn new(cap: usize) -> Self { Self { cap, slot_of: HashMap::new(), key_at: vec![None; cap], order: VecDeque::new() } }
    /// 返回 (槽位, 是否命中, 被逐出的key)
    pub fn access(&mut self, key: u64) -> (usize, bool, Option<u64>) {
        if let Some(&s) = self.slot_of.get(&key) {
            self.order.retain(|&k| k != key); self.order.push_back(key);
            return (s, true, None);
        }
        let (slot, evicted) = if self.slot_of.len() < self.cap {
            (self.key_at.iter().position(|k| k.is_none()).unwrap(), None)
        } else {
            let old = self.order.pop_front().unwrap();
            let s = self.slot_of.remove(&old).unwrap();
            (s, Some(old))
        };
        self.slot_of.insert(key, slot); self.key_at[slot] = Some(key); self.order.push_back(key);
        (slot, false, evicted)
    }
}

/// 批量波次预取：submit 一批块 id，多线程并行读（模拟 IoLink 多队列），finish 收齐
pub fn batch_read(store: &Arc<ColdStore>, ids: &[u64], lanes: usize) -> Vec<Vec<u8>> {
    let chunks: Vec<Vec<u64>> = (0..lanes).map(|l| ids.iter().skip(l).step_by(lanes).cloned().collect()).collect();
    let mut handles = Vec::new();
    for ch in chunks {
        let st = store.clone();
        handles.push(std::thread::spawn(move || {
            ch.iter().map(|&id| { let mut b = vec![0u8; BLOCK]; st.read_block(id, &mut b).unwrap(); (id, b) }).collect::<Vec<_>>()
        }));
    }
    let mut map: HashMap<u64, Vec<u8>> = HashMap::new();
    for h in handles { for (id, b) in h.join().unwrap() { map.insert(id, b); } }
    ids.iter().map(|id| map.remove(id).unwrap()).collect()
}

fn main() {
    // 模拟 Qwen3-4B KV: 36层×8 KV头×128维×K+V×fp16 = 147456 B/token
    let kv_per_token = 36 * 8 * 128 * 2 * 2usize;
    for ctx in [4096usize, 16384, 32768] {
        println!("ctx={ctx} KV(fp16)={:.0}MB q8={:.0}MB q4={:.0}MB", ctx as f64*kv_per_token as f64/1e6,
            ctx as f64*kv_per_token as f64/2e6, ctx as f64*kv_per_token as f64/4e6);
    }
    let tokens = 4096usize;
    let total = tokens * kv_per_token;               // 576MB
    let nblocks = (total / BLOCK) as u64;            // 147456 块
    let path = std::env::args().nth(1).unwrap_or_else(|| "/tmp/mflashkv-phone.bin".into());
    let store = Arc::new(ColdStore::open(&path, nblocks).unwrap());
    // 写：分块生成伪 KV 数据（不占 576MB 内存，流式）
    let t = Instant::now();
    let mut buf = vec![0u8; BLOCK];
    for id in 0..nblocks {
        for (i, b) in buf.iter_mut().enumerate() { *b = ((id as usize * 31 + i) % 251) as u8; }
        store.write_block(id, &buf).unwrap();
    }
    store.sync();
    let w = t.elapsed().as_secs_f64();
    println!("write {}MB in {:.2}s = {:.0} MB/s", total/1_000_000, w, total as f64/1e6/w);
    // 读回校验（抽样）+ 批量并行读全量计时
    let ids: Vec<u64> = (0..nblocks).collect();
    let t = Instant::now();
    let mut ok = true; let mut done = 0u64;
    for wave in ids.chunks(8192) { // 每波 32MB，finish 后释放，内存有界
        let data = batch_read(&store, wave, 4);
        for (j, b) in data.iter().enumerate() {
            let id = wave[j];
            if id % 9973 == 0 { ok &= b.iter().enumerate().all(|(i,&x)| x == ((id as usize*31+i)%251) as u8); }
            let _ = checksum(b);
        }
        done += wave.len() as u64;
    }
    let r = t.elapsed().as_secs_f64();
    println!("batch_read {} blocks ({}MB) in {:.2}s = {:.0} MB/s checksum_sample_ok={}", done, total/1_000_000, r, total as f64/1e6/r, ok);
    // LRU 行为自检：容量3，访问 1,2,3,1,4 -> 逐出2
    let mut lru = Lru::new(3);
    for k in [1u64,2,3,1] { lru.access(k); }
    let (_, hit, ev) = lru.access(4);
    println!("lru_test hit={} evicted={:?} expect evicted=Some(2)", hit, ev);
    assert_eq!(ev, Some(2)); assert!(ok);
    println!("ALL OK");
}
