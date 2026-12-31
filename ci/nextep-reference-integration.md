# Reference project integration record

This build is based on NeXtep 2.4.2 (code 40), with code adaptations for four reference archives supplied by the owner. The source ports target the existing single Android application module and its Android 15 / API 35 runtime. The original reference apps are not imported wholesale because they have independent application IDs, services, UI frameworks, permission models, and Gradle graphs.

## Taskbar

NeXtep's existing `WidgetWorkspaceController` already uses `AppWidgetHost` and `AppWidgetManager`, which is the same Android framework integration used by Taskbar's `DashboardController`. It persists widget IDs/placements and z-order and enforces each provider's resize capability/minimums. The Taskbar source `SavedWindowSizes.java` was used as a functional reference; per-app launch geometry is persisted in NeXtep's own `AppLaunchProfileRepository`, which also stores launch mode and display ID. The quick-launch strip uses favorites/NeXtep recents/system usage recents and opens the full app catalog from the Apps control. If the SystemUI hook does not answer the enable request, HOME now falls back to the foreground overlay dock after checking overlay permission. The SystemUI dock remains a Vector/LSPosed hook; `GlobalDockService` provides an overlay route where granted.

## Kvaesitso

`SearchTextClassifier` is a Kotlin/JVM adaptation of the query-classification/action-building pattern. It has no Koin, Compose or coroutine dependency. `UniversalSearchEngine` connects the returned classes to safe Android intents. `ExternalSearchPluginRegistry` discovers providers through `de.mm20.launcher2.action.PLUGIN`, requests each provider's exported `de.mm20.launcher2.plugin.REQUEST_PERMISSION` activity, and queries the `/search` path with `network=false` and the user's language. Cursor mapping follows the SDK's snake_case columns. FileSearch, ContactSearch and Calendar are used by the search adapter. The Weather provider is adapted separately through its `/locations` and `/forecasts` provider paths and feeds a compact HOME weather panel. Music controls query Android media sessions through NeXtep's notification-listener component; Apps uses the launcher repository, favorites and recent launches; Calendar and Notes use the existing local panels. The Kvaesitso Compose widget runtime is not imported.

## SmartDock

`AppLaunchProfileRepository` stores mode/dimensions/display per NeXtep app key. It builds `ActivityOptions` with launch bounds, and reflectively attempts `setLaunchWindowingMode` (fullscreen=1/freeform=5) and `setLaunchDisplayId`. This is intentionally best-effort: Android's hidden-API policy and Motorola's window-management policy can reject the request. Profile editing is available from the desktop app drawer and from the dock's long-press menu.

## MagicDesk

`McpUiSnapshotPolicy` and the accessibility-service snapshot layer adapt MagicDesk's opaque element handles, bounded snapshots, expiration, semantic actions and password redaction. A tool call re-resolves the node path in the active window and checks the saved identity before performing an allowlisted accessibility action. UI waiting uses AccessibilityEvent notifications rather than fixed-interval polling. The surrounding MagicDesk runtime, terminal/Linux sessions, and complete automation catalog are not imported.

## Compatibility and validation

The changes use the NeXtep Android 15 application module (minSdk/targetSdk 35, Java 17) and do not bring in the source apps' full dependency trees. The Moto G06 has constrained physical memory, so tree/result limits are bounded. CI compilation and JUnit are required before creating a release artifact; physical device behavior still needs manual validation with Vector/LSPosed, overlay access, notification access, a widget provider and a freeform-capable firmware configuration.
