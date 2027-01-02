# Shared experiment tooling

These tools start a disposable nested desktop and run real windows inside it.

## Sandbox

```sh
tools/sandbox.py kwin
tools/sandbox.py enlightenment --timeout 60
tools/sandbox.py kwin --headless -- sh -c 'wayland-info'
```

| Backend | Session |
| --- | --- |
| `kwin` | `kwin_wayland` with XWayland. Supports `--headless` and `--outputs`. |
| `enlightenment` | Enlightenment Wayland through `E_WL_FORCE=wl`. `--headless` uses `buffer`, which advertises no output on 0.28. |
| `enlightenment-x11` | Enlightenment X11 inside rootful XWayland. |
| `hyprland`, `niri` | Nested sessions used for protocol inventories. |

`--setup PATH` runs a repository script with `sh` inside the sandbox before the compositor starts, so files that must exist at startup can be installed there. `--config DIR` copies a directory into the session's `XDG_CONFIG_HOME` first, which lets a later session start with the settings of an earlier one.

Commands run with the repository mounted read-only at `/home/repo`. Results and logs are written to `.sandbox/<run>/` on the host, which appears as `/run/blackswan` inside. Stop an interactive session with Ctrl+C.

Isolation:

- bubblewrap mounts the host read-only and hides `/home`, `/tmp` and `/run`.
- Each run gets a fresh home, XDG directories and runtime directory. Caches live in memory.
- Only GPU devices are exposed. The network namespace is private unless `--network` is given.
- Private D-Bus, dummy system bus, PipeWire and a hardware-free WirePlumber profile.
- Setuid binaries cannot elevate privileges. A private PID namespace removes every child on exit.
- When available, the run is placed in a `blackswan-<run>.scope` cgroup.
- If `bwrap` is missing, the runner exits. It does not fall back to unrestricted host execution.

All desktop, rendering, benchmark, screenshot and review work must use this sandbox or the Ubuntu virtual machine. See [docs/development/environment.md](../docs/development/environment.md#isolation-requirements).

Unit tests, offscreen Qt checks and benchmark unit tests that do not need a compositor use `tools/isolated.py`. That runner reuses the same fail-closed bubblewrap model: the host is read-only, `/home`, `/tmp` and `/run` are hidden, and a missing `bwrap` stops the run.

```sh
tools/isolated.py -- build/custom-shell/test_layout
tools/isolated.py --env QT_QPA_PLATFORM=offscreen -- build/custom-shell/test_qml
tools/isolated.py -- python3 -m unittest discover benchmarks/tests
```

Automated commands started through `tools/isolated.py` or `tools/sandbox.py` share one testing campaign budget. The default limit is 60 minutes of accumulated testing time. Interactive review sessions are exempt: omit the command, pass `--review`, or launch a documented `run` / `--leave-running` review desktop. Status, owner-approved continuation and campaign close-out:

```sh
python3 tools/test_budget.py status
python3 tools/test_budget.py continue --approve
python3 tools/test_budget.py end --approve
```

Exit status 75 means the campaign budget is exhausted. Runtime state lives in `.sandbox/testing-campaign.json` and is not committed. Short injectable deadlines are available only when `BLACKSWAN_TEST_BUDGET_STATE` points at a non-default path, which the focused budget tests use. There is no unlimited agent mode.

## Probe

`probe/probe.sh` opens a real Qt Quick window. It counts presented frames and writes JSON events for readiness, focus and visibility. Options are `--x11`, `--id N`, `--static`, `--maximize`, `--minimize-after S`, `--quit-after S`, `--pulse MS` (toggles two flat colours for latency checks), `--second` (a second top-level window in the same process), `--second-animated` (the same with animated content) and `--resize-after S WxH`.

`probe/Video.qml` loops a video file in a Qt Multimedia window.

Wayland clients do not reliably observe their minimized state, so events also carry `minimizeRequested`.

## Scenarios

```sh
tools/scenario.py kwin minimize
tools/scenario.py kwin windows --count 10 --headless
tools/scenario.py kwin workspace
tools/scenario.py kwin media
```

`minimize`, `windows`, `obscured`, `workspace`, `media` and `gpu-load` write `scenario.json` into the run directory. The `workspace` scenario cannot switch Enlightenment desktops with the stock profile, because the `msgbus` module is not loaded there. The M3 Enlightenment module supplies that control in test mode.

## Inventory and self-test

`inventory.py` records Wayland globals and installed portal backends. `upstream.py` records Ubuntu package versions and recent upstream commit activity. Captured results are in `inventory/`.

`selftest.py` runs the `minimize` scenario on KWin and Enlightenment, checks for leftover processes and compares watched host configuration files.

`build.py` compiles each component into `build/`. It defaults to four concurrent jobs, accepts a positive integer `CMAKE_BUILD_PARALLEL_LEVEL` override, and serializes independent builds.

## M3 preview experiments

`m3.py` builds and runs the live window preview experiments in this sandbox. See [experiments/M3.md](../experiments/M3.md).

`results.py` keeps result copies out of the recorded baselines and refuses to replace an existing result.

## Desktop showcase

[`desktop-showcase/run.py`](desktop-showcase/run.py) captures nested desktop configurations, rebuilds a local comparison gallery and can leave a selected review session running. See [desktop-showcase/README.md](desktop-showcase/README.md).
