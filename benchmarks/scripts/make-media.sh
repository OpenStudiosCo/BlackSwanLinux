#!/bin/sh
# Generate deterministic synthetic benchmark videos with FFmpeg.
#
# The rendered frames are identical on every run. Multithreaded encoding can vary
# slightly; BLACKSWAN_MEDIA_THREADS=1 makes the encoded output reproducible.
#
#   make-media.sh [OUTDIR] [PRESET...]
#
# Without presets every supported preset is generated. Existing files are kept.
# Each clip shows a fast camera pan over fine detail, a high-contrast block
# sweeping across the frame, a frame counter and timecode, and a marker that flashes with a short tone
# once per second. A companion latency clip alternates black and white every 0.5 s.
set -eu

here=$(dirname "$(readlink -f "$0")")
repo=$(dirname "$(dirname "$here")")
out=$(readlink -m "${1:-$repo/build/media}")
[ $# -gt 0 ] && shift
presets=${*:-h264-720p30 h264-1080p30 h264-1080p60 hevc-2160p60 vp9-1080p30 av1-1080p30}
duration=${BLACKSWAN_MEDIA_SECONDS:-10}
threads=${BLACKSWAN_MEDIA_THREADS:-8}
export SVT_LOG=1
mkdir -p "$out"
command -v ffmpeg >/dev/null || { echo "unsupported media: ffmpeg is not installed" >&2; exit 3; }
trap 'rm -f "$out"/.*.png "$out"/*.part.mkv' EXIT

font=""
for f in /usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf /usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf; do
  [ -f "$f" ] && { font=$f; break; }
done
if [ -z "$font" ] && command -v fc-match >/dev/null; then
  font=$(fc-match -f '%{file}' monospace)
fi
[ -f "$font" ] || { echo "make-media: no font for drawtext" >&2; exit 2; }

have_encoder() { ffmpeg -hide_banner -encoders 2>/dev/null | grep -q " $1 "; }

for preset in $presets; do
  case $preset in
    h264-720p30)  size=1280x720  fps=30 codec=h264 ;;
    h264-1080p30) size=1920x1080 fps=30 codec=h264 ;;
    h264-1080p60) size=1920x1080 fps=60 codec=h264 ;;
    hevc-2160p60) size=3840x2160 fps=60 codec=hevc ;;
    vp9-1080p30)  size=1920x1080 fps=30 codec=vp9 ;;
    av1-1080p30)  size=1920x1080 fps=30 codec=av1 ;;
    *) echo "make-media: unknown preset $preset" >&2; exit 2 ;;
  esac
  w=${size%x*}; h=${size#*x}
  rate=$((w * h * fps / 12000))
  case $codec in
    h264) enc=libx264;  opts="-preset veryfast -b:v ${rate}k -maxrate ${rate}k -bufsize $((rate*2))k -threads $threads" ;;
    hevc) enc=libx265;  opts="-preset ultrafast -b:v ${rate}k -maxrate ${rate}k -bufsize $((rate*2))k -x265-params log-level=error:pools=$threads$([ "$threads" = 1 ] && echo :frame-threads=1)" ;;
    vp9)  enc=libvpx-vp9; opts="-deadline realtime -cpu-used 8 -row-mt 1 -threads $threads -b:v ${rate}k" ;;
    av1)  enc=libsvtav1; opts="-preset 10 -b:v ${rate}k -svtav1-params lp=$threads"
          have_encoder libsvtav1 || { enc=libaom-av1; opts="-cpu-used 8 -usage realtime -row-mt 1 -threads $threads -b:v ${rate}k"; } ;;
  esac
  if ! have_encoder "$enc"; then
    echo "unsupported $preset: ffmpeg has no $enc encoder" >&2
    continue
  fi
  target="$out/$preset.mkv"
  if [ ! -f "$target" ]; then
    still="$out/.$preset-still.png"
    ffmpeg -hide_banner -loglevel error -y -f lavfi -i "mandelbrot=size=960x540:end_scale=0.1"       -vf "scale=$((w / 2)):$((h / 2)):flags=neighbor,drawgrid=w=8:h=8:t=1:c=black@0.5,format=rgb24" -frames:v 1 "$still"
    graph="testsrc2=size=$((w * 5 / 4 / 2 * 2))x$((h * 5 / 4 / 2 * 2)):rate=$fps:duration=$duration[base];
