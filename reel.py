"""A vertical Reel cut from an escape video: redrawn 1080x1920 from the saved race (never a cropped wide picture),
stops right before the end and sends people to the full video.
  python reel.py films/mummy-king out.mp4 --cuts 533.3:537.4,553.7:558.3,568.4:580.3 --end end.wav [--still 5.0 pic.png]
cuts = seconds in the long video; end = spoken line for the end card."""
import argparse
import json
import lzma
import math
import multiprocessing as mp
import os
import pickle
import subprocess

import numpy as np
import skia

import escape as X
import world_pyramid
import world_ship

ZOOM, DOWN, CARD = 1.125, 330, 5.4
VW, VH = 960, 1707                          # 1080x1920 at this zoom


class Reel(X.Show):
    def __init__(self, *a):
        super().__init__(*a)
        g = np.exp(-np.linspace(-2.5, 2.5, 91) ** 2)
        self.off = []
        for k, zn in enumerate(self.z):                                       # the camera stays with the danger and the last runners
            last = k == len(self.z) - 1
            off = []
            for f in zn.z["frames"]:
                xs = [b[0] for b in f["b"].values()] or [f["d"] + 500]
                off.append(((f["d"] - 330 + max(xs) + 150) / 2 if last else max(f["d"] + 300, min(xs) + 120)) - f["cam"])
            off = np.clip(off, -520, 60) if last else np.array(off)
            self.off.append(np.convolve(np.pad(off, 45, "edge"), g / g.sum(), "valid"))
        self.ask = None

    def scene(self, c, zn, cx, t, y0=None):
        cx = cx + float(np.interp(t * X.FPS, np.arange(len(self.off[zn.idx])), self.off[zn.idx]))
        cols, cy = zn.cols, zn.camy(cx)
        ox, oy = VW / 2 - cx, 800 - cy + DOWN
        X.put(c, X.bake(("rsky", zn.idx), VW, VH, lambda q: q.drawRect(
            skia.Rect.MakeWH(VW, VH), X.P(cols[0], shader=X.lin((0, 0), (0, VH), [cols[0], cols[1]])))), 0, 0, VW, VH)
        px = -(cx * .45) % 1920
        fy = DOWN - 120 - (cy * .12) % 40
        for q in (px - 1920, px):
            X.put(c, zn.far, q, fy, 1920, 1300)
        for k in range(-1, 5):
            x = px - 1920 + (k + 1) * 480 + 300
            if -200 < x < VW + 200:
                c.save()
                c.translate(0, DOWN)
                X.lamp(c, cols, zn.idx, x, t, k)
                c.restore()
        for q in range(int((cx - VW / 2) // X.TILE), int((cx + VW / 2) // X.TILE) + 1):
            im, top, h = zn.tile(q)
            X.put(c, im, q * X.TILE + ox, top + oy, X.TILE + 2, h)
            c.drawRect(skia.Rect.MakeLTRB(q * X.TILE + ox, top + oy + h - 1, (q + 1) * X.TILE + ox + 2, VH + 60), X.P(0xFF120A24))
        c.drawRect(skia.Rect.MakeLTRB(-60, 1330, VW + 60, VH + 60), X.P(0xFF000000, shader=X.lin((0, 1330), (0, VH), [0x00120A24, 0xFF120A24])))
        return ox, oy

    def hud(self, c, zi, ff, _n):
        c.drawRect(skia.Rect.MakeWH(VW, 470), X.P(0xFF000000, shader=X.lin((0, 0), (0, 470), [0xFF120A24, 0xE0120A24, 0x00120A24], [0, .72, 1])))
        gone = {cc for cc, (k, f) in self.gone.items() if (k, f) <= (zi, ff)}
        n = self.n - len(gone)
        X.text(c, VW / 2, 150, f"{self.n} COUNTRIES. 1 ESCAPES.", 74, max_w=VW - 90)
        X.text(c, VW / 2, 238, f"{n} LEFT", 96, 0xFFFFE04A)
        for k, cc in enumerate(sorted(self.all)):
            x, y = VW / 2 + (k % 20 - 9.5) * 44, 318 + k // 20 * 46
            c.drawImage(self.icon(cc, 18), x - 32, y - 32, X.LINEAR, X.P(0xFFFFFFFF, alpha=.3 if cc in gone else 1))
            if cc in gone:
                c.drawLine(x - 11, y - 11, x + 11, y + 11, X.P(0xFFFF4030, stroke=6))
        c.translate(0, 235)                                       # the "is out" sign comes next: onto the wall, not over the race

    def end(self, c, t, last):
        """The race freezes; the question; where the rest is."""
        c.save()
        self.draw(c, last)
        c.restore()
        c.drawRect(skia.Rect.MakeWH(VW, VH), X.P(0xFF0C0620, alpha=.80 * X.ease(t / .25)))
        c.translate(25, -20)                                        # clear of Instagram's own buttons and caption
        c.scale(.84, .84)
        two = [self.ask] if self.ask else self.rank[:2][::-1]
        pop = lambda a: X.back((t - a) / .3) if t > a else 0                    # noqa: E731
        if pop(.05):
            X.text(c, VW / 2, 330, ("WILL IT ESCAPE?" if self.ask else "WHO ESCAPES?"), 150 * pop(.05), 0xFFFFE04A, max_w=VW - 80)
        for k, cc in enumerate(two):
            if pop(.2):
                x = VW / 2 + ((k * 2 - 1) * 215 if len(two) > 1 else 0)
                self.balls.draw(c, cc, x, 590 - 14 * abs(math.sin(t * 5 + k)), 135 * pop(.2), 0, (0, 0), .4, t)
                X.text(c, x, 785, X.NAME[cc].upper(), 62 if len(two) > 1 else 96, max_w=390 if len(two) > 1 else 800)
        if pop(.9):
            q = pop(.9) * (1 + .03 * math.sin(t * 7))
            c.save()
            c.translate(VW / 2, 1000)
            c.scale(q, q)
            box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-125, -88, 250, 176), 50, 50)
            c.drawRRect(box, X.P(X.OL, stroke=20))
            c.drawRRect(box, X.P(0xFFF02020))
            c.drawPath(X.path([(-36, -50), (-36, 50), (54, 0)]), X.P(0xFFFFFFFF))
            c.restore()
            X.text(c, VW / 2, 1165, "FULL VIDEO ON YOUTUBE", 78 * pop(.9), max_w=VW - 80)
            X.text(c, VW / 2, 1262, "LAST ONE WINS", 70 * pop(.9), 0xFF78F0FF)
        if pop(1.4):
            X.text(c, VW / 2, 1385, "LINK IN BIO", 104 * pop(1.4), 0xFFFFE04A)


