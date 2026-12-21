#!/bin/sh
# One command: THE PAPER RIVER CUP (Flow-field Wind Lines style, vertical 1080x1920, 30 fps)
#   LIB=<path to the lemo-opuscar library> sh films/auto-2026-12-21-flow-field/build.sh
# Needs ffmpeg 7+ on PATH for mux.sh.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the lemo-opuscar library folder"; exit 1; }
cd "$LIB"
.venv/bin/python "$HERE/tools/world.py"                       # field solve + boat trajectories -> data/world.js
.venv/bin/python core/tts/tts.py "$HERE/voices/lines.json" "$HERE/voices"
WHISPER_MODEL=small.en .venv/bin/python core/tts/asr_check.py "$HERE/voices/lines.json" "$HERE/voices" --lang en
.venv/bin/python "$HERE/tools/timeline.py"                    # narration starts -> data/timeline.js, cues.json
.venv/bin/python core/render/srt.py "$HERE/cues.json" "$HERE/subtitles_en.srt"
node core/render/events.mjs "$HERE" --size 1080x1920
.venv/bin/python "$HERE/mix.py"
node core/render/video.mjs "$HERE" --fps 30 --size 1080x1920 --workers 4 --out "$HERE/out/video.mp4"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/auto-2026-12-21-flow-field.mp4" 30 1
