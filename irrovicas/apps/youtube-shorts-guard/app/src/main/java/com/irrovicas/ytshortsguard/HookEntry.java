package com.irrovicas.ytshortsguard;

import android.app.Application;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;

import java.lang.reflect.Method;
import java.util.concurrent.atomic.AtomicBoolean;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * Route-level Shorts blocker for the analyzed YouTube build 21.50.522.
 *
 * Decompiled evidence from the installed base.apk:
 * - lps.q() returns 6 when YouTube chooses the Shorts-first startup handler;
 *   3 is the normal/default startup handler.
 * - lps.k(Intent, boolean) returns 6 for action open.shorts and 7 for a
 *   /shorts/ data path.
 * - lps.l(Intent) returns 8 when navigation_endpoint contains boea (ReelWatch).
 * - lps.n(Intent, boolean, int) combines direct intent classification and
 *   Shorts eligibility.
 * - lps.s(bxv, ktm) can classify a pane endpoint as ReelWatch (8).
 * - pyy.b(int, agoi, bxix, bxix, boolean) is the final handler dispatcher.
 * - pyy's handler map confirms ID 6 -> pzx (Shorts startup) and ID 3 -> pza
 *   (default route).
 *
 * The module redirects only route IDs 6, 7 and 8 to ID 3 at the classifier and
 * final-dispatch layers. It does not block video playback URLs or shared media
 * hosts, and it does not hook the ReelWatch player itself.
 *
 * Enable/disable using the module switch in LSPosed Manager.
 */
public final class HookEntry implements IXposedHookLoadPackage {
    private static final String TAG = "ShortsGuard/0.2.0";
    private static final String TARGET_PACKAGE = "com.google.android.youtube";
    private static final String TARGET_VERSION = "21.50.522";
    private static final long TARGET_VERSION_CODE = 1561322576L;
    private static final int DEFAULT_ROUTE = 3;

