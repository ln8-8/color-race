#!/bin/sh
# One command: THE KNOCKOUT MACHINE (Exploded Teardown style, vertical 1080x1920, 24 fps)
#   LIB=<path to the lemo-opuscar library> sh films/auto-2026-12-22-teardown/build.sh
# Needs ffmpeg 7+ on PATH for mux.sh. Without a GPU: LEMO_ANGLE=swiftshader (slow).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}; export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the lemo-opuscar library folder"; exit 1; }
NAME=auto-2026-12-22-teardown; PY="$LIB/.venv/bin/python"; S="--size 1080x1920"
cd "$LIB"
[ -f core/assets/polyhaven/photo_studio_loft_hall_2k.hdr ] || sh tools/fetch.sh hdri
"$PY" core/tts/tts.py "$HERE/voices/lines.json" "$HERE/voices"
WHISPER_MODEL=small.en "$PY" core/tts/asr_check.py "$HERE/voices/lines.json" "$HERE/voices" --lang en
"$PY" "$HERE/tools/sim.py"            # marble simulation -> data/sim.json
"$PY" "$HERE/tools/timeline.py"       # cues.json
"$PY" core/render/srt.py "$HERE/cues.json" "$HERE/subtitles_en.srt"
node core/render/readcheck.mjs "$HERE" $S --step 0.08 --q nogl=1
node core/render/events.mjs "$HERE" $S
"$PY" "$HERE/mix.py"
node core/render/video.mjs "$HERE" --fps 24 $S --workers 4 --out "$HERE/out/video.mp4"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/$NAME.mp4" 24 1
