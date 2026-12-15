#[derive(Debug, Clone, Copy, PartialEq)]
pub enum ModelTier { Verify4B, Daily8B, Vision4B, MoE35B }

#[derive(Debug, Clone)]
pub struct ModelInfo {
    pub tier: ModelTier,
    pub name: &'static str,
    pub approx_gb: f32,
    pub note: &'static str,
}

pub const CATALOG: &[ModelInfo] = &[
    ModelInfo { tier: ModelTier::Verify4B, name: "Qwen 4B Q4 (GGUF)", approx_gb: 2.5, note: "第一版验证档" },
    ModelInfo { tier: ModelTier::Daily8B, name: "Qwen 8-9B Q4 (GGUF)", approx_gb: 5.5, note: "日常主力" },
    ModelInfo { tier: ModelTier::Vision4B, name: "Qwen VL 4B (GGUF)", approx_gb: 3.3, note: "看图档" },
    ModelInfo { tier: ModelTier::MoE35B, name: "Qwen 35B-A3B Q2_K (GGUF)", approx_gb: 15.0, note: "大模型档，后期" },
];
