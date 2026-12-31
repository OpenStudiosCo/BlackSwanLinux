# M3.6.2 issue register

Status values: observed, investigating, confirmed, corrected, remaining.

Causes stay suspected until a reproduction and a code or log correlation establish them.

## CAP-01 Restore after a hidden taskbar leaves a sticky failed preview

| Field | Detail |
| --- | --- |
| Symptom | `shown_taskbar_restores` fails. The preview is `failed` with `no capture stream was offered`. Later `offscreen_preview_cached`, `onscreen_preview_restored`, overflow restore, `repeated_suspend_resume` and `repeated_pause_resume` fail against the same preview. |
| Environments | Nested KWin 6.6.7 at 1920×1080. Seen in the M3.6.1 sequential rerun and the first isolated 1920 capture diagnostic. |
| Frequency | Intermittent. Two failing 1920 capture runs and at least one later isolated pass in M3.6.1. |
| Evidence | [baseline/evidence/m341-capture-1920x1080-rerun.json](baseline/evidence/m341-capture-1920x1080-rerun.json), [m341-capture-1920x1080-diagnostic.json](baseline/evidence/m341-capture-1920x1080-diagnostic.json), sandboxes `051625` and `053023`. `retry_exhaustion`, `recovery_after_rebind`, `fullscreen_restores` and `hidden_taskbar_suspends` passed in those runs. Fail payload: state `failed`, mode `suspended`, eligible true, failures 2, generation 36, streams 18, captured 107. |
| Suspected cause | After `retry_exhaustion` the window recovered (`failures` would then be 1). The second exhaustion happened around taskbar restore, when every preview recreates a stream. Nested KWin can miss a window-id lookup during that burst. `CaptureStream` retries within a generation, but `requestTimeout` is 1000 ms while four 250 ms retries occupy the same second. After four controller attempts the capture stays `failed` until `retry()` or a window identity change. The scheduler then treats the preview as unavailable, so later restore checks cannot recover. |
| Reproduction | `tests/desktop/m341.py capture --size 1920x1080 --headless`. Watch `shown_taskbar_restores` and the preview error. |
| Confirmed cause | The M3.6.1 sticky `failed` cascade is confirmed from the recorded payloads. The first M3.6.2 capture run passed without that cascade. A later confirmed restore failure was nested PipeWire abort after overflow teardown (PIPE-01), not a retry-timeout race. |
| Correction | Invalid identifiers fail locally. The request timeout covers the inner retries. Stream creation and teardown are paced. |
| Verification | Increment 1 capture suites passed 63 at both sizes. Increment 2 resource runs restored previews after overflow close. Stress results are in Increment 6. |
| Remaining uncertainty | Nested KWin still misses some real window ids. Those recover through bounded retries when PipeWire stays alive. |

## CAP-02 Scheduled suspend/resume and pause/resume fail at 1920

| Field | Detail |
| --- | --- |
| Symptom | `m32` `repeated_suspend_resume` fails on cycle 0. The resumed preview is `failed` with `no capture stream was offered`, failures 2, generation 40. The suspend observation still carried error `could not store a cached frame`. `repeated_pause_resume` then fails against the same failed preview. |
| Environments | Nested 1920×1080 `ScheduledShell` during the M3.6.1 sequential rerun. |
| Frequency | Intermittent. Diagnostic isolated `m32` 1920 later passed 62. |
| Evidence | [baseline/evidence/m32-scheduled-test-1920x1080-rerun.json](baseline/evidence/m32-scheduled-test-1920x1080-rerun.json), sandbox `.sandbox/m32-test-1920x1080-20261231-051020`. |
| Suspected cause | Same restore-after-destroy path as CAP-01, plus a snapshot timeout or `grabToImage` failure (`could not store a cached frame`, `CaptureConfig.snapshotTimeout` 500 ms). The leftover error string on a suspended preview does not by itself prove the snapshot failure caused the later stream miss. |
| Reproduction | `tests/desktop/m32.py test --size 1920x1080 --headless`. |
| Confirmed cause | Not confirmed. The M3.6.1 `m32` 1920 cascade did not reproduce in M3.6.2. |
| Correction | Identifier checks, request timeout and stream pacing from CAP-01, CAP-03, CAP-04 and PIPE-01. |
| Verification | Increment 1 `m32` 1920 passed 62. Both sequential regressions passed `m32` at 1280 and 1920. |
| Remaining uncertainty | Whether the original snapshot error and stream-offer failure shared a graphics-resource cause. |

