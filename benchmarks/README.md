# Rendering and video benchmarks

Reusable regression workloads for Black Swan. They run inside the isolated
[sandbox](../experiments/shared/sandbox.py) and drive the M3 and M3.1 preview
implementations and the M3.2 scheduled shell through the same helpers.

| Path | Contents |
| --- | --- |
| [workloads/glwork.cpp](workloads/glwork.cpp) | OpenGL 3.3 application for the HSL cube, cube swarm and procedural fragment field |
| [workloads/shaders](workloads/shaders) | GLSL shaders, compiled into the application |
| [workloads/monitor](workloads/monitor) | Passive KWin effect reporting window state and content updates |
| [scripts/make-media.sh](scripts/make-media.sh) | Generates synthetic test videos in `build/media` |
| [scripts/workloads.py](scripts/workloads.py) | Workload launchers and per-application measurements |
| [scripts/bench.py](scripts/bench.py) | Command line, suites and session orchestration |
| [scripts/measure.py](scripts/measure.py) | Process-group resource accounting and per-window measurements |
| [scripts/report.py](scripts/report.py) | Validity checks, summaries, comparisons and result serialisation |
| [scripts/provenance.py](scripts/provenance.py) | Environment metadata |
| [tests/test_bench.py](tests/test_bench.py) | Unit tests for validation, accounting and result handling |

## Usage

```sh
benchmarks/scripts/bench.py deps
benchmarks/scripts/bench.py build
benchmarks/scripts/bench.py run representative --results benchmarks/results/raw/today
benchmarks/scripts/bench.py run custom --candidates none,shell --workloads swarm-5000-c200,video-h264-1080p60 \
  --visibility visible,minimized --previews suspended,live,limited --latency
benchmarks/scripts/bench.py run custom --video ~/Videos/sample.mp4
benchmarks/scripts/bench.py run capture-modes --warmup 1.5 --duration 4 --results benchmarks/results/raw/m32
benchmarks/scripts/bench.py run custom --candidates scheduled --workloads probe --count 5 --visibility minimized \
  --previews suspended,rate-10,intermittent-1,cached,scheduled
benchmarks/scripts/bench.py scale swarm --complexity 500
benchmarks/scripts/bench.py glfinish --headless --workloads field-heavy --visibility fullscreen
benchmarks/scripts/bench.py inspect cube swarm-500 video-h264-1080p60
```

`bench.py build` builds every component. A run builds only the components its candidates use, through [experiments/shared/build.py](../experiments/shared/build.py).

`glfinish` measures KWin's screencast `glFinish` wait while a workload is previewed and compares it with a `glFlush` substitution. `--mpv-context` selects mpv's rendering backend. `bench.py --help` lists every option.

### Workloads

| Name | Description |
| --- | --- |
| `cube` | One rotating cube coloured by HSL coordinates |
| `swarm-N` or `swarm-N-cK` | N seeded, independently spinning, lit cubes with K extra shader iterations per pixel |
| `field-light`, `field-medium`, `field-heavy` or `field-N` | One full-window triangle running a procedural fragment loop |
| `video-PRESET` | mpv playing a generated clip |
| `video-user` | mpv playing the file given by `--video` |
| `probe` | Animated Qt Quick 2D surface |
| `probe-static` | Static Qt Quick window |
| `probe-pair` | Two animated windows owned by one process |
| `mixed` | Cube, 500-cube swarm, 1080p60 video, an updating terminal and four static windows |
| `desktop` | `--count` windows: a focused cube followed by minimized, static and visible probes |

Media presets are `h264-720p30`, `h264-1080p30`, `h264-1080p60`, `hevc-2160p60`,
`vp9-1080p30` and `av1-1080p30`. The generated scene is deterministic; set
`BLACKSWAN_MEDIA_THREADS=1` when the encoded bitstream must also be identical. `--size`, `--fps`, `--uncapped`, `--seed` and
`--no-instancing` configure the GL workloads. `scale` quadruples the swarm size or
field complexity under uncapped rendering until the frame rate falls below the
display refresh rate.

### Suites

- `baseline`: every workload visible.
- `conditions`: a heavy swarm and 1080p60 video in every visibility state.
- `mixed`: the mixed workload.
- `representative`: the reduced matrix used for M3.1.
- `uncapped`: GL workloads without frame pacing, to identify their limit.
- `capture-modes`: nine capture modes on minimized probes and heavy swarms, at 1 and 5 windows.
- `scheduling`: the `desktop` workload at 1, 5, 10 and 20 windows.
- `scheduled-workloads`: representative workloads under scheduling.
- `custom`: chosen workloads, visibility and preview states.

Candidates are `none` (no preview infrastructure), `shell` (the original
PipeWire shell), `native-qml`, `native-draw` and `scheduled` (the M3.2 shell).
Visibility states are `visible`, `obscured`, `minimized`, `workspace` and
`fullscreen`. Preview states are `suspended`, `live` and `limited`, the last
using `--preview-fps`. `scheduled` also accepts `rate-FPS`, `intermittent-HZ`,
`cached` and `scheduled`. Modes a candidate does not support are listed under
`skipped`.

