package com.irrovicas.ytshortsguard;

import android.app.Activity;
import android.os.Bundle;
import android.graphics.Typeface;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public final class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        int pad = dp(20);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText("YouTube Shorts Guard 0.2.0");
        title.setTextSize(24);
        title.setTypeface(null, Typeface.BOLD);
        content.addView(title);

        TextView intro = new TextView(this);
        intro.setTextSize(16);
        intro.setPadding(0, dp(18), 0, dp(18));
        intro.setText("Bloqueo de las rutas internas de Shorts y Reel Watch para YouTube 21.50.522.");
        content.addView(intro);

        TextView steps = new TextView(this);
        steps.setTextSize(14);
        steps.setText(
                "ACTIVACIÓN\n"
                + "1. Abre LSPosed Manager.\n"
                + "2. Activa YouTube Shorts Guard.\n"
                + "3. En Scope selecciona únicamente YouTube (com.google.android.youtube).\n"
                + "4. Fuerza la detención de YouTube y vuelve a abrirlo.\n\n"
                + "DESACTIVACIÓN\n"
                + "Apaga el interruptor del módulo en LSPosed Manager y fuerza la detención de YouTube.\n\n"
                + "QUÉ INTERCEPTA\n"
                + "• Inicio Shorts-first (lps.q: ID 6).\n"
                + "• Acción open.shorts y URL /shorts/ (lps.k: ID 6/7).\n"
                + "• navigation_endpoint ReelWatch (lps.l: ID 8).\n"
                + "• Clasificación combinada (lps.n / lps.s).\n"
                + "• Despacho final de manejadores (pyy.b: IDs 6/7/8 → 3).\n\n"
                + "COMPATIBILIDAD\n"
                + "YouTube 21.50.522 / versionCode 1561322576.\n\n"
                + "DIAGNÓSTICO\n"
                + "Abre LSPosed Manager → Logs y busca ShortsGuard/0.2.0. Debes ver LOAD_OK, HOOKS_INSTALLED y VERSION_OK. Al intentar abrir Shorts debe aparecer BLOCKED o BLOCKED_DISPATCH.\n\n"
                + "Esta versión usa rutas de navegación confirmadas en el DEX instalado. Aun así, requiere prueba en el dispositivo; ninguna modificación interna de YouTube puede garantizar compatibilidad perpetua con futuras actualizaciones."
        );
        content.addView(steps);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(content);
        setContentView(scroll);
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
