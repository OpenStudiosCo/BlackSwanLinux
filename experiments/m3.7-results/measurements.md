# M3.7 measurements

Measurements used `m36_measure.py --repeat 2`. CPU is 2 s process ticks over wall time. 100% is one logical CPU. GPU counters were unavailable.

Idle figures are the first settled sample of each session.

| Size | Startup | Fresh idle shell PSS | Fresh idle session PSS | Idle CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 1.848 s | 97.60 MiB | 216.18 MiB | 1.5% |
| 1920×1080 | 1.858 s | 103.54 MiB | 220.58 MiB | 1.0% |

M3.6.2 baseline:

| Size | Startup | Fresh idle shell PSS | Fresh idle session PSS | Idle CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 1.949 s | 98.99 MiB | 217.63 MiB | 1.0% |
| 1920×1080 | 1.846 s | 104.89 MiB | 223.08 MiB | 1.0% |

Startup and idle PSS stayed close to M3.6.2. Idle CPU at 1280 was 1.5% on the first sample.

## Services

| Size | First Programs open | Settled reopen | First Programs CPU | Settled Overview CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 0.094 s | 0.093 s | 21.5% | 4.5% |
| 1920×1080 | 0.104 s | 0.155 s | 23.0% | 4.0% |

M3.6.2 first Programs open at 1280 was 0.513 s. Settled Services CPU remains in the low single digits after the first open.

After the first Services open, shell PSS rose to 118.01 MiB at 1280 and 123.52 MiB at 1920 after close, then stayed on that plateau through four open/close cycles.

## Processes and packages

Idle nested sessions still contain PipeWire, WirePlumber, KWin and `blackswan-shell`. No extra daemon was added.

Runtime discovery uses already-installed `libkf6service6` and `kbuildsycoca6`. Compile-time `libkf6service-dev` plus `libkf6archive-dev` and `libkf6doctools-dev` were extracted under `build/kf6-dev` because authenticated `apt install` was unavailable. Host Plasma stayed on Psion.
