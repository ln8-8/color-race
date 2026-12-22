"""ESCAPE long videos, part 2: the picture (1920x1080 or 2560x1440, 60 fps, smooth vector graphics with skia).

draw(i) paints any frame of the show on its own, so several processes render different parts at the same time."""
import math
import os
import random

import skia

from countries import COUNTRIES
import escape_sim as sim

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, TILE = 1920, 1080, sim.FPS, 960
NAME = {c[0]: c[2] for c in COUNTRIES}
LABEL = {c[0]: c[1] for c in COUNTRIES}
OL = 0xFF17120F
FONT = skia.Typeface.MakeFromFile(os.path.join(HERE, "assets", "font.otf"))

# one colour world per zone: sky top/bottom, far wall, near wall, stone, stone edge, light
LOOK = {
    "sand": (0xFF3A2A4E, 0xFFD98A4A, 0xFF8A5A4A, 0xFF6A4038, 0xFFC98F4E, 0xFFFFD98A, 0xFFFFB347),
    "scarab": (0xFF101A33, 0xFF2E5A7A, 0xFF21405E, 0xFF182C46, 0xFF5B7F92, 0xFFA8E0E8, 0xFF58D6FF),
    "boulder": (0xFF2B1B3D, 0xFF8A4A6A, 0xFF5A3558, 0xFF402542, 0xFFA8748A, 0xFFFFC2D6, 0xFFFF9AC0),
    "poison": (0xFF0C211C, 0xFF1F6B4A, 0xFF1B4A3A, 0xFF12332A, 0xFF5E8F62, 0xFFC8FF9A, 0xFF8CFF5A),
    "spikes": (0xFF1C1C26, 0xFF5A5F78, 0xFF3D4056, 0xFF2A2C3C, 0xFF8A8FA6, 0xFFE4E8FF, 0xFFB8C4FF),
    "fire": (0xFF240A0A, 0xFFA83A1A, 0xFF6A2418, 0xFF451612, 0xFFA65A3A, 0xFFFFC27A, 0xFFFF7A2A),
    "mummy": (0xFF140C26, 0xFF6A4A1E, 0xFF4A3520, 0xFF2E2016, 0xFFD0A040, 0xFFFFF0A8, 0xFFFFD84A),
}


def P(color, **k):
    p = skia.Paint(AntiAlias=True, Color=color)
    if "stroke" in k:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(k["stroke"])
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if "blur" in k:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, k["blur"]))
    if "alpha" in k:
        p.setAlphaf(k["alpha"])
    if "shader" in k:
        p.setShader(k["shader"])
    if "add" in k:
        p.setBlendMode(skia.BlendMode.kPlus)
    return p


def lin(p0, p1, cols, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], cols, pos)


def rad(c, r, cols, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(*c), r, cols, pos)


def text(c, x, y, s, size, col=0xFFFFFFFF, stroke=None, align="c", max_w=None):
    """Big outlined text; y is the middle of the letters."""
    f = skia.Font(FONT, size)
    w = f.measureText(s)
    if max_w and w > max_w:
        size *= max_w / w
        f = skia.Font(FONT, size)
        w = f.measureText(s)
    x0 = x - w / 2 if align == "c" else x - w if align == "r" else x
    y0 = y + size * 0.36
    st = size * 0.16 if stroke is None else stroke
    if st:
        c.drawString(s, x0, y0 + st * 0.35, f, P(OL, stroke=st * 1.25))
        c.drawString(s, x0, y0, f, P(OL, stroke=st))
    c.drawString(s, x0, y0, f, P(col))
    return w


def path(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


BAKED = {}
SCALE = 1.0          # 1 = 1080p, 4/3 = 1440p (set before the first frame)


def bake(key, w, h, fn):
    """Draws something expensive (big gradients, blurs) once and keeps the picture."""
    if key not in BAKED:
        s = skia.Surface(int(w * SCALE), int(h * SCALE))
        s.getCanvas().clear(0)
        s.getCanvas().scale(SCALE, SCALE)
        fn(s.getCanvas())
        BAKED[key] = s.makeImageSnapshot()
    return BAKED[key]


def put(c, im, x, y, w, h):
    """Paints a baked picture on whole pixels: sharper and several times faster than resampling it."""
    p = c.getTotalMatrix().mapXY(x, y)
    c.save()
    c.resetMatrix()
    c.drawImage(im, round(p.x()), round(p.y()))
    c.restore()


LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


def stable(cc):
    """The same number in every process (Python's own hash is not), so blinking does not jump between rendered parts."""
    return ord(cc[0]) * 31 + ord(cc[1]) * 7


def ease(u):
    u = min(1, max(0, u))
    return 1 - (1 - u) ** 3


def back(u):
    u = min(1, max(0, u))
    return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


# ---------------------------------------------------------------- the balls
class Balls:
    def __init__(self):
        self.f = {}

    def flag(self, cc):
        if cc not in self.f:
            im = skia.Image.open(os.path.join(HERE, "assets", "flags", cc.lower() + ".png"))
            self.f[cc] = im.makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp,
                                       skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear),
                                       skia.Matrix.Translate(-128, -128))
        return self.f[cc]

    @staticmethod
    def _shade(c):
        r = 200
        c.translate(r, r)
        c.drawCircle(0, 0, r, P(0xFF000000, shader=rad((-r * .3, -r * .4), r * 1.5, [0x00000000, 0x00000000, 0x78000000],
                                                      [0, .55, 1])))
        c.rotate(-28)
        c.drawOval(skia.Rect.MakeXYWH(-r * .42, -r * .88, r * .84, r * .4),
                   P(0xFFFFFFFF, shader=lin((0, -r * .9), (0, -r * .45), [0xB0FFFFFF, 0x10FFFFFF])))

    def draw(self, c, cc, x, y, r, ang=0.0, look=(1, 0), fear=0.0, t=0.0, eyes=True, dead=False):
        c.save()
        c.translate(x, y)
        c.drawCircle(0, 0, r * 1.09, P(OL))
        c.save()
        c.rotate(math.degrees(ang))
        k = r / 122
        c.scale(k, k)
        p = P(0xFFFFFFFF, shader=self.flag(cc))
        c.drawCircle(0, 0, 122, p)
        c.restore()
        c.drawImageRect(bake("shade", 400, 400, self._shade), skia.Rect.MakeXYWH(-r, -r, 2 * r, 2 * r), LINEAR)
        if eyes and r >= 14:
            blink = (t * 0.7 + stable(cc) % 97 / 23) % 3.1 < 0.09 and fear < .4
            er = r * (.27 + .07 * fear)
            for sx in (-1, 1):
                ex, ey = sx * r * .31 + look[0] * r * .1, -r * .1 + look[1] * r * .08
                if dead:
                    for a in (-1, 1):
                        c.drawLine(ex - er * .6, ey - a * er * .6, ex + er * .6, ey + a * er * .6, P(OL, stroke=r * .1))
                    continue
                if blink:
                    c.drawLine(ex - er * .8, ey, ex + er * .8, ey, P(OL, stroke=r * .1))
                    continue
                c.drawOval(skia.Rect.MakeXYWH(ex - er - r * .05, ey - er * 1.18 - r * .05, 2 * er + r * .1, er * 2.36 + r * .1), P(OL))
                c.drawOval(skia.Rect.MakeXYWH(ex - er, ey - er * 1.18, 2 * er, er * 2.36), P(0xFFFFFFFF))
                pr = er * (.55 - .22 * fear)
                px, py = ex + look[0] * (er - pr) * .75, ey + look[1] * (er - pr) * .75
                c.drawCircle(px, py, pr, P(0xFF14100E))
                c.drawCircle(px - pr * .3, py - pr * .35, pr * .3, P(0xFFFFFFFF))
                if fear > .35:                                  # worried eyebrows
                    c.drawLine(ex - er * .8, ey - er * (1.5 if sx > 0 else 1.15) - r * .06, ex + er * .8,
                               ey - er * (1.15 if sx > 0 else 1.5) - r * .06, P(OL, stroke=r * .09))
            mx, my = look[0] * r * .12, r * .47
            if dead or fear > .35:
                o = .10 + .12 * fear
                c.drawOval(skia.Rect.MakeXYWH(mx - r * .15, my - r * o * .6, r * .3, r * o * 1.7), P(OL))
            else:
                pa = skia.Path()
                pa.moveTo(mx - r * .16, my - r * .05)
                pa.quadTo(mx, my + r * .14, mx + r * .16, my - r * .05)
                c.drawPath(pa, P(OL, stroke=r * .08))
        c.restore()


