#!/bin/sh
# Register the shell's desktop entry before KWin starts, as KWin 6.6 and 6.7
# only grant the privileged interfaces to executables declared this way.
set -eu
mkdir -p "$XDG_DATA_HOME/applications"
sed "s|@EXEC@|$BLACKSWAN_REPO/build/custom-shell/blackswan-shell|" \
  "$BLACKSWAN_REPO/experiments/custom-shell/com.openstudiosco.blackswan.shell.desktop" \
  > "$XDG_DATA_HOME/applications/com.openstudiosco.blackswan.shell.desktop"
