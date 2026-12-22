"""The HAUNTED SHIP world for the escape videos: colours, wooden walls, lanterns, obstacles, seven dangers, words, music."""
import math
import random

import skia

import escape as X
from escape import OL, P, bake, ease, lin, path, put, rad, smooth, wavy

W, H = X.W, X.H
WORD = "HAUNTED SHIP"
TITLE = "The KRAKEN Attacks! 40 Countries, 1 Lifeboat"
BOSS = "kraken"
PLACE = "DECK"
LINES = [("{n} COUNTRIES", "TRAPPED ON A HAUNTED SHIP"), ("{z} DEADLY DECKS", "AND THE SHIP IS SINKING"), ("ONLY 1 LIFEBOAT", "WHO GETS THE LAST SEAT?")]
# sky top, sky bottom, far wall, near wall, planks, plank edge, light
LOOK = {
    "flood": (0xFF0B2038, 0xFF2A6E8C, 0xFF24485E, 0xFF183346, 0xFF8A6142, 0xFFE8C08A, 0xFFFFC65A),
    "ghosts": (0xFF120E2C, 0xFF4A3F8C, 0xFF332C62, 0xFF231E48, 0xFF6E5A86, 0xFFCDBEFF, 0xFF9EF7E0),
    "cannon": (0xFF2A120E, 0xFF9A4A26, 0xFF66301E, 0xFF451F15, 0xFF9C5E34, 0xFFFFC890, 0xFFFFA040),
    "shark": (0xFF042530, 0xFF138A94, 0xFF0E5662, 0xFF0A3C48, 0xFF5C7A70, 0xFFB6FFE6, 0xFF6AFFE0),
    "storm": (0xFF10121E, 0xFF4A5578, 0xFF343C58, 0xFF232940, 0xFF6A6E80, 0xFFE0E8FF, 0xFFFFF27A),
    "captain": (0xFF1E0A16, 0xFF8C2438, 0xFF5A1A2A, 0xFF3C111E, 0xFF8A4A3A, 0xFFFFB89A, 0xFFFF6A5A),
    "kraken": (0xFF0A0A24, 0xFF3A2A7C, 0xFF2A2058, 0xFF1C163E, 0xFF7A5C50, 0xFFFFD6A0, 0xFFFF8AE0),
}


def stone_tile(cols, seed):
    """Ship planks with nails and grain (seamless, 640x320)."""
    s = skia.Surface(640, 320)
    c = s.getCanvas()
    c.clear(cols[4])
    rng = random.Random(seed + 9)
    for row in range(5):
        y = row * 64
        j = rng.randrange(80, 560)
        for a, b in ((0, j), (j, 640)):
            c.drawRect(skia.Rect.MakeLTRB(a, y, b, y + 64), P(0xFF000000, alpha=rng.uniform(0, .20)))
        for _ in range(4):
            yy = y + rng.uniform(12, 54)
            x = rng.uniform(20, 420)
            pa = skia.Path()
            pa.moveTo(x, yy)
            pa.quadTo(x + 70, yy + rng.uniform(-9, 9), x + rng.uniform(120, 200), yy)
            c.drawPath(pa, P(cols[3], stroke=3, alpha=.45))
        c.drawLine(0, y + 5, 640, y + 5, P(0xFFFFFFFF, stroke=3, alpha=.13))
        c.drawLine(0, y, 640, y, P(cols[3], stroke=7, alpha=.9))
        c.drawLine(j, y, j, y + 64, P(cols[3], stroke=6, alpha=.9))
        for d in (-16, 16):
            c.drawCircle(j + d, y + 32, 4.5, P(cols[3]))
    return s.makeImageSnapshot().makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear))


def glyph(c, k, x, y, s, col):
    p = P(col, stroke=s * .09)
    if k == 0:                                                              # anchor
        c.drawCircle(x, y - s * .36, s * .1, p)
        c.drawLine(x, y - s * .26, x, y + s * .42, p)
        c.drawLine(x - s * .2, y - s * .12, x + s * .2, y - s * .12, p)
        c.drawArc(skia.Rect.MakeXYWH(x - s * .36, y - s * .28, s * .72, s * .7), 15, 150, False, p)
    elif k == 1:                                                            # helm
        c.drawCircle(x, y, s * .28, p)
        for a in range(4):
            q = a * math.pi / 4
            c.drawLine(x - math.cos(q) * s * .44, y - math.sin(q) * s * .44, x + math.cos(q) * s * .44, y + math.sin(q) * s * .44, p)
    elif k == 2:                                                            # fish
        pa = skia.Path()
        pa.moveTo(x - s * .4, y)
        pa.quadTo(x, y - s * .4, x + s * .24, y)
        pa.quadTo(x, y + s * .4, x - s * .4, y)
        c.drawPath(pa, p)
        c.drawPath(path([(x + s * .22, y), (x + s * .44, y - s * .2), (x + s * .44, y + s * .2)]), p)
    elif k == 3:                                                            # waves
        for j in (-1, 0, 1):
            pa = skia.Path()
            pa.moveTo(x - s * .44, y + j * s * .24)
            for q in range(4):
                pa.quadTo(x - s * .33 + q * s * .22, y + j * s * .24 - s * .2 * (1 if q % 2 else -1), x - s * .22 + q * s * .22, y + j * s * .24)
            c.drawPath(pa, p)
    elif k == 4:                                                            # skull
        c.drawCircle(x, y - s * .1, s * .3, p)
        for d in (-1, 1):
            c.drawCircle(x + d * s * .12, y - s * .1, s * .06, P(col))
        c.drawRect(skia.Rect.MakeXYWH(x - s * .14, y + s * .18, s * .28, s * .18), p)
    else:                                                                   # star
        c.drawPath(path([(x + math.cos(-math.pi / 2 + q * math.pi / 5) * s * (.44 if q % 2 == 0 else .18),
                          y + math.sin(-math.pi / 2 + q * math.pi / 5) * s * (.44 if q % 2 == 0 else .18)) for q in range(10)]), p)


