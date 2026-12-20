"""NEW YEAR AROUND THE WORLD — which country enters the new year first?

Midnight sweeps around the planet: every time zone gets its moment (big local clock 00:00, fireworks, the flags of
the countries celebrating), and they collect in the "2027 club" at the bottom. Times are each country's CAPITAL CITY
on 31 December (southern summer time included), so countries with several time zones use their capital's.

  Shorts (portrait 1080x1920): one region or the first / last countries, ~35-45 s
  Long  (landscape 1920x1080): all 197 countries, ~3-4 min

render_video(seed, out_dir, layout, variant=...) -> (mp4, meta) like the other renderers.
"""
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import factory2d as F
from countries import COUNTRIES
from cup import nice

FPS = F.FPS
OL = (18, 18, 26)
YEAR = 2027

# UTC offset (hours) of each country's capital on 31 December
TZ = {
    # Europe
    "AL": 1, "AD": 1, "AM": 4, "AT": 1, "AZ": 4, "BY": 3, "BE": 1, "BA": 1, "BG": 2, "HR": 1, "CY": 2, "CZ": 1, "DK": 1,
    "EE": 2, "FI": 2, "FR": 1, "GE": 4, "DE": 1, "GR": 2, "HU": 1, "IS": 0, "IE": 0, "IT": 1, "XK": 1, "LV": 2, "LI": 1,
    "LT": 2, "LU": 1, "MT": 1, "MD": 2, "MC": 1, "ME": 1, "NL": 1, "MK": 1, "NO": 1, "PL": 1, "PT": 0, "RO": 2, "RU": 3,
    "SM": 1, "RS": 1, "SK": 1, "SI": 1, "ES": 1, "SE": 1, "CH": 1, "TR": 3, "UA": 2, "GB": 0, "VA": 1,
    # Middle East + Asia
    "AF": 4.5, "BH": 3, "BD": 6, "BT": 6, "BN": 8, "KH": 7, "CN": 8, "IN": 5.5, "ID": 7, "IR": 3.5, "IQ": 3, "IL": 2,
    "JP": 9, "JO": 3, "KZ": 5, "KW": 3, "KG": 6, "LA": 7, "LB": 2, "MY": 8, "MV": 5, "MN": 8, "MM": 6.5, "NP": 5.75,
    "KP": 9, "OM": 4, "PK": 5, "PS": 2, "PH": 8, "QA": 3, "SA": 3, "SG": 8, "KR": 9, "LK": 5.5, "SY": 3, "TW": 8,
    "TJ": 5, "TH": 7, "TL": 9, "TM": 5, "AE": 4, "UZ": 5, "VN": 7, "YE": 3,
    # Oceania
    "AU": 11, "FJ": 12, "KI": 12, "MH": 12, "FM": 11, "NR": 12, "NZ": 13, "PW": 9, "PG": 10, "WS": 13, "SB": 11,
    "TO": 13, "TV": 12, "VU": 11,
    # Africa
    "DZ": 1, "AO": 1, "BJ": 1, "BW": 2, "BF": 0, "BI": 2, "CV": -1, "CM": 1, "CF": 1, "TD": 1, "KM": 3, "CG": 1,
    "CD": 1, "CI": 0, "DJ": 3, "EG": 2, "GQ": 1, "ER": 3, "SZ": 2, "ET": 3, "GA": 1, "GM": 0, "GH": 0, "GN": 0, "GW": 0,
    "KE": 3, "LS": 2, "LR": 0, "LY": 2, "MG": 3, "MW": 2, "ML": 0, "MR": 0, "MU": 4, "MA": 1, "MZ": 2, "NA": 2, "NE": 1,
    "NG": 1, "RW": 2, "ST": 0, "SN": 0, "SC": 4, "SL": 0, "SO": 3, "ZA": 2, "SS": 2, "SD": 2, "TZ": 3, "TG": 0, "TN": 1,
    "UG": 3, "ZM": 2, "ZW": 2,
    # Americas
    "AG": -4, "AR": -3, "BS": -5, "BB": -4, "BZ": -6, "BO": -4, "BR": -3, "CA": -5, "CL": -3, "CO": -5, "CR": -6,
    "CU": -5, "DM": -4, "DO": -4, "EC": -5, "SV": -6, "GD": -4, "GT": -6, "GY": -4, "HT": -5, "HN": -6, "JM": -5,
    "MX": -6, "NI": -6, "PA": -5, "PY": -3, "PE": -5, "KN": -4, "LC": -4, "VC": -4, "SR": -3, "TT": -4, "US": -5,
    "UY": -3, "VE": -4,
}
REGION = {}
for _r, _codes in {
    "Europe": "AL AD AM AT AZ BY BE BA BG HR CY CZ DK EE FI FR GE DE GR HU IS IE IT XK LV LI LT LU MT MD MC ME NL MK NO PL "
              "PT RO RU SM RS SK SI ES SE CH TR UA GB VA",
    "Asia": "AF BH BD BT BN KH CN IN ID IR IQ IL JP JO KZ KW KG LA LB MY MV MN MM NP KP OM PK PS PH QA SA SG KR LK SY TW "
            "TJ TH TL TM AE UZ VN YE",
    "Oceania": "AU FJ KI MH FM NR NZ PW PG WS SB TO TV VU",
    "Africa": "DZ AO BJ BW BF BI CV CM CF TD KM CG CD CI DJ EG GQ ER SZ ET GA GM GH GN GW KE LS LR LY MG MW ML MR MU MA "
              "MZ NA NE NG RW ST SN SC SL SO ZA SS SD TZ TG TN UG ZM ZW",
    "Americas": "AG AR BS BB BZ BO BR CA CL CO CR CU DM DO EC SV GD GT GY HT HN JM MX NI PA PY PE KN LC VC SR TT US UY VE",
}.items():
    for _c in _codes.split():
        REGION[_c] = _r

