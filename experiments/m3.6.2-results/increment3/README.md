# M3.6.2 Increment 3 — Compositor and animation reliability

The M3.6.1 failure was `maximized_flies_in_compositor` with `span_ms` 7821.8, `reveal_ms` 299 and `covered_ms` 7523. The shell revealed the preview on a normal flight schedule. The compositor kept the window elevated for about 7.5 s afterwards. `maximized_minimize_releases` still passed, so the window was eventually released.

The compositor parse error `Expected token ','` in the failing sandbox is also present in later passing runs. It comes from the intentional `effect_load_failure_detected` corruption of `main.js`, which happens after the maximized check.

`flight()` now records settle time, remaining elevation wait, presentation state, compositor state and the effect debug string when a handover is measured.

## Current runs

| Size | Result | Maximized span | Evidence |
| --- | --- | --- | --- |
| 1280×720 | 65 passed | 397.4 ms, later 399.8 ms | [m331-1280/](m331-1280/), [m331-1280-instrumented/](m331-1280-instrumented/) |
| 1920×1080 | 65 passed | 399.7 ms | [m331-1920/](m331-1920/) |

On the instrumented 1280 maximized flight, settle took 436.8 ms and elevation cleared 15.1 ms later. Immediate fallback without the effect, disabled animations, interruption, Scale and Reflow, and restart all passed. Timeouts were not raised.

## Remaining

The 7821.8 ms span did not reproduce. The measurement boundary is compositor elevation, not shell `in_flight`. Remaining hypotheses are a missed `animationEnded` for the handover hold, a nested compositor stall, or delayed monitor delivery.

Both sequential 1280 `m331` runs passed 65. The first sequential 1920 run failed `concurrent_static_and_slow_reflow` with pulse rgb `[1, 1, 1]`. The isolated diagnostic and the second sequential 1920 run passed 65. Timeouts were not raised.
