# M3.6.2 Increment 5 — Startup and memory

Measurements used `m36_measure.py --repeat 2` on the current tree. GPU busy sysfs nodes were absent, so GPU activity is unavailable.

## Comparison with historical observations

Idle figures below are the first settled sample of each session, matching the historical idle-desktop comparison. CPU is the percentage of one logical CPU.

| Size | Metric | M3.6 | M3.6.1 | M3.6.2 |
| --- | --- | --- | --- | --- |
| 1280×720 | Startup | 1.497 s | 1.924 s | 1.949 s |
| 1280×720 | Shell idle PSS | 95.93 MiB | 102.30 MiB | 98.99 MiB |
| 1280×720 | Session idle PSS | 213.06 MiB | 224.07 MiB | 217.63 MiB |
| 1920×1080 | Startup | 1.544 s | 1.865 s | 1.846 s |
| 1920×1080 | Shell idle PSS | 100.64 MiB | 107.57 MiB | 104.89 MiB |
| 1920×1080 | Session idle PSS | 219.43 MiB | 229.20 MiB | 223.08 MiB |

Startup remains close to M3.6.1 and above M3.6. Idle PSS is lower than the M3.6.1 observations and still above M3.6. These are repeated measurements on this host, not a claim about other machines.

## Services CPU

M3.6.1 reduced settled Services CPU. That improvement is still present.

| Size | Idle | Settings | Overview | Performance |
| --- | --- | --- | --- | --- |
| 1280 run 1 | 1.0% | 2.5% | 4.5% | 3.5% |
| 1280 run 2 | 1.0% | 1.5% | 4.0% | 3.0% |
| 1920 run 1 | 1.0% | 2.5% | 4.5% | 3.5% |
| 1920 run 2 | 1.5% | 2.5% | 3.5% | 4.0% |

`SearchCursor.qml` still uses a hard blink timer. No OpacityAnimator was reintroduced.

## Memory after Services

The first opening of Services raises shell PSS and the later idle samples stay on that plateau:

- 1280: 98.99 → 117.91 MiB after close; four open/close cycles stayed between 118.11 and 118.89 MiB.
- 1920: 104.89 → 124.29 MiB after close; later cycles stayed between 124.48 and 125.47 MiB.

That retention is bounded. It is the cost of keeping Services QML, fonts and icon caches after first use. Wallpaper restore raised shell PSS further (123.37 MiB at 1280, 137.10 MiB at 1920) because the decoded image stays available.

No additional idle services were added. Typography, colour integration and live previews were left in place.

## Idle rendering sources

`SearchCursor.qml` still uses a hard blink timer. Remaining repeating timers are the `CaptureStream` retry, the `StreamGraveyard` pump, the PresentationBar 16 ms geometry coalescer, and the caret blink. The coalescer restarts on layout changes and does not run continuously while idle. No further idle service was added.

## Startup phases

`m36_measure.py` still reports one startup interval from suite start to a usable taskbar. Nested log mtimes are last-write times, so they cannot split compositor, font and QML phases. The extra cost versus M3.6 remains associated with the M3.6.1 KDE appearance and font work. It was not treated as a new M3.6.2 regression.

Evidence: [measure-1280/measure-1280x720.json](measure-1280/measure-1280x720.json), [measure-1920/measure-1920x1080.json](measure-1920/measure-1920x1080.json).
