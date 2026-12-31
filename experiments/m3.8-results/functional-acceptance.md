# M3.8 functional acceptance

## Unit and QML

- `test_layout`, `test_relations` and `test_config` passed.
- Remaining unit tests passed: capture, lock, kpipewire, services, presentation, capabilities, tray.
- `test_qml` passed 34 checks, including PresentationShell, PresentationBar, PresentationCell, Services-related components and TaskbarConfig.
- `test_config` includes layout persistence and invalid-value fallback.

## Nested M3.8

`m38.py test` passed 23/23 at 1280×720 and 1920×1080, both in isolation and in the sequential regression.

Covered:

- default Flat layout
- Stacked overlap without restart
- one cell per window and capture-stream reuse
- hover identity and close access
- menu access on overlapped cells
- restrained Angled yaw
- persistence in `desktop.toml`
- restoration of Flat
- Kate grouping of two windows
- unique process measurement
- unresolved windows left unassigned
- background processes kept separate
- Details selection of Kate with two windows

Boundary checks passed 19/19.

## Real applications

Capture and review sessions used Kate, Konsole, Dolphin and System Settings. Two Kate windows grouped under `org.kde.kate`. Konsole child processes were inferred. Probe windows and the Services window remained unresolved rather than being assigned to a catalogue application.

## Known remaining interaction limits

- Overview groups currently start expanded.
- Application presentation preferences remain on the window menu; Details Presentation opens taskbar settings.
- Nested Spectacle recording is unavailable without the desktop portal.
