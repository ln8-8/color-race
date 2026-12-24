"""Mystery boxes: every country pays $100, opens one box, and we see plus or minus. Used by stats_reel.py ("boxes")."""
import math
import random

import skia

import escape as X
from dark_reel import glow
from santa_reel import OL, P, RED, WHITE, YEL, box, bubble, curve, rrect, shape
from stats_reel import H, W, Base, ease, pop

FLOOR, PAY = 1300, 100
GREEN, LOSS = 0xFF35D06A, 0xFFFF4B4B
# country, the present, what it is worth, the answer, drawing
ROUNDS = [("DE", "ONE SOCK", 1, "WHERE IS THE 2ND?", "sock"), ("JP", "GAME CONSOLE", 500, "LET'S PLAY!", "pad"), ("US", "ONE FRENCH FRY", .1, "AND KETCHUP?", "fry"),
          ("BR", "FLAT FOOTBALL", 5, "NOOOOO!", "football"), ("IN", "DIAMOND RING", 5000, "I'M RICH!", "ring"), ("AM", "SPORTS CAR", 50000, "I CAN'T DRIVE!", "car")]
SAY = {"box": "Six countries, six secret boxes. Everyone pays one hundred dollars!",
       "box0a": "Germany.", "box0b": "One sock!", "box1a": "Japan.", "box1b": "A game console!", "box2a": "America.", "box2b": "One french fry!", "box3a": "Brazil.", "box3b": "A flat football!",
       "box4a": "India.", "box4b": "A diamond ring!", "box5a": "Only the smallest box is left, for Armenia.", "box5b": "A sports car!", "box9": "Would you pay one hundred dollars? Tell me in the comments!"}
WRAP = [0xFFE0262E, 0xFF2F7BFF, 0xFFFF8A1F, 0xFF16A36A, 0xFFE84AA8, 0xFF19B5C9]
SIZE = [300, 330, 340, 310, 280, 120]


def money(v):
    return f"${v:,.2f}" if v % 1 else f"${v:,.0f}"


def result(k):
    d = ROUNDS[k][2] - PAY
    return ("+" if d > 0 else "-") + money(abs(d))


# ---------------------------------------------------------------- the presents, about 300 px, round 0, 0
def sock(c, t):
    c.save()
    c.rotate(6 * math.sin(t * 5))
    shape(c, curve([(-62, -150), (62, -150), (62, 20), (74, 52, 122, 66), (176, 92, 150, 138), (130, 168, 70, 164), (-30, 160, -62, 90)]), 0xFFF4F0E6, 11)
    for y in (-96, -52, -8):
        c.drawRect(skia.Rect.MakeXYWH(-62, y, 124, 22), P(0xFF3A66E8))
    c.drawPath(curve([(96, 60), (176, 92, 150, 138), (134, 162, 100, 164), (70, 110, 96, 60)]), P(0xFF3A66E8))
    rrect(c, -74, -172, 148, 50, 16, 0xFFFFFFFF, 10)
    c.drawCircle(8, 98, 24, P(OL))
    c.drawCircle(8, 98, 17, P(0xFFF2B48A))
    c.restore()


def pad(c, t):
    c.save()
    c.rotate(-7 + 4 * math.sin(t * 6))
    shape(c, curve([(-110, -92), (0, -112, 110, -92), (176, -86, 184, 20), (190, 128, 132, 112), (92, 96, 66, 44), (0, 34, -66, 44), (-92, 96, -132, 112), (-190, 128, -184, 20), (-176, -86, -110, -92)]), 0xFFF7F8FF, 12)
    rrect(c, -122, -44, 72, 24, 8, 0xFF2A2F45, 0)
    rrect(c, -98, -68, 24, 72, 8, 0xFF2A2F45, 0)
    for k, col in enumerate((0xFFFF4B6A, 0xFF35D06A, 0xFF3AA0FF, YEL)):
        c.drawCircle(92 + 32 * math.cos(k * math.pi / 2), -32 + 32 * math.sin(k * math.pi / 2), 15, P(col))
    for s in (-1, 1):
        c.drawCircle(s * 42, 6, 27, P(OL))
        c.drawCircle(s * 42 + 4 * math.sin(t * 8), 3, 19, P(0xFF565D7A))
    c.drawCircle(0, -58, 10, P(0xFF58D6FF, alpha=.6 + .4 * math.sin(t * 9)))
    c.restore()


