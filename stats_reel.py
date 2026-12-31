"""Statistic Reels (1080x1920, about 20 s) with countryballs and real World Bank numbers (data/wb/latest.json, CC BY 4.0).
  python stats_reel.py sizes|hundred|quiz out.mp4 --voice DIR [--still 1 5 9]      (python stats_reel.py lines l.json = the spoken lines)"""
import argparse
import json
import math
import multiprocessing as mp
import os
import subprocess
import wave

import numpy as np
import skia

import escape as X
import escape_make as M

W, H, FPS = 1080, 1920, 60
D = json.load(open(os.path.join(X.HERE, "data", "wb", "latest.json")))
SIZES = ["AM", "PT", "AU", "PL", "DE", "JP", "BR", "US", "CN", "IN"]
QUIZ = [("WHO HAS MORE PEOPLE?", "pop", "JP", "ET", "Who has more people? Japan, or Ethiopia?"),
        ("WHICH COUNTRY IS BIGGER?", "area", "DZ", "MX", "Which country is bigger? Algeria, or Mexico?"),
        ("WHERE DO PEOPLE LIVE LONGER?", "life", "US", "CR", "Where do people live longer? The U.S.A., or Costa Rica?"),
        ("WHO HAS MORE FOREST?", "forest", "JP", "BR", "Who has more forest, for its size? Japan, or Brazil?")]
SAY = {"sizes0": "What if countries were balls, and more people meant a bigger ball?", "sizes1": "Now look at China and India!",
       "sizes2": "Which country should be next? Tell me in the comments!",
       "hundred0": "What if the whole world was just one hundred people?", "hundred1": "Eighteen would be from India. Seventeen, from China.",
       "hundred2": "Only four, from the U.S.A.!", "hundred3": "Is your country in the jar? Tell me in the comments!",
       **{f"quiz{k}": q[4] for k, q in enumerate(QUIZ)}, "quiz9": "How many did you get right? Tell me in the comments!"}
BG = {"boxes": (0xFF140A44, 0xFF5B2BC4), "dark": (0xFF101436, 0xFF04061A), "santa": (0xFF12805A, 0xFF07382B), "sizes": (0xFF2B6CFF, 0xFF0D1F66), "hundred": (0xFFFF7A3C, 0xFF7A1450), "quiz": (0xFF8A3CFF, 0xFF1C0C5A)}
CARD = 4.0


def num(v, k):
    if k == "pop":
        return f"{v / 1e9:.2f} BILLION" if v >= 1e9 else f"{v / 1e6:.1f} MILLION" if v < 1e7 else f"{v / 1e6:.0f} MILLION"
    return {"area": f"{v / 1e6:.2f} MILLION KM²", "life": f"{v:.1f} YEARS", "forest": f"{v:.0f}% OF ITS LAND"}[k]


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def pop(t, a, d=.3):
    return X.back((t - a) / d) if t > a else 0


class Base:
    sub = "COMMENT BELOW"
    youtube = False                                                 # True: the ending for a YouTube Short, with no "more on YouTube"

    def __init__(self):
        self.balls, self.ev = X.Balls(), []

    def back(self, c, t):
        a, b = BG[self.name]
        c.drawRect(skia.Rect.MakeWH(W, H), X.P(a, shader=X.lin((0, 0), (0, H), [a, b])))
        for k in range(14):
            q = k * math.pi / 7 + t * .06
            c.drawPath(X.path([(540, 900), (540 + 1700 * math.cos(q), 900 + 1700 * math.sin(q)), (540 + 1700 * math.cos(q + .2), 900 + 1700 * math.sin(q + .2))]),
                       X.P(0xFFFFFFFF, alpha=.05))

    def frame(self, c, t):
        self.back(c, t)
        self.draw(c, min(t, self.run))
        if t > self.run:
            v = t - self.run
            c.drawRect(skia.Rect.MakeWH(W, H), X.P(0xFF0C0620, alpha=.86 * ease(v / .25)))
            c.translate(30, 30)                                     # clear of Instagram's own buttons and caption
            c.scale(.84, .84)
            up = 300 if self.youtube else 0
            card = ((.05, 470 + up, self.ask, 104, 0xFFFFE04A), (.25, 610 + up, self.sub, 88, 0xFFFFFFFF))
            if not self.youtube:
                card += (1.0, 1180, "MORE ON YOUTUBE", 104, 0xFFFFFFFF), (1.0, 1300, "LAST ONE WINS", 80, 0xFF78F0FF), (1.4, 1440, "LINK IN BIO", 112, 0xFFFFE04A)
            for at, y, s, z, col in card:
                if pop(v, at):
                    X.text(c, 540, y, s, z * pop(v, at), col, max_w=980)
            q = pop(v, .85) * (1 + .03 * math.sin(v * 7))
            if q and self.youtube:                                  # a speech bubble
                import santa_reel
                santa_reel.bubble(c, 540, 1140, "MY COUNTRY!", q, (0, 150), 104)
            elif q:
                c.save()
                c.translate(540, 930)
                c.scale(q * 1.2, q * 1.2)
                box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-125, -88, 250, 176), 50, 50)
                c.drawRRect(box, X.P(X.OL, stroke=20))
                c.drawRRect(box, X.P(0xFFF02020))
                c.drawPath(X.path([(-36, -50), (-36, 50), (54, 0)]), X.P(0xFFFFFFFF))
                c.restore()
            c.scale(1 / .84, 1 / .84)
            c.translate(-30, -30)
        if self.name in ("sizes", "hundred", "quiz"):
            X.text(c, 540, 1880, "DATA: WORLD BANK", 26, 0xB0FFFFFF, stroke=0)


