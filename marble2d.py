"""MARBLE RUN — Algodoo-style country marble race for Shorts (portrait 1080x1920).

A long course that scrolls with the race: start box, then a different mix of classic marble-run parts every level
(zigzag ramps, funnels, peg boards, paddle wheels, conveyor belts, ski jumps, seesaws, splitters), and a
checkered FINISH line. The first half across the finish qualify; the rest are eliminated. Until one champion is left.

Look: light "physics sandbox" background with a grid, thick plastic/wood parts with outlines, shadows and
highlights, glossy flag marbles, a camera that follows the leader, and a live top-5 leaderboard.

Same interface as factory2d (render_video / pick_seed / meta), so daily.py can switch between them.
"""
import math
import os
import random
import subprocess
import wave

import numpy as np
import pymunk
from PIL import Image, ImageDraw, ImageFilter

import factory2d as F
from countries import COUNTRIES

W, H = 1080, 1920
X0, X1 = 40, 1040
WIDTH = X1 - X0
HUD_H = 250
LONG = False
LABELS = {}          # "YOUR race": country code -> viewer's name shown on that ball
BIG = False          # a long video with (almost) every country: small marbles, a third out per level


def _set_layout(layout):
    """portrait = Shorts (1080x1920); landscape = long videos (1920x1080, all countries)."""
    global W, H, X0, X1, WIDTH, HUD_H, LONG
    LONG = layout == "landscape"
    W, H = (1920, 1080) if LONG else (1080, 1920)
    X0, X1 = 40, W - 40
    WIDTH = X1 - X0
    HUD_H = 150 if LONG else 250
FPS, SUB = F.FPS, 4
OL = (28, 30, 38)

# light, sandbox-style looks per place (bg top/bottom, grid, main part colour, accent, pegs)
LOOKS = {
    "factory": dict(bg=((222, 228, 236), (176, 186, 200)), grid=(196, 204, 216), main=(120, 132, 150), acc=(250, 190, 40), peg=(90, 96, 110)),
    "space":   dict(bg=((34, 36, 84), (10, 10, 34)), grid=(48, 50, 104), main=(90, 200, 255), acc=(255, 90, 200), peg=(200, 210, 255)),
    "ice":     dict(bg=((232, 244, 252), (168, 206, 236)), grid=(206, 226, 242), main=(120, 180, 230), acc=(255, 255, 255), peg=(70, 120, 180)),
    "jungle":  dict(bg=((214, 238, 200), (128, 176, 112)), grid=(190, 220, 176), main=(170, 112, 60), acc=(90, 170, 70), peg=(110, 80, 50)),
    "volcano": dict(bg=((255, 220, 186), (186, 92, 52)), grid=(240, 196, 160), main=(80, 64, 64), acc=(255, 120, 30), peg=(60, 40, 40)),
    "candy":   dict(bg=((255, 232, 244), (244, 182, 214)), grid=(250, 210, 230), main=(255, 110, 170), acc=(110, 220, 190), peg=(250, 250, 250)),
    "sea":     dict(bg=((168, 222, 246), (34, 98, 160)), grid=(150, 204, 236), main=(255, 140, 90), acc=(255, 220, 80), peg=(240, 240, 250)),
    "neon":    dict(bg=((40, 26, 64), (12, 8, 26)), grid=(60, 42, 92), main=(255, 60, 200), acc=(60, 240, 255), peg=(240, 240, 255)),
    "xmas":    dict(bg=((34, 56, 104), (14, 22, 52)), grid=(46, 70, 120), main=(214, 40, 52), acc=(40, 160, 80), peg=(250, 206, 70)),
}
LOOK = {}

PARTS = ["zigzag", "funnel", "pegs", "wheel", "conveyor", "jump", "seesaw", "split"]


def ball_radius(n):
    if BIG and n > 20:
        return 15 if n > 150 else 18 if n > 80 else 22 if n > 40 else 27
    return 30 if n > 20 else 36 if n > 10 else 44 if n > 5 else 52 if n > 2 else 60


def _mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


