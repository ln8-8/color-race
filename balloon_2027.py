"""New Year balloons: every country pops one balloon. The picture only (balloon_2027_finish.py adds words and sound).
  python balloon_2027.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70" or "cover"
Everything is a shiny balloon. After the story come 24 pictures of the ending, which loop."""
import json
import math
import os
import random
import sys

import bpy

import style_kit as K
from style_kit import PI, aim, area, cube, cyl, mat, put, sc, sphere, tube, words, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, LOOP = 24, 24
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "balloon_2027.json")))
T0, R, RUN = T["t0"], T["rounds"], T["run"]
STORY = round(RUN * FPS)
WHO = ["gb", "eg", "in", "am"]
rng = random.Random(11)
_m = {}


def shiny(col, rough=.12):
    if (col, rough) not in _m:
        _m[col, rough] = mat(col, rough, .8, sss=.06)
    return _m[col, rough]


gold = mat("ffc23a", .16, .4, 1)
white, dark, blush = shiny("fbf8f4"), shiny("15121c", .1), shiny("ff7fa6")


def empty(loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new("e", None)
    sc.collection.objects.link(e)
    e.location, e.parent = loc, parent
    return e


def group(*p, loc=(0, 0, 0)):
    e = empty(loc)
    for o in p:
        o.parent = e
    return e


def show(e, on):
    for o in (e, *e.children_recursive):
        o.hide_render = not on


def cone(loc, r1, r2, h, m, v=48, bev=.12, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=h, location=loc, vertices=v, rotation=rot)
    o = bpy.context.object
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = min(bev, r1 * .3), 5, "ANGLE"
    return put(o, m, v > 8)


def eye(x, y, z, r, lx=0.0):
    """One eye for a gift."""
    return [sphere((x, y, z), (r, r * .55, r * 1.15), white, 32), sphere((x + lx * r, y - r * .42, z), (r * .5, r * .25, r * .58), dark, 24), sphere((x + lx * r - r * .15, y - r * .62, z + r * .25), r * .15, white, 10)]


ease = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, u)))   # noqa: E731


def back(u):
    u = min(1, max(0, u)) - 1
    return 1 + 2.7 * u ** 3 + 1.7 * u * u


class Ball:
    def __init__(self, cc, col, hat):
        m = shiny(col)
        self.root = empty()
        self.body = group(sphere((0, 0, 0), 1, mat(None, .10, .9, flag=cc, fs=.46), 96))
        self.body.parent = self.root
        self.eye, self.pupil, self.hand, self.foot = [], [], [], []
        for s in (-1, 1):
            e = empty((s * .31, -.86, .2), self.root)
            sphere((0, 0, 0), (.30, .18, .35), white, 40).parent = e
            p = empty((0, -.14, 0), e)
            sphere((0, 0, 0), (.16, .07, .19), dark, 28).parent = p
            sphere((-.05, -.06, .07), .048, white, 12).parent = p
            h = group(sphere((0, 0, 0), (.25, .24, .31), m, 32))
            h.parent = self.root
            f = group(sphere((0, -.10, 0), (.34, .43, .20), m, 32))
            f.parent = self.root
            sphere((s * .62, -.76, -.16), (.13, .06, .09), blush, 20).parent = self.root
            for lst, o in ((self.eye, e), (self.pupil, p), (self.hand, h), (self.foot, f)):
                lst.append(o)
        self.mouth = group(sphere((0, 0, 0), (.24, .10, .17), shiny("5a1420"), 32), sphere((0, -.05, -.08), (.15, .06, .07), shiny("ff5a78"), 20))
        self.mouth.parent = self.root
        self.hat = group(cone((0, 0, .42), .46, .03, .95, shiny(hat), bev=.03), sphere((0, 0, .93), .15, white, 24), *[sphere((.37 * math.cos(k * 2.4) * (1 - k / 10), .37 * math.sin(k * 2.4) * (1 - k / 10) - .03, .14 + .07 * k), .065, (white, gold)[k % 2], 14) for k in range(9)])
        self.hat.parent, self.hat.location = self.root, (.10, .02, .90)

    def pose(self, x, y, z, r, look=(0, 0), wide=0.0, talk=.4, blink=0.0, sq=0.0, arms=0.0, lean=0.0, turn=0.0, step=0.0, sad=0.0):
        e = self.root
        e.location = x, y, z + r * 1.12 * (1 - sq)
        e.scale = r * (1 + sq * .5), r * (1 + sq * .5), r * (1 - sq)
        e.rotation_euler = 0, lean, turn
        for k, s in enumerate((-1, 1)):
            q = 1 + .15 * wide
            self.eye[k].scale = q, 1, q * (1 - .92 * blink)
            self.pupil[k].location = look[0] * .11, -.14, look[1] * .13
            a = arms + .12 * math.sin(step + k)
            self.hand[k].location, self.hand[k].rotation_euler = (s * 1.20 * math.cos(a * .8), -.25, 1.20 * math.sin(a * .8) - .1), (0, s * (.5 + a * .5), 0)
            self.foot[k].location = s * .44, -.18, -.98 + .12 * max(0, math.sin(step + k * PI))
        self.mouth.location, self.mouth.scale, self.mouth.rotation_euler = (0, -.93, -.36), (1 - .35 * sad, 1, .55 + .8 * talk), (0, PI if sad > .5 else 0, 0)
        self.hat.rotation_euler = -.08, .16 + .08 * math.sin(step), 0