## CAP-03 Null and missing window identifiers

| Field | Detail |
| --- | --- |
| Symptom | Shell logs `Could not find window id {uuid}` and `Could not find window id {00000000-0000-0000-0000-000000000000}`. |
| Environments | Nested capture suites at both sizes. Present on failing and passing 1920 runs. |
| Frequency | Every inspected capture log. Passing 1920 run `053552`: 37 missing ids, of which 16 are the null UUID. Failing `053023`: 46 missing ids, 16 null UUID. Each real UUID in the passing log appears once. |
| Evidence | [baseline/evidence/capture-1920-053023-shell-excerpt.txt](baseline/evidence/capture-1920-053023-shell-excerpt.txt), [capture-1920-053552-pass-shell-excerpt.txt](baseline/evidence/capture-1920-053552-pass-shell-excerpt.txt). |
| Suspected cause | 16 null UUID requests match `retry_exhaustion`: four controller generations times four inner `CaptureStream` attempts, each setting the deliberate invalid identity. Real UUID misses match the documented nested KWin race where TasksModel lists a window before screencast lookup succeeds. `CaptureStream` also assigns `request.uuid = ""` on retry and destruction, which is an incomplete identifier. |
| Reproduction | Any capture suite. Count `Could not find window id` in `logs/shell.log`. |
| Confirmed cause | The 16 null UUID lines were the `retry_exhaustion` identity. Empty uuid cancels the request and does not look up a window. |
| Correction | Empty, malformed and null identifiers fail locally. Cancellation uses `uuid = undefined`. |
| Verification | After the change, 1920 capture logs had 0 null UUID lookups. |
| Remaining uncertainty | Whether a brief empty `handle.id` at cell creation also requested a stream. `CaptureView` already skips an empty `streamWindow`. |

## CAP-04 CaptureStream retry timeout race

| Field | Detail |
| --- | --- |
| Symptom | Restore fails with `no capture stream was offered`, the `Capture::tick` Requesting timeout. |
| Environments | Same as CAP-01. |
| Frequency | Unknown until instrumented. |
| Evidence | `src/lib/capture/capture.h` `requestTimeout = 1000`. `CaptureStream.qml` retries every 250 ms up to four attempts. |
| Suspected cause | The fourth inner request starts at about 750 ms and has only about 250 ms before the controller abandons the generation. A late node id from that generation is discarded. |
| Reproduction | Instrument request start, retry, node id and generation timeout. |
| Confirmed cause | The timeout overlap is confirmed from source. That it caused the M3.6.1 restore cascade is not confirmed. |
| Correction | `requestTimeout` is 1600 ms. After four unanswered inner lookups, `CaptureStream` reports `no capture stream was offered`. |
| Verification | Capture suites passed after the change. |
| Remaining uncertainty | Nested KWin lookup latency after a restore burst. |

## GFX-01 EGL_BAD_ALLOC / invalid image

| Field | Detail |
| --- | --- |
| Symptom | Shell logs `invalid image "EGL_BAD_ALLOC"`. |
| Environments | Nested KWin with Intel Iris Xe and hardware OpenGL. Present on failing and passing 1920 capture logs. |
| Frequency | Passing `053552`: 89 lines. Failing `051625`: 83. Failing `053023`: 120. `m32` failing sandbox: 48. |
| Evidence | Capture shell excerpts. `docs/architecture/scheduling.md` records earlier overflow buffer pressure. |
| Suspected cause | DMA-BUF import into the Qt Quick scene while many streams are created or destroyed. Not assumed to be the sole cause of `no capture stream was offered`, because that error is a Requesting timeout before a node is offered. |
| Reproduction | Capture suite with overflow. Correlate `EGL_BAD_ALLOC` with stream create/destroy and preview state. |
| Confirmed cause | KPipeWire `GLHelpers::createImage` / `eglCreateImageKHR` DMA-BUF import, reached from `PipeWireSourceItem::updateTextureDmaBuf`. |
| Correction | Keep DMA-BUF. Pace stream creation and teardown so overflow bursts do not abort PipeWire. Do not disable hardware acceleration. |
| Verification | Passing 1280 and 1920 resource runs after 80 ms graveyard teardown. `EGL_BAD_ALLOC` still logged. |
| Remaining uncertainty | Whether each import failure is a stale buffer, a modifier retry, or short-lived GPU pressure. Previews recovered when PipeWire stayed alive. |

