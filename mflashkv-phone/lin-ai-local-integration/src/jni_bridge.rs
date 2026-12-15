use jni::objects::{JClass, JString};
use jni::sys::jstring;
use jni::JNIEnv;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Mutex;
use crate::{llama, mflashkv, ChatEngine};

static ENGINE: Mutex<Option<ChatEngine>> = Mutex::new(None);
static LOADED: AtomicBool = AtomicBool::new(false);
static SESSION_DIR: Mutex<String> = Mutex::new(String::new());
fn kv_path() -> String { format!("{}/mflashkv-session.kv", SESSION_DIR.lock().unwrap()) }
fn hist_path() -> String { format!("{}/mflashkv-history.bin", SESSION_DIR.lock().unwrap()) }

fn to_jstring(env: &mut JNIEnv, s: &str) -> jstring {
    env.new_string(s).map(|v| v.into_raw()).unwrap_or(std::ptr::null_mut())
}

#[no_mangle]
pub extern "system" fn Java_com_lin_ai_local_MainActivity_nativeLoadModel(
    mut env: JNIEnv, _class: JClass, path: JString,
) -> jstring {
    let path: String = env.get_string(&path).map(|s| s.into()).unwrap_or_default();
    let msg = match llama::load_model(&path) {
        Ok(()) => { LOADED.store(true, Ordering::SeqCst);
            match llama::load_state(&kv_path()) {
                Some(n) if n > 0 => format!("ok+kv{n}"),
                _ => "ok".to_string(),
            } }
        Err(e) => format!("加载失败：{e}"),
    };
    to_jstring(&mut env, &msg)
}

#[no_mangle]
pub extern "system" fn Java_com_lin_ai_local_MainActivity_nativeReply(
    mut env: JNIEnv, _class: JClass, input: JString,
) -> jstring {
    let text: String = env.get_string(&input).map(|s| s.into()).unwrap_or_default();
    let answer = {
        let mut guard = ENGINE.lock().unwrap();
        let engine = guard.get_or_insert_with(ChatEngine::new);
        if LOADED.load(Ordering::SeqCst) && !text.trim().is_empty() {
            let prompt = engine.build_prompt(&text);
            match llama::generate(&prompt) {
                Ok(a) if !a.is_empty() => { engine.record(&text, &a);
                    let _ = mflashkv::save_text(&hist_path(), &engine.history_text());
                    llama::save_state(&kv_path()); a }
                Ok(_) => "（模型没有输出，再问一次）".to_string(),
                Err(e) => format!("推理出错：{e}"),
            }
        } else {
            engine.reply(&text)
        }
    };
    to_jstring(&mut env, &answer)
}

#[no_mangle]
pub extern "system" fn Java_com_lin_ai_local_MainActivity_nativeSetSessionDir(
    mut env: JNIEnv, _class: JClass, dir: JString,
) -> jstring {
    let dir: String = env.get_string(&dir).map(|s| s.into()).unwrap_or_default();
    *SESSION_DIR.lock().unwrap() = dir;
    let restored = mflashkv::load_text(&hist_path());
    let mut guard = ENGINE.lock().unwrap();
    let engine = guard.get_or_insert_with(ChatEngine::new);
    match restored {
        Some(t) if !t.is_empty() => {
            engine.restore_history(&t);
            let out: Vec<String> = engine.history.iter().map(|m| {
                let who = match m.role { crate::Role::User => "我", _ => "小霖" };
                format!("{who}：{}", m.text)
            }).collect();
            to_jstring(&mut env, &out.join("\n\n"))
        }
        _ => to_jstring(&mut env, ""),
    }
}
