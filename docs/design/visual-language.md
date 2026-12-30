# Visual language

This page distinguishes three kinds of statement:

- **Established principles** — design intent for Black Swan.
- **Observed HTML values** — measurements and tokens taken from [Cygnet v0.2](../../prototypes/desktop/Cygnet-v0.2.html) and its [source](../../prototypes/desktop/cygnet-v0.2/README.md).
- **Proposed production specification** — roles to consider in a later Qt/QML milestone.

Cygnet v0.2 is a visual reference. Its CSS values are not automatically mandatory Qt/QML values.

The swan mark on the Services launcher is a [temporary placeholder](assets.md#temporary-launcher-artwork).

Historical Still Water, Metropolis and Afterglow values belong to [Cygnet Studies](../../prototypes/desktop/Cygnet-Studies.html) and are not the current visual specification.

## Identity principles

The desktop should remain recognisable with a solid background, different photography, a custom accent and either a light or dark appearance. Identity lives in structure, type roles, spacing, the raised-corner silhouette and restrained colour, not in one wallpaper or one decorative drawing.

Observed type roles in Cygnet v0.2:

| Role | Face | Use |
| --- | --- | --- |
| Everyday interface | DM Sans (`dm`) | Body, controls, lists, window titles |
| Expressive display | Bodoni Moda (`bd`) | Services section headings |
| Technical information | DM Mono | Labels, clock, metrics, notes |

User-selected fonts, colour schemes, accents, scaling and accessibility preferences should coexist with this identity. Production already follows KDE fonts and colour schemes. A later visual milestone should restyle Black Swan chrome without preventing a user from choosing another interface font, a custom accent or a larger size.

## Canvas and scale

Observed: Cygnet v0.2 keeps the Cygnet v0.1 responsive page. The desktop fills the browser viewport. Public captures were taken at 1920×1080. The design was also reviewed at 1280×720.

Proposed: production should lay out natively at the output size. The Dell 1280×720 target remains the minimum review size.

## Colour

Cygnet v0.2 opens on Dark (`data-look=ink`). Light is `data-look=linen`. Original removes the selected treatment and shows the Cygnet v0.1 appearance.

Observed Dark tokens:

| Token | Value | Purpose |
| --- | --- | --- |
| `--paper` | `#16191c` | Title bars, fields, current surfaces |
| `--bg` | `#202427` | Window and desktop ground |
| `--rail` | `#191e21` | Navigation, table heads, launcher |
| `--ink` | `#f7f3ea` | Primary text |
| `--dim` | `#b7bdbd` | Secondary text |
| `--line` | `#ffffff24` | Hairline separators |
| `--hover` | `#353b3e` | Hover and selected wash |
| `--edge` | `#484e51` | Borders |
| `--signal` | `#ff7967` | Focus, selection, current cell |

Observed Light tokens:

| Token | Value | Purpose |
| --- | --- | --- |
| `--paper` | `#fffef9` | Title bars, fields, current surfaces |
| `--bg` | `#faf9f5` | Window and desktop ground |
| `--rail` | `#eeeee9` | Navigation, table heads, launcher |
| `--ink` | `#1c2627` | Primary text |
| `--dim` | `#505c5c` | Secondary text |
| `--line` | `#20242226` | Hairline separators |
| `--hover` | `#e0e4df` | Hover and selected wash |
| `--edge` | `#c9cdc6` | Borders |
| `--signal` | `#b32719` | Focus, selection, current cell |

`--accent` follows `--signal` unless the user chooses a custom accent, in which case the prototype sets `data-custom`.

Approximate WCAG contrast of opaque token pairs:

| Pair | Dark | Light |
| --- | --- | --- |
| ink on paper | 15.94 | 15.34 |
| dim on paper | 9.27 | 6.87 |
| signal on paper | 6.88 | 6.46 |
| ink on bg | 14.12 | 14.70 |
| dim on bg | 8.21 | 6.59 |
| signal on bg | 6.09 | 6.19 |

Semantic colour in the prototype:

- The restrained red accent marks the current taskbar cell, selected navigation, focus rings, links and some metrics.
- Hover uses `--hover` rather than a second decorative colour.
- Original keeps Cygnet v0.1’s light vermilion accent.

Proposed: keep the signal role distinct from body text. A user accent may replace it if current-window, focus and selection remain distinguishable.

## Typography and hierarchy

Observed: body uses DM Sans. Services window title is `500 24px` DM Sans with `letter-spacing: -.06em`. Section headings such as Settings and Performance use `500 29px` Bodoni Moda with `letter-spacing: -.055em`. Clock, status, labels and numeric readings use DM Mono. Navigation labels are `500 14px` DM Sans. Status text is 11px.

Proposed production hierarchy: one everyday face for controls and lists, one display face for rare titles, one monospaced face for measurements, clocks and inspectable identifiers. Exact pixel sizes should follow the user’s font and output scale.

## Spacing, alignment and geometry

Observed:

- The taskbar is a full-width floating band. Height follows the v0.1 clamp `72px` to `110px`. Selected treatment uses gap `16px`.
- Preview cells, icon cells and overlay controls keep the v0.1 taskbar model. Overlay controls are 21×21px.
- The Services launcher uses the temporary swan on the rail colour, with radius `5px 15px 5px 5px`.
- Windows and dialogs use radius `5px 18px 5px 5px`. The taskbar uses `5px 18px 5px 5px`. `--radius` is `10px` for lesser controls.
- Services uses a left rail. Navigation is a 180px column in the v0.1 layout, with 17px icons beside labels. Numbered indices from v0.1 are hidden.
- Settings and program rows use hairline separators rather than heavy tiles.
- Active navigation carries an inset 3px red rule.

The raised right corner is the distinctive silhouette shared by the launcher, taskbar and windows.

## Borders, shadows and depth

Observed windows, dialogs and the taskbar use `1px solid var(--edge)`. The taskbar shadow is `0 6px 25px #02061740`. Windows and dialogs use `0 13px 50px #050e214a`. The taskbar background is `color-mix(in srgb, var(--bg) 94%, transparent)`. These shadows create depth over photography. A later production implementation should test cheaper borders and shadows on integrated graphics.

## Iconography

Observed Services sidebar icons are nine unmodified files from lucide-static 0.468.0: layout-dashboard, blocks, settings-2, cpu, power, activity, history, users-round and list-tree. They are used as CSS masks and coloured with `--dim` or `--accent`. Other window, tray and application glyphs remain the inline stroke paths from Cygnet v0.1.

The Services mark is the Cygnet v0.1 swan SVG, recoloured for Dark (`#f7f3ea`) and Light (`#1c2627`). It is a temporary placeholder.

## Photography and wallpaper

Observed default photographs are scaled copies of repository files:

| Appearance | Place name | Source file | Build input |
| --- | --- | --- | --- |
| Dark | Perth at dusk | `wallpapers/DSC_0080.JPG` | `prototypes/desktop/cygnet-v0.2/DSC_0080.jpg` |
| Light | River sky | `wallpapers/DSC_0054.JPG` | `prototypes/desktop/cygnet-v0.2/DSC_0054.jpg` |
| Original | Cygnet | William Croucher / Unsplash, embedded in v0.1 | unchanged v0.1 |

The comparison control can keep Match appearance, fix Perth at dusk, River sky or Cygnet, or use Solid colour. Settings Appearance in the manager still follows the v0.1 wallpaper and accent controls.

Proposed: keep repository photography, allow a solid colour, and keep the desktop recognisable without a specific image. Production currently recommends `DSC_0080.JPG`.

## Interaction states

Observed:

- Hover and selected rows use `--hover`.
- Focus-visible outlines are `2px solid var(--accent)`.
- The current preview cell uses an inset 3px accent underline and an accent border.
- Selected Services navigation uses the hover wash, ink text, red icon and inset red rule.
- Overlay controls appear on cell hover or focus-within. Coarse pointers keep them visible.
- Launcher hover draws a 2px accent outline.

## Motion

Observed selected-treatment transitions are `background-color .14s, color .14s` on navigation, taskbar buttons and programs. Cygnet v0.1 entrance animations remain for inherited surfaces. `prefers-reduced-motion: reduce` disables animation and transition. Production should keep reduced-motion support and must not copy decorative motion that costs frames on the minimum laptop.

## Taskbar, previews and Services

The taskbar keeps Services on the left, live or widget cells in the centre and a clock tray on the right. Previews show scaled window replicas. Hover or focus reveals menu, close and add.

Clicking the swan opens the Services manager directly on Overview. The manager keeps the nine v0.1 sections: Overview, Programs, Settings, System units, Startup, Performance, App history, Users and Details. Overview lists simulated applications and background processes. Settings shows Appearance, Taskbar, Sound, Network, Devices, Date & time, Startup, Background services and System. Performance shows simulated meters and a CPU graph.

## Settings and contextual surfaces

Quick settings, window menus and the desktop menu keep the v0.1 interaction and take the selected paper, radius and type roles. There is no compact Services launcher in Cygnet v0.2. Production already has native equivalents for several of these surfaces; their behaviour should stay aligned with the specification until a visual pass restyles them. The compact launcher remains a production alignment issue.

## Accessibility

The prototype is not assumed to be compliant.

- Contrast of the observed Dark and Light token pairs is above 4.5:1.
- Keyboard focus styles exist for buttons, inputs and navigation. Overlay controls are small for touch.
- Hover-only appearance is partly mitigated by focus-within and by coarse-pointer rules, but this needs a production keyboard and coarse-pointer review.
- Reduced motion is respected.
- Large fonts and 200% scaling follow the responsive v0.1 page rather than a scaled fixed stage.
- Colour is not the only current-window cue: the current cell also uses an accent border and underline.
- F2 hides the comparison toolbar. That toolbar is documentation chrome, not a desktop control.

Production must continue to honour user fonts, scaling, keyboard access and reduced motion. Visual identity cannot depend on hover, a specific wallpaper or the placeholder swan.
