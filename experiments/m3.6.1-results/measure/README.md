# M3.6.1 resource measurements

CPU percentages are process CPU ticks over a 2 second wall interval. **100% is one logical CPU.** This Yoga host has 20 threads.

Each size ran three times after a 5 second idle settle. Unavailable GPU busy counters are reported as unavailable, not zero. Capture rates from `runtime.json` were unavailable in these sessions.

The host had 2.5 GiB of 4 GiB swap in use later in the milestone, while regression was running. The measurement JSON files do not record swap state.

## 1280×720

Fresh M3.6.1 baseline on this host, before the milestone changes: [../baseline/measure-1280x720.json](../baseline/measure-1280x720.json). After measurements: [measure-1280x720.json](measure-1280x720.json).

| Quantity | Baseline | After |
| --- | --- | --- |
| Startup | 1.497 s | 1.924 s |
| First idle shell PSS | 95.93 MiB | 102.30 MiB |
| First idle session PSS | 213.06 MiB | 224.07 MiB |
| Idle shell CPU | 0.5%, 1.0% | 1.5%, 1.0%, 1.5% |
| Programs CPU | 27.5%, 27.5% | 25.5%, 3.0%, 2.5% |
| Overview CPU | 22.0%, 21.0% | 4.0%, 3.5%, 4.0% |
| Performance CPU | 22.0%, 21.5% | 3.5%, 4.5%, 3.5% |
| Settings CPU | not sampled | 2.0%, 2.5%, 2.0% |
| Settings, Services capture excluded | not sampled | 2.0%, 2.0%, 2.0% |
| Programs open latency | 0.562 s, 0.278 s | 0.186 s, 0.227 s, 0.248 s |
| Reopen latency | 0.236 s, 0.278 s | 0.266 s, 0.228 s, 0.226 s |

The first Programs sample after a cold open can still be high while the manager settles. Later samples match the Increment 4 caret correction. Static Settings is a few percent of one CPU.

After Services has been opened, closed-shell PSS stays about 122 MiB. Four open/close cycles stayed between 122.09 and 123.47 MiB. That retained memory is the first-open cache, not a leak across cycles.

Idle PSS after the milestone is about 6 MiB higher than the fresh baseline. Startup is about 0.43 s slower. Those two figures are modest regressions against this host's fresh baseline and are not treated as Services CPU.

## 1920×1080

Fresh baseline: [../baseline/measure-1920x1080.json](../baseline/measure-1920x1080.json). After: [measure-1920x1080.json](measure-1920x1080.json).

| Quantity | Baseline | After |
| --- | --- | --- |
| Startup | 1.544 s | 1.865 s |
| First idle shell PSS | 100.64 MiB | 107.57 MiB |
| First idle session PSS | 219.43 MiB | 229.20 MiB |
| Programs CPU | 27.0%, 27.5% | 22.5%, 3.0%, 2.5% |
| Overview CPU | 22.0%, 23.0% | 4.5%, 3.5%, 4.0% |
| Settings CPU | not sampled | 2.5%, 2.5%, 1.5% |
| Open/close cycle PSS | not sampled | 127.36–128.99 MiB |

GPU busy was unavailable on this Intel host. No extra resident services were added.
