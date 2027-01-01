# Theming

M3.4.0 connects the [presentation shell](presentation.md) to KDE's own appearance settings and adds two Black Swan colour schemes. M3.6 maps those schemes and the shell chrome onto the Cygnet v0.2 Dark and Light tokens. See [design](../design/README.md) and [implementation](../design/implementation.md). M3.4.1 installs this integration in the Ubuntu session and verifies it through KDE System Settings; see [M3.4.1 integration](#m341-integration). M3.6.1 records shared settings, independent scheme installation and native-application limits in [KDE ecosystem integration](kde-ecosystem.md). M3.9.6 adds a Neon scheme and three selectable appearance modes that share one shell architecture.

```sh
tests/desktop/m340.py run                         # interactive review
tests/desktop/m340.py run --scheme BlackSwanLight --size 1920x1080
tests/desktop/m340.py test --headless             # regression checks
tests/desktop/m340.py shots --headless            # screenshots
tests/desktop/m340.py candidates                  # optional extra icon themes and fonts
```

`run` opens a Theme review window beside Konsole, Dolphin, Kate and Firefox. The window switches the colour scheme, icon theme and interface font for the whole session. Ordinary `m341.py run` and `m33.py run` launches use the same theme without that window.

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

`XDG_CURRENT_DESKTOP` containing `KDE` selects the platform theme. Nested and installed Black Swan sessions use `BlackSwan:KDE`. For a `QGuiApplication` such as the shell it chooses the `org.kde.breeze` Qt Quick Controls style. The `KDE/widgetStyle` setting applies only to Qt Widgets applications.

