package io.github.italocccontacto.nextepmoto;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.IBinder;
import android.provider.Settings;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.ImageButton;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;

public class OverlayService extends Service {
    public static final String ACTION_START = "io.github.italocccontacto.nextepmoto.START_DOCK";
    public static final String ACTION_STOP = "io.github.italocccontacto.nextepmoto.STOP_DOCK";

    private static final String PREFS = "nextep_settings";
    private static final String KEY_PINNED = "pinned_packages";
    private static final String CHANNEL_ID = "nextep_floating_dock";
    private static final int NOTIFICATION_ID = 7101;

    public static volatile boolean isRunning = false;

    private WindowManager windowManager;
    private WindowManager.LayoutParams windowParams;
    private LinearLayout dock;
    private boolean expanded = true;
    private int downRawX;
    private int downRawY;
    private int startX;
    private int startY;
    private boolean dragged;

    @Override
    public void onCreate() {
        super.onCreate();
        isRunning = true;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? ACTION_START : intent.getAction();
        if (ACTION_STOP.equals(action)) {
            stopSelf();
            return START_NOT_STICKY;
        }

        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(this)) {
            Toast.makeText(this, "Falta el permiso de superposición.", Toast.LENGTH_SHORT).show();
            stopSelf();
            return START_NOT_STICKY;
        }

        createNotificationChannel();
        Notification notification = buildNotification();
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(NOTIFICATION_ID, notification,
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(NOTIFICATION_ID, notification);
        }

