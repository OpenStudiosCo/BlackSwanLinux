# M3.7 Increment 7 — Native application appearance

BlackSwanDark and BlackSwanLight stay. Breeze widgets and Breeze decorations stay.

## Konsole

Optional `BlackSwanDark.colorscheme` and `BlackSwanLight.colorscheme` were added. Nested setup copies them into the isolated session and writes a `BlackSwan.profile` only when `konsolerc` is absent. Existing profiles are not rewritten.

Evidence captures show Konsole using the nested BlackSwan profile. Capture checks recorded the Konsole window title as `BlackSwan — Konsole`.

## Decorations

Nested setup writes `BorderSize=Tiny` and the default Breeze button order only when those `kwinrc` keys are empty.

## GTK

One-shot `gtk-3.0/settings.ini` and `gtk-4.0/settings.ini` are written in isolated sessions. kded6 is not started. GTK packages were not installed on the host.

## Independent installers

`tools/install-konsole-schemes.sh`, `tools/install-fonts.sh` and the matching remove scripts join the existing colour-scheme installer. They do not edit `kdeglobals` or personal Konsole profiles.

Public `docs/screenshots/` were left unchanged pending appearance review.
