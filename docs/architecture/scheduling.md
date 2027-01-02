# Preview scheduling

The current presentation shell reuses this scheduler and capture controller. Historical `ScheduledShell.qml` remains a reference. Some component names below belong to the M3.2 experiment.

The scheduler is production code. [`ScheduledBar.qml`](../../src/shell/qml/ScheduledBar.qml) is the production taskbar engine used by [`PresentationBar.qml`](../../src/shell/qml/PresentationBar.qml). [`ScheduledCell.qml`](../../src/shell/qml/ScheduledCell.qml) remains the historical cell. [`PresentationCell.qml`](../../src/shell/qml/PresentationCell.qml) is the production cell.

M3.2 gives the standalone shell control over when each window preview is captured. The shell decides whether capture is allowed, chooses a capture policy for every window within a shared frame budget and runs the capture lifecycle itself. The test harness only observes the result and sets policy inputs.

The implementation is in [src](../../src). [ScheduledShell.qml](../../src/shell/ScheduledShell.qml) is the historical M3.2 taskbar. The original `Shell.qml` is unchanged and remains the baseline. The current [presentation shell](presentation.md) reuses the same scheduler and capture controller, and `m341.py capture` runs these checks on it. `ScheduledShell.qml` is kept as a historical reference.

```sh
tests/desktop/m32.py run
tests/desktop/m32.py test --headless
tests/desktop/m32.py suspension
```

`run` starts an empty scheduled session without the harness. Click Services at the left of the taskbar to launch an installed application.

## Components

```mermaid
flowchart LR
  KWinAdapter --> Eligibility
  KWinAdapter --> Scheduler
  UI[Taskbar state] --> Scheduler
  Eligibility --> Controller
  Scheduler --> Controller
  Controller --> Backend
  Backend --> Stream[KWin screencast and KPipeWire]
  Harness -. observes and sets policy .-> Controller
```

| Component | Responsibility |
| --- | --- |
| [capture/scheduler.cpp](../../src/lib/capture/scheduler.cpp) | Chooses one policy per window. Plain C++ |
| [capture/capture.cpp](../../src/lib/capture/capture.cpp) | Eligibility and the lifecycle of one capture. Plain C++ |
| [capture/lockstate.cpp](../../src/lib/capture/lockstate.cpp) | Session lock state. Plain C++ |
| [capture/runtime.cpp](../../src/lib/capture/runtime.cpp) | QML binding and the shared timer |
| [capture/lockwatcher.cpp](../../src/lib/capture/lockwatcher.cpp) | Follows the lock service on D-Bus |
| [platform/kwin/qml/BlackSwan/CaptureStream.qml](../../src/platform/kwin/qml/BlackSwan/CaptureStream.qml) | One `ScreencastingRequest` and `PipeWireSourceItem` |
| [capture/pipewirebridge.cpp](../../src/lib/capture/pipewirebridge.cpp) | Rate, activity and frame events of the KPipeWire stream |
| [qml/CaptureView.qml](../../src/shell/qml/CaptureView.qml) | Shows the stream or the cached image |
| [qml/ScheduledBar.qml](../../src/shell/qml/ScheduledBar.qml) | Production taskbar engine. Historical M3.2 origin; still used by PresentationBar |
| [qml/ScheduledCell.qml](../../src/shell/qml/ScheduledCell.qml) | Historical M3.2 cell |
| [qml/PresentationCell.qml](../../src/shell/qml/PresentationCell.qml) | Production taskbar and flyout cell |
| [services/catalog.cpp](../../src/services/catalog.cpp) | Historical M3 curated catalogue. Production Services uses ApplicationCatalogue |
| [services/launcher.cpp](../../src/services/launcher.cpp) | Starts a catalogued application |
| [qml/ServicesButton.qml](../../src/shell/qml/ServicesButton.qml) | Services launcher |
| [qml/ServicesWindow.qml](../../src/shell/qml/ServicesWindow.qml) | Production Services manager |
| [qml/ServicesDrawer.qml](../../src/shell/qml/ServicesDrawer.qml) | Historical M3 Services drawer |
| [capture/harness.cpp](../../src/lib/capture/harness.cpp) | Test-only command channel |

The scheduler and capture controller are production code. Geometry and behaviour stay in the taskbar, and the controller only receives the observed state it needs. The M3.2 commands above still run against the historical scheduled shell.

## Security and privacy

