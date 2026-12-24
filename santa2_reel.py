"""Secret Santa, part 2: a viewer asked for Slovakia. Used by stats_reel.py ("santa2")."""
import math
import random

import skia

import escape as X
from santa_reel import GROUND, OL, P, RED, WHITE, YEL, Santa, big_hat, big_hat_front, box, bubble, curve, hat, place, rrect, shape, sky, snow
from stats_reel import H, W, ease, pop

ROUNDS = [("US", "CA", "AN AIR CONDITIONER", "IT'S -30 HERE!"), ("CA", "SK", "A MAP OF SLOVENIA", "I'M SLOVAKIA!!"),
          ("SK", "NL", "A MOUNTAIN", "I WAS FLAT!"), ("NL", "US", "A BICYCLE", "WHERE IS THE ENGINE?!")]
SAY = {"p2": "Secret Santa, part two! You asked for Slovakia. So, Slovakia is in!",
       "p20a": "First, America's gift for Canada.", "p20b": "An air conditioner!", "p21a": "Canada has to surprise Slovakia.", "p21b": "A map of Slovenia! Oops!",
       "p22a": "Slovakia picks the Netherlands.", "p22b": "A mountain!", "p23a": "And the Dutch pick the U.S.A.", "p23b": "A bicycle!",
       "p29": "Comment your country, to be in the next video!"}
HOLD = [1.7, 2.7, 1.8, 2.7]
WRAP = [0xFF8A3CFF, 0xFFE0262E, 0xFF2F7BFF, 0xFFFFA02E]


def aircon(c, t):
    rrect(c, -170, -80, 340, 150, 34, 0xFFF7FAFF)
    rrect(c, -135, 22, 270, 26, 13, 0xFF26364A, 0)
    c.drawCircle(128, -42, 11, P(0xFF35D06A))
    X.text(c, -70, -32, "COLD", 44, 0xFF2F8BFF, stroke=0)


def wind(c, x, y, t):
    for k in range(7):
        u = (t * 1.6 + k * .37) % 1
        yy = y + (k - 3) * 40
        p = skia.Path()
        a = x + 330 * u
        p.moveTo(a, yy)
        p.quadTo(a + 45, yy - 26, a + 90, yy)
        p.quadTo(a + 135, yy + 26, a + 170, yy)
        c.drawPath(p, P(0xFFE8F8FF, stroke=13, alpha=math.sin(math.pi * u)))


def chart(c):
    """A folded map of the wrong country."""
    for k in range(3):
        a, b = (-14, 14) if k % 2 else (14, -14)
        x = -190 + k * 127
        shape(c, X.path([(x, -140 + a), (x + 127, -140 + b), (x + 127, 140 + b), (x, 140 + a)]), (0xFFBFE8A8, 0xFFA6DB8C, 0xFFBFE8A8)[k], 9)
    c.drawPath(curve([(-120, 40), (-150, -50, -60, -60), (10, -110, 90, -75), (160, -60, 110, 0), (90, 70, 10, 62), (-60, 85, -120, 40)]), P(0xFFFFE9A8))
    c.drawPath(curve([(-120, 40), (-150, -50, -60, -60), (10, -110, 90, -75), (160, -60, 110, 0), (90, 70, 10, 62), (-60, 85, -120, 40)]), P(0xFF8A5A2A, stroke=6))
    X.text(c, 0, -10, "SLOVENIA", 66, max_w=330)


def peak(c, x, h, w):
    if h < 4:
        return
    shape(c, X.path([(x - w / 2, GROUND), (x - w * .30, GROUND - h * .52), (x - w * .22, GROUND - h * .46), (x - w * .07, GROUND - h), (x + w * .07, GROUND - h),
                     (x + w * .20, GROUND - h * .55), (x + w * .28, GROUND - h * .60), (x + w / 2, GROUND)]), 0xFF7B8798)
    c.drawPath(X.path([(x + w * .02, GROUND - h), (x + w * .07, GROUND - h), (x + w * .20, GROUND - h * .55), (x + w * .28, GROUND - h * .60), (x + w / 2, GROUND), (x + w * .1, GROUND)]), P(0x40101828))
    c.drawPath(X.path([(x - w * .07, GROUND - h), (x + w * .07, GROUND - h), (x + w * .135, GROUND - h * .78), (x + w * .06, GROUND - h * .70), (x, GROUND - h * .80),
                       (x - w * .07, GROUND - h * .68), (x - w * .15, GROUND - h * .76)]), P(WHITE))


