# Black Swan Linux

A Linux distribution for experienced users who still want computers to be exciting.

Developed by Open Studios.

Black Swan Linux is an experimental desktop Linux distribution. It changes the desktop experience and reuses mature upstream infrastructure everywhere else. There is no installable public release yet. The repository currently contains research notes, isolated nested sessions, Ubuntu virtual-machine tooling and a working Black Swan desktop shell.

[![Black Swan desktop at 1920×1080: Floating Islands, Large taskbar, Angled previews, Black Swan Dark and Perth at dusk](docs/screenshots/desktop-signature.webp)](docs/screenshots/desktop-signature.webp)

*Signature desktop, M3.9.6.1: 1920×1080, Floating Islands, Large (136 px), Angled Isometric, Black Swan Dark, window titles, 100% scale. M3.9.6.2 replaces those detached titles with integrated blade bezels; the public captures will be refreshed after visual review.*

## About Black Swan Linux

Black Swan treats the desktop as a place people can inspect, configure and enjoy. Existing Linux applications should keep working. System configuration should be readable and reproducible. The desktop should remain interesting without asking those applications to adopt a Black Swan-only API.

The project is organised around a few established aims:

- An expressive, configurable Linux desktop
- User control over presentation, organisation and resource use
- Reproducible system configuration
- Open-source development and technical transparency
- Suitability for development, operations and creative workloads
- A computing experience that remains enjoyable

Compatibility and security come first, then computational economy, then expression. The longer statement of those principles is in [docs/philosophy.md](docs/philosophy.md). Project goals are in [docs/vision.md](docs/vision.md). Engineering craftsmanship is in [CONVENTIONS.md](CONVENTIONS.md).

This repository is one project with four distinct layers:

| Layer | What it is now |
| --- | --- |
| Black Swan Linux | The broader distribution project. Ubuntu 26.04 is the current base, with Ansible provisioning for isolated environments. |
| Black Swan desktop | The Qt 6 / QML shell. This is the functioning implementation. |
| Development and testing | Nested KWin sessions, the Ubuntu virtual machine and showcase tooling. These do not replace a host desktop. |
| Deployment | Physical installation and a public end-user release remain future work. |

## Design philosophy

Black Swan is guided by three overarching principles.

**Function informs form.** Every visual element should contribute to usability, comprehension or enjoyment. Familiar conventions stay where they serve the user well. Alternatives are explored where they offer a meaningful improvement. Black Swan reuses established technologies and asks how they can work together to produce a more useful and expressive desktop.

**The user remains in control.** The desktop should respect ownership of the computer. Preferences should be understandable and persistent. Important behaviour should be discoverable. Automation should support the user's intentions, and manual control should remain available where it is useful.

**Computers should be exciting.** A computer is also a creative instrument. Enjoyment, personal expression, curiosity and experimentation are legitimate design objectives. Productivity and enjoyment belong together.

The software is written so that its structure tells the story of the desktop: windows keep their identities, tasks and stacks organise those windows, previews represent window contents, capture and scheduling supply visual information, and presentation and interaction show that state to the user. Contributors can read the fuller engineering conventions in [CONVENTIONS.md](CONVENTIONS.md) and the agent workflow in [AGENTS.md](AGENTS.md).

## The Black Swan desktop

The production desktop is [`PresentationShell.qml`](src/shell/PresentationShell.qml), an independent shell on KWin. KWin remains the Wayland compositor and window manager. Black Swan does not implement its own compositor. The shell runs without `plasmashell`. Plasma remains the reference KDE session and a source of appearance and system services.

Each taskbar entry is a live miniature of a real application window. The screenshots on this page are still frames of that desktop. Live updating is provided by KWin screencast and KPipeWire; a static image shows the captured interface, not continuous motion.

Implemented today:

- Live application previews, including independent windows of the same process
- Window activation, minimise, restore and close from the taskbar
- Hover and keyboard window controls
- Task reordering and manual window stacks, with an expandable flyout that keeps every member accounted for
- Compact, Full Width and Floating Islands arrangements
- Bottom, Top, Left and Right taskbar placement
- Small, Medium, Large, Spacious and optional Adaptive taskbar thickness
- Flat, Stacked and Angled preview presentation, with Isometric and Perspective Angled cards
- Services manager, application launching and hidden-window recovery
- System tray, StatusNotifier items, quick settings and Show Desktop
- Persistent desktop preferences in `~/.config/blackswan/desktop.toml`
- Black Swan Dark, Light and Neon appearance modes, with KDE appearance integration
- Optional visual effects: glow, reactive illumination, application materialisation and spatial stack transitions
- Scheduled preview capture, frame budgets, hidden-window handling and fullscreen suspension
- Angled blades with an integrated title bezel on the projected display, including vertical Isometric cards
- Blade titles on interaction by default, or always or never
- Screen-edge taskbar retraction by default, with Taskbar boundary and Always visible modes

The production default remains Compact at 136 px with Flat previews, pending visual review of the newer arrangements. Preview, Icon and Hidden representations remain available. Scale keeps a window’s size; Reflow can resize a minimised window so the preview stays readable.

Inspect, Widget/MPRIS controls and a shared object model remain unfinished. Nested quick settings report network and power as unavailable rather than inventing status.

## Appearance modes

Dark remains the compatibility default. Light is a porcelain and pearl treatment with graphite type and deep crimson accents. Neon is an original Black Swan identity with deep violet surfaces and selective pink and cyan illumination. Neon keeps that colour identity when glow is switched off. Appearance is independent of placement, arrangement, thickness and preview presentation.

Ordinary KDE applications follow the matching isolated colour scheme. GTK and self-themed applications keep their own appearance.

[![Black Swan Dark appearance at 1920×1080](docs/screenshots/desktop-appearance-dark.webp)](docs/screenshots/desktop-appearance-dark.webp)

*Dark.*

[![Black Swan Light appearance at 1920×1080](docs/screenshots/desktop-appearance-light.webp)](docs/screenshots/desktop-appearance-light.webp)

*Light.*

[![Black Swan Neon appearance at 1920×1080](docs/screenshots/desktop-appearance-neon.webp)](docs/screenshots/desktop-appearance-neon.webp)

*Neon, with Subtle or Cinematic illumination available independently of the colour identity.*

## Taskbar placement

The taskbar can sit on any screen edge. Bottom and Top are horizontal. Left and Right are vertical. Orientation follows the selected edge. Compact, Full Length and Floating Islands work on every edge. Full Length keeps the stored `full-width` value and is labelled Full Width or Full Height according to orientation. Application contents, icons, clocks and menus stay upright.

[![Left Floating Islands taskbar at 1920×1080](docs/screenshots/desktop-placement-left.webp)](docs/screenshots/desktop-placement-left.webp)

[![Top Floating Islands taskbar at 1920×1080](docs/screenshots/desktop-placement-top.webp)](docs/screenshots/desktop-placement-top.webp)

[![Right Floating Islands taskbar at 1920×1080](docs/screenshots/desktop-placement-right.webp)](docs/screenshots/desktop-placement-right.webp)

## Taskbar arrangements

Arrangement, thickness and preview presentation are independent. Changing one does not reset another.

### Compact

A content-sized floating taskbar. The visible chrome grows and shrinks with Services, tasks and the System region, stays centred, and is suitable for smaller displays and a quieter desktop.

[![Compact arrangement at 1920×1080, Medium height, Flat previews](docs/screenshots/desktop-compact.webp)](docs/screenshots/desktop-compact.webp)

### Full Width

A continuous taskbar spanning the available width. Services stays at the left, System at the right, and tasks use the remaining centre. Preview cells keep their aspect ratio instead of stretching into spare space.

[![Full Width arrangement at 1920×1080, Medium height, Flat previews](docs/screenshots/desktop-full-width.webp)](docs/screenshots/desktop-full-width.webp)

### Floating Islands

Three independently placed groups: Services, Tasks and System. Wallpaper remains visible between them, and clicks in the gaps reach the desktop. An empty Tasks island is hidden. Maximised windows still stop above the island row, because the current layer-shell surface reserves one full-width exclusive zone.

[![Floating Islands arrangement at 1920×1080, Medium height, Flat previews](docs/screenshots/desktop-floating-islands.webp)](docs/screenshots/desktop-floating-islands.webp)

## Task presentation

Flat, Stacked and Angled change how previews are drawn in the Tasks region. They are visual layouts. Manual window stacking is a separate organisation feature: users can group windows into a stack, expand that stack, and keep the group identifiable while it is open. Focus changes, unrelated launches and preview failure do not remove a live stack or independent task from the inventory.

