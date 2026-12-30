# BlackSwanLinux
A Linux distribution for experienced users who still want computers to be exciting.

Black Swan Linux is an experimental desktop Linux distribution. It changes the desktop experience and reuses mature upstream infrastructure everywhere else. The intended desktop has a wallpaper, one floating taskbar whose entries are live miniatures of application windows, and Services, a single interface for launching, inspecting and managing software. See the [vision](docs/vision.md).

## Philosophy

The design borrows responsive layout from the web, spatial rendering and budgeting from games, and composability and inspectability from Unix. Compatibility and security come first, then computational economy, then expression. The principles are in [docs/philosophy.md](docs/philosophy.md).

## Status

This is a feasibility study. There is no installable distribution yet. The repository contains research notes and experiments that run in an isolated nested desktop or in an Ubuntu 26.04 virtual machine. The behaviour established so far is recorded in the [desktop specification](docs/specification.md).

The interaction design reference is the [Cygnet v0.1 prototype](<prototypes/desktop/Cygnet v0.1.html>), an HTML page that can be opened in a browser.

## Architecture

The provisional production architecture is a standalone Qt Quick shell on KWin, with window previews captured through PipeWire. Enlightenment, a Plasma applet and compositor-native previews are kept as references.

- [Candidate C: independent shell](docs/architecture/custom-shell.md)
- [Live window previews](docs/architecture/live-previews.md)
- [Rendering](docs/architecture/rendering.md)
- [Presentation](docs/architecture/presentation.md)
- [Preview scheduling](docs/architecture/scheduling.md)
- [Framework integration](docs/architecture/framework-integration.md)
- [Theming](docs/architecture/theming.md)
- [Platform independence](docs/architecture/platform-independence.md)
- [Object model](docs/architecture/object-model.md)

## Running the desktop

The desktop needs bubblewrap, KWin and Qt 6. The [development environment](docs/development/environment.md) lists the details. Nothing is installed and the host desktop is left alone.

```sh
experiments/custom-shell/m342.py run                          # empty desktop
experiments/custom-shell/m342.py run --demo                   # representative applications
experiments/custom-shell/m342.py run --demo --size 1920x1080
experiments/custom-shell/m342.py run --demo --debug           # presentation badges and controls
experiments/custom-shell/m342.py run --no-animations
```

The current desktop is [PresentationShell.qml](experiments/custom-shell/PresentationShell.qml). Click Services at the left of the taskbar to launch an installed application. Click a preview to activate, minimize or restore its window, middle-click to close it and right-click to choose its presentation mode. System Settings in the Services drawer changes the colours, fonts and icons.

The same desktop runs in the [Ubuntu 26.04 virtual machine](docs/development/ubuntu-26.04.md#ubuntu-virtual-machine):

```sh
provisioning/ubuntu-26.04/vm.py setup
provisioning/ubuntu-26.04/vm.py provision
provisioning/ubuntu-26.04/vm.py start --session blackswan --gui
provisioning/ubuntu-26.04/vm.py stop
```

Earlier experiments remain available for reference:

```sh
experiments/shared/sandbox.py kwin        # bare nested KWin
experiments/shared/m3.py run shell        # original preview shell
experiments/custom-shell/m32.py run       # M3.2 scheduled shell
experiments/custom-shell/m340.py run      # M3.4.0 theme review window
```

## Testing

```sh
experiments/custom-shell/m342.py regression                   # every suite at 1280x720 and 1920x1080
experiments/custom-shell/m342.py scripts --headless
experiments/custom-shell/m342.py animations --headless
experiments/custom-shell/m342.py display --headless
experiments/custom-shell/m342.py survey                       # display checks across resolutions
experiments/custom-shell/m342.py boundaries
provisioning/ubuntu-26.04/vm.py test --only blackswan-session,blackswan-lifecycle,desktop-suites
```

## Reproducing benchmarks

```sh
benchmarks/scripts/bench.py deps
benchmarks/scripts/bench.py run representative --warmup 1.5 --duration 4 --results benchmarks/results/raw/m31
benchmarks/scripts/bench.py run scheduling --warmup 1.5 --duration 4 --results benchmarks/results/raw/m32
```

[benchmarks/README.md](benchmarks/README.md) describes the workloads and metrics. Recorded results are in [experiments/m3-results](experiments/m3-results), [experiments/m3.1-results](experiments/m3.1-results), [experiments/m3.2-results](experiments/m3.2-results), [experiments/m3.2.4-results](experiments/m3.2.4-results), [experiments/m3.3-results](experiments/m3.3-results), [experiments/m3.3.1-results](experiments/m3.3.1-results), [experiments/m3.4.0-results](experiments/m3.4.0-results), [experiments/m3.4.1-results](experiments/m3.4.1-results) and [experiments/m3.4.2-results](experiments/m3.4.2-results).

## Roadmap

| Milestone | Topic |
| --- | --- |
| M3.2 | Preview resource scheduling (measured) |
| M3.3 | Responsive application presentation (prototyped) |
| M3.4.0 | [Native KDE theme integration](docs/architecture/theming.md) (integrated) |
| M3.4.1 | [Refinement and integration](docs/specification.md) (integrated) |
| M3.4.2 | [Stabilisation and platform independence](docs/architecture/platform-independence.md) (in review) |
| M3.4 | Spatial presentation |
| M3.5 | Implementation language |
| M4 | Application and service integration |

The desktop runs on [Ubuntu 26.04](docs/development/ubuntu-26.04.md) in a virtual machine. Native hardware measurements are planned in [hardware validation](docs/development/hardware-validation.md). Details are in [presentation.md](docs/architecture/presentation.md#later-experiments).
