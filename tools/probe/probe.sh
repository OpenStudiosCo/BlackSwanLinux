#!/bin/sh
# probe.sh [--x11] [--id N] [--static] [--maximize] [--minimize-after S] [--quit-after S]
#          [--pulse MS] [--second|--second-animated] [--resize-after S WxH]
# Output is merged onto stdout. Event lines are JSON objects.
dir=$(dirname "$(readlink -f "$0")")
if [ "$1" = "--x11" ]; then
  shift
  QT_QPA_PLATFORM=xcb
  export QT_QPA_PLATFORM
elif [ -z "${QT_QPA_PLATFORM:-}" ] && [ -n "${WAYLAND_DISPLAY:-}" ]; then
  QT_QPA_PLATFORM=wayland
  export QT_QPA_PLATFORM
fi

runner=""
for candidate in qml6 /usr/lib/qt6/bin/qml /usr/lib/qt-6/bin/qml /usr/libexec/qt6/qml qml; do
  if command -v "$candidate" >/dev/null 2>&1; then
    runner=$candidate
    break
  fi
done
[ -n "$runner" ] || { echo "probe: Qt 6 QML runtime not found" >&2; exit 127; }

QT_FORCE_STDERR_LOGGING=1 QT_MESSAGE_PATTERN='%{message}'
if command -v stdbuf >/dev/null 2>&1; then
  exec stdbuf -oL -eL "$runner" "$dir/Probe.qml" -- "$@" 2>&1
fi
exec "$runner" "$dir/Probe.qml" -- "$@" 2>&1
