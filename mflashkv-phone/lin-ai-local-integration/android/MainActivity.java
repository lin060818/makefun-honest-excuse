package com.lin.ai.local;
import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.ViewGroup;
import android.widget.*;
import java.io.*;
import java.net.*;
import java.util.concurrent.*;

public class MainActivity extends Activity {
    static { System.loadLibrary("lin_ai_local"); }
    public native String nativeReply(String input);
    public native String nativeLoadModel(String path);
    public native String nativeSetSessionDir(String dir);

    // Qwen3-4B Q4_K_M 官方 GGUF，约 2.5GB；模型不塞 APK，App 内下载到私有目录
    static final String MODEL_NAME = "Qwen3-4B-Q4_K_M.gguf";
    static final long MODEL_SIZE = 2497280256L;
    static final String[] URLS = {
        "https://modelscope.cn/models/Qwen/Qwen3-4B-GGUF/resolve/master/Qwen3-4B-Q4_K_M.gguf",
        "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"
    };

    final Handler ui = new Handler(Looper.getMainLooper());
    final ExecutorService bg = Executors.newSingleThreadExecutor();
    TextView status, log;
    Button dlBtn, sendBtn;
    EditText input;
    ScrollView scroll;
    volatile boolean busy = false;

    File modelFile() { return new File(getFilesDir(), MODEL_NAME); }
    File partFile() { return new File(getFilesDir(), MODEL_NAME + ".part"); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(48, 64, 48, 48);
        TextView title = new TextView(this);
        title.setText("霖AI · 本地版");
        title.setTextSize(28);
        status = new TextView(this);
        status.setTextSize(15);
        dlBtn = new Button(this);
        dlBtn.setMinHeight(132);
        dlBtn.setOnClickListener(v -> startDownload());
        log = new TextView(this);
        log.setTextSize(17);
        log.setTextIsSelectable(true);
        scroll = new ScrollView(this);
        scroll.addView(log);
        scroll.setLayoutParams(new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        input = new EditText(this);
        input.setHint("输入消息");
        input.setTextSize(17);
        sendBtn = new Button(this);
        sendBtn.setText("发送");
        sendBtn.setMinHeight(132);
        sendBtn.setOnClickListener(v -> send());
        root.addView(title); root.addView(status); root.addView(dlBtn);
        root.addView(scroll); root.addView(input); root.addView(sendBtn);
        setContentView(root);
        // MFlashKV 手机版（基于 MiniMax 开源 MFlashKV 二改）：恢复上次会话
        try {
            String hist = nativeSetSessionDir(getFilesDir().getAbsolutePath());
            if (hist != null && !hist.isEmpty()) append(hist + "\n\n—— 以上是上次会话，已恢复 ——");
        } catch (Throwable ignored) {}
        refreshState();
    }

    void refreshState() {
        File f = modelFile();
        if (f.exists() && f.length() == MODEL_SIZE) {
            status.setText("模型已下载，正在加载 Qwen3-4B…");
            dlBtn.setVisibility(android.view.View.GONE);
            bg.execute(() -> {
                String r = nativeLoadModel(f.getAbsolutePath());
                ui.post(() -> {
                    if (r != null && r.startsWith("ok")) {
                        status.setText("Qwen3-4B 已加载 · MFlashKV手机版 KV q8+会话恢复，断网也能聊");
                        append("小霖：模型加载好了，问我吧。");
                    } else {
                        status.setText(r + "，可删掉重下");
                        dlBtn.setText("重新下载模型（约2.5GB）");
                        dlBtn.setVisibility(android.view.View.VISIBLE);
                    }
                });
            });
        } else {
            long part = partFile().exists() ? partFile().length() : 0;
            status.setText(part > 0
                ? "模型未下完（已下 " + mb(part) + " / " + mb(MODEL_SIZE) + "），点按钮续传"
                : "还没模型。下载 Qwen3-4B（约2.5GB，建议WiFi）后断网真聊");
            dlBtn.setText(part > 0 ? "继续下载模型" : "下载模型 Qwen3-4B（约2.5GB）");
            dlBtn.setVisibility(android.view.View.VISIBLE);
        }
    }

    static String mb(long n) { return String.format("%.0fMB", n / 1048576.0); }

    void append(String s) {
        log.append(s + "\n\n");
        scroll.post(() -> scroll.fullScroll(android.view.View.FOCUS_DOWN));
    }

    void send() {
        String q = input.getText().toString().trim();
        if (q.isEmpty() || busy) return;
        busy = true; sendBtn.setEnabled(false);
        input.setText("");
        append("我：" + q);
        append("小霖：思考中…");
        bg.execute(() -> {
            String a;
            try { a = nativeReply(q); } catch (Throwable t) { a = "出错：" + t; }
            final String ans = a;
            ui.post(() -> {
                String cur = log.getText().toString();
                int i = cur.lastIndexOf("小霖：思考中…");
                if (i >= 0) log.setText(cur.substring(0, i));
                append("小霖：" + ans);
                busy = false; sendBtn.setEnabled(true);
            });
        });
    }

    void startDownload() {
        dlBtn.setEnabled(false);
        status.setText("开始下载…");
        bg.execute(() -> {
            String err = null;
            for (String url : URLS) {
                try { download(url); err = null; break; }
                catch (Exception e) { err = String.valueOf(e.getMessage()); }
            }
            final String fe = err;
            ui.post(() -> {
                dlBtn.setEnabled(true);
                if (fe == null) refreshState();
                else status.setText("下载失败：" + fe + "，点按钮续传重试");
            });
        });
    }

    void download(String urlStr) throws Exception {
        File part = partFile();
        long have = part.exists() ? part.length() : 0;
        if (have > MODEL_SIZE) { part.delete(); have = 0; }
        HttpURLConnection c = (HttpURLConnection) new URL(urlStr).openConnection();
        c.setConnectTimeout(30000); c.setReadTimeout(60000);
        c.setInstanceFollowRedirects(true);
        if (have > 0) c.setRequestProperty("Range", "bytes=" + have + "-");
        int code = c.getResponseCode();
        if (code != 200 && code != 206) throw new IOException("HTTP " + code);
        boolean appendMode = (code == 206 && have > 0);
        if (!appendMode) have = 0;
        long done = have, lastUi = 0;
        try (InputStream in = c.getInputStream();
             OutputStream out = new FileOutputStream(part, appendMode)) {
            byte[] buf = new byte[262144];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
                done += n;
                long now = System.currentTimeMillis();
                if (now - lastUi > 500) {
                    lastUi = now;
                    final long d = done;
                    ui.post(() -> status.setText("下载中 " + mb(d) + " / " + mb(MODEL_SIZE)
                        + "（" + (d * 100 / MODEL_SIZE) + "%）别关App"));
                }
            }
        }
        if (part.length() != MODEL_SIZE)
            throw new IOException("没下完整 " + mb(part.length()) + "/" + mb(MODEL_SIZE));
        File dest = modelFile();
        if (dest.exists()) dest.delete();
        if (!part.renameTo(dest)) throw new IOException("改名失败");
    }
}
