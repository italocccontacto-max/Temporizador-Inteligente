package com.irrovicas.ytshortsguard;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Explicit broadcast bridge used by Tasker and the Termux helper. */
public final class ControlReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null || intent.getAction() == null) return;
        switch (intent.getAction()) {
            case Settings.ACTION_ENABLE:
                Settings.setEnabled(context, true);
                break;
            case Settings.ACTION_DISABLE:
                Settings.setEnabled(context, false);
                break;
            case Settings.ACTION_TOGGLE:
                Settings.setEnabled(context, !Settings.isEnabled(context));
                break;
            default:
                break;
        }
    }
}
