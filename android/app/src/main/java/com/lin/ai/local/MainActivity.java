package com.lin.ai.local;
import android.app.Activity;
import android.os.Bundle;
import android.view.ViewGroup;
import android.widget.*;
public class MainActivity extends Activity {
    static { System.loadLibrary("lin_ai_local"); }
    public native String nativeReply(String input);
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(48, 64, 48, 48);
        TextView title = new TextView(this);
        title.setText("霖AI · 本地版");
        title.setTextSize(28);
        TextView log = new TextView(this);
        log.setText("Rust 核心骨架版。真模型下一步接 llama.cpp，断网可用。\n");
        log.setTextSize(17);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(log);
        scroll.setLayoutParams(new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        EditText input = new EditText(this);
        input.setHint("输入消息");
        input.setTextSize(17);
        Button send = new Button(this);
        send.setText("发送");
        send.setMinHeight(132);
        send.setOnClickListener(v -> {
            String q = input.getText().toString().trim();
            if (q.isEmpty()) return;
            log.append("\n我：" + q + "\n小霖：" + nativeReply(q) + "\n");
            input.setText("");
        });
        root.addView(title); root.addView(scroll); root.addView(input); root.addView(send);
        setContentView(root);
    }
}
