# Platform independence

Black Swan currently runs on Ubuntu 26.04 with KWin and KDE Frameworks. This document records where the desktop depends on that platform, which parts are independent of it and how new dependencies are handled. Platform independence is an ongoing requirement of the [design philosophy](../philosophy.md#platform-independence).

The aim is to keep the desktop's behaviour and appearance separable from its host. Ubuntu and KWin remain the only supported platform. No other compositor or distribution is implemented, and Qt and QML are treated as the application framework.

Paths below are relative to the repository root unless stated otherwise.

## Dependency map

| Dependency | Use | Classification |
| --- | --- | --- |
| Qt 6 and QML | Shell runtime, layout, rendering and tests | Core application framework |
| C++20 | Capture scheduling and presentation policy | Core application framework |
| Wayland `xdg-shell` and Qt Wayland | Application windows and the shell's own surfaces | Portable Linux integration |
| `wlr-layer-shell` through layer-shell-qt | Desktop and taskbar surfaces | Portable Linux integration |
| D-Bus session bus | Lock state and compositor control | Portable Linux integration |
| `org.freedesktop.ScreenSaver` | Session lock state | Portable Linux integration |
| freedesktop desktop entries and icon themes | Application discovery and icons | Portable Linux integration |
| PipeWire and WirePlumber | Transport for captured frames and audio control | Portable Linux integration |
| NetworkManager | Network status and scans on the system bus | Portable Linux integration |
| UPower | Battery and power status on the system bus | Portable Linux integration |
| StatusNotifierItem and dbusmenu | Third-party tray items on the session bus | Portable Linux integration |
| systemd user manager and logind | Session services and login session | Portable Linux integration |
| SDDM and `/usr/share/wayland-sessions` | Login and session selection | Portable Linux integration |
| KConfig | Appearance settings and animation speed | Desktop environment integration |
| KService and KSycoca | Installed application discovery | Desktop environment integration |
| KIO ApplicationLauncherJob, OpenUrlJob and KTerminalLauncherJob | Application launching, resource opening and preferred terminals | Desktop environment integration |
| Kirigami | Theme roles and icons | Desktop environment integration |
| plasma-integration and Breeze | Qt platform theme, control style and widget style | Desktop environment integration |
| KDE colour schemes and `plasma-apply-colorscheme` | Dark and Light appearance | Desktop environment integration |
| [KDE ecosystem integration](kde-ecosystem.md) | Shared appearance settings, independent scheme installation and native application limits | Desktop environment integration |
| KDE System Settings | User appearance and animation settings | Desktop environment integration |
| KDE applications in Services | Curated application catalogue | Desktop environment integration |
| `org.kde.taskmanager` from plasma-workspace | Window listing, control and capture requests | Compositor-specific integration |
| `org_kde_plasma_window_management` and `zkde_screencast_unstable_v1` | Privileged window and capture protocols | Compositor-specific integration |
| KPipeWire | QML view of captured frames | Compositor-specific integration |
| KWin scripting | Geometry control for Reflow | Compositor-specific integration |
| KWin scripted effects | Flight transitions | Compositor-specific integration |
| `org.kde.KWin` D-Bus interfaces | Loading scripts and effects | Compositor-specific integration |
| `kwin_wayland_wrapper` | Compositor startup and restart | Compositor-specific integration |
| KWin effect API | Benchmark monitor | Compositor-specific integration |
| Ubuntu 26.04 packages | Runtime and build dependencies | Distribution-specific integration |
| APT | Package installation | Distribution-specific integration |
| Ubuntu cloud and base images | Virtual machine and build environment | Distribution-specific integration |
| Ansible | Machine provisioning | Provisioning-specific integration |
| QEMU and KVM | Development virtual machine | Provisioning-specific integration |
| bubblewrap | Isolated test sessions | Provisioning-specific integration |

Package management, service management and display configuration have no shell code today.

## Portable and platform-specific components

| Layer | Portable | Platform-specific |
| --- | --- | --- |
| Cygnet visual presentation | `src/shell/qml/Look.qml`, `src/shell/qml/SwanSurface.qml`, `src/shell/qml/PresentationCell.qml`, `src/shell/qml/PresentationBar.qml`, `src/shell/qml/PresentationControls.qml`, `src/shell/qml/ServicesButton.qml`, `src/shell/qml/SystemTray.qml`, `src/shell/qml/QuickSettings.qml`, `src/shell/qml/TaskbarConfig.qml` | `src/shell/PresentationShell.qml` hosts the surfaces. Colour roles still come from the KDE theme adapter. See [design/implementation.md](../design/implementation.md) |
| Desktop behaviour and state | `src/lib/presentation/policy.cpp`, `src/lib/presentation/controller.cpp`, `src/lib/capture/scheduler.cpp`, `src/lib/capture/capture.cpp`, `src/lib/capture/lockstate.cpp` | |
| Window management | The handle contract | `src/platform/kwin/qml/BlackSwan/KWinAdapter.qml`, `KWinWindow.qml`, `src/lib/presentation/geometry.cpp`, `src/platform/kwin/geometry.js` |
| Compositor effects and capture | `src/shell/qml/CaptureView.qml`, `src/lib/capture/runtime.cpp` | `src/lib/presentation/animation.cpp`, `src/platform/kwin/effects/blackswan-flight`, `src/platform/kwin/qml/BlackSwan/CaptureStream.qml`, `src/lib/capture/pipewirebridge.cpp` |
| Theme and settings | The roles exposed by `src/platform/kde/theme/Theme.qml` | `src/platform/kde/theme/Theme.qml`, `ThemeIcon.qml`, `ThemeMenu.qml`, `themesession.cpp` |
| Application discovery | `src/lib/capabilities/applicationcatalogue.cpp` | `src/platform/kde/applications/kservicecatalogue.cpp` |
| Application launching | `src/services/launcher.cpp`, `src/lib/capabilities/applicationlaunchbackend.h` | `src/platform/kde/applications/kiolaunchbackend.cpp` |
| Preferred applications | `src/lib/capabilities/preferredapplications.cpp` | `src/platform/kde/applications/kpreferredapplications.cpp` |
| Operating system services | `src/lib/capture/lockwatcher.cpp` | `session/blackswan-session` and `session/session` |
| Tray providers | The roles exposed by `AudioProvider`, `NetworkProvider`, `PowerProvider` and `StatusNotifierHost` | `src/platform/linux/audio/pipewireaudio.cpp`, `src/platform/linux/network/networkmanager.cpp`, `src/platform/linux/power/upower.cpp`, `src/platform/linux/statusnotifier/statusnotifierhost.cpp` |
| Provisioning | `provisioning/requirements.json` | `provisioning/ubuntu-26.04/packages.json`, `provisioning/roles/packages` |
| Tests | Unit tests for capture, lock and presentation policy, `tests/shell/FakeAdapter.qml` | `tools/compositor.py`, `tools/m3_hosts.py`, `tests/shell/kcm_apply.cpp`, the KWin suites |

## Boundaries and ownership

```mermaid
flowchart TD
  Cygnet["Cygnet presentation"] --> Behaviour["Desktop behaviour and state"]
  Behaviour --> Windows["Window and workspace adapter"]
  Behaviour --> Geometry["Geometry bridge"]
  Behaviour --> Animation["Compositor animation"]
  Behaviour --> Capture["Capture stream"]
  Cygnet --> Theme["Theme roles"]
  Behaviour --> Apps["Application discovery"]
  Windows --> KWin["KWin and Plasma"]
  Geometry --> KWin
  Animation --> KWin
  Capture --> KWin
  Theme --> KDE["KDE appearance settings"]
  Apps --> KService["KService and KSycoca"]
```

| Boundary | Owner | Contract |
| --- | --- | --- |
| Windows and workspaces | `KWinAdapter.qml` and `KWinWindow.qml` | `windows`, `windowHandle` and `currentDesktop`. Each handle exposes neutral state and actions, including `fullscreen`, `screenGeometry`, `toggleCaptureExclusion()` and `publishPreviewGeometry()`. |
| Geometry control | `GeometryBridge` | Sends inspect, reflow and restore commands and receives window facts. |
| Compositor animation | `CompositorAnimation` | `factor()`, `loaded()`, `apply(duration)`, `animating()` and `verify()`. |
| Capture | `CaptureStream.qml` | Reports frames to `PreviewCapture` and exposes `source`, `streamSize` and `transport`. |
| Theme | `theme/` | Colour, font and icon roles, `ThemeIcon` and `ThemeMenu`. Bundled DM Sans, Bodoni Moda and DM Mono are loaded by the shell and copied into the session; they are not Ubuntu packages. |
| Applications | `ApplicationCatalogue` | A list of installed applications that can be launched by desktop-entry ID. See [desktop-capabilities.md](desktop-capabilities.md). |
| Provisioning | `provisioning/requirements.json` | Named requirements per group, mapped to packages by each distribution. |
| Test driver | `tools/compositor.py` | Named compositor actions for the M3.4.2 suites. |
| Tray session | `DesktopSession` | Selects production providers, or isolated fakes only inside the nested sandbox. |

## Capabilities and fallbacks

| Capability | Reported by | Fallback when unavailable |
| --- | --- | --- |
| Window listing | The adapter's model | An empty taskbar. |
| Geometry control | `connected` | Reflow falls back to Scale. |
| Compositor animation | `effectLoaded` | Transitions are immediate. |
| Capture | Each preview's capture state | The cell shows a placeholder. |
| Lock state | `lock_state` | Capture stays blocked. |
| Installed applications | `ApplicationCatalogue.available` | A failed load is unavailable. Missing applications are omitted from a successful catalogue. |
| Application launching | `ApplicationLauncher.failed` | Missing applications and activation failures are reported. |
| Preferred applications | `PreferredApplications.available` | A missing provider is unavailable. An unset role is empty. Konsole remains the Black Swan terminal default when the user has not chosen another. |
| Audio output | `AudioProvider.available` | Quick settings report that audio is unavailable. |
| Network status | `NetworkProvider.available` | The tray shows an offline icon and quick settings report that the network is unavailable. |
| Power status | `PowerProvider.available` and `present` | Battery is omitted when no battery is present. |
| StatusNotifier items | `StatusNotifierHost.available` | The tray shows no third-party items. |

## Rules for new dependencies

1. Prefer a standard Linux or freedesktop interface, then an existing Qt facility, then a KDE facility.
2. Put platform-specific calls in the adapter that owns that boundary. Add an adapter only when a second implementation or a test double needs one.
3. Keep compositor, desktop environment and distribution identifiers out of presentation and behaviour code.
4. Describe the dependency as a capability and define what happens when it is missing.
5. Add provisioning needs to `provisioning/requirements.json` and map them in the distribution's `packages.json`.
6. Measure the idle cost of any new background service before making it a default.
7. Record the dependency in this document and classify its specification checks as portable or platform-specific.
8. Do not add plugin loading, generic abstraction layers or duplicate Qt and KDE facilities in anticipation of another platform.

`m342.py boundaries` checks the window handle, theme, controller, capture, tray, presentation capability and provisioning boundaries. The [specification](../specification.md#platform-implementation-checks) lists the checks that test the current platform.

## Known coupling

- `PresentationShell.qml` is the composition root. It still hosts layer-shell surfaces and the path to `kwin/geometry.js`, and it loads `KWinAdapter` unless a fixture adapter is injected.
- `PresentationController` owns `GeometryBridge` and `CompositorAnimation` directly, so replacing them needs a rebuild.
- `PresentationShell.qml` still supplies the KWin geometry script path.
- `ServicesDrawer.qml` still imports Kirigami for the historical `ScheduledShell`, and `ScheduledCell.qml` uses Kirigami directly.
- Settings module IDs in Services remain KDE implementation names.
- `main.cpp` falls back to the Breeze icon theme.
- The shell's desktop entry requests KWin's private Wayland protocols.
- The session scripts start KWin and select a KDE colour scheme.
- The M3.2 to M3.4.1 suites drive KWin with inline scripts and read the KWin monitor effect.
- `tests/kcm_apply.cpp` drives KDE settings modules.

## Recommended refactoring

These are proposals for later review.

1. Keep `PresentationShell.qml` as the composition root that creates layer-shell surfaces and supplies adapters. Tests already inject a fixture adapter.
2. Make the geometry and animation backends replaceable at build time, keeping the controller unchanged.
3. Move the Services catalogue into configuration, with roles such as terminal, file manager and settings.
4. Move the existing test suites onto the compositor test driver.

## Migration assessments

### Debian instead of Ubuntu

| Outcome | Components |
| --- | --- |
| Unchanged | The shell, its adapters, the session scripts, `provisioning/requirements.json` and the test suites. |
| Adapted | A new `packages.json` mapping, the image references in `vm.py` and `buildenv.py`, and any version-dependent compatibility code. |
| Replaced | The Ubuntu base and cloud images. |

Debian 13 ships an older KDE and Qt than Ubuntu 26.04, so a Debian release with KWin 6.6 or later would be needed. The `packages` role already uses APT.

### Replacing KWin

| Outcome | Components |
| --- | --- |
| Unchanged | Cygnet presentation, the presentation controller and policy, capture scheduling, lock state, Services and theming. |
| Adapted | `PresentationShell.qml`, the session scripts, the desktop entry and the test suites. |
| Replaced | `KWinAdapter.qml`, `KWinWindow.qml`, `GeometryBridge`, `kwin/geometry.js`, `CompositorAnimation`, the flight effect, `CaptureStream.qml` and the benchmark monitor. |

A wlroots compositor offers layer-shell and foreign toplevel management. Capture would move to `ext-image-copy-capture`, and geometry control and flight transitions would need compositor extensions or fall back to Scale and immediate transitions.

### Removing KDE Frameworks

| Outcome | Components |
| --- | --- |
| Unchanged | Capture scheduling, presentation policy, Services discovery and launching, and lock state. |
| Adapted | `theme/Theme.qml`, `ThemeIcon.qml`, `ThemeMenu.qml`, `themesession.cpp`, `CompositorAnimation` and `CaptureStream.qml`. |
| Replaced | KConfig settings storage, Kirigami roles and icons, KPipeWire, the KDE colour scheme format and System Settings. |

This is only practical together with replacing KWin, because the window model comes from plasma-workspace. Settings would need a new store, such as the desktop portal's appearance settings, and a new settings interface.

### A future custom compositor

| Outcome | Components |
| --- | --- |
| Unchanged | Cygnet presentation, desktop behaviour, capture scheduling, Services and the provisioning requirements. |
| Adapted | `PresentationShell.qml`, the session scripts, the test driver and the theme backend if KDE settings are dropped. |
| Replaced | Every compositor adapter, the geometry script, the flight effect and the capture stream. |

A custom compositor could offer the adapter contracts directly and draw previews and transitions itself, which would remove most of the capture path. It would also take on window management, input, output configuration, locking and XWayland.
