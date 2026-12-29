# BlackSwanLinux
A Linux distribution for experienced users who still want computers to be exciting.

Black Swan Linux is an experimental desktop Linux distribution. It changes the desktop experience and reuses mature upstream infrastructure everywhere else. The intended desktop has a wallpaper, one floating taskbar whose entries are live miniatures of application windows, and Services, a single interface for launching, inspecting and managing software. See the [vision](docs/vision.md).

## Philosophy

The design borrows responsive layout from the web, spatial rendering and budgeting from games, and composability and inspectability from Unix. Compatibility and security come first, then computational economy, then expression. The principles are in [docs/philosophy.md](docs/philosophy.md).

## Status

This is a feasibility study. There is no installable distribution yet. The repository contains research notes and experiments that run in an isolated nested desktop.

The interaction design reference is the [Cygnet v0.1 prototype](<prototypes/desktop/Cygnet v0.1.html>), an HTML page that can be opened in a browser.

## Architecture

The provisional production architecture is a standalone Qt Quick shell on KWin, with window previews captured through PipeWire. Enlightenment, a Plasma applet and compositor-native previews are kept as references.

- [Candidate C: independent shell](docs/architecture/custom-shell.md)
- [Live window previews](docs/architecture/live-previews.md)
- [Rendering](docs/architecture/rendering.md)
- [Presentation](docs/architecture/presentation.md)
- [Preview scheduling](docs/architecture/scheduling.md)
- [Object model](docs/architecture/object-model.md)

## Running an experiment

Experiments need bubblewrap, KWin and Qt 6. The [development environment](docs/development/environment.md) lists the details. Nothing is installed and the host desktop is left alone.

```sh
experiments/shared/sandbox.py kwin
experiments/shared/m3.py run shell
experiments/custom-shell/m32.py run
experiments/custom-shell/m33.py run --demo
```

`m3.py run shell` opens the original preview shell. `m32.py run` opens the scheduled shell with an empty desktop. Click Services at the left of the taskbar to launch an installed application. `m33.py run` opens the presentation experiment; `--demo` starts several applications and `--debug` adds presentation controls.

## Reproducing benchmarks

```sh
benchmarks/scripts/bench.py deps
benchmarks/scripts/bench.py run representative --warmup 1.5 --duration 4 --results benchmarks/results/raw/m31
benchmarks/scripts/bench.py run scheduling --warmup 1.5 --duration 4 --results benchmarks/results/raw/m32
```

[benchmarks/README.md](benchmarks/README.md) describes the workloads and metrics. Recorded results are in [experiments/m3-results](experiments/m3-results), [experiments/m3.1-results](experiments/m3.1-results), [experiments/m3.2-results](experiments/m3.2-results) [experiments/m3.2.4-results](experiments/m3.2.4-results) and [experiments/m3.3-results](experiments/m3.3-results).

## Roadmap

| Milestone | Topic |
| --- | --- |
| M3.2 | Preview resource scheduling (measured) |
| M3.3 | Responsive application presentation (prototyped) |
| M3.4.0 | [Native KDE theme integration](docs/architecture/theming.md) (in review) |
| M3.4 | Spatial presentation |
| M3.5 | Implementation language |
| M4 | Application and service integration |

Ubuntu 26.04 parity and native hardware measurements follow M3.2. Details are in [presentation.md](docs/architecture/presentation.md#later-experiments).
