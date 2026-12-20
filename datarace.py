"""DATA RACES — animated bar-chart races of countries over the years, with real World Bank data.

  long  (landscape 1920x1080): ~2.5 min, every year from the first data year to the latest
  Short (portrait 1080x1920): ~45 s, the same race faster

Data: World Bank Open Data (api.worldbank.org, CC BY 4.0). Downloaded at render time and cached in data/wb/<code>.json
(the cache is used when the download fails). Only real countries are used (no regions / income groups); a country's
value is carried forward over a missing year, and it enters the race from its first data year.
"""
import json
import math
import os
import random
import subprocess
import urllib.request
import wave

import numpy as np
from PIL import Image, ImageDraw

import factory2d as F
from countries import COUNTRIES
from cup import nice

FPS = F.FPS
OL = (18, 18, 26)
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data", "wb")

INDICATORS = {
    "population": dict(code="SP.POP.TOTL", title="MOST POPULATED COUNTRIES", unit="people", short="Population"),
    "gdp": dict(code="NY.GDP.MKTP.CD", title="BIGGEST ECONOMIES (GDP)", unit="usd", short="GDP"),
    "gdp_pc": dict(code="NY.GDP.PCAP.CD", title="RICHEST COUNTRIES PER PERSON", unit="usd", short="GDP per person"),
    "life": dict(code="SP.DYN.LE00.IN", title="LONGEST LIFE EXPECTANCY", unit="years", short="Life expectancy"),
    "military": dict(code="MS.MIL.XPND.CD", title="BIGGEST MILITARY BUDGETS", unit="usd", short="Military spending"),
    "internet": dict(code="IT.NET.USER.ZS", title="MOST PEOPLE ONLINE (%)", unit="pct", short="Internet users %"),
    "urban": dict(code="SP.URB.TOTL", title="MOST PEOPLE IN CITIES", unit="people", short="Urban population"),
}
CODES = {c[0] for c in COUNTRIES}


def fetch(key):
    """{iso2: {year: value}} for our countries, from the API (or the cache)."""
    code = INDICATORS[key]["code"]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, code + ".json")
    try:
        url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=1960:2030"
        with urllib.request.urlopen(url, timeout=60) as r:
            rows = json.load(r)[1] or []
        data = {}
        for row in rows:
            cc = (row.get("country") or {}).get("id")
            if cc in CODES and row.get("value") is not None:
                data.setdefault(cc, {})[int(row["date"])] = float(row["value"])
        if len(data) > 50:
            with open(path, "w") as fh:
                json.dump(data, fh)
            return data
    except Exception as e:  # noqa: BLE001
        print("World Bank download failed, using the cache:", str(e)[:120])
    with open(path) as fh:
        return {cc: {int(y): v for y, v in d.items()} for cc, d in json.load(fh).items()}


def fmt(v, unit):
    if unit == "pct":
        return f"{v:.1f}%"
    if unit == "years":
        return f"{v:.1f} yrs"
    pre = "$" if unit == "usd" else ""
    for div, s in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= div:
            return f"{pre}{v / div:.2f}{s}" if v / div < 100 else f"{pre}{v / div:.1f}{s}"
    return f"{pre}{v:.0f}"


def series(data):
    """Per-year values with gaps carried forward; years from the first with 20+ countries to the latest with 80+."""
    years = sorted({y for d in data.values() for y in d})
    count = {y: sum(1 for d in data.values() if y in d) for y in years}
    y0 = next(y for y in years if count[y] >= 20)
    y1 = max(y for y in years if count[y] >= 80)
    table = {}
    for cc, d in data.items():
        last, row = None, {}
        for y in range(y0, y1 + 1):
            if y in d:
                last = d[y]
            if last is not None:
                row[y] = last
        if row:
            table[cc] = row
    return y0, y1, table


