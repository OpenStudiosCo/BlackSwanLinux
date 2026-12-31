# M3.6.1 Increment 4 — Services CPU and resource optimisation

CPU percentages below are process CPU ticks over a 2 second wall interval. **100% is one logical CPU.** This Yoga host has 20 threads, so 20% of one core is 1% of the machine.

Measurements ran in an isolated nested KWin session at 1280×720, after a 2.5–4 second settle. Live preview capture of the Services window was left enabled except where noted.

## Root cause

M3.6 reported about 20–30% shell CPU while Services was open. Controlled diagnosis showed that preview capture was not the main cause:

| Condition | Shell CPU | Services frames / 2 s |
| --- | ---: | ---: |
| Services closed | 1.0% | — |
| Programs, sampling off | 27.5% | — |
| Programs, capture excluded | 23.0% | — |
| Settings | 22.5% | — |
| Overview, sampling on | 24.5% | — |
| Performance, sampling on | 21.5% | — |
| Performance minimised | 4.5% | — |
| Search field hidden | 1.0% | 0 |

Hiding the navigation or the Programs list did not drop the ~60 fps present loop. Hiding the search field did. The Breeze Qt Quick Controls text caret uses an infinite `OpacityAnimator`. While search stayed focused, that animation kept the Services window presenting every frame, and the live taskbar preview captured those frames.

Process sampling was not required for the high CPU. Programs does not sample, and excluding capture only dropped a few points.

Diagnosis files:

- [before/diagnose.json](before/diagnose.json)
- [frames/diagnose.json](frames/diagnose.json) — frame counter added
- [hide/diagnose.json](hide/diagnose.json) — search field isolation
- [after/diagnose.json](after/diagnose.json) — after the caret change

## Correction

[`SearchCursor.qml`](../../../src/shell/qml/SearchCursor.qml) draws a hard caret and blinks it with a timer. Breeze colour and geometry stay in use. The search field and the wallpaper colour field both use that caret.

A click-open of Services now refocuses search when the window becomes active, because the first `forceActiveFocus` can run before the window is active.

## After the correction

| Condition | Shell CPU | KWin CPU | Frames / 2 s | Shell PSS |
| --- | ---: | ---: | ---: | ---: |
| Closed | 0.5% | 0.0% | 0 | 95.09 MiB |
| Programs | 4.0% | 2.5% | 9 | 115.56 MiB |
| Programs, capture excluded | 3.0% | 0.5% | 4 | 110.24 MiB |
| Settings | 2.5% | 1.5% | 4 | 111.81 MiB |
| Overview | 3.5% | 1.5% | 5 | 116.25 MiB |
| Performance | 4.0% | 1.0% | 5 | 116.34 MiB |
| Performance minimised | 2.5% | 0.5% | 2 | 116.89 MiB |
| Closed again | 1.0% | 0.0% | 0 | 115.49 MiB |

Static Programs and Settings views now settle to a few percent of one CPU. Remaining frames are the caret blink, periodic Overview/Performance updates, and the live preview of those updates. Capture exclusion still saves a small amount; live previews stay enabled.

Four open/close cycles left shell PSS between 115.66 and 116.11 MiB. That retained memory matches the first open of Services (Programs cache and manager objects), not a leak across cycles.

`m341.py test` at 1280×720 passed 63 checks after the focus correction: [m341-test-1280x720-focus.json](m341-test-1280x720-focus.json/m341-test-1280x720.json). The earlier first run that sampled `searchFocused` immediately after click-open is kept as [m341-test-1280x720.json](m341-test-1280x720.json/m341-test-1280x720.json).

## Remaining cost

A focused Services window still blinks the caret, and Overview/Performance still sample while visible. Those are useful. No sampling or preview feature was removed. Capture rates were not reduced to improve the figures.
