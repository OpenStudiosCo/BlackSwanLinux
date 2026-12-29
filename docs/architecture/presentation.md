# Presentation architecture

A presentation is one on-screen instance of an object from the [object model](object-model.md). This document describes how presentations are configured, how they move and how they respond to size. Rendering cost and technology are in [rendering.md](rendering.md).

Most of this is design for later experiments. M3 and M3.1 implemented flat, scaled, continuously updated previews. M3.2 added an experimental scheduler and capture eligibility, described in [scheduling.md](scheduling.md).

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

Motion between a window and its taskbar presentation belongs to the compositor, because the window itself moves there. KWin's [squash effect](https://invent.kde.org/plasma/kwin/-/tree/v6.6.7/src/plugins/squash) animates towards `Window::iconGeometry`, which a shell publishes with `TasksModel.requestPublishDelegateGeometry`. A Black Swan transition can build on that as a scripted KWin effect.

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

- Responsive application presentation and spatial, perspective window stacking.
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
| M3.3 Responsive presentation | Which applications tolerate temporary logical resizing? | For each application: accepted size against `minSize`, restore accuracy, layout after restore, CPU and settle time; fallbacks for maximised, fullscreen and fixed-size windows |
| M3.4 Spatial presentation | Can Qt Quick produce the stack? | Three live windows move between tilted and flat, reverse mid-way from the current position, accept correct clicks, support springs and reduced motion; overhead recorded |
| M3.5 Implementation language | What should the production core use? | A recorded choice covering boundaries, build and 26.04 packaging |
| M4 Application and service integration | How do icons, grouping and one capability work together? | Defined when M4 starts |

Ubuntu 26.04 parity is planned after M3.2, followed by native workload and A9 measurements.
