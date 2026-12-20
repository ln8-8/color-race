#!/bin/sh
# One command: COUNTRY CUP (Rhythm Game Show style, vertical 1080x1920, 30 fps)
#   LIB=<path to the lemo-opuscar library> sh films/country-cup/build.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the lemo-opuscar library folder"; exit 1; }
cd "$LIB"
.venv/bin/python core/tts/tts.py "$HERE/voices/lines.json" "$HERE/voices"
.venv/bin/python core/tts/asr_check.py "$HERE/voices/lines.json" "$HERE/voices" --lang en
node core/render/events.mjs "$HERE" --size 1080x1920
.venv/bin/python "$HERE/mix.py"
node core/render/video.mjs "$HERE" --fps 30 --size 1080x1920 --workers 4 --out "$HERE/out/video.mp4"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/country-cup.mp4" 30
