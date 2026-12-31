# M3.8 — Window presentation and application relationships

Starting commit: `e09c5b2` M3.7.1 desktop capability boundaries and native integration.

This milestone returns to Black Swan feature work. It adds selectable live-preview layouts, completes compact overlay access, and joins applications, windows and processes in Services. Flat remains the production default.

Public `docs/screenshots/` and the Cygnet prototypes were not modified. Nested sessions used isolated KWin. The host was not provisioned.

## Evidence map

| Topic | Location |
| --- | --- |
| Feature inventory | [feature-inventory.md](feature-inventory.md) |
| Implementation summary | [implementation.md](implementation.md) |
| KWin crash investigation | [kwin-crash.md](kwin-crash.md) |
| Presentation comparison | [presentation-comparison.md](presentation-comparison.md) |
| Visual captures | [visual/](visual/) |
| Services examples | [visual/1280x720/services-overview-1280x720.png](visual/1280x720/services-overview-1280x720.png), [visual/1280x720/services-details-1280x720.png](visual/1280x720/services-details-1280x720.png) |
| Functional acceptance | [functional-acceptance.md](functional-acceptance.md) |
| Sequential regression | [regression/](regression/), [regression-results.md](regression-results.md) |
| Isolated diagnostic rerun | [regression-diagnostic/](regression-diagnostic/) |
| Measurements | [measurements.md](measurements.md), [measure/](measure/) |
| Remaining limitations | [remaining-limitations.md](remaining-limitations.md) |

## Recommended default

Keep **Flat**. Stacked is the stronger compact alternative. Angled is available for evaluation. Do not change the default without later design approval.

## Review session

```sh
python3 tools/sandbox.py kwin --name m38-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  --env QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins \
  -- python3 /home/repo/experiments/m3.8-results/review_session.py
```

The review desktop uses Black Swan Dark, the Perth dusk wallpaper, two Kate windows, Konsole, Dolphin and System Settings. A capture of the populated review desktop is [visual/review-1280x720.png](visual/review-1280x720.png).

### Switching layouts

1. Open Services from the taskbar.
2. Open Settings, then Taskbar.
3. Choose Flat, Stacked or Angled under Preview layout.
4. The change applies without restarting the shell.

Restore defaults returns Flat.

### Exploring stacked and angled previews

Hover or keyboard-focus a preview to raise it and reveal overlay controls. Left and Right move focus. Enter or Space activates or minimizes. Escape dismisses menus.

### Overlay controls

Hover a preview. Close is on the cell. Menu and New Window appear when they fit. If the cell is too narrow or overlapped, the window-actions control opens the same menu. Closing asks the application to close the window.

### Application relationships

Overview groups confirmed applications and lists their windows and processes. Select an application, window or process to open Details. Unresolved windows stay unresolved. Background processes remain separate.

### Returning to Flat

In Services → Settings → Taskbar, choose Flat, or Restore defaults.
