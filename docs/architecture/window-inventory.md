# Window inventory

M3.9.4 treats the taskbar as a trustworthy account of the windows the desktop currently manages. Logical membership is kept separate from visual presentation.

The production shell remains [`PresentationShell.qml`](../../src/shell/PresentationShell.qml). Nested verification of this milestone is still outstanding on the current Yoga host.

## Authority

[`TaskbarOrganisation`](../../src/lib/presentation/taskbarorganisation.cpp) remains the single source of user order and manual stack membership. The compositor remains the source of window lifetime, focus and minimisation. [`KWinWindow`](../../src/platform/kwin/qml/BlackSwan/KWinWindow.qml) keeps a stable KWin UUID for each handle.

The shell does not keep a second competing inventory. Presentation code asks the organisation model which windows belong together, then decides which cell is the visible representative.

## Window identity

A managed window is identified by the KWin UUID supplied through `WinIdList`. Titles, application names, model indexes, capture stream identifiers and delegate addresses are not durable identity.

If `WinIdList` is briefly empty, the handle keeps the last non-empty UUID. Empty identifiers are ignored during organisation sync so a transient model flicker cannot drop a live window. A later non-empty UUID on the same handle replaces the cached value.

Two windows of one application remain distinct because each UUID is distinct.

## Logical ownership

Every eligible window belongs to exactly one logical entry:

- an independent task, or
- one manual stack.

An expanded flyout may show stack members again. That extra visual appearance does not create a second logical owner.

Collapsed stacks show one representative. The representative is the active shown member, otherwise the first shown member, otherwise the first remaining member. Changing the representative must not dissolve the stack or move it.

## Activation

Focus changes update the active window and the collapsed representative. They must not rebuild the inventory, reorder manually placed tasks or hide an entire stack.

`PresentationCell` reapplies organisation when a window activates or deactivates. Layout also reapplies organisation before placing cells. `visibleCells()` no longer requires the current representative to already be visible: if that cell is temporarily hidden, any other visible non-flyout member keeps the stack on the taskbar.

## Capture and presentation

Preview capture is a visual enhancement. A missing, suspended or failed preview does not remove a window from the inventory or from taskbar access.

Arrangement, height and Flat / Stacked / Angled presentation change geometry only. They do not change membership, stack identity or user order.

Overflow on this desktop is a scrollable taskbar strip. Off-screen tasks remain logical entries and stay reachable by scrolling, dragging the overflow strip or keyboard focus. Services and System stay outside that strip.

## Invariants

The organisation model can report invariant errors for the current eligible set:

- every eligible window is owned by exactly one entry
- a window is not a member of two stacks
- an independent entry contains only itself
- a stack contains at least two members
- organised windows remain in the eligible set

The nested harness can retrieve a structured inventory snapshot with `inventory`. Frame recording stays off unless a test starts it with `frames start`.

## Known limitations

The reported stack disappearance was diagnosed from the production source. It has not yet been reproduced or re-verified in a nested session on this host, because this session is running on the production Yoga laptop.

M3.9.5 remains responsible for restoring complete rendering-workload coverage.
