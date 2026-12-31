# M3.7.1 visual evidence

Captures were taken from the nested production desktop with repository content in Kate, Dolphin and Konsole. Public `docs/screenshots/` and the Cygnet prototypes were not replaced.

| Directory | Session |
| --- | --- |
| [1280x720/](1280x720/) | Nested 1280×720, scale 1 |
| [1920x1080/](1920x1080/) | Nested 1920×1080, scale 1 |

Inspected captures include populated Dark and Light desktops, Programs, Services Overview, window controls, desktop and window menus, Appearance, and alternative Breeze schemes and accents. Native windows keep Breeze decorations. The swan launcher remains the temporary prototype placeholder.

The Light populated shots relaunch Konsole after the scheme change so the terminal can pick up `BlackSwanLight`. Konsole then prints `Failed to create stream fd` because the nested sandbox has no journald socket. That message is documented in [kde-ecosystem.md](../../../docs/architecture/kde-ecosystem.md). Breeze Light leaves the Black Swan Konsole profile on its current Black Swan scheme; Konsole follows Black Swan Dark and Light, not every third-party KDE scheme.

Quick settings still report nested network and power as unavailable. No host devices were exposed for these shots.
