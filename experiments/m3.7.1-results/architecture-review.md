# M3.7.1 architecture review

Starting commit: `5e1e328` M3.7 Native ecosystem integration and capability architecture.

This review records the M3.7 tree before M3.7.1 implementation. The approved direction remains: custom experience, native infrastructure, replaceable integrations.

## Incomplete migrations

| Area | M3.7 state | Boundary leak |
| --- | --- | --- |
| Application discovery | KService / KSycoca behind `ApplicationCatalogue` | Listing still used custom Exec parsing and required Konsole for terminal applications |
| Application launching | Custom QProcess, D-Bus `Activate` and `konsole -e` wrap | Exec strings, D-Bus names and terminal executable crossed into the launcher |
| Catalogue contract | Presentation maps omit Exec; `launchRecord()` still stores Exec, desktop paths, D-Bus flags and new-window Exec | Launch metadata remained reachable from catalogue consumers |
| Preferred applications | Desktop menu launched `konsole` and `dolphin` | Konsole treated as the only terminal |
| Shell composition | `PresentationShell.qml` imports layer-shell and constructs `KWinAdapter` | Presentation and KWin bootstrap share one file |
| Appearance | Konsole schemes installed; profile written only when `konsolerc` is absent | Light desktop screenshots can still show a dark terminal |
| Build | CMake falls back to `build/kf6-dev` when system KService headers are absent | Fresh documented environments cannot compile without that extract |

## Installed native APIs

Verified on the Ubuntu 26.04 host against KF6 6.24.0:

- Runtime: `libkf6service6`, `libkf6kiocore6`, `libkf6kiogui6`, `libkf6kiowidgets6`
- Development packages were not installed. Headers were extracted locally for this host only
- `KIO::ApplicationLauncherJob` starts asynchronously, honours D-Bus activation, desktop actions and `Terminal=true`
- `KIO::OpenUrlJob` opens resources through MIME and preferred applications; executable running stays off by default
- `KTerminalLauncherJob` reads `TerminalApplication` / `TerminalService` from `kdeglobals` and can set a working directory
- `KApplicationTrader::preferredService` resolves MIME handlers
- Desktop files in standard application locations are authorised without the executable bit (`KDesktopFile::isAuthorizedDesktopFile`)
- `sudo` is unavailable on this host, so development packages cannot be installed here

## Remaining custom implementations to reassess

`/proc` sampling, PipeWire / NetworkManager / UPower D-Bus adapters, in-process StatusNotifier hosting, `desktop.toml`, KWin window and capture adapters, and XDG autostart reading. These stay unless a supported native implementation offers a clear functional or maintenance benefit. Notifications, global shortcuts, Bluetooth and Inspect remain out of scope.

## Visual and interaction constraints

Cygnet v0.1 interaction and Cygnet v0.2 visual identity stay. Public `docs/screenshots/` and the prototypes stay unchanged. The swan launcher graphic remains a temporary placeholder.
