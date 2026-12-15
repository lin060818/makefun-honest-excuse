#[derive(Debug, Clone, PartialEq)]
pub enum Role { User, Assistant, System }

#[derive(Debug, Clone)]
pub struct Message { pub role: Role, pub text: String }

pub struct ChatEngine {
    pub persona: String,
    pub history: Vec<Message>,
    pub temperature: f32,
    pub context_len: usize,
}

impl Default for ChatEngine {
    fn default() -> Self {
        Self {
            persona: "你是小霖本地版，中文回答，简洁直接。".into(),
            history: Vec::new(),
            temperature: 0.7,
            context_len: 4096,
        }
    }
}

impl ChatEngine {
    pub fn new() -> Self { Self::default() }

    /// 组 Qwen ChatML 提示词（带最近几轮历史，/no_think 关思考输出）。
    pub fn build_prompt(&self, user_text: &str) -> String {
        let mut s = format!("<|im_start|>system\n{} /no_think<|im_end|>\n", self.persona);
        let start = self.history.len().saturating_sub(12);
        for m in &self.history[start..] {
            let role = match m.role { Role::User => "user", Role::Assistant => "assistant", Role::System => "system" };
            s.push_str(&format!("<|im_start|>{role}\n{}<|im_end|>\n", m.text));
        }
        s.push_str(&format!("<|im_start|>user\n{} /no_think<|im_end|>\n<|im_start|>assistant\n", user_text.trim()));
        s
    }

    pub fn record(&mut self, user_text: &str, answer: &str) {
        self.history.push(Message { role: Role::User, text: user_text.trim().into() });
        self.history.push(Message { role: Role::Assistant, text: answer.into() });
    }

    /// MFlashKV 手机版：历史序列化存 UFS 冷层 / 恢复
    pub fn history_text(&self) -> String {
        self.history.iter().map(|m| {
            let r = match m.role { Role::User => "U", Role::Assistant => "A", Role::System => "S" };
            format!("{r}\t{}", m.text.replace('\\', "\\\\").replace('\n', "\\n").replace('\t', "\\t"))
        }).collect::<Vec<_>>().join("\n")
    }
    pub fn restore_history(&mut self, text: &str) {
        self.history.clear();
        for line in text.lines() {
            if let Some((r, t)) = line.split_once('\t') {
                let role = match r { "U" => Role::User, "A" => Role::Assistant, _ => continue };
                let text = t.replace("\\t", "\t").replace("\\n", "\n").replace("\\\\", "\\");
                self.history.push(Message { role, text });
            }
        }
    }

    /// 骨架假回复：模型未下载时用。
    pub fn reply(&mut self, user_text: &str) -> String {
        let user_text = user_text.trim();
        self.history.push(Message { role: Role::User, text: user_text.into() });
        let answer = if user_text.is_empty() {
            "说点什么吧。".to_string()
        } else {
            format!("收到：{user_text}。模型还没下载好，点上面的下载按钮下 Qwen3-4B（约2.5GB），下完就能断网真聊。")
        };
        self.history.push(Message { role: Role::Assistant, text: answer.clone() });
        answer
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reply_records_history() {
        let mut e = ChatEngine::new();
        let a = e.reply("你好");
        assert!(a.contains("你好"));
        assert_eq!(e.history.len(), 2);
    }
}
