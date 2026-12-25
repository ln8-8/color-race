"""Words and sound for the plush 3D pause game.
  python plush_dark_finish.py FRAMES_DIR VOICE_DIR out.mp4      ... FRAMES_DIR VOICE_DIR DIR --still 3 60 110      ... --cover cover.jpg out.jpg"""
import math
import os
import sys

import skia

import escape as X
import stats_reel as R
from dark_reel import AFTER, FOUND, HEAD, LIGHT
from plush_boxes_finish import encode, ending, picture, shade
from santa_reel import YEL, bubble
from stats_reel import pop

FPS, LOOP = 30, 30
HEAD_AT = [(650, 770), (770, 868), (640, 745)]                      # the speech bubbles in the light
SAYS = ["IT'S NOT PINEAPPLE!", "MEET MY FRIEND!", "GO BACK TO SLEEP!"]
EYES = [630, 740, 710]


def title(c, a, b, z=1.0, q=1.0, sa=118, sb=96):
    X.text(c, 540, 200, a, sa * z, max_w=980)
    X.text(c, 540, 340, b, sb * q, YEL, max_w=980)


def words(c, s, t):
    k = max([j for j, q in enumerate(s.r) if q[0] <= t + 1e-6], default=-1)
    if t >= s.run:
        ending(c, s, t - s.run)
    elif k < 0:
        if t < s.off:
            shade(c, 620, .5)
        title(c, "WHAT DO COUNTRIES DO", "IN THE DARK?", sa=92, sb=158 * (1 + .04 * math.sin(t * 6)))
        if t >= s.off:
            q = pop(t, s.off + .15)
            X.text(c, 540, 940, "STOP THE VIDEO", 128 * q, max_w=980)
            X.text(c, 540, 1070, "WHEN THE LIGHT IS ON", 100 * q, YEL, max_w=980)
    else:
        _, on, off, _ = s.r[k]
        if t < on:
            title(c, HEAD[k], f"LIGHT: {LIGHT[k]:g} SECONDS" if k else "LIGHT: HALF A SECOND", sb=84)
            if on - t < 1.0:
                X.text(c, 540, 900, "READY...", 104 * pop(t, on - 1.0, .2))
        elif t < off:
            shade(c, 620, .5)
            title(c, *FOUND[k], sa=112, sb=124)
            x, y = HEAD_AT[k]
            bubble(c, x, y, SAYS[k], 1, (40, 118), 60)
        else:
            title(c, "DID YOU SEE IT?", "WATCH AGAIN" if k else "NEXT ONE IS FASTER", pop(t, off + .1, .25), pop(t, off + .3, .25), 124, 90)
            bubble(c, EYES[k] - 40, 940, AFTER[k], pop(t, off + .35, .25), (30, 145), 70)


def frame(s, src, n):
    story = math.ceil(s.run * FPS)
    f = picture(os.path.join(src, f"{n if n < story else story + (n - story) % LOOP:05d}.jpg"))
    words(f.getCanvas(), s, n / FPS)
    return f


def main():
    if sys.argv[1] == "--cover":
        f = picture(sys.argv[2])
        X.text(f.getCanvas(), 540, 560, "CAN YOU", 170, max_w=940)
        X.text(f.getCanvas(), 540, 760, "PAUSE IT?", 230, YEL, max_w=940)
        f.makeImageSnapshot().save(sys.argv[3], skia.kJPEG, 94)
        return
    src, voice, out = sys.argv[1:4]
    s = R.make("dark-youtube" if "--youtube" in sys.argv else "dark", voice)
    if "--still" in sys.argv:
        for n in map(int, sys.argv[sys.argv.index("--still") + 1:]):
            frame(s, src, n).makeImageSnapshot().save(os.path.join(out, f"s{n:05d}.jpg"), skia.kJPEG, 92)
        return
    encode(s, voice, out, FPS, lambda n: frame(s, src, n))


if __name__ == "__main__":
    main()
