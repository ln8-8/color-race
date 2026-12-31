"""Adds the few words and the sound to the pictures of map_plug.py. No narrator: the countries say one or two words, in cartoon babble.
  python map_plug_finish.py FRAMES_DIR out.mp4 [--still SECONDS ...]"""
import json
import math
import os
import subprocess
import sys

import numpy as np
import skia

import escape as X
import stats_reel as R

M, W, H, FPS, END = R.M, 1080, 1920, 24, 18.0
WHITE, YEL, RED = 0xFFFFFFFF, 0xFFFFE14A, 0xFFFF5A4F
HEAD = json.load(open(os.path.join(X.HERE, "map_plug.json")))
NL, UK, FR = range(3)
SAY = [(.10, 1.45, NL, "PULL!", 118, WHITE, "angry_a"), (2.75, 4.55, NL, "MORE LAND!", 112, YEL, "yay_a"), (4.7, 6.2, UK, "MY SEA!", 128, RED, "angry_c"), (6.3, 7.45, NL, "MY LAND!", 112, YEL, "laugh_a"),
       (7.6, 9.3, FR, "BONJOUR!", 128, WHITE, "happy_b"), (9.45, 10.25, UK, "WAIT...", 118, WHITE, "wait_c"), (10.35, 11.25, FR, "NEIGHBOR!", 122, WHITE, "yay_b"), (11.35, 13.0, UK, "NOOOOO!", 170, RED, "no_c"),
       (13.25, 15.0, UK, "PUT IT BACK!", 118, WHITE, "angry_c"), (15.2, 17.0, FR, "MMM... TEA!", 116, YEL, "hm_b")]


def pop(t, a, d=.18):
    u = min(1, max(0, (t - a) / d)) - 1
    return max(0, 1 + 2.7 * u ** 3 + 1.7 * u * u) if t >= a else 0


