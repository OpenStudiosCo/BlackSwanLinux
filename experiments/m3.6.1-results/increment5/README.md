# M3.6.1 Increment 5 — Capture reliability

Capture checks ran sequentially in isolated nested KWin sessions. Parallel nested sessions remain unsafe: an earlier overlapping overflow probe and `m331` run produced capture failures and compositor buffer errors. Those files are kept under [overlap/](overlap/) and are not first-run results.

## Findings

| Observation | Classification | Evidence |
| --- | --- | --- |
| `pw-dump` / `can't connect: Host is down` | PipeWire had already stopped after a capture or session failure | Historical logs; this increment's isolated runs did not reproduce it |
| `Failed to create stream fd: No such file or directory` | Sandbox journald absence; `systemd-cat` cannot open the journal socket | Nested `/run` has no journald. Not a PipeWire capture defect |
| Overflow cells missing `cached` labels | Production defect: labels required `cell.width > 50`, overflow cells are 48 px | [overflow-1280x720.json](overflow-1280x720.json); later capture suites |
| Off-screen overflow previews delayed | Policy hold treated returning on-screen cells as a non-immediate change | Scheduler now treats off-screen candidate as immediate and skips hold when leaving Cached |
| Dozens of paused off-screen streams | GPU buffer pressure; `EGL_BAD_ALLOC` during overflow bursts | Capture logs. Off-screen Cached previews now destroy the stream instead of pausing it. Visible Cached still pauses |
| `Could not find window id {uuid}` on rapid window creation | Nested KWin race: TasksModel lists the window before screencast lookup succeeds | Present in first-run and later logs. Capture retries new generations; `CaptureStream` now also repeats an unanswered request within a generation |
| `Could not find window id {00000000-...}` four times at startup | Deliberate invalid identity is still used by `retry_exhaustion`; a brief null id can also appear before the real window id | Retry exhaustion still passes. Null-id requests are not ignored |
| Concurrent static and slow Reflow | First M3.6 1280 run failed; isolated M3.6.1 first runs passed | [m331-test-1280x720-first.json](m331-test-1280x720-first.json), [m331-test-1920x1080.json](m331-test-1920x1080.json) |
| Parallel nested sessions | Genuine GPU/PipeWire contention | [overlap/](overlap/) |

A Loader around `ScreencastingRequest` was tried and reverted. It produced `PipeWireSourceStream not found`. The current stream keeps a direct request and repeats an unanswered lookup.

PipeWire readiness in [tools/sandbox.py](../../../tools/sandbox.py) now waits until `pw-dump` succeeds before starting the compositor. `pw-dump` failures report when the PipeWire process itself is gone.

## Corrections kept

- Overflow labels: `cell.width >= 36`
- Immediate off-screen / on-screen policy
- Off-screen Cached streams destroyed to free GPU buffers
- CaptureStream request retry, 250 ms, up to four attempts
- Suspend/resume and pause/resume checks now record preview state on failure
- Bounded-budget checks now record each window mode and fps

## First-run results

| Suite | Size | Result | File |
| --- | --- | --- | --- |
| `m341.py capture` before Increment 5 code | 1280×720 | 60 passed | [m341-capture-1280x720-first.json](m341-capture-1280x720-first.json/m341-capture-1280x720.json) |
| `m341.py capture` before Increment 5 code | 1920×1080 | 60 passed | [m341-capture-1920x1080-first.json](m341-capture-1920x1080-first.json/m341-capture-1920x1080.json) |
| `m331.py test` isolated | 1280×720 | 65 passed | [m331-test-1280x720-first.json](m331-test-1280x720-first.json/m331-test-1280x720.json) |
| `m341.py capture` after label/hold/stream cleanup | 1280×720 | 63 passed | [m341-capture-1280x720-after3.json](m341-capture-1280x720-after3.json/m341-capture-1280x720.json) |
| `m341.py capture` after label/hold/stream cleanup | 1920×1080 | 63 passed | [m341-capture-1920x1080-after3.json](m341-capture-1920x1080-after3.json/m341-capture-1920x1080.json) |
| 1920 capture stress 1 | 1920×1080 | **61 passed, 2 failed**: `repeated_suspend_resume`, `repeated_pause_resume` | [m341-capture-1920x1080-stress1.json](m341-capture-1920x1080-stress1.json/m341-capture-1920x1080.json) |