# ---------------------------------------------------------------- scenery
def stone_tile(cols, seed):
    """A seamless brick texture, 640x320."""
    s = skia.Surface(640, 320)
    c = s.getCanvas()
    base, dark = cols[4], cols[3]
    c.clear(base)
    rng = random.Random(seed)
    for row in range(4):
        y = row * 80
        xs = [0, 160, 330, 470, 640] if row % 2 else [-80, 90, 240, 400, 560, 720]
        for a, b in zip(xs, xs[1:]):
            sh = rng.uniform(0, .20)
            r = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(a + 4, y + 4, b - 4, y + 76), 9, 9)
            c.drawRRect(r, P(0xFF000000, alpha=sh))
            c.drawLine(a + 14, y + 9, b - 14, y + 9, P(0xFFFFFFFF, alpha=.16, stroke=4))
            if rng.random() < .35 and b < 640 and a > 0:
                x = rng.uniform(a + 20, b - 40)
                c.drawPath(path([(x, y + 20), (x + 14, y + 38), (x + 6, y + 50), (x + 22, y + 70)], False),
                           P(dark, stroke=3, alpha=.6))
        c.drawLine(0, y, 640, y, P(dark, stroke=6, alpha=.75))
        for a in xs:
            c.drawLine(a, y, a, y + 80, P(dark, stroke=6, alpha=.75))
    return s.makeImageSnapshot().makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat,
                                            skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNone))


def glyph(c, k, x, y, s, col):
    """Simple invented wall signs (sun, eye, bird, wave, pot, stair)."""
    p = P(col, stroke=s * .09)
    if k == 0:
        c.drawCircle(x, y, s * .26, p)
        for a in range(8):
            q = a * math.pi / 4
            c.drawLine(x + math.cos(q) * s * .36, y + math.sin(q) * s * .36, x + math.cos(q) * s * .48, y + math.sin(q) * s * .48, p)
    elif k == 1:
        pa = skia.Path()
        pa.moveTo(x - s * .45, y)
        pa.quadTo(x, y - s * .45, x + s * .45, y)
        pa.quadTo(x, y + s * .4, x - s * .45, y)
        c.drawPath(pa, p)
        c.drawCircle(x, y, s * .12, P(col))
        c.drawLine(x, y + s * .22, x - s * .1, y + s * .48, p)
    elif k == 2:
        c.drawPath(path([(x - s * .4, y + s * .3), (x - s * .1, y - s * .1), (x, y - s * .4), (x + s * .22, y - s * .34),
                         (x + s * .1, y - s * .16), (x + s * .3, y + s * .3)]), p)
    elif k == 3:
        for j in (-1, 0, 1):
            c.drawPath(path([(x - s * .45 + i * s * .18, y + j * s * .24 + (s * .1 if i % 2 else 0)) for i in range(6)], False), p)
    elif k == 4:
        c.drawOval(skia.Rect.MakeXYWH(x - s * .28, y - s * .15, s * .56, s * .6), p)
        c.drawLine(x - s * .2, y - s * .35, x + s * .2, y - s * .35, p)
    else:
        c.drawPath(path([(x - s * .4, y + s * .4), (x - s * .4, y + s * .1), (x - s * .1, y + s * .1), (x - s * .1, y - s * .15),
                         (x + s * .2, y - s * .15), (x + s * .2, y - s * .4), (x + s * .42, y - s * .4), (x + s * .42, y + s * .4)]), p)


def far_layer(cols, seed):
    """Tileable far wall with arches and signs (1920 wide)."""
    s = skia.Surface(int(W * SCALE), int(1300 * SCALE))
    c = s.getCanvas()
    c.clear(0)
    c.scale(SCALE, SCALE)
    rng = random.Random(seed)
    for k in range(4):
        x = k * 480
        c.drawRect(skia.Rect.MakeXYWH(x, 0, 120, 1300), P(cols[2]))
        c.drawRect(skia.Rect.MakeXYWH(x + 96, 0, 24, 1300), P(cols[3], alpha=.55))
        c.drawRect(skia.Rect.MakeXYWH(x, 0, 14, 1300), P(cols[5], alpha=.14))
        for y in range(130, 1300, 170):
            glyph(c, rng.randrange(6), x + 58, y, 84, skia.ColorSetA(cols[5], 74))
        pa = skia.Path()
        pa.moveTo(x + 120, 0)
        pa.lineTo(x + 480, 0)
        pa.lineTo(x + 480, 330)
        pa.quadTo(x + 300, 110, x + 120, 330)
        pa.close()
        c.drawPath(pa, P(cols[2]))
        c.drawRect(skia.Rect.MakeXYWH(x + 120, 1060, 360, 240), P(cols[2]))
        c.drawRect(skia.Rect.MakeXYWH(x + 120, 1060, 360, 16), P(cols[5], alpha=.18))
    return s.makeImageSnapshot()


