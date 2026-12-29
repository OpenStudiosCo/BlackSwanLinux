#!/bin/sh
# Make the Black Swan colour schemes available and select Dark unless the
# user has already chosen a scheme. Run before KWin starts.
set -eu
here=$(dirname "$0")
mkdir -p "$XDG_DATA_HOME/color-schemes" "$XDG_CONFIG_HOME"
cp "$here"/color-schemes/*.colors "$XDG_DATA_HOME/color-schemes/"

globals="$XDG_CONFIG_HOME/kdeglobals"
if [ -z "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" ] \
   && ! grep -qs '^\[Colors:Window\]' "$globals"; then
  QT_QPA_PLATFORM=offscreen plasma-apply-colorscheme "${BLACKSWAN_COLOR_SCHEME:-BlackSwanDark}" >/dev/null
fi
if [ -n "${BLACKSWAN_ICON_THEME:-}" ]; then
  kwriteconfig6 --file kdeglobals --group Icons --key Theme "$BLACKSWAN_ICON_THEME"
fi