class Sizes(Base):
    """Balls on one line, area = population; the camera zooms out as they get bigger."""
    name, ask = "sizes", "WHICH ONE NEXT?"

    def __init__(self):
        super().__init__()
        self.r = [math.sqrt(D["pop"][c][0] / 1e6) for c in SIZES]
        self.x, x = [], 0
        for k, r in enumerate(self.r):
            x += (r + self.r[k - 1] + .25 * r) if k else 0
            self.x.append(x)
        self.at = [-.3] + [1.7 + 1.5 * k for k in range(len(SIZES) - 1)]
        self.all = self.at[-1] + 1.9                                        # then: everybody in one picture
        self.run = self.all + 3.0
        self.say = [(.1, "sizes0"), (self.at[-2] - .3, "sizes1"), (self.run + .2, "sizes2")]
        self.ev = [(max(0, a), "thud", k) for k, a in enumerate(self.at)] + [(self.all, "whoosh", 0), (self.all + .7, "win", 0)]

    def draw(self, c, t):
        k = max(0, sum(a <= t + .35 for a in self.at) - 1)
        u = ease((t - self.at[k] + .35) / .7)
        p = max(0, k - 1)
        view = lambda j: (math.log((360 if j < 8 else 330) / self.r[j]), self.x[j] - (.28 * self.r[j] if j else 0))      # noqa: E731
        (z0, x0), (z1, x1) = view(p), view(k)
        z = math.exp(z0 + (z1 - z0) * u)
        # the point the camera looks at glides on the screen, so the new ball rolls in from the right
        cx = x0 + (x1 - x0) * u
        if t > self.all:
            q, lo, hi = ease((t - self.all) / .9), -self.r[0], self.x[-1] + self.r[-1]
            z, cx = math.exp(math.log(z) * (1 - q) + math.log(1000 / (hi - lo)) * q), cx + ((lo + hi) / 2 - cx) * q
        ground = 1420
        c.drawRect(skia.Rect.MakeLTRB(0, ground, W, H), X.P(0x50000000))
        c.drawRect(skia.Rect.MakeLTRB(0, ground, W, ground + 8), X.P(0xFFFFFFFF))
        for j in range(k + 1):
            r = self.r[j] * z
            x = 540 + (self.x[j] - cx) * z
            v = t - self.at[j]
            y = ground - r - (max(0, -v / .35) ** 2 * 900 if v < 0 else 0)
            if x + r < -20 or r < 1:
                continue
            sq = 1 - .10 * math.exp(-v * 7) * math.cos(v * 24) if v > 0 else 1
            c.save()
            c.translate(x, ground)
            c.scale(2 - sq, sq)
            self.balls.draw(c, SIZES[j], 0, y - ground, r, look=(-.8, .5) if j == k and k else (.9, -.5), fear=.7 if j < k and j >= k - 1 else 0, t=t)
            c.restore()
        X.text(c, 540, 190, "IF COUNTRIES WERE BALLS", 80, max_w=980)
        X.text(c, 540, 285, "MORE PEOPLE = BIGGER BALL", 54, 0xFFFFE04A)
        s = max(0, sum(a <= t for a in self.at) - 1)
        if t > self.at[0]:
            q = pop(t, self.at[s], .22)
            if t > self.all + .5:
                X.text(c, 540, 1530, "ARMENIA IS THE TINY ONE!", 100 * pop(t, self.all + .5), max_w=980)
                X.text(c, 540, 1650, f"1 INDIA = {D['pop']['IN'][0] / D['pop']['AM'][0]:.0f} ARMENIAS", 84 * pop(t, self.all + .8), 0xFFFFE04A, max_w=980)
                return
            X.text(c, 540, 1530, X.NAME[SIZES[s]].upper(), 120 * q, max_w=980)
            X.text(c, 540, 1650, num(D["pop"][SIZES[s]][0], "pop") + " PEOPLE", 72 * q, 0xFFFFE04A, max_w=980)


