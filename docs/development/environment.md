# Development environment

## Development targets

- **CachyOS workstation:** earlier daily development and native NVIDIA testing. Inspected on 29 December 2026.
- **Ubuntu Yoga workstation:** additional daily development on Ubuntu 26.04. Inspected on 30 December 2026.
- **Minimum laptop:** Dell convertible with an AMD A9, integrated AMD graphics and a 1280x720 display. Used for lightweight usability and resource tests. Nested sessions default to this resolution.
- The XCP-ng server is unavailable and is not a dependency.

## CachyOS workstation

| Area | Details |
| --- | --- |
| Host | CachyOS, kernel 7.4.0-6-cachyos, KDE Plasma 6.8.4 on Wayland |
| CPU and memory | Intel Core i7-8700K, 12 threads, 31 GiB RAM, KVM available |
| GPU | NVIDIA GeForce RTX 3080 10 GB, open kernel module 620.85.02 |
| Displays | 3840x2160 at 60 Hz and 1920x1080 at 60 Hz. Neither reports VRR or HDR. |
| Storage | 147 GB free on a 93%-full btrfs root. An unmounted 3.6 TB NTFS disk is not used. |
| Scheduling | `ananicy-cpp` and a sched_ext scheduler are active |

Installed and relevant:

- Desktops: KWin and Plasma 6.8.4 with Plasma SDK, Enlightenment 0.28.0 with EFL 1.29.0 and headers, Hyprland 0.57.2, niri 26.04, GNOME Shell 51.2, Xfce 4.20.
- Shell tooling: Qt 6.12.1, `quickshell-git`, `layer-shell-qt`, Waybar.
- Virtualisation and builds: QEMU 11.2 with virgl and OVMF, libvirt (inactive), Ansible, bubblewrap, GCC, Clang, CMake, Meson and Ninja.
- Workloads: OBS Studio, Steam, Cyberpunk 2077, MangoHud, gamescope, Krita, Godot, Kdenlive, Inkscape, Audacity, GIMP, VLC, mpv, Zed, Firefox and Chromium.

Not installed: podman, docker, labwc, Wayfire, Xephyr, Blender, stress-ng, tmux, Rust and `mpv-mpris`. Nothing was installed for that pass.

The CachyOS host runs newer versions than Ubuntu 26.04, notably KWin 6.8.4 against 6.6.7 and Enlightenment 0.28.0 against 0.27.1. Nested results on that host must be rechecked in the VM.

## Ubuntu Yoga workstation

| Area | Details |
| --- | --- |
| Host | Lenovo Yoga Slim 7 Pro 14IAH7, Ubuntu 26.04.1 LTS, kernel 7.0.0-48-generic |
| Desktop | KDE Plasma 6.6.7 on Wayland, KWin 6.6.7, SDDM |
| CPU and memory | Intel Core i7-12700H, 20 threads, 15 GiB RAM, KVM available |
| GPU | Intel Iris Xe (ADL GT2), i915, Mesa 26.2.4 |
| Displays | 1920x1200 at 90 Hz laptop panel and 2560x1440 at 60 Hz external display |
| Storage | 138 GB free on a 468 GB ext4 root |

This machine is an additional development workstation. It is not the minimum hardware target.

The Plasma session, SDDM and login configuration were left unchanged. Black Swan is not installed as a native session. Nested KWin on this host is 6.6.7, matching Ubuntu 26.04. Installed-session checks still belong in the Ubuntu virtual machine.

## Ubuntu onboarding

Use nested sessions. Do not run [site.yml](../../provisioning/ubuntu-26.04/site.yml) against localhost, and do not replace the host desktop.

The desktop runtime packages from [packages.json](../../provisioning/ubuntu-26.04/packages.json) are already present on a Plasma 26.04 install, including `kwin-wayland`, `plasma-workspace`, KPipeWire, layer-shell-qt, PipeWire and bubblewrap. A new Ubuntu development host still needs the compiler, Qt and KDE development files:

```sh
sudo apt install --no-install-recommends \
  g++ cmake \
  qt6-base-dev qt6-declarative-dev \
  libkpipewire-dev libpipewire-0.3-dev libkf6config-dev libkf6colorscheme-dev libkf6kcmutils-dev \
  qml-qt6
```

Full M3.4.2 regression also builds the KWin monitor and the OpenGL workloads:

```sh
sudo apt install --no-install-recommends \
  kwin-dev extra-cmake-modules libdrm-dev
```

