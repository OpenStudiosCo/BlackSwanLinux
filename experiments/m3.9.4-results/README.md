# M3.9.4 results

Window inventory, taskbar visibility, stack persistence and interaction reliability.

This directory records the investigation and the work completed so far. Nested desktop evidence is not available from the current host.

## Host restriction

This session ran on the production Yoga laptop (`yoga`, Lenovo `82UT`). Nested KWin sessions, rendering workloads, integration suites, the 144-configuration matrix and the populated review desktop were not launched.

Unit tests were built and run locally. They do not start the experimental desktop.

## Diagnosis

The reported failure is that a manually created stack can disappear from the taskbar after focus changes and later reappear when another application is launched.

Source inspection found this sequence in the M3.9.3 implementation:

1. A collapsed stack is shown only when `visibleCells()` finds the current representative cell visible.
2. The representative follows the active stack member.
3. Native activation did not reapply organisation, so a newly active member could remain `organisationHidden`.
4. `visibleCells()` then dropped the stack.
5. A later launch ran `syncOrganisation()`, which reapplied organisation and made the stack reappear.

Existing M3.9 and M3.9.1 tests did not catch this because harness `organise` commands always reapplied organisation, and they did not activate a collapsed non-representative member through compositor focus.

The live nested reproduction sequence has not been run on this host.

## Implementation completed on this host

- Stable window identity on `KWinWindow`
- Representative selection in `TaskbarOrganisation`
- Activation-time organisation updates
- Fallback visibility for a temporarily hidden representative
- Inventory snapshot and optional frame recording for the test harness
- Organisation unit tests, including 10 seeds × 1,000 operations
- Nested suite `tests/desktop/m394.py` for later execution on the approved development workstation

## Unit tests

```sh
python3 tools/build.py tests
```

Result on this host: 13/13 passed, including `organisation`.

## Nested commands reserved for Bender

```sh
tests/desktop/m394.py test --size 1280x720
tests/desktop/m394.py stress --size 1280x720 --seed 1 --operations 200
tests/desktop/m394.py matrix --size 1280x720
tests/desktop/m394.py matrix --size 1920x1080
tests/desktop/m394.py matrix --size 1920x1200
tests/desktop/m394.py matrix --size 3840x2160
```

These commands were not run here.

## Rendering workload audit

These workloads exist in the repository and were not executed on this Yoga host:

| Workload | Location | Command |
| --- | --- | --- |
| OpenGL HSL cube | `benchmarks/workloads/glwork.cpp` | `benchmarks/scripts/bench.py inspect cube` |
| Instanced cube swarm | `benchmarks/workloads/glwork.cpp` | `benchmarks/scripts/bench.py inspect swarm-500` |
| Procedural fragment field | `benchmarks/workloads/glwork.cpp` | `benchmarks/scripts/bench.py inspect field-light` |
| Video playback | mpv through `benchmarks/scripts/bench.py` | `benchmarks/scripts/bench.py inspect video-h264-1080p60` |
| Capture lifecycle | `tests/desktop/m32.py`, `m341.py capture` | existing capture suites |

No WebGL browser workload is present in the repository. Firefox is also absent from this Yoga host according to earlier environment notes. Complete restoration of rendering coverage remains M3.9.5 work.

## Outstanding acceptance

M3.9.4 is not complete. Nested reproduction, scenarios A–J, nested stress, rendered-frame inspection, the 144-configuration matrix, rendering-workload checks, resource measurements, two consecutive regression passes and the populated review desktop remain blocked until the work continues on Bender.
