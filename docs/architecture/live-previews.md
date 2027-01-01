# Live window previews (M3)

**Historical experiment.** M3 compared preview implementations on Enlightenment, Plasma and an independent KWin shell. The current capture path is the production shell described in [scheduling.md](scheduling.md) and [specification.md](../specification.md).

M3 implemented a minimal taskbar of persistent previews of real application windows on each candidate. The interaction follows the [Cygnet prototype](<../../prototypes/desktop/Cygnet v0.1.html>); appearance was secondary.

Experiments ran on 29 December 2026 in 1280x720 nested sessions on the [development workstation](../development/environment.md) with Enlightenment 0.28.0, KWin and Plasma 6.8.4 and Qt 6.12.1. Nothing here was run on Ubuntu 26.04. Launch instructions are in [experiments/M3.md](../../experiments/M3.md) and raw results in [experiments/m3-results](../../experiments/m3-results).

| Candidate | Implementation |
| --- | --- |
| A-WL | Enlightenment module on the nested Wayland backend |
| A-X11 | The same module on Enlightenment X11 inside rootful XWayland |
| B | Plasma applet in a floating panel hosted by `plasmashell` on KWin |
| C | Standalone Qt 6 shell on KWin without `plasmashell` |

No upstream project was patched.

## Capability matrix

| Capability | A-WL | A-X11 | B | C |
| --- | --- | --- | --- | --- |
| Automated checks passed | 28/28 | 28/28 | 28/28 | 32/32 |
| Window discovery | Yes | Yes | Yes | Yes |
| Application identity and icons | Yes | Yes | Yes | Yes |
| Correct aspect ratio | Yes | Yes | Yes | Yes |
| Activation by click | Yes | Yes | Yes | Yes |
| Minimize and restore | Yes | Yes | Yes | Yes |
| Close | Yes | Yes | Yes | Yes |
| Several windows of one application | Yes | Yes | Yes | Yes |
| Dynamic creation and destruction | Yes | Yes | Yes | Yes |
| Resizing | Yes | Yes | Yes | Yes |
| Windows on other workspaces | Yes | Yes | Yes | Yes |
| Contextual window controls | Menu | Menu | Menu and hover buttons | Menu and hover buttons |
| Restarted application | Yes | Yes | Yes | Yes |

Application identity is the desktop entry or window class reported by the platform. The check for icons confirms that an icon was supplied. For the QML probe runtime on A-WL that icon was a generic fallback.

### Preview classification

Values are preview updates per second, with the number of distinct images observed in parentheses. Each observation took 9 to 12 samples over 2 to 2.5 seconds.

| Scenario | A-WL | A-X11 | B | C |
| --- | --- | --- | --- | --- |
| Static application | Available, no updates | Available, no updates | Available, no updates | Available, no updates |
| Animated, visible | Texture 63/s (10) | Texture 60/s (10) | Stream 55/s (10) | Stream 55/s (9) |
| Animated, fully obscured | Texture 62/s (10) | **Cached last frame** | Stream 60/s (9) | Stream 58/s (10) |
| Animated, minimized | Texture 62/s (10) | Texture 60/s (10) | Stream 60/s (9) | Stream 59/s (9) |
| Animated, other workspace | Texture 62/s (10) | Texture 60/s (10) | Stream 60/s (9) | Stream 60/s (9) |
| Terminal, visible and minimized | Texture about 20/s | Texture about 20/s | Stream about 20/s | Stream about 20/s |
| Video, visible and minimized | Texture 30/s | Texture 30/s | Stream 30/s | Stream 30/s |
| Resumed while minimized | Texture 62/s (10) | **Cached last frame** | Stream 60/s (9) | Stream 59/s (9) |
| Eight simultaneous previews | All live | All live | All live | All live |

Texture is a live compositor texture and Stream is a live captured stream.