## GFX-02 QFSFileEngine empty file name

| Field | Detail |
| --- | --- |
| Symptom | `QFSFileEngine::open: No file name specified`. |
| Environments | Nested shell logs, including passing capture and failing `m32`/`m35`. |
| Frequency | 44 times in both passing and failing 1920 capture logs. |
| Evidence | Capture excerpts; `m35` fail shell log. |
| Suspected cause | An empty image or wallpaper path. Not yet tied to a preview failure. |
| Reproduction | Any nested shell session. |
| Confirmed cause | Empty QML image sources were confirmed for wallpaper, `ThemeIcon` and cached preview images. After those changes the 1920 resource log still had 24 lines, about one per overflow window. |
| Correction | Empty sources no longer assign `undefined`. Cell icons stay hidden until an icon URL exists. |
| Verification | QML load of the presentation shell no longer warns about assigning `undefined` to `QUrl`. Resource logs still contain `QFSFileEngine`. |
| Remaining uncertainty | The remaining empty open is still unidentified. |

## ANIM-01 Maximized minimize elevation lasts about 7.8 s

| Field | Detail |
| --- | --- |
| Symptom | `maximized_flies_in_compositor` failed with `span_ms` 7821.8, `reveal_ms` 299, `covered_ms` 7523, `latency_ms` 15. The assertion is `span_ms <= 600`. Later `maximized_minimize_releases` passed. |
| Environments | Nested 1280×720 during the M3.6.1 sequential rerun. |
| Frequency | Intermittent. Isolated diagnostic `m331` 1280 passed 65. Other flights in the failing run were 367.5, 291.8, 664.8 at 2× speed, and 381.0 after restart. |
| Evidence | [baseline/evidence/m331-test-1280x720-rerun.json](baseline/evidence/m331-test-1280x720-rerun.json), sandbox `.sandbox/m331-test-1280x720-20261231-050230`. `effect_load_confirmed` passed with flight 280. |
| Suspected cause | Compositor elevation stayed true long after a normal reveal. `ContentTimeout` is 400 ms, so a missing preview frame does not explain 7.5 s of covered time. The compositor parse error `Expected token ','` in that sandbox is from the later intentional `effect_load_failure_detected` corruption of `main.js`, not from this check. Remaining hypotheses: delayed `animationEnded`, maximized geometry stall, nested compositor stall, or monitor event delay. |
| Reproduction | `tests/desktop/m331.py test --size 1280x720 --headless`. |
| Confirmed cause | Not confirmed. Passing runs after M3.6.2 capture changes measured 397–400 ms. The 7821.8 ms span did not reproduce. |
| Correction | Record settle, elevation wait, compositor and effect state on every measured flight. Timeouts were not raised. |
| Verification | `m331.py test` passed 65 at 1280 and 1920. See [increment3/README.md](increment3/README.md). |
| Remaining uncertainty | Whether the original stall was a missed handover `animationEnded`, compositor stall, or delayed monitor event. |

## HARNESS-01 Close control does not close, then probe 0 does not start

