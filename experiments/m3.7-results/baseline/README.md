# M3.7 baseline — M3.6.2 architecture

Starting commit: `d7068cb` M3.6.2 Stability, relability and performance fixes.

This folder records the production architecture **before** M3.7 source changes. Production source and [docs/specification.md](../../../docs/specification.md) are the behavioural source of truth. Older architecture notes that still describe candidate foundations are historical.

Cygnet v0.1 remains the interaction reference. Cygnet v0.2 remains the visual reference. Neither prototype was modified. Public `docs/screenshots/` were left unchanged.

Host Plasma stayed on `Psion` / `org.magpie.psion.desktop` / `buuf-icons-for-plasma`. Nested work uses isolated KWin 6.6.7.

## Evidence map

| Topic | Location |
| --- | --- |
| Responsibility inventory | [inventory.md](inventory.md) |
| Direct dependencies | [dependencies.md](dependencies.md) |
| Platform leaks | [leaks.md](leaks.md) |
| M3.6.2 measurements | [measurements.md](measurements.md) |

## Production process model

The installed session starts SDDM → `session/blackswan-session` → `kwin_wayland_wrapper --xwayland` → `session/session` → `blackswan-shell` with `PresentationShell.qml`. The session sets `XDG_CURRENT_DESKTOP=BlackSwan:KDE` and does not start plasmashell, kded6, a polkit agent, a notification daemon, portals or kglobalaccel.

Nested development sessions use `tools/sandbox.py kwin` with a private D-Bus, dummy system bus, private PipeWire and `HOME=/home/blackswan`. Nested KWin currently sets `XDG_CURRENT_DESKTOP=KDE`.

The shell is one `QGuiApplication`. C++ types are registered from `src/lib/capture/qmltypes.h`. Window listing uses `org.kde.taskmanager` from `plasma-workspace`. Capture uses KWin screencast and KPipeWire. Shared appearance uses `kdeglobals`, KConfig and `plasma-apply-colorscheme`.

## What Black Swan owned at M3.6.2

- Presentation, taskbar, Scale/Reflow, overlay controls and Services UX
- Capture scheduling, M3.6.2 stream pacing, graveyard retirement and privacy
- Custom XDG desktop-entry discovery, curated shortcuts, inventory and QProcess launching
- On-demand `/proc` process and resource sampling
- systemd unit listing over D-Bus, with nested mutation refused
- In-process StatusNotifier watcher/host
- Black Swan `desktop.toml` preferences
- Black Swan colour schemes, bundled fonts and Cygnet visual language

## Existing boundaries

- Window handle contract: `KWinAdapter.qml` / `KWinWindow.qml`, with `tests/shell/FakeAdapter.qml`
- Tray providers: `AudioProvider`, `NetworkProvider`, `PowerProvider`, `StatusNotifierHost`
- Theme roles: `Theme.qml` over Kirigami and KDE appearance
- Capture scheduler and presentation policy as portable C++

## Prototype review

Cygnet v0.1 opens Services directly, uses Preview/Icon representations, overlay window controls and a compact tray. Cygnet v0.2 keeps that interaction model and establishes Dark/Light palettes, DM Sans, Bodoni Moda, DM Mono, the raised-corner taskbar and a restrained red accent. Production already follows those identities. Native windows still keep Breeze decorations. Konsole still keeps its own dark profile. The prototype swan remains a placeholder and is not production branding.
