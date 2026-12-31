# M3.6.2 Increment 4 — Test harness and session isolation

## Probe startup

`Probe.ready()` now reports the process exit code, event count and log tail. `probe.sh` line-buffers the QML runtime through `stdbuf` when it is available.

A 1920 resource run failed with `probe 53 did not start`. Probe 0 missed about 8 s of frame reports, and probe 53's ready event arrived just after the 15 s wait. That run is kept in [../increment2/resources-1920-probe53/](../increment2/resources-1920-probe53/). The timeout was not raised.

## m35 close and narrow-cell checks

`close_control_does_not_toggle_preview` now records the close rectangle, cell, remaining windows and probe liveness. After a failed close, the suite waits for the probe process and window to disappear before starting probe 0 again.

The first M3.6.2 `m35` 1280 run passed the close check and then failed `narrow_cell_keeps_close_control`. The recorded cell was `[1036.5, 14, 36, 108]` while the close control belonged to the revealed cell. After the check re-read the current cell rectangle, the cell was `[1027, 14, 55.5, 108]` and the close control sat inside it. The assertion was not weakened.

| Run | Result |
| --- | --- |
| [m35-1280/](m35-1280/) | 50 passed, 1 failed (`narrow_cell_keeps_close_control`), 1 skipped |
| [m35-1280-recheck/](m35-1280-recheck/) | 51 passed, 1 skipped |

The skipped check is the nested coarse-pointer case. Nested KWin reports hover effects, so that skip is unchanged.

## nested_eis

No `wtype`, `ydotool` or libei headers are installed, so the Kate dialog path still uses EIS. The ctypes helper now declares argtypes for every libei call, terminates the variadic `ei_seat_bind_capabilities` call, keeps device references, and releases them afterwards. Kate cancel and discard both passed on the recheck.

## Remaining

Session teardown still logs `Host is down` only after processes have already stopped in historical runs. Nested journald remains absent.

The first sequential regression still failed 1280 capture with a `list` timeout and 1280 m35 with a missed close followed by an empty probe restart. Isolated reruns of those suites passed. Nested process logs from the failing capture and m35 runs contained only a few lines because redirected output was fully buffered. `spawn()` now line-buffers nested processes through `stdbuf` when it is available. A control timeout keeps the unanswered command file and reports leftover command text and `runtime.json` age.

The second sequential 1280 presentation run missed all three debug toggles. The suite now waits for a stable debug-control rectangle and records that rectangle with the settings payload. An isolated 1280 presentation run after that change passed 63 with controls `[509, 16, 112, 104]`.
