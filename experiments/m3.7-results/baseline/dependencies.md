# M3.6.2 direct dependencies

## Compile-time

| Dependency | Use |
| --- | --- |
| Qt 6 Core, Gui, Qml, Quick, DBus, Test | Shell, adapters, tests |
| KF6 Config | Theme session, clock format, animation factor, kwinrc flight duration |
| KF6 ColorScheme | Inactive, disabled and link text roles |
| KPipeWire | Capture stream view |
| PipeWire 0.3 and SPA | Audio control |
| KF6 KCMUtils and Qt Widgets | Optional `kcm_apply` test helper |

The shell does not link KWin, Plasma, systemd, NetworkManagerQt or KService at M3.6.2. Those arrive as QML modules, D-Bus, CLI tools or `/proc`.

## Runtime QML and compositor

| Dependency | Use |
| --- | --- |
| `org.kde.layershell` | Taskbar and desktop surfaces |
| `org.kde.taskmanager` from plasma-workspace | Window list, actions, screencast requests |
| `org.kde.pipewire` | `PipeWireSourceItem` |
| `org.kde.kirigami` | Theme roles and some Services icons |
| KWin private Wayland protocols | Declared on the shell desktop entry |
| KWin scripting and effects D-Bus | Geometry script and flight effect |

## Session buses and daemons

| Dependency | Use |
| --- | --- |
| Session D-Bus | Lock, StatusNotifier, KDE appearance notify, KWin control |
| System D-Bus | systemd, NetworkManager, UPower |
| PipeWire and WirePlumber | Capture transport and audio; started by `session/session` |
| `org.freedesktop.ScreenSaver` | Lock state |

## FreeDesktop, Linux and CLI

| Dependency | Use |
| --- | --- |
| XDG desktop entries and `applications/` | Discovery and autostart |
| `/proc`, `/sys`, `kill`, `getpwuid` | Processes, resources, users |
| `plasma-apply-colorscheme` | Session scheme and accent |
| `kreadconfig6`, `kwriteconfig6` | Session defaults |
| `systemsettings` / `kcmshell6` | Open settings modules |
| `konsole` | Terminal applications |
| `fc-cache` | Session font discovery |

## Ubuntu packages

Runtime and build packages are mapped in `provisioning/ubuntu-26.04/packages.json`. The window model package is `plasma-workspace` even though plasmashell is not started. Optional integration packages `kde-config-gtk-style` and `breeze-gtk-theme` are not default. Hardware packages such as NetworkManager and UPower are not installed in the nested sandbox.

Installed Yoga versions at baseline: Ubuntu 26.04, Qt 6.10.2, KWin 6.6.7, plasma-workspace 6.6.7, KF6 6.24.0, PipeWire 1.6.2, WirePlumber 0.5.13, Konsole 25.12.3. Runtime `libkf6service6` and `libkf6kiocore6` are already present. Development headers for KService and KIO are not installed.
