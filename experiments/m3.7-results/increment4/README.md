# M3.7 Increment 4 — Configuration ownership

KDE remains the source of truth for scheme, accent, fonts, icon theme and compositor animation speed. Black Swan remains the source of truth for taskbar geometry and opacity, wallpaper, treatment, Preview / Icon / Hidden, overlay controls and per-application presentation.

`desktop.toml` was not migrated to KConfig. Isolated nested `XDG_CONFIG_HOME` was used. Host `kdeglobals` and `kwinrc` stayed untouched.

Shell chrome follows `desktop.toml` `animations` and also honours a KDE `AnimationDurationFactor` of 0.

`m341.py persist` passed 14 checks at 1280x720, including scheme, icons, fonts and colours across a nested session restart.
