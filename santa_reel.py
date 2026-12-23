"""A funny Reel: five countries play Secret Santa and every present is wrong. Used by stats_reel.py ("santa")."""
import math
import random

import skia

import escape as X
from stats_reel import Base, W, H, ease, pop

# giver, receiver, the present, the answer of the receiver
ROUNDS = [("CA", "EG", "A SNOW SHOVEL", "SNOW? WHERE?!"), ("EG", "GB", "SUNGLASSES", "WHAT SUN?!"),
          ("GB", "IT", "PINEAPPLE PIZZA", "WHO DID THIS?!"), ("IT", "US", "ONE TINY COFFEE", "WHERE IS THE REST?"), ("US", "CA", "", "")]
SAY = {"santa": "Five countries play Secret Santa. Nobody knows who the gift is from!",
       "santa0a": "Canada picks Egypt.", "santa0b": "A snow shovel!", "santa1a": "Egypt picks the U.K.", "santa1b": "Sunglasses!",
       "santa2a": "The U.K. has to surprise Italy. Oh no!", "santa2b": "Pineapple pizza!", "santa3a": "Now the Italians pick the U.S.A.", "santa3b": "One tiny coffee!",
       "santa4a": "And America picks Canada!", "santa4b": "What should the gift be?", "santa9": "Comment your country, to be in the next video!"}
P, OL = X.P, X.OL
RED, WHITE, YEL = 0xFFE0262E, 0xFFFFFFFF, 0xFFFFE04A
GROUND = 1400


def shape(c, p, col, st=12):
    c.drawPath(p, P(OL, stroke=st * 2))
    c.drawPath(p, P(col))


def rrect(c, x, y, w, h, r, col, st=12):
    q = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    if st:
        c.drawRRect(q, P(OL, stroke=st * 2))
    c.drawRRect(q, P(col))



def curve(pts):
    """[(x, y)] then quads (cx, cy, x, y)."""
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q) if len(q) == 2 else p.quadTo(*q)
    p.close()
    return p


def hat(c, x, y, r, sway=0.0):
    """A Santa hat on a ball."""
    c.save()
    c.translate(x, y)
    c.rotate(-10)
    c.scale(r / 100, r / 100)
    tip = 88 + sway * 14, -112 + sway * 10
    shape(c, curve([(-74, -66), (-46, -190, 26, -176), (86, -164, *tip), (52, -112, 74, -66)]), RED, 6)
    c.drawCircle(*tip, 29, P(OL))
    c.drawCircle(*tip, 22, P(WHITE))
    rrect(c, -88, -86, 176, 38, 19, WHITE, 6)
    c.restore()


def big_hat(c, x, y, k, tilt=0.0):
    """The hat the names are drawn from: upside down, open at the top."""
    c.save()
    c.translate(x, y)
    c.rotate(tilt)
    c.scale(k, k)
    shape(c, curve([(-210, -150), (-190, 190, 30, 220), (150, 235, 210, 150), (225, 20, 210, -150)]), RED, 9)
    c.drawOval(skia.Rect.MakeXYWH(-212, -200, 424, 90), P(OL))
    c.drawOval(skia.Rect.MakeXYWH(-196, -190, 392, 66), P(0xFF5A0C14))
    c.restore()


