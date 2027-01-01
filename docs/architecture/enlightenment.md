# Candidate A: Enlightenment

**Historical candidate study.** Enlightenment is paused. The current production desktop is an independent Qt/QML shell on KWin. This note remains a research record.

Enlightenment is a complete stacking desktop that runs window management, compositing and shell components in one process. Black Swan would be a native C module inside that process, reusing its in-compositor window mirrors.

Researched on 29 December 2026. Screening findings come from source, packaging and nested runs of the shared [sandbox](../../tools/README.md). The M3 preview module in [`experiments/enlightenment`](../../experiments/enlightenment) was run on 0.28.0; results are in [live-previews.md](live-previews.md).

## Verdict legend

Used in all three candidate documents.

- **Pass:** the required mechanism exists in that version and upstream evidence supports it. This is a screening verdict and still needs native confirmation.
- **Fail:** the mechanism is absent, or upstream explicitly advises against the configuration.
- **Unknown:** the mechanism is incomplete in the evidence, or only measurement can decide.
- **Confidence:** high for direct source or observed behaviour, medium for indirect or partial evidence, low for inference.

## Versions

| Release | Date | Ubuntu | EFL |
| --- | --- | --- | --- |
| 0.27.1 | March 2025 | 26.04 and 26.10 (`e17`, universe) | 0.27.1 needs 1.28.0; 26.04 ships 1.28.1 |
| 0.28.0 | October 2026 | 27.04 development; installed on the workstation | 0.28.0 needs 1.29.0 |
| master `51e52699` (0.28.99) | Unreleased, 23 December 2026 | None | Needs unreleased EFL 1.29.99 or later |

Ubuntu 26.04 ships `enlightenment`, `enlightenment-data` and `enlightenment-dev`. The binary package includes the Wayland backends `wl_drm`, `wl_wl` and `wl_buffer`, `xwayland`, and the modules `tasks`, `ibox`, `music-control`, `everything`, `procstats`, `systray`, `notification`, `polkit` and `msgbus`. Releases arrive about yearly or slower, and Ubuntu lagged 0.28.0 through 26.10. The package and activity data are in [upstream.json](../../tools/inventory/upstream.json).

## Project health

