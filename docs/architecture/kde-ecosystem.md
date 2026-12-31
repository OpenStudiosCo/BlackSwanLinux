# KDE ecosystem integration

Black Swan keeps its own visual language and interaction design while using KDE appearance settings, colour schemes, fonts and icons. The desktop continues to run without plasmashell.

This note describes the KDE appearance integration. M3.7 keeps that integration and adds optional Konsole schemes, Breeze decoration defaults and one-shot GTK settings in isolated sessions. Host Plasma configuration is never the test target.

## Supported appearance interfaces

| Interface | Role |
| --- | --- |
| KDE colour schemes in `color-schemes/*.colors` | Session palette for the shell and native applications |
| `plasma-apply-colorscheme` | Session-wide scheme and accent application |
| `kdeglobals` | Scheme, accent, fonts, icon theme and widget style |
| `kwinrc` `org.kde.kdecoration2` | Breeze window decorations |
| KConfigWatcher and `/KGlobalSettings.notifyChange` | Live updates inside the running shell |
| fontconfig and the session font directory | Discovery of bundled DM Sans, Bodoni Moda and DM Mono |
| Freedesktop / KDE icon themes | Application and action icons |

The three layers remain:

1. Black Swan visual language in `Look.qml`, `SwanSurface.qml` and shell components.
2. Semantic roles in `src/platform/kde/theme/Theme.qml`.
3. KDE configuration in `themesession.cpp`, `setup.sh` and `session/blackswan-session`.

## Shared and shell-specific settings

Shared with the rest of a KDE session:

- Colour scheme
- Accent colour
- General font
- Fixed-width font
- Icon theme
- Animation speed and reduced motion, from KDE globals

Black Swan-specific, stored in `desktop.toml`:

- Visual treatment
- Wallpaper
- Taskbar geometry and opacity
- Taskbar preview layout: Flat, Stacked or Angled
- Per-application Preview / Icon / Hidden representation
- Overlay window controls

A fresh nested session writes Breeze widgets, Breeze icons and Breeze decorations only when those keys are empty. Existing user choices stay.

## Bidirectional configuration

Changing a shared setting in Black Swan Appearance writes the same KDE keys System Settings uses, then applies the scheme or notifies fonts and icons.

Changing a shared setting in KDE System Settings updates the running shell through KConfigWatcher, palette changes and the existing notify paths. `m341.py persist` checks that scheme, accent, icons and fonts survive a nested session restart.

Accent application has two extra requirements found in M3.6.1:

- KDE stores `AccentColor` as `r,g,b`. Appearance swatches may pass a hex colour; the adapter converts it.
- `plasma-apply-colorscheme` ignores a scheme that is already selected. An accent-only change therefore reapplies the current scheme with `--accent-color`.
- After that apply, the shell sends `/KGlobalSettings.notifyChange` so Kirigami reloads highlight and focus colours. Without that notify, `kdeglobals` can hold the new accent while the shell still paints the previous one.

`plasma-apply-colorscheme` also omits `General/ColorScheme` when the scheme is the platform default. The adapter then identifies the scheme by matching Window colours, preferring Breeze Light.

## Independent colour-scheme installation

Users who want only the colour schemes can install them without installing Black Swan as a session:

```sh
tools/install-color-schemes.sh
tools/install-color-schemes.sh --prefix "$XDG_DATA_HOME"
```

The script copies `BlackSwanDark.colors` and `BlackSwanLight.colors` into a `color-schemes` directory. It does not apply a scheme or edit `kdeglobals`. Isolated prefix installs were used for M3.6.1; the host scheme remained `Psion`.

The schemes cover Window, View, Button, Selection, Tooltip, Complementary, Header, inactive and disabled effects, links, and positive, neutral and negative roles.

## Fonts

The shell registers DM Sans, Bodoni Moda and DM Mono for its own use. Nested setup copies those files into the session `XDG_DATA_HOME/fonts` and runs `fc-cache` so other applications in that session can discover them.

KDE applications read `General/font` and `General/fixed`. A fresh Black Swan session writes DM Sans and DM Mono there when the keys are empty or still the Plasma defaults on a fresh `desktop.toml`. Generic fontconfig `sans-serif` can remain Noto Sans. That is an application-level limitation, not a missing session font.

Host fonts and the host Plasma session are not modified.

## Icons

Application icons come from the selected KDE icon theme, Breeze by default in a fresh session. Symbolic action icons follow the text colour. Shell navigation uses the retained Lucide icons. StatusNotifier items keep their own icons. The Services window uses the Breeze `preferences-system` icon. The taskbar Services button keeps the licensed hamburger. The swan launcher remains a temporary prototype placeholder.

Missing icons fall back through the icon theme inheritance chain. Light and Dark contrast follow the active scheme.

## Native applications

Kate, Dolphin, System Settings and KCalc follow the active KDE colour scheme, Breeze widgets, Breeze decorations and the session general font. Konsole uses its own profile. Optional Black Swan Konsole schemes can be installed independently. Nested setup creates `BlackSwan.profile` when the user has no `konsolerc` yet. If the default profile is still `BlackSwan.profile`, a later Dark or Light scheme change updates that profile. A personal Konsole profile is left unchanged.

GTK applications can take a one-shot `gtk-3.0/settings.ini` and `gtk-4.0/settings.ini` without a resident service. The nested session still does not start kded6. Live GTK updates would need the optional kded `gtkconfig` module.

The nested sandbox has no journald socket, so Konsole can print `Failed to create stream fd: No such file or directory` from `systemd-cat`. That message is not a PipeWire preview defect.

## Current limitations

- Native windows keep Breeze title bars, menus and widgets. Identity comes from colour, type and the Black Swan taskbar and Services manager.
- A personal Konsole profile is left unchanged, so a deliberate Konsole scheme continues to override the optional Black Swan schemes.
- An already running Konsole window keeps its current scheme until it reloads the Black Swan profile. New windows use the updated profile.
- Generic `sans-serif` may still resolve to Noto Sans even when KDE applications use DM Sans.
- An external `plasma-apply-colorscheme --accent-color` updates `kdeglobals`. The running shell refreshes reliably when Appearance itself applies the accent. External apply without a later shell notify can leave Kirigami on the previous accent until another appearance change.
- plasmashell Global Themes are not used. System Settings may still show Breeze as the Global Theme.
- This milestone does not ship a custom Qt widget style, Aurorae theme, complete icon theme or KWin decoration plugin.

## Independent asset installation

Colour schemes, Konsole schemes and fonts can be installed or removed without installing the Black Swan session:

```sh
tools/install-color-schemes.sh
tools/install-konsole-schemes.sh
tools/install-fonts.sh
```

Matching `remove-*.sh` scripts delete only those assets. They do not edit `kdeglobals` or personal Konsole profiles.

Breeze decorations stay. Nested setup writes `BorderSize=Tiny` and the default button order only when those `kwinrc` keys are empty.
