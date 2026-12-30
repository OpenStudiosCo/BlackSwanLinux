# M3.5 results

Recorded on 30 December 2026 on the Ubuntu Yoga workstation. Nested sessions used KWin 6.6.7. The host Plasma session, SDDM and the Cygnet v0.1 prototype were left unchanged. The prototype SHA-256 is still `5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d`.

This record covers the build-concurrency recovery and M3.5 increment 4, the system tray and quick settings. The later functional acceptance review is in [acceptance](acceptance/README.md). Increment 5, desktop experience, appearance and Services, is in [increment-5](increment-5/README.md). The shared object model and Inspect remain deferred.

## Build concurrency

A previous compilation ran `cmake --build --parallel` with no job limit. The kernel OOM killer then stopped the Cursor session after at least 29 concurrent `cc1plus` processes.

`tools/build.py` now defaults to four concurrent jobs, accepts a positive integer `CMAKE_BUILD_PARALLEL_LEVEL` override, rejects invalid values, passes the resolved count to `cmake --build --parallel`, and serializes independent builds. Desktop runners and the historical baseline helper use the same helper. The Ubuntu guest keeps its stricter two-job rebuild.

A clean `tools/build.py tests` rebuild peaked at 4 `cc1plus` processes. Peak memory use was about 6.4 GiB. Swap use stayed at the 1.5 GiB already present after the earlier OOM. Host swap, kernel settings and OOM policy were not changed.

## Tray

The floating taskbar keeps Services on the left, a scrollable window area in the centre and the tray on the right. Closed height remains 136 px. The tray shows settings, up to four StatusNotifier items, status indicators, clock and date. Clock, indicators and overflow open compact quick settings. Taskbar configuration edits the same versioned TOML file as the presentation preferences.

Production audio uses PipeWire. Network and power use NetworkManager and UPower on the system bus. StatusNotifier items use an in-process watcher and host. The shell does not start `plasmashell` or `kded6`.

Fake providers run only inside the nested sandbox. Nested production sessions do not share the host system bus, so NetworkManager and UPower report unavailable there. Nested audio used the private PipeWire instance and reported available. Real network and power behaviour still needs a virtual machine or hardware session.

Screenshots are in [screenshots](screenshots) and [regression-rerun/screenshots](regression-rerun/screenshots).

## Resource cost

Measured in headless nested 1280x720 sessions. These are nested figures, not native-session measurements.

| Session | Shell PSS | Session PSS | Idle shell CPU | Startup |
| --- | --- | --- | --- | --- |
| M3.5 desktop at `2b0c785`, before the tray | 67.2 MiB | 165.9 MiB | 0.5% | 0.23 s |
| Increment 4 with isolated fake providers | 77.3 MiB | 176.0 MiB | 1.0% | 0.30 s |
| Increment 4 with production providers | 78.2 MiB | 177.0 MiB | 0.0% | 0.30 s |

The tray added about 11 MiB of shell PSS. No extra background daemon was started. Starting `kded6` in the nested production session added a 28.2 MiB process, published `org.kde.kded6`, and loaded no modules. The in-process StatusNotifier watcher was already present. `kded6` is not a default.

Already-installed packages used by the new backends: `libpipewire-0.3-dev` 362 KiB, NetworkManager 7.4 MiB, UPower 500 KiB. No host packages were installed. The shell binary grew from 648 KiB to 966 KiB.

Details are in [measurements](measurements).

## Regression

`tests/desktop/m341.py regression` ran the unit tests, boundary checks and every desktop suite, including `m36.py test` and `m36.py providers`, at 1280x720 and 1920x1080. Display checks included large fonts and fractional scales.

The first full run is in [regression](regression). It failed `m32.py test` capture resume checks, `m340.py test` `menu_fits_above_taskbar` at 1280x720, and three `m341.py test` placeholder checks at 1920x1080. The M3.5 window menu now includes Preview, Icon and Hidden, so the old 140 px height cap was stale. The check now requires the menu to fit in the space above the closed taskbar. Isolated reruns of the capture and placeholder checks passed.

The second full run is in [regression-rerun](regression-rerun). Every suite passed at 1280x720. At 1920x1080 every suite passed except `m32.py test`, which stopped with `RuntimeError: can't connect: Host is down` after 50 checks. An isolated rerun of that suite then passed 60 checks.

| Suite | 1280x720 | 1920x1080 |
| --- | --- | --- |
| `m32.py test` on `ScheduledShell` | 60 | 60 isolated rerun |
| `m33.py test` | 56 | 56 |
| `m331.py test` | 65 | 65 |
| `m340.py test` | 24 | 24 |
| `m341.py capture` | 60 | 60 |
| `m341.py test` | 63 | 63 |
| `m341.py persist` | 14 | 14 |
| `m342.py scripts` | 18 | 18 |
| `m342.py animations` | 40 | 40 |
| `m342.py display` | 22 | 22 |
| `m35.py test` | 47 | 47 |
| `m36.py test` | 45 | 45 |
| `m36.py providers` | 8 | 8 |
| Specification references | 315 | 315 |

The nine unit groups and ten boundary checks passed. The specification names 307 portable checks and 55 platform implementation checks, including those that run only in the virtual machine.

## Acceptance regression

After the StatusNotifier timeout fix and the assertion audit, `tests/desktop/m342.py regression` ran sequentially at 1280x720 and 1920x1080. Results are in [acceptance-regression](acceptance-regression). Every suite passed. The specification named 318 checks at each size: 308 portable and 57 platform, including virtual-machine-only names that this nested run does not execute.

| Suite | 1280x720 | 1920x1080 |
| --- | --- | --- |
| `m32.py test` | 60 | 60 |
| `m33.py test` | 56 | 56 |
| `m331.py test` | 65 | 65 |
| `m340.py test` | 24 | 24 |
| `m341.py capture` | 60 | 60 |
| `m341.py test` | 63 | 63 |
| `m341.py persist` | 14 | 14 |
| `m342.py scripts` | 18 | 18 |
| `m342.py animations` | 40 | 40 |
| `m342.py display` | 22 | 22 |
| `m35.py test` | 51 passed, 1 skipped | 51 passed, 1 skipped |
| `m36.py test` | 54 | 54 |
| `m36.py providers` | 10 | 10 |
| Specification references | 318 | 318 |

`touch_controls_follow_hover_capability` was skipped because the nested session reported hover effects. The skip is recorded and is not a pass. `repeated_suspend_resume`, `repeated_pause_resume` and the hung StatusNotifier check all passed. The hung-item providers check opened quick settings in 0.39 s.

## Limitations

- Nested production sessions cannot see host NetworkManager or UPower. Those integrations need VM or hardware validation.
- Quick settings shortcuts open KDE settings modules when those modules are present.
- Help remains omitted until a real help surface exists.
- StatusNotifier overflow shows four items and a remainder count.
- Inspect, MPRIS widgets and the shared object model are later increments. Increment 5 added wallpaper and the Services manager; see [increment-5](increment-5/README.md).
