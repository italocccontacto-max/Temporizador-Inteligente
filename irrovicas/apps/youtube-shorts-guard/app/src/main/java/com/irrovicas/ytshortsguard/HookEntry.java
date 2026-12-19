package com.irrovicas.ytshortsguard;

import android.app.Application;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.os.Handler;
import android.os.Looper;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * YouTube Shorts Guard 0.3.0.
 *
 * Important lifecycle fix:
 * The 0.2.0 logs showed LOAD_ERROR before APP_ATTACHED. That build attempted
 * to resolve YouTube's app classes too early. This version installs all
 * YouTube hooks only after Application.attach(Context) has completed, using
 * the actual Application/context classloaders as well as the LSPosed loader.
 *
 * The uploaded reverse-engineering output identifies lps in base.apk and
 * documents:
 *   lps.q() -> startup handler 6 for Shorts, 3 for default
 *   lps.k(Intent, boolean) -> 6 for open.shorts, 7 for /shorts/
 *   lps.l(Intent) -> 8 for ReelWatch endpoint
 *   lps.n(Intent, boolean, int) -> combined launch classifier
 *   lps.s(bxv, ktm) -> pane/ReelWatch classification
 *   pyy.b(int, agoi, bxix, bxix, boolean) -> final handler dispatch
 *   handler 6 -> pzx (Shorts), handler 3 -> pza (default)
 *
 * Only YouTube 21.50.522 / 1561322576 is modified.
 */
public final class HookEntry implements IXposedHookLoadPackage {
    private static final String TAG = "ShortsGuard/0.4.2";
    private static final String TARGET_PACKAGE = "com.google.android.youtube";
    private static final String TARGET_VERSION = "21.50.522";
    private static final long TARGET_VERSION_CODE = 1561322576L;
    private static final int DEFAULT_ROUTE = 3;

    private static final AtomicBoolean ATTACH_HOOK_INSTALLED = new AtomicBoolean(false);
    private static final AtomicBoolean ROUTE_HOOKS_INSTALLING = new AtomicBoolean(false);
    private static volatile Context appContext;
    private static volatile boolean supportedBuild;