movie=$still,format=yuv420p,loop=loop=-1:size=1,fps=$fps,trim=duration=$duration[detail];
[base][detail]overlay=x='(W-w)/2*(1+sin(t*1.3))':y='(H-h)/2*(1+cos(t*1.7))':eval=frame:shortest=1,crop=$w:$h:x='(iw-ow)/2*(1+sin(t*2.7))':y='(ih-oh)/2*(1+cos(t*1.9))'[mix];
color=c=black:size=$((w / 6))x$((h / 3)):rate=$fps:duration=$duration,drawbox=x=0:y=0:w=iw/2:h=ih:color=white:t=fill[block];
[mix][block]overlay=x='(W-w)/2*(1+sin(t*4))':y='(H-h)/2*(1+cos(t*3))':eval=frame,
drawtext=fontfile=$font:text='frame %{frame_num}  %{pts\\:hms}':fontsize=$((h / 12)):fontcolor=white:box=1:boxcolor=black@0.85:boxborderw=$((h / 60)):x=(w-tw)/2:y=h-th-$((h / 12)),
drawbox=x=$((w / 20)):y=$((h / 20)):w=$((h / 5)):h=$((h / 5)):color=white:t=fill:enable='lt(mod(n,$fps),$((fps / 10)))',
drawbox=x=$((w / 20)):y=$((h / 20)):w=$((h / 5)):h=$((h / 5)):color=black:t=fill:enable='gte(mod(n,$fps),$((fps / 10)))',
scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:range=tv:color_primaries=bt709:color_trc=bt709[v];
aevalsrc='0.02*sin(2*PI*220*t)+if(lt(mod(t,1),0.1),0.5*sin(2*PI*1000*t),0)':s=48000:d=$duration[a]"
    # shellcheck disable=SC2086
    if ! ffmpeg -hide_banner -loglevel error -y -filter_complex "$graph" -map '[v]' -map '[a]' \
      -c:v "$enc" $opts -g "$fps" -r "$fps" -pix_fmt yuv420p -colorspace bt709 -color_range tv -color_primaries bt709 -color_trc bt709 \
      -c:a aac -b:a 128k -fflags +bitexact -flags:v +bitexact -flags:a +bitexact -t "$duration" "$target.part.mkv"; then
      echo "unsupported $preset: $enc encoding failed" >&2
      rm -f "$still" "$target.part.mkv"
      continue
    fi
    mv "$target.part.mkv" "$target"
    rm -f "$still"
  fi
  latency="$out/$preset-latency.mkv"
  if [ ! -f "$latency" ]; then
    # shellcheck disable=SC2086
    ffmpeg -hide_banner -loglevel error -y -f lavfi \
      -i "color=c=black:size=$size:rate=$fps:duration=$duration,drawbox=c=white:t=fill:enable='gte(mod(n,$fps),$((fps / 2)))',scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:range=tv:color_primaries=bt709:color_trc=bt709" \
      -f lavfi -i "aevalsrc='if(gte(mod(t\,1)\,0.5)\,0.05*sin(2*PI*440*t)\,0)':s=48000:d=$duration" \
      -c:v "$enc" $opts -g "$fps" -pix_fmt yuv420p -colorspace bt709 -color_range tv -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 96k \
      -fflags +bitexact -flags:v +bitexact "$latency.part.mkv"
    mv "$latency.part.mkv" "$latency"
  fi
  echo "$target"
done
