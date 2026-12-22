"""The daily agent: renders today's Shorts + long videos and uploads/schedules them on YouTube.

Env vars (all optional):
  SHORT_TIMES_UTC  HH:MM list, one Short per time       (default "08:00,13:00,18:00")
  LONG_TIMES_UTC   HH:MM list, one long video per time  (default "15:00,19:00"; "off" = none)
  LONG_FORMAT      "mixed" (default: every day one Olympic Games + one classic marble run), "games" (Country
                   Olympic Games, all sports, ~4 min), "factory" (all 197 countries
                   marble run, 2-3 min) or "tournament" (color race tournament)
  SHORT_FORMAT     "countries" (default): every Short is a country race, each in a different place
                   "mixed": the old rotation of 3D colour races + country races (uses STYLES)
  STYLES           styles cycled over the Shorts in "mixed" mode (default "3d,2d,2d,3d,2d")
  UPLOAD           "0" = only render, don't upload
  YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN  for uploading
"""
import datetime as dt
import json
import os
import random
import re
import sys
import traceback

import brain
import render
import cup
import factory2d
import datarace
import entrants
import thumbs
import games_long
import newyear
import marble2d
import sports2d
import render2d
import tournament

EPOCH = dt.date(2026, 1, 1)
# Shorts test: slots 2 and 3 are marble races that each change ONE thing (see marble2d.render_video), slot 1 stays normal
TEST_VARIANTS = ["motion", "quick", "villain"]
TESTS_UNTIL = dt.date(2026, 12, 28)          # the format comparison decides what stays
TEST_TITLES = {                              # motion keeps the normal titles; these two must match what is in the video
    "quick": ["12 Countries, 1 Champion {e}", "Which of 12 Countries Survives? {e}", "12 Countries Race, 11 Lose {e}"],
    "villain": ["32 Countries vs the {pit} {e}", "31 Countries Get Caught, 1 Escapes {e}", "{pit} Hunts 32 Countries {e}"],
}
WORLD_ORDER = ["stadium", "desert", "snow", "city", "forest", "volcano"]
CHARACTER_ORDER = ["jelly", "person", "duck", "car", "marble"]
CHARACTER_WORD = {"jelly": "Jelly Blobs", "person": "Runners", "duck": "Ducks", "car": "Tiny Cars", "marble": "Marbles"}

TITLES = [
    "Pick a Color! Only ONE Survives 🏁 #shorts",
    "Choose Your {who}… Who Makes It? 😱 #shorts",
    "Comment Your Color BEFORE the Race! 🏃 #shorts",
    "Which Color Wins This Race? 🤔 #shorts",
    "Pick Fast! Who Survives the Deadly Race? ⚡ #shorts",
    "Meteors vs {who} — Pick Your Survivor! ☄️ #shorts",
    "Only One Makes It Out Alive… Pick a Color! 💥 #shorts",
    "{who} vs Lightning & Traps — Pick One! ⚡ #shorts",
    "Color Survival Race #{n} — Pick Now! #shorts",
]
DESCRIPTION = """Pick a color before the race starts and comment it below! 👇
Today's track: {place}. {n_runners} {who}. Meteors, lightning, landmines, trapdoors and boulders. Only one wins.

New races every day — subscribe so you don't miss your color's revenge.

#shorts #pickacolor #colorrace #race #whowillwin #satisfying"""
PLACE_EMOJI = {"factory": "🏭", "space": "🚀", "ice": "🧊", "jungle": "🌴", "volcano": "🌋", "candy": "🍭", "sea": "🦈", "neon": "🌃", "xmas": "🎄"}
FACTORY_TITLES = [
    "Which Country Survives the {place}? {e} #shorts",
    "32 Countries Enter the {place}, Only ONE Survives! 🌍 #shorts",
    "Find Your Country! Will It Escape the {pit}? {e} #shorts",
    "Country Ball Elimination: {place} Edition 🏆 #shorts",
    "Comment Your Country BEFORE Level 1! {e} #shorts",
    "The {pit} Decides the Champion! {e} #shorts",
    "Only 1 of 32 Countries Survives 😱 #shorts",
    "Is YOUR Country Strong Enough? {e} #shorts",
    "Your Country vs the {pit} 😳 #shorts",
    "I Bet Your Country Falls Into the {pit} {e} #shorts",
    "Wait for the Final… 😱 {place} Country Race #shorts",
    "32 Countries, 1 Winner — Pick Yours Now! {e} #shorts",
    "Can Your Country Escape the {place}? {e} #shorts",
    "Nobody Expected This Country to Win 😳 #shorts",
    "Country Marble Race in the {place}! {e} #shorts",
    "Which Country Wins? Most People Guess Wrong 🤔 #shorts",
]
FACTORY_DESCRIPTION = """Which country did you pick? Comment it below! 👇
32 country balls race through the {place}. Each level only the first half gets through the gate. The rest fall into the {pit}.
Today's champion: watch till the end!

New race every day — subscribe and see if your country survives tomorrow.

#shorts #countryballs #countries #marblerace #flags #whowillwin"""
LONG_FACTORY_TITLES = ["197 Countries Race to 1 Winner 🌍", "Your Country vs 196 Others 🌍", "197 Countries vs the {pit} 🌍"]
LONG_FACTORY_DESCRIPTION = """ALL {n} countries of the world race through the {place}. Every level the slowest third falls into the {pit}.
Find your country and comment how far it got! 👇

Chapters:
{chapters}

New place every day — subscribe and see if your country becomes champion!

#countries #countryballs #marblerace #flags #elimination #whowillwin"""
# ---- DATA RACES (real World Bank data): long videos in the rotation, a Short every 2nd day
DATA_ORDER = ["population", "gdp", "military", "gdp_pc", "urban", "life", "internet"]
DATA_LONG_TITLES = ["{s} by Country, {y0}-{y1} 📊", "Who Leads {s}? {y0} to {y1} 📊", "{s} Ranking {y0}-{y1} 🌍"]
DATA_SHORT_TITLES = ["{w} Is #1 in {s} ({y1}) 📊", "{s}: #1 Since {y0}? 📊", "Who Is #1 in {s}? ({y1}) 📊"]
DATA_DESCRIPTION = """📊 {t}, {y0}–{y1}: watch the countries race up and down the ranking, year by year.
Data: World Bank Open Data (CC BY 4.0); a missing year keeps the country's last known value.

#1 in {y1}: {w}
Top 10 in {y1}:
{top}

{chapters}

Where is YOUR country? Comment its rank 👇

#countries #data #ranking #statistics #worldbank"""
DATA_TAGS = ["countries ranking", "data visualization", "bar chart race", "world bank", "countries comparison",
             "statistics", "flags"]


