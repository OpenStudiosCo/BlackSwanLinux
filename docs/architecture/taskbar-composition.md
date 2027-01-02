# Taskbar composition

M3.9.2 separates three independent taskbar preferences: arrangement, height and preview presentation. M3.9.6 adds placement, Adaptive sizing, appearance and effects as further independent preferences. M3.9.6.2 adds blade titles, title sharpness and taskbar visibility as further independent preferences. M3.9.6.3 adds retracted exposure, reveal delay and retraction delay. Changing one does not reset another.

The production shell remains [`PresentationShell.qml`](../../src/shell/PresentationShell.qml). Compact is the default arrangement, Bottom is the default edge, manual Large 136 px remains the default thickness, Dark remains the default appearance, Screen edge is the default taskbar visibility, and blade titles appear on interaction until a later review chooses otherwise. M3.9.6.3 replaces conventional show/hide retraction with partial retraction that keeps application identity visible.

## Preferences

Stored in `~/.config/blackswan/desktop.toml`:

```toml
[appearance]
mode = "dark"
effects = "subtle"

[taskbar]
composition = "compact"
height = 136
edge = "bottom"
sizing = "manual"
layout = "flat"
angled_style = "isometric"
blade_titles = "interaction"
blade_title_sharpness = true
taskbar_visibility = "screen_edge"
retracted_exposure = 32
reveal_delay_ms = 1000
retract_delay_ms = 500
```

| Key | Values | Default |
| --- | --- | --- |
| `composition` | `compact`, `full-width`, `floating-islands` | `compact` |
| `height` / `thickness` | `80`, `104`, `136`, `168` presets; other values from 72 to 220 still load | `136` |
| `edge` | `bottom`, `top`, `left`, `right` | `bottom` |
| `sizing` | `manual`, `adaptive` | `manual` |
| `layout` | `flat`, `stacked`, `angled` | `flat` |
| `angled_style` | `isometric`, `perspective` | `isometric` |
| `blade_titles` | `interaction`, `always`, `never` | `interaction` |
| `blade_title_sharpness` | `true`, `false` | `true` |
| `taskbar_visibility` | `screen_edge`, `taskbar_boundary`, `always` | `screen_edge` |
| `retracted_exposure` | `16` to `72` logical pixels | `32` |
| `reveal_delay_ms` | `0` to `2000` | `1000` |
| `retract_delay_ms` | `0` to `2000` | `500` |
| `show_window_titles` | `true`, `false` | migrated into `blade_titles` |
| `appearance.mode` | `dark`, `light`, `neon` | `dark` |
| `appearance.effects` | `off`, `subtle`, `cinematic` | `subtle` |

Orientation follows the selected edge. Bottom and Top are horizontal. Left and Right are vertical. There is no separate orientation setting. `height` remains the stored thickness key; `thickness` is accepted as an alias. Missing M3.9.6 keys keep Bottom, Dark, manual sizing and Subtle effects. Missing M3.9.6.2 keys keep titles on interaction. Missing M3.9.6.3 keys keep Screen edge visibility, 32 px exposure and the default delays. A legacy `taskbar_visibility = "retractable"` value migrates to `screen_edge`. An explicit `always` value is preserved. A legacy `show_window_titles = true` key with no `blade_titles` becomes Always. A legacy `show_window_titles = false` key becomes Never.

When Angled is selected, Taskbar settings offer the style choice. Perspective still uses optional `angled_yaw`, `angled_pitch`, `angled_depth` and `angled_hover`. Isometric uses `isometric_preset` (`taskbar` or `reference`), `isometric_material` (`restrained` or `illuminated`) and optional face, thickness, depth, rise, overlap, hover and edge values. Missing or invalid values use the safe defaults. Switching style does not clear stacks or other preferences.

Missing `composition` keeps compatibility with the older `floating` flag: `floating = false` becomes Full Width. Invalid composition names fall back to Compact. Existing keys survive a rewrite. Appearance integration still uses `kdeglobals`. Hiding blade titles reclaims the bezel without restarting the shell or recreating capture streams. The live preview cover-fills the blade; the integrated bezel is the title only.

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

The implementation uses one layer-shell surface. Compact and Full Width mask input to the visible chrome. Floating Islands mask input to the three island rectangles so the gaps remain desktop space. Rendered card faces and visible blade titles add their own polygons, including Isometric overflow above the closed chrome. While a menu, flyout, Services window or other overlay is open, the mask is cleared and the surface grows just enough for that overlay.

Visibility has three modes. Screen edge is the default. The whole assembly translates toward the configured display edge until only the configured exposure remains, including application icons, blade tips, stack counts, Services and System. Previews and titles withdraw beyond the display boundary. The exclusive zone is zero so maximised windows can use the reclaimed space. Taskbar boundary keeps the housing stationary and translates the blades into that housing, using the actual chrome geometry rather than assuming the housing is flush with the display edge. Services and System stay in the housing. The exclusive zone remains the closed height. Always visible keeps the complete deployed taskbar and live previews.

A retracted interface remains an application switcher. Clicking an exposed icon activates that application immediately. Hovering an exposed surface starts the reveal timer; leaving cancels a pending reveal. The default reveal delay is 1000 ms and the default retraction delay is 500 ms. Capture and reactive illumination suspend while the housing is retracted and resume when it deploys. Input follows the remaining visible chrome, islands and blade geometry.

