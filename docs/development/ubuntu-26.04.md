# Ubuntu 26.04 compatibility plan

This is a proposal for validating the M3.2 shell against Ubuntu 26.04 LTS before M3.3. Nothing here has been built or run on Ubuntu. Findings come from the Ubuntu archive indexes and the upstream KDE 6.6 sources, inspected on 29 December 2026.

## Summary

The scheduled shell itself uses only APIs present in Ubuntu's Qt 6.10.2 and KDE 6.6 packages. One build failure is expected in the benchmark monitor, which every integration and benchmark run loads.

The proposed order is a containerised build check, then a QEMU/KVM virtual machine provisioned by Ansible, then physical hardware. Each stage answers a different question, and passing an earlier stage does not establish the next.

## Compatibility findings

| Area | Finding |
| --- | --- |
| Scheduled shell C++ | No incompatibility found. Qt 6.10.2 and GCC 15 cover the APIs and C++20 used |
| KPipeWire 6.6.7 | `PipeWireSourceItem` still creates `PipeWireSourceStream` as its child. `setMaxFramerate`, `setActive`, `frameReceived` and `stateChanged` exist. The minimum limit is 1 fps |
| KWin 6.6.7 screencast | Pausing releases offscreen rendering and resuming resends the current frame |
| KWin permissions | 6.6.7 grants `org_kde_plasma_window_management` and `zkde_screencast_unstable_v1` only to executables declared in a desktop entry. `experiments/custom-shell/setup.sh` already does this. A real session needs the same entry installed |
| TasksModel 6.6.7 | The roles and methods used, including `IsExcludedFromCapture`, `IsFullScreen` and `ScreenGeometry`, are present |
| Layer shell 6.6.4 | The `org.kde.layershell` properties used are present |
| Lock service 6.6.5 | kscreenlocker provides `org.freedesktop.ScreenSaver` at `/ScreenSaver` |
| Benchmark monitor | Will not compile. `VirtualDesktopManager::currentDesktop(out)` takes no argument in 6.6.7 |
| Original shell harness | Expected to compile. `setRequestedSize` is already guarded for KPipeWire 6.8 |
| `bench.py build` | Also builds the M3.1 native probes, which need a port to 6.6. The build step should skip them on Ubuntu |
| Sandbox | The KWin options, D-Bus interfaces, scripting properties and WirePlumber profiles used are present in 6.6.7 and 0.5.13 |

### Unavailable in Ubuntu's packages

