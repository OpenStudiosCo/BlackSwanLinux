#!/bin/sh
# Install the Black Swan colour schemes into a colour-scheme directory.
# This does not change kdeglobals or apply a scheme.
#
#   tools/install-color-schemes.sh
#   tools/install-color-schemes.sh --prefix "$XDG_DATA_HOME"
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
repo=$(CDPATH= cd -- "$here/.." && pwd)
prefix="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ "${1:-}" = "--prefix" ]; then
  prefix=$2
fi
dest="$prefix/color-schemes"
mkdir -p "$dest"
cp "$repo"/src/platform/kde/theme/color-schemes/BlackSwanDark.colors \
   "$repo"/src/platform/kde/theme/color-schemes/BlackSwanLight.colors \
   "$repo"/src/platform/kde/theme/color-schemes/BlackSwanNeon.colors \
   "$dest/"
printf 'Installed BlackSwanDark, BlackSwanLight and BlackSwanNeon in %s\n' "$dest"
