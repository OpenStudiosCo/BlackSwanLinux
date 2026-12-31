# Taskbar organisation

M3.9 separates the identities and orders that the taskbar uses. Black Swan owns organisation. The compositor owns stacking, focus and Show Desktop.

## Separate state

| State | Owner | Lifetime |
| --- | --- | --- |
| Window identity | KWin UUID | While the window exists |
| Application identity | Desktop-entry ID | Durable preference key |
| Representation | `desktop.toml` Preview / Icon / Hidden | Durable |
| Presentation layout | `desktop.toml` Flat / Stacked / Angled | Durable |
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

A left-button drag begins after the platform drag threshold. Dropping on the centre of another entry groups or adds to a stack. Dropping beside an entry reorders. Escape cancels the drag and restores the previous order.

Ctrl+Left and Ctrl+Right, and the window-menu actions Move left and Move right, provide the keyboard alternative. Stack with next, Remove from stack and Ungroup stack are menu actions.

Ordinary click, overflow scrolling and overlay controls keep their existing behaviour. Dragging a window reorders it. When the bar overflows, dragging the unused strip along the bottom of the window area still scrolls.

## Stack presentation

A manual stack is independent of the Stacked layout. The collapsed entry shows the active member, or the first member, and a count badge. Left-click expands the stack. Right-click opens the representative window menu, which also contains stack actions.

The expanded flyout reparents the existing member cells, so it reuses their capture streams. Hidden members do not keep a second live stream. Nested stacks are not supported.

Activating a member in the flyout activates that window only. Expanding or collapsing a stack does not close or activate every member.

Show Desktop collapses an expanded stack and dismisses shell menus so the desktop surface is reachable. Escape also collapses an expanded stack.
