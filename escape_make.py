"""ESCAPE long videos, part 3: narrator, music, sound effects, thumbnail and the finished file.

python escape_make.py out_dir [--seed 4] [--res 1440] [--only audio|thumb|video] [--frames a:b]
The narrator needs LEMO_DIR (a copy of lemo-opuscar with its voice model); without it the video has music and effects only."""
import argparse
import importlib
import json
import lzma
import math
import os
import pickle
import random
import subprocess
import wave

import numpy as np

import escape as X
import escape_sim as sim
import world_pyramid

SR = 44100
WORLD = world_pyramid
SAY = {"US": "The U.S.A.", "GB": "The U.K.", "NL": "The Netherlands", "PH": "The Philippines"}
# a steady level and a soft ceiling with room to spare, so the loudest hits never crackle after compression
LOUD = "volume=%sdB,aresample=176400,alimiter=limit=0.70:attack=4:release=80:level=false,aresample=48000"
NUM = "zero one two three four five six seven eight nine ten eleven twelve".split()


def roster():
    from factory2d import POPULAR
    return sorted(POPULAR) + ["AM", "GR", "PT", "GH"]


def say(cc):
    return SAY.get(cc, X.NAME[cc].title())


# ---------------------------------------------------------------- narrator
def script(show):
    L = [(0.25, WORLD.INTRO)]
    rng = random.Random(show.champ)
    for k, zn in enumerate(show.z):
        z = zn.z
        final = k == len(show.z) - 1
        L.append((show.start[1 + 2 * k] / X.FPS + 0.25, WORLD.CARD[z["key"]]))
        t0 = show.start[2 + 2 * k] / X.FPS
        cau = [e for e in z["events"] if e[1] == "caught"]
        pick = range(len(cau)) if len(cau) <= 4 else (0, len(cau) // 2, len(cau) - 1)
        for j, q in enumerate(pick):
            tpl = WORLD.OUT[z["key"]][j if final else j % 2]
            L.append((show.film_time(k, cau[q][0]) + 0.15, tpl.format(say(cau[q][2]))))
        # who leads, between two eliminations
        gaps = [(b[0] - a[0], a[0]) for a, b in zip(cau, cau[1:])]
        if gaps:
            g, a = max(gaps)
            f = a + int(g * 0.55)
            fr = z["frames"][f]["b"]
            lead = max(fr, key=lambda c: fr[c][0])
            L.append((show.film_time(k, f), rng.choice(WORLD.LEAD).format(say(lead))))
        door = next(e[0] for e in z["events"] if e[1] == "door")
        saf = [e for e in z["events"] if e[1] == "safe"]
        if final:
            L.append((show.film_time(k, saf[0][0]) + 0.1, WORLD.WIN[0].format(say(show.champ))))
        else:
            L.append((show.film_time(k, saf[0][0]) + 0.1, WORLD.EXIT.format(say(saf[0][2]))))
            n = len(z["caught"]) - len(cau)
            if door - saf[0][0] > 200:
                L.append((show.film_time(k, door) + 0.1, "The door is closed!" if not n else f"The door is closed! {NUM[n].capitalize()} more stuck inside."
                          if n < 13 else "The door is closed!"))
    a = show.start[-2] / X.FPS
    L.append((a + 1.2, WORLD.WIN[1].format(say(show.champ))))
    L.append((a + 7.4, "Here are the final five. Did your country make it?"))
    L.append((a + 12.0, "Tell me in the comments who wins next time, and subscribe for the next escape!"))
    return sorted(L)


def speak(lines, out):
    home = os.environ.get("LEMO_DIR")
    if not home:
        return []
    os.makedirs(out, exist_ok=True)
    js = [{"id": f"{k:03d}", "text": s, "voice": "am_puck", "speed": 1.02, "lang": "en-us"} for k, (_, s) in enumerate(lines)]
    parts = [js[j::3] for j in range(3)]
    ps = []
    for j, p in enumerate(parts):
        fn = os.path.join(out, f"lines{j}.json")
        json.dump(p, open(fn, "w"))
        ps.append(subprocess.Popen([os.path.join(home, ".venv/bin/python"), "core/tts/tts.py", os.path.abspath(fn),
                                    os.path.abspath(os.path.join(out, str(j)))], cwd=home))
    if any(p.wait() for p in ps):
        raise RuntimeError("the narrator failed")
    clips, free = [], 0.0
    for k, (t, s) in enumerate(lines):
        w = wave.open(os.path.join(out, str(k % 3), f"{k:03d}.wav"))
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        a = np.interp(np.arange(0, len(a), w.getframerate() / SR), np.arange(len(a)), a)
        must = "zone" in s.lower() or "escape" in s or "final" in s.lower() or "door" in s
        if t < free - 0.15 and not must and free - t > 1.2:
            continue                                                       # too late to be news
        t = max(t, free + 0.1)
        clips.append((t, a, s))
        free = t + len(a) / SR
    return clips


# ---------------------------------------------------------------- sound
class Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.a = np.zeros((self.n + SR * 4, 2), np.float32)

    def add(self, t, s, g=1.0, pan=0.0):
        i = int(t * SR)
        if i < 0 or i >= self.n:
            return
        self.a[i:i + len(s), 0] += s * g * (1 - max(0, pan))
        self.a[i:i + len(s), 1] += s * g * (1 + min(0, pan))


RNG = np.random.default_rng(4)


def T(d):
    return np.arange(int(d * SR), dtype=np.float32) / SR


def noise(d, lo=None, hi=None):
    x = RNG.standard_normal(int(d * SR)).astype(np.float32)
    f = np.fft.rfft(x)
    q = np.fft.rfftfreq(len(x), 1 / SR)
    if lo:
        f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4)
    if hi:
        f *= 1 / (1 + (q / hi) ** 4)
    x = np.fft.irfft(f, len(x)).astype(np.float32)
    return x / (np.abs(x).max() + 1e-9)