Eligibility is checked before any policy is applied. Capture is refused when the window is closed, when it is excluded from capture and whenever the session is not confirmed unlocked. Losing eligibility destroys the stream and the cached image immediately. A policy, including a fixed override, cannot restore capture for an ineligible window.

Each stream has a generation number. Frames, snapshots and failures from an earlier generation are discarded, so a late frame cannot reappear after exclusion, closure or a change of window.

The lock state is `unknown`, `locked` or `unlocked`. It starts unknown, and capture waits until `org.freedesktop.ScreenSaver` on the session bus confirms an unlocked session. A missing bus, a missing service, a failed query or the loss of the service leaves the state unknown. When a service appears or restarts, the state returns to unknown until the new service answers. The runtime listens only to the current owner of the service, and an answer that arrives after a newer notification or a change of owner is ignored.

The sandbox disables the lock screen. `ScheduledHost` in [m32.py](../../tests/desktop/m32.py) sets `BLACKSWAN_SANDBOX_LOCK=absent`, which treats the absence of a lock service as unlocked. The shell honours this only inside the sandbox's environment, and a lock service that appears there is still followed. The tests use a stand-in service. Real locking still needs the [isolated validation](../development/environment.md#session-lock-validation).

Exclusion relies on the shell honouring `IsExcludedFromCapture`. Enforcement inside KWin's window screencast remains an upstream request in [rendering.md](rendering.md#upstream-kwin-changes).

## Capture lifecycle

| State | Meaning |
| --- | --- |
| `idle` | No stream and no cached image |
| `requesting` | Waiting for KWin to offer a stream |
| `negotiating` | Stream offered, waiting for its first frame |
| `streaming` | Receiving frames, or idle while the source is unchanged |
| `resuming` | Retained stream reactivated, waiting for its first frame |
| `paused` | Stream retained but inactive |
| `cached` | Holding a cached image without a stream |
| `failed` | Retries exhausted |
| `closed` | The preview is gone |

KWin can list a window before its screencast interface can find that window id. `CaptureStream` therefore repeats an unanswered `ScreencastingRequest` every 250 ms, up to four times, within the same capture generation. Empty, malformed and null window identifiers are not sent to KWin; they fail locally as `invalid window identifier`. A request is cancelled by destroying it, not by assigning an empty uuid. A request that is still unanswered after 1.6 seconds, a new or resumed stream that delivers no frame within 3 seconds, a stream error and a snapshot that fails or takes longer than 500 ms are retried by opening a new generation. The 1.6 second request timeout covers the four inner lookups. Attempts are counted until a stream completes what its policy needs: a frame for continuous capture, or a stored snapshot for cached and intermittent capture. After four attempts the capture reports `failed` and stays there until `retry()` is called or the window changes. The scheduler treats a failed capture as unavailable and suspends it.

The runtime opens at most three new streams every 40 ms. A capture that is eligible but not yet allowed to open stays deferred and does not create a `CaptureStream`. Retired streams move to `StreamGraveyard` and disconnect one PipeWire node every 80 ms. Destroying dozens of DMA-BUF streams in one frame has aborted nested PipeWire on this host; once that daemon is gone, later screencast requests fail until the nested session is restarted. `runtime.json` is written while `BLACKSWAN_RUN` is set. Detailed `capture-diag.jsonl` records are written only when `BLACKSWAN_CAPTURE_DIAG` is set. Suspension releases any cached image of a failed capture, which then shows `failed`, and later policy changes do not restart it. A change of window identity discards the old stream and cache and starts again.

### KPipeWire dependency

`PipeWireSourceItem` does not expose its frame-rate limit or its frames. `PipeWireBridge` finds the `PipeWireSourceStream` that KPipeWire creates as a child of the item. This is the only dependency on KPipeWire internals. If the child is missing, capture fails with an explicit error. [tests/test_kpipewire.cpp](../../tests/shell/test_kpipewire.cpp) and the integration tests check the lookup. KPipeWire accepts no limit below 1 fps, so slower rates use intermittent capture.

## Scheduler

`schedule()` takes the observed windows, the session state, the configuration, the previous decisions and the current time. It returns one decision per window and the next time at which a decision could change. It does no I/O and can be tested without a display.

| Mode | Behaviour |
| --- | --- |
| Live | Every frame KWin delivers |
| Rate limited | Frames up to a negotiated limit |
| Intermittent | Wakes periodically, stores one new frame and pauses |
| Cached | Stores one frame and pauses |
| Suspended | Destroys the stream and shows no content |

