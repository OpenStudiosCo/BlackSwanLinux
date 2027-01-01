# Architectural assessment

Post-M3.9.4 review of the production desktop against the conventions in [CONVENTIONS.md](../../CONVENTIONS.md).

This assessment was prepared on Yoga from source inspection, architecture notes and existing milestone evidence. It did not launch a nested desktop, rendering workload or benchmark. Production source was not changed.

The verified functional baseline at the time of this review was M3.9.4. The outstanding expanded-stack flyout badge defect was reserved for M3.9.4.1. Later M3.9.4.1 and M3.9.5 implementation follows the milestone brief: flyout preview content, then Isometric and Perspective Angled cards. See [taskbar organisation](taskbar-organisation.md#m3941-flyout-preview).

## How to read this review

Each observation records the current responsibility, source location, difficulty, practical impact, a possible future improvement, likely scope and regression risk, and whether the work should precede another planned milestone.

Defects, architectural concerns and stylistic preferences are kept separate. Well-designed components are named because they already tell a clear story.

## Current story

The production path is understandable once the historical names are known:

1. [`PresentationShell.qml`](../../src/shell/PresentationShell.qml) composes the desktop.
2. [`KWinAdapter.qml`](../../src/platform/kwin/qml/BlackSwan/KWinAdapter.qml) and [`KWinWindow.qml`](../../src/platform/kwin/qml/BlackSwan/KWinWindow.qml) supply window identity.
3. [`TaskbarOrganisation`](../../src/lib/presentation/taskbarorganisation.cpp) owns order and stacks.
4. [`PresentationBar.qml`](../../src/shell/qml/PresentationBar.qml) specialises [`ScheduledBar.qml`](../../src/shell/qml/ScheduledBar.qml).
5. [`PresentationCell.qml`](../../src/shell/qml/PresentationCell.qml) presents one window in the taskbar or flyout.
6. Capture scheduling refreshes previews under a shared budget and lock policy.

```mermaid
flowchart TD
  Shell[PresentationShell] --> Org[TaskbarOrganisation]
  Shell --> Bar[PresentationBar]
  Bar --> Engine[ScheduledBar]
  Engine --> Cell[PresentationCell]
  Adapter[KWinAdapter] --> Engine
  Cell --> Capture[PreviewCapture]
  Capture --> Runtime[CaptureRuntime]
  Runtime --> Policy[scheduler]
```

Major concepts are discoverable after a contributor learns that `ScheduledBar` is the production engine and that `PresentationShell` is the current desktop. That naming lag is the main first-read obstacle.

## Strengths

### TaskbarOrganisation

**Responsibility.** Session-scoped user order and manual stacks.

**Source.** [`src/lib/presentation/taskbarorganisation.h`](../../src/lib/presentation/taskbarorganisation.h), [`taskbarorganisation.cpp`](../../src/lib/presentation/taskbarorganisation.cpp).

The model is small, explicit and testable. Representative selection is a query over shown and active members, independent of QML delegate lifetime. Invariants are listed. Persistence stays in the compositor runtime file rather than `desktop.toml`. This is a suitable reference for organisation work.

### Capture scheduling

**Responsibility.** Decide when each preview is captured, and own the lifecycle of each stream.

**Source.** [`scheduler.cpp`](../../src/lib/capture/scheduler.cpp), [`capture.cpp`](../../src/lib/capture/capture.cpp), [`runtime.cpp`](../../src/lib/capture/runtime.cpp), [`CaptureView.qml`](../../src/shell/qml/CaptureView.qml), [`CaptureStream.qml`](../../src/platform/kwin/qml/BlackSwan/CaptureStream.qml).

The scheduler is a pure function. Eligibility is checked before policy. Generation tags discard late frames. Lock state starts unknown. Off-screen cached previews can destroy streams. This is production-quality capture architecture and a suitable reference.

### KWin window identity

**Responsibility.** Neutral handle over one compositor window.

**Source.** [`KWinWindow.qml`](../../src/platform/kwin/qml/BlackSwan/KWinWindow.qml), [`KWinAdapter.qml`](../../src/platform/kwin/qml/BlackSwan/KWinAdapter.qml).

The handle contract is narrow. UUID stickiness protects the inventory from a brief empty `WinIdList`. `TasksModel` grouping is disabled, so Plasma grouping cannot compete with `TaskbarOrganisation`.

### Inventory recovery

**Responsibility.** Keep every eligible window accounted for through focus changes, launches, overflow and preview failure.

**Source.** M3.9.4 changes in `ScheduledBar.qml`, `PresentationCell.qml` and `TaskbarOrganisation`, documented in [window inventory](window-inventory.md).

Activation and layout now reapply organisation. `visibleCells()` can keep a stack represented when the current representative is temporarily unavailable. Logical task count is independent of Qt effective visibility.

### Isolation tooling

**Responsibility.** Nested sessions that do not replace the host desktop.

**Source.** [`tools/sandbox.py`](../../tools/sandbox.py), [`tools/README.md`](../../tools/README.md).

The sandbox re-executes inside bubblewrap, hides the host home, runtime and temporary directories, and refuses to start without `bwrap`. That matches the project's isolation requirement for nested desktops.

A remaining implementation gap is that some unit and offscreen checks still run on the development host. See [isolation requirements](../development/environment.md#isolation-requirements). That gap does not weaken the rule against host desktop sessions.

## Defects

### Expanded flyout representative copies the taskbar count badge

**Responsibility.** The flyout should show each visible stack member. The taskbar anchor should keep the stack count.

**Source.** [`PresentationShell.qml`](../../src/shell/PresentationShell.qml) `representativeTile.captureSnapshot()` around the `grabToImage` call. [`PresentationCell.qml`](../../src/shell/qml/PresentationCell.qml) hides the badge only when `flyoutMember` is true.

**Difficulty.** The representative stays on the taskbar so the flyout does not open a second capture stream. The flyout tile therefore copies the whole decorated cell.

**Impact.** The expanded representative appears as a miniature of the stacked taskbar entry, including the count badge that belongs on the anchor. This is a real visual defect and a content/presentation boundary failure.

**Possible improvement.** Present flyout content without taskbar chrome, while keeping the persistent anchor and avoiding a second capture stream.

**Scope and risk.** Focused M3.9.4.1 work. Regression risk sits in flyout identity, capture reuse, member activation and visual review.

**Before another milestone.** Yes. Correct this before later presentation work reuses the same grab path.

## Architectural concerns

### Production duty concentrated in three large files

**Responsibility.** `PresentationShell` composes the desktop. `ScheduledBar` creates cells, hosts capture, applies organisation, lays out, drags and exposes harness commands. `PresentationCell` mixes preview content, chrome and interaction.

**Source.** `PresentationShell.qml` (1416 lines), `ScheduledBar.qml` (937), `PresentationCell.qml` (827). `ServicesWindow.qml` is larger still and was not the centre of this review.

**Difficulty.** A first-time reader must hold several responsibilities at once. Historical names add to that cost.

**Impact.** Later presentation work is more likely to reuse a complete cell, including chrome that belongs to another context.

**Possible improvement.** Extract only where a new owner is clearer: flyout representative content, organisation projection, or cell chrome. Do not start a broad rewrite.

**Scope and risk.** Dedicated follow-up. High regression risk if attempted as incidental cleanup.

**Before another milestone.** Not required before M3.9.4.1. Worth considering before M3.9.6, because three-dimensional presentation will need independent visual representations.

### Content, presentation and interaction mixed in the cell and flyout tile

**Responsibility.** A cell currently owns captured content, size, yaw, stack badge, overlay controls, menus and drag.

**Source.** [`PresentationCell.qml`](../../src/shell/qml/PresentationCell.qml); flyout rebuild in [`PresentationShell.qml`](../../src/shell/PresentationShell.qml).

**Difficulty.** The same item is asked to be a window preview, a stack representative and an interaction target.

**Impact.** Context-specific decorations leak when one representation is copied into another. The flyout badge is the current example.

**Possible improvement.** Keep identity and capture shared. Give each context its own decorations and interaction.

**Scope and risk.** Start with the flyout representative. Broader cell decomposition is a later design task.

**Before another milestone.** The flyout split belongs to M3.9.4.1. Further decomposition should be considered before M3.9.6.

### Dual taskbar geometry

**Responsibility.** Shared height and arrangement tokens live in `TaskbarMetrics`. Compact width and island placement are also computed in the shell.

**Source.** [`taskbarmetrics.cpp`](../../src/lib/presentation/taskbarmetrics.cpp) `compute()` accepts `taskCount`, `tasksImplicit`, `systemImplicit` and `debugWidth`. [`PresentationShell.qml`](../../src/shell/PresentationShell.qml) currently supplies composition, height, screen size and margin, then recomputes `compactWidth`, `compactX` and island widths in QML. The shell uses `placeIslands()` and chrome tokens from metrics.

**Difficulty.** Two implementations of related geometry must stay aligned.

**Impact.** High-resolution and responsive composition can drift if one path is updated alone. This is an architectural concern. It is not currently recorded as a user-visible M3.9.4 defect.

**Possible improvement.** Make one owner authoritative for chrome geometry, or document the split as intentional and keep both paths tested together.

**Scope and risk.** Moderate. Taskbar layout, overflow and island placement would need regression.

**Before another milestone.** Understand this split before M3.9.7. It does not need to block M3.9.4.1 or M3.9.5.

### Historical names still describe production code

**Responsibility.** `ScheduledBar` is the production taskbar engine. `ScheduledShell` and `ScheduledCell` remain historical.

**Source.** [`ScheduledBar.qml`](../../src/shell/qml/ScheduledBar.qml), [`scheduling.md`](scheduling.md), the stale `M3.3 experimental` comment in `PresentationShell.qml`.

**Difficulty.** Documentation and file comments can send a new contributor to the historical shell.

**Impact.** Discoverability. This is a naming and documentation concern.

**Possible improvement.** Keep the filenames for now. Document the production role clearly. Rename only in a dedicated task.

**Scope and risk.** Low if limited to documentation. High if files and harness bindings are renamed casually.

**Before another milestone.** Documentation clarity is enough for now.

### Overloaded collapse and inventory names

**Responsibility.** `TaskbarOrganisation::collapse` dissolves a one-member stack. QML `collapseStack()` dismisses the flyout. `inventory` names the application catalogue in the shell, the window inventory snapshot in the harness, and `ApplicationInventory` in QML type registration.

**Source.** `taskbarorganisation.cpp`, `ScheduledBar.qml`, `PresentationShell.qml` `ApplicationCatalogue { id: inventory }`.

**Difficulty.** The same English word refers to different operations and objects.

**Impact.** Contributors can update the wrong collapse path or confuse Services catalogue state with window inventory.

**Possible improvement.** Prefer more specific names in new code. Do not rename working interfaces in an unrelated task.

**Scope and risk.** Low if limited to new names and documentation.

**Before another milestone.** No.

### Organisation restore does not validate invariants

**Responsibility.** `load()` restores session order and stacks from JSON.

**Source.** [`taskbarorganisation.cpp`](../../src/lib/presentation/taskbarorganisation.cpp) `load()`.

**Difficulty.** A corrupt file can be accepted if it contains entries. `invariantErrors()` exists and is unused on restore.

**Impact.** Integrity gap. No live user failure was reproduced in this source review.

**Possible improvement.** Validate restored entries against uniqueness and stack rules, then fall back to discovery order.

**Scope and risk.** Small, focused change with organisation tests.

**Before another milestone.** Optional hardening. It does not block M3.9.4.1.

### Duplicate application catalogues and leftover preview component

**Responsibility.** `KWinAdapter` constructs an `ApplicationCatalogue`. `PresentationShell` constructs another. `KWinPreview` remains on the adapter contract for the historical M3 shell. Production cells use `captureStream`.

**Source.** `KWinAdapter.qml`, `PresentationShell.qml`, `KWinPreview.qml`.

**Difficulty.** Two catalogue instances can diverge if one is updated and the other is not. The leftover preview component is easy to mistake for the production capture path.

**Impact.** Mostly discoverability and ownership clarity. Window identity still comes from KWin UUIDs.

**Possible improvement.** Share one catalogue where the contracts allow it. Keep `KWinPreview` documented as historical.

**Scope and risk.** Small to moderate. Launch and Services tests would need to stay green.

**Before another milestone.** No.

## Preferences

- British `organisation` and American Qt/KWin `minimize` coexist. New prose should use British English. Existing identifiers should stay.
- `normalizeComposition` and related helpers use American spelling inside otherwise British geometry names such as `centreWidth`. Leave them unless a dedicated cleanup is requested.
- File comments such as `M3.3 experimental` on `PresentationShell.qml` are stale. Correcting a comment is safe. It is not required for behaviour.

## Documentation accuracy

[window-inventory.md](window-inventory.md) and [taskbar-organisation.md](taskbar-organisation.md) match the current organisation and flyout design. This assessment recorded the then-outstanding M3.9.4.1 defect; later implementation is noted at the top of this page.

[scheduling.md](scheduling.md) still opens as an M3.2 experiment record. The scheduler is production code. `ScheduledBar` is the production engine. Historical commands and component names remain useful if the current role is stated first.

[taskbar-composition.md](taskbar-composition.md) says the three regions share one metrics implementation. That is true for tokens. Compact and island placement also live in the shell, which the composition note does not currently emphasise.

[presentation.md](presentation.md) still describes M3.2 scheduling as experimental in its opening. Later sections correctly record M3.8 to M3.9.4 production behaviour.

## Upcoming milestones

### M3.9.4.1 — Expanded stack preview correction

The architecture can support a focused correction. Separate preview content from taskbar decorations, reuse the existing representative identity, keep the persistent taskbar anchor, and avoid a second capture stream. Add a check that the flyout representative does not show the stack count. Do not dissolve the M3.9.1 anchor behaviour.

### M3.9.5 — Rendering workload restoration

The capture scheduler, nested sandbox and existing OpenGL workloads are usable foundations. Video playback exists through mpv. Complete restoration, including any missing WebGL browser workload, remains M3.9.5. Measurement must stay inside isolation. A failed or missing workload must not be reported as success or silently replaced. Architecture rewrite is unnecessary before this milestone.

### M3.9.6 — Three-dimensional presentation

Current Angled presentation rotates the cell. Genuine plane rotation, isometric or perspective presentation, transformed hit testing, depth ordering and independent visual representations will be harder while cells mix chrome, capture and interaction. The flyout grab is the warning: a complete decorated cell is the wrong reusable object. A content/presentation split for the representative preview should precede or accompany this milestone.

### M3.9.7 — Responsive high-resolution composition

Logical and physical size, High-DPI rendering and user-configurable presentation already exist in part through nested scale checks and taskbar preferences. Responsive composition should treat one geometry owner as authoritative. Understand the current metrics and QML split before changing high-resolution layout.

## Recommended sequence

1. Correct the M3.9.4.1 flyout presentation boundary.
2. Restore M3.9.5 workloads inside isolation, using the existing capture and measurement paths.
3. Before or during M3.9.6, make window content reusable independently of taskbar chrome.
4. Before M3.9.7, settle taskbar geometry ownership.

Do not attach those later decompositions to the M3.9.4.1 correction unless the correction cannot be made safely without them.

Later implementation followed the M3.9.4.1 and M3.9.5 brief: flyout preview content, isolated OpenGL workloads for feature validation, and Isometric and Perspective Angled cards. This page remains the post-M3.9.4 assessment.
