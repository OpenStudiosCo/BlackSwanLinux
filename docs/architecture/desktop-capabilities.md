# Desktop capabilities

M3.7 drew a Black Swan boundary around the desktop functions the production shell already uses. M3.7.1 completes the remaining launch, preference and composition work. Presentation and domain code consume Black Swan contracts. KDE, KWin, Qt, PipeWire, FreeDesktop, systemd and Ubuntu implement those contracts.

The principle is: custom experience, native infrastructure, replaceable integrations.

Cygnet presentation, capture scheduling, Services UX and `desktop.toml` stay Black Swan responsibilities. Discovery, launching, preferred applications, appearance, tray providers, window listing and capture streams go through adapters.

```mermaid
flowchart TD
  Experience["Black Swan desktop experience"] --> Domain["Domain models, Services UX, desktop.toml"]
  Domain --> Contracts["Capability contracts"]
  Contracts --> Adapters["Platform adapters"]
  Adapters --> Native["KDE, KWin, Qt, PipeWire, FreeDesktop, systemd"]
  Native --> Distro["Ubuntu packages and provisioning"]
```

## Dependency direction

1. Black Swan presentation consumes identities, roles and adapter objects.
2. Domain models and policies own shortcuts, workloads, Services UX and `desktop.toml`.
3. Capability contracts define unavailable states and operation results.
4. Platform implementations live under `src/platform/`.
5. Native ecosystem infrastructure provides KService, KIO, KWin and FreeDesktop services.
6. Distribution provisioning maps named requirements to Ubuntu packages.

Presentation does not interpret desktop files, Exec field codes, D-Bus names, KService objects or Ubuntu package names.

## Capability matrix

| Capability | Responsibilities | Contract | Adapter | Provider | Required | Optional | Unavailable | Tests | Portability |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Installed applications | Discover, search, identity | `ApplicationCatalogue` | `KServiceCatalogue` | KService / KSycoca | `libkf6service6`, `kbuildsycoca6` | kded for live cache updates | Failed load is unavailable, not empty | `unit:services` `unit:capabilities` `experience:programs_catalogue_lists_entries` | Replace the adapter; keep desktop-entry IDs |
| Curated shortcuts | Black Swan shortcuts and workloads | `ApplicationCatalog` | Shortcut map | Catalogue | Catalogue | Workload binaries | Missing apps omitted | `unit:services` `capture:services_lists_available_apps` | Policy stays in Black Swan |
| Launching | Start, new window, resources, terminal, errors | `ApplicationLauncher` | `KioLaunchBackend` | KIO jobs | `libkf6kiogui6`, `libkf6kiocore6` | D-Bus activation | Launch failure is reported | `unit:services` `launch:*` `desktop:services_row_click_launches` | Replace the backend; keep identity and error semantics |
| Preferred applications | Terminal, file manager, browser, editor | `PreferredApplications` | `KPreferredApplications` | `kdeglobals`, mimeapps, KApplicationTrader | KConfig, KService | User overrides | Missing role is empty; failed provider is unavailable | `unit:services` `launch:launch_preferred_*` | Do not add a competing preference store |
| Appearance | Scheme, accent, fonts, icons, reduced motion | `ThemeSession` | KConfig, KColorScheme, `plasma-apply-colorscheme` | `kdeglobals` | KConfig, colour-scheme tools | Third-party schemes | Last readable scheme | `theme:*` `persist:*` `launch:konsole_profile_*` | Independent of plasmashell |
| Black Swan preferences | Taskbar, wallpaper, presentation, preview layout | `DesktopConfig` | `desktop.toml` | Local file | Qt file I/O | None | Defaults; invalid layout falls back to Flat | `unit:config` `controls:*` `layout:layout_persists_in_desktop_toml` | Independent of KDE |
| Processes and resources | On-demand sampling | `SystemMonitor` | `/proc` | Linux | `/proc` | None | Unreadable `/proc` is unavailable | `unit:capabilities` `experience:overview_reads_processes` | Linux-specific |
| Application relationships | Join catalogue, windows and processes | `RelationModel` | Existing window adapter, catalogue and `/proc` | Linux process identity | Start time, parent pid | Missing catalogue match | Unresolved rather than guessed | `unit:relations` `layout:services_groups_*` | Black Swan owns matching rules |
| systemd units | List units; mutation refused when nested | `SystemMonitor` | systemd D-Bus | systemd | systemd user/system bus | Polkit in installed sessions | Nested dummy bus is unavailable | `experience:nested_systemd_does_not_invent_availability` | Installed-session validation outstanding |
| Startup | Autostart entries | `SystemMonitor` | XDG autostart | Desktop files | XDG directories | User systemd units | Missing files omitted | Services Startup view | FreeDesktop |
| Users | Process owners | `SystemMonitor` | passwd and `/proc` | Linux | passwd | AccountsService unused | Empty only when processes unreadable | Services Users view | Linux-specific |
| Audio | Volume and mute | `AudioProvider` | PipeWire | PipeWire / WirePlumber | PipeWire | Pulse compatibility | `available` is false | `providers:*` | Portable Linux |
| Network | Status and scan | `NetworkProvider` | NetworkManager D-Bus | NetworkManager | NetworkManager | None | Nested dummy bus is unavailable | `providers:*` | Portable Linux |
| Power | Battery summary | `PowerProvider` | UPower D-Bus | UPower | UPower | None | Missing UPower is not “no battery” | `providers:*` | Portable Linux |
| Tray items | Host third-party items | `StatusNotifierHost` | In-process watcher | StatusNotifierItem | Session D-Bus | kded watcher unused | No third-party items | `tray:*` `providers:*` | Works without plasmashell |
| Windows | List, activate, close | Handle contract | `KWinAdapter` | KWin / plasma-workspace | `org.kde.taskmanager` | None | Empty taskbar | desktop suites | Another compositor must reimplement |
| Show Desktop | Show or restore the desktop | `ShowDesktop` | KWin D-Bus `showDesktop` / `showingDesktop` | KWin | `org.kde.KWin` | None | Control reports unavailable | `organise:show_desktop_*` | Another compositor must reimplement |
| Taskbar organisation | User order and manual stacks | `TaskbarOrganisation` | Session runtime file | Black Swan | Window UUIDs | None | Discovery order | `unit:organisation` `organise:*` `inventory:*` | Independent of KDE |
| Capture | Live previews | `CaptureView` + adapter stream | `CaptureStream` | KWin screencast, KPipeWire | KPipeWire, PipeWire | DMA-BUF | Cell placeholder | capture suites | Another compositor must reimplement |
| Settings | Open existing modules | `DesktopSession.openSettings` | `systemsettings` / `kcmshell6` | KDE System Settings | System Settings | Individual KCMs | Open fails without inventing modules | `theme:settings_without_review_window` | KDE-specific |

