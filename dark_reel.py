"""A pause game: the room is dark, the light goes on for a very short moment. Used by stats_reel.py ("dark")."""
import math
import random

import skia

import escape as X
from santa_reel import OL, P, RED, WHITE, YEL, box, bubble, curve, hat, pizza, rrect, shape, shovel
from stats_reel import H, W, Base, ease, pop

FLOOR, LAMP = 1290, (540, 560)
LIGHT = [.5, .25, .1]                                               # seconds of light in each round
HEAD = ["ROUND 1: EASY", "ROUND 2: FAST", "ROUND 3: IMPOSSIBLE"]
FOUND = [("CAUGHT!", "ITALY LOVES IT!"), ("CAUGHT!", "EGYPT HAS A FRIEND"), ("SECRET SANTA IS", "SLOVAKIA!!!")]
AFTER = ["YOU SAW NOTHING!", "DON'T TELL ANYONE!", "HO HO... OOPS"]
SAY = {"dark0": "What do countries do in the dark? Stop the video when the light is on!", "dark1": "First round. Easy!", "dark2": "Second round. Faster!",
       "dark3": "Last round. Good luck!", "dark9": "Did you see Santa? Tell me who it was!"}
WHO = [("IT", 590, 235), ("EG", 650, 215), ("SK", 680, 215)]        # who is awake in the dark: x, radius
SLEEP = [("US", 100, 92), ("GB", 985, 88)]


def glow(c, x, y, r, col, a):
    c.drawCircle(x, y, r, P(col, shader=X.rad((x, y), r, [col, col & 0x00FFFFFF]), alpha=a, add=True))


def shadow(c, x, r):
    """Soft, on the floor, under the lamp's light."""
    c.drawOval(skia.Rect.MakeXYWH(x - r * 1.05 + (x - LAMP[0]) * .12, FLOOR + 6, r * 2.1, r * .34), P(0xFF1A0A12, alpha=.5, blur=r * .09))


def window(c, t, friend=0.0):
    c.save()
    rrect(c, 70, 560, 300, 360, 18, 0xFF13255C, 14)
    c.clipRect(skia.Rect.MakeXYWH(70, 560, 300, 360), doAntiAlias=True)
    c.drawRect(skia.Rect.MakeXYWH(70, 560, 300, 360), P(0xFF13255C, shader=X.lin((0, 560), (0, 920), [0xFF0C1746, 0xFF35589E])))
    glow(c, 285, 645, 130, 0xFFBFD4FF, .6)
    c.drawCircle(285, 645, 42, P(0xFFFFF7DA))
    c.drawPath(curve([(70, 880), (150, 830, 230, 872), (310, 900, 370, 860), (370, 920), (70, 920)]), P(0xFFDCEBFF))
    rng = random.Random(3)
    for k in range(26):
        x, v = 70 + rng.random() * 300, rng.uniform(40, 90)
        c.drawCircle(x + 10 * math.sin(t + k), 560 + (rng.random() * 360 + v * t) % 360, rng.uniform(3, 6), P(WHITE, alpha=.85))
    c.restore()
    if friend:
        friend()
    for a, b in (((220, 560), (220, 920)), ((70, 740), (370, 740))):
        c.drawLine(*a, *b, P(OL, stroke=26))
        c.drawLine(*a, *b, P(0xFFF3E6CF, stroke=12))
    rrect(c, 48, 912, 344, 34, 10, 0xFFF3E6CF, 9)


def tree(c, t, lit):
    x = 905
    rrect(c, x - 26, FLOOR - 110, 52, 110, 6, 0xFF6B3E20, 8)
    for j in range(4):
        y, w = FLOOR - 90 - 125 * j, 190 - 36 * j
        shape(c, curve([(x - w, y), (x - w * .4, y - 110, x, y - 205), (x + w * .4, y - 110, x + w, y), (x, y + 34, x - w, y)]), 0xFF1E8A50 if j % 2 else 0xFF23995A, 9)
    c.drawPath(X.path([(x + 36 * math.sin(k * math.pi / 5) * (1 if k % 2 == 0 else .42), FLOOR - 690 - 36 * math.cos(k * math.pi / 5) * (1 if k % 2 == 0 else .42)) for k in range(10)]), P(YEL))


