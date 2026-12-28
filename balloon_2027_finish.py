"""New Year balloons: the times, the words and the sound.
  python balloon_2027_finish.py times VOICE_DIR          writes balloon_2027.json for balloon_2027.py
  python balloon_2027_finish.py FRAMES_DIR VOICE_DIR out.mp4 [--youtube]      ... FRAMES_DIR VOICE_DIR DIR --still 3 60      ... --cover cover.jpg out.jpg"""
import json
import math
import os
import sys

import numpy as np
import skia

import escape as X
import plush_boxes_finish as PB
import stats_reel as R
from plush_boxes_finish import encode, ending, picture
from santa_reel import YEL, bubble
from stats_reel import W, pop

FPS, LOOP = 24, 24
SAY = {"b": "Every country pops one balloon! What will twenty twenty-seven bring?", "b0a": "The U.K. goes first.", "b0b": "The sun! In London!",
       "b1a": "Egypt, your turn.", "b1b": "A penguin! In the desert!", "b2a": "Now, India.", "b2b": "A golden cup! Champion!",
       "b3a": "And Armenia gets the smallest balloon.", "b3b": "A party, for everyone! Happy New Year!", "b9": "What do you want in twenty twenty-seven?"}
ROUNDS = [("GB", "THE SUN!", "WHAT IS THAT?!"), ("EG", "A PENGUIN!", "HE NEEDS ICE!"), ("IN", "A GOLDEN CUP!", "YES! YES! YES!"), ("AM", "A PARTY!", "FOR EVERYONE!")]
HOLD = [1.6, 1.7, 1.6, 1.5]


def shade(c, h, a=.55):
    a *= .6 if h > 1000 else 1                                      # the golden numbers stay visible in the ending
    c.drawRect(skia.Rect.MakeWH(W, h), X.P(0xFF4A1060, shader=X.lin((0, 0), (0, h), [int(255 * a) << 24 | 0x4A1060, int(200 * a) << 24 | 0x4A1060, 0x004A1060], [0, .6, 1])))


PB.shade = shade                                                     # the ending uses it too


class Show:
    name, ask, sub, youtube = "newyear", "WHAT DO YOU WANT IN 2027?", "COMMENT YOUR COUNTRY", False

    def __init__(self, voice, youtube=False):
        d = {k: len(R.wav(f"{voice}/{k}.wav")) / R.M.SR for k in SAY}
        self.youtube = youtube
        g = lambda t: math.ceil(t * FPS) / FPS                       # noqa: E731
        t = self.t0 = g(d["b"] + .2)
        self.say, self.r, self.ev = [(.05, "b")], [], [(.15 + .22 * k, "tick", k) for k in range(4)]
        for k in range(4):
            bang = g(t + d[f"b{k}a"] + .65)                          # the balloon swells, then pops
            react = g(bang + .15 + d[f"b{k}b"] * (.8 if k == 3 else 1))
            end = g(react + HOLD[k])
            self.r.append((t, bang, react, end))
            self.say += [(t + .08, f"b{k}a"), (bang + .15, f"b{k}b")]
            self.ev += [(t, "whoosh", 0), (bang + .25, "win" if k > 1 else "thud", 1), (react, "win" if k > 1 else "fail", 0)]
            t = end
        self.run = t
        self.say.append((t + .15, "b9"))

    def extra(self, fx):
        """The balloons: a rubber squeak, then a bang."""
        for k, (_, bang, _, _) in enumerate(self.r):
            n = R.M.T(.42)
            f = 520 + 900 * (n / .42) ** 2 + 60 * np.sin(n * 95)
            fx.add(bang - .45, np.sin(2 * np.pi * np.cumsum(f) / R.M.SR) * np.sin(np.pi * n / .42) * .6, .13)
            fx.add(bang, R.M.noise(.22, 300, 9000) * np.exp(-R.M.T(.22) * 28), 1.0)
            fx.add(bang, R.M.drum(320, 70, .22, 22, .3), .8)


def words(c, s, t):
    if t >= s.run:
        return ending(c, s, t - s.run)
    shade(c, 700, .5)
    if t < s.t0:
        X.text(c, 540, 205, "POP YOUR BALLOON!", 122 * (1 + .1 * max(0, 1 - t / .2)), max_w=980)
        X.text(c, 540, 345, "WHAT WILL 2027 BRING?", 96 * pop(t, 1.3), YEL, max_w=980)
        return
    k = max(j for j, q in enumerate(s.r) if q[0] <= t + 1e-6)
    a, bang, react, _ = s.r[k]
    cc, what, says = ROUNDS[k]
    X.text(c, 540, 205, X.NAME[cc].upper() if cc != "GB" else "UK", 150 * (pop(t, a, .2) or .01), max_w=960)
    if t < bang:
        X.text(c, 540, 345, "GETS...", 96 * pop(t, a + .25, .2), YEL)
    else:
        X.text(c, 540, 355, what, 136 * pop(t, bang + .1, .22), 0xFF9CF7B0, max_w=980)
    if t > react:
        bubble(c, 650, 640 if k < 3 else 965, says, pop(t, react, .22), (60, 130), 66)


def frame(s, src, n):
    story = round(s.run * FPS)
    f = picture(os.path.join(src, f"{n if n < story else story + (n - story) % LOOP:05d}.jpg"))
    words(f.getCanvas(), s, n / FPS)
    return f


def main():
    if sys.argv[1] == "times":
        s = Show(sys.argv[2])
        json.dump({"t0": s.t0, "rounds": s.r, "run": s.run}, open("balloon_2027.json", "w"))
        print(s.t0, s.r, s.run, round(s.run * FPS) + LOOP, "pictures")
        return
    if sys.argv[1] == "--cover":
        f = picture(sys.argv[2])
        c = f.getCanvas()
        shade(c, 760)
        X.text(c, 540, 300, "WHAT WILL", 150, max_w=940)
        X.text(c, 540, 490, "2027 BRING?", 200, YEL, max_w=960)
        f.makeImageSnapshot().save(sys.argv[3], skia.kJPEG, 94)
        return
    src, voice, out = sys.argv[1:4]
    s = Show(voice, "--youtube" in sys.argv)
    if "--still" in sys.argv:
        for n in map(int, sys.argv[sys.argv.index("--still") + 1:]):
            frame(s, src, n).makeImageSnapshot().save(os.path.join(out, f"s{n:05d}.jpg"), skia.kJPEG, 92)
        return
    encode(s, voice, out, FPS, lambda n: frame(s, src, n))


if __name__ == "__main__":
    main()