class Course:
    """One level's course: start box on top, parts below, finish line at the bottom."""

    def __init__(self, n, r, rng, length):
        self.n, self.r = n, r
        self.space = pymunk.Space()
        self.space.gravity = (0, 1900)
        self.space.iterations = 20
        self.statics = []          # (a, b, rad, colour) for drawing
        self.pegs = []             # (x, y, rad)
        self.belts = []            # (a, b, speed)
        self.kin = []              # (kind, body, size, extra)
        self.parts = []
        sb = self.space.static_body

        def seg(a, b, rad=10, col=None, el=0.3, fr=0.2):
            s = pymunk.Segment(sb, a, b, rad)
            s.elasticity, s.friction = el, fr
            self.space.add(s)
            self.statics.append((a, b, rad, col or LOOK["main"]))
            return s
        self.seg = seg

        # start box
        cols = max(1, int((WIDTH - 20) // (2 * r + 8)))
        rows = math.ceil(n / cols)
        top = HUD_H + (60 if LONG else 120)
        self.spawn = [(X0 + 14 + r + (k % cols) * (2 * r + 8) + (r if (k // cols) % 2 else 0) * 0.5,
                       top + r + (k // cols) * (2 * r + 6)) for k in range(n)]
        self.gate_y = top + rows * (2 * r + 6) + 14
        self.gate = seg((X0, self.gate_y), (X1, self.gate_y), 10, LOOK["acc"])
        y = self.gate_y + 2 * r + 70
        # the course
        while y < self.gate_y + length:
            kind = rng.choice([p for p in PARTS if not self.parts or p != self.parts[-1]])
            y = getattr(self, "_" + kind)(y, rng)
            self.parts.append(kind)
        self.finish_y = y + 40
        self.bottom = self.finish_y + 260
        seg((X0, self.bottom), (X1, self.bottom), 10)            # floor under the finish (never reached in practice)
        # side walls (the whole course)
        seg((X0, 0), (X0, self.bottom), 12, OL)
        seg((X1, 0), (X1, self.bottom), 12, OL)

    def lane(self):
        return 2.6 * self.r + 60

    # ------------------------------------------------------------ parts (each returns the y where the next starts)
    def _zigzag(self, y, rng):
        r, Lr = self.r, WIDTH * 0.55
        slope = math.radians(rng.uniform(22, 26))
        dy = Lr * math.tan(slope)
        spacing = dy * (1 - (WIDTH - Lr) / Lr) + 2.4 * r + 60
        left = rng.random() < 0.5
        for k in range(rng.choice([2, 3])):
            a, b = ((X0, y), (X0 + Lr, y + dy)) if left else ((X1, y), (X1 - Lr, y + dy))
            self.seg(a, b, 11, fr=0.08)
            end = y + dy
            y += spacing
            left = not left
        return end + 2 * r + 70

    def _funnel(self, y, rng):
        r = self.r
        hole = 3 * r + 70
        c = W / 2 + rng.uniform(-120, 120)
        hl, hr = c - hole / 2, c + hole / 2
        h = max(hl - X0, X1 - hr) * math.tan(math.radians(32))
        self.seg((X0, y), (hl, y + h * (hl - X0) / max(hl - X0, X1 - hr)), 11, LOOK["acc"], fr=0.05)
        self.seg((X1, y), (hr, y + h * (X1 - hr) / max(hl - X0, X1 - hr)), 11, LOOK["acc"], fr=0.05)
        return y + h + 2 * r + 80

    def _pegs(self, y, rng):
        r = self.r
        sp = 2 * r + 74
        rows = rng.choice([3, 4])
        for j in range(rows):
            yy = y + 20 + j * sp * 0.8
            x = X0 + self.lane() * 0.75 + (sp / 2 if j % 2 else 0)
            while x < X1 - self.lane() * 0.75:
                c = pymunk.Circle(self.space.static_body, 13, (x, yy))
                c.elasticity, c.friction = 0.55, 0.2
                self.space.add(c)
                self.pegs.append((x, yy, 13))
                x += sp
        return y + 20 + (rows - 1) * sp * 0.8 + 2 * r + 80

    def _wheel(self, y, rng):
        r = self.r
        R = min(WIDTH * 0.27, WIDTH / 2 - self.lane())
        cx, cy = W / 2, y + R + 10
        b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        b.position = (cx, cy)
        b.angular_velocity = rng.choice([1, -1]) * rng.uniform(1.4, 2.0)
        arms = 6
        shapes = []
        for k in range(arms):
            a = 2 * math.pi * k / arms
            s = pymunk.Segment(b, (0, 0), (R * math.cos(a), R * math.sin(a)), 10)
            s.elasticity, s.friction = 0.3, 0.5
            shapes.append(s)
        self.space.add(b, *shapes)
        self.kin.append(("wheel", b, R, arms))
        # guide rails from the walls toward the wheel
        g = R * 0.55
        self.seg((X0, y - 30), (cx - R - 2 * r - 30, y + g), 10, fr=0.1)
        self.seg((X1, y - 30), (cx + R + 2 * r + 30, y + g), 10, fr=0.1)
        return cy + R + 2 * r + 60

    def _conveyor(self, y, rng):
        r = self.r
        left = rng.random() < 0.5
        Lr = WIDTH - self.lane()
        dy = Lr * math.tan(math.radians(10))
        a, b = ((X0, y), (X1 - self.lane(), y + dy)) if left else ((X1, y), (X0 + self.lane(), y + dy))
        s = pymunk.Segment(self.space.static_body, a, b, 12)
        s.elasticity, s.friction = 0.1, 0.9
        L_ = math.dist(a, b)
        speed = 650
        s.surface_velocity = (-(b[0] - a[0]) / L_ * speed, -(b[1] - a[1]) / L_ * speed)
        self.space.add(s)
        self.belts.append((a, b, speed))
        return y + dy + 2 * r + 80

    def _jump(self, y, rng):
        """Ski jump: a curved ramp that launches the marbles across the screen."""
        r = self.r
        left = rng.random() < 0.5
        pts, x, yy = [], 0.0, 0.0
        L_ = WIDTH * 0.5
        n = 14
        for k in range(n + 1):
            ang = math.radians(52 - 62 * k / n)      # steep -> slightly upward lip
            pts.append((x, yy))
            x += L_ / n
            yy += L_ / n * math.tan(ang)
        low = max(p[1] for p in pts)
        for p, q in zip(pts, pts[1:]):
            a = (X0 + p[0], y + p[1]) if left else (X1 - p[0], y + p[1])
            b = (X0 + q[0], y + q[1]) if left else (X1 - q[0], y + q[1])
            self.seg(a, b, 11, LOOK["acc"], fr=0.05)
        # landing ramp on the far side, sloping back down toward the middle
        lx = X1 if left else X0
        land_y = y + low + 2 * r + 120
        tip = (lx - WIDTH * 0.42, land_y + WIDTH * 0.42 * math.tan(math.radians(24))) if left else \
              (lx + WIDTH * 0.42, land_y + WIDTH * 0.42 * math.tan(math.radians(24)))
        self.seg((lx, land_y), tip, 11, fr=0.08)
        return max(y + low, tip[1]) + 2 * r + 80

    def _seesaw(self, y, rng):
        r = self.r
        half = min(WIDTH * 0.13, WIDTH * 0.25 - (2.4 * r + 50))
        cy = y + 60
        if half < 70:                                   # big marbles: one long plank in the middle
            xs, half = [W / 2], WIDTH / 2 - self.lane()
        else:
            xs = [X0 + WIDTH * 0.25, X0 + WIDTH * 0.75]
        for k, cx in enumerate(xs):
            b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            b.position = (cx, cy)
            s = pymunk.Segment(b, (-half, 0), (half, 0), 11)
            s.elasticity, s.friction = 0.3, 0.3
            self.space.add(b, s)
            self.kin.append(("seesaw", b, half, rng.uniform(0, 6.28)))
        return cy + half * math.sin(0.42) + 2 * r + 90

    def _split(self, y, rng):
        r = self.r
        half = WIDTH * 0.24
        h = half * math.tan(math.radians(30))
        c = W / 2
        self.seg((c - half, y + h), (c, y), 11, LOOK["acc"], fr=0.05)
        self.seg((c, y), (c + half, y + h), 11, LOOK["acc"], fr=0.05)
        # one side gets a few pegs (the slow road), the other is free (the fast road)
        side = rng.choice([-1, 1])
        sp = 2 * r + 70
        for j in range(2):
            yy = y + h + 40 + j * sp * 0.8
            xs = [X0 + self.lane() * 0.7 + k * sp + (sp / 2 if j % 2 else 0) for k in range(4)]
            for x in xs:
                px = x if side < 0 else W - x
                if (side < 0 and px < c - r) or (side > 0 and px > c + r):
                    cc = pymunk.Circle(self.space.static_body, 13, (px, yy))
                    cc.elasticity, cc.friction = 0.55, 0.2
                    self.space.add(cc)
                    self.pegs.append((px, yy, 13))
        return y + h + 40 + sp * 0.8 + 2 * r + 80

    # ------------------------------------------------------------
    def release(self):
        self.space.remove(self.gate)
        self.statics = [s for s in self.statics if s[0] != (X0, self.gate_y)]

    def step(self, t, dt):
        for kind, b, size, ph in self.kin:
            if kind == "seesaw":
                b.angle = 0.42 * math.sin(t * 2.2 + ph)
                b.angular_velocity = 0.42 * 2.2 * math.cos(t * 2.2 + ph)
        self.space.step(dt)


# ---------------------------------------------------------------- drawing
def plank(d, a, b, rad, col, shadow=True):
    w = 2 * rad + 6
    if shadow:
        sc = _mix(LOOK["bg"][1], (0, 0, 0), 0.25)
        d.line([(a[0] + 7, a[1] + 9), (b[0] + 7, b[1] + 9)], fill=sc, width=int(w + 6))
    d.line([a, b], fill=OL, width=int(w + 8))
    for p in (a, b):
        d.ellipse([p[0] - w / 2 - 4, p[1] - w / 2 - 4, p[0] + w / 2 + 4, p[1] + w / 2 + 4], fill=OL)
    d.line([a, b], fill=col, width=int(w))
    for p in (a, b):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)
    hi = _mix(col, (255, 255, 255), 0.45)
    d.line([(a[0], a[1] - w * 0.22), (b[0], b[1] - w * 0.22)], fill=hi, width=max(2, int(w * 0.22)))


def _tree(d, x, y, h, rng):
    """A Christmas tree standing on (x, y), h pixels tall, with baubles and a star."""
    d.rectangle([x - h * 0.06, y - h * 0.14, x + h * 0.06, y], fill=(110, 70, 40), outline=OL, width=3)
    for k, (w, top, bot) in enumerate([(0.42, 0.40, 0.14), (0.34, 0.64, 0.36), (0.25, 0.90, 0.58)]):
        pts = [(x - h * w, y - h * bot), (x, y - h * top - h * 0.12), (x + h * w, y - h * bot)]
        d.polygon(pts, fill=(30, 130, 66), outline=OL, width=4)
        for j in range(4):
            bx = x + rng.uniform(-w * 0.7, w * 0.7) * h
            by = y - h * (bot + rng.uniform(0.04, 0.16))
            col = rng.choice([(230, 40, 50), (250, 206, 70), (80, 170, 255), (255, 255, 255)])
            d.ellipse([bx - 9, by - 9, bx + 9, by + 9], fill=col, outline=OL, width=2)
    sx, sy, rr = x, y - h * 1.04, h * 0.09
    star = [(sx + (rr if i % 2 == 0 else rr * 0.45) * math.sin(i * math.pi / 5),
             sy - (rr if i % 2 == 0 else rr * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(star, fill=(255, 220, 60), outline=OL)


def _present(d, x, y, s, col, rib):
    d.rectangle([x - s / 2, y - s, x + s / 2, y], fill=col, outline=OL, width=3)
    d.rectangle([x - s * 0.08, y - s, x + s * 0.08, y], fill=rib)
    d.rectangle([x - s / 2, y - s * 0.58, x + s / 2, y - s * 0.44], fill=rib)
    d.ellipse([x - s * 0.3, y - s - s * 0.22, x, y - s + 2], outline=rib, width=5)
    d.ellipse([x, y - s - s * 0.22, x + s * 0.3, y - s + 2], outline=rib, width=5)


def xmas_decor(d, Hc, cs, rng):
    """Christmas Cup: snow banks, trees and presents along the walls, fairy lights on top, presents at the finish."""
    rng = random.Random(int(cs.finish_y * 7 + cs.bottom))     # own randomness: never disturb the race's rng
    for x in range(0, W, 46):                                    # fairy lights across the top
        y = 26 + 14 * math.sin(x / 70)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=[(230, 40, 50), (250, 206, 70), (60, 200, 90), (80, 170, 255)][(x // 46) % 4])
    y, side = 420.0, 1
    while y < cs.finish_y - 300:                                 # trees along alternating walls, behind the parts
        x = (X0 + 60) if side < 0 else (X1 - 60)
        _tree(d, x, y, rng.uniform(190, 250), rng)
        if rng.random() < 0.6:
            _present(d, x + (70 if side < 0 else -70), y, 46, rng.choice([(214, 40, 52), (60, 120, 220), (250, 206, 70)]),
                     (255, 255, 255))
        y += rng.uniform(380, 520)
        side = -side
    gy = cs.bottom - 22                                          # finish area: snow on the floor, two trees, presents
    d.rectangle([0, gy - 20, W, Hc], fill=(236, 244, 252))
    _tree(d, X0 + 110, gy - 14, 230, rng)
    _tree(d, X1 - 110, gy - 14, 230, rng)
    for k in range(5):
        px = W / 2 + (k - 2) * 120 + rng.uniform(-14, 14)
        _present(d, px, gy - 14, rng.uniform(48, 66), [(214, 40, 52), (40, 160, 80), (60, 120, 220), (250, 206, 70)][k % 4],
                 [(255, 255, 255), (250, 206, 70)][k % 2])


class Snow:
    """Snowflakes falling over the whole frame (screen space), seeded so the loop stays stable."""
    def __init__(self, seed, n=110):
        r = random.Random(seed)
        self.f = [(r.uniform(0, W), r.uniform(0, H), r.uniform(2.5, 7), r.uniform(60, 160), r.uniform(0, 6.3)) for _ in range(n)]

    def draw(self, d, t, cam=0.0):
        for x, y, s, v, ph in self.f:
            yy = (y + v * t - cam * 0.25) % H
            xx = (x + 18 * math.sin(t * 1.3 + ph)) % W
            d.ellipse([xx - s, yy - s, xx + s, yy + s], fill=(255, 255, 255))


def course_image(cs, fx):
    """The whole course pre-drawn (static parts), cropped by the camera every frame."""
    Hc = int(cs.bottom + H)
    img = Image.new("RGB", (W, Hc))
    d = ImageDraw.Draw(img)
    top, bot = LOOK["bg"]
    for y in range(0, Hc, 4):
        d.rectangle([0, y, W, y + 4], fill=_mix(top, bot, min(1, y / max(1, Hc))))
    for x in range(0, W, 60):
        d.line([(x, 0), (x, Hc)], fill=LOOK["grid"], width=2)
    for y in range(0, Hc, 60):
        d.line([(0, y), (W, y)], fill=LOOK["grid"], width=2)
    if LOOK == LOOKS["xmas"]:
        xmas_decor(d, Hc, cs, fx)
    # finish line: checkered strip + sign
    fy = cs.finish_y
    sq = 30
    for k in range(int(WIDTH / sq) + 1):
        for j in range(2):
            col = (20, 20, 20) if (k + j) % 2 else (250, 250, 250)
            d.rectangle([X0 + k * sq, fy - sq + j * sq, X0 + k * sq + sq, fy + j * sq], fill=col)
    F.text_c(d, (W / 2, fy + 130), "FINISH", 110, (255, 255, 255), stroke=10)
    # drawn in layers (shadow, outline, fill, shine) so joined pieces like the ski jump look like one smooth part
    sc = _mix(LOOK["bg"][1], (0, 0, 0), 0.25)
    for layer in range(4):
        for a, b, rad, col in cs.statics:
            w = 2 * rad + 6
            if layer == 0:
                d.line([(a[0] + 7, a[1] + 9), (b[0] + 7, b[1] + 9)], fill=sc, width=int(w + 6))
            elif layer in (1, 2):
                c_, ww = (OL, w + 8) if layer == 1 else (col, w)
                d.line([a, b], fill=c_, width=int(ww))
                for p in (a, b):
                    d.ellipse([p[0] - ww / 2, p[1] - ww / 2, p[0] + ww / 2, p[1] + ww / 2], fill=c_)
            else:
                d.line([(a[0], a[1] - w * 0.22), (b[0], b[1] - w * 0.22)], fill=_mix(col, (255, 255, 255), 0.45),
                       width=max(2, int(w * 0.22)))
    for x, y, rad in cs.pegs:
        d.ellipse([x - rad - 5 + 6, y - rad - 5 + 8, x + rad + 5 + 6, y + rad + 5 + 8], fill=_mix(LOOK["bg"][1], (0, 0, 0), 0.25))
        d.ellipse([x - rad - 5, y - rad - 5, x + rad + 5, y + rad + 5], fill=OL)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=LOOK["peg"])
        d.ellipse([x - rad * 0.5, y - rad * 0.7, x, y - rad * 0.2], fill=_mix(LOOK["peg"], (255, 255, 255), 0.6))
    for a, b, speed in cs.belts:                       # belt body + rollers (moving dashes are drawn per frame)
        plank(d, a, b, 13, (52, 52, 58))
    return img


def draw_kin(d, cs, cam, now):
    for a, b, speed in cs.belts:
        L_ = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L_, (b[1] - a[1]) / L_
        for k in range(int(L_ / 46)):
            u = (k * 46 - now * speed * 0.5) % L_
            p = (a[0] + ux * u, a[1] + uy * u - cam)
            d.line([(p[0] - ux * 10, p[1] - uy * 10 - 6), (p[0] + ux * 10, p[1] + uy * 10 - 6)], fill=(250, 210, 60), width=5)
    for kind, b, size, extra in cs.kin:
        c = b.position
        if kind == "wheel":
            for k in range(extra):
                ang = b.angle + 2 * math.pi * k / extra
                p1 = (c.x + size * math.cos(ang), c.y + size * math.sin(ang) - cam)
                plank(d, (c.x, c.y - cam), p1, 10, LOOK["acc"], shadow=False)
            d.ellipse([c.x - 24, c.y - 24 - cam, c.x + 24, c.y + 24 - cam], fill=OL)
            d.ellipse([c.x - 17, c.y - 17 - cam, c.x + 17, c.y + 17 - cam], fill=(235, 235, 240))
        elif kind == "seesaw":
            p0 = b.local_to_world((-size, 0))
            p1 = b.local_to_world((size, 0))
            plank(d, (p0.x, p0.y - cam), (p1.x, p1.y - cam), 11, LOOK["acc"])
            d.polygon([(c.x, c.y - cam + 4), (c.x - 26, c.y - cam + 48), (c.x + 26, c.y - cam + 48)], fill=OL)
            d.polygon([(c.x, c.y - cam + 12), (c.x - 18, c.y - cam + 42), (c.x + 18, c.y - cam + 42)], fill=LOOK["main"])


def draw_monster(d, y, t, theme):
    """The villain: a wall of monster across the course whose jaw is at screen y (it chases the marbles down)."""
    snow = theme in ("xmas", "ice")
    body, dark = ((236, 244, 255), (150, 190, 230)) if snow else ((150, 60, 190), (80, 26, 110))
    top = max(-10, y - 520)
    if y - 30 > top:
        d.rectangle([0, top, W, y - 30], fill=body)
    for k in range(0, W + 60, 60):                         # fur / slime drips along the edge
        d.ellipse([k - 40, y - 70 + 10 * math.sin(k + t * 6), k + 40, y - 10 + 10 * math.sin(k + t * 6)], fill=body)
    teeth = 14
    for k in range(teeth):
        x0 = k * W / teeth
        d.polygon([(x0 + 6, y - 40), (x0 + W / teeth - 6, y - 40), (x0 + W / teeth / 2, y + 26)], fill=(255, 255, 255),
                  outline=OL)
    if y - 40 > -10:
        d.rectangle([0, max(-10, y - 64), W, y - 40], fill=dark)
    for ex in (W * 0.3, W * 0.7):                          # angry eyes that bob
        ey = y - 170 + 8 * math.sin(t * 5)
        if ey > -60:
            d.ellipse([ex - 70, ey - 60, ex + 70, ey + 60], fill=(255, 255, 255), outline=OL, width=6)
            d.ellipse([ex - 26, ey - 8, ex + 26, ey + 44], fill=(20, 20, 26))
            d.line([(ex - 90, ey - 90 - (20 if ex < W / 2 else -20)), (ex + 90, ey - 90 + (20 if ex < W / 2 else -20))],
                   fill=OL, width=16)


def shadow_sprite(r, cache={}):
    if r not in cache:
        s = Image.new("RGBA", (2 * r + 40, 2 * r + 40), (0, 0, 0, 0))
        ImageDraw.Draw(s).ellipse([20, 26, 2 * r + 20, 2 * r + 22], fill=(0, 0, 0, 70))
        cache[r] = s.filter(ImageFilter.GaussianBlur(6))
    return cache[r]


def draw_hud(d, img, balls, info, n, quota, qualified, li, final, order, alive_codes):
    # top panel
    d.rounded_rectangle([20, 14, W - 20, HUD_H - 10], 34, fill=(18, 20, 30), outline=(255, 220, 50), width=4)
    if LONG:
        F.text_c(d, (W / 2, 52), F.CUP.get("banner", "WHICH COUNTRY WINS?"), 58, (255, 220, 50), stroke=6, max_w=W - 760)
        d.rounded_rectangle([44, 30, 300, 78], 18, fill=(60, 66, 84))
        F.text_c(d, (172, 54), "THE FINAL" if final else f"LEVEL {li + 1}", 32, (255, 255, 255), stroke=0)
        d.rounded_rectangle([W - 360, 30, W - 44, 78], 18, fill=(40, 150, 80))
        F.text_c(d, (W - 202, 54), f"QUALIFIED {len(qualified)}/{quota}", 30, (255, 255, 255), stroke=0)
        F.text_c(d, (W / 2, 110), f"{n} countries left · {n - quota} will be eliminated", 34, (255, 255, 255), stroke=0)
    else:
        F.text_c(d, (W / 2, 62), F.CUP.get("banner", "WHICH COUNTRY WINS?"), 66, (255, 220, 50), stroke=7, max_w=W - 80)
        d.rounded_rectangle([44, 104, 300, 152], 18, fill=(60, 66, 84))
        F.text_c(d, (172, 128), "THE FINAL" if final else f"LEVEL {li + 1}", 32, (255, 255, 255), stroke=0)
        d.rounded_rectangle([W - 340, 104, W - 44, 152], 18, fill=(40, 150, 80))
        F.text_c(d, (W - 192, 128), f"QUALIFIED {len(qualified)}/{quota}", 30, (255, 255, 255), stroke=0)
    slots = 0 if LONG else min(quota, 16)
    sz = min(56, (W - 100) / max(1, slots))
    for k in range(slots):
        cx = W / 2 + (k - (slots - 1) / 2) * sz
        cy = 196
        if k < len(qualified):
            spr = balls.sprite(qualified[k], sz * 0.44)
            img.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)), spr)
        else:
            d.ellipse([cx - sz * 0.4, cy - sz * 0.4, cx + sz * 0.4, cy + sz * 0.4], outline=(120, 124, 140), width=3)
    # live leaderboard (top 5) on the left
    y0 = HUD_H + 20
    for k, cc in enumerate(order[:5]):
        y = y0 + k * 62
        q = cc in qualified
        d.rounded_rectangle([20, y, 236, y + 54], 16, fill=(18, 20, 30) if not q else (30, 90, 50))
        F.text_c(d, (46, y + 27), f"{k + 1}", 30, (255, 220, 50), stroke=0)
        spr = balls.sprite(cc, 20)
        img.paste(spr, (int(88 - spr.width / 2), int(y + 27 - spr.height / 2)), spr)
        F.text_c(d, (162, y + 27), LABELS.get(cc, info[cc][1])[:8], 30, (255, 255, 255), stroke=0)


# ---------------------------------------------------------------- the race
def render_video(seed, out_dir, n_start=32, layout="portrait", preview=False, render=True, name=None, theme="factory",
                 cup=None, variant="control"):
    """variant (Shorts test, Dec 2026): "control" = the normal Short; "motion" = marbles already flying in frame 1 and a
    small hook at the top; "quick" = 12 countries, 3 levels, ~20 s; "villain" = a monster chases the field and catches
    the stragglers."""
    global BIG
    _set_layout(layout)
    long_form = n_start > 64                    # all-country long video (either orientation); 32 = Short-style race
    if variant == "quick" and not long_form:
        n_start = 12
    BIG = long_form
    F.CUP.clear()
    F.CUP.update(cup or {})
    F.T.clear()
    F.T.update(F.THEMES[theme])
    if variant == "villain":
        F.T.update(pit="SNOW MONSTER" if theme in ("xmas", "ice") else "MONSTER", recap="were caught by the")
    LOOK.clear()
    LOOK.update(LOOKS[theme])
    rng = np.random.default_rng(seed)
    pyr = random.Random(seed)
    snow = Snow(seed) if theme == "xmas" and render else None
    n_start = min(n_start, len(COUNTRIES))
    idx = rng.permutation(len(COUNTRIES))[:n_start]
    start = [COUNTRIES[i] for i in idx]
    if F.CUP.get("roster"):
        by_code = {c[0]: c for c in COUNTRIES}
        start = [by_code[c] for c in F.CUP["roster"] if c in by_code]
        rng.shuffle(start)
        if variant == "quick" and not long_form:
            start = start[:12]
        n_start = len(start)
    elif n_start < len(COUNTRIES) and not long_form:
        pool = [c for c in COUNTRIES if c[0] in F.POPULAR]
        rng.shuffle(pool)
        keep = pool[:int(n_start * 0.7)]
        rest = [c for c in start if c not in keep][:n_start - len(keep)]
        start = keep + rest
        rng.shuffle(start)
    alive = list(start)
    info = {c[0]: c for c in alive}
    if F.CUP:
        F.CUP["favs"] = F.favourites([c[0] for c in start])
    balls = F.Balls() if render else None
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, name or f"marble_{seed}")
    silent, wav, mp4 = stem + "_v.mp4", stem + ".wav", stem + ".mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE) if render else None
    events, frame_no, history, chapters, level_times, paths = [], [0], [], [], [], []
    vt = lambda: frame_no[0] / FPS                     # noqa: E731
    last_img = [None]

    loop = {"first": None, "last": None}

    def emit(img):
        if render and (not preview or frame_no[0] % 10 == 0):
            ff.stdin.write(img.tobytes())
        if render and not long_form:
            if loop["first"] is None:
                loop["first"] = img.copy()
            loop["last"] = img
        frame_no[0] += 1

    if long_form:                                       # intro: every country, appearing fast
        intro = 6.0
        if render:
            base = Image.new("RGB", (W, H))
            dd = ImageDraw.Draw(base)
            for y in range(0, H, 4):
                dd.rectangle([0, y, W, y + 4], fill=_mix(LOOK["bg"][0], LOOK["bg"][1], y / H))
            for x in range(0, W, 60):
                dd.line([(x, 0), (x, H)], fill=LOOK["grid"], width=2)
            cols_ = max(4, int(math.ceil(math.sqrt(n_start * (W / (H - 330))))))
            rows_ = math.ceil(n_start / cols_)
            cell = min((W - 80) / cols_, (H - 330) / rows_)
            for f in range(int(intro * FPS)):
                img = base.copy()
                d = ImageDraw.Draw(img)
                shown = int(min(n_start, (f + 1) * n_start / (intro * FPS * 0.6)))
                for k, c in enumerate(start[:shown]):
                    cx = W / 2 + ((k % cols_) - (cols_ - 1) / 2) * cell
                    cy = 230 + (k // cols_ + 0.5) * cell
                    spr = balls.sprite(c[0], cell * 0.42)
                    img.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)), spr)
                pop = min(1, f / 8)
                F.text_c(d, (W / 2, 80), f"ALL {n_start} COUNTRIES", 96 * pop, (255, 220, 50), stroke=9)
                F.text_c(d, (W / 2, 170), f"One marble run in the {F.T['title']}. Only ONE survives!", 48, (255, 255, 255),
                         stroke=6, max_w=W - 100)
                if f > intro * FPS * 0.5:
                    F.text_c(d, (W / 2, H - 70), "Find your country and comment it below!", 52, (255, 220, 50), stroke=6)
                emit(img)
        else:
            frame_no[0] += int(intro * FPS)
        chapters.append((0.0, f"All {n_start} countries"))

    li = n_caught = 0
    while len(alive) > 1:
        n = len(alive)
        # Shorts halve the field each level; long videos remove a third (more levels, 2-3 minutes)
        quota = (n - max(1, round(n / 3))) if (long_form and n > 4) else max(1, n // 2)
        final = quota == 1
        r = ball_radius(n)
        if long_form:
            length = 2000 if n > 80 else 1700 if n > 20 else 1400
        else:
            length = 1900 if n > 20 else 1700 if n > 10 else 1500 if n > 5 else 1300
        cs = Course(n, r, pyr, length)
        paths.append(list(cs.parts))
        bg = course_image(cs, pyr) if render else None
        bodies = {}
        for k, (cc, lab, nm) in enumerate(alive):
            b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r))
            x, y = cs.spawn[k]
            b.position = (x + pyr.uniform(-2, 2), y)
            s = pymunk.Circle(b, r)
            s.elasticity, s.friction = 0.3, 0.25
            cs.space.add(b, s)
            bodies[cc] = (b, s)
        qualified, eliminated, caught = [], [], []
        mon_y, pops = cs.gate_y - 260, []                    # villain: its lower edge (course y); "CAUGHT!" pops
        pre = 1.1 if (li == 0 and variant == "motion" and not long_form) else 0.0
        t, phase, phase_t, run_t = 0.0, "card", 0.0, 0.0
        cam = 0.0
        events.append((vt(), "level", li))
        chapters.append((vt(), "THE FINAL" if final else f"Level {li + 1}: {n} countries, top {quota} qualify"))
        still = {}
        flying = []
        while True:
            dt = 1 / FPS
            if phase == "card" and phase_t >= ((1.6 if long_form else 0.0) if li == 0 else (1.4 if long_form else 0.6)):
                cs.release()
                if render:
                    bg = course_image(cs, pyr)
                events.append((vt(), "go", li))
                phase, phase_t = "run", 0.0
            elif phase == "run":
                for cc, (b, s) in list(bodies.items()):
                    if b.position.y > cs.finish_y and len(qualified) < quota:
                        cs.space.remove(b, s)
                        del bodies[cc]
                        qualified.append(cc)
                        flying.append([cc, b.position.x, b.position.y - cam, vt(), len(qualified) - 1])
                        events.append((vt(), "qualify", li))
                for cc, (b, s) in bodies.items():          # invisible safety: free a stuck marble
                    if b.velocity.length < 35:
                        still[cc] = still.get(cc, 0) + dt
                        if still[cc] > 1.0:
                            b.apply_impulse_at_local_point((pyr.uniform(-300, 300), -pyr.uniform(200, 400)))
                            still[cc] = 0
                    else:
                        still[cc] = 0
                if variant == "villain" and not long_form:      # the monster: speeds up, catches who it touches
                    mon_y += (170 + 110 * phase_t) * dt
                    for cc in sorted(bodies, key=lambda c: bodies[c][0].position.y):
                        b, s_ = bodies[cc]
                        if b.position.y - r < mon_y and len(bodies) + len(qualified) > quota:
                            cs.space.remove(b, s_)
                            del bodies[cc]
                            caught.append(cc)
                            n_caught += 1
                            pops.append((b.position.x, b.position.y, vt(), cc))
                            events.append((vt(), "shred", li))
                if len(qualified) >= quota or not bodies:
                    events.append((vt(), "gate", li))
                    run_t = phase_t
                    eliminated = sorted(bodies, key=lambda c: -bodies[c][0].position.y) + caught[::-1]
                    phase, phase_t = "done", 0.0
                if phase_t > 60:
                    where = sorted((int(b.position.x), int(b.position.y)) for b, _ in bodies.values())[:5]
                    raise RuntimeError(f"level {li + 1} did not finish (seed {seed}) parts={cs.parts} left={len(bodies)} at={where}")
            elif phase == "done" and phase_t > 0.6:
                break
            for _ in range(SUB):
                cs.step(t, dt / SUB)
                t += dt / SUB
            phase_t += dt
            # camera: follow the leading marble still racing (smoothly), never past the finish area
            if bodies and phase == "run":
                lead = max(b.position.y for b, _ in bodies.values())
                target = lead - H * 0.55
                if variant == "villain" and not long_form:     # keep the monster and its prey in view
                    target = max(mon_y - H * 0.30, lead - H * 0.85)
                target = min(max(0.0, target), cs.bottom - H + 200)
                cam += (target - cam) * (0.5 if pre and phase_t < pre else 0.12)
            if pre and phase == "run" and phase_t < pre:     # "motion": the start is simulated, not shown
                continue
            if render:
                frame = bg.crop((0, int(cam), W, int(cam) + H))
                d = ImageDraw.Draw(frame)
                draw_kin(d, cs, cam, t)
                if snow:
                    snow.draw(d, vt(), cam)
                if variant == "villain" and not long_form and mon_y - cam > -40:
                    draw_monster(d, mon_y - cam, vt(), theme)
                for px, py, t0, cc in pops:
                    u = vt() - t0
                    if u < 0.7:
                        F.text_c(d, (px, py - cam - 40 - 60 * u), "CAUGHT!", 46, (255, 80, 70), stroke=6)
                order = qualified + sorted(bodies, key=lambda c: -bodies[c][0].position.y)
                leader = order[len(qualified)] if len(order) > len(qualified) else None
                for cc, (b, s) in bodies.items():
                    x, y = b.position.x, b.position.y - cam
                    if -2 * r < y < H + 2 * r:
                        sh = shadow_sprite(int(r))
                        frame.paste(sh, (int(x - r - 20 + 8), int(y - r - 20 + 6)), sh)
                        spr = balls.sprite(cc, r, -math.degrees(b.angle))
                        frame.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
                        if cc == leader and phase == "run":
                            d.polygon([(x - 22, y - r - 34), (x - 14, y - r - 12), (x + 14, y - r - 12), (x + 22, y - r - 34),
                                       (x + 9, y - r - 22), (x, y - r - 40), (x - 9, y - r - 22)], fill=(255, 210, 40), outline=OL)
                        if cc in LABELS:                       # a viewer's ball: always named
                            F.text_c(d, (x, y + r + 18), LABELS[cc], 24, (255, 230, 120), stroke=4)
                        elif n <= (40 if long_form else 16) or cc == leader:
                            F.text_c(d, (x, y + r + 18), info[cc][1], 26, (255, 255, 255), stroke=4)
                for fl in flying:                         # qualified marbles fly up into their HUD slot
                    cc, fx_, fy_, t0, slot = fl
                    u = min(1, (vt() - t0) / 0.5)
                    slots = min(quota, 16)
                    sz = min(56, (W - 100) / max(1, slots))
                    tx, ty = W / 2 + (min(slot, slots - 1) - (slots - 1) / 2) * sz, 196
                    if u < 1:
                        spr = balls.sprite(cc, r * (1 - u) + sz * 0.44 * u)
                        px, py = fx_ + (tx - fx_) * u, fy_ + (ty - fy_) * u - math.sin(u * math.pi) * 200
                        frame.paste(spr, (int(px - spr.width / 2), int(py - spr.height / 2)), spr)
                flying[:] = [f_ for f_ in flying if vt() - f_[3] < 0.5]
                shown_q = [q for q in qualified if not any(f_[0] == q for f_ in flying)]
                draw_hud(d, frame, balls, info, n, quota, shown_q, li, final, order, bodies)
                now = phase_t
                cy = H * 0.5
                if li == 0 and phase == "run" and 2.6 <= now < 6.5 and F.CUP.get("favs") and not long_form:
                    F.draw_favourites(d, frame, balls, W, H - 360, F.CUP["favs"], now - 2.6)
                if li == 0 and phase == "run" and now < 2.6 + pre and variant in ("motion", "villain") and not long_form:
                    pop = min(1, 0.8 + (now - (pre if variant == "motion" else 0)) * 2)      # readable from frame 1
                    l1, l2 = (("THE MONSTER IS COMING", "WHICH COUNTRY ESCAPES?") if variant == "villain" else
                              ("YOUR COUNTRY COULD LOSE", "IN 5 SECONDS!"))
                    F.text_c(d, (W / 2, HUD_H + 330), l1, 70 * pop, (255, 220, 50), stroke=10, max_w=W - 60)
                    F.text_c(d, (W / 2, HUD_H + 420), l2, 70 * pop, (255, 255, 255), stroke=10, max_w=W - 60)
                elif li == 0 and phase == "run" and now < 2.6 and not F.CUP.get("final") and not long_form:  # the hook
                    pop = min(1, now / 0.15)
                    wob = 1 + 0.04 * math.sin(now * 14)
                    F.text_c(d, (W / 2, cy - 90), "YOUR COUNTRY COULD", 96 * pop * wob, (255, 220, 50), stroke=12, max_w=W - 60)
                    F.text_c(d, (W / 2, cy + 30), "LOSE IN 5 SECONDS", 100 * pop * wob, (255, 255, 255), stroke=12, max_w=W - 60)
                    if now > 0.6:
                        F.text_c(d, (W / 2, cy + 150), "WHICH ONE SURVIVES?", 64, (255, 220, 50), stroke=8, max_w=W - 60)
                if phase == "card":
                    pop = min(1, now / 0.15)
                    d.rounded_rectangle([60, cy - 95, W - 60, cy + 95], 36, fill=(15, 15, 22), outline=(255, 220, 50), width=7)
                    F.text_c(d, (W / 2, cy - 30), "THE FINAL!" if final else f"LEVEL {li + 1}", 96 * pop, (255, 220, 50), stroke=8)
                    F.text_c(d, (W / 2, cy + 50), "FIRST ACROSS THE LINE WINS!" if final else f"ONLY {quota} OF {n} GO ON",
                             48, (255, 255, 255), stroke=5, max_w=W - 160)
                if phase == "done":
                    F.text_c(d, (W / 2, cy - 40), "WINNER!" if final else ("ESCAPED!" if variant == "villain" else "GATE CLOSED!"),
                             110, (255, 80, 70), stroke=10)
                    if not final:
                        F.text_c(d, (W / 2, cy + 60), f"{len(eliminated)} ELIMINATED", 64, (255, 255, 255), stroke=7)
                last_img[0] = frame
                emit(frame)
            else:
                frame_no[0] += 1
        level_times.append(round(run_t, 1))
        if eliminated and not final:
            recap = (2.2 + min(1.5, len(eliminated) / 40)) if long_form else 1.1
            if render:
                F.draw_recap(eliminated, li, last_img[0], balls, info, emit, W, H, recap)
            else:
                frame_no[0] += int(recap * FPS)
            for _ in eliminated:
                events.append((vt() - recap, "shred", li))
        history.append({"level": li + 1, "qualified": [info[c][2] for c in qualified],
                        "eliminated": [info[c][2] for c in eliminated]})
        alive = [info[c] for c in qualified]
        li += 1

    champ = alive[0]
    code_of = {c[2]: c[0] for c in start}
    race_points = {code_of[nm]: k for k, h in enumerate(history) for nm in h["eliminated"]}
    race_points[champ[0]] = len(history) + 2
    if F.CUP:
        F.CUP["race_points"] = race_points
    events.append((vt(), "win", 0))
    chapters.append((vt(), f"Champion: {champ[2].title()}"))
    if render:
        base = Image.new("RGB", (W, H), LOOK["bg"][1])
        dd = ImageDraw.Draw(base)
        for y in range(0, H, 4):
            dd.rectangle([0, y, W, y + 4], fill=_mix(LOOK["bg"][0], LOOK["bg"][1], y / H))
        shown = (champ[0], champ[1], "@" + LABELS[champ[0]].upper()) if champ[0] in LABELS else champ
        F.draw_outro(shown, base, balls, emit, W, H, LONG, pyr)
        if not long_form and loop["first"] is not None:                # seamless loop back to the start
            for fr in F.loop_frames(loop["last"], loop["first"]):
                emit(fr)
        ff.stdin.close()
        ff.wait()
    else:
        frame_no[0] += int(F.outro_seconds(LONG) * FPS) + (14 if not long_form else 0)
    total = frame_no[0] / FPS
    meta = {"seed": seed, "style": "marble", "world": theme, "variant": variant, "caught": n_caught, "place": F.T["title"], "pit": F.T["pit"], "paths": paths,
            "character": "flags", "layout": layout, "countries": [c[2] for c in start], "runners": [c[2] for c in start],
            "winner": champ[2], "eliminated": [[c, f"LEVEL {h['level']}"] for h in history for c in h["eliminated"]],
            "levels": len(history), "level_run_seconds": level_times, "duration_s": round(total, 1),
            "race_points": race_points,
            "chapters": "\n".join(f"{int(t_ // 60)}:{int(t_ % 60):02d} {name_}" for t_, name_ in chapters)}
    if not render:
        return None, meta
    audio = F.build_audio(total, events, rng)
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(F.SR)
        wf.writeframes(audio.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    os.remove(silent)
    os.remove(wav)
    meta["file"] = mp4
    if long_form:
        meta["thumbnail"] = stem + ".jpg"
        F.make_thumbnail(meta["thumbnail"], start, balls, pyr)
    return mp4, meta


def pick_seed(base_seed, n_start, layout, lo, hi, max_level_s, tries=40, avoid_winners=(), avoid_paths=(), cup=None,
              variant="control"):
    """Same as factory2d.pick_seed: a pre-tested seed that fits [lo, hi] s, flows, and has a fresh champion."""
    best = stale = None
    avoid_winners = set(avoid_winners)
    avoid_paths = {tuple(map(tuple, p)) for p in avoid_paths}
    for k in range(tries):
        s = base_seed * 100 + k
        try:
            _, m = render_video(s, "/tmp", n_start, layout, render=False, cup=cup, variant=variant)
        except RuntimeError:
            continue
        fresh = m["winner"] not in avoid_winners and tuple(map(tuple, m["paths"])) not in avoid_paths
        if not fresh:
            stale = stale or (s, m)
            continue
        if lo <= m["duration_s"] <= hi and max(m["level_run_seconds"]) <= max_level_s:
            return s, m
        if best is None or abs(m["duration_s"] - (lo + hi) / 2) < abs(best[1]["duration_s"] - (lo + hi) / 2):
            best = (s, m)
    return best or stale
