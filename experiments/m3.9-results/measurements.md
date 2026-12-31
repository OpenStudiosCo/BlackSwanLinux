# M3.9 resource measurements

Measured in isolated nested sessions. Settled shell CPU is a two-second sample. No optimisation campaign was run.

## 1280x720

| State | Streams | Visible cells | Idle shell CPU | PSS MiB |
| --- | --- | --- | --- | --- |
| Empty desktop | 0 | 0 | 0.5% | 98.72 |
| Four windows | 4 | 4 | 1.0% | 98.69 |
| Eight windows | 8 | 8 | 1.5% | 99.73 |
| Collapsed stacks | 5 | 5 | 0.5% | 96.03 |
| Expanded stack | 7 | 7 | 0.5% | 97.40 |
| After drag | 5 | 5 | 0.5% | 96.84 |
| Show Desktop | 5 | 5 | 0.5% | 96.91 |
| Show Desktop restored | 5 | 5 | 0.5% | 96.91 |

## 1920x1080

| State | Streams | Visible cells | Idle shell CPU | PSS MiB |
| --- | --- | --- | --- | --- |
| Empty desktop | 0 | 0 | 0.5% | 103.64 |
| Four windows | 4 | 4 | 1.0% | 103.84 |
| Eight windows | 8 | 8 | 1.0% | 104.89 |
| Collapsed stacks | 5 | 5 | 1.0% | 101.39 |
| Expanded stack | 7 | 7 | 0.5% | 103.05 |
| After drag | 5 | 5 | 1.0% | 102.47 |
| Show Desktop | 5 | 5 | 1.0% | 102.55 |
| Show Desktop restored | 5 | 5 | 0.5% | 102.56 |

Collapsed stacks hide extra members, so those members follow the existing off-screen cache policy and drop their live streams. Expanding a stack reopens the hidden member stream. The per-window lifetime `streams` counter can become 2 after that reopen. That is a later generation of the same window, not a second simultaneous stream.

Raw data: [measure/measure-1280x720.json](measure/measure-1280x720.json), [measure/measure-1920x1080.json](measure/measure-1920x1080.json).
