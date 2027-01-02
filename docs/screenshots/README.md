# Desktop screenshots

This page is a visual tour of the current Black Swan desktop. The root [README](../../README.md) stays shorter and uses a subset of these images.

All public production captures here are genuine nested-desktop screenshots. Arrangement, Flat and Stacked captures remain the M3.9.2 set. The signature, appearance and placement captures were refreshed in M3.9.6.1 so they show the then-current window titles. M3.9.6.2 replaces those detached titles with integrated blade bezels. The public files remain the M3.9.6.1 set until the new appearance has been reviewed. They were taken with repository content in Kate, Konsole and Dolphin, the Perth dusk wallpaper, and the named appearance mode. They are not mockups, composites or prototype captures. Static images illustrate the interface; live previews continue to update in the running shell. OpenGL workload identities stay in the generated showcase output and are not public product screenshots. Nested Dolphin can still show a "Failed to create new window" message in isolation; that message is also present on the earlier public M3.9.6 captures and is not a Black Swan shell surface.

Click an image to open the full-resolution WebP.

The HTML prototype gallery remains in [docs/design/gallery.md](../design/gallery.md). Those images show Cygnet, not the production shell.

## How the screenshots were generated

M3.9.2, M3.9.5 and M3.9.5.1 captured the nested desktop with [`tools/desktop-showcase/run.py`](../../tools/desktop-showcase/run.py). M3.9.6 captured placement, theme and curated identity shots with [`tests/desktop/m396.py`](../../tests/desktop/m396.py). M3.9.6.1 recaptured those identity shots with window titles using [`tests/desktop/m3961_shots.py`](../../tests/desktop/m3961_shots.py). M3.9.6.2 captures blades, bezels and retractable housing with [`tests/desktop/m3962_shots.py`](../../tests/desktop/m3962_shots.py). M3.9.6.3 comparative retraction captures live under `experiments/m3.9.6.3-results/` and are not public product screenshots until the new appearance has been reviewed. The generated matrix, curated scenarios, JSON metadata and local gallery stay under the matching `experiments/` directories and are not production source. Selected captures were inspected, converted to quality-92 WebP at native resolution, and copied here.

Showcase captures use isolated nested KWin sessions. They measure layout and appearance on the development host. They are not physical hardware results.

Interaction captures from scenario I were reviewed and withheld from this public set. Several of those frames still showed a leftover Settings tooltip near Show Desktop. Scenario A, the curated 1280×720 Compact Small Flat shot, was withheld for the same reason. The public 720p image uses the clean Compact Medium Flat matrix capture instead. Inspect remains unfinished and is not featured here.

## Signature desktop

[![Black Swan desktop at 1920×1080 with Floating Islands, a Large taskbar, Angled previews, Kate, Konsole and Dolphin](desktop-signature.webp)](desktop-signature.webp)

| | |
| --- | --- |
| Milestone | M3.9.6.1 |
| Scenario | A — Black Swan Dark |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Placement | Bottom |
| Height | Large, 136 px |
| Presentation | Angled Isometric |
| Appearance | Dark |
| Effects | Subtle |
| Window titles | Enabled |

The signature configuration shows the current visual language, live previews, upright window titles, Services, System and Show Desktop. Kate, Dolphin and Konsole windows remain distinguishable by their application-provided titles.

## Appearance modes

These captures keep the same populated 1920×1080 desktop so Dark, Light and Neon can be compared.

### Dark

[![Black Swan Dark desktop at 1920×1080](desktop-appearance-dark.webp)](desktop-appearance-dark.webp)

### Light

[![Black Swan Light desktop at 1920×1080](desktop-appearance-light.webp)](desktop-appearance-light.webp)

### Neon

[![Black Swan Neon desktop at 1920×1080](desktop-appearance-neon.webp)](desktop-appearance-neon.webp)

## Taskbar placement

### Top

[![Top Floating Islands desktop at 1920×1080](desktop-placement-top.webp)](desktop-placement-top.webp)

### Left

[![Left Floating Islands desktop at 1920×1080](desktop-placement-left.webp)](desktop-placement-left.webp)

### Right

[![Right Floating Islands desktop at 1920×1080](desktop-placement-right.webp)](desktop-placement-right.webp)

### Light vertical productivity

[![1920×1200 Light left Floating Islands desktop with Adaptive thickness](desktop-light-vertical.webp)](desktop-light-vertical.webp)

| | |
| --- | --- |
| Scenario | B — Black Swan Light |
| Resolution | 1920×1200 |
| Placement | Left |
| Arrangement | Floating Islands |
| Thickness | Adaptive |
| Appearance | Light |

## Minimal desktop

[![Empty 1920×1080 Black Swan desktop with Floating Islands, Services on the left and System on the right](desktop-minimal.webp)](desktop-minimal.webp)

| | |
| --- | --- |
| Milestone | M3.9.2 |
| Scenario | H — Minimal desktop |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Height | Medium, 104 px |
| Presentation | Flat |

With no open windows, the Tasks island is hidden. Services and System remain available.

## Taskbar arrangements

The three arrangement captures use comparable application content at 1920×1080.

### Compact

[![Compact Medium Flat desktop at 1920×1080](desktop-compact.webp)](desktop-compact.webp)

| | |
| --- | --- |
| Scenario | Primary matrix comparison |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Compact |
| Height | Medium, 104 px |
| Presentation | Flat |

### Full Width

[![Full Width Medium Flat desktop at 1920×1080](desktop-full-width.webp)](desktop-full-width.webp)

| | |
| --- | --- |
| Scenario | B — Everyday desktop |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Full Width |
| Height | Medium, 104 px |
| Presentation | Flat |

### Floating Islands

