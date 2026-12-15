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

    /// 第一版假回复：验证安装链路用。第二步接 llama.cpp 后换真生成。
    pub fn reply(&mut self, user_text: &str) -> String {
        let user_text = user_text.trim();
        self.history.push(Message { role: Role::User, text: user_text.into() });
        let answer = if user_text.is_empty() {
            "说点什么吧。".to_string()
        } else {
            format!("（本地骨架版）收到：{user_text}。真模型接入后这里会是本地生成的回答，断网也能用。")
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
