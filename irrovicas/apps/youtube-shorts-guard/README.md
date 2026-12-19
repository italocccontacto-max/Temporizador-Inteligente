# YouTube Shorts Guard — LSPosed module

This project builds an Android APK module for LSPosed. It is intended for the exact YouTube build 21.50.522 (versionCode 1561322576) used during reverse-engineering.

## What this build does

The prototype hooks `defpackage.lew.f(auev, Map, long, String)` and cancels navigation to `mwd` (Reel Watch) only when the `boea` endpoint extension is present and the YouTube package/version checks pass. The module is fail-open if the build, method signature, or setting cannot be verified.

This is a narrow prototype, not proof that every Shorts entry point is blocked. The reverse-engineering notes also identify separate startup/direct-navigation classification paths through `lps`, and the implementation still needs on-device coverage tests.

## Build

Requires JDK 17, Android SDK Platform 35, Android Gradle Plugin 8.7.3, and Gradle 8.9.

```sh
gradle --no-daemon clean :app:assembleDebug
```

APK output: `app/build/outputs/apk/debug/app-debug.apk`.

## Install

1. Install the APK as a normal Android app.
2. In LSPosed Manager, enable the module and select only YouTube (`com.google.android.youtube`) in Scope.
3. Enable the module switch and force-stop YouTube.
4. Test the Shorts tab, direct `/shorts/` links, search/recommendations, and ordinary long-form videos.
5. Check `logcat -s ShortsGuard` for hook diagnostics.

**This is not a Magisk flash ZIP.** LSPosed modules are installed as APK apps and enabled in LSPosed Manager. The downloadable distribution ZIP from Actions merely bundles the APK and its installation notes.

## Safety

Do not use this prototype with other apps or YouTube versions. It is not yet validated on-device and may also block other content that shares Reel Watch. To disable it, turn off the app switch or disable the module in LSPosed and force-stop YouTube.