def far_layer(cols, seed):
    """The inside of the hull: wooden ribs, round windows with the night sea, ropes and nets."""
    s = skia.Surface(int(W * X.SCALE), int(1300 * X.SCALE))
    c = s.getCanvas()
    c.clear(0)
    c.scale(X.SCALE, X.SCALE)
    rng = random.Random(seed)
    for y in range(0, 1300, 74):
        c.drawRect(skia.Rect.MakeXYWH(0, y, W, 74), P(cols[2]))
        c.drawRect(skia.Rect.MakeXYWH(0, y, W, 74), P(0xFF000000, alpha=rng.uniform(.02, .20)))
        c.drawLine(0, y, W, y, P(cols[3], stroke=6))
    for k in range(4):
        cx, cy, r = k * 480 + 300, 430, 118
        sea = skia.Path()
        sea.addCircle(cx, cy, r)
        c.save()
        c.clipPath(sea, True)
        c.drawRect(skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r), P(cols[1], shader=lin((0, cy - r), (0, cy + r), [cols[0], cols[1]])))
        if k % 2 == 0:
            c.drawCircle(cx + 38, cy - 42, 30, P(0xFFFFF6D0))
            c.drawCircle(cx + 24, cy - 50, 26, P(cols[0]))
        for j in range(3):
            w = [(cx - r - 10 + q * 26, cy + 34 + j * 30 + 9 * math.sin(q * 1.3 + j * 2 + k)) for q in range(11)]
            c.drawPath(path(w + [(cx + r, cy + r), (cx - r, cy + r)]), P(cols[3], alpha=.55))
        c.drawPath(path([(cx - r, cy - 30), (cx - 20, cy - r), (cx + 10, cy - r), (cx - r, cy + 10)]), P(0xFFFFFFFF, alpha=.12))
        c.restore()
        c.drawCircle(cx, cy, r, P(OL, stroke=36))
        c.drawCircle(cx, cy, r, P(0xFFB8863C, stroke=24))
        c.drawCircle(cx, cy, r + 7, P(0xFFFFE2A0, stroke=4, alpha=.6))
        for q in range(8):
            c.drawCircle(cx + math.cos(q * math.pi / 4) * r, cy + math.sin(q * math.pi / 4) * r, 6, P(0xFF5E3F14))
        x = k * 480
        c.drawRect(skia.Rect.MakeXYWH(x, 0, 84, 1300), P(cols[3]))
        c.drawRect(skia.Rect.MakeXYWH(x, 0, 14, 1300), P(cols[5], alpha=.18))
        c.drawRect(skia.Rect.MakeXYWH(x + 66, 0, 18, 1300), P(0xFF000000, alpha=.30))
        for y in range(160, 1300, 230):
            glyph(c, rng.randrange(6), x + 42, y, 56, skia.ColorSetA(cols[5], 60))
        pa = skia.Path()                                                    # a hanging rope between two ribs
        pa.moveTo(x + 84, 196)
        pa.quadTo(x + 282, 300, x + 480, 196)
        c.drawPath(pa, P(0xFF000000, stroke=13, alpha=.45))
        c.drawPath(pa, P(0xFFB08A54, stroke=7))
        if k % 2:                                                           # crates and barrels far away
            for q, (bx, by, bw) in enumerate(((150, 900, 120), (276, 930, 90))):
                c.drawRect(skia.Rect.MakeXYWH(x + bx, by, bw, bw), P(cols[3]))
                c.drawRect(skia.Rect.MakeXYWH(x + bx, by, bw, bw), P(0xFF000000, stroke=6, alpha=.4))
                c.drawLine(x + bx, by, x + bx + bw, by + bw, P(0xFF000000, stroke=6, alpha=.3))
    return s.makeImageSnapshot()


def lamp(c, cols, idx, x, t, k):
    """A swinging ship lantern."""
    a = 9 * math.sin(t * 1.5 + k * .4)
    fl = 1 + .06 * math.sin(t * 17 + k * 5)
    c.save()
    c.translate(x - 240, 210)
    c.rotate(a)
    g = bake(("torch", idx), 256, 256, lambda q: q.drawCircle(128, 128, 128, P(cols[6], shader=rad(
        (128, 128), 128, [skia.ColorSetA(cols[6], 130), skia.ColorSetA(cols[6], 0)]))))
    c.drawImageRect(g, skia.Rect.MakeXYWH(-230 * fl, 150 - 230 * fl, 460 * fl, 460 * fl), X.LINEAR, P(0xFFFFFFFF, add=1))
    c.drawLine(0, 0, 0, 100, P(OL, stroke=7))
    c.drawPath(path([(-34, 116), (0, 92), (34, 116)]), P(OL))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-28, 114, 56, 72), 12, 12), P(cols[6]))
    c.drawOval(skia.Rect.MakeXYWH(-12, 130 - 6 * fl, 24, 46), P(0xFFFFFFE8))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-28, 114, 56, 72), 12, 12), P(OL, stroke=8))
    c.drawLine(0, 114, 0, 186, P(OL, stroke=4))
    c.restore()


