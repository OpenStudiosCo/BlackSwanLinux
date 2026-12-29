# Shared experiment tooling

These tools start a disposable nested desktop and run real windows inside it.

## Sandbox

```sh
experiments/shared/sandbox.py kwin
experiments/shared/sandbox.py enlightenment --timeout 60
experiments/shared/sandbox.py kwin --headless -- sh -c 'wayland-info'
```

| Backend | Session |
| --- | --- |
| `kwin` | `kwin_wayland` with XWayland. Supports `--headless` and `--outputs`. |
| `enlightenment` | Enlightenment Wayland through `E_WL_FORCE=wl`. `--headless` uses `buffer`, which advertises no output on 0.28. |
| `enlightenment-x11` | Enlightenment X11 inside rootful XWayland. |
| `hyprland`, `niri` | Nested sessions used for protocol inventories. |

Commands run with the repository mounted read-only at `/home/repo`. Results and logs are written to `.sandbox/<run>/` on the host, which appears as `/run/blackswan` inside. Stop an interactive session with Ctrl+C.

Isolation:

- bubblewrap mounts the host read-only and hides `/home`, `/tmp` and `/run`.
- Each run gets a fresh home, XDG directories and runtime directory. Caches live in memory.
- Only GPU devices are exposed. The network namespace is private unless `--network` is given.
- Private D-Bus, dummy system bus, PipeWire and a hardware-free WirePlumber profile.
- Setuid binaries cannot elevate privileges. A private PID namespace removes every child on exit.
- When available, the run is placed in a `blackswan-<run>.scope` cgroup.

## Probe

`probe/probe.sh` opens a real Qt Quick window. It counts presented frames and writes JSON events for readiness, focus and visibility. Options are `--x11`, `--id N`, `--static`, `--maximize`, `--minimize-after S` and `--quit-after S`.

Wayland clients do not reliably observe their minimized state, so events also carry `minimizeRequested`.

## Scenarios

```sh
experiments/shared/scenario.py kwin minimize
experiments/shared/scenario.py kwin windows --count 10 --headless
experiments/shared/scenario.py kwin workspace
experiments/shared/scenario.py kwin media
```

`minimize`, `windows`, `obscured`, `workspace`, `media` and `gpu-load` write `scenario.json` into the run directory. The `workspace` scenario cannot switch Enlightenment desktops with the stock profile, because the `msgbus` module is not loaded there. The Enlightenment experiment needs to supply that control.

## Inventory and self-test

`inventory.py` records Wayland globals and installed portal backends. `upstream.py` records Ubuntu package versions and recent upstream commit activity. Captured results are in `inventory/`.

`selftest.py` runs the `minimize` scenario on KWin and Enlightenment, checks for leftover processes and compares watched host configuration files.
