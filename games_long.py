"""COUNTRY OLYMPIC GAMES — the long video (landscape 1920x1080, about 4-6 minutes).

Opening ceremony -> every Olympics sport one after another (penalties, sumo, bowling, ski jump, marble run,
basketball, football) -> closing ceremony with the final medal table.

Every sport is played full-screen in widescreen (sports2d / marble2d landscape). Before each event a 2.5 s card shows
the schedule (with each finished event's gold medallist), the event coming up and the medal table so far.
Same interface as the other renderers: render_video(seed, out_dir, ...) -> (mp4, meta).
"""
import math
import os
import random
import shutil
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import factory2d as F
import marble2d
import sports2d
from countries import COUNTRIES

W, H = 1920, 1080
FPS = F.FPS
OL = (22, 22, 28)
RING_COLS = [(0, 129, 200), (30, 30, 30), (238, 51, 78), (252, 177, 49), (0, 166, 81)]
SPORT_ORDER = ["penalties", "sumo", "bowling", "skijump", "marble", "basketball", "football"]
NAMES = {"penalties": "Penalty Shootout", "sumo": "Sumo Ring", "bowling": "Bowling Duels", "skijump": "Ski Jump",
         "marble": "Marble Run", "basketball": "Basketball", "football": "Football Race"}
PLACES = ["factory", "space", "ice", "jungle", "volcano", "candy", "sea", "neon"]


def _mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def rings(d, cx, cy, R, w=10):
    """The five rings."""
    pos = [(-2.2, 0), (0, 0), (2.2, 0), (-1.1, 1.0), (1.1, 1.0)]
    for (px, py), col in zip(pos, RING_COLS):
        x, y = cx + px * R, cy + py * R
        d.ellipse([x - R, y - R, x + R, y + R], outline=col, width=w)


def backdrop():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=_mix((22, 30, 70), (8, 10, 26), y / H))
    return img


def medal_sort(medals):
    return sorted(medals, key=lambda c: (-medals[c][0], -medals[c][1], -medals[c][2], c))


def draw_medal_rows(d, img, balls, medals, x0, y0, w, rows, rh, highlight=()):
    names = {c[0]: c for c in COUNTRIES}
    for k, c in enumerate(medal_sort(medals)[:rows]):
        y = y0 + k * rh
        g, s, b = medals[c]
        d.rounded_rectangle([x0, y, x0 + w, y + rh - 8], 14, fill=(60, 50, 14) if c in highlight else (30, 34, 52))
        cy = y + (rh - 8) / 2
        F.text_c(d, (x0 + 30, cy), str(k + 1), 30, (255, 220, 50) if k < 3 else (255, 255, 255), stroke=0)
        spr = balls.sprite(c, rh * 0.32)
        img.paste(spr, (int(x0 + 80 - spr.width / 2), int(cy - spr.height / 2)), spr)
        F.text_c(d, (x0 + 115, cy), names[c][1], 32, (255, 255, 255), stroke=0, anchor="lm")
        for j, n in enumerate((g, s, b)):
            mx = x0 + w - 150 + j * 52
            rr = rh * 0.3
            d.ellipse([mx - rr, cy - rr, mx + rr, cy + rr], fill=F.MEDAL_COLS[j] if n else (64, 68, 86))
            F.text_c(d, (mx, cy), str(n), 26, (30, 30, 30) if n else (150, 150, 160), stroke=0)


