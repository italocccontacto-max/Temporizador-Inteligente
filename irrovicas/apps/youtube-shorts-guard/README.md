# YouTube Shorts Guard 0.2.0 — LSPosed module

This is a route-level prototype for the installed YouTube build 21.50.522 / versionCode 1561322576.

## Evidence-based interception

The module no longer references the obsolete `defpackage.lew` class. It hooks classes confirmed in the installed base.apk:

- `defpackage.lps.q()`: changes Shorts-first startup result 6 to the normal handler 3.
- `defpackage.lps.k(Intent, boolean)`: changes direct Shorts action 6 and `/shorts/` path 7 to 3.
- `defpackage.lps.l(Intent)`: changes ReelWatch navigation_endpoint classification 8 to 3.
- `defpackage.lps.n(Intent, boolean, int)` and `lps.s(bxv, ktm)`: catch combined and pane classification paths.
- `defpackage.pyy.b(int, agoi, bxix, bxix, boolean)`: final dispatcher fallback changes route IDs 6, 7, and 8 to handler 3. The earlier source investigation confirms 6 -> pzx (Shorts startup) and 3 -> pza (default route).

The module checks the exact YouTube version before redirecting. Logs are written with the prefix `ShortsGuard/0.2.0` to LSPosed Manager's log viewer.

## Build

Requires JDK 17, Android SDK Platform 35, Android Gradle Plugin 8.7.3, Gradle 8.9.

```sh
gradle --no-daemon clean :app:assembleDebug
```

APK: `app/build/outputs/apk/debug/app-debug.apk`.

## Install and test

1. Install the APK as a normal app.
2. In LSPosed Manager, enable the module.
3. In Scope, select only `com.google.android.youtube`.
4. Force-stop YouTube and reopen it.
5. Check LSPosed Manager → Logs for `LOAD_OK`, `HOOKS_INSTALLED`, `VERSION_OK`, and later `BLOCKED` or `BLOCKED_DISPATCH`.
6. Test Shorts tab, direct `/shorts/` links, Shorts from Home/search/recommendations, and ordinary long-form video playback.

## Reversibility and limits

Disable the module switch in LSPosed Manager and force-stop YouTube to restore normal behavior. This is not a Magisk flash ZIP. It is a version-specific internal hook, not a permanent guarantee against future YouTube updates or alternative Shorts paths; on-device validation is required.
