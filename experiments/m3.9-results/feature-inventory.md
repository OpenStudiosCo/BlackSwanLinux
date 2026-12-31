# M3.9 feature inventory

This inventory compares Cygnet v0.1, Cygnet v0.2, the production desktop and the project vision after M3.9.

## Fully implemented

- Wallpaper desktop and one floating taskbar
- Live window previews and selectable Flat, Stacked and Angled layouts
- Preview / Icon / Hidden presentation preferences
- Services manager and application relationships
- Contained shell menus and desktop context menus
- Native Show Desktop with taskbar control and compositor state sync
- User taskbar reordering
- Manual window stacks independent of the Stacked layout

## Partially implemented

- Keyboard Show Desktop: nested sessions disable global shortcuts; installed KWin bindings still need validation
- Stack expansion is click-to-open; hover dwell was not adopted
- Organisation survives a shell restart in the same compositor session, not a reboot
- Standard session actions such as logout and shutdown remain outside the nested shell

## Prototype-only

- Music widget and per-application widgets
- Inspect dialog
- Application history

## Deliberately deferred

- Full Inspect
- Tab detach and rejoin
- Widget presentation
- Nested stacks
- Cross-reboot workspace restoration