# ---- YOUR RACE: viewers who comment their country race with their name on the ball (last Short of the day)
YOUR_TITLES = ["I Put YOUR Names in the Race 🏁", "{n} Viewers Raced. Who Won? 🏁", "Your Name, Your Country, 1 Winner 🏁"]
YOUR_DESCRIPTION = """🏁 YOUR RACE — every ball carries the name of a viewer who commented their country!
Winner: {winner} 🏆

Today's racers:
{names}

Want YOUR name on a ball? Comment your country under any video 👇 and race in the next one!

#countryballs #marblerace #countries #yourrace #shorts"""
YOUR_TAGS = ["your names", "viewers race", "countryballs", "marble race", "countries", "comment your country", "shorts"]


def valid_chapters(text):
    """YouTube's chapter rules (yt-chapters): first at 0:00, at least 3, each at least 10 s. Too-close entries are
    merged into the one before; if fewer than 3 are left, no chapters are written (YouTube would ignore them)."""
    rows = []
    for line in (text or "").splitlines():
        m = re.match(r"^(\d+):(\d{2}) (.+)$", line.strip())
        if m:
            rows.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3)))
    if not rows:
        return ""
    rows[0] = (0, rows[0][1])
    keep = [rows[0]]
    for t, name in rows[1:]:
        if t - keep[-1][0] >= 10:
            keep.append((t, name))
    if len(keep) < 3:
        return ""
    return "\n".join(f"{t // 60}:{t % 60:02d} {n}" for t, n in keep)


def long_thumb(fmt, meta, seed, video_path):
    """A clickable, different-every-time thumbnail for a long video (falls back to the renderer's own one)."""
    try:
        code_of = {c[2]: c[0] for c in factory2d.COUNTRIES}
        codes = [code_of[n] for n in meta.get("countries", []) if n in code_of]
        rng = random.Random(seed)
        video_path = video_path or os.path.join("out", f"long_{seed}.mp4")
        if fmt != "newyear":
            popular = [c for c in codes if c in factory2d.POPULAR]
            rng.shuffle(popular)
            codes = popular + [c for c in codes if c not in popular]
        kind = {"games": "games", "factory": "classic", "data": "data", "newyear": "newyear"}[fmt]
        if kind == "data":
            top = meta.get("top_codes") or []
            return thumbs.make("data", video_path[:-4] + "_thumb.jpg", seed, top, mystery=top[1:3])
        return thumbs.make(kind, video_path[:-4] + "_thumb.jpg", seed, codes or sorted(factory2d.POPULAR))
    except Exception as e:  # noqa: BLE001
        print("thumbnail designer failed, using the default:", str(e)[:150])
        return meta.get("thumbnail")


def factory2d_code(name):
    return next((c[0] for c in factory2d.COUNTRIES if c[2] == name), None)


# ---- New Year specials (Dec 26-31): one Short a day from a different angle, the long video on Dec 30
NY_SHORTS = {(12, 26): "first", (12, 27): "Europe", (12, 28): "Asia", (12, 29): "Americas", (12, 30): "Africa",
             (12, 31): "all"}
