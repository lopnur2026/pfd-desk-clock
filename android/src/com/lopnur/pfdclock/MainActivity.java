package com.lopnur.pfdclock;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        if (Settings.canDrawOverlays(this)) {
            startClockService();
            return;
        }

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setPadding(48, 96, 48, 48);
        root.setBackgroundColor(Color.rgb(24, 28, 34));

        TextView title = new TextView(this);
        title.setText("PFD 时钟挂件");
        title.setTextColor(Color.WHITE);
        title.setTextSize(26);
        title.setGravity(Gravity.CENTER);

        TextView desc = new TextView(this);
        desc.setText("\n需要在“显示在其他应用上层”权限里开启本应用，\n之后会出现透明悬浮时钟。\n\n· 单指按住表盘任意位置拖动\n· 长按表盘打开菜单：切换黑白表盘 / 退出挂件\n");
        desc.setTextColor(Color.rgb(210, 215, 222));
        desc.setTextSize(15);
        desc.setGravity(Gravity.CENTER);

        Button button = new Button(this);
        button.setText("去开启悬浮窗权限");
        button.setOnClickListener(new android.view.View.OnClickListener() {
            @Override
            public void onClick(android.view.View v) {
                Intent intent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        Uri.parse("package:" + getPackageName()));
                startActivity(intent);
            }
        });

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = 28;
        root.addView(title);
        root.addView(desc);
        root.addView(button, lp);
        setContentView(root);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (Settings.canDrawOverlays(this)) {
            startClockService();
        }
    }

    private void startClockService() {
        Intent intent = new Intent(this, ClockService.class);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(intent);
        } else {
            startService(intent);
        }
        finish();
    }
}
