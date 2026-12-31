# M3.6.1 — Visual refinement, KDE integration and performance

This folder holds the M3.6.1 evidence. Public files in `docs/screenshots/` are unchanged pending review of the refined appearance. Cygnet v0.1 and Cygnet v0.2 were not modified.

Host Plasma stayed on `Psion` / `org.magpie.psion.desktop` / `buuf-icons-for-plasma`. Nested work used isolated KWin sessions. CPU percentages below are process CPU ticks over a 2 second wall interval. **100% is one logical CPU.** This Yoga host has 20 threads.

## Implementation

| Increment | Result |
| --- | --- |
| 1. Visual refinement | Taskbar active underline, overlay controls, tray, clock and Services button refined. Services keeps the native `Services` title. Internal duplicate heading and gold icon removed; title-bar icon is Breeze `preferences-system`. Overview uses grouped rows and MiB/GiB. Settings is an editorial two-column list. Appearance controls fit at 1280×720; wallpaper is a separate panel. Performance shows real measurements only. |
| 2. KDE integration | Black Swan schemes install independently. Shared settings write KDE keys. Accent-only changes use `plasma-apply-colorscheme --accent-color` and a `/KGlobalSettings.notifyChange`. Session fonts are discoverable by native applications. See [increment2/](increment2/) and [docs/architecture/kde-ecosystem.md](../../docs/architecture/kde-ecosystem.md). |
| 3. Native applications | Kate, Dolphin, System Settings and KCalc follow the active scheme, Breeze widgets and session fonts. Konsole keeps its own dark profile. Recommendation: keep Breeze; defer a custom widget style, decoration plugin, complete icon theme and Global Theme. See [increment3/README.md](increment3/README.md). |
| 4. Services CPU | Root cause was a Breeze search-caret `OpacityAnimator` that kept the manager presenting at display rate. `SearchCursor.qml` replaced that caret. Settled Programs/Overview/Settings/Performance CPU fell from about 21–28% of one CPU to about 2–4.5%. See [increment4/README.md](increment4/README.md). |
| 5. Capture reliability | Overflow labels, off-screen policy, Cached stream cleanup and unanswered screencast retries were corrected. Intermittent 1920 suspend/resume and restore failures remain. See [increment5/README.md](increment5/README.md). |

The Services body scrollbar is `AsNeeded`. Breeze `AlwaysOn` bound Kirigami separator thickness to its own size and produced a QML binding-loop warning.

## Visual comparisons

Prototype, M3.6 production and M3.6.1 production captures:

- [visual/README.md](visual/README.md)
- Prototype: [visual/prototype/](visual/prototype/)
- M3.6 production: [../m3.6-results/after/](../m3.6-results/after/)
- M3.6.1 1280×720: [visual/1280x720/](visual/1280x720/)
- M3.6.1 1920×1080: [visual/1920x1080/](visual/1920x1080/)
- Scale 1.25: [visual/1920x1080/scale-1.25/](visual/1920x1080/scale-1.25/)

