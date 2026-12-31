# BlackSwanLinux
A Linux distribution for experienced users who still want computers to be exciting.

Black Swan Linux is an experimental desktop Linux distribution. It changes the desktop experience and reuses mature upstream infrastructure everywhere else. The current desktop has one floating taskbar whose entries are live miniatures of application windows, overlay window controls, Scale and Reflow presentation, a system tray, and a Services manager. See the [vision](docs/vision.md).

## Interactive design prototype

[Launch the interactive Cygnet v0.2 desktop](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet-v0.2.html)

[![Dark Cygnet v0.2 desktop: Perth at dusk, overlapping windows, floating taskbar with live miniatures, and the temporary Services mark](docs/screenshots/prototypes/dark-desktop.png)](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet-v0.2.html)

Cygnet v0.2 is the selected visual synthesis and current visual design reference. Open the link to try the HTML desktop in a browser. Nothing needs to be installed. Application content and system information in the prototype are simulated. The preview is served by the third-party renderer [raw.githack.com](https://raw.githack.com/). The first visit may ask you to confirm opening the page.

The prototype opens on Dark. Use Dark, Light or Original to compare appearances. Match appearance restores the default photograph for each: Perth at dusk for Dark, river sky for Light, and the original cygnet photograph for Original. Click the swan at the left of the taskbar to open the Services manager. Press `F2` to hide or restore the comparison bar.

- [Cygnet v0.2 source](https://github.com/OpenStudiosCo/BlackSwanLinux/blob/main/prototypes/desktop/Cygnet-v0.2.html) and the [rebuild sources](prototypes/desktop/cygnet-v0.2/README.md)
- [Cygnet v0.1](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet%20v0.1.html), the original functional prototype
- [Cygnet Studies](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet-Studies.html), the historical Still Water, Metropolis and Afterglow explorations
- [Design notes](docs/design/README.md) and the [prototype gallery](docs/design/gallery.md)

![Light Cygnet v0.2 desktop with river-sky photography](docs/screenshots/prototypes/light-desktop.png)

![Dark Services Overview in Cygnet v0.2](docs/screenshots/prototypes/dark-services-overview.png)

The swan graphic on the Services launcher is a temporary placeholder, not the approved Black Swan logo. Production screenshots below show the functioning nested desktop, not the HTML prototype.

## Production desktop

The production desktop is a nested Qt/QML shell. Application windows are real. The HTML prototype above is a separate design reference.

![Black Swan desktop at 1920×1080 with Kate, Konsole, Dolphin and System Settings, and live window previews in the floating taskbar](docs/screenshots/desktop.png)

![The same production desktop at 1280×720](docs/screenshots/desktop-1280x720.png)

![Light production desktop](docs/screenshots/desktop-light.png)

## What the desktop does today

Each window has its own taskbar cell. The cell is a live preview of that window. Hovering a preview reveals window controls without covering the miniature.

![Live previews of Kate, Dolphin, Konsole and System Settings, with hover controls on the Konsole preview](docs/screenshots/live-previews.png)

![Hover controls on a Konsole preview](docs/screenshots/window-controls.png)

- Preview, Icon and Hidden are available for each application. Hidden applications stay reachable from Services.
- Scale keeps a window’s size and shrinks the preview. Reflow resizes a minimized window so the preview stays readable.
- When more windows are open than the bar can show, the window area scrolls. Services and the tray stay reachable.
- The tray shows the clock and date, audio when PipeWire is available, and third-party StatusNotifier items. Quick settings report unavailable network or power instead of inventing status.
- Taskbar configuration and per-application presentation preferences persist in `~/.config/blackswan/desktop.toml`. Flat remains the default preview layout. Stacked and Angled layouts are available for evaluation.
- Light and dark Black Swan colour schemes follow KDE appearance settings.

The nested desktop uses the Cygnet v0.2 Black Swan appearance: Dark and Light schemes, DM Sans, Bodoni Moda, DM Mono, the raised-corner taskbar silhouette and a restrained red accent. Inspect, Widget/MPRIS controls and a full object model remain later work. [Cygnet v0.1](<prototypes/desktop/Cygnet v0.1.html>) remains the interaction design reference. Both prototypes and production open the Services manager directly.

Reflow resizes a minimized window so the taskbar preview stays readable.

![Kate, Dolphin and System Settings remain open while a minimized Konsole shows a readable Reflow preview](docs/screenshots/reflow.png)

Taskbar configuration sets the default presentation and per-application overrides.

![Taskbar presentation preferences](docs/screenshots/presentation-preferences.png)

Quick settings show live audio and report nested network and power as unavailable.

![Quick settings with nested audio and unavailable network](docs/screenshots/quick-settings.png)

Services opens the manager directly. Search can launch an installed application. Hidden windows remain reachable there. The manager shows programs, running software, settings and live measurements.

![Services Overview listing running software](docs/screenshots/services.png)

Settings groups appearance, wallpaper, taskbar and the remaining KDE modules.

![Services Settings](docs/screenshots/settings.png)

Performance reports measured CPU, memory, swap and disk. Unavailable GPU counters stay labelled unavailable.

![Services Performance](docs/screenshots/performance.png)

## Philosophy

The design borrows responsive layout from the web, spatial rendering and budgeting from games, and composability and inspectability from Unix. Compatibility and security come first, then computational economy, then expression. The principles are in [docs/philosophy.md](docs/philosophy.md).

## Status

This is a feasibility study. There is no installable distribution yet. The repository contains research notes and a nested desktop that runs on KWin without replacing the host session. M3.5 established window controls, presentation preferences, overflow, the system tray, wallpaper, a desktop menu and the Services manager. M3.6 applies the Cygnet v0.2 visual identity to that desktop. M3.6.1 refines that production appearance, KDE interoperability and Services idle cost. M3.6.2 concentrates on capture reliability, resource use and regression evidence. M3.7 draws Black Swan capability boundaries and migrates application discovery to KService. Capability ownership is in [desktop-capabilities.md](docs/architecture/desktop-capabilities.md). The behaviour established so far is recorded in the [desktop specification](docs/specification.md). See [screenshot maintenance](docs/development/environment.md#screenshots). Design methodology, the historical studies and the selected Cygnet v0.2 visual reference are in [docs/design](docs/design/README.md).

## Architecture

The provisional production architecture is a standalone Qt Quick shell on KWin, with window previews captured through PipeWire. Enlightenment, a Plasma applet and compositor-native previews are kept as references.

- [Candidate C: independent shell](docs/architecture/custom-shell.md)
- [Live window previews](docs/architecture/live-previews.md)
- [Rendering](docs/architecture/rendering.md)
- [Presentation](docs/architecture/presentation.md)
- [Preview scheduling](docs/architecture/scheduling.md)
- [Framework integration](docs/architecture/framework-integration.md)
- [Theming](docs/architecture/theming.md)
- [KDE ecosystem integration](docs/architecture/kde-ecosystem.md)
- [System tray and quick settings](docs/architecture/tray.md)
- [Platform independence](docs/architecture/platform-independence.md)
- [Object model](docs/architecture/object-model.md)

## Running the desktop

The desktop needs bubblewrap, KWin and Qt 6. The [development environment](docs/development/environment.md) lists the details. Nothing is installed and the host desktop is left alone.

```sh
tests/desktop/m342.py run                          # empty desktop
tests/desktop/m342.py run --demo                   # representative applications
tests/desktop/m342.py run --demo --size 1920x1080
tests/desktop/m342.py run --demo --debug           # presentation badges and controls
tests/desktop/m342.py run --no-animations
```

The current desktop is [PresentationShell.qml](src/shell/PresentationShell.qml). Click Services at the left of the taskbar to open the manager on Overview, with search immediately available. Right-click the desktop for wallpaper, appearance, display, taskbar, terminal, file manager and Services. Click a preview to activate, minimize or restore its window, middle-click to close it and right-click to choose its presentation mode. Hover a preview for close, menu and new-window controls. The tray clock opens quick settings. Appearance in the Services manager changes wallpaper and Black Swan presentation preferences; KDE modules still own colours, fonts and icons. Switch Dark and Light from Appearance or from KDE System Settings.

The same desktop runs in the [Ubuntu 26.04 virtual machine](docs/development/ubuntu-26.04.md#ubuntu-virtual-machine):

```sh
provisioning/ubuntu-26.04/vm.py setup
provisioning/ubuntu-26.04/vm.py provision
provisioning/ubuntu-26.04/vm.py start --session blackswan --gui
provisioning/ubuntu-26.04/vm.py stop
```

Earlier experiments remain available for reference:

```sh
tools/sandbox.py kwin        # bare nested KWin
tools/m3.py run shell        # original preview shell
tests/desktop/m32.py run       # M3.2 scheduled shell
tests/desktop/m340.py run      # M3.4.0 theme review window
```

## Testing

```sh
tests/desktop/m342.py regression                   # every suite at 1280x720 and 1920x1080
tests/desktop/m342.py scripts --headless
tests/desktop/m342.py animations --headless
tests/desktop/m342.py display --headless
tests/desktop/m342.py survey                       # display checks across resolutions
tests/desktop/m342.py boundaries
tests/desktop/m35.py test --headless
tests/desktop/m36.py test --headless
tests/desktop/m36.py providers --headless
tests/desktop/m37.py test --headless
provisioning/ubuntu-26.04/vm.py test --only blackswan-session,blackswan-lifecycle,desktop-suites
```

## Reproducing benchmarks

```sh
benchmarks/scripts/bench.py deps
benchmarks/scripts/bench.py run representative --warmup 1.5 --duration 4 --results benchmarks/results/raw/m31
benchmarks/scripts/bench.py run scheduling --warmup 1.5 --duration 4 --results benchmarks/results/raw/m32
```

[benchmarks/README.md](benchmarks/README.md) describes the workloads and metrics. Recorded results are in [experiments/m3-results](experiments/m3-results), [experiments/m3.1-results](experiments/m3.1-results), [experiments/m3.2-results](experiments/m3.2-results), [experiments/m3.2.4-results](experiments/m3.2.4-results), [experiments/m3.3-results](experiments/m3.3-results), [experiments/m3.3.1-results](experiments/m3.3.1-results), [experiments/m3.4.0-results](experiments/m3.4.0-results), [experiments/m3.4.1-results](experiments/m3.4.1-results), [experiments/m3.4.2-results](experiments/m3.4.2-results), [experiments/m3.5-results](experiments/m3.5-results), [experiments/m3.6-results](experiments/m3.6-results), [experiments/m3.6.1-results](experiments/m3.6.1-results) and [experiments/m3.6.2-results](experiments/m3.6.2-results).

## Roadmap

| Milestone | Topic |
| --- | --- |
| M3.2 | Preview resource scheduling (measured) |
| M3.3 | Responsive application presentation (prototyped) |
| M3.4.0 | [Native KDE theme integration](docs/architecture/theming.md) (integrated) |
| M3.4.1 | [Refinement and integration](docs/specification.md) (integrated) |
| M3.4.2 | [Stabilisation and platform independence](docs/architecture/platform-independence.md) (integrated) |
| M3.5 | Window controls, presentation preferences, overflow, system tray, wallpaper and Services (increments 0–5) |
| M3.5 later | Inspect, Widget/MPRIS, shared object model |
| M4 | Application and service integration |

The desktop runs on [Ubuntu 26.04](docs/development/ubuntu-26.04.md) in a virtual machine. Native hardware measurements are planned in [hardware validation](docs/development/hardware-validation.md). Details are in [presentation.md](docs/architecture/presentation.md#later-experiments).
