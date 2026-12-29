# Theming

M3.4.0 connects the [presentation shell](presentation.md) to KDE's own appearance settings and adds two Black Swan colour schemes. Layout, presentation, animation and capture are unchanged from [M3.3.1](framework-integration.md). The visual direction comes from [Cygnet v0.1](../../prototypes/desktop/Cygnet%20v0.1.html). Results and screenshots are in [m3.4.0-results](../../experiments/m3.4.0-results/README.md).

```sh
experiments/custom-shell/m340.py run                         # interactive review
experiments/custom-shell/m340.py run --scheme BlackSwanLight --size 1920x1080
experiments/custom-shell/m340.py test --headless             # regression checks
experiments/custom-shell/m340.py shots --headless            # screenshots
experiments/custom-shell/m340.py candidates                  # optional extra icon themes and fonts
```

`run` opens a Theme review window beside Konsole, Dolphin, Kate and Firefox. The window switches the colour scheme, icon theme and interface font for the whole session. Ordinary `m33.py run` launches use the same theme without that window.

## Upstream components

None of these need plasmashell. They read `kdeglobals` and listen on the session bus.

| Component | Role | Ubuntu 26.04 package | Licence |
| --- | --- | --- | --- |
| [plasma-integration](https://invent.kde.org/plasma/plasma-integration/-/blob/v6.6.7/qt6/src/platformtheme/kdeplatformtheme.cpp) | Qt platform theme: palette, fonts, icon theme and Qt Quick Controls style | `plasma-integration` | LGPL-2.0-or-later |
| [KColorScheme](https://invent.kde.org/frameworks/kcolorscheme) | Reads the colour sets and roles | `libkf6colorscheme6` | LGPL-2.0-or-later |
| [Kirigami](https://invent.kde.org/frameworks/kirigami) | `Theme`, `Units` and `Icon` in QML | `qml6-module-org-kde-kirigami` | LGPL-2.0-or-later |
| [qqc2-breeze-style](https://invent.kde.org/plasma/qqc2-breeze-style/-/blob/v6.6.7/kirigami-plasmadesktop-integration/plasmadesktoptheme.cpp) | `org.kde.breeze` controls and the KColorScheme-backed `Kirigami.Theme` | `qml6-module-org-kde-breeze` | LGPL-2.0-or-later |
| [KIconThemes](https://invent.kde.org/frameworks/kiconthemes/-/blob/v6.24.0/src/kiconloader.cpp) | Icon lookup and recolouring | `libkf6iconthemes6` | LGPL-2.0-or-later |
| [Breeze](https://invent.kde.org/plasma/breeze/-/tree/v6.6.7/colors) | Source colour schemes and the widget style for KDE applications | `breeze`, `kde-style-breeze` | LGPL-2.0-or-later |
| [plasma-workspace](https://invent.kde.org/plasma/plasma-workspace/-/blob/v6.6.7/kcms/colors/colorsapplicator.cpp) | `plasma-apply-colorscheme`, which applies a scheme and the accent colour | `plasma-workspace` | LGPL-2.0-or-later |

`XDG_CURRENT_DESKTOP=KDE` selects the platform theme. For a `QGuiApplication` such as the shell it chooses the `org.kde.breeze` Qt Quick Controls style. The `KDE/widgetStyle` setting applies only to Qt Widgets applications.

[KColorSchemeManager](https://invent.kde.org/frameworks/kcolorscheme/-/blob/v6.24.0/src/kcolorschememanager.cpp) changes the scheme of one application. A session-wide change goes through `plasma-apply-colorscheme`, so the shell uses that.

## Shell integration

| File | Purpose |
| --- | --- |
| [theme/Theme.qml](../../experiments/custom-shell/theme/Theme.qml) | Names the KDE roles the shell uses |
| [theme/ThemeIcon.qml](../../experiments/custom-shell/theme/ThemeIcon.qml) | `Kirigami.Icon` that reloads on icon theme changes |
| [theme/themesession.cpp](../../experiments/custom-shell/theme/themesession.cpp) | Reports the selected scheme and icon theme and forwards changes |
| [theme/ThemeReview.qml](../../experiments/custom-shell/theme/ThemeReview.qml) | Review window, loaded only with `--theme-review` |
| [theme/setup.sh](../../experiments/custom-shell/theme/setup.sh) | Installs the schemes into the session and selects Dark for a new user |

`Theme.qml` holds no palette of its own. It attaches `Kirigami.Theme` to plain `QtObject`s for the Window, View, Button and Tooltip colour sets. On an `Item`, Kirigami stops updating while the item is hidden and uses the inactive group while the window is unfocused, which the taskbar usually is.

| Shell role | KDE role |
| --- | --- |
| `surface` | Window `BackgroundNormal` |
| `surfaceRaised` | Window `BackgroundAlternate` |
| `surfaceSunken` | View `BackgroundNormal` |
| `control`, `controlText` | Button `BackgroundNormal`, `ForegroundNormal` |
| `overlay`, `overlayText` | Tooltip `BackgroundNormal`, `ForegroundNormal` |
| `text`, `textMuted` | Window `ForegroundNormal`, `ForegroundInactive` |
| `accent`, `accentText` | Selection `BackgroundNormal`, `ForegroundNormal` |
| `emphasis`, `focusRing`, `hoverRing` | Window `ForegroundActive`, `DecorationFocus`, `DecorationHover` |
| `secondary` | Window `ForegroundPositive` |
| `warning`, `failure`, `success` | Tooltip `ForegroundNeutral`, `ForegroundNegative`, `ForegroundPositive` |
| `separator` | `surface` mixed with `text` by `frameContrast` |

`controlHover`, `rowHover` and `desktop` are fixed mixes of those roles. Any KDE colour scheme therefore works, including third-party ones.

The presentation menu now uses the platform Qt Quick Controls style. The KDE style settles its height after opening, so the menu keeps itself anchored above its cell. The Services button and drawer take an optional `theme`, which leaves the M3.2 `ScheduledShell` unchanged.

## Configuration

All settings live in `kdeglobals`.

| Setting | Key | Runtime notification |
| --- | --- | --- |
| Colour scheme | `General/ColorScheme` and the `Colors:*` groups | `/KGlobalSettings` `org.kde.KGlobalSettings.notifyChange`, sent by `plasma-apply-colorscheme` |
| Accent colour | `General/AccentColor` | Applied with the colour scheme |
| Font | `General/font`, `smallestReadableFont`, `fixed` | `/KDEPlatformTheme` `org.kde.KDEPlatformTheme.refreshFonts` |
| Icon theme | `Icons/Theme` | `/KIconLoader` `org.kde.KIconLoader.iconChanged` for each group |

A user accent colour replaces `ForegroundActive`, `ForegroundLink`, `DecorationFocus`, `DecorationHover` and the selection colours. `ForegroundPositive` is left alone, so the secondary highlight keeps its hue.

`Kirigami.Icon` recolours when the palette changes but does not reload when the icon theme changes. `ThemeSession` listens for `iconChanged` and `ThemeIcon` then requests a new polish. `QIcon::setThemeName` is avoided because it bypasses the KDE icon engine.

## Colour schemes

| Display name | Identifier | Derived from |
| --- | --- | --- |
| Dark | `BlackSwanDark` | [Breeze Dark](https://invent.kde.org/plasma/breeze/-/blob/v6.6.7/colors/BreezeDark.colors) |
| Light | `BlackSwanLight` | [Breeze Light](https://invent.kde.org/plasma/breeze/-/blob/v6.6.7/colors/BreezeLight.colors) |

Both are standard `.colors` files in [theme/color-schemes](../../experiments/custom-shell/theme/color-schemes). They keep Breeze's structure and effects, its copyright notices and the LGPL-2.0-or-later licence, whose text is in [theme/LICENSES](../../experiments/custom-shell/theme/LICENSES).

| Role | Dark | Light |
| --- | --- | --- |
| Window | `#1a1e24` | `#f3f1eb` |
| Window alternate | `#252b33` | `#e6e3db` |
| View | `#13161a` | `#fbfaf7` |
| Button | `#232930` | `#faf9f5` |
| Text | `#eef0f2` | `#1e252d` |
| Muted text | `#a3adb8` | `#555e68` |
| Accent | `#ff7f66` | `#b3301a` |
| Text on accent | `#1c1210` | `#ffffff` |
| Secondary | `#5cc8bc` | `#0e6b66` |

Every foreground role has at least 4.5:1 contrast against its background. The lowest is 5.85:1 in Dark and 5.11:1 in Light. The accent is limited to the active window, focus and selection. The secondary colour marks windows on other workspaces.

## Typography

Noto Sans 10 pt and Hack 10 pt, the KDE defaults, remain selected. The shell scales its text from the user's `General/font`, so a larger font enlarges labels and the Services rows. High-DPI output is left to Qt's device pixel ratio.

| Font | Ubuntu 26.04 package | Licence | Notes |
| --- | --- | --- | --- |
| Noto Sans | `fonts-noto-core` | OFL-1.1 | KDE default, broad script coverage |
| Inter | `fonts-inter` | OFL-1.1 | Compact and contemporary; the closest alternative |
| Adwaita Sans | `fonts-adwaita-sans` | OFL-1.1 | Inter derivative |
| Source Sans 3 | `fonts-adobe-sourcesans3` | OFL-1.1 | Narrow, editorial |
| Atkinson Hyperlegible | `fonts-atkinson-hyperlegible` | OFL-1.1 | Distinct letterforms |
| Fira Sans | Not in the Ubuntu index | OFL-1.1 | Humanist |
| Hack | `fonts-hack` | MIT and Bitstream Vera | KDE default monospace |
| JetBrains Mono | `fonts-jetbrains-mono` | Apache-2.0 in the Ubuntu package | Monospace alternative |

DM Sans, used by Cygnet v0.1, is not packaged in Ubuntu 26.04. The current Ubuntu build environment installs only DejaVu, so Noto Sans and Hack would need adding to the manifest before a VM session shows them.

## Icons

Breeze remains the default. Its icons are recoloured from the active scheme, so folders and controls follow the accent in both Dark and Light. Application icons are drawn in full colour. Control icons use the `-symbolic` variant when one exists and are drawn in the text colour.

| Theme | Ubuntu 26.04 package | Licence | Notes |
| --- | --- | --- | --- |
| Breeze | `kf6-breeze-icon-theme` | LGPL-3.0-or-later | Follows the colour scheme; complete symbolic set |
| Papirus | `papirus-icon-theme` | GPL-3.0 | Wide application coverage; symbolic icons follow KDE colours |
| Oxygen | `oxygen-icon-theme` | LGPL-2.1-or-later | Detailed, illustrative application icons; coloured controls |
| Numix | `numix-icon-theme` | GPL-3.0-or-later | Flat; some application icons are generic |
| elementary | `elementary-icon-theme` | GPL-3.0 | Illustrated; in the 9.0 release tested, symbolic icons use GTK recolouring and do not render |
| Suru | `suru-icon-theme` | CC-BY-SA-3.0 | Symbolic icons do not follow KDE colours |
| Yaru | `yaru-theme-icon` | CC-BY-SA-4.0 | Ubuntu style; mixed control icons |

Papirus is the strongest alternative. Oxygen is the most detailed but its controls are not symbolic. `m340.py candidates` unpacks the themes and fonts missing from the host into `build/theme-candidates` for comparison and installs nothing.

## Compatibility

Verified on KWin 6.8.4, Qt 6.12.1 and KDE Frameworks 6.33. The shell builds and passes its unit and QML checks in the [Ubuntu 26.04 build environment](../development/ubuntu-26.04.md) with KDE Frameworks 6.24 and Qt 6.10.2. No build dependency was added. The VM image was not changed and still starts `ScheduledShell`.

- The presentation menu is 98 px tall at 10 pt and has 140 px of room, so very large fonts can clip it.
- Konsole's terminal colours come from its own profile and stay dark in Light.
- GTK applications follow the scheme only where the GTK integration is installed.
- Without `qqc2-breeze-style`, Qt Quick Controls fall back to another style.
