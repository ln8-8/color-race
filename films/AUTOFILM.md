# Automatic film (Short film on even days, widescreen film on odd days) — instructions for the Claude session that makes it

You are making today's film for the channel (country competitions for YouTube Shorts) with the Lemo-Opuscar
library, with no human watching. Work alone: do not ask questions; decide, and say what you decided in the PR.
Films/country-cup/ is a finished example of the whole flow (index.html, mix.py, build.sh, youtube.json).

## 0. Setup (each session starts fresh)
- Repository: this repo (ln8-8/color-race). Branch from origin/main.
- Library: `git clone --depth 1 https://github.com/lemomo-ai/lemo-opuscar ~/lemo-opuscar` (or use the installed
  plugin's `setup.sh`), then from it: `sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice`.
- ffmpeg 7+ (the machine has 6): `python3 -m pip install --target ~/ffpkg imageio-ffmpeg`, then put a folder on
  PATH with `ffmpeg` -> `~/ffpkg/imageio_ffmpeg/binaries/ffmpeg-linux-*` and `ffprobe` -> the system ffprobe, for mux.sh.
- Fonts: download the OFL fonts the style names from raw.githubusercontent.com/google/fonts/main/ofl/<family>/ into the
  film's `fonts/` (keep `OFL.txt`).
- Speech check: Whisper small.en downloads from Hugging Face (allowed in this environment).

## 1. Pick
`python tools/pick_film.py` picks the style, the format, the countries and the winner, and writes
`films/<name>/BRIEF.json`. Use exactly those. Read the library's `AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md` and
`styles/<style>/STYLE.md` before anything else.

## 2. Make it (the library's workflow, skill mode, project folder = films/<name>/)
- Vertical 1080x1920 (pass `--size 1080x1920` to every render tool), 40-55 s, the frame rate STYLE.md sets (else 30).
- A hook in the first 2 seconds; one clear winner (BRIEF.json); the last seconds ask viewers to comment which country
  should play next. English narration (Kokoro, a voice that fits the style), short lines, every line passes
  `core/tts/asr_check.py`. Subtitles in the style's own type, above y=1650 (the Shorts UI covers the bottom).
- TREATMENT.md first, then style frames checked against STYLE.md, then voice -> events -> mix (synthesized music and
  foley in the style's sound palette) -> video -> mux (-14 LUFS).
- Mascots or figures for countries are original: body colour + a simple flag patch + a name tag. No real people, team
  kits, federation logos, trophies of real tournaments, or national stereotypes. Taiwan, Hong Kong and Macao never
  appear as countries; no maps with borders.
- Review once (contact sheet every ~2 s, 0.2 s strips of the key moments, blackdetect), fix what you find in one round.
- Deliver in films/<name>/: `<name>.mp4`, `poster.jpg`, `subtitles_en.srt`, `TREATMENT.md`, `CREDITS`, `build.sh`,
  the source, and `.gitignore` with `out/` and `voices/*.wav`. Keep the mp4 under 40 MB.

## 2b. Hook and title (youtube-agent-skill tools, tools/ytskill/)
- Write five on-screen/spoken hooks for the first second, score them with
  `python3 tools/ytskill/hookscore.py hooks.txt`, use the best (aim for 55+, "WORKABLE"): say "your country", a real
  number, stakes. Never invent a statistic.
- Write ten titles, lint them with `python3 tools/ytskill/title.py titles.txt`, use the best (90+): under ~40
  characters, a country name or a number, no "#shorts", at most two ALL-CAPS words.

## 3. Post
- Write `films/<name>/youtube.json` like films/country-cup/youtube.json: a punchy title with the countries and
  `#shorts`, a short description that asks for comments, tags, `publish_at` from BRIEF.json (if that time is less than an hour
  away, use 11:30 UTC; if that is too close too, use 16:30 UTC; never later than 16:30 and never next to another film).
- Commit (also films/history.json), push a branch, open a PR, squash-merge it, then start the upload:
  `gh api -X POST repos/ln8-8/color-race/actions/workflows/upload-film.yml/dispatches -f ref=main -f "inputs[film]=<name>"`
  and check that the run ends with "uploaded ... (scheduled ...)".

## Widescreen long film (every 2 days)
When the task says "widescreen", run `python tools/pick_film.py --wide` instead and follow everything above with
these changes:
- Landscape 1920x1080 (`--size 1920x1080` for every render tool), 2-4 minutes (BRIEF.json `length_s`).
- Structure for watch time: a 5-second cold open that shows the stakes and the countries, then 3-5 rounds/acts with a
  scoreboard or bracket between them, at least one comeback or upset, a big final, the champion, and an end screen
  (last 15 s) that asks viewers to comment the next countries and to subscribe. Change scene or angle at least every
  6-8 seconds; keep the narrator's lines short.
- Subtitles anywhere above the bottom 10% of the frame (no Shorts UI here).
- Chapters: write 4-6 chapters (first at 0:00, each at least 10 s) into the description.
- Thumbnail: `thumb.jpg`, 1280x720, under 2 MB: the winner and two rivals big, 2-4 huge words (e.g. "WHO ESCAPES?"),
  high contrast, readable on a phone. Put `"thumbnail": "thumb.jpg"` and `"kind": "long"` in youtube.json.
- Title: no `#shorts`; lint it with tools/ytskill/title.py (90+), under ~60 characters.
- Keep the mp4 under 90 MB (GitHub refuses files over 100 MB; git-lfs is not used): crf 23-26, raise it if needed.
- `publish_at` from BRIEF.json (10:30 UTC, between the Shorts at 08:00 and 13:00).

## 4. If something fails
Fix and retry inside the time you have. If the film cannot be finished (a style that won't render here, a tool that
keeps failing), pick the next style with `python tools/pick_film.py` again (it records the failed one too) and make
that one. Never post a broken or half-finished film; if nothing works, stop without posting and leave a short note in
the PR description of a draft PR.