    private XC_LoadPackage.LoadPackageParam loadPackageParam;

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) {
        if (!TARGET_PACKAGE.equals(lpparam.packageName)) return;
        loadPackageParam = lpparam;

        log("LOAD_PACKAGE: received; class resolution deferred until Application.attach().");
        installApplicationAttachHook(lpparam);
    }

    private void installApplicationAttachHook(XC_LoadPackage.LoadPackageParam lpparam) {
        if (!ATTACH_HOOK_INSTALLED.compareAndSet(false, true)) return;

        try {
            Method attach = Application.class.getDeclaredMethod("attach", Context.class);
            attach.setAccessible(true);

            XposedBridge.hookMethod(attach, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    try {
                        Application application = (Application) param.thisObject;
                        Context context = (Context) param.args[0];
                        if (application == null || context == null
                                || !TARGET_PACKAGE.equals(context.getPackageName())) {
                            return;
                        }

                        appContext = application;
                        supportedBuild = verifyTargetBuild(context);
                        log("APP_ATTACHED: " + buildDescription(context));
                        if (!supportedBuild) {
                            log("VERSION_MISMATCH: hooks will not be installed.");
                            return;
                        }

                        log("VERSION_OK: " + buildDescription(context));
                        // Do not resolve obfuscated YouTube classes from handleLoadPackage.
                        // Wait until Application.attach has returned and the app loader is live.
                        new Handler(Looper.getMainLooper()).postDelayed(
                                () -> installRouteHooks(application, context, lpparam),
                                900L
                        );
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

    private static void installRouteHooks(
            Application application,
            Context context,
            XC_LoadPackage.LoadPackageParam lpparam) {
        if (!ROUTE_HOOKS_INSTALLING.compareAndSet(false, true)) return;

        log("ROUTE_HOOK_INSTALL_START: after Application.attach; appLoader="
                + describeLoader(application.getClassLoader())
                + "; contextLoader=" + describeLoader(context.getClassLoader())
                + "; lsposedLoader=" + describeLoader(lpparam.classLoader));

        ClassLoader appLoader = application.getClassLoader();
        ClassLoader contextLoader = context.getClassLoader();
        ClassLoader threadLoader = Thread.currentThread().getContextClassLoader();

        // Treat each hook family independently. lps is not required for the
        // newer Shorts tab-selection hooks; failure to resolve it must never
        // short-circuit selector discovery.
        Class<?> lpsClass = resolveClass(
                "defpackage.lps",
                appLoader,
                contextLoader,
                lpparam.classLoader,
                threadLoader
        );

        int hooks = 0;
        ClassLoader targetLoader = appLoader;
        if (lpsClass == null) {
            log("OPTIONAL_CLASS_MISSING: defpackage.lps; continuing with selector and route-event hooks.");
        } else {
            targetLoader = lpsClass.getClassLoader() != null
                    ? lpsClass.getClassLoader() : appLoader;
            log("CLASS_RESOLVED: " + lpsClass.getName()
                    + " via " + describeLoader(targetLoader));

            hooks += hookAfterInt(lpsClass, "q", new Class<?>[0], new int[]{6});
            hooks += hookAfterInt(lpsClass, "k",
                    new Class<?>[]{Intent.class, boolean.class}, new int[]{6, 7});
            hooks += hookAfterInt(lpsClass, "l",
                    new Class<?>[]{Intent.class}, new int[]{8});
            hooks += hookAfterInt(lpsClass, "n",
                    new Class<?>[]{Intent.class, boolean.class, int.class}, new int[]{6, 7, 8});

            try {
                Class<?> bxv = Class.forName("defpackage.bxv", false, targetLoader);
                Class<?> ktm = Class.forName("defpackage.ktm", false, targetLoader);
                hooks += hookAfterInt(lpsClass, "s", new Class<?>[]{bxv, ktm}, new int[]{8});
            } catch (Throwable error) {
                log("OPTIONAL_CLASS_MISSING: bxv/ktm for lps.s: " + error);
            }
        }

        // The dispatcher is another independent fallback and may exist even
        // when the old route-classifier (lps) is absent.
        Class<?> pyyClass = resolveClass("defpackage.pyy",
                appLoader, contextLoader, lpparam.classLoader,
                targetLoader, threadLoader);
        int dispatchHooks = pyyClass == null ? 0 : hookDispatcher(pyyClass);

        // The APK's navigation-selection callback constructs FEshorts for
        // SHORTS_TARGETED / RESUME_TO_SHORTS before forwarding to njc.g().
        // Intercept at that earlier boundary, before YouTube processes the route.
        int selectionHooks = hookShortsTabSelection(
                application.getClassLoader(),
                context.getClassLoader(),
                lpparam.classLoader,
                targetLoader
        );
        // Install both protection layers. In YouTube 21.50.522,
        // slc.c(bgkc, bgkc, agnp) forwards its event to njc.g(agnp, bgkc).
        // Keep njc.g active even when slc.b/slc.c hooks are installed.
        int routeEventHooks = hookShortsRouteEvent(
                application.getClassLoader(),
                context.getClassLoader(),
                lpparam.classLoader,
                targetLoader
        );

        log("HOOK_STATUS: lpsHooks=" + hooks
                + " dispatcherHooks=" + dispatchHooks
                + " shortsSelectionHooks=" + selectionHooks
                + " shortsRouteEventHooks=" + routeEventHooks);
        if (hooks == 0 && dispatchHooks == 0
                && selectionHooks == 0 && routeEventHooks == 0) {
            log("FATAL: no Shorts interception methods were installed.");
        } else {
            log("INSTALL_COMPLETE: Shorts route interception active for this process.");
        }
    }

    private static int hookShortsTabSelection(ClassLoader... loaders) {
        Class<?> selectorClass = resolveClass("defpackage.slc", loaders);
        if (selectorClass == null) selectorClass = resolveClass("slc", loaders);
        if (selectorClass == null) {
            log("SHORTS_SELECTOR_CLASS_MISSING: tried defpackage.slc and slc.");
            return 0;
        }

        final Class<?> resolvedSelectorClass = selectorClass;
        log("SHORTS_SELECTOR_CLASS_RESOLVED: " + resolvedSelectorClass.getName()
                + " via " + describeLoader(resolvedSelectorClass.getClassLoader()));
        int count = 0;

        for (Method method : resolvedSelectorClass.getDeclaredMethods()) {
            Class<?>[] p = method.getParameterTypes();
            final int eventIndex;
            final boolean signatureMatches;

            // Confirmed in YouTube 21.50.522 DEX:
            // slc.b(bgkc, agnp) and slc.c(bgkc, bgkc, agnp).
            if (method.getName().equals("b")
                    && method.getReturnType() == void.class
                    && p.length == 2
                    && "bgkc".equals(simpleName(p[0]))
                    && "agnp".equals(simpleName(p[1]))) {
                eventIndex = 1;
                signatureMatches = true;
            } else if (method.getName().equals("c")
                    && method.getReturnType() == void.class
                    && p.length == 3
                    && "bgkc".equals(simpleName(p[0]))
                    && "bgkc".equals(simpleName(p[1]))
                    && "agnp".equals(simpleName(p[2]))) {
                eventIndex = 2;
                signatureMatches = true;
            } else {
                signatureMatches = false;
                eventIndex = -1;
            }

            if (!signatureMatches) continue;

            try {
                method.setAccessible(true);
                XposedBridge.hookMethod(method, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                    @Override
                    protected void beforeHookedMethod(MethodHookParam param) {
                        if (!supportedBuild || param.args == null
                                || param.args.length <= eventIndex) return;

                        Object event = param.args[eventIndex];
                        if (!(event instanceof Enum<?>)) {
                            log("SHORTS_SELECTION_EVENT_UNEXPECTED_TYPE: "
                                    + method.getName() + " type="
                                    + (event == null ? "null" : event.getClass().getName()));
                            return;
                        }

                        String eventName = ((Enum<?>) event).name();
                        log("SHORTS_SELECTION_EVENT_SEEN: " + resolvedSelectorClass.getName()
                                + "." + method.getName() + " event=" + eventName);
                        if ("SHORTS_TARGETED".equals(eventName)
                                || "RESUME_TO_SHORTS".equals(eventName)) {
                            param.setResult(null);
                            log("BLOCKED_SHORTS_SELECTION: " + resolvedSelectorClass.getName()
                                    + "." + method.getName() + " event=" + eventName);
                        }
                    }
                });
                count++;
                log("SHORTS_SELECTION_HOOKED: " + resolvedSelectorClass.getName()
                        + "." + method.getName() + parameterList(p));
            } catch (Throwable error) {
                log("SHORTS_SELECTION_HOOK_ERROR: " + method.getName() + ": " + error);
            }
        }

        if (count == 0) log("SHORTS_SELECTION_METHOD_NOT_FOUND: slc.b/c");
        return count;
    }

    private static int hookShortsRouteEvent(ClassLoader... loaders) {
        Class<?> routeClass = resolveClass("defpackage.njc", loaders);
        if (routeClass == null) routeClass = resolveClass("njc", loaders);
        if (routeClass == null) {
            log("SHORTS_ROUTE_EVENT_CLASS_MISSING: tried defpackage.njc and njc.");
            return 0;
        }

        final Class<?> resolvedRouteClass = routeClass;
        int count = 0;
        for (Method method : resolvedRouteClass.getDeclaredMethods()) {
            Class<?>[] p = method.getParameterTypes();
            if (!method.getName().equals("g")
                    || method.getReturnType() != void.class
                    || p.length != 2
                    || !"agnp".equals(simpleName(p[0]))
                    || !"bgkc".equals(simpleName(p[1]))) {
                continue;
            }

            try {
                method.setAccessible(true);
                XposedBridge.hookMethod(method, new XC_MethodHook(XC_MethodHook.PRIORITY_HIGHEST) {
                    @Override
                    protected void beforeHookedMethod(MethodHookParam param) {
                        if (!supportedBuild || param.args == null || param.args.length == 0) return;
                        Object event = param.args[0];
                        if (!(event instanceof Enum<?>)) return;

                        String eventName = ((Enum<?>) event).name();
                        log("SHORTS_ROUTE_EVENT_SEEN: " + resolvedRouteClass.getName()
                                + ".g event=" + eventName);
                        if ("SHORTS_TARGETED".equals(eventName)
                                || "RESUME_TO_SHORTS".equals(eventName)) {
                            param.setResult(null);
                            log("BLOCKED_SHORTS_ROUTE_EVENT: " + resolvedRouteClass.getName()
                                    + ".g event=" + eventName);
                        }
                    }
                });
                count++;
                log("SHORTS_ROUTE_EVENT_HOOKED: " + resolvedRouteClass.getName()
                        + ".g" + parameterList(p));
            } catch (Throwable error) {
                log("SHORTS_ROUTE_EVENT_HOOK_ERROR: " + error);
            }
        }

        if (count == 0) log("SHORTS_ROUTE_EVENT_METHOD_NOT_FOUND: njc.g");
        return count;
    }

    private static String simpleName(Class<?> type) {
        String name = type.getName();
        int separator = name.lastIndexOf('.');
        return separator >= 0 ? name.substring(separator + 1) : name;
    }

    private static Class<?> resolveClass(String name, ClassLoader... loaders) {
        List<ClassLoader> tried = new ArrayList<>();
        for (ClassLoader loader : loaders) {
            if (loader == null || containsIdentity(tried, loader)) continue;
            tried.add(loader);
            try {
                Class<?> result = Class.forName(name, false, loader);
                log("RESOLVE_OK: " + name + " loader=" + describeLoader(loader));
                return result;
            } catch (Throwable error) {
                log("RESOLVE_MISS: " + name + " loader=" + describeLoader(loader)
                        + " error=" + error.getClass().getSimpleName());
            }
        }
        return null;
    }

    private static boolean containsIdentity(List<ClassLoader> values, ClassLoader target) {
        for (ClassLoader value : values) {
            if (value == target) return true;
        }
        return false;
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
                        if (!supportedBuild) return;
                        Object value = param.getResult();
                        if (!(value instanceof Integer)) return;

                        int original = (Integer) value;
                        if (contains(blockedIds, original)) {
                            param.setResult(DEFAULT_ROUTE);
                            log("BLOCKED_ROUTE: lps." + methodName + " " + original
                                    + " -> " + DEFAULT_ROUTE);
                        }
                    }
                });
                count++;
                log("HOOKED: lps." + methodName + parameterList(expectedParameters));
            } catch (Throwable error) {
                log("HOOK_ERROR: lps." + methodName + ": " + error);
            }
        }

        if (count == 0) {
            log("METHOD_NOT_FOUND: lps." + methodName + parameterList(expectedParameters));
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
                        if (!supportedBuild) return;
                        int original = (Integer) param.args[0];
                        if (original == 6 || original == 7 || original == 8) {
                            param.args[0] = DEFAULT_ROUTE;
                            log("BLOCKED_DISPATCH: pyy.b " + original + " -> " + DEFAULT_ROUTE);
                        }
                    }
                });
                count++;
                log("HOOKED: pyy.b(int, agoi, bxix, bxix, boolean)");
            } catch (Throwable error) {
                log("DISPATCH_HOOK_ERROR: " + error);
            }
        }

        if (count == 0) log("DISPATCH_METHOD_NOT_FOUND: pyy.b");
        return count;
    }

    private static boolean verifyTargetBuild(Context context) {
        try {
            PackageInfo info = context.getPackageManager().getPackageInfo(TARGET_PACKAGE, 0);
            return TARGET_VERSION.equals(info.versionName)
                    && info.getLongVersionCode() == TARGET_VERSION_CODE;
        } catch (Throwable error) {
            log("VERSION_CHECK_ERROR: " + error);
            return false;
        }
    }

    private static String buildDescription(Context context) {
        try {
            PackageInfo info = context.getPackageManager().getPackageInfo(TARGET_PACKAGE, 0);
            return info.versionName + " / " + info.getLongVersionCode();
        } catch (Throwable error) {
            return "unknown (" + error + ")";
        }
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

    private static String parameterList(Class<?>[] parameters) {
        StringBuilder result = new StringBuilder("(");
        for (int i = 0; i < parameters.length; i++) {
            if (i > 0) result.append(", ");
            result.append(parameters[i].getName());
        }
        return result.append(")").toString();
    }

    private static String describeLoader(ClassLoader loader) {
        if (loader == null) return "null";
        return loader.getClass().getName() + "@"
                + Integer.toHexString(System.identityHashCode(loader));
    }

    private static void log(String message) {
        XposedBridge.log(TAG + ": " + message);
    }
}