def tree_lights(c, t, dark):
    for k in range(17):
        j = k % 4
        y, w = FLOOR - 120 - 125 * j, 140 - 30 * j
        x = 905 + w * (((k * 7) % 11) / 5 - 1) * .8
        col = (0xFFFF4B4B, YEL, 0xFF5BC0FF, 0xFF8BF070)[k % 4]
        on = .5 + .5 * math.sin(t * 2.4 + k * 1.9)
        if dark:
            glow(c, x, y, 46, col, .55 * on)
        c.drawCircle(x, y, 9 if dark else 13, P(col, alpha=.35 + .65 * on if dark else 1))


def lamp(c, t, on):
    c.save()
    c.translate(LAMP[0], 0)
    c.rotate(1.6 * math.sin(t * 1.7))
    c.drawLine(0, -20, 0, LAMP[1] - 80, P(OL, stroke=12))
    if on:
        glow(c, 0, LAMP[1] + 26, 190, 0xFFFFE9A0, .95)
    c.drawCircle(0, LAMP[1] + 14, 40, P(OL))
    c.drawCircle(0, LAMP[1] + 14, 30, P(0xFFFFFBE0 if on else 0xFF4A4A60))
    shape(c, curve([(-104, LAMP[1]), (-90, LAMP[1] - 90, 0, LAMP[1] - 96), (90, LAMP[1] - 90, 104, LAMP[1])]), 0xFFE0382E, 9)
    c.restore()


def eyes(c, x, y, r, look, blink=False, wide=0.0):
    """Only eyes in the dark, exactly where the ball will be."""
    er = r * (.265 + .025 * wide)
    for s in (-1, 1):
        ex, ey = x + s * r * .31 + look[0] * r * .1, y - r * .1 + look[1] * r * .08
        if blink:
            c.drawLine(ex - er * .8, ey, ex + er * .8, ey, P(0xFFC4CDF5, stroke=r * .07))
            continue
        c.drawOval(skia.Rect.MakeXYWH(ex - er, ey - er * 1.18, 2 * er, er * 2.36), P(0xFFE9EDFF))
        pr = er * (.55 - .18 * wide)
        px, py = ex + look[0] * (er - pr) * .75, ey + look[1] * (er - pr) * .75
        c.drawCircle(px, py, pr, P(0xFF0A0A18))
        c.drawCircle(px - pr * .3, py - pr * .35, pr * .3, P(WHITE))


def snooze(c, x, y, r, t, col=OL):
    for s in (-1, 1):
        p = skia.Path()
        p.moveTo(x + s * r * .33 - r * .2, y - r * .08)
        p.quadTo(x + s * r * .33, y + r * .12, x + s * r * .33 + r * .2, y - r * .08)
        c.drawPath(p, P(col, stroke=r * .09))
    for k in range(3):
        u = (t * .5 + k / 3 + x * .01) % 1
        X.text(c, x + r * .5 + 60 * u + 14 * math.sin(u * 7), y - r - 110 * u, "Z", 34 + 34 * u, 0xFFDDE6FF if col != OL else WHITE)


def snowman(c, x, t):
    c.save()
    c.translate(x, FLOOR)
    for a, b in (((-105, -260), (-200, -345)), ((105, -260), (170, -330))):
        c.drawLine(*a, *b, P(OL, stroke=24))
        c.drawLine(*a, *b, P(0xFF7A4A28, stroke=11))
    for y, r in ((-120, 140), (-300, 105), (-440, 80)):
        c.drawCircle(0, y, r + 11, P(OL))
        c.drawCircle(0, y, r, P(WHITE, shader=X.rad((-r * .3, y - r * .4), r * 1.6, [0xFFFFFFFF, 0xFFF1F7FF, 0xFFA9C4EA], [0, .5, 1])))
    for y in (-250, -300, -350):
        c.drawCircle(4, y, 11, P(OL))
    for s in (-1, 1):
        c.drawCircle(s * 28, -458, 11, P(OL))
    shape(c, X.path([(0, -446), (86, -424), (0, -418)]), 0xFFFF8A2A, 6)
    p = skia.Path()
    p.moveTo(-30, -404)
    p.quadTo(4, -376, 40, -408)
    c.drawPath(p, P(OL, stroke=8))
    rrect(c, -84, -392, 168, 36, 18, RED, 8)
    rrect(c, 30, -385, 38, 96, 12, RED, 8)
    rrect(c, -92, -530, 184, 24, 10, 0xFF26263A, 8)
    rrect(c, -58, -628, 116, 104, 10, 0xFF26263A, 8)
    c.restore()


