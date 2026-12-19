# YouTube Shorts Guard 0.4.1 — LSPosed

Version-specific LSPosed prototype for YouTube 21.50.522 / versionCode 1561322576.

## 0.4.1 correction based on device logs

The 0.4.0 device log showed that LSPosed loaded the module and confirmed the target YouTube build, but class resolution then failed for `defpackage.lps`. The 0.4.0 implementation returned immediately at that point, so it never attempted the newer `slc` tab-selection hook or the `njc.g` route-event fallback.

Version 0.4.1 makes the hook families independent:

- `defpackage.lps` and `defpackage.pyy` are optional legacy fallbacks.
- Failure to resolve `lps` no longer stops installation.
- The code always attempts `slc.b/slc.c` and then `njc.g` where applicable.
- The final `HOOK_STATUS` reports each hook family separately.

## Expected diagnostics

After restarting YouTube, LSPosed logs should show:

- `APP_ATTACHED`
- `VERSION_OK`
- `OPTIONAL_CLASS_MISSING: defpackage.lps` if this class is absent on the device (this is no longer fatal)
- `SHORTS_SELECTOR_CLASS_RESOLVED` and `SHORTS_SELECTION_HOOKED`, or selector-class diagnostics explaining why it could not resolve
- `HOOK_STATUS` with `shortsSelectionHooks > 0` or `shortsRouteEventHooks > 0`

When tapping the Shorts tab, the expected interception log is `SHORTS_SELECTION_EVENT_SEEN` followed by `BLOCKED_SHORTS_SELECTION`. If the downstream fallback is installed, the expected messages are `SHORTS_ROUTE_EVENT_SEEN` and `BLOCKED_SHORTS_ROUTE_EVENT`.

A successful APK build does not prove that YouTube runtime hooks were installed or triggered. If both selector and route-event classes fail to resolve, the module must not be considered functional. Disable it in LSPosed to restore normal YouTube behavior.

## Build

JDK 17, Android SDK Platform 35, Gradle 8.9, AGP 8.7.3.

```sh
gradle --no-daemon clean :app:assembleDebug
```

## Install and test

1. Disable the existing Shorts Guard module in LSPosed.
2. Uninstall the previously installed debug-signed version if Android reports a signing-certificate conflict. GitHub-hosted runner debug certificates can differ between builds.
3. Install `YouTubeShortsGuard-0.4.1-debug.apk` as a normal Android app.
4. Enable the module in LSPosed and scope only `com.google.android.youtube`.
5. Force-stop YouTube and reopen it, then inspect the logs while tapping the Shorts tab.

This is an APK for LSPosed, not a Magisk flash ZIP. It modifies only the YouTube process when enabled and scoped. The current target-build check is intentionally strict: YouTube 21.50.522 / 1561322576.
