# M3.4.0 results

Recorded on 30 December 2026 in headless KWin 6.8.4 sessions on the development workstation. The design is described in [theming.md](../../docs/architecture/theming.md).

| File | Contents |
| --- | --- |
| [m340-test-1280x720.json](m340-test-1280x720.json) | 24 theme checks |
| [m340-shots-1280x720.json](m340-shots-1280x720.json) | Screenshots at 1280x720 |
| [m340-shots-1920x1080.json](m340-shots-1920x1080.json) | Screenshots at 1920x1080 |
| [presentation-test-1280x720.json](presentation-test-1280x720.json) | The 56 M3.3 checks on M3.4.0 |
| [m331-test-1280x720.json](m331-test-1280x720.json) | The 65 M3.3.1 checks on M3.4.0 |

Screenshots are in [screenshots](screenshots). For each scheme they show the desktop, the Services drawer and the presentation menu, followed by the review window with each icon theme candidate and font sample.

```sh
experiments/custom-shell/m33.py build
experiments/custom-shell/m340.py run --no-build
experiments/custom-shell/m340.py test --headless --no-build
experiments/custom-shell/m340.py shots --headless --no-build
experiments/custom-shell/m340.py shots --headless --no-build --size 1920x1080
```
