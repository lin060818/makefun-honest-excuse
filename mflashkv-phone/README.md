# MFlashKV 手机版（基于 MiniMax 开源 MFlashKV 二改）

> **二改声明**：本项目**基于 MiniMax 开源 [MFlashKV](https://github.com/MiniMax-AI/MFlashKV)（MIT 协议）二改**：借鉴其公开设计思想（4KiB 块 + 批量波次 + LRU 热层管理），逆向映射到手机硬件（LPDDR + UFS），代码为原创 Rust 实现，未复制上游源码。**本项目非 MiniMax 官方项目，与 MiniMax 无隶属或背书关系**，名字仅用于说明二改来源。原项目版权归 MiniMax 所有，详见上游仓库。

## 服务器版在干什么
MiniMax MFlashKV（MIT）：GPU/NPU kernel 直接驱动 NVMe 队列，按 4KiB 块读写 SSD，
把 KV Cache 从昂贵显存 HBM 挪到便宜 SSD。核心三件套：4KiB 块、批量波次
（submit 先发一波、finish 收齐）、PureLRU 热层槽位管理。开源的只是 SSD 读写
引擎，选块索引器/缓存规划器/推理框架插件不在里面。

## 为什么不能原样搬到手机
1. 手机没有 NVMe，也没有独立显存：CPU/GPU/NPU 共用 LPDDR，存储是 UFS。
   GPU/NPU 拿不到 UFS 的 doorbell，root 也绕不过去（且直写块设备会毁文件系统）。
2. 但手机恰好不需要那一半：统一内存意味着 KV 本来就在同一块 LPDDR 里，
   真正的矛盾是 LPDDR 容量 vs UFS 容量，和服务器 HBM vs SSD 是同一个问题。

## 手机等价映射（本原型已实现并实测）
| 服务器 | 手机（GT8 Pro / 霖AI本地版） |
|---|---|
| HBM 热层 + PureLRU | LPDDR 热层 + Lru（本原型） |
| NVMe SSD 冷层 4KiB 块 | UFS App 私有目录文件，4KiB 对齐块 |
| GPU 多 IoLink 队列 | 多线程 pread/pwrite 无锁并行（FileExt，安卓可用） |
| submit/finish 波次 | batch_read 分波（每波 32MB，内存有界） |

实测（云电脑，非手机）：模拟 Qwen3-4B 4096 上下文 KV 604MB，
写 200MB/s、多通道批量读 548MB/s（单锁版只有 103MB/s，多队列是关键）、
抽样校验通过、LRU 逐出正确；`cargo check --target aarch64-linux-android` 通过。

## KV 体积账（Qwen3-4B：36层×8 KV头×128维×K+V）
- 4096 上下文：fp16 604MB / q8 302MB / q4 151MB
- 32768 上下文：fp16 4.8GB / q8 2.4GB / q4 1.2GB
先开 KV 量化（llama.cpp cache_type_k/v=q8_0）是比卸载更大的收益，应先做。

## 能用在哪、不能用在哪（说实话）
- ✅ 会话 KV 持久化：切聊天/杀进程后从 UFS 恢复，免重新 prefill 长上下文。
  llama.cpp 已有 `llama_state_seq_save_file/load_file`，接进 lin-ai-local 即可，
  这是 v1，零 fork。恢复 604MB 按 UFS 顺序读估算零点几秒量级（手机实测待验），
  重新 prefill 4096 token 在手机 CPU 上是几十秒量级（估算）。
- ✅ 前缀缓存：系统提示词/常用人设的 KV 预存 UFS，每次冷启动直接载入。
- ⚠️ 长上下文冷块分页：热块留 LPDDR、冷块放 UFS、按需批量预取 top-k 块。
  需要 fork llama.cpp 改 attention 做稀疏块选择，v2 再说。
- ❌ 每 token 全量从 UFS 读 KV：604MB/token，就算 UFS 4GB/s 也只有约 6 tok/s
  上限，还没算模型权重。服务器能这么干是因为 HBM 带宽和 SSD 阵列，手机不行。

## 下一步（按顺序）
1. lin-ai-local 开 KV q8 量化 + 上下文可调（4096→16384）。
2. 接 llama_state_seq_save/load_file：每会话一个 KV 文件存 UFS，带版本号+校验。
3. 霖手机实测恢复速度，再决定要不要做 v2 稀疏分页。

## 运行（原型自检）

```bash
cargo run --release -- /tmp/mflashkv-phone.bin
# 安卓目标编译检查
cargo check --target aarch64-linux-android
```

自检会模拟 Qwen3-4B 4096 上下文 KV（约 576MB）写入冷层文件、多通道批量读回校验、LRU 逐出测试，全部通过打印 `ALL OK`。注意它会在指定路径生成一个约 576MB 的测试文件。

## 许可证

MIT，见 [LICENSE](LICENSE)。二改声明见文首；上游 MFlashKV 同为 MIT 协议。
