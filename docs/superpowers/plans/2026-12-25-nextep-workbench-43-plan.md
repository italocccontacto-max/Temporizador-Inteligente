# NeXtep Workbench 4.3 — implementation plan

Spec: `docs/superpowers/specs/2026-12-25-nextep-workbench-43-design.md`
Base: `5b5aa908ef680325d24530749e3a93b75351ae35`
Working branch: `feat/nextep-panes-43-workbench`

## Global constraints

- Keep `main` and the previous GLASS+VFX branch untouched.
- Workflow source pin remains the existing upstream NeXtep commit.
- Apply the new patch only after Motorola, Spanish, Plus, GLASS and VFX patches.
- Every new behavior receives a pure unit test where practical.
- Run the full Gradle unit suite and APK verification before marking complete.
- Never claim physical Moto G06 testing; it requires device installation/interaction.

## Task 1 — Pure policies and regression tests
- Add tests for Infinite navigation policy: two-finger horizontal axis selection, occupied-slot cycling, capacity bounds and fallback to an empty slot.
- Add tests for Undo validity and expiry.
- Add tests for share MIME/scheme filtering and the maximum import count.
- Add a bounded scene codec test for scene counts/component counts/invalid component IDs.
- Run the focused unit tests and confirm they fail because the policies are not implemented yet (RED).

## Task 2 — Infinite canvas and navigation
- Add `infinite` to `WorkspaceSlotsLayoutSpec` and the settings/config normalizers.
- Extend `NeXtepWindowController.sidebarPanel` to intercept only a two-finger horizontal swipe in Infinite mode, preserving single-finger app gestures.
- Show one selected virtual slot at a time and add a segmented occupied-window indicator.
- Connect state changes from `SlotTaskCoordinator` to indicator refresh.
- Run focused tests and the full Gradle unit test suite.

## Task 3 — Task actions, metadata and Undo
- Add a top window bar to occupied `TaskSwitcherView` instances with app icon, label and clone marker.
- Resolve metadata by component + user ID using `LauncherAppRepository`.
- Add actions for main/fullscreen, background, pin/pause, close-window, close-app, slot exchange and app info.
- Add coordinator operations for menu-triggered background, close-app, exchange and same-slot restore.
- Add bottom-handle upward gesture, short-lived Undo feedback and expiry.
- Add/update tests for close/undo policy and task action validation.
- Verify that failed operations leave task/slot state consistent.

## Task 4 — Scenes in favourites
- Extend the protected WorkspaceConfigProvider payload with bounded saved-scene metadata.
- Parse scenes in `WorkspaceTopConfig`.
- Render scene chips in the same horizontal strip as app favourites and route taps through `launchScene`.
- Preserve existing app ordering/search/drag behavior.
- Test scene codec limits and provider payload parsing.

## Task 5 — Share images to clipboard
- Add `ACTION_SEND` / `ACTION_SEND_MULTIPLE` image filters to MainActivity.
- Implement explicit URI import into the existing private clipboard image store with MIME, scheme and quota checks.
- Handle both cold launch and `onNewIntent`.
- Preserve manual capture and do not add clipboard monitoring.
- Test share policy and bounded import list handling.

## Task 6 — Visual state polish
- Add orange active-slot edge, pause glass state, pin marker, short open/close sheen and Dock/scene press feedback.
- Reuse `WorkspaceSwapAnimator` and existing TextureView transitions.
- Respect Android animator scale and app lifecycle.
- Verify visual components do not change task operations.

## Task 7 — Verification and review
- Run :app:testDebugUnitTest and :app:assembleDebug.
- Run Spanish localization, XML/resource references, version metadata, resource presence, zipalign and apksigner checks.
- Review the generated source audit and workflow diff for unintended files/permissions.
- Record all deferred gaps and note the absence of physical-device testing.
- Keep feature branch separate; ask before merging into the stable branch.

