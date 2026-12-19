package com.irrovicas.ytshortsguard;

import android.content.Context;
import android.content.pm.PackageInfo;

import java.lang.reflect.Method;
import java.util.Map;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * Narrow LSPosed hook for YouTube 21.50.522 / 1561322576.
 *
 * Decompiled evidence:
 *  - defpackage.lew is the only recovered concrete subclass of avgx.
 *  - Its f(auev, Map, long, String) implementation unconditionally builds
 *    ksx.c(mwd.class, ...), sets reels_fragment_descriptor=true, and
 *    dispatches that destination.
 *
 * This build cancels that exact navigation method. It deliberately avoids
 * checking internal protobuf extensions or a cross-process settings provider:
 * both were unnecessary and could fail-open before the navigation was blocked.
 *
 * Disable/enable the module using the master switch in LSPosed Manager.
 */
public final class HookEntry implements IXposedHookLoadPackage {
    private static final String TAG = "ShortsGuard";
    private static final String TARGET_PACKAGE = "com.google.android.youtube";
    private static final String TARGET_VERSION = "21.50.522";
    private static final long TARGET_VERSION_CODE = 1561322576L;

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) {
        if (!TARGET_PACKAGE.equals(lpparam.packageName)) return;

        try {
            Class<?> lewClass = Class.forName("defpackage.lew", false, lpparam.classLoader);
            Method target = null;
            int matches = 0;

            for (Method method : lewClass.getDeclaredMethods()) {
                if (isTargetMethod(method)) {
                    target = method;
                    matches++;
                }
            }

            if (matches != 1 || target == null) {
                log("FAIL: expected one lew.f(auev, Map, long, String); found " + matches);
                return;
            }

            target.setAccessible(true);
            XposedBridge.hookMethod(target, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                @Override
                protected void beforeHookedMethod(MethodHookParam param) {
                    Context context = currentApplication();
                    if (context == null) {
                        log("FAIL-OPEN: Application context unavailable at lew.f invocation.");
                        return;
                    }

                    if (!isExpectedBuild(context)) {
                        log("FAIL-OPEN: YouTube version does not match " + TARGET_VERSION
                                + " / " + TARGET_VERSION_CODE);
                        return;
                    }

                    log("BLOCKED: cancelled ReelWatch destination mwd via lew.f().");
                    param.setResult(null);
                }
            });

            log("INSTALLED: hooked defpackage.lew.f(auev, Map, long, String) in YouTube process.");
        } catch (Throwable error) {
            log("FAIL: hook installation error: " + error);
        }
    }

    private static boolean isTargetMethod(Method method) {
        Class<?>[] p = method.getParameterTypes();
        return method.getName().equals("f")
                && p.length == 4
                && p[0].getName().equals("defpackage.auev")
                && Map.class.isAssignableFrom(p[1])
                && p[2] == long.class
                && p[3] == String.class
                && method.getReturnType() == void.class;
    }

    private static Context currentApplication() {
        try {
            Class<?> activityThread = Class.forName("android.app.ActivityThread");
            Method currentApplication = activityThread.getDeclaredMethod("currentApplication");
            Object app = currentApplication.invoke(null);
            return app instanceof Context ? (Context) app : null;
        } catch (Throwable error) {
            log("Could not obtain Application context: " + error);
            return null;
        }
    }

    private static boolean isExpectedBuild(Context context) {
        try {
            PackageInfo info = context.getPackageManager().getPackageInfo(TARGET_PACKAGE, 0);
            return TARGET_VERSION.equals(info.versionName)
                    && info.getLongVersionCode() == TARGET_VERSION_CODE;
        } catch (Throwable error) {
            log("Could not verify YouTube version: " + error);
            return false;
        }
    }

    private static void log(String message) {
        XposedBridge.log(TAG + ": " + message);
    }
}
