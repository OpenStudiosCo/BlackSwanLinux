#!/bin/sh
# Make the Black Swan colour schemes available and select Dark unless the
# user has already chosen a scheme. Run before KWin starts.
set -eu
here=$(dirname "$0")
mkdir -p "$XDG_DATA_HOME/color-schemes" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME/fonts"
cp "$here"/color-schemes/*.colors "$XDG_DATA_HOME/color-schemes/"
if [ -n "${BLACKSWAN_REPO:-}" ] && [ -d "$BLACKSWAN_REPO/src/platform/fonts" ]; then
  cp "$BLACKSWAN_REPO"/src/platform/fonts/*.ttf "$XDG_DATA_HOME/fonts/"
elif [ -d /usr/share/blackswan/fonts ]; then
  cp /usr/share/blackswan/fonts/*.ttf "$XDG_DATA_HOME/fonts/"
fi
if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f "$XDG_DATA_HOME/fonts" >/dev/null 2>&1 || true
fi

globals="$XDG_CONFIG_HOME/kdeglobals"
if [ -z "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" ] \
   && ! grep -qs '^\[Colors:Window\]' "$globals"; then
  QT_QPA_PLATFORM=offscreen plasma-apply-colorscheme "${BLACKSWAN_COLOR_SCHEME:-BlackSwanDark}" >/dev/null
fi
font=$(kreadconfig6 --file kdeglobals --group General --key font)
fixed=$(kreadconfig6 --file kdeglobals --group General --key fixed)
stamp="$XDG_CONFIG_HOME/blackswan/fonts-defaulted"
fresh=0
if [ ! -f "$XDG_CONFIG_HOME/blackswan/desktop.toml" ] && [ ! -f "$stamp" ]; then
  fresh=1
fi
if [ -z "$font" ] || { [ "$fresh" = 1 ] && printf '%s' "$font" | grep -q '^Noto Sans'; }; then
  kwriteconfig6 --file kdeglobals --group General --key font "DM Sans,10,-1,5,50,0,0,0,0,0"
fi
if [ -z "$fixed" ] || { [ "$fresh" = 1 ] && printf '%s' "$fixed" | grep -Eq '^(Noto Sans Mono|Hack|DejaVu Sans Mono)'; }; then
  kwriteconfig6 --file kdeglobals --group General --key fixed "DM Mono,10,-1,5,50,0,0,0,0,0"
fi
mkdir -p "$XDG_CONFIG_HOME/blackswan"
touch "$stamp"
if [ -n "${BLACKSWAN_ICON_THEME:-}" ]; then
  kwriteconfig6 --file kdeglobals --group Icons --key Theme "$BLACKSWAN_ICON_THEME"
elif [ -z "$(kreadconfig6 --file kdeglobals --group Icons --key Theme)" ]; then
  kwriteconfig6 --file kdeglobals --group Icons --key Theme breeze
fi
if [ -z "$(kreadconfig6 --file kdeglobals --group KDE --key widgetStyle)" ]; then
  kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle Breeze
fi
if [ -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)" ]; then
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
fi
if [ -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize)" ]; then
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize Tiny
fi
if [ -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft)" ]; then
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft MSE
fi
if [ -z "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight)" ]; then
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight HIAX
fi

mkdir -p "$XDG_DATA_HOME/konsole"
if [ -n "${BLACKSWAN_REPO:-}" ] && [ -d "$BLACKSWAN_REPO/src/platform/kde/konsole" ]; then
  cp "$BLACKSWAN_REPO"/src/platform/kde/konsole/*.colorscheme "$XDG_DATA_HOME/konsole/"
fi
# Select a matching Konsole scheme for a fresh profile, and refresh the
# Black Swan profile when the user is still using it. Personal profiles stay.
scheme=BlackSwanDark
current=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)
case "${BLACKSWAN_COLOR_SCHEME:-$current}" in
  *Light*) scheme=BlackSwanLight ;;
  *Neon*) scheme=BlackSwanNeon ;;
esac
profile=$(kreadconfig6 --file konsolerc --group "Desktop Entry" --key DefaultProfile)
if [ ! -f "$XDG_CONFIG_HOME/konsolerc" ] || [ "$profile" = "BlackSwan.profile" ]; then
  mkdir -p "$XDG_DATA_HOME/konsole"
  current_scheme=""
  if [ -f "$XDG_DATA_HOME/konsole/BlackSwan.profile" ]; then
    current_scheme=$(sed -n 's/^ColorScheme=//p' "$XDG_DATA_HOME/konsole/BlackSwan.profile" | head -1)
  fi
  if [ -z "$current_scheme" ] || [ "$current_scheme" = "BlackSwanDark" ] || [ "$current_scheme" = "BlackSwanLight" ] || [ "$current_scheme" = "BlackSwanNeon" ]; then
    cat > "$XDG_DATA_HOME/konsole/BlackSwan.profile" <<EOF
[Appearance]
ColorScheme=$scheme
Font=DM Mono,10,-1,5,50,0,0,0,0,0

[General]
Name=BlackSwan
Parent=FALLBACK/
EOF
  fi
  if [ ! -f "$XDG_CONFIG_HOME/konsolerc" ]; then
    kwriteconfig6 --file konsolerc --group "Desktop Entry" --key DefaultProfile BlackSwan.profile
  fi
fi

# One-shot GTK appearance does not need a resident kded module.
mkdir -p "$XDG_CONFIG_HOME/gtk-3.0" "$XDG_CONFIG_HOME/gtk-4.0"
if [ ! -f "$XDG_CONFIG_HOME/gtk-3.0/settings.ini" ]; then
  cat > "$XDG_CONFIG_HOME/gtk-3.0/settings.ini" <<EOF
[Settings]
gtk-theme-name=Breeze
gtk-icon-theme-name=breeze
gtk-font-name=DM Sans 10
EOF
fi
if [ ! -f "$XDG_CONFIG_HOME/gtk-4.0/settings.ini" ]; then
  cat > "$XDG_CONFIG_HOME/gtk-4.0/settings.ini" <<EOF
[Settings]
gtk-theme-name=Breeze
gtk-icon-theme-name=breeze
gtk-font-name=DM Sans 10
EOF
fi
