"""Secret Santa 3 in clay: the times, the words and the sound.
  python clay_santa3_finish.py times VOICE_DIR          writes clay_santa3.json for clay_santa3.py
  python clay_santa3_finish.py FRAMES_DIR VOICE_DIR out.mp4 [--youtube]      ... FRAMES_DIR VOICE_DIR DIR --still 3 60      ... --cover cover.jpg out.jpg"""
import json
import math
import os
import sys

import skia

import escape as X
import stats_reel as R
from plush_boxes_finish import encode, ending, picture, shade
from santa_reel import YEL, bubble
from stats_reel import pop

FPS, ANIM = 24, 12                                                   # clay moves 12 times a second, like real stop motion
SAY = {"s3": "Secret Santa, part three! This time, you picked the countries!", "s30a": "America has a gift for the Philippines.", "s30b": "The biggest burger in the world!",
       "s31a": "The Philippines picks Finland.", "s31b": "A karaoke machine!", "s32a": "Now, Finland has to surprise Morocco.", "s32b": "A sauna, for the desert!",
       "s33a": "Morocco picks Czechia.", "s33b": "A glass of hot mint tea!",
       "s34a": "And Czechia picks America.", "s34b": "A very, very small car!", "s39": "Who is next? Comment your country!"}
ROUNDS = [("US", "PH", "GIANT BURGER", "WHERE IS THE RICE?!"), ("PH", "FI", "KARAOKE MACHINE", "PLEASE... NO!"),
          ("FI", "MA", "A SAUNA", "IT'S ALREADY 45°!"), ("MA", "CZ", "HOT MINT TEA", "THIS IS NOT BEER!"),
          ("CZ", "US", "A TINY CAR", "WHERE IS THE REST?!")]
HOLD = [1.9, 2.1, 1.9, 1.9, 2.1]


class Show:
    name, ask, sub, youtube = "santa", "WHO IS NEXT?", "COMMENT YOUR COUNTRY", False

    def __init__(self, voice, youtube=False):
        d = {k: len(R.wav(f"{voice}/{k}.wav")) / R.M.SR for k in SAY}
        self.youtube = youtube
        g = lambda t: math.ceil(t * ANIM) / ANIM                     # noqa: E731
        self.t0 = g(d["s3"] + .2)
        self.say, self.r, self.ev = [(.05, "s3")], [], [(.15, "tick", 0), (.5, "tick", 2), (.9, "tick", 3), (1.15, "tick", 4), (1.4, "win", 0)]
        t = self.t0
        for k in range(len(ROUNDS)):
            opn = g(t + d[f"s3{k}a"] + .2)
            react = g(opn + d[f"s3{k}b"] + .05)
            end = g(react + HOLD[k])
            self.r.append((t, opn, react, end))
            self.say += [(t + .08, f"s3{k}a"), (opn, f"s3{k}b")]
            self.ev += [(t, "whoosh", 0), (t + .3, "thud", 1), (opn, "win", 0), (react, "fail", 0)]
            t = end
        self.run = t
        self.say.append((t + .2, "s39"))


def words(c, s, t):
    if t >= s.run:
        return ending(c, s, t - s.run)
    shade(c, 760, .5)
    if t < s.t0:
        X.text(c, 540, 215, "SECRET SANTA", 150 * (1 + .1 * max(0, 1 - t / .2)), max_w=980)
        X.text(c, 540, 365, "PART 3", 120 * pop(t, .25), YEL)
        X.text(c, 540, 500, "YOU PICKED THE COUNTRIES!", 80 * pop(t, 1.5), max_w=980)
        return
    k = max(j for j, q in enumerate(s.r) if q[0] <= t + 1e-6)
    a, opn, react, _ = s.r[k]
    g, r, what, says = ROUNDS[k]
    X.text(c, 540, 205, f"{X.NAME[g].upper()}  PICKS", 88 * (pop(t, a, .2) or .01), max_w=960)
    X.text(c, 540, 325, X.NAME[r].upper(), 128 * (pop(t, a + .1, .25) or .01), YEL, max_w=960)
    if t > opn:
        X.text(c, 540, 480, what, 120 * pop(t, opn, .25), 0xFF7CF29A, max_w=980)
    if t > react:
        bubble(c, 660, 690, says, pop(t, react, .25), (60, 130), 62)


def frame(s, src, n):
    f = picture(os.path.join(src, f"{index(s, n):05d}.jpg"))
    words(f.getCanvas(), s, n / FPS)
    return f


def index(s, n):
    q, story = n * ANIM // FPS, round(s.run * ANIM)
    return q if q < story else story + (q - story) % ANIM


def main():
    if sys.argv[1] == "times":
        s = Show(sys.argv[2])
        json.dump({"t0": s.t0, "rounds": s.r, "run": s.run}, open("clay_santa3.json", "w"))
        print(s.t0, s.r, s.run, round(s.run * ANIM) + ANIM, "pictures")
        return
    if sys.argv[1] == "--cover":
        f = picture(sys.argv[2])
        c = f.getCanvas()
        shade(c, 900)
        X.text(c, 540, 420, "WORST GIFT", 170, max_w=960)
        X.text(c, 540, 620, "EVER?", 280, YEL, max_w=960)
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