On A-X11 the obscured window still generated damage notifications at 60/s, but the mirror kept one image. This is why liveness requires both an advancing counter and changing pixels. Both A-X11 limitations come from upstream compositor behaviour described in [enlightenment.md](enlightenment.md#live-window-previews).

Neither implementation substitutes a cached frame. When a preview is suspended or unavailable its cell shows "off" or "n/a".

### Screenshots

| Candidate | Probes | Mixed | Many windows |
| --- | --- | --- | --- |
| A-WL | ![A-WL probes](../../experiments/m3-results/screenshots/enlightenment-probes.jpg) | ![A-WL mixed](../../experiments/m3-results/screenshots/enlightenment-mixed.jpg) | ![A-WL many](../../experiments/m3-results/screenshots/enlightenment-many.jpg) |
| A-X11 | ![A-X11 probes](../../experiments/m3-results/screenshots/enlightenment-x11-probes.jpg) | ![A-X11 mixed](../../experiments/m3-results/screenshots/enlightenment-x11-mixed.jpg) | ![A-X11 many](../../experiments/m3-results/screenshots/enlightenment-x11-many.jpg) |
| B | ![B probes](../../experiments/m3-results/screenshots/plasma-probes.jpg) | ![B mixed](../../experiments/m3-results/screenshots/plasma-mixed.jpg) | ![B many](../../experiments/m3-results/screenshots/plasma-many.jpg) |
| C | ![C probes](../../experiments/m3-results/screenshots/shell-probes.jpg) | ![C mixed](../../experiments/m3-results/screenshots/shell-mixed.jpg) | ![C many](../../experiments/m3-results/screenshots/shell-many.jpg) |

Minimized, obscured and other-workspace screenshots are also in [`screenshots/`](../../experiments/m3-results/screenshots).

## Implementation comparison

| Aspect | A. Enlightenment | B. Plasma applet | C. Standalone shell |
| --- | --- | --- | --- |
| Size | About 620 lines of C plus profile setup | About 400 lines of shared QML and 50 lines of applet and layout code | The same shared QML plus about 100 lines of C++, QML and metadata |
| Test-only code | About 340 lines of C | About 310 lines of C++ harness | Same harness |
| Dependencies | Enlightenment and EFL | KWin, plasmashell, kactivitymanagerd, Qt 6 Quick, task manager, KPipeWire, Kirigami | KWin, Qt 6 Quick, task manager, KPipeWire, Kirigami, layer-shell-qt |
| Public APIs | `E_API` module, client, compositor mirror, desk, zone obstacle and menu functions; Evas | `Plasma/Applet`, Qt Quick, Kirigami, `org.kde.taskmanager`, `org.kde.pipewire` | Qt Quick, layer-shell-qt and the same KDE QML modules |
| Private APIs | Compositor smart callbacks `dirty` and `client_resize` (test and layout). Layout of `E_Client` internals | Underneath the wrappers, `org_kde_plasma_window_management`, `org_kde_plasma_virtual_desktop_management` and `zkde_screencast_unstable_v1` | Same wrappers and protocols as B |
| Privileges | Runs inside the compositor | Inherited from `plasmashell` | Direct access to KWin's privileged interfaces; a matching `.desktop` entry on 6.6 and 6.7 |
| Compositor integration | In-process module | Out of process, behind Plasma's wrappers | Out of process, behind the same wrappers |
| Upstream modification | None for A-WL 0.28.0. X11 obscured previews and 0.27.1 X11 minimized previews need an upstream change | None for the observed behaviour | None for the observed behaviour |
| Release compatibility | Rebuilt per release. The module directory is versioned (`linux-gnu-x86_64-0.28.0`). Source compiled against 0.27.1 headers | Every QML property and method used exists in 6.6.7. Plasma QML modules carry no long-term stability promise | Same as B |
| Texture handling | Shared client image | Each frame is rendered into a separate full-size buffer, which is then shared with the shell as a DMA-BUF | Same as B |
| Extra rendering work | Scaling each mirror onto the canvas. Hidden windows keep producing frames | A full-resolution offscreen render per damaged window frame, then scaling in the shell. Hidden windows keep producing frames | Same as B |

### Enlightenment versions

- **Ubuntu 26.04 (0.27.1):** the module compiles against these headers. The Wayland mirror code matches 0.28.0, and a 0.28.0 run without the newer iconic reference still kept minimized Wayland previews live. On X11, 0.27.1 hides every iconified client even when a mirror exists, so minimized previews are expected to freeze. None of this was executed on 0.27.1.
- **0.28.0:** everything observed in M3. Adds `e_comp_object_iconic_preview_add`, which the module enables only when the installed header declares it.
- **Master:** adds a newer xdg_wm_base with a suspended state and clears that state while a preview holds an iconic reference. The module already holds this reference.

Out-of-tree modules must be compiled with `-DHAVE_CONFIG_H=1`. Without it `E_Client` has a different layout and the module silently reads the wrong fields.

### Observed limitations

- **A-WL:** Konsole is drawn with skewed rows by the compositor itself, and the preview faithfully mirrors that. Alacritty failed to connect, mpv showed a black window and GTK terminals coincided with intermittent compositor crashes. The crash was reproduced in stock Enlightenment, so it is an upstream stability issue in this backend.
- **A-X11:** Enlightenment sometimes kept a probe's initial window title. The harness identifies probes by process.
- **B:** the Plasma panel spanned the full width despite a fit length mode.
- **B and C:** the restart step recorded client and preview rates near 40 fps while every other step was near 60 fps. The cause was not investigated.
- Click and menu tests inject events or call the menu directly. The KWin hover buttons and context menu placement were not exercised with a physical pointer.

## Standalone shell integration

- **Required KDE components:** KWin, `libtaskmanager` from plasma-workspace, KPipeWire, layer-shell-qt, Kirigami and the KDE Frameworks they load. About 50 KDE libraries were mapped into the shell, including KIO and Plasma Activities.
- **plasmashell:** absent. The session contained KWin, XWayland, the shell and the sandbox services.
- **Functionality lost:** notifications, the visible system tray, Plasma panels and applets, and clipboard history. `plasmashell` also needs `kactivitymanagerd`; the shell runs without it. `kglobalaccel` was still present. In B, starting `plasmashell` also launched Akonadi.
- **Independent restart:** yes. After the shell was stopped and started again, KWin and the client kept running, the minimized window was rediscovered and its preview was live. While the shell was gone that client dropped to 0 fps.
- **Private protocols:** previews depend on `zkde_screencast_unstable_v1` and window control on `org_kde_plasma_window_management`, both through Plasma's wrappers.
- **Portals:** xdg-desktop-portal-kde started. ScreenCast, Screenshot, FileChooser, RemoteDesktop and GlobalShortcuts interfaces answered, Settings returned a value and a ScreenCast session was created. An interactive capture flow was not run.
- **Adapter:** yes. [`KWinAdapter`](../../src/platform/kwin/qml/BlackSwan/KWinAdapter.qml), `KWinWindow` and `KWinPreview` total about 140 lines. [`TaskBar`](../../experiments/kwin/qml/BlackSwan/TaskBar.qml) and `TaskCell` use only that neutral interface, and B and C share both unchanged.

## Performance

These are single, preliminary measurements. Each sample covers 5 seconds. Every window was an animated 480x320 probe redrawing its whole surface at 60 fps, which is a demanding case. CPU is expressed as a percentage of one core.

Both Enlightenment sessions composited in software (`wayland_shm` and `software_x11`). On A-WL the probes themselves rendered with Mesa llvmpipe, so client costs there are not comparable with the other sessions.

### Cost of visible previews

Increment is compositor, shell and PipeWire CPU with previews on minus the same session with previews suspended. Memory is the difference in total proportional set size.

| Windows | A-WL CPU / MiB | A-X11 CPU / MiB | B CPU / MiB | C CPU / MiB |
| --- | --- | --- | --- | --- |
| 1 | 0.8% / 0.2 | 1.0% / 0.7 | 12.4% / 12.8 | 12.8% / 5.0 |
| 5 | 2.4% / 0.9 | 2.2% / -0.7 | 23.6% / 8.5 | 21.8% / 10.5 |
| 10 | 3.0% / 0.6 | 2.0% / 1.2 | 35.0% / 25.3 | 29.6% / 27.2 |
| 20 | 3.0% / -3.7 | 2.0% / -0.9 | 51.4% / 43.5 | 53.4% / 32.6 |

Preview update rates were 58 to 60 per second on A and 55 to 60 per second on B and C at every window count. Memory differences are lower bounds because released allocations can remain in the process.

Enlightenment's mirrored previews added little cost while the window was visible, although A-X11 obscured previews were not actually refreshing. KWin's captured previews cost about 12–13% of a core for the first preview and about 2% for each additional one, split between KWin and the shell. Memory growth on B and C came largely from PipeWire.

### Hidden previews and throttling

Twenty minimized windows:

| State | A-WL | A-X11 | B | C |
| --- | --- | --- | --- | --- |
| Previews on, total CPU | 751% | 128% | 149% | 152% |
| Previews suspended, total CPU | 14% | 55% | 13% | 18% |
| Streams limited to 10/s, total CPU | n/a | n/a | 109% | 112% |

Live previews of hidden windows keep those applications rendering. Most of the added cost is in the applications.

Limiting KWin streams to 10 frames per second reduced compositor and shell CPU from about 66% to 25–29%, but the hidden clients continued rendering at full cost. Requesting a 160x120 stream on 6.8.4 still produced full 480x356 frames. Enlightenment offers no rate control for previews.

### Latency

Time from a probe changing colour to the first observed preview update showing that colour. Values are median and maximum over nine changes.

| Candidate | Visible | Minimized |
| --- | --- | --- |
| A-WL | 11 ms (12) | 11 ms (13) |
| A-X11 | 18 ms (20) | 18 ms (18) |
| B | 15 ms (21) | 18 ms (19) |
| C | 12 ms (18) | 14 ms (22) |

A samples the mirror after the compositor renders. B and C sample the shell window after it swaps. All candidates stayed within roughly one frame at 60 Hz.

### GPU

Per-process GPU figures were taken from `nvidia-smi` for processes in the sandbox. Utilisation samples were too erratic to compare, partly because the GPU clocked down during the runs. Reported GPU memory was effectively unchanged between previews on and off, around 305 MiB for C at 20 windows, with most of it held by the clients. No GPU process was observed on A-WL.

### Session footprint

With no windows open, total session memory was 110 MiB on A-WL, 193 MiB on A-X11 (including XWayland), 671 MiB on B and 271 MiB on C. B's figure includes 244 MiB of background services, among them Akonadi.

## Recommendation for M4

**Progress B and C together on the shared KWin adapter. Pause A.**

B and C demonstrated every requested preview behaviour with one implementation of about 400 lines of QML, in a process separate from the compositor, on a compositor that already meets the capability screening. The same preview cost applies to both, so M4 can add the remaining experiment work once and decide between a Plasma-hosted and a standalone shell afterwards.

C is the more controlled host for an independent shell and used less session memory. B inherits notifications, tray and session integration. Keeping both candidates feasible costs little while they share the adapter.

A shows that in-compositor previews can be very cheap. Its Wayland backend was unstable and rendered applications in software or incorrectly in these sessions, and its X11 path froze obscured previews and, on 0.27.1, lacks live minimized previews. Fixing those points would require upstream work or reliance on unreleased Enlightenment. A can be reconsidered when a released Enlightenment includes the current Wayland improvements.

Open items carried forward:

- Run the KWin adapter on Ubuntu 26.04 with Plasma 6.6.7.
- Hidden windows now default to labelled intermittent previews. The comparison with rate limits and cached frames is in [scheduling.md](scheduling.md).
- Verify pointer interaction with the hover controls and context menu.

The compositor-native rendering investigation that followed is in [rendering.md](rendering.md), and presentation design is in [presentation.md](presentation.md).
