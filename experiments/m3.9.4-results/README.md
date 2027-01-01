# M3.9.4 results

Window inventory, taskbar visibility, stack persistence and interaction reliability.

This directory records the nested investigation and the verification completed on Bender.

## Host

These nested sessions ran on the approved development workstation `bender`. The production Yoga laptop was not used for experimental desktop launches.

## Diagnosis

The reported failure was reproduced: a manually created stack could disappear from the taskbar after focus changes and later reappear when another application was launched.

Confirmed causes in the M3.9.3 implementation:

1. A collapsed stack was shown only when `visibleCells()` found the current representative already visible.
2. The representative followed the active stack member.
3. Native activation did not reapply organisation, so a newly active member could remain `organisationHidden`.
4. `visibleCells()` then dropped the stack until a later launch reapplied organisation.
5. Layout could run without reapplying organisation after hidden-member activation.
6. Floating Islands used Qt effective visibility for `visibleTaskCount`, so a hidden ancestor could hide a populated Tasks island.

Existing M3.9 and M3.9.1 tests did not catch this because harness `organise` commands always reapplied organisation.

A later M3.9.1 regression appeared when expanding a stack could change the representative, moving the originating anchor into the flyout. Expanded stacks now keep that originating representative until collapse.

## Implementation

- Stable KWin UUID identity on `KWinWindow`
- Representative selection in `TaskbarOrganisation`
- Activation-time and layout-time organisation updates
- Fallback visibility for a temporarily hidden representative
- Logical task count independent of Qt effective visibility
- Expanded-stack representative pinned to the originating anchor
- Cell sizing count kept separate from width-driven layout so preview geometry stays current without a width binding loop
- Inventory snapshot and optional frame recording for the test harness
- Concurrent reflow checks wait for a filled static preview before recording the reference hue
- Organisation unit tests, including 10 seeds × 1,000 operations
- Nested suite `tests/desktop/m394.py`

## Commands

```sh
python3 tools/build.py tests
QT_QPA_PLATFORM=offscreen build/custom-shell/test_organisation
tests/desktop/m394.py test --headless --size 1280x720
tests/desktop/m394.py test --headless --size 1920x1080
tests/desktop/m394.py stress --headless --size 1280x720 --seeds 1,2,3 --operations 200
tests/desktop/m394.py matrix --headless --size 1280x720
tests/desktop/m341.py regression --no-build
```

## Nested results on the final implementation

| Suite | Result |
| --- | --- |
| `m394.py test` 1280×720 | 210 passed |
| `m394.py test` 1920×1080 | 210 passed |
| Matrix 1280×720 | 36/36 |
| Matrix 1920×1080 | 36/36 |
| Matrix 1920×1200 | 36/36 |
| Matrix 3840×2160 | 36/36 |
| Nested stress 1280×720 seeds 1–3 × 200 | passed |
| Nested stress 1920×1080 seeds 1–3 × 200 | passed |
| Nested stress 1920×1200 seed 1 × 200 | passed |
| Nested stress 3840×2160 seed 1 × 200 | passed |

Frame recording observed 365 scenario A frames at 1280×720 and 360 at 1920×1080, with no invalid visibility transitions. Nested stress logs were capped at 1,200 frames per seed and also recorded no invalid frames. This is QML presentation-state evidence, not a pixel-level compositor recording.

Two consecutive `m341.py regression --no-build` passes completed on the final implementation. Each pass ran the unit tests, the boundary checks, every desktop suite at 1280×720 and 1920×1080, and the specification checks. Both sizes recorded 503/503 specification checks.

## Rendering workload audit

| Workload | Location | Command | Status |
| --- | --- | --- | --- |
| OpenGL HSL cube | `benchmarks/workloads/glwork.cpp` | `benchmarks/scripts/bench.py inspect cube` | Present; used during reliability measurement |
| Instanced cube swarm | `benchmarks/workloads/glwork.cpp` | `benchmarks/scripts/bench.py inspect swarm-500` | Present; not expanded in this milestone |
| Procedural fragment field | `benchmarks/workloads/glwork.cpp` | `benchmarks/scripts/bench.py inspect field-light` | Present; not expanded in this milestone |
| Video playback | mpv through `benchmarks/scripts/bench.py` | `benchmarks/scripts/bench.py inspect video-h264-1080p60` | Present; complete restoration remains M3.9.5 |
| Capture lifecycle | `tests/desktop/m32.py`, `m341.py capture` | existing capture suites | Present |
| WebGL browser workloads | none | none | Missing; reserved for M3.9.5 |

The reliability measurement grouped the OpenGL cube with a Kate stack, activated Dolphin, and kept the stack accounted for.

## Performance

`measure_reliability.py` recorded one populated nested session at 1280×720:

| Point | Shell RSS | KWin RSS |
| --- | --- | --- |
| Before windows | 348532 KiB | 363912 KiB |
| Populated, stacked, glwork | 351508 KiB | 405792 KiB |
| After windows closed | 349228 KiB | 389900 KiB |

Two capture streams were active while two logical tasks were visible. Shell RSS returned close to the idle value after closure. No earlier identical baseline was recorded in this milestone, so these figures are observations rather than a claimed improvement.

## Screenshots

Public `docs/screenshots/` remain the M3.9.2 curated set. This milestone did not change the approved visual appearance.

## M3.9.4.1 issue recorded at the time

A subsequent visual review found that expanded stack previews copy the taskbar stack count badge onto the representative window inside the flyout.

Source inspection on the Yoga workstation after synchronising to this M3.9.4 baseline confirmed the current presentation path:

- The originating representative stays on the taskbar and keeps its count badge.
- Other visible members become flyout cells and hide that badge.
- The flyout representative tile is a `grabToImage` of the whole taskbar cell, so the badge is copied into the flyout.

Existing M3.9.1 nested captures of an expanded stack already show the duplicated badge. M3.9.1 and M3.9.4 checks confirm the taskbar count and flyout accessibility. They do not inspect the flyout representative grab.

This issue was recorded for M3.9.4.1. The correction is not implemented in the M3.9.4 milestone itself. Yoga did not launch a nested desktop, rendering workload or benchmark for that documentation pass. Later M3.9.4.1 work presents the flyout representative from reusable preview content. See [taskbar organisation](../../docs/architecture/taskbar-organisation.md#m3941-flyout-preview).
