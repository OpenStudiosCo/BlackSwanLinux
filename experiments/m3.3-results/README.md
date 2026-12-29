# M3.3 responsive presentation results

Recorded on 30 December 2026 in headless KWin 6.8.4 sessions on the development workstation (NVIDIA RTX 3080). Findings are summarised in [presentation.md](../../docs/architecture/presentation.md#m33-results).

| File | Contents |
| --- | --- |
| [presentation-test-1280x720.json](presentation-test-1280x720.json) | 56 integration and robustness checks |
| [presentation-compat-1280x720.json](presentation-compat-1280x720.json) | Compatibility and state restoration at 1280x720 |
| [presentation-compat-1920x1080.json](presentation-compat-1920x1080.json) | Compatibility and state restoration at 1920x1080 |
| [presentation-perf-1280x720.json](presentation-perf-1280x720.json) | Frame pacing and resource use at 1280x720 |
| [presentation-perf-1920x1080.json](presentation-perf-1920x1080.json) | Frame pacing and resource use at 1920x1080 |

Screenshots:

- [Flight towards the taskbar](screenshots/flight-minimize.png) and [back to the desktop](screenshots/flight-restore.png), in slow motion.
- [Context menu](screenshots/context-menu.png).
- [Demo session with --debug](screenshots/demo-debug.png).
- [Scale above and Reflow below](screenshots/scale-vs-reflow.png) for Konsole, Dolphin, Firefox, Kate, GNOME Text Editor, mpv and the cube.
- [Shell-only probe with a cached image](screenshots/shell-only-cached.png).
- Before, reflowed and after for every compatibility case in `screenshots/presentation-compat-*`.

Reproduce with:

```sh
experiments/custom-shell/m33.py build
experiments/custom-shell/m33.py test --headless --no-build
experiments/custom-shell/m33.py compat --headless --no-build --size 1920x1080
experiments/custom-shell/m33.py perf --headless --no-build
```