class Hundred(Base):
    """100 balls fall into a jar: each is 1% of the world."""
    name, ask = "hundred", "IS YOUR COUNTRY IN IT?"
    L, R, TOP, BOT, RAD = 100, 980, 760, 1600, 42

    def __init__(self):
        super().__init__()
        import pymunk
        p = D["pop"]
        order = sorted((c for c in p if c != "1W"), key=lambda c: -p[c][0])
        n = [(c, round(p[c][0] / p["1W"][0] * 100)) for c in order[:12]]
        rest = 100 - sum(k for _, k in n)
        self.groups, t = [], .15
        for c, k in n:
            d = 2.9 if c == "IN" else max(.72, k * .115)
            self.groups.append((t, d, c, k))
            t += d + (.35 if k > 5 else .06)
        self.groups.append((t, 3.0, None, rest))
        self.run = t + 3.0 + 1.3
        drops = []
        for a, d, c, k in self.groups:
            drops += [(a + d * j / k, c or order[12 + j]) for j in range(k)]
        sp = pymunk.Space()
        sp.gravity = (0, 2600)
        for q in (((self.L, -900), (self.L, self.BOT)), ((self.R, -900), (self.R, self.BOT)), ((self.L, self.BOT), (self.R, self.BOT))):
            s = pymunk.Segment(sp.static_body, *q, 14)
            s.friction, s.elasticity = .5, .2
            sp.add(s)
        rng, b, self.cc, self.pos = np.random.default_rng(3), [], [q[1] for q in drops], []
        for i in range(int(self.run * FPS) + 2):
            while len(b) < 100 and drops[len(b)][0] <= i / FPS:
                body = pymunk.Body(1, pymunk.moment_for_circle(1, 0, self.RAD))
                body.position = float(540 + rng.uniform(-300, 300)), 330.0
                body.velocity = 0, 700
                sh = pymunk.Circle(body, self.RAD + 3)
                sh.friction, sh.elasticity = .4, .25
                sp.add(body, sh)
                b.append(body)
            for _ in range(4):
                sp.step(1 / FPS / 4)
            self.pos.append([(q.position.x, q.position.y, q.angle) for q in b])
        self.drop = [q[0] for q in drops]
        self.ev = [(q + .3, "tick", k) for k, q in enumerate(self.drop)] + [(g[0], "whoosh", 0) for g in self.groups]
        self.say = [(.1, "hundred0"), (self.groups[1][0] - .25, "hundred1"), (self.groups[2][0] + 1.0, "hundred2"), (self.run + .2, "hundred3")]

    def draw(self, c, t):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(self.L, self.TOP - 120, self.R, self.BOT), 30, 30), X.P(0x30FFFFFF))
        P = self.pos[min(len(self.pos) - 1, int(t * FPS))]
        for (x, y, a), cc in zip(P, self.cc):
            if y > 420:
                self.balls.draw(c, cc, x, y, self.RAD, a * .25, look=(0, .3), t=t)
        c.drawPath(X.path([(self.L, self.TOP - 120), (self.L, self.BOT), (self.R, self.BOT), (self.R, self.TOP - 120)], False), X.P(0xFFFFFFFF, stroke=20, alpha=.9))
        c.drawRect(skia.Rect.MakeWH(W, 560), X.P(0xFF000000, shader=X.lin((0, 0), (0, 560), [BG["hundred"][0], BG["hundred"][0], BG["hundred"][0] & 0xFFFFFF], [0, .84, 1])))
        X.text(c, 540, 170, "IF THE WORLD WAS", 78, max_w=980)
        X.text(c, 540, 268, "100 PEOPLE", 112, 0xFFFFE04A)
        g = [q for q in self.groups if q[0] <= t]
        if g:
            a, d, cc, k = g[-1]
            q = pop(t, a, .22)
            m = min(k, sum(a - 1e-6 <= z <= t for z in self.drop)) if cc != "x" else k
            s = f"{m}  {X.NAME[cc].upper()}" if cc else f"{m}  EVERYONE ELSE"
            X.text(c, 540, 415, s, 108 * q, max_w=960)


