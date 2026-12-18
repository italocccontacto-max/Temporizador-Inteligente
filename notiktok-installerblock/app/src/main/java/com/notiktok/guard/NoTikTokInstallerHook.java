package com.notiktok.guard;

import android.content.pm.Signature;
import android.util.Log;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * Android 15 Package Manager interceptor.
 *
 * Scope this module to Android System (package name "android").
 * It rejects matching app IDs during createSession() when provided by the installer,
 * then checks the parsed APK package and signer before PackageInstallerSession continues.
 * A root user can still disable or remove LSPosed; this is not a tamper-proof policy.
 */
public final class NoTikTokInstallerHook implements IXposedHookLoadPackage {
    private static final String TAG = "NoTikTokInstallerHook";
    private static final String SERVICE_CLASS =
            "com.android.server.pm.PackageInstallerService";
    private static final String SESSION_CLASS =
            "com.android.server.pm.PackageInstallerSession";
    private static final String PM_EXCEPTION_CLASS =
            "com.android.server.pm.PackageManagerException";
    private static final int INSTALL_FAILED_ABORTED = -115;

    private static final Set<String> BLOCKED_PACKAGE_IDS = new HashSet<>(Arrays.asList(
            "com.zhiliaoapp.musically",
            "com.ss.android.ugc.trill",
            "com.zhiliaoapp.musically.go",
            "com.ss.android.ugc.tiktok.lite",
            "com.ss.android.ugc.trill.go"
    ));

