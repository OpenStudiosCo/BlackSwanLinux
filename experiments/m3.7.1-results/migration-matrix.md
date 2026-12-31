# M3.7.1 migration matrix

## Migrated during M3.7

| Responsibility | From | To |
| --- | --- | --- |
| Application discovery | Custom `applications/*.desktop` scan | KService / KSycoca behind `ApplicationCatalogue` |
| Capture stream QML | Shell `CaptureStream.qml` | KWin QML module |
| Nested desktop identity | Isolated nested desktop name | `BlackSwan:KDE` |

## Migrated during M3.7.1

| Responsibility | From | To |
| --- | --- | --- |
| Application launching | Custom Exec parsing, D-Bus `Activate`, QProcess | `KIO::ApplicationLauncherJob` |
| Resource opening | Not a first-class operation | `KIO::OpenUrlJob` |
| Terminal launching | Hardcoded `konsole -e` | `KTerminalLauncherJob` and preferred terminal configuration |
| Desktop actions | Custom new-window Exec override | `KServiceAction` through `ApplicationLauncherJob` |
| Workload commands | Custom `startCommand` | `KIO::CommandLauncherJob` |
| Preferred roles | Hardcoded `konsole` and `dolphin` | `kdeglobals`, mimeapps and KApplicationTrader |
| Konsole Dark/Light | Profile written only when `konsolerc` was absent | Profile follows scheme while the default profile remains `BlackSwan.profile` |
| Catalogue launch metadata | Exec, path, D-Bus and new-window Exec in launch records | Presentation identity only; launch records no longer carry Exec |
| Custom QProcess launch helpers | `startCommand` / `startDesktopCommand` in `desktopfile.cpp` | Removed after KIO launch parity |
| Service-layer default adapters | `ApplicationLauncher` and `ApplicationCatalog` constructed KDE types | Composition registers `ProductionLauncher`; tests inject fixtures |

## Custom implementations retained

| Responsibility | Why it stays |
| --- | --- |
| Cygnet presentation, Scale, Reflow, overlay controls | Black Swan experience |
| Capture scheduling and privacy | Black Swan policy over compositor streams |
| Services UX and curated shortcuts | Black Swan policy |
| `desktop.toml` | Black Swan preferences |
| `/proc` process and resource sampling | Functioning Linux integration; no extra daemon |
| systemd D-Bus listing | Standards-based; nested sessions report unavailable |
| XDG autostart reading | `desktopfile.cpp` still reads autostart entries |
| PipeWire, NetworkManager, UPower adapters | Existing FreeDesktop / Linux providers |
| In-process StatusNotifier host | A publisher library does not replace a host |
| KWin window, geometry, flight and capture adapters | Current compositor implementation |
| Layer-shell surfaces in `PresentationShell.qml` | Native surface creation is platform-specific |

## Remaining platform dependencies

- KWin, plasma-workspace task manager, KPipeWire, layer-shell-qt
- KService, KSycoca, KIO
- KConfig and `plasma-apply-colorscheme`
- Ubuntu package mappings

## Runtime and development requirements

Runtime: `libkf6service6`, `libkf6service-bin`, `libkf6kiogui6`, `libkf6kiocore6`, plus the existing desktop group.

Development: `libkf6service-dev`, `libkf6kio-dev`, plus the existing shell-build group.

## Optional integrations

kded for live KSycoca and GTK updates, third-party colour schemes, user-selected terminals and file managers.

## Known portability limitations

The desktop still requires KWin for window listing, capture, geometry and flights. Appearance still uses KDE configuration. Launching now uses KIO rather than custom Exec parsing. Another compositor or desktop environment would replace the adapters, not the presentation contracts. Complete platform independence is not claimed.

## Replacement examples

- Application discovery: implement `ApplicationCatalogue` and register it in composition. Keep desktop-entry IDs.
- Application launching: implement `ApplicationLaunchBackend`. Keep `ApplicationLauncher` operations and failure signals.
- Terminal resolution: implement `PreferredApplications`. Desktop menu actions keep asking for the terminal role.
- Appearance integration: keep `ThemeSession` as the shell-facing contract.
- Window management: reimplement the KWin handle contract and supply it from the composition root. Presentation cells and Services stay.
