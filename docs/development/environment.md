# Development environment

## Workstation

Inspected on 29 December 2026.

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

Not installed: podman, docker, labwc, Wayfire, Xephyr, Blender, stress-ng, tmux, Rust and `mpv-mpris`. Nothing was installed for this pass.

## Development targets

- **Primary workstation:** daily development and native NVIDIA testing later.
- **Minimum laptop:** Dell convertible with an AMD A9, integrated AMD graphics and a 1280x720 display. Used for lightweight usability and resource tests. Nested sessions default to this resolution.
- The XCP-ng server is unavailable and is not a dependency.

## Sandbox strategy

1. **Nested sessions** are the default. See [experiments/shared/README.md](../../experiments/shared/README.md).
2. **Ubuntu 26.04 QEMU VM** runs the Plasma reference session and the standalone Black Swan session. `provisioning/ubuntu-26.04/vm.py` provisions it with Ansible and boots copy-on-write overlays. See the [Ubuntu virtual machine](ubuntu-26.04.md#ubuntu-virtual-machine).
3. **Rootless Ubuntu 26.04 build environment** checks compilation and the unit tests. See [ubuntu-26.04.md](ubuntu-26.04.md#build-environment).
4. **Native Ubuntu installation** is reserved for candidates that pass the preview and integration stages. The plan for the Dell convertible is in [hardware-validation.md](hardware-validation.md).

The host runs newer versions than Ubuntu 26.04, notably KWin 6.8.4 against 6.6.7 and Enlightenment 0.28.0 against 0.27.1. Nested results on the host must be rechecked in the VM.

## Observations from the sandbox

These come from single functional runs on the host and are not benchmarks.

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

## Building

[experiments/shared/build.py](../../experiments/shared/build.py) builds each component on its own into `build/`. `build.py --list` names them.

```sh
experiments/shared/build.py capture
experiments/shared/build.py shell tests
experiments/shared/build.py monitor workloads
```

`capture` needs only a C++20 compiler. `shell` needs Qt 6, KPipeWire and KConfig. `--if-changed` skips a build whose sources are unchanged, which provisioning uses. The historical experiments are built with `harness`, `native` and `enlightenment`.

## Tests

```sh
experiments/custom-shell/m342.py regression
experiments/custom-shell/m342.py scripts --headless
experiments/custom-shell/m342.py animations --headless
experiments/custom-shell/m342.py display --headless
experiments/custom-shell/m342.py survey
experiments/custom-shell/m342.py boundaries
experiments/custom-shell/m341.py test --headless --size 1920x1080
experiments/custom-shell/m341.py persist --headless
experiments/custom-shell/m341.py capture --headless
python3 -m unittest discover benchmarks/tests
experiments/custom-shell/m32.py build
experiments/custom-shell/m32.py test --headless
experiments/custom-shell/m32.py run
experiments/custom-shell/m33.py test --headless
experiments/custom-shell/m33.py run --demo --debug
```

`m342.py regression`, which forwards to `m341.py regression`, runs the unit tests, the boundary checks and every desktop suite headless at 1280x720 and 1920x1080, and confirms that each check named in the [desktop specification](../specification.md) passed. It also reports how many of those checks are portable and how many test the current platform. Results go to `build/regression` or `--results`. Each suite accepts `--size`. The System Settings checks need the KCMUtils development files to build `kcm_apply`.

The unit tests need no display. The integration checks run inside the sandbox. `m341.py run`, `m33.py run` and `m32.py run` open visible nested sessions. `m342.py run` and `m341.py run` forward to `m33.py run`. `m33.py run` rebuilds only the shell binary when needed, and `--no-build` skips that.

`QT_QPA_PLATFORM=offscreen build/custom-shell/test_qml` loads the shell's QML components against the installed QML modules. It does not test a Wayland session. With [FakeAdapter.qml](../../experiments/custom-shell/tests/FakeAdapter.qml) it checks that the taskbar creates, activates, minimizes, closes and removes cells without KWin.

New suites drive the compositor through [compositor.py](../../experiments/shared/compositor.py). `m342.py display` changes the output scale with `kscreen-doctor`. Setting `KWIN_EFFECTS_FORCE_ANIMATIONS=1` before a suite passes it into the sandbox, which lets software rendering exercise the flight effect.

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
- Power consumption. CPU RAPL counters are readable only by root on this host.
- Graphics tablets, controllers and low-latency audio.

VRR, HDR and mixed refresh rates cannot be tested on the current displays. [Hardware validation](hardware-validation.md) covers the laptop.

## Storage estimates

- Nested runs: small logs per run under `.sandbox/`, which can be deleted at any time.
- Ubuntu build container, VM and overlays: estimated at about 15 GB.
- Native gaming install: estimated 100 GB or more with a large game, which needs a placement decision before native benchmarking.
