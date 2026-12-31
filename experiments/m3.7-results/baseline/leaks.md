# M3.6.2 platform leak register

## QML presentation

- `PresentationShell.qml` imports `org.kde.layershell`, instantiates `KWinAdapter` and passes `src/platform/kwin/geometry.js`.
- `CaptureStream.qml` lives under `src/shell/qml/` and imports `org.kde.taskmanager` and `org.kde.pipewire`.
- `CaptureView.qml` creates `CaptureStream` by name.
- `ServicesWindow.qml` imports Kirigami and launches Programs by desktop file path.
- `PresentationCell.qml` has no `org.kde` import. Theme roles already go through `Theme.qml`.
- Tray QML already avoids PipeWire, NetworkManager, UPower and StatusNotifier names.

## Application identity

- `catalog.cpp` hard-codes `org.kde.konsole`, `org.kde.dolphin`, `org.kde.kate` and related IDs.
- Inventory exposes `path`, `exec` and `categories` to QML.
- `launcher.launchFile(path)` is the Programs launch path.
- `currentDesktops()` injects `KDE` when `BlackSwan` is present.

## Window state

- Handle `id` is the KWin UUID. Capture and geometry use that opaque handle.
- `KWinWindow.qml` reads TasksModel roles, but presentation cells consume the handle contract.
- Existing boundary checks forbid `adapter.tasks` in presentation QML.

## Services management

- `SystemMonitor` exposes PIDs, systemd unit names, nested mutability and KCM module IDs such as `kcm_pulseaudio`.
- Settings module IDs are KDE implementation names. Ubuntu package names are not in Services QML.

## Configuration

- Shared appearance is correctly sourced from KDE.
- Shell chrome animation is `desktop.toml` `animations`. Compositor flights follow `kdeglobals` `AnimationDurationFactor`.
- Clock format falls back to KDE `Locale/TimeFormat`.

## Testing and provisioning

- Fake tray backends require nested sandbox environment variables.
- Nested NetworkManager and UPower stay unavailable on the dummy system bus.
- Older suites still drive KWin with inline scripts.
- Provisioning maps requirements to Ubuntu package names. Those names belong in provisioning, not desktop domain code.
- Boundary checks do not yet scan `ServicesWindow.qml`, `CaptureStream.qml` or `PresentationShell.qml` layer-shell imports.
