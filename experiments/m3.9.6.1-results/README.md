# M3.9.6.1 results

Reliable task interaction and window titles.

This directory records the nested verification completed on the Yoga workstation. Generated Standard results, performance samples, screenshot captures, recordings and the review desktop stay in gitignored subdirectories. Baseline pointer evidence remains beside this note.

## Isolation

Unit tests and offscreen Qt checks ran through `tools/isolated.py`. Nested desktop suites, screenshot capture, performance sampling and the review desktop ran through `tools/sandbox.py`. Missing `bwrap` stops those runners. They do not fall back to the host desktop.

Host `kdeglobals`, `kwinrc` and Plasma applets hashes were unchanged across the Standard acceptance pass.

## Confirmed interaction root cause

M3.9.6 replaced the earlier large rectangular Isometric input mask with per-cell polygons. `PresentationShell.refreshInputMask()` then mapped each cell's `layoutHitPolygon` through `bar.stage.mapToItem`. Those layout-engine polygons describe the resting card in stage space. QML places the rendered Isometric card with a vertical overflow into the extra layer-shell room above the closed chrome, so the visible face sat well above the mapped polygon.

On the pre-fix 1920×1080 Floating Islands Large Isometric desktop, the chrome window began at y 166 and the tasks region at y 170. The Dolphin cell was `[813, 54, 147, 213]`. The visual centroid sat near window y 162, just above the chrome. The mapped layout polygon sat about 116 px lower, inside the chrome. Compositor EIS clicks on the visible card missed. A harness window-event click at the same visual centre succeeded, which is why earlier automated tests could pass.

Hover lift and forward movement were a secondary discrepancy: even a correctly placed resting polygon would not follow the elevated face. Existing tests also disabled hover and injected Qt events into the taskbar window, bypassing the Wayland input mask.

The correction maps `cell.renderedMaskPolygons()` from the rendered card face and optional title. Hover latches once the pointer enters the face or title and remains while the pointer stays in the cell. Hover motion freezes while the button is pressed, and activation happens on release so a legitimate press and release is not lost if the face moved.

## Baseline reproduction

`baseline_pointer.py` recorded the pre-fix compositor misses in `baseline-before.json` and `baseline-before-isometric.png`. The missed EIS labels were:

- `resting_centroid`
- `visible_top_strip`
- `immediate_enter`
- `after_hover_settled`
- `hover_lifted_top`
- `neighbour_centroid`

The harness centre click in the same session activated the intended window.

After the mask correction, `probe-after-fix.json` recorded compositor hits on those visible surfaces.

## Testing tiers

```sh
python3 tests/desktop/m3961.py quick
python3 tests/desktop/m3961.py standard
python3 tests/desktop/m3961.py test --size 1920x1080
```

Quick is unit checks plus the 1920×1080 compositor and title suite. Standard is the milestone acceptance pass. Extended historical matrices were not required for this focused change.

## Standard acceptance

One complete Standard pass succeeded in 773.3 seconds after the interaction corrections:

- Isolated unit tests and offscreen `test_qml` passed.
- `m3961.py test` recorded 74/74 at 1920×1080, including 536 compositor clicks, 0 missed clicks and 0 incorrect activations.
- The deterministic Isometric stress sequence used seed 3961 and 500 valid clicks, with 0 missed and 0 incorrect activations.
- `m3961.py test` recorded 71/71 at 1280×720, 1920×1200 and 3840×2160.
- `m396.py test` recorded 50/50 at 1920×1080.
- `m394.py test` recorded 210/210 at 1920×1080.
- `m395.py test` recorded 40/40 at 1920×1080.
- `m392.py test` recorded 50/50 at 1280×720.

An earlier Standard attempt failed one 1920×1080 stress click, `stress_120`. That miss was investigated and not silently retried. The intended face was `docs — Dolphin`. The pointer sat inside that face and above the closed chrome, so delivery depended on the polygon mask. The same seed is not comparable across runs because a genuine drag reorder is not deterministic. A later diagnostic 1920×1080 run passed 74/74, and a targeted nested probe of the same docs slot and overflow band recorded 36/36 compositor successes. The original miss was not reproduced. The later clean Standard pass is the acceptance evidence. No new production root cause was confirmed for that single unreproduced miss.

Coverage added after earlier reduced-tier gaps:

- Compositor pointer injection, including hover and overflow above the closed chrome
- Independent visual coordinates rather than exclusive reuse of the hit-test implementation
- Visual cell order rather than inventory order, so genuine drag can be checked
- Title binding-loop and island alignment regressions found during the first Standard attempt

## Window titles

`show_window_titles` defaults to true. A missing key keeps titles enabled. The setting applies immediately, persists in `desktop.toml`, and disabling titles reclaims the occupied space without restarting the shell or recreating capture streams.

Nested title checks covered default enablement, persistence, live title changes, same-application documents, Unicode, missing titles, stacks, Flat, Isometric, Perspective, horizontal and vertical placement, and Dark, Light and Neon.

## Performance

Eight-second idle samples at 1920×1080 recorded:

| Scenario | Shell CPU | Shell memory | KWin CPU | Streams | Median click latency |
| --- | --- | --- | --- | --- | --- |
| Isometric, titles, effects off | 0.88% | 120.77 MiB | 2.38% | 7 | 182.5 ms |
| Isometric, no titles, effects off | 0.75% | 123.29 MiB | 3.38% | 7 | 182.2 ms |
| Isometric, titles, Neon Cinematic | 0.88% | 124.84 MiB | 2.75% | 7 | 182.6 ms |
| Flat, titles, Neon Cinematic | 0.88% | 121.63 MiB | 3.25% | 7 | 182.1 ms |
| Isometric, titles, Cinematic, cube/swarm/field | 7.50% | 128.72 MiB | 7.37% | 10 | 243.6 ms |

Hover left layout generation and capture stream counts unchanged in the sampled idle desktops. Idle titles added no extra streams. GPU utilisation and GPU memory were not measured.

## Screenshots

Genuine nested captures of Dark, Light, Neon, Isometric, vertical placement, expanded stacks, same-application titles and titles disabled are in `screenshots/`. A quality-92 WebP comparison gallery is in `gallery/`. The public signature, appearance and placement files in `docs/screenshots/` were refreshed from those captures.

Nested Dolphin still showed a "Failed to create new window" message in isolation. Sequential launch and a longer settle did not remove it. The same message is already present on the public M3.9.6 captures. Both Dolphin directory windows remained on the taskbar.

## Motion

Spectacle recording needs the nested desktop portal, which is absent in isolation. An isolated `ffmpeg` `x11grab` attempt of the nested Wayland session produced a blank clip and was discarded. Interactive review is the motion demonstration for hover, titles and stack expansion.

## Deferred Extended coverage

The following remain available and were not required for this milestone:

- 192-configuration visual matrix
- full `m341.py` regression
- exhaustive scaling checks
- 2,304-combination rendered matrix

## Known limitations

- Nested geometry, scaling and interaction checks are not physical hardware results.
- Flat remains the default presentation pending visual review.
- Dense Isometric titles elide aggressively so neighbouring labels stay in their columns. Distinguishing filenames are preferred, but long names can still shorten.
- Vertical titles stay upright and extend toward the desktop. At 1280×720 the bar remains tight.
- The expanded flyout sits over the title strip of neighbouring cards.
- Nested Dolphin can still show a create-window error in isolation.
- GPU utilisation and GPU memory were not measured on this host.
- No usable short interaction recording was captured.
