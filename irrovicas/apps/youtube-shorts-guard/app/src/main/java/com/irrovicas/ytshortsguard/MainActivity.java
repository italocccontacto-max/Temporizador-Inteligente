package com.irrovicas.ytshortsguard;

import android.app.Activity;
import android.os.Bundle;
import android.graphics.Typeface;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private TextView status;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        int pad = dp(20);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText("YouTube Shorts Guard");
        title.setTextSize(24);
        title.setTypeface(null, Typeface.BOLD);
        content.addView(title);

        TextView subtitle = new TextView(this);
        subtitle.setText("Bloquea la navegación a Reel Watch de YouTube mediante LSPosed.");
        subtitle.setTextSize(15);
        subtitle.setPadding(0, dp(10), 0, dp(18));
        content.addView(subtitle);

        Switch toggle = new Switch(this);
        toggle.setText("Bloquear Shorts / Reel Watch");
        toggle.setTextSize(17);
        toggle.setChecked(Settings.isEnabled(this));
        content.addView(toggle);

        status = new TextView(this);
        status.setTextSize(14);
        status.setPadding(0, dp(18), 0, dp(12));
        content.addView(status);
        updateStatus(toggle.isChecked());

        TextView note = new TextView(this);
        note.setText("IMPORTANTE\n1. Instala esta app como APK normal.\n2. En LSPosed, activa el módulo y selecciona únicamente YouTube.\n3. Fuerza la detención de YouTube después de cambiar el interruptor.\n4. Esta versión intercepta la entrada Reel Watch (mwd) creada por defpackage.lew.f. No modifica directamente el reproductor normal de vídeo.\n\nEl módulo funciona en modo seguro: si no puede verificar la versión o el método esperado, no intercepta nada. Todavía requiere pruebas en el dispositivo para confirmar la cobertura de todas las rutas de Shorts.");
        note.setTextSize(14);
        note.setPadding(0, dp(12), 0, 0);
        content.addView(note);

        toggle.setOnCheckedChangeListener((button, checked) -> {
            Settings.setEnabled(this, checked);
            updateStatus(checked);
        });

        ScrollView scroll = new ScrollView(this);
        scroll.addView(content);
        setContentView(scroll);
    }

    private void updateStatus(boolean enabled) {
        status.setText(enabled
                ? "Estado: ACTIVADO. Fuerza la detención de YouTube para cerrar cualquier sesión de Shorts que ya esté abierta."
                : "Estado: DESACTIVADO. YouTube conserva su navegación normal.");
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