def part(c, kind, d, a, cols):
    if kind == "wheel":                                                     # the ship's helm
        L = d["L"]
        c.rotate(math.degrees(a))
        for q in range(4):
            c.rotate(90)
            c.drawLine(0, 0, L, 0, P(OL, stroke=38))
            c.drawLine(0, 0, L, 0, P(0xFF9A5A2A, stroke=25))
            c.drawLine(L - 50, 0, L, 0, P(0xFFE8B02E, stroke=25))
            c.drawLine(20, -6, L - 60, -6, P(0xFFE0A060, stroke=5))
        c.drawCircle(0, 0, L * .56, P(OL, stroke=34))
        c.drawCircle(0, 0, L * .56, P(0xFFB4702E, stroke=20))
        c.drawCircle(0, 0, 40, P(OL))
        c.drawCircle(0, 0, 30, P(0xFFE8B02E))
        glyph(c, 5, 0, 0, 40, 0xFF6A3E0C)
    elif kind == "hammer":                                                  # an anchor on its chain
        c.rotate(math.degrees(a))
        L, R = d["L"], d["R"]
        for y in range(-400, L - R, 40):
            c.drawOval(skia.Rect.MakeXYWH(-11, y, 22, 46), P(OL, stroke=15))
            c.drawOval(skia.Rect.MakeXYWH(-11, y, 22, 46), P(0xFF9AA4B8, stroke=7))
        for w, col in ((44, OL), (26, 0xFF6E788E)):
            p = P(col, stroke=w)
            c.drawLine(0, L - R, 0, L + R - 8, p)
            c.drawLine(-34, L - R + 34, 34, L - R + 34, p)
            c.drawArc(skia.Rect.MakeLTRB(-R + 4, L - R + 4, R - 4, L + R - 6), 10, 160, False, p)
        for sx in (-1, 1):
            f = path([(sx * (R + 14), L - 6), (sx * (R - 30), L + 6), (sx * (R - 2), L + 34)])
            c.drawPath(f, P(OL, stroke=12))
            c.drawPath(f, P(0xFF6E788E))
        c.drawLine(-6, L - R + 6, -6, L + 40, P(0xFFD6DEF0, stroke=6))
    elif kind == "hatch":                                                   # a rising barrel lid
        b = path([(-70, -8), (-46, -30), (46, -30), (70, -8), (70, 190), (-70, 190)])
        c.drawPath(b, P(OL, stroke=16))
        c.drawPath(b, P(0xFFB8743A, shader=lin((-70, 0), (70, 0), [0xFF7A4620, 0xFFD08A4A, 0xFF7A4620])))
        for x in (-34, 0, 34):
            c.drawLine(x, -26, x, 190, P(0xFF5E3414, stroke=4))
        for y in (22, 96):
            c.drawLine(-70, y, 70, y, P(OL, stroke=26))
            c.drawLine(-70, y, 70, y, P(0xFF9AA4B8, stroke=15))
        c.drawLine(-44, -28, 44, -28, P(cols[6], stroke=8))


def free(c, t):
    """Morning sea with the lifeboat; the haunted ship goes down behind."""
    c.drawRect(skia.Rect.MakeWH(W, H), P(0xFF000000, shader=lin((0, 0), (0, H), [0xFF3A7FD0, 0xFFFFC08A, 0xFFFFE9B0], [0, .6, 1])))
    c.drawCircle(1370, 640, 140, P(0xFFFFF6D0))
    c.drawCircle(1370, 640, 420, P(0xFFFFF0B0, add=1, shader=rad((1370, 640), 420, [0x90FFE9A0, 0x00FFE9A0])))
    c.save()
    c.translate(390, 760)
    c.rotate(-24 + 2 * math.sin(t))
    hull = path([(-330, -60), (330, -90), (240, 160), (-240, 160)])
    c.drawPath(hull, P(0xFF3C2436))
    for x, h in ((-150, 420), (40, 520), (210, 380)):
        c.drawLine(x, -60, x, -h, P(0xFF3C2436, stroke=18))
        c.drawPath(path([(x - 100, -h + 60), (x + 100, -h + 60), (x + 84, -h + 230), (x + 30, -h + 200), (x - 30, -h + 236), (x - 84, -h + 206)]), P(0xFF5C3E54))
    c.restore()
    for j, col in enumerate((0xFF2E8FC0, 0xFF1F74A8, 0xFF145C8C)):
        y = 800 + j * 78
        w = [(q * 48 - 40, y + 13 * math.sin(q * .8 + t * (1.4 + j * .3) + j)) for q in range(43)]
        c.drawPath(path(w + [(W + 40, H + 20), (-40, H + 20)]), P(col))
        c.drawPath(path(w, False), P(0xFFC8F4FF, stroke=5, alpha=.65))
    if t < 7:
        y = 800 + 12 * math.sin(t * 1.6)
        boat = path([(640, y - 40), (1280, y - 40), (1180, y + 96), (740, y + 96)])
        c.drawPath(boat, P(OL, stroke=22))
        c.drawPath(boat, P(0xFFE8472E))
        c.drawLine(650, y - 28, 1270, y - 28, P(0xFFFFFFFF, stroke=20))


