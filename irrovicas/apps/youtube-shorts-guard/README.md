# YouTube Shorts Guard 0.4.2 — LSPosed

Version-specific LSPosed module prototype for YouTube 21.50.522 / versionCode 1561322576.

## 0.4.2: unconditional downstream route barrier

The 0.4.1 device log confirmed both selector hooks were installed (`slc.b` and `slc.c`). The target APK DEX shows `slc.c(bgkc, bgkc, agnp)` forwards its event into `njc.g(agnp, bgkc)`. In 0.4.1, the `njc.g` hook was installed only when selector hook count was zero, so it was skipped when both selector hooks were present.

Version 0.4.2 installs both protection layers in the same process:

- `slc.b(bgkc, agnp)` and `slc.c(bgkc, bgkc, agnp)` intercept tab-selection events.
- `njc.g(agnp, bgkc)` is now installed unconditionally as a downstream route-event barrier, not as a fallback.
- `defpackage.lps` and `defpackage.pyy` remain optional legacy hooks; their absence must not abort selector discovery.
- `HOOK_STATUS` reports selector and route hooks separately.

## Expected diagnostics

For YouTube 21.50.522 / 1561322576, expected counts are `shortsSelectionHooks=2` and `shortsRouteEventHooks=1`.

When tapping Shorts, look for `SHORTS_SELECTION_EVENT_SEEN` and/or `SHORTS_ROUTE_EVENT_SEEN`, followed by `BLOCKED_SHORTS_SELECTION` or `BLOCKED_SHORTS_ROUTE_EVENT` for `SHORTS_TARGETED` / `RESUME_TO_SHORTS`.

A successful build or installed hook count does not prove runtime blocking. If event-seen logs appear but no BLOCKED log appears, inspect the actual enum value rather than claiming Shorts is blocked.

## Build

JDK 17, Android SDK Platform 35, Gradle 8.9, AGP 8.7.3.

```sh
gradle --no-daemon clean :app:assembleDebug
```

## Install and test

1. Disable the existing Shorts Guard module in LSPosed.
2. Uninstall the previous debug-signed APK if Android reports a signing-certificate conflict.
3. Install `YouTubeShortsGuard-0.4.2-debug.apk`.
4. Enable it in LSPosed and scope only `com.google.android.youtube`.
5. Force-stop YouTube, reopen it, tap Shorts once, then inspect LSPosed logs.

This build targets only YouTube 21.50.522 / 1561322576.
