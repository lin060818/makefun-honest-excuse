# 霖AI · 本地版（Rust）

霖自己的安卓本地 AI 软件。核心逻辑 Rust，安卓壳只负责界面，JNI 桥接。

- `src/` Rust 核心：聊天引擎、模型清单、JNI 桥
- `android/` 安卓壳（arm64-v8a，GT8 Pro）
- `.github/workflows/build-apk.yml` 云端编 APK（GitHub Actions 免费）

当前：骨架版假回复，验证安装链路。下一步接 llama.cpp + Qwen 4B GGUF 真推理，
再加模型下载/导入、会话历史、人设参数。免费、中文、断网可用、不注册无广告。