### Flat

Previews sit in a row. This remains the default.

[![Floating Islands, Large, Flat previews at 1920×1080](docs/screenshots/taskbar-flat.webp)](docs/screenshots/taskbar-flat.webp)

### Stacked

Live previews overlap while each window keeps its own cell.

[![Floating Islands, Large, Stacked previews at 1920×1080](docs/screenshots/taskbar-stacked.webp)](docs/screenshots/taskbar-stacked.webp)

### Angled

Angled presents live application displays. Isometric projects upright planes with a shared orientation, vertical side edges and a down-right face slope. Perspective turns cards toward a shared focal point. The signature capture above uses Angled Isometric presentation. Flat remains the default pending visual review.

Details are in [docs/architecture/presentation.md](docs/architecture/presentation.md) and [docs/architecture/taskbar-organisation.md](docs/architecture/taskbar-organisation.md).

## Configurability

Taskbar settings and the taskbar context menu write the same preferences. Changes apply immediately and persist across a shell restart.

| Preference | Available options |
| --- | --- |
| Appearance | Dark, Light, Neon |
| Placement | Bottom, Top, Left, Right |
| Arrangement | Compact, Full Width or Full Height, Floating Islands |
| Thickness | Small, Medium, Large, Spacious, Adaptive |
| Presentation | Flat, Stacked, Angled. Angled uses Isometric or Perspective cards |
| Blade titles | On interaction by default; Always or Never |
| Title sharpness | On by default for projected Angled titles; can be turned off |
| Taskbar visibility | Screen edge by default; Taskbar boundary or Always visible |
| Retracted exposure | Minimal 16, Compact 24, Standard 32, Generous 48, or a custom value |
| Reveal and retraction delay | 1000 ms hover reveal and 500 ms retraction by default |
| Visual effects | Off, Subtle, Cinematic, with independent glow, reactive illumination, materialisation and stack-transition controls |

| Thickness preset | Logical thickness |
| --- | --- |
| Small | 80 px |
| Medium | 104 px |
| Large | 136 px |
| Spacious | 168 px |
| Adaptive | Follows the logical desktop size and orientation |

```toml
[appearance]
mode = "dark"
effects = "subtle"

[taskbar]
composition = "compact"
height = 136
edge = "bottom"
sizing = "manual"
layout = "flat"
angled_style = "isometric"
blade_titles = "interaction"
blade_title_sharpness = true
taskbar_visibility = "screen_edge"
retracted_exposure = 32
reveal_delay_ms = 1000
retract_delay_ms = 500
```

Screen edge retracts the whole assembly toward the display edge and leaves a persistent strip of icons, blade tips, Services and System. Taskbar boundary keeps the housing stationary and slides the application blades into it. Always visible keeps the complete deployed taskbar and live previews. A previous `retractable` preference migrates to Screen edge. Hovering the exposed interface deploys it after the reveal delay; clicking an exposed icon activates that application immediately.

The schema, compatibility with the older `floating` flag, and remaining limitations are in [docs/architecture/taskbar-composition.md](docs/architecture/taskbar-composition.md). Established behaviour is recorded in [docs/specification.md](docs/specification.md).

## Responsive desktop

M3.9.2 tested four nested display geometries. These captures measure layout in isolated development sessions. They are not physical hardware compatibility results.

| Display profile | Resolution | Aspect ratio |
| --- | --- | --- |
| Entry-level laptop | 1280×720 | 16:9 |
| Everyday desktop | 1920×1080 | 16:9 |
| Productivity laptop | 1920×1200 | 16:10 |
| Creative workstation | 3840×2160 | 16:9 |

[![1280×720 Compact Medium Flat desktop](docs/screenshots/desktop-laptop-720p.webp)](docs/screenshots/desktop-laptop-720p.webp)

*1280×720, Compact, Medium, Flat.*

[![1920×1080 Full Width Medium Flat desktop](docs/screenshots/desktop-full-width.webp)](docs/screenshots/desktop-full-width.webp)

*1920×1080 everyday desktop, Full Width, Medium, Flat.*

[![1920×1200 Floating Islands Medium Angled desktop](docs/screenshots/desktop-productivity-1200p.webp)](docs/screenshots/desktop-productivity-1200p.webp)

*1920×1200 productivity laptop, Floating Islands, Medium, Angled Isometric.*