# ---------------------------------------------------------------- the seven dangers
def ghost(c, x, y, s, t, k, col=0xFFE6FFF6):
    pa = skia.Path()
    pa.moveTo(x + s * .8, y - s * .1)
    pa.cubicTo(x + s * .8, y - s * 1.0, x - s * .7, y - s * 1.0, x - s * .8, y)
    for q in range(5):
        yy = y + s * .55 * (1 if q % 2 else .7) * (1 - q * .1) + 6 * math.sin(t * 9 + k + q)
        pa.quadTo(x - s * (.8 - q * .30) + s * .1, yy + s * .16, x - s * (.55 - q * .30), yy)
    pa.lineTo(x + s * .8, y - s * .1)
    pa.close()
    c.drawPath(pa, P(col, alpha=.90))
    c.drawPath(pa, P(0xFF2A2350, stroke=max(3, s * .07)))
    for d in (.05, .46):
        c.drawOval(skia.Rect.MakeXYWH(x + s * d - s * .12, y - s * .52, s * .24, s * .34), P(0xFF241C48))
    c.drawOval(skia.Rect.MakeXYWH(x + s * .14, y - s * .12, s * .28, s * (.2 + .1 * math.sin(t * 8 + k))), P(0xFF241C48))


def bolt(c, x, t, seed, col=0xFFFFFFFF, wide=1.0):
    rng = random.Random(seed)
    pts, y = [], -30
    while y < H + 60:
        pts.append((x + rng.uniform(-52, 52), y))
        y += rng.uniform(60, 120)
    pa = path(pts, False)
    c.drawPath(pa, P(0xFF7AA8FF, stroke=34 * wide, alpha=.35))
    c.drawPath(pa, P(0xFFFFF27A, stroke=17 * wide))
    c.drawPath(pa, P(col, stroke=7 * wide))


def shark(c, x, t):
    """A giant shark head; its mouth snaps. x = the tip of the nose."""
    op = .5 + .5 * math.sin(t * 6.5)
    c.save()
    c.translate(x - 20, 545 + 18 * math.sin(t * 3))
    fin = path([(-900, -300), (-820, -560), (-560, -330)])
    c.drawPath(fin, P(0xFF4E6E86))
    c.drawPath(fin, P(OL, stroke=14))
    mouth = path([(-760, -20), (-40, -110 - 40 * op), (-70, 120 + 130 * op), (-760, 170)])
    c.drawPath(mouth, P(0xFF5A0F22))
    c.drawOval(skia.Rect.MakeXYWH(-640, 70 + 60 * op, 440, 110), P(0xFFE8566E))
    low = skia.Path()
    low.moveTo(-1500, 60)
    low.lineTo(-700, 70)
    low.quadTo(-330, 170 + 110 * op, -70, 120 + 130 * op)
    low.quadTo(-240, 390 + 120 * op, -760, 440)
    low.lineTo(-1500, 460)
    low.close()
    c.drawPath(low, P(0xFFE6F0F4))
    c.drawPath(low, P(OL, stroke=14))
    up = skia.Path()
    up.moveTo(-1500, -380)
    up.quadTo(-500, -480, 20, -180 - 40 * op)
    up.quadTo(20, -120 - 40 * op, -50, -106 - 40 * op)
    up.quadTo(-420, -60, -720, 80)
    up.lineTo(-1500, 80)
    up.close()
    c.drawPath(up, P(0xFF6A8CA6, shader=lin((0, -460), (0, 60), [0xFF3E5C74, 0xFF7FA4BE])))
    c.drawPath(up, P(OL, stroke=14))
    for k in range(8):                                                      # teeth
        u = k / 8
        ux, uy = -80 - 560 * u, -104 - 40 * op + (145 + 40 * op) * u
        tr = path([(ux + 34, uy - 8), (ux - 34, uy + 8), (ux - 2, uy + 74 - 26 * u)])
        c.drawPath(tr, P(0xFFFFFFFF))
        c.drawPath(tr, P(OL, stroke=6))
        lx, ly = -110 - 540 * u, 122 + 130 * op - (50 + 120 * op) * u + 22 * math.sin(u * 3.1)
        tr = path([(lx + 30, ly + 12), (lx - 30, ly + 4), (lx, ly - 54 + 20 * u)])
        c.drawPath(tr, P(0xFFFFFFFF))
        c.drawPath(tr, P(OL, stroke=6))
    c.drawCircle(-330, -258, 50, P(OL))
    c.drawCircle(-330, -258, 40, P(0xFFFFE04A))
    c.drawCircle(-316, -256, 19, P(OL))
    c.drawLine(-410, -338, -262, -288, P(OL, stroke=22))
    for k in range(3):
        c.drawLine(-840 + k * 44, -120, -860 + k * 44, 30, P(0xFF2C4356, stroke=11))
    c.restore()
    for k in range(18):
        u = (t * 1.2 + k * .19) % 1
        c.drawCircle(x - 60 + 240 * u, 960 - 210 * math.sin(u * 3) * (k % 4 + 1) / 4, 15 * (1 - u) + 4, P(0xFFC8FFF6, alpha=.8 * (1 - u)))