Continuous capture stays driven by KWin's damage notifications. A static window produces no frames in any mode.

### Default policies

| Situation | Default |
| --- | --- |
| Hovered or focused | Live, capped at 30 fps |
| Active within the last 5 seconds | 15 fps |
| Visible | 10 fps |
| Minimized or on another workspace | Intermittent every 2 seconds |
| Preview outside the visible taskbar | Cached |
| Fullscreen window on the same output or on the taskbar's output | Suspended |
| Taskbar hidden | Suspended |
| Ineligible or failed | Suspended |

Recent activity is recorded when focus changes or hover ends. Each situation's policy can be set independently with `configure`, for example `visible` to `limited:5` or `hidden` to `intermittent:0.2`. There are no per-application policies.

### Budget

The budget is 120 preview frames per second in total, with at most 30 for one preview. Battery saving halves it and full resource pressure halves it again. Both are explicit inputs in M3.2.

Priorities are served in the order hovered, focused, recently active, visible and hidden. When the budget is short, an intermittent share is held back for lower priorities, up to half of what remains, and previews of the same priority share the rest equally. Rates are rounded down to 60, 30, 20, 15, 10, 5, 2 or 1 fps. Below 2 fps a preview becomes intermittent, and one that still does not fit becomes cached.

An earlier version gave each preview its full rate in turn. At 20 windows this left every minimized window and two visible windows cached. That run is kept in [scheduling-greedy.json](../../experiments/m3.2-results/scheduling-greedy.json).

The scheduler is a frame allocation policy. It does not guarantee a fixed computational cost. These quantities are distinct:

| Quantity | Meaning |
| --- | --- |
| Requested update budget | The preview updates per second the scheduler allocates. An intermittent preview counts as one update per period |
| Captured frames | Frames KWin actually sends. A static window sends none, and an intermittent refresh receives at least two |
| Source application frames | Frames the application renders. Under a continuous limit a hidden application keeps rendering at its own rate |
| Snapshot operations | One readback per intermittent refresh or cached image |
| Total computational cost | CPU, GPU and memory used by the applications, KWin and the shell together |

A heavy 3D window and a light 2D window consume the same share of the budget.

### Stability

One timer serves every deadline. Nothing polls, and no timer runs while nothing is pending. A preview keeps its policy for at least 1.5 seconds unless it becomes ineligible, unavailable, hovered, covered by fullscreen, hidden with the taskbar, the retractable housing is retracted, or moved on or off the visible taskbar. A held policy is dropped early if it no longer fits the budget.

### Inspection

Every decision carries a reason such as `minimized` or `visible, reduced by budget`. `PreviewCapture.report()` returns the state, content, mode, reason and counters. An inspection interface is deferred.

## Intermittent and cached capture

### Pausing or destroying

KWin releases its offscreen rendering reference when a window stream is paused, in both 6.6.7 and 6.8.4. [scheduled-suspension.json](../../experiments/m3.2-results/scheduled-suspension.json) compares the two options on a minimized probe.

| | Pause | Destroy |
| --- | --- | --- |
| Offscreen reference released | Yes | Yes |
| Client frame rate while cached | 0 | 0 |
| Streams created in six refreshes | 0 | 6 |
| Wake-up | 31 ms | 36 ms |
| PipeWire nodes held while cached | 2 | 0 |

Both stop the hidden client. A visible cached preview still pauses and retains the stream when `retainStream` is set, because the next restore can reuse it. The retained stream keeps its buffers, so a visible cached preview holds about as much memory as a live one. An off-screen cached preview destroys the stream instead, including when overflow scrolling leaves the policy cached. Overflow can leave dozens of cells off screen, and retaining every paused stream held GPU buffers and produced `EGL_BAD_ALLOC` under those bursts. Returning on screen recreates the stream and waits for a current frame.

The runtime opens at most three new streams every 40 ms. Retired `CaptureStream` items release their PipeWire nodes one at a time, 80 ms apart. A burst of overflow windows therefore cannot create or destroy every DMA-BUF stream in one frame. Eligibility, generation checks and lock handling are unchanged: a deferred start still waits until the window is eligible, and a retired stream ignores late frames.

### Refresh

KWin resends the current contents when a stream starts or resumes. An intermittent refresh therefore waits for the second frame before storing it. If the stream answers but no second frame arrives within 400 ms, the previous image is kept and marked stale. A window that has not changed is marked stale in the same way, because the shell cannot tell an unchanged window from a stalled one.

