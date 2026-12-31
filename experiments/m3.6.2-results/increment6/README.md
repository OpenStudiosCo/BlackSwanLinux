# M3.6.2 Increment 6 — Stress

Primary capture transitions ran for 20 cycles at both target sizes. Overflow used enough static probes for the taskbar to overflow, then scrolled both ways. GPU counters were unavailable and are recorded as `null`.

## Workload

Each stress session opened two animated probes, then repeated:

- taskbar hide and show
- scheduled suspend and resume
- cached pause and resume
- minimize and restore
- overflow populate, scroll to the end, and restore
- rapid activation switching
- window launch and close
- interrupted minimize/restore
- eight Reflow and eight Scale minimize/restore cycles
- Services open/close with search text
- Services view switching
- colour-scheme changes

Probe count stayed at or below 36. The session stopped if available memory fell below 1536 MiB.

## Stress results

| Size | Result | Evidence |
| --- | --- | --- |
| 1280×720 first run | passed; overflow used the earlier 12-window cap | [stress-1280-first/](stress-1280-first/) |
| 1280×720 | passed 20 primary cycles and 20 overflow cycles | [stress-1280x720.json](stress-1280x720.json/m362-stress-1280x720.json) |
| 1920×1080 first run | failed: overflow check ran before overflow was active | [stress-1920-fail/](stress-1920-fail/) |
| 1920×1080 second run | failed: 24 narrow static cells still fitted the 1920 bar | [stress-1920-no-overflow/](stress-1920-no-overflow/) |
| 1920×1080 | passed after the overflow populate matched the existing tray suite bound of 36 windows | [stress-1920x1080.json](stress-1920x1080.json/m362-stress-1920x1080.json) |

After the passing 1280 run, shell PSS was 135.86 MiB, session PSS 296.63 MiB, idle CPU 1.5%, shell FDs 38, streams 0. After the passing 1920 run, shell PSS was 137.29 MiB, session PSS 302.85 MiB, idle CPU 1.0%, shell FDs 39, streams 0. Those PSS figures include the Services cache from earlier in the same session.

`EGL_BAD_ALLOC` and occasional missing window ids remained in the logs. Nested PipeWire did not abort. Previews restored.

## Endurance

The populated 1280×720 session ran for 1825.6 seconds with Kate, Dolphin, Konsole and one animated probe. Every 30 seconds it minimized and restored the probe, opened Services, and occasionally changed colour scheme. 68 samples were recorded.

| Quantity | Start | Mid | End |
| --- | --- | --- | --- |
| Shell PSS | 99.34 MiB | 132.87 MiB | 133.31 MiB |
| Session PSS | 407.16 MiB | 463.28 MiB | 474.01 MiB |
| Shell FDs | 115 | 114 | 108 |
| Streams | 4 | 4 | 4 |
| Failed captures | 0 | 0 | 0 |
| Probe preview | live, 30 ms | live, 21 ms | live, 12 ms |

Shell PSS rose after the first Services open and then stayed between 130 and 134 MiB. File descriptors did not grow. The probe preview stayed live. CPU samples of 10–22% are from the interacting session, not settled idle. GPU counters were unavailable.

Evidence: [endurance-1280x720.json](endurance-1280x720.json/m362-endurance-1280x720.json). Nested PipeWire did not abort. `EGL_BAD_ALLOC` reached 18 lines and did not stop preview updates.
