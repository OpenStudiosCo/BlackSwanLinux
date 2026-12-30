# Cygnet v0.2 source

This directory rebuilds [`../Cygnet-v0.2.html`](../Cygnet-v0.2.html), the selected visual synthesis and current visual design reference for Black Swan Linux.

Open `Cygnet-v0.2.html` locally in a desktop browser. Click the swan at the left of the taskbar. Services opens directly into Overview. The comparison strip is outside the desktop. F2 hides or restores it. Select a fixed photograph or Solid colour to compare Dark, Light and Original against an identical background. Match appearance restores the default photograph for each.

The supplied study file `Black-Swan-04.html` had SHA-256 `ff0c153f1f55ca9d3c2450f12d15e37af45b7d97aefd55a4b493bc355388efb7`. The repository prototype keeps that design and adds a non-visible placeholder comment for the swan mark.

## Design decisions

Leave the landscape and live windows in the foreground. The raised right corner gives the taskbar and window frames a shared silhouette. Red marks focus and selection. The active section also carries a vertical rule. Bodoni Moda introduces a change of pace at section headings. DM Sans carries everyday text. DM Mono aligns readings and time. The sidebar keeps text beside each icon.

The swan graphic reused from Cygnet v0.1 is a **TEMPORARY PLACEHOLDER**. It is not the approved Black Swan logo and will be replaced by original hand-produced Open Studios artwork. Do not redesign, generate, trace or promote it into branding.

## Interaction contract

The source of truth is Open Studios’ Cygnet v0.1, preserved at [`../Cygnet v0.1.html`](<../Cygnet v0.1.html>). The build verifies that file hash. It adds styles and a private storage prefix to a copy. The outer comparison controls switch styles in place. No replacement launcher or alternative Services implementation is included. Window contents, processes, settings and metrics are simulated. This is a browser study, independent of the production desktop.

The historical Still Water, Metropolis and Afterglow explorations are recorded in [`../Cygnet-Studies.html`](../Cygnet-Studies.html). That file is not rebuilt by this script.

Run `python3 build.py` in this directory to rebuild. The unmodified reference is Cygnet v0.1. Do not write a ZIP archive from this repository build.

## Credits and redistribution

- Black Swan Linux by Open Studios, project source and licence at https://github.com/OpenStudiosCo/BlackSwanLinux . The project GPL v3 text is in the repository `LICENSE` and is embedded in the built HTML. This study adds a comparison strip and CSS on 30 December 2026.
- The swan mark, existing interface graphics and graphs come from `prototypes/desktop/Cygnet v0.1.html`. The taskbar reuses the same mark in two foreground colours. The swan remains a temporary placeholder.
- Perth photographs in this directory are scaled copies of `wallpapers/DSC_0080.JPG` and `wallpapers/DSC_0054.JPG` supplied by the project owner for this desktop. No separate stock licence is asserted for those photographs.
- The original prototype credits William Croucher for the cygnet photograph at https://unsplash.com/photos/young-grey-swan-in-green-meadow-ZgTcmgiQVqQ under https://unsplash.com/license . This credit is retained from the original.
- Nine unmodified sidebar icons from lucide-static 0.468.0, https://registry.npmjs.org/lucide-static/-/lucide-static-0.468.0.tgz . See `icons/` and `Lucide-LICENSE.txt` for ISC terms, `Feather-LICENSE.txt` for the MIT notice. https://lucide.dev/license
- DM Sans and Bodoni Moda retain their embedded SIL Open Font License 1.1 notices in Cygnet v0.1. DM Mono is from https://github.com/google/fonts/tree/main/ofl/dmmono under SIL OFL 1.1, see `DMMono.txt`. Preserve these notices when sharing.