def big_hat_front(c, x, y, k, tilt=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(tilt)
    c.scale(k, k)
    shape(c, curve([(-250, -170), (0, -80, 250, -170), (275, -140, 250, -90), (0, 0, -250, -90), (-275, -140, -250, -170)]), WHITE, 9)
    c.drawCircle(225, 185, 50, P(OL))
    c.drawCircle(225, 185, 40, P(WHITE))
    c.restore()


def box(c, x, y, s, col, open_=0.0, shake=0.0):
    """A present; x, y is the middle of its bottom."""
    c.save()
    c.translate(x, y)
    c.rotate(shake)
    rrect(c, -s / 2, -s * .8, s, s * .8, 14, col)
    c.drawRect(skia.Rect.MakeXYWH(-s * .09, -s * .8, s * .18, s * .8), P(YEL))
    c.translate(-s * .58, -s * .8)
    c.rotate(-115 * open_)
    rrect(c, 0, -s * .22, s * 1.16, s * .24, 14, col)
    c.drawRect(skia.Rect.MakeXYWH(s * .49, -s * .22, s * .18, s * .24), P(YEL))
    for k in (-1, 1):
        shape(c, curve([(s * .58, -s * .22), (s * (.58 + k * .12), -s * .56, s * (.58 + k * .36), -s * .42), (s * (.58 + k * .34), -s * .20, s * .58, -s * .22)]), YEL, 7)
    c.restore()


def bubble(c, x, y, s, k, tail=(0, 150), size=76):
    if k <= 0:
        return
    f = skia.Font(X.FONT, size)
    w = f.measureText(s) + 90
    x = min(max(x, w / 2 + 40), W - w / 2 - 40)
    c.save()
    c.translate(x, y)
    c.scale(k, k)
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -75, w, 150), 60, 60))
    q = X.path([(tail[0] - 34, 60), (tail[0] + 34, 60), tail])
    for a in (p, q):
        c.drawPath(a, P(OL, stroke=22))
    for a in (p, q):
        c.drawPath(a, P(WHITE))
    c.drawString(s, -w / 2 + 45, size * .36, f, P(0xFF17120F))
    c.restore()


# ---------------------------------------------------------------- the presents, about 300 px, round 0, 0
def shovel(c, t):
    c.save()
    c.rotate(24)
    rrect(c, -13, -190, 26, 250, 10, 0xFFB5733A, 9)
    rrect(c, -58, -212, 116, 34, 17, 0xFF3A66E8, 9)
    shape(c, curve([(-88, 40), (88, 40), (86, 170), (0, 214, -86, 170)]), 0xFF3A8BFF, 10)
    c.drawLine(-44, 70, -44, 150, P(0xFFBFE0FF, stroke=12))
    c.restore()


def glasses(c, t):
    for s in (-1, 1):
        rrect(c, s * 92 - 78, -52, 156, 112, 44, 0xFF14141C, 10)
        c.drawLine(s * 92 - 40, -22, s * 92 - 8, 24, P(0xAAFFFFFF, stroke=16))
    c.drawLine(-22, -26, 22, -26, P(OL, stroke=22))


def pizza(c, t):
    c.save()
    c.rotate(8 * math.sin(t * 3))
    c.drawCircle(0, 0, 172, P(OL))
    c.drawCircle(0, 0, 160, P(0xFFD98A3A))
    c.drawCircle(0, 0, 134, P(0xFFD8372A))
    c.drawCircle(0, 0, 124, P(0xFFFFCF4D))
    for k in range(8):
        a, r = k * 2.4 + .4, 30 + 72 * ((k * 5) % 8) / 8
        c.save()
        c.translate(r * math.cos(a), r * math.sin(a))
        c.rotate(k * 77)
        shape(c, X.path([(-26, 18), (26, 18), (14, -18), (-14, -18)]), 0xFFFFF27A, 5)
        c.drawLine(-9, 9, -5, -9, P(0xFFE0A81E, stroke=5))
        c.drawLine(9, 9, 5, -9, P(0xFFE0A81E, stroke=5))
        c.restore()
    for k in range(5):
        a = k * 1.27 + .9
        c.drawCircle(100 * math.cos(a), 100 * math.sin(a), 15, P(0xFFF08A8A))
    c.restore()


def coffee(c, t):
    for k in (-1, 1):
        p = skia.Path()
        p.moveTo(k * 14, -44)
        p.quadTo(k * 14 + 16 * math.sin(t * 5 + k), -70, k * 14, -96)
        c.drawPath(p, P(0xCCFFFFFF, stroke=9))
    c.drawOval(skia.Rect.MakeXYWH(-76, 24, 152, 34), P(OL))
    c.drawOval(skia.Rect.MakeXYWH(-68, 28, 136, 22), P(0xFFE8E4DC))
    c.drawCircle(46, -4, 20, P(OL, stroke=22))
    c.drawCircle(46, -4, 20, P(WHITE, stroke=9))
    shape(c, curve([(-46, -32), (46, -32), (42, 38, 0, 40), (-42, 38, -46, -32)]), WHITE, 8)
    c.drawOval(skia.Rect.MakeXYWH(-42, -42, 84, 22), P(0xFF4A2410))


