# Removed custom implementations

Production launching no longer uses:

- Custom desktop `Exec` expansion for starting applications
- Custom D-Bus `Activate` calls from the launcher
- Hardcoded `konsole -e` wrapping for terminal applications
- Hardcoded `konsole` and `dolphin` commands in the desktop menu
- `startCommand` and `startDesktopCommand` in `desktopfile.cpp`
- `desktopNewWindowExec` and `desktopCanOpenNewWindow`

`desktopfile.cpp` still reads autostart entries and keeps `desktopExecCommand` for historical field-code tests and autostart availability checks.

`ApplicationLauncher` no longer constructs `KioLaunchBackend` itself. `ApplicationCatalog` no longer constructs `KServiceCatalogue` itself.
