"""Picks today's automatic film: a random Lemo-Opuscar style (never repeated until the pool is used up), a competition
format and the countries, with a fixed random winner. Writes the brief to films/<name>/BRIEF.json and prints it.
Usage: python tools/pick_film.py            (records the pick in films/history.json)
       python tools/pick_film.py --wide     (the every-2-days widescreen long film, 1920x1080, 2-4 minutes)"""
import datetime as dt
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(HERE, "films", "history.json")

# styles that run here without an image generator, real footage/data or a GPU (see films/AUTOFILM.md)
STYLES = ("art-deco ascii-crt assembly-line-diagram backrooms bauhaus-shapes blueprint briefing-board cel-anime-80s "
          "chalkboard circuit-board colored-pencil crayon-book dark-keynote double-exposure engraving firefly-pointillism "
          "flat-space-explainer flow-field game-show gilded-illumination halftone-dossier hardcore-info hd-2d impasto "
          "ink-wash ipad-sketch iso-infographic isometric-picture-book marker-paper microgame microscope midcentury-toon "
          "neon-tubes one-bit-dither one-line oscilloscope-math paper-lantern papercut-red pen-plotter pictogram-motion "
          "pixel-rpg pop-art precise-mechanism risograph rubber-hose scifi-toon scratch-film shadow-puppet silent-film "
          "silhouette-rhythm silkscreen-poster sketchnote spreadsheet spy-titles stained-glass stick-explainer "
          "swiss-motion teardown ukiyoe urban-sketch vintage-collage watercolor whiteboard woodcut").split()
FORMATS = [
    ("bracket", 4, "a knockout bracket: two semi-finals with different challenges, then a final"),
    ("race", 6, "one race with a twist half way, the leader changes at least once"),
    ("quiz", 3, "a quiz show: three rounds of questions, a scoreboard, a final question decides"),
    ("survival", 8, "an elimination: each round half the countries are out, until one is left"),
    ("duel", 2, "a best-of-five duel between two rivals, the underdog fights back"),
    ("relay", 4, "a relay race in legs, each leg a different challenge"),
    ("talent", 5, "a talent show: each country performs one act, judges score, a surprise winner"),
    ("cookoff", 3, "a cook-off: three countries cook a national dish, the judges taste and score"),
    ("olympic", 6, "one olympic event (pick a sport) with heats and a final"),
    ("villain", 8, "countries vs a villain or a trap (a monster, a storm, a maze to escape): one by one they are caught, one escapes"),
    ("escape", 6, "an escape: countries must get out of a dangerous place (cave, volcano, ice, labyrinth) before it closes"),
]
# countries with big audiences + a few surprises (never Taiwan, Hong Kong or Macao as countries: AUTOFILM.md)
POPULAR = ["Brazil", "India", "Indonesia", "Mexico", "Philippines", "Pakistan", "Bangladesh", "Nigeria", "Egypt", "Turkey",
           "Vietnam", "Japan", "USA", "Germany", "UK", "France", "Italy", "Spain", "Colombia", "Argentina", "Saudi Arabia",
           "South Korea", "Thailand", "Poland", "Canada", "Ukraine", "Morocco", "Algeria", "Peru", "Malaysia", "Kenya",
           "Australia", "Netherlands", "China", "Iraq", "Russia"]
SURPRISE = ["Armenia", "Iceland", "Fiji", "Jamaica", "Mongolia", "Nepal", "Ghana", "Chile", "Portugal", "Greece", "Sweden",
            "Ethiopia", "Cuba", "Norway", "Uzbekistan", "Tunisia"]


def main(wide=False):
    hist = json.load(open(HIST)) if os.path.exists(HIST) else []
    today = dt.datetime.now(dt.timezone.utc).date()
    rng = random.Random(f"autofilm-{'wide-' if wide else ''}{today}")
    used = [h["style"] for h in hist]
    pool = [s for s in STYLES if s not in used[-len(STYLES) + 1:]] or STYLES
    style = rng.choice(pool)
    recent_formats = [h["format"] for h in hist[-3:]]
    fmt, n, how = rng.choice([f for f in FORMATS if f[0] not in recent_formats] or FORMATS)
    if wide:                                      # a long film has room for more countries and more rounds
        n = min(8, max(4, n + 2)) if fmt != "duel" else 2
    recent_c = {c for h in hist[-3:] for c in h["countries"]}
    pool_c = [c for c in POPULAR if c not in recent_c] or POPULAR
    countries = rng.sample(pool_c, max(1, n - 1)) + [rng.choice(SURPRISE)]
    countries = countries[:n]
    rng.shuffle(countries)
    winner = rng.choice(countries)
    name = f"auto-{today.isoformat()}-{'wide-' if wide else ''}{style}"
    brief = {"name": name, "date": today.isoformat(), "style": style, "format": fmt, "format_hint": how,
             "countries": countries, "winner": winner, "length_s": "40-55", "size": "1080x1920", "language": "English",
             "voice": "English AI narrator (Kokoro), every line speech-checked", "publish_at": f"{today.isoformat()}T16:00:00Z",
             "kind": "short"}
    if wide:
        brief.update(length_s="120-240", size="1920x1080", kind="long", publish_at=f"{today.isoformat()}T21:00:00Z",
                     format_hint=how + "; long form: 3-5 rounds/acts, a scoreboard between rounds, a comeback, a big final")
    os.makedirs(os.path.join(HERE, "films", name), exist_ok=True)
    json.dump(brief, open(os.path.join(HERE, "films", name, "BRIEF.json"), "w"), indent=1)
    hist.append({"date": today.isoformat(), "name": name, "style": style, "format": fmt, "countries": countries,
                 "kind": brief["kind"]})
    json.dump(hist, open(HIST, "w"), indent=1)
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main(wide="--wide" in sys.argv)
