# M3.4.2 results

Recorded on 30 December 2026. The changes are described in [framework-integration.md](../../docs/architecture/framework-integration.md#m342-stabilisation), [theming.md](../../docs/architecture/theming.md#m342-integration), [platform-independence.md](../../docs/architecture/platform-independence.md) and [ubuntu-26.04.md](../../docs/development/ubuntu-26.04.md#m342-session). The behaviours covered are listed in the [desktop specification](../../docs/specification.md).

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
| `m342.py scripts` | 18 | 18 |
| `m342.py animations` | 40 | 40 |
| `m342.py display` | 22 | 22 |
| Specification references | 228 | 228 |

The seven unit test groups and the eight boundary checks also passed. The specification names 226 portable and 49 platform implementation checks, including those that run only in the virtual machine. The Cygnet v0.1 prototype's SHA-256 is unchanged at `5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d`.

## Animations

`m342.py animations` minimizes, restores, reflows, toggles rapidly, opens the menu and checks the taskbar state in each case:

| Case | Transitions |
| --- | --- |
| Animations enabled | Flight |
| Flight effect unloaded from outside | Immediate after the first flight notices |
| `AnimationDurationFactor=0` from `kcm_animations` | Immediate |
| `BLACKSWAN_ANIMATIONS=0` | Immediate |
| KWin animations disabled with `KWIN_EFFECTS_FORCE_ANIMATIONS=0` | Immediate |

## Display geometry

`m342.py survey` ran the display checks at eight resolutions, each at scales 1, 1.25, 1.5 and 2 and with fonts of 40, 48, 64 and 72 pt. All 174 checks passed. Details are in [m342-survey.json](m342-survey.json).

| Resolution | Cells before overflow | Largest scale with Reflow | Services drawer at 72 pt |
| --- | --- | --- | --- |
| 800x600 | 13 | 1.25 | 776x456 |
| 1024x600 | 17 | 1.5 | 1000x456 |
| 1024x768 | 17 | 1.5 | 1000x624 |
| 1280x720 | 22 | 2 | 1256x576 |
| 1366x768 | 24 | 2 | 1342x624 |
| 1920x1080 | 34 | 2 | 1786x936 |
| 2560x1440 | 47 | 2 | 1786x1296 |
| 720x1280 | 11 | 2 | 696x1136 |

The overflow counts are estimates from the 40 px minimum cell width. Where Reflow did not apply, the window had too little room to shrink and fell back to Scale. Every reflowed window matched its resized frame.

### Recommended boundaries

- 1280x720 remains the reference. 1024x600 logical pixels is the recommended minimum for full use.
- Below about 640x360 logical pixels the fixed 136 px taskbar takes more than a third of the height, and the Services drawer shows only a few rows.
- Fonts up to 32 pt are the recommended range. Up to 72 pt the menu and drawer stay reachable, but cell labels are elided or clipped inside cells of fixed height.

### Remaining limitations

- Cells beyond the taskbar width cannot be scrolled by the user.
- The taskbar height does not follow the font size.
- The Services drawer has no keyboard navigation, and touch cannot open the presentation menu.

## Dependencies

| Package | Decision | Cost | Source |
| --- | --- | --- | --- |
| `fonts-noto-color-emoji` | Default | 1 package, 10.5 MiB | Measured |
| `fonts-noto-ui-core` | Unnecessary | 1 package, 4.9 MiB | Estimate |
| `xdg-desktop-portal` | Unnecessary alone | 19 to 26 MiB | Estimate |
| `xdg-desktop-portal-kde` with the frontend | Optional | 22 to 29 MiB | Estimate |
| `kde-config-gtk-style` and `breeze-gtk-theme` | Optional | About 30 MiB | Estimate |
| Konsole colour sync | Deferred | | Konsole 25.12 lacks the setting |

Estimates come from the Ubuntu 26.04 package index without recommended packages.

Installing the whole `integration` group on a disposable overlay added 31 packages and 51 MiB. Four portal services started at idle, together with `ksecretd`, and user PSS rose from 388 to 452 MiB. `kded6` did not start, so the GTK integration would also need the session to start it. The measurement is in [optional-integration.json](footprint/optional-integration.json).

## Footprint

Measured in the virtual machine with the unchanged footprint phase, 20 seconds after login. M3.4.2 is the median of three runs. Files are in [footprint](footprint).

| Measure | M3.2.3 | Before M3.4.1 | M3.4.1 | M3.4.2 |
| --- | --- | --- | --- | --- |
| Installed packages | 1379 | 1379 | 1421 | 1422 |
| Root filesystem used | 4.36 GB | 4.37 GB | 4.54 GB | 4.56 GB |
| Distinct user processes | 13 | 13 | 13 | 13 |
| User services | 6 | 6 | 6 | 6 |
| Idle CPU, percent of one core | 0.05 | 0.0 | 0.05 | 0.0 |
| User PSS | 366 MiB | 367 MiB | 387 MiB | 387 MiB |
| KWin PSS | 161 MiB | 163 MiB | 155 MiB | 155 MiB |
| Shell PSS | 157 MiB | 157 MiB | 185 MiB | 186 MiB |
| System memory used | 694 MiB | 718 MiB | 728 MiB | 728 MiB |
| KWin started after boot | 7.4 s | 8.0 s | 12.5 s | 7.5 s |
| Shell started after boot | 8.1 s | 9.0 s | 13.4 s | 8.1 s |

- The three M3.4.2 runs measured 387.3, 389.1 and 386.8 MiB, and the shell started after 8.2, 7.9 and 8.1 s.
- User PSS is 6% above M3.2.3, below the 10% threshold. No idle service was added and startup is unchanged.
- The growth came with M3.4.1, when the presentation shell and KDE theming replaced `ScheduledShell`. The extra packages are mostly Dolphin, Kate, System Settings, the fonts and the settings test dependencies.
- The versions of the tracked packages are the same as in M3.2.3.
- The single M3.4.1 run started slowly because userspace took 7.3 s to boot. M3.4.2 did not repeat that.
- Plasma measured 650 MiB with 1409 packages, against 651 MiB in M3.2.3 and M3.4.1.

## Ubuntu 26.04

KWin 6.6.7 with software rendering in the virtual machine. Every check passed. Files are in [vm](vm).

| Phase | Checks |
| --- | --- |
| `blackswan-session`, 1280x720 | 88 |
| `blackswan-1080p`, 1920x1080 | 64 |
| `blackswan-flight` | 14 |
| `blackswan-nolock` | 6 |
| `blackswan-monitor` | 6 |
| `blackswan-lifecycle` | 16 |
| `plasma-session`, 1280x720 | 71 |
| `integration` | Unit and benchmark tests, `scenario.py kwin minimize`, `m32.py test` (60), `m341.py test` (63) and `m341.py persist` (14) |
| `desktop-suites` | `m33.py test` (56), `m331.py test` (65), `m340.py test` (24), `m341.py capture` (60), `m342.py scripts` (18), `m342.py animations` (40), `m342.py display` (22) and `m342.py boundaries` (8) |

`m33.py`, `m331.py`, `m340.py` and `m342.py animations` ran with KWin animations forced on inside their sandboxes. In an earlier run `m331.py test` once timed out while reflowing six windows together on software rendering. It passed in three later runs.

Screenshots: [1280x720](vm/screenshots/blackswan-1280x720-previews.png), [1920x1080](vm/screenshots/blackswan-1920x1080-previews.png) and the [presentation menu](vm/screenshots/blackswan-1280x720-menu.png).

```sh
experiments/custom-shell/m342.py regression --results build/regression/run1
experiments/custom-shell/m342.py survey --results build/regression/survey1
provisioning/ubuntu-26.04/vm.py test --results build/vm/results/run1
provisioning/ubuntu-26.04/vm.py test --results build/vm/results/run2 --only optional-integration
```