ball = dict(zip(WHO, (Ball("gb", "ff4f7a", "4fb6ff"), Ball("eg", "ffb52e", "ff4f7a"), Ball("in", "4fb6ff", "a47bff"), Ball("am", "a47bff", "7be08a"))))


# ---------------------------------------------------------------- the rooms
def room(col, col2):
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, 0))
    a = put(bpy.context.object, mat(col2, .5, .2), False)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 11, 10), rotation=(PI / 2, 0, 0))
    m = mat(col, .9)
    next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0
    return [a, put(bpy.context.object, m, False)]


def puff(x, y, z, s, col="ffffff"):
    return [sphere((x + a * s, y, z + b * s), c * s, shiny(col, .2), 40) for a, b, c in ((-.8, 0, .55), (0, .2, .75), (.8, 0, .6), (.35, -.12, .55))]


def flyer(x, y, z, r, col):
    """A round balloon on a string."""
    return [sphere((x, y, z), (r, r, r * 1.18), shiny(col, .1), 48), cone((x, y, z - r * 1.22), .1, .01, .16, shiny(col, .1), 16, .01), tube([(x, y, z - r * 1.25), (x, y, z - r * 1.25), (x + .1, y, z - r * 1.25 - .7), (x - .05, y, z - r * 1.25 - 1.5), (x - .05, y, z - r * 1.25 - 1.5)], .014, white)]


