"""Words, score and sound for the plush 3D mystery boxes.
  python plush_boxes_finish.py FRAMES_DIR VOICE_DIR out.mp4      ... FRAMES_DIR VOICE_DIR DIR --still 3 60 110      ... --cover cover.jpg out.jpg"""
import math
import os
import subprocess
import sys

import numpy as np
import skia

import escape as X
import escape_make as M
import stats_reel as R
from boxes_reel import GREEN, PAY, ROUNDS, money, result
from santa_reel import WHITE, YEL, bubble, rrect
from stats_reel import CARD, H, W, ease, pop

FPS, LOOP = 24, 24
LOSS = 0xFFE8303E
HINT, TWIST, AGAIN = ("SO SMALL...", 330, 1010), None, "6 SECRET BOXES"     # the last box: a word beside it; (first words, seconds) if it looks empty first
SHADE, BANNER = 0x06302E, 1530
HEADS = {(cc, m): skia.Image.open(os.path.join(X.HERE, "assets", "plush", f"{cc.lower()}_{m}.png")) for cc, *_ in ROUNDS for m in ("happy", "sad")}
SMOOTH = skia.SamplingOptions(skia.CubicResampler.Mitchell())


def shade(c, h, a=.55):
    """The wall gets darker behind the words."""
    c.drawRect(skia.Rect.MakeWH(W, h), X.P(0xFF000000 | SHADE, shader=X.lin((0, 0), (0, h), [int(255 * a) << 24 | SHADE, int(200 * a) << 24 | SHADE, SHADE], [0, .6, 1])))


def board(c, s, t):
    for k, (cc, *_) in enumerate(ROUNDS):
        a, _, cash, end = s.r[k]
        now, done, up = a <= t < end, t > cash, ROUNDS[k][2] > PAY
        x = 115 + 170 * k
        z = 1 + (.16 if now else 0) + .25 * max(0, 1 - abs(t - cash - .1) / .15)
        c.drawCircle(x, 325, 60 * z, X.P(0x66FFFFFF if not done else GREEN if up else 0xFFFF4B4B))
        q = 56 * z
        c.drawImageRect(HEADS[cc, "sad" if done and not up else "happy"], skia.Rect.MakeXYWH(x - q, 325 - q, 2 * q, 2 * q), SMOOTH, None)
        if done:
            X.text(c, x, 422, result(k), 40, 0xFF5CF08E if up else 0xFFFF8A8A, max_w=150)


def ending(c, s, v):
    shade(c, 1250, .8 * ease(v / .25))
    card = [(.05, 250, s.ask, 104, YEL), (.25, 380, s.sub, 88, WHITE)]
    if not s.youtube:
        card += [(1.0, 800, "MORE ON YOUTUBE", 104, WHITE), (1.0, 915, "LAST ONE WINS", 80, 0xFF78F0FF), (1.4, 1035, "LINK IN BIO", 104, YEL)]
    for at, y, words_, size, col in card:
        if pop(v, at):
            X.text(c, 540, y, words_, size * pop(v, at), col, max_w=960)
    q = pop(v, .85) * (1 + .03 * math.sin(v * 7))
    if q > 0 and s.youtube:
        bubble(c, 540, 900, "MY COUNTRY!", q, (0, 150), 104)
    elif q > 0:
        c.save()
        c.translate(540, 600)
        c.scale(q, q)
        b = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-125, -88, 250, 176), 50, 50)
        c.drawRRect(b, X.P(X.OL, stroke=20))
        c.drawRRect(b, X.P(0xFFF02020))
        c.drawPath(X.path([(-36, -50), (-36, 50), (54, 0)]), X.P(WHITE))
        c.restore()


