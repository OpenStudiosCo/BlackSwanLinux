# M3.7 Increment 1 — Custom implementation audit

Installed inspection on the Yoga host: Ubuntu 26.04, KF6 6.24.0, KWin/plasma-workspace 6.6.7, Konsole 25.12.3. Runtime `libkf6service6` 6.24.0 and `libkf6kiocore6`/`libkf6kiogui6` are already present. Development headers for KService and KIO were absent at audit time.

Classifications:

- **A** retain as a distinctive Black Swan responsibility
- **B** replace with an existing native implementation
- **C** refactor behind a Black Swan capability interface
- **D** retain temporarily because native alternatives do not meet the requirements
- **E** remove because it is obsolete or duplicated

## Native candidates

| Candidate | Role | Decision |
| --- | --- | --- |
| KService / KSycoca / KApplicationTrader | Client library over the desktop-entry cache | Adopt for discovery. Handles Hidden, TryExec, NoDisplay, OnlyShowIn/NotShowIn, subdirectory IDs, actions and `DBusActivatable`. `KSycoca::ensureCacheValid()` rebuilds without kded. |
| KIO ApplicationLauncherJob | Client library; KIOGui also offers widget error dialogs | Do not adopt in M3.7. Runtime is present, but `libkf6kio-dev` adds 17 `-dev` packages including widget and input development files. Black Swan launching needs identity, terminal wrap and failure reporting more than KIO UI delegates. |
| KConfig / KConfigXT | Client library, already used | Keep for KDE appearance. Do not migrate `desktop.toml`. |
| KColorScheme / Kirigami / QIcon | Already used | Keep. |
| KCMUtils | Settings modules and test helper | Keep opening existing modules. Do not embed KCMs in the shell. |
| plasma-workspace TasksModel | Plasma QML window model | Keep as the KWin adapter. Not a reusable Framework. |
| KWindowSystem | Client library | Not sufficient for Wayland window listing or capture on KWin 6.6. |
| KPipeWire / PipeWire | Capture view and audio | Keep. |
| KSystemStats / libksysguard | Sensors often backed by `ksystemstats` | Do not adopt. Services sampling is on-demand; a monitoring daemon would add a background process. |
| systemd D-Bus | Provider | Keep. |
| NetworkManager D-Bus | Provider; NetworkManagerQt is a client wrapper | Keep current D-Bus adapter. No demonstrated gain from NetworkManagerQt. |
| BluezQt | Client library | Future capability only. |
| Solid / UPower | Solid is a client over UPower and others | Keep current UPower D-Bus adapter. |
| PowerDevil | Plasma power management | Settings shortcut only. |
| KStatusNotifierItem | Publisher for items | Black Swan is the watcher/host. Keep the in-process host. |
| KNotifications | Client publisher | No notification daemon in the Black Swan session. Future only. |
| KGlobalAccel | Needs a registrar | Nested KWin is started with `--no-global-shortcuts`. Future only. |
| AccountsService | Optional user metadata | Current user list is derived from processes. Keep that. |
| Polkit / KAuth | Privileged actions | Keep existing nested non-mutable systemd behaviour. Do not bypass Polkit. |

## Migration matrix

| Current implementation | Responsibility | Native alternative | Selected | Reason | Runtime | Background service | Coupling | Complexity | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Custom desktop parser and directory scan | Discover installed applications | KService/KSycoca | B then C | Native cache already handles Hidden, TryExec, subdirs, overrides and D-Bus activatable entries | `libkf6service6`, `kbuildsycoca6` | None required; kded optional | KDE Frameworks, not Plasma | Medium | Unit fixtures plus nested Programs |
| QProcess launcher | Start applications | KIO ApplicationLauncherJob | D, improve in place | Keep Black Swan launch semantics; add D-Bus activation | Qt, session D-Bus, `konsole` | None | FreeDesktop | Medium | `test_services`, nested launch |
| Curated catalog IDs | Shortcuts and workloads | KApplicationTrader preferred apps | A/C | Distinctive Black Swan shortcuts; map onto desktop-entry IDs | Catalogue | None | Mapping file, not domain hard-coding | Low | Catalog unit tests |
| `desktop.toml` | Black Swan preferences | KConfig | A | Independent desktop configuration remains a project requirement | Qt file I/O | None | None | Low | `test_config` |
| ThemeSession | Shared appearance | KConfig, KColorScheme, plasma-apply-colorscheme | C | Already native; wrap as Appearance | KDE config tools | None | KDE | Low | m340/m341 persist |
| PipeWire audio | Volume and mute | WirePlumber APIs, Pulse | C | Direct PipeWire already works | PipeWire | Session PipeWire | Linux media | Low | tray fakes, nested audio |
| NetworkManager D-Bus | Network status | NetworkManagerQt | C | Working standards-based adapter | NetworkManager | NetworkManager | FreeDesktop | Low | nested unavailable |
| UPower D-Bus | Battery | Solid | C | Distinguishes missing provider from no battery | UPower | UPower | FreeDesktop | Low | nested unavailable |
| StatusNotifier host | Tray items | plasma-workspace tray | A/C | Must work without plasmashell | Session D-Bus | None | StatusNotifier spec | Low | m36 providers |
| `/proc` sampling | Processes and resources | KSystemStats | A/C | On-demand; no extra daemon | `/proc` | None | Linux | Low | m37 sampling checks |
| systemd D-Bus | Units | Same | C | Already native | systemd | systemd | Linux | Low | nested unavailable |
| Autostart desktop rewrite | Startup entries | Same XDG files | A/C | Black Swan enable/disable policy | XDG autostart | None | FreeDesktop | Low | Services Startup |
| KWin adapter, geometry, flight, capture | Windows and previews | Other compositors later | A/C | Production compositor integration | KWin, plasma-workspace, KPipeWire | KWin | Compositor | High to replace | Existing suites |
| Capture scheduler | Preview policy | None | A | Distinctive | None | None | None | — | capture tests |

## Package review before installation

`libkf6service-dev` is required to compile against KService. Simulated install:

- `libkf6archive-dev` 6.24.0
- `libkf6doctools-dev` 6.24.0
- `libkf6service-dev` 6.24.0

No runtime packages are added. Host Plasma, PipeWire and user configuration are unchanged. `libkf6kio-dev` is not installed.

## Remaining custom responsibilities after the selected migrations

Black Swan still owns presentation policy, capture scheduling, Services UX, shortcut policy, TOML preferences, StatusNotifier hosting, on-demand sampling and the KWin adapters. Discovery parsing is the custom implementation selected for replacement.