GIFT = [shovel, glasses, pizza, coffee]
WRAP = [0xFF2F7BFF, 0xFFFFA02E, 0xFF22A45A, 0xFFE0262E, 0xFF8A3CFF]


# ---------------------------------------------------------------- the places
def snow(c, t, n=70, a=.9):
    rng = random.Random(5)
    for k in range(n):
        x, y, r, v = rng.random() * W, rng.random() * H, rng.uniform(4, 13), rng.uniform(90, 220)
        c.drawCircle((x + 40 * math.sin(t + k)) % W, (y + v * t) % H, r, P(WHITE, alpha=a * r / 13))


def sky(c, a, b):
    c.drawRect(skia.Rect.MakeWH(W, H), P(a, shader=X.lin((0, 0), (0, GROUND), [a, b])))


def place(c, cc, t):
    if cc == "EG":
        sky(c, 0xFFFF9A3C, 0xFFFFE08A)
        c.drawCircle(860, 640, 110, P(0xFFFFF6C8))
        for x, w, h in ((260, 420, 420), (620, 300, 290)):
            c.drawPath(X.path([(x - w / 2, GROUND), (x, GROUND - h), (x + w / 2, GROUND)]), P(0xFFE8B04A))
            c.drawPath(X.path([(x, GROUND - h), (x + w / 2, GROUND), (x + w * .12, GROUND)]), P(0xFFC98A30))
        g = 0xFFF2C766, 0xFFD9A03C
    elif cc == "GB":
        sky(c, 0xFF4E6078, 0xFF9FB2C4)
        for x, h in ((90, 330), (230, 250), (820, 300), (960, 380)):
            c.drawRect(skia.Rect.MakeLTRB(x - 65, GROUND - h, x + 65, GROUND), P(0xFF3B4A60))
            for k in range(3):
                c.drawRect(skia.Rect.MakeXYWH(x - 34, GROUND - h + 40 + 75 * k, 26, 38), P(0xFFFFD977))
        g = 0xFF5E8C58, 0xFF41683E
    elif cc == "IT":
        sky(c, 0xFF3FA0E8, 0xFFFFE3B0)
        c.save()
        c.translate(170, GROUND)
        c.rotate(7)
        for k in range(6):
            rrect(c, -70, -95 * (k + 1), 140, 88, 8, 0xFFF6EBD6, 0)
            for q in (-42, 0, 42):
                rrect(c, q - 13, -95 * (k + 1) + 24, 26, 64, 13, 0xFFC9B48E, 0)
        c.restore()
        g = 0xFF7DB84A, 0xFF558A30
    elif cc == "US":
        sky(c, 0xFF2D8BFF, 0xFFBDE6FF)
        for k, h in enumerate((430, 620, 360, 540, 700, 470, 590)):
            x = k * 160
            c.drawRect(skia.Rect.MakeLTRB(x, GROUND - h, x + 140, GROUND), P((0xFF5A83B8, 0xFF7198CC)[k % 2]))
            for q in range(int(h / 80)):
                for w in (24, 82):
                    c.drawRect(skia.Rect.MakeXYWH(x + w, GROUND - h + 30 + 80 * q, 32, 40), P(0x90FFFFFF))
        g = 0xFF8C93A0, 0xFF666C78
    else:
        sky(c, 0xFF3C6FC8, 0xFFD3ECFF)
        for x, k in ((110, 1.2), (300, .85), (800, .95), (980, 1.3)):
            for j in range(3):
                y, w = GROUND - (60 + 105 * j) * k, (150 - 36 * j) * k
                c.drawPath(X.path([(x - w, y), (x, y - 170 * k), (x + w, y)]), P(0xFF1F7A4C))
                c.drawPath(X.path([(x - w * .4, y - 102 * k), (x, y - 170 * k), (x + w * .4, y - 102 * k)]), P(WHITE))
        g = 0xFFF4FAFF, 0xFFC3DCF2
    c.drawRect(skia.Rect.MakeLTRB(0, GROUND, W, H), P(g[0], shader=X.lin((0, GROUND), (0, H), list(g))))
    c.drawRect(skia.Rect.MakeLTRB(0, GROUND, W, GROUND + 10), P(0x40000000))
    c.drawRect(skia.Rect.MakeWH(W, 620), P(OL, shader=X.lin((0, 0), (0, 620), [0xB0101030, 0x90101030, 0x00101030], [0, .6, 1])))