def next_card(balls, events, k, medals, golds, tt):
    """Before event k: schedule + gold medallists (left), the next event (top), medal table (right)."""
    img = backdrop()
    d = ImageDraw.Draw(img)
    names = {c[0]: c for c in COUNTRIES}
    pop = min(1, tt / 0.25)
    rings(d, 330, 80, 30, 7)
    F.text_c(d, (330, 160), "COUNTRY OLYMPIC GAMES", 40, (255, 220, 50), stroke=5, max_w=600)
    for j, ev in enumerate(events):
        y = 210 + j * 116
        cur = j == k
        d.rounded_rectangle([30, y, 630, y + 102], 18, fill=(70, 58, 12) if cur else (30, 34, 52) if j < k else (22, 24, 38),
                            outline=(255, 220, 50) if cur else None, width=4)
        F.text_c(d, (64, y + 51), str(j + 1), 36, (255, 220, 50) if cur else (170, 176, 196), stroke=0)
        F.text_c(d, (104, y + 34), NAMES[ev].upper(), 34, (255, 255, 255) if j <= k else (130, 136, 156), stroke=0, anchor="lm")
        if j < k and ev in golds:
            spr = balls.sprite(golds[ev], 17)
            img.paste(spr, (int(122 - spr.width / 2), int(y + 74 - spr.height / 2)), spr)
            F.text_c(d, (150, y + 74), f"GOLD: {names[golds[ev]][2].title()}", 26, (255, 205, 50), stroke=0, anchor="lm",
                     max_w=460)
        elif cur:
            F.text_c(d, (104, y + 74), "NEXT UP", 26, (255, 120, 90), stroke=0, anchor="lm")
    # the event coming up, big
    F.text_c(d, (965, 120), f"EVENT {k + 1} OF {len(events)}", 44, (255, 255, 255), stroke=0)
    F.text_c(d, (965, 210), NAMES[events[k]].upper(), 84 * pop, (255, 220, 50), stroke=8, max_w=600)
    # medal table
    x0 = 1294
    F.text_c(d, (x0 + 298, 70), "MEDAL TABLE", 48, (255, 220, 50), stroke=5)
    F.text_c(d, (x0 + 298, 120), f"after {k} event" + ("" if k == 1 else "s"), 28, (200, 204, 220), stroke=0)
    draw_medal_rows(d, img, balls, medals, x0, 160, 596, 10, 90)
    # a few of the next event's flags in the middle
    for j, c in enumerate(sorted(medals)[:12]):
        x = 760 + (j % 4) * 135
        y = 380 + (j // 4) * 150
        spr = balls.sprite(c, 46)
        img.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
    F.text_c(d, (965, 860), "Find your country!", 46, (255, 220, 50), stroke=5)
    return img


def frames_to_video(frames_fn, seconds, path, events, rng):
    """Writes a PIL-drawn clip (+ the music/effects track) to path."""
    silent, wav = path + "_v.mp4", path + ".wav"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for f in range(int(seconds * FPS)):
        ff.stdin.write(frames_fn(f / FPS).tobytes())
    ff.stdin.close()
    ff.wait()
    audio = F.build_audio(seconds, events, rng)
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(F.SR)
        wf.writeframes(audio.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", path], check=True)
    os.remove(silent)
    os.remove(wav)


def pick_roster(pyr, n=32):
    pool = [c[0] for c in COUNTRIES if c[0] in F.POPULAR]
    others = [c[0] for c in COUNTRIES if c[0] not in F.POPULAR]
    pyr.shuffle(pool)
    pyr.shuffle(others)
    return sorted(pool[:26] + others[:n - 26])


def render_video(seed, out_dir, n_start=32, layout="landscape", preview=False, render=True, name=None, theme=None, cup=None):
    pyr = random.Random(seed)
    rng = np.random.default_rng(seed)
    roster = pick_roster(pyr)
    events = list(SPORT_ORDER)
    pyr.shuffle(events)
    events.remove("marble")
    events.insert(len(events) // 2, "marble")              # the marble run in the middle, a fast sport at the end
    if events[-1] in ("bowling", "skijump"):
        events[-1], events[-2] = events[-2], events[-1]
    medals = {c: [0, 0, 0] for c in roster}
    golds, results, chapters = {}, [], []
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, name or f"games_{seed}")
    work = stem + "_parts"
    balls = F.Balls() if render else None
    if render:
        os.makedirs(work, exist_ok=True)
    t = 0.0
    parts = []
    # ---------------------------------------------------------- opening ceremony
    intro_s = 8.0
    if render:
        names = {c[0]: c for c in COUNTRIES}
        bd = backdrop()

        def opening(tt):
            img = bd.copy()
            d = ImageDraw.Draw(img)
            pop = min(1, tt / 0.5)
            rings(d, W / 2, 150, 60 * pop, 12)
            F.text_c(d, (W / 2, 300), "COUNTRY OLYMPIC GAMES", 110 * pop, (255, 220, 50), stroke=10)
            F.text_c(d, (W / 2, 390), f"{len(roster)} countries  ·  {len(events)} sports  ·  1 champion", 46,
                     (255, 255, 255), stroke=0)
            shown = int(min(len(roster), max(0, tt - 0.8) * len(roster) / 3.5))   # the parade of nations
            for k, c in enumerate(roster[:shown]):
                x = W / 2 + ((k % 16) - 7.5) * 112
                y = 520 + (k // 16) * 130
                spr = balls.sprite(c, 44)
                img.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
                F.text_c(d, (x, y + 62), names[c][1], 24, (220, 224, 240), stroke=0)
            if tt > 4.8:
                F.text_c(d, (W / 2, 880), "  ·  ".join(NAMES[e] for e in events), 34, (255, 220, 50), stroke=0,
                         max_w=W - 120)
                F.text_c(d, (W / 2, 960), "Find your country — and comment who wins the most gold!", 40,
                         (255, 255, 255), stroke=0)
            return img
        p = os.path.join(work, "00_opening.mp4")
        frames_to_video(opening, intro_s, p, [(0.3, "level", 0), (0.9, "go", 0)], rng)
        parts.append(p)
    chapters.append((0.0, "Opening ceremony"))
    t += intro_s
    # ---------------------------------------------------------- the events
    for k, ev in enumerate(events):
        cup_k = {"roster": list(roster), "banner": f"OLYMPIC GAMES · EVENT {k + 1}/{len(events)}",
                 "after": f"AFTER EVENT {k + 1} OF {len(events)}", "medals": {c: list(m) for c, m in medals.items()},
                 "points": {c: 0 for c in roster}, "final": False, "round": k + 1}
        base = seed * 10 + k
        if ev == "marble":
            place = pyr.choice(PLACES)
            s, m = marble2d.pick_seed(base, 32, "landscape", 30, 60, 14, tries=12, cup=cup_k)
            make = lambda out, nm: marble2d.render_video(s, out, 32, "landscape", name=nm, theme=place, cup=cup_k)  # noqa: E731
        else:
            s, m = sports2d.pick_seed(base, 32, "landscape", 22, 45, 99, tries=12, cup=cup_k, sport=ev)
            make = lambda out, nm, ev=ev: sports2d.render_video(s, out, 32, "landscape", name=nm, cup=cup_k, sport=ev)  # noqa: E731
        chapters.append((t, NAMES[ev]))
        card_s = 2.5
        if render:
            p = os.path.join(work, f"{k + 1:02d}_card.mp4")
            frames_to_video(lambda tt, k=k: next_card(balls, events, k, medals, golds, tt), card_s, p,
                            [(0.2, "level", 0)], rng)
            parts.append(p)
            vp, m = make(work, f"{k + 1:02d}_{ev}")
            parts.append(vp)
        t += card_s + m["duration_s"]
        rp = m["race_points"]
        podium = m.get("podium") or sorted(rp, key=lambda c: -rp[c])[:3]
        for j, c in enumerate(podium[:3]):
            medals.setdefault(c, [0, 0, 0])[j] += 1
        golds[ev] = podium[0]
        results.append({"event": ev, "podium": podium[:3], "winner": m["winner"]})
    # ---------------------------------------------------------- closing ceremony
    order = medal_sort(medals)
    champ = order[0]
    names = {c[0]: c for c in COUNTRIES}
    outro_s = 10.0
    if render:
        bd = backdrop()

        def closing(tt):
            img = bd.copy()
            d = ImageDraw.Draw(img)
            rings(d, 300, 110, 34, 8)
            F.text_c(d, (W / 2 + 120, 100), "FINAL MEDAL TABLE", 84, (255, 220, 50), stroke=8)
            rows = min(10, int(tt / 0.25) + 1)
            draw_medal_rows(d, img, balls, {c: medals[c] for c in order[:rows]}, 120, 190, 900, rows, 84, highlight=(champ,))
            if tt > 3.0:
                pop = min(1, (tt - 3.0) / 0.4)
                spr = balls.sprite(champ, 150 * pop + 1)
                img.paste(spr, (int(1450 - spr.width / 2), int(470 - spr.height / 2)), spr)
                F.text_c(d, (1450, 700), "OLYMPIC CHAMPION", 60, (255, 220, 50), stroke=6)
                F.text_c(d, (1450, 790), names[champ][2], 90 * pop, (255, 255, 255), stroke=8, max_w=780)
                g, s_, b = medals[champ]
                F.text_c(d, (1450, 875), f"{g} gold  ·  {s_} silver  ·  {b} bronze", 40, (220, 224, 240), stroke=0)
            if tt > 6.0:
                F.text_c(d, (1450, 980), "Did your country win a medal? Subscribe!", 42, (255, 220, 50), stroke=5)
            return img
        p = os.path.join(work, "99_closing.mp4")
        frames_to_video(closing, outro_s, p, [(3.0, "win", 0)], rng)
        parts.append(p)
    chapters.append((t, "Closing ceremony & final medal table"))
    t += outro_s
    meta = {"seed": seed, "style": "games", "world": "olympics", "place": "Olympic Games", "pit": "",
            "paths": [[e] for e in events], "character": "flags", "layout": "landscape",
            "countries": [names[c][2] for c in roster], "runners": [names[c][2] for c in roster],
            "winner": names[champ][2], "events": results, "medals": {c: medals[c] for c in order[:10]},
            "eliminated": [], "levels": len(events), "level_run_seconds": [], "duration_s": round(t, 1),
            "chapters": "\n".join(f"{int(t_ // 60)}:{int(t_ % 60):02d} {n_}" for t_, n_ in chapters)}
    if not render:
        return None, meta
    lst = os.path.join(work, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    mp4 = stem + ".mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-vf", f"scale={W}:{H},fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                    "-c:a", "aac", "-b:a", "160k", "-ar", str(F.SR), "-movflags", "+faststart", mp4], check=True)
    # thumbnail: rings, title, the champion is NOT shown (no spoiler) - a wall of flags instead
    th = backdrop()
    d = ImageDraw.Draw(th)
    rings(d, W / 2, 150, 70, 14)
    F.text_c(d, (W / 2, 330), "COUNTRY OLYMPICS", 150, (255, 220, 50), stroke=12)
    F.text_c(d, (W / 2, 450), f"{len(roster)} COUNTRIES · {len(events)} SPORTS", 70, (255, 255, 255), stroke=8)
    for k, c in enumerate(roster[:16]):
        x = 140 + (k % 8) * 234
        y = 640 + (k // 8) * 230
        spr = balls.sprite(c, 100)
        th.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
    meta["thumbnail"] = stem + ".jpg"
    th.convert("RGB").save(meta["thumbnail"], quality=90)
    shutil.rmtree(work, ignore_errors=True)
    meta["file"] = mp4
    return mp4, meta
