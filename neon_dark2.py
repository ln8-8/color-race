"""Pause the light 2: a neon arcade at night, the picture only (neon_dark2_finish.py adds words and sound).
  python neon_dark2.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70" or "cover"
In the dark there are only the eyes and a little neon. After the story come 30 pictures of the ending, which loop."""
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
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "neon_dark2.json")))
OFF, R, RUN = T["off"], T["rounds"], T["run"]
STORY = round(RUN * FPS)
CROWD = ["jp", "fr", "de", "br", "cz"]
HERO = [("jp", .62, .1, 1.42, .80), ("fr", 1.02, -.5, .05, 1.02), ("de", .42, -.2, 2.28, .80)]     # x, y, height of the feet, radius
rng = random.Random(7)
glows = []                                                          # (emission input, brightness in the light, in the dark)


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


PINK, CYAN, GOLD, LIME, VIO = neon("ff2fa8"), neon("22d8ff"), neon("ffc62a"), neon("5dff7a"), neon("9a5cff")
GRID = neon("7a3cff", 1.2)
dim_p, dim_c = neon("ff2fa8", 2.6, .55), neon("22d8ff", 2.6, .55)        # still a little light in the dark
dark, shiny = mat("15121f", .2, 1), mat("231a4a", .18, 1)
eyew = neon("eef0ff", .12, .95)
pup = mat("060509", .15, 1)
mouthm, tong = mat("4a0f1a", .4), mat("ff5a78", .4)


class Ball:
    def __init__(self, cc, col):
        self.root = empty()
        self.body = group(sphere((0, 0, 0), 1, mat(None, .12, 1, flag=cc, fs=.47, emit=.12), 80))
        self.body.parent = self.root
        self.eye, self.pupil, self.hand, self.foot = [], [], [], []
        for s in (-1, 1):
            e = empty((s * .31, -.86, .2), self.root)
            sphere((0, 0, 0), (.30, .17, .35), eyew, 40).parent = e
            p = empty((0, -.13, 0), e)
            sphere((0, 0, 0), (.155, .07, .18), pup, 28).parent = p
            sphere((-.05, -.06, .07), .045, eyew, 12).parent = p
            h = group(sphere((0, 0, 0), (.19, .19, .19), col, 28))
            h.parent = self.root
            f = group(sphere((0, -.12, 0), (.27, .36, .15), dark, 28), tube([(-.22, -.38, -.04), (-.22, -.38, -.04), (0, -.49, -.04), (.22, -.38, -.04), (.22, -.38, -.04)], .035, col))
            f.parent = self.root
            for lst, o in ((self.eye, e), (self.pupil, p), (self.hand, h), (self.foot, f)):
                lst.append(o)
        self.mouth = group(sphere((0, 0, 0), (.25, .09, .16), mouthm, 32), sphere((0, -.05, -.08), (.15, .05, .07), tong, 20))
        self.mouth.parent = self.root
        q = [(1.09 * math.cos(a), .05, 1.09 * math.sin(a)) for a in (PI * k / 12 for k in range(13))]
        self.phones = group(tube([q[0], *q, q[-1]], .06, dark), tube([(x * 1.06, -.03, z * 1.06) for x, _, z in [q[1], *q[1:-1], q[-2]]], .035, col),
                            *[cyl((s * 1.05, .02, .0), .34, .2, dark, (0, PI / 2, 0), .06) for s in (-1, 1)], *[ring_x(s * 1.16, .22, col) for s in (-1, 1)])
        self.phones.parent = self.root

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
            self.pupil[k].location = look[0] * .11, -.13, look[1] * .13
            a = arms + .12 * math.sin(step + k)
            self.hand[k].location = s * 1.24 * math.cos(a * .8), -.30, 1.24 * math.sin(a * .8) - .12
            self.foot[k].location = s * .42, -.18, -.98 + .12 * max(0, math.sin(step + k * PI))
        self.mouth.location, self.mouth.scale = (0, -.93, -.36), (1, 1, .55 + .8 * talk)


def ring_x(x, r, m, w=.04, n=12):
    return tube([(x, .02 + r * math.cos(a), r * math.sin(a)) for a in (2 * PI * k / n for k in range(n))], w, m, True)


