# M3.5 Increment 5 — Desktop experience, appearance and Services

Recorded on 30 December 2026 on the Ubuntu Yoga workstation. Nested sessions used KWin 6.6.7. The host Plasma session, wallpaper, appearance, audio, network and power configuration were left unchanged. The Cygnet v0.1 prototype SHA-256 is still `5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d`. A populated visible nested 1280x720 session is left running for manual review, with Kate, Konsole, Dolphin and System Settings.

This increment establishes wallpaper, a desktop context menu, the fuller Services manager, Appearance settings and three evaluation treatments. It does not choose a new default visual direction. Public screenshots in `docs/screenshots/` still show the previously approved desktop.

Screenshots of the running nested desktop are in [1280x720](1280x720) and [1920x1080](1920x1080). Measurements are in [measure-1280x720.json](measure-1280x720.json). Sequential regression results are in [regression](regression).

## Interaction choice

Services keeps the compact taskbar launcher as the first surface. Search is immediate and keyboard-first. Open Services enters the manager. Process enumeration does not start until Overview, Performance, Users or Details is visible.

The manager is one conventional window. Reopening it raises the same instance. It appears in the taskbar as a normal window with a live preview.

## Recommended wallpaper

`DSC_0080.JPG` is the recommended default. It is the Perth dusk skyline: dark water, city lights and a restrained sky that sits with the current dark taskbar without competing with live previews. The collection is repository photography. No generated imagery was added.

## Visual treatments

Treatments share one desktop. They change tokens in `Look.qml`. Baseline remains the running default.

| Treatment | Character | Review notes |
| --- | --- | --- |
| Baseline | Current native appearance | Opaque floating bar, 6 px radius, readable previews. |
| Refined Cygnet | Darker chrome, 10 px radius, accent-tinted line | Closest evolution of the HTML prototype. Difference from baseline is modest. |
| Glass | Translucent surfaces, 16 px radius | Wallpaper shows through the empty taskbar. Nested KWin reports the blur effect loaded; this treatment currently uses alpha, not a measured blur region. |
| Classic workstation | Square corners, 2 px light border, compact type | Strongest contrast and the most utilitarian reading. |

Recommended direction for later review: keep baseline until Paul chooses. If a new default is wanted, Refined Cygnet is the smallest change from the current desktop; Glass is the most atmospheric; Classic is the most distinct.

## Functional acceptance

| Area | Result | Kind | Notes |
| --- | --- | --- | --- |
| Default wallpaper | Passed | Internal command | Nested sessions resolve `DSC_0080.JPG`. |
| Wallpaper modes and restore | Passed | Internal command | Fit persists; missing files are reported; restore returns fill and the default image. |
| Desktop context menu | Passed | Visual review | Empty-desktop shots show Change wallpaper, Appearance, Display, Taskbar, terminal, file manager and Services. |
| Compact launcher | Passed | User input | Search field and Open Services remain on the first surface. |
| Services manager | Passed | Internal command | One window; reopen raises the same instance. |
| Programs catalogue | Passed | Visual review | 163 installed desktop entries; Preview, Icon and Hidden remain available. |
| Overview | Passed | Visual review | Applications are grouped only when a window PID matches a process. CPU uses a second sample. |
| Settings categories | Passed | Visual review | Appearance, Wallpaper, Taskbar and working KDE modules. |
| Appearance | Passed | Internal command | Wallpaper thumbnails, colour scheme, accent, icons, fonts, animations and treatments. Lower controls scroll at 1280x720. |
| System units | Passed | Visual review | Nested sessions report services unavailable and do not touch host units. |
| Startup | Passed | Visual review | XDG autostart entries from the nested environment, with enable and disable. |
| Performance | Passed | Visual review | CPU, memory, swap, disk and network from `/proc`. GPU is unavailable in this nested session. |
| Users and Details | Passed | Visual review | Nested uid is shown as `paul`. Process rows include PID, owner, CPU and RSS. |
| Taskbar height | Passed | Internal command | 148 px then restore to 136 px. |
| Treatments | Passed | Visual review | Baseline, Cygnet, Glass and Classic captured at both sizes. |
| Light scheme | Passed | Visual review | Services and the taskbar follow the light scheme. Already-open application windows keep the scheme they started with. |
| Sequential regression | Passed | Internal command | `m342.py regression` passed at 1280x720 and 1920x1080. `m37.py test` passed 30 checks at each size. Specification references: 341 at each size. |
| Coarse-pointer overlay | Unverified | Unverified | Nested session reported hover effects. `touch_controls_follow_hover_capability` was skipped and is not a pass. |
| Screencast | Deferred | Deferred | ffmpeg is present; a kept nested screencast was not recorded in this pass. |
| systemd lifecycle actions | Unverified | Unverified | Nested dummy system bus cannot list units. Mutations are refused when `BLACKSWAN_RUN=/run/blackswan` and `HOME=/home/blackswan`. |
| Compositor blur | Unverified | Unverified | Blur is loaded. No blur region was attached or measured. |

## Measurements

Headless nested 1280x720, production providers. Increment 4 production baseline: shell PSS 78.2 MiB, session PSS 177.0 MiB, idle shell CPU 0.0%.

| State | Shell PSS | Session PSS | Shell CPU |
| --- | --- | --- | --- |
| Idle, Services closed | 94.5 MiB | 214.3 MiB | 1.5% |
| Programs open | 114.9 MiB | 240.1 MiB | 25.0% |
| Overview open | 117.1 MiB | 242.2 MiB | 22.5% |
| Performance open | 117.4 MiB | 242.9 MiB | 20.0% |
| Closed again | 113.1 MiB | 234.9 MiB | 1.0% |
| Glass idle | 113.1 MiB | 235.6 MiB | 1.0% |
| Solid background | 113.1 MiB | 235.7 MiB | 1.0% |

Opening Programs took 0.51 s. Switching to Overview took 0.27 s. Reopening the manager took 0.22 s. Wallpaper decode is limited to the output size; idle shell memory rose about 16 MiB from the Increment 4 baseline. Opening Services adds a live taskbar preview of the manager, which accounts for much of the CPU while the window is open. Sampling stays off when those views are closed.

GPU busy percent was unavailable. No extra background daemon was started.

## Defects and limitations

- Appearance at 1280x720 needs scrolling to reach icon theme, fonts, animations and treatments.
- Nested Overview reports the host uid name `paul`.
- Nested systemd is unavailable on the dummy system bus.
- Nested GPU activity is unavailable.
- Glass currently uses translucency. Blur cost was not measured.
- Process CPU is 0.0% on the first sample, before a delta exists.
- Application windows already open do not all restyle immediately when the colour scheme changes.
- Public screenshots were left unchanged pending visual review.
- Inspect, application history and a shared object model remain deferred. The manager has no empty pages for them.

## Architectural decisions for review

- The compact launcher remains the first Services surface. The manager is a separate conventional window.
- Wallpaper, appearance and taskbar preferences live in the existing TOML store. KDE keeps ownership of colour schemes, icons and fonts.
- Treatments are configuration tokens, not separate themes.
- Overview associates a process with a window only by PID.
- Programs come from desktop entries. No package manager was added.
