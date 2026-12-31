#!/bin/sh
# Install the bundled Black Swan fonts. This does not change kdeglobals.
#
#   tools/install-fonts.sh
#   tools/install-fonts.sh --prefix "$XDG_DATA_HOME"
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
repo=$(CDPATH= cd -- "$here/.." && pwd)
prefix="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ "${1:-}" = "--prefix" ]; then
  prefix=$2
fi
dest="$prefix/fonts"
mkdir -p "$dest"
cp "$repo"/src/platform/fonts/*.ttf "$dest/"
if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f "$dest" >/dev/null 2>&1 || true
fi
printf 'Installed bundled fonts in %s\n' "$dest"
