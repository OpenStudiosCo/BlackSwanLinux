#!/bin/sh
# Build the Black Swan Enlightenment preview module into build/enlightenment.
set -eu
here=$(dirname "$(readlink -f "$0")")
repo=$(dirname "$(dirname "$here")")
out="$repo/build/enlightenment"
arch=$(pkg-config --variable=module_arch enlightenment)
mkdir -p "$out/blackswan/$arch"

# e_comp_object_iconic_preview_add exists from 0.28.0.
define=""
headers=$(pkg-config --variable=includedir enlightenment)/enlightenment
if grep -q e_comp_object_iconic_preview_add "$headers/e_comp_object.h"; then
  define="-DBLACKSWAN_ICONIC_PREVIEW"
fi

# HAVE_CONFIG_H loads enlightenment/config.h, which fixes the E_Client layout
# (E_RELEASE_BUILD, HAVE_WAYLAND). Without it the module reads the wrong fields.
# shellcheck disable=SC2046
${CC:-cc} -O2 -g -Wall -Wextra -Wno-unused-parameter -fPIC -shared -DHAVE_CONFIG_H=1 $define \
  $(pkg-config --cflags enlightenment) "$here/blackswan.c" -o "$out/blackswan/$arch/module.so"
cp "$here/module.desktop" "$out/blackswan/module.desktop"
echo "$out/blackswan"
