# YouTube Shorts Guard 0.4.0 — LSPosed

This is a version-specific prototype for YouTube 21.50.522 / versionCode 1561322576.

## 0.4.0 fix

The 0.2.0 LSPosed log showed:

1. APP_ATTACH_HOOK_INSTALLED
2. LOAD_ERROR: ClassNotFoundException: defpackage.lps
3. APP_ATTACHED

Version 0.3.0 already deferred class resolution until after Application.attach. Runtime logs on the target phone confirmed that all five lps hooks and the pyy dispatcher hook were installed, but opening Shorts still produced no BLOCKED_ROUTE / BLOCKED_DISPATCH event. Version 0.4.0 adds an earlier interception point on the YouTube navigation-selection callback.

## Confirmed target methods from the supplied APK analysis

- `defpackage.lps.q()`: Shorts-first startup route ID 6 -> default route 3.
- `defpackage.lps.k(Intent, boolean)`: action `open.shorts` ID 6 and `/shorts/` URL ID 7 -> 3.
- `defpackage.lps.l(Intent)`: ReelWatch endpoint ID 8 -> 3.
- `defpackage.lps.n(Intent, boolean, int)`: combined route IDs 6/7/8 -> 3.
- `defpackage.lps.s(bxv, ktm)`: ReelWatch pane ID 8 -> 3.
- Optional final dispatcher `defpackage.pyy.b(int, agoi, bxix, bxix, boolean)`: IDs 6/7/8 -> 3.

The provided YouTube 21.50.522 DEX also identifies `slc.b(bgkc, agnp)` and `slc.c(bgkc, bgkc, agnp)`. The `slc.c` callback writes the route target `FEshorts` into the `boea.R` field and forwards the message to `njc.g(agnp, bgkc)`. The `agnp` enum contains `SHORTS_TARGETED` and `RESUME_TO_SHORTS`. Version 0.4.0 hooks those two selection callbacks before their bodies run and skips only those two enum events. It also has a downstream `njc.g` fallback if the selector class cannot be resolved.

## Build

JDK 17, Android SDK Platform 35, Gradle 8.9, AGP 8.7.3.

```sh
gradle --no-daemon clean :app:assembleDebug
```

## Install and test

Uninstall the previous debug-signed Shorts Guard APK if Android reports a signature mismatch. Uninstall the previously installed debug-signed Shorts Guard 0.3.0 if Android reports a signature mismatch (GitHub-hosted runner debug certificates can differ between runs). Install the new APK normally, enable it in LSPosed, and scope only `com.google.android.youtube`. Force-stop YouTube and reopen it.

## Required runtime verification

LSPosed Manager > Logs must show in this order:
- `APP_ATTACHED`
- `VERSION_OK`
- `ROUTE_HOOK_INSTALL_START`
- `CLASS_RESOLVED: defpackage.lps`
- `HOOK_STATUS: lpsHooks=N dispatcherHooks=M`, where N must be > 0

When tapping the Shorts tab it should show `BLOCKED_SHORTS_SELECTION` or `BLOCKED_SHORTS_ROUTE_EVENT`. A successful build alone does not prove runtime blocking.

If `defpackage.lps` cannot be resolved even after Application.attach, the module must not be described as functional; the loader log will identify every attempted loader. Disable it from LSPosed Manager to restore normal YouTube behavior. This is not a Magisk flash ZIP and is not guaranteed across future YouTube versions.
