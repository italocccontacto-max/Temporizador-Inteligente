package io.github.italocccontacto.nextepmoto;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

public class MainActivity extends Activity {
    private static final String PREFS = "nextep_settings";
    private static final String KEY_PINNED = "pinned_packages";
    private static final int MAX_PINNED = 6;

    private TextView permissionStatus;
    private TextView selectionStatus;
    private LinearLayout appList;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        buildScreen();
        refreshStatus();
        requestNotificationPermission();
    }

    @Override
    protected void onResume() {
        super.onResume();
        refreshStatus();
    }

    private void buildScreen() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(Color.rgb(244, 246, 250));

        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(20), dp(24), dp(20), dp(28));
        scroll.addView(content);

        TextView brand = label("NeXtep Moto", 29, Color.rgb(15, 23, 42), true);
        content.addView(brand);

        TextView subtitle = label(
                "Tu panel flotante de accesos rápidos para Android 15",
                15, Color.rgb(71, 85, 105), false);
        LinearLayout.LayoutParams subtitleParams = params(-1, -2);
        subtitleParams.topMargin = dp(5);
        content.addView(subtitle, subtitleParams);

        TextView note = label(
                "Versión compatible con Motorola: abre tus apps favoritas desde un panel que permanece sobre otras aplicaciones. No necesita root.",
                14, Color.rgb(51, 65, 85), false);
        note.setPadding(dp(14), dp(14), dp(14), dp(14));
        note.setBackground(roundRect(Color.WHITE, dp(14), Color.rgb(226, 232, 240)));
        LinearLayout.LayoutParams noteParams = params(-1, -2);
        noteParams.topMargin = dp(18);
        content.addView(note, noteParams);

        TextView permissionTitle = label("1. Permiso de superposición", 18,
                Color.rgb(15, 23, 42), true);
        LinearLayout.LayoutParams sectionParams = params(-1, -2);
        sectionParams.topMargin = dp(22);
        content.addView(permissionTitle, sectionParams);

        permissionStatus = label("Comprobando permiso…", 14,
                Color.rgb(71, 85, 105), false);
        LinearLayout.LayoutParams statusParams = params(-1, -2);
        statusParams.topMargin = dp(6);
        content.addView(permissionStatus, statusParams);

        Button permissionButton = actionButton("Autorizar mostrar sobre otras apps",
                Color.rgb(226, 232, 240), Color.rgb(15, 23, 42));
        LinearLayout.LayoutParams permissionButtonParams = params(-1, -2);
        permissionButtonParams.topMargin = dp(10);
        content.addView(permissionButton, permissionButtonParams);
        permissionButton.setOnClickListener(v -> openOverlaySettings());

        TextView appsTitle = label("2. Tus accesos rápidos", 18,
                Color.rgb(15, 23, 42), true);
        LinearLayout.LayoutParams appsTitleParams = params(-1, -2);
        appsTitleParams.topMargin = dp(24);
        content.addView(appsTitle, appsTitleParams);

        selectionStatus = label("Seleccionados: 0 de " + MAX_PINNED, 13,
                Color.rgb(71, 85, 105), false);
        LinearLayout.LayoutParams selectionParams = params(-1, -2);
        selectionParams.topMargin = dp(4);
        content.addView(selectionStatus, selectionParams);

        appList = new LinearLayout(this);
        appList.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams listParams = params(-1, -2);
        listParams.topMargin = dp(10);
        content.addView(appList, listParams);
        populateApps();

        TextView controlsTitle = label("3. Panel flotante", 18,
                Color.rgb(15, 23, 42), true);
        LinearLayout.LayoutParams controlsTitleParams = params(-1, -2);
        controlsTitleParams.topMargin = dp(24);
        content.addView(controlsTitle, controlsTitleParams);

        Button startButton = actionButton("Iniciar panel flotante",
                Color.rgb(37, 99, 235), Color.WHITE);
        LinearLayout.LayoutParams startParams = params(-1, -2);
        startParams.topMargin = dp(10);
        content.addView(startButton, startParams);
        startButton.setOnClickListener(v -> startDock());

        Button stopButton = actionButton("Detener panel",
                Color.rgb(226, 232, 240), Color.rgb(15, 23, 42));
        LinearLayout.LayoutParams stopParams = params(-1, -2);
        stopParams.topMargin = dp(8);
        content.addView(stopButton, stopParams);
        stopButton.setOnClickListener(v -> stopDock());

        TextView limitation = label(
                "Límite importante: este es un dock flotante, no el motor de ventanas vivas del NeXtep original. Android no permite a una app normal incrustar otras tareas como lo hace la integración privada de ColorOS.",
                12, Color.rgb(100, 116, 139), false);
        limitation.setPadding(0, dp(18), 0, 0);
        content.addView(limitation);

        setContentView(scroll);
    }

    private void populateApps() {
        appList.removeAllViews();

        PackageManager pm = getPackageManager();
        Intent launcherIntent = new Intent(Intent.ACTION_MAIN);
        launcherIntent.addCategory(Intent.CATEGORY_LAUNCHER);

        List<ResolveInfo> resolved = pm.queryIntentActivities(launcherIntent, 0);
        Map<String, ResolveInfo> unique = new LinkedHashMap<>();
        for (ResolveInfo info : resolved) {
            if (info.activityInfo == null) continue;
            String packageName = info.activityInfo.packageName;
            if (packageName == null || packageName.equals(getPackageName())) continue;
            if (!unique.containsKey(packageName)) unique.put(packageName, info);
        }

        List<ResolveInfo> apps = new ArrayList<>(unique.values());
        Collections.sort(apps, (a, b) -> String.CASE_INSENSITIVE_ORDER.compare(
                String.valueOf(a.loadLabel(pm)), String.valueOf(b.loadLabel(pm))));

        if (apps.isEmpty()) {
            appList.addView(label("No se encontraron aplicaciones iniciables.", 14,
                    Color.rgb(100, 116, 139), false));
            return;
        }

        Set<String> selected = loadPinned();
        for (ResolveInfo info : apps) {
            String packageName = info.activityInfo.packageName;
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(dp(10), dp(6), dp(10), dp(6));
            row.setBackground(roundRect(Color.WHITE, dp(12), Color.rgb(226, 232, 240)));

            ImageView icon = new ImageView(this);
            icon.setImageDrawable(info.loadIcon(pm));
            LinearLayout.LayoutParams iconParams = new LinearLayout.LayoutParams(dp(38), dp(38));
            iconParams.rightMargin = dp(10);
            row.addView(icon, iconParams);

            CheckBox checkBox = new CheckBox(this);
            String appName = String.valueOf(info.loadLabel(pm));
            checkBox.setText(appName);
            checkBox.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
            checkBox.setTextColor(Color.rgb(30, 41, 59));
            checkBox.setTypeface(Typeface.DEFAULT, Typeface.NORMAL);
            checkBox.setButtonTintList(android.content.res.ColorStateList.valueOf(
                    Color.rgb(37, 99, 235)));
            checkBox.setChecked(selected.contains(packageName));
            row.addView(checkBox, new LinearLayout.LayoutParams(0, -2, 1f));

            checkBox.setOnCheckedChangeListener((button, checked) -> {
                Set<String> updated = loadPinned();
                if (checked) {
                    if (!updated.contains(packageName) && updated.size() >= MAX_PINNED) {
                        checkBox.setOnCheckedChangeListener(null);
                        checkBox.setChecked(false);
                        checkBox.setOnCheckedChangeListener((ignored, newValue) ->
                                changePin(packageName, newValue, checkBox));
                        Toast.makeText(this, "Puedes fijar hasta " + MAX_PINNED + " apps.",
                                Toast.LENGTH_SHORT).show();
                        return;
                    }
                    updated.add(packageName);
                } else {
                    updated.remove(packageName);
                }
                savePinned(updated);
                updateSelectionStatus();
            });

            LinearLayout.LayoutParams rowParams = params(-1, -2);
            rowParams.bottomMargin = dp(7);
            appList.addView(row, rowParams);
        }
        updateSelectionStatus();
    }

    private void changePin(String packageName, boolean checked, CheckBox checkBox) {
        Set<String> updated = loadPinned();
        if (checked) {
            if (!updated.contains(packageName) && updated.size() >= MAX_PINNED) {
                checkBox.setOnCheckedChangeListener(null);
                checkBox.setChecked(false);
                checkBox.setOnCheckedChangeListener((ignored, value) ->
                        changePin(packageName, value, checkBox));
                Toast.makeText(this, "Puedes fijar hasta " + MAX_PINNED + " apps.",
                        Toast.LENGTH_SHORT).show();
                return;
            }
            updated.add(packageName);
        } else {
            updated.remove(packageName);
        }
        savePinned(updated);
        updateSelectionStatus();
    }

    private Set<String> loadPinned() {
        Set<String> saved = getSharedPreferences(PREFS, MODE_PRIVATE)
                .getStringSet(KEY_PINNED, null);
        return saved == null ? new HashSet<>() : new HashSet<>(saved);
    }

    private void savePinned(Set<String> packages) {
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                .putStringSet(KEY_PINNED, new HashSet<>(packages)).apply();
    }

    private void updateSelectionStatus() {
        if (selectionStatus != null) {
            selectionStatus.setText("Seleccionados: " + loadPinned().size()
                    + " de " + MAX_PINNED);
        }
    }

    private void refreshStatus() {
        if (permissionStatus == null) return;
        boolean granted = Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(this);
        permissionStatus.setText(granted
                ? "✓ Permiso concedido. El panel puede aparecer sobre otras apps."
                : "Falta el permiso. Android lo solicita de forma manual.");
        permissionStatus.setTextColor(granted
                ? Color.rgb(22, 101, 52) : Color.rgb(180, 83, 9));
        updateSelectionStatus();
    }

    private void openOverlaySettings() {
        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(this)) {
            Intent intent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:" + getPackageName()));
            startActivity(intent);
        } else {
            Toast.makeText(this, "El permiso ya está concedido.", Toast.LENGTH_SHORT).show();
        }
    }

    private void startDock() {
        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(this)) {
            Toast.makeText(this, "Primero autoriza mostrar sobre otras apps.",
                    Toast.LENGTH_LONG).show();
            openOverlaySettings();
            return;
        }
        if (loadPinned().isEmpty()) {
            Toast.makeText(this, "Selecciona al menos una aplicación.", Toast.LENGTH_SHORT).show();
            return;
        }
        Intent service = new Intent(this, OverlayService.class);
        service.setAction(OverlayService.ACTION_START);
        if (Build.VERSION.SDK_INT >= 26) {
            startForegroundService(service);
        } else {
            startService(service);
        }
        Toast.makeText(this, "Panel flotante iniciado.", Toast.LENGTH_SHORT).show();
    }

    private void stopDock() {
        Intent service = new Intent(this, OverlayService.class);
        service.setAction(OverlayService.ACTION_STOP);
        startService(service);
        stopService(new Intent(this, OverlayService.class));
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 31);
        }
    }

    private Button actionButton(String text, int background, int foreground) {
        Button button = new Button(this);
        button.setText(text);
        button.setTextColor(foreground);
        button.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        button.setAllCaps(false);
        button.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        button.setPadding(dp(12), dp(10), dp(12), dp(10));
        button.setBackground(roundRect(background, dp(13), background));
        return button;
    }

    private TextView label(String text, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(TypedValue.COMPLEX_UNIT_SP, size);
        view.setTextColor(color);
        view.setTypeface(Typeface.DEFAULT, bold ? Typeface.BOLD : Typeface.NORMAL);
        return view;
    }

    private GradientDrawable roundRect(int fill, int radius, int stroke) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(fill);
        drawable.setCornerRadius(radius);
        drawable.setStroke(dp(1), stroke);
        return drawable;
    }

    private LinearLayout.LayoutParams params(int width, int height) {
        return new LinearLayout.LayoutParams(width, height);
    }

    private int dp(float value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
