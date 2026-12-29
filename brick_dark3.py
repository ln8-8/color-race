"""Pause the light 3: a kitchen made of toy bricks at three in the morning, the picture only (brick_dark3_finish.py adds words and sound).
  python brick_dark3.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70" or "cover"
In the dark there are only the eyes and the kitchen clock. After the story come 30 pictures of the ending, which loop."""
import json
import math
import os
import random
import sys

import bpy

import style_kit as K
from style_kit import PI, aim, area, cube, cyl, mat, put, sc, sphere, tube, words, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, LOOP = 30, 30
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "brick_dark3.json")))
OFF, R, RUN = T["off"], T["rounds"], T["run"]
STORY = round(RUN * FPS)
CROWD = ["it", "us", "ca", "mx", "kr"]
HERO = [("it", .0, .1, 1.72, .95), ("us", .12, -.35, 2.12, .84), ("ca", .28, -.1, .52, .98)]     # x, y, height of the feet, half the width
LEAN = (0, .17, 0)
rng = random.Random(7)
glows = []                                                          # (emission input, brightness in the light, in the dark)


def plastic(col):
    return mat(col, .16, .8, sss=.03)


def neon(col, on=2.6, off=.0):
    m = mat(col, .3, emit=on)
    glows.append((next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Emission Strength"], on, off))
    return m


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


def ring(r, m, w=.045, loc=(0, 0, 0), n=16):
    return tube([(loc[0] + r * math.cos(a), loc[1], loc[2] + r * math.sin(a)) for a in (2 * PI * k / n for k in range(n))], w, m, True)


RED, ORANGE, YELLOW, GREEN, BLUE = (plastic(c) for c in ("e8202c", "ff7a1a", "ffc917", "22a84a", "1668e0"))
SKY, WHITE, GREY, BROWN, MINT = (plastic(c) for c in ("6fc7f2", "f4f2ec", "9aa3ad", "8a4a22", "8fe0c4"))
dark = plastic("17161c")
clockm, lamp = neon("35ff8a", 2.0, 1.3), neon("fff3cf", 1.6)
eyew = neon("f6f7ff", .10, .95)
pup = mat("060509", .15, 1)
mouthm, tong = mat("4a0f1a", .4), mat("ff5a78", .4)
_mesh = {}


def copy(key, make, loc):
    """One mesh, many places: thousands of studs cost almost nothing."""
    if key not in _mesh:
        o = make()
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        _mesh[key] = me
        bpy.data.objects.remove(o)
    o = bpy.data.objects.new("b", _mesh[key])
    sc.collection.objects.link(o)
    o.location = loc
    return o


def stud(x, y, z, m, u=.5):
    return copy(("stud", m.name, u), lambda: cyl((0, 0, 0), .3 * u, .2 * u, m, bev=.03 * u, v=28), (x, y, z + .1 * u))


def brick(x, y, z, nx, ny, h, m, u=.5, studs=True):
    """A brick of nx * ny studs: x and y are its middle, z its bottom."""
    p = [copy(("brick", m.name, nx, ny, h, u), lambda: cube((0, 0, 0), (nx * u - .015, ny * u - .015, h - .012), m, .025), (x, y, z + h / 2))]
    if studs:
        p += [stud(x + (i - nx / 2 + .5) * u, y + (j - ny / 2 + .5) * u, z + h, m, u) for i in range(nx) for j in range(ny)]
    return p


class Head:
    """A country as one big brick: the flag in front, four studs on top."""

    def __init__(self, cc, col):
        self.root = empty()
        f = mat(None, .16, .8, flag=cc, fs=.5, emit=.10)
        self.body = group(cube((0, 0, 0), (2.0, 1.6, 1.72), f, .13), *[cyl((x, y, .93), .27, .2, col, bev=.04) for x in (-.5, .5) for y in (-.4, .4)])
        self.body.parent = self.root
        self.eye, self.pupil, self.hand, self.foot, self.brow = [], [], [], [], []
        for s in (-1, 1):
            e = empty((s * .38, -.83, .16), self.root)
            cyl((0, 0, 0), .32, .12, eyew, (PI / 2, 0, 0), .03).parent = e
            p = empty((0, -.07, 0), e)
            cyl((0, 0, 0), .17, .06, pup, (PI / 2, 0, 0), .015).parent = p
            sphere((-.06, -.035, .07), (.05, .02, .05), eyew, 12).parent = p
            b = group(cube((0, 0, 0), (.46, .10, .11), dark, .03))
            b.parent = self.root
            h = group(cube((0, 0, 0), (.40, .40, .40), col, .06), cyl((0, 0, .24), .13, .1, col))
            h.parent = self.root
            g = group(cube((0, -.1, 0), (.62, .85, .30), dark, .05), cyl((0, -.36, .18), .14, .09, dark))
            g.parent = self.root
            for lst, o in ((self.eye, e), (self.pupil, p), (self.hand, h), (self.foot, g), (self.brow, b)):
                lst.append(o)
        self.mouth = group(cube((0, 0, 0), (.62, .10, .34), mouthm, .05), cube((0, -.04, -.09), (.36, .06, .13), tong, .03))
        self.mouth.parent = self.root

    def show(self, eyes_only=False):
        show(self.root, not eyes_only)
        if eyes_only:
            for e in self.eye:
                show(e, True)

    def pose(self, x, y, z, r, look=(0, 0), wide=0.0, talk=.4, blink=0.0, sq=0.0, arms=0.0, lean=0.0, turn=0.0, step=0.0):
        e = self.root
        e.location = x, y, z + r * 1.06 * (1 - sq)
        e.scale = r * (1 + sq * .5), r * (1 + sq * .5), r * (1 - sq)
        e.rotation_euler = 0, lean, turn
        for k, s in enumerate((-1, 1)):
            q = 1 + .15 * wide
            self.eye[k].scale = q, 1, q * (1 - .92 * blink)
            self.pupil[k].location = look[0] * .13, -.07, look[1] * .13
            self.brow[k].location, self.brow[k].rotation_euler = (s * .38, -.84, .60 + .10 * wide), (0, s * (.07 - .07 * wide), 0)
            a = arms + .12 * math.sin(step + k)
            self.hand[k].location = s * 1.30 * math.cos(a * .8), -.35, 1.24 * math.sin(a * .8) - .12
            self.foot[k].location = s * .48, -.12, -.96 + .12 * max(0, math.sin(step + k * PI))
        self.mouth.location, self.mouth.scale = (0, -.82, -.47), (1, 1, .5 + .8 * talk)


ball = {cc: Head(cc, m) for cc, m in zip(CROWD, (GREEN, BLUE, WHITE, ORANGE, SKY))}

# ---------------------------------------------------------------- the kitchen
for i in range(-9, 10):                                             # the floor: big plates, two colours
    for j in range(-6, 9):
        brick(i, j, -.2, 2, 2, .2, WHITE if (i + j) % 2 else SKY)
for r in range(26):                                                 # the wall
    for i in range(-6, 7):
        brick(i + (.5 if r % 2 else 0), 6.2, r * .5, 2, 1, .5, MINT if r > 8 else YELLOW, studs=False)
for i in range(-4, 5):                                              # cupboards and the worktop
    x = i * 1.5
    brick(x, 5.0, 0, 3, 3, 1.9, RED if i % 2 else ORANGE, studs=False)
    cube((x, 4.21, 1.0), (1.2, .08, 1.45), WHITE, .04)
    cyl((x + .4, 4.12, 1.0), .09, .16, YELLOW, (PI / 2, 0, 0))
    brick(x, 4.95, 1.9, 3, 4, .2, GREY)
brick(-2.55, 4.7, 2.1, 2, 2, .8, BLUE), brick(-2.55, 4.7, 2.9, 2, 2, .25, SKY), tube([(-2.0, 4.6, 2.9), (-2.0, 4.6, 2.9), (-1.6, 4.6, 2.8), (-1.6, 4.6, 2.3), (-2.0, 4.6, 2.2), (-2.0, 4.6, 2.2)], .07, dark)
brick(2.4, 4.7, 2.1, 3, 2, .9, RED), brick(2.4, 4.7, 3.0, 2, 1, .35, BROWN, studs=False)       # the toaster
for i, m in enumerate((GREEN, YELLOW, RED)):                          # jars
    brick(-.9 + .75 * i, 4.9, 2.1, 1, 1, .55, m), brick(-.9 + .75 * i, 4.9, 2.65, 1, 1, .12, WHITE)
for x, m in ((-2.75, RED), (-2.05, YELLOW), (2.2, GREEN), (2.9, BLUE)):                         # pans on the wall
    cyl((x, 5.85, 4.45), .33, .16, m, (PI / 2, 0, 0)), cube((x, 5.85, 4.98), (.10, .12, .55), dark, .03)
brick(-2.45, 5.8, 5.32, 4, 1, .16, BROWN), brick(2.5, 5.8, 5.32, 4, 1, .16, BROWN)
cube((0, 5.8, 5.0), (2.5, .3, 1.15), dark, .06)
words("03:00", .85, clockm, (0, 5.62, 5.0), .02, .01)
brick(0, 5.8, 5.6, 5, 1, .16, RED)

# ---------------------------------------------------------------- round 1: Italy has a bath in the spaghetti pot
p = brick(0, .1, 0, 8, 5, .5, GREY)
for k in range(12):                                                 # brick flames
    a = 2 * PI * k / 12
    h = (.35, .55, .45)[k % 3]
    p += brick(1.25 * math.cos(a), .1 + 1.0 * math.sin(a), .5, 1, 1, h, (ORANGE, YELLOW, RED)[k % 3], .36)
p += [cyl((0, .1, 1.5), 1.62, 1.1, RED, bev=.06, v=72), cyl((0, .1, 2.08), 1.70, .16, WHITE, bev=.05, v=72)]
p += [tube([(s * 1.6, .0, 1.8), (s * 1.6, .0, 1.8), (s * 2.1, -.05, 1.85), (s * 2.1, -.05, 1.45), (s * 1.6, .0, 1.4), (s * 1.6, .0, 1.4)], .11, dark) for s in (-1, 1)]
p += [cyl((-.9 + .6 * i, .1 - math.sqrt(1.62 ** 2 - (-.9 + .6 * i) ** 2) - .02, 1.45), .16, .14, WHITE, (PI / 2, 0, math.asin((-.9 + .6 * i) / 1.62))) for i in range(4)]
pasta = plastic("ffd65c")
for k in range(70):
    a, q = rng.uniform(0, 2 * PI), rng.uniform(.95, 1.5)
    b = a + rng.uniform(.5, 1.2)
    z = 2.12 + rng.uniform(0, .18)
    p.append(tube([(q * math.cos(a), .1 + q * math.sin(a), z)] * 2 + [(q * math.cos((a + b) / 2) * .9, .1 + q * math.sin((a + b) / 2) * .9, z + .12)] + [(q * math.cos(b), .1 + q * math.sin(b), z)] * 2, .055, pasta))
for x in (-1.15, -.72, .55, .98, 1.3):                               # some hangs over the rim
    y = .1 - math.sqrt(max(.1, 1.74 ** 2 - x * x))
    p.append(tube([(x * .9, y + .5, 2.2)] * 2 + [(x, y - .02, 2.3), (x + .05, y - .1, 1.9)] + [(x - .04, y - .06, 1.9 - rng.uniform(.3, .75))] * 2, .055, pasta))
p += [sphere((x, y, 2.36), .27, BROWN, 28) for x, y in ((-1.2, -.55), (1.22, -.5), (-1.2, .7), (1.2, .8))]
for k in range(9):                                                  # spaghetti hair
    a = 2 * PI * k / 9
    p.append(tube([(.05, 0, 3.92)] * 2 + [(.45 * math.cos(a), .45 * math.sin(a), 3.98), (.85 * math.cos(a), .80 * math.sin(a) - .05, 3.80)] + [(1.0 * math.cos(a), .92 * math.sin(a) - .05, 3.45)] * 2, .055, pasta))
p.append(sphere((.05, -.05, 4.12), .25, BROWN, 28))
p += [cyl((-1.36, -.42, 4.0), .06, 1.5, GREY), cube((-1.36, -.42, 4.75), (.48, .10, .12), GREY, .03)] + [cube((-1.36 + d, -.42, 5.0), (.08, .09, .5), GREY, .03) for d in (-.2, 0, .2)]
pot = group(*p)

# ---------------------------------------------------------------- round 2: the USA surfs on a slice of pizza
p, cheese = [], plastic("ffb81c")
for k in range(7):                                                  # the slice points to the left
    x, n = -1.5 + .5 * k, 1 + k
    p += brick(x, 0, 0, 1, n, .16, BROWN, .5, False) + brick(x, 0, .16, 1, n, .12, cheese if k < 6 else BROWN, .5, k not in (3, 4))
p += brick(1.95, 0, 0, 1, 7, .5, BROWN)
p += [cyl((x, y, .36), .30, .12, RED, bev=.03) for x, y in ((-.3, -.05), (.75, -.95), (1.2, .7), (1.3, -.25))]
for x, y, h in ((-1.05, -.5, .5), (-.05, -1.0, .8), (.45, -1.25, .45), (.95, -1.5, .7), (-1.5, -.24, .35)):      # melting cheese
    p.append(cube((x, y, .22 - h / 2), (.24, .08, h), cheese, .04))
pizza = group(*p)
p, sauce, foam = [], plastic("d3202a"), plastic("ff8a7a")
for i in range(-6, 7):                                              # a wave of tomato sauce
    for j, y in enumerate((-.6, 0, .6, 1.2)):
        n = max(1, round(1.6 + .9 * j + 1.5 * max(0, (i + 1) / 6) ** 2 * (1 + .5 * j) + .7 * math.sin(i * 1.3 + j)))
        for q in range(n):
            p += brick(i * .5, y, q * .4, 1, 1, .4, foam if q == n - 1 and i % 3 == 0 else sauce, studs=q == n - 1)
p += [sphere((x, y, z), s, sauce, 24) for x, y, z, s in ((-2.0, -.6, 2.0, .13), (-1.65, -.6, 2.5, .09), (2.2, -.4, 4.6, .14), (1.8, -.4, 5.0, .09))]
wave = group(*p)

# ---------------------------------------------------------------- round 3: Canada lives in the fridge
fx, fw = .28, 3.1
p = [cube((fx, 1.05, 2.75), (fw, .2, 5.1), WHITE, .04), cube((fx, .1, .28), (fw, 2.1, .46), SKY, .05), cube((fx, .1, 5.2), (fw, 2.1, .3), SKY, .05), cube((fx, .92, 2.8), (2.4, .06, 4.2), lamp, .02)]
p += [cube((fx + s * (fw / 2 - .1), .1, 2.75), (.2, 2.1, 5.1), SKY, .05) for s in (-1, 1)] + brick(fx, .1, 5.35, 6, 4, .16, SKY)
p += [cube((fx, .15, 3.42), (fw - .4, 1.7, .10), GREY, .02)]
p += brick(fx - 1.0, -.1, 3.47, 1, 1, 1.0, WHITE) + [cube((fx - 1.0, -.37, 3.95), (.4, .04, .4), BLUE, .02)]                  # milk
p += brick(fx - .3, -.05, 3.47, 2, 1, .4, YELLOW) + brick(fx - .3, -.05, 3.87, 1, 1, .25, YELLOW)                             # cheese
p += [sphere((fx + .42, -.1, 3.72), .25, RED, 28), cyl((fx + .42, -.1, 4.02), .03, .2, BROWN), sphere((fx + .98, -.1, 3.72), .25, GREEN, 28), cyl((fx + .98, -.1, 4.02), .03, .2, BROWN)]
door = group(cube((-.75, 0, 2.35), (1.5, .2, 5.0), SKY, .05), cube((-.75, -.14, 2.35), (1.25, .1, 4.6), WHITE, .03), *[cube((-.75, -.32, z), (1.2, .4, .22), GREY, .03) for z in (.9, 2.5)],
             *[o for x, z, m in ((-1.05, 1.0, GREEN), (-.55, 1.0, ORANGE), (-.95, 2.6, RED), (-.45, 2.6, YELLOW)) for o in brick(x, -.32, z, 1, 1, .7, m, .36) + brick(x, -.32, z + .78, 1, 1, .15, WHITE, .3)])
door.location, door.rotation_euler = (fx - fw / 2, -.95, .4), (0, 0, .55)
p.append(door)
p += [cube((fx + s * 1.15, -1.2, .56), (.42, .42, .42), mat("bfeaff", .05, 1, trans=.6), .07, (0, 0, .3 * s)) for s in (-1, 1)]        # ice
hat = plastic("e8202c")                                              # a warm hat
p += [cube((fx, -.1, 2.52), (2.02, 1.68, .34), WHITE, .08), cube((fx, -.1, 2.84), (1.66, 1.4, .4), hat, .1), sphere((fx, -.1, 3.16), .20, WHITE, 28)]
fridge = group(*p)
props = [pot, pizza, wave, fridge]

# ---------------------------------------------------------------- light
world("bcd8ff", .45)
bgw = next(x for x in sc.world.node_tree.nodes if x.type == "BACKGROUND").inputs[1]
area((-4.5, -7, 8.5), (0, 0, 1.6), 3, 1250, "fff1dc")
area((5.5, -6, 5), (0, 0, 1.6), 3, 520, "dcebff")
area((0, 1, 9.5), (0, 6, 3.5), 4, 420, "fff0d8")
DAY = {o: o.data.energy for o in sc.objects if o.type == "LIGHT"}
area((-2.5, 4.0, 8), (0, 0, 0), 3, 40, "6a7cff")
moon = sc.objects[-1] if sc.objects[-1].type == "LIGHT" else [o for o in sc.objects if o.type == "LIGHT" and o not in DAY][0]
K.solid()


def switch(on, t):
    for o, e in DAY.items():
        o.data.energy = e if on else 0
    moon.data.energy = 0 if on else 40
    bgw.default_value = .45 if on else .035
    flick = 1 if math.sin(t * 9) + math.sin(t * 23.7) > -1.55 else .25      # the old clock flickers
    for q, a, b in glows:
        q.default_value = a if on else b * (flick if b < .9 else 1)


def quiet():
    for e in (*props, *[b.root for b in ball.values()]):
        show(e, False)


def crowd(t, night=False, u=None, wide=0.0):
    for j, cc in enumerate(CROWD):
        b = ball[cc]
        b.show(night)
        a = 2 * PI * (u + j / 5) if u is not None else t * 6.2 + j * 1.2
        h = 0 if night else .34 * abs(math.sin(a))
        look = (.9 * math.sin(t * 3.4 + j * .5), .1) if night else (.5 * math.sin(a), .2)
        v = t - OFF
        b.pose((-1.80, -.95, 0, .95, 1.80)[j], (0, -1.0, -.1, -1.0, 0)[j], h + .02, .46, look, wide=wide, talk=0 if night else abs(math.sin(a)), blink=1 if night and .5 + .13 * j < v < .62 + .13 * j else 0,
               sq=0 if night else .10 * max(0, 1 - h * 9), arms=.4 + .6 * abs(math.sin(a)), step=a, turn=-.08 * (j - 2), lean=0 if night else .07 * math.sin(a))


def hero_eyes(t, k):
    a, on, off, _ = R[k]
    cc, x, y, z, r = HERO[k]
    b = ball[cc]
    b.show(True)
    lean = LEAN[k]
    if t < on:
        v = t - a
        look = (.9 * math.sin(v * 2.6 + k), .1) if on - t > .45 else (0, 0)
        dz = (0, .05 * abs(math.sin(v * 5)), .12 * math.sin(v * 7) if on - t > .3 else 0)[k]
        b.pose(x, y, z + dz, r, look, blink=1 if .9 < v < 1.0 else 0, lean=lean)
    else:
        v = t - off
        b.pose(x, y, z, r, (.95 * math.sin(v * 9) if v > .4 else 0, 0), wide=1, blink=1 if .32 < v < .42 else 0, lean=lean)


def caught(t, k):
    v = t - R[k][1]
    cc, x, y, z, r = HERO[k]
    b = ball[cc]
    b.show()
    if k == 0:
        show(pot, True)
        b.pose(x, y, z, r, (0, .1), wide=.4, talk=1, sq=.02 * math.sin(v * 30), arms=.75)
    elif k == 1:
        show(pizza, True)
        show(wave, True)
        b.pose(x, y, z, r, (-.7, .1), wide=.6, talk=1, arms=.45 + .1 * math.sin(v * 20), lean=LEAN[1])
        pizza.location, pizza.rotation_euler = (-.05, -.35, 1.72), (.30, LEAN[1], 0)
    else:
        show(fridge, True)
        b.pose(x, y, z, r, (0, 0), wide=1, talk=.7, sq=.012 * math.sin(v * 60), arms=.1)


def pose(f):
    quiet()
    if f >= STORY:
        switch(True, 0)
        aim((0, -12.4, 3.5), (0, .4, 3.0), 49, 2.8, (0, -.7, .6))
        return crowd(0, u=(f - STORY) / LOOP)
    t = f / FPS
    k = max([j for j, q in enumerate(R) if q[0] <= t + 1e-6], default=-1)
    aim((.05 * math.sin(t), -12.4 + (.5 * t / OFF if t < OFF else .5) * (k < 0), 3.5), (0, .4, 3.0), 49, 2.8, (0, -.6, 1.5))
    if k < 0:
        lit = t < OFF
        switch(lit, t)
        crowd(t, not lit, wide=1 if 0 <= t - OFF < .4 else 0)
    else:
        lit = R[k][1] - 1e-6 <= t < R[k][2] - 1e-6
        switch(lit, t)
        (caught if lit else hero_eyes)(t, k)


def cover():
    quiet()
    switch(False, 0)
    aim((0, -12.4, 3.5), (0, .4, 3.0), 49, 2.8, (0, -.6, 1.5))
    for cc, x, r, look in (("it", -1.15, .92, .7), ("ca", 1.1, 1.02, -.7)):
        ball[cc].show(True)
        ball[cc].pose(x, -.3, .1, r, (look, 0), wide=1)


K.render(OUT, WIDTH, SAMPLES, FPS, exposure=-.12)
if WHICH == "cover":
    cover()
    K.shoot(OUT, "cover.jpg")
else:
    for f in K.frames(WHICH, STORY + LOOP):
        pose(f)
        K.shoot(OUT, f"{f:05d}.jpg")