def heart(c, x, y, s):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    p = skia.Path()
    p.moveTo(0, 32)
    p.cubicTo(-62, -12, -32, -52, 0, -20)
    p.cubicTo(32, -52, 62, -12, 0, 32)
    c.drawPath(p, P(OL, stroke=14))
    c.drawPath(p, P(0xFFFF4B78))
    c.restore()


class Dark(Base):
    name, ask, sub = "dark", "WHO IS SECRET SANTA?", "COMMENT BELOW"

    def __init__(self, dur):
        super().__init__()
        self.off = 1.85                                             # the light goes off after the question
        t = max(dur["dark0"] + .35, 4.0)
        self.say, self.ev, self.hush, self.r = [(.05, "dark0")], [(self.off, "click", 0)], [], []
        for k in range(3):
            on = t + dur[f"dark{k + 1}"] + (1.0, 1.25, 1.6)[k]      # each round makes you wait a little longer
            end = on + LIGHT[k] + (1.7, 1.7, 1.5)[k]
            self.say.append((t + .1, f"dark{k + 1}"))
            self.ev += [(on, "click", 0), (on + LIGHT[k], "click", 0), (on + LIGHT[k] + .25, "tick", 3)]
            self.ev += [(t + .55 + .3 * j, "munch", j) for j in range(3 + k)] if k == 0 else [(t + .6 + .5 * j, ("tick", "thud")[k - 1], j) for j in range(3)]
            self.hush.append((on - .45, on + LIGHT[k] + .1))
            self.r.append((t, on, on + LIGHT[k], end))
            t = end
        self.run = t
        self.say.append((self.run + .15, "dark9"))

    def ball(self, c, cc, x, y, r, look, fear, t, eyes=True, ang=0.0):
        shadow(c, x, r)
        self.balls.draw(c, cc, x, y, r, ang, look=look, fear=fear, t=t, eyes=eyes)

    def room(self, c, t, on, friend=0):
        c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF7A3550, shader=X.lin((0, 0), (0, FLOOR), [0xFF6A2B4C, 0xFFB65A5E])))
        for k in range(0, 14, 2):
            c.drawRect(skia.Rect.MakeXYWH(k * 82, 0, 82, FLOOR), P(WHITE, alpha=.045))
        c.drawRect(skia.Rect.MakeLTRB(0, FLOOR, W, H), P(0xFF8A4B26, shader=X.lin((0, FLOOR), (0, H), [0xFFB46C3A, 0xFF4E260F])))
        for k in range(-6, 13):
            c.drawLine(540 + (k * 90 - 270) * .8, FLOOR, 540 + (k * 90 - 270) * 2.2, H, P(0x50301408, stroke=5))
        rrect(c, -20, FLOOR - 34, W + 40, 34, 0, 0xFFF3E6CF, 7)
        c.drawOval(skia.Rect.MakeXYWH(90, FLOOR + 14, 900, 190), P(0xFFD8433A))
        c.drawOval(skia.Rect.MakeXYWH(130, FLOOR + 26, 820, 160), P(0xFFFFD98A, stroke=8))
        window(c, t, friend)
        tree(c, t, on)

    def light(self, c):
        """Warm light from the lamp, darker corners."""
        c.drawPath(X.path([(450, LAMP[1] + 10), (630, LAMP[1] + 10), (1130, H), (-50, H)]), P(0xFFFFE9A0, shader=X.lin((0, LAMP[1]), (0, H), [0x60FFE9A0, 0x08FFE9A0]), add=True))
        c.drawRect(skia.Rect.MakeWH(W, H), P(OL, shader=X.rad((540, 980), 1150, [0x00100418, 0x00100418, 0xB0100418], [0, .5, 1])))

    def night(self, c, t):
        """The same room with the light off: moonlight and the tree."""
        self.room(c, t, False)
        c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF04061A, alpha=.9))
        window(c, t)
        c.drawRect(skia.Rect.MakeXYWH(40, 540, 370, 420), P(0xFF04061A, alpha=.25))
        c.drawPath(X.path([(90, 930), (360, 930), (760, H), (260, H)]), P(0xFF7FA0FF, shader=X.lin((0, 930), (0, 1750), [0x307FA0FF, 0x007FA0FF]), add=True))
        tree_lights(c, t, True)
        lamp(c, t, False)

    def draw(self, c, t):
        c.save()
        k = max([j for j, q in enumerate(self.r) if q[0] <= t], default=-1)
        if k < 0:
            self.intro(c, t)
        elif self.r[k][1] <= t < self.r[k][2]:
            self.caught(c, t, k)
        else:
            self.wait(c, t, k)
        c.restore()

    def intro(self, c, t):
        crowd = [("IT", 150), ("US", 345), ("SK", 540), ("GB", 735), ("EG", 930)]
        lit = t < self.off
        if lit:
            z = 1.05 - .05 * ease(t / self.off)                     # a slow camera move
            c.save()
            c.translate(540, 960)
            c.scale(z, z)
            c.translate(-540, -960)
            self.room(c, t, True)
            tree_lights(c, t, False)
            for j, (cc, x) in enumerate(crowd):
                u = X.back((t + .25 - .06 * j) / .4)
                y = FLOOR - 98 - 34 * abs(math.sin(t * 6 + j * .8)) + 260 * (1 - u)
                look = math.sin(t * 3.2 + j), -.2
                self.ball(c, cc, x, y + 60, 98, look, 0, t)
                hat(c, x, y + 60, 98, math.sin(t * 6 + j * .8 - .6))
            self.light(c)
            lamp(c, t, True)
            c.restore()
        else:
            v = t - self.off
            self.night(c, t)
            for j, (cc, x) in enumerate(crowd):
                eyes(c, x, FLOOR - 38, 98, (.9 * math.sin(v * 3.4 + j * .5), -.2), .5 + .13 * j < v < .62 + .13 * j, 1 if v < .4 else 0)
        X.text(c, 540, 200, "WHAT DO COUNTRIES DO", 92, max_w=980)
        X.text(c, 540, 335, "IN THE DARK?", 158 * (1 + .04 * math.sin(t * 6)), YEL, max_w=980)
        if not lit:
            q = pop(t, self.off + .15)
            c.save()
            c.translate(540, 1020)
            c.scale(q, q)
            X.text(c, 0, -58, "STOP THE VIDEO", 128, max_w=980)
            X.text(c, 0, 72, "WHEN THE LIGHT IS ON", 100, YEL, max_w=980)
            c.restore()

    def wait(self, c, t, k):
        a, on, off, end = self.r[k]
        before = t < on
        cc, x, r = WHO[k]
        y = FLOOR + 30 - r
        self.night(c, t)
        if k == 2:
            for q, sx, sr in SLEEP:
                snooze(c, sx, FLOOR + 40 - sr, sr, t, 0xFFB8C2F0)
        if before:
            v = t - a
            look = math.sin(v * 2.6 + k) * .9, .5 if k == 0 else -.1
            if on - t < .45:
                look = 0, 0                                         # looks straight at you, then the light
            eyes(c, x, y + 7 * abs(math.sin(v * 10)) * (k == 0), r, look, .9 < v < 1.0)
            X.text(c, 540, 200, HEAD[k], 118, max_w=980)
            X.text(c, 540, 335, f"LIGHT: {LIGHT[k]:g} SECONDS" if k else "LIGHT: HALF A SECOND", 84, YEL, max_w=980)
            if on - t < 1.0:
                X.text(c, 540, 800, "READY...", 96 * pop(t, on - 1.0, .2), WHITE)
        else:
            v = t - off
            eyes(c, x, y, r, (.95 * math.sin(v * 9) if v > .4 else 0, 0), .32 < v < .42, 1)
            X.text(c, 540, 200, "DID YOU SEE IT?", 124 * pop(t, off + .1, .25), max_w=980)
            X.text(c, 540, 335, "WATCH AGAIN" if k else "NEXT ONE IS FASTER", 90 * pop(t, off + .3, .25), YEL, max_w=980)
            bubble(c, x - 40, y - r - 95, AFTER[k], pop(t, off + .35, .25), (30, 145), 74)

    def caught(self, c, t, k):
        v = t - self.r[k][1]
        cc, x, r = WHO[k]
        y = FLOOR + 30 - r
        slovenia = (lambda: self.balls.draw(c, "SI", 150, 850, 62, look=(.9, .4), t=1.0)) if k == 2 else 0
        self.room(c, t, True, slovenia)
        tree_lights(c, t, False)
        if k == 0:
            self.ball(c, cc, x, y, r, (0, 0), 1, t)
            c.save()
            c.translate(x - 50, y + 185)
            c.scale(1.02, 1.02)
            pizza(c, 0)
            c.restore()
            rng = random.Random(4)
            for _ in range(16):
                shape(c, X.path([(q := x - 60 + rng.uniform(-260, 260), w := y + rng.uniform(60, 250)), (q + 22, w + 6), (q + 8, w + 20)]), 0xFFFFE26A, 4)
            say = x - 30, y - r - 100, "IT'S NOT PINEAPPLE!", 1, (30, 145), 74
        elif k == 1:
            shadow(c, 262, 150)
            snowman(c, 262, t)
            self.ball(c, cc, x, y, r, (-.8, -.3), .2, t, ang=-.12)
            c.save()
            c.translate(960, FLOOR - 90)
            c.scale(.95, .95)
            shovel(c, t)
            c.restore()
            for hx, hy, s in ((420, 900, 1.3), (462, 822, .8), (390, 800, .6)):
                heart(c, hx, hy, s)
            say = 720, y - r - 105, "MEET MY FRIEND!", 1, (-40, 150), 74
        else:
            for q, sx, sr in SLEEP:
                self.ball(c, q, sx, FLOOR + 40 - sr, sr, (0, 0), 0, t, eyes=False)
                snooze(c, sx, FLOOR + 40 - sr, sr, t)
            shadow(c, 370, 150)
            shape(c, curve([(250, FLOOR + 30), (170, 1120, 300, 1010), (380, 960, 460, 1010), (570, 1120, 500, FLOOR + 30)]), 0xFFB9793E, 11)
            for bx, by, s, col in ((300, 1012, 100, 0xFF8A3CFF), (440, 1018, 120, 0xFF2F7BFF), (368, 985, 110, RED)):
                box(c, bx, by, s, col)
            shape(c, curve([(258, 1050), (370, 1000, 492, 1050), (480, 1094), (370, 1050, 268, 1094)]), 0xFF9A5F2C, 9)
            self.ball(c, cc, x, y, r, (0, 0), 1, t)
            hat(c, x, y, r)
            bx, by = x, y + r * .62
            shape(c, curve([(bx - 150, by - 60), (bx - 130, by + 90, bx - 60, by + 82), (bx, by + 150, bx + 60, by + 82), (bx + 130, by + 90, bx + 150, by - 60), (bx + 70, by - 8, bx, by - 14), (bx - 70, by - 8, bx - 150, by - 60)]), WHITE, 9)
            say = 640, y - r - 195, "GO BACK TO SLEEP!", 1, (40, 130), 74
        self.light(c)
        lamp(c, t, True)
        bubble(c, *say)
        X.text(c, 540, 200, FOUND[k][0], 112, max_w=980)
        X.text(c, 540, 335, FOUND[k][1], 124, YEL, max_w=980)


def cover(c, s):
    s.night(c, 1.0)
    for x, r, l in ((300, 170, .6), (760, 200, -.6)):
        eyes(c, x, 1130, r, (l, 0), wide=1)
    X.text(c, 540, 560, "CAN YOU", 170, max_w=940)
    X.text(c, 540, 760, "PAUSE IT?", 230, YEL, max_w=940)