| Field | Detail |
| --- | --- |
| Symptom | `close_control_does_not_toggle_preview` failed with only `ok: false`. The suite then raised `probe 0 did not start`. |
| Environments | Nested 1280×720 `m35` during the M3.6.1 sequential rerun and the first M3.6.2 sequential regression. |
| Frequency | Intermittent. Isolated diagnostic reruns passed 51, with the coarse-pointer touch check skipped. The second M3.6.2 sequential 1280 m35 run passed. |
| Evidence | [baseline/evidence/m35-test-1280x720-rerun.json](baseline/evidence/m35-test-1280x720-rerun.json), sandbox `.sandbox/m35-test-1280x720-20261231-050849`. `probe-0.log` is empty. `probe-1.log` contains a normal `ready` event. Shell log shows two missing window ids and empty-file warnings. |
| Suspected cause | The close click did not remove probe 0 within 5 s. The test then `drop`s probe 0 and starts probe 0 again. The empty log means the second process produced no stdout before `Probe.ready` failed. Possible restart race, display hang, or click miss. The check records no coordinates or window list, which made diagnosis harder. |
| Reproduction | `tests/desktop/m35.py test --size 1280x720 --headless`. |
| Confirmed cause | The M3.6.2 1280 run closed probe 0 and restarted it. The later `narrow_cell_keeps_close_control` failure used a stale 36 px cell rectangle after reveal. |
| Correction | Record close diagnostics, wait for probe exit and window removal, and re-read the narrow cell after controls appear. |
| Verification | [increment4/m35-1280-recheck/](increment4/m35-1280-recheck/) passed 51. |
| Remaining uncertainty | The first M3.6.2 sequential 1280 m35 run failed the same way: close click left probe 0 alive, then `probe 0 did not start` with an empty log. Runtime still showed hovered live previews. Isolated diagnostic m35 1280 passed 51 with the touch skip. The second sequential m35 1280 passed. The original empty-log restart remains intermittent. |

## HARNESS-02 Control channel timeout

| Field | Detail |
| --- | --- |
| Symptom | First M3.6.1 sequential 1280 capture aborted with `TimeoutError: taskbar did not answer '152 list'` after `hover_released`. 41 checks had passed. |
| Environments | Nested 1280×720 presentation capture during the first full sequential run, while QML scrollbar warnings were also present. |
| Frequency | Once in that first run. Isolated 1280 capture after the scrollbar change passed 63. |
| Evidence | [baseline/evidence/m341-capture-1280x720-first.json](baseline/evidence/m341-capture-1280x720-first.json). Control timeout is 10 s in `m3_control.py`. |
| Suspected cause | Shell event loop or compositor stall. Not yet shown to be the same defect as CAP-01. The scrollbar binding loop was present in that first run and is a possible contributor, not a confirmed cause of the list timeout. |
| Reproduction | Full sequential regression, 1280 capture. |
| Confirmed cause | Not confirmed. The first M3.6.2 sequential 1280 capture timed out again: `taskbar did not answer '119 list'` during `hover_priority` after 39 passed checks. |
| Correction | Control timeouts now keep the unanswered command and report leftover command text and `runtime.json` age. Nested process logs are line-buffered. The 10 s timeout was not raised. |
| Verification | Isolated diagnostic 1280 capture passed 63. The second sequential 1280 capture passed 63. |
| Remaining uncertainty | Whether the shell event loop stalled, the command was never consumed, or the reply was delayed past 10 s. The first-run log was too short to distinguish those cases. Probe 0 kept reporting frames, and `runtime.json` still showed two previews. |

## HARNESS-03 nested_eis ctypes helper remains in m35

| Field | Detail |
| --- | --- |
| Symptom | Historical Python segmentation fault in `kate-dialog-probe.py` involving `libei.so.1`, `ei_device_keyboard_key` and ctypes. |
| Environments | Nested KWin EIS. |
| Frequency | Previous crash; current `m35` still constructs `NestedEis` for Kate unsaved-close dialogs. |
| Evidence | `tests/desktop/nested_eis.py`, `tests/desktop/m35.py`. |
| Suspected cause | ctypes bindings omit some libei signatures and object lifetimes. `ei_seat_bind_capabilities` is declared with no argtypes. |
| Reproduction | Kate overlay close path in `m35`. |
| Confirmed cause | The helper is still required: the host has no `wtype`/`ydotool` and no libei headers. Shell `key` events go to the Black Swan window, not the Kate dialog. Missing ctypes argtypes can truncate 64-bit pointers. |
| Correction | Declare argtypes, terminate the variadic bind call, keep device references, and unref them after use. |
| Verification | Kate cancel and discard passed in the m35 1280 recheck. |
| Remaining uncertainty | A native libei helper would still be preferable if development headers are added later. |

## ENV-01 Nested journald absence

