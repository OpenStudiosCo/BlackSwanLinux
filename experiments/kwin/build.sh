#!/bin/sh
# Build the KWin test harness and the standalone shell launcher into build/.
set -eu
here=$(dirname "$(readlink -f "$0")")
repo=$(dirname "$(dirname "$here")")
build() {
  cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release >/dev/null
  cmake --build "$2" --parallel >/dev/null
}
if [ "${1:-}" != shell ]; then
  build "$here/harness" "$repo/build/kwin-harness"
fi
build "$repo/experiments/custom-shell" "$repo/build/custom-shell"
echo "$repo/build"