### Resuming a retained stream

KWin sends the current contents whenever a paused window stream resumes, including for a static window. The controller therefore waits in `resuming` for that frame and keeps showing the cached image meanwhile. Once the frame arrives, capture is `streaming`. A static window then produces no further frames, and that is left alone. If the frame does not arrive within 3 seconds, the stream is treated as stalled and recreated within the retry limit.

### Cache

The cached image is a copy at the preview's size, taken with `grabToImage`. `ShaderEffectSource` was tried first and lost its contents when the stream was destroyed. `grabToImage` reads the frame back to memory, and that cost is included in the intermittent measurements.

Each snapshot request has its own identifier, so a late result cannot complete a newer request on the same stream. The image is timestamped with the frame that was current when the snapshot was requested. `grabToImage` may store a later frame, so this age is reported as `estimated`. The age of live content is the measured time since its frame was received.

### Appearance

Live content has no label. Intermittent content is labelled `periodic`. Cached and stale content is dimmed and labelled `cached` or `stale`. A suspended preview shows `off`, an ineligible one `hidden` and a failed one `failed`.

## Tests

- [test_capture.cpp](../../tests/shell/test_capture.cpp) covers eligibility, the lifecycle and the scheduler with a fake backend and a manual clock.
- [test_lock.cpp](../../tests/shell/test_lock.cpp) covers lock-state tracking on a private D-Bus.
- [test_kpipewire.cpp](../../tests/shell/test_kpipewire.cpp) checks the stream lookup.
- [benchmarks/tests/test_bench.py](../../benchmarks/tests/test_bench.py) covers validation, window identity, accounting, schema compatibility and result protection.
- `m32.py test` runs 52 checks with real windows. They cover exclusion while streaming and while cached, identity replacement, closure during negotiation, failure and recovery, simulated locking, fullscreen, taskbar visibility, off-screen previews, the budget, repeated suspension and repeated shell restarts. [scheduled-test.json](../../experiments/m3.2-results/scheduled-test.json) records the 45 checks of M3.2. The later checks cover an unknown lock state, restarting while locked, loss of the lock service and resuming a static window.
- `m362.py resources`, `stress` and `endurance` repeat overflow teardown, capture restore cycles and a populated idle session. Results are in [experiments/m3.6.2-results](../../experiments/m3.6.2-results).

## Measurements

