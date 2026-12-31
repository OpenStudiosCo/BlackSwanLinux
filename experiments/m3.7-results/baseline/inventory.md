# M3.6.2 responsibility inventory

Paths are relative to the repository root.

## Shell and presentation

| Path | Responsibility |
| --- | --- |
| `src/shell/main.cpp` | Process start, bundled fonts, Breeze icon fallback, QML type registration |
| `src/shell/PresentationShell.qml` | Production host: layer-shell surfaces, catalogue objects, KWin adapter, Services window |
| `src/shell/qml/PresentationBar.qml` | Taskbar cells from the window adapter |
| `src/shell/qml/PresentationCell.qml` | Preview cell, presentation preferences by desktop-entry ID, capture and Scale/Reflow |
| `src/shell/qml/Look.qml`, `SwanSurface.qml` | Black Swan visual language |
| `src/shell/qml/ServicesWindow.qml` | Services manager: Overview, Programs, Settings, System units, Startup, Performance, Users, Details |
| `src/shell/qml/SystemTray.qml`, `QuickSettings.qml` | Tray and compact settings over `DesktopSession` |
| `src/lib/presentation/` | Scale/Reflow policy, geometry bridge, compositor animation |
| `src/lib/capture/` | Scheduler, capture lifecycle, lock state, runtime pacing, PipeWire bridge |
| `src/lib/config/desktopconfig.cpp` | Versioned Black Swan TOML store |

## Applications

| Path | Responsibility |
| --- | --- |
| `src/services/desktopfile.cpp` | Custom XDG parser, OnlyShowIn filtering, Exec field codes, QProcess start |
| `src/services/catalog.cpp` | Curated shortcuts with hard-coded KDE desktop IDs and optional OpenGL workloads |
| `src/services/inventory.cpp` | Installed Programs list from top-level `applications/*.desktop` |
| `src/services/launcher.cpp` | Launch curated IDs or desktop file paths; Konsole wrap for terminal entries; new-window actions |

Application identity currently uses three schemes: curated short IDs (`konsole`), desktop-entry IDs (`org.kde.konsole`) and KWin window UUIDs. Presentation preferences already use desktop-entry IDs through `DesktopConfig::applicationId`.

## System and session

| Path | Responsibility |
| --- | --- |
| `src/services/systemmonitor.cpp` | On-demand `/proc` processes and resources, systemd units, autostart, users, KCM module list |
| `src/platform/linux/audio/pipewireaudio.cpp` | PipeWire default sink volume, mute and devices |
| `src/platform/linux/network/networkmanager.cpp` | NetworkManager system-bus status |
| `src/platform/linux/power/upower.cpp` | UPower battery and power status |
| `src/platform/linux/statusnotifier/statusnotifierhost.cpp` | In-process StatusNotifier watcher and host |
| `src/platform/linux/session/desktopsession.cpp` | Tray façade, clock, System Settings launch, fake backends in the nested sandbox |
| `src/platform/kde/theme/themesession.cpp` | Shared KDE appearance: scheme, accent, fonts, icons |
| `src/platform/kwin/` | Window adapter, geometry script, flight effect, nested setup |

## Configuration ownership at baseline

Black Swan `~/.config/blackswan/desktop.toml`: presentation default, wallpaper, treatment, shell animations, taskbar geometry and opacity, overlay controls, clock format, per-application Preview/Icon/Hidden and Scale/Reflow.

KDE: colour scheme, accent, general and fixed fonts, icon theme, widget style, compositor animation speed, Breeze decorations.

## Tests at baseline

Unit tests: capture, lock, kpipewire, services, presentation, config, tray. `test_qml` is run on request. Boundary checks live in `tests/desktop/m342.py boundaries`. Nested suites run through `m341.py regression`. `tests/desktop/m37.py` is the existing wallpaper/Services suite, not this milestone.
