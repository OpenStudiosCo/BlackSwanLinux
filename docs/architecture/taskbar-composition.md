# Taskbar composition

M3.9.2 separates three independent taskbar preferences: arrangement, height and preview presentation. Changing one does not reset another.

The production shell remains [`PresentationShell.qml`](../../src/shell/PresentationShell.qml). Compact is the default arrangement and 136 px remains the default height until a later review chooses otherwise.

## Preferences

Stored in `~/.config/blackswan/desktop.toml`:

```toml
[taskbar]
composition = "compact"
height = 136
layout = "flat"
angled_style = "isometric"
```

| Key | Values | Default |
| --- | --- | --- |
| `composition` | `compact`, `full-width`, `floating-islands` | `compact` |
| `height` | `80`, `104`, `136`, `168` presets; other values from 72 to 220 still load | `136` |
| `layout` | `flat`, `stacked`, `angled` | `flat` |
| `angled_style` | `isometric`, `perspective` | `isometric` |

When Angled is selected, Taskbar settings offer the style choice. Perspective still uses optional `angled_yaw`, `angled_pitch`, `angled_depth` and `angled_hover`. Isometric uses `isometric_preset` (`taskbar` or `reference`), `isometric_material` (`restrained` or `illuminated`) and optional face, thickness, depth, rise, overlap, hover and edge values. Missing or invalid values use the safe defaults. Switching style does not clear stacks or other preferences.

Missing `composition` keeps compatibility with the older `floating` flag: `floating = false` becomes Full Width. Invalid composition names fall back to Compact. Existing keys survive a rewrite. Appearance integration still uses `kdeglobals`.

Control Panel Taskbar settings, the taskbar context menu and the desktop harness all write the same `DesktopConfig` properties. Changes apply immediately and persist across shell restart.

## Regions

The taskbar is three logical regions that share one metrics implementation.

| Region | Contents |
| --- | --- |
| Services | Black Swan Services launcher and its existing open, hover and active states |
| Tasks | Live previews, manual stacks, Flat / Stacked / Angled placement, overflow |
| System | Tray, clock, date, quick settings, Show Desktop and existing status indicators |

The regions share padding, height, corner treatment and typography tokens from [`TaskbarMetrics`](../../src/lib/presentation/taskbarmetrics.cpp). Compact width and island placement are currently completed in [`PresentationShell.qml`](../../src/shell/PresentationShell.qml) from those tokens and the live task and System measurements. Compact and Full Width draw one continuous surface. Floating Islands draw three surfaces from the same [`TaskbarSurface.qml`](../../src/shell/qml/TaskbarSurface.qml) treatment. The post-M3.9.4 [architectural assessment](assessment.md) records that split as a geometry-ownership concern for later high-resolution work.

## Arrangements

**Compact** keeps a content-sized dock on a layer surface 24 px narrower than the output. The visible chrome grows and shrinks with Services, tasks and System, including the region gaps and splits, stays centred, and never exceeds that surface. The closed height remains the configured preset. Overflow starts only after that chrome reaches the surface width.

**Full Width** anchors the layer surface to the left, right and bottom edges. Services stays at the left, System at the right, and Tasks uses the remaining width. Preview cells keep their configured aspect ratios rather than stretching to fill spare space.

**Floating Islands** anchors Services near the bottom-left, System near the bottom-right, and centres Tasks when space allows. An empty Tasks island is hidden. Side islands keep a minimum gap. If the centre island cannot stay centred, it shifts and then uses existing compaction and overflow.

The implementation uses one layer-shell surface. Compact and Full Width mask input to the visible chrome. Floating Islands mask input to the three island rectangles so the gaps remain desktop space. While a menu, flyout, Services window or other overlay is open, the mask is cleared and the surface grows upward just enough for that overlay. The exclusive zone stays at the closed height.

A full-width exclusive zone is still reserved for Floating Islands because the layer-shell protocol used here takes one rectangular exclusion. Maximised windows therefore stop above the island row even where wallpaper is visible between islands.

