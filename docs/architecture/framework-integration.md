# Framework integration

M3.3.1 reviewed the M3.3 presentation experiment against the frameworks it already uses and corrected its transition lifecycle and capture refresh. The user-facing behaviour is unchanged. Raw results are in [m3.3.1-results](../../experiments/m3.3.1-results/README.md).

Black Swan owns presentation policy. KWin owns window management and window animation. Qt Quick owns shell rendering. KPipeWire owns capture transport.

## Running

```sh
experiments/custom-shell/m331.py run --demo            # interactive session
experiments/custom-shell/m331.py run --demo --debug    # badges, slow motion and controls
experiments/custom-shell/m331.py test --headless       # compositor lifecycle and visual checks
experiments/custom-shell/m331.py perf --headless       # measurements
experiments/custom-shell/m331.py perf --headless --baseline
```

`run` forwards to `m33.py run`, which rebuilds only the shell and does not run tests.

## Framework audit

| Custom mechanism | Framework capability | Decision |
| --- | --- | --- |
| Flight completion check | `ScriptedEffect::animationEnded` | Use the signal and count outstanding attributes |
| Reversal with `redirect` | `AnimationEffect::retarget` | Use `retarget`, which keeps termination at the target |
| Relative placement with `Translation` | `Effect.Position` | Use absolute `Position`, with `Translation` for negative coordinates |
| Timed geometry polling in `geometry.js` | `Window::frameGeometryChanged` | Listen to the signal, with a bounded timeout |
| Hand-edited `kwinrc` and `QSettings` read of `kdeglobals` | `KConfig`, `KConfigWatcher` | Use KConfig |
| Assumed effect loading | `org.kde.kwin.Effects.loadEffect` and `isEffectLoaded` | Check the result |
| Fixed delay before resizing | `activeEffects` | Wait until the effect is inactive, with a bound |
| Hover priority for Reflow | KPipeWire `frameReceived`, `streamParametersChanged` | Bounded refresh driven by those signals |
| Per-cell geometry publication timers | Plasma task manager's shared `iconGeometryTimer` | One shared timer on the bar |
| Transform container | `QQuickItem` transforms | Removed until a transform is needed |
| Capture scheduler and lifecycle | None in KPipeWire | Kept |
| Geometry script | `TasksModel` has no size limits or geometry writes | Kept |
| Presentation policy | None | Kept |

## KWin flight effect

[blackswan-flight](../../experiments/custom-shell/kwin/effects/blackswan-flight/contents/code/main.js) is a scripted effect in the style of upstream [squash](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/plugins/squash/package/contents/code/main.js) and [maximize](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/plugins/maximize/package/contents/code/main.js).

### Lifecycle