`libwayland-dev`, `pkgconf` and `libgl-dev` are required by those builds and are often already installed. `mpv` is optional; Services omits it when it is absent. QEMU, OVMF and Ansible are only needed for virtual machine work.

Build and test with the existing repository tools:

```sh
tools/build.py capture
tools/build.py shell tests
tools/build.py monitor workloads
tools/isolated.py --env QT_QPA_PLATFORM=offscreen -- build/custom-shell/test_qml
tests/desktop/m342.py boundaries
tests/desktop/m342.py run --size 1280x720
python3 tests/desktop/m3962.py quick
python3 tests/desktop/m3962.py standard
python3 tests/desktop/m3963.py quick
python3 tests/desktop/m3963.py standard
tests/desktop/m39.py test --size 1280x720
tests/desktop/m391.py test --size 1280x720
tests/desktop/m394.py test --size 1280x720
tests/desktop/m394.py stress --headless --size 1280x720 --seed 1 --operations 200
tests/desktop/m394.py matrix --headless --size 1280x720
tests/desktop/m395.py test --size 1280x720
python3 tests/desktop/m396.py quick
python3 tests/desktop/m396.py standard
```

On 30 December 2026 this Yoga host completed that baseline. Nested sessions composited with OpenGL on Mesa Intel Iris Xe, and live previews used `pipewire-dmabuf`. The second full regression matched the committed M3.4.2 suite counts at 1280x720 and 1920x1080. An earlier run of the same suite failed `lifecycle` concurrent reflow and `capture:repeated_suspend_resume` at 1280x720; both checks passed on an isolated rerun and on the second full run. Those first-run failures were not treated as assertion changes.

## Screenshots

Public product screenshots live in [`docs/screenshots/`](../screenshots/). The current curated set and per-image metadata are listed in [docs/screenshots/README.md](../screenshots/README.md). A milestone that changes the visible desktop must refresh the files that changed when suitable verified captures are available.

Keep four kinds of image separate:

- **Public product screenshots** in `docs/screenshots/` show the running nested desktop for the README and the screenshot tour. These files are version controlled.
- **Prototype screenshots** in `docs/screenshots/prototypes/` show genuine browser captures of the selected Cygnet v0.2 synthesis. Historical study captures live in `docs/screenshots/prototypes/studies/`. They are design references, not production evidence.
- **Acceptance evidence** in `experiments/m3.5-results/acceptance/` and later milestone result directories records a review of the desktop at that time.
- **Regression screenshots and showcase artefacts** are taskbar or suite grabs written by the desktop tests, and the bulk M3.9.5.1 gallery under `experiments/m3.9.5.1-results/desktop-showcase/`. Those generated files stay outside tracked source.

Capture public and acceptance shots from the nested compositor so host decorations are absent. Use Kate with a repository source file, Konsole with repository commands, Dolphin showing the repository root, and System Settings. Prefer 1920x1080 when that composition is clearer than 1280x720. Do not use mockups, composites, OpenGL workloads, debug badges or invented network, battery or wallpaper imagery. The nested desktop paints a wallpaper. Nested quick settings still report network and power as unavailable.

Refresh `docs/screenshots/` when the approved appearance changes. Do not replace those public shots with unapproved visual treatments or with prototype captures. M3.6 acceptance captures are in `experiments/m3.6-results/`. M3.6.1 acceptance captures are in `experiments/m3.6.1-results/`. M3.6.2 reliability evidence is in `experiments/m3.6.2-results/`. M3.7 capability evidence is in `experiments/m3.7-results/`. M3.7.1 integration evidence is in `experiments/m3.7.1-results/`. M3.8 presentation and relationship evidence is in `experiments/m3.8-results/`. M3.9 organisation evidence is in `experiments/m3.9-results/`. M3.9.1 stack usability evidence is in `experiments/m3.9.1-results/`. M3.9.2 composition evidence is in `experiments/m3.9.2-results/`. M3.9.3 promoted selected M3.9.2 captures into the public screenshot set. M3.9.5 Angled comparison captures are in `experiments/m3.9.5-results/`. M3.9.5.1 Isometric geometry captures and the local gallery are in `experiments/m3.9.5.1-results/`. M3.9.6 placement, theme and curated identity captures are in `experiments/m3.9.6-results/`. M3.9.6.1 interaction, title and review evidence is in `experiments/m3.9.6.1-results/`. M3.9.6.2 blade, bezel and retractable-taskbar evidence is in `experiments/m3.9.6.2-results/`. Prototype gallery images are listed in [docs/design/gallery.md](../design/gallery.md).

