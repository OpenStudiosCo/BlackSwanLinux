# M3.7 Increment 2 — Capability architecture

Black Swan now exposes the desktop functions the production shell already uses as capability contracts. Presentation consumes those contracts. Adapters own KDE, KWin, systemd and FreeDesktop details.

## Contracts introduced

- `ApplicationCatalogue`, `ApplicationLauncher` identity helpers
- Existing `ThemeSession` as Appearance, plus `DesktopConfig` for Black Swan preferences
- `SystemMonitor` as the process, resource, systemd, startup and user capability, still sampled on demand
- Existing tray providers, with unavailable kept distinct from empty
- Existing window handle contract

No plugin loader, service locator or speculative Bluetooth/notification stubs were added.

## Unavailable semantics

- Failed catalogue load is unavailable. The last programs list is retained.
- Unreadable `/proc` is unavailable.
- Nested dummy system bus keeps network, power and systemd unavailable.

Presentation maps now carry Black Swan keys. Launch records stay inside the C++ adapters.
