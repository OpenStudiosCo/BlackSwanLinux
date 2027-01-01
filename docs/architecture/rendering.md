# Rendering architecture

**Historical investigation.** This note records the M3.1 preview-path study. The current production desktop is the standalone Qt/QML shell on KWin with PipeWire previews. Later scheduling and presentation work is in [scheduling.md](scheduling.md) and [specification.md](../specification.md).

This document examines how Black Swan can show one application surface in several places at once: the desktop window, a taskbar miniature, an overview and a switcher. It records the M3.1 investigation of compositor-native previews in KWin. Presentation design is in [presentation.md](presentation.md) and the earlier capture study is in [live-previews.md](live-previews.md).

Source references use KWin 6.6.7, the Ubuntu 26.04 version, unless noted. Measurements were taken on 29 December 2026 in 1280x720 nested KWin 6.8.4 sessions on the [development workstation](../development/environment.md), an NVIDIA RTX 3080 system. No result here was measured on Ubuntu 26.04, AMD or Intel graphics.

## Preview paths

The paths differ in how much of KWin's existing graphics state they reuse.

| Path | Transport | Intermediate images per update | Kind of saving |
| --- | --- | --- | --- |
| C. Standalone shell with PipeWire | DMA-BUF stream to another process | Full-size window image in a 2–4 buffer pool, then the shell's surface | Baseline |
| `native-qml` with `WindowThumbnail` | Shared GL texture inside KWin | Full-size window texture, then the host window's surface | Removes capture transport and the second process |
| `native-draw` with `drawWindow` | None | None | Reuses the window's own textures in the screen framebuffer |

### WindowThumbnail trace

[`windowthumbnailitem.cpp`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/scripting/windowthumbnailitem.cpp) behaves the same in 6.6.7 and 6.8.4. This trace comes from reading source.

1. [`WindowThumbnailSource`](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/scripting/windowthumbnailitem.cpp) calls `Window::refOffscreenRendering()` and marks itself dirty on `Window::damaged` and geometry changes.
2. On `WorkspaceScene::preFrameRender`, `update()` allocates one `GL_RGBA8` texture at the size of the window's `visibleGeometry` times the host's device pixel ratio.
3. It redraws the whole `WindowItem` into that texture with `Region::infinite()`, using KWin's GL context.
4. A `glFenceSync` fence orders this work. Qt Quick imports the texture without a copy through `QSGOpenGLTexture::fromNative`. Upstream notes that this introduces one frame of latency.
5. The `QSGImageNode` scales that texture into the Qt Quick window's buffer, and KWin then composites that buffer.

Thumbnails of one window in one `QQuickWindow` share a source. Separate Qt Quick windows each create their own. Hiding an item keeps the source alive. Clearing `client` releases the offscreen reference but leaves the last texture displayed, so `native-qml` destroys the item to suspend. Unreleased master replaces the texture with a swapchain and still renders at full size.

### PipeWire capture