def wheel(c, x, y, r, a):
    c.drawCircle(x, y, r, P(OL, stroke=26))
    c.drawCircle(x, y, r, P(0xFF3B4252, stroke=12))
    for k in range(4):
        q = a + k * math.pi / 4
        c.drawLine(x - r * math.cos(q), y - r * math.sin(q), x + r * math.cos(q), y + r * math.sin(q), P(0xFFDCE4F0, stroke=4))
    c.drawCircle(x, y, 10, P(OL))


def bike(c, flat, roll):
    """Wheels at y = -62, the ground is y = 0. flat: the frame is squashed; the wheels roll away."""
    wheel(c, -100 - roll * 60, -62, 58, -roll)
    wheel(c, 100 + roll * 760, -62, 58, roll * 9)
    c.save()
    c.scale(1 + .25 * flat, 1 - .86 * flat)
    f = [((-100, -62), (-30, -165)), ((-30, -165), (75, -165)), ((75, -165), (-5, -62)), ((-5, -62), (-100, -62)), ((-5, -62), (-40, -190)), ((100, -62), (70, -205)), ((70, -205), (108, -218))]
    for col, st in ((OL, 34), (0xFFFF7A1A, 17)):
        for a, b in f:
            c.drawLine(*a, *b, P(col, stroke=st))
    rrect(c, -76, -212, 76, 24, 12, 0xFF26364A, 7)
    c.restore()


def where(c, cc, t):
    if cc == "SK":
        sky(c, 0xFF2F8FE8, 0xFFD8F1FF)
        for x, w, h in ((130, 520, 420), (900, 620, 520), (520, 560, 610)):
            c.drawPath(X.path([(x - w / 2, GROUND), (x, GROUND - h), (x + w / 2, GROUND)]), P(0xFF7C8FAE))
            c.drawPath(X.path([(x - w * .13, GROUND - h * .74), (x, GROUND - h), (x + w * .13, GROUND - h * .74), (x + w * .05, GROUND - h * .8), (x - w * .03, GROUND - h * .7)]), P(WHITE))
        c.drawOval(skia.Rect.MakeLTRB(-160, GROUND - 170, 470, GROUND + 160), P(0xFF4FA04A))
        rrect(c, 60, GROUND - 300, 190, 150, 6, 0xFFFFF7E6, 0)
        for x in (46, 214):
            rrect(c, x, GROUND - 350, 50, 200, 4, 0xFFFFFDF5, 0)
            c.drawPath(X.path([(x - 8, GROUND - 350), (x + 25, GROUND - 410), (x + 58, GROUND - 350)]), P(0xFFD2452F))
        c.drawPath(X.path([(92, GROUND - 300), (112, GROUND - 340), (198, GROUND - 340), (218, GROUND - 300)]), P(0xFFD2452F))
        g = 0xFF6DBB52, 0xFF3F8232
    else:                                                                       # the Netherlands: flat, a windmill, tulips
        sky(c, 0xFF5AB4F2, 0xFFE8F8FF)
        for x, y, r in ((560, 600, 60), (640, 580, 80), (720, 606, 56)):
            c.drawCircle(x, y, r, P(WHITE, alpha=.8))
        c.drawPath(X.path([(820, GROUND), (850, GROUND - 330), (930, GROUND - 330), (960, GROUND)]), P(0xFF9A5A3A))
        c.drawPath(X.path([(838, GROUND - 326), (890, GROUND - 400), (942, GROUND - 326)]), P(0xFF3A3F55))
        for k in range(4):
            c.save()
            c.translate(890, GROUND - 330)
            c.rotate(t * 70 + 90 * k)
            c.drawRect(skia.Rect.MakeXYWH(-6, 0, 12, 200), P(0xFF4A2E1C))
            c.drawRect(skia.Rect.MakeXYWH(6, 40, 40, 155), P(0xFFFFF4DC))
            c.restore()
        g = 0xFF74C25A, 0xFF418A38
    c.drawRect(skia.Rect.MakeLTRB(0, GROUND, W, H), P(g[0], shader=X.lin((0, GROUND), (0, H), list(g))))
    if cc == "NL":
        for r in range(3):
            for k in range(14):
                c.drawCircle(20 + k * 80 + r * 25, GROUND + 60 + r * 62, 17 + 3 * r, P((RED, YEL, 0xFFFF7AC0)[r]))
    c.drawRect(skia.Rect.MakeLTRB(0, GROUND, W, GROUND + 10), P(0x40000000))
    c.drawRect(skia.Rect.MakeWH(W, 620), P(OL, shader=X.lin((0, 0), (0, 620), [0xB0101030, 0x90101030, 0x00101030], [0, .6, 1])))


