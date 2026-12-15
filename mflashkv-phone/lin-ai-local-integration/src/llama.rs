//! llama.cpp 真推理 FFI（仅 android feature 下链接静态库）。
use std::ffi::CString;
use std::os::raw::{c_char, c_int};

extern "C" {
    fn lin_llama_load(path: *const c_char, err: *mut c_char, err_len: c_int) -> c_int;
    fn lin_llama_generate(prompt: *const c_char, out: *mut c_char, out_len: c_int) -> c_int;
    fn lin_llama_save_state(path: *const c_char) -> c_int;
    fn lin_llama_load_state(path: *const c_char, n_tokens_out: *mut c_int) -> c_int;
}

pub fn load_model(path: &str) -> Result<(), String> {
    let cpath = CString::new(path).map_err(|_| "路径不合法".to_string())?;
    let mut err = vec![0u8; 512];
    let rc = unsafe {
        lin_llama_load(cpath.as_ptr(), err.as_mut_ptr() as *mut c_char, err.len() as c_int)
    };
    if rc == 0 {
        Ok(())
    } else {
        Err(cstr_to_string(&err))
    }
}

pub fn generate(prompt: &str) -> Result<String, String> {
    let cprompt = CString::new(prompt).map_err(|_| "输入不合法".to_string())?;
    let mut out = vec![0u8; 16384];
    let rc = unsafe {
        lin_llama_generate(cprompt.as_ptr(), out.as_mut_ptr() as *mut c_char, out.len() as c_int)
    };
    let text = cstr_to_string(&out);
    if rc == 0 {
        Ok(strip_think(&text))
    } else {
        Err(text)
    }
}

fn cstr_to_string(buf: &[u8]) -> String {
    let end = buf.iter().position(|&b| b == 0).unwrap_or(buf.len());
    String::from_utf8_lossy(&buf[..end]).into_owned()
}

/// Qwen3 可能输出 <think>...</think>，去掉，只留正式回答。
pub fn strip_think(s: &str) -> String {
    let mut out = s.to_string();
    while let Some(start) = out.find("<think>") {
        if let Some(end) = out[start..].find("</think>") {
            out.replace_range(start..start + end + "</think>".len(), "");
        } else {
            out.truncate(start);
            break;
        }
    }
    out.trim().to_string()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn strips_think() {
        assert_eq!(strip_think("<think>想</think>你好"), "你好");
        assert_eq!(strip_think("你好"), "你好");
    }
}

/// MFlashKV 手机版：会话 KV 存 UFS / 恢复，返回恢复的 token 数
pub fn save_state(path: &str) -> bool {
    match CString::new(path) {
        Ok(c) => unsafe { lin_llama_save_state(c.as_ptr()) == 0 },
        Err(_) => false,
    }
}
pub fn load_state(path: &str) -> Option<i32> {
    let c = CString::new(path).ok()?;
    let mut n: c_int = 0;
    let rc = unsafe { lin_llama_load_state(c.as_ptr(), &mut n) };
    if rc == 0 { Some(n) } else { None }
}