VARIANTS = {   # Shorts: which countries, and the hook
    "first": dict(title="FIRST TO 2027", hook=("WHO ENTERS", "2027 FIRST?")),
    "last": dict(title="LAST TO 2027", hook=("WHO ENTERS", "2027 LAST?")),
    "Europe": dict(title="EUROPE ENTERS 2027", hook=("EUROPE", "ENTERS 2027!")),
    "Asia": dict(title="ASIA & OCEANIA ENTER 2027", hook=("ASIA & OCEANIA", "ENTER 2027!")),
    "Americas": dict(title="THE AMERICAS ENTER 2027", hook=("THE AMERICAS", "ENTER 2027!")),
    "Africa": dict(title="AFRICA ENTERS 2027", hook=("AFRICA", "ENTERS 2027!")),
    "all": dict(title="THE WHOLE WORLD ENTERS 2027", hook=("197 COUNTRIES", "ENTER 2027!")),
}


def _mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def fmt_off(o):
    sign = "+" if o >= 0 else "-"
    h, m = int(abs(o)), int(round((abs(o) % 1) * 60))
    return f"UTC{sign}{h}" + (f":{m:02d}" if m else "")


def utc_clock(off):
    """UTC date/time when it is midnight (local) at offset `off`."""
    minutes = int(round((24 - off) * 60)) % (24 * 60)
    day = "Dec 31" if off > 0 else "Jan 1"
    return day, f"{minutes // 60:02d}:{minutes % 60:02d}"


def groups_for(variant):
    codes = [c[0] for c in COUNTRIES if c[0] in TZ]
    if variant in ("Europe", "Asia", "Americas", "Africa"):
        codes = [c for c in codes if REGION.get(c) == variant or (variant == "Asia" and REGION.get(c) == "Oceania")]
    offs = sorted({TZ[c] for c in codes}, reverse=True)
    if variant == "first":
        offs = offs[:9]
    elif variant == "last":
        offs = offs[-5:]
    return [(o, sorted([c for c in codes if TZ[c] == o])) for o in offs]


class Firework:
    def __init__(self, rng, x, y, t0):
        self.x, self.y, self.t0 = x, y, t0
        self.col = rng.choice([(255, 80, 80), (255, 210, 60), (90, 200, 255), (120, 255, 140), (255, 120, 230), (255, 255, 255)])
        self.parts = [(rng.uniform(0, 2 * math.pi), rng.uniform(260, 620)) for _ in range(90)]

    def draw(self, d, t):
        u = t - self.t0
        if u < 0 or u > 1.4:
            return False
        for a, sp in self.parts:
            px = self.x + math.cos(a) * sp * u * (1 - u * 0.35)
            py = self.y + math.sin(a) * sp * u * (1 - u * 0.35) + 160 * u * u
            r = max(2, 10 * (1 - u / 1.4))
            col = _mix(self.col, (20, 20, 40), min(1, u / 1.4))
            d.ellipse([px - r, py - r, px + r, py + r], fill=col)
        return True


