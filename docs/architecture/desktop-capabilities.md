# Desktop capabilities

M3.7 draws a Black Swan boundary around the desktop functions the production shell already uses. Presentation and domain code consume Black Swan contracts. KDE, KWin, Qt, PipeWire, FreeDesktop, systemd and Ubuntu implement those contracts.

The principle is: custom experience, native infrastructure, replaceable integrations.

Cygnet presentation, capture scheduling, Services UX and `desktop.toml` stay Black Swan responsibilities. Discovery, appearance, tray providers, window listing and capture streams go through adapters.

```mermaid
flowchart TD
  Experience["Black Swan desktop experience"] --> Domain["Domain models, Services UX, desktop.toml"]
  Domain --> Contracts["Capability contracts"]
  Contracts --> Adapters["Platform adapters"]
  Adapters --> Native["KDE, KWin, Qt, PipeWire, FreeDesktop, systemd"]
  Native --> Distro["Ubuntu packages and provisioning"]
```

## Capability matrix

| Capability | Responsibilities | Contract | Adapter | Provider | Required | Optional | Unavailable | Tests | Portability |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Installed applications | Discover, search, identity | `ApplicationCatalogue` | `KServiceCatalogue` | KService / KSycoca | `libkf6service6`, `kbuildsycoca6` | kded for live cache updates | Failed load is unavailable, not empty | `unit:services` `unit:capabilities` `experience:programs_catalogue_lists_entries` | Replace the adapter; keep desktop-entry IDs |
| Curated shortcuts | Black Swan shortcuts and workloads | `ApplicationCatalog` | Shortcut map | Catalogue | Catalogue | Workload binaries | Missing apps omitted | `unit:services` `capture:services_lists_available_apps` | Policy stays in Black Swan |
| Launching | Start, new window, errors | `ApplicationLauncher` | QProcess + D-Bus activation | Session bus, Konsole | `konsole` for terminal apps | `org.freedesktop.Application` | Launch failure is reported | `unit:services` `desktop:services_row_click_launches` | Keep identity and error semantics |
| Appearance | Scheme, accent, fonts, icons, reduced motion | `ThemeSession` | KConfig, KColorScheme, `plasma-apply-colorscheme` | `kdeglobals` | KConfig, colour-scheme tools | Third-party schemes | Last readable scheme | `theme:*` `persist:*` | Independent of plasmashell |
| Black Swan preferences | Taskbar, wallpaper, presentation | `DesktopConfig` | `desktop.toml` | Local file | Qt file I/O | None | Defaults | `unit:config` `controls:*` | Independent of KDE |
| Processes and resources | On-demand sampling | `SystemMonitor` | `/proc` | Linux | `/proc` | None | Unreadable `/proc` is unavailable | `unit:capabilities` `experience:overview_reads_processes` | Linux-specific |
| systemd units | List units; mutation refused when nested | `SystemMonitor` | systemd D-Bus | systemd | systemd user/system bus | Polkit in installed sessions | Nested dummy bus is unavailable | `experience:nested_systemd_does_not_invent_availability` | Installed-session validation outstanding |
| Startup | Autostart entries | `SystemMonitor` | XDG autostart | Desktop files | XDG directories | User systemd units | Missing files omitted | Services Startup view | FreeDesktop |
| Users | Process owners | `SystemMonitor` | passwd and `/proc` | Linux | passwd | AccountsService unused | Empty only when processes unreadable | Services Users view | Linux-specific |
| Audio | Volume and mute | `AudioProvider` | PipeWire | PipeWire / WirePlumber | PipeWire | Pulse compatibility | `available` is false | `providers:*` | Portable Linux |
| Network | Status and scan | `NetworkProvider` | NetworkManager D-Bus | NetworkManager | NetworkManager | None | Nested dummy bus is unavailable | `providers:*` | Portable Linux |
| Power | Battery summary | `PowerProvider` | UPower D-Bus | UPower | UPower | None | Missing UPower is not “no battery” | `providers:*` | Portable Linux |
| Tray items | Host third-party items | `StatusNotifierHost` | In-process watcher | StatusNotifierItem | Session D-Bus | kded watcher unused | No third-party items | `tray:*` `providers:*` | Works without plasmashell |
| Windows | List, activate, close | Handle contract | `KWinAdapter` | KWin / plasma-workspace | `org.kde.taskmanager` | None | Empty taskbar | desktop suites | Another compositor must reimplement |
| Capture | Live previews | `CaptureView` + adapter stream | `CaptureStream` | KWin screencast, KPipeWire | KPipeWire, PipeWire | DMA-BUF | Cell placeholder | capture suites | Another compositor must reimplement |
| Settings | Open existing modules | `DesktopSession.openSettings` | `systemsettings` / `kcmshell6` | KDE System Settings | System Settings | Individual KCMs | Open fails without inventing modules | `theme:settings_without_review_window` | KDE-specific |