[![3840×2160 Floating Islands Spacious Stacked desktop](docs/screenshots/desktop-workstation-4k.webp)](docs/screenshots/desktop-workstation-4k.webp)

*3840×2160 creative workstation, Floating Islands, Spacious, Stacked.*

Supplementary scaled-output captures include 3840×2160 at 200%, which keeps a 1920×1080 logical desktop:

[![3840×2160 at 200% scale, Floating Islands Medium Flat](docs/screenshots/desktop-high-dpi.webp)](docs/screenshots/desktop-high-dpi.webp)

An empty Floating Islands desktop hides the Tasks island:

[![Minimal 1920×1080 Floating Islands desktop with no open windows](docs/screenshots/desktop-minimal.webp)](docs/screenshots/desktop-minimal.webp)

A fuller visual tour, including metadata for each public capture, is in [docs/screenshots/README.md](docs/screenshots/README.md).

## Architecture

The current production architecture is:

- Ubuntu 26.04 as the intended base, provisioned with Ansible for isolated environments
- Wayland, with XWayland compatibility
- KWin as the compositor and window manager
- An independent Black Swan shell written in Qt 6, QML and C++
- Live previews through KWin screencast, KPipeWire and PipeWire
- KDE appearance, icon and several system-service integrations where they remain useful
- Nested sessions and a QEMU virtual machine for development and testing

The shell owns the wallpaper, taskbar and Services window. KWin composites and manages windows. `plasmashell` is not required for the standalone session. Black Swan reuses KDE components; it does not replace KWin.

Earlier candidate studies — Enlightenment, a Plasma applet on KWin, and compositor-native previews — remain in the architecture notes as historical research. They are not the current decision.

- [Desktop specification](docs/specification.md)
- [Taskbar composition](docs/architecture/taskbar-composition.md)
- [Window inventory](docs/architecture/window-inventory.md)
- [Desktop capabilities](docs/architecture/desktop-capabilities.md)
- [Preview scheduling](docs/architecture/scheduling.md)
- [System tray](docs/architecture/tray.md)
- [KDE ecosystem](docs/architecture/kde-ecosystem.md)
- [Candidate C study](docs/architecture/custom-shell.md)

## Development status

**Implemented.** Nested desktop shell, live previews, window controls, presentation preferences, overflow, tray, Services, wallpaper, visual identity, capture reliability, capability boundaries, Flat/Stacked/Angled layouts, taskbar organisation, expanded-stack usability, M3.9.2 arrangements and heights, M3.9.4 window-inventory reliability, M3.9.4.1 flyout preview content, M3.9.5 Isometric and Perspective Angled cards, M3.9.6 placement, appearance modes and optional cinematic effects, M3.9.6.1 reliable task interaction with optional window titles, and M3.9.6.2 blades, integrated bezels and a retractable taskbar.

**Under development.** Visual review of the default arrangement, further Services depth, and continued isolated testing. Flat remains the default pending that review.

**Planned or deferred.** Inspect as a completed object view, Widget/MPRIS controls, a shared object model, native physical installation, and a public distribution release. M3.5 later and M4 remain later integration work.

**Requires physical hardware validation.** AMD A9 laptop behaviour, native Yoga session behaviour, battery, thermal, touch, convertible use and physical 4K panels. Nested 1280×720, 1920×1200 and 4K captures measure layout only.

There is no installable distribution yet.

## Testing and validation

M3.9.6 introduced three testing tiers. Quick covers the feature under development: isolated unit checks, the 1920×1080 feature suite and at most 20 compositor pointer interactions. Standard is the milestone acceptance pass: relevant unit checks, 100 deterministic pointer interactions at 1920×1080, constrained-layout acceptance at 1280×720, lightweight 1920×1200 and 3840×2160 smoke tests, and screenshots of changed functionality. Extended retains 500 or more pointer interactions, historical suites, configuration matrices, rendering workloads, detailed benchmarks and the screenshot gallery. Extended is independently selectable and is not part of ordinary feature development. The older 192-configuration visual matrix remains available for Extended validation. The newer 2,304-combination rendered matrix is not required during ordinary feature work. M3.9.6.1 adds compositor pointer injection so click reliability is not judged only by harness window events.

