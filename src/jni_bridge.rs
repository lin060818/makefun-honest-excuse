use jni::objects::{JClass, JString};
use jni::sys::jstring;
use jni::JNIEnv;
use std::sync::Mutex;
use crate::ChatEngine;

static ENGINE: Mutex<Option<ChatEngine>> = Mutex::new(None);

#[no_mangle]
pub extern "system" fn Java_com_lin_ai_local_MainActivity_nativeReply(
    mut env: JNIEnv, _class: JClass, input: JString,
) -> jstring {
    let text: String = env.get_string(&input).map(|s| s.into()).unwrap_or_default();
    let mut guard = ENGINE.lock().unwrap();
    let engine = guard.get_or_insert_with(ChatEngine::new);
    let answer = engine.reply(&text);
    env.new_string(answer).map(|s| s.into_raw()).unwrap_or(std::ptr::null_mut())
}
