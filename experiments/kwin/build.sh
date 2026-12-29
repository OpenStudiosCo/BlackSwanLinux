#!/bin/sh
# Build the KWin test harness and the standalone shell launcher into build/.
set -eu
here=$(dirname "$(readlink -f "$0")")
repo=$(dirname "$(dirname "$here")")
if [ "${1:-}" != shell ]; then
  "$repo/experiments/shared/build.py" harness
fi
"$repo/experiments/shared/build.py" shell
echo "$repo/build"
