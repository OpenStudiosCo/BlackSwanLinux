#!/bin/sh
# Register the shell and install the flight effect before KWin starts.
set -eu
sh "$BLACKSWAN_REPO/src/shell/setup.sh"
mkdir -p "$XDG_DATA_HOME/kwin/effects"
cp -r "$BLACKSWAN_REPO/src/platform/kwin/effects/blackswan-flight" "$XDG_DATA_HOME/kwin/effects/"
sh "$BLACKSWAN_REPO/src/platform/kde/theme/setup.sh"
