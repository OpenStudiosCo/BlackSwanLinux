# Window inventory

M3.9.4 treats the taskbar as a trustworthy account of the windows the desktop currently manages. Logical membership is kept separate from visual presentation.

The production shell remains [`PresentationShell.qml`](../../src/shell/PresentationShell.qml). [`TaskbarOrganisation`](../../src/lib/presentation/taskbarorganisation.cpp) remains the single organisation model. The shell does not keep a second competing inventory.

## Authority

| Concern | Owner |
| --- | --- |
| Window lifetime, focus, minimisation | KWin |
| Window identity | KWin UUID on [`KWinWindow`](../../src/platform/kwin/qml/BlackSwan/KWinWindow.qml) |
| User order and manual stacks | `TaskbarOrganisation` |
| Representative, flyout and hidden members | Presentation bar organisation pass |
| Arrangement, height and preview layout | Taskbar preferences |
| Preview capture | Capture runtime |

Presentation code asks the organisation model which windows belong together, then decides which cell is the visible representative.

## Window identity

A managed window is identified by the KWin UUID supplied through `WinIdList`. Titles, application names, model indexes, capture stream identifiers and delegate addresses are not durable identity.

If `WinIdList` is briefly empty, the handle keeps the last non-empty UUID. Empty identifiers are ignored during organisation sync so a transient model flicker cannot drop a live window. A later non-empty UUID on the same handle replaces the cached value.

Two windows of one application remain distinct because each UUID is distinct.

## Logical ownership

Every eligible window belongs to exactly one logical entry:

- an independent task, or
- one manual stack.

An expanded flyout may show stack members again. That extra visual appearance does not create a second logical owner.

Collapsed stacks show one representative. When the stack is collapsed, the representative is the active shown member, otherwise the first shown member, otherwise the first remaining member. Changing the representative must not dissolve the stack or move it.

While a stack is expanded, the representative that was visible at expansion stays on the taskbar. Focus may move, but the originating anchor does not disappear into the flyout. The flyout representative preview is a cached grab of that taskbar cell. An outstanding M3.9.4.1 issue records that this grab currently includes the taskbar stack count badge. See [taskbar organisation](taskbar-organisation.md#outstanding-m3941-issue).

## Previous disappearance

The reported failure was that a manually created stack could vanish from the taskbar after an unrelated focus change and later reappear when another application was launched.

The nested reproduction matched this M3.9.3 sequence:

1. A collapsed stack was shown only when `visibleCells()` found the current representative cell already visible.
2. The representative followed the active stack member.
3. Native activation did not reapply organisation, so a newly active member could remain `organisationHidden`.
4. `visibleCells()` then dropped the stack.
5. A later launch ran organisation sync, which reapplied organisation and made the stack reappear.

A second related failure appeared after hidden-member activation: a later layout pass could run without reapplying organisation, so the Tasks region collapsed even though the windows still existed.

Floating Islands also hid the Tasks island when `visibleTaskCount` counted Qt effective visibility. A hidden ancestor made live tasks look absent.

Existing M3.9 and M3.9.1 tests did not catch the original report because harness `organise` commands always reapplied organisation, and they did not activate a collapsed non-representative member through compositor focus.

## Activation and layout

Focus changes update the active window and, when the stack is collapsed, the representative. They must not rebuild the inventory, reorder manually placed tasks or hide an entire stack.

`PresentationCell` reapplies organisation when a window activates or deactivates. Layout also reapplies organisation before placing cells. `visibleCells()` no longer requires the current representative to already be visible: if that cell is temporarily hidden, any other shown non-flyout member keeps the stack on the taskbar.

Logical task count is independent of Qt effective visibility. Floating Islands uses that count to keep a populated Tasks island present.

Cell width still follows the preview aspect and the available taskbar room. The per-cell maximum uses a membership count that is not rewritten from a width-driven layout pass, so cell-width bindings cannot loop. A later layout turn refreshes that sizing count after membership has settled.

## Capture and presentation

Preview capture is a visual enhancement. A missing, suspended or failed preview does not remove a window from the inventory or from taskbar access.

Arrangement, height and Flat / Stacked / Angled presentation change geometry only. They do not change membership, stack identity or user order.

Overflow on this desktop is a scrollable taskbar strip. Off-screen tasks remain logical entries and stay reachable by scrolling, dragging the overflow strip or keyboard focus. Services and System stay outside that strip.

## Invariants

The organisation model reports invariant errors for the current eligible set:

- every eligible window is owned by exactly one entry
- a window is not a member of two stacks
- an independent entry contains only itself
- a stack contains at least two members
- organised windows remain in the eligible set

The nested harness retrieves a structured inventory snapshot with `inventory`. Frame recording stays off unless a test starts it with `frames start`. Ordinary desktop sessions do not record frames or emit inventory diagnostics.

## Diagnostics

The inventory snapshot distinguishes:

- eligible windows
- independent tasks
- stack membership
- visible representatives
- hidden stack members
- overflowed strip members
- capture state
- invariant errors

A closed window disappears from the compositor and from the eligible set. A hidden stack member remains eligible and accounted for. A failed preview remains an eligible task. An overflowed task remains a logical entry on the scrollable strip.

## Known limitations

- Nested geometry, scaling and interaction checks are not physical hardware results.
- Overflow remains a scrollable strip rather than a separate overflow menu.
- Frame recording inspects QML presentation state. It is not a pixel-level recording of every compositor frame.
- Hidden remains an application presentation preference. A stack whose members are all Hidden stays organised and absent from the taskbar until one of those applications is restored.
- The M3.3.1 concurrent reflow check records each static preview hue only after that preview is filled. A placeholder sample is not a valid reference for the later hue comparison.
- M3.9.5 remains responsible for restoring complete rendering-workload coverage. No WebGL browser workload is present in this repository.
- The expanded-stack flyout currently shows the taskbar stack count badge on the representative preview. M3.9.4.1 is reserved for that visual correction.
