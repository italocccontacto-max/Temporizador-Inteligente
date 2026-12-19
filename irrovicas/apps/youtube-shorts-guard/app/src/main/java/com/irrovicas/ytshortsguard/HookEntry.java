package com.irrovicas.ytshortsguard;

import android.content.Context;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.os.Bundle;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Map;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * LSPosed hook for YouTube 21.50.522.
 *
 * The decompiled lew.f(auev, Map, long, String) method constructs a
 * navigation descriptor for mwd (ReelWatchFragment), sets
 * reels_fragment_descriptor=true and dispatches that destination.
 *
 * This prototype cancels only that confirmed ReelWatch navigation path
 * when the PlaybackStartDescriptor contains the boea endpoint extension.
 * It is version/signature gated and fail-open on any unexpected condition.
 *
 * Important: this is not yet proof that all Shorts entry routes are covered.
 */
public final class HookEntry implements IXposedHookLoadPackage {
    private static final String TAG = "ShortsGuard";
    private static final String TARGET_PACKAGE = "com.google.android.youtube";
    private static final String TARGET_VERSION = "21.50.522";
    private static final long TARGET_VERSION_CODE = 1561322576L;
    private static final Uri SETTINGS_URI = Uri.parse("content://" + Settings.AUTHORITY);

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

            // Do not hook an ambiguous overload set.
            if (matches != 1 || target == null) {
                log("Expected exactly one lew.f signature, found " + matches + "; hook not installed.");
                return;
            }

            target.setAccessible(true);
            XposedBridge.hookMethod(target, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                @Override
                protected void beforeHookedMethod(MethodHookParam param) {
                    try {
                        Context context = currentApplication();
                        if (context == null || !isExpectedBuild(context)) return;
                        if (!readEnabled(context)) return;
                        if (!hasReelWatchDescriptor(param.args[0], param.thisObject.getClass().getClassLoader())) {
                            return;
                        }
                        log("Blocked ReelWatch navigation via defpackage.lew.f().");
                        param.setResult(null);
                    } catch (Throwable error) {
                        log("Hook check failed; allowing original navigation: " + error);
                    }
                }
            });
            log("Hook installed for expected lew.f signature; runtime version check is deferred until first call.");
        } catch (Throwable error) {
            log("Hook setup failed (fail-open): " + error);
        }
    }

    private static Context currentApplication() {
        try {
            Class<?> activityThread = Class.forName("android.app.ActivityThread");
            Method currentApplication = activityThread.getDeclaredMethod("currentApplication");
            Object app = currentApplication.invoke(null);
            return app instanceof Context ? (Context) app : null;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static boolean isExpectedBuild(Context context) {
        try {
            PackageInfo info = context.getPackageManager().getPackageInfo(TARGET_PACKAGE, 0);
            long code = info.getLongVersionCode();
            return TARGET_VERSION.equals(info.versionName) && code == TARGET_VERSION_CODE;
        } catch (Throwable ignored) {
            return false;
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

    private static boolean hasReelWatchDescriptor(Object playbackStartDescriptor, ClassLoader loader) throws Exception {
        if (playbackStartDescriptor == null) return false;

        // In lew.f(), the bgkc endpoint is read from auevVar.b.
        Field endpointField = findField(playbackStartDescriptor.getClass(), "b");
        Object bgkc = endpointField.get(playbackStartDescriptor);
        if (bgkc == null) return false;

        Class<?> boeaClass = Class.forName("defpackage.boea", false, loader);
        Field extensionField = findField(boeaClass, "b");
        Object extension = extensionField.get(null);
        if (extension == null) return false;

        Method hasExtension = findCompatibleMethod(bgkc.getClass(), "c", extension.getClass());
        Object present = hasExtension.invoke(bgkc, extension);
        return Boolean.TRUE.equals(present);
    }

    private static Method findCompatibleMethod(Class<?> type, String name, Class<?> argumentType) throws Exception {
        Class<?> current = type;
        while (current != null) {
            for (Method method : current.getDeclaredMethods()) {
                if (method.getName().equals(name)
                        && method.getParameterTypes().length == 1
                        && method.getParameterTypes()[0].isAssignableFrom(argumentType)) {
                    method.setAccessible(true);
                    return method;
                }
            }
            current = current.getSuperclass();
        }
        throw new NoSuchMethodException(type.getName() + "." + name + "(" + argumentType.getName() + ")");
    }

    private static Field findField(Class<?> type, String name) throws Exception {
        Class<?> current = type;
        while (current != null) {
            try {
                Field field = current.getDeclaredField(name);
                field.setAccessible(true);
                return field;
            } catch (NoSuchFieldException ignored) {
                current = current.getSuperclass();
            }
        }
        throw new NoSuchFieldException(type.getName() + "." + name);
    }

    private static boolean readEnabled(Context context) {
        try {
            Bundle result = context.getContentResolver().call(SETTINGS_URI, "get_state", null, null);
            return result != null && result.getBoolean("enabled", false);
        } catch (Throwable error) {
            log("Cannot read module setting; fail-open: " + error);
            return false;
        }
    }

    private static void log(String message) {
        XposedBridge.log(TAG + ": " + message);
    }
}
