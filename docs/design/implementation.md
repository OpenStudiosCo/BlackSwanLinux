# Production implementation

This page records how Cygnet v0.2 is applied to the production Qt/QML desktop. Production behaviour, tests and public screenshots remain independently documented. The current public set is listed in [docs/screenshots/README.md](../screenshots/README.md).

## Current foundation

The running shell is Qt 6 and QML on KWin, with KDE appearance integration. Theme roles come from Kirigami and `kdeglobals`. [`Look.qml`](../../src/shell/qml/Look.qml) provides the swan treatment as the fresh default, and keeps baseline, cygnet, glass and classic as evaluation treatments.

User-controlled appearance includes colour scheme, accent, icons, fonts, wallpaper, taskbar geometry and animation. Native applications keep their own decorations and toolkits. Platform independence remains an ongoing requirement.

## Approach

M3.6 extends the existing theme and `Look` path with shared tokens and [`SwanSurface.qml`](../../src/shell/qml/SwanSurface.qml). There is no separate theme framework. M3.6.1 keeps that language and refines production spacing, Services presentation, KDE accent application and idle cost.

KDE remains in charge of user fonts and colour schemes. Black Swan identity survives a user font change, a custom accent, a solid background and either light or dark appearance.

The selected synthesis provides Dark and Light token sets, DM Sans, Bodoni Moda, DM Mono, the raised-corner silhouette and a restrained red accent. Historical study faces and study-specific geometry are not the production target.

## M3.9 interaction

The taskbar remains a swan surface. Show Desktop is a narrow control at the far right, using the existing Breeze `dashboard-show` icon. Manual stacks keep the live-preview language and add a count badge. Expanded stacks show member previews above the taskbar. The representative flyout tile presents reusable window content, so the taskbar count badge stays on the taskbar anchor.

## M3.9.2 taskbar composition

The Services launcher, live previews and System controls share one height-driven metrics system. Compact remains the default floating dock. Full Width and Floating Islands are optional arrangements.

## M3.9.1 stack corrections

An expanded manual stack keeps its taskbar anchor, count and neighbouring positions. The flyout sits above that anchor. Overlapping surface edges mark a group without decorative graphics.

## M3.9.4 window inventory

Manual stacks remain visible when focus moves between members or to another application. The taskbar appearance is unchanged. Logical membership stays independent of preview capture, arrangement and delegate lifetime.

## M3.9.4.1, M3.9.5 and M3.9.5.1 presentation

The expanded flyout presents the representative window from reusable preview content. The taskbar anchor keeps the stack count badge. Angled presentation uses Isometric or Perspective live cards. M3.9.5.1 projects Isometric cards as upright display planes with vertical side edges, a shared down-right face slope and thin physical thickness. Flat remains the default pending visual review.

## M3.9.6 placement, appearance and effects

The taskbar can sit on any screen edge. Orientation follows that edge. Dark, Light and Neon share one theme architecture. Visual effects remain independently selectable. Isometric geometry from M3.9.5.1 is preserved and adapted along the selected primary axis.

## M3.9.6.1 interaction and window titles

Visible task surfaces, including hover-elevated Isometric cards and optional window titles, receive pointer input. Titles use the application-provided window title, stay upright, and can be hidden. Collapsed stacks show the representative title; expanded members show their own titles. The M3.9.6 visual direction is preserved.

## M3.9.6.2 blades, integrated bezels and retractable taskbar

Angled live cards are presented as blades mounted on a shared housing edge. The title is an integrated bezel on the projected display. The preview cover-fills the remaining face. Blade titles default to on interaction. Vertical Isometric titles follow the same projection as the card and stay left-to-right readable. A click starts a drag only after the pointer moves past the drag threshold in screen space.

## M3.9.6.3 partial retraction and persistent blade exposure

The taskbar retracts as a physical assembly rather than fading out. Screen edge is the default: the housing translates toward the display edge and leaves a configurable strip of the actual interface, including application icons. Taskbar boundary keeps the housing and slides the blades into it. Always visible preserves the complete live-preview taskbar. Exposed icons activate immediately. Hover deploys the live-preview interface after a configurable delay.

## Implemented work

- Map v0.2 roles onto existing theme tokens without copying every CSS pixel.
- Restyle the taskbar, preview cells, overlay controls, Services surfaces, menus and quick settings.
- Bundle DM Sans, Bodoni Moda Italic and DM Mono from the existing licensed sources, with OFL notices, and keep fallbacks.
- Keep the licensed hamburger Services icon until Open Studios supplies the hand-drawn mark. The temporary swan is not copied into production branding.
- Open the Services manager directly, matching both Cygnet prototypes.

## Remaining integration

- Native Kate, Dolphin, Konsole and System Settings windows keep Breeze decorations and palettes. Black Swan identity has to survive mixed native windows.
- Public production screenshots in `docs/screenshots/` keep the M3.9.2 arrangement, Flat and Stacked captures. The signature, appearance and placement captures were refreshed in M3.9.6.1 with window titles.
- Konsole keeps its own profile colours. Wallpaper is a separate Settings panel. Appearance at 1280×720 still scrolls when the remaining controls exceed the manager height. Large fonts can clip native application chrome.
- App history and Inspect remain deferred. M3.8 adds Services relationships as preparation for Inspect.
- The production default remains Compact at 136 px because live window previews need that height. Small, Medium, Large and Spacious presets are selectable.
- Flat live previews remain the default. Stacked and Angled layouts are available for evaluation and are not the production default until a later design review.

## Challenges

- **1280×720.** The Dell target has little vertical room. The Services manager is capped to the output.
- **Integrated graphics.** Swan surfaces use Shape fills and a 1 px edge. There is no mandatory compositor blur.
- **Taskbar and Services performance.** Opening Services still adds a live preview of the manager. Sampling stays on-demand. M3.6.1 removed a Breeze search-caret animation that had kept the manager presenting at display rate.
- **Accessibility.** Keyboard overlay controls, large fonts, 1.25 scale, reduced motion and coarse pointers remain specification concerns.
- **Font packaging.** Fonts are bundled with the shell and copied into the nested session. Ubuntu package mappings stay separate.
- **Photography.** Production keeps missing-image fallback and decode limits. Light does not auto-switch wallpaper.

## Out of scope

Do not implement App history, Inspect, a shared object model, a complete Qt widget style, a GTK theme or a KWin decoration plugin as part of this visual milestone.