def lamp(c, cols, idx, x, t, k):
    """A torch on the far wall."""
    fl = 1 + .12 * math.sin(t * 13 + k * 3) + .08 * math.sin(t * 29 + k)
    g = bake(("torch", idx), 256, 256, lambda q: q.drawCircle(128, 128, 128, P(cols[6], shader=rad(
        (128, 128), 128, [skia.ColorSetA(cols[6], 125), skia.ColorSetA(cols[6], 0)]))))
    c.drawImageRect(g, skia.Rect.MakeXYWH(x - 200 * fl, 520 - 200 * fl, 400 * fl, 400 * fl), LINEAR, P(0xFFFFFFFF, add=1))
    c.drawRect(skia.Rect.MakeXYWH(x - 9, 540, 18, 84), P(cols[3]))
    for w_, h_, col in ((26, 74, cols[6]), (15, 46, 0xFFFFFFE0)):
        pa = skia.Path()
        pa.moveTo(x - w_, 540)
        pa.quadTo(x - w_, 540 - h_ * .5, x + 8 * math.sin(t * 15 + k), 540 - h_ * fl)
        pa.quadTo(x + w_, 540 - h_ * .5, x + w_, 540)
        pa.close()
        c.drawPath(pa, P(col, alpha=.92))


def part(c, kind, d, a, cols):
    """One moving obstacle, drawn around its own middle."""
    if kind == "wheel":
        c.rotate(math.degrees(a))
        L = d["L"]
        for q in range(4):
            c.rotate(90)
            for w, col in ((38, OL), (26, 0xFFB07838)):
                c.drawLine(0, 0, L, 0, P(col, stroke=w))
            c.drawLine(20, -6, L - 8, -6, P(0xFFE8B878, stroke=5))
        c.drawCircle(0, 0, 40, P(OL))
        c.drawCircle(0, 0, 30, P(0xFFE8B02E))
        c.drawCircle(0, 0, 11, P(OL))
    elif kind == "hammer":
        c.rotate(math.degrees(a))
        L, R = d["L"], d["R"]
        c.drawLine(0, -400, 0, L, P(OL, stroke=26))
        c.drawLine(0, -400, 0, L, P(0xFF8A5A34, stroke=14))
        c.drawCircle(0, L, R + 9, P(OL))
        for q in range(10):
            aa = q * math.pi / 5
            c.drawPath(path([(math.cos(aa - .16) * R, L + math.sin(aa - .16) * R), (math.cos(aa) * (R + 24), L + math.sin(aa) * (R + 24)),
                             (math.cos(aa + .16) * R, L + math.sin(aa + .16) * R)]), P(OL))
        c.drawCircle(0, L, R, P(0xFF777C90, shader=rad((-20, L - 24), R * 1.5, [0xFFDCE2F4, 0xFF7C8298, 0xFF343746], [0, .5, 1])))
    else:
        rr = skia.Rect.MakeLTRB(-32, -640, 32, -14)
        c.drawRect(rr, P(cols[4]))
        for yy in range(-640, -40, 90):
            glyph(c, abs(yy) // 90 % 6, 0, yy + 46, 50, cols[3])
        c.drawRect(rr, P(OL, stroke=11))
        c.drawRect(skia.Rect.MakeLTRB(-32, -40, 32, -14), P(0xFFE8B02E))
        c.drawRect(skia.Rect.MakeLTRB(-32, -40, 32, -14), P(OL, stroke=8))


def free(c, t):
    """The world outside, behind the champion."""
    c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF000000, shader=lin((0, 0), (0, H), [0xFF3A6FC4, 0xFFFFB56A, 0xFFFFE3A0], [0, .62, 1])))
    c.drawCircle(1330, 640, 150, P(0xFFFFF6D0))
    c.drawCircle(1330, 640, 420, P(0xFFFFF0B0, add=1, shader=rad((1330, 640), 420, [0x90FFE9A0, 0x00FFE9A0])))
    for x, w, col in ((330, 760, 0xFFC98F4E), (1620, 460, 0xFFB67F48)):
        c.drawPath(path([(x - w, 900), (x, 900 - w * .8), (x + w, 900)]), P(col))
        c.drawPath(path([(x, 900 - w * .8), (x + w, 900), (x + w * .25, 900)]), P(0xFF000000, alpha=.22))
    c.drawRect(skia.Rect.MakeXYWH(0, 860, W, 300), P(0xFFE8B45E, shader=lin((0, 860), (0, H), [0xFFF2C878, 0xFFC98F4E])))


BOSS = "mummy"
PLACE = "ZONE"
LINES = [("{n} COUNTRIES", "TRAPPED IN A CURSED PYRAMID"), ("{z} DEADLY ZONES", "SOMETHING IS CHASING THEM"), ("ONLY 1 ESCAPES", "FIND YOUR COUNTRY!")]


def use_world(mod):
    """Another world (its own module) replaces the pyramid's colours, walls, dangers, obstacles and texts."""
    for name in ("LOOK", "stone_tile", "far_layer", "glyph", "lamp", "part", "free", "danger", "BOSS", "PLACE", "LINES"):
        if hasattr(mod, name):
            globals()[name] = getattr(mod, name)


class Zone:
    def __init__(self, z, idx):
        self.z, self.idx = z, idx
        self.cols = LOOK[z["key"]]
        self.tex = stone_tile(self.cols, idx)
        self.far = far_layer(self.cols, idx + 50)
        self.floor = z["floor"]
        self.tiles = {}

    def fy(self, x):
        f = self.floor
        lo, hi = 0, len(f) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if f[m][0] <= x:
                lo = m
            else:
                hi = m
        (x0, y0), (x1, y1) = f[lo], f[hi]
        return y0 + (y1 - y0) * min(1, max(0, (x - x0) / max(1e-6, x1 - x0)))

    def tile(self, q):
        """A slice of the course (floor, roof, bridges, pegs), drawn once and kept while it is in the picture."""
        if q in self.tiles:
            return self.tiles[q]
        x0, x1, cols = q * TILE, (q + 1) * TILE, self.cols
        ys = [self.fy(x) for x in range(x0 - 60, x1 + 61, 20)]
        top, bot = min(ys) - sim.CEIL - 560, max(ys) + 620
        h = bot - top
        s = skia.Surface(int((TILE + 2) * SCALE), int(h * SCALE))
        c = s.getCanvas()
        c.clear(0)
        c.scale(SCALE, SCALE)
        c.translate(-x0, -top)
        inside = [p for p in self.floor if x0 - 60 < p[0] < x1 + 60]
        pts = [(x0 - 60, self.fy(x0 - 60))] + inside + [(x1 + 60, self.fy(x1 + 60))]
        for sign in (0, 1):
            s2 = [(x, y - (sim.CEIL if sign else 0)) for x, y in pts]
            far = top - 400 if sign else bot + 400
            body = path(s2 + [(s2[-1][0], far), (s2[0][0], far)])
            c.drawPath(body, P(cols[4], shader=self.tex))
            for d in (0, 90, 190, 300):                            # deeper stone is darker
                c.save()
                c.translate(0, -d if sign else d)
                c.drawPath(body, P(0x30000000))
                c.restore()
            line = path(s2, False)
            c.drawPath(line, P(OL, stroke=30))
            c.drawPath(line, P(cols[4], stroke=20))
            if not sign:
                c.translate(0, -6)
                c.drawPath(line, P(cols[5], stroke=6))
                c.translate(0, 6)
        for a, b in self.z["plats"]:
            for w, col in ((40, OL), (27, cols[4])):
                c.drawLine(*a, *b, P(col, stroke=w))
            c.drawLine(a[0], a[1] - 8, b[0], b[1] - 8, P(cols[5], stroke=6))
        for x, y, r in self.z["pegs"]:
            c.drawCircle(x, y, r + 6, P(OL))
            c.drawCircle(x, y, r, P(0xFFE8B02E, shader=rad((x - 5, y - 6), r * 1.6, [0xFFFFF0B0, 0xFFE0A020, 0xFF8A5210])))
        if len(self.tiles) > 5:
            self.tiles.clear()
        self.tiles[q] = (s.makeImageSnapshot(), top, h)
        return self.tiles[q]

    def camy(self, x):
        return sum(self.fy(x + d) for d in range(-900, 901, 150)) / 13


