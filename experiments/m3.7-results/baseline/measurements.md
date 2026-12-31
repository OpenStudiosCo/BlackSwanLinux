# M3.6.2 measurement baseline

Source: [experiments/m3.6.2-results/README.md](../../m3.6.2-results/README.md) and [increment5](../../m3.6.2-results/increment5/README.md). Nested Yoga, KWin 6.6.7, Intel Iris Xe. CPU is 2 s process ticks over wall time. 100% is one logical CPU. GPU counters were unavailable.

| Size | Startup | Fresh idle shell PSS | Fresh idle session PSS | Idle CPU |
| --- | --- | --- | --- | --- |
| 1280×720 | 1.949 s | 98.99 MiB | 217.63 MiB | 1.0% |
| 1920×1080 | 1.846 s | 104.89 MiB | 223.08 MiB | 1.0% |

After the first Services open, shell PSS rose by about 19 MiB and stayed on that plateau. Settled Services CPU remained in the low single digits.

M3.7 compares against these figures. Architectural work must not reopen capture optimisation, and must preserve M3.6.2 stream pacing, graveyard retirement, privacy and runtime diagnostics.