class Santa2(Santa):
    def __init__(self, dur):
        super(Santa, self).__init__()
        self.t0 = dur["p2"] + .15
        self.say, self.r = [(.05, "p2")], []
        self.ev = [(.2, "tick", 0), (self.t0 * .42, "win", 0), (self.t0 * .42 + .1, "thud", 2)]
        t = self.t0
        for k in range(4):
            scene = t + (dur[f"p2{k}a"] + .15 if k else 0)
            land = scene + .32
            opn = land + .55 if k else t + dur["p20a"] + .15
            react = opn + dur[f"p2{k}b"] + (.05 if k != 1 else -.45)
            end = react + HOLD[k]
            self.r.append((t, scene, land, opn, react, end))
            self.say += [(t + .05, f"p2{k}a"), (opn, f"p2{k}b")]
            self.ev += ([(t, "whoosh", 0), (t + .35, "tick", 3)] if k else []) + [(scene, "whoosh", 0), (land, "thud", 1), (opn, "win", 0), (react, "fail", 0)]
            t = end
        self.ev += [(self.r[3][4] + 1.3, "thud", 6), (self.r[2][3] + .1, "thud", 5), (self.r[1][4] + 1.1, "tick", 2)]
        self.run = t
        self.say.append((self.run + .2, "p29"))

    def draw(self, c, t):
        c.save()
        if t < self.t0:
            self.start(c, t)
        else:
            k = max(j for j, q in enumerate(self.r) if q[0] <= t)
            (self.pick2 if t < self.r[k][1] else self.gift)(c, t, k)
        c.restore()

    def start(self, c, t):
        self.room(c, t)
        at = self.t0 * .42                                                      # "Slovakia"
        shake = 5 * math.sin(t * 22) if t < at else 0
        big_hat(c, 540, 1010, .8, shake)
        u = min(1, max(0, (t - at) / .5))
        if t > at:                                                              # Slovakia jumps out of the hat
            y = 930 - 400 * math.sin(math.pi * .5 * min(1, u * 1.3)) + 250 * ease((u - .45) / .55)
            y -= 26 * abs(math.sin((t - at) * 7)) * (u >= 1)
            r = 160 * min(1, .4 + u)
            if u < .45:
                self.ball(c, "SK", 540, y, r, (0, -.8), 0, t)
        big_hat_front(c, 540, 1010, .8, shake)
        if t > at and u >= .45:
            self.ball(c, "SK", 540, y + 150, r, (.2, .3), 0, t)
            hat(c, 540, y + 150, r, math.sin(t * 6))
        for k, cc in enumerate(("CA", "EG", "GB", "IT", "US", "NL")):
            x = 98 + 177 * k
            y = 1318 - (44 if t < at else 110) * abs(math.sin(t * (5 if t < at else 8) + k))
            self.ball(c, cc, x, y, 74, ((540 - x) / 480, -.9), 0, t)
            hat(c, x, y, 74, math.sin(t * 6 + k))
        X.text(c, 540, 210, "SECRET SANTA", 130, YEL, max_w=960)
        X.text(c, 540, 335, "PART 2", 120 * pop(t + .2, .1))
        if t > at - 1.0:
            bubble(c, 540, 500, "ADD SLOVAKIA!", pop(t, at - .9), (0, 130), 84)

    def head2(self, c, k):
        a, b = (X.NAME[q].upper() for q in ROUNDS[k][:2])
        X.text(c, 540, 215, f"{a} PICKS {b}", 92, max_w=960)

    def pick2(self, c, t, k):
        g, r = ROUNDS[k][:2]
        v = t - self.r[k][0]
        self.room(c, t)
        sh = 6 * math.sin(v * 26) if v < .45 else 0
        big_hat(c, 640, 1130, 1.1, sh)
        u = X.back((v - .32) / .4) if v > .32 else 0
        if u:
            c.save()
            c.translate(640, 1010 - 270 * u)
            c.rotate(-6 + 3 * math.sin(v * 5))
            rrect(c, -175, -190, 350, 420, 22, 0xFFFFFDF4)
            self.ball(c, r, 0, -50, 108, (-.6, .2), 0, t)
            X.text(c, 0, 145, X.NAME[r].upper(), 80, max_w=310)
            c.restore()
        big_hat_front(c, 640, 1130, 1.1, sh)
        y = 1270 - 60 * abs(math.sin(v * 7))
        self.ball(c, g, 210, y, 140, (.9, -.6), 0, t)
        hat(c, 210, y, 140, math.sin(t * 7))
        self.head2(c, k)

    def gift(self, c, t, k):
        a, scene, land, opn, react, end = self.r[k]
        g, r, what, says = ROUNDS[k]
        op, re = t - opn, t - react
        crash = re - 1.3 if k == 3 else -1
        jolt = crash if k == 3 else op - .1 if k == 2 else -1
        if 0 < jolt < .4:
            c.translate(18 * math.sin(jolt * 90) * (1 - jolt / .4), 14 * math.cos(jolt * 77) * (1 - jolt / .4))
        (place if r in ("CA", "US") else where)(c, r, t)
        if r == "CA":
            snow(c, t, 70 + 60 * (op > 0))
        px = -80 + 165 * ease((t - scene) / .4)
        self.ball(c, g, px, 760, 95, (1, .2) if not (k == 1 and re > .3) else (-1, -.6), 0, t)
        hat(c, px, 760, 95, math.sin(t * 6))

        R, x, fear = {"US": 260, "NL": 170}.get(r, 215), 690, .9 if re > 0 else 0
        y, sq, bx = GROUND - R, 1, 285
        if op < 0:
            y -= 40 * abs(math.sin((t - scene) * 8))
        if k == 2 and op > 0:                                                   # the mountain grows under the Netherlands
            hh = 400 * X.back(op / .45)
            peak(c, 640, hh, 820)
            x, y = 640, GROUND - hh - R + 14
        if k == 0 and re > 0:
            x += 8 * math.sin(re * 55)
        if k == 3 and re > .85:                                                 # the USA sits down on the bicycle
            u = min(1, (re - .85) / .45)
            x, y = 690 - 330 * u, GROUND - R - 520 * u * (1 - u) * 1.6 - 34 * u
            if crash > 0:
                sq = 1 - .16 * math.exp(-crash * 7) * math.cos(crash * 22)

        if op > 0 and k == 3:
            z = pop(t, opn, .35)
            c.save()
            c.translate(bx + 20 * (crash <= 0), GROUND)
            c.scale(1.35 * z, 1.35 * z)
            bike(c, ease(crash / .08) if crash > 0 else 0, max(0, crash) * .55)
            c.restore()
        c.save()
        c.translate(x, y + R)
        c.scale(2 - sq, sq)
        self.ball(c, r, 0, -R, R, (-.9, .3) if not (k == 3 and crash > 0) else (.3, .9), fear, t)
        if k == 0 and re > 0:                                                   # frozen
            q = ease(re / .6)
            c.drawCircle(0, -R, R * 1.05, P(0xFF9FE3FF, alpha=.5 * q))
            for j in range(9):
                xx = -170 + j * 42
                yy = -R + math.sqrt(max(0, R * R - xx * xx)) - 24
                c.drawPath(X.path([(xx - 20, yy), (xx + 20, yy), (xx, yy + (60 + 34 * (j % 3)) * q * .6)]), P(0xFFE4F7FF, alpha=q))
        c.restore()

        s = 250 if k else 330
        fall = max(0, (land - t) / .32)
        shake = 7 * math.sin((t - land) * 34) if land + .1 < t < opn else 0
        if op < .5:
            c.save()
            if op > .3:
                q = max(.01, 1 - ease((op - .3) / .2))
                c.translate(bx, GROUND)
                c.scale(q, q)
                c.translate(-bx, -GROUND)
            box(c, bx, GROUND - fall ** 2 * 1300, s, WRAP[k], ease(op / .18) if op > 0 else 0, shake)
            c.restore()
            if k == 0 and op < 0:
                X.text(c, bx, GROUND - 130 - fall ** 2 * 1300, "?", 190 * (1 + .06 * math.sin(t * 9)))
        if op > 0:
            rng = random.Random(k)
            for j in range(34):
                q, v, d = rng.uniform(-2.8, -.3), rng.uniform(500, 1250), rng.uniform(10, 20)
                c.save()
                c.translate(bx + v * op * math.cos(q), GROUND - 180 + v * op * math.sin(q) + 1300 * op * op)
                c.rotate(op * 500 + j * 40)
                c.drawRect(skia.Rect.MakeXYWH(-d, -d / 2, d * 2, d), P((RED, YEL, WHITE, 0xFF41C0FF, 0xFF7BE05A)[j % 5]))
                c.restore()
            z = pop(t, opn, .35)
            if k == 0:
                if op > .4:
                    wind(c, bx + 90, 1140, t)
                c.save()
                c.translate(bx, 1080)
                c.scale(z, z)
                aircon(c, t)
                c.restore()
            if k == 1:                                                          # Slovenia comes and takes its map
                away = ease((re - 1.75) / .6) * 700
                up = X.back((re - 1.0) / .35) if re > 1.0 else 0
                if up:
                    self.ball(c, "SI", bx - away, GROUND - 112 + 260 * (1 - up), 112, (.8, -.5) if away < 5 else (-.9, 0), 0, t)
                c.save()
                c.translate(bx - away, 1090 - 120 * up)
                c.scale(z, z)
                chart(c)
                c.restore()
                bubble(c, 400, 700, "THANKS!", pop(t, react + 1.15, .2) if away < 250 else 0, (-90, 130), 70)
        self.head2(c, k)
        if op > 0:
            X.text(c, 540, 370, what, 124 * pop(t, opn, .25), YEL, max_w=980)
            line, on = says, re > 0
            if k == 1 and re > 1.05:
                on = False
            if k == 3 and re > .85:
                line, on = "OOPS...", crash > .25
            bubble(c, x if k != 1 else 660, max(560 if k == 2 else 620, y - R - (150 if k == 2 else 190)), line, pop(t, react if line == says else react + 1.55, .22) if on else 0,
                   (30, 130 if k == 2 else 145), 74)


def cover(c, s):
    s.room(c, 1.2)
    c.save()
    c.translate(285, 1180)
    c.rotate(-8)
    c.scale(1.15, 1.15)
    chart(c)
    c.restore()
    s.ball(c, "SK", 760, 1150, 235, (-.9, .1), 1, 1)
    hat(c, 760, 1150, 235)
    X.text(c, 540, 540, "WRONG", 230, max_w=940)
    X.text(c, 540, 755, "COUNTRY!", 210, YEL, max_w=940)
