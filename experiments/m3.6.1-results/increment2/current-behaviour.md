# M3.6.1 Increment 2 — current KDE appearance behaviour

This note records the production behaviour observed on the Yoga host before Increment 2 changes. Host Plasma settings were read only. At audit time the host colour scheme was `Psion` and the host icon theme was `buuf-icons-for-plasma`.

Installed versions: Ubuntu 26.04, Qt 6.10.2, KDE Frameworks 6.24.0, Plasma 6.6.7, KWin 6.6.7.

## Layers

1. Black Swan visual language lives in `Look.qml`, `SwanSurface.qml` and the shell QML components.
2. Semantic appearance roles live in `src/platform/kde/theme/Theme.qml`.
3. KDE configuration lives in `themesession.cpp`, `setup.sh` and `session/blackswan-session`.

The production shell already runs without plasmashell. Nested sessions set `XDG_CURRENT_DESKTOP=KDE` and `KDE_FULL_SESSION=true`.

## Colour schemes

`BlackSwanDark.colors` and `BlackSwanLight.colors` are complete KDE scheme files derived from Breeze 6.6.7. They contain Window, View, Button, Selection, Tooltip, Complementary, Header, Header inactive, disabled and inactive effects, and KWin decoration colours. They omit Breeze's translated `Name[]` keys only.

Nested setup copies the files into `$XDG_DATA_HOME/color-schemes` and applies `BlackSwanDark` only when the isolated user has no scheme. Provisioning copies them to `/usr/share/color-schemes`. There is no separate documented install method for users who want only the schemes.

`plasma-apply-colorscheme` is the session-wide apply path. `ThemeSession` lists installed `*.colors` files and prefers the Black Swan identifiers.

## Semantic roles

`Theme.qml` reads Kirigami roles and holds no palette of its own. Documented mapping in `docs/architecture/theming.md` says `textMuted` is Window `ForegroundInactive`. The M3.6 implementation used `Kirigami.Theme.disabledTextColor`, which is Qt's disabled palette after `ColorEffects:Disabled`. Increment 1 replaced that with a mix of surface and text so secondary labels stayed readable. That mix still does not follow a scheme's `ForegroundInactive` value.

Kirigami 6.24 exposes `textColor`, `disabledTextColor`, `linkColor` and `visitedLinkColor`, but not a dedicated inactive text colour. `KColorScheme` can read `ForegroundInactive`.

Hardcoded colours remain in historical `ScheduledShell` / `ScheduledCell` / `ServicesDrawer` fallbacks and in the Appearance accent swatches. Production swan chrome uses Theme roles. Accent swatches write `General/AccentColor` and reapply the current scheme.

A user accent replaces selection, focus, hover and active text. `ForegroundPositive` stays the secondary workspace mark. Signature red is the default Dark accent `#ff7967` and Light accent `#b32719`.

## Settings

Shared KDE settings: colour scheme, accent, general font, fixed font, icon theme.

Black Swan-specific settings in `desktop.toml`: treatment, animations, wallpaper, taskbar geometry, presentation preferences.

`ThemeSession::applyFont` writes `General/font` and emits `refreshFonts`. It does not write `General/fixed`. Appearance currently has no fixed-width font control.

`m341.py persist` already covers scheme, accent, icons and fonts across nested session and shell restart.

Changing a setting in System Settings updates the nested shell through KConfig watching, palette change events and KDE D-Bus notifications. The host Plasma session is not the test target.

## Typography

The shell loads DM Sans, Bodoni Moda and DM Mono with `QFontDatabase::addApplicationFont`. That registration is process-local.

Nested setup and `blackswan-session` copy the same files into the user font directory and write `General/font` / `General/fixed` for a fresh user. Neither path runs `fc-cache`. On this host the bundled families are not present in host fontconfig, which is expected because they must not be installed host-wide.

Bodoni Moda and DM Mono are used only while the interface font is DM Sans. Another user font disables that pairing.

## Icons

Breeze is the default. `QIcon::setThemeName("breeze")` is used only when the Qt theme is empty or hicolor. Lucide SVGs provide Services navigation. Application icons come from the selected KDE/FreeDesktop theme. On Wayland, KWin takes the Services window icon from the desktop file. After Increment 1 that file uses `preferences-system`, replacing the gold `wayland` fallback.

StatusNotifier items supply their own icons.

## Platform independence

KDE-specific configuration is concentrated in `src/platform/kde/theme`. Shell components consume Theme roles. Ubuntu package names stay in provisioning manifests. The shell continues to operate without plasmashell.
