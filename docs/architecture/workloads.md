# Workloads

This document records what each candidate must support for Black Swan's target workloads and what is known so far. It is screening evidence gathered on 29 December 2026. No workload has been run on Ubuntu 26.04 and no performance numbers exist yet.

Candidates are compared as packaged in Ubuntu 26.04:

- **A-X11** and **A-WL:** [Enlightenment 0.27.1](enlightenment.md)
- **B:** [KDE Plasma and KWin 6.6.7](kwin.md)
- **C1:** [independent Qt 6 shell on KWin](custom-shell.md#c1-qt-6-shell-on-kwin)

C1 shares KWin and the KDE portal with B, so differences between them are mostly about which session services are present.

## Shared platform dependencies

Several requirements depend on Ubuntu, drivers or applications more than on the desktop.

| Dependency | Ubuntu 26.04 | Implication |
| --- | --- | --- |
| Mesa | 26.2.4 (main) | AMD graphics, VA-API and Vulkan through RADV |
| NVIDIA driver | 580 and 595 (restricted), 610 (multiverse) | Proprietary userspace and licensing |
| Vulkan loader | 1.4.341.0 (main) | |
| Xorg and XWayland | Xorg 21.1.22, XWayland 24.1.10 (main) | |
| PipeWire and WirePlumber | 1.6.2 and 0.5.13 (main) | Audio, MIDI and capture streams |
| xdg-desktop-portal | 1.21.1 (main) | Backend depends on the desktop |
| Steam | `steam-installer` (multiverse) | Proprietary client |
| Firefox and Chromium | Snap transitional packages | Some capture and theming behaviour depends on the snap |
| VS Code, Cursor, Zed, Postman, Spotify, Discord, Reaper | Not provided as the familiar applications in the archive | Vendor packages, Flatpak, Snap or Steam are required |
| Godot | Only `godot3` 3.6.2 | Godot 4 comes from upstream or Steam |
| Blender | 5.0.1 (universe), built with CUDA, OptiX and HIP on amd64 | [Build rules](https://launchpad.net/ubuntu/+source/blender/5.0.1+dfsg-1ubuntu1) enable those backends |
| HIP runtime | `rocm-hipamd` 7.1.0 (universe) | Hardware support is limited by ROCm's own GPU list |

Explicit synchronisation, VRR and HDR are compositor features combined with driver and display support. Tablets, controllers and audio devices are handled by the kernel and libinput before the desktop sees them.

## Desktop capabilities compared

| Capability | A-X11 | A-WL | B | C1 |
| --- | --- | --- | --- | --- |
| X11 applications | Native | XWayland | XWayland | XWayland |
| Screen capture for applications | X11 | None | Portal | Portal |
| Window capture for applications | X11 composite | None | Portal | Portal |
| RemoteDesktop portal | Not needed | None | Yes | Yes |
| GlobalShortcuts portal | Not needed | None | Yes | Yes |
| Text input for IME | XIM or toolkit IME | text-input v1 | text-input v2 and v3 | Same as B |
| Fractional per-output scaling | Limited by X11 | None | Yes | Yes |
| Explicit sync | Not applicable | None | Yes | Yes |
| Tearing control | Driver dependent | None | Yes | Yes |
| Variable refresh rate | Limited by X11 | None found | Per output | Per output |
| HDR and colour management | ICC through X11 | None | Yes | Yes |
| Tablet input | XInput | No tablet protocol | tablet v2 | tablet v2 |
| Notifications, polkit, tray | Upstream modules | Upstream modules | Upstream | Must be assembled |

Sources are in the candidate documents. Enlightenment master addresses some of the A-WL gaps but is unreleased.

## A. Development and operations

Representative software: Zed, Cursor, Visual Studio Code, Firefox, Chromium, terminals, tmux, SSH, Docker, Git, Postman, Grafana and local servers.

| Area | Findings |
| --- | --- |
| Accelerated editors and Electron | Zed renders with the GPU, and Electron applications depend on Chromium's Wayland or XWayland backend. B and C1 have the protocols these expect. A-WL lacks viewporter and modern xdg-shell versions, so failures or blurry scaling are plausible. A-X11 is conventional X11. |
| Clipboard and drag and drop | A-X11 relies on X11 clients. A-WL has the core protocol without primary selection. B and C1 have primary selection, data control and toplevel drag. C1 lacks clipboard history until a replacement is chosen. |
| Shortcuts | Desktop bindings should use Super to avoid editor conflicts. Remote desktop and VM clients benefit from shortcuts inhibit, present in B and C1. Applications requesting global hotkeys on Wayland need the GlobalShortcuts portal, which only B and C1 have. |
| Terminals and background work | Sessions, long-running commands, file monitoring and local servers are independent of the desktop. Keeping a window's jobs alive after closing it belongs to tmux or systemd. |
| Containers | Docker access is through its socket regardless of desktop. Exposing containers in Services is an integration concern. |
| Remote desktop | A-X11 can use X11 remote tools. A-WL has no capture path. B provides [KRdp](https://invent.kde.org/plasma/krdp) and the RemoteDesktop portal. C1 can reuse `krdpserver`. |
| Responsiveness while compiling | Depends on scheduling and the compositor's main loop. Unmeasured for every candidate. |
| Notifications | A and B provide a daemon. C1 needs one. |

## B. Gaming and media consumption

Representative software: Steam, Proton, Cyberpunk 2077, World of Warcraft through Lutris or similar, native Vulkan and OpenGL games, VLC, mpv, Spotify, YouTube and Discord.

### Attribution

A failure in this workload should be sorted before it is blamed on the desktop.

- **Desktop:** presentation path, fullscreen handling, pointer capture, scaling, multi-monitor behaviour, tearing control, VRR policy and focus.
- **Driver:** NVIDIA or Mesa regressions, Vulkan extensions, VRAM management and suspend reliability.
- **Game or compatibility layer:** Proton, DXVK, VKD3D-Proton, launchers and per-game bugs.
- **Anti-cheat:** publisher policy. No desktop choice fixes a game whose anti-cheat refuses Linux.

### Desktop features

| Area | A-X11 | A-WL | B and C1 |
| --- | --- | --- | --- |
| Native Wayland games | Not available | Older protocol set | Current protocol set |
| XWayland and Proton | Native X11 | XWayland present, untested | XWayland; Steam Deck's desktop mode is Plasma |
| Fullscreen bypass | Compositing is disabled for fullscreen clients | Hardware planes off by default | Direct scanout |
| Frame pacing and latency | Unmeasured | Unmeasured; no presentation feedback | Unmeasured; fifo and presentation protocols |
| Mouse capture and raw input | X11 grabs and XInput | Pointer constraints and relative pointer | Pointer constraints, relative pointer and pointer warp |
| Multi-monitor and mixed refresh | One X screen with shared constraints | Output handling untested | Independent outputs |
| Scaling | X11 limits | No per-output fractional scaling protocol | Per-output fractional scaling |
| VRR and HDR | Limited | Not found | Supported by KWin 6.6.7 |
| Controllers | Kernel and Steam Input | Kernel and Steam Input | Kernel and Steam Input |
| Overlays | Steam and MangoHud | Untested | Steam and MangoHud run inside the game |

Input latency, frame pacing and latency differences between these desktops need native measurement. VRR, HDR and mixed refresh rates cannot be checked on the current displays.

### Media playback

Hardware decoding is performed by the player, browser and driver. On NVIDIA, browser decoding commonly needs [nvidia-vaapi-driver](https://github.com/elFarto/nvidia-vaapi-driver), which is in 26.04 at 0.0.14. The desktop affects how decoded frames reach the screen. A-WL is the only option whose presentation path is questionable.

DRM-protected streaming through Widevine is controlled by the browser and the service. On Linux streams are often limited to lower resolutions, and the desktop cannot change that.

Spotify is a good MPRIS test case. Discord and similar clients depend on screen-sharing portals on Wayland and on global shortcut support for push-to-talk.

Suspend and resume involve the driver, kernel and logind. They need native testing per candidate.

### Optional gamescope session

[gamescope](https://github.com/ValveSoftware/gamescope) 3.16.20 is in 26.04 `multiverse`. It can run standalone on DRM as a dedicated session or nested inside a desktop, and it offers FSR upscaling and a configurable virtual display.

Potential benefits:

- One predictable fullscreen environment for games that misbehave with desktop window management.
- Upscaling, frame limiting and a fixed virtual resolution independent of the desktop.
- Compositing on asynchronous Vulkan compute, which upstream presents as a latency benefit.

Costs and limits:

- A standalone gamescope session replaces the desktop. Black Swan's taskbar, Services and multitasking are absent inside it.
- Nested gamescope adds another compositing layer.
- Upstream support centres on AMD and Intel; NVIDIA requires the proprietary driver with modesetting.

Treat gamescope as an optional convenience for users, not as a substitute for good desktop gaming support. Decide after native comparisons on a surviving candidate.

## C. Media production

Representative software: Blender, OBS Studio, Krita, Godot, Kdenlive, Inkscape, Reaper, Audacity and GIMP.

| Area | Findings |
| --- | --- |
| GPU interfaces and viewports | GTK, Qt and application renderers need working GPU buffer sharing. B and C1 provide it. A-WL is untested. |
| CUDA, OptiX, HIP rendering | Offscreen compute. The desktop matters mainly for contention with the GPU and for reliable drivers. |
| OBS capture | [OBS 32.1](https://github.com/obsproject/obs-studio/blob/32.1.0/plugins/linux-pipewire/screencast-portal.c) offers Wayland window capture only if the portal advertises window sources. B and C1 do. A-WL offers none. On A-X11 OBS uses [X11 capture](https://github.com/obsproject/obs-studio/blob/32.1.0/plugins/linux-capture/linux-capture.c). |
| OBS game capture | Third-party [obs-vkcapture](https://github.com/nowrep/obs-vkcapture) hooks Vulkan and OpenGL inside the game. It is not in 26.04 and is available as a Flatpak plugin. |
| Encoding | NVENC comes with the NVIDIA driver (`libnvidia-encode-580`). VA-API comes with Mesa. Both are independent of the desktop. |
| Screen sharing | Same capture paths as OBS. Applications may need their own portal support to be enabled. |
| Colour management and HDR | B and C1 support ICC profiles and HDR per output. A-X11 uses traditional X11 ICC handling. A-WL has neither. |
| Tablets | KWin supports tablet v2 and pressure reaches applications through it. A-X11 uses XInput. A-WL has no tablet protocol. |
| Audio and MIDI | PipeWire provides routing, JACK compatibility and MIDI. Low latency depends on driver setup and real-time scheduling rather than the desktop. |
| Multiple windows and tool palettes | All four are stacking desktops. Floating palettes should not each fill the taskbar, so transient and utility windows need filtering. |
| Fullscreen previews | Previewing a fullscreen application while it is hidden requires hiding to be defined and may prevent direct scanout. |
| GPU memory pressure | Captured previews add full-size buffers on B and C1. Measure before enabling many previews on constrained GPUs. |
| Responsiveness during rendering | Unmeasured. KWin asks for a high-priority GPU context. |

## D. Mixed workloads

These scenarios are proposed for native testing of surviving candidates. Each compares the stock desktop, Black Swan with previews off, and Black Swan with previews on.

| Scenario | Applications | Main pressure | Observe |
| --- | --- | --- | --- |
| Web development | Zed, Docker, Firefox, terminal, Spotify | CPU, RAM | Typing and switching responsiveness, MPRIS controls |
| Game development | Godot, Blender, Krita, Firefox | GPU, VRAM | Viewport responsiveness, tablet input |
| Streaming | Demanding game, OBS, Discord | GPU, VRAM, encoder | Game 1% lows, OBS rendering and encoding lag |
| Infrastructure management | Grafana, several SSH sessions, terminal, browser | Many windows | Taskbar overflow, clipboard, hotkeys |
| Creative production | Blender GPU render, video playback, text editing | GPU saturation | Desktop responsiveness, video dropped frames, render time |
| Studio workflow | Blender, Zed, Firefox, OBS, file synchronisation | CPU, RAM, storage | Preview cost while recording, storage contention |

Synthetic load can isolate CPU, RAM, GPU, VRAM and storage pressure. The shared `gpu-load` scenario is only a functional starting point.

### Preview overhead hypothesis

Persistent previews can add cost during these workloads in three ways:

1. Hidden applications keep rendering.
2. The compositor copies or redraws window contents for each preview.
3. The shell composites the previews, and a visible taskbar overlay may prevent direct scanout.

Mitigations to evaluate on a surviving candidate include damage-driven updates, a low background frame rate, a higher rate on hover, cached frames for minimized applications, suspension while a fullscreen game or render is active, a battery-saving mode, and replacing some previews with capability widgets. M3 measured suspension and, on KWin, stream rate limiting in a nested session; see [live-previews.md](live-previews.md#performance). Workload-level effects remain unmeasured.

## Screening summary

| Workload | A-X11 | A-WL | B | C1 |
| --- | --- | --- | --- | --- |
| Development | Viable on X11 | Gaps | Viable | Viable once services are assembled |
| Gaming and media | Viable with X11 limits | Uncertain, blocked on NVIDIA | Viable | Viable |
| Media production | Viable with X11 limits | Blocked by capture and tablet gaps | Viable | Viable |
| Mixed load with previews | Unknown | Unknown | Unknown | Unknown |

## Required experiments

- In the Ubuntu VM: OBS capture source availability, clipboard and drag and drop between Wayland and XWayland clients, and Zed plus an Electron application.
- On native hardware: the mixed scenarios, Steam and Proton games, NVIDIA suspend and resume, and preview overhead.
- On the AMD A9 laptop: basic desktop responsiveness with one and five previews.
