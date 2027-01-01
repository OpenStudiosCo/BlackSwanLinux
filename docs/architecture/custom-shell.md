# Candidate C: Independent desktop shell

**Historical candidate study, later selected.** The production desktop is now the Qt/QML shell on KWin. This note records the original C investigation. Current behaviour is in [specification.md](../specification.md) and [desktop-capabilities.md](desktop-capabilities.md).

An independent shell would own the wallpaper, taskbar and Services as a client of an existing compositor. Black Swan would write the shell and leave window management and compositing to upstream.

Researched on 29 December 2026. Verdicts follow the [legend in enlightenment.md](enlightenment.md#verdict-legend). Package and activity data are in [upstream.json](../../tools/inventory/upstream.json).

## Selection

**C1, a Qt 6 shell on KWin without `plasmashell`, is the route for the full C experiment.** It is the only route whose stacking behaviour, window management and live preview path all exist in Ubuntu 26.04 packages. It reuses the preview code from candidate B and needs no new host packages.

**C2 on labwc 0.20 is an optional spike.** C1 inherits every KWin risk, so one small check of the standard `ext-image-copy-capture-v1` path on a non-KDE stacking compositor is worth having. It needs approval because labwc is not installed on the workstation and 0.20 is not in 26.04.

This note records the candidate C study. The production desktop is now the Qt/QML shell on KWin described in [specification.md](../specification.md) and [desktop-capabilities.md](desktop-capabilities.md).

## Scope of the engineering

| Level | What Black Swan would own | Example here |
| --- | --- | --- |
| Shell component | One surface or service | A taskbar window on KWin |
| Full shell | Desktop, bars, launcher, tray, notifications, lock and session services | C1, C2 or C4 taken to completion |
| Compositor extension | A plugin that runs inside the compositor | C3 Wayfire plugin, or a compiled KWin effect |
| Compositor fork | A modified copy and its rebases | Carrying a patched labwc to link capture and management handles |
| New compositor | Display, input and window management from scratch | Excluded unless every other route fails |

The target is a shell component first and a full shell only where reuse falls short.

## Routes considered

| Route | Ubuntu 26.04 | Preview source | Window model | Outcome |
| --- | --- | --- | --- | --- |
| C1 KWin + Qt 6 + layer-shell-qt | KWin 6.6.7 | `zkde_screencast` via `org.kde.taskmanager` | Stacking | Full experiment |
| C2 labwc | 0.9.3; needs 0.20 | `ext-image-copy-capture-v1` (0.20+) | Stacking | Optional spike |
| C3 Wayfire | 0.10.0 | Native plugin | Stacking | Set aside |
| C4 Hyprland + Quickshell | Hyprland 0.53.3; no Quickshell | `hyprland-toplevel-export-v1` | Tiling first, no minimize | Prototyping sandbox only |

## C1: Qt 6 shell on KWin

A standalone Qt Quick process uses [`layer-shell-qt`](https://invent.kde.org/plasma/layer-shell-qt/-/blob/v6.6.4/README.md) for its surface and the same `org.kde.taskmanager` and `org.kde.pipewire` types as [candidate B](kwin.md). KWin's [README](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/README.md) says it is not a standalone compositor and provides no shell functionality, so this is an unusual but workable arrangement. [LXQt](https://github.com/lxqt/lxqt-wayland-session) runs on `kwin_wayland` with a dedicated [KWin backend](https://github.com/lxqt/lxqt-panel/tree/master/panel/backends/wayland/kwin_wayland).

The M3 [standalone shell](../../experiments/custom-shell/Shell.qml) hosts the shared taskbar on a layer-shell surface and showed the same live preview behaviour as B on 6.8.4. Findings are in [live-previews.md](live-previews.md#standalone-shell-integration).

On 6.6 and 6.7 the shell's executable must be referenced by an installed `.desktop` file declaring `X-KDE-Wayland-Interfaces=org_kde_plasma_window_management,zkde_screencast_unstable_v1`. The generic `qml6` runtime is a poor identity for that. The M3 shell uses a dedicated [launcher binary](../../src/shell/main.cpp) with that [.desktop entry](../../src/shell/com.openstudiosco.blackswan.shell.desktop). The 6.6 permission check itself has not been run.

C1 still depends on `plasma-workspace` for `libtaskmanager`, kpipewire and several KDE services. The saving over B is control of the shell process and the absence of `plasmashell`. M3 resource comparisons are in [live-previews.md](live-previews.md#performance).

### Screening

Compatibility verdicts equal those of [KWin 6.6.7](kwin.md#critical-compatibility-screening), because the compositor and portal are unchanged.

| Requirement | Verdict | Confidence | Evidence |
| --- | --- | --- | --- |
| OBS screen and window capture | Pass | Medium | xdg-desktop-portal-kde is a separate daemon. It must be started with a suitable `XDG_CURRENT_DESKTOP` and portal configuration. |
| Hardware video playback | Pass | Medium | Same as B. |
| NVIDIA support | Pass | Medium | Same as B. |
| AMD support | Pass | Medium | Same as B. |
| Steam and Proton | Pass | Medium | Same as B. |
| Blender GPU rendering | Pass | Medium | Same as B. |
| Clipboard and drag and drop | Pass | Medium | Same as B. Clipboard history would need a replacement for Klipper. |
| Screen sharing | Pass | Medium | Same portal as OBS capture. |
| Responsiveness under GPU saturation | Unknown | Low | Unmeasured. |
| Persistent window previews | Pass | Medium | Same result as B in M3. |

### Session services

| Service | Without `plasmashell` |
| --- | --- |
| Lock screen and global shortcuts | Inside KWin through `kscreenlocker` and `kglobalacceld`. `kglobalaccel` was present in M3; the sandbox disables the lock screen |
| Portals | Separate `xdg-desktop-portal-kde`, which answered in M3 |
| Polkit agent, power management, kded | Separate Plasma daemons that can be started independently |
| Display configuration | `kde_output_management_v2`, usable through kscreen |
| Notifications | Provided by `plasmashell`. Use a standalone daemon such as mako or a Black Swan server |
| System tray and clipboard history | Production Black Swan hosts StatusNotifier items without plasmashell. Clipboard history is still absent |
| Session startup and crash recovery | Black Swan session entry and a supervisor such as a systemd user unit for the shell |
| Settings and quick controls | Reuse KDE settings modules or build Black Swan views |

## C2: labwc

[labwc](https://github.com/labwc/labwc) is a wlroots stacking compositor inspired by Openbox. It leaves panels, wallpaper and other shell parts to clients and accepts no control channel besides Wayland protocols.

- **Versions:** 26.04 has 0.9.3 on wlroots 0.19.2. 26.10 has 0.20.1 on wlroots 0.20.2. Upstream 0.20.0 shipped in May 2026 and 0.20.3 in October.
- **Health:** 300 commits since January 2026 from 50 authors. The top contributor, Johan Malm, wrote 84. No commercial sponsor was identified.
- **Configuration:** Openbox-style XML in `rc.xml`, which is readable and versionable.

### Previews

From 0.20, labwc offers [`ext_foreign_toplevel_image_capture_source_manager_v1`](https://github.com/labwc/labwc/blob/0.20.3/src/server.c). Each window has a separate capture scene. wlroots 0.20's [scene capture source](https://gitlab.freedesktop.org/wlroots/wlroots/-/blob/0.20.2/types/ext_image_capture_source_v1/scene.c) renders on damage and sends frame callbacks to that scene, so minimized windows may keep updating while captured. This needs confirming. Because the client requests each frame, the shell can set its own rate, although frames are still full window size.

labwc 0.9.3 only captures outputs.

The largest design obstacle is identity. Capture works on `ext-foreign-toplevel-list-v1` handles, while activation and minimize work on `wlr-foreign-toplevel-management-v1` handles. [No protocol links the two](https://github.com/duxlabs-dev/dux-qt-runtime/blob/HEAD/src/wayland/toplevel/ext_qml.hpp), and labwc deliberately offers no IPC that could. Two windows with the same app id and title would be ambiguous. A reliable fix needs a compositor or protocol change.

Quickshell 0.3.2 cannot consume this capture source for windows. Options are a Black Swan capture client or the [dux-qt-runtime](https://github.com/duxlabs-dev/dux-qt-runtime) fork of Quickshell, which has one.

**Privacy.** labwc hides privileged protocols from sandboxed clients, and capture is available to other clients. `privilegedInterfaces` in `rc.xml` controls which privileged protocols are offered at all.

### Screening

| Requirement | 0.9.3 (26.04) | 0.20.x | Confidence | Evidence |
| --- | --- | --- | --- | --- |
| OBS screen and window capture | Fail | Pass | Medium | [portal-wlr 0.8.1](https://github.com/emersion/xdg-desktop-portal-wlr/blob/v0.8.1/src/screencast/wlr_screencast.c) adds window sources only when the toplevel capture protocol exists. 0.9.3 offers screens only. |
| Hardware video playback | Pass | Pass | Medium | `linux-dmabuf`, `viewporter` and `presentation` in both. |
| NVIDIA support | Unknown | Unknown | Low | Explicit sync is implemented. NVIDIA behaviour with wlroots 0.19 and 0.20 was not verified. |
| AMD support | Pass | Pass | Medium | Mesa is the usual wlroots target. |
| Steam and Proton | Pass | Pass | Low | XWayland, pointer constraints, relative pointer and tearing control exist. Untested. |
| Blender GPU rendering | Pass | Pass | Low | Compute is compositor independent. |
| Clipboard and drag and drop | Pass | Pass | Medium | Data device, primary selection and data control. |
| Screen sharing | Pass | Pass | Medium | Screen sharing of an output works through portal-wlr. Only 0.20 adds windows. |
| Responsiveness under GPU saturation | Unknown | Unknown | Low | Unmeasured. |
| Persistent window previews | Fail | Unknown | Medium | No per-window capture in 0.9.3. 0.20 has capture but no handle mapping. |

portal-wlr implements only Screenshot and ScreenCast, so RemoteDesktop and GlobalShortcuts portals are absent. labwc 0.20 adds colour management. Its window manipulation has no animations by design.

**Licence.** labwc is GPL-2.0-only. A separate shell client stays independent, but labwc code cannot be combined into GPL-3.0 code.

**Maintenance.** Using C2 on 26.04 means building and carrying labwc 0.20 and wlroots 0.20. A later Ubuntu base would remove that. The handle mapping problem creates a moderate fork risk.

## C3: Wayfire

[Wayfire](https://github.com/WayfireWM/wayfire) is an extensible wlroots compositor built from plugins.

- **Versions:** 26.04 has 0.10.0. Upstream 0.11 requires wlroots 0.20. Wayfire and wf-shell are absent from Ubuntu 26.10 and 27.04 and from Debian testing.
- **Health:** 300 commits since July 2025, 168 of them from Ilia Bozhinov. No commercial sponsor was identified.
- **Extension:** C++ plugins loaded in process, checked against [`WAYFIRE_API_ABI_VERSION`](https://github.com/WayfireWM/wayfire/blob/v0.10.0/src/core/plugin-loader.cpp), plus an [IPC plugin](https://github.com/WayfireWM/wayfire/tree/v0.10.0/plugins/ipc).
- **Previews:** neither 0.10 nor 0.11 offers per-window capture. A plugin could mirror views inside the compositor, following the [scale plugin](https://github.com/WayfireWM/wayfire/blob/v0.10.0/plugins/scale/scale.cpp), which re-enables minimized views. Combining in-compositor drawing with an out-of-process shell is awkward.

| Requirement | Verdict | Confidence | Evidence |
| --- | --- | --- | --- |
| OBS screen and window capture | Fail | Medium | Output-only capture in both [0.10](https://github.com/WayfireWM/wayfire/blob/v0.10.0/src/core/core.cpp) and 0.11. |
| Hardware video playback | Pass | Medium | DMA-BUF, viewporter and presentation. |
| NVIDIA support | Unknown | Low | 0.10 has no explicit sync. 0.11 adds it. |
| AMD support | Pass | Medium | wlroots and Mesa. |
| Steam and Proton | Pass | Low | XWayland and pointer constraints. Untested. |
| Blender GPU rendering | Pass | Low | Compute is compositor independent. |
| Clipboard and drag and drop | Pass | Medium | Data device and primary selection. |
| Screen sharing | Pass | Medium | Output capture through portal-wlr. |
| Responsiveness under GPU saturation | Unknown | Low | Unmeasured. |
| Persistent window previews | Unknown | Low | Requires a Black Swan compositor plugin. |

Wayfire is MIT licensed. Losing its place in later Ubuntu releases and needing an in-compositor plugin are decisive against it for now.

## C4: Hyprland and Quickshell

[Hyprland](https://github.com/hyprwm/Hyprland) is a dynamic tiling compositor. [Quickshell](https://quickshell.outfoxxed.me) is a Qt Quick shell toolkit.

- **Versions:** 26.04 has Hyprland 0.53.3 and xdg-desktop-portal-hyprland 1.3.11. Upstream is 0.57.2. Quickshell is absent from 26.04, 0.3.0 in 26.10, and 0.3.2 upstream.
- **Health:** Hyprland's latest 300 commits span three weeks, 244 by vaxry. Quickshell's latest master commit was in October 2026, and outfoxxed wrote 225 of the latest 300. Both depend heavily on one maintainer. Downstream, dux-qt-runtime carries many unmerged Quickshell pull requests.
- **Previews:** [`ScreencopyView`](https://github.com/quickshell-mirror/quickshell/blob/v0.3.2/src/wayland/screencopy/view.hpp) captures windows only through `hyprland-toplevel-export-v1`, which uses the same handle as window management. It supports live mode or single-frame capture, which makes rate limiting easy. The client drives each frame.
- **Window model:** minimize requests are [forwarded as IPC events](https://github.com/hyprwm/Hyprland/blob/v0.53.3/src/protocols/ForeignToplevelWlr.cpp) rather than acted on. In the nested 0.57.2 sandbox the probe kept running at 60 fps after requesting minimize.
- **Quickshell limits:** it [relies on private Qt APIs](https://github.com/quickshell-mirror/quickshell/blob/v0.3.2/BUILD.md) and must be rebuilt for each Qt release. Its configuration is QML that can run arbitrary code. It is LGPL-3.0.

| Requirement | Verdict | Confidence | Evidence |
| --- | --- | --- | --- |
| OBS screen and window capture | Pass | Medium | [portal-hyprland 1.3.11](https://github.com/hyprwm/xdg-desktop-portal-hyprland/blob/v1.3.11/src/portals/Screencopy.cpp) offers monitor and window sources. |
| Hardware video playback | Pass | Medium | DMA-BUF, viewporter and presentation in 0.53.3. |
| NVIDIA support | Unknown | Low | Explicit sync exists in 0.53.3. Reliability on NVIDIA is not verified here. |
| AMD support | Pass | Medium | Mesa-based path. |
| Steam and Proton | Pass | Low | XWayland, tearing control and pointer constraints. Untested. |
| Blender GPU rendering | Pass | Low | Compute is compositor independent. |
| Clipboard and drag and drop | Pass | Medium | Data device, primary selection and data control. |
| Screen sharing | Pass | Medium | Same portal as OBS. |
| Responsiveness under GPU saturation | Unknown | Low | Unmeasured. |
| Persistent window previews | Unknown | Medium | Mechanism is ready in Quickshell. Minimized previews have no natural source. |

C4 is useful for trying taskbar behaviour quickly on the workstation. Its tiling model, missing minimize, fast-moving internals and the absent Quickshell package make it unsuitable as the foundation. Hyprland is BSD-3-Clause. Independence from the Omarchy ecosystem is another reason to keep distance.

## Screened-out compositors

None of these is carried forward.

| Project | Ubuntu 26.04 | Reason |
| --- | --- | --- |
| COSMIC (Smithay) | Absent in 26.04, 26.10 and 27.04 | System76's desktop. [`cosmic-comp`](https://github.com/pop-os/cosmic-comp/blob/epoch-1.12.0/src/state.rs) supports toplevel capture, layer shell and its own toplevel protocols. Black Swan would have to package and track the compositor itself. |
| niri (Smithay) | Absent | Scrolling layout. [Inventory](../../tools/inventory/niri.json) shows no per-window capture protocol. Mostly one maintainer. |
| Sway (wlroots) | 1.11 | Tiling. Per-window capture arrived with 1.12 and has the same handle-mapping issue as C2. |
| GNOME Shell and Mutter | 50.1 in `main` | In-shell clones can show live windows, but extensions run inside gnome-shell and must follow each GNOME release. Mutter 51 exposes no layer shell, so an independent shell cannot dock on it. |
| Mir | 2.25.2 in `main` | Canonical's compositor toolkit. [Extensions](https://github.com/canonical/mir/blob/v2.25.2/src/miral/wayland_extensions.cpp) cover layer shell but only output capture, and using it means building a shell or a Mir-based compositor. |
| Weston | 14.0.2 | Reference compositor, mainly useful as a nested or headless test host. |
| river, Miracle WM | Absent | Not packaged in 26.04. |

Screening these fully against the ten requirements would not change the outcome, because each fails either availability or the preview and shell model.

## Toolkit choices

| Toolkit | Assessment |
| --- | --- |
| Qt 6 and QML with layer-shell-qt | Packaged in 26.04. Declarative UI and direct access to KWin's QML libraries. Needs Black Swan or reused services. Preferred for C1. |
| Quickshell | Rich ready-made services for tray, MPRIS, notifications, polkit, PipeWire and PAM. Not in 26.04, uses private Qt APIs, and its window management speaks `wlr-foreign-toplevel-management`, which KWin lacks. |
| EFL | No layer-shell support found in the installed `ecore_wl2` client library. Unsuitable as a standalone Wayland shell toolkit. |
| GTK with gtk4-layer-shell | gtk4-layer-shell 1.3.0 is in 26.04. Adds a second toolkit without a preview path for KWin. |
| Astal | Service libraries for custom shells. Not packaged in 26.04. |

## References

- **[LXQt Wayland](https://lxqt-project.org/wiki/Wayland-Session):** a Qt desktop that runs on `kwin_wayland`, labwc and others through backend modules. LXQt panel 2.3.2 and lxqt-wayland-session 0.3.1 are in 26.04.
- **[Dux Shell](https://github.com/duxlabs-dev/dux-shell):** QML interface over a separate Go backend. That split matches the out-of-process adapter idea for Services. Its dux-qt-runtime fork shows the cost of depending on an upstream that moves slowly.
- **[Noctalia](https://github.com/noctalia-dev/noctalia):** a native Wayland shell configured with TOML, hot reload and GUI overrides. A useful model for configuration and for deciding shell scope.
- **[Waybar](https://github.com/Alexays/Waybar) and [wf-shell](https://github.com/WayfireWM/wf-shell):** small modular panels for the wlroots protocol family.

## Services every independent shell must provide

Unless inherited from upstream, a complete C route needs a wallpaper surface, taskbar, launcher, StatusNotifier tray, notifications, polkit agent, lock screen and idle handling, portal routing, clipboard persistence, display and input configuration, power handling, shortcuts, accessibility, session startup and shell crash recovery. For C1 many of these remain KDE components. For C2, C3 and C4 nearly all must be assembled from separate projects.

## Cygnet coverage for C1

| Feature | Classification |
| --- | --- |
| Stacking windows, workspaces, multiple displays | Provided by KWin |
| Floating taskbar and wallpaper | Black Swan shell surfaces over layer-shell |
| Live previews | Private KWin protocol through Plasma's wrapper |
| Window actions | Provided by `TasksModel` |
| Tray, notifications, quick settings | Black Swan hosts StatusNotifier and quick settings. Nested network and power stay unavailable |
| Services | Production Services manager: Overview, Programs, Settings, Appearance, Performance, System units, Startup, Users and Details |
| Declarative configuration | Black Swan owns its own file. KWin settings remain KConfig |
| Session integration | Black Swan session entry and units |

## Maintenance and complexity

- C1: low complexity for M3 if B's preview code is shared. Moderate to high for a full shell. Ties Black Swan to KWin's private protocols and to `plasma-workspace` libraries.
- C2: moderate complexity and a possible fork. More attractive on a later Ubuntu release if handle mapping is solved.
- C3: high complexity from the compositor plugin and uncertain packaging.
- C4: low complexity to prototype, high long-term churn.

## Next experiments

M3.2 adds capture lifecycle management and preview scheduling to C1 in [ScheduledShell.qml](../../src/shell/ScheduledShell.qml). See [scheduling.md](scheduling.md).

M3.2.4 added a Services launcher. PresentationShell now opens the Services manager directly, and M3.7 discovers applications through KService behind `ApplicationCatalogue`.

M3.3 to M3.4.1 develop C1 as [PresentationShell.qml](../../src/shell/PresentationShell.qml), which is now the desktop started by the [Ubuntu session](../development/ubuntu-26.04.md#black-swan-session). It combines [presentation](presentation.md), [framework integration](framework-integration.md) and [KDE theming](theming.md). Its behaviour is recorded in the [desktop specification](../specification.md). `ScheduledShell.qml` is kept as a historical reference.

M3.4.2 stabilises that shell and documents its platform boundaries in [platform-independence.md](platform-independence.md). M3.5 adds the system tray and quick settings described in [tray.md](tray.md).

1. **C1 after M3:** run the same shell on Ubuntu 26.04 to confirm the 6.6 interface permission check.
2. **Optional C2 spike:** capture one labwc 0.20 window with `ext-image-copy-capture-v1` while visible and minimized, using dux-qt-runtime or a minimal client. Record whether frames keep arriving. Hyprland 0.57.2 also exposes this protocol and can be used to debug the client, but only labwc shows labwc's behaviour.
