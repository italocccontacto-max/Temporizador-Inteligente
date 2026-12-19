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
        title.setText("YouTube Shorts Guard");
        title.setTextSize(24);
        title.setTypeface(null, Typeface.BOLD);
        content.addView(title);

        TextView status = new TextView(this);
        status.setTextSize(16);
        status.setPadding(0, dp(18), 0, dp(18));
        status.setText("El módulo bloquea la navegación Reel Watch de YouTube 21.50.522.\n\nPara activarlo o desactivarlo, utiliza el interruptor principal de YouTube Shorts Guard en LSPosed Manager. Después fuerza la detención de YouTube y vuelve a abrirlo.");
        content.addView(status);

        TextView details = new TextView(this);
        details.setTextSize(14);
        details.setText("Ámbito: únicamente com.google.android.youtube.\n\nMétodo interceptado: defpackage.lew.f(auev, Map, long, String).\n\nDestino cancelado: mwd (ReelWatchFragment).\n\nCompatibilidad: YouTube 21.50.522 / 1561322576.\n\nEsta es una versión de prueba corregida. Aún se deben verificar en el dispositivo las entradas desde la pestaña Shorts, enlaces directos, búsqueda y recomendaciones, además de confirmar que los vídeos convencionales siguen reproduciéndose.");
        content.addView(details);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(content);
        setContentView(scroll);
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
