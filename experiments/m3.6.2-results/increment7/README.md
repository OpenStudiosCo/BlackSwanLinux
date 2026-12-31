# M3.6.2 Increment 7 — KDE interoperability

Host Plasma stayed on `Psion` / `org.magpie.psion.desktop` / `buuf-icons-for-plasma`. Nested sessions used isolated KWin.

| Suite | Result |
| --- | --- |
| `m340.py test` 1280×720 | 29 passed |
| `m340.py test` 1920×1080 | 29 passed |
| `m341.py persist` 1280×720 | 14 passed, including restart |
| `m36.py test` 1280×720 | 54 passed, including light/dark, large font and 1.25 scale |
| `m361.py apps` 1280×720 | completed; Kate, Dolphin, System Settings and KCalc opened |
| Isolated `tools/install-color-schemes.sh --prefix` | wrote both schemes; host schemes unchanged |

`m340` covered BlackSwanDark, BlackSwanLight, Breeze Light, a user accent, runtime font and fixed-font changes, icon theme change, and session font discovery.

`m341 persist` covered System Settings scheme, accent, icons and fonts, then a nested restart.

Native applications kept Breeze widgets and `org.kde.breeze` decorations. Session KDE fonts were DM Sans and DM Mono. Generic `sans-serif` remained Noto Sans, as already documented.

The `m361.py apps` custom-accent shot still applies the colour with `plasma-apply-colorscheme` and does not send the shell notify. The recorded shell focus colour stayed coral. That limitation is already in [kde-ecosystem.md](../../../docs/architecture/kde-ecosystem.md). Appearance-driven accent changes passed in `m340` and `m341 persist`.

Konsole still printed the nested `systemd-cat` journal message. M3.7 work was not started.