def rain(c, t):
    for x, y in ((250, 560), (560, 520), (860, 570)):
        for dx, dy, r in ((-90, 10, 70), (0, -20, 95), (95, 12, 66)):
            c.drawCircle(x + dx + 12 * math.sin(t), y + dy, r, P(0xFF7A8798))
    rng = random.Random(2)
    for _ in range(70):
        x, y = rng.random() * (W + 200), (rng.random() * 900 + t * 1500) % 900
        c.drawLine(x - y * .12, 560 + y * .94, x - y * .12 - 6, 560 + y * .94 + 44, P(0xFFCFE6FF, stroke=6, alpha=.75))


class Santa(Base):
    name, ask, sub = "santa", "COMMENT YOUR COUNTRY", "TO BE IN THE NEXT VIDEO"

    def __init__(self, dur):
        super().__init__()
        self.t0 = max(3.0, dur["santa"] + .1)
        self.say, self.r = [(.05, "santa")], []
        self.ev = [(.15 + .28 * k, "tick", k) for k in range(5)]
        t = self.t0
        for k in range(5):
            scene = t + dur[f"santa{k}a"] + .2
            land = scene + .32
            opn = land + (.62 if k < 4 else .3)
            react = opn + dur[f"santa{k}b"] + .05
            end = react + ((1.45 if k != 2 else 2.3) if k < 4 else .35)
            self.r.append((t, scene, land, opn, react, end))
            self.say += [(t + .05, f"santa{k}a"), (opn, f"santa{k}b")]
            self.ev += [(t, "whoosh", 0), (t + .35, "tick", 3), (scene, "whoosh", 0), (land, "thud", 1), (opn, "win", 0)] + ([(react, "fail", 0)] if k < 4 else [])
            t = end
        self.run = t
        self.say.append((self.run + .2, "santa9"))

    def ball(self, c, cc, x, y, r, look, fear, t, dead=False, ang=0.0):
        self.balls.draw(c, cc, x, y, r, ang, look=look, fear=fear, t=t, dead=dead)

    def room(self, c, t):
        c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF0E6B45, shader=X.lin((0, 0), (0, H), [0xFF12805A, 0xFF07382B])))
        snow(c, t, 60, .5)
        p = [(x, 560 + 70 * math.sin(math.pi * ((x % 360) / 360))) for x in range(0, W + 1, 20)]
        c.drawPath(X.path(p, False), P(OL, stroke=8))
        for k in range(13):
            x = 45 + k * 82
            y = 580 + 70 * math.sin(math.pi * ((x % 360) / 360))
            on = (int(t * 3) + k) % 2
            c.drawCircle(x, y, 21, P(OL))
            c.drawCircle(x, y, 15, P((RED, YEL, 0xFF41A0FF, 0xFF7BE05A)[k % 4], alpha=1 if on else .55))
        c.drawRect(skia.Rect.MakeLTRB(0, GROUND, W, H), P(0xFF8A4B26, shader=X.lin((0, GROUND), (0, H), [0xFFA35C30, 0xFF5A2D14])))
        c.drawRect(skia.Rect.MakeLTRB(0, GROUND, W, GROUND + 12), P(OL))

    def draw(self, c, t):
        c.save()
        if t < self.t0:
            self.start(c, t)
        else:
            k = max(j for j, q in enumerate(self.r) if q[0] <= t)
            (self.pick if t < self.r[k][1] else self.gift)(c, t, k)
        c.restore()

    def start(self, c, t):
        self.room(c, t)
        shake = 5 * math.sin(t * 22) if t > 1.6 else 0
        big_hat(c, 540, 920, 1.0, shake)
        big_hat_front(c, 540, 920, 1.0, shake)
        for k, (cc, *_) in enumerate(ROUNDS):
            a, x = .15 + .28 * k, 124 + 208 * k
            u = min(1, max(0, (t - a) / .3))
            y = 1300 - (1 - u) ** 2 * 1300 - 46 * abs(math.sin((t - a) * 6 + k)) * (t > a + .3)
            if t > a:
                self.ball(c, cc, x, y, 88, ((540 - x) / 420, -.8), 0, t)
                hat(c, x, y, 88, math.sin(t * 6 + k))
        X.text(c, 540, 220, "5 COUNTRIES PLAY", 84, max_w=960)
        X.text(c, 540, 350, "SECRET SANTA", 150 * pop(t + .2, .1), YEL, max_w=980)

    def head(self, c, k, t, at):
        a, b = (X.NAME[q].upper() for q in ROUNDS[k][:2])
        X.text(c, 540, 215, f"{a} PICKS {b}", 92, max_w=960)

    def pick(self, c, t, k):
        a = self.r[k][0]
        g, r = ROUNDS[k][:2]
        v = t - a
        self.room(c, t)
        sh = 6 * math.sin(v * 26) if v < .45 else 0
        big_hat(c, 640, 1130, 1.1, sh)
        u = X.back((v - .32) / .4) if v > .32 else 0
        if u:
            y = 1010 - 270 * u
            c.save()
            c.translate(640, y)
            c.rotate(-6 + 3 * math.sin(v * 5))
            rrect(c, -175, -190, 350, 420, 22, 0xFFFFFDF4)
            self.ball(c, r, 0, -50, 108, (-.6, .2), 0, t)
            X.text(c, 0, 145, X.NAME[r].upper(), 80, max_w=310)
            c.restore()
        big_hat_front(c, 640, 1130, 1.1, sh)
        y = 1270 - 60 * abs(math.sin(v * 7))
        self.ball(c, g, 210, y, 140, (.9, -.6), 0, t)
        hat(c, 210, y, 140, math.sin(t * 7))
        self.head(c, k, t, a)

    def gift(self, c, t, k):
        a, scene, land, opn, react, end = self.r[k]
        g, r, what, says = ROUNDS[k]
        op, re = t - opn, t - react
        if k == 2 and 0 < re < .5:                                       # Italy shouts: the picture shakes
            c.translate(14 * math.sin(re * 90) * (1 - re * 2), 10 * math.cos(re * 77) * (1 - re * 2))
        place(c, r, t)
        if r == "GB":
            rain(c, t)
        if r == "CA":
            snow(c, t)
        # who gave it: a little face at the edge of the picture
        look = (1, .2) if not (k == 2 and re > .7) else (-1, -.6)
        px = -80 + 165 * ease((t - scene) / .4)
        self.ball(c, g, px, 760, 95, look, 0, t)
        hat(c, px, 760, 95, math.sin(t * 6))
        # the receiver
        R = 290 if r == "US" else 215
        x, y = 690 if r != "US" else 700, GROUND - R
        fear, ang, dead = (.9 if re > 0 else 0), 0, False
        if op < 0:
            y -= 40 * abs(math.sin((t - scene) * 8))
        faint = ease((re - 1.25) / .35) if k == 2 else 0
        if k == 2 and re > 0:
            x += 9 * math.sin(re * 60) * (1 - faint)
        if faint:
            ang, dead = 1.45 * faint, faint > .4
        c.save()
        c.translate(x, y)
        c.rotate(math.degrees(ang))
        self.ball(c, r, 0, 0, R, (-.9, .3) if op < 0 or k != 1 else (-.2, -.9), fear if not dead else .9, t, dead)
        if k == 1 and op > .35:
            u = ease((op - .35) / .3)
            c.save()
            c.translate(-22, -40 - 300 * (1 - u))
            c.scale(1.02, 1.02)
            glasses(c, t)
            c.restore()
        c.restore()
        # the present
        bx, s = (285 if k != 4 else 330), (250 if k != 4 else 330)
        fall = max(0, (land - t) / .32)
        shake = 7 * math.sin((t - land) * 34) if (land + .1 < t < opn or k == 4) else 0
        if op < .5 or k == 4:
            c.save()
            if op > .3 and k != 4:
                q = 1 - ease((op - .3) / .2)
                c.translate(bx, GROUND)
                c.scale(max(.01, q), max(.01, q))
                c.translate(-bx, -GROUND)
            box(c, bx, GROUND - fall ** 2 * 1300, s, WRAP[k], ease(op / .18) if op > 0 and k != 4 else 0, shake)
            c.restore()
            if k == 4:
                X.text(c, bx, GROUND - 130, "?", 190 * (1 + .06 * math.sin(t * 9)))
        if op > 0 and k != 4:
            rng = random.Random(k)
            for j in range(34):
                q, v, d = rng.uniform(-2.8, -.3), rng.uniform(500, 1250), rng.uniform(10, 20)
                xx, yy = bx + v * op * math.cos(q), GROUND - 180 + v * op * math.sin(q) + 1300 * op * op
                c.save()
                c.translate(xx, yy)
                c.rotate(op * 500 + j * 40)
                c.drawRect(skia.Rect.MakeXYWH(-d, -d / 2, d * 2, d), P((RED, YEL, WHITE, 0xFF41C0FF, 0xFF7BE05A)[j % 5]))
                c.restore()
            if k != 1 or op < .35:
                z = pop(t, opn, .35)
                c.save()
                gy = 1130 if k != 3 else GROUND - 52
                if k == 0 and re > 0:                                   # Egypt's shovel digs in the sand
                    d = math.sin(re * 11)
                    c.translate(bx + 40, 1210 + 34 * d)
                    c.rotate(16 * d)
                    for j in range(9):
                        w = (re * 1.75 + j * .11) % 1
                        c.drawCircle(-30 - 190 * w * (1 + j % 3 * .3), 160 - 330 * w + 420 * w * w, 13, P(0xFFF2C766))
                else:
                    c.translate(bx, gy)
                c.scale(z * (1.0 if k != 3 else .9), z * (1.0 if k != 3 else .9))
                GIFT[k](c, t)
                c.restore()
        self.head(c, k, t, a)
        if k == 4:
            X.text(c, 540, 370, "WHAT SHOULD THE GIFT BE?", 100 * pop(t, opn), YEL, max_w=980)
            bubble(c, 330, 610, "ANY IDEAS?", pop(t, opn + .5), (-150, 125))
        elif op > 0:
            X.text(c, 540, 370, what, 124 * pop(t, opn, .25), YEL, max_w=980)
            top = y - R
            bubble(c, 660, max(640, top - 190), says, pop(t, react, .22) if faint < .5 else 0, (60, 145), 84 if k == 2 else 74)
            if k == 2 and re > .8:
                bubble(c, 270, 575, "NOT ME...", pop(t, react + .8, .2), (-140, 120), 60)


def cover(c, s):
    s.room(c, 1.2)
    c.save()
    c.translate(300, 1215)
    c.rotate(-12)
    c.scale(1.45, 1.45)
    pizza(c, 0)
    c.restore()
    s.ball(c, "IT", 745, 1150, 235, (-.9, .3), 1, 1)
    hat(c, 745, 1150, 235)
    X.text(c, 540, 560, "SECRET", 210, max_w=940)
    X.text(c, 540, 760, "SANTA FAIL", 210, YEL, max_w=940)