| View | Prototype | M3.6 | M3.6.1 |
| --- | --- | --- | --- |
| Empty dark 1280 | [prototype](visual/prototype/cygnet-v0.2-dark-1280.png) | [M3.6](../m3.6-results/after/1280x720/empty-dark.png) | [M3.6.1](visual/1280x720/empty-dark.png) |
| Empty light 1280 | [prototype](visual/prototype/cygnet-v0.2-light-1280.png) | [M3.6](../m3.6-results/after/1280x720/empty-light.png) | [M3.6.1](visual/1280x720/empty-light.png) |
| Populated dark 1280 | — | [M3.6](../m3.6-results/after/1280x720/populated-dark.png) | [M3.6.1](visual/1280x720/populated-dark.png) |
| Populated light 1280 | — | [M3.6](../m3.6-results/after/1280x720/populated-light.png) | [M3.6.1](visual/1280x720/populated-light.png) |
| Solid / minimal wallpaper | — | [M3.6](../m3.6-results/after/1280x720/populated-solid.png) | [M3.6.1](visual/1280x720/populated-solid.png) |
| Active preview | — | [M3.6](../m3.6-results/after/1280x720/active-window-preview.png) | [M3.6.1](visual/1280x720/active-window-preview.png) |
| Hovered overlay | — | [M3.6](../m3.6-results/after/1280x720/hovered-preview.png) | [M3.6.1](visual/1280x720/hovered-preview.png) |
| Overflow | — | [M3.6](../m3.6-results/after/1280x720/taskbar-overflow.png) | [M3.6.1](visual/1280x720/taskbar-overflow.png) |
| Services Overview | — | [M3.6](../m3.6-results/after/1280x720/services-overview.png) | [M3.6.1](visual/1280x720/services-overview.png) |
| Settings | — | [M3.6](../m3.6-results/after/1280x720/settings.png) | [M3.6.1](visual/1280x720/settings.png) |
| Appearance | — | [M3.6](../m3.6-results/after/1280x720/appearance.png) | [M3.6.1](visual/1280x720/appearance.png) |
| Performance | — | [M3.6](../m3.6-results/after/1280x720/performance.png) | [M3.6.1](visual/1280x720/performance.png) |
| Custom accent | — | — | [M3.6.1](visual/1280x720/custom-accent.png) |
| Breeze Dark | — | — | [M3.6.1](visual/1280x720/breeze-dark.png) |
| Native dark | — | — | [native-dark](visual/m361-apps-1280x720-shots/native-dark.png) |

1280, 1920 and 1.25 captures were repeated after the scrollbar change. Each recapture wrote 27 shots with no error and no QML warnings.

## Resources

Fresh baseline and after measurements: [measure/README.md](measure/README.md).

| Quantity | 1280 baseline | 1280 after | 1920 baseline | 1920 after |
| --- | --- | --- | --- | --- |
| Startup | 1.497 s | 1.924 s | 1.544 s | 1.865 s |
| First idle shell PSS | 95.93 MiB | 102.30 MiB | 100.64 MiB | 107.57 MiB |
| First idle session PSS | 213.06 MiB | 224.07 MiB | 219.43 MiB | 229.20 MiB |
| Programs CPU | 27.5%, 27.5% | 25.5%, 3.0%, 2.5% | 27.0%, 27.5% | 22.5%, 3.0%, 2.5% |
| Overview CPU | 22.0%, 21.0% | 4.0%, 3.5%, 4.0% | 22.0%, 23.0% | 4.5%, 3.5%, 4.0% |
| Settings CPU | not sampled | 2.0%, 2.5%, 2.0% | not sampled | 2.5%, 2.5%, 1.5% |
| Open/close PSS | not sampled | 122.09–122.90 MiB | not sampled | 127.36–128.00 MiB |

GPU busy counters were unavailable and are not reported as zero. Capture rates from `runtime.json` were unavailable. Startup and first idle PSS are modest regressions against this host's fresh M3.6.1 baseline. Services CPU is the large improvement.

After Services has been opened once, later idle PSS stays near the first-open cache. Four open/close cycles did not grow that figure.

## Regression

First full sequential run: [regression-first-run/regression.json](regression-first-run/regression.json). It failed because every `no_qml_warnings` check saw the Breeze scrollbar binding loop, and 1280 capture timed out with `taskbar did not answer '152 list'`. 1920 capture in that first run passed 63 checks.

After the scrollbar change, targeted [m340 1280](regression-qmlfix/m340-test-1280x720.json) passed 29 and [1280 capture](regression-qmlfix/m341-capture-1280x720.json) passed 63.

Second full sequential run: [regression-rerun/regression.json](regression-rerun/regression.json). QML warning checks passed. Remaining failures:

| Suite | Result |
| --- | --- |
| 1280 `m331` `maximized_flies_in_compositor` | failed, `span_ms` 7821.8 |
| 1280 `m35` | aborted, `probe 0 did not start` after `close_control_does_not_toggle_preview` |
| 1920 `m32` | `repeated_suspend_resume`, `repeated_pause_resume` failed |
| 1920 `m341` capture | restore, overflow restore, suspend and pause failed; preview error `no capture stream was offered` |

Diagnostic isolated reruns, which do not close the intermittent defects:

| Suite | Result |
| --- | --- |
| [m35 1280](regression-diagnostic/m35-test-1280x720.json) | 51 passed; touch check skipped |
| [m331 1280](regression-diagnostic/m331-test-1280x720.json) | 65 passed |
| [m32 1920](regression-diagnostic/m32-test-1920x1080.json) | 62 passed |
| [first 1920 capture diagnostic](regression-diagnostic/m341-capture-1920x1080.json) | 55 passed, same restore/suspend cluster |
| [later isolated 1920 capture](regression-diagnostic-capture2/m341-capture-1920x1080.json) | 63 passed |

A passing rerun is not treated as proof that the intermittent capture defects are gone. Passing 1920 capture logs still contain `EGL_BAD_ALLOC`, missing window ids and startup null UUID requests. `Host is down` was not seen in these M3.6.1 isolated runs.

Skipped: coarse-pointer `touch_controls_follow_hover_capability` in nested sessions that report hover effects.

Unavailable: GPU busy, `runtime.json` capture rates.

Unverified: VM, physical Dell hardware, touch, assistive technology, Kate File menu / context menu / Open dialog popups.

## Remaining visual discrepancies

- Prototype taskbar is shorter, uses simulated previews and still shows the temporary swan. Production keeps the 136 px bar, live previews and the licensed hamburger.
- Native windows keep Breeze title bars, menus and widgets. Identity with wallpaper hidden comes from the floating taskbar, live previews, active underline and Services manager.
- Konsole stays dark on Light and can print the sandbox `systemd-cat` message.
- Wallpaper remains a separate Settings panel. Appearance at wide sizes leaves unused horizontal space to the right of the controls.
- The Appearance **Settings** return control is still a conventional rectangular button.
- Large fonts clip some Dolphin sidebar labels.
- Overflow cells can show compressed cached frames until they return on screen. Labels remain readable at 48 px.
- Populated capture shots include System Settings because the nested capture workflow opens it with Kate, Dolphin and Konsole.
- Public screenshots remain the previously approved set.

## Proposed public shots

Candidates only. Do not copy them into `docs/screenshots/` until the appearance is approved.

- [desktop.png](proposed/desktop.png) — 1920×1080 populated dark
- [desktop-1280x720.png](proposed/desktop-1280x720.png)
- [window-controls.png](proposed/window-controls.png)
- [quick-settings.png](proposed/quick-settings.png)
- [services.png](proposed/services.png)
- [populated-light.png](proposed/populated-light.png)

## Outstanding design decisions

- Final Services launcher artwork remains a hand-drawn Open Studios mark. The production hamburger and prototype swan stay as they are.
- Whether wallpaper should return to the Appearance panel.
- Whether native Breeze decorations should be tuned in M3.7 or left unchanged.
- Whether Konsole schemes ship in M3.7.

## M3.7 recommendation

Keep Breeze widgets and Breeze KWin decorations. Then, in order: optional Konsole colour schemes; Breeze decoration tuning through existing `kwinrc` keys; optional GTK integration only with existing `kded6`; independent colour-scheme packages. Defer Aurorae, a custom Qt widget style, a complete icon theme and a Plasma Global Theme.

Do not start App history, Inspect, a shared object model or a new widget style in that work unless a later brief asks for it.

## Review session

Leave a visible 1280×720 nested desktop running with:

```sh
python3 tools/sandbox.py kwin --name m361-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  -- python3 /home/repo/experiments/m3.6.1-results/review_session.py
```

The session has no timeout. Open Services from the taskbar button. Appearance is under Settings. Switch Dark/Light there or in System Settings. Stop the session by closing the nested window or interrupting the sandbox process.
