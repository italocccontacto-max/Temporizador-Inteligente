# NoTikTok Installer Block — LSPosed module

An Android 15-focused LSPosed/Xposed module that rejects TikTok APK installation attempts
inside Android Package Manager.

## How it works

1. **Early installer-session rejection:** hooks
   `com.android.server.pm.PackageInstallerService.createSession()` and checks
   `SessionParams.appPackageName`. When Google Play or another installer supplies a
   blocked package ID at session creation, the request is rejected before APK bytes are
   transferred.
2. **Parsed APK rejection:** hooks
   `com.android.server.pm.PackageInstallerSession.parseApkAndExtractNativeLibraries()`.
   After the staged APK has been parsed and Android has populated `mPackageName` and
   `mSigningDetails`, the module checks the package ID and signing-certificate SHA-256.
   A matching app fails with `INSTALL_FAILED_ABORTED` before the session proceeds to
   installation.

The signer check recognizes known official TikTok and TikTok Lite certificates, including
an official APK renamed to another package ID while retaining its original signature.

## Build locally

Requirements: JDK 17, Android SDK platform 35, build-tools 35.0.0, Gradle 8.7.

```sh
gradle --no-daemon :app:assembleDebug
```

APK output:

`app/build/outputs/apk/debug/app-debug.apk`

## GitHub Actions

The workflow at `.github/workflows/build-notiktok-installerblock.yml` compiles the APK
and uploads both the APK and source archive as a workflow artifact.

## Install and activate

1. Download and install `NoTikTok-InstallerBlock-debug.apk`.
2. Open LSPosed Manager / LSPosed ET.
3. Enable **NoTikTok Installer Block**.
4. Add **Android System** (package name `android`) to its scope.
5. Reboot.
6. Check the LSPosed log or run `logcat -s NoTikTokInstallerHook`.

The module must log non-zero counts for both `createSession` and `parsed-APK` hooks.
If either count is zero, this Android/OEM build does not match the expected framework
layout and the interceptor is incomplete. Installing the APK alone does not activate it.

## Limits

- Play Store downloads are stopped before transfer only when Play Store provides the target
  package name in `SessionParams`. When that metadata is absent, the staged APK is rejected
  before installation, but the network download may already have happened.
- The embedded signing certificates recognize the known official variants; repackaged APKs
  signed with different keys and using unrelated package IDs need additional identity rules.
- This LSPosed APK does **not** block TikTok websites in Chrome or other browsers. Browser
  filtering is a separate DNS/hosts/network layer.
- This is not tamper-proof. A user with root or bootloader control can disable LSPosed,
  remove this module, change the framework, or flash another system image.
- Android OEM builds can rename or change internal Package Manager methods. The module
  logs hook attachment counts and must be tested on the actual ROM before relying on it.

This build uses the classic Xposed API 82 entry point for compatibility with LSPosed ET
forks supporting `assets/xposed_init`. It does not include or replace LSPosed itself.


CI build workflow is enabled for this feature branch.

The CI job installs only platform-tools through setup-android and installs API 35 packages explicitly.
