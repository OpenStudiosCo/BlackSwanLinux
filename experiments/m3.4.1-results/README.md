# M3.4.1 results

Recorded on 30 December 2026. The design is described in [theming.md](../../docs/architecture/theming.md#m341-integration) and [ubuntu-26.04.md](../../docs/development/ubuntu-26.04.md#m341-session). The behaviours covered are listed in the [desktop specification](../../docs/specification.md).

## Regression

Headless KWin 6.8.4 sessions on the development workstation. Every check passed. Files are in [regression](regression), summarised in [regression.json](regression/regression.json).

| Suite | 1280x720 | 1920x1080 |
| --- | --- | --- |
| `m32.py test` on `ScheduledShell` | 60 | 60 |
| `m33.py test` | 56 | 56 |
| `m331.py test` | 65 | 65 |
| `m340.py test` | 24 | 24 |
| `m341.py capture` | 60 | 60 |
| `m341.py test` | 63 | 63 |
| `m341.py persist` | 14 | 14 |
| Specification references | 188 | 188 |

The seven unit test groups also passed.

## Ubuntu 26.04

KWin 6.6.7 with software rendering in the virtual machine. Every check passed. Files are in [vm](vm).

| Phase | Checks |
| --- | --- |
| `blackswan-session`, 1280x720 | 87 |
| `blackswan-1080p`, 1920x1080 | 63 |
| `blackswan-flight` | 14 |
| `blackswan-nolock` | 6 |
| `blackswan-monitor` | 6 |
| `plasma-session`, 1280x720 | 70 |
| `integration` | Unit and benchmark tests, `scenario.py kwin minimize`, `m32.py test` (60), `m341.py test` (63) and `m341.py persist` (14) |

Screenshots: [1280x720](vm/screenshots/blackswan-1280x720-previews.png), [1920x1080](vm/screenshots/blackswan-1920x1080-previews.png) and the [presentation menu](vm/screenshots/blackswan-1280x720-menu.png).

```sh
experiments/custom-shell/m341.py regression --results build/regression/run1
provisioning/ubuntu-26.04/vm.py test --results build/vm/results/run1 \
  --only blackswan-session,blackswan-1080p,blackswan-flight,blackswan-nolock,blackswan-monitor,plasma-session,integration
```
