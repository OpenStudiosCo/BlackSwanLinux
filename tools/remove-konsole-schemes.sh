#!/bin/sh
# Remove the Black Swan Konsole colour schemes installed by
# tools/install-konsole-schemes.sh. Profiles are left unchanged.
#
#   tools/remove-konsole-schemes.sh
#   tools/remove-konsole-schemes.sh --prefix "$XDG_DATA_HOME"
set -eu
prefix="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ "${1:-}" = "--prefix" ]; then
  prefix=$2
fi
dest="$prefix/konsole"
rm -f "$dest/BlackSwanDark.colorscheme" "$dest/BlackSwanLight.colorscheme"
printf 'Removed Black Swan Konsole schemes from %s\n' "$dest"