def render_video(seed, out_dir, n_start=0, layout="portrait", preview=False, render=True, name=None, theme=None,
                 cup=None, variant="all"):
    land = layout == "landscape"
    W, H = (1920, 1080) if land else (1080, 1920)
    rng = random.Random(seed)
    groups = groups_for(variant)
    names = {c[0]: c for c in COUNTRIES}
    total_n = sum(len(g) for _, g in groups)
    per = (5.0 if land else 1.15)                     # seconds per time zone
    big = (len(groups) <= 10)
    if big:
        per *= 2.0
    intro, outro = (3.0, 5.0)
    total = intro + per * len(groups) + outro
    meta = {"seed": seed, "style": "newyear", "variant": variant, "world": "newyear", "place": "New Year",
            "pit": "", "paths": [["newyear", variant]], "character": "flags", "layout": layout,
            "countries": [names[c][2] for _, g in groups for c in g], "runners": [],
            "winner": ", ".join(nice(c) for c in groups[0][1]),
            "last": ", ".join(nice(c) for c in groups[-1][1]),
            "first_off": groups[0][0], "last_off": groups[-1][0], "eliminated": [], "levels": len(groups),
            "level_run_seconds": [], "duration_s": round(total, 1)}
    chapters = [(0.0, "Countdown")]
    for k, (o, g) in enumerate(groups):
        day, clock = utc_clock(o)
        chapters.append((intro + k * per, f"{fmt_off(o)}: " + ", ".join(nice(c) for c in g[:4])
                         + (" …" if len(g) > 4 else "")))
    chapters.append((intro + len(groups) * per, "Happy New Year!"))
    meta["chapters"] = "\n".join(f"{int(t_ // 60)}:{int(t_ % 60):02d} {n_}" for t_, n_ in chapters)
    if not render:
        return None, meta
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, name or f"newyear_{variant}_{seed}")
    silent, wav, mp4 = stem + "_v.mp4", stem + ".wav", stem + ".mp4"
    balls = F.Balls()
    # background: night sky with stars + a city skyline
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=_mix((8, 10, 40), (40, 20, 70), y / H))
    for _ in range(260):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H * 0.7), rng.uniform(1, 3)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 230, 255))
    sky_y = H - (260 if not land else 200)
    x = 0
    while x < W:                                         # skyline
        bw, bh = rng.uniform(50, 130), rng.uniform(80, 340 if not land else 260)
        d.rectangle([x, sky_y - bh, x + bw, H], fill=(14, 12, 30))
        for wy in range(int(sky_y - bh + 14), H - 20, 26):
            for wx in range(int(x + 10), int(x + bw - 10), 22):
                if rng.random() < 0.35:
                    d.rectangle([wx, wy, wx + 8, wy + 12], fill=(250, 210, 120))
        x += bw + rng.uniform(2, 12)
    bg = bg.filter(ImageFilter.GaussianBlur(0.6))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    events = []
    fireworks = []
    club = []                                           # countries already in the new year
    cur = -1
    fx = random.Random(seed + 7)
    v = VARIANTS[variant]
    club_rows_y = (H - 330) if not land else (H - 260)
    for f in range(int(total * FPS)):
        t = f / FPS
        img = bg.copy()
        d = ImageDraw.Draw(img)
        k = int((t - intro) // per) if t >= intro else -1
        if k >= len(groups):
            k = len(groups) - 1
        if k != cur and k >= 0:
            cur = k
            club_add = groups[k][1]
            club.extend(club_add)
            events.append((t, "win", 0))
            for j in range(4 if not land else 6):
                fireworks.append(Firework(fx, fx.uniform(W * 0.1, W * 0.9), fx.uniform(H * 0.18, H * 0.5), t + j * 0.12))
                events.append((t + j * 0.12, "gate", 0))
        fireworks = [fw for fw in fireworks if fw.draw(d, t)]
        # top banner
        d.rounded_rectangle([20, 14, W - 20, 120 if land else 150], 30, fill=(16, 18, 36), outline=(255, 220, 50), width=4)
        F.text_c(d, (W / 2, 46 if land else 60), f"NEW YEAR {YEAR} AROUND THE WORLD", 50 if land else 58, (255, 220, 50),
                 stroke=5, max_w=W - 80)
        F.text_c(d, (W / 2, 92 if land else 116), f"{len(club)} / {total_n} countries already in {YEAR}", 32 if land else 38,
                 (255, 255, 255), stroke=0)
        if t < intro:                                    # countdown 3-2-1
            n_ = 3 - int(t)
            pop = 1 + 0.3 * (1 - (t % 1))
            F.text_c(d, (W / 2, H * 0.30), v["hook"][0], 100, (255, 220, 50), stroke=10, max_w=W - 60)
            F.text_c(d, (W / 2, H * 0.30 + 115), v["hook"][1], 100, (255, 255, 255), stroke=10, max_w=W - 60)
            F.text_c(d, (W / 2, H * 0.55), str(max(1, n_)), 260 * pop, (255, 255, 255), stroke=14)
            if f % FPS == 0:
                events.append((t, "go", 0))
        elif t < intro + per * len(groups):
            o, g = groups[k]
            u = (t - intro - k * per) / per
            day, clock = utc_clock(o)
            cy = H * (0.34 if not land else 0.36)
            pop = min(1, u * 6)
            F.text_c(d, (W / 2, cy - 120), "00:00", 170 * (0.8 + 0.2 * pop), (255, 255, 255), stroke=12)
            F.text_c(d, (W / 2, cy + 10), f"HAPPY NEW YEAR!  ·  {fmt_off(o)}", 52, (255, 220, 50), stroke=6, max_w=W - 60)
            F.text_c(d, (W / 2, cy + 70), f"(UTC {day}, {clock})", 32, (190, 196, 230), stroke=0)
            # the flags of this time zone, big
            n = len(g)
            cols = min(n, 6 if not land else 10)
            size = (130 if n <= 3 else 100 if n <= 8 else 74) * (0.6 + 0.4 * pop)
            rows = math.ceil(n / cols)
            for j, c in enumerate(g):
                gx = W / 2 + ((j % cols) - (min(cols, n - (j // cols) * cols) - 1) / 2) * size * 2.25
                gy = cy + 200 + (j // cols) * size * 2.5 + (0 if not land else -20)
                if gy > club_rows_y - 80:
                    continue
                spr = balls.sprite(c, size * 0.8)
                bounce = math.sin(t * 9 + j) * 6
                img.paste(spr, (int(gx - spr.width / 2), int(gy - spr.height / 2 + bounce)), spr)
                if n <= 12:
                    F.text_c(d, (gx, gy + size * 0.95), nice(c), 30 if n <= 6 else 24, (255, 255, 255),
                             stroke=4, max_w=size * 2.2)
        else:                                            # the end
            uo = t - intro - per * len(groups)
            F.text_c(d, (W / 2, H * 0.28), f"HAPPY {YEAR}!", 170, (255, 220, 50), stroke=14)
            first = ", ".join(nice(c) for c in groups[0][1][:3])
            last = ", ".join(nice(c) for c in groups[-1][1][:3])
            F.text_c(d, (W / 2, H * 0.28 + 150), f"First: {first}", 44, (255, 255, 255), stroke=5, max_w=W - 80)
            if variant in ("all", "last"):
                F.text_c(d, (W / 2, H * 0.28 + 215), f"Last: {last}", 44, (255, 255, 255), stroke=5, max_w=W - 80)
            if uo > 1.5:
                F.text_c(d, (W / 2, H * 0.28 + 320), "Where do YOU celebrate? Comment 👇", 50, (255, 220, 50), stroke=6,
                         max_w=W - 80)
            if f % 12 == 0:
                fireworks.append(Firework(fx, fx.uniform(W * 0.1, W * 0.9), fx.uniform(H * 0.15, H * 0.45), t))
                events.append((t, "gate", 0))
        # the "2027 club": every country that has already celebrated, as small flags along the bottom
        if club:
            per_row = 12 if not land else 24
            sz = (W - 40) / per_row
            for j, c in enumerate(club[-per_row * 2:]):
                cx_ = 20 + (j % per_row + 0.5) * sz
                cy_ = club_rows_y + 60 + (j // per_row) * sz * 1.05
                spr = balls.sprite(c, sz * 0.42)
                img.paste(spr, (int(cx_ - spr.width / 2), int(cy_ - spr.height / 2)), spr)
            F.text_c(d, (W / 2, club_rows_y + 18), f"ALREADY IN {YEAR}", 30, (255, 220, 50), stroke=4)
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
    if land:                                             # thumbnail
        th = bg.copy()
        dd = ImageDraw.Draw(th)
        F.text_c(dd, (W / 2, 260), f"WHO ENTERS {YEAR} FIRST?", 140, (255, 220, 50), stroke=12, max_w=W - 80)
        for j, c in enumerate([c for _, g in groups[:2] for c in g][:5] + [c for _, g in groups[-1:] for c in g][:3]):
            spr = balls.sprite(c, 110)
            th.paste(spr, (int(170 + j * 225 - spr.width / 2), int(620 - spr.height / 2)), spr)
        meta["thumbnail"] = stem + ".jpg"
        th.save(meta["thumbnail"], quality=90)
    return mp4, meta
