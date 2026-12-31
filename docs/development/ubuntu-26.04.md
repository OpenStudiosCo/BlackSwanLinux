# Ubuntu 26.04 compatibility

M3.2.2 built the selected shell, the capture controller, the benchmark monitor and the workloads against Ubuntu 26.04 LTS packages and ran their unit tests. Its results are in [ubuntu-build.json](../../experiments/m3.2.2-results/ubuntu-build.json). M3.2.3 ran the shell in a Plasma session and in a standalone Black Swan session inside an [Ubuntu virtual machine](#ubuntu-virtual-machine). M3.2.4 adds the Services launcher to that shell. Its notes are in [experiments/m3.2.4-results](../../experiments/m3.2.4-results). M3.3.1 adds a build dependency on KConfig and was built and unit tested in this environment. M3.4.1 makes the presentation shell the desktop of the [Ubuntu session](#m341-session).

## Summary

The scheduled shell compiles and passes its unit tests on Ubuntu's Qt 6.10.2 and KPipeWire 6.6.7 without changes. The only compatibility fix was in the benchmark monitor.

The shell also runs without changes in both Ubuntu sessions. All M3.2.3 checks passed with software rendering. Physical GPUs remain untested.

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
- `setup` installs the groups listed in `build_environment` in `packages.json`.
- `build` runs [tools/build.py](../../tools/build.py) inside the environment as an unprivileged user without network access. It accepts component names and defaults to `capture shell tests monitor workloads`.
- The repository is mounted read-only at `/home/repo`. Build output goes to `build/ubuntu-26.04/out`, mounted at `/home/repo/build`, so host build products are untouched.
- `test` runs the unit tests, the benchmark tests, the KPipeWire stream lookup against a private PipeWire and the QML component check.

| Item | Disk usage |
| --- | --- |
| Root filesystem with 915 packages | 1.9 GB |
| Base image | 35 MB |
| Build output | 11 MB |
| Total | About 2.0 GB |

## Dependencies

[provisioning/requirements.json](../../provisioning/requirements.json) names what each group must provide, and [packages.json](../../provisioning/ubuntu-26.04/packages.json) maps those requirements to Ubuntu packages. `provisioning/requirements.py ubuntu-26.04 desktop` prints the packages for a group. Versions below are those installed on 29 December 2026. Qt and KDE are in `universe`.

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
| `plasma-integration` | 6.6.5-0ubuntu0.1 | KDE Qt platform theme |
| `qml6-module-org-kde-breeze` | 6.6.5-0ubuntu0.1 | Qt Quick Controls style and KDE `Kirigami.Theme` |
| `kde-style-breeze` | 4:6.6.5-0ubuntu0.1 | Breeze colour schemes and widget style |
| `qt6-svg-plugins` | 6.10.2-2 | SVG icons |
| `libkf6config-bin` | 6.24.0-0ubuntu1 | `kreadconfig6` for the session script |
| `fonts-noto-core` | 20201225-2build1 | Default interface font |
| `fonts-hack` | 3.003-4 | Default monospace font |
| `fonts-noto-color-emoji` | 2.051-1build1 | Colour emoji font |
| `qt6-wayland` | 6.10.2-4 | Qt Wayland platform |
| `pipewire` | 1.6.2-1ubuntu1.3 | Capture transport |
| `wireplumber` | 0.5.13-1ubuntu1.1 | PipeWire session manager |
| `libkf6service6` | 6.24.0-0ubuntu1 | KService desktop-entry cache |
| `libkf6service-bin` | 6.24.0-0ubuntu1 | `kbuildsycoca6` |
| `libkf6kiogui6` | 6.24.0-0ubuntu1 | Application launching jobs |
| `libkf6kiocore6` | 6.24.0-0ubuntu1 | KIO core used by launching |

These pull in the Qt Quick QML modules, `libkscreenlocker6` 6.6.5, `libtaskmanager6` 6.6.7, `libkf6windowsystem6` 6.24.0, `dbus-user-session` and Mesa 26.2.4. The [theme dependency audit](../architecture/theming.md#runtime-dependencies) explains the appearance packages.

### Development and benchmarking

| Group | Packages |
| --- | --- |
| Shell build | `g++` 15.2.0, `cmake` 4.2.3, `make` 4.4.1, `python3` 3.14.3, `qt6-base-dev` 6.10.2, `qt6-declarative-dev` 6.10.2, `libkpipewire-dev` 6.6.7, `libpipewire-0.3-dev` 1.6.2, `libkf6config-dev` 6.24.0, `libkf6colorscheme-dev` 6.24.0, `libkf6service-dev` 6.24.0, `libkf6kio-dev` 6.24.0 |
| Tests | `dbus-daemon` 1.16.2, `libkf6kcmutils-dev` 6.24.0 |
| Monitor | `kwin-dev` 6.6.7, `extra-cmake-modules` 6.24.0, `libwayland-dev` 1.24.0, `libdrm-dev` 2.4.134, `pkgconf` 2.5.1 |
| Workloads | `libgl-dev` 1.7.0 |

`kwin-dev` does not declare `extra-cmake-modules`, `libwayland-dev` or `libdrm-dev`, which `KWinConfig.cmake` requires. `pkgconf` lets ECM locate the Wayland protocol files.

Running the sandbox and benchmarks in a session also needs `bubblewrap`, `pipewire-bin`, `pipewire-pulse`, `qml-qt6`, `python3-gi`, `mpv`, `ffmpeg` and `konsole`. These are in the `diagnostics` and `base` groups.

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

[test_qml.cpp](../../tests/shell/test_qml.cpp) loads every QML component of the scheduled and presentation shells on Qt's offscreen platform. It creates the shell and a capture stream and confirms that `TasksModel` offers the roles and methods the shell uses. On 6.6 `TasksModel` reports no roles without a window backend, so the check reads the `AbstractTasksModel` role enumeration.

This check has no compositor. Layer shell surfaces, window listing and capture are not exercised.

## Private and unstable interfaces

| Interface | Used by | Risk |
| --- | --- | --- |
| `PipeWireSourceStream` found as a child of `PipeWireSourceItem` | `PipeWireBridge` | Internal KPipeWire structure. Capture fails with an explicit error if it changes |
| `org.kde.taskmanager` QML module | `KWinAdapter`, `src/platform/kwin/qml/BlackSwan/CaptureStream.qml` | Shipped inside `plasma-workspace` without a separate package |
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

- **Lock service.** KWin enables kscreenlocker unless started with `--no-lockscreen`. Without the service the shell's lock state stays `unknown` and no previews are captured. The standard lock screen QML is in `plasma-desktop-data`. Without it `kscreenlocker_greet` falls back to a built-in locker. `loginctl lock-session` also needs a logind session.
- **Capture permissions.** KWin 6.6 grants `org_kde_plasma_window_management` and `zkde_screencast_unstable_v1` only when an installed desktop entry whose `Exec` resolves to the shell executable declares them in `X-KDE-Wayland-Interfaces`. The entry is looked up through KService, so it must be installed before the shell starts. Ubuntu ships only `plasma-applications.menu`, so the session needs `XDG_MENU_PREFIX=plasma-`.
- **Compositing.** Screencasting requires OpenGL compositing.
- **Other services.** Notifications, the system tray, portals and session startup are listed in [custom-shell.md](../architecture/custom-shell.md#session-services).

## Ubuntu virtual machine

[provisioning/ubuntu-26.04/vm.py](../../provisioning/ubuntu-26.04/vm.py) manages a QEMU/KVM Ubuntu 26.04 guest. Images, credentials and logs are kept in `build/vm`.

```sh
provisioning/ubuntu-26.04/vm.py setup
provisioning/ubuntu-26.04/vm.py provision
provisioning/ubuntu-26.04/vm.py start --session blackswan --size 1920x1080 --gui
provisioning/ubuntu-26.04/vm.py connect
provisioning/ubuntu-26.04/vm.py stop
provisioning/ubuntu-26.04/vm.py test --results build/vm/results/run1
provisioning/ubuntu-26.04/vm.py reset
provisioning/ubuntu-26.04/vm.py clean
```

- The host needs `/dev/kvm`, QEMU, OVMF, Ansible core, `genisoimage`, `rsync`, SSH, `curl` and `openssl`. `test` also uses Pillow on the host to sample screenshots.
- `setup` checks for 25 GB of free space, downloads the `release-20261212` cloud image and verifies it against `SHA256SUMS` and the digest in `packages.json`. It creates an SSH key and a guest password, stored in `build/vm/password`.
- The guest has 4 vCPUs, 8 GiB of RAM, a 32 GiB disk and a `virtio-vga` display. SSH is forwarded only to `127.0.0.1:22260`.
- `provision` builds `base.qcow2` on top of the cloud image and then the `plasma` and `blackswan` images on top of `base.qcow2`. Each stage runs Ansible twice and fails if the second run changes anything. Existing images are kept, so remove them to reprovision.
- `start` boots a copy-on-write overlay of the chosen session. It is headless unless `--gui` is given. The guest logs in automatically.
- `test` runs every phase on a fresh overlay and discards it afterwards. `--only` selects phases, for example `blackswan-session,integration`.
- `reset` discards the working overlays and `clean` removes `build/vm`.

The provisioned images occupy about 3.5 GB in total.

### Provisioning

[site.yml](../../provisioning/ubuntu-26.04/site.yml) applies the roles in [provisioning/roles](../../provisioning/roles). The roles use only `ansible.builtin` modules. Every package install goes through the `packages` role, which resolves requirement groups with `packages.json`.

| Role | Purpose |
| --- | --- |
| `packages` | Resolves and installs the packages for the named requirement groups |
| `base` | User D-Bus, Mesa, fonts, SDDM, Konsole and the graphical boot target |
| `desktop` | Desktop runtime packages, PipeWire and WirePlumber, and an SDDM greeter on KWin |
| `development` | Toolchain and the shell build |
| `diagnostics` | Sandbox, benchmark and diagnostic tools, and the monitor and workload builds |
| `plasma` | `plasma-desktop` and `plasma-session-wayland` |
| `blackswan` | The installed shell, its KWin script and flight effect, the colour schemes, its desktop entry, the Black Swan session, and the interactive applications in the `session` package group |
| `vm` | Autologin, `vgem`, `KWIN_COMPOSE=O2` and DRM device access |

`stage=all` applies everything except `plasma` and `vm`. `vm_host` defaults to false and `vm.py` sets it to true. `integration=true` adds the optional portal and GTK integration packages, and `hardware=true` adds the packages for [physical hardware](hardware-validation.md). The virtual machine installs neither.

The shell, monitor and workloads are rebuilt when their sources change.

| Package | Version |
| --- | --- |
| `sddm` | 0.21.0+git20250502.4fe234b-2ubuntu3 |
| `konsole` | 4:25.12.3-0ubuntu1 |
| `plasma-desktop`, `plasma-session-wayland` | 4:6.6.7-0ubuntu0.1 |
| `libkscreenlocker6`, `kglobalacceld` | 6.6.5-0ubuntu0.1 |
| `libgl1-mesa-dri` | 26.2.4-1ubuntu1~26.04.1 |
| `bubblewrap` | 0.11.1-1ubuntu0.3 |
| `mpv` | 0.41.0-2ubuntu4 |
| `ffmpeg` | 7:8.0.1-3ubuntu2 |

The runtime packages match the versions listed above. The full list is in [plasma-footprint.json](../../experiments/m3.2.3-results/plasma-footprint.json).

### Black Swan session

1. SDDM offers `/usr/share/wayland-sessions/blackswan.desktop` and starts `/usr/local/bin/blackswan-session`.
2. `blackswan-session` sets `XDG_CURRENT_DESKTOP=BlackSwan:KDE`, `XDG_MENU_PREFIX=plasma-` and `QT_WAYLAND_RECONNECT=1`, exports them to D-Bus and systemd, applies the Dark colour scheme and bundled DM Sans / DM Mono faces for a user who has not chosen otherwise, and runs `kwin_wayland_wrapper --xwayland --exit-with-session /usr/local/lib/blackswan/bin/session`. When the display manager stops the session, the script passes `SIGTERM` on to the wrapper and waits for it.
3. `session` starts PipeWire and WirePlumber and then `/usr/local/bin/blackswan-shell`. It restarts the shell when it exits and stops restarting after five quick failures. It ends when its KWin process ends.
4. The launcher sets `QML_IMPORT_PATH` to `/usr/local/lib/blackswan/imports` and runs the installed `blackswan-shell` with `PresentationShell.qml`.

The shell's QML, Services sidebar icons and `kwin/geometry.js` are installed under `/usr/local/lib/blackswan/shell`. Bundled fonts are installed in `/usr/share/blackswan/fonts`. The flight effect is in `/usr/share/kwin/effects/blackswan-flight` and the Dark and Light schemes are in `/usr/share/color-schemes`. `ScheduledShell.qml` is installed alongside as a historical reference and can be started with `/usr/local/lib/blackswan/bin/blackswan-shell /usr/local/lib/blackswan/shell/ScheduledShell.qml` and the same `QML_IMPORT_PATH`.

The desktop entry `/usr/share/applications/com.openstudiosco.blackswan.shell.desktop` is installed during provisioning. Ctrl+Alt+T opens Konsole through Konsole's own global shortcut. The shell log is `~/.local/state/blackswan/shell.log`.

The Services button stays at the left of the taskbar even when no windows are open. PresentationShell opens the Services manager directly. The manager lists installed desktop entries, including Konsole, Dolphin, System Settings, Kate and mpv when present, plus the built OpenGL workloads when `glwork` is present. Ubuntu 26.04 publishes Firefox only as a snap transitional package, so the catalogue omits it rather than depending on snapd. VM images provisioned before M3.4.1 still start `ScheduledShell` and need to be provisioned again. The installed VM session is not reprovisioned as part of M3.6 on this host.

### M3.4.1 session

M3.4.1 reprovisioned the virtual machine with the presentation shell. Results are in [m3.4.1-results](../../experiments/m3.4.1-results/README.md). All session phases passed at 1280x720 and 1920x1080, and `m341.py test` and `m341.py persist` passed inside the guest.

- The installed shell starts in Dark with Noto Sans and Hack. In the Plasma reference session it follows Plasma's scheme.
- KWin disables animations on software renderers, so the virtual machine's session minimizes and restores windows without the flight effect. The `blackswan-flight` phase starts KWin with `KWIN_EFFECTS_FORCE_ANIMATIONS=1` to verify the effect on 6.6.7.
- Stopping the display manager could leave `kwin_wayland_wrapper` running and holding the display. The session script now forwards the stop signal to the wrapper.
- KWin numbers loaded scripts by how many are loaded, so a test script could receive the number of the geometry script and never run. The test helper now starts scripts with `org.kde.kwin.Scripting.start`.

### M3.4.2 session

M3.4.2 reprovisioned the virtual machine again. Results are in [m3.4.2-results](../../experiments/m3.4.2-results/README.md). The M3.4.1 images were kept in `build/vm/m3.4.1`.

- `fonts-noto-color-emoji` is the only package added to the default installation.
- `blackswan-lifecycle` restarts the shell repeatedly, kills KWin while a window is reflowed, checks that settings survive a reboot and confirms that stopping the display manager leaves no session processes.
- `desktop-suites` runs `m33.py`, `m331.py`, `m340.py`, `m341.py capture` and the `m342.py` suites in guest sandboxes. Animations are forced on only for the suites that test the flight effect.
- `optional-integration` runs only when named. It installs the `integration` packages on a disposable overlay and measures the footprint.
- The guest builds its test helpers after the session has started and with two parallel jobs, because the compiler was otherwise killed for lack of memory.

### M3.2.3 test results

[tests/vm/session_test.py](../../tests/vm/session_test.py) runs in the guest. [run_tests.py](../../tests/vm/run_tests.py) drives it from the host and supplies QMP screenshots and input. Results are in [experiments/m3.2.3-results](../../experiments/m3.2.3-results).

| Phase | Checks | Result |
| --- | --- | --- |
| `plasma-session`, 1280x720 | 49 | Passed |
| `blackswan-session`, 1280x720 | 63 | Passed |
| `blackswan-1080p`, 1920x1080 | 39 | Passed |
| `blackswan-nolock` | 6 | Passed |
| `blackswan-monitor` | 6 | Passed |
| Unit tests | 3 suites | Passed |
| Benchmark tests | 17 | Passed |
| `scenario.py kwin minimize --headless` | 1 | Passed |
| `m32.py test --headless` | 52 | Passed |

KWin 6.6.7 composited with OpenGL on Mesa llvmpipe. The shell rendered with OpenGL and previews arrived over `pipewire-dmabuf`.

- **Installed shell.** Without the test harness, the shell created its desktop and taskbar surfaces, opened capture streams and showed the colour of the source window.
- **Permissions.** A copy of the shell executable without a desktop entry listed no windows.
- **Previews.** Each preview matched its window. Live previews updated, minimized windows refreshed intermittently, cached images were held and a fullscreen window suspended the others. Two windows of one process stayed separate. Clicking a taskbar cell activated its window.
- **Layout.** The taskbar sat at the bottom edge and maximized windows ended at its top edge at both resolutions.
- **Restarts.** The session restarted a terminated shell while applications kept running. After KWin was killed, `kwin_wayland_wrapper` restarted it and one shell came back.
- **Locking.** `kwin_wayland` owned `org.freedesktop.ScreenSaver`. Locking destroyed live and cached previews and their streams, a shell started while locked captured nothing, and unlocking restored capture. Plasma showed the standard lock screen and Black Swan the built-in fallback.
- **Missing lock service.** With `--no-lockscreen` the shell listed windows and captured nothing, even with the `live` policy.
- **Workloads.** Konsole, four probe windows, the OpenGL cube and a 720p video all produced updating previews. The cube and video ran at about 30 fps.
- **Monitor.** The benchmark monitor loaded into KWin 6.6.7 and reported damage and offscreen rendering.

Screenshots: [Black Swan at 1280x720](../../experiments/m3.2.3-results/screenshots/blackswan-1280x720-previews.png), [Black Swan at 1920x1080](../../experiments/m3.2.3-results/screenshots/blackswan-1920x1080-previews.png), [cube](../../experiments/m3.2.3-results/screenshots/blackswan-1280x720-cube.png), [video](../../experiments/m3.2.3-results/screenshots/blackswan-1280x720-video.png), [fallback locker](../../experiments/m3.2.3-results/screenshots/blackswan-1280x720-locked.png), [SDDM greeter](../../experiments/m3.2.3-results/screenshots/blackswan-1280x720-greeter.png), [Plasma with the shell](../../experiments/m3.2.3-results/screenshots/plasma-1280x720-previews.png) and [standard locker](../../experiments/m3.2.3-results/screenshots/plasma-1280x720-locked.png).

### Plasma conflicts

In the Plasma session the Black Swan taskbar was placed above the Plasma panel, and both reserved space. The two desktop surfaces shared the background layer. Plasma's wallpaper was on top at first and the Black Swan desktop covered it later in the run.

### Runtime footprint

M3.4.2 measurements are in [m3.4.2-results](../../experiments/m3.4.2-results/README.md#footprint).

These are single exploratory measurements taken 20 seconds after login.

| Measure | Plasma | Black Swan |
| --- | --- | --- |
| Installed packages | 1394 | 1379 |
| Root filesystem used | 4.46 GB | 4.36 GB |
| Distinct user processes | 22 | 13 |
| User services | 17 | 6 |
| Idle CPU, percent of one core | 0.1 | 0.05 |
| User PSS | 651 MiB | 366 MiB |
| System memory used | 964 MiB | 694 MiB |
| KWin started after boot | 8.0 s | 7.4 s |
| Desktop shell started after boot | 9.3 s | 8.1 s |

- Both images include the development and diagnostic tools, so the package and disk figures describe the development machine.
- The Plasma figures exclude the Black Swan shell, which added about 148 MiB when started there.
- In the Black Swan session KWin used 161 MiB and the shell 157 MiB.
- `kactivitymanagerd` was the only KDE service started on demand. Opening a window and locking the session started no further services.
- `plasma-workspace` brings in `ksmserver`, `kded6` and other Plasma components that the Black Swan session does not run.

### Compatibility changes

[sandbox.py](../../tools/sandbox.py) needed four changes to run inside the guest:

- It forwards `KWIN_COMPOSE` from the calling environment.
- It makes `/sys/kernel/security/apparmor/.access` writable, which D-Bus clients need on AppArmor systems.
- A headless sandbox uses only the `vgem` device when it is loaded, because KWin's virtual backend failed to render on `virtio-gpu`.
- It sets `XDG_MENU_PREFIX=plasma-` so that KWin 6.6 finds the shell's desktop entry.

The shell itself was not changed.

### Limitations

- kscreenlocker runs inside KWin, so losing the lock service could not be separated from losing the compositor. Restarting KWin also restarted the shell. Recovery of one running shell after the service returns is covered only by the simulated lock service in `m32.py`.
- mpv's OpenGL output rendered black on llvmpipe, and its default fallback aborted. The video workload used `--vo=wlshm`.
- The monitor effect needs `QT_PLUGIN_PATH` in KWin's environment, so it was tested in a modified overlay.
- Software rendering figures say nothing about performance on physical hardware. `m32.py suspension` and the benchmark suites were not run in the guest.
- No desktop portal is installed, and Qt reports that at startup.

### Next steps

- Run the same checks on the AMD A9 laptop and then the workstation with native drivers, and confirm DMA-BUF capture there.
- For physical hardware, apply `site.yml` with `stage=all` and `hardware=true`, as described in [hardware validation](hardware-validation.md).
- A future distribution image could build the shell separately and install only the `base`, `desktop` and `session` packages, leaving out the development and diagnostic tools.
- Decide whether the standalone session should ship the standard lock screen, a desktop portal and a polkit agent. The portal is available through the optional `integration` group.
