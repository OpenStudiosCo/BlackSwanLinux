# Taskbar organisation

M3.9 separates the identities and orders that the taskbar uses. Black Swan owns organisation. The compositor owns stacking, focus and Show Desktop.

## Separate state

| State | Owner | Lifetime |
| --- | --- | --- |
| Window identity | KWin UUID | While the window exists |
| Application identity | Desktop-entry ID | Durable preference key |
| Representation | `desktop.toml` Preview / Icon / Hidden | Durable |
| Presentation layout | `desktop.toml` Flat / Stacked / Angled, with Isometric or Perspective style | Durable |
| User taskbar order | `TaskbarOrganisation` | Current compositor session |
| Manual stack membership | `TaskbarOrganisation` | Current compositor session |
| Workspace membership | Compositor | Window lifetime |
| Compositor stacking and focus | KWin | Window lifetime |

Application preferences are not used for window-level order or stacks. Two windows of one application may sit in different places or different stacks.

## Placement of new and closed windows

A newly opened window is appended to the current user order. It is not inserted into an existing stack because its title or application matches an older window.

Closing a window removes it from its stack. A stack with one remaining window collapses to an ordinary entry in the same position. An empty stack disappears.

Hidden remains an application presentation preference. A Hidden member stays in its stack and is omitted from the taskbar. The collapsed stack uses a visible member as its representative. If every member is Hidden, the stack is absent from the taskbar until one of those applications is restored. Restoring the application returns the same stack. Hidden does not dissolve the group.

## Persistence

Order and stacks are written to `$XDG_RUNTIME_DIR/blackswan-taskbar.json`. That file can restore organisation after a shell restart in the same compositor session, because the KWin window UUIDs are still valid.

The file is not stored in `desktop.toml`. Window UUIDs, PIDs and compositor handles are not durable application preferences. Organisation does not survive a full logout or reboot. A later session starts from compositor discovery order.

## Drag and keyboard organisation

A left-button drag begins after the platform drag threshold, measured in screen space so an Isometric hover settle on press cannot start a drag. Dropping on the centre of another entry groups or adds to a stack. Dropping beside an entry reorders. Escape cancels the drag and restores the previous order.

Ctrl+Left and Ctrl+Right, and the window-menu actions Move left and Move right, provide the keyboard alternative. Stack with next, Remove from stack and Ungroup stack are menu actions.

Ordinary click, overflow scrolling and overlay controls keep their existing behaviour. Dragging a window reorders it. When the bar overflows, dragging the unused strip along the bottom of the window area still scrolls.

## Stack presentation

A manual stack is independent of the Stacked layout. The collapsed entry shows the active member, or the first member, a count badge and restrained overlapping edges so the group is recognisable without hover. Flat and Stacked keep that count at the leading corner. Angled cards place the count on the visible face of the card, because neighbouring cards can overlap the leading edge. The count stays upright. Left-click expands the stack. Right-click opens the representative window menu, which also contains stack actions.

M3.9.4 keeps that collapsed representative in the taskbar when focus moves to another member of the same stack. Activation reapplies organisation so the newly active member becomes visible and the previous representative is hidden. A stack must not disappear merely because its representative changed. Expanding a stack keeps the originating representative on the taskbar until the flyout closes. See [window inventory](window-inventory.md).

M3.9.2 keeps those stacks working in Compact, Full Width and Floating Islands. M3.9.1 keeps that representative in the taskbar while the stack is expanded. The anchor stays at the same place, keeps its count, and uses a restrained accent so the flyout remains attached to its origin. Neighbouring entries do not shift. Expanding no longer reparents the representative into the flyout.

The flyout shows each visible member. Non-representative members move into the flyout and keep their existing capture streams. Those flyout cells hide the taskbar stack chrome, including the count badge. The representative remains on the taskbar with its live stream, count badge and overlapping edges. The flyout representative tile presents the reusable preview content, not a grab of the decorated taskbar cell, so it does not open another stream and it does not copy the taskbar count badge. Hidden members do not keep a second live stream. Nested stacks are not supported.

When window titles are shown, a collapsed stack displays the representative title. Expanded members each show their own window title. The count badge stays on the taskbar anchor and is not copied onto flyout members. Title text is presentation only: changing a title does not change stack ownership, order or capture streams.

The expanded stack is a transient popup. Clicking the origin, another taskbar entry, a member, the desktop, another application, Services, quick settings, Show Desktop, a workspace change or Escape dismisses it. Opening Services while a stack is expanded also dismisses the flyout. Escape while the flyout is open closes the flyout only and does not close Services. If Services still holds the keyboard, that Escape collapses the stack and leaves Services open. The nested test harness delivers one synthetic Escape to the focused window and forwards it to the taskbar only when that first delivery leaves the popup state unchanged. A temporary overlay above application windows receives outside clicks while the flyout is open. It is not a permanent full-screen input surface.

Activating a member in the flyout activates that window and closes the flyout. Expanding or collapsing a stack does not close every member. Dragging a member out of the flyout onto the taskbar detaches it. Context-menu detach and ungroup remain available.

Creating a stack leaves the new group collapsed. Closing the flyout restores the taskbar surface to its closed height.

## M3.9.4.1 flyout preview

The representative window inside the expanded flyout now shows the window preview without the taskbar stack count badge. Other flyout members already appeared as individual window previews.

[`PreviewContent.qml`](../../src/shell/qml/PreviewContent.qml) holds the reusable window surface: live capture, icon fallback and capture state. Taskbar chrome, including the count badge and overlapping stack edges, stays on [`PresentationCell.qml`](../../src/shell/qml/PresentationCell.qml). The flyout representative tile in [`PresentationShell.qml`](../../src/shell/PresentationShell.qml) grabs that content item. The taskbar anchor keeps its count while the flyout is open. M3.9.4.1 nested checks and screenshots cover this separation.
