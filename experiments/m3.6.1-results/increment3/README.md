# M3.6.1 Increment 3 — Native application appearance

Assessment used a nested Black Swan session with Kate, Dolphin, Konsole, System Settings and KCalc. Host Plasma was not modified.

Captures:

- [native-dark.png](m361-apps-1280x720-defaults-shots/native-dark.png)
- [native-light.png](m361-apps-1280x720-defaults-shots/native-light.png)
- [native-breeze-dark.png](m361-apps-1280x720-defaults-shots/native-breeze-dark.png)
- [native-breeze-light.png](m361-apps-1280x720-defaults-shots/native-breeze-light.png)
- [crops](crops/)

The later `m361.py apps` accent recapture still applied the colour externally. `kdeglobals` received the new accent, but the running shell Theme stayed on the previous coral until Appearance itself applied the accent. That native-apps shot is therefore not evidence of a live accent change. Production `m36_capture` custom-accent captures did update the shell and native folders; see [../visual/1280x720/custom-accent.png](../visual/1280x720/custom-accent.png). Nested pointer clicks did not open Kate's File menu, context menu or Open dialog in the saved `kate-*-dark.png` files; those popup surfaces remain unverified. The visible menu bars, title bars and client areas were inspected.

## Observed integration

| Surface | Black Swan Dark / Light | Breeze Dark / Light |
| --- | --- | --- |
| Kate, Dolphin, System Settings, KCalc palettes | Follow the active KDE scheme | Follow Breeze |
| Title bars | Sampled Dark active title `#16191c`, Light `#fffef9` | Follow Breeze window colours |
| Widget style | Breeze controls, fields, scrollbars and selection | Breeze |
| Icons | Breeze; Dolphin folders take the accent | Breeze blue folders |
| Fonts | Session `General/font` is DM Sans; `fc-match "DM Sans"` succeeds. Generic `sans-serif` remains Noto Sans | Same session fonts |
| Konsole | Own dark profile; Light scheme does not recolour the terminal | Same limitation |
| System Settings Global Theme | Breeze | Breeze |
| Taskbar / Services chrome | Black Swan geometry remains | Black Swan geometry remains |

Konsole also printed `Failed to create stream fd: No such file or directory` for its live preview. That is recorded for Increment 5.

## Straightforward session defaults

A Plasma look-and-feel normally supplies Breeze widgets, icons and decorations. Black Swan runs without plasmashell, so a fresh session now writes those defaults only when the keys are empty:

- `kdeglobals` `KDE/widgetStyle=Breeze`
- `kdeglobals` `Icons/Theme=breeze`
- `kwinrc` `org.kde.kdecoration2` library `org.kde.breeze`, theme `Breeze`

Existing user choices are left unchanged.

## M3.7 recommendation

Keep Breeze widgets and Breeze KWin decorations as the supported native application path. They already follow Black Swan and third-party colour schemes, accents and the session fonts, with a small maintenance and memory cost, and they work without plasmashell.

Recommended later work, in order:

1. **Konsole colour schemes.** Highest remaining visual mismatch. Ship optional Black Swan Konsole schemes and document that Konsole 25.12 does not follow the system theme.
2. **KWin decoration configuration.** Stay with Breeze. Revisit border size, title alignment and inactive contrast through existing `kwinrc` keys before considering a decoration plugin.
3. **GTK integration.** Optional `kde-config-gtk-style` and `breeze-gtk-theme` already exist. Enable them only with `kded6`; do not add a resident service solely for colour matching.
4. **Independent colour-scheme distribution.** Already possible with `tools/install-color-schemes.sh`.
5. **Aurorae, custom Qt widget style, complete icon theme, Plasma Global Theme.** Defer. Each adds maintenance, upgrade risk or a plasmashell assumption without a demonstrated need. Visual fidelity of native apps is already dominated by the colour scheme, Breeze style and fonts.

Do not implement a custom widget style, decoration plugin, complete icon theme or Global Theme in M3.6.1.
