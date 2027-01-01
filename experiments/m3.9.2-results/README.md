# M3.9.2 results

Adaptive taskbar composition, responsive design and desktop showcase.

The production shell remains `PresentationShell.qml`. Compact at 136 px is still the default pending visual review. M3.9.3 later promoted selected captures from this milestone into public `docs/screenshots/`. The bulk gallery remains a generated artefact.

## What changed

- Compact, Full Width and Floating Islands arrangements
- Small 80, Medium 104, Large 136 and Spacious 168 height presets
- Shared `TaskbarMetrics` geometry
- Larger Services launcher and System region, driven by height rather than a global scale transform
- Persistence in `~/.config/blackswan/desktop.toml`
- Control Panel and taskbar context menu controls

See [taskbar composition](../../docs/architecture/taskbar-composition.md).

## Evidence

| Artefact | Location |
| --- | --- |
| M3.9.1 baselines | `baseline/` |
| Primary 144-configuration captures | `desktop-showcase/screenshots/` |
| Scaled captures | `desktop-showcase/scaled/` |
| Curated showcase A–I | `desktop-showcase/scenarios/` |
| Local gallery | `desktop-showcase/index.html` |

Open the gallery from a file URL. It loads `gallery-data.js` and does not need a web server. A local `python3 -m http.server` also works.

The gallery currently lists 175 records: 8 M3.9.1 baselines, 144 primary configurations, 4 scaled captures and the curated showcase shots.

## Matrix

Primary windowed nested captures at 100% scale:

| Resolution | Expected | Passed | Failed | Blocked |
| --- | ---: | ---: | ---: | ---: |
| 1280×720 | 36 | 36 | 0 | 0 |
| 1920×1080 | 36 | 36 | 0 | 0 |
| 1920×1200 | 36 | 36 | 0 | 0 |
| 3840×2160 | 36 | 36 | 0 | 0 |
| Total | 144 | 144 | 0 | 0 |

Windowed nested outputs reported about 89.91 Hz, matching the host panel report. That is not a physical 90 Hz measurement.

## Display scaling

Headless nested KWin applied compositor scale. Screenshots stayed at the requested physical size.

| Requested | Logical desktop | Reported scale | Screenshot |
| --- | --- | --- | --- |
| 1920×1080 at 125% | 1536×864 | 1.25 | 1920×1080 |
| 1920×1200 at 125% | 1536×960 | 1.25 | 1920×1200 |
| 3840×2160 at 150% | 2560×1440 | 1.5 | 3840×2160 |
| 3840×2160 at 200% | 1920×1080 | 2 | 3840×2160 |

Headless nested outputs reported 60 Hz. A windowed nested output recorded `kscreen-doctor` scale requests in `kwinoutputconfig.json` without changing the logical size. KWin `--scale` enlarged the nested framebuffer and left scale at 1, so it was not used.

## Visual review

Baseline M3.9.1 captures used a 48 px Services control and a compact clock. The redesigned launcher and System region now scale with taskbar height. Compact Large at 1280×720 keeps a readable launcher label and a larger clock. Full Width leaves spare space rather than stretching previews. Floating Islands hide an empty Tasks surface and keep wallpaper visible between regions.

Remaining concerns:

- 1280×720 Floating Islands at Medium is tight.
- Spacious on a 720 px output reserves 168 px plus margins, about 23% of the screen.
- Native 4K still leaves a large workspace; preview cells grow with height but do not fill the extra width.
- Nested Konsole sessions now wait briefly and clear the startup PipeWire message before printing repository content.
- One 4K 200% scaled capture initially recorded an empty System island. A later capture of the same configuration painted the clock and tray. Showcase verification now fails a screenshot whose clock region has no light text.
- Inspect remains a Services page without a completed object view. The interaction capture shows that existing page.

Recommended presets from the nested captures, not automatic defaults:

| Display profile | Arrangement | Height | Presentation |
| --- | --- | --- | --- |
| Entry-level laptop | Compact | Small or Medium | Flat |
| Everyday desktop | Full Width | Medium | Flat |
| Productivity laptop | Floating Islands | Medium | Angled |
| Native 4K | Floating Islands | Large or Spacious | Stacked or Angled |
| Scaled 4K | Floating Islands | Medium | Flat |

A future first-run helper could recommend these from logical size. This milestone does not select them automatically.

## Regression

`python3 tests/desktop/m341.py regression --no-build --results experiments/m3.9.2-results/regression/pass-e` and `pass-f` both completed. Each pass recorded unit tests 15/15, specification 487/487 at 1280×720 and 1920×1080, and `m392` 50/50 at both sizes. Earlier attempts hit intermittent suite timeouts and one black reflow frame; isolated reruns of those suites passed, and the two consecutive complete passes followed.

## Reserved workspace

Closed-surface reservation, including the exclusive zone:

| Resolution | Small 80 | Medium 104 | Large 136 | Spacious 168 |
| --- | ---: | ---: | ---: | ---: |
| 1280×720 | 11.11% · 1280×640 | 14.44% · 1280×616 | 18.89% · 1280×584 | 23.33% · 1280×552 |
| 1920×1080 | 7.41% · 1920×1000 | 9.63% · 1920×976 | 12.59% · 1920×944 | 15.56% · 1920×912 |
| 1920×1200 | 6.67% · 1920×1120 | 8.67% · 1920×1096 | 11.33% · 1920×1064 | 14.00% · 1920×1032 |
| 3840×2160 | 3.70% · 3840×2080 | 4.81% · 3840×2056 | 6.30% · 3840×2024 | 7.78% · 3840×1992 |

1920×1200 keeps the same horizontal taskbar geometry as 1920×1080 and adds 120 px of vertical workspace.

Nested shell RSS on the comparison desktop was about 244 MB at 1280×720, 250 MB at 1920×1080 and 278 MB at 3840×2160. Those figures are development-host nested measurements.

## Hardware status

These results come from nested KWin sessions on the Ubuntu Yoga development host. They measure responsive layout, not Dell AMD A9 performance, physical Yoga deployment, battery, thermal or native 4K panel behaviour. No physical installation or host desktop change was performed.

## Commands

```sh
python3 tools/desktop-showcase/run.py --matrix
python3 tools/desktop-showcase/run.py --scaled
python3 tools/desktop-showcase/run.py --showcase
python3 tools/desktop-showcase/run.py --gallery
python3 tools/desktop-showcase/run.py --leave-running --resolution 1280x720 --composition floating-islands --height 104 --presentation flat
```