# ---------------------------------------------------------------- the seven dangers (x = front, screen space)
def wavy(x, t, amp=26, step=36, sp=5.0, n=1.0):
    return [(x + amp * math.sin(y / 70 * n + t * sp) + amp * .5 * math.sin(y / 31 + t * sp * 1.7), y) for y in range(-40, H + 80, step)]


def smooth(pts, x_left):
    p = skia.Path()
    p.moveTo(x_left, pts[0][1])
    p.lineTo(*pts[0])
    for a, b in zip(pts, pts[1:]):
        p.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    p.lineTo(x_left, pts[-1][1])
    p.close()
    return p


def danger(c, key, x, t, floor_at):
    if x < -260:
        return
    if key in ("sand", "poison"):
        a, b, hi, dk = ((0xFFE8B45E, 0xFFB06A2C, 0xFFFFE2A0, 0xFF7A431C) if key == "sand" else
                        (0xFF9BF03C, 0xFF2E9A3A, 0xFFE6FF9E, 0xFF125A2A))
        c.drawPath(smooth(wavy(x + 34, t), -60), P(b))
        c.drawPath(smooth(wavy(x, t), -60), P(a, shader=lin((x - 600, 0), (x + 20, 0), [dk, b, a], [0, .5, 1])))
        c.drawPath(smooth(wavy(x + 4, t), -900), P(hi, stroke=9))
        for k in range(60):
            q = k * 97.3
            bx = x - 30 - (q * 7 % 520)
            by = (q * 13.7 + t * (170 if key == "sand" else -120) * (1 + k % 3 * .4)) % (H + 80) - 40
            rr = 5 + k % 5 * 4
            if key == "sand":
                c.drawCircle(bx, by, rr * .7, P(hi if k % 2 else dk, alpha=.6))
            else:
                c.drawCircle(bx, by, rr + 3, P(hi, stroke=3, alpha=.75))
        for k in range(26):                                     # spray in front
            u = (t * 1.3 + k * .137) % 1
            c.drawCircle(x + 20 + 190 * u, (k * 173 % H) - 60 * math.sin(u * math.pi), 9 * (1 - u) + 2, P(a, alpha=1 - u))
        if key == "poison":
            c.drawPath(smooth(wavy(x, t), -900), P(0xFF9BFF4A, stroke=40, blur=28, alpha=.5))
    elif key == "scarab":
        c.drawPath(smooth(wavy(x - 40, t, 40, 30, 9), -60), P(0xFF0A0E16))
        rng = random.Random(5)
        for k in range(230):
            lane = rng.uniform(0, H + 60)
            off, sp, s = rng.uniform(0, 520), rng.uniform(60, 240), rng.uniform(17, 34)
            bx = x + 40 - (off + t * sp) % 520 + 14 * math.sin(t * 13 + k)
            bx = x + 40 - ((off - t * sp) % 520)
            by = lane + 9 * math.sin(t * 17 + k)
            c.save()
            c.translate(bx, by)
            c.rotate(8 * math.sin(t * 20 + k))
            for j in (-1, 0, 1):
                w = 4 * math.sin(t * 40 + k + j)
                c.drawLine(j * s * .3 + w, -s * .62, j * s * .3 - w, s * .62, P(0xFF05070B, stroke=3))
            c.drawOval(skia.Rect.MakeXYWH(-s * .6, -s * .42, s * 1.2, s * .84), P([0xFF1B4E6B, 0xFF23707A, 0xFF16324E][k % 3]))
            c.drawOval(skia.Rect.MakeXYWH(-s * .4, -s * .34, s * .7, s * .22), P(0xFF9AF2FF, alpha=.55))
            c.drawCircle(s * .62, 0, s * .22, P(0xFF0A1420))
            c.restore()
    elif key == "boulder":
        R = 430
        cy = floor_at(x - R) - R + 6
        cx = x - R
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, max(-60, cx - 60), H + 60), P(0xFF120A14, shader=lin((cx - 500, 0), (cx, 0), [0xF0120A14, 0x00120A14])))
        c.drawCircle(cx, cy, R + 12, P(OL))
        c.drawCircle(cx, cy, R, P(0xFFA08A7A, shader=rad((cx + 120, cy - 180), R * 1.5, [0xFFD8C0A8, 0xFF9A7E70, 0xFF4A343C], [0, .5, 1])))
        c.save()
        c.translate(cx, cy)
        c.rotate(t * 58 % 360)
        for k in range(9):
            a = k * 2.4
            q = R * (.3 + .07 * (k * 5 % 9))
            c.drawPath(path([(math.cos(a) * q, math.sin(a) * q), (math.cos(a + .2) * (q + 50), math.sin(a + .2) * (q + 50)),
                             (math.cos(a + .1) * (q + 95), math.sin(a + .1) * (q + 95))], False), P(0xFF3C2A30, stroke=9, alpha=.8))
        for sx in (-1, 1):                                       # an angry stone face
            c.drawPath(path([(sx * 60, -40), (sx * 215, -110), (sx * 190, 10), (sx * 80, 20)]), P(0xFF24161C))
            c.drawCircle(sx * 135, -34, 24, P(0xFFFF4A2A))
            c.drawCircle(sx * 135, -34, 40, P(0xFFFF6A2A, blur=18, alpha=.7))
        c.drawPath(path([(-170, 130)] + [(-170 + k * 34, 130 + (44 if k % 2 else 0)) for k in range(1, 11)] + [(170, 210), (-170, 210)]), P(0xFF24161C))
        c.restore()
        for k in range(22):
            u = (t * 1.6 + k * .21) % 1
            c.drawCircle(cx + R * .6 + 200 * u - 60, floor_at(cx + R * .5) - 130 * math.sin(u * 2.6) * (k % 5 + 2) / 5, 20 * (1 - u) + 4,
                         P(0xFFCBB09A, alpha=.7 * (1 - u)))
    elif key == "spikes":
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, x - 90, H + 60), P(0xFF4A4E62, shader=lin((x - 700, 0), (x - 90, 0), [0xFF1A1B26, 0xFF6C7189])))
        for y in range(-40, H + 60, 120):
            c.drawLine(-60, y, x - 96, y, P(0xFF23242F, stroke=7))
            for k in range(1, 5):
                xx = x - 90 - k * 170 + (85 if (y // 120) % 2 else 0)
                c.drawLine(xx, y, xx, y + 120, P(0xFF23242F, stroke=7))
        c.drawRect(skia.Rect.MakeLTRB(x - 118, -60, x - 82, H + 60), P(OL))
        c.drawRect(skia.Rect.MakeLTRB(x - 112, -60, x - 90, H + 60), P(0xFFC9A24A))
        sh = 5 * math.sin(t * 30)
        for y in range(-30, H + 60, 78):
            tri = path([(x - 88, y), (x + 14 + sh, y + 36), (x - 88, y + 72)])
            c.drawPath(tri, P(0xFFE9EDF8, shader=lin((0, y), (0, y + 72), [0xFFFFFFFF, 0xFF8890A8])))
            c.drawPath(tri, P(OL, stroke=6))
    elif key == "fire":
        for j, (col, off, amp) in enumerate([(0xFFB4200E, 70, 80), (0xFFF0541A, 30, 66), (0xFFFFA526, -14, 52), (0xFFFFE98A, -90, 40)]):
            pts = []
            for k, y in enumerate(range(-60, H + 100, 46)):
                tip = amp * (1.3 if k % 2 else -.25) * (1 + .5 * math.sin(t * 11 + k * 1.9 + j))
                pts.append((x + off - 30 + tip, y - (t * 210) % 92))
            pts.append((x + off - 30, H + 140))
            c.drawPath(smooth(pts, -60), P(col))
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, x + 420, H + 60), P(0xFFFF7A1A, add=1, shader=lin((x - 60, 0), (x + 420, 0), [0x66FF7A1A, 0x00FF7A1A])))
        for k in range(46):
            u = (t * (.5 + k % 4 * .12) + k * .077) % 1
            c.drawCircle(x + 20 + 420 * u, (k * 211 % (H + 200)) - 200 * u, 7 * (1 - u) + 2, P(0xFFFFD35A if k % 2 else 0xFFFF7A2A, alpha=1 - u))
    else:
        mummy(c, x, t)