rain = [sphere((x, 5.2, z), (.10, .10, .17), shiny("4fa8ff"), 16) for x, z in ((-3.1, 5.4), (-2.6, 4.9), (-2.1, 5.5), (1.35, 5.9), (3.45, 5.3), (3.2, 6.0))]
tower = [cube((2.4, 7, 2.4), (1.25, 1.25, 4.8), shiny("ffd99a"), .22), cube((2.4, 7, 5.2), (1.55, 1.55, 1.5), shiny("ffd99a"), .25), cone((2.4, 7, 6.7), 1.1, .05, 1.7, shiny("4a6bd8"), 48), cyl((2.4, 6.2, 5.2), .56, .12, white, (PI / 2, 0, 0), .05), cube((2.4, 6.1, 5.36), (.07, .05, .42), dark, .02), cube((2.53, 6.1, 5.2), (.32, .05, .07), dark, .02)]
bus = [cube((-2.6, 6, 1.35), (2.6, 1.2, 1.9), shiny("f03a3a"), .3), *[cube((-3.4 + .75 * k, 5.38, z), (.55, .08, .45), shiny("bfe4ff"), .08) for k in range(3) for z in (1.05, 1.85)], *[cyl((-2.6 + s * .8, 5.4, .38), .36, .3, dark, (PI / 2, 0, 0), .1) for s in (-1, 1)]]
place = {"gb": group(*room("9fc4ee", "b9d6a8"), *puff(-2.6, 6, 6.2, 1.0, "e6ecf6"), *puff(2.3, 5.6, 7.6, .9, "e6ecf6"), *rain, *tower, *bus)}
pyr = [cone((x, y, h / 2), h * .72, .05, h, shiny(c, .18), 4, .3, (0, 0, PI / 4 + a)) for x, y, h, c, a in ((-2.2, 8, 4.6, "ffc04a", .1), (2.5, 9, 5.8, "ffb038", -.1), (.4, 10, 3.6, "ffcf6a", .05))]
cact = [q for x, y, h in ((3.4, 4.6, 2.0), (-3.5, 4.6, 1.5)) for q in (sphere((x, y, h / 2), (.34, .34, h / 2 + .1), shiny("5fcf7a"), 32), sphere((x - .48, y, h * .55), (.17, .17, .36), shiny("5fcf7a"), 24), sphere((x + .48, y, h * .68), (.17, .17, .36), shiny("5fcf7a"), 24), sphere((x, y - .1, h + .12), .15, shiny("ff7fc0"), 16))]
place["eg"] = group(*room("ffd9a0", "ffdf9a"), *pyr, *cact, *puff(-2.4, 9, 8.0, .8))
taj = [cube((0, 8.5, 1.7), (3.6, 2, 3.4), white, .25), sphere((0, 8.5, 4.3), (1.25, 1.25, 1.3), white, 64), cone((0, 8.5, 5.85), .28, .02, .8, gold, 24, .02), sphere((0, 7.4, 1.4), (.6, .2, 1.3), shiny("ffb27a"), 40)]
taj += [q for x in (-1.25, 1.25) for q in (sphere((x, 8, 3.75), (.45, .45, .5), white, 32), sphere((x, 7.45, 1.3), (.32, .14, .8), shiny("ffb27a"), 32))] + [q for x in (-2.9, 2.9) for q in (cyl((x, 7.6, 2.4), .3, 4.8, white, bev=.1), sphere((x, 7.6, 5.0), (.42, .42, .48), white, 32))]
place["in"] = group(*room("ffb3c9", "b8e6a0"), *taj, *[sphere((x, 4.6, .3), (.32, .32, .3), shiny(c), 24) for x, c in ((-3.4, "ff9a3a"), (-2.7, "ffd23a"), (3.4, "ff9a3a"), (2.7, "ffd23a"))])
mts = [q for x, y, h in ((-1.5, 9.4, 6.0), (2.5, 9.8, 4.6)) for q in (cone((x, y, h / 2), h * .72, .12, h, shiny("7f8fe0", .2), 64, .1), sphere((x, y - .05, h * .86), (h * .20, h * .20, h * .17), white, 48), *[sphere((x + h * .17 * math.cos(a), y + h * .17 * math.sin(a), h * .76 - .08 * (j % 2)), h * .075, white, 24) for j, a in enumerate(2 * PI * k / 9 for k in range(9))])]
fruit = [q for x, y in ((-3.3, 4.6), (3.4, 4.8)) for q in (cyl((x, y, .9), .16, 1.8, shiny("a8703a"), bev=.05), *[sphere((x + a, y, 2.2 + b), .62, shiny("6fcf6a"), 32) for a, b in ((-.5, 0), (.5, 0), (0, .55))], *[sphere((x + a, y - .58, 2.2 + b), .15, shiny("ffa03a"), 20) for a, b in ((-.6, .1), (.1, .55), (.55, -.1), (-.05, -.15))])]
place["am"] = group(*room("ffc7a8", "c4e8a4"), *mts, *fruit, *puff(2.6, 8, 7.8, .7))
cs = ["ff4f7a", "4fb6ff", "ffd23a", "7be08a", "a47bff", "ffffff"]
fl = []
for k, (x, y, z, r) in enumerate(((-3.0, 3.5, 7.0, .62), (-2.5, 4.2, 5.7, .6), (-3.3, 3.0, 4.4, .56), (-3.0, 2.6, 3.1, .5), (3.0, 3.5, 7.1, .62), (2.55, 4.2, 5.8, .58), (3.3, 3.0, 4.5, .55), (3.05, 2.6, 3.2, .5), (-1.7, 5, 8.0, .6), (1.7, 5, 8.0, .6))):
    fl.append(group(*flyer(0, 0, 0, r, cs[k % 5]), loc=(x, y, z)))
place["party"] = group(*room("ff9cc4", "ffb0d0"), *fl)
num = [group(words(ch, 2.7, gold, (0, 0, 0), .10, .20, res=10)) for ch in "2027"]

# ---------------------------------------------------------------- the balloon of each round and what is inside
BCOL = ["ffd23a", "4fb6ff", "ff4f7a", "a47bff"]
SIZE = [.95, .95, .95, .40]
full = [group(sphere((0, 0, 0), (1, 1, 1.15), shiny(c, .08), 64), cone((0, 0, -1.2), .13, .02, .2, shiny(c, .08), 20, .02), words("?", 1.25, white, (0, -1.02, 0), .02, .03)) for c in BCOL]
string = tube([(0, 0, 0), (0, 0, 0), (.08, 0, -.5), (-.08, 0, -1), (0, 0, -1.6), (0, 0, -1.6)], .018, white)
lines = group(string)
scraps = [[group(sphere((0, 0, 0), (.20, .05, .13), shiny(c, .1), 12)) for _ in range(12)] for c in BCOL]
VEL = [(rng.uniform(-1, 1), rng.uniform(-.9, .3), rng.uniform(-.4, 1.2), rng.uniform(2, 9)) for _ in range(150)]
conf = [cube((0, 0, 0), (.15, .012, .09), mat(cs[k % 6], .3, .3, .3), 0) for k in range(150)]