def drum(f0, f1, d, k=9, click=0.2):
    t = T(d)
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 32)) / SR
    x = np.sin(ph) * np.exp(-t * k)
    m = min(len(t), int(.012 * SR))
    x[:m] += click * RNG.standard_normal(m) * np.linspace(1, 0, m)
    return x.astype(np.float32)


def oud(f, d=1.1):
    """A plucked string (Karplus-Strong, done block by block)."""
    p = max(2, int(SR / f))
    n = int(d * SR)
    b = RNG.uniform(-1, 1, p).astype(np.float32)
    b = (b + np.roll(b, 1) + np.roll(b, 2)) / 3
    out = np.empty((n // p + 1) * p, np.float32)
    for k in range(n // p + 1):
        out[k * p:(k + 1) * p] = b
        b = 0.994 * 0.5 * (b + np.roll(b, 1))
    out = out[:n] * np.exp(-T(d)[:n] * 2.2)
    return out / (np.abs(out).max() + 1e-9)


def ney(f, d):
    t = T(d)
    vib = 1 + .006 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t * 3)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    x = np.sin(ph) + .28 * np.sin(2 * ph) + .1 * np.sin(3 * ph) + .05 * noise(d, 1500, 6000)
    return (x * np.minimum(1, t * 12) * np.minimum(1, (d - t) * 9) * .6).astype(np.float32)


def bell(f, d=.7):
    t = T(d)
    return ((np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.01 * t) + .2 * np.sin(2 * np.pi * f * 3.9 * t)) * np.exp(-t * 7) * .5).astype(np.float32)




def organ(f, d=.8):
    """An old ship's organ: soft start, a little shaky, many pipes."""
    t = T(d)
    vib = 2 * np.pi * f * (t + .0006 * np.sin(2 * np.pi * 5.5 * t) / 5.5 * 5)
    x = sum(a * np.sin(h * vib) for h, a in ((1, 1), (2, .6), (3, .3), (4, .35), (6, .16), (8, .12)))
    return (x * np.minimum(1, t * 90) * np.minimum(1, (d - t) * 14) * np.exp(-t * 1.6) * .38).astype(np.float32)


def note(deg, octave=0):
    """Step `deg` of the world's scale, `octave` octaves above its root."""
    m = WORLD.MUSIC
    return m["root"] * 2 ** octave * 2 ** ((m["scale"][deg % 7] + 12 * (deg // 7)) / 12)


def score(mx, t0, t1, bpm, level, seed):
    """Music for one stretch. level 0 = calm intro ... 6 = final chase."""
    rng = random.Random(seed)
    st = 60 / bpm / 4
    dum, tek, ka = drum(150, 62, .5, 8), noise(.09, 1800, 9000) * np.exp(-T(.09) * 55), noise(.05, 3500, 12000) * np.exp(-T(.05) * 90)
    kick, hat = drum(120, 45, .4, 10, .3), noise(.04, 7000) * np.exp(-T(.04) * 110)
    motif = [rng.choice([0, 1, 2, 3, 4]) for _ in range(4)] + [rng.choice([2, 3, 4, 5]) for _ in range(4)]
    answer = motif[:4] + [4, 3, 1, 0]
    plucks = {}
    rhythm = [1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0] if WORLD.MUSIC["voice"] == "oud" else [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 1]
    chords = [0, 0, 1, 0, 3, 3, 1, 0]
    k = 0
    while t0 + k * st < t1 - .05:
        t = t0 + k * st
        s, bar = k % 16, k // 16
        sect = bar // 4
        full = bar >= 1 or level == 0
        ch = chords[bar % 8]
        if s in (0, 10) or (s == 6 and bar % 2):
            mx.add(t, dum, .50, -.1)
        if s in (4, 12) or (s in (7, 14) and rng.random() < .7):
            mx.add(t, tek, .30, .25)
        elif s % 2 and rng.random() < .35 + level * .06:
            mx.add(t, ka, .10, rng.uniform(-.4, .4))
        if full and level >= 1 and s % 4 == 0:
            mx.add(t, kick, .42)
        if level >= 2 and s % 2 == 0:
            mx.add(t, hat, .09, .3)
        if s % 2 == 0 and full:                                       # driving low string
            f = note(ch) / 2 * (2 if s % 8 == 6 else 1)
            if ("b", f) not in plucks:
                x = T(st * 1.9)
                plucks["b", f] = (np.tanh(2.2 * np.sin(2 * np.pi * f * x) + .8 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 7) * .5).astype(np.float32)
            mx.add(t, plucks["b", f], .34)
        if rhythm[s] and sect % 4 != 3 and full:                      # the tune
            seq = motif if bar % 2 == 0 else answer
            deg = seq[s // 2] + (7 if sect % 2 else 0) + (ch if bar % 8 in (4, 5) else 0)
            f = note(deg, 1)
            if f not in plucks:
                plucks[f] = organ(f, st * 2.6) if WORLD.MUSIC["voice"] == "organ" else oud(f, .8)
            mx.add(t, plucks[f], .27 if s % 4 == 0 else .19, -.25)
        if s in (0, 8) and sect % 2 and level != 1:                   # long flute line above it
            deg = (motif if s == 0 else answer)[bar % 4 * 2 % 8] + 7
            mx.add(t, ney(note(deg, 1), st * 7.6), .10, .3)
        if s == 0:                                                    # strings
            d = min(st * 16, t1 - t)
            x = T(d)
            for deg, p in ((ch, -.4), (ch + 2, .4), (ch + 4, 0)):
                f = note(deg)
                w = sum(np.sin(2 * np.pi * f * h * x * (1 + .001 * h)) / h for h in range(1, 6))
                trem = .7 + .3 * np.sin(2 * np.pi * (1 / st / 2) * x) if level >= 4 else 1
                mx.add(t, (w * trem * np.minimum(1, x * 4) * np.minimum(1, (d - x) * 6)).astype(np.float32), .032 + .004 * level, p)
        k += 1


def audio(show, out, clips):
    secs = show.total / X.FPS
    mu, fx = Mix(secs), Mix(secs)
    boom, whoosh = drum(90, 32, 1.6, 2.6, .5), noise(.9, 250, 2500) * np.sin(np.pi * T(.9) / .9) ** 2
    pop, squish = drum(420, 90, .28, 12, .5), noise(.35, 120, 1400) * np.exp(-T(.35) * 9)
    slam = drum(130, 38, .9, 5, .9) + .5 * noise(.9, 80, 900) * np.exp(-T(.9) * 9)
    sad = np.concatenate([bell(note(d, 1), .16) for d in (4, 2, 0)])
    safe = [np.concatenate([bell(880 * 2 ** (k / 12), .09), bell(1320 * 2 ** (k / 12), .5)]) for k in range(6)]
    clk = [bell(f, .07) * .6 + drum(f * .8, f * .5, .07, 60, .5) for f in (900, 1100, 1350, 1600)]
    score(mu, 0, show.start[1] / X.FPS, 104, 4, 1)
    fx.add(0, boom, .7)
    for q in (2.5, 5.0):
        fx.add(q - .35, whoosh, .35)
        fx.add(q, boom, .45)
    for k, zn in enumerate(show.z):
        z = zn.z
        final = k == len(show.z) - 1
        c0, z0, z1 = (show.start[j] / X.FPS for j in (1 + 2 * k, 2 + 2 * k, 3 + 2 * k))
        fx.add(c0, boom, .8)
        fx.add(c0 + .9, whoosh, .3)
        dr = noise(z0 - c0, 40, 320) * np.linspace(.2, 1, int((z0 - c0) * SR)).astype(np.float32)
        mu.add(c0, dr, .16)
        for j in range(8):                                              # drum roll into the start
            fx.add(z0 - .8 + j * .1, drum(190, 80, .2, 14), .10 + .03 * j)
        door = next(e[0] for e in z["events"] if e[1] == "door")
        td = show.film_time(k, door)
        end = show.film_time(k, show.slow[0]) if final else z1
        score(mu, z0, end, WORLD.MUSIC["bpm"] + 6 * k, k, 7 + k)
        if final:                                                        # slow motion: only a heartbeat and a held breath
            q = end
            while q < td - .2:
                fx.add(q, drum(75, 42, .35, 9, .1), .9)
                fx.add(q + .22, drum(70, 40, .35, 9, .1), .6)
                q += .8
        # rumble that grows as the danger gets close
        fr = z["frames"]
        near = np.array([max(0, 1 - (min(b[0] for b in f["b"].values()) - f["d"]) / 700) if f["b"] else 0 for f in fr[::6]], np.float32)
        at = np.array([show.film_time(k, j * 6) for j in range(len(near))]) - z0
        n = int((z1 - z0) * SR)
        band = WORLD.BAND[z["key"]]
        loop = noise(6, *band)
        m = SR // 2                                                      # a loop without a click
        loop[:m] = loop[:m] * np.linspace(0, 1, m) + loop[-m:] * np.linspace(1, 0, m)
        loop = np.tile(loop[:-m], n // (len(loop) - m) + 1)[:n]
        tt = np.arange(n) / SR
        if z["key"] == "scarab":
            loop = loop * (.55 + .45 * np.sin(2 * np.pi * 27 * tt)).astype(np.float32)
        if z["key"] == "fire":
            loop = loop + (np.abs(noise(n / SR, 900)[:n]) > .72).astype(np.float32) * .5
        fx.add(z0, loop * np.interp(tt, at, near).astype(np.float32) ** 1.3, .30)
        # marbles knocking on things
        last = -9
        for j in range(4, len(fr) - 1, 2):
            if j - last < 5:
                continue
            for cc, b in fr[j]["b"].items():
                p, q = fr[j - 2]["b"].get(cc), fr[j - 4]["b"].get(cc)
                if p and q and abs(b[0] - fr[j]["cam"]) < 960:
                    hit = abs((b[1] - p[1]) - (p[1] - q[1])) + abs((b[0] - p[0]) - (p[0] - q[0]))
                    if hit > 11:
                        fx.add(show.film_time(k, j), clk[RNG.integers(4)], min(.20, .05 + hit / 260), (b[0] - fr[j]["cam"]) / 1300)
                        last = j
                        break
        ns = 0
        for f, e, cc, *_ in z["events"]:
            t = show.film_time(k, f)
            if e == "caught":
                fx.add(t, pop, .5, -.3)
                fx.add(t, squish, .5, -.3)
                fx.add(t + .12, sad, .22)
            elif e == "safe":
                fx.add(t, safe[ns % 6], .16, .2)
                ns += 1
            else:
                fx.add(t + .55, slam, .8)
    a = show.start[-2] / X.FPS
    for j, d in enumerate((0, 2, 4, 7, 7, 9, 11)):                       # winner
        fx.add(a + j * .13, bell(293.66 * 2 ** ([0, 4, 7, 12, 12, 16, 19][j] / 12), 1.2), .4)
    fx.add(a, boom, .7)
    for j in range(5):
        fx.add(a + 7 + j * .12, clk[j % 4], .4)
    score(mu, a + 1, secs - 1.2, 118, 3, 7)
    vo = np.zeros(mu.n, np.float32)
    for t, s, _ in clips:
        i = int(t * SR)
        s = s[:max(0, mu.n - i)]
        vo[i:i + len(s)] += s
    if clips:
        vo *= .30 / np.sqrt(np.mean(vo[np.abs(vo) > .02] ** 2)) * .62
    env = np.convolve(np.abs(vo[::441]) > .01, np.ones(30) / 30, "same")
    duck = 1 - .55 * np.minimum(1, np.interp(np.arange(mu.n) / 441, np.arange(len(env)), env) * 2)
    x = (mu.a[:mu.n] * duck[:, None] * .85 + fx.a[:mu.n] * (1 - (1 - duck[:, None]) * .5) + vo[:, None])
    f = int(1.2 * SR)
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    x = np.tanh(x * 1.05)
    w = wave.open(out, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((x * 32000).astype(np.int16).tobytes())


# ---------------------------------------------------------------- picture
def video(show, a, b, out, res):
    import skia
    k = res / 1080
    X.SCALE = k
    w, h = int(X.W * k), int(X.H * k)
    s = skia.Surface(w, h)
    c = s.getCanvas()
    c.scale(k, k)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(X.FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "1", "-pix_fmt", "yuv420p",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-bf", "2", "-g", "120", out], stdin=subprocess.PIPE)
    for i in range(a, b):
        c.save()
        show.draw(c, i)
        c.restore()
        ff.stdin.write(s.makeImageSnapshot().tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("encoding failed")


def thumbnail(show, out):
    """1280x720. The Mummy King in the middle grabs at the viewer; countries flee to both sides; three words."""
    import skia
    s = skia.Surface(1280, 720)
    c = s.getCanvas()
    c.scale(2 / 3, 2 / 3)
    P, OL = X.P, X.OL
    c.drawRect(skia.Rect.MakeWH(1920, 1080), P(0xFF000000, shader=X.rad((960, 430), 1150, [0xFF39E07A, 0xFF1C6B66, 0xFF2A1458, 0xFF150A30], [0, .35, .7, 1])))
    for k in range(20):
        a0 = k * math.pi / 10
        c.drawPath(X.path([(960, 430), (960 + 1600 * math.cos(a0), 430 + 1600 * math.sin(a0)),
                           (960 + 1600 * math.cos(a0 + .14), 430 + 1600 * math.sin(a0 + .14))]), P(0xFFB9FFD0, alpha=.13))
    for sx in (-1, 1):                                                      # arms reach out over the runners
        c.save()
        c.translate(960 + sx * 590, 400)
        c.scale(sx, 1)
        c.rotate(-16)
        c.scale(1.3, 1.3)
        X.hand(c, 1)
        c.restore()
    c.save()
    c.clipRect(skia.Rect.MakeWH(1920, 1080))
    c.translate(960 + 460 * .92, 0)
    X.mummy(c, 0, 1.31, .92, hands=False)
    c.restore()
    run = [("BR", 500, 715, 122, -.25), ("JP", 275, 655, 104, .2), ("IN", 118, 800, 104, -.1),
           ("US", 1420, 715, 122, .2), ("DE", 1645, 655, 104, -.2), ("FR", 1802, 800, 104, .1)]
    for cc, x, y, r, a in run:
        c.drawCircle(x, y, r * 1.15, P(0xFFFFFFFF))
        sx = 1 if x < 960 else -1                                            # looking back at him
        show.balls.draw(c, cc, x, y, r, a, (.9 * sx, -.3), .95, 0)
    X.text(c, 960, 950, "DON'T GET CAUGHT!", 210, 0xFFFFE21F, max_w=1560)
    s.makeImageSnapshot().save(out, skia.kPNG)


def loud(wav, target=-14.0):
    """The filter that brings the sound to YouTube's level."""
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    now = float(e.rsplit("I:", 1)[1].split()[0])
    return LOUD % round(target - now + 0.3, 1)


def join(out, names, sound, total):
    """Puts the parts and the sound together and checks that nothing is missing."""
    with open(os.path.join(out, "parts.txt"), "w") as f:
        f.writelines(f"file '{os.path.abspath(n)}'\n" for n in names)
    film = os.path.join(out, "escape.mp4")
    af = ["-c:a", "copy"] if sound.endswith(".m4a") else ["-af", loud(sound), "-ar", "48000", "-c:a", "aac", "-b:a", "256k"]
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(out, "parts.txt"), "-i", sound,
                           "-map", "0:v", "-map", "1:a", "-c:v", "copy", *af, "-movflags", "+faststart", film])
    n = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", film], text=True)
    if int(n.strip().strip(",")) != total:
        raise RuntimeError(f"the film has {n.strip()} frames, not {total}")
    print("film ready:", film, total, "frames", flush=True)


def ship_thumbnail(show, out):
    """1280x720: the kraken fills the picture, one tiny red lifeboat full of scared countries in front of it."""
    import skia
    import world_ship as WS
    s = skia.Surface(1280, 720)
    c = s.getCanvas()
    c.scale(2 / 3, 2 / 3)
    P, OL = X.P, X.OL
    c.drawRect(skia.Rect.MakeWH(1920, 1080), P(0xFF000000, shader=X.lin((0, 0), (0, 1080), [0xFF071436, 0xFF155A8C, 0xFF35D0D8], [0, .55, 1])))
    c.drawCircle(960, 380, 900, P(0xFFFFFFFF, shader=X.rad((960, 380), 900, [0xAA6AF0FF, 0x0035D0D8])))
    WS.bolt(c, 170, 0, 5, wide=1.3)
    WS.bolt(c, 1760, 0, 8, wide=1.3)
    col, dark = 0xFFB0368E, 0xFF5E1660
    for sx in (-1, 1):
        for y0, x1, y1, ph in ((420, 760, 60, 1), (560, 850, 330, 2.2)):
            pts = WS.arm(300, y0, x1, y1, .4, ph, -1)
            WS.tentacle(c, [(960 + sx * x, y) for x, y in pts], 92, 24, col, dark, -sx)
    c.save()
    c.translate(960, 545)
    c.scale(1.06, .92)
    WS.kraken_head(c, 1.05, (0, .9))
    c.restore()
    for j, (y, cc) in enumerate(((770, 0xFF1F8FC8), (850, 0xFF1670A8), (950, 0xFF0C4E84))):
        w = [(q * 60 - 40, y + 20 * math.sin(q * .9 + j * 2)) for q in range(35)]
        c.drawPath(X.path(w + [(2000, 1100), (-60, 1100)]), P(cc))
        c.drawPath(X.path(w, False), P(0xFFE8FBFF, stroke=9))
        if j == 0:
            for cc2, x, r, a in (("BR", 700, 92, -.2), ("US", 872, 104, .15), ("IN", 1050, 100, -.1), ("DE", 1222, 92, .2)):
                c.drawCircle(x, 748, r * 1.15, P(0xFFFFFFFF))
                show.balls.draw(c, cc2, x, 748, r, a, (.05, -.9), .95, 0)
            b = X.path([(540, 790), (1380, 790), (1270, 945), (650, 945)])
            c.drawPath(b, P(OL, stroke=30))
            c.drawPath(b, P(0xFFF0402A))
            c.drawLine(556, 806, 1364, 806, P(0xFFFFFFFF, stroke=26))
    X.text(c, 960, 965, "1 LIFEBOAT!", 200, 0xFFFFE21F, max_w=1300)
    s.makeImageSnapshot().save(out, skia.kPNG)


WORLDS = {"pyramid": ("world_pyramid", "PYRAMID", "PARTS", "thumbnail"), "ship": ("world_ship", "SHIP", "SHIP_PARTS", "ship_thumbnail")}


def main():
    global WORLD
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--world", default="pyramid", choices=sorted(WORLDS))
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--res", type=int, default=1440)
    ap.add_argument("--only")
    ap.add_argument("--frames")
    ap.add_argument("--race", help="use this saved race (.pkl.xz) instead of simulating")
    ap.add_argument("--shard", help="i/n: render only this share of the parts (several machines)")
    ap.add_argument("--join", help="finished sound file: only put the parts in out_dir together")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    o = ap.parse_args()
    mod, zones, parts, thumb = WORLDS[o.world]
    WORLD = importlib.import_module(mod)
    X.use_world(WORLD)
    os.makedirs(o.out, exist_ok=True)
    pk = os.path.join(o.out, f"race{o.seed}.pkl")
    if o.race and not os.path.exists(pk):
        open(pk, "wb").write(lzma.open(o.race).read())
    if not os.path.exists(pk):
        pickle.dump(sim.run_show(o.seed, roster(), getattr(sim, zones), parts=getattr(sim, parts)), open(pk, "wb"))
    X.SCALE = o.res / 1080
    show = X.Show(pickle.load(open(pk, "rb")), WORLD.TITLE, WORLD.WORD)
    if o.frames:
        a, b = map(int, o.frames.split(":"))
        return video(show, a, b, os.path.join(o.out, f"part_{a:06d}.mp4"), o.res)
    if o.only in (None, "thumb"):
        globals()[thumb](show, os.path.join(o.out, "thumb.png"))
    if o.only in (None, "audio"):
        lines = script(show)
        clips = speak(lines, os.path.join(o.out, "voice"))
        json.dump([(round(t, 2), s) for t, _, s in clips], open(os.path.join(o.out, "lines.json"), "w"), indent=0)
        audio(show, os.path.join(o.out, "sound.wav"), clips)
    if o.only in (None, "video"):
        step = 20 * X.FPS                                                   # short parts, so a stopped render can go on
        todo = [(a, min(show.total, a + step)) for a in range(0, show.total, step)]
        names = [os.path.join(o.out, f"part_{a:06d}.mp4") for a, _ in todo]
        if o.join:
            return join(o.out, names, o.join, show.total)
        if o.shard:
            i, n = map(int, o.shard.split("/"))
            todo, names = todo[i::n], names[i::n]
        todo = [q for q, n in zip(todo, names) if not os.path.exists(n + ".ok")]
        run = []
        while todo or run:
            while todo and len(run) < o.jobs:
                a, b = todo.pop(0)
                run.append((a, subprocess.Popen(["python3", os.path.abspath(__file__), o.out, "--world", o.world, "--seed", str(o.seed), "--res", str(o.res),
                                                 "--frames", f"{a}:{b}"])))
            a, p = run.pop(0)
            if p.wait():
                raise RuntimeError(f"part {a} failed")
            open(os.path.join(o.out, f"part_{a:06d}.mp4.ok"), "w").close()
            print("part", a, "of", show.total, flush=True)
        if not o.shard:
            join(o.out, names, os.path.join(o.out, "sound.wav"), show.total)


if __name__ == "__main__":
    main()
