# Presentation architecture

A presentation is one on-screen instance of an object from the [object model](object-model.md). This document describes how presentations are configured, how they move and how they respond to size. Rendering cost and technology are in [rendering.md](rendering.md).

M3 and M3.1 implemented flat, scaled, continuously updated previews. M3.2 added the scheduler and capture eligibility now used by the production shell, described in [scheduling.md](scheduling.md). M3.8 adds selectable Flat, Stacked and Angled taskbar layouts.

## Five independent dimensions

Each presentation is configured along five dimensions that vary independently.

| Dimension | Question | Examples |
| --- | --- | --- |
| Representation | What is shown? | Window surface, icon, capability controls |
| Geometry | How large and where? | Logical size of the source, on-screen transform, layout |
| Behaviour | How does it respond? | Hover expansion, cycling, dragging, transition motion |
| Scheduling | When does capture and rendering work occur? | Live, rate limited, intermittent, cached, suspended |
| Eligibility | May the source be captured at all? | Capture exclusion, session lock, closed window |

A cached frame is a scheduling choice and can apply to any representation and geometry. A capability widget can be placed in the same tilted stack as a window surface. Keeping the dimensions apart avoids enumerating every combination as a separate mode.

Some combinations are constrained by the source. A fixed-size window ignores requests for another logical size, and an application without capabilities falls back to its surface or icon. Each constraint resolves to a fallback within its own dimension.

## Representation

- **Surface:** the compositor's rendering of a window.
- **Icon:** the application icon, with title or status. Available without a window.
- **Capability:** controls derived from an attached capability, such as MPRIS transport, OBS recording state, PipeWire volume, systemd service state or file transfer progress.

Several representations of one source can coexist. The desktop window itself is drawn by the compositor, while taskbar, overview and switcher presentations are drawn by shell or compositor code.

## Geometry

Geometry has two parts that are set separately.

**Source geometry** is the logical size the application is asked to use.

- *Unchanged.* The application keeps its own size. This is the safe default for Blender, games, video, image editors, remote desktops and documents.
- *Matched.* The application is asked to adopt the presentation's size and reflow. Candidates are responsive websites, media players, messaging, dashboards and calculators.
- *Intermediate.* The application is asked for a chosen logical size between the two, and the result is scaled. The intermediate size can differ per application.

**Presentation geometry** is the transform applied to the representation: position, scale, rotation, depth order, opacity and clipping, together with the layout that places related presentations as a row, grid or stack.

The earlier Scale, Reflow and Adaptive strategies correspond to these source-geometry choices combined with a surface representation. Capability presentation corresponds to a capability representation, and cached or intermittent presentation to scheduling.

### Resizing hazards

Changing source geometry asks another program to do work and to remember state.

- Wayland `xdg_toplevel` configuration is a proposal. Applications may refuse sizes below `minSize` or round to their own increments.
- Applications often persist geometry, so a crash in a compact state can leave the wrong size behind.
- Applications may persist layout changes and fail to restore the earlier arrangement.
- Terminals reflow scrollback and send `SIGWINCH` to running programs.
- Responsive web layouts may change mode and drop transient state.
- Resizing reallocates buffers and can be expensive in large applications.
- Maximised and fullscreen windows have geometry owned by the compositor state and should stay scaled.
- Restoring previous geometry must be verified after each change.
- Applications that suspend rendering while minimised only show a new layout once they draw again.

Unchanged source geometry remains the default until alternatives are shown to be reliable application by application. A refused size or an inaccurate restore falls back to unchanged geometry.

Outside the compositor, `TasksModel.requestResize` only starts an interactive resize. Setting geometry directly currently requires KWin scripting or a dedicated interface.

## Behaviour

Behaviour covers interaction and motion.

- Hover or focus expands a stack or reveals controls.
- The scroll wheel or arrow keys cycle through a stack.
- Selecting activates a window.
- Dragging out, rearranging, pulling onto the desktop and dropping into the taskbar are candidate gestures.
- Motion uses interruptible transitions, optionally spring-based, and a reduced-motion mode.

Interactions that cross from the shell onto the desktop are coordination between the shell and KWin. They are deferred.

### Spatial continuity

Motion between a window and its taskbar presentation belongs to the compositor, because the window itself moves there. KWin's [squash effect](https://invent.kde.org/plasma/kwin/-/tree/v6.6.7/src/plugins/squash) animates towards `Window::iconGeometry`, which a shell publishes with `TasksModel.requestPublishDelegateGeometry`. A Black Swan transition can build on that as a scripted KWin effect. M3.3 prototyped this; see [M3.3 results](#m33-results).

