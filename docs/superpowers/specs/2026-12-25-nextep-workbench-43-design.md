# NeXtep Workbench 4.3 — design

Date: 2026-12-25
Base: `build/nextep-moto-g06-20261224` at `5b5aa908ef680325d24530749e3a93b75351ae35`
Target: Moto G06 / Android 15, preserving the current NeXtep LSPosed architecture and GLASS VFX baseline.

## Intent

Bring the high-value workflow ideas documented for Panes 4.3.0 into NeXtep: a continuous one-window-at-a-time spatial navigator, useful controls on each retained task, scenes in the favourites strip, explicit Gallery-to-clipboard image sharing, and responsive but inexpensive visual states.

This is an independent implementation against NeXtep's own APIs and state model, not a copy of Panes code.

## Goals

- Add an `infinite` slot layout that navigates the existing retained virtual-display slots with a two-finger horizontal gesture. A single-finger horizontal gesture must continue to reach the foreground app.
- Show the active slot and occupied-window count; allow a tap on the indicator to choose a segment.
- Add a per-slot bar with app icon, name, clone marker and an accessible overflow menu.
- Distinguish backgrounding/releasing a slot from removing the task (closing the app).
- Offer a short-lived Undo for a slot moved to the background. Undo restores the same task to the same slot where the task still exists.
- Put saved scene shortcuts in the same horizontally scrollable strip as application favourites.
- Receive image-only `ACTION_SEND` and `ACTION_SEND_MULTIPLE` intents, copy accepted content URIs into the existing local clipboard history, and preserve search/pin/recopy semantics.
- Add active, paused, pinned, open, close and exchange visual states using short hardware-friendly animations and no permanent particle loop.

## Non-goals and safety boundaries

- Do not replace the existing `SlotTaskCoordinator`, virtual displays, task repository, scene repository or system hooks.
- Do not continuously monitor the clipboard. Images are imported only after the user explicitly selects NeXtep in Android's Share UI.
- Do not claim that Android freezes a paused application's process: this control suspends only the slot's visual output, matching the existing implementation.
- Do not add new hidden-API/system-server hooks unless the current task and display APIs cannot provide the operation.
- Do not close tasks silently. The per-window menu must distinguish “Close window” (return task to Android's default display) from “Close app” (remove the task).
- Do not render all twelve slots at full frame rate in Infinite mode. Only the selected slot is presented; other slot outputs remain detached as in the current page model.
- No analytics instrumentation is added to PostHog without a selected project and explicit product decision.

## Approaches

1. Replace the workspace/task engine with a new spatial engine. Rejected: it duplicates fragile task ownership and recovery logic, and risks regressions in the Motorola/LSPosed adaptation.
2. Extend the current slot/page engine (selected). Keep the twelve virtual displays and task coordinator as the single source of truth; implement Infinite as a new viewport policy and add actions that call existing task APIs. Add small adapters for scene metadata and shared images.
3. Add a floating imitation layer over the current screens. Rejected: visual controls would drift from the actual task state and create two competing models.

## Design

### Infinite canvas

The configured secondary-window count remains the authoritative capacity (3–12). Infinite mode displays one selected slot at a time, sized to the available workspace area. Two-finger horizontal swipe selects the next/previous occupied slot; if no occupied slot remains in that direction, selection falls back to the next available empty slot. Existing vertical two-finger page gestures continue to work for Stack/Grid/Canvas. One-finger horizontal gestures are not intercepted. The segmented indicator shows occupied slots and highlights the selected one.

The new mode is additive; existing Stack, Grid 2×2 and Paged Canvas retain their current layout and gestures.

### Per-window control bar

Each occupied slot receives a compact top overlay containing a badged app icon, ellipsized label and overflow control. The menu exposes: Show as main/fullscreen, Send to background, Pin/Unpin, Pause/Resume output, Close window, Close app, Exchange with another slot, and App info. Pin/pause state remains owned by `SlotTaskCoordinator`.

“Close window” means park the existing task on the default display and free its virtual slot. It stores a short-lived single-level undo record (slot, task ID, component, user and original layout); Undo moves/restores that task to the same display/slot if still available. “Close app” calls the existing `ActivityTaskManagerCompat.removeTask` and does not offer an undo that might unexpectedly relaunch a terminated activity.

A small upward swipe handle at the bottom of the selected window provides the same close-window + Undo affordance without taking over app gestures elsewhere.

### Unified favourites strip

The existing favourites/app strip remains horizontally scrollable. Saved scenes appear as distinct compact scene chips in that same strip, separated visually from app icons. A scene chip launches through the existing `NeXtepWindowController.launchScene` path. Scene metadata is returned to SystemUI through the existing permission-protected WorkspaceConfigProvider; SystemUI must not assume it can read the module app's private SharedPreferences.

### Shared images

The main settings activity declares image-only `ACTION_SEND` and `ACTION_SEND_MULTIPLE` filters. It accepts only `content://` URIs whose resolver MIME is `image/*`, copies them immediately to the existing app-private clipboard image store, applies the existing 5 MiB per-image / 24 MiB aggregate quotas and 4-images-per-share cap, then returns a result message. The existing clipboard screen remains the single place to search, pin, delete or recopy saved content. No background clipboard listener is introduced.

### Visual states and performance

- Active Infinite slot: subtle orange edge and a short 140–200 ms reveal/glow.
- Swap: reuse the existing `WorkspaceSwapAnimator`; no second animation engine.
- Opening/closing: reuse TextureView alpha/scale transitions and a short edge sheen.
- Paused: retain the last available thumbnail, mute it and show a clear pause symbol; resume restores output.
- Pinned: persistent orange marker; no pulsing loop.
- Dock/favourite scene: short scale/alpha response on tap; reduce or suppress motion when Android animations are disabled.
- No per-frame bitmap capture, blur loop or unbounded animator.

## Data and compatibility

- Scene data remains local and component IDs only; SystemUI receives a bounded JSON summary (maximum 20 scenes, maximum 13 components per scene) through the existing protected provider.
- Clipboard imports are explicit shares and local-only.
- Existing settings values and slot capacity remain backward-compatible. Unknown layout values normalize to Stack.
- App identity is resolved by component plus user ID so cloned apps can be labelled correctly.

## Acceptance criteria

1. Infinite navigation uses two pointers; single-finger horizontal motion is not intercepted.
2. Active indicator tracks the selected slot and occupied count after task changes.
3. Every menu action invokes the matching task operation; Close window and Close app have distinct observable outcomes.
4. Undo restores the same retained task to its previous slot when still available and expires cleanly.
5. Scene chips launch the same components as the corresponding saved scene and update after settings changes.
6. Image shares from Gallery (single and multiple) appear as local clipboard images and can be searched/recopied; non-image and non-content URIs are rejected.
7. Unit tests cover navigation bounds, close/undo expiry, MIME/URI filtering and scene serialization bounds.
8. Existing tests, new tests, XML/resource validation, APK packaging, zipalign and signature verification pass.
9. User data and current stable branch are not overwritten; implementation stays on an isolated feature branch.