## Portability issues

These Ubuntu host issues are recorded for later work. They were not fixed in this pass, and host AppArmor or sysctl settings were left unchanged.

- **Rootless build environment.** [buildenv.py](../../provisioning/ubuntu-26.04/buildenv.py) starts the environment with `unshare --map-root-user --map-auto`. Ubuntu 26.04 sets `kernel.apparmor_restrict_unprivileged_userns=1`, so an unprivileged `unshare --map-root-user` fails with `write failed /proc/self/uid_map: Operation not permitted`. `uidmap` was also absent on the Yoga host. Bubblewrap works because Ubuntu ships an AppArmor profile for `bwrap`. Native compilation on Ubuntu 26.04 currently replaces this environment for day-to-day builds.
- **Virtual machine firmware paths.** [vm.py](../../provisioning/ubuntu-26.04/vm.py) looks for `/usr/share/edk2/x64/OVMF_CODE.4m.fd` and `OVMF_VARS.4m.fd`, the CachyOS/Arch layout. Ubuntu 26.04 `ovmf` ships `/usr/share/OVMF/OVMF_CODE_4M.fd` and `/usr/share/OVMF/OVMF_VARS_4M.fd`.

## Isolation requirements

All testing must remain inside an approved isolated environment. This includes unit tests, integration tests, rendering workloads, desktop sessions, benchmarks, screenshot generation, interactive review, and installation or deployment validation.

Preserve host operating system integrity, parent KDE environment integrity, filesystem isolation, configuration isolation, session isolation, scoped GPU access, controlled display access, private credentials, explicit writable directories and fail-closed execution. If the sandbox cannot start, stop and report the failure. Do not fall back to unrestricted host execution.

Desktop sessions, integration suites, nested screenshots and review sessions use the nested sandbox or the Ubuntu virtual machine. Unit tests, offscreen Qt checks and benchmark unit tests use `tools/isolated.py`. That runner applies the same fail-closed bubblewrap model without starting a compositor. `QT_QPA_PLATFORM=offscreen` is a Qt platform choice inside that isolation. It is not isolation by itself. If the sandbox cannot start, stop and report the failure. Do not fall back to unrestricted host execution.

Yoga and Bender remain valid development hosts subject to mandatory isolation. The Dell remains the designated future physical deployment target, subject to separate authorisation.

## Sandbox strategy