def fry(c, t):
    c.save()
    c.rotate(14 + 5 * math.sin(t * 4))
    rrect(c, -20, -130, 40, 260, 9, 0xFFFFD24A, 10)
    c.drawRect(skia.Rect.MakeXYWH(6, -122, 10, 244), P(0xFFE09A1E))
    c.drawRect(skia.Rect.MakeXYWH(-14, -122, 7, 244), P(0xFFFFF0A8))
    c.restore()


def football(c, t):
    q = .04 * math.sin(t * 7)
    c.save()
    c.translate(0, 60)
    c.scale(1 + q, 1 - q)
    p = curve([(-165, 40), (-176, -30, -96, -52), (-40, -30, 6, -66), (60, -20, 104, -46), (178, -20, 165, 40), (120, 78, 0, 76), (-120, 78, -165, 40)])
    shape(c, p, WHITE, 12)
    c.save()
    c.clipPath(p, doAntiAlias=True)
    for x, y, r in ((-20, 8, 40), (-140, 30, 34), (112, 24, 36), (40, 78, 26), (-86, -52, 26), (70, -48, 24)):
        c.drawPath(X.path([(x + r * 1.2 * math.cos(a * 1.2566), y + r * .7 * math.sin(a * 1.2566)) for a in range(5)]), P(0xFF22242E))
    c.restore()
    c.restore()
    for k in range(3):                                              # the last air
        u = (t * 1.4 + k / 3) % 1
        c.drawCircle(-150 - 90 * u, 40 - 50 * u, 8 + 16 * u, P(WHITE, alpha=.7 * (1 - u)))


def ring(c, t):
    c.drawCircle(0, 62, 96, P(OL, stroke=50))
    c.drawCircle(0, 62, 96, P(0xFFFFC93A, stroke=27))
    c.drawArc(skia.Rect.MakeXYWH(-96, -34, 192, 192), 150, 90, False, P(0xFFFFF3B8, stroke=9))
    shape(c, X.path([(-62, -152), (62, -152), (104, -100), (0, 4), (-104, -100)]), 0xFF8FE9FF, 11)
    c.drawPath(X.path([(-62, -152), (0, -100), (62, -152)]), P(0xFFE4FBFF))
    c.drawPath(X.path([(-40, -100), (40, -100), (0, 4)]), P(0xFFC4F5FF))
    c.drawPath(X.path([(40, -100), (104, -100), (0, 4)]), P(0xFF55C4F0))
    for k, (x, y) in enumerate(((-120, -170), (122, -168), (0, -206), (138, -40))):
        s = 26 * max(0, math.sin(t * 5 + k * 1.7))
        c.drawPath(X.path([(x, y - s * 1.5), (x + s * .3, y - s * .3), (x + s * 1.5, y), (x + s * .3, y + s * .3), (x, y + s * 1.5), (x - s * .3, y + s * .3), (x - s * 1.5, y), (x - s * .3, y - s * .3)]), P(WHITE))