def words(c, s, t):
    if t < s.t0:
        shade(c, 640)
        X.text(c, 540, 215, AGAIN, 138 * (1 + .12 * max(0, 1 - t / .2)), max_w=980)
        X.text(c, 540, 360, "EVERYONE PAYS $100", 104 * pop(t, .35), YEL, max_w=980)
    elif t < s.run:
        k = max(j for j, q in enumerate(s.r) if q[0] <= t)
        a, opn, cash, _ = s.r[k]
        cc, what, worth, says, _ = ROUNDS[k]
        op, re, up = t - opn, t - cash, worth > PAY
        shade(c, 820)
        X.text(c, 540, 195, "EVERYONE PAID $100", 92, max_w=980)
        board(c, s, t)
        if TWIST and k == 5 and 0 < op < TWIST[1]:
            X.text(c, 540, 540, TWIST[0], 150 * pop(t, opn, .25), max_w=980)
        elif op > 0:
            opn += TWIST[1] if TWIST and k == 5 else 0
            op = t - opn
            X.text(c, 540, 520, what, 116 * pop(t, opn, .25), max_w=980)
            if op > .2:
                u = ease((op - .25) / .55)
                X.text(c, 540, 634, "COST: " + money(worth if u >= 1 or worth < 10 else int(worth * u)), 88, YEL, max_w=980)
        elif t - a > .25:
            X.text(c, 540, 540, X.NAME[cc].upper(), 130 * pop(t, a + .2), max_w=980)
            if k == 5:
                X.text(c, HINT[1], HINT[2], HINT[0], 74 * pop(t, a + .9))
        if re > 0:
            z = pop(t, cash, .3) * (1 + .03 * math.sin(re * 9))
            c.save()
            wd = max(430, skia.Font(X.FONT, 160).measureText(result(k)) + 110)
            z *= min(1, 960 / wd)
            c.translate(500 if wd < 900 else 540, BANNER)
            c.rotate(-3)
            c.scale(z, z)
            rrect(c, -wd / 2, -98, wd, 196, 58, GREEN if up else LOSS, 14)
            X.text(c, 0, 0, result(k), 160)
            c.restore()
            bubble(c, 770, 775, says, pop(t, cash + .15, .25), (20, 110), 58)
    else:
        ending(c, s, t - s.run)


def picture(src):
    f = skia.Surface(W, H)
    f.getCanvas().drawImageRect(skia.Image.open(src), skia.Rect.MakeWH(W, H), SMOOTH, None)
    return f


def frame(s, src, n):
    """n = number in the finished video; the ending repeats its 24 pictures."""
    story = math.ceil(s.run * FPS)
    f = picture(os.path.join(src, f"{n if n < story else story + (n - story) % LOOP:05d}.jpg"))
    words(f.getCanvas(), s, n / FPS)
    return f


def encode(s, voice, out, fps, draw):
    """draw(n) gives the finished picture number n."""
    R.sound(s, voice, out + ".wav")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", out + ".wav", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-af", M.loud(out + ".wav"), "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    total = int((s.run + CARD) * fps)
    for n in range(total):
        p.stdin.write(np.ascontiguousarray(draw(n).toarray(colorType=skia.kRGBA_8888_ColorType)).tobytes())
    p.stdin.close()
    p.wait()
    os.remove(out + ".wav")
    print(total, "frames")


def main():
    if sys.argv[1] == "--cover":
        f = picture(sys.argv[2])
        shade(f.getCanvas(), 900)
        X.text(f.getCanvas(), 540, 480, "$100", 330, YEL, max_w=940)
        X.text(f.getCanvas(), 540, 700, "FOR A BOX?", 170, max_w=940)
        f.makeImageSnapshot().save(sys.argv[3], skia.kJPEG, 94)
        return
    src, voice, out = sys.argv[1:4]
    s = R.make("boxes-youtube" if "--youtube" in sys.argv else "boxes", voice)
    if "--still" in sys.argv:
        for n in map(int, sys.argv[sys.argv.index("--still") + 1:]):
            frame(s, src, n).makeImageSnapshot().save(os.path.join(out, f"s{n:05d}.jpg"), skia.kJPEG, 92)
        return
    encode(s, voice, out, FPS, lambda n: frame(s, src, n))


if __name__ == "__main__":
    main()
