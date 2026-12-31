# M3.6.2 — Stability, reliability and resource efficiency

Starting commit: `2a61b59` M3.6.1 Visual refinement, KDE integration and performance.

This milestone kept the approved M3.6.1 appearance. The work is capture lifecycle reliability, graphics-resource behaviour, compositor animation measurement, test isolation, startup and memory, stress and endurance, KDE interoperability, and publication of the approved production screenshots.

Host Plasma stayed on `Psion` / `org.magpie.psion.desktop` / `buuf-icons-for-plasma`. Nested sessions used isolated KWin 6.6.7 on Intel Iris Xe. VM, Dell hardware, touch and assistive-technology validation were not run.

## Evidence map

| Topic | Location |
| --- | --- |
| Baseline and M3.6.1 inspection | [baseline/](baseline/), [issue-register.md](issue-register.md) |
| Capture lifecycle | [increment1/](increment1/) |
| Graphics resources and software fallback | [increment2/](increment2/) |
| Animation settlement | [increment3/](increment3/) |
| Harness and session isolation | [increment4/](increment4/) |
| Startup and memory | [increment5/](increment5/) |
| Stress and endurance | [increment6/](increment6/) |
| KDE interoperability | [increment7/](increment7/) |
| Public screenshots | [increment8/](increment8/) |
| First sequential regression | [regression-first-run/](regression-first-run/) |
| Isolated diagnostic reruns | [regression-diagnostic/](regression-diagnostic/) |
| Second sequential regression | [regression-rerun/](regression-rerun/) |

First-run, diagnostic, post-fix and acceptance results are kept separate. Isolated passes are not treated as closure of intermittent sequential failures.

## Production corrections

- Empty, malformed and null window identifiers fail locally and do not ask KWin to look up a window.
- Request cancellation uses `uuid = undefined`.
- `requestTimeout` is 1600 ms, covering four 250 ms inner lookups.
- The runtime opens at most three new streams every 40 ms.
- Retired `CaptureStream` items disconnect PipeWire nodes one at a time, 80 ms apart.
- `runtime.json` is written while `BLACKSWAN_RUN` is set. `BLACKSWAN_CAPTURE_DIAG` writes optional `capture-diag.jsonl`.
- Empty wallpaper, icon and cached-preview sources no longer assign `undefined`.
- Changing whether a preview cell is on screen now re-applies capture policy, so a cached overflow cell destroys its paused stream.

Hardware acceleration and DMA-BUF capture stayed enabled. Nested PipeWire abort after burst overflow teardown was the confirmed restore failure. `EGL_BAD_ALLOC` remains on the accelerated DMA-BUF import path.

## Measurements

CPU is 2 s process ticks over wall time. 100% is one logical CPU. GPU busy and memory counters were unavailable and are not reported as zero.

| Size | Startup | Fresh idle shell PSS | Fresh idle session PSS | Idle CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 1.949 s | 98.99 MiB | 217.63 MiB | 1.0% |
| 1920×1080 | 1.846 s | 104.89 MiB | 223.08 MiB | 1.0% |

These figures are close to M3.6.1 and still above the historical M3.6 observations. After the first Services open, shell PSS rose by about 19 MiB and then stayed on that plateau. Settled Services CPU remained in the low single digits.

Stress completed 20 primary capture cycles at both sizes. The 1280×720 endurance session ran 1825.6 s. Shell PSS rose after Services opened and then stayed between 130 and 134 MiB. Previews stayed live. See [increment6/README.md](increment6/README.md).

## Sequential regression

Two complete sequential regressions were run at 1280×720 and 1920×1080. Neither passed every suite. Isolated diagnostic reruns of the failing suites passed. Assertions were not weakened, timeouts were not raised, and a third full regression was not started to chase a green run.

| Run | 1280 specification | 1920 specification | Failed suites |
| --- | --- | --- | --- |
| First | 292 passed, capture and m35 incomplete | 351 passed; `m331` `concurrent_static_and_slow_reflow` failed | 1280 capture timeout, 1280 m35 close/probe start, 1920 concurrent reflow |
| Diagnostic | isolated capture 63, m35 51 with touch skip, m331 65 | isolated m331 65 | not a sequential pass |
| Second | 348 passed | 351 passed | 1280 `debug_default_mode_toggle`, `debug_animations_toggle`, `debug_slow_motion_toggle` |

The first 1280 capture run timed out on `list` during `hover_priority`. Runtime still showed two live or paused previews, and probe 0 kept reporting frames. Nested logs from that run were short because redirected process output was fully buffered. Later harness changes line-buffer nested logs and keep the unanswered command on a control timeout.

The first 1280 m35 run recorded a close click that left probe 0 alive, then `probe 0 did not start` with an empty log. Runtime still showed hovered live previews.

The second 1280 presentation run left debug settings unchanged after three clicks: default `scale`, animations true, duration 280. A later isolated 1280 presentation run passed with controls `[509, 16, 112, 104]`.

Two consecutive complete sequential passes were not achieved. Remaining intermittent failures are recorded in [issue-register.md](issue-register.md).

## Remaining limitations

- Nested KWin still misses some real window ids. Bounded retries recover when PipeWire stays alive.
- `EGL_BAD_ALLOC` still appears during DMA-BUF import.
- Nested PipeWire is not restarted if it aborts.
- Nested journald is absent.
- `QFSFileEngine::open: No file name specified` still appears about once per new window.
- The M3.6.1 7821.8 ms maximized flight did not reproduce.
- Startup is still one interval from suite start to a usable taskbar.
- `m361.py apps` can apply a custom accent without notifying the shell.
- Real session lock, VM and Dell checks remain separate.

## Review session

```sh
python3 tools/sandbox.py kwin --name m362-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  -- python3 /home/repo/experiments/m3.6.2-results/review_session.py
```