## Identity

Three identifiers remain distinct:

- Desktop-entry ID, such as `org.kde.konsole`. This is application identity for the catalogue and for Preview / Icon / Hidden preferences.
- Curated shortcut ID, such as `konsole`. This is launcher policy only.
- Compositor window handle, the KWin UUID. Capture and window operations may keep this opaque handle. It is not stored as application identity.

`DesktopConfig::applicationId` continues to strip a trailing `.desktop`.

Taskbar preview layout is a Black Swan preference. It is stored as `[taskbar] layout` in `desktop.toml`. It is not written to KDE configuration keys.

Relationship matching uses the window desktop-entry identity, PID and process start identity. Titles and executable basenames are not enough to assign ownership.

## Application discovery and launching

Production discovery uses KService. The adapter still applies Black Swan listing policy: NoDisplay, Hidden, TryExec, missing executables, `X-BlackSwan-Internal` and session visibility. Nested KWin and the installed session both expose KDE in `XDG_CURRENT_DESKTOP`; nested sessions use `BlackSwan:KDE`. Terminal applications are listed when their own executable is present. Listing no longer requires Konsole.

The catalogue includes subdirectory desktop IDs and refreshes when KSycoca changes. `kbuildsycoca6` rebuilds the cache on demand. The nested session still does not start kded6.

Launching is a Black Swan capability. Consumers pass a stable identity, optional resources, a desktop action, a preferred role or a working directory. Production launching uses:

- `KIO::ApplicationLauncherJob` for applications, resources and desktop actions
- `KIO::OpenUrlJob` for preferred resource handlers
- `KTerminalLauncherJob` for a terminal, including a working directory
- `KIO::CommandLauncherJob` for Black Swan workload commands

These jobs start asynchronously. A slow activation service cannot block the desktop event loop. Failures are reported through `ApplicationLauncher::failed`.

