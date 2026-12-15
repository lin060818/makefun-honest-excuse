//! MFlashKV 手机版（基于 MiniMax 开源 MFlashKV 二改）冷层：
//! UFS 上一个文件按 4KiB 块存会话历史，带 FNV-1a 校验，杀进程后恢复。
//! 原创实现，只借鉴公开设计思想（4KiB 块 + LRU 热层），未复制上游源码，非官方。
use std::collections::{HashMap, VecDeque};
use std::fs::OpenOptions;
use std::os::unix::fs::FileExt;

pub const BLOCK: usize = 4096;
const MAGIC: &[u8; 8] = b"MFKVPHN1";

fn checksum(b: &[u8]) -> u64 {
    let mut h = 0xcbf29ce484222325u64;
    for &x in b { h ^= x as u64; h = h.wrapping_mul(0x100000001b3); }
    h
}

/// PureLRU 手机版热层槽位管理（与 mflashkv-phone 原型一致）
pub struct Lru { cap: usize, slot_of: HashMap<u64, usize>, key_at: Vec<Option<u64>>, order: VecDeque<u64> }
impl Lru {
    pub fn new(cap: usize) -> Self { Self { cap, slot_of: HashMap::new(), key_at: vec![None; cap], order: VecDeque::new() } }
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

/// 把文本按 4KiB 块写入冷层文件：块0=头(magic+长度+校验)，其后数据块。
pub fn save_text(path: &str, text: &str) -> std::io::Result<()> {
    let data = text.as_bytes();
    let nblocks = 1 + (data.len() + BLOCK - 1) / BLOCK;
    if let Some(parent) = std::path::Path::new(path).parent() { let _ = std::fs::create_dir_all(parent); }
    let f = OpenOptions::new().read(true).write(true).create(true).truncate(true).open(path)?;
    f.set_len((nblocks * BLOCK) as u64)?;
    let mut head = vec![0u8; BLOCK];
    head[..8].copy_from_slice(MAGIC);
    head[8..16].copy_from_slice(&(data.len() as u64).to_le_bytes());
    head[16..24].copy_from_slice(&checksum(data).to_le_bytes());
    f.write_all_at(&head, 0)?;
    for (i, chunk) in data.chunks(BLOCK).enumerate() {
        let mut blk = vec![0u8; BLOCK];
        blk[..chunk.len()].copy_from_slice(chunk);
        f.write_all_at(&blk, ((i + 1) * BLOCK) as u64)?;
    }
    f.sync_data()
}

pub fn load_text(path: &str) -> Option<String> {
    if let Some(parent) = std::path::Path::new(path).parent() { let _ = std::fs::create_dir_all(parent); }
    let f = OpenOptions::new().read(true).open(path).ok()?;
    let mut head = vec![0u8; BLOCK];
    f.read_exact_at(&mut head, 0).ok()?;
    if &head[..8] != MAGIC { return None; }
    let len = u64::from_le_bytes(head[8..16].try_into().ok()?) as usize;
    let want = u64::from_le_bytes(head[16..24].try_into().ok()?);
    if len > 64 * 1024 * 1024 { return None; }
    let mut data = vec![0u8; len];
    let mut off = 0;
    while off < len {
        let mut blk = vec![0u8; BLOCK];
        f.read_exact_at(&mut blk, ((off / BLOCK + 1) * BLOCK) as u64).ok()?;
        let take = (len - off).min(BLOCK);
        data[off..off + take].copy_from_slice(&blk[..take]);
        off += take;
    }
    if checksum(&data) != want { return None; }
    String::from_utf8(data).ok()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn roundtrip_and_lru() {
        let path = std::env::temp_dir().join("mflashkv-phone-test.bin");
        let p = path.to_str().unwrap();
        let text = "你好".repeat(3000); // 跨多个 4KiB 块
        save_text(p, &text).unwrap();
        assert_eq!(load_text(p).as_deref(), Some(text.as_str()));
        let mut lru = Lru::new(3);
        for k in [1u64, 2, 3, 1] { lru.access(k); }
        assert_eq!(lru.access(4).2, Some(2));
        let _ = std::fs::remove_file(p);
    }
}
