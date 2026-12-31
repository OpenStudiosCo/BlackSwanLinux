# M3.6.2 Increment 2 — Graphics resource management

Hardware acceleration and DMA-BUF capture stayed enabled. GPU busy and memory counters were unavailable on this Intel Iris Xe host (`intel_gpu_top` is not installed; the existing helper only reads `nvidia-smi`). Those counters are recorded as `null`, not zero.

## EGL_BAD_ALLOC

The shell log line `invalid image "EGL_BAD_ALLOC"` is produced by KPipeWire `GLHelpers::createImage`, which calls `eglCreateImageKHR` to import a DMA-BUF. `PipeWireSourceItem::updateTextureDmaBuf` then asks the stream to renegotiate the modifier. The message appears on passing and failing runs. It is not, by itself, the cause of `no capture stream was offered`.

On the 1280 resource run after pacing, `EGL_BAD_ALLOC` rose from 3 during overflow to 55 after overflow windows closed. The remaining two previews still restored. The accelerated path stayed in use: overflow samples held DMA-BUF file descriptors, and live previews continued.

A global software fallback was not introduced.

## Nested PipeWire abort

The restore failure `preview did not restore after taskbar show` was reproduced after overflow teardown.

Confirmed sequence in `.sandbox/m362-resources-1280x720-20261231-114832` and later `.sandbox/m362-resources-1920x1080-20261231-120024`:

1. Overflow held 20 streams at 1280 and 24 at 1920. Previews were live.
2. Overflow probes were closed in one burst.
3. Nested PipeWire logged `invalid memory type 4` or `8`, then `unknown peer`, then `double free or corruption (!prev)`.
4. KWin logged `PipeWire remote error: connection error` and repeated `Failed to connect PipeWire context`.
5. The shell logged `error creating screencast "Failed to connect PipeWire context"`. Capture then failed with the sticky error `no capture stream was offered`.

The nested sandbox does not restart PipeWire, and KWin 6.6.7 did not recover the connection. Once PipeWire has aborted, retries cannot restore previews.

Pacing overflow probe termination by 80 ms in a diagnostic run (`resources-1920-paced-drop`) avoided the abort. That is evidence that the burst teardown is the trigger. It is not a production correction.

## Corrections

- The capture runtime opens at most three new streams every 40 ms.
- Retired `CaptureStream` items move to `StreamGraveyard` and release PipeWire nodes one at a time, 80 ms apart. A first graveyard of three streams every 40 ms was not enough at 1920.
- Privacy rules are unchanged: eligibility, lock state and generation checks still apply. A retiring stream ignores late frames.

## Resource measurements after the correction

Burst overflow teardown, no probe-drop pacing.

| Size | Result | Evidence |
| --- | --- | --- |
| 1280×720 | passed | [resources-1280-graveyard80/m362-resources-1280x720.json](resources-1280-graveyard80/m362-resources-1280x720.json) |
| 1920×1080 | passed | [resources-1920-graveyard80/m362-resources-1920x1080.json](resources-1920-graveyard80/m362-resources-1920x1080.json) |

1280 idle shell PSS 98.90 MiB, session 217.67 MiB. Overflow held 20 streams, 397 shell FDs and 171 DMA-BUF FDs. After close, shell FDs were 32, DMA-BUF FDs 0, idle CPU 1.0%. FD growth from idle to after close was −6.

1920 idle shell PSS 104.81 MiB, session 224.00 MiB. After overflow close, two streams remained and taskbar hide/show restored. After close, shell FDs were 32. FD growth was −7.

Failed runs kept for diagnosis:

- [resources-1280-fail/](resources-1280-fail/) — first 1280 PipeWire abort
- [resources-1920-probe53/](resources-1920-probe53/) — 1920 overflow populate stalled; probe 0 missed about 8 s of frame reports and probe 53 missed the 15 s ready wait
- 1920 burst after 40 ms graveyard: sandbox `.sandbox/m362-resources-1920x1080-20261231-120024`

## Remaining

- `EGL_BAD_ALLOC` still occurs during overflow teardown. Previews recovered in the passing resource runs.
- `QFSFileEngine::open: No file name specified` still appears about once per new window. Empty wallpaper and icon sources were reduced; the remaining line is not yet tied to a preview failure.
- Nested PipeWire abort remains possible if teardown pacing is removed. Stress tests will exercise the paced path again.
- Nested KWin on this host stayed on Iris Xe when only `LIBGL_ALWAYS_SOFTWARE=1` was set. With `MESA_LOADER_DRIVER_OVERRIDE=llvmpipe`, compositing used llvmpipe and a live preview streamed over `pipewire-shm`. `KWIN_COMPOSE=Q` used QPainter; KWin then rejected screencast with `Unsupported compositing type`. Hardware DMA-BUF stayed enabled on the accelerated path. See [software-llvmpipe/result.txt](software-llvmpipe/result.txt).
