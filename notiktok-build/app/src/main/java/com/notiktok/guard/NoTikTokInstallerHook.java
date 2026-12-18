package com.notiktok.guard;

import android.content.pm.Signature;
import android.util.Log;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

/**
 * LSPosed companion. Scope this module to Android System (package "android").
 * It uses exact package IDs and known signer-certificate fingerprints.
 * Framework internals are OEM/version-sensitive: hook installation is reported
 * with explicit overload counts and is never presented as successful when zero
 * matching methods were found.
 */
public final class NoTikTokInstallerHook implements IXposedHookLoadPackage {
    private static final String TAG = "NoTikTokGuard";
    private static final String VERSION = "2.3.1-diagnostic";
    private static final String SELF_PACKAGE = "com.guard.noblocks";
    private static final String LEGACY_SELF_PACKAGE = "com.notiktok.guard";

    private static final Set<String> BLOCKED_PACKAGE_IDS = Collections.unmodifiableSet(
            new LinkedHashSet<>(Arrays.asList(
                    "com.zhiliaoapp.musically",
                    "com.ss.android.ugc.trill",
                    "com.zhiliaoapp.musically.go",
                    "com.ss.android.ugc.tiktok.lite",
                    "com.ss.android.ugc.trill.go"
            )));

    private static final String SESSION_SERVICE =
            "com.android.server.pm.PackageInstallerService";
    private static final String SESSION_CLASS =
            "com.android.server.pm.PackageInstallerSession";
    private static final String PM_EXCEPTION =
            "com.android.server.pm.PackageManagerException";
    private static final int INSTALL_FAILED_ABORTED = -115;
    private static final String SIGNER_FILE =
            "/data/adb/modules/notiktok_guard/signers.sha256";

    // Corroborated in multiple public APKMirror release records. See README for caveats.
    private static final String[] BUILTIN_TIKTOK_SIGNERS = {
            // Retained from the supplied v2.2.1 configuration; corroborated across
            // multiple TikTok release records. Direct Play APK verification remains pending.
            "9041803e91bcb814b4b4399fb5c85a91640b755e5e8ba76813814bf4cf2ab5ba"
    };