All measurements ran on the CachyOS workstation with an RTX 3080, KWin 6.8.4, KPipeWire 6.8.4 and Qt 6.12.1, at 1280x720 and 60 Hz. Sessions were nested unless marked headless. Each figure is the median of three repetitions, with a 1.5 second warm-up and 4 second samples. CPU is the percentage of one logical core. Metrics are defined in [benchmarks/README.md](../../benchmarks/README.md#metrics). Every case was valid. These results predate the M3.2.1 lifecycle corrections. Known invalid metrics are listed in [benchmarks/validity.json](../../benchmarks/validity.json).

### Methodology check

[methodology-check.json](../../experiments/m3.2-results/methodology-check.json) reran M3.1 cases on the original shell with the corrected runner.

| Case | M3.1 live | M3.2 live | M3.1 limited | M3.2 limited |
| --- | --- | --- | --- | --- |
| Cube, visible | 18.4 | 17.1 | 8.4 | 9.6 |
| Heavy swarm, visible | 14.9 | 15.8 | 8.2 | 8.2 |
| Heavy swarm, minimized | 14.6 | 28.4 (12.2 to 38.4) | 7.2 | 6.7 |
| 1080p60 video, visible | 19.4 | 19.7 | 11.9 | 12.5 |
| 1080p60 video, minimized | 11.9 | 12.1 | 7.7 | 8.2 |

The corrected runner agrees with M3.1. The live minimized heavy swarm varies widely between repetitions because of compositor time, and M3.1's headless follow-up recorded 20.8 for the same case.

### Capture modes

[capture-modes.json](../../experiments/m3.2-results/capture-modes.json) measures minimized windows. The heavy swarm is `swarm-20000-c4000`.

| Mode | Probe ×1 | Probe ×5 | Swarm ×1 | Swarm ×5 |
| --- | --- | --- | --- | --- |
| Unrestricted | 23.9 | 50.1 | 13.1 | 79.5 |
| 30 fps | 15.2 | 44.5 | 12.2 | 61.5 |
| 10 fps | 9.9 | 33.1 | 7.2 | 40.7 |
| 5 fps | 8.6 | 30.3 | 5.6 | 26.4 |
| 1 fps | 6.9 | 28.1 | 4.0 | 12.9 |
| Intermittent 1 Hz | 2.4 | 8.1 | 5.1 | 11.4 |
| Intermittent 0.2 Hz | 1.4 | 4.7 | 2.1 | 4.9 |
| Cached | 1.1 | 3.0 | 0.4 | 0.4 |
| Suspended | 0.9 | 3.8 | 0.0 | 0.4 |
| Original shell, live | 23.6 | 52.0 | 17.5 | 79.3 |
| No previews | 0.9 | 3.1 | 0.0 | 0.0 |

The unrestricted single swarm ranged from 13.1 to 34.6. Other ranges are in the result file.

Components for five windows:

| Mode | Probe sources | KWin | Shell | Swarm sources | KWin | Shell | Swarm GPU % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Unrestricted | 22.3 | 16.0 | 12.0 | 6.3 | 66.0 | 7.5 | 92 |
| 10 fps | 22.7 | 6.7 | 3.5 | 6.9 | 30.5 | 3.2 | 82 |
| 1 fps | 23.9 | 3.7 | 0.5 | 8.2 | 4.2 | 0.5 | 93 |
| Intermittent 1 Hz | 3.6 | 2.0 | 2.2 | 0.9 | 5.5 | 5.0 | 9 |
| Intermittent 0.2 Hz | 3.4 | 0.5 | 0.7 | 0.4 | 2.0 | 2.3 | 6 |
| Suspended | 3.3 | 0.0 | 0.2 | 0.2 | 0.0 | 0.2 | 0 |

PipeWire used at most 0.2%.

Rate limits reduce compositor and shell work, but the hidden application keeps rendering at full speed. Five probes rendered at 60 fps and five heavy swarms at about 40 fps under every limit. Intermittent capture brought that down to between 0.3 and 4 frames per second per window. GPU readings from `nvidia-smi` are noisy, but the difference between continuous and intermittent capture of five heavy swarms is large.

| | Probe ×1 | Probe ×5 | Swarm ×1 | Swarm ×5 |
| --- | --- | --- | --- | --- |
| Negotiation | 26 ms | 43 ms | 35 ms | 39 ms |
| Wake-up, 1 Hz | 35 ms | 58 ms | 149 ms | 174 ms |
| Wake-up, 0.2 Hz | 25 ms | 53 ms | 122 ms | 315 ms |
| Preview age, 1 Hz | 522 ms | 525 ms | 440 ms | 396 ms |
| Return to idle | 213 ms | 213 ms | 108 ms | 108 ms |

One return-to-idle measurement for a single probe was 0 ms.

Wake-up runs from resuming the stream to storing the new frame. The slowest single wake-up for five heavy swarms was 425 ms, including the snapshot. No refresh went stale. Preview age is sampled once at the end of each sample, so it depends on where that moment falls within the refresh period. Return to idle is measured in 50 ms steps after suspension is confirmed.

### Scaling

[scheduling.json](../../experiments/m3.2-results/scheduling.json) uses the `desktop` workload. The first window is a focused cube. Each following group of five contains two visible probes, two minimized probes and one static window.

| Windows | Original live | Scheduled | Suspended | No previews |
| --- | --- | --- | --- | --- |
| 1 | 19.1 (17.1 to 19.4) | 12.1 (12.0 to 12.6) | 5.7 | 5.2 |
| 5 | 41.3 (36.3 to 42.3) | 21.6 (20.8 to 22.5) | 12.3 | 11.4 |
| 10 | 67.2 (65.7 to 69.0) | 39.0 (38.7 to 40.6) | 26.5 | 19.9 |
| 20 | 125.1 (125.0 to 126.7) | 64.6 (63.6 to 65.2) | 50.7 | 49.5 |

The no-preview figure at 10 windows ranged from 15.8 to 24.0, and one repetition ran the cube at 40 fps.

| Windows | Original overhead | Scheduled overhead | Original frames/s | Scheduled frames/s |
| --- | --- | --- | --- | --- |
| 1 | 13.7 | 6.4 | 59 | 30 |
| 5 | 29.2 | 9.3 | 241 | 42 |
| 10 | 40.9 | 12.5 | 482 | 65 |
| 20 | 75.2 | 13.9 | 960 | 76 |

Overhead is the difference from the same shell with previews suspended. Frames per second is the total captured across all previews.

At 20 windows the focused cube kept 30 fps, the other eleven visible windows were reduced to 5 fps and the eight minimized windows stayed intermittent. Sources used 39.7% against 38.8% when suspended and 66.3% with the original shell. KWin used 16.7% and the shell 7.3%, against 32.0% and 27.5% with the original shell. Negotiation took 23 ms with one window and 98 ms with twenty.

Latency of the focused cube was 24 ms scheduled and 38 ms live at 5 windows, and 47 ms against 52 ms at 20 windows. The earlier greedy run measured 53 ms and 27 ms scheduled, and 38 ms and 42 ms live. These figures vary too much between runs to show a difference.

### Workloads

[scheduled-workloads.json](../../experiments/m3.2-results/scheduled-workloads.json):

| Workload | Original live | Scheduled | Suspended | No previews | Decision |
| --- | --- | --- | --- | --- | --- |
| Static probe | 0.7 | 0.5 | 0.2 | 0.2 | 30 fps |
| Probe | 21.9 | 15.4 | 7.9 | 8.4 | 30 fps |
| Two windows in one process | 29.2 | 21.1 | 11.9 | 12.4 | 30 and 10 fps |
| Cube | 20.3 | 13.0 | 6.1 | 5.9 | 30 fps |
| Cube, minimized | 20.4 | 1.2 | 0.4 | 0.0 | Intermittent |
| Swarm 1000, minimized | 21.1 | 1.2 | 0.2 | 0.0 | Intermittent |
| Heavy swarm, minimized | 13.1 | 3.9 | 0.4 | 0.0 | Intermittent |
| Heavy swarm, other workspace | 13.4 | 3.0 | 0.4 | 0.0 | Intermittent |
| Heavy fragment field, minimized | 13.2 | 4.1 | 0.2 | 0.0 | Intermittent |
| 1080p60 video | 19.4 | 14.7 | 9.9 | 9.5 | 30 fps |
| 1080p60 video, minimized | 12.1 | 4.6 | 3.9 | 3.7 | Intermittent |
| Mixed | 37.5 | 26.9 | 20.0 | 20.8 | 10 fps |
| Heavy swarm, fullscreen | 32.0 | 5.8 | 5.6 | 5.2 | Suspended |

Suspended is the scheduled shell with every preview suspended. Visible applications kept about 60 fps. The two windows of one process were measured and scheduled separately. The minimized video player kept decoding at about 60 fps in every mode, because playback continues while its window is hidden. Preview latency was 48 ms for the scheduled cube against 36 ms live, and 39 ms against 40 ms for video.

### Headless check

[headless-check.json](../../experiments/m3.2-results/headless-check.json) repeats a few minimized cases on a headless output.

| Mode | Probe | Heavy swarm |
| --- | --- | --- |
| Original shell, live | 22.9 | 15.7 |
| 10 fps | 9.6 | 6.7 |
| Intermittent 1 Hz | 2.1 | 5.2 |
| Cached | 0.9 | 0.2 |
| Scheduled | 1.8 | 4.2 |
| Suspended | 0.9 | 0.2 |

The headless results follow the nested ones.

## Conclusions

- Scheduling reduced preview overhead in every animated workload measured. The largest savings came from hidden windows and fullscreen.
- Intermittent capture is the only mode here that stops hidden applications rendering while keeping their previews current. A continuous rate limit cannot do that without the upstream pacing change described in [rendering.md](rendering.md#upstream-kwin-changes).
- Fullscreen suspension returned to the disabled baseline.
- Each intermittent refresh of a heavy window still costs several frames of rendering and a snapshot. A longer period or a cached preview is cheaper for such windows.
- Rate limiting visible previews saves less than intermittent capture of hidden ones. The effect of a 30 fps limit on latency was not established.
- The budget bounds the number of preview frames. Overhead still grew with the number of windows, because each refresh and each stream has a fixed cost.

## Limitations

- Results come from one NVIDIA workstation in nested and headless sessions. Ubuntu 26.04 and physical hardware were not measured.
- The workloads are synthetic and mostly animate continuously.
- Battery saving and resource pressure are manual inputs.
- Multiple displays are handled only for fullscreen decisions.
- A static hidden window is labelled stale because no second frame arrives.
- Retained streams keep their memory while paused.
- The snapshot cost was not measured separately from the rest of a refresh.