rays = []
for k in range(11):
    a = 2 * PI * k / 11
    rays.append(sphere((1.32 * math.sin(a), .1, 1.32 * math.cos(a)), (.15, .15, .30), shiny("ff9a2e"), 28, (0, a, 0)))
glassb = shiny("15121c", .05)
sun = group(sphere((0, 0, 0), (.98, .8, .98), shiny("ffd02e", .1), 72), *rays, *[sphere((s * .34, -.74, .2), (.31, .10, .24), glassb, 32) for s in (-1, 1)], tube([(-.2, -.82, .26), (-.2, -.82, .26), (0, -.84, .29), (.2, -.82, .26), (.2, -.82, .26)], .045, glassb),
            tube([(-.36, -.74, -.26), (-.36, -.74, -.26), (0, -.80, -.50), (.36, -.74, -.26), (.36, -.74, -.26)], .05, shiny("7a3a10")), *[sphere((s * .62, -.62, -.12), (.14, .06, .10), shiny("ff8a5a"), 20) for s in (-1, 1)])
orange = shiny("ff9a2e")
pen = group(sphere((0, 0, 0), (.80, .72, 1.05), shiny("28304a", .1), 64), sphere((0, -.18, -.12), (.62, .62, .82), white, 48), *eye(-.23, -.66, .42, .19, .1), *eye(.23, -.66, .42, .19, .1), cone((0, -.92, .20), .15, .02, .34, orange, 24, .02, (PI / 2, 0, 0)),
            *[sphere((s * .84, -.05, -.05), (.17, .28, .55), shiny("28304a", .1), 32, (0, -s * .45, 0)) for s in (-1, 1)], *[sphere((s * .34, -.35, -1.02), (.27, .40, .12), orange, 28) for s in (-1, 1)],
            tube([(.70 * math.cos(a), .64 * math.sin(a), .02) for a in (2 * PI * k / 12 for k in range(12))], .13, shiny("ff4f7a"), True), sphere((.38, -.68, -.28), (.13, .10, .32), shiny("ff4f7a"), 24))
drops = [group(sphere((0, 0, 0), (.08, .07, .13), shiny("6cc8ff"), 16)) for _ in range(6)]
star = [(.34 * math.sin(k * PI / 5) * (1 if k % 2 == 0 else .45), .34 * math.cos(k * PI / 5) * (1 if k % 2 == 0 else .45)) for k in range(10)]
cup = group(sphere((0, 0, .35), (.82, .82, .92), gold, 64), cyl((0, 0, .95), .88, .22, gold, bev=.1), cone((0, 0, -.62), .34, .2, .6, gold, 40, .05), cyl((0, 0, -.98), .62, .24, gold, bev=.1), cube((0, 0, -1.2), (1.3, 1.1, .28), shiny("a47bff"), .1),
            *[tube([(s * .72, 0, .85), (s * .72, 0, .85), (s * 1.25, 0, .85), (s * 1.3, 0, .30), (s * .7, 0, -.05), (s * .7, 0, -.05)], .11, gold) for s in (-1, 1)], K.poly(star, .05, shiny("ff4f7a"), (0, -.84, .40), bev=.05))
gift = [sun, pen, cup]

world("fff0f6", .55)
area((-5, -6, 9), (0, 0, 2), 2.6, 1350, "fff4e6")
area((6, -4, 6), (0, 0, 2), 3.2, 520, "dbe6ff")
area((0, -8, 3), (0, 0, 2), 3, 120)
area((0, 3, 12), (0, 11, 5), 7, 420)
K.solid()
GX, GY = -1.05, -.2


def quiet():
    for e in (*place.values(), *[b.root for b in ball.values()], *num, *full, lines, *[q for s in scraps for q in s], *gift, *drops):
        show(e, False)
    for o in conf:
        o.hide_render = True