NY_LONG_DAY = (12, 30)
NY_TITLES = {
    "first": ["Which Country Hits 2027 First? 🎆", "The First 34 Countries in 2027 🎆"],
    "Europe": ["Europe's 50 Countries Enter 2027 🎆", "Who in Europe Hits 2027 First? 🎆"],
    "Asia": ["Asia's First Country in 2027 🎆", "58 Countries in Asia Enter 2027 🎆"],
    "Americas": ["The Americas Enter 2027 🎆", "Who in the Americas Hits 2027 Last? 🎆"],
    "Africa": ["Africa's 54 Countries Enter 2027 🎆", "Who in Africa Hits 2027 First? 🎆"],
    "all": ["197 Countries Enter 2027 🎆", "Your Country's Midnight in 2027 🎆"],
    "last": ["Which Country Hits 2027 Last? 🎆"],
}
NY_LONG_TITLES = ["2027 Midnight in Every Country 🎆", "Which Country Hits 2027 First? 🎆"]
NY_DESCRIPTION = """🎆 Midnight sweeps around the planet — which country celebrates the New Year first, and which last?
Every time zone gets its 00:00, and the countries collect in the "Already in 2027" club.
Times are for each country's capital city on 31 December (summer time included), so countries with several
time zones are shown with their capital's time.

{chapters}

Where do YOU celebrate? Comment your country 👇  Happy New Year! 🥂

#newyear #newyear2027 #happynewyear #countries #timezones #countryballs"""
NY_TAGS = ["new year 2027", "happy new year", "new year around the world", "time zones", "countries", "countryballs",
           "which country celebrates new year first", "fireworks"]
GAMES_TITLES = ["Country Olympics: 7 Sports, 1 Champion", "32 Countries, 7 Sports: Who Wins Gold?", "Country Olympics: {n} Countries, 7 Sports"]
GAMES_DESCRIPTION = """🏅 The COUNTRY OLYMPIC GAMES: {n} countries compete in {k} sports — penalty shootout, sumo, bowling, ski jump,
marble run, basketball and football. Gold, silver and bronze in every event, and one Olympic Champion at the end.
Find your country and comment how many medals it won! 👇

Chapters:
{chapters}

Final medal table (top 10):
{table}

New Olympic Games every day — subscribe and follow your country!

#olympics #countryballs #countries #sports #flags #whowillwin"""
GAMES_TAGS = ["country olympics", "olympic games", "countryballs", "countries", "sports", "flags", "penalty shootout",
              "sumo", "bowling", "ski jump", "basketball", "football", "who will win"]
LONG_FACTORY_TAGS = ["all countries", "countries race", "country balls", "flags", "marble race", "elimination", "who will win"]
FACTORY_TAGS = ["countries", "country balls", "flags", "marble race", "elimination", "who will win", "shorts", "satisfying"]
TAGS = ["pick a color", "color race", "who will win", "survival race", "shorts", "satisfying", "race simulation", "choose your color"]
LONG_TAGS = ["color race tournament", "pick a color", "who will win", "marble race", "race simulation", "tournament", "satisfying"]


def at_time(today, hhmm, now):
    """RFC3339 publish time, or None (publish immediately) if it's already too close/past."""
    h, m = map(int, hhmm.split(":"))
    when = dt.datetime.combine(today, dt.time(h, m), tzinfo=dt.timezone.utc)
    return when.strftime("%Y-%m-%dT%H:%M:%SZ") if when > now + dt.timedelta(minutes=20) else None


def one_a_day(today, videos):
    """ONE good video a day (the owner's choice, Dec 22 2026): what this run makes as (short times, long times, reason).
    Escape days (every 2nd day) belong to the long escape video, which is made separately (escape-film workflow); the
    days between get one Short. A day that already has a video (published or scheduled) gets nothing more."""
    if any(str(v.get("published", "")).startswith(today.isoformat()) and v.get("video_id") for v in videos):
        return [], [], "a video is already planned for today"
    if (today.month, today.day) == NY_LONG_DAY:
        return [], ["14:00"], "New Year long video"
    if (today - EPOCH).days % 2 == 1:
        return [], [], "escape video day"
    return ["13:00"], [], "Short day"