    private static volatile Context appContext;
    private static volatile Boolean supportedBuild;
    private static final AtomicBoolean versionLogWritten = new AtomicBoolean(false);
    private static final AtomicBoolean appAttachHookWritten = new AtomicBoolean(false);
    private static final AtomicBoolean missingContextLogWritten = new AtomicBoolean(false);

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) {
        if (!TARGET_PACKAGE.equals(lpparam.packageName)) return;

        hookApplicationAttach();

        try {
            ClassLoader loader = lpparam.classLoader;
            Class<?> lps = Class.forName("defpackage.lps", false, loader);
            Class<?> pyy = Class.forName("defpackage.pyy", false, loader);

            int installed = 0;
            installed += hookAfterInt(lps, "q", new Class<?>[0], new int[]{6});
            installed += hookAfterInt(lps, "k",
                    new Class<?>[]{Intent.class, boolean.class}, new int[]{6, 7});
            installed += hookAfterInt(lps, "l",
                    new Class<?>[]{Intent.class}, new int[]{8});
            installed += hookAfterInt(lps, "n",
                    new Class<?>[]{Intent.class, boolean.class, int.class}, new int[]{6, 7, 8});

            Class<?> bxv = Class.forName("defpackage.bxv", false, loader);
            Class<?> ktm = Class.forName("defpackage.ktm", false, loader);
            installed += hookAfterInt(lps, "s", new Class<?>[]{bxv, ktm}, new int[]{8});

            installed += hookDispatcher(pyy);

            log("LOAD_OK: lps/pyy resolved with " + loader);
            log("HOOKS_INSTALLED=" + installed
                    + " (q, k, l, n, s and pyy.b dispatcher).");
            if (installed == 0) {
                log("FATAL: no target methods matched in this YouTube process.");
            }
        } catch (Throwable error) {
            log("LOAD_ERROR: could not resolve route classes: " + error);
        }
    }

    private static void hookApplicationAttach() {
        if (!appAttachHookWritten.compareAndSet(false, true)) return;
        try {
            Method attach = Application.class.getDeclaredMethod("attach", Context.class);
            attach.setAccessible(true);
            XposedBridge.hookMethod(attach, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    try {
                        Context context = (Context) param.thisObject;
                        if (context != null && TARGET_PACKAGE.equals(context.getPackageName())) {
                            appContext = context;
                            supportedBuild = null;
                            log("APP_ATTACHED: " + describeBuild(context));
                            isSupportedBuild();
                        }
                    } catch (Throwable error) {
                        log("APP_ATTACH_ERROR: " + error);
                    }
                }
            });
            log("APP_ATTACH_HOOK_INSTALLED");
        } catch (Throwable error) {
            log("APP_ATTACH_HOOK_ERROR: " + error);
        }
    }

    private static int hookAfterInt(
            Class<?> targetClass,
            String methodName,
            Class<?>[] expectedParameters,
            int[] blockedIds) {
        int count = 0;
        for (Method method : targetClass.getDeclaredMethods()) {
            if (!method.getName().equals(methodName)
                    || method.getReturnType() != int.class
                    || !sameParameters(method.getParameterTypes(), expectedParameters)) {
                continue;
            }

            try {
                method.setAccessible(true);
                XposedBridge.hookMethod(method, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (!isSupportedBuild()) return;
                        Object value = param.getResult();
                        if (!(value instanceof Integer)) return;

                        int original = (Integer) value;
                        if (contains(blockedIds, original)) {
                            param.setResult(DEFAULT_ROUTE);
                            log("BLOCKED: " + methodName + " returned " + original
                                    + "; redirected to default route " + DEFAULT_ROUTE + ".");
                        }
                    }
                });
                count++;
                log("HOOKED: " + targetClass.getName() + "." + methodName);
            } catch (Throwable error) {
                log("HOOK_ERROR: " + targetClass.getName() + "." + methodName + ": " + error);
            }
        }

        if (count == 0) {
            log("NOT_FOUND: " + targetClass.getName() + "." + methodName
                    + parameterList(expectedParameters));
        }
        return count;
    }

    private static int hookDispatcher(Class<?> pyyClass) {
        int count = 0;
        for (Method method : pyyClass.getDeclaredMethods()) {
            Class<?>[] p = method.getParameterTypes();
            if (!method.getName().equals("b")
                    || method.getReturnType() != void.class
                    || p.length != 5
                    || p[0] != int.class
                    || !p[1].getName().equals("defpackage.agoi")
                    || !p[2].getName().equals("defpackage.bxix")
                    || !p[3].getName().equals("defpackage.bxix")
                    || p[4] != boolean.class) {
                continue;
            }

            try {
                method.setAccessible(true);
                XposedBridge.hookMethod(method, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                    @Override
                    protected void beforeHookedMethod(MethodHookParam param) {
                        if (!isSupportedBuild()) return;
                        int original = (Integer) param.args[0];
                        if (isBlockedRoute(original)) {
                            param.args[0] = DEFAULT_ROUTE;
                            log("BLOCKED_DISPATCH: pyy.b received " + original
                                    + "; selected default handler ID " + DEFAULT_ROUTE + ".");
                        }
                    }
                });
                count++;
                log("HOOKED: pyy.b(int, agoi, bxix, bxix, boolean)");
            } catch (Throwable error) {
                log("DISPATCH_HOOK_ERROR: " + error);
            }
        }

        if (count == 0) log("NOT_FOUND: pyy.b dispatcher signature");
        return count;
    }

    private static boolean sameParameters(Class<?>[] actual, Class<?>[] expected) {
        if (actual.length != expected.length) return false;
        for (int i = 0; i < actual.length; i++) {
            if (actual[i] != expected[i]) return false;
        }
        return true;
    }

    private static boolean contains(int[] values, int value) {
        for (int candidate : values) {
            if (candidate == value) return true;
        }
        return false;
    }

    private static boolean isBlockedRoute(int routeId) {
        return routeId == 6 || routeId == 7 || routeId == 8;
    }

    private static boolean isSupportedBuild() {
        Boolean cached = supportedBuild;
        if (cached != null) return cached;

        Context context = appContext;
        if (context == null) {
            context = currentApplication();
            if (context != null && TARGET_PACKAGE.equals(context.getPackageName())) {
                appContext = context;
            }
        }

        if (context == null) {
            if (missingContextLogWritten.compareAndSet(false, true)) {
                log("VERSION_PENDING: Application context is not available yet.");
            }
            return false;
        }

        try {
            PackageInfo info = context.getPackageManager().getPackageInfo(TARGET_PACKAGE, 0);
            boolean matches = TARGET_VERSION.equals(info.versionName)
                    && info.getLongVersionCode() == TARGET_VERSION_CODE;
            supportedBuild = matches;
            if (versionLogWritten.compareAndSet(false, true)) {
                log((matches ? "VERSION_OK: " : "VERSION_MISMATCH: ")
                        + info.versionName + " / " + info.getLongVersionCode());
            }
            return matches;
        } catch (Throwable error) {
            log("VERSION_CHECK_ERROR: " + error);
            return false;
        }
    }

    private static String describeBuild(Context context) {
        try {
            PackageInfo info = context.getPackageManager().getPackageInfo(TARGET_PACKAGE, 0);
            return info.versionName + " / " + info.getLongVersionCode();
        } catch (Throwable error) {
            return "unknown (" + error + ")";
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

    private static String parameterList(Class<?>[] parameters) {
        StringBuilder result = new StringBuilder("(");
        for (int i = 0; i < parameters.length; i++) {
            if (i > 0) result.append(", ");
            result.append(parameters[i].getName());
        }
        return result.append(")").toString();
    }

    private static void log(String message) {
        XposedBridge.log(TAG + ": " + message);
    }
}