`ApplicationCatalog` remains the curated shortcut and workload policy over `ApplicationCatalogue`. The two types are distinct: the catalogue discovers installed applications; the catalog maps Black Swan shortcuts and optional workloads onto those identities. The catalog does not construct a KService catalogue of its own. Composition supplies the catalogue.

`launchRecord()` remains adapter-internal metadata. Presentation maps omit Exec, desktop paths and D-Bus names.

`ApplicationLauncher` consumes `ApplicationLaunchBackend` and `PreferredApplications`. QML registers `ProductionLauncher`, which supplies the KIO backend and KDE preferred-application adapter. Tests inject fixture backends. `launcher.cpp` does not include KIO or KService headers.

`desktopfile.cpp` remains for autostart reading and the historical Exec field-code tests. The superseded QProcess launch helpers were removed. Production launching no longer expands Exec lines or wraps commands in `konsole -e`.

## Preferred applications

Konsole remains the Black Swan default terminal when the user has not chosen another. The runtime reads `TerminalApplication` and `TerminalService` from `kdeglobals`. File manager, browser and editor roles come from KApplicationTrader and mimeapps configuration. Changing those native preferences changes the next Black Swan launch.

Black Swan does not keep a second preferred-application database.

## Replacement guide

A contributor replacing one integration should:

1. Keep the Black Swan contract and the unavailable behaviour.
2. Put the new implementation under `src/platform/`.
3. Leave presentation QML free of KService, KIO, KWin, systemd and Ubuntu package names.
4. Prove the change with the fixture catalogue, fixture launcher or fake system monitor, then with the nested suites.

Examples:

- **Application discovery:** implement `ApplicationCatalogue`, publish IDs, names, comments, icons and kinds, report a failed load as unavailable. `ApplicationCatalog`, Services and stored presentation preferences stay unchanged.
- **Application launching:** implement `ApplicationLaunchBackend` and inject it into `ApplicationLauncher`. Consumers keep calling `launchApplication`, `launchTerminal` and `openResource`.
- **Terminal resolution:** implement `PreferredApplications`. Desktop menu actions and `KTerminalLauncherJob` continue to ask for the terminal role.
- **Appearance integration:** keep `ThemeSession` as the shell-facing contract. A different appearance backend would still write or observe the session colour scheme, fonts and icons.
- **Window management:** reimplement the `KWinAdapter` handle contract. `PresentationBar`, capture scheduling and Services stay. `PresentationShell.qml` remains the composition root that supplies the adapter and layer-shell surfaces. Tests already inject `FakeAdapter.qml` without constructing `KWinAdapter`.

Fixtures live in `src/platform/fake/`. They replace production adapters in unit tests. They are not a second desktop backend.

## Portability

- **Debian-like distributions:** keep `provisioning/requirements.json` and write a new `packages.json`. Discovery needs the KService runtime and `kbuildsycoca6`. Launching needs the KIO GUI libraries.
- **Another Wayland compositor:** reimplement window listing, activation, geometry/Reflow, screencast, lock, fractional scale and flight effects. Capture scheduling and Services stay.
- **Replacing one Frameworks integration:** swap the adapter. Do not leak the new upstream types into QML maps.
- **Missing optional providers:** network, power, systemd and audio already report unavailable.
- **Independent Plasma appearance:** colour schemes, Konsole schemes and fonts can be installed without installing the Black Swan session.

## Future capabilities

Bluetooth, a notification daemon, a Black Swan shortcut registrar, a Polkit UI, display configuration inside Services, and Inspect remain future work. Show Desktop uses the existing KWin action and does not register a second shortcut. Nested sessions disable global shortcuts, so installed-session Meta+D validation remains outstanding. The [object model](object-model.md) can later treat catalogue IDs as inspectable application objects. M3.8 adds relationship grouping for Services and does not add those deferred services to the default session.

## Remaining coupling

- `PresentationShell.qml` still hosts layer-shell surfaces and the KWin geometry script path. It is the composition root: it can load `KWinAdapter` or accept an injected adapter.
- `PresentationController` still owns `GeometryBridge` and `CompositorAnimation`.
- Settings module IDs in Services remain KDE implementation names.
- `ScheduledShell` and `ServicesDrawer` keep historical Kirigami use.
- Host development on this Yoga still used a local `build/kf6-dev` extract because authenticated package installation was unavailable. Documented builds use `libkf6service-dev` and `libkf6kio-dev`.
