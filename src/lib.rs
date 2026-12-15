//! 霖AI · 本地版 Rust 核心
//! 第一版骨架：聊天状态、假回复引擎（后续替换为 llama.cpp 真推理）、
//! 模型清单、会话历史。界面在 android/ 壳里，逻辑全在这里。

pub mod chat;
pub mod model;

#[cfg(feature = "android")]
pub mod jni_bridge;

pub use chat::{ChatEngine, Message, Role};
pub use model::{ModelInfo, ModelTier, CATALOG};
