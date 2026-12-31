# M3.6.2 baseline

Starting commit: `2a61b59` M3.6.1 Visual refinement, KDE integration and performance.

Working tree was clean. Host Plasma remained `ColorScheme=Psion`, `LookAndFeelPackage=org.magpie.psion.desktop`, `Icons=buuf-icons-for-plasma`.

## Host

Lenovo Yoga Slim 7 Pro, Ubuntu 26.04, Plasma/KWin 6.6.7, Intel Iris Xe, 15 GiB RAM, 4 GiB swap. At the start of this milestone about 9.2 GiB RAM and 2.3 GiB swap were in use.

A leftover M3.6.1 review session `m361-review-1280x720` was still running. Nested `kwin_wayland` PID 789367 used 90.5 MiB PSS and 184 FDs. Nested `blackswan-shell` PID 789404 used 161.9 MiB PSS and 98 FDs. Host Plasma `kwin_wayland` PID 3442 was a separate process. Nested exclusive work waited until that review session was stopped. Host Plasma was left running.

## Historical measurements

These M3.6 and M3.6.1 figures are observations from earlier sessions, not guaranteed current values.

| Quantity | M3.6 1280 | M3.6.1 1280 | M3.6 1920 | M3.6.1 1920 |
| --- | --- | --- | --- | --- |
| Startup | 1.497 s | 1.924 s | 1.544 s | 1.865 s |
| Shell idle PSS | 95.93 MiB | 102.30 MiB | 100.64 MiB | 107.57 MiB |
| Session idle PSS | 213.06 MiB | 224.07 MiB | 219.43 MiB | 229.20 MiB |

Capture rates from `runtime.json` were unavailable in both M3.6 and M3.6.1 because the production shell never wrote that file. GPU busy counters were unavailable and are not treated as zero.

CPU percentages use 2 s process CPU ticks over wall time. 100% is one logical CPU.

## Evidence used

M3.6.1 summaries were not treated as sufficient. The files under [evidence/](evidence/) are copies of the recorded JSON results and excerpts from the matching `.sandbox` logs.

The M3.6.1 increment 5 `capture-1920-fail-logs` and `capture-1920-pass-logs` `shell.log` files are byte-identical and both match the later passing sandbox `.sandbox/m341-capture-1920x1080-20261231-053552`. They are not fail-versus-pass evidence. The actual failing sandboxes were `.sandbox/m341-capture-1920x1080-20261231-051625` and `.sandbox/m341-capture-1920x1080-20261231-053023`.

## Observed M3.6.1 failures

| Suite | Result | Classification so far |
| --- | --- | --- |
| 1920 presentation capture | `shown_taskbar_restores` and the later restore/suspend cluster failed. Preview `failed`, error `no capture stream was offered`, `failures` 2, generation 36 | Production capture restore; later checks cascade because `failed` is sticky |
| 1920 `m32` | `repeated_suspend_resume` and `repeated_pause_resume` failed. Resume left the preview `failed` with `no capture stream was offered`. Suspend observation also recorded leftover error `could not store a cached frame` | Production capture; snapshot store failure is a separate symptom in the same run |
| 1280 first-run capture | Timed out: `taskbar did not answer '152 list'` after 41 passed checks | Harness/control timeout; later checks never ran |
| 1280 `m331` | `maximized_flies_in_compositor` `span_ms` 7821.8. Other flights in the same run were about 290–400 ms | Compositor elevation lasted far longer than the 280 ms flight. Cause not yet confirmed |
| 1280 `m35` | `close_control_does_not_toggle_preview` failed, then `probe 0 did not start`. Second `probe-0.log` was empty | Close click did not remove the window; restart of probe 0 then produced no stdout |

Passing isolated reruns of the same suites are recorded and are not treated as closure.

See [../issue-register.md](../issue-register.md).
