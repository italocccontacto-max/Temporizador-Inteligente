# Shorts Block Root Preset

Custom Morphe Patches bundle derived from upstream Morphe Patches v2.7.0-dev.6. Target: YouTube 21.50.522 / versionCode 1561322576.

This bundle changes the defaults so the Shorts-related controls are ON from the first launch of the patched YouTube:

- Hide the Shorts bottom-navigation button.
- Hide Shorts in Home, Subscriptions, Search, Channel pages, Notifications, Video descriptions and Watch history.
- Hide Shorts posts and Shorts-specific components.
- Disable vertical and horizontal Shorts swiping.
- Disable Shorts resuming on app startup.
- Set Shorts links to open in the regular player where the upstream patch supports conversion.
- Remove the launcher Shorts shortcut and widget during patching.

## Official apps and sources

Morphe Manager 2.12.0-dev.5:
https://github.com/MorpheApp/morphe-manager/releases/download/v2.12.0-dev.5/morphe-manager-2.12.0-dev.5.apk

Morphe Patches upstream release (v2.7.0-dev.6):
https://github.com/MorpheApp/morphe-patches/releases/tag/v2.7.0-dev.6

The upstream patch release v2.7.0-dev.5 added experimental support for YouTube 21.50.522. This custom bundle is built from the later v2.7.0-dev.6 source tag.

## Apply it on the phone

1. Install the official Morphe Manager APK.
2. Disable the old YouTube Shorts Guard module in LSPosed. Do not uninstall YouTube.
3. In Morphe, add the custom `.mpp` file as a patch source (or import it where patch sources are managed).
4. Enable Expert mode and make sure the patch source is enabled.
5. Select YouTube 21.50.522 / 1561322576.
6. Select these patches: **Navigation bar**, **Hide Shorts components**, **Disable Shorts resuming on startup**, and **Open Shorts in regular player**.
7. In Settings > Installation > Patch mode, choose **Root mount mode before patching**. Grant root in Magisk when prompted.
8. Patch and mount. Keep the original stock YouTube APK installed; root mount overlays the patched APK while preserving the stock package, certificate and data.
9. Reboot once, then confirm YouTube still opens with the Shorts tab absent.

## Important limitations

This is a strong app-level block, not an unbreakable kernel policy. The bottom Shorts tab and known feed entry points are removed; swipe navigation is disabled; supported Shorts deep links are converted to the regular player. A future YouTube update may change internal formats and must be patched again. Do not auto-update YouTube without rebuilding/remounting the matching version.

Root mount is restored after reboot by a Magisk-style module. In Morphe's app information for YouTube, use **Unmount** to return to stock YouTube, or **Remount** if a mount is lost.

For root mount details and recovery:
https://github.com/MorpheApp/morphe-manager/blob/main/docs/installers.md