def car(c, t):
    """Round 0, 0 = the ground in the middle; about 560 px long."""
    y = 3 * math.sin(t * 34)
    c.save()
    c.translate(0, y)
    shape(c, curve([(-290, -60), (-296, -128, -206, -140), (-120, -150, -86, -168), (-30, -226, 54, -224), (128, -220, 168, -160), (270, -146, 292, -96), (300, -56, 286, -48), (-284, -48)]), 0xFFFF2D3F, 13)
    c.drawPath(curve([(-56, -158), (-16, -204, 34, -206), (34, -152)]), P(0xFF1C2742))
    c.drawPath(curve([(54, -206), (108, -204, 142, -152), (54, -152)]), P(0xFF1C2742))
    c.drawLine(-30, -166, 6, -196, P(0x90FFFFFF, stroke=9))
    c.drawPath(curve([(-280, -104), (0, -134, 284, -104), (284, -92), (0, -120, -280, -92)]), P(0xFFFF8A94))
    shape(c, curve([(-300, -168), (-220, -186), (-220, -166), (-290, -146)]), 0xFF26263A, 8)
    c.drawOval(skia.Rect.MakeXYWH(236, -116, 46, 24), P(0xFFFFF6B0))
    c.restore()
    for x in (-178, 178):
        c.drawCircle(x, -52, 64, P(OL))
        c.drawCircle(x, -52, 50, P(0xFF2B2D3A))
        c.drawCircle(x, -52, 31, P(0xFFD9DEEA))
        for k in range(5):
            a = k * 1.2566 + t * 9
            c.drawLine(x, -52, x + 27 * math.cos(a), -52 + 27 * math.sin(a), P(0xFF565D7A, stroke=8))


def bill(c, x, y, r, k=1.0):
    c.save()
    c.translate(x, y)
    c.rotate(r)
    c.scale(k, k)
    rrect(c, -78, -40, 156, 80, 10, 0xFF7BD88A, 8)
    c.drawRect(skia.Rect.MakeXYWH(-64, -28, 128, 56), P(0xFF2E8B47, stroke=5))
    X.text(c, 0, 0, "$100", 50, WHITE)
    c.restore()


