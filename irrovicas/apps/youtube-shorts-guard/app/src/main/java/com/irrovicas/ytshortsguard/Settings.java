package com.irrovicas.ytshortsguard;

import android.content.Context;
import android.content.SharedPreferences;

final class Settings {
    static final String PREFS = "shorts_guard_settings";
    static final String KEY_ENABLED = "enabled";
    static final String ACTION_ENABLE = "com.irrovicas.ytshortsguard.action.ENABLE";
    static final String ACTION_DISABLE = "com.irrovicas.ytshortsguard.action.DISABLE";
    static final String ACTION_TOGGLE = "com.irrovicas.ytshortsguard.action.TOGGLE";
    static final String AUTHORITY = "com.irrovicas.ytshortsguard.settings";
    static final String PROVIDER_METHOD = "get_state";

    private Settings() {}

    static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static boolean isEnabled(Context context) {
        return prefs(context).getBoolean(KEY_ENABLED, true);
    }

    static void setEnabled(Context context, boolean enabled) {
        prefs(context).edit().putBoolean(KEY_ENABLED, enabled).apply();
    }
}
