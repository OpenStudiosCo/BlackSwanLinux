# Agent instructions

## Prototypes and visual design

Cygnet v0.1 is the original functional and interaction reference. Preserve it unchanged. It remains authoritative for established interaction behaviour unless a later decision explicitly supersedes it.

Cygnet Studies (`prototypes/desktop/Cygnet-Studies.html`) records the historical exploration of Still Water, Metropolis and Afterglow. Those studies are not the current visual default.

Cygnet v0.2 is the selected visual synthesis and current visual design reference. It establishes the Black Swan visual identity. Do not treat its HTML/CSS values as mandatory Qt/QML values. M3.6 implements that language in the production Qt/QML desktop.

The production desktop is the functioning implementation. Document its capabilities and limitations independently of the prototypes. Preserve implemented and tested behaviour. Record discrepancies for review instead of assuming the newest artefact is correct. Both Cygnet v0.1 and Cygnet v0.2 open the Services manager directly, and PresentationShell now does the same.

The swan graphic reused from Cygnet v0.1 for the Cygnet v0.2 Services launcher is a temporary placeholder. It is not the approved logo. Do not redesign, generate, trace or promote it into branding.

Follow the asset policy in [docs/design/assets.md](docs/design/assets.md). Do not introduce AI-generated imagery, logos, illustrations or wallpapers. Keep prototype screenshots, production screenshots and proposed functionality distinct.

## Screenshots

Milestones that change the visible desktop must refresh the matching files in `docs/screenshots/` after the new appearance has been reviewed. Keep the stable filenames `desktop.png`, `live-previews.png`, `window-controls.png`, `reflow.png`, `presentation-preferences.png`, `quick-settings.png` and `services.png`. Additional public files may include `desktop-1280x720.png`, `desktop-light.png`, `settings.png` and `performance.png`. M3.6.2 reliability evidence lives under `experiments/m3.6.2-results/`. M3.7 capability evidence lives under `experiments/m3.7-results/`.

Public product screenshots, acceptance evidence and regression screenshots are separate. Capture public shots from the running native nested desktop with repository content in Kate, Dolphin and Konsole. Do not use mockups, composites, OpenGL workloads, debug badges or invented system information. The capture workflow is in [docs/development/environment.md](docs/development/environment.md#screenshots).

Prototype captures belong in `docs/screenshots/prototypes/` and must not replace the production files above. Historical study captures belong in `docs/screenshots/prototypes/studies/`.
