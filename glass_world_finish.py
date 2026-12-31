"""Words, places, narrator and sound for the big glass marble race (1920x1080).
  python glass_world_finish.py lines LINES.json VOICE_DIR      what the narrator says (run the voice, then the video)
  python glass_world_finish.py FRAMES_DIR VOICE_DIR out.mp4     ... FRAMES_DIR VOICE_DIR DIR --still 3 60"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
import skia

import escape as X
import escape_make as M
import glass_world_sim as G
from stats_reel import ease, pop, wav

W, H, FPS = 1920, 1080, G.FPS
YEL, WHITE, GREEN, RED = 0xFFFFD23A, 0xFFFFFFFF, 0xFF7CF29A, 0xFFFF6B5E
SMOOTH = skia.SamplingOptions(skia.CubicResampler.Mitchell())
NAMES = ("TOY HILL", "CANDY HILL", "ICE HILL", "NEON NIGHT: THE FINAL")
INTRO, CARDS, TAIL = 6.0, (0, 5.2, 5.0, 5.6), 11.0
LEADS = ("{} takes the lead!", "Now {} is first!", "{} jumps to the front!", "Here comes {}!", "{} is leading!")


def spoken(cc):
    n = X.NAME[cc].title().replace("&", "and").replace("Rep.", "Republic")
    return {"US": "The U.S.A.", "GB": "The U.K.", "AE": "The Emirates", "CD": "Congo", "CG": "Congo"}.get(cc, n)


def name(cc):
    return {"US": "USA", "GB": "UK"}.get(cc, X.NAME[cc]).upper()


class Show:
    def __init__(self, voice=None):
        self.r, self.total = G.load(os.path.join(X.HERE, "glass_world.npz"))
        self.rx, self.rt, self.rpos, self.rsee = G.replay(self.r[3])
        t, self.seg = INTRO, [("intro", 0.0, INTRO, 0)]
        first = self.r[3]["t"][0]
        self.cut = math.ceil((first + 1.3) * FPS) / FPS                # the final stops here for the replay
        for k, r in enumerate(self.r):
            if k:
                self.seg.append(("card", t, t + CARDS[k], k))
                t += CARDS[k]
            n = len(r["x"]) / FPS
            if k < 3:
                self.seg.append(("race", t, t + n, k))
                t += n
            else:
                self.seg.append(("race", t, t + self.cut, 3))
                t += self.cut
                q = len(self.rt) / FPS
                self.seg.append(("replay", t, t + q, 3))
                t += q
                self.seg.append(("win", t, t + n - self.cut, 3))
                t += n - self.cut
        self.secs = t
        self.at = {(kind, k): (a, b) for kind, a, b, k in self.seg}
        self.cam = [G.camera(k, r["x"], r["t"][0], r["shut"]) for k, r in enumerate(self.r)]
        self.rank = []
        for r in self.r:                                            # the order in every picture: who is home first, then who is furthest; the fallen last
            t_, x = np.arange(len(r["x"])) / FPS, r["x"]
            key = np.where(x[:, :, 2] > 0, -100, x[:, :, 1])
            for j, a in zip(r["done"], r["t"]):
                key[t_ >= a, j] = 1000 - a
            self.rank.append(key)
        self.win = self.r[3]["who"][self.r[3]["done"][0]]
        self.ball = X.Balls()
        self.lines()
        if voice:
            self.time(voice)

    def lines(self):
        """All the narrator could say: (time, importance, text)."""
        L = [(.15, 9, "One hundred ninety-seven countries. Four rounds. Only one winner. Find your flag!")]
        lead = 0
        for k, r in enumerate(self.r):
            a = self.at["race", k][0]
            n, q = len(r["who"]), G.QUOTA[k]
            if k:
                c = self.at["card", k][0]
                L.append((c + .2, 9, {1: "One hundred countries are still in. Is yours here?", 2: "Forty countries left. Find your flag!", 3: "Ten countries left. This is the final!"}[k]))
            L.append((a + .1, 8, ("Round one! The first one hundred go on.", "Round two, candy hill! Watch out for the holes!", "Round three, ice hill! Only ten go on.", "Three, two, one, go!")[k]))
            for t, j in r["lead"]:
                if t > 4 and t < r["t"][0] - 1.2:
                    L.append((a + t, 4 if k < 3 else 6, LEADS[lead % len(LEADS)].format(spoken(r["who"][j]))))
                    lead += 1
            f = sorted((v[0], int(j)) for j, v in r["fell"].items())
            for t, j in f[:1] + f[6:7] + f[16:17] + f[27:28]:
                L.append((a + t + .1, 5, f"{spoken(r['who'][j])} falls into the hole!"))
            if k < 3:
                L.append((a + r["t"][0] + .1, 8, f"{spoken(r['who'][r['done'][0]])} is safe!"))
                if k < 2:
                    L.append((a + r["t"][q // 2 - 1], 7, ("Fifty are safe. Fifty places left!", "Twenty are safe. Twenty places left!")[k]))
                    L.append((a + r["t"][q - 11], 7, "Only ten places left!"))
                L.append((a + r["shut"] + .1, 9, ("The gate is closed! Ninety-seven countries are out.", "Closed! Sixty countries go home.", "Closed! We have our ten finalists.")[k]))
        a = self.at["race", 3][0]
        L += [(a + 16.5, 5, "Who will win? Say your country now!"), (a + 21.5, 5, "They are so close!")]
        a, b = self.at["replay", 3]
        L += [(self.at["race", 3][0] + self.r[3]["t"][0] + .05, 10, "Wow! What a finish!"), (a + .3, 9, "Look at that again, in slow motion."),
              (b + .1, 10, f"{spoken(self.win)} wins the glass marble race!"), (b + 4.0, 9, "Where did your country finish? Tell us in the comments, and subscribe for the next race!")]
        self.all = sorted(L)

    def time(self, voice):
        """Lines that fit: the important ones first."""
        ids = {}
        for t, p, s in self.all:
            ids.setdefault(s, f"v{len(ids):02d}")
        self.ids = ids
        got = []
        for t, p, s in sorted(self.all, key=lambda q: (-q[1], q[0])):
            path = f"{voice}/{ids[s]}.wav"
            d = len(wav(path)) / M.SR
            if all(t + d + .2 < a or t > b + (.2 if p > 6 else .9) for a, b, _, _ in got):
                got.append((t, t + d, path, s))
        self.say = sorted(got)


# ---------------------------------------------------------------- the picture
def shade(c, a=.62):
    c.drawRect(skia.Rect.MakeWH(W, 230), X.P(0xFF100A2A, shader=X.lin((0, 0), (0, 230), [int(255 * a) << 24 | 0x100A2A, int(170 * a) << 24 | 0x100A2A, 0x00100A2A], [0, .55, 1])))


def panel(c, x, y, w, h, col=0xB8120C2E):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 26, 26), X.P(col))


def tag(c, s, who, x, y, k, col, size):
    """A name over a marble."""
    if 150 < x < 1770 and (y - k > 245 if 360 < x else y - k > 420) and y < 1040:
        X.text(c, x, y - .62 * k, name(who), size, col, max_w=360)


def race(c, s, k, t, clean=False):
    r = s.r[k]
    f = min(len(r["x"]) - 1, int(t * FPS + .5))
    key, x = s.rank[k][f], r["x"][f]
    order = np.argsort(-key, kind="stable")
    home = sum(a <= t for a in r["t"])
    q, n = G.QUOTA[k], len(r["who"])
    pos, see = s.cam[k][0][f], s.cam[k][1][f]
    if t > G.GATE + .7:
        if home < 3 or k == 3:
            put = []
            for a, j in enumerate(order[:3]):
                p = G.project(pos, see, (x[j][0], x[j][1], G.RAD))
                if x[j][2] == 0 and x[order[0]][1] - x[j][1] < 9 and all(abs(p[0] - u) > 330 or abs(p[1] - v) > 62 for u, v in put):     # names never cover each other
                    put.append(p[:2])
                    tag(c, s, r["who"][j], *p, YEL if a == 0 else WHITE, (52, 42, 38)[a])
    for j, (ft, hx, hs) in r["fell"].items():                      # OUT!
        v = t - ft
        if 0 < v < 1.0:
            px, py, m = G.project(pos, see, (hx, hs, .4))
            if 60 < px < W - 60 and 200 < py < H:
                X.text(c, px, py - 40 - 60 * v, f"{name(r['who'][int(j)])} OUT!", 44 * pop(v, 0, .15), RED, max_w=420)
    shade(c)
    X.text(c, 960, 62, f"ROUND {k + 1}: {NAMES[k]}" if k < 3 else "THE FINAL: 10 COUNTRIES", 68, max_w=1000)
    out = r["shut"]
    if t > out + .05 and k < 3:
        X.text(c, 960, 168, "GATE CLOSED!", 120 * pop(t, out + .05, .25), RED)
    elif home and k < 3:
        X.text(c, 960, 152, f"SAFE: {home} / {q}", 84, GREEN)
    elif t < G.GATE + .9 and t > .1:
        X.text(c, 960, 160, "GO!" if t > G.GATE else "READY...", 100 * pop(t, G.GATE if t > G.GATE else .1, .2), YEL)
    else:
        X.text(c, 960, 142, f"FIRST {q} GO ON" if k < 3 else "ONLY ONE WINS", 58, YEL)
    if t > G.GATE + .7 and not (k == 3 and home):                   # the first five
        panel(c, 24, 20, 318, 380)
        X.text(c, 183, 53, "TOP 5", 40, YEL)
        for a, j in enumerate(order[:5]):
            y = 108 + 62 * a
            X.text(c, 58, y, str(a + 1), 40, YEL if a == 0 else WHITE)
            s.ball.draw(c, r["who"][j], 108, y, 25, eyes=False)
            X.text(c, 145, y, name(r["who"][j]), 34, WHITE, align="l", max_w=185)
    left = n - sum(v[0] <= t for v in r["fell"].values())
    panel(c, 1640, 30, 250, 120)
    X.text(c, 1765, 66, "STILL IN", 36)
    X.text(c, 1765, 116, str(q if t > out else left), 66, YEL)


def card(c, s, k, t):
    """Who is still in."""
    who = [s.r[k]["who"][j] for j in range(len(s.r[k]["who"]))]
    who.sort(key=lambda a: X.NAME[a])
    c.drawRect(skia.Rect.MakeWH(W, H), X.P(int(0xD8 * min(1, t / .25)) << 24 | 0x140C34))
    X.text(c, 960, 80, f"{len(who)} COUNTRIES ARE STILL IN", 96 * pop(t, .05, .25), YEL, max_w=1700)
    n = len(who)
    cols, r, fs = {100: (17, 40, 21), 40: (10, 62, 30), 10: (5, 118, 52)}[n]
    rows = math.ceil(n / cols)
    dx, dy = 1840 / cols, (820 if n > 10 else 760) / rows
    for i, cc in enumerate(who):
        row = i // cols
        m = min(cols, n - row * cols)
        x, y = 960 + (i % cols - (m - 1) / 2) * dx, 215 + dy * row + (30 if n == 10 else 0) + (r * .4 if n < 100 else 0)
        q = pop(t, .15 + .8 * i / n, .25)
        if q > 0:
            s.ball.draw(c, cc, x, y, r * q, look=(0, .3), t=t)
            X.text(c, x, y + r * 1.42, name(cc), fs * q, max_w=dx - 8)
    if t > 2.2:
        X.text(c, 960, 1035, "PAUSE AND FIND YOURS!" if n > 10 else "WHO WINS?", 58 * pop(t, 2.2, .25), GREEN)


def confetti(c, t, seed=5):
    rng = np.random.default_rng(seed)
    for i in range(150):
        x, sp, ph, w = rng.uniform(0, W), rng.uniform(190, 380), rng.uniform(0, 1300), rng.uniform(10, 22)
        y = -60 + ph * -.6 + sp * t
        if -30 < y < H + 30:
            c.save()
            c.translate(x + 40 * math.sin(t * 2 + i), y)
            c.rotate(i * 40 + 160 * t)
            c.drawRect(skia.Rect.MakeXYWH(-w / 2, -w / 4, w, w / 2 * (.3 + .7 * abs(math.sin(t * 5 + i)))), X.P([0xFFFF4F7A, 0xFFFFD23A, 0xFF46C9FF, 0xFF7CF29A, 0xFFB48CFF][i % 5]))
            c.restore()


def picture(src, n, z=1.0, blur=0):
    f = skia.Surface(W, H)
    c = f.getCanvas()
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    p = skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur)) if blur else None
    c.drawImageRect(skia.Image.open(os.path.join(src, f"{n:05d}.jpg")), skia.Rect.MakeXYWH(-W / 2, -H / 2, W, H), SMOOTH, p)
    c.restore()
    return f


def frame(s, src, n):
    t = n / FPS
    kind, a, _b, k = next(q for q in reversed(s.seg) if q[1] <= t + 1e-6)
    v, r = t - a, s.r[k]
    i = int(v * FPS + .5)
    if kind == "intro":
        f = picture(src, 0, 1.22 - .22 * ease(v / INTRO))
        c = f.getCanvas()
        shade(c, .8)
        X.text(c, 960, 80, "197 COUNTRIES", 130 * (1 + .1 * max(0, 1 - v / .2)), max_w=1500)
        X.text(c, 960, 196, "4 ROUNDS. ONLY 1 WINNER.", 78 * pop(v, 1.6, .25), YEL)
        X.text(c, 960, 990, "FIND YOUR FLAG!", 110 * pop(v, 3.9, .25) * (1 + .03 * math.sin(v * 8)), GREEN)
    elif kind == "race":
        f = picture(src, r["at"] + min(i, len(r["x"]) - 1))
        c = f.getCanvas()
        if k == 3 and v > r["t"][0] + .15:
            shade(c)
            X.text(c, 960, 110, "PHOTO FINISH!", 150 * pop(v, r["t"][0] + .15, .2), YEL)
        else:
            race(c, s, k, v)
    elif kind == "card":
        q = s.r[k - 1]
        f = picture(src, q["at"] + len(q["x"]) - 1, 1.06, 14)
        card(f.getCanvas(), s, k, v)
    elif kind == "replay":
        i = min(i, len(s.rt) - 1)
        f = picture(src, s.total + i)
        c = f.getCanvas()
        x = s.rx[i]
        o = np.argsort(-np.where(x[:, 2] > 0, -9, x[:, 1]))[:2]
        for a_, j in reversed(list(enumerate(o))):
            tag(c, s, r["who"][j], *G.project(s.rpos[i], s.rsee[i], (x[j][0], x[j][1], G.RAD)), YEL if a_ == 0 else WHITE, 60)
        shade(c)
        if v % 1 < .7:
            c.drawCircle(90, 80, 24, X.P(RED))
        X.text(c, 135, 82, "REPLAY", 74, align="l")
        X.text(c, 960, 82, "SLOW MOTION", 74, YEL)
    else:
        f = picture(src, r["at"] + min(int((s.cut + v) * FPS + .5), len(r["x"]) - 1))
        c = f.getCanvas()
        confetti(c, v)
        shade(c, .7)
        X.text(c, 960, 100, f"{name(s.win)} WINS!", 170 * max(.01, pop(v, .1, .3)) * (1 + .02 * math.sin(v * 7)), YEL, max_w=1500)
        if v > 1.2:
            j = np.argsort(-s.rank[3][int(r["t"][0] * FPS)])[1]
            X.text(c, 960, 225, f"{name(r['who'][j])} WAS SO CLOSE!", 62 * pop(v, 1.2, .25))
        if v > 4.0:
            X.text(c, 960, 930, "WHERE DID YOUR COUNTRY FINISH?", 84 * pop(v, 4.0, .25), max_w=1700)
            X.text(c, 960, 1025, "COMMENT AND SUBSCRIBE", 66 * pop(v, 4.4, .25), GREEN)
    return f


# ---------------------------------------------------------------- the sound
def sound(s, out):
    """Original music (another key and speed in every round), marbles, effects and the narrator."""
    secs = s.secs
    mu, fx = M.Mix(secs), M.Mix(secs)
    kick, hat, clap = M.drum(150, 48, .3, 12, .3), M.noise(.05, 6000) * np.exp(-M.T(.05) * 70), M.noise(.16, 900, 5000) * np.exp(-M.T(.16) * 26)
    songs = {"intro": (0, 108, 0), 0: (0, 118, 1), 1: (4, 122, 1), 2: (-3, 114, 1), 3: (2, 130, 2), "card": (0, 100, 0), "replay": (2, 72, 0), "win": (5, 124, 2)}
    prog = ([(0, 4, 7), (-3, 0, 4), (5, 9, 12), (7, 11, 14)], [(0, 4, 7), (7, 11, 14), (-3, 0, 4), (5, 9, 12)], [(-3, 0, 4), (5, 9, 12), (0, 4, 7), (7, 11, 14)])
    for kind, a, b, k in s.seg:
        up, bpm, full = songs[k if kind == "race" else kind]
        note = lambda n, u=up: 220 * 2 ** ((n + u) / 12)           # noqa: E731
        st, n, ch = 30 / bpm, 0, prog[k % 3]
        while a + n * st < b - .05:
            t, bar = a + n * st, ch[n // 16 % 4]
            if full and n % 4 == 0 or full == 2 and n % 8 == 6:
                mu.add(t, kick, .55)
            if full and n % 8 == 4:
                mu.add(t, clap, .22)
            if full and n % 2:
                mu.add(t, hat, .10, .2)
            if n % 8 in (0, 3, 6):
                mu.add(t, M.bell(note(bar[0] - 12), .4), .34)
            if full or n % 2 == 0:
                mu.add(t, M.bell(note(bar[(n * 2 + n // 3 + n // 32) % 3] + (12 if n % 3 == 0 or n // 32 % 2 and n % 4 == 2 else 0)), .3), .15, -.3 if n % 2 else .3)
            n += 1
    whoosh = M.noise(.5, 300, 3000) * np.sin(np.pi * M.T(.5) / .5) ** 2
    thud = M.drum(140, 45, .5, 8, .5)
    for _kind, a, _b, _k in s.seg[1:]:
        fx.add(max(0, a - .15), whoosh, .35)
    n0 = 0
    for k, r in enumerate(s.r):
        a = s.at["race", k][0]
        last, stop = -1, s.cut if k == 3 else 1e9
        for t, v, i, _two in sorted(r["hits"]):                   # glass on glass
            if t - last < .045 or t > stop:
                continue
            last = t
            e = M.T(.08)
            fx.add(a + t, (M.bell(2100 + 130 * (i % 9), .08) * .6 + M.bell(3500 + 170 * (i % 7), .08) * .4) * np.exp(-e * 60), .05 + .14 * v, ((i * 7) % 11 - 5) / 8)
        m = min(len(r["x"]), int(stop * FPS) if k == 3 else 10 ** 9)
        sp = np.maximum(0, np.diff(np.sort(r["x"][:m, :, 1], 1)[:, -min(30, r["x"].shape[1]):].mean(1))) * FPS
        sp = np.convolve(np.pad(sp, 6, "edge"), np.ones(12) / 12, "same")
        n = int(m / FPS * M.SR)
        low, high = ((90, 520), (140, 700), (400, 1900), (110, 600))[k]
        fx.add(a, (np.resize(M.noise(3.0, low, high), n) * np.interp(np.arange(n) / M.SR, np.arange(len(sp)) / FPS, np.minimum(1.2, sp / 5))).astype(np.float32), .22)
        fx.add(a + G.GATE, M.drum(300, 120, .2, 20, .4), .6)       # the start gate
        for j, q in enumerate((.1, .6, 1.1)):
            fx.add(a + q, M.bell(660, .15), .3)
        fx.add(a + G.GATE, M.bell(990, .4), .4)
        if k < 3:
            fx.add(a + r["shut"], thud, .9)
            for j, t in enumerate(r["t"]):                          # one more is safe
                fx.add(a + t, M.bell(880 * 2 ** ((j % 12) / 12), .12), .07)
        for t, *_ in r["fell"].values():
            e = M.T(.4)
            fx.add(a + t, np.sin(2 * np.pi * np.cumsum(700 * np.exp(-e * 5) + 80) / M.SR) * np.exp(-e * 6), .22)
        n0 += 1
    a = s.at["race", 3][0] + s.r[3]["t"][0]
    b = s.at["win", 3][0]
    for t, g in ((a, .3), (b, .4), (b + .5, .3)):
        fx.add(t, thud, .5)
        for j, q in enumerate((12, 16, 19, 24, 28)):
            fx.add(t + j * .07, M.bell(220 * 2 ** ((q + 2) / 12), .6), g)
    cheer = M.noise(4.0, 700, 3800) * np.minimum(1, M.T(4.0) * 3) * np.exp(-M.T(4.0) * .8)
    fx.add(b, cheer, .16)
    if "--quiet" in sys.argv:                                       # no narrator: the crowd reacts instead
        s.say = []
        crowd = lambda d, up: M.noise(d, 500, 3200) * np.minimum(1, M.T(d) * up) * np.exp(-M.T(d) * 2.2 / d)      # noqa: E731
        for k in range(4):
            q, z = s.at["race", k][0], s.r[k]
            for t, g in [(G.GATE, .13), (z["t"][0], .15)] + ([(z["shut"], .16)] if k < 3 else []) + [(t, .06) for t, _j in z["lead"] if 4 < t < z["t"][0] - 1.2]:
                fx.add(q + t, crowd(2.2, 5), g)
    vo = np.zeros(mu.n, np.float32)
    for t, _e, path, _s in s.say:
        w, i = wav(path), int(t * M.SR)
        w = w[:mu.n - i]
        vo[i:i + len(w)] += w
    if s.say:
        vo *= .19 / np.sqrt(np.mean(vo[np.abs(vo) > .02] ** 2))
    env = np.convolve(np.abs(vo[::441]) > .01, np.ones(24) / 24, "same")
    duck = 1 - .55 * np.minimum(1, np.interp(np.arange(mu.n) / 441, np.arange(len(env)), env) * 2)[:, None]
    x = np.tanh((mu.a[:mu.n] * duck * .75 + fx.a[:mu.n] * (1 - (1 - duck) * .5) + vo[:, None]) * 1.05)
    x[-M.SR:] *= np.linspace(1, 0, M.SR)[:, None]
    w = wave.open(out, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(M.SR)
    w.writeframes((x * 32000).astype(np.int16).tobytes())


def part(a):
    src, voice, out, i0, i1 = a
    s = Show(voice)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-g", "48", out], stdin=subprocess.PIPE)
    for n in range(i0, i1):
        p.stdin.write(np.ascontiguousarray(frame(s, src, n).toarray(colorType=skia.kRGBA_8888_ColorType)).tobytes())
    p.stdin.close()
    return p.wait()


def main():
    if sys.argv[1] == "lines":
        s = Show()
        ids = {}
        for _t, _p, q in s.all:
            ids.setdefault(q, f"v{len(ids):02d}")
        json.dump({v: k for k, v in ids.items()}, open(sys.argv[2], "w"), indent=1)
        print(len(ids), "lines", round(s.secs, 1), "seconds", [(a, round(b, 1), k) for a, b, _c, k in s.seg])
        return
    src, voice, out = sys.argv[1:4]
    s = Show(voice)
    if "--still" in sys.argv:
        for q in sys.argv[sys.argv.index("--still") + 1:]:
            n = int(float(q) * FPS)
            frame(s, src, n).makeImageSnapshot().save(os.path.join(out, f"s{n:05d}.jpg"), skia.kJPEG, 92)
        return
    if "--say" in sys.argv:
        for q in s.say:
            print(round(q[0], 1), round(q[1], 1), q[3])
        return
    import multiprocessing as mp
    n = int(s.secs * FPS)
    cut = [n * i // 4 for i in range(5)]
    parts = [f"{out}.{i}.mp4" for i in range(4)]
    with mp.get_context("spawn").Pool(4) as p:
        jobs = p.map_async(part, [(src, voice, parts[i], cut[i], cut[i + 1]) for i in range(4)])
        sound(s, out + ".wav")
        assert not any(jobs.get())
    open(out + ".txt", "w").writelines(f"file '{os.path.abspath(q)}'\n" for q in parts)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", out + ".txt", "-i", out + ".wav", "-c:v", "copy", "-af", M.loud(out + ".wav"), "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", out], check=True)
    for q in (*parts, out + ".txt", out + ".wav"):
        os.remove(q)
    print(n, "pictures", round(s.secs, 1), "seconds")


if __name__ == "__main__":
    main()
