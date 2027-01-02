# M3.9.6.2 results

Blades, integrated bezels and the retractable taskbar.

Public screenshots remain the M3.9.6.1 set until the new appearance has been reviewed. The populated Top retractable Neon review desktop is running in nested session `m3962-run-1920x1080-20270102-125251`. Hover the top-left corner to deploy the housing.

## Testing tiers

- Quick: unit checks, 1920×1080 feature suite, at most 20 pointer interactions.
- Standard: unit checks, 100 pointer interactions at 1920×1080, 1280×720 constrained layout, lightweight 1920×1200 and 3840×2160 smoke tests.
- Extended: 500-click stress, historical suites and detailed matrices. Not run for this close-out.

## Current Standard close-out

Recorded in `standard-revised/`.

| Job | Result |
| --- | --- |
| Isolated units | pass |
| 1920×1080, 100 pointer interactions | 40 checks passed; `stress_has_zero_unexplained_misses` failed with 1 miss (`stress_10`) |
| 1280×720, 20 pointer interactions | 41 checks passed |
| 1920×1200 smoke | 39 checks passed |
| 3840×2160 smoke | 39 checks passed |

The remaining 1080p miss is preserved in `preserved-100/`. Focused reconstruction of `stress_10` later activated docs Dolphin twice. That does not clear the 100-click miss.

## Earlier 500-click evidence

Preserved in `preserved-500/`. The last complete 1920×1080 run recorded 40 passing checks and two misses, `stress_9` and `stress_444`. The 1280×720 500-click run recorded `stress_257` and `stress_417`. Those suites were not repeated.

## Focused probes

- `probe-miss/`: first reconstruction of the 500-click misses.
- `probe-miss-hold/`: 31-click seed prefix after the housing-hold correction, including clicks 9, 18 and 30.
- `probe-miss-stress10/`: reconstruction of the remaining 100-click miss.