ball = {cc: Ball(cc, m) for cc, m in zip(CROWD, (PINK, GOLD, CYAN, LIME, VIO))}

# ---------------------------------------------------------------- the arcade
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, 0))
put(bpy.context.object, mat("1b1440", .16, 1, bump=.02, scale=3), False)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6.6, 10), rotation=(PI / 2, 0, 0))
wall = mat("2e1874", .9)
b = next(x for x in wall.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
b.inputs["Specular IOR Level"].default_value = 0                    # no lamps in the wall
put(bpy.context.object, wall, False)
for k in range(-5, 6):
    cube((k * 1.5, 1.6, .012), (.045, 10, .02), GRID, 0)
for k in range(7):
    cube((0, -2.6 + 1.5 * k, .012), (16, .045, .02), GRID, 0)
sign = [words("ARCADE", 1.25, dim_p, (0, 6.2, 5.55), .05, .02), tube([(-2.6, 6.3, 4.85), (-2.6, 6.3, 4.85), (0, 6.3, 4.72), (2.6, 6.3, 4.85), (2.6, 6.3, 4.85)], .05, dim_c)]
for x, m in ((-3.3, GOLD), (3.3, GOLD)):                             # stars
    p = [(x + .42 * math.sin(k * PI / 5) * (1 if k % 2 == 0 else .42), 6.3, 5.55 + .42 * math.cos(k * PI / 5) * (1 if k % 2 == 0 else .42)) for k in range(10)]
    for a, b in zip(p, p[1:] + p[:1]):
        tube([a, a, b, b], .04, m)


def cabinet(x, y, col, body, turn, art):
    p = [cube((0, 0, .75), (1.35, 1.1, 1.5), body, .05), cube((0, .2, 2.35), (1.35, .75, 1.9), body, .05), cube((0, -.05, 3.55), (1.45, 1.1, .55), col, .05), cube((0, -.42, 1.62), (1.35, .75, .16), dark, .04, (.2, 0, 0)),
         cube((0, -.20, 2.5), (1.12, .06, 1.15), mat("0b0a24", .1, 1), .03)]
    for s in (-1, 1):
        p.append(tube([(s * .70, -.5, .1), (s * .70, -.5, .1), (s * .70, -.56, 1.5), (s * .70, -.22, 1.9), (s * .70, -.22, 3.2), (s * .70, -.22, 3.2)], .035, col))
    p += [cyl((-.35, -.5, 1.85), .035, .35, dark), sphere((-.35, -.5, 2.05), .11, PINK, 20)] + [sphere((.1 + .2 * k, -.55, 1.74), (.075, .075, .05), (GOLD, LIME, CYAN)[k], 16) for k in range(3)]
    for r, row in enumerate(art):                                   # a small pixel picture on the screen
        for c, q in enumerate(row):
            if q != ".":
                p.append(cube(((c - len(row) / 2 + .5) * .12, -.25, 2.9 - r * .12), (.105, .03, .105), {"p": PINK, "c": CYAN, "g": GOLD, "l": LIME}[q], 0))
    g = group(*p, loc=(x, y, 0))
    g.rotation_euler = 0, 0, turn


INV = ["..l..l..", "...ll...", "..llll..", ".ll..ll.", "llllllll", "l.llll.l", "l.l..l.l"]
SHIP = ["...c....", "...c....", "..ccc...", "..ccc...", ".ccccc..", "p.ppp.p.", "...g...."]
CUP = ["gggggg..", "gggggg..", ".gggg...", "..gg....", "..gg....", ".gggg...", "........"]
cabinet(-3.3, 3.6, PINK, shiny, .35, INV)
cabinet(-1.55, 4.4, CYAN, shiny, .12, SHIP)
cabinet(1.65, 4.4, GOLD, shiny, -.12, CUP)
cabinet(3.35, 3.6, LIME, shiny, -.35, INV)

# ---------------------------------------------------------------- round 1: Japan sits in the claw machine
pinkb, metal = mat("ff4fb0", .2, 1), mat("cfd6e4", .2, 0, 1)
cx, cw, cd = .05, 3.7, 2.3
p = [cube((cx, .2, .68), (cw, cd, 1.36), pinkb, .08), cube((cx, .2, 4.35), (cw, cd, .62), pinkb, .08), cube((cx + 1.1, -.98, .55), (.75, .1, .6), dark, .03), cube((cx, 1.25, 2.7), (cw - .1, .06, 2.8), mat("5a2fb0", .4, .5), 0),
     words("PICK ME", .46, GOLD, (cx, -1.0, 4.35), .02, .01), cube((cx - .75, -1.05, 1.12), (1.5, .35, .12), dark, .03), cyl((cx - 1.1, -1.1, 1.3), .035, .3, dark), sphere((cx - 1.1, -1.1, 1.48), .11, GOLD, 20), sphere((cx - .5, -1.1, 1.2), (.12, .12, .07), CYAN, 20)]
for s in (-1, 1):
    p += [cyl((cx + s * (cw / 2 - .06), y, 2.7), .05, 2.8, CYAN) for y in (-.88, 1.2)]
cols = [mat(c, .2, .8) for c in ("ff4f7a", "4fb6ff", "ffd23a", "7be08a", "a47bff", "ff9a3a")]
for k in range(46):
    p.append(sphere((cx + rng.uniform(-1.6, 1.6), rng.uniform(-.7, 1.0), 1.42 + rng.uniform(0, .22)), .22, cols[k % 6], 24))
bear, bear2 = mat("a8642e", .9, bump=.6, scale=14), mat("e8bd88", .8)
bx, by, bz = cx - 1.08, -.25, 2.05
p += [sphere((bx, by, bz - .35), (.40, .34, .40), bear, 32), sphere((bx, by - .05, bz + .22), (.36, .33, .33), bear, 32), sphere((bx, by - .33, bz + .14), (.16, .12, .12), bear2, 24), sphere((bx, by - .44, bz + .19), .05, dark, 16), sphere((bx, by - .26, bz - .35), (.24, .14, .26), bear2, 24)]
p += [sphere((bx + s * .27, by, bz + .50), (.13, .09, .13), bear, 24) for s in (-1, 1)] + [sphere((bx + s * .13, by - .33, bz + .30), .05, dark, 16) for s in (-1, 1)] + [sphere((bx + s * .38, by - .1, bz - .2), (.13, .13, .22), bear, 20) for s in (-1, 1)]
hx = HERO[0][1]
p += [cyl((hx, .1, 3.90), .04, .6, metal), cyl((hx, .1, 3.62), .20, .16, metal)]
p += [tube([(hx, .1, 3.6), (hx, .1, 3.6), (hx + .75 * math.cos(a), .1 + .75 * math.sin(a), 3.5), (hx + .98 * math.cos(a), .1 + .98 * math.sin(a), 2.95), (hx + .82 * math.cos(a), .1 + .82 * math.sin(a), 2.72), (hx + .82 * math.cos(a), .1 + .82 * math.sin(a), 2.72)], .055, metal) for a in (-2.6, -.55, 1.57)]
claw = group(*p)

# ---------------------------------------------------------------- round 2: France dances with a baguette
crust, cut = mat("c97a2c", .55, .2, bump=.5, scale=5, sss=.05), mat("f4cf8e", .8, bump=.4, scale=9)
p = [sphere((0, 0, 1.9), (.50, .46, 1.85), crust, 64)]
for k in range(5):
    z = .85 + .52 * k
    w = .46 * math.sqrt(max(.1, 1 - ((z - 1.9) / 1.85) ** 2))
    if k not in (3,):
        p.append(sphere((0, -w * .86, z), (.30, .08, .09), cut, 24, (0, -.55, 0)))
p += [sphere((s * .17, -.42, 2.55), (.14, .08, .17), eyew, 28) for s in (-1, 1)] + [sphere((s * .17 + .05, -.49, 2.56), (.07, .04, .09), pup, 20) for s in (-1, 1)]
p += [tube([(s * .17 - .12, -.46, 2.70), (s * .17 - .12, -.46, 2.70), (s * .17, -.50, 2.77), (s * .17 + .12, -.46, 2.70), (s * .17 + .12, -.46, 2.70)], .025, dark) for s in (-1, 1)]
p += [sphere((-.055, -.46, 2.26), (.10, .06, .055), mat("ff1f4f", .2, 1), 20), sphere((.055, -.46, 2.26), (.10, .06, .055), mat("ff1f4f", .2, 1), 20)]
bow = mat("ff2f7a", .3, .8)
p += [sphere((s * .24, -.12, 3.62), (.25, .10, .17), bow, 28, (0, s * .3, 0)) for s in (-1, 1)] + [sphere((0, -.16, 3.62), .10, bow, 20)]
bread = group(*p)


def heart(m):
    q = [(0, -.42), (.30, -.12), (.46, .12), (.40, .34), (.20, .42), (0, .24), (-.20, .42), (-.40, .34), (-.46, .12), (-.30, -.12)]
    return group(tube([(x, 0, z) for x, z in q], .055, m, True))


hearts = [heart(m) for m in (PINK, PINK, GOLD, PINK)]
disco = group(sphere((0, 0, 0), .5, mat("dfe4f2", .12, 0, 1), 14), cyl((0, 0, 1.4), .02, 2.0, dark), *[sphere((.51 * math.cos(k * 2.4) * math.sin(.4 + k * .16), .51 * math.sin(k * 2.4) * math.sin(.4 + k * .16), .51 * math.cos(.4 + k * .16)), .06, (PINK, CYAN, GOLD)[k % 3], 10) for k in range(16)])
for o in disco.children:
    if o.type == "MESH":
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
floorl = group(*[cube((-2.0 + k % 5, -1.9 + 1.0 * (k // 5), .04), (.92, .92, .06), (PINK, CYAN, GOLD, VIO, LIME)[(k * 2 + k // 5) % 5], .02) for k in range(15)])

# ---------------------------------------------------------------- round 3: Germany rides the unicorn
wht, gold = mat("fbf6ff", .25, 1), mat("ffc23a", .16, .4, 1)
ux = HERO[2][1] - .35
p = [cyl((ux, -.1, .22), 1.55, .44, mat("2a1470", .2, 1), bev=.06), tube([(ux + 1.55 * math.cos(a), -.1 + 1.55 * math.sin(a), .45) for a in (2 * PI * k / 20 for k in range(20))], .05, GOLD, True), cyl((ux, -.1, .75), .16, .8, metal),
     sphere((ux, -.1, 1.72), (1.22, .62, .66), wht, 64)]
for dx, dy in ((-.75, -.32), (-.75, .32), (.72, -.32), (.72, .32)):
    p += [tube([(ux + dx, -.1 + dy, 1.5), (ux + dx, -.1 + dy, 1.5), (ux + dx * 1.15, -.1 + dy, 1.0), (ux + dx * 1.3, -.1 + dy, .72), (ux + dx * 1.3, -.1 + dy, .72)], .17, wht), sphere((ux + dx * 1.3, -.1 + dy, .66), (.2, .2, .13), PINK, 24)]
nx = ux - 1.35                                                      # the head looks to the left
p += [tube([(ux - .75, -.1, 1.8), (ux - .75, -.1, 1.8), (nx + .28, -.1, 2.35), (nx + .1, -.1, 2.8), (nx + .1, -.1, 2.8)], .30, wht), sphere((nx, -.1, 2.92), (.42, .36, .38), wht, 40), sphere((nx - .32, -.12, 2.78), (.28, .25, .22), mat("ffc4dd", .3, 1), 32)]
p += [sphere((nx - .02, -.46, 3.0), (.11, .05, .14), pup, 20), sphere((nx - .05, -.50, 3.05), .035, eyew, 10), sphere((nx - .50, -.28, 2.82), .035, dark, 10)]
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.11, radius2=.01, depth=.75, location=(nx - .16, -.1, 3.55), rotation=(0, -.25, 0))
p.append(put(bpy.context.object, GOLD))
for k, m in enumerate((PINK, GOLD, LIME, CYAN, VIO)):                # mane and tail
    a = k * .13
    p.append(tube([(nx + .10 + a * .5, -.14 - .05 * k, 3.25 - a), (nx + .10 + a * .5, -.14 - .05 * k, 3.25 - a), (nx + .50 + a, -.2 - .04 * k, 3.05 - a), (nx + .52 + a, -.2 - .04 * k, 2.55 - a), (nx + .70 + a, -.2, 2.3 - a), (nx + .70 + a, -.2, 2.3 - a)], .065, m))
    p.append(tube([(ux + 1.1, -.1, 1.95 - a * .3), (ux + 1.1, -.1, 1.95 - a * .3), (ux + 1.65, -.1, 2.15 - a), (ux + 1.75, -.1, 1.55 - a), (ux + 2.0, -.1, 1.25 - a), (ux + 2.0, -.1, 1.25 - a)], .065, m))
p += [words("1 COIN", .36, GOLD, (ux + .1, -1.72, .22), .02, .01), sphere((ux + .28, -.1, 2.12), (.62, .58, .22), mat("ff4f7a", .3, .8), 40)]
pony = group(*p)
props = [claw, bread, *hearts, disco, floorl, pony]

# ---------------------------------------------------------------- light
world("6a5cff", .35)
bgw = next(x for x in sc.world.node_tree.nodes if x.type == "BACKGROUND").inputs[1]
area((-4.5, -7, 8), (0, 0, 1.6), 3, 1250, "ffe9f6")
area((5.5, -5, 5), (0, 0, 1.6), 3, 650, "8fdcff")
area((-5, 1, 4), (0, 0, 2), 2.5, 520, "ff5ac0")
area((0, 1, 9.5), (0, 6, 3.5), 4, 700, "b08cff")
DAY = {o: o.data.energy for o in sc.objects if o.type == "LIGHT"}
area((-2.5, 4.0, 8), (0, 0, 0), 3, 40, "6a7cff")
moon = sc.objects[-1] if sc.objects[-1].type == "LIGHT" else [o for o in sc.objects if o.type == "LIGHT" and o not in DAY][0]
K.solid()


def switch(on, t):
    for o, e in DAY.items():
        o.data.energy = e if on else 0
    moon.data.energy = 0 if on else 40
    bgw.default_value = .35 if on else .035
    flick = 1 if math.sin(t * 9) + math.sin(t * 23.7) > -1.55 else .25      # the old sign flickers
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
        b.pose((-1.78, -.92, 0, .92, 1.78)[j], (0, -.9, -.1, -.9, 0)[j], h + .02, .53, look, wide=wide, talk=0 if night else abs(math.sin(a)), blink=1 if night and .5 + .13 * j < v < .62 + .13 * j else 0,
               sq=0 if night else .10 * max(0, 1 - h * 9), arms=.4 + .6 * abs(math.sin(a)), step=a, turn=-.08 * (j - 2), lean=0 if night else .07 * math.sin(a))


def hero_eyes(t, k):
    a, on, off, _ = R[k]
    cc, x, y, z, r = HERO[k]
    b = ball[cc]
    b.show(True)
    lean = (0, -.16, 0)[k]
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
        show(claw, True)
        b.pose(x, y, z, r, (0, .1), wide=1, talk=1, sq=.02 * math.sin(v * 30), arms=.9)
    elif k == 1:
        for e in (bread, disco, floorl, *hearts):
            show(e, True)
        b.pose(x, y, z, r, (-.8, .3), wide=.3, talk=.9, arms=.25, lean=-.16, turn=-.25)
        bread.location, bread.rotation_euler = (-.92, -.35, .05), (0, .13, .25)
        disco.location, disco.rotation_euler = (-1.45, .6, 5.35), (0, 0, v)
        for h, (hx, hz, s) in zip(hearts, ((.05, 3.62, .75), (.62, 4.0, .45), (-1.75, 3.7, .5), (1.75, 3.2, .4))):
            h.location, h.scale, h.rotation_euler = (hx, -.6, hz + .05 * math.sin(v * 8 + hx)), (s,) * 3, (0, .2 * hx, 0)
    else:
        show(pony, True)
        b.pose(x, y, z, r, (0, 0), wide=1, talk=.9, sq=.02 * math.sin(v * 30), arms=.95)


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
    for cc, x, r, look in (("jp", -1.05, .95, .7), ("de", 1.1, 1.08, -.7)):
        ball[cc].show(True)
        ball[cc].pose(x, -.3, .1, r, (look, 0), wide=1)


K.render(OUT, WIDTH, SAMPLES, FPS, exposure=.15)
if WHICH == "cover":
    cover()
    K.shoot(OUT, "cover.jpg")
else:
    for f in K.frames(WHICH, STORY + LOOP):
        pose(f)
        K.shoot(OUT, f"{f:05d}.jpg")
