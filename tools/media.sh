#!/bin/sh
# Start a real MPRIS player (VLC) looping a locally generated silent tone.
# Silent output avoids disturbing the host while keeping playback controls real.
dir="${XDG_RUNTIME_DIR:-/tmp}/blackswan-media"
mkdir -p "$dir"
tone="$dir/tone.wav"
[ -f "$tone" ] || ffmpeg -loglevel error -f lavfi -i "sine=frequency=440:duration=120" -y "$tone"
exec vlc --no-one-instance --no-qt-privacy-ask --no-metadata-network-access \
  --loop --aout=adummy --control dbus "$tone" "$tone"
