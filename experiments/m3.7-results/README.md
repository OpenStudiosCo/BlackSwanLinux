# M3.7 — Native ecosystem integration

Starting commit: `d7068cb` M3.6.2 Stability, reliability and performance fixes.

This milestone draws Black Swan capability boundaries around the desktop functions the production shell already uses, migrates application discovery to KService, and keeps M3.6.2 capture lifecycle, privacy and diagnostics. Public `docs/screenshots/` were left unchanged pending appearance review. Cygnet v0.1 and v0.2 were not modified.

Host Plasma stayed on `Psion` / `buuf-icons-for-plasma` / Aurorae `psion`. Nested sessions used isolated KWin 6.6.7. VM, Dell hardware and installed-session network/power/systemd checks were not run.

## Evidence map

| Topic | Location |
| --- | --- |
| Baseline inventory | [baseline/](baseline/) |
| Increment 1 audit | [increment1/](increment1/) |
| Capability architecture | [increment2/](increment2/) |
| Application discovery | [increment3/](increment3/) |
| Configuration ownership | [increment4/](increment4/) |
| System and devices | [increment5/](increment5/) |
| Window and compositor boundaries | [increment6/](increment6/) |
| Native appearance | [increment7/](increment7/) |
| Boundary tests | [increment8/](increment8/) |
| Nested functional checks | [nested/](nested/) |
| Measurements | [measurements.md](measurements.md), [measure/](measure/) |
| Visual evidence | [visual/](visual/) |
| Sequential regression | [regression/](regression/) |
| Isolated diagnostic reruns | [regression-diagnostic/](regression-diagnostic/) |

## Architectural assessment

Black Swan still owns presentation, Services UX, capture scheduling, shortcut policy, `desktop.toml` and the in-process StatusNotifier host. Discovery, appearance, tray providers, window listing and capture streams go through adapters. See [docs/architecture/desktop-capabilities.md](../../docs/architecture/desktop-capabilities.md).

## Migration decisions

- Discovery: KService / KSycoca behind `ApplicationCatalogue`
- Launching: keep the Black Swan QProcess adapter; add D-Bus activation; do not adopt KIO
- Appearance: keep KConfig and `desktop.toml`
- Audio, network, power, tray: keep current FreeDesktop / PipeWire / D-Bus adapters
- Process sampling: keep on-demand `/proc`
- Windows and capture: keep KWin adapters; move `CaptureStream.qml` under the KWin QML module

## Completed native migrations

- Application discovery now uses KService. Nested Programs listed 163 installed entries.
- Nested `XDG_CURRENT_DESKTOP` is `BlackSwan:KDE`.
- Optional Konsole schemes, Breeze `BorderSize=Tiny` defaults and one-shot GTK settings apply only in isolated sessions.

## Removed custom implementations

- `src/services/inventory.cpp` top-level desktop scan
- `src/shell/qml/CaptureStream.qml`
- Path launching from `ServicesWindow.qml`

`desktopfile.cpp` remains for Exec field codes and executable lookup.

## Remaining custom responsibilities

Presentation policy, capture scheduling, Services UX, curated shortcuts, TOML preferences, StatusNotifier hosting, on-demand sampling, KWin geometry and flight effects.

## Remaining platform coupling

`PresentationShell.qml` still hosts layer-shell and the KWin adapter. Settings module IDs remain KDE names. `ScheduledShell` keeps historical Kirigami use.

## Dependency comparison

| Item | M3.6.2 | M3.7 |
| --- | --- | --- |
| Custom discovery scan | `inventory.cpp` | Removed |
| Native discovery | None | KService, `kbuildsycoca6` |
| Compile-time | KConfig, KColorScheme | Plus `libkf6service-dev` |
| Runtime | Already had `libkf6service6` | Same, now used for discovery |
| Extra daemons | None | None; kded6 still not started |
| Optional assets | Colour schemes and fonts | Plus Konsole schemes |

Authenticated host install of `libkf6service-dev` was unavailable. Headers were extracted under `build/kf6-dev`. Runtime `libkf6service6` was already installed.

## Functional acceptance

- Unit tests: 8/8, plus `test_qml` 33/33
- Boundaries: 12/12
- Nested `m37.py test`: 30/30 at 1280×720 and 1920×1080
- Display, fractional scale and large fonts: 22/22 at both sizes
- Persist: 14/14 at 1280×720
- Isolated capture: 63/63 at 1280×720

## Measurements

See [measurements.md](measurements.md). Startup and idle PSS stayed close to M3.6.2. First Programs open at 1280 was 0.094 s.

## Sequential regression

One sequential regression was run at 1280×720 and 1920×1080. It did not pass every suite.

| Size | Specification | Failed suites |
| --- | --- | --- |
| 1280×720 | 355 passed | `m341.py capture` `overflow_offscreen_previews_stay_cached` |
| 1920×1080 | 336 passed | `m32.py test` `overflow_offscreen_previews_stay_cached`; `m341.py capture` timed out on `120 list` after `hover_released` |

The 1280 overflow check saw one hidden cell in cached mode that still reported a stream. Isolated diagnostic reruns of the three failing suites passed, including the overflow stream check and the 1920 capture suite. Assertions were not weakened, timeouts were not raised, and a second full sequential regression was not started. Isolated passes are not treated as a sequential pass.

## Remaining limitations

- Nested KWin still misses some window ids. Bounded retries recover when PipeWire stays alive.
- Sequential overflow stream retirement can still race.
- Nested network, power and systemd remain unavailable.
- Host `libkf6service-dev` is not installed system-wide.
- Public screenshots remain the reviewed M3.6.1 set.

## Review session

```sh
python3 tools/sandbox.py kwin --name m37-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  -- python3 /home/repo/experiments/m3.7-results/review_session.py
```

Switch appearance from Services → Settings → Appearance, or with `plasma-apply-colorscheme BlackSwanLight` inside that nested session.