def bandages(c, clip, x0, y0, x1, y1, step=46, tilt=22, seed=1):
    c.save()
    c.clipPath(clip, True)
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), P(0xFFD9C79A, shader=lin((x0, y0), (x1, y1), [0xFF9C8558, 0xFFEBDDB4, 0xFFC4AC78], [0, .6, 1])))
    rng = random.Random(seed)
    y = y0 - 60
    while y < y1 + 60:
        a = rng.uniform(-tilt, tilt)
        c.drawLine(x0 - 20, y + a, x1 + 20, y - a, P(0xFF6E5A38, stroke=7, alpha=.85))
        c.drawLine(x0 - 20, y + a + 7, x1 + 20, y - a + 7, P(0xFFFFF6D6, stroke=4, alpha=.55))
        y += step * rng.uniform(.75, 1.2)
    c.restore()


def mummy(c, x, t, scale=1.0, hands=True):
    """The Mummy King: a giant wrapped head with glowing eyes and two grabbing hands. x = the reach of his hands."""
    c.save()
    c.translate(x, H / 2 + 20 + 14 * math.sin(t * 2.4))
    c.scale(scale, scale)
    if hands:
        c.drawRect(skia.Rect.MakeLTRB(-1500, -900, -300, 900), P(0xFF0A0612, shader=lin((-900, 0), (-300, 0), [0xFF0A0612, 0x000A0612])))
    c.drawImageRect(bake("mglow", 256, 256, lambda q: q.drawCircle(128, 128, 128, P(0xFFFFFFFF, shader=rad(
        (128, 128), 128, [0x806AFF9A, 0x506AFF9A, 0x006AFF9A], [0, .7, 1])))), skia.Rect.MakeXYWH(-1080, -650, 1300, 1300), LINEAR)
    # head
    hd = skia.Path()
    hd.addOval(skia.Rect.MakeLTRB(-790, -400, -130, 420))
    crown = path([(-770, -230), (-840, -560), (-640, -430), (-460, -640), (-290, -430), (-100, -560), (-150, -230)])
    c.drawPath(crown, P(0xFFE8B02E, shader=lin((-800, -640), (-150, -230), [0xFFFFE27A, 0xFFC27E18])))
    c.drawPath(crown, P(OL, stroke=16))
    for gx, gy in ((-460, -440), (-680, -380), (-250, -380)):
        c.drawCircle(gx, gy, 34, P(OL))
        c.drawCircle(gx, gy, 25, P(0xFF2ED6C8))
        c.drawCircle(gx - 8, gy - 9, 8, P(0xFFFFFFFF, alpha=.8))
    bandages(c, hd, -800, -410, -120, 430, 62, 34, 3)
    c.drawPath(hd, P(OL, stroke=16))
    open_ = 60 + 34 * math.sin(t * 5)
    for ex in (-560, -300):
        hole = skia.Path()
        hole.addOval(skia.Rect.MakeXYWH(ex - 92, -150, 184, 160))
        c.drawPath(hole, P(0xFF0B0710))
        c.drawCircle(ex + 14, -66, 46, P(0xFF4AFF8A, blur=30))
        c.drawCircle(ex + 14, -66, 34, P(0xFFB9FFD0))
        c.drawCircle(ex + 24, -66, 15, P(0xFF0B3A20))
        s = 1 if ex < -430 else -1
        c.drawPath(path([(ex - 120, -190 - 40 * s), (ex + 120, -190 + 40 * s), (ex + 120, -120 + 40 * s), (ex - 120, -120 - 40 * s)]),
                   P(0xFFCDB888))
        c.drawLine(ex - 118, -118 - 40 * s, ex + 118, -118 + 40 * s, P(OL, stroke=13))
    m = skia.Path()
    m.addOval(skia.Rect.MakeLTRB(-600, 130, -270, 160 + open_ * 2.2))
    c.drawPath(m, P(0xFF0B0710))
    c.save()
    c.clipPath(m, True)
    for k in range(8):
        c.drawPath(path([(-600 + k * 44, 120), (-566 + k * 44, 120), (-583 + k * 44, 186)]), P(0xFFF3E9C8))
    c.restore()
    c.drawPath(m, P(OL, stroke=12))
    for sy in (-1, 1) if hands else ():
        c.save()
        c.translate(-170 + 24 * math.sin(t * 6 + sy), sy * 300)
        c.rotate(sy * -8)
        hand(c, sy)
        c.restore()
    c.restore()


def hand(c, sy):
    """A bandaged arm that comes from the left, with four clawed fingers."""
    arm = path([(-700, sy * 120 - 62), (-40, -66), (-40, 66), (-700, sy * 120 + 62)])
    bandages(c, arm, -720, -240, 0, 240, 54, 40, 8 + sy)
    c.drawPath(arm, P(OL, stroke=14))
    for k in range(4):
        yy = -78 + k * 50
        fg = skia.Path()
        fg.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-46, yy, 200 - abs(k - 1.5) * 26, 44), 22, 22))
        bandages(c, fg, -50, yy - 4, 170, yy + 50, 30, 8, 20 + k)
        c.drawPath(fg, P(OL, stroke=11))
        tip = 154 - abs(k - 1.5) * 26
        c.drawPath(path([(tip - 26, yy + 6), (tip + 26, yy + 22), (tip - 26, yy + 38)]), P(0xFF3A2C20))