def party(u, t=None):
    """Everyone jumps under the golden numbers. u = the loop, 0 to 1."""
    show(place["party"], True)
    for k, e in enumerate(fl):
        e.rotation_euler = 0, .05 * math.sin(2 * PI * (u + k * .23)), 0
    for k, e in enumerate(num):
        show(e, True)
        z = 1 if t is None else back((t - .10 * k) / .35)
        e.scale = (max(.01, z),) * 3
        e.location, e.rotation_euler = ((-2.02, -.68, .68, 2.02)[k], 2.4, 4.75 + .10 * math.sin(2 * PI * (u + k * .25))), (0, .08 * (-1) ** k + .05 * math.sin(2 * PI * (u + k * .2)), 0)
    for j, cc in enumerate(WHO):
        b = ball[cc]
        show(b.root, True)
        a = 2 * PI * (u + j / 4)
        h = .42 * abs(math.sin(a))
        b.pose((-1.62, -.56, .56, 1.62)[j], (0, -.95, -.95, 0)[j], h, .60, (.4 * math.sin(a), .35), wide=.3, talk=abs(math.sin(a)), sq=.10 * max(0, 1 - h * 9), arms=.4 + .6 * abs(math.sin(a)), lean=.08 * math.sin(a), step=a, turn=-.08 * (j - 1.5))
    for k, o in enumerate(conf[:112]):                              # columns of confetti: each piece falls into the place of the next one
        c = k // 8
        o.hide_render = False
        o.location = -3.1 + 6.2 * ((c * .618) % 1), -1.6 + 3.8 * ((c * .377) % 1), .3 + (k % 8 + 1 - u + (c * .31) % 1) * 1.0
        o.rotation_euler = c + 2 * PI * u, c * 2.1, c * .7


def burst(k, v, x, y, z):
    """Scraps and confetti fly away from a popped balloon."""
    for j, q in enumerate((*scraps[k], *conf[:60 if k < 3 else 0])):
        a, b, c, w = VEL[j]
        g = 1 - math.exp(-3.2 * v)
        px, py, pz = x + a * 2.6 * g, y + b * 2.2 * g - .3, z + c * 2.3 * g - 3.2 * v * v
        if pz < .05:
            continue
        if j < 12:
            show(q, True)
        else:
            q.hide_render = False
        q.location, q.rotation_euler = (px, py, pz), (w * v, w * v * 1.3, w)


