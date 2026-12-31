# M3.6.1 Increment 2 — KDE appearance integration

Host Plasma was left unchanged: colour scheme `Psion`, icon theme `buuf-icons-for-plasma`. Bundled families remain absent from host fontconfig. Isolated scheme installation wrote `BlackSwanDark.colors` and `BlackSwanLight.colors` into a temporary prefix only.

## Changes

- `Theme.qml` muted text now follows Window `ForegroundInactive` through `KColorScheme`. Disabled, link and visited-link roles are exposed from the same adapter.
- Nested setup and `blackswan-session` run `fc-cache` on the session font directory so native applications can discover DM Sans, Bodoni Moda and DM Mono.
- Appearance can select the KDE fixed-width font. Black Swan writes `General/fixed` and emits `refreshFonts`.
- `tools/install-color-schemes.sh` installs the two schemes without applying them.
- The shell now links `KF6::ColorScheme`. `libkf6colorscheme-dev` is a declared build dependency.
- `ThemeSession` resolves an empty `General/ColorScheme` by matching Window colours. `plasma-apply-colorscheme BreezeLight` deletes that key because Breeze Light is the platform default.

## Checks

| Suite | Result |
| --- | --- |
| Unit tests | 7 passed |
| QML load tests | 32 passed |
| Platform boundaries | 10 passed |
| Isolated scheme install | passed; host schemes unchanged |
| `m340.py test` 1280x720 | 29 passed |
| `m341.py persist` 1280x720 | 14 passed |
| `m341.py test` 1280x720 | 63 passed |

First Breeze Light run failed because the scheme identifier was empty after apply. After identifier resolution, the first complete rerun passed. The earlier failed files are retained as `m340-test-1280x720.json` and `m340-test-1280x720-rerun.json`.

See [current-behaviour.md](current-behaviour.md) for the pre-change audit.