def main():
    now = dt.datetime.now(dt.timezone.utc)
    today = now.date()
    day = (today - EPOCH).days
    times = [t.strip() for t in os.environ.get("SHORT_TIMES_UTC", "08:00,13:00,18:00").split(",") if t.strip()]
    long_raw = os.environ.get("LONG_TIMES_UTC", os.environ.get("LONG_TIME_UTC", "15:00,19:00")).strip()
    long_times = [] if long_raw == "off" else [t.strip() for t in long_raw.split(",") if t.strip()]
    long_format = os.environ.get("LONG_FORMAT", "mixed")
    short_format = os.environ.get("SHORT_FORMAT", "countries")
    world_cup = os.environ.get("WORLD_CUP", "1") != "0"
    # "marble" (default): Algodoo-style scrolling marble run; "factory": the old flag-factory machine
    short_engine = marble2d if os.environ.get("SHORT_STYLE", "marble") == "marble" else factory2d
    long_engine = marble2d if os.environ.get("LONG_STYLE", "marble") == "marble" else factory2d           # Shorts are rounds of the weekly Country World Cup
    styles = [x.strip() for x in os.environ.get("STYLES", "3d,2d,2d,3d,2d").split(",") if x.strip()]
    if short_format == "countries":
        styles = ["2d"]
    do_upload = os.environ.get("UPLOAD", "1") != "0" and bool(os.environ.get("YT_REFRESH_TOKEN"))
    out_dir = os.path.join("out", today.isoformat())
    os.makedirs(out_dir, exist_ok=True)
    max_3d = int(os.environ.get("MAX_3D", "2"))                        # 3D takes ~20 min each to render
    videos, state = brain.load_videos(), brain.load_state()
    # a delayed scheduled run must not redo a day that is already done (manual runs always go ahead)
    auto = os.environ.get("GITHUB_EVENT_NAME") == "schedule" or os.environ.get("AUTO_RUN")
    if auto and state.get("last_daily") == today.isoformat():
        print(f"== {today} already done earlier today - skipping this scheduled run")
        return
    one = os.environ.get("ONE_A_DAY", "1") != "0"
    if one:
        times, long_times, why = one_a_day(today, videos)
        world_cup = False                                   # the cup needs several rounds a day
        print(f"== one video a day: {why}")
        if not times and not long_times:
            state["last_daily"] = today.isoformat()
            brain.save_state(state)
            return
    print(f"== {today}: {len(times)} shorts + {len(long_times)} long videos ({long_format}), upload={do_upload}, "
          f"memory={len(videos)} videos")
    log, failed = [], 0
    n3d = 0
    # variety: a different place for every video today, no recent champion wins again, no repeated machine layout
    cutoff = (now - dt.timedelta(days=14)).isoformat()
    recent_winners = {v.get("winner") for v in videos if v.get("format") == "factory" and str(v.get("published", "")) >= cutoff}
    used_places, used_paths, day_winners = [], [], set()
    place_order = factory2d.THEME_NAMES

    def next_place(k, rng):
        default = place_order[(day * 7 + k) % len(place_order)]
        free = [p for p in place_order if p not in used_places] or list(place_order)
        if default not in free:
            default = free[0]
        place = brain.choose(videos, "world", place_order, default, rng, allowed=free)
        used_places.append(place)
        return place

    recent_titles = {v.get("title") for v in videos[-40:]}

    def fresh_title(templates, fmt, rng):
        """A title that was not used recently (YouTube holds back near-duplicate uploads)."""
        opts = [t.format(**fmt) for t in templates]
        rng.shuffle(opts)
        title = next((t for t in opts if t not in recent_titles), opts[0])
        recent_titles.add(title)
        return title

    def fresh_seed(base, n, layout, lo, hi, mx, cup_plan=None, engine=factory2d, variant="control"):
        avoid = set() if cup_plan and cup_plan["final"] else recent_winners | day_winners
        fseed, m = engine.pick_seed(base, n, layout, lo, hi, mx, avoid_winners=avoid,
                                       avoid_paths=used_paths, cup=cup_plan,
                                       **({"variant": variant} if variant != "control" else {}))
        day_winners.add(m["winner"])
        used_paths.append(m["paths"])
        return fseed
    # Google's quota review (Nov 2026) cut the upload cost from 1,600 units to 1
    upload_units = int(os.environ.get("UPLOAD_UNITS", "1"))
    starter = False     # YouTube refuses comments on scheduled videos: engage.py posts it once the video is public

    def remember(entry, kind, extra):
        if entry.get("video_id"):
            rec = {"video_id": entry["video_id"], "kind": kind, "title": entry.get("title"),
                   "published": entry["publish_at"] if entry["publish_at"] != "now" else now.isoformat(), **extra}
            videos.append(rec)
            brain.spend(state, upload_units)
            if upload_units < 100 and extra.get("format") == "factory":
                try:
                    from upload import add_to_playlist
                    add_to_playlist(entry["video_id"], "Country Marble Races 🌍 Shorts" if kind != "long"
                                    else "Every Country in the World 🌍 Full Races", state)
                    rec["playlist"] = True
                    brain.spend(state, 100)
                except Exception as e:  # noqa: BLE001
                    print("   (playlist skipped:", str(e)[:120], ")")
            if starter:
                try:
                    from upload import post_comment
                    post_comment(entry["video_id"], "Which country did you pick? 👇 Comment it before level 1 ends!"
                                 if extra.get("format") == "factory" else
                                 "Which color did you pick? 👇 Comment it before the race ends!")
                    brain.spend(state, 50)
                except Exception as e:
                    print("starter comment failed:", str(e)[:150])

    def publish(path, title, desc, tags, publish_at, thumb=None):
        if not do_upload:
            return {}
        from upload import set_thumbnail, upload
        vid = upload(path, title, desc, tags, publish_at)
        res = {"video_id": vid, "url": f"https://youtube.com/watch?v={vid}"}
        if thumb:
            try:
                set_thumbnail(vid, thumb)
            except Exception as e:                       # custom thumbnails need a phone-verified channel
                res["thumbnail_error"] = str(e)[:200]
        return res

    jobs = []           # rendered videos waiting for upload: (priority, entry, upload args, kind, memory extra)

    # ---- render the Shorts
    for i, hhmm in enumerate(times):
        try:
            seed = int(today.strftime("%Y%m%d")) * 10 + i
            cp = season = None
            race_no = day * len(times) + i + 1
            ny = NY_SHORTS.get((today.month, today.day))
            picked = entrants.take(state) if i == len(times) - 1 and not (one and ny) else []
            if len(picked) >= 3:                              # YOUR RACE: viewers who commented their country
                labels = {e["cc"]: e["name"] for e in picked}
                fill = [c for c in sorted(factory2d.POPULAR) if c not in labels]
                random.Random(seed).shuffle(fill)
                size = 16 if len(labels) <= 10 else 32                 # few viewers: a smaller field, better odds
                roster = list(labels) + fill[:max(0, size - len(labels))]
                yr = {"roster": roster, "banner": "YOUR RACE · YOUR NAMES", "no_table": True, "final": False}
                print(f"-- short {i + 1}/{len(times)}: YOUR RACE with {len(labels)} viewers", flush=True)
                marble2d.LABELS.clear()
                marble2d.LABELS.update(labels)
                place = next_place(i, rng := random.Random(seed))
                fseed = fresh_seed(seed, len(roster), "portrait", 20, 42, 10, yr, marble2d)
                path, meta = marble2d.render_video(fseed, out_dir, len(roster), "portrait", name=f"yourrace_{seed}", theme=place,
                                                   cup=yr)
                marble2d.LABELS.clear()
                win_cc = factory2d_code(meta["winner"])
                who = f"@{labels[win_cc]}" if win_cc in labels else meta["winner"].title()
                title = fresh_title(YOUR_TITLES, {"n": len(labels)}, random.Random(seed))
                desc = YOUR_DESCRIPTION.format(
                    names="\n".join(f"{cup.flag(e['cc'])} @{e['name']} — {cup.nice(e['cc'])}" for e in picked), winner=who)
                entrants.mark_raced(state, picked)
                entry = {"kind": "short", "title": title, "description": desc,
                         "publish_at": at_time(today, hhmm, now) or "now", **meta}
                jobs.append((1 + i, entry, (path, title, desc, YOUR_TAGS, at_time(today, hhmm, now), None), "short",
                             {"style": "yourrace", "world": place, "winner": meta["winner"], "format": "factory",
                              "eliminated": meta["eliminated"], "runners": meta["runners"]}))
                continue
            data_day = day % 4 == 2 and not ny if one else day % 2 == 1
            if i == 0 and data_day and os.environ.get("DATA_SHORTS", "1") != "0":   # data race Short every 2nd day
                key = DATA_ORDER[(day // 2) % len(DATA_ORDER)]
                print(f"-- short {i + 1}/{len(times)}: data race ({key})", flush=True)
                path, meta = datarace.render_video(seed, out_dir, layout="portrait", indicator=key, name=f"data_short_{seed}")
                fmt = dict(t=datarace.INDICATORS[key]["title"].title(), s=datarace.INDICATORS[key]["short"],
                           y0=meta["y0"], y1=meta["y1"], w=meta["winner"])
                title = fresh_title(DATA_SHORT_TITLES, fmt, random.Random(seed))
                desc = DATA_DESCRIPTION.format(chapters=meta["chapters"],
                                               top="\n".join(f"{k + 1}. {c}" for k, c in enumerate(meta["top"])), **fmt)
                entry = {"kind": "short", "title": title, "description": desc,
                         "publish_at": at_time(today, hhmm, now) or "now", **meta}
                jobs.append((1 + i, entry, (path, title, desc, DATA_TAGS + ["shorts"], at_time(today, hhmm, now), None),
                             "short", {"style": "data", "world": "data", "winner": meta["winner"], "format": "factory"}))
                continue
            if ny and i == min(1, len(times) - 1):            # New Year special replaces this Short
                print(f"-- short {i + 1}/{len(times)}: New Year special ({ny})", flush=True)
                path, meta = newyear.render_video(seed, out_dir, layout="portrait", variant=ny, name=f"newyear_{seed}")
                title = fresh_title(NY_TITLES[ny], {}, random.Random(seed))
                desc = NY_DESCRIPTION.format(chapters=meta["chapters"])
                entry = {"kind": "short", "title": title, "description": desc,
                         "publish_at": at_time(today, hhmm, now) or "now", **meta}
                jobs.append((1 + i, entry, (path, title, desc, NY_TAGS, at_time(today, hhmm, now), None), "short",
                             {"style": "newyear", "world": "newyear", "winner": meta["winner"], "format": "factory"}))
                continue
            rng = random.Random(seed)
            slot = day * len(times) + i
            # default = rotation (exploring); brain.choose = learned from analytics (exploiting what gets views)
            style = brain.choose(videos, "style", ["3d", "2d"], styles[(day + i) % len(styles)], rng,
                                 allowed=["2d"] if short_format == "countries" or n3d >= max_3d else None)
            world = brain.choose(videos, "world", WORLD_ORDER, WORLD_ORDER[slot % len(WORLD_ORDER)], rng)
            character = brain.choose(videos, "character", CHARACTER_ORDER, CHARACTER_ORDER[slot % len(CHARACTER_ORDER)], rng)
            who = CHARACTER_WORD[character]
            camera = None
            if style != "2d":
                print(f"-- short {i + 1}/{len(times)}: {style} {world} {character}", flush=True)
            else:
                print(f"-- short {i + 1}/{len(times)}: country race", flush=True)
            if style == "2d":                                       # 2D = the country race (Flag Factory)
                world = next_place(i, rng)
                if (today.month, today.day) in [(12, d) for d in range(21, 26)]:
                    world = "xmas"                                  # Christmas Cup week: the Christmas Village
                character, who = "flags", "Countries"
                print(f"   -> country race in: {world}", flush=True)
                season = cup.season(state, today) if world_cup else None
                cp = cup.plan(season, today, i, len(times)) if season else None
                eng = short_engine
                variant = "control"
                if (cp and not cp["final"] and i in (1, 2) and today <= TESTS_UNTIL
                        and os.environ.get("TEST_SHORTS", "1") != "0"):
                    variant = TEST_VARIANTS[(day + i) % len(TEST_VARIANTS)]
                    cp = dict(cp, sport="marble")
                    print(f"   -> test version: {variant}", flush=True)
                sport = (cp or {}).get("sport")
                if sport == "marble":
                    eng = marble2d
                elif sport:
                    eng = sports2d.engine(sport)            # Olympics event: penalties / sumo / bowling
                if cp and cp["final"]:
                    print(f"   -> FINAL: {', '.join(cp['roster'])}", flush=True)
                    fseed = fresh_seed(seed, len(cp["roster"]), "portrait", 10, 34, 12, cp, eng)
                else:
                    if cp:
                        print(f"   -> season {season['no']}, round {cp['round']}" + (f": {sport}" if sport else ""), flush=True)
                    lo, hi, mx = (22, 42, 99) if isinstance(eng, sports2d.engine) else \
                                 (28, 40, 10) if eng is marble2d else (24, 34, 10)
                    if variant == "quick":
                        lo, hi = 15, 25
                    fseed = fresh_seed(seed, 32, "portrait", lo, hi, mx, cp, eng, variant)  # pre-tested, fresh winner
                path, meta = eng.render_video(fseed, out_dir, 32, "portrait", name=f"factory_short_{seed}",
                                              theme=world, cup=cp,
                                              **({"variant": variant} if variant != "control" else {}))
            else:
                camera = brain.choose(videos, "camera", ["behind", "cinematic"], "behind" if n3d % 2 == 0 else "cinematic", rng)
                n3d += 1
                path, meta = render.render_video(seed, out_dir, world=world, character=character, camera=camera)
            if style == "2d" and cp:
                fmt = cup.title_fmt(season, cp, meta["place"], PLACE_EMOJI.get(world, "🌍"), today)
                if meta.get("headline"):                     # a duel that is really in this video
                    fmt.update(l1=cup.nice(meta["headline"][0]), l2=cup.nice(meta["headline"][1]))
                if variant in TEST_TITLES:
                    fmt["pit"] = meta["pit"].title()
                title = fresh_title(TEST_TITLES.get(variant) or cup.templates(season, cp, today), fmt, random.Random(seed))
                desc = cup.description(season, cp, meta)
                tags = (["country olympics", "olympics", meta.get("sport", "marble run")] if cup.olympics(season) else
                        ["country world cup", "world cup"]) + ["countryballs"] + FACTORY_TAGS + [meta["place"].lower()]
                cup.apply(season, cp, meta)
                meta["cup"] = {"season": season["no"], "round": cp.get("round"), "final": cp["final"],
                               "mode": season.get("mode", "cup"), "sport": sport}
            elif style == "2d":
                fmt = dict(place=meta["place"], pit=meta["pit"].title(), e=PLACE_EMOJI.get(world, "🌍"))
                title = fresh_title(FACTORY_TITLES, fmt, random.Random(seed))
                desc, tags = FACTORY_DESCRIPTION.format(**fmt), FACTORY_TAGS + [meta["place"].lower()]
            else:
                title = random.Random(seed).choice(TITLES).format(n=race_no, who=who)
                desc, tags = DESCRIPTION.format(n_runners=len(meta["runners"]), place=world.upper(), who=who), TAGS
            entry = {"kind": "short", "race": race_no, "title": title, "description": desc,
                     "publish_at": at_time(today, hhmm, now) or "now", **meta}
            jobs.append((1 + i, entry, (path, title, desc, tags, at_time(today, hhmm, now), None), "short",
                         {"style": style, "world": world, "character": character, **({"camera": camera} if camera else {}),
                          "winner": meta["winner"], "eliminated": meta["eliminated"], "runners": meta["runners"],
                          **({"format": "factory", "variant": variant} if style == "2d" else {}),
                          **({"cup": meta["cup"]} if meta.get("cup") else {})}))
        except Exception as e:
            failed += 1
            traceback.print_exc()
            log.append({"kind": "short", "slot": hhmm, "error": str(e)[:300]})

    # ---- render the long videos (2-3 min): ALL countries in the Flag Factory
    for j, lt in enumerate(long_times):
        try:
            lseed = int(today.strftime("%Y%m%d")) * 10 + 5 + j
            if (today.month, today.day) == NY_LONG_DAY and j == 0:  # New Year around the world (all countries)
                print("-- long video: New Year around the world", flush=True)
                path, meta = newyear.render_video(lseed, out_dir, layout="landscape", variant="all", name=f"newyear_long_{lseed}")
                title = fresh_title(NY_LONG_TITLES, {}, random.Random(lseed))
                desc = NY_DESCRIPTION.format(chapters=valid_chapters(meta["chapters"]))
                entry = {"kind": "long", "title": title, "description": desc, "publish_at": at_time(today, lt, now) or "now",
                         **meta}
                meta["thumbnail"] = long_thumb("newyear", meta, lseed, path)
                jobs.append((0 + j * 0.1, entry, (path, title, desc, NY_TAGS, at_time(today, lt, now), meta.get("thumbnail")),
                             "long", {"format": "factory", "style": "newyear-long", "world": "newyear", "winner": meta["winner"]}))
                continue
            fmt_j = long_format
            if long_format == "mixed":          # Olympic Games, classic all-countries marble run and data races in turn
                fmt_j = ["games", "factory", "data"][(day * 2 + j) % 3]
            print(f"-- long video {j + 1}/{len(long_times)}: {fmt_j}", flush=True)
            if fmt_j == "data":
                key = DATA_ORDER[(day * 2 + j) % len(DATA_ORDER)]
                print(f"   -> data race: {key}", flush=True)
                path, meta = datarace.render_video(lseed, out_dir, layout="landscape", indicator=key, name=f"data_long_{lseed}")
                fmt = dict(t=datarace.INDICATORS[key]["title"].title(), s=datarace.INDICATORS[key]["short"],
                           y0=meta["y0"], y1=meta["y1"], w=meta["winner"])
                title = fresh_title(DATA_LONG_TITLES, fmt, random.Random(lseed))
                desc = DATA_DESCRIPTION.format(chapters=valid_chapters(meta["chapters"]),
                                               top="\n".join(f"{k + 1}. {c}" for k, c in enumerate(meta["top"])), **fmt)
                tags = DATA_TAGS + [fmt["s"].lower()]
                extra = {"format": "factory", "style": "data-long", "world": "data", "winner": meta["winner"],
                         "eliminated": [], "runners": []}
            elif fmt_j == "games":
                import cup as cup_mod
                print("   -> Country Olympic Games (all sports)", flush=True)
                path, meta = games_long.render_video(lseed, out_dir, name=f"games_long_{lseed}")
                names = {c[2]: c[0] for c in factory2d.COUNTRIES}
                fmt = dict(n=len(meta["countries"]), k=len(meta["events"]))
                title = fresh_title(GAMES_TITLES, fmt, random.Random(lseed))
                table = "\n".join(f"{k + 1}. {cup_mod.flag(c)} {cup_mod.nice(c)} — 🥇{m[0]} 🥈{m[1]} 🥉{m[2]}"
                                   for k, (c, m) in enumerate(meta["medals"].items()))
                desc = GAMES_DESCRIPTION.format(chapters=valid_chapters(meta["chapters"]), table=table, **fmt)
                tags = GAMES_TAGS
                extra = {"format": "factory", "style": "games-long", "world": "olympics", "winner": meta["winner"],
                         "eliminated": [], "runners": meta["runners"]}
            elif fmt_j == "tournament":
                character = brain.best(videos, "character", CHARACTER_ORDER, CHARACTER_ORDER[day % len(CHARACTER_ORDER)])
                path, meta = tournament.make_tournament(lseed, out_dir, character, start_world=(day + j) % len(WORLD_ORDER),
                                                        race_no=day * len(long_times) + j + 1)
                extra = {"character": character, "champion": meta["champion"], "entrants": meta["entrants"], "winner": meta["champion"]}
                title, desc, tags = meta["title"], meta["description"], LONG_TAGS
            else:
                place = next_place(5 + j, random.Random(lseed))
                print(f"   -> all countries in: {place}", flush=True)
                lay = "landscape"                                                   # long videos: widescreen
                fseed = fresh_seed(lseed, 999, lay, 120, 180, 20, None, long_engine)   # pre-tested: 2-3 min
                path, meta = long_engine.render_video(fseed, out_dir, 999, lay, name=f"factory_long_{lseed}", theme=place)
                n_c = len(meta["countries"])
                fmt = dict(n=n_c, place=meta["place"], pit=meta["pit"].title(), e=PLACE_EMOJI.get(place, "🌍"))
                title = fresh_title(LONG_FACTORY_TITLES, fmt, random.Random(lseed))
                desc = LONG_FACTORY_DESCRIPTION.format(chapters=valid_chapters(meta["chapters"]), **fmt)
                tags = LONG_FACTORY_TAGS + [meta["place"].lower()]
                extra = {"format": "factory", "style": "marble-long" if long_engine is marble2d else "factory-long", "world": place, "winner": meta["winner"],
                         "eliminated": meta["eliminated"], "runners": meta["runners"]}
            if fmt_j in ("games", "factory", "data"):
                meta["thumbnail"] = long_thumb(fmt_j, meta, lseed, path)
            entry = {"kind": "long", "title": title, "description": desc, "publish_at": at_time(today, lt, now) or "now", **meta}
            jobs.append((0 + j * 0.1, entry, (path, title, desc, tags, at_time(today, lt, now), meta.get("thumbnail")), "long", extra))
        except Exception as e:
            failed += 1
            traceback.print_exc()
            log.append({"kind": "long", "slot": lt, "error": str(e)[:300]})

    # ---- YouTube's daily quota resets at midnight Pacific time. If the previous run already uploaded during
    # this Pacific day (e.g. it ran late), wait for the reset instead of hitting the quota after 2-3 uploads.
    if do_upload and jobs and upload_units >= 100 and state.get("uploads_done_pt") == brain.pt_today():
        nxt = dt.datetime.combine(dt.datetime.now(brain.PT).date() + dt.timedelta(days=1), dt.time(0, 3), tzinfo=brain.PT)
        wait = (nxt - dt.datetime.now(dt.timezone.utc)).total_seconds()
        if 0 < wait < 5 * 3600:
            print(f"== today's quota was already used by the previous run - waiting {wait / 60:.0f} min for the "
                  f"Pacific-midnight reset before uploading", flush=True)
            import time
            time.sleep(wait)

    # ---- upload: most valuable first (tournament, then Shorts in order); stop at YouTube's daily upload limit
    limit_hit, pending = False, []
    for _, entry, args, kind, extra in sorted(jobs, key=lambda j: j[0]):
        if limit_hit:
            entry["status"] = "NOT UPLOADED (daily upload limit) - upload by hand from the run's Artifacts"
            pending.append(entry)
        else:
            try:
                entry.update(publish(*args))
                remember(entry, kind, extra)
                if kind == "long" and entry.get("video_id") and not entry.get("thumbnail_error"):
                    brain.spend(state, 50)
            except Exception as e:
                if any(k in str(e) for k in ("uploadLimitExceeded", "exceeded the number of videos", "quotaExceeded")):
                    limit_hit = True
                    print("!! YouTube says this channel reached its upload limit for now - the rest are kept for manual upload")
                    print("   YouTube said:", str(e)[:300])
                    entry["status"] = "NOT UPLOADED (daily upload limit) - upload by hand from the run's Artifacts"
                    pending.append(entry)
                else:
                    failed += 1
                    traceback.print_exc()
                    entry["error"] = str(e)[:300]
        print(json.dumps({k: v for k, v in entry.items() if k not in ("description", "colors")}, indent=2, ensure_ascii=False), flush=True)
        log.append(entry)
    if pending:
        print("\n== Upload these by hand in YouTube Studio (files are in this run's Artifacts):")
        for e in pending:
            print(f"   {os.path.basename(e['file'])}  ->  title: {e['title']}  (publish at {e['publish_at']})")

    if do_upload:
        state["uploads_done_pt"] = brain.pt_today()
        if any(e.get("video_id") for e in log) or limit_hit:
            state["last_daily"] = today.isoformat()
    brain.save_videos(videos)
    brain.save_state(state)
    with open(os.path.join(out_dir, "log.json"), "w") as fh:
        json.dump(log, fh, indent=2, ensure_ascii=False)
    if failed:
        print(f"!! {failed} video(s) failed — see errors above")
        sys.exit(1)


if __name__ == "__main__":
    main()
