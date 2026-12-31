# M3.8 feature inventory

This inventory compares Cygnet v0.1, Cygnet v0.2, the production desktop and the project vision after M3.8. Historical prototype behaviour is not automatically an approved requirement.

## Fully implemented

- Wallpaper desktop and one floating taskbar
- Live window previews, Scale and Reflow
- Overlay close, and menu or new-window when they fit
- Narrow or overlapped cells keep close and a window-actions control for the menu
- Preview / Icon / Hidden presentation preferences
- Selectable taskbar preview layouts: Flat, Stacked and Angled
- Flat remains the default
- Services manager opened directly on Overview
- Programs catalogue, search and launch by identity
- Overview grouping of confirmed applications, windows and processes
- Details navigation among related applications, windows and processes
- Appearance, wallpaper and taskbar settings, including preview layout
- Dark and Light KDE schemes, Perth photography, live previews
- StatusNotifier tray, clock, quick settings
- Nested lock and capture privacy
- Direct Services opening
- Native application launching and preferred applications from M3.7.1

## Partially implemented

- Overlay controls: complete for ordinary previews; compact layouts rely on hover, focus and the window menu
- Application relationships: confirmed catalogue matches and inferred children; ambiguous shared PIDs stay unassigned
- Taskbar customisation: height, floating geometry, spacing, representation and layout; overlap and angle are not user sliders
- System tray: live items and honest unavailable providers
- Native application appearance: schemes, fonts, Breeze Tiny borders and optional Konsole schemes
- Keyboard access: existing taskbar and Services bindings; prototype `/` and modified shortcuts are not the production set
- Progressive Overview disclosure: groups can be collapsed; they currently start expanded

## Prototype-only

- Music widget and per-application widgets
- Inspect dialog of application or desktop state
- App history view
- Simulated process and resource figures
- Cygnet comparison toolbar for Dark, Light and Original
- Temporary swan launcher artwork as a functional control in the HTML studies
- Prototype stacked or angled treatments that are simulated HTML rather than live compositor captures

## Deliberately deferred

- Full Inspect
- Universal shared object graph
- Persistent application history
- Application widgets or MPRIS widgets
- Notification daemon
- Bluetooth
- New authentication infrastructure
- Custom window decorations, Qt widget style, replacement artwork and a Plasma Global Theme
- Workspace and multi-monitor redesign

## Decisions made in M3.8

- Flat remains the production default until a later design review.
- Stacked and Angled are presentation layouts only. They do not change Preview / Icon / Hidden, Scale or Reflow, capture identity or window identity.
- Invalid persisted layout values fall back to Flat.
- Overlap and yaw are implementation defaults, not extra settings sliders.
- Close remains an ordinary window close request.
- New Window uses the existing native launch capability.
- Unresolved or ambiguous relationships stay unresolved.
- Public `docs/screenshots/` stay unchanged until the new appearance is reviewed.

## Recommended next feature milestone

A coherent next step is Inspect on top of the M3.8 relationship model, still without widgets, history, notifications or branding. Presentation default selection should wait for design review of the captured Flat, Stacked and Angled evidence.