[![Floating Islands Medium Flat desktop at 1920×1080](desktop-floating-islands.webp)](desktop-floating-islands.webp)

| | |
| --- | --- |
| Scenario | Primary matrix comparison |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Height | Medium, 104 px |
| Presentation | Flat |

## Task presentation

These captures keep Floating Islands and Large height so the layout difference is visible.

### Flat

[![Floating Islands Large Flat desktop at 1920×1080](taskbar-flat.webp)](taskbar-flat.webp)

| | |
| --- | --- |
| Scenario | Primary matrix comparison |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Height | Large, 136 px |
| Presentation | Flat |

### Stacked

[![Floating Islands Large Stacked desktop at 1920×1080](taskbar-stacked.webp)](taskbar-stacked.webp)

| | |
| --- | --- |
| Scenario | Primary matrix comparison |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Height | Large, 136 px |
| Presentation | Stacked |

### Angled

The [signature desktop](#signature-desktop) uses Angled Isometric presentation with the same arrangement and height. Perspective is available as a second Angled style. Flat remains the default pending visual review.

Presentation layout is not the same as a manual window stack. The signature and presentation captures include one manual stack, shown as a grouped preview with a count.

## Resolutions and aspect ratios

### 1280×720 entry-level laptop

[![1280×720 Compact Medium Flat desktop](desktop-laptop-720p.webp)](desktop-laptop-720p.webp)

| | |
| --- | --- |
| Scenario | Primary matrix comparison |
| Resolution | 1280×720 |
| Aspect ratio | 16:9 |
| Output scale | 100% |
| Arrangement | Compact |
| Height | Medium, 104 px |
| Presentation | Flat |

### 1920×1080 everyday desktop

The [Full Width](#full-width) capture is the everyday 1920×1080 example.

### 1920×1200 productivity laptop

[![1920×1200 Floating Islands Medium Angled desktop](desktop-productivity-1200p.webp)](desktop-productivity-1200p.webp)

| | |
| --- | --- |
| Scenario | C — Productivity laptop |
| Resolution | 1920×1200 |
| Aspect ratio | 16:10 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Height | Medium, 104 px |
| Presentation | Angled Isometric |

### 3840×2160 creative workstation

[![3840×2160 Floating Islands Spacious Stacked desktop](desktop-workstation-4k.webp)](desktop-workstation-4k.webp)

| | |
| --- | --- |
| Scenario | D — Creative workstation |
| Resolution | 3840×2160 |
| Aspect ratio | 16:9 |
| Output scale | 100% |
| Arrangement | Floating Islands |
| Height | Spacious, 168 px |
| Presentation | Stacked |

The file is kept at native 3840×2160.

## High-DPI rendering

[![3840×2160 desktop at 200% scale with Floating Islands Medium Flat](desktop-high-dpi.webp)](desktop-high-dpi.webp)

| | |
| --- | --- |
| Scenario | F — High-DPI workstation |
| Resolution | 3840×2160 |
| Logical desktop | 1920×1080 |
| Output scale | 200% |
| Arrangement | Floating Islands |
| Height | Medium, 104 px |
| Presentation | Flat |

The capture remains a 3840×2160 file. Nested scale testing is layout evidence, not a claim about a particular physical panel.

## Power-user workload

[![1920×1080 Full Width Large Stacked desktop with many application windows](desktop-power-user.webp)](desktop-power-user.webp)

| | |
| --- | --- |
| Scenario | G — Power user |
| Resolution | 1920×1080 |
| Output scale | 100% |
| Arrangement | Full Width |
| Height | Large, 136 px |
| Presentation | Stacked |
| Applications | 11 |
| Stacks | 2 |

This capture shows a busier taskbar with several live previews and manual stacks.

## Window stacks, Services and settings

The current public set includes stack badges and live previews on the populated desktops. Dedicated captures of the expanded stack flyout, Services manager, Taskbar settings, quick settings and desktop configuration were reviewed from scenario I and withheld because of leftover tooltips. Those interactions remain documented in the [desktop specification](../specification.md) and [taskbar composition](../architecture/taskbar-composition.md) notes. The expanded flyout now presents each member from reusable preview content. The taskbar count badge stays on the taskbar anchor. See [taskbar organisation](../architecture/taskbar-organisation.md#m3941-flyout-preview).

## File list

| File | Purpose |
| --- | --- |
| `desktop-signature.webp` | Hero and Angled example |
| `desktop-appearance-dark.webp` | Dark appearance |
| `desktop-appearance-light.webp` | Light appearance |
| `desktop-appearance-neon.webp` | Neon appearance |
| `desktop-placement-top.webp` | Top placement |
| `desktop-placement-left.webp` | Left placement |
| `desktop-placement-right.webp` | Right placement |
| `desktop-light-vertical.webp` | Light vertical Adaptive desktop |
| `desktop-compact-laptop.webp` | 1280×720 Compact Small identity |
| `desktop-minimal.webp` | Empty Floating Islands desktop |
| `desktop-compact.webp` | Compact arrangement |
| `desktop-full-width.webp` | Full Width arrangement and everyday 1080p |
| `desktop-floating-islands.webp` | Floating Islands arrangement |
| `desktop-laptop-720p.webp` | 1280×720 |
| `desktop-productivity-1200p.webp` | 1920×1200 |
| `desktop-workstation-4k.webp` | Native 4K |
| `desktop-high-dpi.webp` | 4K at 200% |
| `taskbar-flat.webp` | Flat presentation |
| `taskbar-stacked.webp` | Stacked presentation |
| `desktop-power-user.webp` | Many windows and stacks |

Prototype captures stay in [`prototypes/`](prototypes/) and [`prototypes/studies/`](prototypes/studies/).
