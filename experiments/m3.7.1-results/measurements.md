# M3.7.1 measurements

Measurements used `m36_measure.py --repeat 2`. CPU is 2 s process ticks over wall time. 100% is one logical CPU. GPU counters were unavailable. Launch latency used `launch_measure.py` and waited until the application window was listed.

Idle figures are the first settled sample of each session.

| Size | Startup | Fresh idle shell PSS | Fresh idle session PSS | Idle CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 1.892 s | 97.48 MiB | 214.13 MiB | 1.5% |
| 1920×1080 | 1.916 s | 102.80 MiB | 221.14 MiB | 1.5% |

M3.7 baseline:

| Size | Startup | Fresh idle shell PSS | Fresh idle session PSS | Idle CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 1.848 s | 97.60 MiB | 216.18 MiB | 1.5% |
| 1920×1080 | 1.858 s | 103.54 MiB | 220.58 MiB | 1.0% |

Startup is about 40–60 ms slower than M3.7. Idle shell PSS stayed within 1 MiB. 1920 idle CPU was 1.5% on this sample against 1.0% in M3.7. These differences are small and were not treated as a dedicated optimisation pass.

## Services

| Size | First Programs open | Settled reopen | First Programs CPU | Settled Overview CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 0.104 s | 0.145 s | 26.5% | 4.0% |
| 1920×1080 | 0.115 s | 0.114 s | 24.0% | 4.0% |

M3.7 first Programs open was 0.094 s at 1280 and 0.104 s at 1920. Settled Overview CPU remains in the low single digits.

After the first Services open, shell PSS rose to 116.58 MiB at 1280 and 123.00 MiB at 1920 after close, then stayed on that plateau through four open/close cycles.

## Application launch

Time from the Black Swan launch request until the window appeared:

| Size | Kate | Konsole | Dolphin |
| --- | --- | --- | --- |
| 1280×720 | 0.808 s | 0.709 s | 0.864 s |
| 1920×1080 | 0.801 s | 0.710 s | 0.762 s |

M3.7 did not record comparable launch latency. These figures include native application startup, not only the KIO job.

## Processes and packages

Idle nested sessions still contain PipeWire, WirePlumber, KWin and `blackswan-shell`. No extra daemon was added. Launching now uses the already-installed KIO runtime libraries.
