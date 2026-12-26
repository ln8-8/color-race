"""Words, places and sound for the glass marble race.
  python glass_race_finish.py FRAMES_DIR VOICE_DIR out.mp4      ... FRAMES_DIR VOICE_DIR DIR --still 3 60      python glass_race_finish.py lines l.json"""
import json
import math
import os
import sys

import numpy as np
import skia

import escape as X
import glass_race_sim as G
import stats_reel as R
from plush_boxes_finish import encode, picture, shade
from santa_reel import WHITE, YEL
from stats_reel import CARD, ease, pop

FPS = G.FPS
SAY = {"r0": "Eight countries. One marble run. Who wins?", "r1": "Morocco takes the lead!", "r2": "Brazil is first!", "r3": "Now it's Mexico!", "r4": "Morocco is back!",
       "r5": "Here comes the finish!", "r6": "Morocco wins!", "r9": "Did you pick the winner? Comment your country!"}
AT = {"r0": .05, "r1": 3.4, "r2": 11.5, "r3": 14.55, "r4": 17.0, "r5": 19.3, "r6": 21.5, "r9": 23.1}


class Show:
    name, youtube = "race", True

    def __init__(self):
        self.d = d = json.load(open(os.path.join(X.HERE, "glass_race.json")))
        self.S, self.X, self.cc = np.array(d["s"]), np.array(d["x"]), d["cc"]
        self.cam, self.see = G.camera(self.S, self.X)
        self.run = len(self.S) / FPS - CARD
        self.end = list(d["done"].values())[0]
        self.say = [(t, k) for k, t in AT.items()]
        self.ev = [(.2 + .13 * k, "tick", k) for k in range(8)] + [(1.7, "tock", 3), (self.end, "win", 0)] + [(t, "whoosh", 0) for t, _ in d["lead"][1:5]]
        self.ball = X.Balls()
        # places: finished marbles by time, the rest by distance; smoothed for the sliding
        t = np.arange(len(self.S)) / FPS
        done = np.array([d["done"].get(c, 1e9) for c in self.cc])
        key = np.where(t[:, None] >= done[None], 1000 - done[None], self.S)
        self.rank = np.argsort(np.argsort(-key, axis=1), axis=1).astype(float)
        k = np.ones(9) / 9
        self.slide = np.stack([np.convolve(np.pad(self.rank[:, i], 4, "edge"), k, "valid") for i in range(len(self.cc))], 1)

    def extra(self, fx):
        """Glass clicks, and marbles that roll on wood."""
        M = R.M
        last = -1
        for t, v, i in self.d["hits"]:
            if t - last < .03 or t > self.run + CARD - .5:
                continue
            last = t
            e = M.T(.09)
            fx.add(t, (M.bell(2300 + 170 * (i % 5), .09) * .6 + M.bell(3900 + 210 * i, .09) * .4) * np.exp(-e * 55), .10 + .26 * v, (i - 3.5) / 7)
        v = np.convolve(np.pad(np.maximum(0, np.diff(np.sort(self.S, 1)[:, -4:].mean(1))) * FPS, 6, "edge"), np.ones(12) / 12, "same")
        n = int((self.run + CARD - .1) * M.SR)
        a = np.resize(M.noise(3.0, 90, 520), n) * np.interp(np.arange(n) / M.SR, np.arange(len(v)) / FPS, v / 9)
        fx.add(0, a.astype(np.float32), .30)


def name(cc):
    return {"US": "USA"}.get(cc, X.NAME[cc]).upper()


def words(c, s, n):
    t = n / FPS
    f = min(n, len(s.S) - 1)
    shade(c, 640, .62)
    order = np.argsort(s.rank[f])
    if t < s.run:
        for j in (2, 1, 0):                                         # names over the first three
            i = order[j]
            if t < 2.3 or s.S[f][order[0]] - s.S[f][i] > 7:
                continue
            x, y, k = G.project(s.cam[f], s.see[f], G.LENS, s.X[f][i])
            if 560 < y < 1700 and 60 < x < 1020:
                X.text(c, min(900, max(180, x)), y + (-.52 if j else .50) * k, name(s.cc[i]), (62, 48, 42)[j], (YEL, WHITE, WHITE)[j])
    if t < 2.4:
        X.text(c, 540, 185, "PICK A COUNTRY!", 128 * (1 + .1 * max(0, 1 - t / .2)), max_w=980)
        for i, cc in enumerate(s.cc):
            q = pop(t, .1 + .1 * i, .25)
            if q > 0:
                s.ball.draw(c, cc, 100 + 126 * i, 345, 54 * q, look=(0, .5), t=t)
                X.text(c, 100 + 126 * i, 432, name(cc), 34 * q, max_w=118)
        X.text(c, 540, 560, "3" if t < .85 else "2" if t < 1.3 else "1" if t < 1.72 else "GO!", 130, YEL)
    elif t < s.end + .1:
        X.text(c, 540, 165, "WHO WINS?", 110, max_w=980)
        for i, cc in enumerate(s.cc):
            p = s.slide[f][i]
            r = 58 - 9 * min(1, p)
            x = 96 + 127 * p
            if p < .5:
                c.drawCircle(x, 325, r + 13, X.P(0xFFFFD23A))
            s.ball.draw(c, cc, x, 325, r, look=(0, .5), t=t)
        for p in range(8):
            X.text(c, 96 + 127 * p, 425, str(p + 1), 50 if p else 64, YEL if p == 0 else WHITE)
    else:
        w = order[0]
        q = pop(t, s.end + .1, .3)
        X.text(c, 540, 195, f"{name(s.cc[w])} WINS!", 150 * max(.01, q) * (1 + .03 * math.sin(t * 8)), YEL, max_w=980)
        gap = list(s.d["done"].values())
        X.text(c, 540, 335, f"BY ONLY {gap[1] - gap[0]:.2f} SECONDS", 84 * pop(t, s.end + .6, .25), max_w=980)
        v = t - (s.end + 1.7)
        if v > 0:
            X.text(c, 540, 490, "DID YOU PICK IT?", 92 * pop(v, 0, .25), max_w=980)
            X.text(c, 540, 610, "COMMENT YOUR COUNTRY", 80 * pop(v, .25, .25), 0xFF7CF29A, max_w=980)


def frame(s, src, n):
    f = picture(os.path.join(src, f"{min(n, len(s.S) - 1):05d}.jpg"))
    words(f.getCanvas(), s, n)
    return f


def main():
    if sys.argv[1] == "lines":
        json.dump(SAY, open(sys.argv[2], "w"))
        return
    src, voice, out = sys.argv[1:4]
    s = Show()
    if "--still" in sys.argv:
        for n in map(int, sys.argv[sys.argv.index("--still") + 1:]):
            frame(s, src, n).makeImageSnapshot().save(os.path.join(out, f"s{n:05d}.jpg"), skia.kJPEG, 92)
        return
    encode(s, voice, out, FPS, lambda n: frame(s, src, n))


if __name__ == "__main__":
    main()