| Field | Detail |
| --- | --- |
| Symptom | `systemd-cat` / `Failed to create stream fd`. |
| Environments | Nested sandbox without journald. |
| Frequency | Documented in M3.6.1. |
| Evidence | M3.6.1 increment 5 notes. |
| Suspected cause | Missing nested journal socket. |
| Confirmed cause | Previously classified as a sandbox limitation, not a PipeWire capture defect. |
| Correction | None planned. |
| Remaining uncertainty | None for capture reliability. |

## ENV-02 PipeWire Host is down

| Field | Detail |
| --- | --- |
| Symptom | `Previous Host is down` / `can't connect: Host is down`. |
| Environments | Historical nested sessions after PipeWire had already stopped. |
| Frequency | Not seen in the inspected M3.6.1 isolated capture logs. |
| Evidence | Absence in the 1920 capture excerpts (`Host is down: 0`). |
| Suspected cause | Session teardown or a crashed PipeWire, not a steady-state capture defect. |
| Confirmed cause | Not reconfirmed in this baseline. |
| Correction | Preserve teardown diagnostics in Increment 4. |
| Remaining uncertainty | Whether current teardown still races. |

## MEAS-01 runtime.json never written

| Field | Detail |
| --- | --- |
| Symptom | `m36_measure.py` reports capture runtime as unavailable. |
| Environments | Production nested sessions. |
| Frequency | Always, in M3.6 and M3.6.1. |
| Evidence | Only `tests/desktop/m36_measure.py` reads `$BLACKSWAN_RUN/runtime.json`. No writer exists. |
| Confirmed cause | Missing production writer. |
| Correction | `CaptureRuntime` writes `$BLACKSWAN_RUN/runtime.json` when the run directory is set. |
| Verification | Increment 1 capture logs and Increment 5 measurements recorded streams and lock state. |

## MEAS-02 Startup and idle PSS observations

| Field | Detail |
| --- | --- |
| Symptom | M3.6.1 startup and idle PSS were higher than M3.6 on this host. |
| Environments | Nested measurement sessions. |
| Frequency | Historical two-run or three-run observations. |
| Evidence | M3.6.1 measure README. |
| Suspected cause | Font discovery, KDE configuration, QML caches, wallpaper decode. |
| Confirmed cause | Remeasured on the current tree. Startup remains close to M3.6.1. First idle PSS is lower than M3.6.1 and still above M3.6. After the first Services open, shell PSS rises by about 19 MiB and then plateaus across four open/close cycles. |
| Correction | No further memory cut was justified. Typography, KDE integration and live previews were kept. Search still uses the hard caret blink. |
| Verification | [increment5/README.md](increment5/README.md). |
| Remaining uncertainty | Startup is still one interval from suite start to a usable taskbar. Nested log timestamps cannot split font, QML and compositor phases. |

## PIPE-01 Nested PipeWire abort after overflow teardown

| Field | Detail |
| --- | --- |
| Symptom | After overflow windows close, previews fail to restore. Capture reports `no capture stream was offered`. |
| Environments | Nested KWin 6.6.7, Intel Iris Xe, burst close of 20–24 overflow probes. |
| Frequency | Reproduced at 1280 before teardown pacing, and at 1920 with a 40 ms / 3-stream graveyard. |
| Evidence | [increment2/README.md](increment2/README.md), sandboxes `m362-resources-1280x720-20261231-114832` and `m362-resources-1920x1080-20261231-120024`. |
| Confirmed cause | Nested PipeWire aborted with `double free or corruption (!prev)`. KWin then could not reconnect. |
| Correction | Pace new streams and retired PipeWire nodes. Do not restart host PipeWire. |
| Verification | Burst resource runs at both sizes passed after one-stream / 80 ms teardown. |
| Remaining uncertainty | Whether a faster teardown can still abort PipeWire. Stress tests will repeat overflow. |

## CAP-05 Cached overflow cells kept paused streams after scrolling off screen

