#!/bin/sh
# Build the M3.1 compositor-native probes into build/kwin-native.
set -eu
here=$(dirname "$(readlink -f "$0")")
repo=$(dirname "$(dirname "$here")")
out="$repo/build/kwin-native"
inside=/home/repo
build() {
  cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release >/dev/null
  cmake --build "$2" --parallel >/dev/null
}
build "$here/harness" "$out/harness"
build "$here/draw" "$out/draw"
for variant in native-qml native-qml-test; do
  harness=""
  [ "$variant" = native-qml-test ] && harness="file://$inside/build/kwin-native/harness/NativeHarness.qml"
  sed -e "s|@BLACKSWAN@|file://$inside/experiments/kwin/qml/BlackSwan|" \
      -e "s|@NATIVE@|file://$inside/experiments/kwin-native/qml|" \
      -e "s|@HARNESS@|$harness|" \
      "$here/native-qml.qml.in" > "$out/$variant.qml"
done
echo "$out"
