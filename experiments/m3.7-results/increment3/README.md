# M3.7 Increment 3 — Application discovery and launching

Production discovery moved from the custom top-level `applications/*.desktop` scan to KService and KSycoca behind `KServiceCatalogue`.

## Behaviour preserved

- Installed applications, search, launch, multiple windows and new-window actions
- GUI and terminal applications
- Hidden, NoDisplay, TryExec, OnlyShowIn/NotShowIn and session visibility
- Subdirectory desktop IDs
- Icons, descriptions and catalogue refresh
- Nested `XDG_CURRENT_DESKTOP=BlackSwan:KDE`, matching the installed session

Services launches Programs by desktop-entry ID. Curated shortcut IDs such as `konsole` remain launcher policy.

## Launching

KIO was not adopted. The Black Swan launcher still wraps terminal applications in Konsole, honours new-window Exec lines, and activates `org.freedesktop.Application` when a desktop entry is D-Bus activatable.

`src/services/inventory.cpp` was removed. `desktopfile.cpp` remains for Exec field-code expansion and executable lookup.

## Validation

- `test_services` 7 passed
- `test_capabilities` 7 passed
- Nested `m37.py test`: 30 passed at 1280x720 and 1920x1080, 163 programs listed
- Nested `m341.py test` launched Konsole from Services
