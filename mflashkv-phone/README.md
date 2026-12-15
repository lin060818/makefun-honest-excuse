# MFlashKV 手机版（基于 MiniMax 开源 MFlashKV 二改）

> **二改声明**：本项目**基于 MiniMax 开源 [MFlashKV](https://github.com/MiniMax-AI/MFlashKV)（MIT 协议）二改**：借鉴其公开设计思想（4KiB 块 + 批量波次 + LRU 热层管理），逆向映射到手机硬件（LPDDR + UFS），代码为原创 Rust 实现，未复制上游源码。**本项目非 MiniMax 官方项目，与 MiniMax 无隶属或背书关系**，名字仅用于说明二改来源。原项目版权归 MiniMax 所有，详见上游仓库。
>
> **状态（2026-12-15）**：原型已实测，并已**安装进「霖AI·本地版」v0.3.0**（安卓 arm64，Realme GT8 Pro 目标机型），APK 编译+签名验证通过，手机真机恢复速度待实测。

---

## 一句话介绍

服务器上 MFlashKV 把大模型的「记忆缓存」（KV Cache）从昂贵的显存 HBM 挪到便宜的 SSD；手机上没有显存也没有 NVMe，但有同一个矛盾——**内存（LPDDR）容量有限、闪存（UFS）容量大得多**。本项目把这套思想逆向映射到手机 CPU + UFS，让本地 AI 软件做到：

1. **KV 量化减半**：KV Cache 用 q8 存储，体积约为 fp16 的一半；
2. **前缀 KV 复用**：每轮对话只计算新增的那一小段，不重复计算整段历史；
3. **会话 KV 存盘恢复**：关掉 App、杀进程后，下次打开直接从 UFS 恢复会话记忆和聊天历史，不用重新「读一遍」长上下文。

## 背景：服务器版在干什么

MiniMax 于 2026-12-06 开源 MFlashKV（MIT）：GPU/NPU kernel 直接驱动 NVMe 队列，按 4KiB 块读写 SSD，把 KV Cache 从 HBM 挪到 SSD。核心三件套：

- **4KiB 块**：与 SSD 物理页对齐的最小读写单位；
- **批量波次**：submit 先发一波请求、finish 收齐，多队列并行掩盖延迟；
- **PureLRU 热层**：热数据留 HBM 槽位，冷数据逐出到 SSD。

注意：上游开源的只是 SSD 读写引擎 + 内核模块；MiniMax 的模型权重、选块索引器、缓存规划器、推理框架插件都不在里面。硬件要求 Hopper 及以上数据中心 GPU（H100 级）+ 可整盘独占的 NVMe，免费云显卡（T4/A10）和普通云容器都跑不了，手机更不能原样安装。

## 为什么不能原样搬到手机

1. 手机没有 NVMe，也没有独立显存：CPU/GPU/NPU 共用一块 LPDDR，存储是 UFS。GPU/NPU 拿不到 UFS 的 doorbell（硬件队列开关），root 也绕不过去；直写块设备还会毁文件系统。
2. 但手机恰好不需要那一半：统一内存意味着 KV 本来就在同一块 LPDDR 里，真正的矛盾是 **LPDDR 容量 vs UFS 容量**，和服务器 HBM vs SSD 是同一个问题。所以正确做法是**等价映射**，不是硬移植驱动。

## 手机等价映射

| 服务器（上游） | 手机（本项目，GT8 Pro / 霖AI本地版） |
|---|---|
| HBM 热层 + PureLRU 槽位 | LPDDR 热层 + `Lru` 槽位管理（Rust 原创实现） |
| NVMe SSD 冷层、4KiB 块 | UFS 上 App 私有目录文件、4KiB 对齐块 |
| GPU 多 IoLink 队列直驱 | 多线程 `pread/pwrite` 无锁并行（`FileExt`，安卓可用） |
| submit/finish 批量波次 | `batch_read` 分波（每波 32MB，内存有界） |
| KV 放 SSD、按需取块 | KV q8 量化 + 前缀复用 + 会话 KV 存 UFS 恢复 |

## 已安装进霖AI·本地版 v0.3.0 的内容

集成代码随本仓库 `lin-ai-local-integration/` 目录一同开源，对应文件：

### 1. KV q8 量化（`native/llama_bridge.cpp`）
llama.cpp 上下文参数 `type_k = type_v = GGML_TYPE_Q8_0`，flash attention 自动开启（V 量化需要）。Qwen3-4B、4096 上下文时 KV 体积约 **604MB（fp16）→ 302MB（q8）**，省下的内存给模型和系统，杀后台概率更低。

### 2. 前缀 KV 复用（`native/llama_bridge.cpp`）
桥接层记住当前 KV 中已解码的 token 序列；每轮新 prompt 与它求公共前缀，用 `llama_memory_seq_rm` 只删掉分叉之后的部分，**只解码新增后缀**。多轮聊天时历史越长，省得越多——以前每轮都要把整段对话重新喂一遍。

### 3. 会话 KV 存 UFS / 恢复（`native/llama_bridge.cpp` + `src/llama.rs`）
每轮回复后用 `llama_state_save_file` 把 KV 状态存到 App 私有目录 `mflashkv-session.kv`；下次启动加载模型后 `llama_state_load_file` 恢复，连同 token 序列一起恢复，前缀复用可直接接上。恢复失败（文件损坏/版本不符）自动回退到正常全量计算，不会卡死。

### 4. 聊天历史冷层（`src/mflashkv.rs` + `src/chat.rs` + `src/jni_bridge.rs`）
原创 Rust 冷层：历史文本按 **4KiB 块**写入 `mflashkv-history.bin`（块 0 为文件头：magic + 长度 + FNV-1a 校验和），`sync_data` 落盘；启动时校验后恢复并显示「以上是上次会话，已恢复」。含 `Lru` 热层槽位管理（与原型一致），为后续多会话/前缀缓存预留。

### 5. 界面（`MainActivity.java`）
启动即恢复上次会话；状态栏显示「MFlashKV手机版 KV q8+会话恢复」。

## 实测数据（说清口径）

原型自检（云电脑，非手机）：模拟 Qwen3-4B 4096 上下文 KV 约 576MB 写入冷层文件、多通道批量读回、抽样校验、LRU 逐出，全部通过；写约 200MB/s、多通道批量读约 548MB/s（单锁版只有约 103MB/s——**多队列并行是关键**，与上游设计一致）；`cargo check --target aarch64-linux-android` 通过。

集成版验证（2026-12-15）：Rust 单元测试 2/2 通过（冷层跨块读写+校验、LRU 逐出、历史记录）；APK v0.3.0（versionCode 3，arm64，约 5.4MB）编译完成、签名验证通过、JNI 导出符号（`nativeLoadModel`/`nativeReply`/`nativeSetSessionDir`）齐全。**手机真机上的恢复速度和 q8 质量影响待实测**，不编造数字。

KV 体积账（Qwen3-4B：36 层 × 8 KV 头 × 128 维 × K+V）：
- 4096 上下文：fp16 604MB / q8 302MB / q4 151MB
- 32768 上下文：fp16 4.8GB / q8 2.4GB / q4 1.2GB

## 能用在哪、不能用在哪（实话边界）

- ✅ **会话持久化**：切聊天/杀进程后从 UFS 恢复，免重新 prefill 长上下文。恢复几百 MB 按 UFS 顺序读估算零点几秒量级（手机实测待验），重新 prefill 4096 token 在手机 CPU 上是几十秒量级（估算）。
- ✅ **前缀缓存**：系统提示词/常用人设的 KV 可预存 UFS，冷启动直接载入（本版已具备存/恢复通道）。
- ⚠️ **长上下文冷块分页**：热块留 LPDDR、冷块放 UFS、按需批量预取 top-k 块，需要 fork llama.cpp 改 attention 做稀疏块选择，属 v2。
- ❌ **每 token 全量从 UFS 读 KV**：604MB/token，就算 UFS 4GB/s 也只有约 6 tok/s 上限，还没算模型权重。服务器能这么干靠 HBM 带宽和 SSD 阵列，手机不行。正确用法是「恢复/预取」，不是「边生成边读盘」。

## 怎么用

原型自检（会生成约 576MB 测试文件）：

```bash
cargo run --release -- /tmp/mflashkv-phone.bin
cargo check --target aarch64-linux-android
```

装进自己的安卓本地 AI：参考 `lin-ai-local-integration/` 里的五个文件——llama.cpp 桥开 q8 + 前缀复用 + state 存/恢复，Rust 侧冷层存历史，JNI 暴露会话目录，Java 壳启动恢复。模型文件不进仓库，App 内下载到私有目录。

## 路线图

1. ✅ v1（本版）：KV q8 + 前缀复用 + 会话 KV/历史存 UFS 恢复，已装进霖AI·本地版 v0.3.0。
2. 手机真机实测恢复速度与 q8 质量，再决定上下文放大（4096→16384）。
3. v2 评估：fork llama.cpp 做冷块分页/稀疏预取；Vulkan/Hexagon NPU 推理加速。

## 许可证与致谢

MIT，见 [LICENSE](LICENSE)。二改声明见文首；上游 [MiniMax-AI/MFlashKV](https://github.com/MiniMax-AI/MFlashKV) 同为 MIT 协议，设计思想致谢 MiniMax 开源。推理底层为 llama.cpp（MIT）。本项目与 MiniMax 无隶属或背书关系。