def load(film, ask=None):
    m = {"pyramid": world_pyramid, "ship": world_ship}[json.load(open(film + "/youtube.json")).get("world", "pyramid")]
    X.use_world(m)
    X.W, X.H, X.SCALE = VW, VH, ZOOM
    show = Reel(pickle.loads(lzma.open(film + "/race.pkl.xz").read()), "", m.WORD)
    show.ask = ask
    return show


def frames(cuts):
    out = [i for a, b in cuts for i in range(round(a * X.FPS), round(b * X.FPS))]
    return out + [(k / X.FPS, out[-1]) for k in range(int(CARD * X.FPS))]


def cover(c, balls, lines, who):
    """The picture for the profile grid (1080x1920, everything inside the middle 3:4)."""
    c.drawRect(skia.Rect.MakeWH(1080, 1920), X.P(0xFF0C0620, alpha=.5))
    for k, cc in enumerate(who):
        r = 300 if len(who) == 1 else 225
        balls.draw(c, cc, 540 + (0 if len(who) == 1 else (k * 2 - 1) * 250), 1200, r, look=(-.8, .1), fear=.9, t=1)
    for k, s in enumerate(lines):
        X.text(c, 540, 520 + 190 * k, s, 200, 0xFFFFE04A if k == len(lines) - 1 else 0xFFFFFFFF, max_w=940)


def draw(show, c, i):
    c.save()
    c.scale(ZOOM, ZOOM)
    if isinstance(i, tuple):
        show.end(c, *i)
    else:
        show.draw(c, i)
    c.restore()


def part(a):
    film, ask, todo, out = a
    show, s = load(film, ask), skia.Surface(1080, 1920)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "1080x1920", "-r", str(X.FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-threads", "1", "-pix_fmt", "yuv420p",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out],
                          stdin=subprocess.PIPE)
    for i in todo:
        draw(show, s.getCanvas(), i)
        ff.stdin.write(s.makeImageSnapshot().tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("encoding failed")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("out")
    ap.add_argument("--cuts", required=True)
    ap.add_argument("--end")
    ap.add_argument("--ask", help="country code: end with \"will it escape?\" about this one")
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--cover", help="only the cover, e.g. \"RUN,|INDIA!\" (from the last frame)")
    a = ap.parse_args()
    cuts = [tuple(map(float, q.split(":"))) for q in a.cuts.split(",")]
    todo = frames(cuts)
    if a.cover:
        show, s = load(a.film, a.ask), skia.Surface(1080, 1920)
        draw(show, s.getCanvas(), todo[-1][1])
        cover(s.getCanvas(), show.balls, a.cover.split("|"), [a.ask] if a.ask else show.rank[:2][::-1])
        s.makeImageSnapshot().save(a.out, skia.kJPEG, 92)
        return
    if a.still:
        show = load(a.film, a.ask)
        for t in a.still:
            s = skia.Surface(1080, 1920)
            draw(show, s.getCanvas(), todo[int(t * X.FPS)])
            s.makeImageSnapshot().save(f"{a.out}_{t}.png")
        return
    n = os.cpu_count()
    step = math.ceil(len(todo) / (n * 2))
    jobs = [(a.film, a.ask, todo[k:k + step], f"{a.out}.{k:05d}.mp4") for k in range(0, len(todo), step)]
    with mp.get_context("spawn").Pool(n) as p:
        names = p.map(part, jobs, 1)
    open(a.out + ".txt", "w").write("".join(f"file '{os.path.abspath(q)}'\n" for q in names))
    f = [f"[1:a]atrim={x}:{y},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,afade=in:d=0.04,afade=out:st={y - x - 0.06:.3f}:d=0.06[s{k}]"
         for k, (x, y) in enumerate(cuts)]
    f.append(f"[2:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-2,aresample=48000,adelay=250:all=1,apad,atrim=0:{CARD}[v]")
    f.append("".join(f"[s{k}]" for k in range(len(cuts))) + f"[v]concat=n={len(cuts) + 1}:v=0:a=1,alimiter=limit=0.88:level=0[o]")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", a.out + ".txt", "-i", a.film + "/sound.m4a", "-i", a.end,
                           "-filter_complex", ";".join(f), "-map", "0:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", a.out])
    for q in names + [a.out + ".txt"]:
        os.remove(q)


if __name__ == "__main__":
    main()