def captain(c, x, t):
    """A giant skeleton captain with a hook and a sword. x = the point of the sword."""
    c.save()
    c.translate(x, H / 2 + 60 + 12 * math.sin(t * 2.6))
    c.drawCircle(-470, -60, 560, P(0xFFFF4A5A, shader=rad((-470, -60), 560, [0x66FF4A5A, 0x00FF4A5A])))
    coat = path([(-1100, 700), (-900, 260), (-640, 200), (-300, 200), (-110, 330), (-40, 700)])
    c.drawPath(coat, P(0xFF7A1628))
    c.drawPath(coat, P(OL, stroke=15))
    for k in range(4):
        c.drawCircle(-470, 290 + k * 84, 17, P(0xFFFFC52E))
    jaw = 26 + 24 * math.sin(t * 7)
    j = skia.Path()
    j.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-630, 70 + jaw, -300, 220 + jaw), 60, 60))
    c.drawPath(j, P(0xFFD8CFB4))
    c.drawPath(j, P(OL, stroke=14))
    c.drawRect(skia.Rect.MakeLTRB(-600, 60, -320, 110 + jaw), P(0xFF1A0A12))
    sk = skia.Path()
    sk.addOval(skia.Rect.MakeLTRB(-760, -400, -180, 130))
    c.drawPath(sk, P(0xFFF3ECD6, shader=rad((-390, -260), 560, [0xFFFFFAE8, 0xFFE4DABC, 0xFF9C8E70], [0, .6, 1])))
    c.drawPath(sk, P(OL, stroke=16))
    for q in range(7):
        for yy, d in ((62, 0), (108, jaw)):
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-604 + q * 41, yy + d, 36, 48), 8, 8), P(0xFFFFFAE8))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-604 + q * 41, yy + d, 36, 48), 8, 8), P(OL, stroke=6))
    for ex in (-590, -330):
        c.drawOval(skia.Rect.MakeXYWH(ex - 82, -190, 164, 170), P(0xFF1A0A12))
    c.drawCircle(-318, -100, 42, P(0xFFFF3A2A, blur=24))
    c.drawCircle(-318, -100, 27, P(0xFFFFD0A0))
    c.drawLine(-760, -230, -200, -120, P(OL, stroke=20))                     # eye patch
    c.drawOval(skia.Rect.MakeXYWH(-686, -196, 190, 180), P(OL))
    c.drawPath(path([(-470, -20), (-498, 40), (-442, 40)]), P(0xFF1A0A12))
    hat = path([(-900, -260), (-800, -420), (-660, -560), (-470, -620), (-280, -560), (-130, -420), (-20, -260), (-240, -340), (-470, -370), (-700, -340)])
    c.drawPath(hat, P(0xFF23192E))
    c.drawPath(hat, P(OL, stroke=16))
    c.drawPath(path([(-890, -266), (-700, -346), (-470, -376), (-240, -346), (-30, -266)], False), P(0xFFFFC52E, stroke=13))
    glyph(c, 4, -470, -470, 150, 0xFFF3ECD6)
    c.save()                                                                # sword arm
    c.translate(-300, 300)
    c.rotate(-10 + 16 * math.sin(t * 5))
    c.drawLine(-200, 60, -20, 0, P(OL, stroke=104))
    c.drawLine(-200, 60, -20, 0, P(0xFF97203A, stroke=80))
    c.drawCircle(0, 0, 52, P(OL))
    c.drawCircle(0, 0, 41, P(0xFFF3ECD6))
    bl = path([(50, -30), (270, -58), (330, -6), (270, 14), (50, 30)])
    c.drawPath(bl, P(0xFFE8EEF8, shader=lin((0, -58), (0, 30), [0xFFFFFFFF, 0xFF8E9AB4])))
    c.drawPath(bl, P(OL, stroke=12))
    c.drawLine(50, -78, 50, 78, P(OL, stroke=38))
    c.drawLine(50, -78, 50, 78, P(0xFFFFC52E, stroke=22))
    c.restore()
    c.save()                                                                # hook arm
    c.translate(-250, -230)
    c.rotate(10 * math.sin(t * 4 + 1))
    c.drawLine(-260, -40, 20, 0, P(OL, stroke=88))
    c.drawLine(-260, -40, 20, 0, P(0xFF97203A, stroke=66))
    for w, col in ((46, OL), (25, 0xFFC8D0E0)):
        c.drawArc(skia.Rect.MakeXYWH(30, -70, 170, 170), -170, 250, False, P(col, stroke=w))
    c.drawLine(24, -44, 24, 44, P(OL, stroke=40))
    c.drawLine(24, -44, 24, 44, P(0xFFFFC52E, stroke=24))
    c.restore()
    c.restore()