def render_video(seed, out_dir, n_start=0, layout="landscape", preview=False, render=True, name=None, theme=None,
                 cup=None, indicator="population"):
    land = layout == "landscape"
    W, H = (1920, 1080) if land else (1080, 1920)
    ind = INDICATORS[indicator]
    y0, y1, table = series(fetch(indicator))
    per_year = (2.0 if land else 0.6) * (60 / max(20, y1 - y0))      # about the same length for short and long data
    top = 12 if land else 10
    intro, outro = 3.5, (9.0 if land else 5.0)
    run = per_year * (y1 - y0)
    total = intro + run + outro
    final = sorted(table, key=lambda c: -table[c][y1])
    first_rank = sorted([c for c in table if y0 in table[c]], key=lambda c: -table[c][y0])
    chapters = [(0.0, "Start")]
    for dec in range((y0 // 10 + 1) * 10, y1 + 1, 10):
        chapters.append((intro + (dec - y0) * per_year, f"{dec}s"))
    chapters.append((intro + run, f"Final ranking {y1}"))
    meta = {"seed": seed, "style": "datarace", "indicator": indicator, "world": "data", "place": ind["short"], "pit": "",
            "paths": [["data", indicator]], "character": "flags", "layout": layout, "countries": [], "runners": [],
            "winner": nice(final[0]), "top": [nice(c) for c in final[:10]], "top_codes": final[:10],
            "first_leader": nice(first_rank[0]),
            "y0": y0, "y1": y1, "eliminated": [], "levels": 1, "level_run_seconds": [], "duration_s": round(total, 1),
            "chapters": "\n".join(f"{int(t_ // 60)}:{int(t_ % 60):02d} {n_}" for t_, n_ in chapters)}
    if not render:
        return None, meta
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, name or f"datarace_{indicator}_{seed}")
    silent, wav, mp4 = stem + "_v.mp4", stem + ".wav", stem + ".mp4"
    balls = F.Balls()
    rng = random.Random(seed)
    palette = {}
    for cc in table:                                     # a stable colour per country
        r = random.Random(cc)
        palette[cc] = tuple(int(60 + 170 * r.random()) for _ in range(3))
    bg = Image.new("RGB", (W, H))
    d0 = ImageDraw.Draw(bg)
    for y in range(0, H, 4):
        d0.rectangle([0, y, W, y + 4], fill=F._mix((22, 26, 48), (10, 12, 24), y / H))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    events = []
    x0 = 300 if land else 230                             # bars start here
    bar_area = (W - x0 - (260 if land else 200))
    y_top = 230 if land else 330
    row_h = ((H - y_top - 120) / top) if land else ((H - y_top - 420) / top)
    pos = {}                                             # smoothed row position per country
    last_leader = None

    def frame_values(yf):
        ya, yb = int(math.floor(yf)), min(y1, int(math.floor(yf)) + 1)
        u = yf - ya
        vals = {}
        for cc, row in table.items():
            a, b = row.get(ya), row.get(yb)
            if a is None and b is None:
                continue
            a = b if a is None else a
            b = a if b is None else b
            vals[cc] = a + (b - a) * u
        return vals

    for f in range(int(total * FPS)):
        t = f / FPS
        yf = y0 + min(run, max(0.0, t - intro)) / per_year
        vals = frame_values(min(yf, y1))
        order = sorted(vals, key=lambda c: -vals[c])
        shown = order[:top + 1]
        vmax = max(vals[order[0]], 1e-9)
        img = bg.copy()
        d = ImageDraw.Draw(img)
        # title
        F.text_c(d, (W / 2, 60 if land else 90), ind["title"], 66 if land else 64, (255, 220, 50), stroke=6, max_w=W - 80)
        F.text_c(d, (W / 2, 125 if land else 165), f"{y0} – {y1}  ·  real data: World Bank", 32 if land else 34,
                 (200, 204, 224), stroke=0)
        for k, cc in enumerate(shown):
            target = k
            p = pos.get(cc, top + 1)
            p += (target - p) * 0.18
            pos[cc] = p
            if p > top - 0.5:
                continue
            yy = y_top + p * row_h
            w = max(8, bar_area * vals[cc] / vmax)
            col = palette[cc]
            d.rounded_rectangle([x0, yy + 6, x0 + w, yy + row_h - 6], 12, fill=col)
            d.rounded_rectangle([x0, yy + 6, x0 + w, yy + (row_h - 12) * 0.45], 12, fill=F._mix(col, (255, 255, 255), 0.2))
            spr = balls.sprite(cc, row_h * 0.42)
            img.paste(spr, (int(x0 + w - spr.width / 2), int(yy + row_h / 2 - spr.height / 2)), spr)
            F.text_c(d, (x0 - 20, yy + row_h / 2), nice(cc)[:16], 34 if land else 30, (255, 255, 255), stroke=0,
                     anchor="rm", max_w=x0 - 30)
            F.text_c(d, (x0 + w + row_h * 0.5 + 12, yy + row_h / 2), fmt(vals[cc], ind["unit"]), 32 if land else 30,
                     (230, 232, 245), stroke=0, anchor="lm")
        # the year, big
        yr = int(min(yf, y1))
        F.text_c(d, (W - 220, H - 130) if land else (W / 2, H - 300), str(yr), 170 if land else 200, (255, 255, 255),
                 stroke=0)
        leader = order[0]
        if leader != last_leader and t > intro + 0.5:
            events.append((t, "win", 0))
            if last_leader is not None:
                F.text_c(d, (W / 2, H - 70) if land else (W / 2, H - 160), f"NEW #1: {nice(leader).upper()}!", 54,
                         (90, 240, 120), stroke=6)
        last_leader = leader
        if t < intro:
            F.text_c(d, (W / 2, H * 0.55), "FIND YOUR COUNTRY!", 110 * min(1, t / 0.3), (255, 220, 50), stroke=10,
                     max_w=W - 80)
            if f == 0:
                events.append((0.2, "level", 0))
        if t > intro + run:                              # final ranking card
            u = t - intro - run
            d.rectangle([0, 0, W, H], fill=(10, 12, 24))
            F.text_c(d, (W / 2, 80), f"{ind['title']} — {y1}", 60, (255, 220, 50), stroke=6, max_w=W - 60)
            n_show = min(15 if land else 12, int(u / 0.18) + 1)
            cols = 3 if land else 1
            for k, cc in enumerate(final[:n_show]):
                cx = (W / cols) * (k // 5 + 0.5) if land else W / 2
                cy = (200 + (k % 5) * 160) if land else (200 + k * 118)
                spr = balls.sprite(cc, 38)
                img.paste(spr, (int(cx - 220 - spr.width / 2), int(cy - spr.height / 2)), spr)
                F.text_c(d, (cx - 280, cy), f"{k + 1}", 40, (255, 220, 50), stroke=0, anchor="rm")
                F.text_c(d, (cx - 160, cy - 18), nice(cc), 36, (255, 255, 255), stroke=0, anchor="lm", max_w=400)
                F.text_c(d, (cx - 160, cy + 24), fmt(table[cc][y1], ind["unit"]), 30, (200, 204, 224), stroke=0, anchor="lm")
            if u > 3:
                F.text_c(d, (W / 2, H - 70), "Where is YOUR country? Comment its rank!", 46, (255, 220, 50), stroke=5,
                         max_w=W - 60)
        if not preview or f % 10 == 0:
            ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    audio = F.build_audio(total, events, np.random.default_rng(seed))
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(F.SR)
        wf.writeframes(audio.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    os.remove(silent)
    os.remove(wav)
    meta["file"] = mp4
    if land:                                             # thumbnail: title + the top 5 flags
        th = bg.copy()
        dd = ImageDraw.Draw(th)
        F.text_c(dd, (W / 2, 200), ind["title"], 110, (255, 220, 50), stroke=10, max_w=W - 80)
        F.text_c(dd, (W / 2, 340), f"{y0} – {y1}", 90, (255, 255, 255), stroke=8)
        for k, cc in enumerate(final[:5]):
            spr = balls.sprite(cc, 120)
            th.paste(spr, (int(W / 2 + (k - 2) * 330 - spr.width / 2), int(700 - spr.height / 2)), spr)
        meta["thumbnail"] = stem + ".jpg"
        th.save(meta["thumbnail"], quality=90)
    return mp4, meta
