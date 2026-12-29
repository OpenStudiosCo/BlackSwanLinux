# M3.3.1 results

Recorded on 30 December 2026 in headless KWin 6.8.4 sessions on the development workstation (NVIDIA RTX 3080). Findings are in [framework-integration.md](../../docs/architecture/framework-integration.md). The M3.3 results remain in [m3.3-results](../m3.3-results/README.md).

| File | Contents |
| --- | --- |
| [m33-lifecycle-reproduction.txt](m33-lifecycle-reproduction.txt) | The M3.3 flight lifecycle failure |
| [m331-test-1280x720.json](m331-test-1280x720.json) | 65 compositor lifecycle and visual checks |
| [presentation-test-1280x720.json](presentation-test-1280x720.json) | The 56 M3.3 checks on M3.3.1 |
| [presentation-compat-1280x720.json](presentation-compat-1280x720.json) | Reflow with six applications |
| [m331-perf-1280x720.json](m331-perf-1280x720.json) | M3.3.1 measurements |
| [m331-perf-baseline-1280x720.json](m331-perf-baseline-1280x720.json) | The same measurements on M3.3 |
| [qml-profile-before.json](qml-profile-before.json) | QML event counts before the rendering changes |
| [qml-profile-after.json](qml-profile-after.json) | QML event counts after them |

```sh
experiments/custom-shell/m33.py build
experiments/custom-shell/m331.py test --headless --no-build
experiments/custom-shell/m331.py perf --headless --no-build
experiments/custom-shell/m331.py perf --headless --no-build --baseline
```