# ---------------------------------------------------------------- the show
class Show:
    """zones = result of escape_sim.run_show. The timeline is a list of segments (kind, frames, data)."""

    def __init__(self, zones, title, theme_word):
        self.title, self.word = title, theme_word
        self.z = [Zone(z, k) for k, z in enumerate(zones)]
        self.balls = Balls()
        self.icons = {}
        self.all = zones[0]["start"]
        self.n = len(self.all)
        self.champ = zones[-1]["safe"][0]
        self.seg = [("intro", int(7.5 * FPS), None)]
        for k, z in enumerate(zones):
            self.seg.append(("card", int(4.6 * FPS), k))
            n = len(z["frames"])
            self.seg.append(("zone", n, k))
        door = next(e[0] for e in zones[-1]["events"] if e[1] == "door")
        self.slow = (door - int(1.1 * FPS), door + int(.2 * FPS), .33)          # the last metres in slow motion
        a, b, s = self.slow
        self.seg[-1] = ("zone", len(zones[-1]["frames"]) + int((b - a) * (1 / s - 1)), len(zones) - 1)
        self.seg.append(("outro", int(19 * FPS), None))
        self.start = [0]
        for s_ in self.seg:
            self.start.append(self.start[-1] + s_[1])
        self.total = self.start[-1]
        gone = {}
        for k, z in enumerate(zones):
            for f, e, cc, *_ in z["events"]:
                if e == "caught":
                    gone[cc] = (k, f)
            door_f = next(e[0] for e in z["events"] if e[1] == "door")
            for cc in z["caught"]:
                gone.setdefault(cc, (k, door_f))
        self.gone = gone
        self.rank = [self.champ] + [cc for cc, _ in sorted(gone.items(), key=lambda kv: kv[1], reverse=True)]

    def film_time(self, zone, f):
        """Seconds on the timeline for frame f of a zone (for sound)."""
        a, b, s = self.slow
        if zone == len(self.z) - 1:
            f = f if f < a else a + (f - a) / s if f < b else a + (b - a) / s + f - b
        return (self.start[2 + 2 * zone] + f) / FPS

    # -------------------------------------------- one frame
    def draw(self, c, i):
        k = max(j for j in range(len(self.seg)) if self.start[j] <= i)
        kind, n, d = self.seg[k]
        f = i - self.start[k]
        c.clear(0xFF000000)
        if kind == "intro":
            self.intro(c, f, n)
        elif kind == "card":
            self.card(c, d, f, n)
        elif kind == "zone":
            self.zone(c, d, f, n)
        else:
            self.outro(c, f, n)

    def scene(self, c, zn, cx, t, y0=None):
        """Sky, far wall, floor and roof for a camera at course x = cx. Returns (screen offset x, y)."""
        cols = zn.cols
        cy = zn.camy(cx)
        ox, oy = W / 2 - cx, 800 - cy
        put(c, bake(("sky", zn.idx), W, H, lambda q: q.drawRect(
            skia.Rect.MakeWH(W, H), P(cols[0], shader=lin((0, 0), (0, H), [cols[0], cols[1]])))), 0, 0, W, H)
        for k in range(3):                                        # light shafts
            x = (k * 760 - cx * .12) % (W + 700) - 350
            c.drawPath(path([(x, -20), (x + 150, -20), (x - 150, H), (x - 420, H)]), P(cols[5], alpha=.07))
        px = -(cx * .45) % W
        fy = -120 - (cy * .12) % 40
        for q in (px - W, px):
            put(c, zn.far, q, fy, W, 1300)
        for k in range(-1, 5):                                    # torches on the far wall
            x = px - W + (k + 1) * 480 + 300
            if -200 < x < W + 200:
                lamp(c, zn.cols, zn.idx, x, t, k)
        for q in range(int((cx - W / 2) // TILE), int((cx + W / 2) // TILE) + 1):
            im, top, h = zn.tile(q)
            put(c, im, q * TILE + ox, top + oy, TILE + 2, h)
        return ox, oy

    def parts(self, c, zn, kin, ox, oy, t):
        cols = zn.cols
        z = zn.z
        for x0, x1, y0, y1 in z["boosts"]:
            if -900 < x0 + ox < W + 100:
                for k in range(int((x1 - x0) / 90)):
                    x = x0 + 45 + k * 90
                    y = (min(p for p in [zn.fy(x)] + [a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in z["plats"]
                                                      if a[0] <= x <= b[0]])) - 36
                    a = .35 + .6 * max(0, math.sin(t * 9 - k * .9))
                    c.drawPath(path([(x + ox - 16, y + oy - 18), (x + ox + 10, y + oy), (x + ox - 16, y + oy + 18)], False),
                               P(cols[6], stroke=10, alpha=a))
        for (kind, d), (x, y, a) in zip(z["kin"], kin):
            if not -800 < x + ox < W + 800:
                continue
            c.save()
            c.translate(x + ox, y + oy)
            part(c, kind, d, a, cols)
            c.restore()

    def exit_door(self, c, zn, ox, oy, t, door):
        x = zn.z["exit"] + ox + 60
        if not -500 < x < W + 700:
            return
        y = zn.fy(zn.z["exit"] + 60) + oy
        c.drawCircle(x + 60, y - 170, 520, P(0xFFFFF0B0, add=1, shader=rad((x + 60, y - 170), 520, [0xB0FFE9A0, 0x00FFE9A0])))
        arch = skia.Path()
        arch.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 40, y - 400, 250, 440), 110, 110))
        c.drawPath(arch, P(0xFFFFFBE0, shader=lin((x - 40, 0), (x + 210, 0), [0xFFFFF7D0, 0xFFFFFFFF])))
        if door > 0:
            c.save()
            c.clipPath(arch, True)
            hh = 440 * ease(door)
            c.drawRect(skia.Rect.MakeXYWH(x - 40, y - 400, 250, hh), P(zn.cols[4]))
            c.drawRect(skia.Rect.MakeXYWH(x - 40, y - 400 + hh - 26, 250, 26), P(0xFFE8B02E))
            glyph(c, 1, x + 85, y - 400 + hh - 200, 150, zn.cols[3])
            c.restore()
        c.drawPath(arch, P(OL, stroke=44))
        c.drawPath(arch, P(0xFFE8B02E, stroke=28))
        text(c, x + 85, y - 455, "EXIT", 74, 0xFF9BFF6A)

    def zone(self, c, zi, f, n):
        zn = self.z[zi]
        z = zn.z
        fr = z["frames"]
        ff = float(f)
        if zi == len(self.z) - 1:
            a, b, s = self.slow
            if f >= a:
                ff = a + (f - a) * s if f < a + (b - a) / s else b + f - (a + (b - a) / s)
        i0 = min(len(fr) - 1, int(ff))
        i1 = min(len(fr) - 1, i0 + 1)
        u = ff - int(ff)
        A, B = fr[i0], fr[i1]
        mix = lambda p, q: p + (q - p) * u                                   # noqa: E731
        t = ff / FPS
        cam = mix(A["cam"], B["cam"])
        near = 0.0
        if A["b"]:
            near = max(0, 1 - (min(b[0] for b in A["b"].values()) - A["d"]) / 420)
        shake = 5 * near if z["key"] in ("boulder", BOSS, "spikes") else 2 * near
        c.save()
        c.translate(shake * math.sin(t * 47), shake * math.cos(t * 41))
        ox, oy = self.scene(c, zn, cam, t)
        self.exit_door(c, zn, ox, oy, t, A["door"])
        self.parts(c, zn, [tuple(mix(p, q) if j < 2 else (q - (q - p) * (1 - u)) for j, (p, q) in enumerate(zip(ka, kb)))
                           for ka, kb in zip(A["k"], B["k"])], ox, oy, t)
        r = z["r"]
        named = len(z["start"]) <= 18
        alive = sorted(A["b"].items(), key=lambda kv: kv[1][0])
        lead = alive[-1][0] if alive else None
        for cc, (x, y, a) in alive:                                          # shadows first
            sx = x + ox
            if -100 < sx < W + 100:
                fy = zn.fy(x) + oy - 12
                q = max(0, 1 - (fy - y - oy - r) / 300)
                if q > 0:
                    c.drawOval(skia.Rect.MakeXYWH(sx - r * q, fy - 9 * q, 2 * r * q, 18 * q), P(0xFF000000, alpha=.38 * q))
        for cc, (x, y, a) in alive:
            q = B["b"].get(cc, (x, y, a))
            X, Y, an = mix(x, q[0]) + ox, mix(y, q[1]) + oy, mix(a, q[2])
            if not -120 < X < W + 120:
                continue
            pv = fr[max(0, i0 - 6)]["b"].get(cc, (x, y, a))
            vx, vy = (x - pv[0]) / 6, (y - pv[1]) / 6
            fear = min(1, max(0, 1 - (x - A["d"] - 60) / 430))
            lk = (-.9, 0) if fear > .5 and (t * 1.3 + stable(cc) % 7) % 2 < .9 else (min(1, .35 + vx / 12), max(-1, min(1, vy / 10)))
            self.balls.draw(c, cc, X, Y, r, an, lk, fear, t)
            if named:
                text(c, X, Y - r - 26, NAME[cc].upper() if len(z["start"]) <= 5 else LABEL[cc], 30)
            if cc == lead and len(alive) > 1:
                y0 = Y - r - (62 if named else 22) - 4 * abs(math.sin(t * 5))
                cr = path([(X - 26, y0), (X - 30, y0 - 30), (X - 13, y0 - 16), (X, y0 - 38), (X + 13, y0 - 16), (X + 30, y0 - 30), (X + 26, y0)])
                c.drawPath(cr, P(OL, stroke=9))
                c.drawPath(cr, P(0xFFFFD23A))
        danger(c, z["key"], mix(A["d"], B["d"]) + ox, t, lambda sx: zn.fy(sx - ox) + oy)
        ev = [e for e in z["events"] if 0 <= ff - e[0] < 110 and e[1] in ("caught", "safe")]
        for e in ev:
            v = (ff - e[0]) / FPS
            if e[1] == "caught" and v < .7:
                X, Y = e[3] + ox, e[4] + oy
                self.balls.draw(c, e[2], X - 120 * v, Y - 170 * v + 330 * v * v, r * (1 - v / .8), -v * 9, dead=True)
            elif e[1] == "safe" and v < .5:
                for k in range(10):
                    aa = k * .628
                    c.drawCircle(e[3] + ox + 110 + math.cos(aa) * 190 * v, e[4] + oy + math.sin(aa) * 190 * v, 9 * (1 - v * 2), P(0xFFFFF27A))
        c.restore()
        put(c, bake("vignette", W, H, lambda q: q.drawRect(skia.Rect.MakeWH(W, H), P(0xFF000000, shader=rad(
            (W / 2, H / 2), 1180, [0x00000000, 0x00000000, 0x78000000], [0, .62, 1])))), 0, 0, W, H)
        self.hud(c, zi, ff, len(alive))
        # who was just caught: a big plate, one at a time
        cau = [e for e in ev if e[1] == "caught"]
        if cau:
            e = cau[-1]
            v = (ff - e[0]) / FPS
            u2 = back(v / .3) if v < 1.45 else 1 - ease((v - 1.45) / .35)
            x = -700 + 760 * u2
            nm = NAME[e[2]].upper() + " IS OUT!"
            w = skia.Font(FONT, 58).measureText(nm)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, 925, w + 190, 112), 56, 56), P(OL))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 8, 933, w + 174, 96), 48, 48), P(0xFFD8281E))
            self.balls.draw(c, e[2], x + 66, 981, 46, 0, dead=True)
            text(c, x + 134, 980, nm, 58, align="l")
        safe = sum(1 for e in z["events"] if e[1] == "safe" and e[0] <= ff)
        left = z["out"] - safe
        if safe and z["out"] > 1:
            pop = 1 + .25 * max(0, 1 - (ff - max(e[0] for e in z["events"] if e[1] == "safe" and e[0] <= ff)) / 12)
            text(c, W - 60, 985, f"{left} SPOTS LEFT" if left > 1 else "LAST SPOT!" if left == 1 else "DOOR CLOSED!", 74 * pop,
                 0xFF9BFF6A if left > 3 else 0xFFFFD23A if left else 0xFFFF6A50, align="r")
        elif z["out"] == 1 and safe:
            text(c, W / 2, 330, NAME[self.champ].upper() + " ESCAPES!", 150, 0xFFFFE04A, max_w=1700)
        if f < 14:
            c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF000000, alpha=1 - f / 14))

    def icon(self, cc, r):
        if cc not in self.icons:
            s = skia.Surface(64, 64)
            s.getCanvas().clear(0)
            self.balls.draw(s.getCanvas(), cc, 32, 32, r, eyes=False)
            self.icons[cc] = s.makeImageSnapshot()
        return self.icons[cc]

    def hud(self, c, zi, ff, _n):
        z = self.z[zi].z
        c.drawRect(skia.Rect.MakeWH(W, 170), P(0xFF000000, shader=lin((0, 0), (0, 170), [0xD8000000, 0x00000000])))
        w = text(c, 40, 48, f"{PLACE} {zi + 1}/{len(self.z)}", 40, self.z[zi].cols[6], align="l")
        text(c, 62 + w, 48, z["title"], 40, align="l")
        gone = {cc for cc, (k, f) in self.gone.items() if (k, f) <= (zi, ff)}
        text(c, W - 40, 48, f"{self.n - len(gone)} LEFT", 52, 0xFFFFE04A, align="r")
        lead = self.z[zi].z["exit"]
        fr = z["frames"][min(len(z["frames"]) - 1, int(ff))]
        xs = [b[0] for b in fr["b"].values()]
        prog = min(1, max(0, (max(xs) if xs else lead) / lead))
        step = min(46, 1840 / self.n)                                        # every country, all the time
        x0 = W / 2 - step * (self.n - 1) / 2
        for k, cc in enumerate(sorted(self.all)):
            x = x0 + k * step
            c.drawImage(self.icon(cc, step * .40), x - 32, 112 - 32, skia.SamplingOptions(skia.FilterMode.kLinear),
                        P(0xFFFFFFFF, alpha=.3 if cc in gone else 1))
            if cc in gone:
                c.drawLine(x - 11, 101, x + 11, 123, P(0xFFFF4030, stroke=6))
        c.drawRect(skia.Rect.MakeXYWH(0, H - 10, W, 10), P(0x90000000))
        c.drawRect(skia.Rect.MakeXYWH(0, H - 10, W * prog, 10), P(self.z[zi].cols[6]))

    def card(self, c, zi, f, n):
        zn = self.z[zi]
        z = zn.z
        t = f / FPS
        self.scene(c, zn, 700 + f * 3.0, t)
        dx = -430 + 520 * ease(t / 1.6) + 26 * math.sin(t * 4)
        danger(c, z["key"], dx + (90 if z["key"] != BOSS else 260), t, lambda sx: 860)
        c.drawRect(skia.Rect.MakeWH(W, H), P(0x78000000))
        text(c, W / 2 + 130, 190, f"{PLACE} {zi + 1} OF {len(self.z)}", 66, zn.cols[6])
        text(c, W / 2 + 130, 330, z["title"], 158 * back(t / .3), max_w=1450)
        k = len(z["start"])
        cols = min(k, 14 if k > 20 else 10 if k > 8 else 8)
        rows = math.ceil(k / cols)
        r = min(48 if k > 20 else 62, 150 if k <= 5 else 999) if k > 8 else 78
        gap = 2 * r + 16
        y0 = 640 - (rows - 1) * gap / 2
        for j, cc in enumerate(z["start"]):
            row = j // cols
            inrow = min(cols, k - row * cols)
            x = W / 2 + 130 + (j % cols - (inrow - 1) / 2) * gap
            v = back((t - .25 - j * .012) / .3)
            if v > 0.01 and t > .25 + j * .012:
                self.balls.draw(c, cc, x, y0 + row * gap - 9 * abs(math.sin(t * 5 + j)), r * v, look=(-.8, .1), fear=.55, t=t)
        if t > 1.1:
            out = z["out"]
            s = f"{k} COUNTRIES, ONLY {out} GET OUT" if out > 1 else f"{k} COUNTRIES LEFT. ONLY 1 ESCAPES!"
            text(c, W / 2 + 130, 935, s, 74 * back((t - 1.1) / .3), 0xFFFFE04A, max_w=1500)
        e = min(f, n - 1 - f)
        if e < 12:
            c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF000000, alpha=1 - e / 12))

    def intro(self, c, f, n):
        t = f / FPS
        zn = self.z[-1]
        self.scene(c, zn, 900 + f * 7, t)
        danger(c, BOSS, 300 + 60 * math.sin(t * 2), t, lambda sx: 860)
        for j, cc in enumerate(self.all):                       # the whole field runs for its life
            row, col = j % 5, j // 5
            x = 560 + col * 172 + (row % 2) * 80 + 26 * math.sin(t * 3 + j)
            y = 852 - row * 92 - 60 * abs(math.sin(t * 6 + j * 1.7))
            self.balls.draw(c, cc, x, y, 48, t * 6 + j, look=(-.8 if j % 3 == 0 else .9, 0), fear=.9, t=t)
        c.drawRect(skia.Rect.MakeWH(W, 380), P(0xFF000000, shader=lin((0, 0), (0, 380), [0xC0000000, 0x00000000])))
        lines = LINES
        k = min(2, int(t / 2.5))
        v = t - k * 2.5
        text(c, W / 2 + 60, 150, lines[k][0].format(n=self.n, z=len(self.z)), 170 * (0.85 + .15 * back(v / .2)), 0xFFFFE04A)
        text(c, W / 2 + 60, 285, lines[k][1], 78)
        if f > n - 12:
            c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF000000, alpha=1 - (n - f) / 12))

    def outro(self, c, f, n):
        t = f / FPS
        free(c, t)
        for k in range(90):
            x = (k * 211.7 + 40 * math.sin(t * 2 + k)) % W
            y = (k * 97.3 + t * (150 + k % 5 * 40)) % (H + 60) - 30
            c.save()
            c.translate(x, y)
            c.rotate(t * 200 + k * 40)
            c.drawRect(skia.Rect.MakeXYWH(-9, -5, 18, 10), P([0xFFFF4A5A, 0xFFFFD23A, 0xFF4AD66A, 0xFF4AA8FF, 0xFFFFFFFF][k % 5]))
            c.restore()
        nm = NAME[self.champ].upper()
        if t < 7:
            self.balls.draw(c, self.champ, W / 2, 610 - 46 * abs(math.sin(t * 4.2)), 200 * back(t / .4), 0, (0, 0), 0, t)
            y0 = 392 - 46 * abs(math.sin(t * 4.2))
            cr = path([(W / 2 - 110, y0 + 28), (W / 2 - 132, y0 - 100), (W / 2 - 56, y0 - 38), (W / 2, y0 - 134), (W / 2 + 56, y0 - 38), (W / 2 + 132, y0 - 100), (W / 2 + 110, y0 + 28)])
            c.drawPath(cr, P(OL, stroke=22))
            c.drawPath(cr, P(0xFFFFD23A))
            text(c, W / 2, 130, nm, 170, 0xFFFFE04A, max_w=1700)
            text(c, W / 2, 940, "ESCAPED THE " + self.word, 104, max_w=1700)
        else:
            v = t - 7
            text(c, W / 2, 110, "FINAL RANKING", 100, 0xFFFFE04A)
            for k, cc in enumerate(self.rank[:5]):
                q = back((v - k * .12) / .35) if v > k * .12 else 0
                if q <= 0:
                    continue
                y = 250 + k * 122
                x = 90 - 900 * (1 - q)
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y - 52, 800, 104), 52, 52), P(0xE8FFC928 if k == 0 else 0xD0201812))
                text(c, x + 62, y, str(k + 1), 62, align="c")
                self.balls.draw(c, cc, x + 156, y, 42, 0, (0, 0), 0, t)
                text(c, x + 222, y, NAME[cc].upper(), 54, align="l", max_w=540)
            text(c, 1420, 960, "WHICH COUNTRY NEXT? COMMENT!", 58, 0xFFFFE04A, max_w=900)
            text(c, 490, 960, "SUBSCRIBE FOR THE NEXT ESCAPE", 52, max_w=800)
        if f < 20:
            c.drawRect(skia.Rect.MakeWH(W, H), P(0xFFFFFFFF, alpha=1 - f / 20))
