# Prototypes and production

This page records how the Cygnet prototypes relate to each other and to the running desktop. Visual values live in [visual language](visual-language.md). Production behaviour lives in the [desktop specification](../specification.md).

## Cygnet v0.1

[`prototypes/desktop/Cygnet v0.1.html`](<../../prototypes/desktop/Cygnet v0.1.html>) is the original functional and interaction reference. It is preserved unchanged. SHA-256 `5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d`.

It establishes the foundational desktop concepts: wallpaper, one floating taskbar of live miniatures, overlay window controls, Services, overlapping windows and inspectable application state. It remains authoritative for established interaction behaviour unless a subsequent decision explicitly supersedes it.

Its Services manager opens directly. The views are Overview, Programs, Settings, System units, Startup, Performance, App history, Users and Details. Application content and system figures are simulated. Typography uses DM Sans and Bodoni Moda. The wallpaper is a photograph by William Croucher on Unsplash.

The file contains both a dark token set and a later light token set. The later light rules override the earlier dark rules, so the current file presents the light appearance. There is no in-prototype switch between those two sets.

## Cygnet Studies

[`prototypes/desktop/Cygnet-Studies.html`](../../prototypes/desktop/Cygnet-Studies.html) records the historical exploration of Still Water, Metropolis and Afterglow. The document title is “Black Swan Linux · Cygnet studies”.

| Key | Study | Opening appearance | Character in the prototype notes |
| --- | --- | --- | --- |
| 1 | Still Water | Light, default | Low controls, warm paper, marine ink, wake-like curves |
| 2 | Metropolis | Dark | Square geometry, brass line, centred title, city engraving |
| 3 | Afterglow | Dark | Instrument-like side navigation, cyan interaction, rose activity |

The studies file previously occupied the `Cygnet-v0.2.html` path. It is retained so contributors can see the exploration that preceded the selected synthesis. It is not the current visual reference. Its taskbar Services button opened a compact launcher, and its manager used five sections. Those behaviours belonged to that exploration.

## Cygnet v0.2

[`prototypes/desktop/Cygnet-v0.2.html`](../../prototypes/desktop/Cygnet-v0.2.html) is Study 04, the selected visual synthesis and current visual design reference. The document title is “Black Swan — Cygnet 04”. The reproducible source is [`prototypes/desktop/cygnet-v0.2/`](../../prototypes/desktop/cygnet-v0.2/README.md).

The supplied study file `Black-Swan-04.html` had SHA-256 `ff0c153f1f55ca9d3c2450f12d15e37af45b7d97aefd55a4b493bc355388efb7`. The repository build adds a non-visible placeholder comment and path notes, then writes `Cygnet-v0.2.html`. Rebuilding is deterministic.

Cygnet v0.2 keeps the v0.1 functional model and adds Dark, Light and Original comparison controls. It opens on Dark. Dark uses Perth at dusk. Light uses the river-sky photograph. Original restores the v0.1 appearance. Typography is DM Sans, Bodoni Moda and DM Mono. A restrained red accent marks focus and selection.

Clicking the swan opens the Services manager directly. All nine original sections remain.

The swan graphic is a temporary placeholder. It is not the approved Black Swan logo and must not establish the final brand identity. See [assets](assets.md#temporary-launcher-artwork).

Cygnet v0.2 is the visual reference. It is not a replacement for v0.1 as the functional specification.

## Production desktop

The production desktop is the Qt 6 and QML shell in [PresentationShell.qml](../../src/shell/PresentationShell.qml). Its current capabilities and limitations are documented independently of the prototypes. Implemented and tested behaviour must be preserved until a later decision changes it.

Public product screenshots in `docs/screenshots/` still show the previously approved production appearance. Selected-prototype screenshots live in `docs/screenshots/prototypes/`. Historical study screenshots live in `docs/screenshots/prototypes/studies/`. Neither set replaces the production files.

## Services

Both authoritative prototypes open the Services manager directly. PresentationShell now opens the manager directly on Overview, with search immediately available. The historical `ScheduledShell` still uses the compact launcher.

| Surface | Cygnet v0.1 | Cygnet v0.2 | Production |
| --- | --- | --- | --- |
| First Services surface | Opens the manager directly | Opens the manager directly | Opens the manager directly on Overview. Search is immediate. |
| Manager views | Overview, Programs, Settings, System units, Startup, Performance, App history, Users, Details | The same nine sections | Overview, Programs, Settings, System units, Startup, Performance, Users, Details |
| Data | Simulated processes | Simulated processes, same model as v0.1 | Live desktop entries, processes and `/proc` measurements where available |

v0.1 `/`, Ctrl+Shift+K and the Services entry call the manager. Cygnet v0.2 keeps that contract. Production PresentationShell follows that contract. Search in the manager can launch a matching installed program. Hidden applications remain restorable from Services.

## Other meaningful differences

| Topic | Cygnet v0.1 | Cygnet v0.2 | Production |
| --- | --- | --- | --- |
| Canvas | Responsive page | Responsive page, same functional model | Real output sizes, including 1280×720 and 1920×1080 |
| Appearance | Light presentation in the current file; earlier dark tokens remain in the source | Dark and Light selected treatments, plus Original comparison | KDE light and dark schemes, plus evaluation treatments in `Look.qml` |
| Display type | Bodoni Moda | Bodoni Moda for section headings | Bodoni Moda for Services headings when the interface font is DM Sans; otherwise the user font |
| Everyday type | DM Sans | DM Sans | DM Sans for a fresh nested configuration; a user font still overrides |
| Technical type | System monospace labels | DM Mono | DM Mono for a fresh nested configuration; a user fixed font still overrides |
| Wallpaper | One Unsplash cygnet photograph | Perth at dusk or river sky by appearance; Original keeps the Unsplash photograph | Repository collection, `DSC_0080.JPG` recommended default |
| Applications | Simulated catalogue including browser and terminal | Same simulated catalogue | Real installed applications |
| Taskbar previews | Scaled DOM clones | Scaled DOM clones of prototype windows | PipeWire captures of real windows |
| Overlay controls | Menu, close and add | Menu, close and add | Close, and menu or new-window when they fit |
| Music widget | Present | Present | Widget omitted until a real capability exists |
| Inspect | Dialog of prototype state | Same v0.1 inspect path | Deferred |
| App history | Present | Present | Absent from the eight-view manager |
| Tray | Clock and simulated quick settings | Clock and simulated quick settings | Live audio, honest unavailable network and power, StatusNotifier items |
| Comparison toolbar | None | Dark, Light, Original, wallpaper, hide with F2 | None |
| Launcher artwork | Hamburger Services control on the taskbar; temporary swan in the Services window | Temporary swan painted on the Services control | Hamburger Services icon |

## Outstanding design decisions

- Final launcher artwork, to be drawn by hand by Open Studios.
- Photographer and redistribution record for the repository photographs used as wallpapers.
- Whether production App history should follow the nine-section prototype manager.
- Whether public production screenshots should be replaced after the M3.6.1 appearance has been reviewed.
- Native KDE window decorations, palettes and menus remain on third-party applications. A Qt widget style, GTK theme and KWin decoration are still later work.
- Production keeps the 136 px taskbar so live previews remain readable. The prototype taskbar is shorter because its previews are simulated.
- Light production appearance keeps the current wallpaper rather than switching automatically to the prototype river-sky photograph.
