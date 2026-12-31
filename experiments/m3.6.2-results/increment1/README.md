# M3.6.2 Increment 1 — Capture lifecycle reliability

## First-run on the starting commit

These runs used `2a61b59` with no production changes.

| Suite | Size | Result | Sandbox |
| --- | --- | --- | --- |
| `m341.py capture` | 1920×1080 | 63 passed | `.sandbox/m341-capture-1920x1080-20261231-113436` |
| `m32.py test` | 1920×1080 | 62 passed | `.sandbox/m32-test-1920x1080-20261231-113607` |

The intermittent M3.6.1 restore and suspend failures did not reproduce on these first M3.6.2 runs. Passing once does not close them. Both logs still contained missing window ids, 16 null UUID lookups, and `EGL_BAD_ALLOC`. `runtime.json` was still absent.

| Log | Missing ids | Null UUID | `EGL_BAD_ALLOC` |
| --- | --- | --- | --- |
| First-run 1920 capture | 42 | 16 | 56 |
| First-run 1920 `m32` | 53 | 16 | 63 |

## Confirmed lifecycle facts

- `CaptureStream` retries an unanswered request every 250 ms, up to four times.
- `ScreencastingRequest::setUuid("")` cancels the request and does not call `createWindowStream`. Empty uuid is therefore incomplete, but it is not the source of the 16 null UUID log lines.
- The 16 null UUID lines match `retry_exhaustion`: four controller generations times four inner attempts of `{00000000-0000-0000-0000-000000000000}`.
- `Capture::apply` leaves `failed` until `retry()` or a window identity change. Later restore checks then observe the same failed preview.
- A Loader around `ScreencastingRequest` was retried in this increment and again produced `PipeWireSourceStream not found`. The persistent request was restored.

## Corrections

- `CaptureStream` now refuses empty, malformed and null window identifiers and fails locally with `invalid window identifier`. `retry_exhaustion` still reaches `failed`, without asking KWin to look up the null UUID.
- Request cancellation uses `uuid = undefined`, which clears the property without a lookup.
- After four unanswered inner lookups, `CaptureStream` reports `no capture stream was offered` instead of waiting only for the controller timeout.
- `requestTimeout` is 1600 ms so the four 250 ms lookups can finish inside one generation.
- `CaptureRuntime` writes `$BLACKSWAN_RUN/runtime.json` once a second when `BLACKSWAN_RUN` is set. Detailed `capture-diag.jsonl` is written only when `BLACKSWAN_CAPTURE_DIAG` is set.

Privacy behaviour is unchanged: unknown or locked sessions still block capture, exclusion still drops stream and cache, and generation checks still discard late replies.

## After the identifier and timeout changes

| Suite | Size | Result |
| --- | --- | --- |
| `m341.py capture` | 1920×1080 | [63 passed](capture-1920-after-id-fix/m341-capture-1920x1080.json) |
| `m341.py capture` | 1280×720 | [63 passed](capture-1280/m341-capture-1280x720.json) |

| Log | Missing ids | Null UUID | `EGL_BAD_ALLOC` | `runtime.json` |
| --- | --- | --- | --- | --- |
| 1920 after fix | 19 | 0 | 72 | present, lock `unlocked` |
| 1280 after fix | 18 | 0 | 115 | present |

Real missing window ids remain. They are the nested KWin lookup race and still recover through bounded retries.

## Remaining

Sticky `failed` after retry exhaustion is still the specified behaviour. Restore reliability now depends on the request path succeeding within that budget. `EGL_BAD_ALLOC` remains and is investigated in Increment 2.

A later source review found that a preview already cached while visible could keep its paused stream after overflow scrolling, because the scheduler treated cached-to-cached as no policy change. `setPreviewVisible` now reapplies capture policy. The unit test `offscreenCachedDestroysRetainedStream` covers that path. Nested capture was not rerun while the M3.6.2 review desktop was open.
