package com.lopnur.pfdclock;

import android.app.AlertDialog;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.PixelFormat;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.util.DisplayMetrics;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.WindowManager;

public class ClockService extends Service {
    private static final String CHANNEL_ID = "pfd_clock";
    private static final int NOTIFICATION_ID = 1001;
    private static final String PREFS = "pfd_clock_prefs";

    private WindowManager wm;
    private ClockView clockView;
    private WindowManager.LayoutParams lp;
    private SharedPreferences prefs;
    private Handler handler;
    private boolean blackTheme = false;

    private float downRawX, downRawY;
    private int startX, startY;
    private boolean moving = false;
    private boolean longPressed = false;
    private Runnable longPressRunnable;

    @Override
    public void onCreate() {
        super.onCreate();
        handler = new Handler(Looper.getMainLooper());
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        blackTheme = prefs.getBoolean("black_theme", false);

        createNotificationChannel();
        startForeground(NOTIFICATION_ID, buildNotification());

        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        DisplayMetrics dm = getResources().getDisplayMetrics();
        int width = (int) (240 * dm.density * 0.9f);
        int height = (int) (230 * dm.density * 0.9f);

        clockView = new ClockView(this);
        clockView.setBlackTheme(blackTheme);

        int screenW = dm.widthPixels;
        int savedX = prefs.getInt("pos_x", screenW - width - (int) (16 * dm.density));
        int savedY = prefs.getInt("pos_y", (int) (120 * dm.density));

        int type = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        lp = new WindowManager.LayoutParams(
                width, height, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
                PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = savedX;
        lp.y = savedY;

        clockView.setOnTouchListener(new View.OnTouchListener() {
            @Override
            public boolean onTouch(View v, MotionEvent event) {
                return handleTouch(event);
            }
        });

        wm.addView(clockView, lp);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_NOT_STICKY;
    }

    private boolean handleTouch(MotionEvent event) {
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                downRawX = event.getRawX();
                downRawY = event.getRawY();
                startX = lp.x;
                startY = lp.y;
                moving = false;
                longPressed = false;
                longPressRunnable = new Runnable() {
                    @Override
                    public void run() {
                        longPressed = true;
                        showMenu();
                    }
                };
                handler.postDelayed(longPressRunnable, 500);
                return true;

            case MotionEvent.ACTION_MOVE:
                if (longPressed) return true;
                float dx = event.getRawX() - downRawX;
                float dy = event.getRawY() - downRawY;
                int slop = ViewConfiguration.get(this).getScaledTouchSlop();
                if (!moving && Math.hypot(dx, dy) > slop) {
                    moving = true;
                    if (longPressRunnable != null) handler.removeCallbacks(longPressRunnable);
                }
                if (moving) {
                    DisplayMetrics dm = getResources().getDisplayMetrics();
                    int newX = startX + (int) dx;
                    int newY = startY + (int) dy;
                    newX = Math.max(0, Math.min(newX, dm.widthPixels - lp.width));
                    newY = Math.max(0, Math.min(newY, dm.heightPixels - lp.height));
                    lp.x = newX;
                    lp.y = newY;
                    wm.updateViewLayout(clockView, lp);
                }
                return true;

            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                if (longPressRunnable != null) handler.removeCallbacks(longPressRunnable);
                if (moving) {
                    prefs.edit().putInt("pos_x", lp.x).putInt("pos_y", lp.y).apply();
                }
                return true;
        }
        return true;
    }

    private void showMenu() {
        final String toggleLabel = blackTheme ? "切换为白色表盘" : "切换为黑色表盘";
        final String[] items = new String[]{toggleLabel, "退出挂件"};
        AlertDialog dialog = new AlertDialog.Builder(this,
                android.R.style.Theme_DeviceDefault_Dialog_Alert)
                .setTitle("时钟挂件")
                .setItems(items, new android.content.DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(android.content.DialogInterface d, int which) {
                        if (which == 0) {
                            blackTheme = !blackTheme;
                            prefs.edit().putBoolean("black_theme", blackTheme).apply();
                            clockView.setBlackTheme(blackTheme);
                        } else {
                            stopSelf();
                        }
                    }
                })
                .create();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            dialog.getWindow().setType(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY);
        } else {
            dialog.getWindow().setType(WindowManager.LayoutParams.TYPE_PHONE);
        }
        dialog.show();
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID, "PFD 时钟挂件", NotificationManager.IMPORTANCE_LOW);
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null) nm.createNotificationChannel(channel);
        }
    }

    private Notification buildNotification() {
        Notification.Builder builder;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            builder = new Notification.Builder(this, CHANNEL_ID);
        } else {
            builder = new Notification.Builder(this);
        }
        return builder
                .setSmallIcon(R.drawable.ic_stat_clock)
                .setContentTitle("PFD 时钟挂件运行中")
                .setContentText("长按表盘可打开黑白切换或退出菜单")
                .setOngoing(true)
                .build();
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (handler != null) handler.removeCallbacksAndMessages(null);
        if (clockView != null && wm != null) {
            try {
                wm.removeView(clockView);
            } catch (Exception ignored) {
            }
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            stopForeground(STOP_FOREGROUND_REMOVE);
        } else {
            stopForeground(true);
        }
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
