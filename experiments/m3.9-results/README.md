# M3.9 — Interactive taskbar organisation and desktop fundamentals

Starting commit: `234a7ba` M3.8 Add selectable live-preview layouts and Services application relationships.

M3.9 makes the taskbar a user-organisable working surface. Inspect, tab transfer and widgets remain deferred. Public `docs/screenshots/` and the Cygnet prototypes were not modified. Nested sessions used isolated KWin. The host was not provisioned.

## Evidence map

| Topic | Location |
| --- | --- |
| Feature inventory | [feature-inventory.md](feature-inventory.md) |
| Implementation summary | [implementation.md](implementation.md) |
| Original menu defect | [before/](before/) |
| Corrected menus | [after/](after/) |
| Organisation and Show Desktop captures | [visual/](visual/) |
| Chronological interaction frames | [recording/](recording/), [recording.md](recording.md) |
| Functionality matrix | [functionality-matrix.md](functionality-matrix.md) |
| Tab transfer and widgets | [tab-transfer-and-widgets.md](tab-transfer-and-widgets.md) |
| Functional acceptance | [functional-acceptance.md](functional-acceptance.md) |
| Sequential regression | [regression/](regression/), [regression-results.md](regression-results.md) |
| Drag insertion and grouping | [visual/1280x720/drag-insert.png](visual/1280x720/drag-insert.png), [visual/1280x720/drag-group.png](visual/1280x720/drag-group.png) |
| Measurements | [measurements.md](measurements.md), [measure/](measure/) |
| Remaining limitations | [remaining-limitations.md](remaining-limitations.md) |

## Review session

```sh
python3 tools/sandbox.py kwin --name m39-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  --env QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins \
  -- python3 /home/repo/experiments/m3.9-results/review_session.py
```

The review desktop uses Black Swan Dark, the Perth dusk wallpaper, two Kate windows, two Konsole windows, Dolphin and System Settings. One Kate window and one Konsole window start in a manual stack. The remaining windows stay independent so reordering and grouping can be tried. A capture of the review taskbar is [visual/review-taskbar-1280x720.png](visual/review-taskbar-1280x720.png).

### Show and restore the desktop

Click the narrow control at the far right of the taskbar, next to the tray. Click it again to restore the previous windows. The desktop menu also includes Show desktop.

### Reorder windows

Drag a preview horizontally and drop it beside another entry. The dragged preview dims and a salmon insertion mark shows the proposed place. Escape cancels the drag. Ctrl+Left and Ctrl+Right, or Move left and Move right in the window menu, move the focused entry.

### Create and edit a stack

Drop one preview onto the centre of another preview to create a stack. The target shows a stronger accent border while grouping. Dropping beside an entry reorders instead. Left-click a stack to expand it. Click a member to activate that window. Right-click for Stack with next, Remove from stack and Ungroup stack. Dragging unused taskbar space still scrolls when the bar overflows.

### Presentation layouts

Services → Settings → Taskbar → Preview layout. Flat, Stacked and Angled remain available. Manual stacks are independent of the Stacked geometry.
