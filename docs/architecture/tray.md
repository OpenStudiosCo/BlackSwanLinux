# System tray and quick settings

M3.5 increment 4 adds a system tray to the floating taskbar. The bar keeps three regions: Services on the left, a scrollable window area in the centre, and the tray on the right. The default closed height is 136 px. M3.9.2 adds Small, Medium, Large and Spacious height presets; see [taskbar composition](taskbar-composition.md).

## Presentation

`SystemTray.qml`, `QuickSettings.qml` and `TaskbarConfig.qml` draw the tray, the compact quick-settings panel and the taskbar configuration panel. They read `DesktopSession` and the provider objects. They do not name PipeWire, NetworkManager, UPower or StatusNotifier.

The tray shows:

- a taskbar settings button
- up to four StatusNotifier items, with any remainder behind an overflow count
- a 2×2 status grid for network, audio, battery when a battery is present, and a disclosure chevron
- the locale clock and date

The clock and date follow the user's font. When that font would otherwise consume the Compact or Full Width bar, the System region yields enough room for a reachable Tasks strip and the clock elides. The full locale time remains available in the clock tooltip.

The clock tooltip is a mouse-transparent label. A Qt ToolTip popup on the 136 px taskbar window covered the clock and swallowed the click.

Quick settings show volume, mute and output device when audio is available; network status and a user-requested scan; battery summary when a battery is present; and shortcuts to Sound, Network, Power and Taskbar settings. Unavailable providers are reported as unavailable. They are not shown as working controls.

## Providers

`DesktopSession` is the QML singleton. Production backends live under `src/platform/linux/`:

| Provider | Backend | Bus |
| --- | --- | --- |
| Audio | PipeWire registry, default sink metadata and node volume | Session PipeWire |
| Network | `org.freedesktop.NetworkManager` | System bus |
| Power | `org.freedesktop.UPower` | System bus |
| Tray items | In-process `org.kde.StatusNotifierWatcher` and host | Session bus |

The shell does not start `plasmashell` or `kded6`. StatusNotifier registration uses the sender's bus name when an item registers by object path.

Property reads, activation, menu layout and menu events use asynchronous D-Bus calls with a 400 ms timeout. An item that does not reply is omitted from the tray. Refresh, activation and menu requests stay off the GUI thread wait path, so an unresponsive item cannot freeze the shell. Context menus are requested asynchronously and shown when `menuReady` arrives.

Fake providers in `src/platform/fake/` are used only when `BLACKSWAN_TRAY_FAKE=1`, `BLACKSWAN_RUN=/run/blackswan` and `HOME=/home/blackswan`. Nested production sessions do not share the host system bus, so NetworkManager and UPower report unavailable there. Real network and power behaviour needs a virtual machine or hardware session. Nested audio can use the private PipeWire instance.

Network scans run only when the user asks for them. Battery is omitted when no battery is present. Multiple batteries use the UPower display device summary and list the devices in quick settings.

## Configuration

Taskbar configuration edits the same versioned TOML file as the presentation preferences. Unknown keys stay in their original sections. Unsupported schema versions are rejected and the invalid file is left unchanged.