`ScriptedEffect::animationEnded` emits `animationEnded(w, 0)` once for each finished attribute in both [6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/scripting/scriptedeffect.cpp#L314) and [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/scripting/scriptedeffect.cpp#L308). The second argument is always 0. M3.3 compared it with `Effect.Translation`, so the cleanup never ran and windows stayed elevated. The [reproduction](../../experiments/m3.3.1-results/m33-lifecycle-reproduction.txt) records this.

The effect now counts the attributes it started and releases the window when the last one ends. Release clears the per-window state and calls `effects.setElevatedWindow(window, false)`.

- `cancel` does not emit `animationEnded`, so `stop` releases the window itself.
- `redirect` clears `TerminateAtTarget` ([6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/effect/animationeffect.cpp#L361), [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/effect/animationeffect.cpp#L362)). A second reversal back to forward left a persistent animation. Reversals now use `retarget` ([6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/effect/animationeffect.cpp#L291), [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/effect/animationeffect.cpp#L290)), which continues from the current value and keeps the termination flags. A duration is always passed because 6.6.7 forwards the default `-1`.
- Closing a window, closing the shell, screen locking, a fullscreen effect, fullscreening the window, an interactive move or resize and disabling animations all stop the flight.
- Windows grabbed by another minimize effect are left alone.
- `ScriptedEffect` has no unload hook. Before unloading, the shell writes `Duration=0` and reconfigures the effect so that it releases any flight.

### Geometry

`Effect.Size` and `Effect.Position` are absolute. `Position` is recomputed against the live frame geometry, so a window that moves while minimizing still lands on its preview. `Position` ignores negative coordinates, so windows with a negative centre use `Translation`. Geometry changes during a restore retarget the flight for the remaining time.

### Handover hold

After landing, the effect holds the window over the preview for 80 ms. `AnimationEffect::updateLayerRepaints` ([6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/effect/animationeffect.cpp#L819), [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/effect/animationeffect.cpp#L819)) shrinks the repaint region when it is smaller than the window, and a stationary small pose then stops repainting. The hold adds a zero `Rotation`, which makes that region cover the screen.

## Transition synchronisation

| Signal | What it guarantees |
| --- | --- |
| `animationEnded` | The compositor finished that attribute. Only the effect sees it. |
| `activeEffects` | Whether any window is being animated by the effect. |
| `frameGeometryChanged` | KWin applied a new frame geometry. |
| `frameReceived` | A buffer arrived in the shell. It has not necessarily been drawn. |
| `streamParametersChanged` | A new format was negotiated, before a frame in that format arrives. |
| `PipeWireSourceItem.ready` | At least one frame was received. |
| `frameSwapped` | Qt Quick submitted a frame. It does not guarantee physical presentation. |

Scripted effects cannot send D-Bus messages, so the shell cannot be told when one window lands. The shell reveals the preview at the expected landing time, using the same duration and reversal estimate as the effect, and the compositor's 80 ms hold covers the difference. If the preview has no content, the reveal waits up to 400 ms.

Reflow starts only after `activeEffects` no longer lists the flight effect, checked every 30 ms for at most 400 ms.

While a window flies, its cell shows the plain background. The effect is treated as available only after `loadEffect` or `isEffectLoaded` succeeds ([Effects interface](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/org.kde.kwin.Effects.xml)). Without it, windows minimize and restore immediately.

## Animation preferences

The effect uses `animationTime()` and `effects.animationTimeFactor`. KWin reconfigures effects when the speed changes ([6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/effect/effecthandler.cpp#L159), [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/effect/effecthandler.cpp#L140)). The shell watches `AnimationDurationFactor` in `kdeglobals` with [`KConfigWatcher`](https://invent.kde.org/frameworks/kconfig/-/blob/v6.24.0/src/core/kconfigwatcher.cpp), as KWin's [Options](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/options.cpp#L89) does. A factor of 0 disables flights. `Kirigami.Units` durations were not used because they are fixed unless a platform plugin supplies them.

The flight duration is stored with `KConfig` in the `Effect-blackswan-flight` group of `kwinrc`. [`reparseConfiguration`](https://invent.kde.org/frameworks/kconfig/-/blob/v6.24.0/src/core/kconfig.cpp#L684) writes the pending change on both supported KConfig versions.

## Capture refresh

Reflow now requests a bounded refresh through `PreviewCapture.refresh`.

- The scheduler grants it at priority, capped at 15 fps and within the existing budget. A running refresh keeps its rate, because changing the rate renegotiates the stream.
- Eligibility, locking, fullscreen suspension, hidden taskbar and failed capture still take precedence.
- The refresh ends when the controller releases it, or after 4 s at the latest. It returns straight to the normal policy without the hold time or recent-activity period.

`refreshReady` becomes true once a granted refresh is streaming continuously and has received a frame since the last format change. The controller resizes only after that frame matches the window's current size. A stream that resumes at an earlier size renegotiates first, and KWin pauses the screencast source during renegotiation ([6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/screencaststream.cpp#L133), [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/plugins/screencast/screencaststream.cpp#L129)). A minimized Qt client can drop a resize issued then.

After the resize, the refresh ends on the first frame whose size matches the new geometry times the output scale, which is how `WindowScreenCastSource::textureSize` sizes frames ([6.6.7](https://invent.kde.org/plasma/kwin/-/blob/v6.6.7/src/plugins/screencast/windowscreencastsource.cpp#L97), [6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/plugins/screencast/windowscreencastsource.cpp#L92)). KWin updates the stream size after queueing a frame, so the frame's own size is used. The wait is limited to 600 ms.

When the refresh ends, the current frame is stored with the existing snapshot path before the stream rate is changed. KPipeWire renegotiates on every rate change ([6.6.7](https://invent.kde.org/plasma/kpipewire/-/blob/v6.6.7/src/pipewiresourcestream.cpp#L448), [6.8.4](https://invent.kde.org/plasma/kpipewire/-/blob/v6.8.4/src/pipewiresourcestream.cpp#L458)) and imports dmabufs with the negotiated size ([6.6.7](https://invent.kde.org/plasma/kpipewire/-/blob/v6.6.7/src/pipewiresourceitem.cpp#L317), [6.8.4](https://invent.kde.org/plasma/kpipewire/-/blob/v6.8.4/src/pipewiresourceitem.cpp#L332)). Renegotiating just before the snapshot stored empty previews.

When a reflowed window is being shown, the refresh lasts until the window is visible, so capture moves directly to the visible-window policy.

No capture streams, readbacks or texture copies were added.

## TasksModel geometry

[`requestPublishDelegateGeometry`](https://invent.kde.org/plasma/plasma-workspace/-/blob/v6.8.4/libtaskmanager/waylandtasksmodel.cpp#L1261) ([6.6.7](https://invent.kde.org/plasma/plasma-workspace/-/blob/v6.6.7/libtaskmanager/waylandtasksmodel.cpp#L1273)) publishes the delegate item's bounds. The cell keeps a child item over the drawn preview. Publication is coalesced by one timer on the bar, following the Plasma task manager ([6.6.7](https://invent.kde.org/plasma/plasma-desktop/-/blob/v6.6.7/applets/taskmanager/qml/main.qml#L308), [6.8.4](https://invent.kde.org/plasma/plasma-desktop/-/blob/v6.8.4/applets/taskmanager/qml/main.qml#L339)). Geometry is published only when the preview has content.

## Qt Quick rendering

The presentation QML was profiled with `qmlprofiler` while six windows were minimized and restored three times in Reflow. Profile durations were inconsistent, so event counts were used. Object creations fell from 989 to 583 and binding evaluations from 7223 to 5109 ([before](../../experiments/m3.3.1-results/qml-profile-before.json), [after](../../experiments/m3.3.1-results/qml-profile-after.json)).

- The context menu was the largest source of bindings and creation work. It is now created on first use, and `choice` has its own notification.
- `wake`, `inFlight` and `publishesGeometry` have separate notifications.
- The unused transform container was removed. The capture view's own `opacity` hides the preview.
- `sourceSize` is reassigned only when it changes.
- The shell runs no JavaScript per animation frame. Window motion stays in KWin.

Remaining bindings mostly follow capture state changes. The per-frame `onFrame` handler and the `frameSwapped` counter are shared with M3.2 and were left in place.

## Validation

[m331-test-1280x720.json](../../experiments/m3.3.1-results/m331-test-1280x720.json) records 65 passing checks. Compositor state comes from the benchmark monitor, which reports elevation from `WindowItem` stacking and painting from `WindowItem` visibility, and from `org.kde.kwin.Effects.debug`. Preview pixels are sampled from the shell.

The checks cover normal and maximized transitions, Scale and Reflow, reversals, double reversals, geometry changes in flight, rapid transitions, closure, shell crashes, exclusion, locking and fullscreen during a refresh, disabled animations, system animation speed, effect loading failure, and concurrent Reflow of static and slowly rendering windows.

The existing M3.3 suite passes its 56 checks and the M3.2 suite its 60. Konsole, Dolphin, Firefox, mpv, Kate and GNOME Text Editor reflowed, updated their previews and returned to their original geometry.

### Measurements

Both shells ran the same workload at 1280x720 on headless KWin 6.8.4. Frame times are intervals between composited frames. Latency is from the request to the compositor's change of minimized state.

| Transition | Frames p50 / p95 / p99, M3.3 | M3.3.1 | Latency p50, M3.3 / M3.3.1 | Settled p50, M3.3 / M3.3.1 |
| --- | --- | --- | --- | --- |
| Scale minimize | 16.7 / 17.1 / 17.3 ms | 16.7 / 17.3 / 17.3 ms | 21 / 23 ms | 354 / 354 ms |
| Scale restore | 16.7 / 17.2 / 17.8 ms | 16.7 / 17.4 / 24.2 ms | 13 / 28 ms | 354 / 365 ms |
| Reflow minimize | 16.7 / 17.2 / 17.5 ms | 16.7 / 17.1 / 17.4 ms | 22 / 18 ms | 416 / 657 ms |
| Reflow restore | 16.7 / 33.3 / 33.4 ms | 16.7 / 19.6 / 33.9 ms | 96 / 57 ms | 442 / 380 ms |

Reflow minimize settles later because it waits for the compositor to release the window and for the resized frame. The refresh itself took a median of 111 ms.

| Case | Session CPU, M3.3 / M3.3.1 | KWin | Shell | Captured frames/s | Shell PSS |
| --- | --- | --- | --- | --- | --- |
| Minimized, Scale | 4.6% / 4.2% | 0.2% / 0.3% | 1.0% / 0.5% | 3.0 / 3.0 | 82 / 76 MiB |
| Minimized, Reflow | 5.1% / 4.3% | 0.5% / 0.3% | 1.0% / 0.8% | 3.0 / 3.0 | 89 / 84 MiB |
| Cycling, Scale | 17.3% / 15.9% | 5.5% / 4.8% | 4.0% / 3.5% | 21.4 / 21.9 | 84 / 79 MiB |
| Cycling, Reflow | 26.9% / 21.4% | 8.5% / 6.1% | 7.0% / 5.4% | 56.8 / 43.0 | 89 / 84 MiB |
| Four seconds after a Reflow | – | 2.0% / 0.5% | 2.2% / 1.0% | 13.5 / 3.0 | – |

Reflow cycling still captures more than Scale. Restoring several windows activates each in turn, and each then takes the focused policy directly. No sample created a new stream.

Shell RSS was 236 MiB before and after ten further Reflow cycles, compared with 258 MiB for M3.3. After the windows closed, no PipeWire capture nodes, offscreen rendering or elevated windows remained. M3.3 left three windows elevated.

## Compatibility

- The shell, unit tests, QML component checks and benchmark monitor build and pass on Ubuntu 26.04 with Qt 6.10.2, KPipeWire 6.6.7 and KConfig 6.24.0. `libkf6config-dev` is listed in the Ubuntu manifest.
- The KWin APIs used by the flight effect and geometry script were checked in the 6.6.7 and 6.8.4 sources. Runtime sessions were on 6.8.4 in M3.3.1. M3.4.1 also ran the effect and script on 6.6.7 in the [Ubuntu session](../development/ubuntu-26.04.md#m341-session).
- `PipeWireSourceItem::setRequestedSize` and `objectSerial` exist only in 6.8 and are not used.
- `PipeWireBridge` still relies on `PipeWireSourceStream` being a child of `PipeWireSourceItem`.

## Remaining workarounds

- The handover hold and the shell's matching timer, because scripted effects cannot notify the shell.
- The zero `Rotation` in the hold.
- Polling `activeEffects` before a resize.
- Holding the stream rate during a refresh and storing the frame before renegotiating.
- The geometry script for reading size limits and writing geometry.

## Limitations

- Refresh matching assumes the capture covers exactly the window frame at the output's scale. A popup extending beyond the window makes the wait fall through to its timeout.
- A shell delayed by more than the 80 ms hold can still show a brief gap.
- If many windows refresh at once, later ones wait for budget within the 1.5 s wake timeout.

## M3.4.2 stabilisation

```sh
experiments/custom-shell/m342.py scripts --headless
experiments/custom-shell/m342.py animations --headless
experiments/custom-shell/m342.py display --headless
```

Results are in [m3.4.2-results](../../experiments/m3.4.2-results/README.md).

### Geometry script lifecycle

KWin 6.6.7 and 6.8.4 number a new script by the count of loaded scripts. After an earlier script is unloaded, that number can repeat one still in use, and `/Scripting/Script<id>.run` then reaches the wrong script. [GeometryBridge](../../experiments/custom-shell/presentation/geometry.cpp) now calls `org.kde.kwin.Scripting.start`, which runs every loaded script that is not yet running. It does so for a script left by an earlier shell as well.

Every 2 s the bridge checks that the script is still loaded. If the script is gone, or has not polled for 6 s, the bridge reports itself disconnected and loads a replacement. It gives up after three attempts. The controller then forgets the window facts it had, and windows fall back to Scale until the replacement reports them.

The script stays loaded for the life of KWin, so geometry saved for a reflowed window survives a shell crash. It ends with the compositor. The test helpers in [m3_hosts.py](../../experiments/shared/m3_hosts.py) use the same start call, and each test script unloads itself after its body has run.

### Animation fallback

[CompositorAnimation](../../experiments/custom-shell/presentation/animation.cpp) now owns the KWin effect calls and the `AnimationDurationFactor` lookup. Each flight checks that the effect is still loaded, and later transitions are immediate if it was unloaded from outside.

The speed chosen in `kcm_animations` reaches the shell. The minimize effect chosen there is not followed: the shell unloads squash and magiclamp and uses its own flight effect. Provisioning does not force animations on, so KWin's decision to disable them on software rendering is respected.

### Fractional scaling

`geometry.js` reports `window.output.devicePixelRatio`, and Reflow matches frames with that scale. Qt's device pixel ratio is used only when the script reports none.

On KWin 6.6.7 a configure event sent before a scale change could leave the taskbar at its previous width. `PresentationShell.qml` now reapplies its width when that happens, at most three times per output width.
