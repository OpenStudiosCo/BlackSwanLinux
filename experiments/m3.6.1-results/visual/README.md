# M3.6.1 visual captures

Genuine nested captures of production M3.6.1. Prototype captures are local browser shots of the unchanged Cygnet v0.2 HTML. Production M3.6 shots are the historical acceptance set in `experiments/m3.6-results/after/`, taken with the same nested capture workflow on this host.

Public files in `docs/screenshots/` are unchanged.

These 1280, 1920 and 1.25 folders were recaptured after the Services body scrollbar changed from Breeze `AlwaysOn` to `AsNeeded`. Each recapture wrote 27 shots, reported no error and logged no QML warnings.

## Prototype

- [Cygnet v0.2 dark, 1280×720](prototype/cygnet-v0.2-dark-1280.png)
- [Cygnet v0.2 light, 1280×720](prototype/cygnet-v0.2-light-1280.png)

The prototype still uses the temporary swan launcher, simulated previews and a shorter taskbar. Production keeps the licensed hamburger, live PipeWire previews and a 136 px taskbar.

## 1280×720 comparisons

| View | Prototype | M3.6 production | M3.6.1 production |
| --- | --- | --- | --- |
| Empty dark | [prototype](prototype/cygnet-v0.2-dark-1280.png) | [M3.6](../../m3.6-results/after/1280x720/empty-dark.png) | [M3.6.1](1280x720/empty-dark.png) |
| Empty light | [prototype](prototype/cygnet-v0.2-light-1280.png) | [M3.6](../../m3.6-results/after/1280x720/empty-light.png) | [M3.6.1](1280x720/empty-light.png) |
| Populated dark | — | [M3.6](../../m3.6-results/after/1280x720/populated-dark.png) | [M3.6.1](1280x720/populated-dark.png) |
| Populated light | — | [M3.6](../../m3.6-results/after/1280x720/populated-light.png) | [M3.6.1](1280x720/populated-light.png) |
| Solid / minimal wallpaper | — | [M3.6](../../m3.6-results/after/1280x720/solid-background.png) | [solid](1280x720/solid-background.png), [populated solid](1280x720/populated-solid.png) |
| Active preview | — | [M3.6](../../m3.6-results/after/1280x720/active-window-preview.png) | [M3.6.1](1280x720/active-window-preview.png) |
| Hovered overlay | — | [M3.6](../../m3.6-results/after/1280x720/hovered-preview.png) | [M3.6.1](1280x720/hovered-preview.png) |
| Icon representation | — | [M3.6](../../m3.6-results/after/1280x720/icon-presentation.png) | [M3.6.1](1280x720/icon-presentation.png) |
| Overflow | — | [M3.6](../../m3.6-results/after/1280x720/taskbar-overflow.png) | [M3.6.1](1280x720/taskbar-overflow.png) |
| Services Overview | — | [M3.6](../../m3.6-results/after/1280x720/services-overview.png) | [M3.6.1](1280x720/services-overview.png) |
| Programs | — | [M3.6](../../m3.6-results/after/1280x720/programs.png) | [M3.6.1](1280x720/programs.png) |
| Settings | — | [M3.6](../../m3.6-results/after/1280x720/settings.png) | [M3.6.1](1280x720/settings.png) |
| Appearance | — | [M3.6](../../m3.6-results/after/1280x720/appearance.png) | [M3.6.1](1280x720/appearance.png) |
| Wallpaper | — | — | [M3.6.1](1280x720/wallpaper.png) |
| Performance | — | [M3.6](../../m3.6-results/after/1280x720/performance.png) | [M3.6.1](1280x720/performance.png) |
| Taskbar configuration | — | [M3.6](../../m3.6-results/after/1280x720/taskbar-settings.png) | [M3.6.1](1280x720/taskbar-settings.png) |
| Quick settings | — | [M3.6](../../m3.6-results/after/1280x720/quick-settings.png) | [M3.6.1](1280x720/quick-settings.png) |
| Desktop menu | — | [M3.6](../../m3.6-results/after/1280x720/desktop-context-menu.png) | [M3.6.1](1280x720/desktop-context-menu.png) |
| Window menu | — | [M3.6](../../m3.6-results/after/1280x720/window-context-menu.png) | [M3.6.1](1280x720/window-context-menu.png) |
| Overview light | — | [M3.6](../../m3.6-results/after/1280x720/services-overview-light.png) | [M3.6.1](1280x720/services-overview-light.png) |
| Breeze Dark | — | — | [M3.6.1](1280x720/breeze-dark.png) |
| Breeze Light | — | — | [M3.6.1](1280x720/breeze-light.png) |
| Custom accent | — | — | [M3.6.1](1280x720/custom-accent.png) |
| Custom font | — | — | [M3.6.1](1280x720/custom-font.png) |
| Large font | — | [M3.6](../../m3.6-results/after/1280x720/large-font.png) | [M3.6.1](1280x720/large-font.png) |

## 1920×1080

The first 1920 capture of this milestone failed with a KWin scripting `TimeoutExpired`. Later recaptures, including the post-scrollbar set, wrote 27 shots: [1920x1080/](1920x1080/). Fractional scale 1.25: [1920x1080/scale-1.25/](1920x1080/scale-1.25/).

## Native applications

- [Dark](m361-apps-1280x720-shots/native-dark.png)
- [Light](m361-apps-1280x720-shots/native-light.png)
- [Breeze Dark](m361-apps-1280x720-shots/native-breeze-dark.png)
- [Breeze Light](m361-apps-1280x720-shots/native-breeze-light.png)
- [1920 dark](m361-apps-1920x1080-shots/native-dark.png)

Kate menu, context menu and Open dialog files were written, but the saved images do not show those popups. Treat those popup surfaces as unverified.

## Inspection notes

- Settings is an editorial two-column list. M3.6 used large grey tiles.
- Overview uses MiB and Application / Background grouping. Memory values remain accurate; sort still uses the raw figures.
- The native Services title remains. The internal duplicate `Services` heading and gold icon are gone. The title-bar icon is Breeze `preferences-system`.
- Appearance accent swatches, fonts, animations and visual treatment are fully visible at 1280×720. Wallpaper is a separate panel. The return **Settings** control remains a conventional button.
- At 1920 and at scale 1.25, Appearance leaves unused space to the right of the controls. Scale 1.25 Appearance still shows the return control.
- Performance shows measured CPU, memory and swap. GPU is Unavailable on this host.
- Overflow cells keep `cached` labels at 48 px. Some compressed previews still show cached frames until they scroll into view.
- Custom accent through Appearance turns folders, selection and the active underline blue.
- Light scheme updates Kate, Dolphin and System Settings. Konsole stays dark and can print the sandbox `systemd-cat` journal message.
- Large fonts clip some Dolphin sidebar labels. Native title bars remain Breeze.
- Identity with wallpaper hidden is carried by the floating taskbar, live previews, coral active underline and Services manager. Native windows still look like Breeze.

## Proposed public shots

These files are candidates only:

- [desktop.png](../proposed/desktop.png)
- [desktop-1280x720.png](../proposed/desktop-1280x720.png)
- [window-controls.png](../proposed/window-controls.png)
- [quick-settings.png](../proposed/quick-settings.png)
- [services.png](../proposed/services.png)
- [populated-light.png](../proposed/populated-light.png)
