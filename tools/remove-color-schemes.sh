#!/bin/sh
# Remove the Black Swan colour schemes installed by
# tools/install-color-schemes.sh. kdeglobals is left unchanged.
#
#   tools/remove-color-schemes.sh
#   tools/remove-color-schemes.sh --prefix "$XDG_DATA_HOME"
set -eu
prefix="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ "${1:-}" = "--prefix" ]; then
  prefix=$2
fi
dest="$prefix/color-schemes"
rm -f "$dest/BlackSwanDark.colors" "$dest/BlackSwanLight.colors"
printf 'Removed BlackSwanDark and BlackSwanLight from %s\n' "$dest"