## Height

| Preset | Logical height |
| --- | --- |
| Small | 80 px |
| Medium | 104 px |
| Large | 136 px |
| Spacious | 168 px |

Height drives launcher size, preview inner height, clock and date type, tray hit targets, Show Desktop, padding and split length. Compact and Islands keep a 12 px difference between the closed surface and the visible chrome so the dock can float; Full Width uses the full closed height. Spacious uses a two-row System layout. Smaller presets keep a single row so existing tray geometry stays stable.

The clock and date scale with the user's font. The System region keeps a minimum Tasks width so a large font cannot collapse the window strip to zero. The clock elides when that reservation binds; the tooltip still carries the full time.

Geometry is computed from the actual output size. Screen height is never derived from width or a fixed aspect ratio.

## Popups

Menus, the stack flyout, quick settings and taskbar settings are contained with `PopupPlacement`. After arrangement or height changes, open transients are dismissed so they cannot remain attached to a stale anchor. The closed bar stays bottom-anchored when the layer surface grows for an overlay.

## Capture

Arrangement and height change presentation geometry only. They do not create a second capture architecture or a second stream for the same window. Existing scheduling, fullscreen suspension and stream retirement remain in force.

## Testing and demonstration

[`tools/desktop-showcase/run.py`](../../tools/desktop-showcase/run.py) captures the nested desktop, rebuilds a local gallery and can leave one review session running. The primary matrix is 4 resolutions × 3 arrangements × 4 heights × 4 treatments = 192 configurations. Generated screenshots stay under `experiments/m3.9.5-results/desktop-showcase/` and are not production source.

```sh
python3 tools/desktop-showcase/run.py --matrix
python3 tools/desktop-showcase/run.py --resolution 1920x1200
python3 tools/desktop-showcase/run.py --scaled
python3 tools/desktop-showcase/run.py --showcase
python3 tools/desktop-showcase/run.py --gallery
python3 tools/desktop-showcase/run.py --resume
python3 tools/desktop-showcase/run.py --failed
python3 tools/desktop-showcase/run.py --leave-running --resolution 1280x720 --composition floating-islands --height 104 --presentation flat
```

Primary captures use a visible nested output. Supplementary scale captures use a headless nested output, because `kscreen-doctor` applies compositor scale there. A windowed nested output on the current infrastructure can record a requested scale without changing the logical size. Nested refresh reports follow the nested output and are not physical panel measurements.

## Limitations

- Nested geometry, scaling and interaction checks are not physical hardware results. AMD A9, Intel Iris Xe native-session, battery, thermal, touch and convertible behaviour remain future physical tests.
- Floating Islands still reserve a full-width exclusive zone, so maximised windows stop above the island row.
- Compact remains the default pending visual review of the new arrangements.
- M3.9.3 promoted selected showcase captures into public `docs/screenshots/`. The bulk gallery remains a generated artefact.
- M3.9.4 keeps logical task membership independent of arrangement, height and presentation. Changing those preferences must not drop a live window or manual stack from the inventory.
- The expanded-stack flyout presents each member from reusable preview content. The taskbar count badge stays on the taskbar anchor. See [taskbar organisation](taskbar-organisation.md#m3941-flyout-preview).
- Angled overlay controls stay upright on the projected cards. Isometric displays may extend above the taskbar chrome; the reserved work area stays the taskbar height. Painter's order cannot resolve intersecting card planes. Angled stack counts sit on the visible face of the card because neighbouring cards can overlap the leading edge. Flat remains the default presentation pending visual review.
- 1280×720 Floating Islands at Medium is usable but tight. Spacious reserves 168 px, about 23% of a 720 px tall output.
- Native 4K at 100% scale keeps logical control sizes, so Small and Medium look physically small on a 4K screenshot. Large or Spacious uses that workspace more confidently.
- Showcase captures wait for a painted clock. A geometry-only pass is not treated as proof that the System region rendered.