## Scheduling

Scheduling decides when a representation is refreshed.

| Schedule | Effect |
| --- | --- |
| Live | Follows every source update |
| Rate limited | Follows source updates up to a frame-rate limit |
| Intermittent | Wakes the source briefly, then holds the frame |
| Cached | Holds one frame and releases the source |
| Suspended | Shows nothing from the source and releases it |

The scheduler shares a total frame budget and considers visibility, focus, recent activity and resource pressure. How a schedule is enforced depends on the rendering path, as described in [rendering.md](rendering.md) and [scheduling.md](scheduling.md).

## Eligibility

Eligibility is a privacy and security decision made before scheduling. A window excluded from capture, any window while the session is locked or its lock state is unknown, and a closed window are ineligible. Losing eligibility discards the capture stream and any cached image. No scheduling policy can make an ineligible window capturable.

## Declarative selection

Configuration selects each dimension independently by desktop entry or application id. The following is illustrative and does not fix a schema.

```toml
[presentation.default]
representation = "surface"
source_geometry = "unchanged"
schedule = "budgeted"

[presentation.org.example.player]
representation = "surface"
source_geometry = "intermediate"
source_size = [400, 240]

[presentation.org.example.music]
representation = "capability"
capability = "media-playback"
schedule = "intermittent"

[presentation.blender]
source_geometry = "unchanged"

[behaviour.stack]
hover = "expand"
wheel = "cycle"
motion = "spring"
```

Configuration is data only and contains no executable snippets. The final format is deferred.

## Spatial presentation

Groups of windows may be shown as a tilted, overlapping stack of live representations.

M3.8 implements three taskbar presentation layouts: Flat, Stacked and Angled. Flat remains the default. Layout is a presentation-geometry choice. It does not change Preview / Icon / Hidden representation, Scale or Reflow rendering, capture streams or window identity. See [specification](../specification.md).

M3.9 adds user taskbar order and manual stacks. Those groups are independent of the Stacked layout. A manual stack can appear in Flat, Stacked or Angled. M3.9.1 keeps a visible stack anchor while the group is expanded and treats the flyout as a transient popup. See [taskbar organisation](taskbar-organisation.md). M3.9.2 adds independent arrangement and height preferences. See [taskbar composition](taskbar-composition.md). M3.9.4 keeps logical window membership independent of focus, capture availability and presentation. Expanding a stack keeps the originating taskbar anchor. See [window inventory](window-inventory.md). M3.9.4.1 presents the flyout representative from reusable preview content, so the taskbar count badge stays on the taskbar anchor. M3.9.5 presents Angled as genuine live cards in Isometric or Perspective styles. M3.9.5.1 replaces the earlier yawed Isometric cards with a parallel projection of upright display planes. M3.9.6 places those cards along the selected primary axis. Application contents stay upright on a vertical bar. Right-edge Isometric mirrors the horizontal slope so depth still travels toward the desktop. M3.9.6.1 maps the input mask from the rendered card face and optional window title, so visible Isometric surfaces receive compositor clicks. M3.9.6.2 mounts each blade on a shared housing edge and replaces the detached title with an integrated bezel on the projected card. The live preview cover-fills the remaining face. Blade titles stay left-to-right readable. On Isometric and Perspective cards they shear with the display, including on a vertical bar.

`TaskbarLayout` places each visible cell. Flat keeps independent cells and existing spacing. Stacked overlaps neighbouring live previews. Overlap increases with window count, and each overlapped neighbour keeps a minimum visible strip. Angled uses compact placement. Isometric applies one shared affine projection: local horizontal travel goes down and to the right, local vertical travel stays vertical, and depth travel goes up and to the right. Every Isometric display keeps that orientation. Perspective turns cards toward a shared focal point. Placement uses the projected card bounds, including thin display thickness. Layout still records a resting hit polygon for organisation, but interaction uses the rendered face and title geometry after hover lift and forward movement. A manual stack on an Angled card keeps its count badge on the visible face. Invalid persisted layout names place as Flat. Flyout members stay front-facing. Window titles are presentation, not a second inventory: they follow the window identity supplied by the platform and do not create extra capture streams.

On a vertical bar, Flat, Stacked, Isometric and Perspective step along the screen height. Cards keep a landscape preview sized from the bar thickness. Isometric rise travels toward the desktop interior. Later Isometric cards come forward so the title band on each projected face stays visible. Titles remain horizontally readable while the bezel follows the same isometric projection as the card. The input mask uses the rendered card faces, titles and chrome rectangles, so transparent space around the cards stays click-through.