class Boxes(Base):
    name, ask, sub = "boxes", "WOULD YOU PAY $100?", "COMMENT YOUR COUNTRY"

    def __init__(self, dur):
        super().__init__()
        self.t0 = dur["box"] + .2
        self.say, self.r, self.hush = [(.05, "box")], [], []
        self.ev = [(.12 + .11 * k, "tick", k) for k in range(6)] + [(self.t0 * .6, "cash", 0)]
        t = self.t0
        for k in range(6):
            opn = t + max(1.05, dur[f"box{k}a"] + .35) + (.55 if k == 5 else 0)
            cash = opn + max(.95, dur[f"box{k}b"] + .1)
            end = cash + (1.35 if k < 5 else 2.3)
            self.r.append((t, opn, cash, end))
            self.say += [(t + .05, f"box{k}a"), (opn + .04, f"box{k}b")]
            up = ROUNDS[k][2] > PAY
            self.ev += [(t, "whoosh", 0), (t + .5, "thud", 1), (opn - .35, "tock", 0), (opn, "thud", 4)] + [(opn + .3 + .09 * j, "tick", j) for j in range(6)] + [(cash, "win" if up else "fail", 0)]
            if up:
                self.ev.append((cash + .1, "cash", 0))
            if k == 5:
                self.hush.append((opn - .6, opn))
            t = end
        self.run = t
        self.say.append((self.run + .15, "box9"))

    def stage(self, c, t, col=0xFF8A5CFF):
        c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF2A1470, shader=X.lin((0, 0), (0, FLOOR), [0xFF140A44, 0xFF5B2BC4])))
        for k in range(9):                                          # curtain
            x = k * 135 - 20
            c.drawRect(skia.Rect.MakeXYWH(x, 0, 70, FLOOR), P(WHITE, shader=X.lin((x, 0), (x + 70, 0), [0x00FFFFFF, 0x16FFFFFF, 0x00FFFFFF], [0, .5, 1])))
        for k in range(4):                                          # moving light beams
            x, a = 120 + 280 * k, .24 * math.sin(t * .9 + k * 1.7)
            dx = 1300 * math.tan(a)
            c.drawPath(X.path([(x - 20, -10), (x + 20, -10), (x + dx + 190, FLOOR), (x + dx - 190, FLOOR)]), P(col, shader=X.lin((0, 0), (0, FLOOR), [0x55FFFFFF & (col | 0xFF000000), 0x00FFFFFF & col]), add=True))
        rng = random.Random(6)
        for k in range(34):                                         # dust in the light
            x, y, v = rng.random() * W, rng.random() * FLOOR, rng.uniform(12, 40)
            c.drawCircle(x + 20 * math.sin(t * .6 + k), (y - v * t) % FLOOR, rng.uniform(2, 6), P(WHITE, alpha=.35 + .25 * math.sin(t * 2 + k)))
        c.drawRect(skia.Rect.MakeLTRB(0, FLOOR, W, H), P(0xFF3A1C96, shader=X.lin((0, FLOOR), (0, H), [0xFF6E3FE0, 0xFF1B0C55])))
        c.drawOval(skia.Rect.MakeXYWH(-60, FLOOR - 26, W + 120, 210), P(OL))
        c.drawOval(skia.Rect.MakeXYWH(-46, FLOOR - 40, W + 92, 196), P(0xFF8D62FF, shader=X.rad((540, FLOOR + 40), 640, [0xFFC9AEFF, 0xFF7446E6])))
        for k in range(19):                                         # bulbs on the edge
            a = math.pi * (k + .5) / 19
            x, y = 540 + 575 * math.cos(a), FLOOR + 58 + 98 * math.sin(a)
            on = (int(t * 5) + k) % 2
            glow(c, x, y, 34, YEL, .7 * on)
            c.drawCircle(x, y, 10, P(0xFFFFF3B0 if on else 0xFFB98A2A))

    def floor_shadow(self, c, x, r):
        c.drawOval(skia.Rect.MakeXYWH(x - r, FLOOR + 6, 2 * r, r * .34), P(0xFF14063C, alpha=.5, blur=9))

    def vignette(self, c):
        c.drawRect(skia.Rect.MakeWH(W, H), P(OL, shader=X.rad((540, 960), 1200, [0x00080420, 0x00080420, 0xA0080420], [0, .55, 1])))

    def board(self, c, t):
        """Who has opened already, and plus or minus."""
        for k, (cc, *_) in enumerate(ROUNDS):
            x = 115 + 170 * k
            a, opn, cash, end = self.r[k]
            now = a <= t < end
            done = t > cash
            z = 1 + (.16 if now else 0) + .25 * max(0, 1 - abs(t - cash - .1) / .15)
            col = 0x55FFFFFF if not done else (GREEN if ROUNDS[k][2] > PAY else LOSS)
            c.drawCircle(x, 325, 53 * z, P(col))
            self.balls.draw(c, cc, x, 325, 42 * z, look=(0, .3), t=t, dead=done and ROUNDS[k][2] < PAY)
            if done:
                X.text(c, x, 415, result(k), 40, GREEN if ROUNDS[k][2] > PAY else 0xFFFF7A7A, max_w=146)

    def draw(self, c, t):
        c.save()
        if t < self.t0:
            self.intro(c, t)
        else:
            self.open(c, t, max(j for j, q in enumerate(self.r) if q[0] <= t))
        c.restore()

    def intro(self, c, t):
        self.stage(c, t)
        for k in range(6):                                          # the boxes fall in, one after the other
            u = min(1, max(0, (t + .12 - .11 * k) / .3))
            col, row = k % 3, k // 3
            s = min(SIZE[k], 212)
            x, y = 200 + 340 * col, (790, 1110)[row]
            rrect(c, x - 155, y, 310, 24, 10, 0xFFFFC93A, 9)
            hop = 16 * abs(math.sin(t * 7 + k * 1.1)) if u >= 1 else 0
            box(c, x, y - (1 - u) ** 2 * 900 - hop, s, WRAP[k], 0, 2.5 * math.sin(t * 9 + k) if u >= 1 else 0)
            X.text(c, x, y - s * .38 - (1 - u) ** 2 * 900 - hop, "?", s * .62)
        for k, (cc, *_) in enumerate(ROUNDS):
            v = t - .5 - .07 * k
            x = 100 + 176 * k
            y = FLOOR - 40 + 420 * (1 - X.back(v / .35)) if v > 0 else 2200
            self.floor_shadow(c, x, 74)
            self.balls.draw(c, cc, x, y - 26 * abs(math.sin(t * 6 + k)), 78, look=(.5 * math.sin(t * 3 + k), -.8), t=t)
            w = (t - self.t0 * .6 - .05 * k) / .55                  # everybody pays
            if 0 < w < 1:
                bill(c, x + (540 - x) * w * .5, y - 90 - 620 * w, 200 * w, .8 * (1 - .5 * w))
        self.vignette(c)
        X.text(c, 540, 195, "6 SECRET BOXES", 138 * pop(t + .25, .05), max_w=980)
        X.text(c, 540, 340, "EVERYONE PAYS $100", 104 * pop(t, .35), YEL, max_w=980)

    def open(self, c, t, k):
        a, opn, cash, end = self.r[k]
        cc, what, worth, says, art = ROUNDS[k]
        up = worth > PAY
        v, op, re = t - a, t - opn, t - cash
        if 0 < op < .35:
            q = 1 - op / .35
            c.translate(13 * q * math.sin(op * 95), 10 * q * math.cos(op * 80))
        self.stage(c, t, 0xFF8A5CFF if re < 0 else (0xFF3AE07A if up else 0xFFFF4A5A))
        s, bx = SIZE[k], 290
        big = art == "car"
        # the box: falls, shakes harder and harder, opens
        fall = max(0, (.5 - v) / .5)
        near = max(0, 1 - (opn - t) / .9) if op < 0 else 0
        shake = (3 + 11 * near) * math.sin(t * 42) * (v > .5) if op < 0 else 0
        squash = 1 + .13 * math.exp(-max(0, v - .5) * 14) * (v > .5) if op < 0 else 1
        x, r = 780, 185
        y = FLOOR + 20 - r
        if re < 0 or not up:
            y -= 16 * abs(math.sin(v * 7)) * (op < 0)
        else:
            y -= 120 * abs(math.sin(re * 7.5))                      # jumps for joy
        enter = 1 - X.back(min(1, v / .45))
        sad = 1 if re > 0 and not up else 0
        self.floor_shadow(c, bx, s * .62)
        self.floor_shadow(c, x + 620 * enter, r * .95)
        if op > 0:                                                  # light from the box
            for j in range(12):
                q = j * math.pi / 6 + t * .9
                gx, gy = (bx + (90 if big else 0)), (1130 if big else 875)
                c.drawPath(X.path([(gx, gy), (gx + 900 * math.cos(q), gy + 900 * math.sin(q)), (gx + 900 * math.cos(q + .2), gy + 900 * math.sin(q + .2))]), P(YEL if up else 0xFFBFC6E8, alpha=.10 * min(1, op * 5)))
            glow(c, gx, gy, 330, 0xFFFFE9A0 if up else 0xFFBFC6E8, .55)
        if not (big and op > 0):
            c.save()
            c.translate(bx, FLOOR + 10 - fall ** 2 * 1300)
            c.scale(squash, 2 - squash)
            box(c, 0, 0, s, WRAP[k], ease(op / .14) if op > 0 else 0, shake)
            if op < 0:
                X.text(c, 0, -s * .38, "?", s * .62)
            c.restore()
            if k == 5 and op < 0:
                X.text(c, bx, FLOOR - 230, "SO SMALL...", 70 * pop(t, a + .9), WHITE)
        if op > 0:
            z = pop(t, opn, .42)
            c.save()
            if big:                                                 # it grows out of the tiny box
                c.translate(bx + 40 * z, FLOOR + 10)
                c.scale(.96 * z, .96 * z)
                car(c, t)
            else:
                c.translate(bx, FLOOR - s * .6 - (FLOOR - s * .6 - 875) * z + 12 * math.sin(t * 4))
                c.scale(.98 * z, .98 * z)
                globals()[art](c, t)
            c.restore()
        # the money flies into the box
        w = (v - .45) / .4
        if 0 < w < 1:
            bill(c, x - 150 + (bx - x + 150) * w, 1080 - 330 * math.sin(math.pi * w) + 40 * w, -300 * w, 1.1 - .5 * w)
        c.save()
        c.translate(x + 620 * enter + (84 if big and op > 0 else 0), y + r)
        q = .10 * math.exp(-re * 6) * math.cos(re * 26) if re > 0 else 0
        c.scale(1 + q + .05 * sad, 1 - q - .07 * sad)
        self.balls.draw(c, cc, 0, -r, r, look=(-.9, -.4 if op > 0 else .3) if not sad else (-.2, .7), fear=1 if sad else 0, t=t)
        if sad:
            for sx in (-1, 1):                                      # tears
                u = (re * 1.5 + .4 * (sx > 0)) % 1
                c.drawPath(curve([(sx * 84, -r + 50 + 130 * u - 26), (sx * 84 + 24, -r + 50 + 130 * u + 14, sx * 84, -r + 50 + 130 * u + 20), (sx * 84 - 24, -r + 50 + 130 * u + 14, sx * 84, -r + 50 + 130 * u - 26)]), P(0xFF7FD4FF, alpha=1 - u * .6))
        c.restore()
        if re > 0 and up:
            rng = random.Random(k)
            for j in range(60 if k < 5 else 110):
                q, sp, d = rng.uniform(-2.9, -.2), rng.uniform(500, 1500), rng.uniform(10, 20)
                c.save()
                c.translate(540 + sp * re * math.cos(q), 1150 + sp * re * math.sin(q) + 900 * re * re)
                c.rotate(re * 500 + j * 40)
                c.drawRect(skia.Rect.MakeXYWH(-d, -d / 2, d * 2, d), P((RED, YEL, WHITE, 0xFF41C0FF, GREEN)[j % 5]))
                c.restore()
        self.vignette(c)
        X.text(c, 540, 195, "EVERYONE PAID $100", 92, max_w=980)
        self.board(c, t)
        if op > 0:
            X.text(c, 540, 510, what, 112 * pop(t, opn, .25), max_w=980)
            u = ease((op - .25) / .55)
            n = worth * u if worth > 10 else worth
            if op > .2:
                X.text(c, 540, 622, "COST: " + money(n if u >= 1 or worth < 10 else int(n)), 88, YEL, max_w=980)
        elif v > .25:
            X.text(c, 540, 540, X.NAME[cc].upper(), 130 * pop(t, a + .2), max_w=980)
        if re > 0:                                                  # plus or minus
            z = pop(t, cash, .3) * (1 + .03 * math.sin(re * 9))
            c.save()
            c.translate(540, 1450)
            c.rotate(-3)
            c.scale(z, z)
            f = skia.Font(X.FONT, 170)
            wd = max(430, f.measureText(result(k)) + 110)
            rrect(c, -wd / 2, -105, wd, 210, 60, GREEN if up else 0xFFE8303E, 14)
            X.text(c, 0, 0, result(k), 170)
            c.restore()
            bubble(c, 775, 765 if not up else 758, says, pop(t, cash + .15, .25), (10, 135), 58)


def cover(c, s):
    s.stage(c, 1.2)
    for x, y, z, col in ((250, 1220, 340, WRAP[1]), (840, 1220, 340, WRAP[0])):
        s.floor_shadow(c, x, z * .6)
        box(c, x, y, z, col)
        X.text(c, x, y - z * .38, "?", z * .62)
    s.balls.draw(c, "AM", 540, 1120, 190, look=(0, .2), fear=1, t=1)
    s.vignette(c)
    X.text(c, 540, 480, "$100", 330, YEL, max_w=940)
    X.text(c, 540, 700, "FOR A BOX?", 170, max_w=940)