def tentacle(c, pts, w0, w1, col, dark, side=1):
    """A thick arm along a curve (list of points), with suckers on one side."""
    n = len(pts) - 1
    L, R, mid = [], [], []
    for k, (x, y) in enumerate(pts):
        a, b = pts[max(0, k - 1)], pts[min(n, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        q = math.hypot(dx, dy) or 1
        w = w0 + (w1 - w0) * (k / n)
        nx, ny = -dy / q * w, dx / q * w
        L.append((x + nx, y + ny))
        R.append((x - nx, y - ny))
        mid.append((x + nx * .45 * side, y + ny * .45 * side, w))
    body = path(L + R[::-1])
    c.drawPath(body, P(OL, stroke=20))
    c.drawPath(body, P(col))
    c.drawPath(path((R if side > 0 else L), False), P(dark, stroke=max(6, w1), alpha=.55))
    for k in range(1, n, 2):
        x, y, w = mid[k]
        c.drawCircle(x, y, w * .34, P(dark))
        c.drawCircle(x, y, w * .22, P(0xFFFFD0E8))


def arm(x0, y0, x1, y1, t, ph, curl=1):
    pts = []
    for k in range(25):
        u = k / 24
        x = x0 + (x1 - x0) * u
        y = y0 + (y1 - y0) * u ** 1.4 + 46 * math.sin(u * 6.5 - t * 3.6 + ph) * u
        pts.append((x, y))
    ex, ey = pts[-1]
    for k in range(1, 15):                                                  # the curled tip
        a = -math.pi / 2 * curl + k * .36 * curl
        r = 52 * (1 - k / 19)
        pts.append((ex + r * math.cos(a) , ey + curl * 52 + r * math.sin(a)))
    return pts


def kraken_head(c, t, look=(1, 0)):
    """Head around (0, 0), about 760 wide and 900 high."""
    col, dark = 0xFFB0368E, 0xFF6A1A66
    hd = skia.Path()
    hd.moveTo(-330, 250)
    hd.cubicTo(-520, -120, -400, -560, 0, -580)
    hd.cubicTo(400, -560, 520, -120, 330, 250)
    hd.quadTo(0, 400, -330, 250)
    hd.close()
    c.drawPath(hd, P(OL, stroke=26))
    c.drawPath(hd, P(col, shader=rad((90, -330), 820, [0xFFF07AC8, 0xFFB0368E, 0xFF5E1660], [0, .5, 1])))
    for x, y, r in ((-190, -390, 44), (-90, -480, 28), (150, -440, 36), (250, -340, 24), (-280, -260, 24), (20, -400, 20)):
        c.drawCircle(x, y, r, P(dark, alpha=.55))
        c.drawCircle(x - r * .2, y - r * .2, r * .6, P(0xFFFF9ADA, alpha=.45))
    for sx in (-1, 1):
        ex = sx * 160
        c.drawOval(skia.Rect.MakeXYWH(ex - 128, -200, 256, 230), P(OL))
        c.drawOval(skia.Rect.MakeXYWH(ex - 112, -184, 224, 198), P(0xFFFFE63A, shader=rad((ex, -90), 130, [0xFFFFFFA0, 0xFFFFD21A, 0xFFF08A10], [0, .6, 1])))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ex - 24 + look[0] * 44, -156 + look[1] * 30, 48, 146), 24, 60), P(OL))
        c.drawCircle(ex - 40 + look[0] * 30, -140, 17, P(0xFFFFFFFF))
        y_out, y_in = -216, -92                                             # angry lids: low in the middle
        xo, xi = ex + sx * 146, ex - sx * 140
        ball = skia.Path()
        ball.addOval(skia.Rect.MakeXYWH(ex - 118, -190, 236, 210))
        c.save()                                                            # the lid covers only the eye
        c.clipPath(ball, True)
        c.drawPath(path([(xo, y_out), (xi, y_in), (xi, -290), (xo, -290)]), P(0xFF8E2478))
        c.restore()
        c.drawLine(xo, y_out, xi, y_in, P(OL, stroke=22))
    op = 40 + 40 * (.5 + .5 * math.sin(t * 5.4))
    m = skia.Path()
    m.addOval(skia.Rect.MakeLTRB(-170, 70, 170, 190 + op * 1.6))
    c.drawPath(m, P(0xFF1C0620))
    c.save()
    c.clipPath(m, True)
    c.drawOval(skia.Rect.MakeXYWH(-110, 150 + op, 220, 150), P(0xFFE84A70))
    for k in range(9):
        c.drawPath(path([(-180 + k * 40, 60), (-140 + k * 40, 60), (-160 + k * 40, 128)]), P(0xFFFFF8E0))
        c.drawPath(path([(-180 + k * 40, 210 + op * 1.6), (-140 + k * 40, 210 + op * 1.6), (-160 + k * 40, 146 + op * 1.3)]), P(0xFFFFF8E0))
    c.restore()
    c.drawPath(m, P(OL, stroke=16))


def kraken(c, x, t):
    """x = how far the longest arm reaches."""
    c.drawRect(skia.Rect.MakeLTRB(-60, -60, x - 80, H + 60), P(0xFF0A0A24, shader=lin((x - 900, 0), (x - 80, 0), [0xF00A0A24, 0x000A0A24])))
    g = bake("kglow", 256, 256, lambda q: q.drawCircle(128, 128, 128, P(0xFFFFFFFF, shader=rad((128, 128), 128, [0x88FF6AD8, 0x44FF6AD8, 0x00FF6AD8], [0, .6, 1]))))
    c.drawImageRect(g, skia.Rect.MakeXYWH(x - 1160, -140, 1360, 1360), X.LINEAR)
    col, dark = 0xFF9A2C80, 0xFF5E1660
    tentacle(c, arm(x - 700, 330, x - 120, 110, t, 1, -1), 74, 20, col, dark, -1)
    c.save()
    c.translate(x - 560, 545 + 16 * math.sin(t * 2.2))
    kraken_head(c, t)
    c.restore()
    tentacle(c, arm(x - 760, 800, x - 78, 560, t, 0, -1), 88, 22, 0xFFB0368E, dark, 1)
    tentacle(c, arm(x - 800, 1010, x - 130, 900, t, 2.4, -1), 92, 24, 0xFFB0368E, dark, 1)