- `PipeWireSourceStream::setRequestedSize`, added in KPipeWire 6.8. Only the M3.1 diagnostic harness uses it.
- Per-output virtual desktops. The monitor should call `currentDesktop()` on 6.6.
- The KWin effect interfaces used by `native-draw`, as recorded in [rendering.md](../architecture/rendering.md#costs-of-running-code-inside-kwin).
- `org.kde.taskmanager` has no package of its own. It is shipped inside `plasma-workspace`, which pulls in much of Plasma.

## Dependency manifest

Versions are from `resolute` and `resolute-updates`. Qt and KDE are in `universe`.

### Build

| Package | Version | Purpose |
| --- | --- | --- |
| `g++` | 15.2.0 | C++ compiler |
| `cmake` | 4.2.3 | Build system |
| `ninja-build` | 1.13.2 | Optional build backend |
| `pkgconf` | 2.5.1 | Dependency lookup |
| `qt6-base-dev` | 6.10.2 | Qt Core, Gui, DBus, OpenGL, Widgets, Test |
| `qt6-declarative-dev` | 6.10.2 | Qt Quick and QML |
| `libkpipewire-dev` | 6.6.7 | KPipeWire |
| `kwin-dev` | 6.6.7 | Benchmark monitor |
| `extra-cmake-modules` | 6.24.0 | Required by `KWinConfig.cmake` |
| `libwayland-dev` | 1.24.0 | Required by `KWinConfig.cmake` |
| `libdrm-dev` | 2.4.134 | Required by `KWinConfig.cmake` |
| `libgl-dev`, `libegl-dev` | 1.7.0 | OpenGL workloads |
| `dbus-daemon` | 1.16.2 | Lock tests and sandbox |
| `python3` | 3.14.3 | Runners and tests |
| `git` | 2.53.0 | Checkout and provenance |

### Runtime

| Package | Version | Purpose |
| --- | --- | --- |
| `kwin-wayland` | 6.6.7 | Compositor |
| `plasma-workspace` | 6.6.7 | `org.kde.taskmanager` QML module |
| `qml6-module-org-kde-pipewire` | 6.6.7 | `PipeWireSourceItem` |
| `qml6-module-org-kde-layershell` | 6.6.4 | Layer shell QML |
| `layer-shell-qt` | 6.6.4 | Layer shell Wayland integration |
| `qml6-module-org-kde-kirigami` | 6.24.0 | Icons |
| `kf6-breeze-icon-theme` | 6.24.0 | Icon theme |
| `qt6-wayland` | 6.10.2 | Qt Wayland platform |
| `qml6-module-qtquick`, `qml6-module-qtquick-window`, `qml6-module-qtqml-workerscript` | 6.10.2 | Qt Quick QML modules |
| `qml6-module-qtquick-controls` | 6.10.2 | Original shell |
| `qml-qt6` | 6.10.2 | `qml6` for the probe |
| `pipewire`, `pipewire-bin`, `pipewire-pulse` | 1.6.2 | Capture transport and `pw-dump` |
| `wireplumber` | 0.5.13 | PipeWire session manager |
| `bubblewrap` | 0.11.1 | Sandbox |
| `python3-gi` | 3.56.2 | Stand-in lock service |
| `libgl1-mesa-dri` | 26.2.4 | Mesa drivers |
| `systemd` | 259.9 | `busctl` |
| `dbus-user-session` | 1.16.2 | Session bus |
| `fonts-dejavu-core` | 2.37 | Text |

### Workloads and full session

| Package | Version | Purpose |
| --- | --- | --- |
| `mpv` | 0.41.0 | Video workloads |
| `ffmpeg` | 8.0.1 | Test media |
| `konsole` | 25.12.3 | Mixed workload |
| `plasma-desktop` | 6.6.7 | Full Plasma session |
| `plasma-session-wayland` | 6.6.7 | Plasma Wayland session |
| `sddm` | 0.21.0 | Login manager |
| `mesa-utils-bin` | 9.0.0 | `eglinfo` |

## Containerised build check

A rootless container can confirm compilation and the unit tests cheaply. Neither podman nor docker is installed on the workstation. The smallest option is the 35 MB `ubuntu-base-26.04` root filesystem, unpacked into a user directory and entered with bubblewrap or `systemd-nspawn`. podman would be the more conventional choice if it is installed later.

The container would run:

1. The Ansible build role, or the same package list.
2. `experiments/custom-shell/m32.py build`, which also runs the capture and lock tests.
3. Builds of `benchmarks/workloads`, `benchmarks/workloads/monitor` and `experiments/kwin/harness`.
4. `python3 -m unittest discover benchmarks/tests`.

This shows that the code compiles and that the logic tests pass against Ubuntu's libraries. The KPipeWire stream test is skipped here and runs later inside the sandbox. It says nothing about a desktop session. The container shares the host kernel, has no login session and no compositor running on a display.

## Virtual machine

The workstation has KVM, QEMU 11.2, OVMF, `genisoimage` and Ansible 2.22. libvirt is not needed.

- **Image:** the Ubuntu 26.04 server cloud image, pinned to a dated release and checked against `SHA256SUMS`.
- **Resources:** 4 vCPUs, 8 GiB RAM and a 32 GiB qcow2 disk.
- **Boot:** a cloud-init NoCloud seed creates a user and installs an SSH key. QEMU user networking forwards SSH to a localhost port.
- **Layout:** one provisioned base image, with a copy-on-write overlay for each test run.

The cloud image is preferable to a manual minimal install because it is reproducible and needs no interaction.

### Provisioning with Ansible

A `provisioning/` directory would hold:

| File | Contents |
| --- | --- |
| `ubuntu-26.04.yml` | Playbook |
| `vars/packages.yml` | The dependency manifest above |
| `roles/build` | Toolchain and development packages |
| `roles/session` | KWin, PipeWire, sandbox tools and QML modules |
| `roles/desktop` | Plasma session, autologin for a test user and the shell's desktop entry |

The same roles could later provision a physical installation. The playbook records the installed versions of the manifest packages, and the base image is kept so that later runs start from identical packages.

## Graphics in the virtual machine

KWin 6.6.7 only screencasts with OpenGL compositing. Its virtual backend needs a DRM device for OpenGL and otherwise falls back to QPainter, where capture fails.

| Option | Assessment |
| --- | --- |
| Software rendering | The `vgem` kernel module, which KWin's virtual backend supports, with Mesa llvmpipe and `KWIN_COMPOSE=O2`. The most predictable option for the headless sandbox. A full Plasma session on a virtual display without 3D may also need `KWIN_COMPOSE=O2` |
| virgl | `virtio-gpu-gl-pci` with an EGL headless display. Worth trying, but virgl on an NVIDIA host is unreliable and needs to be verified |
| GPU passthrough | Not available. The RTX 3080 is the only GPU and the host reports no IOMMU groups |

Software rendering is the default for the VM. Hardware decoding and GPU utilisation cannot be measured there.

## Sandbox inside the virtual machine

`experiments/shared/sandbox.py` can run inside the VM with `--headless`. Points to check on the first run:

- Ubuntu restricts unprivileged user namespaces through AppArmor. Confirm that `bwrap` works for the test user.
- The test user needs access to the DRM node. For `vgem` this is the primary node.
- The sandbox starts with a clean environment, and `m32.py` and `bench.py` do not forward extra variables. They need a way to pass `KWIN_COMPOSE=O2`.
- Nested mode needs a Wayland session inside the VM.

## Test matrix

| Stage | Environment | Checks | Passes when |
| --- | --- | --- | --- |
| Compilation | Container, then VM | Build the shell, monitor, workloads and harness. Run the unit tests | Everything builds and the unit tests pass |
| Runtime | VM, headless sandbox | `scenario.py kwin minimize --headless`, `m32.py test --headless`, `m32.py suspension --headless` | All checks pass and pausing releases offscreen rendering |
| Runtime | VM, Plasma session | Start the shell in a real session with its desktop entry. Lock and unlock with `loginctl lock-session` | Previews appear, disappear on lock and return on unlock |
| Graphics | VM with llvmpipe, and virgl if it works | Record the compositing mode and capture path. Check live and cached pixels | OpenGL compositing is active and previews show the source |
| Performance | VM, headless sandbox | A reduced `capture-modes` and `scheduling` run with `--headless --software` and the `none`, `shell` and `scheduled` candidates | The relative ordering of capture modes matches M3.2. Absolute figures are not compared with the host |
| Physical hardware | AMD A9 laptop, then the workstation | The same integration checks and reduced benchmarks on native drivers | Checks pass, DMA-BUF capture works and resource use is recorded |

## Automated regression testing

One script would:

1. Create an overlay from the provisioned base image and boot it.
2. Copy the current checkout into the VM.
3. Build and run the unit tests, the sandbox scenario and `m32.py test --headless`.
4. Copy the results and logs back and discard the overlay.

Results go to a new directory such as `experiments/ubuntu-26.04-results` and are labelled with the environment.

## Disk space

| Item | Estimate |
| --- | --- |
| Container root with build dependencies | 2 to 3 GB |
| Cloud image | 0.8 GB |
| Provisioned VM base | 6 to 8 GB |
| Test overlay | 2 to 4 GB |
| Total | About 15 GB |

The package dependencies alone install to about 2 GB. The workstation has about 145 GB free.

## Proposed sequence

1. Fix the monitor for KWin 6.6, let `bench.py build` skip the native probes and allow the runners to pass `KWIN_COMPOSE`.
2. Run the containerised build check.
3. Add the Ansible playbook and create the VM base image.
4. Run the sandbox checks in the VM.
5. Validate the real session and lock screen in the VM.
6. Run the reduced benchmarks.
7. Decide on a physical installation.
