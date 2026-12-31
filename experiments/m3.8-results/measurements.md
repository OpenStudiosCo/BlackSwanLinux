# M3.8 measurements

Measurements used `experiments/m3.8-results/measure.py`. CPU is 2 s process ticks over wall time. 100% is one logical CPU. GPU busy counters were unavailable. Probe windows used the static capture workload.

Idle empty-desktop figures:

| Size | Idle shell PSS | Idle CPU |
| --- | --- | --- |
| 1280×720 | 97.48 MiB | 0.5% |
| 1920×1080 | 103.16 MiB | 1.0% |

These remain close to the M3.7.1 idle shell figures of 97.48 MiB and 102.80 MiB.

## Layouts

| Size | Layout | Windows | Shell PSS | Idle CPU | Streams | Overflow |
| --- | --- | --- | --- | --- | --- | --- |
| 1280×720 | Flat | 4 | 97.50 MiB | 1.0% | 4 | no |
| 1280×720 | Stacked | 4 | 97.53 MiB | 0.5% | 4 | no |
| 1280×720 | Angled | 4 | 98.80 MiB | 0.5% | 4 | no |
| 1280×720 | Flat | 8 | 100.29 MiB | 0.5% | 8 | no |
| 1280×720 | Stacked | 8 | 100.29 MiB | 0.5% | 8 | no |
| 1280×720 | Angled | 8 | 100.29 MiB | 0.5% | 8 | no |
| 1280×720 | Flat | 20 | 109.33 MiB | 2.0% | 20 | yes |
| 1280×720 | Stacked | 20 | 108.46 MiB | 0.5% | 17 | yes |
| 1280×720 | Angled | 20 | 107.33 MiB | 0.5% | 14 | yes |
| 1920×1080 | Flat | 4 | 103.45 MiB | 1.0% | 4 | no |
| 1920×1080 | Stacked | 4 | 103.45 MiB | 1.0% | 4 | no |
| 1920×1080 | Angled | 4 | 104.63 MiB | 0.5% | 4 | no |
| 1920×1080 | Flat | 20 | 117.10 MiB | 2.0% | 20 | no |
| 1920×1080 | Stacked | 20 | 117.44 MiB | 1.0% | 20 | no |
| 1920×1080 | Angled | 20 | 117.49 MiB | 1.0% | 20 | no |

Changing layout did not add capture streams. At 1280×720 with twenty windows, Stacked and Angled overflowed and cached some off-screen previews, which reduced active streams. Settled idle CPU stayed in the same range as Flat. Hover travel across stacked previews did not leave a higher settled CPU.

Angled four-window PSS was about 1.3 MiB higher than Flat. That difference is small.

## Services and relationships

| Size | Services closed after 20 windows | Overview open | Closed again |
| --- | --- | --- | --- |
| 1280×720 | 109.89 MiB, 0.5% CPU | 139.21 MiB, 2.0% CPU | 139.32 MiB, 0.5% CPU |
| 1920×1080 | 117.62 MiB, 0.5% CPU | 150.49 MiB, 3.0% CPU | 143.52 MiB, 0.5% CPU |

Relationship sampling runs only while Services is open. Opening Overview still raises shell PSS, as in earlier milestones, and CPU returns to idle after close. No continuous background relationship monitor was added.

Raw JSON: [measure/measure-1280x720.json](measure/measure-1280x720.json), [measure/measure-1920x1080.json](measure/measure-1920x1080.json).