The first 1920 stress run failed after overflow restore. Overflow checks themselves passed, including 32 visible live previews. `bounded_budget` allocated 2 fps rather than the usual 4. PipeWire stayed up. Later checks in the same suite passed. Preview state was not recorded on that run.

A focused suspend/resume probe after overflow then passed all ten cycles: [suspend-1920x1080.json](suspend-1920x1080.json). That probe did not run the preceding capture suite.

## Diagnostic reruns

These reruns do not by themselves prove the intermittent suspend/resume failure is gone.

| Suite | Size | Result | File |
| --- | --- | --- | --- |
| 1920 capture after first stress failure, with request retry | 1920×1080 | 63 passed | [m341-capture-1920x1080-stress1-rerun.json](m341-capture-1920x1080-stress1-rerun.json/m341-capture-1920x1080.json) |
| 1920 capture stress 2 | 1920×1080 | 63 passed | [m341-capture-1920x1080-stress2.json](m341-capture-1920x1080-stress2.json/m341-capture-1920x1080.json) |
| 1280 capture stress | 1280×720 | 63 passed | [m341-capture-1280x720-stress.json](m341-capture-1280x720-stress.json/m341-capture-1280x720.json) |
| `m331.py test` | 1920×1080 | 65 passed, including `concurrent_static_and_slow_reflow` | [m331-test-1920x1080.json](m331-test-1920x1080.json/m331-test-1920x1080.json) |

## Full sequential regression

First full run, before the Services scrollbar change: [../regression-first-run/regression.json](../regression-first-run/regression.json). 1280 capture timed out (`taskbar did not answer '152 list'`) after 41 passed checks. 1920 capture in that same first run passed 63. Most other failures on that run were QML binding-loop warnings from Breeze `AlwaysOn` scrollbars.

After the scrollbar change, isolated [1280 capture](../regression-qmlfix/m341-capture-1280x720.json) passed 63. The second full run [../regression-rerun/regression.json](../regression-rerun/regression.json) then failed 1920 `m32` suspend/pause and 1920 presentation capture restore/suspend. Preview state on the capture failure was `no capture stream was offered`, generation 36, mode `suspended`.

Diagnostic isolated reruns:

| Suite | Result |
| --- | --- |
| [m32 1920](../regression-diagnostic/m32-test-1920x1080.json) | 62 passed |
| [first 1920 capture diagnostic](../regression-diagnostic/m341-capture-1920x1080.json) | 55 passed, same restore/suspend cluster |
| [later isolated 1920 capture](../regression-diagnostic-capture2/m341-capture-1920x1080.json) | 63 passed |

A later passing capture is not treated as closure of the intermittent 1920 restore and suspend failures. Passing 1920 capture logs archived at [capture-1920-pass-logs/](capture-1920-pass-logs/) still contain 89 `EGL_BAD_ALLOC` lines, 37 missing window ids and 16 null UUID requests, with no `Host is down`.

## Remaining

- `EGL_BAD_ALLOC` still appears in full capture logs when many overflow streams are recreated. Tests recovered in isolated runs. The 1920 first stress run logged 17 such lines and still completed later checks.
- Rapid window creation still logs missing window ids. Isolated suites recovered.
- Suspend/resume, pause/resume and restore-after-hidden-taskbar remain intermittent at 1920. First-run and later failing runs are kept beside passing reruns.
- `Host is down` was not seen in this increment's isolated runs.