def danger(c, key, x, t, floor_at):
    if x < -300:
        return
    if key == "flood":
        a, b, dk = 0xFF3AB4E6, 0xFF1A74B4, 0xFF0A3A70
        c.drawPath(smooth(wavy(x + 46, t, 34, 36, 4), -60), P(b, alpha=.75))
        c.drawPath(smooth(wavy(x, t, 34, 36, 4), -60), P(a, shader=lin((x - 700, 0), (x + 20, 0), [dk, b, a], [0, .55, 1])))
        for off, w, al in ((0, 26, 1), (-46, 10, .6), (-120, 7, .35)):
            c.drawPath(smooth(wavy(x + off, t, 34, 36, 4), -900), P(0xFFF2FDFF, stroke=w, alpha=al))
        for k in range(40):
            q = k * 83.7
            c.drawCircle(x - 50 - (q * 5 % 620), (q * 11 - t * 140 * (1 + k % 3 * .4)) % (H + 80) - 40, 5 + k % 5 * 4, P(0xFFD0F6FF, stroke=3, alpha=.7))
        for k in range(5):                                                  # things that float in the water
            bx = x - 170 - k * 150 + 20 * math.sin(t * 2 + k)
            by = 180 + (k * 337 % 760) + 26 * math.sin(t * 1.7 + k * 2)
            c.save()
            c.translate(bx, by)
            c.rotate(t * 30 * (1 if k % 2 else -1) + k * 50)
            if k % 2:
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-48, -36, 96, 72), 20, 20), P(OL, stroke=12))
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-48, -36, 96, 72), 20, 20), P(0xFFB8743A))
                for d in (-22, 22):
                    c.drawLine(d, -36, d, 36, P(0xFF5E3414, stroke=8))
            else:
                c.drawRect(skia.Rect.MakeXYWH(-40, -40, 80, 80), P(OL, stroke=12))
                c.drawRect(skia.Rect.MakeXYWH(-40, -40, 80, 80), P(0xFFC98A4A))
                c.drawLine(-40, -40, 40, 40, P(0xFF7A4A20, stroke=9))
            c.restore()
        for k in range(26):
            u = (t * 1.3 + k * .137) % 1
            c.drawCircle(x + 26 + 210 * u, (k * 173 % H) - 80 * math.sin(u * math.pi), 11 * (1 - u) + 2, P(0xFFE8FBFF, alpha=1 - u))
    elif key == "ghosts":
        c.drawPath(smooth(wavy(x - 60, t, 50, 40, 3), -60), P(0xFF1A1440, shader=lin((x - 800, 0), (x, 0), [0xFF0E0A28, 0xE63A2F7A])))
        for k in range(26):
            sp = 60 + k * 37 % 90
            gx = x - 30 - ((k * 131.0 - t * sp) % 640) if k > 6 else x - 40 - 26 * math.sin(t * 2.4 + k * 1.3)
            gy = (40 + k * 163) % (H - 60) + 26 * math.sin(t * 3 + k * 2)
            ghost(c, gx, gy, 62 + k % 4 * 13 if k > 6 else 98, t, k, [0xFFE6FFF6, 0xFFC4F4FF, 0xFFE8DCFF][k % 3])
    elif key == "cannon":
        R = 210
        fy = floor_at(x - 380)
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, max(-60, x - 560), H + 60), P(0xFF1A0A08, shader=lin((x - 1100, 0), (x - 560, 0), [0xF01A0A08, 0x001A0A08])))
        kick = max(0, math.sin(t * 3.2)) ** 6
        for k in range(26):
            u = (t * .8 + k * .117) % 1
            c.drawCircle(x - 760 - 260 * u, fy - 200 - 240 * u * (k % 5) / 3, 60 + 60 * u, P(0xFF8A7468, alpha=.45 * (1 - u)))
        c.save()
        c.translate(x - 480 - 26 * kick, fy - R - 6)
        c.save()
        c.rotate(-7 + 3 * math.sin(t * 9))
        b = path([(-400, -170), (330, -112), (330, 82), (-400, 130)])
        c.drawCircle(-400, -20, 150, P(OL))
        c.drawCircle(-400, -20, 138, P(0xFF3C4254))
        c.drawPath(b, P(OL, stroke=22))
        c.drawPath(b, P(0xFF3C4254, shader=lin((0, -170), (0, 130), [0xFF8A94AE, 0xFF464E64, 0xFF20242F], [0, .4, 1])))
        for q in (-230, 190):
            c.drawLine(q, -158 + (q + 400) * .08, q, 124 - (q + 400) * .066, P(0xFFC8923A, stroke=34))
        mz = skia.Path()
        mz.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(300, -142, 84, 252), 30, 30))
        c.drawPath(mz, P(OL, stroke=20))
        c.drawPath(mz, P(0xFFC8923A, shader=lin((0, -142), (0, 110), [0xFFFFE08A, 0xFFA86A1A])))
        for sx, sy in ((-90, -96), (10, -90)):                              # angry eyes on the barrel
            c.drawOval(skia.Rect.MakeXYWH(sx - 38, sy - 40, 76, 80), P(0xFFFFF27A))
            c.drawOval(skia.Rect.MakeXYWH(sx - 38, sy - 40, 76, 80), P(OL, stroke=9))
            c.drawCircle(sx + 14, sy + 4, 14, P(OL))
        c.drawLine(-140, -168, -48, -124, P(OL, stroke=18))
        c.drawLine(60, -160, -30, -122, P(OL, stroke=18))
        if kick > .1:
            c.drawPath(path([(390 + (190 if q % 2 else 90) * kick * math.cos(q * .52 - 1.56), -16 + (190 if q % 2 else 100) * kick * math.sin(q * .52 - 1.56)) for q in range(7)] + [(380, -16)]),
                       P(0xFFFFB02A))
            c.drawCircle(400, -16, 62 * kick, P(0xFFFFF6B0))
        c.restore()
        for wx in (-250, 150):
            c.save()
            c.translate(wx, 60)
            c.rotate(t * 170 % 360)
            r = 156
            c.drawCircle(0, 0, r, P(OL))
            c.drawCircle(0, 0, r - 12, P(0xFF8A5228))
            c.drawCircle(0, 0, r - 44, P(0xFF2A1408))
            for q in range(6):
                c.rotate(60)
                c.drawLine(0, 0, r - 40, 0, P(0xFFB4702E, stroke=24))
            c.drawCircle(0, 0, 36, P(0xFFC8923A))
            c.restore()
        c.restore()
    elif key == "shark":
        c.drawPath(smooth(wavy(x - 330, t, 40, 40, 4), -60), P(0xFF0E7A8A, shader=lin((x - 1000, 0), (x - 300, 0), [0xFF063844, 0xDC1AA6AE])))
        shark(c, x, t)
    elif key == "storm":
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, x + 60, H + 60), P(0xFF1A2038, shader=lin((x - 800, 0), (x + 60, 0), [0xFF0A0D1A, 0xF0303A60, 0x00303A60], [0, .85, 1])))
        for k in range(34):
            q = k * 71.3
            c.drawCircle(x - 60 - (q * 5 % 560) + 14 * math.sin(t * 3 + k), (q * 9 % (H + 100)) - 50, 86 + k % 4 * 24, P([0xFF39456E, 0xFF2A3354, 0xFF4A5888][k % 3]))
        fr = int(t * 14)
        for k in range(3):
            bolt(c, x - 26 - k * 150 + 20 * math.sin(fr * 1.7 + k), t, fr * 3 + k, wide=1.2 - k * .25)
        for k in range(14):                                                 # sparks on the floor
            a = random.Random(fr * 31 + k)
            sx = x + a.uniform(0, 200)
            sy = a.uniform(60, H - 60)
            c.drawPath(path([(sx, sy), (sx + a.uniform(14, 46), sy + a.uniform(-28, 28)), (sx + a.uniform(46, 90), sy + a.uniform(-28, 28))], False), P(0xFFFFF27A, stroke=6))
        if fr % 9 == 0:
            c.drawRect(skia.Rect.MakeWH(W, H), P(0xFFE8F0FF, alpha=.14))
    elif key == "captain":
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, x - 260, H + 60), P(0xFF14060E, shader=lin((x - 1000, 0), (x - 260, 0), [0xF014060E, 0x0014060E])))
        captain(c, x, t)
    else:
        kraken(c, x, t)


