# YouTube Shorts Guard 0.3.0 — LSPosed

This is a version-specific prototype for YouTube 21.50.522 / versionCode 1561322576.

## 0.3.0 fix

The 0.2.0 LSPosed log showed:

1. APP_ATTACH_HOOK_INSTALLED
2. LOAD_ERROR: ClassNotFoundException: defpackage.lps
3. APP_ATTACHED

The old code tried to resolve YouTube classes in handleLoadPackage, before Application.attach completed. Version 0.3.0 defers resolution and hook installation until after Application.attach, then tries the Application, Context, LSPosed and thread context classloaders. It reports each loader attempt.

## Confirmed target methods from the supplied APK analysis

- `defpackage.lps.q()`: Shorts-first startup route ID 6 -> default route 3.
- `defpackage.lps.k(Intent, boolean)`: action `open.shorts` ID 6 and `/shorts/` URL ID 7 -> 3.
- `defpackage.lps.l(Intent)`: ReelWatch endpoint ID 8 -> 3.
- `defpackage.lps.n(Intent, boolean, int)`: combined route IDs 6/7/8 -> 3.
- `defpackage.lps.s(bxv, ktm)`: ReelWatch pane ID 8 -> 3.
- Optional final dispatcher `defpackage.pyy.b(int, agoi, bxix, bxix, boolean)`: IDs 6/7/8 -> 3.

The uploaded analysis maps ID 6 to the Shorts-first handler `pzx` and ID 3 to the default handler `pza`.

## Build

JDK 17, Android SDK Platform 35, Gradle 8.9, AGP 8.7.3.

```sh
gradle --no-daemon clean :app:assembleDebug
```

## Install and test

Uninstall the previous debug-signed Shorts Guard APK if Android reports a signature mismatch. Install the new APK normally, enable it in LSPosed, and scope only `com.google.android.youtube`. Force-stop YouTube and reopen it.

## Required runtime verification

LSPosed Manager > Logs must show in this order:
- `APP_ATTACHED`
- `VERSION_OK`
- `ROUTE_HOOK_INSTALL_START`
- `CLASS_RESOLVED: defpackage.lps`
- `HOOK_STATUS: lpsHooks=N dispatcherHooks=M`, where N must be > 0

When attempting Shorts it should then show `BLOCKED_ROUTE` or `BLOCKED_DISPATCH`.

If `defpackage.lps` cannot be resolved even after Application.attach, the module must not be described as functional; the loader log will identify every attempted loader. Disable it from LSPosed Manager to restore normal YouTube behavior. This is not a Magisk flash ZIP and is not guaranteed across future YouTube versions.
