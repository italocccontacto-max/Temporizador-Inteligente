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
        title.setText("YouTube Shorts Guard 0.4.2");
        title.setTextSize(24);
        title.setTypeface(null, Typeface.BOLD);
        content.addView(title);

        TextView status = new TextView(this);
        status.setTextSize(16);
        status.setPadding(0, dp(18), 0, dp(18));
        status.setText("Esta versión intercepta SHORTS_TARGETED y RESUME_TO_SHORTS en la selección de pestaña y también en el despachador de ruta njc.g. Está limitada a YouTube 21.50.522 / 1561322576.");
        content.addView(status);

        TextView details = new TextView(this);
        details.setTextSize(14);
        details.setText(
                "ACTIVACIÓN\n"
                + "1. Activa YouTube Shorts Guard en LSPosed Manager.\n"
                + "2. En Scope selecciona únicamente YouTube (com.google.android.youtube).\n"
                + "3. Fuerza la detención de YouTube y vuelve a abrirlo.\n\n"
                + "DIAGNÓSTICO\n"
                + "Abre LSPosed Manager > Logs y busca ShortsGuard/0.4.2.\n"
                + "APP_ATTACHED y VERSION_OK confirman la carga y versión. defpackage.lps es opcional. Deben instalarse SHORTS_SELECTION_HOOKED y SHORTS_ROUTE_EVENT_HOOKED; HOOK_STATUS debe mostrar shortsSelectionHooks=2 y shortsRouteEventHooks=1 en YouTube 21.50.522.\n"
                + "Al tocar la pestaña Shorts debe aparecer SHORTS_SELECTION_EVENT_SEEN y/o SHORTS_ROUTE_EVENT_SEEN, seguido de BLOCKED_SHORTS_SELECTION o BLOCKED_SHORTS_ROUTE_EVENT.\n\n"
                + "DESACTIVACIÓN\n"
                + "Desactiva el módulo desde LSPosed Manager y fuerza la detención de YouTube.\n\n"
                + "Esta compilación está limitada a YouTube 21.50.522. La ausencia de defpackage.lps ya no detiene la instalación de los hooks alternativos. La compilación no sustituye la prueba real en el dispositivo; verifica SHORTS_SELECTION_EVENT_SEEN y BLOCKED_SHORTS_SELECTION (o BLOCKED_SHORTS_ROUTE_EVENT en el hook de respaldo).");
        content.addView(details);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(content);
        setContentView(scroll);
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