[`WindowScreenCastSource::render`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/windowscreencastsource.cpp) performs the same full-size redraw of the `WindowItem` into a DMA-BUF from its pool. `PipeWireSourceItem` imports that buffer in the shell. Size negotiation is fixed because `ScreenCastSource::followsStreamSize()` returns false. Details are in [kwin.md](kwin.md#live-window-previews).

### Direct redraw

KWin's [ThumbnailAsideEffect](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/thumbnailaside/thumbnailaside.cpp) calls `effects->drawWindow()` a second time with a translated and scaled `WindowPaintData`. The probe [nativedraw.cpp](../../experiments/kwin-native/draw/nativedraw.cpp) does the same for every application window and requests repaints only for the affected preview rectangle. `Item::collectItems` includes a hidden root item, so minimized windows can be drawn this way. Because no Qt Quick is involved, chrome, input and accessibility would have to be supplied separately.

### Source application rendering

Every live preview of a hidden window depends on `Window::refOffscreenRendering()`. [`WindowItem::updateVisibility`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/scene/windowitem.cpp) then clears suspension, and [`Window::maybeSendFrameCallback`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/window.cpp) sends frame callbacks at the output refresh rate. Master keeps this behaviour. Occluded mapped windows receive callbacks regardless of previews.

Compositor-native rendering therefore only reduces the cost of transporting and presenting previews. Holding the reference intermittently, or an upstream pacing control, is needed to reduce work in hidden applications.

## Hosting options in KWin

| Host | Persistent bar | Input | Notes |
| --- | --- | --- | --- |
| Out-of-process layer-shell (C) | Yes | Full | Restarts independently. Previews arrive through PipeWire |
| Declarative [`SceneEffect`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/effect/quickeffect.cpp) | No | Exclusive | `startInternal` grabs the keyboard, intercepts the pointer and becomes `activeFullScreenEffect`. Suits transient overviews and switchers |
| Declarative script with an internal `QQuickWindow` | Yes | Pointer only | Used by `desktopchangeosd`. No compiled code. `InternalWindow` sits in `OverlayLayer` |
| C++ effect with `OffscreenQuickScene` | Possible | Manual `InputEventFilter` | Full control of placement. API changed between 6.6 and 6.8 |
| C++ effect with `drawWindow` | Yes for pixels | None supplied | Actual texture reuse. Orthographic output |
| Plugin exporting rendered previews to the shell | Yes | Full in the shell | Recreates the buffering and synchronisation of screencasting |

Capability expectations for the three measured paths and `SceneEffect`:

| Requirement | C | `native-qml` | `native-draw` | `SceneEffect` |
| --- | --- | --- | --- | --- |
| Persistent taskbar | Yes | Yes | Pixels only | No |
| Several representations | Separate streams or reuse in the shell | Shared source per `QQuickWindow` | Each redraw samples the source | As `native-qml` |
| Live when obscured or minimized | Yes | Yes | Yes | Yes while active |
| Independent transforms | Qt Quick | Qt Quick | Orthographic scale, translation, rotation | Qt Quick |
| Perspective stacks | Qt Quick `Rotation` | Qt Quick `Rotation` | Needs pre-projected vertices, as [`GlideEffect`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/glide/glide.cpp) does offscreen | Qt Quick |
| Window destruction | Stream closes | `QPointer` and item removal | Cleanup on `windowClosed` | As `native-qml` |
| Input | Qt Quick | Qt Quick pointer | Custom | Exclusive |
| Damage | Whole frames | Full thumbnail and host buffer | Preview rectangle | Full buffers |
| Sharing | DMA-BUF import | In-process GL texture | Source textures | As `native-qml` |
| Independent restart | Yes | Reload only | Reload only | n/a |
| Ordinary applications | Unaffected | Usable | Unaffected | Blocked while active |

KWin's `RenderViewport` uses an orthographic projection, which limits perspective in direct redraws. Enlightenment's [`e_comp_object_util_mirror_add`](https://github.com/Enlightenment/enlightenment/blob/v0.27.1/src/bin/e_comp_object.c) is the reference reuse model, and its M3 costs were measured with software compositing.

## M3.1 results

The probes live in [experiments/kwin-native](../../experiments/kwin-native/README.md) and raw results in [experiments/m3.1-results](../../experiments/m3.1-results). Both probes are experimental only.

### Capabilities

`native-qml` passed 43 of 43 checks, including every M3 capability check, using the unchanged `TaskBar`. `native-draw` passed 29 of 29. Its reduced set omits pointer interaction, menus and window identity because it has no user interface.

| Check | `native-qml` | `native-draw` |
| --- | --- | --- |
| PipeWire video nodes in `pw-dump` | 0 | 0 |
| Visible, obscured, minimized, other workspace | Live, about 60/s | Live, about 60/s |
| Minimized Konsole and video | 20/s and 30/s | Video 30/s when visible |
| Two representations of one window | Both live, about 60/s | Both live, about 60/s |
| Closed window removes its preview | Yes | Yes |
| Suspended: minimized client | 0 fps | 0 fps |
| Unloaded: minimized client, KWin alive | 0 fps, same KWin | 0 fps, same KWin |
| Reloaded in the same session | Live | Live |
| `excludeFromCapture` honoured | Yes | Yes |

`native-qml` observations:

- Exclusion is enforced by `NativePreview`, since `WindowThumbnail` itself does not check it.
- The internal host is excluded from the list because its `pid` is -1.
- Click and menu checks inject events inside the Qt Quick window, as in M3. KWin's platform plugin logged that it cannot grab the keyboard, at the point in the run where the `Popup.Window` menu was opened.
- Destroying cells logged a warning from the shared `TaskCell` binding. KWin stayed up.
- The app-usability check covered focusing, moving, maximizing and changing desktops while the bar was shown.

Screenshots are in [m3.1-results/screenshots](../../experiments/m3.1-results/screenshots), for example [native-qml mixed](../../experiments/m3.1-results/screenshots/native-qml-mixed.jpg) and [native-draw twin](../../experiments/m3.1-results/screenshots/native-draw-twin.jpg).

### Measurement method

Each condition alternated previews on and suspended three times within one session, sampling 5 seconds each. Tables give the median of the three paired differences and their range in brackets. Scaling used the M3 animated 480x320 probes redrawing continuously at 60 fps.

- **CPU** is the percentage of one logical CPU core, from `/proc/<pid>/stat`. 100% is one fully busy core; this machine has 12.
- **Preview rendering overhead** is the increase in KWin, shell and PipeWire CPU combined.
- **Session overhead** is the increase across every process in the sandbox session except the measurement script, including source applications.
- Results include test instrumentation. Cells reflect this nested NVIDIA configuration only.

### Visible previews

Preview rendering overhead:

| Windows | C baseline | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| 1 | 11.8% (10.6–13.0) | 4.4% (4.2–5.0) | 1.8% (1.6–2.2) |
| 5 | 21.6% (20.4–24.4) | 5.4% (5.4–6.0) | -0.2% (-0.4–0.6)* |
| 10 | 30.4% (30.4–32.0) | 9.0% (9.0–9.0) | 1.8% (1.4–2.6) |
| 20 | 52.6% (49.8–53.4) | 17.6% (15.8–19.6) | 4.2% (4.0–4.6) |

Session overhead:

| Windows | C baseline | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| 1 | 11.4% (9.8–12.0) | 4.8% (4.6–5.2) | 2.8% (2.2–3.0) |
| 5 | 21.4% (20.0–24.6) | 3.8% (3.4–5.2) | -3.0% (-3.6–0.4)* |
| 10 | 30.2% (28.4–30.2) | 8.4% (6.4–9.0) | 2.6% (2.0–3.6) |
| 20 | 55.2% (50.0–56.6) | 20.4% (15.8–22.0) | 5.6% (4.6–6.4) |

\* Two of the three `native-draw` samples at 5 windows ran below 60 preview updates per second, and one had lower client frame rates. That row is unreliable. The headless cross-check below measured 1.2%.

At 20 windows the relative reduction in preview rendering overhead was 67% for `native-qml` and 92% for `native-draw`, an absolute saving of about 35 and 48 percentage points of one core. Relative to C's 158% total session CPU, the session used 124% with `native-qml` and 107% with `native-draw`.

The fresh baseline agrees with M3's C values of 12.8, 21.8, 29.6 and 53.4%. C's overhead was split between KWin and the shell, 42.8% and 27.8% total at 20 windows. PipeWire's own CPU stayed near zero. Preview update rates were 57–60 per second apart from the noted samples. Client CPU barely changed for visible windows.

`native-draw` has no chrome or input handling, so its figure is a lower bound for what a finished implementation would cost.

### Minimized previews

Twenty minimized windows:

| | C baseline | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| Session CPU on | 144% (144–150) | 119% (115–121) | 104% (101–106) |
| Session CPU suspended | 12% (12–12) | 13% (12–13) | 11% (11–12) |
| Preview rendering CPU on | 62.6% (62.4–68.6) | 34.0% (33.2–36.6) | 17.6% (16.6–17.8) |
| Client CPU on | 81.6% (81.6–81.6) | 83.8% (82.0–84.8) | 85.8% (82.6–89.0) |
| Client frame rate on / suspended | 60 / 0 | 60 / 0 | 60 / 0 |

Hidden applications did the same work on every path. Once capture overhead is removed, those applications account for most of the cost. The rendering overhead here is larger than for visible windows because the suspended state composites nothing.

### Larger windows

Three 1000x560 animated probes and one video preview:

| | C baseline | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| Preview rendering overhead | 12.6% (12.6–13.6) | 7.6% (7.0–8.8) | 3.2% (3.0–3.4) |
| Session overhead | 12.6% (11.8–13.6) | 9.2% (7.8–10.2) | 3.4% (3.2–3.8) |

CPU cost followed the number of previews more than their size in this sample. The sample has one configuration and was bounded by the 1280x720 output.

### Headless cross-check

A repeat of the main cases on KWin's headless virtual output, which always composites and is independent of the host display, gave preview rendering overhead:

| Case | C baseline | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| 5 visible | 23.4% (22.2–23.8) | 6.2% (5.8–6.2) | 1.2% (0.8–1.2) |
| 20 visible | 61.2% (53.6–61.2) | 19.2% (18.8–19.4) | 5.2% (3.0–5.6) |
| 20 minimized | 62.4% (61.4–63.4) | 32.0% (31.2–32.2) | 16.6% (16.6–17.2) |
| Larger windows | 13.0% (12.6–13.6) | 5.4% (5.2–5.8) | 0.6% (0.6–1.0) |

The ordering matches the nested runs. The lower larger-window cost for the native paths is consistent with the nested output promoting some windows to overlay layers while previews are suspended.

### Memory and latency

| | C baseline | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| Preview PSS increase at 20 | 62.5 MiB (31.7–63.6) | 0.0 MiB | 0.0 MiB |
| Idle session PSS | 274 MiB | 211 MiB | 201 MiB |
| Latency visible | 8 ms (6–9) | 10 ms (7–10) | 4 ms (1–4) |
| Latency minimized | 8 ms (8–9) | 19 ms (16–20) | 2 ms (1–5) |

Latency is the M3 pulse measurement, median of three runs of nine changes. The sampling points differ: C and `native-qml` read their Qt Quick window after it swaps, while `native-draw` reads the framebuffer during composition. Values below one 16.7 ms frame mostly show the ordering of the paths. `native-qml`'s longer minimized latency is consistent with the one-frame delay described upstream.

### GPU behaviour

Measured GPU behaviour comes only from `nvidia-smi pmon` for processes in the session.

- KWin's reported GPU memory at 20 windows rose from 40 to 63 MiB with `native-qml`, 29 to 29 MiB with `native-draw` and 29 to 31 MiB with C.
- Total session GPU memory at 20 windows was 306 MiB for C, 304 MiB for `native-qml` and 270 MiB for `native-draw`. Clients held about 240 MiB in each.
- C's shared DMA-BUFs did not clearly appear in these per-process figures, so allocation counts for C are not established by measurement.
- Streaming-multiprocessor utilisation samples were erratic and are not used for comparison.

The passes and texture sizes in the trace above are source-level findings. The memory results are consistent with them but do not independently prove them.

### NVIDIA glFinish

Measured with the observer effect, which interposes KWin's `glFinish` inside the sandbox:

| Visible windows | `glFinish` calls/s | Time spent in `glFinish` per second | Preview CPU with `glFinish` | With `glFlush` instead |
| --- | --- | --- | --- | --- |
| 1 | 59–60 | 19–31 ms | 15.0–15.2% | 13.6% |
| 5 | 300–301 | 32–53 ms | 26.0–30.4% | 25.4% |
| 10 | 600–602 | 24–32 ms | 37.8–38.8% | 36.0% |

Every call came from KWin's `screencast.so`, at one call per captured frame, and none occurred while previews were suspended. Neither native probe issued `glFinish`. The substitution gives a small reduction of about 1–3 percentage points, within or near sample noise, from single samples. Most of C's capture cost on this machine lies elsewhere.

Source confirms the mechanism. [`ScreenCastStream::record`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/screencaststream.cpp) uses explicit synchronisation when `SPA_META_SyncTimeline` is negotiated and otherwise calls `glFlush`, or `glFinish` on NVIDIA and software renderers. [KPipeWire](https://invent.kde.org/plasma/kpipewire/-/blob/v6.6.7/src/pipewiresourcestream.cpp) requests only `Header`, `Cursor` and `VideoDamage` metadata in 6.6.7, 6.8.4 and current master.

These figures describe this NVIDIA driver. They do not establish the cost or behaviour of either path on AMD or other hardware. GPU-heavy sources raise this cost substantially, as measured in [3D and video workloads](#3d-and-video-workloads).

## 3D and video workloads

The results above are the synthetic 2D baseline. The [benchmark suite](../../benchmarks/README.md) extends the same infrastructure with GPU-rendered 3D, a fragment shader load and real video playback. Raw results are in [m3.1-results/workloads](../../experiments/m3.1-results/workloads).

All figures come from nested or headless KWin sessions on this workstation. They support relative comparisons and regression checks and are not native hardware performance.

### Method

The `representative` suite used a 1280x720 nested output and 800x450 workload windows. Each state settled for 1.5 seconds and was sampled for 4 seconds, three times in alternating order. Every workload ran without preview infrastructure and on C. The four core workloads and the mixed workload also ran on `native-qml` and `native-draw`. Follow-up runs used 5-second samples.

Costs are recorded separately for each source application, KWin, the shell and the PipeWire daemons. KWin's capture work and the native probes are included in the KWin figure. Overhead is the paired increase over the suspended state in the same session.

Every source in the main suite used the RTX 3080. The OpenGL workloads reported `NVIDIA GeForce RTX 3080`, and mpv 0.42 decoded every clip with `nvdec` through CUDA and rendered with `gpu-next` on Vulkan.

### 3D and shader workloads

Without preview infrastructure:

| Workload | fps | Frame time p50 / p99 (ms) | 1% low fps | GPU ms/frame | Source CPU | Uncapped fps | Uncapped limit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `cube` | 59.8 | 16.7 / 17.7 | 44 | 0.03 | 2.5% | 8953 | CPU-bound |
| `swarm-100` | 59.8 | 16.7 / 17.9 | 41 | 0.03 | 2.5% | 8938 | CPU-bound |
| `swarm-500` | 59.4 | 16.7 / 27.3 | 35 | 0.05 | 2.2% | 9404 | CPU-bound or undetermined |
| `swarm-1000` | 57.1 | 16.7 / 33.3 | 30 | 0.06 | 2.2% | 9663 | Undetermined |
| `swarm-20000-c4000` | 60.0 | 16.7 / 19.4 | 51 | 5.33 | 2.5% | 217 | GPU-bound |
| `field-light` | 59.9 | 16.7 / 18.1 | 46 | 0.05 | 2.5% | 9673 | Undetermined |
| `field-medium` | 59.9 | 16.7 / 18.3 | 52 | 1.76 | 2.5% | 1363 | GPU-bound |
| `field-heavy` | 60.0 | 16.7 / 19.3 | 48 | 5.31 | 2.5% | 180 | GPU-bound |

With vsync every workload was frame-limited at 60 Hz. Up to 1,000 instanced cubes cost almost nothing on this GPU, so `swarm-20000-c4000` (20,000 cubes with 4,000 extra shader iterations per pixel) serves as the scaled load. Drawing 20,000 cubes without instancing was CPU-bound at about 530 fps. The 1% lows come from roughly 240 frames per sample and are noisy. The lower `swarm-1000` rate was one of ten sporadic dips that occurred with and without previews.

### Video playback

Without preview infrastructure, followed by C's live preview:

| Clip | Decoder / presented fps | Player CPU | Decoder utilisation | PSS / GPU MiB | Preview updates/s | Preview latency | Preview overhead |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `h264-720p30` | 30.2 / 30.0 | 4.2% | 0.6% | 414 / 413 | 30 | 42 ms | 6.6% (6.2–6.7) |
| `h264-1080p30` | 30.0 / 30.0 | 4.7% | 2.9% | 418 / 535 | 30 | 36 ms | 6.0% (4.2–6.5) |
| `h264-1080p60` | 59.9 / 59.7 | 6.7% | 7.0% | 402 / 535 | 60 | 40 ms | 9.2% (9.0–9.2) |
| `hevc-2160p60` | 60.2 / 59.9 | 7.7% | 12.9% | 524 / 1114 | 60 | 41 ms | 9.2% (8.8–13.0) |
| `vp9-1080p30` | 30.0 / 30.0 | 4.5% | 1.5% | 427 / 603 | 30 | 42 ms | 5.5% (5.3–5.6) |
| `av1-1080p30` | 30.0 / 30.0 | 4.0% | 1.0% | 375 / 605 | 30 | 39 ms | 6.5% (6.0–6.8) |

Across 111 visible, obscured and fullscreen video samples mpv dropped one frame in total. A/V sync stayed within 1 ms except for one 16 ms excursion. The sandbox has no audio device, so sync is measured against mpv's null audio clock. Preview cost followed the video frame rate. The 4K clip cost the same as 1080p60 because both were shown in an 800x450 window.

### Preview overhead by implementation

Preview rendering overhead:

| Case | C | `native-qml` | `native-draw` | C limited to 10/s |
| --- | --- | --- | --- | --- |
| `cube` visible | 12.8% (6.7–15.3) | 4.7% (2.5–4.7) | 2.0% (2.0–2.5) | 2.8% (-2.3–3.5) |
| `swarm-20000-c4000` visible | 9.5% (9.2–9.8) | 4.3% (2.7–4.5) | 1.5% (1.5–1.7) | 2.3% (2.1–3.2) |
| `field-heavy` visible | 12.3% (9.0–13.1) | 5.0% (4.5–5.0) | 1.8% (1.8–2.0) | 2.0% (1.2–2.0) |
| `video-h264-1080p60` visible | 9.2% (9.0–9.2) | 5.0% (4.7–5.5) | 1.8% (1.8–2.0) | 1.8% (1.5–2.0) |
| `swarm-20000-c4000` minimized | 11.5% (9.3–12.8) | 6.0% (6.0–7.0) | 3.0% (3.0–3.5)* | 4.3% (4.0–4.5) |
| `video-h264-1080p60` minimized | 6.7% (6.7–7.0) | 5.7% (5.7–6.3) | 2.8% (2.5–3.0) | 2.8% (2.7–3.0) |
| Mixed | 15.2% (15.0–16.2) | 8.5% (7.0–9.2) | 2.8% (2.0–3.0) | 5.2% (5.2–5.8) |

\* `native-draw` updated this preview about 40 times per second while the source rendered at 60. A headless repeat reached 60.

The ordering matches the 2D baseline. Limiting C to 10 updates per second brought its overhead close to `native-draw`. Having C loaded but suspended changed session CPU by a median of 0.2 points and added about 127 MiB of PSS compared with a session without previews. The PipeWire daemons stayed near 0% CPU.

### Effect on source applications

Source presented frame rate and source CPU, with total session CPU for the three states:

| Workload | State | No infrastructure | C suspended | C live | Session CPU |
| --- | --- | --- | --- | --- | --- |
| Heavy swarm | Visible | 60 fps, 2.5% | 60 fps, 2.5% | 60 fps, 2.2% | 5.5 / 5.9 / 14.9 |
| Heavy swarm | Obscured | 60 fps, 2.2% | 60 fps, 2.2% | 60 fps, 2.2% | 5.2 / 5.7 / 23.1 |
| Heavy swarm | Minimized | 0 fps, 0.0% | 0 fps, 0.0% | 60 fps, 2.5% | 0.0 / 0.4 / 14.6 |
| Heavy swarm | Other workspace | 0 fps, 0.0% | 0 fps, 0.0% | 60 fps, 2.2% | 0.2 / 0.2 / 14.4 |
| Heavy swarm | Fullscreen | 60 fps, 2.2% | 60 fps, 2.5% | 60 fps, 2.5% | 5.4 / 5.7 / 22.9 |
| 1080p60 video | Visible | 60 fps, 6.7% | 60 fps, 6.7% | 60 fps, 7.0% | 9.9 / 10.1 / 19.4 |
| 1080p60 video | Obscured | 60 fps, 7.2% | 60 fps, 6.7% | 60 fps, 6.7% | 10.7 / 9.9 / 19.4 |
| 1080p60 video | Minimized | 0 fps, 3.7% | 0 fps, 3.5% | 29 fps, 5.0% | 3.7 / 3.7 / 11.9 |
| 1080p60 video | Other workspace | 0 fps, 3.7% | 0 fps, 3.7% | 29 fps, 5.0% | 3.7 / 3.9 / 12.4 |
| 1080p60 video | Fullscreen | 60 fps, 7.0% | 60 fps, 7.0% | 60 fps, 7.2% | 10.2 / 10.4 / 20.4 |

- For visible, obscured and fullscreen sources, live previews left the median source frame rate and CPU essentially unchanged. `native-qml` raised mpv's CPU by about 1–1.5 points.
- A fully obscured source kept rendering at full rate in every state.
- Minimized sources and sources on another workspace stopped presenting unless a preview was live. mpv continued decoding throughout.
- Limiting C's previews to 10 per second did not slow hidden sources. The heavy swarm still rendered 60 frames per second.
- Hidden mpv on Vulkan presented about 29 frames per second on all three implementations and dropped about half of its frames. With mpv's OpenGL output the same case presented 60 frames per second, and mpv also kept presenting while previews were suspended.

### Mixed workload

One cube, one 500-cube swarm, one 1080p60 video, an updating Konsole and four static windows:

| Configuration | Session CPU | KWin | Shell | Session overhead | Preview updates/s |
| --- | --- | --- | --- | --- | --- |
| No infrastructure | 20.9% | 5.7% | – | – | – |
| C suspended | 20.6% | 5.5% | 0.2% | – | 0 |
| C live | 36.1% | 11.5% | 9.2% | 15.5% (15.5–16.9) | 201 |
| C limited to 10/s | 25.6% | 8.2% | 3.0% | 4.8% (4.7–5.3) | 40 |
| `native-qml` live | 30.1% | 14.2% | – | 9.6% (8.4–10.8) | 200 |
| `native-draw` live | 23.3% | 8.5% | – | 2.7% (2.1–3.5) | 200 |

The sources kept their frame rates in every configuration. C's live previews added about 15 MiB of PSS. Screenshots: [C](../../experiments/m3.1-results/workloads/screenshots/shell-mixed-visible.jpg), [`native-qml`](../../experiments/m3.1-results/workloads/screenshots/native-qml-mixed-visible.jpg), [`native-draw`](../../experiments/m3.1-results/workloads/screenshots/native-draw-mixed-visible.jpg).

### Latency

| Case | C | `native-qml` | `native-draw` |
| --- | --- | --- | --- |
| `cube` visible | 28 ms (23–34) | 40 ms (40–42) | 33 ms (33–33) |
| Heavy swarm minimized | 40 ms (26–41) | 35 ms (31–38) | 28 ms (18–31) |
| 1080p60 video visible | 40 ms (35–53) | 52 ms (39–54) | 39 ms (33–41) |
| 1080p60 video minimized | 135 ms (128–150) | 148 ms (134–150) | 135 ms (126–136) |

OpenGL latency starts when the client submits the frame, and video latency starts at mpv's timeline position, so both include the source's own presentation delay. They are not directly comparable with the 2D baseline. Minimized mpv on OpenGL measured 23 ms on C.

### Capture under GPU load

In the main suite C's obscured and fullscreen heavy-swarm cases cost about 17% and sometimes updated below 60 per second. A nested repeat measured about 10% at 60 updates per second. On the headless output the same fullscreen case cost 38.2% (32.2–40.0), compared with 0.0% for `native-draw`. Fullscreen `cube` cost 14.8% and `field-heavy` 70.2%.

The glFinish observer identified the cause on the headless output:

| Fullscreen source | Time in `glFinish` per second | KWin CPU | KWin CPU with `glFlush` |
| --- | --- | --- | --- |
| `cube` | 37–50 ms | 8.5–9.7% | 4.5–4.7% |
| Heavy swarm | 304–329 ms | 35.0–37.5% | 4.5–4.7% |
| `field-heavy` | 517–588 ms | 56.2–63.2% | 4.2–4.7% |

All calls came from `screencast.so`. When the captured application keeps the GPU busy, KWin's main thread waits in `glFinish` for much of each frame. In the nested session the effect was intermittent, reaching 452 ms per second and 50.2% KWin CPU in one fullscreen sample. This makes the `SPA_META_SyncTimeline` change and suspending previews during fullscreen more important for GPU-heavy applications on NVIDIA. It was not measured on other GPUs.

### Software rendering

Recorded separately with software paths forced on C:

| Workload | Source CPU | Preview overhead |
| --- | --- | --- |
| `swarm-1000` on llvmpipe | 57.4% | 14.0% (13.6–14.6) |
| 1080p60 with software decoding | 28–30% | 14.0% (13.2–14.2) |

### Unsupported and missing

- Every requested workload and codec ran on this workstation, and no dependency was missing.
- `native-qml` and `native-draw` have no preview frame-rate limit.
- Video preview latency needs the generated companion clip, so user-supplied videos report no latency.
- GPU and decoder utilisation depend on `nvidia-smi`. Streaming-multiprocessor utilisation varied widely between samples, so GPU time from timer queries is the more reliable measure of source load.
- The window monitor effect was built against KWin 6.8.4 and has not been tried on 6.6.7.

## Direct scanout

Fullscreen games should be presented without unnecessary composition. KWin can hand a client's buffer directly to an output layer.

### How KWin decides

From [workspacescene.cpp](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/scene/workspacescene.cpp) and [compositor.cpp](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/compositor.cpp) in 6.8.4:

- After effects run `prePaintScreen`, `WorkspaceScene::layerCandidates` looks for DMA-BUF surfaces that can go to their own layers.
- If any active effect returns true from `blocksDirectScanout()`, the default for `Effect`, the whole scene is composited.
- Any surface drawn above the fullscreen window requires overlays or composition.
- The backend must have a scanout device, accept the buffer's format and modifier, and pass a presentation test. Otherwise KWin falls back to composition.

In [6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/scene/workspacescene.cpp) the same `blocksDirectScanout()` gate applies through `scanoutCandidates`, and a visible overlay item prevents primary scanout. The details of layer assignment differ between the two versions.

### Observed in the nested sandbox

The nested Wayland output exposes several overlay layers to KWin. When KWin assigned the fullscreen surface directly, the compositor stopped calling `paintScreen`.

| Path | Fullscreen state | Composition | Hidden background client |
| --- | --- | --- | --- |
| C | Previews on | Skipped | 60 fps |
| C | Previews suspended | Skipped | 0 fps |
| `native-qml` | Previews on | Composited, bar drawn over the window | 60 fps |
| `native-qml` | Previews suspended | Scene layer still assigned over the window | 0 fps |
| `native-draw` blocking | Previews on | Composited | 60 fps |
| `native-draw` allowing | Previews on | Skipped, previews no longer painted | 60 fps |
| `native-draw` fullscreen-aware | Previews released | Skipped | 0 fps |
| Any | Host unloaded | Skipped | n/a |

- C's dock sits below fullscreen windows, so scanout eligibility is preserved. Preview capture and hidden clients continue unless the shell suspends them.
- `native-qml`'s internal window is above fullscreen windows and must be hidden entirely while one is active.
- For `native-draw`, merely allowing scanout is incorrect because the previews disappear while their offscreen references remain. The workable policy releases previews and deactivates the effect during fullscreen.
- An effect that paints directly into the screen needs KWin to composite the area it draws. While it blocks scanout, desktop windows also lose overlay offloading.

Screenshots are rendered separately by KWin, so the `native-draw` allowing-mode screenshot still shows previews.

### Limits of the sandbox

The sandbox establishes KWin's candidate selection, the effect gate, layering and whether KWin skips composition on its nested backend. The headless virtual output has no scanout device and always composites. The nested backend did not report `presentedDirectScanoutItem`, so `compositedFrames` is the evidence used.

Validation on a physical display is deferred: DRM plane assignment and overlay limits, format and modifier compatibility, VRR and tearing, HDR, multi-GPU, and actual frame pacing and latency in games.

## Coexisting with a separate shell

This section is research only. No hybrid was built.

The idea is that the standalone shell draws chrome and handles input while a small compositor component paints previews into openings in the shell.

**Layering is solvable.** An effect can override `paintWindow` for the shell's surface and call `drawWindow` for each preview immediately before that surface. The shell leaves transparent openings and draws icons and controls over them. Windows above the shell then cover the previews correctly, and the clipping `deviceRegion` supplied for the shell applies. Alternatively the previews could be attached as scene items under the shell's `WindowItem`, which is more invasive. An OpenGL redraw cannot provide rounded clipping, perspective or per-item effects without further custom work, so spatial stacks would remain in Qt Quick or require an offscreen intermediate.

**Synchronisation is the main difficulty.**

- Layout sent over D-Bus or through [`iconGeometry`](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/window.cpp) is independent of the shell surface's commits. Animated movement would drift by at least a frame.
- A shell whose geometry stays fixed, with the compositor animating the previews inside it, avoids most drift at the cost of splitting ownership of behaviour.
- Frame-accurate placement needs layout state applied atomically with the shell's `wl_surface.commit`. [`set_minimized_geometry`](https://invent.kde.org/plasma/plasma-wayland-protocols/-/blob/master/src/protocols/plasma-window-management.xml) does not define itself as double-buffered with the panel's commit and carries one rectangle per window and panel. Attaching state to a surface commit would require a new protocol, which is a significant change.
- Input stays in the shell, so hit testing agrees only while both sides share the same geometry.
- Destruction is clean if the effect ties state to the shell's surface and the source windows.
- Scanout still requires the effect to deactivate during fullscreen.

A static strip of previews behind a shell's chrome looks feasible. Tightly animated, transformed and interactive previews are likely to expose synchronisation and layering problems without a protocol extension. The added coupling also weakens the case for an independent shell. The capture cost that remains after scheduling is recorded in [scheduling.md](scheduling.md).

## Costs of running code inside KWin

- **Crash isolation.** A crash or stall ends or freezes the session. Scripts and effects can be reloaded but cannot isolate faults.
- **Main thread.** KWin's QPA [disables `ThreadedOpenGL`](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/plugins/qpa/integration.cpp), so in-compositor Qt Quick work competes with composition and input.
- **API stability.** C++ plugins are tied to one KWin build through `EffectPluginFactory_iid`. `paintScreen` changed return type and `OffscreenQuickView` moved into the scene between 6.6 and 6.8, so `native-draw` would need a port for 26.04. The `org.kde.kwin` QML types were compatible across that range.
- **Composition.** Marking the screen transformed uses [`paintGenericScreen`](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/scene/workspacescene.cpp), which disables occlusion culling, and effects block scanout by default.
- **Layering and focus.** Internal windows take no keyboard focus, reserve no space and float above fullscreen windows.
- **Trust.** QML loaded into KWin has full access to windows and the session bus.

## Upstream KWin changes

These are the smallest identifiable changes that would help Black Swan and other users of the same APIs. None has been implemented or modified upstream.

| Change | Where | Benefit |
| --- | --- | --- |
| Pace hidden-window frame callbacks to the highest rate any offscreen consumer requests, and use the stream's `maxFramerate` | [`Window::refOffscreenRendering` and `maybeSendFrameCallback`](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/window.cpp), `WindowScreenCastSource` | Reduces work in hidden applications, the largest remaining cost |
| Optional downscaled window streams | `WindowScreenCastSource`: render with a reduced viewport scale into a smaller target. Opt-in through `zkde_screencast_unstable_v1` so existing consumers keep full size | Less fill and memory for thumbnails |
| Negotiate `SPA_META_SyncTimeline` in KPipeWire | [`pipewiresourcestream.cpp`](https://invent.kde.org/plasma/kpipewire/-/blob/v6.8.4/src/pipewiresourcestream.cpp) and its Qt consumer | Replaces `glFinish` with explicit sync |
| Expose maximum frame rate and requested size in QML | [`pipewiresourceitem.h`](https://invent.kde.org/plasma/kpipewire/-/blob/v6.8.4/src/pipewiresourceitem.h) forwarding to existing `PipeWireSourceStream` setters | Removes the need for a C++ wrapper |
| Size `WindowThumbnail` to its displayed area and release when inactive | `WindowThumbnailSource::update` and `WindowThumbnailItem` | Smaller textures for in-compositor thumbnails |
| Honour `excludeFromCapture` in window previews | `WindowThumbnailItem` and the window screencast request | Privacy enforced in one place |
| Let a privileged shell set window geometry | Plasma window management or an equivalent restricted interface | Removes the need to load a KWin script for responsiveness |

Pacing, explicit synchronisation and exposing the KPipeWire controls are the most valuable first contributions. Changing KWin's offscreen timing affects every screencast and thumbnail consumer, so default behaviour should stay unchanged. Any accepted change would reach Ubuntu users only with a later release.

## Rendering technology

| Technology | Assessment |
| --- | --- |
| Qt Quick | Default. Already imports DMA-BUF and GL textures and provides text, input and accessibility |
| Qt Quick 3D | Fallback within Qt, packaged in 26.04 universe as 6.10.2. Adds a pass through `Texture.sourceItem` |
| KWin native drawing | Cheapest measured redraw. Limited transforms and no UI facilities |
| Custom Vulkan | Must rebuild texture import, synchronisation, timing and UI infrastructure |
| Rust and wgpu | Same interop and UI costs; wgpu is absent from the 26.04 archive |
| Bevy or Godot | Game engines assume continuous frame loops and bring a second UI and input stack |

An external renderer would still need DMA-BUF import, explicit synchronisation and an output surface, while adding memory, startup, idle-power and frame-pacing concerns. Text rendering, input and accessibility would have to be duplicated or bridged. Qt and KWin also carry existing testing on older AMD and on NVIDIA. No measurable advantage for planar previews is apparent, so Black Swan borrows engine concepts such as budgets, level of detail and culling without adopting an engine.

## Performance requirements

The desktop must stay suitable for development, gaming, video, OBS, GPU-intensive creative work and older low-powered laptops. Each architectural decision should be assessed for CPU, GPU, GPU memory, system memory, idle power, application rendering frequency, frame pacing, input latency, direct scanout and responsiveness under pressure. M3.1 covers CPU, memory, update rate and preview latency in nested sessions, including 3D, shader and video workloads. M3.2 adds the cost of each capture mode and of scheduling. Idle power, input latency, game performance and pressure testing remain for native measurements. The M3 data remain the historical baseline in [m3-results](../../experiments/m3-results).

## Security and privacy

- Release every preview when the session locks. M3.2 implements this in the capture controller; see [scheduling.md](scheduling.md#security-and-privacy).
- Honour `excludeFromCapture` on every path. [`FilteredSceneView`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/filteredsceneview.cpp) hides excluded windows from output captures, but a preview copied into another surface is no longer that window.
- Provide a user policy for sensitive windows and for previews during screen sharing.
- Keep privileged compositor interfaces as narrow as upstream allows and do not widen them for convenience.
- Treat code loaded into KWin as fully trusted. `Scripting::loadDeclarativeScript` is reachable on the session bus, which Black Swan should not rely on as a product extension point.
- Keep extensions out of process and configuration limited to data.

## Language note

C++ and QML remain the experiment default. Rust services over D-Bus are the lowest-risk entry for discovery, monitoring, configuration and integrations; zbus 5.13.2 is packaged in 26.04. [CXX-Qt](https://github.com/KDAB/cxx-qt) supports Qt 6 but is absent from the 26.04 archive and adds a mixed build. Rust-native GUI frameworks would replace the KWin integration. Code inside KWin remains C++ or QML. The production choice is deferred to M3.5.

## Decision

M3.1 recommended the standalone Qt Quick shell on KWin with PipeWire previews. That path became the production architecture. M3.2 continued on it, and its scheduling results are in [scheduling.md](scheduling.md).

Both native probes exceeded the 50% investigation target at 10 and 20 windows. That target was treated as a prompt for examination, and the wider trade-offs favour remaining with C for now:

- The absolute saving of roughly a third to half of one core was measured with synthetic windows that repaint entirely at 60 fps. Typical desktop content updates less often, and scheduling in M3.2 reduced the same costs.
- Hidden applications kept about 84% of a core busy on every path, which native rendering does not address.
- A native path moves the shell or part of it into KWin, losing crash isolation and exposing the session to faults.
- `native-qml` needs workarounds for layering, exclusive space, keyboard focus and fullscreen. `native-draw` needs a complete UI layer, perspective handling, accessibility and a port across KWin releases.
- Gaming needs fullscreen suspension on every path, and C already preserves scanout eligibility.
- With 3D and video sources, visible applications kept their frame rates, and limiting C's previews to 10 updates per second reduced its overhead to near `native-draw`'s.
- The GPU-load increase in `glFinish` cost is the strongest new argument for native previews. Suspending previews during fullscreen and upstream explicit synchronisation both address it on the C path.

Compositor-native previews remain a fallback if scheduling cannot bring capture cost to an acceptable level on target hardware, particularly the AMD A9 laptop. Upstream pacing and KPipeWire control exposure are the preferred ways to reduce cost without maintaining a fork.