| Field | Detail |
| --- | --- |
| Symptom | A preview that was already cached while visible could keep a paused PipeWire stream after its cell scrolled off the taskbar. |
| Environments | Production capture lifecycle on the current tree. Scheduler `sameAction` ignores the policy reason. |
| Frequency | Confirmed from source. Live-to-offscreen already changed policy and destroyed the stream. Cached-to-offscreen did not re-apply. |
| Evidence | `Capture::setPolicy` returns when mode, fps and period are unchanged. `Capture::setPreviewVisible` previously stored the flag without `apply()`. `release()` destroys the stream only when it runs and `previewVisible` is false. |
| Confirmed cause | Overflow scrolling can leave a cached preview cached. Visibility then changed without re-evaluating retain versus destroy. |
| Correction | `setPreviewVisible` now applies the current policy. An off-screen cached preview with a stored image does not request a new stream. Returning on screen recreates a retained stream. |
| Verification | Unit test `offscreenCachedDestroysRetainedStream` passed. The overflow integration check now also requires off-screen previews to have no stream. Nested capture was not rerun while the review desktop was open. |
| Remaining uncertainty | Nested overflow still needs a capture-suite pass on this correction. |

## SEC-01 Capture privacy invariants

| Field | Detail |
| --- | --- |
| Symptom | None observed as a regression. |
| Evidence | `docs/architecture/scheduling.md`, unit tests `lock` and `capture`. Unknown lock state blocks capture. Exclusion and lock drop stream and cache. Generation checks discard late events. |
| Correction | Must be preserved while changing request and retry behaviour. |
| Remaining uncertainty | Capture suites still cover unknown lock state, simulated lock and restart while locked. Real session lock validation remains a VM task. |

## HARNESS-04 Debug presentation toggles miss clicks

| Field | Detail |
| --- | --- |
| Symptom | After a debug restart, `debug_default_mode_toggle`, `debug_animations_toggle` and `debug_slow_motion_toggle` failed. Settings stayed default `scale`, animations true, duration 280. `debug_badges_and_controls` had passed. |
| Environments | Nested 1280×720 `m341.py test` during the second sequential regression. |
| Frequency | Once in two sequential 1280 presentation runs. First-run 1280 presentation passed 63. Isolated reruns passed 63. 1920 presentation passed in both sequential runs. |
| Evidence | [regression-rerun/m341-test-1280x720.json](regression-rerun/m341-test-1280x720.json), sandbox `.sandbox/m341-test-1280x720-20261231-134045`. |
| Suspected cause | Harness clicks missed the debug controls. The failing run did not record the control rectangle. A later isolated pass recorded controls `[509, 16, 112, 104]`. |
| Reproduction | `tests/desktop/m341.py test --size 1280x720 --headless` after a full sequential 1280 run. |
| Confirmed cause | Not confirmed. Settings did not change, so the clicks did not apply. A 0.3 s post-click sleep is not by itself evidence of a slow toggle. |
| Correction | The suite now waits until the debug control rectangle is stable and records that rectangle and the settings payload. Assertions were not weakened. |
| Verification | Isolated 1280 presentation after that diagnostic change passed 63. |
| Remaining uncertainty | Whether the sequential miss was unsettled layout, a covered control, or a one-off event-delivery miss. |

## HARNESS-05 Concurrent static and slow reflow sampled a black pulse

| Field | Detail |
| --- | --- |
| Symptom | `concurrent_static_and_slow_reflow` failed at 1920×1080. Round 0 recorded `rgb` `[1, 1, 1]`, `pulse` true, mode `intermittent`. |
| Environments | Nested 1920×1080 `m331.py test` during the first sequential regression. |
| Frequency | Once in two sequential 1920 lifecycle runs. Isolated diagnostic and the second sequential run passed 65. |
| Evidence | [regression-first-run/evidence/m331-1920-concurrent.json](regression-first-run/evidence/m331-1920-concurrent.json). |
| Suspected cause | The preview sample landed on a black or empty frame during concurrent reflow. Not yet shown to be a compositor stall. |
| Reproduction | Full sequential regression, 1920 `m331.py test`. |
| Confirmed cause | Not confirmed. |
| Correction | None. The assertion was not weakened. |
| Verification | Isolated diagnostic and second sequential 1920 `m331` passed. |
| Remaining uncertainty | Whether the black sample was a missed pulse frame, a capture gap, or a sampling race. |