```sh
python3 tests/desktop/m3962.py quick
python3 tests/desktop/m3962.py standard
python3 tests/desktop/m3962.py extended
python3 tests/desktop/m3962.py probe-miss --size 1920x1080
```

These figures are milestone results, not continuously updated CI status. Standard results are recorded in [experiments/m3.9.6.2-results](experiments/m3.9.6.2-results/README.md). A previous 500-click 1920×1080 run recorded two unexplained misses. The later 100-click Standard run recorded one remaining miss. That evidence is preserved under `experiments/m3.9.6.2-results/preserved-500/` and `experiments/m3.9.6.2-results/preserved-100/`.

Gallery screenshots are presentation artefacts, not independent functional tests.

The project distinguishes:

- **Nested desktop testing** — isolated KWin sessions that do not replace the host desktop
- **Functional regression testing** — named specification checks across suites
- **Visual review** — inspection of genuine captures
- **Performance measurement** — workload-specific nested or host measurements, recorded with hardware and environment
- **Physical hardware validation** — still outstanding; see [docs/development/hardware-validation.md](docs/development/hardware-validation.md)

## Performance

Preview work is scheduled rather than left unbounded. The shell decides whether capture is allowed, assigns a policy within a shared frame budget, uses intermittent or cached capture where appropriate, treats hidden and off-screen windows differently, suspends previews during fullscreen, and retires streams as windows close or leave eligibility.

Those mechanisms are described in [docs/architecture/scheduling.md](docs/architecture/scheduling.md). Benchmark commands and recorded results live in [benchmarks/README.md](benchmarks/README.md) and the `experiments/` result directories. Nested workstation figures are development measurements, not minimum system requirements.

## Getting started

Use a nested session or the Ubuntu virtual machine. Do not replace an existing production desktop, and do not install experimental components into a primary session.

The desktop needs bubblewrap, KWin and Qt 6. On Ubuntu 26.04 with a Plasma install, add the compiler, Qt and KDE development files listed in [docs/development/environment.md](docs/development/environment.md).

```sh
tools/build.py capture
tools/build.py shell tests
tools/build.py monitor workloads
```

Launch an isolated nested desktop:

```sh
tests/desktop/m342.py run                          # empty desktop
tests/desktop/m342.py run --demo                   # representative applications
tests/desktop/m342.py run --demo --size 1920x1080
tests/desktop/m342.py run --demo --debug           # presentation badges and controls
tests/desktop/m342.py run --no-animations
```

Stop an interactive nested session with Ctrl+C. Nothing is installed, and the host desktop is left alone.