# ---------------------------------------------------------------- words and sound
INTRO = "Forty countries, trapped on a haunted ship. It is sinking, and something huge is under the water. There is only one lifeboat!"
CARD = {
    "flood": "Deck one. The ship is sinking! Outrun the water.",
    "ghosts": "Deck two. The ghost crew! They want new sailors.",
    "cannon": "Deck three. A runaway cannon! And nobody is steering it.",
    "shark": "Deck four. The shark! It came in through the hole.",
    "storm": "Deck five. The lightning storm! Do not touch the clouds.",
    "captain": "Deck six. Captain Bones! He wants his ship back.",
    "kraken": "The last deck. The kraken is here! And there is only one lifeboat.",
}
OUT = {
    "flood": ["Oh no, {} is under water!", "The sea takes {}!"], "ghosts": ["The ghosts take {}!", "Welcome to the ghost crew, {}!"],
    "cannon": ["The cannon hits {}!", "Boom! Goodbye, {}!"], "shark": ["The shark eats {}!", "Snap! It gets {}!"],
    "storm": ["The lightning hits {}!", "Zap! That was {}!"], "captain": ["The captain catches {}!", "No escape for {}!"],
    "kraken": ["The kraken grabs {}!", "And it takes {}! Three left!", "Oh no, not {}! Just two left!", "So close! The kraken takes {}!"],
}
LEAD = ["In first place, it's {}!", "And {} takes the lead!", "Look at {}! First place!"]
EXIT = "The way out! And {} is safe!"
WIN = ["The last seat goes to {}!", "And the winner is {}! What an escape!"]
BAND = {"flood": (90, 1500), "ghosts": (400, 1400), "cannon": (30, 260), "shark": (60, 500), "storm": (40, 900), "captain": (35, 240), "kraken": (25, 190)}
MUSIC = dict(scale=[0, 2, 3, 5, 7, 8, 11], root=130.81, bpm=108, voice="organ")      # an old ship's organ, harmonic minor