## Identity

Three identifiers remain distinct:

- Desktop-entry ID, such as `org.kde.konsole`. This is application identity for the catalogue and for Preview / Icon / Hidden preferences.
- Curated shortcut ID, such as `konsole`. This is launcher policy only.
- Compositor window handle, the KWin UUID. Capture and window operations may keep this opaque handle. It is not stored as application identity.

`DesktopConfig::applicationId` continues to strip a trailing `.desktop`.

## Application discovery and launching

Production discovery uses KService. The adapter still applies Black Swan listing policy: NoDisplay, Hidden, TryExec, missing executables, `X-BlackSwan-Internal`, terminal applications that need Konsole, and session visibility. Nested KWin and the installed session both expose KDE in `XDG_CURRENT_DESKTOP`; nested sessions now use `BlackSwan:KDE`, matching the installed session. KService splits that value on `:`, so `OnlyShowIn=KDE` remains visible.

The catalogue includes subdirectory desktop IDs and refreshes when KSycoca changes. `kbuildsycoca6` rebuilds the cache on demand. The nested session still does not start kded6.

Launching stays in the Black Swan adapter. It resolves identity, wraps terminal applications in Konsole, honours new-window actions, and uses `org.freedesktop.Application` activation when a desktop entry is D-Bus activatable. Services launches Programs by application ID.

`desktopfile.cpp` remains for Exec field-code expansion, executable lookup and TryExec checks. The custom top-level `applications/*.desktop` scan is gone.

KIO `ApplicationLauncherJob` was not adopted. The extra `-dev` surface was not justified for the nested isolated session.

## Configuration ownership

KDE remains the source of truth for colour scheme, accent, fonts, icon theme and compositor animation speed.

Black Swan remains the source of truth for taskbar geometry and opacity, wallpaper, treatment, Preview / Icon / Hidden, overlay controls and per-application presentation.

`desktop.toml` is not migrated to KConfig. Shell chrome follows `desktop.toml` `animations` and also honours a KDE `AnimationDurationFactor` of 0 as reduced motion. The two stores are not merged.

## Providers, kded and plasmashell

| Capability | Needs kded6 | Needs plasmashell | Independent operation |
| --- | --- | --- | --- |
| Application catalogue | No; `kbuildsycoca6` on demand | No | Yes, with KService runtime |
| Appearance | No | No | Yes, with KDE config tools |
| Tray host | No; Black Swan hosts StatusNotifier | No | Yes |
| Audio / network / power | No | No | Yes when the provider is on the bus |
| systemd | No | No | Nested sessions report unavailable |
| GTK live updates | Yes, `gtkconfig` | No | One-shot `settings.ini` without kded |
| Notifications, global shortcuts | Typical | Typical | Not in the default session |

## Replacement guide

A contributor replacing one integration should:

1. Keep the Black Swan contract and the unavailable behaviour.
2. Put the new implementation under `src/platform/`.
3. Leave presentation QML free of KService, KWin, systemd and Ubuntu package names.
4. Prove the change with the fixture catalogue or fake system monitor, then with the nested suites.

Fixtures live in `src/platform/fake/`. They replace production adapters in unit tests. They are not a second desktop backend.

## Portability

- **Debian-like distributions:** keep `provisioning/requirements.json` and write a new `packages.json`. Discovery needs the KService runtime and `kbuildsycoca6`.
- **Another Wayland compositor:** reimplement window listing, activation, geometry/Reflow, screencast, lock, fractional scale and flight effects. Capture scheduling and Services stay.
- **Replacing one Frameworks integration:** swap the adapter. Do not leak the new upstream types into QML maps.
- **Missing optional providers:** network, power, systemd and audio already report unavailable.
- **Independent Plasma appearance:** colour schemes, Konsole schemes and fonts can be installed without installing the Black Swan session.

## Future capabilities

Bluetooth, a notification daemon, global shortcuts, a Polkit UI, display configuration inside Services, and Inspect remain future work. The [object model](object-model.md) can later treat catalogue IDs as inspectable application objects. M3.7 does not add those services to the default session.

## Remaining coupling

- `PresentationShell.qml` still hosts layer-shell surfaces and the KWin geometry script path.
- `PresentationController` still owns `GeometryBridge` and `CompositorAnimation`.
- Settings module IDs in Services remain KDE implementation names.
- `ScheduledShell` and `ServicesDrawer` keep historical Kirigami use.
- Launch still expands desktop Exec field codes in Black Swan code.
