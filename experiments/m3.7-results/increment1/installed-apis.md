# Installed API inspection

Host: Ubuntu 26.04, KF6 6.24.0, KWin 6.6.7. Inspection used installed runtime libraries, `kbuildsycoca6`, and the 6.24.0 KService headers.

## KService

- Kind: client library over KSycoca. Not a daemon.
- `KService::allServices()` and `KApplicationTrader::query()` enumerate applications. The trader already drops entries that fail `showInCurrentDesktop()`.
- `desktopEntryName()`, `storageId()` and `menuId()` are the native identity fields. Black Swan presentation identity remains the desktop-entry ID.
- Hidden entries are deleted from the cache (`isDeleted()` / `isValid() == false`).
- `noDisplay()` reports NoDisplay. OnlyShowIn/NotShowIn are applied by `showInCurrentDesktop()`, which splits `XDG_CURRENT_DESKTOP` on `:`. `BlackSwan:KDE` therefore matches `OnlyShowIn=KDE`.
- `KDesktopFile::tryExec()` is available from KConfig, already linked.
- `actions()` exposes desktop actions. `property("DBusActivatable")` and `property("TryExec")` expose those keys.
- `isApplication()` currently requires a non-empty Exec line.
- `KSycoca::ensureCacheValid()` rebuilds through `kbuildsycoca6`. kded is optional.
- Subdirectory desktop files are included by the cache. The M3.6.2 inventory scanned only top-level `applications/*.desktop`.

## KIO launching

- `KIO::ApplicationLauncherJob` is a client API. KIOGui can show widget error dialogs.
- Runtime KIO libraries are present. `libkf6kio-dev` would add 17 `-dev` packages. Not selected.

## Other inspected providers

- KConfig, KColorScheme, Kirigami, `plasma-apply-colorscheme`: already used for appearance.
- PipeWire, NetworkManager D-Bus, UPower D-Bus, StatusNotifier: already used. Nested dummy system bus leaves network and power unavailable.
- systemd D-Bus: already used. Nested mutation stays refused.
- `/proc`: on-demand sampling. No ksystemstats.
- plasma-workspace TasksModel and KPipeWire: window and capture adapters.
- Konsole colour schemes are independent `.colorscheme` files. The host currently has no user Konsole scheme files in the inspected paths.
- GTK: `kde-config-gtk-style` and `breeze-gtk-theme` are already on the host. `gtkconfig` is a kded module. The nested session does not start kded6.

## Development headers

`libkf6service-dev` is required to compile. Simulated install: `libkf6archive-dev`, `libkf6doctools-dev`, `libkf6service-dev`. No runtime packages change.

This session could not complete `sudo apt-get install` because interactive authentication is unavailable. The same `-dev` packages were downloaded and extracted to `build/kf6-dev` so compilation can proceed against 6.24.0 headers while linking the already installed runtime libraries. Host Plasma stayed on `Psion` / `buuf-icons-for-plasma`.