def frame(src, n):
    t, im = n / FPS, skia.Image.open(os.path.join(src, f"{n:05d}.jpg"))
    s = skia.Surface(W, H)
    c = s.getCanvas()
    c.drawImageRect(im, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    if t < 2.6:
        k = 1 if t < 2.4 else max(.01, (2.6 - t) / .2)
        X.text(c, 540, 250, "NETHERLANDS NEEDS", 104 * k, WHITE, max_w=980)
        X.text(c, 540, 380, "MORE LAND", 160 * k * (1 + .03 * math.sin(t * 8)), YEL, max_w=980)
    if 1.5 <= t < 2.5:
        X.text(c, 640, 640, "POP!", 210 * pop(t, 1.5, .14), RED)
    for a, b, who, w, size, col, _v in SAY:
        if a <= t < b:
            x, y = HEAD[n][who]
            q = pop(t, a) * (1 + (.05 * math.sin(t * 40) if col == RED else 0))
            half = len(w) * size * .33
            x = min(W - 50 - half, max(50 + half, x * W))
            low = w in ("NEIGHBOR!", "MMM... TEA!")                  # under the ball, not over the neighbour's face
            X.text(c, x, (1 - y) * H + (470 if w[0] == "N" else 400) if low else (1 - y) * H - size * .85, w, size * q, col, max_w=940)
    return s


def sound(out):
    mu, fx, vo = M.Mix(END), M.Mix(END), M.Mix(END)
    note = lambda n: 220 * 2 ** (n / 12)                             # noqa: E731
    pluck = lambda n, g=.3: M.bell(note(n), g) * np.exp(-M.T(g) * 9)  # noqa: E731
    st, n = 60 / 132 / 2, 0
    tune = [0, 7, 4, 7, 5, 9, 7, 4, 2, 5, 4, 2, 0, 4, 7, 12]
    while n * st < END - .1:                                         # a sneaky tune that stops for the surprises
        t = n * st
        quiet = 1.2 < t < 1.75 or 9.35 < t < 10.3 or 11.2 < t < 11.4
        french = 7.55 < t < 9.35 or 10.3 < t < 11.2
        if not quiet:
            if french:                                               # a small accordion waltz
                if n % 3 == 0:
                    mu.add(t, M.organ(note(-5 if n % 6 else 0) * .5, .3), .34)
                else:
                    for q in (4, 7, 12):
                        mu.add(t, M.organ(note(q), .14), .13)
                mu.add(t, M.organ(note([12, 16, 19, 16, 14, 12][n % 6]), .2), .22)
            else:
                up = 5 if 11.4 < t < 13.1 else 0
                if n % 2 == 0:
                    mu.add(t, pluck(tune[n // 2 % 8] - 12 + up, .4), .55)
                mu.add(t, pluck(tune[(n * 3) % 16] + up, .25), .20, -.3 if n % 2 else .3)
                if n % 4 == 2:
                    mu.add(t, M.noise(.05, 4000) * np.exp(-M.T(.05) * 80), .16)
                if n % 8 == 0:
                    mu.add(t, M.drum(120, 50, .25, 14, .3), .40)
        n += 1
    whoosh = M.noise(.5, 300, 3000) * np.sin(np.pi * M.T(.5) / .5) ** 2
    slide = lambda a, b, d: np.sin(2 * np.pi * np.cumsum(np.linspace(a, b, len(M.T(d)))) / M.SR) * np.sin(np.pi * M.T(d) / d) ** .5     # noqa: E731
    boing = lambda d=.28: np.sin(2 * np.pi * np.cumsum(260 + 220 * M.T(d) / d + 40 * np.sin(M.T(d) * 90)) / M.SR) * np.exp(-M.T(d) * 9)   # noqa: E731
    for q in (.40, 1.02):
        fx.add(q, slide(180, 330, .3), .16)                          # two pulls
    fx.add(1.5, slide(300, 1300, .07), .8)
    fx.add(1.5, M.drum(420, 90, .3, 14, .5), .9)
    fx.add(1.6, whoosh, .4)
    fx.add(2.35, M.drum(150, 60, .3, 12, .4), .6)
    d = 3.3                                                          # the sea goes down the drain
    gl = M.T(d)
    gur = np.sin(2 * np.pi * np.cumsum(190 + 90 * np.sin(gl * 21) + 60 * np.sin(gl * 37) + 60 * gl) / M.SR) * (.5 + .5 * np.sin(gl * 26)) * np.minimum(1, gl * 4) * np.minimum(1, (d - gl) * 2)
    fx.add(1.7, M.noise(d, 250, 1500) * np.minimum(1, gl * 3) * np.minimum(1, (d - gl) * 1.5), .22)
    fx.add(1.7, gur, .16)
    for q in (4.75, 5.0):
        fx.add(q, slide(700, 180, .22), .3)                          # the last slurp
    for a, k, step in ((2.9, 4, .575), (6.3, 2, .5), (8.7, 4, .375), (4.7, 3, .466)):
        for j in range(k):
            fx.add(a + j * step, boing(), .20)
    for j in range(24):
        fx.add(5.35 + j * .05, M.bell(note(12 + [0, 2, 4, 7, 9][j % 5] + 12 * (j // 12)), .15), .10, ((j * 7) % 11 - 5) / 8)
    fx.add(5.0, M.bell(1900, .2), .15)                               # the cup breaks far away
    fx.add(5.42, M.noise(.2, 2500, 9000) * np.exp(-M.T(.2) * 25), .35)
    fx.add(9.36, slide(500, 120, .3), .35)                           # the music stops: what?
    for j, q in enumerate((3, 2, 1, 0)):
        fx.add(11.42 + j * .28, M.organ(note(q) * .5, .26 if j < 3 else .7), .42)
    fx.add(11.35, M.drum(110, 40, .8, 5, .5), .8)
    e = 3.5
    ev = M.T(e)
    fx.add(13.45, M.noise(e, 500, 4200) * np.minimum(1, ev * 5) * np.minimum(1, (e - ev) * 4) * (.8 + .2 * np.sin(ev * 60)), .16)
    fx.add(13.0, whoosh, .4)
    fx.add(17.05, whoosh, .35)
    for a, _b, _w, _s, _z, _c, v in SAY:
        w = R.wav(os.path.join(R.BABBLE, v + ".wav"))
        if v == "no_c":                                              # a long nooooo
            q = M.T(1.35)
            w = np.interp(np.arange(len(q)) * len(w) / len(q), np.arange(len(w)), w) * 0 + sum(np.sin(2 * np.pi * np.cumsum(k * (430 - 150 * q / 1.35 + 9 * np.sin(q * 40))) / M.SR) * g for k, g in ((1, .7), (2, .5), (3, .16), (4, .05))) * np.minimum(1, q * 20) * np.minimum(1, (1.35 - q) * 6)
        w = np.asarray(w, np.float32)
        vo.add(a + .03, w / np.sqrt(np.mean(w ** 2)) * .15, 1)
    x = np.tanh((mu.a[:mu.n] * .8 + fx.a[:mu.n] + vo.a[:mu.n]) * 1.05)
    x[-1200:] *= np.linspace(1, 0, 1200)[:, None]
    import wave
    f = wave.open(out, "wb")
    f.setnchannels(2)
    f.setsampwidth(2)
    f.setframerate(M.SR)
    f.writeframes((x * 32000).astype(np.int16).tobytes())


def main():
    src, out = sys.argv[1:3]
    if "--still" in sys.argv:
        for q in sys.argv[sys.argv.index("--still") + 1:]:
            n = int(float(q) * FPS)
            frame(src, n).makeImageSnapshot().save(os.path.join(out, f"s{n:05d}.jpg"), skia.kJPEG, 92)
        return
    sound(out + ".wav")
    if src == "sound":
        return
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", out + ".wav", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-af", M.loud(out + ".wav"), "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    for n in range(round(END * FPS)):
        p.stdin.write(np.ascontiguousarray(frame(src, n).toarray(colorType=skia.kRGBA_8888_ColorType)).tobytes())
    p.stdin.close()
    p.wait()
    os.remove(out + ".wav")


if __name__ == "__main__":
    main()
