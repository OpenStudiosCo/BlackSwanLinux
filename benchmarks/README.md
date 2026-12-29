# Rendering and video benchmarks

Reusable regression workloads for Black Swan. They run inside the isolated
[sandbox](../experiments/shared/sandbox.py) and drive the M3 and M3.1 preview
implementations through the same helpers.

| Path | Contents |
| --- | --- |
| [workloads/glwork.cpp](workloads/glwork.cpp) | OpenGL 3.3 application for the HSL cube, cube swarm and procedural fragment field |
| [workloads/shaders](workloads/shaders) | GLSL shaders, compiled into the application |
| [workloads/monitor](workloads/monitor) | Passive KWin effect reporting window state and content updates |
| [scripts/make-media.sh](scripts/make-media.sh) | Generates synthetic test videos in `build/media` |
| [scripts/workloads.py](scripts/workloads.py) | Workload launchers and per-application measurements |
| [scripts/bench.py](scripts/bench.py) | Benchmark runner |

## Usage

```sh
benchmarks/scripts/bench.py deps
benchmarks/scripts/bench.py build
benchmarks/scripts/bench.py run representative --results benchmarks/results/raw/today
benchmarks/scripts/bench.py run custom --candidates none,shell --workloads swarm-5000-c200,video-h264-1080p60 \
  --visibility visible,minimized --previews suspended,live,limited --latency
benchmarks/scripts/bench.py run custom --video ~/Videos/sample.mp4
benchmarks/scripts/bench.py scale swarm --complexity 500
benchmarks/scripts/bench.py glfinish --headless --workloads field-heavy --visibility fullscreen
benchmarks/scripts/bench.py inspect cube swarm-500 video-h264-1080p60
```

`glfinish` measures KWin's screencast `glFinish` wait while a workload is previewed and compares it with a `glFlush` substitution. `--mpv-context` selects mpv's rendering backend. `bench.py --help` lists every option.

### Workloads

| Name | Description |
| --- | --- |
| `cube` | One rotating cube coloured by HSL coordinates |
| `swarm-N` or `swarm-N-cK` | N seeded, independently spinning, lit cubes with K extra shader iterations per pixel |
| `field-light`, `field-medium`, `field-heavy` or `field-N` | One full-window triangle running a procedural fragment loop |
| `video-PRESET` | mpv playing a generated clip |
| `video-user` | mpv playing the file given by `--video` |
| `mixed` | Cube, 500-cube swarm, 1080p60 video, an updating terminal and four static windows |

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
- `custom`: chosen workloads, visibility and preview states.

Candidates are `none` (no preview infrastructure), `shell` (PipeWire),
`native-qml` and `native-draw`. Visibility states are `visible`, `obscured`,
`minimized`, `workspace` and `fullscreen`. Preview states are `suspended`,
`live` and `limited`, the last using `--preview-fps` on `shell`.

## Measurement

- Each case warms up, then every sample waits `--warmup` seconds after changing
  state and measures for `--duration` seconds. Repetitions alternate state order.
- Resource figures are split into each source application, the compositor, the
  shell, the PipeWire daemons, background windows, other processes and the whole
  session. KWin's own capture work and the native probes are part of the
  compositor figure.
- CPU is the percentage of one logical CPU core. GPU figures come from
  `nvidia-smi pmon`.
- GL workloads report fps, frame-time percentiles, the 1% low, CPU submission
  time, GPU time from timer queries and whether they are CPU-bound, GPU-bound,
  frame-limited or undetermined.
- `presented_fps` counts content updates that KWin received from the window.
- Video playback uses mpv with `hwdec=auto-safe`. Hardware decoding counts as
  active only when mpv reports a hardware decoder and hardware frames.
- Cases that render or decode in software are stored under `software_rendering`.
  `--software` forces that path. Unavailable workloads are stored under
  `unsupported`.
- One benchmark runs at a time, enforced by a per-user lock and a check for
  active sandbox sessions.

## Limitations

- Results describe a nested or headless KWin session. They are for relative
  comparison and regression checks, and do not measure native hardware
  performance.
- The sandbox has no audio device, so mpv uses its null audio output and A/V
  sync is measured against that clock.
- Video preview latency starts at mpv's timeline position and includes the
  player's own output delay. It is available for generated clips only.
- `native-qml` and `native-draw` have no preview frame-rate limit.
- Per-process GPU and video decoder utilisation need `nvidia-smi`.
- The monitor effect was built against KWin 6.8.4.
