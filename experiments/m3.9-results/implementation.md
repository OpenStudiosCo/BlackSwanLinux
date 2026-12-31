# M3.9 implementation summary

Starting commit: `234a7ba` M3.8 Add selectable live-preview layouts and Services application relationships.

M3.9 makes the taskbar a user-organisable working surface and closes everyday desktop gaps. Inspect, tab transfer and widgets remain deferred.

## Menu positioning

The original defect was a last-cell taskbar menu opening past the right edge of the output. Earlier tests checked the menu against the grown taskbar window. Layer-shell windows report `x`/`y` as 0, so a window-local rectangle was not proof that the menu was on the output.

Shared `PopupPlacement` now places and contains shell-owned popups. The taskbar grows only enough for the open overlay. Desktop menus open on a full-output overlay layer. Combo boxes use contained item popups. Tray and clock tooltips stay inside the taskbar.

Before: [before/1280x720/flat-last.png](before/1280x720/flat-last.png). After: [after/1280x720/flat-last.png](after/1280x720/flat-last.png). After recapture at 1280, 1024 and 1920, `off_output` is empty.

## Show Desktop

`ShowDesktop` talks to `org.kde.KWin` `showDesktop` / `showingDesktop`. The taskbar control uses the existing Breeze `dashboard-show` icon. The desktop menu includes Show desktop. The indicator follows compositor state, including external nested D-Bus changes. Previously minimised windows stay minimised. A window opened during Show Desktop remains. Activating Show Desktop collapses an expanded stack.

Nested KWin starts with `--no-global-shortcuts`, so Meta+D was not validated here. Black Swan does not register a second shortcut.

## Organisation

`TaskbarOrganisation` owns user order and manual stacks. Application preferences stay in `desktop.toml`. Runtime persistence uses `$XDG_RUNTIME_DIR/blackswan-taskbar.json` and KWin window UUIDs.

Users can drag to reorder, drop onto another entry to create or join a stack, and use Move left / Move right / Stack with next / Remove from stack / Ungroup. Escape cancels a drag. Ctrl+Left and Ctrl+Right nudge the focused entry. While dragging, the source preview dims, a salmon insertion mark shows a reorder, and a grouping target takes a stronger accent border.

A collapsed stack shows a representative preview and a count badge. Left-click expands a flyout that reparents the existing member cells. Hidden members stay in the stack and are omitted from the bar until restored.

## Additional corrections found during review

- Hidden application members no longer hide the rest of a mixed stack.
- Show Desktop now collapses an expanded stack so the desktop surface is reachable.
- Menu tests now require compositor-mapped output coordinates.
