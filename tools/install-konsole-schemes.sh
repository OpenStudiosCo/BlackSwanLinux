#!/bin/sh
# Install the Black Swan Konsole colour schemes. This does not change
# konsolerc or rewrite an existing profile.
#
#   tools/install-konsole-schemes.sh
#   tools/install-konsole-schemes.sh --prefix "$XDG_DATA_HOME"
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
repo=$(CDPATH= cd -- "$here/.." && pwd)
prefix="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ "${1:-}" = "--prefix" ]; then
  prefix=$2
fi
dest="$prefix/konsole"
mkdir -p "$dest"
cp "$repo"/src/platform/kde/konsole/BlackSwanDark.colorscheme \
   "$repo"/src/platform/kde/konsole/BlackSwanLight.colorscheme \
   "$repo"/src/platform/kde/konsole/BlackSwanNeon.colorscheme \
   "$dest/"
printf 'Installed BlackSwanDark, BlackSwanLight and BlackSwanNeon Konsole schemes in %s\n' "$dest"