## Measurement

- Each case warms up, then every sample waits `--warmup` seconds after changing
  state and measures for `--duration` seconds. Repetitions alternate state order.
- Resource figures are split into each source application, the compositor, the
  shell, the PipeWire daemons, background windows, other processes and the whole
  session. KWin's own capture work and the native probes are part of the
  compositor figure.
- CPU is the percentage of one logical CPU core. GPU figures come from
  `nvidia-smi pmon`.
- GL workloads report `app_fps`, frame-time percentiles, the 1% low, CPU submission
  time, GPU time from timer queries and whether they are CPU-bound, GPU-bound,
  frame-limited or undetermined.
- Video playback uses mpv with `hwdec=auto-safe`. Hardware decoding counts as
  active only when mpv reports a hardware decoder and hardware frames.
- Cases that render or decode in software are stored under `software_rendering`.
  `--software` forces that path. Unavailable workloads are stored under
  `unsupported`.
- One benchmark runs at a time, enforced by a per-user lock and a check for
  active sandbox sessions.

### Metrics

Each result file repeats these definitions under `metrics`.

| Metric | Unit | Kind | Source |
| --- | --- | --- | --- |
| `app_fps` | frames/s | measured | Frames submitted by glwork or the probe. Unavailable for mpv and terminals |
| `damage_per_s` | notifications/s | measured | KWin `windowDamaged` notifications for one window |
| `captured_frames_per_s` | frames/s | measured | PipeWire frames received by the shell. Unavailable for native previews |
| `preview_updates_per_s` | updates/s | estimated | Captured frames followed by a swap of the shell window, or native redraws |
| `display_presentation` | frames/s | unavailable | The sandbox cannot observe physical scanout |
| `estimated_decoder_fps` | frames/s | estimated | mpv timeline advance times the stream rate, minus decoder drops |
| `preview_age_ms` | ms | measured | Age of the frame the preview shows at the end of the sample. Estimated for snapshots and marked by `capture.age_kind` |
| `negotiation_ms` | ms | measured | From requesting a stream to its first frame |
| `wakeup_ms` | ms | measured | From resuming capture to the accepted frame |
| `idle_return_ms` | ms | measured | From suspending capture until hidden windows stop damaging |

Schema 2 stores resources per process group under `sources` and per-window
figures under `windows`, keyed by KWin's window ID. Summaries name windows by
their position within a source, such as `source.probe-pair.window1.damage_per_s`.
`source.X.windowN.fps` is the capture rate limit chosen for that window, where 0
means unrestricted or not continuous. `report.load()` reads M3.1 schema 1 files
and maps their names.

### Validity

Every sample and case has a status of `ok`, `failed`, `incomplete` or
`unsupported`. A live sample fails if a required preview is missing, not ready,
or shows no activity for animated content. Suspended and cached samples fail if
capture is still active. Intermittent samples fail if no new frame was captured.
Cases with invalid samples are kept under `invalid` with their diagnostics and
are excluded from comparisons, and the run exits non-zero.

### Provenance and results

Results record the repository revision and dirty state, operating system,
kernel, GPU and driver, KWin, Qt and KPipeWire versions, rendering backend,
session type, display configuration, workload configuration, scheduling policy
and timings. Host names, user names and filesystem paths are omitted.

`--results DIR` writes `<suite>.json`, or `<name>.json` with `--name`. The
runner refuses to write inside `experiments/m3-results` or
`experiments/m3.1-results` and refuses to replace an existing result.

## Limitations

- Results describe a nested or headless KWin session. They are for relative
  comparison and regression checks, and do not measure native hardware
  performance.
- The sandbox has no audio device, so mpv uses its null audio output and A/V
  sync is measured against that clock.
- Video preview latency starts at mpv's timeline position and includes the
  player's own output delay. It is available for generated clips only.
- `native-qml` and `native-draw` have no preview frame-rate limit.
- Intermittent samples last at least three refresh periods and `scheduled`
  samples at least 6 seconds.
- Benchmark runs ignore the host pointer over the scheduled shell.
- `idle_return_ms` is sampled every 50 ms, starting once suspension is confirmed.
- In `capture-modes.json`, `scheduled-workloads.json`, `headless-check.json` and
  `scheduling-greedy.json`, `wakeup_ms` carries over from earlier policies, so
  only its intermittent values are meaningful. `methodology-check.json` records
  `preview_age_ms` for suspended previews. Both were corrected afterwards.
  [validity.json](validity.json) lists these cases, and `report.load()` removes
  the affected values. `report.load(path, exclude=False)` returns the file as
  recorded.
- Snapshot ages in the M3.2 results could be taken from a frame received after
  the snapshot was requested.
- Per-process GPU and video decoder utilisation need `nvidia-smi`.
- The monitor effect builds against KWin 6.6.7 and 6.8.4. It has only been run on 6.8.4.