    // SHA-256 of DER signing certificates observed on official TikTok and TikTok Lite APKs.
    private static final Set<String> BLOCKED_SIGNER_SHA256 = new HashSet<>(Arrays.asList(
            "9041803e91bcb814b4b4399fb5c85a91640b755e5e8ba76813814bf4cf2ab5ba",
            "d7811ec4166fea6cc720ba66699dc84b584ac9e6986613a76d4e43d8cbe32b27"
    ));

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) {
        if (!"android".equals(lpparam.packageName)) {
            return;
        }

        int early = hookCreateSession(lpparam.classLoader);
        int parsed = hookParsedApk(lpparam.classLoader);
        if (early > 0 && parsed > 0) {
            logInfo("Active in system_server; createSession=" + early
                    + ", parsed-APK=" + parsed);
        } else {
            logError("INCOMPLETE: createSession=" + early + ", parsed-APK=" + parsed
                    + ". Check Android/OEM framework compatibility.");
        }
    }

    /**
     * Early rejection: Play Store/other installers often set SessionParams.appPackageName
     * before APK bytes are transferred.
     */
    private int hookCreateSession(ClassLoader loader) {
        try {
            Class<?> service = Class.forName(SERVICE_CLASS, false, loader);
            Set<XC_MethodHook.Unhook> hooks =
                    XposedBridge.hookAllMethods(service, "createSession", new XC_MethodHook() {
                @Override
                protected void beforeHookedMethod(MethodHookParam param) {
                    try {
                        for (Object arg : param.args) {
                            if (arg == null
                                    || !arg.getClass().getName().endsWith("SessionParams")) {
                                continue;
                            }
                            String target = readStringFieldOrGetter(arg, "appPackageName");
                            if (isBlockedPackage(target)) {
                                param.setThrowable(new SecurityException(
                                        "Rejected by NoTikTok Guard: " + target));
                                logWarn("Rejected createSession for " + target);
                                return;
                            }
                        }
                    } catch (Throwable t) {
                        logError("Could not inspect createSession arguments", t);
                    }
                }
            });
            return hooks == null ? 0 : hooks.size();
        } catch (Throwable t) {
            logError("Unable to hook PackageInstallerService.createSession", t);
            return 0;
        }
    }

    /**
     * Android 15 AOSP calls parseApkAndExtractNativeLibraries() from the session
     * verification path. At this point mPackageName and mSigningDetails are populated.
     * Throwing PackageManagerException here makes the staged session fail before install.
     */
    private int hookParsedApk(ClassLoader loader) {
        try {
            Class<?> session = Class.forName(SESSION_CLASS, false, loader);
            Set<XC_MethodHook.Unhook> hooks = XposedBridge.hookAllMethods(
                    session, "parseApkAndExtractNativeLibraries", new XC_MethodHook() {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    if (param.hasThrowable()) {
                        return;
                    }
                    try {
                        Object rawName = readField(param.thisObject, "mPackageName");
                        String packageName = rawName == null ? null : String.valueOf(rawName);
                        Object signingDetails = readField(param.thisObject, "mSigningDetails");
                        String signer = findMatchingSigner(signingDetails);

                        boolean nameMatch = isBlockedPackage(packageName);
                        boolean signerMatch = signer != null;
                        if (!nameMatch && !signerMatch) {
                            return;
                        }

                        String reason = signerMatch
                                ? "TikTok signer certificate " + signer
                                : "TikTok package ID " + packageName;
                        Throwable failure = newPackageManagerException(loader, reason);
                        if (failure == null) {
                            logError("Identity matched but PackageManagerException could not "
                                    + "be constructed; no arbitrary exception was injected.");
                            return;
                        }
                        param.setThrowable(failure);
                        logWarn("Rejected parsed APK before installation: " + reason);
                    } catch (Throwable t) {
                        logError("Could not inspect staged APK identity", t);
                    }
                }
            });
            return hooks == null ? 0 : hooks.size();
        } catch (Throwable t) {
            logError("Unable to hook parseApkAndExtractNativeLibraries", t);
            return 0;
        }
    }

    private static boolean isBlockedPackage(String pkg) {
        if (pkg == null || pkg.isEmpty()) {
            return false;
        }
        String p = pkg.toLowerCase(Locale.ROOT);
        return BLOCKED_PACKAGE_IDS.contains(p)
                || p.contains("tiktok")
                || p.contains("musically")
                || p.equals("com.ss.android.ugc.trill")
                || p.endsWith(".ugc.trill")
                || p.endsWith(".ugc.trill.go");
    }

    private static String findMatchingSigner(Object details) {
        if (details == null) {
            return null;
        }
        List<Signature> signatures = new ArrayList<>();
        collectSignatureArray(details, "getSignatures", signatures);
        collectSignatureArray(details, "getPastSigningCertificates", signatures);
        collectSignatureField(details, "signatures", signatures);
        collectSignatureField(details, "mSignatures", signatures);

        for (Signature signature : signatures) {
            if (signature == null) {
                continue;
            }
            try {
                String digest = sha256(signature.toByteArray());
                if (BLOCKED_SIGNER_SHA256.contains(digest)) {
                    return digest;
                }
            } catch (Throwable t) {
                logError("Could not hash APK signing certificate", t);
            }
        }
        return null;
    }

    private static void collectSignatureArray(
            Object target, String methodName, List<Signature> output) {
        try {
            Method method = findMethod(target.getClass(), methodName);
            if (method == null) {
                return;
            }
            method.setAccessible(true);
            Object value = method.invoke(target);
            if (value instanceof Signature[]) {
                output.addAll(Arrays.asList((Signature[]) value));
            }
        } catch (Throwable ignored) {
            // Optional compatibility method; Android releases differ in SigningDetails.
        }
    }

    private static void collectSignatureField(
            Object target, String fieldName, List<Signature> output) {
        try {
            Object value = readField(target, fieldName);
            if (value instanceof Signature[]) {
                output.addAll(Arrays.asList((Signature[]) value));
            }
        } catch (Throwable ignored) {
            // Optional compatibility field.
        }
    }

    private static String sha256(byte[] value) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(value);
        StringBuilder result = new StringBuilder(digest.length * 2);
        for (byte b : digest) {
            result.append(String.format(Locale.ROOT, "%02x", b & 0xff));
        }
        return result.toString();
    }

    private static Throwable newPackageManagerException(ClassLoader loader, String message) {
        try {
            Class<?> type = Class.forName(PM_EXCEPTION_CLASS, false, loader);
            for (Constructor<?> ctor : type.getDeclaredConstructors()) {
                Class<?>[] p = ctor.getParameterTypes();
                if (p.length == 2 && p[0] == int.class && p[1] == String.class) {
                    ctor.setAccessible(true);
                    return (Throwable) ctor.newInstance(INSTALL_FAILED_ABORTED, message);
                }
            }
        } catch (Throwable t) {
            logError("Could not construct PackageManagerException", t);
        }
        return null;
    }

    private static Object readField(Object target, String name) throws Exception {
        if (target == null) {
            throw new IllegalArgumentException("Target is null");
        }
        try {
            return XposedHelpers.getObjectField(target, name);
        } catch (Throwable ignored) {
            Class<?> current = target.getClass();
            while (current != null) {
                try {
                    Field f = current.getDeclaredField(name);
                    f.setAccessible(true);
                    return f.get(target);
                } catch (NoSuchFieldException missing) {
                    current = current.getSuperclass();
                }
            }
            throw new NoSuchFieldException(name);
        }
    }

    private static String readStringFieldOrGetter(Object target, String name) {
        try {
            Object value = readField(target, name);
            return value == null ? null : String.valueOf(value);
        } catch (Throwable ignored) {
            try {
                Method getter = findMethod(target.getClass(),
                        "get" + Character.toUpperCase(name.charAt(0)) + name.substring(1));
                if (getter == null) {
                    return null;
                }
                getter.setAccessible(true);
                Object value = getter.invoke(target);
                return value == null ? null : String.valueOf(value);
            } catch (Throwable ignoredAgain) {
                return null;
            }
        }
    }

    private static Method findMethod(Class<?> type, String name) {
        for (Class<?> current = type; current != null; current = current.getSuperclass()) {
            for (Method method : current.getDeclaredMethods()) {
                if (name.equals(method.getName())) {
                    return method;
                }
            }
        }
        return null;
    }

    private static void logInfo(String message) {
        Log.i(TAG, message);
        XposedBridge.log(TAG + ": " + message);
    }

    private static void logWarn(String message) {
        Log.w(TAG, message);
        XposedBridge.log(TAG + ": " + message);
    }

    private static void logError(String message) {
        Log.e(TAG, message);
        XposedBridge.log(TAG + ": ERROR: " + message);
    }

    private static void logError(String message, Throwable error) {
        Log.e(TAG, message, error);
        XposedBridge.log(TAG + ": ERROR: " + message + " — " + error);
    }
}
