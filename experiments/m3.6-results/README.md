# M3.6 visual acceptance

This review compares Cygnet v0.2, the production desktop before M3.6, and the production desktop after M3.6. Captures are genuine nested KWin sessions on the Ubuntu Yoga host. Public screenshots in `docs/screenshots/` are unchanged pending review of the new appearance.

## Authority

| Artefact | Role |
| --- | --- |
| Cygnet v0.1 | Interaction philosophy and established functional behaviour |
| Cygnet v0.2 | Selected visual language |
| Cygnet Studies | Historical exploration only |
| Production desktop | Functioning implementation, verified independently of the prototypes |

The public interactive prototype is [Cygnet v0.2](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet-v0.2.html). A browser inspection of that URL showed Dark, Light and Original, the comparison bar, Perth photography, DM Sans / Bodoni Moda / DM Mono, the restrained red accent and direct Services access.

## Implemented appearance

- Fresh nested and provisioned configurations default to `BlackSwanDark`, the swan treatment, DM Sans and DM Mono.
- Existing user colour schemes, accents, fonts, icon themes, wallpaper, taskbar geometry and accessibility settings are preserved.
- The taskbar, Services manager, menus and quick settings use the Cygnet v0.2 Dark and Light tokens, the raised-right-corner silhouette and a restrained red accent.
- Clicking the taskbar Services button opens the Services manager on Overview with search focused.
- The licensed hamburger remains on the Services button. The temporary swan is not production branding.
- The taskbar stays 136 px tall so live window previews remain readable.

## Comparisons

Prototype reference: [dark desktop](prototype/dark-desktop.png), [public prototype page](prototype/githack-public.png).

### 1280×720

| View | Before | After |
| --- | --- | --- |
| Empty dark | [before](before/1280x720/empty-dark.png) | [after](after/1280x720/empty-dark.png) |
| Empty light | [before](before/1280x720/empty-light.png) | [after](after/1280x720/empty-light.png) |
| Populated dark | [before](before/1280x720/populated-dark.png) | [after](after/1280x720/populated-dark.png) |
| Populated light | [before](before/1280x720/populated-light.png) | [after](after/1280x720/populated-light.png) |
| Solid background | [before](before/1280x720/solid-background.png) | [after](after/1280x720/solid-background.png) |
| Active preview | [before](before/1280x720/active-window-preview.png) | [after](after/1280x720/active-window-preview.png) |
| Hovered preview | [before](before/1280x720/hovered-preview.png) | [after](after/1280x720/hovered-preview.png) |
| Icon presentation | [before](before/1280x720/icon-presentation.png) | [after](after/1280x720/icon-presentation.png) |
| Taskbar overflow | [before](before/1280x720/taskbar-overflow.png) | [after](after/1280x720/taskbar-overflow.png) |
| Direct Services | [before](before/1280x720/direct-services.png) | [after](after/1280x720/direct-services.png) |
| Services Overview | [before](before/1280x720/services-overview.png) | [after](after/1280x720/services-overview.png) |
| Programs | [before](before/1280x720/programs.png) | [after](after/1280x720/programs.png) |
| Settings | [before](before/1280x720/settings.png) | [after](after/1280x720/settings.png) |
| Appearance | [before](before/1280x720/appearance.png) | [after](after/1280x720/appearance.png) |
| Performance | [before](before/1280x720/performance.png) | [after](after/1280x720/performance.png) |
| Quick settings | [before](before/1280x720/quick-settings.png) | [after](after/1280x720/quick-settings.png) |
| Desktop context menu | [before](before/1280x720/desktop-context-menu.png) | [after](after/1280x720/desktop-context-menu.png) |
| Window context menu | [before](before/1280x720/window-context-menu.png) | [after](after/1280x720/window-context-menu.png) |
| Taskbar settings | [before](before/1280x720/taskbar-settings.png) | [after](after/1280x720/taskbar-settings.png) |
| Large font | [before](before/1280x720/large-font.png) | [after](after/1280x720/large-font.png) |

### 1920×1080

The same views are in [after/1920x1080](after/1920x1080/) and [before/1920x1080](before/1920x1080/). Fractional scale 1.25 captures are in [after/1920x1080/scale-1.25](after/1920x1080/scale-1.25/).

Representative after captures:

- [Empty dark 1920](after/1920x1080/empty-dark.png)
- [Populated dark 1920](after/1920x1080/populated-dark.png)
- [Services Overview 1920](after/1920x1080/services-overview.png)
- [Services Overview at 1.25](after/1920x1080/scale-1.25/services-overview.png)

## Visual review

The after captures were inspected directly. DM Sans, Bodoni Moda headings, DM Mono clock and readings, the raised taskbar corner, Lucide sidebar icons, red focus and selection, and Dark/Light schemes are present. Text in the inspected views is readable. Overlay close, new-window and menu controls are visible on hover. The desktop remains recognisable with a solid background.

Remaining differences from Cygnet v0.2, recorded rather than treated as defects of the selected language:

- Production keeps the 136 px taskbar. The prototype bar is shorter because its previews are simulated.
- The Services button keeps the licensed hamburger. The prototype uses the temporary swan.
- Native Kate, Dolphin, Konsole and System Settings windows keep Breeze decorations, palettes and menus. The Services window also keeps the Breeze title bar and its current application icon.
- Light production appearance keeps the current wallpaper. It does not switch automatically to the prototype river-sky photograph.
- App history, Inspect and the shared object model remain deferred. Production Services has eight sections.
- At 1280×720 the Services Overview is dense. The process list scrolls and the live-measurements footer remains visible.
- Overflow captures can show `cached` labels and a cell that has not yet received a live frame. The same condition was present before M3.6. Overflowed cells still scroll and remain identifiable.
- At 1920×1080 the empty taskbar occupies a smaller fraction of the width than at 1280×720. That follows from the fixed cell size rather than from a missing control.

## Functional regression

Unit tests, QML load tests and platform boundary checks passed. The full sequential desktop regression is in [regression-final](regression-final/).

| Check | Result |
| --- | --- |
| Specification 1280×720 | 343 passed |
| Specification 1920×1080 | 343 passed after capture-suite reruns |
| `theme:default_fonts` | Passed at both sizes: DM Sans, Bodoni Moda, DM Mono |
| `desktop:services_click_opens` | Passed; Overview with search focused |
| Persist across session restart | 14 passed at 1280×720 and 1920×1080 |
| Coarse-pointer tray check | Skipped; nested session reports hover capability |
| VM session | Not rerun; existing VM images were not reprovisioned |
| Physical Dell | Unavailable on this host |

The first full run recorded three environmental failures: `lifecycle:concurrent_static_and_slow_reflow` at 1280×720, and PipeWire `Host is down` during the 1920×1080 capture suites. Those suites passed on immediate sequential rerun without weakened assertions. First-run files are kept as `.first.json`. `regression-final/regression.json` still records the first-run aggregate. The 1920×1080 specification file was recomputed after the capture-suite reruns and reports 343 passed.

An earlier recheck pass in [regression-recheck](regression-recheck/) still showed the 1280×720 lifecycle timing failure plus persist and font-default failures that were later corrected. Those earlier results are retained for history and are not the acceptance set.

## Performance

Measurements used `tests/desktop/m36_measure.py` with two runs per size. Runtime capture counters were unavailable (`runtime.json` was not written in these sessions). GPU busy percent was unavailable.

| Metric | 1280 before | 1280 after | 1920 before | 1920 after |
| --- | --- | --- | --- | --- |
| Startup | 1.448 s | 1.534 s | 1.375 s | 1.497 s |
| Shell idle PSS, first sample | 93.44 MiB | 95.56 MiB | 99.67 MiB | 99.94 MiB |
| Session idle PSS, first sample | 212.26 MiB | 213.17 MiB | 217.95 MiB | 218.03 MiB |
| Shell idle CPU | 0.5–1.5% | 1.0% | 0.5–1.0% | 1.0–1.5% |
| Services Programs open | 0.187–0.553 s | 0.266–0.536 s | 0.196–0.534 s | 0.237–0.534 s |
| Services Overview open | 0.175–0.185 s | 0.196–0.299 s | 0.175–0.186 s | 0.186–0.196 s |
| Services reopen | 0.216–0.226 s | 0.237–0.267 s | 0.206–0.217 s | 0.215–0.216 s |
| Programs CPU | 29–31% | 26–31.5% | 27–30.5% | 29.5–30% |
| Overview CPU | 21.5% | 22.5–23.5% | 20.5–21% | 16.5–23.5% |
| Shell PSS after close | 112.6–113.3 MiB | 114.3–115.4 MiB | 117.9–118.7 MiB | 119.3–120.4 MiB |

No meaningful regression was found. Idle memory rose by about 1–2 MiB. Services still costs about 20–30% shell CPU while open, including the live preview of the manager itself, matching the pre-M3.6 baseline on this host.

Bundled fonts occupy 196 KiB. Lucide sidebar icons occupy 48 KiB. No new runtime package is required. Nested sessions load the bundled faces independently of the host font set. The host Plasma desktop was not modified.

## Licensing

- DM Sans, Bodoni Moda Italic and DM Mono: SIL OFL 1.1, notices in `src/platform/fonts/`
- Lucide 0.468.0 sidebar icons: ISC, with the Feather MIT notice, in `src/shell/icons/`
- Perth photographs remain project wallpapers with incomplete photographer and redistribution records
- The temporary swan remains prototype-only

## Switching appearance

In a nested session, open Services, choose Settings, then Appearance. Set Colour scheme to Light or Dark. System Settings can make the same change. A user font override disables the Bodoni Moda and DM Mono role switch so headings and readings follow the chosen face.

## Review session

A visible 1280×720 nested desktop with Kate, Konsole, Dolphin and System Settings can be started with:

```sh
python3 tools/sandbox.py kwin --name m36-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  -- python3 /home/repo/experiments/m3.6-results/review_session.py
```

That session has no timeout. Stop it by closing the nested window or interrupting the sandbox process.