Hover or keyboard focus raises the target preview and leaves a modest gap so overlay controls remain reachable. Layout is applied immediately, without a position animation, so hit testing stays predictable. Overlay controls remain upright and untransformed. When a cell cannot fit the menu control, a window-actions control opens the same menu. Close remains an ordinary window close request.

Capture streams stay bound to window identity. Changing layout does not create a second stream for the same window. Off-screen overflow cells keep the existing cache policy.

### Qt Quick feasibility

| Requirement | Qt Quick means |
| --- | --- |
| Position | `x`, `y`, `z` and `Translate` |
| Perspective and rotation on any axis | [`Rotation`](https://github.com/qt/qtdeclarative/blob/dev/src/quick/items/qquicktransform.cpp), which applies a projected rotation, or `Matrix4x4` |
| Scale and opacity | Item `scale` and `opacity` |
| Depth ordering | Painter's order through `z` |
| Clipping | `clip`, or a layer where rotated clipping is needed |
| Transformed hit testing | Pointer events are mapped through item transforms |
| Interruptible and spring motion | `Behavior`, `SpringAnimation`, `SmoothedAnimation` |
| Reduced motion | Bind durations to a preference; KWin exposes `animationTimeFactor` |

KDE's [cover switch](https://invent.kde.org/plasma/kdeplasma-addons/-/blob/v6.6.7/kwin/windowswitchers/coverswitch/contents/ui/main.qml) and [flip switch](https://invent.kde.org/plasma/kdeplasma-addons/-/blob/v6.6.7/kwin/windowswitchers/flipswitch/contents/ui/main.qml) already combine rotated `WindowThumbnail` items with pointer handling.

GPU-accelerated 2D transforms are therefore expected to be sufficient for a stack of planar windows. Painter's ordering cannot resolve intersecting planes, and clipping rotated content adds cost. Qt Quick 3D stays a fallback inside Qt; the [cube effect](https://invent.kde.org/plasma/kdeplasma-addons/-/tree/v6.6.7/kwin/effects/cube) uses it with `Texture.sourceItem`, which adds an offscreen pass. M3.4 is intended to validate this.

## Future architecture

The following requirements are kept open and are not implemented yet.

- Compositor-native rendering as an alternative to capture.
- Systems components written in Rust.
- A shared Services backend that provides its non-graphical functionality independently of QML, KWin and any graphical session.
- QML, Ratatui terminal, command-line and SSH front ends over that backend.
- Declarative configuration and user inspection of scheduling decisions.

The M3.2 scheduler and capture controller are plain C++ without Qt Quick or KWin dependencies, and each decision carries a reason, so that these directions remain possible.

## Later experiments

Each experiment is separate and answers one question.

| Milestone | Question | Acceptance |
| --- | --- | --- |
| M3.2 Resource scheduling ([results](scheduling.md)) | Can scheduling keep previews within a fixed total budget? | Overhead stays within the budget from 1 to 20 windows; intermittent mode lowers hidden-client CPU; cached previews are labelled; fullscreen suspension returns to baseline |
| M3.3 Responsive presentation ([results](#m33-results)) | Which applications tolerate temporary logical resizing? | For each application: accepted size against `minSize`, restore accuracy, layout after restore, CPU and settle time; fallbacks for maximised, fullscreen and fixed-size windows |
| M3.4.0 and M3.4.1 Theming and integration ([results](theming.md)) | Can the shell use KDE's appearance settings and run as the installed session? | System Settings changes propagate and persist; the [specification](../specification.md) checks pass at 1280x720 and 1920x1080 |
| M3.4 Spatial presentation | Can Qt Quick produce the stack? | Three live windows move between tilted and flat, reverse mid-way from the current position, accept correct clicks, support springs and reduced motion; overhead recorded |
| M3.5 Implementation language | What should the production core use? | A recorded choice covering boundaries, build and 26.04 packaging |
| M4 Application and service integration | How do icons, grouping and one capability work together? | Defined when M4 starts |

Ubuntu 26.04 parity is covered in [ubuntu-26.04.md](../development/ubuntu-26.04.md). Native workload and A9 measurements follow.

## M3.3 results

[M3.3.1](framework-integration.md) revised the transition lifecycle, synchronisation and capture refresh described here. [M3.4.0](theming.md) added KDE theming, and M3.4.1 made this shell the installed desktop. M3.4.2 [stabilised the script and effect lifecycle](framework-integration.md#m342-stabilisation). The [desktop specification](../specification.md) records its current behaviour.

M3.3 prototyped Scale and Reflow and continuous transitions in a separate shell, [PresentationShell.qml](../../src/shell/PresentationShell.qml). The M3.2 shell, scheduler and capture controller are unchanged, and the Services launcher is reused. Raw results and screenshots are in [m3.3-results](../../experiments/m3.3-results/README.md). All measurements come from headless KWin 6.8.4 sessions on the RTX 3080 workstation.

```sh
tests/desktop/m33.py run                    # empty desktop
tests/desktop/m33.py run --demo             # representative applications
tests/desktop/m33.py run --demo --debug     # badges, slow motion and controls
tests/desktop/m33.py run --no-animations
```

Right-clicking a preview opens a menu with Default, Scale and Reflow. Default is Scale.

### Components

| Part | Role |
| --- | --- |
| [policy.cpp](../../src/lib/presentation/policy.cpp) | Plain C++ choice of mode, fallback and target size, with a reason |
| [controller.cpp](../../src/lib/presentation/controller.cpp) | Per-window overrides and the resize and restore sequence |
| [geometry.cpp](../../src/lib/presentation/geometry.cpp) | D-Bus interface to the geometry script |
| [animation.cpp](../../src/lib/presentation/animation.cpp) | Flight effect loading and the system animation speed, since M3.4.2 |
| [geometry.js](../../src/platform/kwin/geometry.js) | KWin script that keeps and restores original geometry |
| [blackswan-flight](../../src/platform/kwin/effects/blackswan-flight/contents/code/main.js) | Scripted KWin effect that moves the window |
| `PresentationSurface.qml` | Transform container around the capture view, removed in M3.3.1 |

### Transitions

A small scripted KWin effect is the workable approach. It replaces squash in the minimize category and animates the real window's size and position into the preview rectangle at full opacity. The window is raised above the taskbar while it moves, and the shell hides that cell's preview until the window lands. Reversing mid-flight continues from the current position. Maximized windows take the same path and stay maximized.

The effect animates only windows whose `iconGeometry` the shell published. The shell withdraws that geometry when a window is ineligible, suspended or off screen. `TasksModel.requestPublishDelegateGeometry` uses the bounds of the delegate item, so the cell publishes a child item that covers exactly the drawn preview. The handoff is timed from the same duration in both processes; the preview reappears about two frames early while the window still covers it.

Animations can be disabled with `--no-animations`, through the harness or from the debug controls. KWin's animation speed setting is applied.

The shell-only alternative was probed briefly and dropped. Moving the capture view on a full-screen shell surface works, but a cached preview is stored at preview size and becomes [blurry](../../experiments/m3.3-results/screenshots/shell-only-cached.png) when enlarged. The shell also cannot hide the real window on restore without compositor help, and the surface would have to cover the whole screen.

### Reflow

Reflow resizes a minimized window once to an intermediate size near 480x320 that keeps its aspect ratio and respects `minSize`. The captured result is scaled into the cell. The resize happens after the window lands, and the original geometry is restored before the window is shown again.

Qt clients ignore a resize requested while they are minimized and their capture is paused, and the request is lost even after the window is shown. GTK clients accept it. The controller therefore wakes the capture before each resize and waits until the stream is running. It does this by borrowing the scheduler's hover input, which leaves the scheduler unchanged.

Reflow falls back to Scale for ineligible, fullscreen, maximized, tiled and fixed-size windows, when there is too little room to shrink, and after a refused resize or an inaccurate restore.

The geometry script keeps the saved geometry inside KWin. If the shell exits, the geometry is restored when the window is next shown, or by a restarted shell. A window shown from outside the shell is restored as it appears.

### Compatibility

Every application returned to its exact geometry at 1280x720 and 1920x1080, and no resize created a new capture stream.

| Application | Minimum | Reflowed at 720p | Settle | State after restore | Recommendation |
| --- | --- | --- | --- | --- | --- |
| Konsole | 176x150 | 480x257 | 21 ms | Same visible text | Reflow candidate |
| Dolphin | 173x150 | 480x257 | 20–21 ms | Unchanged pixels | Reflow candidate |
| Firefox | 500x120 | 500x267 | 20–41 ms | Same scroll offset and card | Reflow candidate |
| mpv | 20x20 | 480x257 | 81–123 ms | Same output, no dropped frames | Scale |
| Kate (Qt) | 296x287 | 537x287 | 20–21 ms | Unchanged pixels, cursor at 80:12 | Scale |
| GNOME Text Editor (GTK) | 360x200 | 480x257 | 21–81 ms | Unchanged pixels | Reflow candidate |
| cube, swarm, field | 20x20 | 480x257 | 41–103 ms | 60 fps after restore | Scale |
| KCalc | 250x341 | Refused | – | Unchanged | Scale |

- Konsole, Dolphin, Firefox and GNOME Text Editor show larger, more legible content when reflowed. See the [comparison](../../experiments/m3.3-results/screenshots/scale-vs-reflow.png).
- Firefox keeps the scroll offset in pixels while reflowed, so the preview shows a different part of the page. The original position returns on restore.
- Kate's toolbars take most of the reflowed window.
- Video and OpenGL content looks the same either way, so resizing only adds cost.
- KCalc did not accept the requested size while minimized and fell back to Scale.

These are recommendations. Scale remains the default for every application.

### Performance

Transition frame pacing, measured between composited frames over five minimize and restore cycles:

| Output | Mode | Minimize p50 / max | Restore p50 / max |
| --- | --- | --- | --- |
| 1280x720 | Scale | 16.7 / 17.6 ms | 16.7 / 17.4 ms |
| 1280x720 | Reflow | 16.7 / 17.7 ms | 16.7 / 18.2 ms |
| 1920x1080 | Scale | 16.7 / 17.4 ms | 16.7 / 17.8 ms |
| 1920x1080 | Reflow | 16.7 / 18.2 ms | 16.7 / 19.0 ms |

Resource use with a cube, a 720p video and an updating Konsole. CPU is the percentage of one core. Cycling minimizes and restores all three windows repeatedly.

| Output | Case | Session CPU | KWin | Shell | Captured frames/s | GPU memory |
| --- | --- | --- | --- | --- | --- | --- |
| 1280x720 | Minimized, M3.2 | 5.0% | 0.3% | 0.7% | 3.0 | 478 MiB |
| 1280x720 | Minimized, Scale | 4.7% | 0.5% | 0.7% | 3.0 | 477 MiB |
| 1280x720 | Minimized, Reflow | 5.3% | 0.3% | 1.0% | 3.0 | 467 MiB |
| 1280x720 | Cycling, M3.2 | 15.6% | 5.0% | 3.3% | 21.1 | 470 MiB |
| 1280x720 | Cycling, Scale | 17.0% | 5.1% | 3.7% | 21.7 | 479 MiB |
| 1280x720 | Cycling, Reflow | 26.5% | 8.4% | 7.1% | 56.4 | 474 MiB |
| 1920x1080 | Minimized, M3.2 | 5.0% | 0.3% | 0.8% | 3.0 | 497 MiB |
| 1920x1080 | Minimized, Scale | 4.0% | 0.3% | 0.7% | 3.0 | 497 MiB |
| 1920x1080 | Minimized, Reflow | 4.7% | 0.3% | 0.8% | 3.0 | 485 MiB |
| 1920x1080 | Cycling, M3.2 | 15.5% | 4.6% | 3.2% | 21.4 | 486 MiB |
| 1920x1080 | Cycling, Scale | 16.7% | 5.2% | 3.7% | 21.8 | 498 MiB |
| 1920x1080 | Cycling, Reflow | 24.3% | 6.9% | 6.7% | 48.2 | 494 MiB |

Scale costs about the same as M3.2. Reflow costs more while cycling, largely because the borrowed hover input leaves the preview in the recent-activity policy for five seconds. No sample created a new stream. GPU utilisation samples were erratic and are not compared. The M3.2 baseline ran without a minimize animation.

### Robustness

[presentation-test-1280x720.json](../../experiments/m3.3-results/presentation-test-1280x720.json) covers interrupted animations, rapid minimize and restore in both modes, closure during a transition and during a resize, and shell crashes while reflowed and in flight. It also covers capture exclusion, fullscreen suspension and simulated locking. `m32.py test` still passes its 60 checks.

### Limitations

- The handoff between the effect and the shell is timed, so a delayed shell could show a brief gap or overlap.
- Geometry control depends on a KWin script loaded over the session bus. A restricted compositor interface would be preferable.
- If an application closes while reflowed, it may save the smaller size.
- Restoring a reflowed window waits for the resize, typically 20–100 ms.
- Compatibility covers one scenario per application. Terminal programs that react to `SIGWINCH` and stateful web applications were not tested.
- The experiment has run on Ubuntu 26.04 with software rendering since M3.4.1 and has not been run on other GPUs.

### Recommended architecture

- Keep transitions in a small scripted KWin effect driven by published preview geometry.
- Keep Scale as the default and Reflow as an opt-in per window.
- Keep presentation policy in plain code beside the scheduler, and keep window geometry behind a narrow interface.
- Give the scheduler a dedicated short wake request for resizes, so that reflow does not inherit hover's recent-activity period.
- Keep the transform container around each capture view for M3.4.