[KColorSchemeManager](https://invent.kde.org/frameworks/kcolorscheme/-/blob/v6.24.0/src/kcolorschememanager.cpp) changes the scheme of one application. A session-wide change goes through `plasma-apply-colorscheme`, so the shell uses that.

## Shell integration

| File | Purpose |
| --- | --- |
| [theme/Theme.qml](../../src/platform/kde/theme/Theme.qml) | Names the KDE roles the shell uses |
| [theme/ThemeIcon.qml](../../src/platform/kde/theme/ThemeIcon.qml) | `Kirigami.Icon` that reloads on icon theme changes |
| [theme/themesession.cpp](../../src/platform/kde/theme/themesession.cpp) | Reports the selected scheme and icon theme and forwards changes |
| [theme/ThemeReview.qml](../../src/platform/kde/theme/ThemeReview.qml) | Review window, loaded only with `--theme-review` |
| [theme/setup.sh](../../src/platform/kde/theme/setup.sh) | Installs the schemes into the session and selects Dark for a new user |

`Theme.qml` holds no palette of its own. It attaches `Kirigami.Theme` to plain `QtObject`s for the Window, View, Button and Tooltip colour sets. Kirigami 6.24 does not expose Window `ForegroundInactive`, so `ThemeSession` reads that role, together with disabled, link and visited-link text, through `KColorScheme`. On an `Item`, Kirigami stops updating while the item is hidden and uses the inactive group while the window is unfocused, which the taskbar usually is.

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

M3.9.6.1 draws optional window titles with the same theme tokens: Dark and Light use restrained text with a shadow for wallpaper contrast, and Neon uses a restrained luminous treatment. M3.9.6 appearance modes select `BlackSwanDark`, `BlackSwanLight` or `BlackSwanNeon`. `Theme.qml` adds shared tokens for illumination, glow, display substrate and desktop colour. Dark keeps graphite and smoked-glass surfaces with restrained silver and vermilion accents. Light uses porcelain, pearl and cool white surfaces rather than an inverted Dark palette. Neon uses deep violet surfaces and selective pink and cyan illumination. Neon is an original Black Swan treatment inspired by SynthWave '84 by Robb Owen; no external theme files, shaders or assets are copied. See [BlackSwanNeon.colors](../../src/platform/kde/theme/color-schemes/BlackSwanNeon.colors).

Black Swan shell theming, KDE application colour schemes, GTK integration and self-themed applications remain distinct. Ordinary KDE applications in the isolated session follow the selected scheme. GTK and self-themed applications are not claimed as fully themed. Host application preferences are left unchanged.

Visual effects are independent of the colour theme. Off, Subtle and Cinematic control glow, reactive illumination, application materialisation and spatial stack transitions. Neon keeps its colour identity when glow is disabled. Reduced-motion preferences still suppress animation.

The presentation menu now uses the platform Qt Quick Controls style. The KDE style settles its height after opening, so the menu keeps itself anchored above its cell. The Services button takes an optional `theme`. The historical `ScheduledShell` still uses the compact drawer.

## Configuration

All settings live in `kdeglobals`.

| Setting | Key | Runtime notification |
| --- | --- | --- |
| Colour scheme | `General/ColorScheme` and the `Colors:*` groups | `/KGlobalSettings` `org.kde.KGlobalSettings.notifyChange`, sent by `plasma-apply-colorscheme` |
| Accent colour | `General/AccentColor` | Applied with the colour scheme |
| Font | `General/font`, `smallestReadableFont`, `fixed` | `/KDEPlatformTheme` `org.kde.KDEPlatformTheme.refreshFonts` |
| Icon theme | `Icons/Theme` | `/KIconLoader` `org.kde.KIconLoader.iconChanged` for each group |

A user accent colour replaces `ForegroundActive`, `ForegroundLink`, `DecorationFocus`, `DecorationHover` and the selection colours. `ForegroundPositive` is left alone, so the secondary highlight keeps its hue. Appearance swatches may pass a hex colour; the adapter stores KDE's `r,g,b` `AccentColor` form and reapplies the current scheme with `plasma-apply-colorscheme --accent-color`. Reapplying the scheme name alone is ignored when that scheme is already selected.

`Kirigami.Icon` recolours when the palette changes but does not reload when the icon theme changes. `ThemeSession` listens for `iconChanged` and `ThemeIcon` then requests a new polish. `QIcon::setThemeName` is avoided because it bypasses the KDE icon engine.

Accent-only changes keep the current scheme name. The adapter therefore calls `plasma-apply-colorscheme --accent-color` and then notifies `/KGlobalSettings` so the shell reloads highlight and focus colours.

`plasma-apply-colorscheme` omits `General/ColorScheme` when the selected scheme is the platform default. On this Ubuntu KDE install that default is Breeze Light. The adapter then identifies the scheme by matching Window background and text against the installed `.colors` files.

Users who want only the colour schemes can copy them with `tools/install-color-schemes.sh`. That script writes the files and does not apply a scheme or change `kdeglobals`.

A Plasma look-and-feel normally selects Breeze widgets, icons and window decorations. The Black Swan session writes those three defaults only when the corresponding keys are empty, so native applications keep Breeze without plasmashell.

## Colour schemes

| Display name | Identifier | Derived from |
| --- | --- | --- |
| Dark | `BlackSwanDark` | [Breeze Dark](https://invent.kde.org/plasma/breeze/-/blob/v6.6.7/colors/BreezeDark.colors) |
| Light | `BlackSwanLight` | [Breeze Light](https://invent.kde.org/plasma/breeze/-/blob/v6.6.7/colors/BreezeLight.colors) |

Both are standard `.colors` files in [theme/color-schemes](../../src/platform/kde/theme/color-schemes). They keep Breeze's structure and effects, its copyright notices and the LGPL-2.0-or-later licence, whose text is in [theme/LICENSES](../../src/platform/kde/theme/LICENSES).

| Role | Dark | Light |
| --- | --- | --- |
| Window | `#202427` | `#faf9f5` |
| Window alternate | `#353b3e` | `#e0e4df` |
| View | `#191e21` | `#eeeee9` |
| Button | `#16191c` | `#fffef9` |
| Text | `#f7f3ea` | `#1c2627` |
| Muted text | `#b7bdbd` | `#505c5c` |
| Accent | `#ff7967` | `#b32719` |
| Secondary | `#5cc8bc` | `#0e6b66` |

Every foreground role is checked for at least 4.5:1 contrast against its background. The lowest measured ratios after the M3.6 mapping are 6.02:1 in Dark and 5.44:1 in Light. The accent is limited to the active window, focus and selection. The secondary colour marks windows on other workspaces.

## Typography

A fresh nested or installed Black Swan configuration selects DM Sans 10 pt and DM Mono 10 pt. Bodoni Moda is used for Services section headings while the interface font remains DM Sans. If the user chooses another interface font, that face is used for everyday text, headings and fallbacks. The shell still scales from the user's `General/font`. High-DPI output is left to Qt's device pixel ratio. Bundled fonts live in [`src/platform/fonts`](../../src/platform/fonts) and are loaded by the shell. Nested setup copies them into the session font directory and runs `fc-cache` there so Dolphin, Kate, Konsole and System Settings can discover the same families. Provisioning installs them in `/usr/share/blackswan/fonts` and the session script copies them into the user font directory. They do not change the host Plasma desktop.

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

DM Sans, Bodoni Moda and DM Mono are bundled from the existing SIL OFL sources rather than depending on Ubuntu packages or a network font service. `fonts-dm-mono` exists in Ubuntu 26.04 but is not required. If the bundled faces are missing, the shell falls back to the user's KDE font. Historical study faces remain only in Cygnet Studies. `fonts-noto-core` and `fonts-hack` remain installed by Ubuntu provisioning as platform fallbacks, and `fonts-noto-color-emoji` since M3.4.2. Font notices are in [`src/platform/fonts`](../../src/platform/fonts) and [design/assets.md](../design/assets.md).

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

## M3.4.1 integration

```sh
tests/desktop/m341.py test --headless       # menu layout and System Settings
tests/desktop/m341.py persist --headless    # settings across a session restart
```

Results are in [m3.4.1-results](../../experiments/m3.4.1-results/README.md).

### Runtime dependencies

Ubuntu provisioning installs packages without their recommendations. The dependencies of the theme integration were traced through the installed package metadata.

| Package | Needed for | Status |
| --- | --- | --- |
| `plasma-integration` | Qt platform theme | Declared in the manifest; also a dependency of `plasma-workspace` |
| `qml6-module-org-kde-breeze` | `org.kde.breeze` controls and the KDE `Kirigami.Theme` | Declared; also a dependency of `plasma-workspace` |
| `qml6-module-org-kde-kirigami` | `Kirigami.Theme` and `Kirigami.Icon` | Already declared |
| `kde-style-breeze` | Breeze colour schemes and the widget style of KDE applications | Declared; also pulled in by `breeze` |
| `kf6-breeze-icon-theme` | Default icon theme | Already declared |
| `qt6-svg-plugins` | SVG icons | Declared; also a dependency of `plasma-workspace` |
| `libkf6config-bin` | `kreadconfig6` in the session script | Declared; also a dependency of `plasma-workspace` |
| `plasma-workspace` | `plasma-apply-colorscheme` and the colour, font and icon settings modules | Already declared |
| `fonts-noto-core`, `fonts-hack` | The KDE default fonts | Added. `plasma-integration` only recommends them |
| `systemsettings` | The System Settings application | Already in the `session` group |
| `libkf6colorscheme6`, `libkf6iconthemes6`, `libkf6configcore6`, `libkf6guiaddons6` | Colour, icon and configuration libraries | Dependencies of `plasma-integration` |
| `qml6-module-qtquick-controls`, `qml6-module-qtquick-layouts` | Qt Quick Controls and Layouts | Dependencies of Kirigami and `qml6-module-org-kde-breeze` |
| `libkf6kcmutilsquick6`, `qml6-module-org-kde-kcmutils` | Loading the settings modules | Dependencies of `plasma-workspace` |

The fonts were the only runtime packages missing. The core theme packages are now listed directly so that the integration does not rely on the dependency list of `plasma-workspace`. `libkf6kcmutils-dev` was added to the `tests` group for the settings test helper. `fonts-noto-ui-core`, `fonts-noto-color-emoji` and `xdg-desktop-portal-kde` are also recommended by `plasma-integration` and were left uninstalled in M3.4.1. [M3.4.2](#m342-integration) reviewed them. `kcmshell6` is absent because `libkf6kcmutils-bin` is only recommended; the modules open through System Settings.

### Installed session

Provisioning copies both colour schemes to `/usr/share/color-schemes`. Before starting KWin, `blackswan-session` applies Dark when the user has neither a `ColorScheme` nor a `Colors:Window` group in `kdeglobals`. The session sets `KDE_FULL_SESSION=true`, which the fonts module requires before it notifies running applications.

### System Settings

[tests/kcm_apply.cpp](../../tests/shell/kcm_apply.cpp) loads `kcm_colors`, `kcm_icons` and `kcm_fonts` with `KQuickConfigModuleLoader`, creates each module's page, changes the properties that page binds to and calls the module's `save`, as Apply does. The shell runs without the theme review window and picks up the colour scheme, accent colour, icon theme and the general, small and fixed fonts.

The nested sessions of `m33.py`, `m331.py`, `m340.py` and `m341.py` also set `KDE_FULL_SESSION=true`, so System Settings behaves there as it does in the installed session.

`m341.py persist` applies these settings, ends the session and starts a new one with the same configuration directory through `sandbox.py --config`. The scheme, accent, icons and fonts are unchanged in the new session and after the shell restarts.

### Menu layout

The presentation menu is a Qt Quick Controls `Menu` in the platform style. The taskbar window grows above the taskbar to hold the menu's `implicitHeight`, up to the top of the output. `Popup` margins keep the menu inside the window horizontally.

When the menu is taller than the space above the taskbar, its height is limited and the style's own `ListView` becomes interactive and clipped, so the entries scroll. The Breeze style enables that only when the content exceeds the whole window, which is why the shell turns it on for this case. At 32 pt the menu is 221 px tall and fits without scrolling at 1280x720.

The Services manager is limited to the output. PresentationShell opens that manager directly.

## M3.4.2 integration

The presentation menu is a [ThemeMenu](../../src/platform/kde/theme/ThemeMenu.qml), which holds the Kirigami colour settings. `PresentationCell.qml` no longer imports Kirigami.

Cell labels and placeholders are limited to the cell and elided. The menu is no wider than the taskbar window. At the default 10 pt the appearance is unchanged.

| Package | Decision | Reason |
| --- | --- | --- |
| `fonts-noto-color-emoji` | Default | No emoji font was installed |
| `fonts-noto-ui-core` | Unnecessary | `fonts-noto-core` covers these scripts |
| `xdg-desktop-portal` | Unnecessary alone | Needs a backend |
| `xdg-desktop-portal-kde` | Optional | In the `integration` group with the frontend |
| `kde-config-gtk-style`, `breeze-gtk-theme` | Optional | In the `integration` group; needs `kded6` running |
| Konsole colour sync | Optional Black Swan profile | Fresh configurations use `BlackSwan.profile`; a personal profile stays unchanged |

Costs are recorded in [m3.4.2-results](../../experiments/m3.4.2-results/README.md).

## Compatibility

Verified on KWin 6.8.4, Qt 6.12.1 and KDE Frameworks 6.33, and in the [Ubuntu 26.04 virtual machine](../development/ubuntu-26.04.md#m341-session) with KWin 6.6.7, Qt 6.10.2 and KDE Frameworks 6.24. The shell itself needs no new build dependency.

- Menu and Services manager layout are verified for fonts from 6 to 72 pt. System Settings allows sizes up to 999 pt, which are untested.
- The taskbar height is fixed, so labels on cells grow with the font inside a cell of constant height.
- Konsole's terminal colours come from its own profile. A fresh Black Swan profile follows Dark and Light. A personal profile is left unchanged, and a running Konsole keeps its current scheme until it reloads the profile.
- GTK applications follow the scheme only where the GTK integration is installed.
- Without `qqc2-breeze-style`, Qt Quick Controls fall back to another style.

## Preference interaction

Fresh nested configurations receive the Black Swan defaults: `BlackSwanDark`, the swan treatment, opacity 0.94, DM Sans and DM Mono. An existing `desktop.toml`, colour scheme, accent, icon theme, font, wallpaper, taskbar geometry or accessibility setting is left as the user stored it.

KDE colour schemes still apply at runtime, including third-party schemes. A custom accent replaces the Black Swan signal colour. User fonts disable the Bodoni Moda and DM Mono role switch so headings and readings follow the chosen face. Display scaling and reduced-motion settings continue to come from the session.

The host Plasma desktop is not modified.
