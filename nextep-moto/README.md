# NeXtep Moto 1.0.0

A lightweight floating shortcut dock for Android 8.0+ (tested in CI against Android 15 / API 35). It is a device-compatible alternative for Motorola and other Android builds that cannot run the original ColorOS-specific NeXtep module.

## What it does

- Shows a floating, draggable dock over other apps.
- Lets the user pin up to six installed launcher apps.
- Opens a pinned app with one tap.
- Can be collapsed, repositioned, and stopped at any time.
- Uses Android's overlay permission and a user-started foreground service.
- Does not require root, LSPosed, Zygisk, Device Owner, Accessibility access, or Usage Access.

## Important limitation

This is **not** a port of the original NeXtep live-window engine. It does not embed three running app tasks or patch SystemUI. Android does not expose those ColorOS-specific interfaces as public APIs for an ordinary third-party app. This build provides a persistent shortcut dock instead.

## Install and use

1. Install `NeXtep-Moto-debug.apk`.
2. Open NeXtep Moto and grant **Display over other apps**.
3. Select up to six apps in the list.
4. Tap **Start floating dock**.
5. Drag the **N** handle to move the dock. Tap the handle to collapse or expand it.
6. Tap a pinned app icon to open it. Use **×** to stop the dock.

The notification is shown while the dock is active. The service does not start automatically at boot.

## Build

From this directory, with JDK 17, Android SDK Platform 35, Build Tools 35.0.0, and Gradle 8.11.1:

```bash
gradle --no-daemon assembleDebug
```

APK output: `app/build/outputs/apk/debug/app-debug.apk`.

## Compatibility

- Minimum Android: 8.0 (API 26).
- Build target: Android 15 (API 35).
- Designed for stock Android / Motorola UI without vendor-specific hooks.
- Overlay behavior and background activity launch policies may vary by OEM and system settings.
