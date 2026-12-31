"""Pause the light 2 in a neon arcade: the times, the words and the sound.
  python neon_dark2_finish.py times VOICE_DIR          writes neon_dark2.json for neon_dark2.py
  python neon_dark2_finish.py FRAMES_DIR VOICE_DIR out.mp4 [--youtube]      ... FRAMES_DIR VOICE_DIR DIR --still 3 60      ... --cover cover.jpg out.jpg"""
import json
import math
import os
import sys

import skia

import escape as X
import stats_reel as R
from plush_boxes_finish import encode, ending, picture, shade
from plush_dark_finish import title
from santa_reel import YEL, bubble
from stats_reel import pop

FPS, LOOP = 30, 30
LIGHT = [.5, .25, .1]                                               # seconds of light in each round
SAY = {"n0": "What do countries do at the arcade, at night? Stop the video when the light is on!", "n1": "Round one. Easy!", "n2": "Round two. Faster!",
       "n3": "Round three. Good luck!", "n9": "Did you catch all three? Tell me who you saw!"}
HEAD = ["ROUND 1: EASY", "ROUND 2: FAST", "ROUND 3: IMPOSSIBLE"]
FOUND = [("CAUGHT!", "JAPAN IS THE PRIZE!"), ("CAUGHT!", "FRANCE IS IN LOVE!"), ("VERY SERIOUS", "GERMANY!!!")]
SAYS = ["I WANTED THE BEAR!", "WE ARE JUST FRIENDS!", "IT'S A FAST CAR!"]
AFTER = ["HELP ME OUT!", "YOU SAW NOTHING!", "I WAS WORKING!"]
TITLE, FILE, READY = ("WHAT DO COUNTRIES DO", "AT THE ARCADE?"), "neon_dark2.json", [800, 800, 1130]
BUBBLE, DROP = [(640, 640), (690, 730), (640, 560)], 60


class Show:
    name, ask, sub, youtube = "neon", "WHO DID YOU SEE?", "COMMENT BELOW", False

    def __init__(self, voice, youtube=False):
        d = {k: len(R.wav(f"{voice}/{k}.wav")) / R.M.SR for k in SAY}
        self.youtube, self.off = youtube, 1.85
        g = lambda t: math.ceil(t * FPS) / FPS                       # noqa: E731
        t = g(max(d["n0"] + .3, 4.0))
        self.say, self.ev, self.hush, self.r = [(.05, "n0")], [(self.off, "click", 0)], [], []
        for k in range(3):
            on = g(t + d[f"n{k + 1}"] + (1.0, 1.25, 1.6)[k])
            off = on + round(LIGHT[k] * FPS) / FPS
            end = g(off + (1.6, 1.6, 1.4)[k])
            self.say.append((t + .1, f"n{k + 1}"))
            self.ev += [(on, "click", 0), (off, "click", 0), (off + .25, "tick", 3)] + [(t + .6 + .45 * j, ("tick", "thud", "tick")[k], j) for j in range(3)]
            self.hush.append((on - .45, off + .1))
            self.r.append((t, on, off, end))
            t = end
        self.run = t
        self.say.append((t + .15, "n9"))
        if "--quiet" in sys.argv:                                   # no narrator: only the countries' own babble
            self.say = [(.2, "~happy_a"), (.75, "~laugh_b"), (1.2, "~talk_c"), (self.off + .15, "~huh_a"), (self.off + .7, "~ooh_b"), (t + .2, "~yay_a"), (t + .3, "~yay_c"), (t + 1.6, "~laugh_b")]
            for k, (a, on, off, _e) in enumerate(self.r):
                self.say += [(a + .5, f"~hm_{'abc'[k]}"), (on, f"~aah_{'abc'[k]}"), (off + .4, f"~{('talk', 'ask', 'angry')[k]}_{'abc'[k]}")]


def words(c, s, t):
    k = max([j for j, q in enumerate(s.r) if q[0] <= t + 1e-6], default=-1)
    if t >= s.run:
        return ending(c, s, t - s.run)
    if k < 0:
        title(c, *TITLE, sa=92, sb=140 * (1 + .04 * math.sin(t * 6)))
        if t >= s.off:
            q = pop(t, s.off + .15)
            X.text(c, 540, 860, "STOP THE VIDEO", 128 * q, max_w=980)
            X.text(c, 540, 990, "WHEN THE LIGHT IS ON", 100 * q, YEL, max_w=980)
        return
    _, on, off, _ = s.r[k]
    if t < on - 1e-6:
        title(c, HEAD[k], f"LIGHT: {LIGHT[k]:g} SECONDS" if k else "LIGHT: HALF A SECOND", sb=84)
        if on - t < 1.0:
            X.text(c, 540, READY[k], "READY...", 104 * pop(t, on - 1.0, .2))
    elif t < off - 1e-6:
        shade(c, 480, .5)
        title(c, *FOUND[k], sa=112, sb=118)
        bubble(c, *BUBBLE[k], SAYS[k], 1, (40, 118), 60)
    else:
        title(c, "DID YOU SEE IT?", "WATCH AGAIN" if k else "NEXT ONE IS FASTER", pop(t, off + .1, .25), pop(t, off + .3, .25), 124, 90)
        bubble(c, BUBBLE[k][0] - 40, BUBBLE[k][1] + DROP, AFTER[k], pop(t, off + .35, .25), (30, 130), 70)


def frame(s, src, n):
    story = round(s.run * FPS)
    f = picture(os.path.join(src, f"{n if n < story else story + (n - story) % LOOP:05d}.jpg"))
    words(f.getCanvas(), s, n / FPS)
    return f


def main():
    if sys.argv[1] == "times":
        s = Show(sys.argv[2])
        json.dump({"off": s.off, "rounds": s.r, "run": s.run}, open(FILE, "w"))
        print(s.r, s.run, round(s.run * FPS) + LOOP, "pictures")
        return
    if sys.argv[1] == "--cover":
        f = picture(sys.argv[2])
        X.text(f.getCanvas(), 540, 800, "CAN YOU", 160, max_w=940)
        X.text(f.getCanvas(), 540, 990, "PAUSE IT?", 220, YEL, max_w=940)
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