The same desktop can run in the [Ubuntu 26.04 virtual machine](docs/development/ubuntu-26.04.md#ubuntu-virtual-machine):

```sh
provisioning/ubuntu-26.04/vm.py setup
provisioning/ubuntu-26.04/vm.py provision
provisioning/ubuntu-26.04/vm.py start --session blackswan --gui
provisioning/ubuntu-26.04/vm.py stop
```

Showcase captures and the local comparison gallery:

```sh
python3 tools/desktop-showcase/run.py --showcase
python3 tools/desktop-showcase/run.py --gallery
```

Click Services at the left of the taskbar to open the manager on Overview. Right-click the desktop for wallpaper, appearance, display, taskbar, terminal, file manager and Services. Click a preview to activate, minimise or restore its window. The tray clock opens quick settings.

These are development builds. They are not an end-user release.

## Testing commands

Ordinary development uses Quick. Milestone acceptance uses Standard once. Extended, including `m342.py regression`, runs only when explicitly requested. Automated testing campaigns stop after 60 minutes unless the owner approves a continuation. See [docs/development/environment.md](docs/development/environment.md#testing-budget-and-tiers).

```sh
tools/isolated.py -- build/custom-shell/test_layout
tools/isolated.py --env QT_QPA_PLATFORM=offscreen -- build/custom-shell/test_qml
tools/isolated.py -- python3 -m unittest discover benchmarks/tests
python3 tests/desktop/m3962.py quick
python3 tests/desktop/m3962.py standard
python3 tests/desktop/m3962.py test --size 1920x1080 --replay-index 444
python3 tests/desktop/m3962.py probe-miss --size 1920x1080
tests/desktop/m342.py scripts --headless
tests/desktop/m342.py animations --headless
tests/desktop/m342.py display --headless
tests/desktop/m39.py test --size 1280x720
tests/desktop/m391.py test --size 1280x720
tests/desktop/m392.py test --size 1280x720
tests/desktop/m394.py test --size 1280x720
tests/desktop/m395.py test --size 1280x720
python3 tests/desktop/m3962.py run --size 1920x1080
python3 tools/test_budget.py status
```

Extended commands, used only when requested:

```sh
python3 tests/desktop/m3962.py extended
tests/desktop/m342.py regression
```

The review desktop command opens an isolated nested 1920×1080 session with Neon, Cinematic effects, Floating Islands, Large height, Angled Isometric blades, a Top retractable taskbar and blade titles on interaction. Hover the screen corner to deploy the bar. Equivalent sessions can use `--size 1280x720`, `1920x1080`, `1920x1200` or `3840x2160`. Curated M3.9.6 captures stay under `experiments/m3.9.6-results/desktop-showcase/`. M3.9.6.1 evidence stays under `experiments/m3.9.6.1-results/`. M3.9.6.2 evidence stays under `experiments/m3.9.6.2-results/`.

## Roadmap

Completed desktop work now runs through M3.9.6.2. The taskbar can sit on any screen edge, Adaptive thickness is optional, and Dark, Light and Neon appearance modes share one shell. Optional effects include glow, reactive illumination, application materialisation and spatial stack transitions. Isometric cards keep the M3.9.5.1 parallel projection of upright display planes. Angled cards are blades with an integrated title bezel. The taskbar is retractable by default. Flat remains the default pending visual review. Later work remains the unfinished Services inspection features, broader application and service integration, and physical hardware validation. No release date is set. See [docs/vision.md](docs/vision.md), [docs/specification.md](docs/specification.md), [docs/architecture/taskbar-organisation.md](docs/architecture/taskbar-organisation.md) and [docs/architecture/window-inventory.md](docs/architecture/window-inventory.md).

| Milestone | Topic |
| --- | --- |
| M3.6–M3.7.1 | Visual identity, capture reliability, capability boundaries and native launching |
| M3.8 | Flat, Stacked and Angled live-preview layouts; Services relationships |
| M3.9 | Contained menus, Show Desktop, taskbar reordering and manual stacks |
| M3.9.1 | Expanded-stack identity and flyout dismissal |
| M3.9.2 | Compact, Full Width, Floating Islands and configurable heights |
| M3.9.4 | Window inventory, taskbar visibility and stack reliability |
| M3.9.4.1 | Flyout representative uses preview content; the taskbar badge stays on the anchor |
| M3.9.5 | Isometric and Perspective Angled live cards |
| M3.9.5.1 | Parallel isometric projection of live application displays |
| M3.9.6 | Adaptive placement, Dark, Light and Neon appearance, optional cinematic effects |
| M3.9.6.1 | Reliable task interaction and optional window titles |
| M3.9.6.2 | Blades, integrated bezels and retractable taskbar |
| Later | Inspect, Widget/MPRIS, shared object model, physical validation, distribution work |

## Contributing

Start with [CONVENTIONS.md](CONVENTIONS.md), [AGENTS.md](AGENTS.md), the [development environment](docs/development/environment.md), the [desktop specification](docs/specification.md) and the [documentation index](docs/README.md). Design references live in [docs/design](docs/design/README.md). Keep Cygnet v0.1 unchanged. Cygnet v0.2 remains the visual design reference.

The interactive prototype can be opened without installing the repository:

[Cygnet v0.2](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet-v0.2.html)

Cygnet v0.1 remains the original functional prototype. The swan graphic in those HTML studies is a temporary placeholder, not the approved Black Swan logo. Production Services uses the licensed hamburger mark until Open Studios supplies the hand-produced graphic.

## Licensing and credits

Software in this repository is licensed under [GPL-3.0](LICENSE), except where a file or notice states otherwise. That licence does not automatically cover fonts, photography or third-party icons.

- DM Sans, Bodoni Moda and DM Mono: SIL Open Font License 1.1, notices in `src/platform/fonts/`
- Lucide sidebar icons: ISC, with a Feather MIT notice
- Cygnet v0.1 wallpaper: photograph by William Croucher on Unsplash
- Perth wallpapers: project photography with incomplete provenance, flagged for review in [docs/design/assets.md](docs/design/assets.md)

Open Studios develops Black Swan Linux. Preserve the existing notices when redistributing fonts or prototype artwork.
