# Production implementation considerations

This page describes how the Cygnet v0.2 visual language could later be applied to the existing production desktop. It is not an implementation plan for the current milestone. Production behaviour, tests and public screenshots stay as they are until a later visual milestone is approved.

## Current foundation

The running shell is Qt 6 and QML on KWin, with KDE appearance integration. Theme roles come from Kirigami and `kdeglobals`. Evaluation treatments live in [`Look.qml`](../../src/shell/qml/Look.qml): baseline, cygnet, glass and classic. Those treatments are not Cygnet v0.2.

User-controlled appearance already includes colour scheme, accent, icons, fonts, wallpaper, taskbar geometry and animation. Native applications keep their own decorations and toolkits. Platform independence remains an ongoing requirement: portable presentation should not grow new KDE-only assumptions without an adapter.

## Preferred approach

Prefer lightweight, reusable visual primitives and shared styling. Tokens for colour, radius, spacing, type roles and elevation can extend the existing theme and `Look` path. A large new architecture, framework or abstraction layer should wait until the design has been validated in production.

Keep KDE in charge of user fonts and colour schemes unless a later decision says otherwise. Black Swan identity should survive a user font change, a custom accent, a solid background and either light or dark appearance.

The selected synthesis already provides Dark and Light token sets, DM Sans, Bodoni Moda, DM Mono, the raised-corner silhouette and a restrained red accent. Historical study faces and study-specific geometry are not the production target.

## Likely work, later

- Map v0.2 roles onto existing theme tokens without copying every CSS pixel.
- Restyle the taskbar, preview cells, overlay controls, Services surfaces, menus and quick settings.
- Decide whether production bundles DM Sans, Bodoni Moda and DM Mono or keeps packaged equivalents beside the user’s KDE font.
- Replace or hide the temporary swan only after Open Studios supplies the hand-drawn mark. Until then, production can keep its current Services icon.
- Review the production compact Services launcher against the direct manager interaction established by both Cygnet v0.1 and Cygnet v0.2. Do not change that behaviour until the review decides it.
- Recapture public production screenshots only after the new appearance is implemented, reviewed and approved.

## Challenges and experiments

- **1280×720.** The Dell target has little vertical room. The selected Services window and nine-section rail need a native layout check.
- **Integrated graphics and software rendering.** Shadows, translucency and live previews must stay economical on the Yoga workstation and the AMD laptop.
- **Taskbar and Services performance.** Opening Services already adds a live preview of the manager. Visual restyling must not restart process sampling or capture work.
- **Native applications.** Kate, Dolphin, Konsole and System Settings will not automatically adopt Black Swan window chrome. Identity has to survive mixed native windows.
- **Accessibility.** Keyboard overlay controls, large fonts, 1.25 scale, reduced motion and coarse pointers are already specification concerns.
- **Font packaging.** DM Sans, Bodoni Moda and DM Mono are not all packaged in Ubuntu 26.04. Bundling OFL fonts needs notices and a packaging decision.
- **Blur and translucency.** Glass already showed that alpha is not the same as a measured blur. The v0.2 taskbar uses a translucent fill; production should measure the cost.
- **Photography.** Production already paints wallpapers. A visual pass should keep missing-image fallback and decode limits.
- **Beyond KDE and Ubuntu.** Any new visual token should remain expressible without Kirigami-only APIs where practical.

## Out of scope now

Do not implement the new visual language in production in this milestone. Do not rebuild the desktop, reprovision the VM, or expand into Inspect, history, shared object models or further platform engineering as part of this documentation work.
