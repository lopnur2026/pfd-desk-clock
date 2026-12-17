package com.lopnur.pfdclock;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.os.Handler;
import android.os.Looper;
import android.view.View;

import java.util.Calendar;

/**
 * 与 Windows 桌面挂件同款的表盘：
 * 表盘整体每秒逆时针转 6°，红色秒针固定在正上方。
 */
public class ClockView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Handler handler = new Handler(Looper.getMainLooper());

    private boolean blackTheme = false;
    private int lastSecond = -1;

    private final Runnable ticker = new Runnable() {
        @Override
        public void run() {
            Calendar c = Calendar.getInstance();
            int sec = c.get(Calendar.SECOND);
            if (sec != lastSecond) {
                lastSecond = sec;
                invalidate();
            }
            handler.postDelayed(this, 100);
        }
    };

    public ClockView(Context context) {
        super(context);
        setBackgroundColor(Color.TRANSPARENT);
        textPaint.setTextAlign(Paint.Align.CENTER);
        textPaint.setTypeface(Typeface.create("sans-serif-light", Typeface.NORMAL));
        paint.setStrokeCap(Paint.Cap.ROUND);
    }

    public void setBlackTheme(boolean black) {
        blackTheme = black;
        invalidate();
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        handler.post(ticker);
    }

    @Override
    protected void onDetachedFromWindow() {
        super.onDetachedFromWindow();
        handler.removeCallbacks(ticker);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);

        float s = getWidth() / 240f;
        float cx = getWidth() / 2f;
        float cy = 118f * s;
        float r = 102f * s;

        int mainColor = blackTheme ? Color.BLACK : Color.WHITE;
        int minorColor = blackTheme ? Color.rgb(28, 28, 28) : Color.rgb(225, 225, 225);
        int redColor = Color.rgb(255, 32, 32);

        Calendar c = Calendar.getInstance();
        int sec = c.get(Calendar.SECOND);
        int min = c.get(Calendar.MINUTE);
        int hour = c.get(Calendar.HOUR_OF_DAY);

        float dialRot = -sec * 6f;

        // 外圈
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setColor(mainColor);
        paint.setStrokeWidth(1.5f * s);
        canvas.drawCircle(cx, cy, r, paint);

        // 60 个刻度
        paint.setStrokeCap(Paint.Cap.BUTT);
        for (int i = 0; i < 60; i++) {
            double a = Math.toRadians(i * 6.0 + dialRot);
            float outer = (102f - 6f) * s;
            boolean major = (i % 5 == 0);
            float inner = (major ? (102f - 17f) : (102f - 12f)) * s;
            float x1 = cx + (float) (Math.sin(a) * inner);
            float y1 = cy - (float) (Math.cos(a) * inner);
            float x2 = cx + (float) (Math.sin(a) * outer);
            float y2 = cy - (float) (Math.cos(a) * outer);
            paint.setColor(major ? mainColor : minorColor);
            paint.setStrokeWidth((major ? 1.6f : 1.0f) * s);
            canvas.drawLine(x1, y1, x2, y2, paint);
        }

        // 1~12 数字
        textPaint.setColor(mainColor);
        textPaint.setTextSize(17f * s);
        Paint.FontMetrics fm = textPaint.getFontMetrics();
        float baselineFix = -(fm.ascent + fm.descent) / 2f;
        float numRadius = 76f * s;
        for (int n = 1; n <= 12; n++) {
            double a = Math.toRadians(n * 30.0 + dialRot);
            float tx = cx + (float) (Math.sin(a) * numRadius);
            float ty = cy - (float) (Math.cos(a) * numRadius);
            canvas.drawText(String.valueOf(n), tx, ty + baselineFix, textPaint);
        }

        // 时针、分针
        paint.setStrokeCap(Paint.Cap.ROUND);
        float minuteAngle = (min + sec / 60f) * 6f + dialRot;
        float hourAngle = ((hour % 12) + min / 60f + sec / 3600f) * 30f + dialRot;
        paint.setColor(mainColor);
        paint.setStrokeWidth(4.0f * s);
        drawHand(canvas, cx, cy, hourAngle, 47f * s);
        paint.setStrokeWidth(2.5f * s);
        drawHand(canvas, cx, cy, minuteAngle, 71f * s);

        // 固定红色秒针
        paint.setColor(redColor);
        paint.setStrokeWidth(1.8f * s);
        drawHand(canvas, cx, cy, 0f, (102f - 16f) * s);

        // 红色中心点
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(redColor);
        canvas.drawCircle(cx, cy, 4.6f * s, paint);
    }

    private void drawHand(Canvas canvas, float cx, float cy, float angleDeg, float length) {
        double a = Math.toRadians(angleDeg);
        float x = cx + (float) (Math.sin(a) * length);
        float y = cy - (float) (Math.cos(a) * length);
        canvas.drawLine(cx, cy, x, y, paint);
    }
}