class Quiz(Base):
    """Two countries, a countdown, the answer."""
    name, ask = "quiz", "HOW MANY DID YOU GET?"

    def __init__(self, dur=None):
        super().__init__()
        dur = dur or [3.4] * 4
        self.t0, t = [], .1
        for d in dur:
            self.t0.append((t, t + d + .15, t + d + .15 + 1.65))          # start, countdown, answer
            t = self.t0[-1][2] + 1.75
        self.run = t
        self.say = [(a[0], f"quiz{k}") for k, a in enumerate(self.t0)] + [(self.run + .2, "quiz9")]
        for a, b, r in self.t0:
            self.ev += [(a, "whoosh", 0), (r, "win", 0)] + [(b + j * .55, "tock", j) for j in range(3)]

    def draw(self, c, t):
        k = max(0, sum(a[0] <= t for a in self.t0) - 1)
        a, b, r = self.t0[k]
        title, key, l, rr, _ = QUIZ[k]
        v = {q: D[key][q][0] for q in (l, rr)}
        best = max(v, key=v.get)
        shown = t >= r
        X.text(c, 540, 180, f"QUESTION {k + 1} OF {len(QUIZ)}", 60, 0xFFFFE04A)
        X.text(c, 540, 300, title, 100, max_w=990)
        for s, cc in ((-1, l), (1, rr)):
            y = 660 if s < 0 else 1250
            slide = (1 - X.ease((t - a) / .35)) * 900 * s if k else 0
            win = shown and cc == best
            lose = shown and not win
            al = X.ease((t - r) / .2) if shown else 0
            box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(60 + slide, y - 235, 960, 470), 70, 70)
            c.drawRRect(box, X.P(0x55000000))
            if win:
                c.drawRRect(box, X.P(0xFF1FBF4A, alpha=al))
                c.drawRRect(box, X.P(0xFFFFFFFF, stroke=12))
            bounce = 28 * abs(math.sin((t - r) * 7)) if win else 0
            self.balls.draw(c, cc, 285 + slide, y - bounce, 165 * (1 + .08 * al if win else 1 - .15 * al if lose else 1), look=(.7, 0), fear=.8 if lose else 0, t=t)
            X.text(c, 735 + slide, y - (60 if shown else 0), X.NAME[cc].upper(), 84, max_w=500)
            if shown:
                X.text(c, 735, y + 60, num(v[cc], key), 66 * pop(t, r, .25), 0xFFFFE04A if win else 0xFFFFC0C0, max_w=510)
        if not shown:
            n = 3 - int((t - b) / .55) if t > b else 0
            q = 1 + .3 * (1 - ((t - b) / .55) % 1) if n else 1
            c.drawCircle(540, 955, 78 * q, X.P(X.OL))
            c.drawCircle(540, 955, 68 * q, X.P(0xFFFFE04A))
            X.text(c, 540, 955, str(max(1, n)) if n else "OR", (84 if n else 56) * q)
        c.drawRect(skia.Rect.MakeXYWH(0, 1560, W * min(1, t / self.run), 12), X.P(0xFFFFE04A))


BABBLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "babble")


def wav(path):
    w = wave.open(path)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return np.interp(np.arange(0, len(a), w.getframerate() / M.SR), np.arange(len(a)), a).astype(np.float32)


def make(kind, voice):
    show = _make(kind.removesuffix("-youtube"), voice)
    show.youtube = kind.endswith("-youtube")
    return show


