# Ubuntu 26.04 compatibility

M3.2.2 built the selected shell, the capture controller, the benchmark monitor and the workloads against Ubuntu 26.04 LTS packages and ran their unit tests. No Ubuntu desktop session has been run. Results are in [ubuntu-build.json](../../experiments/m3.2.2-results/ubuntu-build.json).

## Summary

The scheduled shell compiles and passes its unit tests on Ubuntu's Qt 6.10.2 and KPipeWire 6.6.7 without changes. The only compatibility fix was in the benchmark monitor.

These results cover compilation, logic and QML loading. Whether the shell works in a real Ubuntu session is left to the [VM validation plan](#vm-validation-plan).

## Build environment

[provisioning/ubuntu-26.04/buildenv.py](../../provisioning/ubuntu-26.04/buildenv.py) creates a disposable Ubuntu 26.04 root filesystem in `build/ubuntu-26.04`.

```sh
provisioning/ubuntu-26.04/buildenv.py setup
provisioning/ubuntu-26.04/buildenv.py build
provisioning/ubuntu-26.04/buildenv.py test
provisioning/ubuntu-26.04/buildenv.py shell
provisioning/ubuntu-26.04/buildenv.py clean
```

- It needs `unshare`, `newuidmap`, `newgidmap`, `curl` and a subordinate ID range in `/etc/subuid` and `/etc/subgid`. No root access or container runtime is used.
- `setup` downloads `ubuntu-base-26.04.1-base-amd64.tar.gz` from `cdimage.ubuntu.com` and checks it against the published `SHA256SUMS` and the digest pinned in [packages.json](../../provisioning/ubuntu-26.04/packages.json).
- Packages come from the official archive configured in that image and are installed with `--no-install-recommends`. Package versions follow the archive, so a later setup may install newer updates. The installed versions are written to `build/ubuntu-26.04/installed.json`.
- `build` runs [experiments/shared/build.py](../../experiments/shared/build.py) inside the environment as an unprivileged user without network access. It accepts component names and defaults to `capture shell tests monitor workloads`.
- The repository is mounted read-only at `/home/repo`. Build output goes to `build/ubuntu-26.04/out`, mounted at `/home/repo/build`, so host build products are untouched.
- `test` runs the unit tests, the benchmark tests, the KPipeWire stream lookup against a private PipeWire and the QML component check.

| Item | Disk usage |
| --- | --- |
| Root filesystem with 915 packages | 1.9 GB |
| Base image | 35 MB |
| Build output | 11 MB |
| Total | About 2.0 GB |

## Dependencies

[packages.json](../../provisioning/ubuntu-26.04/packages.json) is the dependency manifest. Versions below are those installed on 29 December 2026. Qt and KDE are in `universe`.

### Desktop runtime

| Package | Version | Purpose |
| --- | --- | --- |
| `kwin-wayland` | 4:6.6.7-0ubuntu0.1 | Compositor, screencast plugin and lock service |
| `plasma-workspace` | 4:6.6.7-0ubuntu0.1 | `org.kde.taskmanager` QML module |
| `qml6-module-org-kde-pipewire` | 6.6.7-0ubuntu0.1 | `PipeWireSourceItem` |
| `qml6-module-org-kde-layershell` | 6.6.4-0ubuntu1 | Layer shell QML |
| `layer-shell-qt` | 6.6.4-0ubuntu1 | Layer shell Wayland integration |
| `qml6-module-org-kde-kirigami` | 6.24.0-0ubuntu1 | Icons |
| `kf6-breeze-icon-theme` | 6.24.0-0ubuntu1 | Icon theme |
| `qt6-wayland` | 6.10.2-4 | Qt Wayland platform |
| `pipewire` | 1.6.2-1ubuntu1.3 | Capture transport |
| `wireplumber` | 0.5.13-1ubuntu1.1 | PipeWire session manager |

These pull in the Qt Quick QML modules, `libkscreenlocker6` 6.6.5, `libtaskmanager6` 6.6.7, `libkf6windowsystem6` 6.24.0, `dbus-user-session` and Mesa 26.2.4.

### Development and benchmarking

| Group | Packages |
| --- | --- |
| Shell build | `g++` 15.2.0, `cmake` 4.2.3, `make` 4.4.1, `python3` 3.14.3, `qt6-base-dev` 6.10.2, `qt6-declarative-dev` 6.10.2, `libkpipewire-dev` 6.6.7 |
| Tests | `dbus-daemon` 1.16.2 |
| Monitor | `kwin-dev` 6.6.7, `extra-cmake-modules` 6.24.0, `libwayland-dev` 1.24.0, `libdrm-dev` 2.4.134, `pkgconf` 2.5.1 |
| Workloads | `libgl-dev` 1.7.0 |

`kwin-dev` does not declare `extra-cmake-modules`, `libwayland-dev` or `libdrm-dev`, which `KWinConfig.cmake` requires. `pkgconf` lets ECM locate the Wayland protocol files.

Running the sandbox and benchmarks in a session also needs `bubblewrap`, `pipewire-bin`, `pipewire-pulse`, `qml-qt6`, `python3-gi`, `mpv`, `ffmpeg` and `konsole`.

## Build results

| Component | Ubuntu 26.04 | Host |
| --- | --- | --- |
| `capture` | Passed | Passed |
| `shell` | Passed | Passed |
| `tests` | Passed | Passed |
| `monitor` | Passed after the fix below | Passed |
| `workloads` | Passed | Passed |
| `harness` | Passed | Passed |
| `native`, `enlightenment` | Not built | `native` passed |
| Benchmark unit tests | 17 passed | 17 passed |
| KPipeWire stream lookup | Passed | Passed in the sandbox |
| QML component check | Passed | Passed |

### Compatibility changes

- `VirtualDesktopManager::currentDesktop()` takes an output in KWin 6.8 and no argument in 6.6. A small template in [monitor.cpp](../../benchmarks/workloads/monitor/monitor.cpp) selects the available form at compile time.
- [bench.py](../../benchmarks/scripts/bench.py) now builds the M3.1 native probes only for runs that use them.

The shell, the capture controller and `PipeWireBridge` needed no changes. `PipeWireSourceStream::setRequestedSize` is absent in KPipeWire 6.6.7 and is used only by the M3.1 harness, which already guards it. The KWin effect interfaces used by `native-draw` differ in 6.6, as recorded in [rendering.md](../architecture/rendering.md#costs-of-running-code-inside-kwin), and were not ported.

### QML component check

[test_qml.cpp](../../experiments/custom-shell/tests/test_qml.cpp) loads every QML component of the scheduled shell on Qt's offscreen platform. It creates the shell and a capture stream and confirms that `TasksModel` offers the roles and methods the shell uses. On 6.6 `TasksModel` reports no roles without a window backend, so the check reads the `AbstractTasksModel` role enumeration.

This check has no compositor. Layer shell surfaces, window listing and capture are not exercised.

## Private and unstable interfaces

| Interface | Used by | Risk |
| --- | --- | --- |
| `PipeWireSourceStream` found as a child of `PipeWireSourceItem` | `PipeWireBridge` | Internal KPipeWire structure. Capture fails with an explicit error if it changes |
| `org.kde.taskmanager` QML module | `KWinAdapter`, `CaptureStream` | Shipped inside `plasma-workspace` without a separate package |
| `org_kde_plasma_window_management`, `zkde_screencast_unstable_v1` | Through `org.kde.taskmanager` | KDE protocols that KWin 6.6 restricts to declared executables |
| KWin C++ effect and window APIs | Benchmark monitor only | Tied to one KWin build |

## KDE components and services

| Component | Installed | Running |
| --- | --- | --- |
| KWin (`kwin_wayland`) | Required | Required |
| kscreenlocker (`libkscreenlocker6`) | Required | Required. It runs inside KWin and provides `org.freedesktop.ScreenSaver` |
| `plasma-workspace` | Required for `org.kde.taskmanager` | `plasmashell` is not required |
| KPipeWire, layer-shell-qt, Kirigami, KWindowSystem | Required | Libraries loaded by the shell |
| Session D-Bus | Required | Required |
| PipeWire and WirePlumber | Required | Required |
| `plasma-desktop-data` | Optional. Provides the standard lock screen | No |
| `kactivitymanagerd`, `kded6`, `ksmserver` | Pulled in by `plasma-workspace` | Not required by the shell |

### Standalone KWin session

A session without `plasmashell` starts `kwin_wayland` or `kwin_wayland_wrapper` directly and launches the shell inside it.

- **Lock service.** KWin enables kscreenlocker unless started with `--no-lockscreen`. Without the service the shell's lock state stays `unknown` and no previews are captured. The standard lock screen QML is in `plasma-desktop-data`. Without it `kscreenlocker_greet` falls back to a built-in locker, whose QML modules are present in the build environment. `loginctl lock-session` also needs a logind session.
- **Capture permissions.** KWin 6.6 grants `org_kde_plasma_window_management` and `zkde_screencast_unstable_v1` only when an installed desktop entry whose `Exec` resolves to the shell executable declares them in `X-KDE-Wayland-Interfaces`. The entry is looked up through KService, so it must be installed before the shell starts. Ubuntu ships `plasma-applications.menu`, and whether the lookup works without `XDG_MENU_PREFIX=plasma-` needs checking in the VM.
- **Compositing.** Screencasting requires OpenGL compositing.
- **Other services.** Notifications, the system tray, portals and session startup are listed in [custom-shell.md](../architecture/custom-shell.md#session-services).

## Issues requiring a real desktop session

- Layer shell placement of the taskbar and desktop surfaces.
- Window listing and capture permission on KWin 6.6.7.
- Live, intermittent and cached capture, and pausing and resuming streams.
- Real locking and unlocking.
- The monitor effect loaded into KWin 6.6.7.
- DMA-BUF capture on physical GPUs.

## VM validation plan

The workstation has KVM, QEMU 11.2, OVMF, `genisoimage` and Ansible 2.22.

- **Image:** the Ubuntu 26.04 server cloud image, pinned to a dated release and checked against `SHA256SUMS`.
- **Resources:** 4 vCPUs, 8 GiB RAM and a 32 GiB qcow2 disk.
- **Boot:** a cloud-init NoCloud seed creates a user and installs an SSH key. QEMU user networking forwards SSH to a localhost port.
- **Provisioning:** an Ansible playbook in `provisioning/` installs the groups from `packages.json`, the sandbox tools and the session packages. It records the installed versions.
- **Layout:** one provisioned base image, with a copy-on-write overlay for each test run.

### Graphics

KWin 6.6.7 only screencasts with OpenGL compositing. Its virtual backend needs a DRM device for OpenGL and otherwise falls back to QPainter, where capture fails.

| Option | Assessment |
| --- | --- |
| Software rendering | The `vgem` kernel module, which KWin's virtual backend supports, with Mesa llvmpipe and `KWIN_COMPOSE=O2`. The default for the headless sandbox. A full session on a virtual display without 3D may also need `KWIN_COMPOSE=O2` |
| virgl | `virtio-gpu-gl-pci` with an EGL headless display. Worth trying, but virgl on an NVIDIA host is unreliable and needs to be verified |
| GPU passthrough | Not available. The RTX 3080 is the only GPU and the host reports no IOMMU groups |

### Sandbox inside the VM

`experiments/shared/sandbox.py` can run inside the VM with `--headless`.

- Ubuntu restricts unprivileged user namespaces through AppArmor. Confirm that `bwrap` works for the test user.
- The test user needs access to the DRM node. For `vgem` this is the primary node.
- `m32.py` and `bench.py` need a way to pass `KWIN_COMPOSE=O2` into the sandbox.

### Conventional Plasma Wayland session

Install `plasma-desktop`, `plasma-session-wayland` and `sddm` and log a test user in automatically.

1. Confirm that KWin uses OpenGL compositing.
2. Start the shell without its desktop entry and confirm that no windows are listed.
3. Install the desktop entry and confirm that windows and live previews appear.
4. Check layer shell placement alongside the Plasma panel.
5. Lock and unlock with `loginctl lock-session` and `loginctl unlock-session` from SSH. Previews must disappear on lock and return on unlock.
6. Restart the shell while the session is locked and confirm that it captures nothing until unlock.

### Standalone Black Swan session

Use only the desktop runtime packages and a session entry that starts `kwin_wayland_wrapper` with the shell. `plasmashell` must not be running.

1. Confirm that `org.freedesktop.ScreenSaver` is owned by KWin and that the shell reports `unlocked`.
2. Confirm window listing and live, intermittent and cached capture.
3. Check the desktop surface and taskbar placement, and that maximized windows respect the taskbar's exclusion zone.
4. Lock and unlock, both with the built-in fallback locker and with `plasma-desktop-data` installed.
5. Start KWin with `--no-lockscreen` and confirm that the shell captures nothing.
6. Restart the shell and KWin and confirm recovery.
7. Record which other KDE services start on demand.

### Test matrix

| Stage | Environment | Checks | Passes when |
| --- | --- | --- | --- |
| Compilation | Build environment | `buildenv.py build` and `test` | Done in M3.2.2 |
| Runtime | VM, headless sandbox | `scenario.py kwin minimize --headless`, `m32.py test --headless`, `m32.py suspension --headless` | All checks pass and pausing releases offscreen rendering |
| Runtime | VM, Plasma session | The Plasma session checks above | All checks pass |
| Runtime | VM, standalone session | The standalone session checks above | All checks pass without `plasmashell` |
| Graphics | VM with llvmpipe, and virgl if it works | Record the compositing mode and capture path. Check live and cached pixels | OpenGL compositing is active and previews show the source |
| Performance | VM, headless sandbox | A reduced `capture-modes` and `scheduling` run with `--headless --software` and the `none`, `shell` and `scheduled` candidates | The runner completes and results are valid. Figures are informational only |
| Physical hardware | AMD A9 laptop, then the workstation | The same integration checks and benchmarks on native drivers | Checks pass, DMA-BUF capture works and resource use meets the [performance requirements](../architecture/rendering.md#performance-requirements) |

Software-rendered VM testing establishes functional correctness. Performance acceptance is decided on physical hardware.

### Automated regression testing

One script would:

1. Create an overlay from the provisioned base image and boot it.
2. Copy the current checkout into the VM.
3. Build and run the unit tests, the sandbox scenario and `m32.py test --headless`.
4. Copy the results and logs back and discard the overlay.

### Disk space

| Item | Estimate |
| --- | --- |
| Build environment | 2.0 GB measured |
| Cloud image | 0.8 GB |
| Provisioned VM base | 6 to 8 GB |
| Test overlay | 2 to 4 GB |
| Total | About 15 GB |