        if (dock == null) {
            attachDock();
        }
        return START_NOT_STICKY;
    }

    private void attachDock() {
        windowManager = (WindowManager) getSystemService(WINDOW_SERVICE);
        dock = new LinearLayout(this);
        dock.setOrientation(LinearLayout.HORIZONTAL);
        dock.setGravity(Gravity.CENTER_VERTICAL);
        dock.setPadding(dp(6), dp(6), dp(6), dp(6));
        dock.setBackground(rounded(0xEE111827, dp(25), 0xFF334155));

        TextView handle = new TextView(this);
        handle.setText("N");
        handle.setTextSize(18);
        handle.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        handle.setTextColor(Color.WHITE);
        handle.setGravity(Gravity.CENTER);
        handle.setContentDescription("Mover o contraer panel");
        handle.setBackground(rounded(0xFF2563EB, dp(18), 0xFF60A5FA));
        dock.addView(handle, new LinearLayout.LayoutParams(dp(42), dp(42)));
        handle.setOnTouchListener(createDragListener());

        Set<String> saved = getSharedPreferences(PREFS, MODE_PRIVATE)
                .getStringSet(KEY_PINNED, Collections.emptySet());
        List<String> packages = new ArrayList<>(saved);
        Collections.sort(packages);

        PackageManager pm = getPackageManager();
        int iconCount = 0;
        for (String packageName : packages) {
            try {
                ApplicationInfo appInfo = pm.getApplicationInfo(packageName, 0);
                ImageButton icon = new ImageButton(this);
                icon.setImageDrawable(pm.getApplicationIcon(appInfo));
                icon.setScaleType(ImageButton.ScaleType.CENTER_INSIDE);
                icon.setPadding(dp(7), dp(7), dp(7), dp(7));
                icon.setBackgroundColor(Color.TRANSPARENT);
                icon.setContentDescription(pm.getApplicationLabel(appInfo));
                LinearLayout.LayoutParams iconParams =
                        new LinearLayout.LayoutParams(dp(44), dp(44));
                iconParams.leftMargin = dp(3);
                iconParams.rightMargin = dp(3);
                dock.addView(icon, iconParams);
                icon.setOnClickListener(v -> launchApp(packageName));
                iconCount++;
            } catch (PackageManager.NameNotFoundException ignored) {
                // A pinned app may have been uninstalled; skip it safely.
            }
        }

        if (iconCount == 0) {
            TextView setup = actionText("+", "Configurar accesos rápidos");
            dock.addView(setup, actionLayoutParams());
            setup.setOnClickListener(v -> openSettings());
        }

        TextView settings = actionText("⚙", "Configurar NeXtep Moto");
        dock.addView(settings, actionLayoutParams());
        settings.setOnClickListener(v -> openSettings());

        TextView close = actionText("×", "Detener panel flotante");
        close.setTextSize(22);
        dock.addView(close, actionLayoutParams());
        close.setOnClickListener(v -> stopSelf());

        windowParams = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT);
        windowParams.gravity = Gravity.TOP | Gravity.LEFT;
        windowParams.x = dp(12);
        windowParams.y = dp(250);

        try {
            windowManager.addView(dock, windowParams);
            setExpanded(true);
        } catch (RuntimeException error) {
            dock = null;
            stopForeground(STOP_FOREGROUND_REMOVE);
            stopSelf();
        }
    }

    private View.OnTouchListener createDragListener() {
        return (view, event) -> {
            if (windowParams == null || windowManager == null || dock == null) return false;
            switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    downRawX = (int) event.getRawX();
                    downRawY = (int) event.getRawY();
                    startX = windowParams.x;
                    startY = windowParams.y;
                    dragged = false;
                    return true;

                case MotionEvent.ACTION_MOVE:
                    int dx = (int) event.getRawX() - downRawX;
                    int dy = (int) event.getRawY() - downRawY;
                    if (Math.abs(dx) > dp(5) || Math.abs(dy) > dp(5)) {
                        dragged = true;
                    }
                    if (dragged) {
                        windowParams.x = Math.max(0, startX + dx);
                        windowParams.y = Math.max(0, startY + dy);
                        try {
                            windowManager.updateViewLayout(dock, windowParams);
                        } catch (IllegalArgumentException ignored) {
                            return false;
                        }
                    }
                    return true;

                case MotionEvent.ACTION_UP:
                    if (!dragged) setExpanded(!expanded);
                    return true;

                case MotionEvent.ACTION_CANCEL:
                    return true;
            }
            return true;
        };
    }

    private void setExpanded(boolean value) {
        expanded = value;
        if (dock == null) return;
        for (int i = 1; i < dock.getChildCount(); i++) {
            dock.getChildAt(i).setVisibility(expanded ? View.VISIBLE : View.GONE);
        }
        if (windowManager != null && windowParams != null) {
            try {
                windowManager.updateViewLayout(dock, windowParams);
            } catch (IllegalArgumentException ignored) {
                // The system may already have removed the overlay during shutdown.
            }
        }
    }

    private void launchApp(String packageName) {
        try {
            Intent launch = getPackageManager().getLaunchIntentForPackage(packageName);
            if (launch == null) {
                Toast.makeText(this, "No se pudo abrir esa aplicación.", Toast.LENGTH_SHORT).show();
                return;
            }
            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                    | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
            startActivity(launch);
        } catch (ActivityNotFoundException | SecurityException error) {
            Toast.makeText(this, "Android no permitió abrir esa aplicación.",
                    Toast.LENGTH_SHORT).show();
        }
    }

    private void openSettings() {
        Intent intent = new Intent(this, MainActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_SINGLE_TOP
                | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        startActivity(intent);
    }

    private TextView actionText(String value, String description) {
        TextView text = new TextView(this);
        text.setText(value);
        text.setTextSize(18);
        text.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        text.setTextColor(Color.WHITE);
        text.setGravity(Gravity.CENTER);
        text.setContentDescription(description);
        return text;
    }

    private LinearLayout.LayoutParams actionLayoutParams() {
        LinearLayout.LayoutParams params =
                new LinearLayout.LayoutParams(dp(38), dp(42));
        params.leftMargin = dp(2);
        params.rightMargin = dp(2);
        return params;
    }

    private GradientDrawable rounded(int color, int radius, int stroke) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(color);
        drawable.setCornerRadius(radius);
        drawable.setStroke(dp(1), stroke);
        return drawable;
    }

    private int dp(float value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID, "NeXtep Moto floating dock",
                    NotificationManager.IMPORTANCE_LOW);
            channel.setDescription("Indicates that the floating shortcut dock is active.");
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (manager != null) manager.createNotificationChannel(channel);
        }
    }

    private Notification buildNotification() {
        Intent open = new Intent(this, MainActivity.class);
        open.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pendingIntent = PendingIntent.getActivity(this, 7102, open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder builder;
        if (Build.VERSION.SDK_INT >= 26) {
            builder = new Notification.Builder(this, CHANNEL_ID);
        } else {
            builder = new Notification.Builder(this);
        }
        return builder
                .setSmallIcon(android.R.drawable.ic_menu_view)
                .setContentTitle("NeXtep Moto está activo")
                .setContentText("El panel flotante está disponible sobre tus aplicaciones.")
                .setContentIntent(pendingIntent)
                .setOngoing(true)
                .setCategory(Notification.CATEGORY_SERVICE)
                .setPriority(Notification.PRIORITY_LOW)
                .build();
    }

    @Override
    public void onDestroy() {
        if (windowManager != null && dock != null) {
            try {
                windowManager.removeView(dock);
            } catch (IllegalArgumentException ignored) {
                // Already removed by Android.
            }
        }
        dock = null;
        windowParams = null;
        isRunning = false;
        stopForeground(STOP_FOREGROUND_REMOVE);
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