def _make(kind, voice):
    if kind == "quiz":
        return Quiz([len(wav(f"{voice}/quiz{k}.wav")) / M.SR for k in range(4)])
    if kind == "santa":
        import santa_reel
        return santa_reel.Santa({k: len(wav(f"{voice}/{k}.wav")) / M.SR for k in santa_reel.SAY})
    if kind == "boxes":
        import boxes_reel
        return boxes_reel.Boxes({k: len(wav(f"{voice}/{k}.wav")) / M.SR for k in boxes_reel.SAY})
    if kind == "dark":
        import dark_reel
        return dark_reel.Dark({k: len(wav(f"{voice}/{k}.wav")) / M.SR for k in dark_reel.SAY})
    if kind == "santa2":
        import santa2_reel
        return santa2_reel.Santa2({k: len(wav(f"{voice}/{k}.wav")) / M.SR for k in santa2_reel.SAY})
    return {"sizes": Sizes, "hundred": Hundred}[kind]()


def sound(s, voice, out):
    """An original bouncy loop, effects and the narrator."""
    secs = s.run + CARD
    mu, fx = M.Mix(secs), M.Mix(secs)
    beat = 60 / 122
    note = lambda n: 220 * 2 ** (n / 12)                                          # noqa: E731
    chords = [(0, 4, 7), (-3, 0, 4), (5, 9, 12), (7, 11, 14)]
    xmas = s.name in ("santa", "dark")
    sleigh = sum(M.bell(f, .12) for f in (3100, 3730, 4410)) * np.exp(-M.T(.12) * 22)
    kick, hat, clap = M.drum(150, 48, .3, 12, .3), M.noise(.05, 6000) * np.exp(-M.T(.05) * 70), M.noise(.16, 900, 5000) * np.exp(-M.T(.16) * 26)
    n = 0
    while n * beat / 2 < secs - .4:
        t, bar = n * beat / 2, chords[n // 16 % 4]
        if n % 4 == 0:
            mu.add(t, kick, .55)
        if n % 8 == 4:
            mu.add(t, clap, .22)
        if n % 2:
            mu.add(t, hat, .10, .2)
        if xmas:
            mu.add(t, sleigh, .10 if n % 2 else .17, .25)
        if n % 8 in (0, 3, 6):
            mu.add(t, M.bell(note(bar[0] - 12), .4), .34)
        mu.add(t, M.bell(note(bar[(n * 2 + n // 3) % 3] + (12 if n % 3 == 0 else 0)), .3), .15, -.3 if n % 2 else .3)
        n += 1
    whoosh, thud = M.noise(.5, 300, 3000) * np.sin(np.pi * M.T(.5) / .5) ** 2, M.drum(140, 45, .5, 8, .5)
    for t, e, k in s.ev + [(s.run, "whoosh", 0)]:
        if e == "thud":
            fx.add(t, M.drum(210 / (1 + k * .22), 80 / (1 + k * .16), .35 + k * .06, 9 - k * .5, .4), .4 + .05 * k)
        elif e == "tick":
            fx.add(t, M.bell(note(12 + [0, 2, 4, 7, 9][k % 5]), .18), .16, ((k * 7) % 11 - 5) / 9)
        elif e == "fail":                                          # wah, wah, waah
            for j, q in enumerate((3, 2, 1, 0)):
                d = .24 if j < 3 else .75
                fx.add(t + j * .25, M.organ(note(q) * .5, d), .5)
        elif e == "click":                                         # the light switch
            fx.add(t, M.noise(.03, 1500, 9000) * np.exp(-M.T(.03) * 160), .9)
            fx.add(t + .012, M.drum(900, 300, .05, 60, .2), .5)
        elif e == "cash":                                          # a cash register
            for j, q in enumerate((2093, 2637, 3136)):
                fx.add(t + j * .06, M.bell(q, .35), .2)
        elif e == "munch":
            fx.add(t, M.noise(.11, 700, 4200) * np.exp(-M.T(.11) * 30) * (1 + np.sign(np.sin(M.T(.11) * 420))), .30, .15 * (-1) ** k)
        elif e == "tock":
            fx.add(t, M.bell(660 if k < 2 else 990, .2), .5)
        elif e == "win":
            fx.add(t, thud, .5)
            for j, q in enumerate((12, 16, 19, 24)):
                fx.add(t + j * .07, M.bell(note(q), .5), .33)
        else:
            fx.add(max(0, t - .1), whoosh, .3)
    if hasattr(s, "extra"):                                         # sounds of its own
        s.extra(fx)
    vo = np.zeros(mu.n, np.float32)
    for t, name in s.say:
        a, i = wav(os.path.join(BABBLE, name[1:] + ".wav") if name[0] == "~" else f"{voice}/{name}.wav"), int(t * M.SR)       # "~yay_a" = cartoon babble
        a = a[:mu.n - i]
        vo[i:i + len(a)] += a
    if s.say:
        vo *= (.12 if all(n[0] == "~" for _, n in s.say) else .19) / np.sqrt(np.mean(vo[np.abs(vo) > .02] ** 2))
    env = np.convolve(np.abs(vo[::441]) > .01, np.ones(24) / 24, "same")
    duck = 1 - .55 * np.minimum(1, np.interp(np.arange(mu.n) / 441, np.arange(len(env)), env) * 2)[:, None]
    for a, b in getattr(s, "hush", []):                             # the music holds its breath before the light
        mu.a[int(a * M.SR):int(b * M.SR)] *= .12
    x = np.tanh((mu.a[:mu.n] * duck * .8 + fx.a[:mu.n] * (1 - (1 - duck) * .5) + vo[:, None]) * 1.05)
    x[-M.SR // 2:] *= np.linspace(1, 0, M.SR // 2)[:, None]
    w = wave.open(out, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(M.SR)
    w.writeframes((x * 32000).astype(np.int16).tobytes())


def part(a):
    kind, voice, i0, i1, out = a
    show, s = make(kind, voice), skia.Surface(W, H)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "1", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        show.frame(s.getCanvas(), i / FPS)
        ff.stdin.write(s.makeImageSnapshot().tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("encoding failed")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["sizes", "hundred", "quiz", "santa", "santa2", "santa-youtube", "santa2-youtube", "dark", "dark-youtube", "boxes", "boxes-youtube", "lines"])
    ap.add_argument("out")
    ap.add_argument("--voice")
    ap.add_argument("--cover", help="only the cover, e.g. \"100|PEOPLE\"")
    ap.add_argument("--still", type=float, nargs="*")
    a = ap.parse_args()
    if a.kind == "lines":
        json.dump([{"id": k, "text": v, "voice": "am_puck", "speed": 1.08, "lang": "en-us"} for k, v in {**SAY, **__import__("santa_reel").SAY, **__import__("santa2_reel").SAY, **__import__("dark_reel").SAY, **__import__("boxes_reel").SAY}.items()], open(a.out, "w"))
        return
    show = make(a.kind, a.voice)
    if a.cover:
        import reel
        s = skia.Surface(W, H)
        if a.kind.startswith(("santa", "dark", "boxes")):
            __import__(a.kind.removesuffix("-youtube") + "_reel").cover(s.getCanvas(), show)
            s.makeImageSnapshot().save(a.out, skia.kJPEG, 92)
            return
        show.back(s.getCanvas(), 1)
        reel.cover(s.getCanvas(), show.balls, a.cover.split("|"), {"sizes": ["AM", "IN"], "hundred": ["CN", "BR"], "quiz": ["JP", "ET"]}[a.kind])
        s.makeImageSnapshot().save(a.out, skia.kJPEG, 92)
        return
    if a.still:
        for t in a.still:
            s = skia.Surface(W, H)
            show.frame(s.getCanvas(), t if t >= 0 else show.run + CARD + t)
            s.makeImageSnapshot().save(f"{a.out}_{t}.png")
        print(a.kind, "length", round(show.run + CARD, 1), [(round(t, 1), n) for t, n in show.say])
        return
    total = int((show.run + CARD) * FPS)
    n = os.cpu_count()
    step = math.ceil(total / n)
    with mp.get_context("spawn").Pool(n) as p:
        names = p.map(part, [(a.kind, a.voice, k, min(total, k + step), f"{a.out}.{k:05d}.mp4") for k in range(0, total, step)], 1)
    sound(show, a.voice, a.out + ".wav")
    open(a.out + ".txt", "w").write("".join(f"file '{os.path.abspath(q)}'\n" for q in names))
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-nostdin", "-f", "concat", "-safe", "0", "-i", a.out + ".txt", "-i", a.out + ".wav", "-map", "0:v", "-map", "1:a",
                           "-c:v", "copy", "-af", M.loud(a.out + ".wav"), "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", a.out])
    for q in names + [a.out + ".txt", a.out + ".wav"]:
        os.remove(q)


if __name__ == "__main__":
    main()