1. **Nested sessions** are the default. See [tools/README.md](../../tools/README.md).
2. **Ubuntu 26.04 QEMU VM** runs the Plasma reference session and the standalone Black Swan session. `provisioning/ubuntu-26.04/vm.py` provisions it with Ansible and boots copy-on-write overlays. See the [Ubuntu virtual machine](ubuntu-26.04.md#ubuntu-virtual-machine).
3. **Rootless Ubuntu 26.04 build environment** checks compilation and the unit tests. See [ubuntu-26.04.md](ubuntu-26.04.md#build-environment). It currently expects an unprivileged `unshare` mapping that Ubuntu 26.04 restricts.
4. **Native Ubuntu installation** is reserved for candidates that pass the preview and integration stages. The plan for the Dell convertible is in [hardware-validation.md](hardware-validation.md).

## Observations from the CachyOS sandbox

These come from single functional runs on the CachyOS host and are not benchmarks.

| Session | Visible probe | Minimized probe |
| --- | --- | --- |
| KWin 6.8.4, Wayland client | 60 fps | 0 fps |
| KWin 6.8.4, XWayland client | 60 fps | 0 fps |
| Enlightenment 0.28.0 Wayland, default engine | 60 fps | 0 fps |
| Enlightenment 0.28.0 X11 in rootful XWayland | 60 fps | 58 fps |

- On KWin the probe stopped drawing on another virtual desktop and kept drawing at full rate when covered by a maximized window.
- KWin window screencasting worked inside the sandbox. A throwaway QML client using `TasksModel`, `ScreencastingRequest` and `PipeWireSourceItem` received a DMA-BUF stream.
- With `E_COMP_ENGINE=gl`, nested Enlightenment 0.28.0 on this NVIDIA host failed to present the Qt probe with EGL errors and reported 0 fps. The sandbox therefore keeps the default engine.
- VLC exposed MPRIS on the private bus and obeyed pause and play.

## Observations from the Yoga nested sessions

These are nested KWin 6.6.7 results on Intel Iris Xe, not native Black Swan session measurements.

- Headless and visible nested KWin both reported `Compositing Type: OpenGL` and `OpenGL renderer string: Mesa Intel(R) Iris(R) Xe Graphics (ADL GT2)`.
- A live probe preview reported `path: pipewire-dmabuf` in both headless and visible nested sessions.
- `m341.py capture` covered live pixels, minimized intermittent refresh, hover priority, stale static windows and the rest of the capture schedule.
- `m33.py test` kept Scale as the default, resized Reflow windows and reused the capture stream.
- `m331.py test` and `m342.py animations` loaded the flight effect without `KWIN_EFFECTS_FORCE_ANIMATIONS`. The software-rendered Ubuntu VM disables that effect unless animations are forced.
- `m342.py display` passed layout, Reflow and output scales 1.25, 1.5 and 2.
- Services listed Konsole, Dolphin, System Settings, Kate and the OpenGL workloads. Firefox and mpv were omitted because they are not installed on this host.

## Building

[tools/build.py](../../tools/build.py) builds each component on its own into `build/`. `build.py --list` names them.

```sh
tools/build.py capture
tools/build.py shell tests
tools/build.py monitor workloads
```

Compilation is limited to four concurrent jobs by default, because this Yoga has 15 GiB of RAM and an unrestricted `cmake --build --parallel` can start enough `cc1plus` processes to exhaust memory. Set `CMAKE_BUILD_PARALLEL_LEVEL` to a positive integer to override that limit. Invalid values are rejected. The resolved job count is passed explicitly to `cmake --build --parallel`. Independent builds take an exclusive lock in `build/.build.lock` so two compilations cannot overlap. Desktop test runners and historical experiment scripts use the same helper. The Ubuntu virtual machine keeps its own two-job guest rebuild, which is stricter than the host default.

```sh
CMAKE_BUILD_PARALLEL_LEVEL=2 tools/build.py shell tests
```

`capture` needs only a C++20 compiler. `shell` needs Qt 6, KPipeWire, KConfig, KService and KIO. `--if-changed` skips a build whose sources are unchanged, which provisioning uses. The historical experiments are built with `harness`, `native` and `enlightenment`.

A documented development environment installs `libkf6service-dev` and `libkf6kio-dev`. When those headers are absent, CMake can use `BLACKSWAN_KF6_DEV_PREFIX` or a local extract under `build/kf6-dev`. That extract is a host workaround, not a provisioning input. Ubuntu package names stay in `provisioning/ubuntu-26.04/packages.json`.

## Testing budget and tiers

Automated testing shares one campaign budget across `tools/isolated.py` and budgeted `tools/sandbox.py` invocations. The campaign accumulates while budgeted jobs run and pauses when none are running, so source editing, documentation work and waiting for the owner do not consume the hour. Starting another command does not reset elapsed time. Parallel jobs share the same wall-clock budget.

The default limit is 60 minutes. The runner warns at 45 minutes, stops scheduling expensive scenarios at 55 minutes, and at 60 minutes terminates campaign-owned test processes, preserves results, records incomplete work separately and exits with status 75. Continuation requires explicit owner approval:

```sh
python3 tools/test_budget.py status
python3 tools/test_budget.py continue --approve
python3 tools/test_budget.py end --approve
```

Each approved continuation grants a further 60 minutes unless the owner specifies otherwise. There is no automatic renewal, cooldown resume or unlimited agent mode. Review desktops started with no command, `--review`, `--inside run` or `--leave-running` are exempt unless automated tests are actively running against them. Budget enforcement terminates only processes belonging to the campaign.

Quick is the ordinary development tier: relevant checks, 1920×1080, at most 20 pointer interactions. Standard is milestone acceptance: 100 pointer interactions where relevant, 1280×720 constrained layout, smoke checks at 1920×1200 and 3840×2160, and relevant historical scenarios. Extended is explicit release validation, including 500-click stress and `m342.py regression`. Individual historical suites remain independently invocable.

Failed pointer interactions can be replayed without repeating the whole prefix:

```sh
python3 tests/desktop/m3962.py test --size 1920x1080 --replay-index 444
python3 tests/desktop/m3961.py test --size 1920x1080 --replay-index 444
python3 tests/desktop/m3962.py probe-miss --size 1920x1080
```

`--replay-index` reconstructs a bounded window of eight preceding interactions. Failures that depend on accumulated desktop state still need that documented window. Override click counts with `--clicks`.

Enforcement limitations: a process that bypasses `tools/isolated.py` and `tools/sandbox.py` is not budgeted; deleting `.sandbox/testing-campaign.json` starts a new campaign; host-side compilation between isolated jobs is not counted as testing time; review detection uses documented command markers rather than inspecting whether a human is present.

Focused budget checks, using short injectable deadlines:

```sh
tools/isolated.py -- python3 tests/tools/test_budget.py BudgetLibraryTests TierSelectionTests
python3 tests/tools/test_budget.py BudgetEnforcementTests
```

## Tests

```sh
python3 tests/desktop/m3962.py quick
python3 tests/desktop/m3962.py standard
tests/desktop/m342.py regression
tests/desktop/m342.py scripts --headless
tests/desktop/m342.py animations --headless
tests/desktop/m342.py display --headless
tests/desktop/m342.py survey
tests/desktop/m342.py boundaries
tests/desktop/m341.py test --headless --size 1920x1080
tests/desktop/m341.py persist --headless
tests/desktop/m341.py capture --headless
tools/isolated.py -- python3 -m unittest discover benchmarks/tests
tests/desktop/m32.py build
tests/desktop/m32.py test --headless
tests/desktop/m32.py run
tests/desktop/m33.py test --headless
tests/desktop/m36.py test --headless
tests/desktop/m36.py providers --headless
python3 tests/desktop/m36_capture.py --size 1280x720 --label after --no-build --out experiments/m3.6.1-results/visual/1280x720
python3 tests/desktop/m36_measure.py --size 1280x720 --label after --no-build --out experiments/m3.6.1-results/measure
python3 tests/desktop/m361.py apps --headless --no-build
python3 tests/desktop/m362.py resources --size 1280x720 --headless
python3 tests/desktop/m362.py stress --size 1280x720 --cycles 20 --headless
python3 tests/desktop/m362.py endurance --size 1280x720 --minutes 30 --headless
tests/desktop/m371.py test --headless
tests/desktop/m38.py test --headless
tests/desktop/m39.py test --headless
tests/desktop/m391.py test --headless
tests/desktop/m392.py test --headless
tests/desktop/m394.py test --headless
tests/desktop/m394.py stress --headless --seed 1 --operations 200
tests/desktop/m394.py matrix --headless
tests/desktop/m394.py matrix --headless --size 1920x1080
tests/desktop/m394.py matrix --headless --size 1920x1200
tests/desktop/m394.py matrix --headless --size 3840x2160
tests/desktop/m395.py test --size 1280x720
tests/desktop/m395.py test --headless --size 1920x1080
python3 tests/desktop/m395.py run --size 1920x1080
python3 tests/desktop/m395.py run --size 1280x720
python3 tests/desktop/m395.py run --size 1920x1200
python3 tests/desktop/m395.py run --size 3840x2160
python3 tests/desktop/m396.py test --size 1920x1080
python3 tests/desktop/m396.py showcase --size 1920x1080
python3 tests/desktop/m396.py run --size 1920x1080
python3 tools/desktop-showcase/run.py --matrix
python3 tools/desktop-showcase/run.py --scaled
python3 tools/desktop-showcase/run.py --gallery
python3 tools/desktop-showcase/run.py --showcase
python3 tools/desktop-showcase/run.py --leave-running --resolution 1280x720 --composition floating-islands --height 104 --presentation flat
python3 tools/sandbox.py kwin --name m371-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  -- python3 /home/repo/experiments/m3.7.1-results/review_session.py
python3 tools/sandbox.py kwin --name m38-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  -- python3 /home/repo/experiments/m3.8-results/review_session.py
python3 tools/sandbox.py kwin --name m39-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  --env QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins \
  -- python3 /home/repo/experiments/m3.9-results/review_session.py
python3 tools/sandbox.py kwin --name m394-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  --env QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins \
  -- python3 /home/repo/experiments/m3.9.4-results/review_session.py
tests/desktop/m33.py run --demo --debug
```

`m342.py regression`, which forwards to `m341.py regression`, is an Extended suite. It runs the unit tests, the boundary checks and every desktop suite headless at 1280x720 and 1920x1080, including the tray suites, and confirms that each check named in the [desktop specification](../specification.md) passed. Invoke it only when Extended validation is requested. It also reports how many of those checks are portable and how many test the current platform. Results go to `build/regression` or `--results`. Each suite accepts `--size`. The System Settings checks need the KCMUtils development files to build `kcm_apply`. Full regression also needs the monitor and workload builds.

`tests/desktop/m395.py run --size 1920x1080` opens a visible nested review desktop with Floating Islands, Large height and Angled Isometric cards. Equivalent sizes are 1280x720, 1920x1200 and 3840x2160. That session stays open until the terminal is stopped. The local comparison gallery is `experiments/m3.9.5.1-results/desktop-showcase/index.html`.

`tests/desktop/m3961.py test --size 1920x1080` injects compositor pointer events into an isolated nested session and records intended versus actual window identity. `tests/desktop/m3962.py test --size 1920x1080` checks blade mounting, integrated titles, retractable visibility and compositor pointer reliability. Ordinary `test` runs use at most 20 pointer interactions unless `--clicks` is set. `tests/desktop/m3962.py quick` and `standard` run the proportionate milestone tiers. `tests/desktop/m3962.py extended` keeps the 500-click suite and historical coverage, and runs only when requested. `tests/desktop/m3962.py probe-miss --size 1920x1080` and `--replay-index` replay recorded miss sequences. `tests/desktop/m3962.py run --size 1920x1080` opens the populated Top retractable Neon review desktop and leaves it running until the terminal is stopped. `tests/desktop/m3963.py test --size 1920x1080` checks partial retraction, persistent blade exposure, direct activation and hover deployment. `tests/desktop/m3963.py quick` and `standard` run the proportionate milestone tiers. `tests/desktop/m3963.py run --size 1920x1080` opens the populated Bottom Screen-edge Neon review desktop and leaves it running until the terminal is stopped.

The unit tests need no display. The integration checks run inside the sandbox. `m341.py run`, `m33.py run` and `m32.py run` open visible nested sessions. `m342.py run` and `m341.py run` forward to `m33.py run`. `m33.py run` rebuilds only the shell binary when needed, and `--no-build` skips that.

`tools/isolated.py --env QT_QPA_PLATFORM=offscreen -- build/custom-shell/test_qml` loads the shell's QML components against the installed QML modules. It does not test a Wayland session. With [FakeAdapter.qml](../../tests/shell/FakeAdapter.qml) it checks that the taskbar creates, activates, minimizes, closes and removes cells without KWin.

New suites drive the compositor through [compositor.py](../../tools/compositor.py). `m342.py display` changes the output scale with `kscreen-doctor`. Setting `KWIN_EFFECTS_FORCE_ANIMATIONS=1` before a suite passes it into the sandbox, which lets software rendering exercise the flight effect.

## Session lock validation

The sandbox starts KWin with `--no-lockscreen`, so the scheduled shell runs there with `BLACKSWAN_SANDBOX_LOCK=absent`, and the tests use a stand-in `org.freedesktop.ScreenSaver` service. To validate real locking later:

1. Use a disposable virtual machine with its own user account and a Plasma Wayland session, never the host desktop.
2. Start the scheduled shell there with one animated and one minimized window, one of them cached.
3. Lock the session with `loginctl lock-session` from an SSH connection to the VM.
4. Confirm from SSH that no `kwin-screencast` PipeWire nodes remain and that the minimized window stops rendering.
5. Unlock and confirm that previews return with fresh frames.

## Tests requiring native hardware

- Gaming frame pacing, direct scanout, VRR, HDR and input latency.
- NVIDIA and AMD driver behaviour, multi-monitor gaming, suspend and resume.
- Responsiveness under GPU saturation, OBS capture and encoding overhead.
- Power consumption. CPU RAPL counters are readable only by root on the CachyOS host.
- Graphics tablets, controllers and low-latency audio.

VRR, HDR and mixed refresh rates cannot be tested on the CachyOS displays. Nested Intel results on the Yoga do not replace native-session validation. [Hardware validation](hardware-validation.md) covers the Dell laptop.

## Storage estimates

- Nested runs: small logs per run under `.sandbox/`, which can be deleted at any time.
- Ubuntu build container, VM and overlays: estimated at about 15 GB.
- Native gaming install: estimated 100 GB or more with a large game, which needs a placement decision before native benchmarking.
