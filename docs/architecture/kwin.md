# Candidate B: KDE Plasma and KWin

**Historical candidate study.** The current production desktop is an independent Qt/QML shell on KWin without `plasmashell`. This note records the earlier Plasma-applet investigation and is not the current architecture decision.

KWin composites and manages windows. `plasmashell` hosts the desktop, panels and applets in a separate process. Black Swan would start as a QML Plasma applet in a floating panel and could grow into its own containments or a replacement `Plasma/Shell` package.

Researched on 29 December 2026. Verdicts follow the [legend in enlightenment.md](enlightenment.md#verdict-legend). Findings come from source, packaging and single nested runs of the shared [sandbox](../../tools/README.md) on KWin 6.8.4. The M3 applet in [`experiments/kwin`](../../experiments/kwin) is assessed in [live-previews.md](live-previews.md).

## Versions

| Component | Ubuntu 26.04 | Ubuntu 26.10 | Latest upstream checked |
| --- | --- | --- | --- |
| KWin | 6.6.7 (initial 6.6.4) | 6.7.5 | 6.8.4 |
| plasma-workspace and plasma-desktop | 6.6.7 | 6.7.5 | 6.8.4 |
| kpipewire, libplasma, libksysguard, xdg-desktop-portal-kde | 6.6.7 | 6.7.5 | 6.8.4 |
| layer-shell-qt | 6.6.4 | 6.7.5 | 6.8.4 |
| Qt 6 | 6.10.2 | 6.11.2 | 6.12.1 on the workstation |

These packages are in `universe`. KWin 6.6.7 requires Qt 6.10.0 and KDE Frameworks 6.22.0 or later. [Plasma 6.6](https://kde.org/announcements/plasma/6/6.6.0/) shipped in February 2026, 6.7 in June and [6.8](https://kde.org/announcements/plasma/6/6.8.0/) in October. Plasma 6.8 retired the X11 session and keeps XWayland; 26.04 still offers a separate `kwin-x11` package. Data are in [upstream.json](../../tools/inventory/upstream.json).

Differences between 26.04 and the workstation that matter here:

- Privileged Wayland interfaces need a `.desktop` file entry in 6.6 and 6.7. In 6.8 they are available to every unsandboxed client.
- `ScreencastingRequest.objectSerial` arrived after 6.6 and is present in 6.7.5. The M3 adapter uses `nodeId` to stay compatible with 26.04.

## Project health

- **Activity:** the latest 300 KWin commits span about five weeks from November 2026, and plasma-workspace's span about seven.
- **Concentration:** 48 KWin authors appear in that sample. Xaver Hugl wrote 102 and Vlad Zahorodnii 63, and 49 commits came from the translation script. plasma-workspace had 49 authors.
- **Governance:** KDE is a community project supported by [KDE e.V.](https://ev.kde.org/). Development happens publicly on [invent.kde.org](https://invent.kde.org/plasma/kwin).
- **Commercial backing:** KDE contributors have been employed or funded by companies such as Blue Systems, visible in source headers, and Valve's Steam Deck uses Plasma.
- **Cadence:** three feature releases a year, with only bug fixes arriving inside an Ubuntu LTS.

## Critical compatibility screening

Ubuntu 26.04 / KWin 6.6.7 on Wayland.

| Requirement | Verdict | Confidence | Evidence |
| --- | --- | --- | --- |
| OBS screen and window capture | Pass | High | [xdg-desktop-portal-kde](https://invent.kde.org/plasma/xdg-desktop-portal-kde/-/blob/v6.6.7/src/screencast.h) offers monitor, window and virtual sources, backed by [KWin screencast](https://invent.kde.org/plasma/kwin/-/tree/v6.6.7/src/plugins/screencast). |
| Hardware video playback | Pass | Medium | Decoding is player and driver based. `linux-dmabuf`, `wp_viewporter` and `wp_presentation` provide an accelerated presentation path. |
| NVIDIA support | Pass | Medium | 6.6.7 includes [`linux_drm_syncobj_v1`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/wayland/linux_drm_syncobj_v1.cpp). The workstation runs Plasma 6.8.4 on an RTX 3080. 26.04 drivers are 580, 595 and 610. |
| AMD support | Pass | Medium | Mesa is KWin's primary development target. 26.04 ships Mesa 26.2.4. Not tested on AMD here. |
| Steam and Proton | Pass | Medium | XWayland, pointer constraints, relative pointer, tearing control, VRR policy and direct scanout are present in [6.6.7](https://invent.kde.org/plasma/kwin/-/tree/v6.6.7/src/wayland). |
| Blender GPU rendering | Pass | Medium | Compute backends are independent of the compositor, and accelerated clients are supported. See [workloads.md](workloads.md). |
| Clipboard and drag and drop | Pass | Medium | Core data device, primary selection, `ext-data-control` and `xdg_toplevel_drag_v1` are implemented in 6.6.7. |
| Screen sharing | Pass | High | The same ScreenCast portal. Real-world reliability per application is untested. |
| Responsiveness under GPU saturation | Unknown | Low | KWin requests a high-priority EGL context in [eglcontext.cpp](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/opengl/eglcontext.cpp). Effect under load needs measurement. |
| Persistent window previews | Pass | Medium | Observed live in M3 on 6.8.4. The adapter's APIs exist in 6.6.7, which has not been run. |

## Wayland protocol coverage

The [6.8.4 inventory](../../tools/inventory/kwin.json) lists 67 globals. The [6.6.7 source tree](https://invent.kde.org/plasma/kwin/-/tree/v6.6.7/src/wayland) already contains the ones this study depends on:

- Shell: `org_kde_plasma_window_management`, `org_kde_plasma_virtual_desktop_management`, `zwlr_layer_shell_v1`, `zkde_screencast_unstable_v1`.
- Gaming and display: `wp_linux_drm_syncobj_v1`, `wp_tearing_control_v1`, `wp_fifo_v1`, `wp_presentation`, pointer constraints, relative pointer, pointer warp, fractional scaling and colour management.
- Production and integration: `zwp_tablet_v2`, shortcuts inhibit, `xdg_activation_v1`, `xdg_toplevel_icon_v1`, text input v3.

KWin does not implement `wlr-foreign-toplevel-management`, `wlr-screencopy` or `ext-image-copy-capture`. Third-party shells built on those protocols cannot manage or capture KWin windows without KWin-specific code.

## Live window previews

Plasma's own task manager shows previews with [PipeWireThumbnail.qml](https://invent.kde.org/plasma/plasma-desktop/-/blob/v6.6.7/applets/taskmanager/qml/PipeWireThumbnail.qml):

```qml
PipeWire.PipeWireSourceItem {
    nodeId: waylandItem.nodeId
    TaskManager.ScreencastingRequest {
        id: waylandItem
        uuid: thumbnailSourceItem.winId
    }
}
```

[`ScreencastingRequest`](https://invent.kde.org/plasma/plasma-workspace/-/blob/v6.6.7/libtaskmanager/screencastingrequest.h) asks KWin for a window stream, and [`PipeWireSourceItem`](https://invent.kde.org/plasma/kpipewire/-/blob/v6.6.7/src/pipewiresourceitem.h) displays it. The M3 [`KWinPreview`](../../src/platform/kwin/qml/BlackSwan/KWinPreview.qml) uses these types and received DMA-BUF frames. The preview mode is **live captured stream**. When a window has just appeared, KWin can briefly fail with "Could not find window id", so the adapter retries the request.

### How KWin produces the stream

[`WindowScreenCastSource`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/windowscreencastsource.cpp) in 6.6.7:

- Renders the window and its popups into a separate buffer at the window's full physical resolution, redrawing the entire area each frame.
- Emits frames when the window is damaged, so idle windows should not generate a continuous stream.
- Calls `refOffscreenRendering`. [`WindowItem`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/scene/windowitem.cpp) then keeps the window unsuspended, and [`Window::maybeSendFrameCallback`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/window.cpp) sends frame callbacks at the display refresh rate whenever it is hidden.

M3 confirmed that minimized, off-desktop and obscured windows remain live while a stream is active. Without a stream, the sandbox probe ran at 60 fps when visible or covered and at 0 fps when minimized or on another desktop.

### Cost and throttling

Each preview keeps its window rendering and copies full-size frames. M3 measured this cost up to 20 windows; see [live-previews.md](live-previews.md#performance).

| Control | Availability in 6.6.7 |
| --- | --- |
| Pause a stream | Hiding `PipeWireSourceItem` deactivates its stream, which releases offscreen rendering. The item also drops `ready`, so a cached-frame fallback must be built separately. |
| Limit frame rate | [KWin honours PipeWire `maxFramerate`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/screencaststream.cpp). [kpipewire's C++ stream](https://invent.kde.org/plasma/kpipewire/-/blob/v6.6.7/src/pipewiresourcestream.h) has `setMaxFramerate`, but the QML item does not expose it. The hidden client still receives callbacks at the display rate. |
| Reduced resolution | No request in the 6.6.7 protocol. KPipeWire 6.8.4 has `setRequestedSize`, but a window stream still arrived at full size in M3. Scaling happens in the shell after capture. |
| Suspend under fullscreen | Black Swan can destroy or hide streams. The taskbar's own visibility behind a fullscreen window may already do this. |

A compositor-side `KWin.WindowThumbnail` item exists for KWin tab boxes and QML effects. It only works inside KWin and has the same offscreen-rendering behaviour. [rendering.md](rendering.md) traces this and other compositor-native paths and records the M3.1 measurements.

### Privacy

- Through 6.7, [`allowInterface`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/wayland_server.cpp) grants `zkde_screencast_unstable_v1` and `org_kde_plasma_window_management` only when the client's executable matches a `.desktop` file with `X-KDE-Wayland-Interfaces`. Plasmashell and `plasmawindowed` already have those entries, so a Plasma applet inherits them.
- In 6.8.4 the interfaces are open to all unsandboxed clients and refused to sandboxed ones, so any unsandboxed process can capture windows.
- `excludeFromCapture` hides a window from output captures through [`filteredsceneview.cpp`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/filteredsceneview.cpp). The per-window stream path in [screencastmanager.cpp](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/screencastmanager.cpp) does not check it. The M3 adapter honours `IsExcludedFromCapture` from `TasksModel` and releases the stream.
- While the screen is locked, windows are hidden, but an active stream keeps them unsuspended. Previews are not visible behind the lock screen. Black Swan should still stop streams on lock to save work.

## Customisation without a fork

| Layer | Mechanism | Assessment |
| --- | --- | --- |
| Layout | Layout templates and JavaScript, `plasma-org.kde.plasma.desktop-appletsrc` | Supported. Can remove Plasma's default panels and place one floating Black Swan panel. |
| Taskbar | `Plasma/Applet` QML package in a panel | Supported. Stock panels support a floating appearance. |
| Desktop surface | Custom containment package | Supported. Replaces the desktop containment. |
| Whole shell | `Plasma/Shell` package loaded with `plasmashell --shell-plugin` | Supported. [Plasma Nano](https://invent.kde.org/plasma/plasma-nano) and [Plasma Mobile](https://invent.kde.org/plasma/plasma-mobile) demonstrate it. Still depends on `plasmashell` internals. |
| Appearance | Look-and-feel packages and desktop themes | Supported. |
| Window behaviour | JavaScript KWin scripts and scripted effects | Supported. |
| Deeper compositing | Compiled KWin effects | [effect.h](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/effect/effect.h) gives no binary compatibility. Avoid. Candidate upstream changes are listed in [rendering.md](rendering.md#upstream-kwin-changes). |

A complete Cygnet experience appears reachable by replacing panels, the desktop containment and possibly the shell package. The risk is how much of Plasma's default behaviour leaks through: panel editing, the activities UI, notifications and settings modules. Keeping stock notification, tray and settings services is the cheapest choice.

## APIs

| API | Access | Notes |
| --- | --- | --- |
| [`TasksModel`](https://invent.kde.org/plasma/plasma-workspace/-/blob/v6.6.7/libtaskmanager/tasksmodel.h) | `org.kde.taskmanager` QML, `libtaskmanager6` | Window list, app id, icons, PIDs, virtual desktops, grouping, `requestActivate`, `requestToggleMinimized`, `requestClose`, `requestNewInstance`. Tied to the Plasma release. |
| [`zkde_screencast_unstable_v1`](https://invent.kde.org/plasma/plasma-wayland-protocols/-/blob/v1.20.0/src/protocols/zkde-screencast-unstable-v1.xml) | Private protocol | Described as an implementation detail that may change incompatibly. `org.kde.taskmanager` wraps it. |
| `org_kde_plasma_window_management` | Plasma-private protocol | Consumed by `TasksModel`. |
| `org.kde.pipewire` | kpipewire QML | `PipeWireSourceItem` lacks rate control. |
| `org.kde.plasma.private.mpris` | Private module | Usable for a prototype. Replace before shipping. |
| `org.kde.plasma.workspace.dbus` | QML D-Bus access in plasma-workspace | Candidate replacement path for MPRIS and other D-Bus adapters. |
| `org.kde.ksysguard.sensors` and `process` | libksysguard QML | Resource monitoring for Services. |
| `org.kde.milou` | KRunner results model | Candidate for Services search. |
| `org.kde.plasma.private.systemtray`, `kicker` | Private modules | Reuse the existing tray applet rather than its internals. |
| KWin scripting and D-Bus | Documented scripting interface | Workspace switching and window queries. |

QML modules from Plasma are stable enough to build against one release. They are not a long-term ABI promise across Plasma feature releases, so each new Ubuntu base needs a compatibility check.

## Cygnet coverage

| Feature | Classification |
| --- | --- |
| Stacking windows, workspaces, multiple displays, fullscreen handling | Provided upstream |
| Minimal desktop and single floating taskbar | Configuration of panels and containment |
| Live previews | Black Swan applet over private KWin protocol, through Plasma's wrapper |
| Preview rate limiting | Black Swan C++ helper or an upstream change to expose `setMaxFramerate` in QML |
| Scaled capture or reduced hidden-client refresh | Upstream modification |
| Activation, minimize, close, multiple windows | Provided by `TasksModel` |
| Context menu and hover controls | Black Swan applet |
| System tray | Provided by the existing system tray applet |
| MPRIS | Private Plasma module for prototyping; Black Swan adapter for production |
| Services | Black Swan work using libksysguard, KRunner and settings integration |
| Notifications, polkit, lock screen, shortcuts, portals | Provided upstream |
| Declarative configuration | Black Swan layer. KConfig files are readable INI, but layout and state are spread across several files |
| Inspectable desktop | QML sources can be shipped uncompiled |

## Application and hardware compatibility

Plasma is a mainstream desktop with broad protocol coverage and a full portal set: ScreenCast, Screenshot, RemoteDesktop, GlobalShortcuts, InputCapture and Clipboard. KWin supports per-output VRR, HDR and ICC profiles, fractional scaling and tablets. NVIDIA and AMD are both supported through the standard Linux graphics stack.

Plasma pulls in a sizeable set of KDE services. Its idle footprint on the AMD A9 laptop has not been measured.

## Licensing and redistribution

KWin is mostly GPL-2.0-or-later with LGPL components. Plasma libraries are largely LGPL-2.0-or-later or GPL-2.0-or-later, and individual files vary. SPDX headers should be checked before copying code such as `PipeWireThumbnail.qml` (LGPL-2.0-or-later). Qt is LGPL-3.0 or GPL. KDE trademarks should not be used to imply endorsement of a modified desktop.

## Maintenance and fork risk

- An applet-only taskbar has low fork risk and modest maintenance.
- A custom `Plasma/Shell` package increases exposure to plasmashell internals.
- Preview cost controls that require KWin changes should be proposed upstream first.
- Complexity estimate: low for the M3 experiment, moderate for a Cygnet taskbar and Services within Plasma.

## References

- [taskmanager applet](https://invent.kde.org/plasma/plasma-desktop/-/tree/v6.6.7/applets/taskmanager) for the reference preview and task behaviour.
- [Plasma Nano](https://invent.kde.org/plasma/plasma-nano) for a minimal shell package.
- KWin's tab box and overview effects for in-compositor thumbnails.
- Kauai was listed as a possible reference in the plan and was not examined.

## Open questions

1. Does the M3 adapter behave the same on Plasma 6.6.7 in Ubuntu 26.04?
2. What combination of rate limiting and suspension is acceptable for hidden previews?
3. How far can layout templates and a custom containment go before a replacement shell package is needed?