- **Activity:** the latest 300 Enlightenment commits span June to December 2026. EFL's latest 300 span only 11 days.
- **Concentration:** Cedric Bail wrote 228 of those 300 Enlightenment commits and most of EFL's. Carsten Haitzler (Rasterman) wrote 43. Thirteen authors appear in the Enlightenment sample and four in EFL's.
- **Governance:** a small community project led by Rasterman. The canonical repository is [git.enlightenment.org](https://git.enlightenment.org/enlightenment/enlightenment), mirrored on [GitHub](https://github.com/Enlightenment/enlightenment).
- **Commercial backing:** no current sponsor was identified. Samsung historically contributed to EFL, and Tizen-related Wayland extensions remain in the tree.
- **Process quality:** master adds a Wayland test suite. The commit that restores minimized previews records two X11 iconify tests failing on the clean baseline.
- **Risk:** the project depends on one or two people for direction and maintenance.

## Critical compatibility screening

These verdicts cover the Ubuntu 26.04 release unless a later section says otherwise.

### X11 session, 0.27.1

| Requirement | Verdict | Confidence | Evidence |
| --- | --- | --- | --- |
| OBS screen and window capture | Pass | Medium | X11 lets OBS use its X11 display and window capture sources directly. Effectiveness with redirected fullscreen windows is untested. |
| Hardware video playback | Pass | Medium | Decoding happens in the player and driver. X11 clients present through the normal GL or VA-API paths. |
| NVIDIA support | Pass | Low | The [README](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/README.md) asks for EFL built with desktop OpenGL and GLX instead of OpenGL ES and EGL. Whether Ubuntu's EFL build meets that was not verified. |
| AMD support | Pass | Medium | Standard Mesa and Xorg paths. No Enlightenment-specific blocker found. |
| Steam and Proton | Pass | Medium | Steam and Proton run natively on X11. [e_comp.c](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_comp.c) can bypass compositing for fullscreen clients. |
| Blender GPU rendering | Pass | Medium | Cycles GPU backends depend on the compute stack. See [workloads.md](workloads.md). |
| Clipboard and drag and drop | Pass | Medium | Implemented by X11 clients through ICCCM, XDND and XFIXES. |
| Screen sharing | Pass | Medium | Browsers and sharing tools capture X11 directly and do not need a portal. |
| Responsiveness under GPU saturation | Unknown | Low | No upstream measurements found. Needs native testing. |
| Persistent window previews | Unknown | Medium | Mirrors exist, but 0.27.1 unmaps every iconified X11 client, so minimized previews are expected to freeze. On 0.28.0 minimized previews were live and fully obscured previews froze on the software path. |

An X11 base gives up Wayland's per-monitor scaling, independent per-output refresh and VRR handling, and client isolation. It also reverses the provisional Wayland decision.

### Wayland session, 0.27.1

| Requirement | Verdict | Confidence | Evidence |
| --- | --- | --- | --- |
| OBS screen and window capture | Fail | High | The [generated protocols](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/generated/meson.build) contain no capture protocol, and 0.27.1 ships no portal configuration. |
| Hardware video playback | Unknown | Low | Decoding may work through `linux-dmabuf`, but presentation has not been tested and `wp_viewporter` and `wp_presentation` are absent. |
| NVIDIA support | Fail | High | The [README](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/README.md) says not to enable Wayland with NVIDIA drivers. No explicit sync is offered. |
| AMD support | Unknown | Low | `wl_drm` targets DRM/KMS. No compatibility statement or current report was verified. |
| Steam and Proton | Unknown | Low | `xwayland`, pointer constraints and relative pointer exist. The stock session file uses the GL engine, and fullscreen behaviour is untested. |
| Blender GPU rendering | Unknown | Low | Compute is independent of the compositor, but the accelerated viewport shares the untested presentation path. |
| Clipboard and drag and drop | Unknown | Low | Core `wl_data_device_manager` exists. Primary selection is absent, and master later fixed XWayland clipboard exchange. |
| Screen sharing | Fail | High | Same missing capture and portal path as OBS. |
| Responsiveness under GPU saturation | Unknown | Low | No evidence. Upstream [TODO](https://github.com/Enlightenment/enlightenment/blob/master/TODO.md) notes excessive Wayland texture churn. |
| Persistent window previews | Pass | Medium | Observed live on 0.28.0 for visible, obscured, minimized and off-desktop windows. The same mirror code is in 0.27.1, which has not been run. |

### Unreleased master

Master improves OBS capture, screen sharing, scaling and minimized previews. None of this has been run here. Every Wayland verdict for master is therefore **unknown** with low confidence, except NVIDIA support, which stays **fail** at medium confidence until the README warning is removed and the GL path is tested. Master also still lacks `linux-drm-syncobj`, so explicit sync remains unavailable.

## Wayland protocol coverage

| Capability | 0.27.1 and 0.28.0 | Master `51e52699` |
| --- | --- | --- |
| `xdg_wm_base` | Version 1 on 0.28.0 | Versions up to 6 |
| Scaling and presentation | Core Wayland only | `wp_viewporter`, `wp_fractional_scale_v1`, `wp_presentation`, `zxdg_output_manager_v1` |
| Desktop integration | `zxdg_importer_v1` | `xdg_activation_v1`, `zxdg_decoration_manager_v1`, xdg-foreign v2, primary selection, idle inhibit, shortcuts inhibit, `xdg_toplevel_drag_v1` |
| Text input | `zwp_text_input_v1` | `zwp_text_input_v3` and input-method v2 |
| Capture | None | `ext_image_copy_capture_v1`, `ext_foreign_toplevel_list_v1`, ScreenCast routed to `xdg-desktop-portal-wlr` |
| Gaming pointers | `zwp_pointer_constraints_v1`, `zwp_relative_pointer_manager_v1` | Same |
| Buffer sharing | `zwp_linux_dmabuf_v1` | `zwp_linux_dmabuf_v1` version 4 |
| Explicit sync, tearing control, tablets, colour management, layer shell | Absent | Still absent |

Sources: [0.28.0 inventory](../../tools/inventory/enlightenment.json), [GL inventory](../../tools/inventory/enlightenment-gl.json) and [master protocols](https://github.com/Enlightenment/enlightenment/blob/51e526993e28d14238869c3b6d5ca1359fc7fa69/src/bin/generated/meson.build). The observed nested 0.28.0 session did not advertise `linux-dmabuf`; the code for it is built, so it is probably backend dependent.

Upstream still calls Wayland experimental for 0.27.1 and master. Master is 255 commits ahead of 0.28.0, and much of that work targets Wayland. The new capture code has [only been run on the headless backend](https://github.com/Enlightenment/enlightenment/blob/51e526993e28d14238869c3b6d5ca1359fc7fa69/src/tests/wayland/README-capture-drm.md). Hardware overlay planes are off by default (`E_USE_HARDWARE_PLANES`) and leave holes in output capture when enabled.

On the workstation, nested 0.28.0 with `E_COMP_ENGINE=gl` failed to present the Qt probe with `EGL error 0x321c`. A later master commit titled "draw clients with GL when EGL cannot bind the wl_display" may address this. It has not been verified.

## Live window previews

Previews are compositor-managed. A module calls [`e_comp_object_util_frame_mirror_add`](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_comp_object.h) on an `E_Client` frame and places the resulting Evas object in its own layout. The upstream [`winlist`](https://github.com/Enlightenment/enlightenment/blob/v-0.28.0/src/modules/winlist/e_winlist.c), [`ibox`](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/modules/ibox/e_mod_main.c) and [`tasks`](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/modules/tasks/e_mod_main.c) modules already do this.

| Question | 0.27.1 | 0.28.0 | Master |
| --- | --- | --- | --- |
| Showing a mirror | Raises `visibility_force` | Same | Same, and mirrors can live on another canvas |
| Minimized X11 client | [e_comp_x.c](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_comp_x.c) always unmaps iconified clients; the mirror check is commented out | Remap requires an `e_comp_object_iconic_preview_add` reference; `ibox` uses it | Same model |
| Minimized Wayland client | Same mirror path as 0.28.0 in source; not run | A visible mirror keeps frame callbacks flowing, and xdg_wm_base 1 has no suspended state | [`0e3b789fd2`](https://github.com/Enlightenment/enlightenment/commit/0e3b789fd2) clears the newer suspended state while a preview holds a reference |
| Rate limiting | No per-preview control found | Same | Upstream TODO suggests a reduced rate for hidden-but-visible windows |

M3 observed this on 0.28.0:

- **Wayland:** visible, fully obscured, minimized, other-workspace, terminal and video previews updated live at the client's rate. A minimized preview still updated when the module took no iconic reference, so the visible mirror alone is what keeps these windows live.
- **X11:** visible, other-workspace and normally minimized previews updated live. A fully obscured window's mirror received damage notifications but kept showing a cached last frame. On the non-native path [e_comp_object.c](https://github.com/Enlightenment/enlightenment/blob/v-0.28.0/src/bin/e_comp_object.c) only refreshes mirror pixels for visible clients through the main object's render, so this is an upstream limitation. The check is identical in 0.27.1.
- **X11 resume:** a preview re-created after a window was already minimized stayed on a cached last frame. `e_comp_object_iconic_preview_add` emits `visibility_force` before counting the reference, so the X11 handler declines to remap the window.

Mirrors reuse the compositor's client image without a capture stream. Measured costs are in [live-previews.md](live-previews.md#performance).

**Privacy.** Previews stay inside the compositor process. Master exposes external capture only to programs listed under `wayland-privileges` with the `screen_capture` privilege. No per-window capture exclusion was found. Lock-screen behaviour of mirrors is unverified.

## Extension mechanisms and APIs

| Interface | Kind | Stability |
| --- | --- | --- |
| `E_API` C functions in installed headers | Public module API | `E_MODULE_API_VERSION` is 25 in 0.27.1, 0.28.0 and master, but new functions such as `e_comp_object_iconic_preview_add` appear within the same version |
| Gadget providers via `e_gadcon_provider_register` | Public | Places a component in a shelf |
| `e_client_activate`, `e_client_iconify`, `e_client_uniconify`, `e_client_act_close_begin`, `e_client_icon_add` | Public | [e_client.h](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_client.h) |
| `e_menu_new` and `e_int_client_menu_hook_add` | Public | Custom menus or hooks into the client menu |
| Eldbus | EFL library API | D-Bus access; `music-control` demonstrates MPRIS discovery |
| Edje themes | Declarative theme format | Compiled `.edj` files |
| Profiles | Configuration | Binary EET files |

Modules are out-of-tree builds installed as `<name>/<arch>/module.so`. Enlightenment shows an ["Unstable module tainting"](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_module.c) notice for modules it does not ship. A module crash takes down the compositor, and `enlightenment_start` restarts the session.

Master adds module APIs for input injection, frame listening and clipboard watching, along with `E_MODULE_FORCE_LOAD` and `E_NO_SYSTEM_POWER`. These are useful for testing but are not in 0.27.1 or 0.28.0.

## Cygnet coverage

| Feature | Classification |
| --- | --- |
| Stacking windows, workspaces, multiple displays, lock screen | Provided upstream |
| Wallpaper and no top toolbar | Configuration |
| Single floating taskbar | Black Swan module or gadget; stock shelves are rectangular |
| Live previews | Black Swan module using upstream mirrors. On 0.27.1 X11, minimized and obscured previews need an upstream change |
| Activation, minimize, close, icons | Provided upstream through `e_client` |
| Context menu | Black Swan module over `e_menu` |
| MPRIS | Upstream `music-control` is a single-player reference; Black Swan writes its own discovery over Eldbus |
| System tray | Provided by `systray` (StatusNotifier) |
| Services launcher and monitoring | `everything` and `procstats` are references; the unified Services view is Black Swan work |
| Notifications and polkit | Provided by `notification` and `polkit` |
| Network integration | 0.27.1 has `connman`; `networkmanager` appears in 0.28.0 |
| Readable, versioned configuration | Black Swan work. Enlightenment stores its settings as binary EET, readable only through tools |
| Inspectable desktop components | Black Swan work; shipped components are compiled C |

## Application and hardware compatibility

On X11, mainstream applications see a conventional X server. The [2023 article](https://paulbrzeski.com/2023/11/17/creating-the-next-generation-desktop-environment/) reported a Firefox snap that did not work in Enlightenment and an environment that took considerable effort to configure.

During M3, the nested 0.28.0 Wayland session with its default software compositor drew Konsole with skewed rows, rejected Alacritty's `wl_shm` buffer, showed a black mpv window and intermittently crashed inside Evas while GTK terminals were opened, minimized or closed. The same crash occurred in stock Enlightenment without the Black Swan module. After an XWayland mpv client exited, its window also remained listed.

On Wayland 0.27.1 and 0.28.0, applications that rely on fractional scaling, xdg-activation, tablet input or screen capture portals lose those features. There is no HDR, colour management or tablet protocol in any examined version. Game mode is listed as a future idea in upstream's TODO.

## Licensing and redistribution

Enlightenment uses a BSD-style licence ([COPYING](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/COPYING)). EFL [mixes BSD, LGPL, GPL and other licences](https://github.com/Enlightenment/efl/blob/v-1.29.0/COPYING) across libraries. A GPL-3.0 Black Swan module is compatible with those permissive and LGPL parts. Redistribution needs the usual notices, and bundled themes and artwork should be checked individually.

## Maintenance and fork risk

- X11 route: low fork risk for the taskbar itself. Adopting X11 as the long-term base carries its own platform risk.
- Wayland 0.27.1 route: high. Delivering capture and modern protocol support would require carrying the unreleased Enlightenment and EFL trees or waiting for a future release.
- Black Swan owns C module code that must be rebuilt for each Enlightenment version and tracked against API drift.
- Complexity estimate: moderate for the M3 module, high for a complete Cygnet shell written in C and EFL.

## References

- [tasks](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/modules/tasks/e_mod_main.c) and [ibox](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/modules/ibox/e_mod_main.c) for task entries and mirrors.
- [music-control](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/modules/music-control/e_mod_main.c) for Eldbus MPRIS handling.
- [e_module.h](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_module.h) for the module contract.
- [Master README](https://github.com/Enlightenment/enlightenment/blob/51e526993e28d14238869c3b6d5ca1359fc7fa69/README.md) for the headless testing facilities.

## M3 experiment and open questions

The [M3 module](../../experiments/enlightenment/blackswan.c) draws its taskbar directly on the compositor canvas. It compiles against 0.27.1 headers without changes other than leaving out the 0.28.0 iconic reference.

1. Does the module behave as predicted in a real 0.27.1 session?
2. Do X11 previews of obscured windows stay live with the GL engine and texture from pixmap?
3. Is Ubuntu's EFL build usable with NVIDIA on X11?
4. Optionally, a time-boxed build of master `51e52699` with a matching EFL commit. Because both are unreleased and large, treat it as a separate decision.
