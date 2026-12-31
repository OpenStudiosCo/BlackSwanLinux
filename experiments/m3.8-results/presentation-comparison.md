# Presentation geometry comparison

Captures are genuine nested production shots. Public `docs/screenshots/` were not replaced.

Comparable content: two Kate windows, Konsole, Dolphin, System Settings, Black Swan Dark, Perth dusk wallpaper, 136 px taskbar.

## Matrix

| Layout | 1280×720 | 1920×1080 | Notes |
| --- | --- | --- | --- |
| Flat, five windows | [flat-desktop-1280x720.png](visual/1280x720/flat-desktop-1280x720.png), [flat-four-1280x720.png](visual/1280x720/flat-four-1280x720.png) | [flat-desktop-1920x1080.png](visual/1920x1080/flat-desktop-1920x1080.png), [flat-four-1920x1080.png](visual/1920x1080/flat-four-1920x1080.png) | Independent readable previews. Reference layout. |
| Stacked, five windows | [stacked-desktop-1280x720.png](visual/1280x720/stacked-desktop-1280x720.png), [stacked-four-1280x720.png](visual/1280x720/stacked-four-1280x720.png) | [stacked-desktop-1920x1080.png](visual/1920x1080/stacked-desktop-1920x1080.png), [stacked-four-1920x1080.png](visual/1920x1080/stacked-four-1920x1080.png) | Compact overlap. Five cells remain; identity is clearer after hover. |
| Angled, five windows | [angled-desktop-1280x720.png](visual/1280x720/angled-desktop-1280x720.png), [angled-four-1280x720.png](visual/1280x720/angled-four-1280x720.png) | [angled-desktop-1920x1080.png](visual/1920x1080/angled-desktop-1920x1080.png) | Restrained perspective. Focused preview stays frontal. |
| Two windows | [flat-two](visual/1280x720/flat-two-1280x720.png), [stacked-two](visual/1280x720/stacked-two-1280x720.png), [angled-two](visual/1280x720/angled-two-1280x720.png) | [flat-two](visual/1920x1080/flat-two-1920x1080.png), [stacked-two](visual/1920x1080/stacked-two-1920x1080.png), [angled-two](visual/1920x1080/angled-two-1920x1080.png) | With two windows, Stacked and Angled stay close to Flat. Overlap is modest. |
| Eight windows | [flat-eight](visual/1280x720/flat-eight-1280x720.png), [stacked-eight](visual/1280x720/stacked-eight-1280x720.png), [angled-eight](visual/1280x720/angled-eight-1280x720.png) | [flat-eight](visual/1920x1080/flat-eight-1920x1080.png), [stacked-eight](visual/1920x1080/stacked-eight-1920x1080.png), [angled-eight](visual/1920x1080/angled-eight-1920x1080.png) | Portrait and landscape windows keep their proportions. |
| Many windows | [flat-many](visual/1280x720/flat-many-1280x720.png), [stacked-many](visual/1280x720/stacked-many-1280x720.png), [angled-many](visual/1280x720/angled-many-1280x720.png) | [flat-many](visual/1920x1080/flat-many-1920x1080.png), [stacked-many](visual/1920x1080/stacked-many-1920x1080.png), [angled-many](visual/1920x1080/angled-many-1920x1080.png) | Flat overflows first. Stacked and Angled keep more previews visible before scrolling. |
| Mixed Preview and Icon | [stacked-mixed-icon](visual/1280x720/stacked-mixed-icon-1280x720.png), [angled-mixed-icon](visual/1280x720/angled-mixed-icon-1280x720.png) | [stacked-mixed-icon](visual/1920x1080/stacked-mixed-icon-1920x1080.png) | Icon cells stay independently identifiable among live previews. |
| Minimise and restore | [stacked-minimized](visual/1280x720/stacked-minimized-1280x720.png), [stacked-restored](visual/1280x720/stacked-restored-1280x720.png) | [stacked-minimized-desktop](visual/1920x1080/stacked-minimized-desktop-1920x1080.png) | Minimised windows keep their stacked cell. |
| Fractional scaling | [stacked-scale-125](visual/1280x720/stacked-scale-125-1280x720.png) | [stacked-scale-125](visual/1920x1080/stacked-scale-125-1920x1080.png) | 1.25 output scale remains usable. |
| 1024×600 | [flat-eight](visual/1024x600/flat-eight-1024x600.png), [stacked-eight](visual/1024x600/stacked-eight-1024x600.png), [services-overview](visual/1024x600/services-overview-1024x600.png) | — | Services and the tray remain reachable. Compact layouts help more at this width. |
| Hover and focus | [flat-hover](visual/1280x720/flat-hover-1280x720.png), [stacked-hover](visual/1280x720/stacked-hover-1280x720.png), [angled-hover](visual/1280x720/angled-hover-1280x720.png), [angled-focus](visual/1280x720/angled-focus-1280x720.png) | matching 1920 files | Overlay close and menu remain available. |
| Light | [stacked-light-1280x720.png](visual/1280x720/stacked-light-1280x720.png) | [stacked-light-1920x1080.png](visual/1920x1080/stacked-light-1920x1080.png) | Layout is independent of scheme. |
| Taskbar settings | [taskbar-config-1280x720.png](visual/1280x720/taskbar-config-1280x720.png) | [taskbar-config-1920x1080.png](visual/1920x1080/taskbar-config-1920x1080.png) | Preview layout combo: Flat, Stacked, Angled. |

A diagnostic listing of five real applications confirmed five cells in Flat, Stacked and Angled: [diagnose-cells.json](diagnose-cells.json). Some stacked stills make the fifth preview easy to miss until hover raises it.

## Evaluation

- **Legibility.** Flat remains the most readable at five windows. Stacked and Angled keep live content but reduce the visible width of neighbours.
- **Visual coherence.** Angled is restrained. It does not add reflections or scenery. At higher counts it behaves more like a compact overlapping row than a theatrical cover flow.
- **Discoverability.** Overlay controls remain on hover and focus. Compact cells keep menu access.
- **Pointer predictability.** Layout is applied immediately. The focused preview does not jump away from the pointer.
- **Density.** Stacked and Angled delay overflow. At 1280×720, twenty static probes still overflow in all three layouts. At 1920×1080, twenty probes fitted without overflow in the measurement session.
- **Modest displays.** 1280×720 remains usable in Flat. Compact layouts help, but hover is more important because neighbours overlap.

## Screencasts

Genuine interactive screencasts were attempted. Nested Spectacle recording needs `org.freedesktop.portal.Desktop`, which the isolated session does not provide. `ffmpeg` `x11grab` produced blank frames and was discarded. Interaction evidence is therefore the still matrix, the nested tests, and the live review session.

## Recommended default

Keep **Flat** as the production default.

Stacked is the stronger compact alternative when many windows are open. Angled is suitable for evaluation and is visually closer to a miniature window row, but it does not improve identification enough to replace Flat without design approval.

Do not change the default from this milestone alone.