def pose(f):
    quiet()
    if f >= STORY:
        aim((0, -12.4, 3.5), (0, .4, 3.1), 48, 2.8, (0, -.7, .8))
        return party((f - STORY) / LOOP)
    t = f / FPS
    if t < T0 - 1e-6:                                               # the balloons and those who will pop them
        show(place["party"], True)
        aim((0, -12.4 + .6 * ease(t / T0), 3.5), (0, .4, 3.0), 48, 2.8, (0, -.7, .8))
        for j, cc in enumerate(WHO):
            x = (-1.62, -.56, .56, 1.62)[j]
            b = ball[cc]
            show(b.root, True)
            a = t * 6.2 + j * 1.2
            h = .34 * abs(math.sin(a))
            u = (t + .12 - .22 * j) / .3
            b.pose(x, (0, -.95, -.95, 0)[j], h + (6.5 * (1 - max(0, u)) ** 2 if u < 1 and f else 0), .60, (.3 * math.sin(a), .8), wide=.4, talk=abs(math.sin(a)), sq=.10 * max(0, 1 - h * 9), arms=.4 + .6 * abs(math.sin(a)), step=a, turn=-.08 * (j - 1.5))
            e = full[j]
            show(e, True)
            r = .56 if j < 3 else .27
            e.scale = (r * max(.01, back((t - .1 - .12 * j) / .4) if f else 1),) * 3
            e.location, e.rotation_euler = ((-1.85, -.62, .62, 1.72)[j], .8, 4.35 + .12 * math.sin(t * 2.6 + j * 1.7) + .3 * (j in (1, 2))), (0, .10 * math.sin(t * 2 + j), 0)
        return
    k = max(j for j, q in enumerate(R) if q[0] <= t + 1e-6)
    a, bang, react, end = R[k]
    v, o, w = t - a, t - bang, t - react
    if k == 3 and o >= 0:
        aim((0, -12.4, 3.5), (0, .4, 3.1), 48, 2.8, (0, -.7, .8))
        party(((t - RUN) % 1 + 1) % 1, o)
        burst(3, o, GX, GY, 2.6)
        return
    cc = WHO[k]
    show(place[cc], True)
    kick = .10 * math.exp(-9 * o) * math.sin(o * 60) if o >= 0 else 0      # the camera shakes at the bang
    aim((.05 + kick, -12.2 + .35 * ease(v / 4), 3.3 + kick * .6), (.05, .2, 2.85), 48, 2.8, (.6, -.6, 1.2))
    W = ball[cc]
    show(W.root, True)
    r = SIZE[k]
    bx, bz = GX, 2.75 + .10 * math.sin(t * 3) - (.2 if k == 3 else 0)
    if o < 0:
        e = full[k]
        show(e, True)
        swell = ease((o + .5) / .5)
        q = r * back(v / .35) * (1 + .26 * swell) + .02 * swell * math.sin(t * 60)
        e.scale = (max(.01, q),) * 3
        e.location, e.rotation_euler = (bx, GY, bz), (0, .08 * math.sin(t * 2.3), 0)
        show(lines, True)
        lines.location, lines.scale = (bx, GY, bz - r * 1.3), (1, 1, 1 if k < 3 else 1.1)
        h = .22 * abs(math.sin(t * 7))
        W.pose(1.15 - .12 * swell, -.35, h * (1 - swell), .98, (-.85, .5), wide=.4 + .6 * swell, talk=.5, sq=.1 * max(0, 1 - h * 9) + .06 * swell, arms=.5 + .3 * math.sin(t * 7) if swell < .1 else -.3, step=t * 7, turn=-.2, blink=1 if .5 < v < .62 else 0)
        return
    burst(k, o, bx, GY, 2.75)
    g = gift[k]
    show(g, True)
    z = back(o / .3)
    g.scale = (max(.01, z * (1.0, 1.05, 1.05)[k]),) * 3
    fall = max(0, o - .15)
    if k == 0:                                                      # the sun stays up
        g.location, g.rotation_euler = (GX - .02, GY, 2.75 + .10 * math.sin(o * 4)), (0, .12 * math.sin(o * 3), 0)
    else:
        z0 = (1.2, 1.42)[k - 1]
        zz = max(z0, 2.75 - 6 * fall * fall)
        n = max(0, fall - math.sqrt((2.75 - z0) / 6))
        zz += .35 * abs(math.sin(n * 6)) * math.exp(-2.5 * n)
        g.location, g.rotation_euler = (GX, GY, zz), (0, (.10 * math.sin(o * 8) if k == 1 else .04 * math.sin(o * 5)), .15)
    if w < 0:
        W.pose(1.15, -.35, .3 * math.sin(PI * min(1, o / .4)), .98, (-.9, .3), wide=1, talk=.9, arms=1, step=o * 3, turn=-.15)
    elif k == 0:                                                    # has never seen the sun
        W.pose(1.15 + .08 * math.sin(w * 40) * (w < .4), -.35, 0, .98, (-.9, .55), wide=1, talk=.5 + .5 * abs(math.sin(w * 10)), sq=.06, arms=.75, step=w * 5, turn=-.2, sad=1)
    elif k == 1:                                                    # runs around
        W.pose(1.15 + .12 * math.sin(w * 9), -.35, .10 * abs(math.sin(w * 12)), .98, (-.9, -.1 + .3 * math.sin(w * 9)), wide=.6, talk=abs(math.sin(w * 11)), arms=.9 * abs(math.sin(w * 9)), step=w * 14, turn=-.15, sad=1)
    else:                                                           # the champion
        h = .55 * abs(math.sin(w * 7))
        W.pose(1.15, -.35, h, .98, (-.4, .5), wide=.4, talk=1, sq=.12 * max(0, 1 - h * 9), arms=1, lean=.10 * math.sin(w * 7), step=w * 7)
    if k == 1 and o > .9:                                            # the poor penguin is hot
        for j, q in enumerate(drops):
            u = (o * 1.2 + j / 6) % 1
            show(q, True)
            q.location, q.scale = (GX + (-1, 1)[j % 2] * (.55 + .3 * ((j * .37) % 1)), -1.1, 2.5 - 1.7 * u * u), (min(1, (1 - u) * 5) + .01,) * 3


def cover():
    pose(round((R[1][0] + .8) * FPS))


K.render(OUT, WIDTH, SAMPLES, FPS, exposure=.05)
if WHICH == "cover":
    cover()
    K.shoot(OUT, "cover.jpg")
else:
    for f in K.frames(WHICH, STORY + LOOP):
        pose(f)
        K.shoot(OUT, f"{f:05d}.jpg")