    private static void diagnostic(String message) {
        Log.i(TAG, message);
        try {
            XposedBridge.log(TAG + ": " + message);
        } catch (Throwable ignored) {
            // Android logcat remains the second diagnostic channel.
        }
    }

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) {
        String callbackPackage = String.valueOf(lpparam.packageName);
        String callbackProcess = String.valueOf(lpparam.processName);
        int callbackUid = android.os.Process.myUid();

        diagnostic("CALLBACK_ENTER version=" + VERSION
                + " packageName=" + callbackPackage
                + " processName=" + callbackProcess
                + " uid=" + callbackUid);

        if (!"android".equals(lpparam.packageName)) {
            diagnostic("CALLBACK_SKIP expectedPackage=android"
                    + " actualPackage=" + callbackPackage
                    + " processName=" + callbackProcess
                    + " uid=" + callbackUid);
            return;
        }

        diagnostic("CALLBACK_ACCEPT packageName=" + callbackPackage
                + " processName=" + callbackProcess
                + " uid=" + callbackUid);

        int createSessionCount = 0;
        int parseApkCount = 0;
        String createSessionError = "none";
        String parseApkError = "none";

        // Keep the two installation paths independent: failure to hook one must not
        // prevent attempting the other.
        try {
            createSessionCount = hookCreateSession(lpparam.classLoader);
        } catch (Throwable t) {
            createSessionError = t.getClass().getSimpleName();
            Log.e(TAG, "HOOK_FAIL createSession", t);
        }

        try {
            parseApkCount = hookParsedApk(lpparam.classLoader);
        } catch (Throwable t) {
            parseApkError = t.getClass().getSimpleName();
            Log.e(TAG, "HOOK_FAIL parseApk", t);
        }

        Log.i(TAG, "HOOK_STATUS version=" + VERSION
                + " createSessionMethods=" + createSessionCount
                + " parseApkMethods=" + parseApkCount
                + " createSessionError=" + createSessionError
                + " parseApkError=" + parseApkError);

        if (createSessionCount == 0 || parseApkCount == 0) {
            Log.e(TAG, "HOOK_DEGRADED: at least one installation path is not attached; "
                    + "the Magisk watcher is only a post-install fallback");
        } else {
            Log.i(TAG, "HOOK_ATTACHED: both PackageInstaller paths have matching methods");
        }
    }

    /** Early rejection when an installer provides SessionParams.appPackageName. */
    private int hookCreateSession(ClassLoader loader) throws Throwable {
        Class<?> service = Class.forName(SESSION_SERVICE, false, loader);
        Set<XC_MethodHook.Unhook> hooks = XposedBridge.hookAllMethods(
                service, "createSession", new XC_MethodHook() {
                    @Override
                    protected void beforeHookedMethod(MethodHookParam param) {
                        try {
                            for (Object arg : param.args) {
                                if (arg == null) continue;
                                String className = arg.getClass().getName();
                                if (!className.endsWith("PackageInstaller$SessionParams")
                                        && !className.endsWith("SessionParams")) {
                                    continue;
                                }

                                String target = readStringFieldOrMethod(arg, "appPackageName");
                                if (isBlockedPackage(target)) {
                                    param.setThrowable(new SecurityException(
                                            "Blocked by NoTikTok Guard: " + target));
                                    Log.w(TAG, "REJECT createSession package=" + target);
                                    return;
                                }
                            }
                        } catch (Throwable t) {
                            // Do not destabilize system_server. parseApk remains the second path.
                            Log.e(TAG, "createSession inspection failed; parseApk fallback remains", t);
                        }
                    }
                });
        int count = hooks == null ? 0 : hooks.size();
        Log.i(TAG, "HOOK_CREATE_SESSION methods=" + count);
        return count;
    }

    /**
     * PackageInstallerSession.parseApk runs after parsing staged APK contents and before
     * installation verification. PackageManagerException is handled by the framework's
     * install flow as a normal install failure.
     */
    private int hookParsedApk(ClassLoader loader) throws Throwable {
        Class<?> session = Class.forName(SESSION_CLASS, false, loader);
        Set<XC_MethodHook.Unhook> hooks = XposedBridge.hookAllMethods(
                session, "parseApk", new XC_MethodHook() {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (param.hasThrowable()) return;

                        String packageName = readStringFieldOrMethod(
                                param.thisObject, "mPackageName");
                        boolean blockedByName = isBlockedPackage(packageName);
                        String matchedSigner = null;

                        // Package-name rejection must still work if OEM signing internals differ.
                        if (!blockedByName) {
                            try {
                                Object signingDetails = readField(
                                        param.thisObject, "mSigningDetails");
                                matchedSigner = matchingSigner(signingDetails);
                            } catch (Throwable t) {
                                Log.e(TAG, "Could not inspect APK signing details", t);
                            }
                        }

                        boolean blockedBySigner = matchedSigner != null;
                        if (!blockedByName && !blockedBySigner) return;

                        String reason = blockedBySigner
                                ? "signerSha256=" + matchedSigner + " package=" + packageName
                                : "package=" + packageName;
                        Throwable refusal = newPackageManagerException(loader,
                                "Blocked by NoTikTok Guard: " + reason);
                        if (refusal != null) {
                            param.setThrowable(refusal);
                            Log.w(TAG, "REJECT parseApk " + reason);
                        } else {
                            Log.e(TAG, "REJECT_FAILED: PackageManagerException constructor "
                                    + "not found; this APK may pass this hook");
                        }
                    }
                });
        int count = hooks == null ? 0 : hooks.size();
        Log.i(TAG, "HOOK_PARSE_APK methods=" + count);
        return count;
    }

    private static boolean isBlockedPackage(String pkg) {
        if (pkg == null || pkg.isEmpty()) return false;
        String normalized = pkg.toLowerCase(Locale.ROOT);

        // Explicitly preserve both current and legacy companion IDs.
        if (SELF_PACKAGE.equals(normalized) || LEGACY_SELF_PACKAGE.equals(normalized)) {
            return false;
        }
        return BLOCKED_PACKAGE_IDS.contains(normalized);
    }

    private static String matchingSigner(Object signingDetails) throws Throwable {
        if (signingDetails == null) return null;

        Set<String> known = loadSignerHashes();
        List<Signature> signatures = new ArrayList<>();
        collectSignatures(signingDetails, "getSignatures", signatures);
        collectSignatures(signingDetails, "getPastSigningCertificates", signatures);

        for (Signature signature : signatures) {
            if (signature == null) continue;
            String hash = sha256(signature.toByteArray());
            if (known.contains(hash)) return hash;
        }
        return null;
    }

    private static void collectSignatures(
            Object details, String methodName, List<Signature> output) {
        try {
            Method method = details.getClass().getMethod(methodName);
            Object value = method.invoke(details);
            if (value instanceof Signature[]) {
                for (Signature signature : (Signature[]) value) {
                    output.add(signature);
                }
            }
        } catch (Throwable ignored) {
            // Some framework builds expose different SigningDetails internals.
        }
    }

    private static Set<String> loadSignerHashes() {
        Set<String> values = new LinkedHashSet<>(Arrays.asList(BUILTIN_TIKTOK_SIGNERS));
        File file = new File(SIGNER_FILE);
        if (!file.isFile()) return values;

        try (BufferedReader reader = new BufferedReader(new FileReader(file))) {
            String line;
            while ((line = reader.readLine()) != null) {
                line = line.trim().replace(":", "").toLowerCase(Locale.ROOT);
                if (line.matches("[0-9a-f]{64}")) values.add(line);
            }
        } catch (Throwable t) {
            Log.w(TAG, "Unable to read optional signer list; built-in pins remain active", t);
        }
        return values;
    }

    private static String sha256(byte[] bytes) throws Exception {
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(bytes);
        StringBuilder result = new StringBuilder(hash.length * 2);
        for (byte value : hash) {
            result.append(String.format(Locale.ROOT, "%02x", value & 0xff));
        }
        return result.toString();
    }

    private static Throwable newPackageManagerException(
            ClassLoader loader, String message) {
        try {
            Class<?> exceptionClass = Class.forName(PM_EXCEPTION, false, loader);
            for (Constructor<?> constructor : exceptionClass.getDeclaredConstructors()) {
                Class<?>[] types = constructor.getParameterTypes();
                try {
                    constructor.setAccessible(true);
                    if (types.length == 2
                            && types[0] == int.class
                            && types[1] == String.class) {
                        return (Throwable) constructor.newInstance(
                                INSTALL_FAILED_ABORTED, message);
                    }
                    if (types.length == 3
                            && types[0] == int.class
                            && types[1] == String.class
                            && Throwable.class.isAssignableFrom(types[2])) {
                        return (Throwable) constructor.newInstance(
                                INSTALL_FAILED_ABORTED, message, null);
                    }
                } catch (Throwable ignored) {
                    // Try the next constructor signature.
                }
            }
        } catch (Throwable t) {
            Log.e(TAG, "PackageManagerException lookup failed", t);
        }
        return null;
    }

    private static Object readField(Object target, String name) throws Exception {
        Class<?> type = target.getClass();
        while (type != null) {
            try {
                Field field = type.getDeclaredField(name);
                field.setAccessible(true);
                return field.get(target);
            } catch (NoSuchFieldException ignored) {
                type = type.getSuperclass();
            }
        }
        throw new NoSuchFieldException(name);
    }

    private static String readStringFieldOrMethod(Object target, String name) {
        try {
            Object value = readField(target, name);
            return value == null ? null : String.valueOf(value);
        } catch (Throwable ignored) {
            try {
                String getter = "get" + Character.toUpperCase(name.charAt(0))
                        + name.substring(1);
                Method method = target.getClass().getMethod(getter);
                Object value = method.invoke(target);
                return value == null ? null : String.valueOf(value);
            } catch (Throwable ignoredAgain) {
                return null;
            }
        }
    }
}