A full-width exclusive zone is still reserved for Floating Islands when the taskbar is Always visible or in Taskbar boundary mode, because the layer-shell protocol used here takes one rectangular exclusion. Maximised windows therefore stop above the island row even where wallpaper is visible between islands. Screen edge visibility releases that reservation.

## Placement

The selected edge sets the reserved work area, popup direction and hover emphasis. Horizontal bars keep Services on the left, Tasks in the centre and System on the right. Vertical bars place Services at the top, Tasks in the centre and System at the bottom. Popups open toward the desktop interior. Compact stays content-sized along the primary axis. Full Length spans that axis. Floating Islands keep three separate regions and the same gaps, centring and overflow rules.

Vertical layout is designed for a sidebar. Icons, preview contents, clock text, menus and tray items stay upright. Blade titles stay left-to-right readable and shear with the isometric card. The System region reflows into a compact column.

[`TaskbarMetrics`](../../src/lib/presentation/taskbarmetrics.cpp) reports primary extent, thickness, orientation and inward direction. [`TaskbarLayout`](../../src/lib/presentation/taskbarlayout.cpp) places cards along the primary axis. The shell maps those values onto layer-shell anchors rather than duplicating the taskbar.

## Height

| Preset | Logical height |
| --- | --- |
| Small | 80 px |
| Medium | 104 px |
| Large | 136 px |
| Spacious | 168 px |
| Adaptive | Derived from logical screen height and orientation; optional |

Adaptive sizing is off unless the user selects it. The scale signal is logical screen height, interpolated between the starting 720p, 1080p, 1200p, 1440p and 4K targets. A vertical bar then receives a modest extra width for landscape previews. Display scale is already present in those logical dimensions, so Adaptive does not apply a second scale factor. A manual thickness preference is left unchanged.

Height drives launcher size, preview inner height, clock and date type, tray hit targets, Show Desktop, padding and split length. Compact and Islands keep a 12 px difference between the closed surface and the visible chrome so the dock can float; Full Width uses the full closed height. Spacious uses a two-row System layout. Smaller presets keep a single row so existing tray geometry stays stable.

The clock and date scale with the user's font. The System region keeps a minimum Tasks width so a large font cannot collapse the window strip to zero. The clock elides when that reservation binds; the tooltip still carries the full time.

Geometry is computed from the actual output size. Screen height is never derived from width or a fixed aspect ratio.

## Popups

Menus, the stack flyout, quick settings and taskbar settings are contained with `PopupPlacement`. After arrangement, placement or thickness changes, open transients are dismissed so they cannot remain attached to a stale anchor. The closed bar stays on the selected edge when the layer surface grows for an overlay. Popups open toward the desktop interior and stay inside the logical output.

## Capture

Arrangement and height change presentation geometry only. They do not create a second capture architecture or a second stream for the same window. Existing scheduling, fullscreen suspension and stream retirement remain in force.

## Testing and demonstration

[`tools/desktop-showcase/run.py`](../../tools/desktop-showcase/run.py) captures the nested desktop, rebuilds a local gallery and can leave one review session running. M3.9.6 also uses [`tests/desktop/m396.py`](../../tests/desktop/m396.py) for placement, theme and showcase captures.

Ordinary development uses three tiers:

```sh
python3 tests/desktop/m3962.py quick
python3 tests/desktop/m3962.py standard
python3 tests/desktop/m3962.py extended
```

Quick runs isolated unit checks, the 1920×1080 feature suite and at most 20 compositor pointer interactions. Standard is the milestone acceptance pass: 100 deterministic pointer interactions at 1920×1080, constrained-layout checks at 1280×720, lightweight smoke tests at 1920×1200 and 3840×2160, and screenshots of changed functionality. Extended keeps 500-click stress, historical suites, the 192-configuration matrix and detailed benchmarks, and is not run during ordinary feature work. The older primary matrix remains 4 resolutions × 3 arrangements × 4 heights × 4 treatments = 192 configurations. Placement, appearance and effects make a larger theoretical matrix; that rendered matrix is optional and is not required for ordinary feature work. Cheap unit tests may still enumerate configuration combinations.

Generated screenshots stay under the matching `experiments/` results directory and are not production source.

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
- Floating Islands still reserve a full-width exclusive zone when the taskbar is Always visible, so maximised windows stop above the island row. Retractable visibility sets that exclusive zone to zero.
- Compact remains the default pending visual review of the new arrangements.
- M3.9.3 promoted selected showcase captures into public `docs/screenshots/`. The bulk gallery remains a generated artefact.
- M3.9.4 keeps logical task membership independent of arrangement, height and presentation. Changing those preferences must not drop a live window or manual stack from the inventory.
- The expanded-stack flyout presents each member from reusable preview content. The taskbar count badge stays on the taskbar anchor. See [taskbar organisation](taskbar-organisation.md#m3941-flyout-preview).
- Angled overlay controls stay upright on the projected cards. Isometric displays may extend above the taskbar chrome; the reserved work area stays the taskbar height. Painter's order cannot resolve intersecting card planes. Angled stack counts sit on the visible face of the card because neighbouring cards can overlap the leading edge. Flat remains the default presentation pending visual review.
- 1280×720 Floating Islands at Medium is usable but tight. Spacious reserves 168 px, about 23% of a 720 px tall output.
- Native 4K at 100% scale keeps logical control sizes, so Small and Medium look physically small on a 4K screenshot. Large or Spacious uses that workspace more confidently.
- Showcase captures wait for a painted clock. A geometry-only pass is not treated as proof that the System region rendered.
