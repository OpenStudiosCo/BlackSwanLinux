#!/bin/sh
# Remove the bundled Black Swan fonts installed by tools/install-fonts.sh.
# kdeglobals is left unchanged.
#
#   tools/remove-fonts.sh
#   tools/remove-fonts.sh --prefix "$XDG_DATA_HOME"
set -eu
prefix="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ "${1:-}" = "--prefix" ]; then
  prefix=$2
fi
dest="$prefix/fonts"
rm -f "$dest/DMSans.ttf" "$dest/BodoniModa-Italic.ttf" "$dest/DMMono-Regular.ttf"
if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f "$dest" >/dev/null 2>&1 || true
fi
printf 'Removed bundled fonts from %s\n' "$dest"
