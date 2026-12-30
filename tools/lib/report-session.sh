#!/bin/sh
# Started by KWin so the runner learns the XWayland display it allocated.
out="$XDG_RUNTIME_DIR/session.env"
printf 'WAYLAND_DISPLAY=%s\nDISPLAY=%s\nXAUTHORITY=%s\n' "$WAYLAND_DISPLAY" "$DISPLAY" "${XAUTHORITY:-}" > "$out.tmp"
mv "$out.tmp" "$out"
exec sleep infinity
