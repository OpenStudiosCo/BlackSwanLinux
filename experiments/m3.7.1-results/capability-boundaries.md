# Implemented capability boundaries

## Launching

Consumers request operations by stable identity:

- `launch` / `launchApplication`
- `launchWithResources`
- `openNewWindow` / `invokeAction`
- `openResource`
- `launchTerminal` with an optional working directory
- `launchPreferred` for terminal, file manager, browser and editor roles

`ApplicationLauncher` talks to `ApplicationLaunchBackend`. Production QML registers `ProductionLauncher`, which supplies `KioLaunchBackend` and `KPreferredApplications`. Tests inject `FixtureLaunchBackend` and `FixturePreferredApplications`.

KIO jobs start asynchronously. Failures are reported through `ApplicationLauncher::failed`.

## Catalogue and catalog

`ApplicationCatalogue` publishes IDs, names, comments, icons and kinds. Presentation maps omit Exec, desktop paths and D-Bus names.

`ApplicationCatalog` maps curated shortcut IDs such as `konsole` onto desktop-entry IDs such as `org.kde.konsole`, and owns optional workload commands. Composition supplies the catalogue. The catalog no longer constructs a KService catalogue.

## Preferred applications

Roles resolve through `kdeglobals`, mimeapps and `KApplicationTrader`. Black Swan does not keep a second preference store. Konsole remains the default terminal when the user has not chosen another and Konsole is installed.

## Presentation

`PresentationShell.qml` is the composition root. It hosts layer-shell surfaces and loads `KWinAdapter` unless a fixture adapter is injected. `PresentationBar` and Services launch by identity. `test_qml` `presentationRunsWithFixtureAdapter` runs the production shell against `FakeAdapter.qml` without constructing `KWinAdapter`.

## Remaining composition coupling

- QML type registration still binds production implementations: `ApplicationCatalogue` is `KServiceCatalogue`, `ApplicationLauncher` is `ProductionLauncher`.
- `PresentationShell.qml` still imports layer-shell because native surface creation is platform-specific.
- `qmltypes.h` lives with the capture types and includes the KDE application adapters. That file is composition, not presentation policy.
