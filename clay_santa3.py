"""Secret Santa 3 in stop-motion clay, the picture only (clay_santa3_finish.py adds words and sound).
  python clay_santa3.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70" or "cover"
12 pictures for each second; the clay surface changes a little in every one. After the story come 12 pictures of the ending, which loop."""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

import style_kit as K
from style_kit import PI, aim, area, cam, cube, cyl, mat, put, sc, sphere, tube, words, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS = 12
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "clay_santa3.json")))
T0, R, RUN = T["t0"], T["rounds"], T["run"]
STORY = round(RUN * FPS)
rng = random.Random(5)
boil = []                                                           # the noise of every clay colour, moved a little for each picture
_c = {}


def clay(col=None, flag=None, scale=3.4, bump=.55, dist=.085, emit=0, rough=.62):
    q = col, flag, scale, bump, emit
    if q in _c and not flag:
        return _c[q]
    m = mat(col, rough, .07, 0, .12, bump=bump, scale=scale, dist=dist, flag=flag, emit=emit)
    n, l = m.node_tree.nodes, m.node_tree.links
    t = next(x for x in n if x.type == "TEX_NOISE")
    mp = n.new("ShaderNodeMapping")
    a = t.inputs["Vector"].links[0].from_socket
    l.new(a, mp.inputs[0])
    l.new(mp.outputs[0], t.inputs["Vector"])
    boil.append(mp)
    _c[q] = m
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


def cone(loc, r1, r2, h, m, v=40):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=h, location=loc, vertices=v)
    o = bpy.context.object
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = min(.1, r1 * .2), 4
    return put(o, m)


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def back(u):
    u = min(1, max(0, u)) - 1
    return 1 + 2.7 * u ** 3 + 1.7 * u * u


dark, eyew, pup = clay("3b2a26"), mat("fbf8f0", .45, .2, bump=.25, scale=5), mat("15131a", .35, .4)
red, cream = clay("d5232c", scale=5), clay("fff7ea", scale=7, bump=.9)


class Ball:
    def __init__(self, cc):
        self.root = empty()
        self.body = sphere((0, 0, 0), 1, clay(None, cc, 2.6, .5), 80)
        self.body.parent = self.root
        self.eye, self.pupil, self.brow, self.arm, self.foot = [], [], [], [], []
        for s in (-1, 1):
            e = empty((s * .31, -.86, .2), self.root)
            sphere((0, 0, 0), (.30, .17, .34), eyew, 40).parent = e
            p = empty((0, -.13, 0), e)
            sphere((0, 0, 0), (.15, .06, .17), pup, 28).parent = p
            sphere((-.05, -.055, .06), .042, eyew, 12).parent = p
            b = empty((s * .33, -.96, .64), self.root)
            tube([(-.22, .03, -.02), (-.2, .03, -.02), (0, -.02, .05), (.2, .03, -.02), (.22, .03, -.02)], .055, dark).parent = b
            a = empty((s * .93, -.12, -.12), self.root)
            tube([(0, 0, 0), (s * .14, 0, 0), (s * .3, -.05, .03), (s * .5, -.08, .12), (s * .54, -.08, .14)], .085, dark).parent = a
            sphere((s * .56, -.08, .15), .14, dark, 24).parent = a
            f = empty((s * .4, -.18, -.98), self.root)
            sphere((0, -.12, 0), (.25, .34, .13), dark, 28).parent = f
            for lst, o in ((self.eye, e), (self.pupil, p), (self.brow, b), (self.arm, a), (self.foot, f)):
                lst.append(o)
        self.smile, self.cry = empty((0, -.93, -.36), self.root), empty((0, -.92, -.42), self.root)
        for m, w, h in ((self.smile, .25, .15), (self.cry, .19, .16)):
            sphere((0, 0, 0), (w, .09, h), clay("5a1420"), 32).parent = m
            sphere((0, -.05, -h * .5), (w * .6, .05, h * .42), clay("e0566a"), 20).parent = m
        q = [(0, 0, .02), (0, 0, .05), (0, 0, .3), (.06, 0, .56), (.24, 0, .76), (.5, 0, .74), (.62, 0, .56), (.63, 0, .52)]
        cu = tube(q, .58, red)
        for p, z in zip(cu.data.splines[0].points, (1.02, 1, .82, .6, .4, .25, .14, .09)):
            p.radius = z
        rim = tube([(.60 * math.cos(a), .60 * math.sin(a), .05) for a in (k * PI / 5 for k in range(10))], .15, cream, True)
        self.hat = group(cu, rim, sphere((.64, -.02, .44), .17, cream, 28))
        self.hat.parent, self.hat.location = self.root, (.05, .1, .78)

    def pose(self, x, y, z, r, turn=0.0, sq=0.0, look=(0, 0), sad=0.0, wide=0.0, talk=0.0, blink=0.0, arms=0.0, lean=0.0, step=0.0):
        """z = height of the feet. arms: -1 down, 0 to the side, 1 up."""
        e = self.root
        e.location = x, y, z + r * 1.06 * (1 - sq)
        e.scale = r * (1 + sq * .5), r * (1 + sq * .5), r * (1 - sq)
        e.rotation_euler = 0, lean, turn
        for k, s in enumerate((-1, 1)):
            q = 1 + .18 * wide
            self.eye[k].scale = q, 1, q * (1 - .92 * blink)
            self.pupil[k].location = look[0] * .11, -.13, look[1] * .13
            self.brow[k].location = s * .33, -.95, .62 + .09 * wide
            self.brow[k].rotation_euler = 0, s * (.45 * sad - .05), s * .25
            self.arm[k].rotation_euler = 0, -s * (arms * 1.05 + .12 * math.sin(step + k)), 0
            self.foot[k].location = s * .4, -.18, -.98 + .12 * max(0, math.sin(step + k * PI))
        m = max(.001, 1 - sad * 2)
        self.smile.scale = m, m, m * (.55 + .8 * talk)
        m = max(.001, sad * 2 - 1)
        self.cry.scale = m, m, m * (.6 + .8 * talk)
        self.hat.rotation_euler = -.12, .08 + .10 * math.sin(step), 0


ball = {cc: Ball(cc) for cc in ("us", "ph", "fi", "ma", "cz")}


# ---------------------------------------------------------------- the four places and the square with the tree
def ground(col):
    bpy.ops.mesh.primitive_grid_add(size=60, location=(0, 12, 0), x_subdivisions=2, y_subdivisions=2)
    return put(bpy.context.object, clay(col, scale=1.6, bump=.7, dist=.14), False)


def sky(col, emit=.12):
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 13, 10), rotation=(PI / 2, 0, 0))
    m = clay(col, scale=.9, bump=.6, dist=.2, emit=emit, rough=1)
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Coat Weight"].default_value = b.inputs["Specular IOR Level"].default_value = 0     # no lamps in the sky
    return put(bpy.context.object, m)


def cloud(x, y, z, s, m=None):
    return [sphere((x + a * s, y, z + b * s), c * s, m or clay("ffffff", emit=.1), 32) for a, b, c in ((-.8, 0, .55), (0, .2, .75), (.8, 0, .6), (.35, -.12, .55))]


def pine(x, y, h, snowy=True):
    p = [tube([(x, y, 0), (x, y, h * .3)], .16 * h / 3, clay("7a4a2c"))]
    for k in range(4):
        z, r = h * (.28 + .19 * k), h * (.30 - .06 * k)
        p.append(cone((x, y, z + h * .06), r, r * .25, h * .27, clay("2c8a55" if not snowy else "2a7a58")))
        if snowy:
            p.append(cone((x, y, z + h * .125), r * .62, r * .12, h * .17, cream))
    return p


def palm(x, y, h, d=1):
    p = [tube([(x, y, 0), (x + d * .1, y, h * .4), (x + d * .45, y, h * .8), (x + d * .7, y, h)], .16, clay("9a6a3a"))]
    for k in range(7):
        a = k * 2 * PI / 7 + .3
        c, s = math.cos(a), math.sin(a) * .8
        p.append(tube([(x + d * .7, y, h), (x + d * .7 + c * .6, y + s * .6, h + .35), (x + d * .7 + c * 1.3, y + s * 1.3, h + .1), (x + d * .7 + c * 1.75, y + s * 1.75, h - .55), (x + d * .7 + c * 1.8, y + s * 1.8, h - .65)], .15, clay("35a552")))
    return p + [sphere((x + d * .7 + a, y - .25, h - .2), .17, clay("6e4424"), 20) for a in (-.17, .17)]


def house(x, y, w, h, m, roof):
    p = [cube((x, y, h / 2), (w, w, h), m, .08)]
    if roof:
        p.append(cone((x, y, h + w * .4), w * .85, .05, w * .85, roof, 4))
        p[-1].rotation_euler = 0, 0, PI / 4
    return p


place = {}
sea = cube((0, 9.5, .02), (60, 5, .5), clay("2fa8d8", scale=1.3, bump=.9, dist=.2), .1)
place["ph"] = group(ground("f2d79a"), sky("6fcbf5"), sea, *palm(-3.0, 4.5, 4.4), *palm(3.7, 5.5, 5.2, -1), *cloud(-1.5, 12, 7.6, 1), *cloud(2.4, 12, 8.8, .8),
                    sphere((1.9, 12.4, 6.3), .8, clay("ffd23a", emit=.8), 40), sphere((-2.4, 2.4, .12), (.5, .3, .16), clay("e8744a"), 24))
place["fi"] = group(ground("eef6ff"), sky("29407e", .22), *pine(-3.2, 5, 4.6), *pine(3.4, 4.6, 4.0), *pine(-1.6, 8.5, 5.0), *pine(1.7, 9, 5.6), *pine(4.4, 8, 5.4), *pine(-4.8, 8, 5.6),
                    *[tube([(-7, 12.4, 7.2 + k * .7), (-3, 12.4, 8.6 + k * .7), (1, 12.4, 7.3 + k * .8), (4, 12.4, 8.9 + k * .7), (8, 12.4, 7.6 + k * .7)], .28, clay(c, emit=1.1)) for k, c in enumerate(("49f0a0", "3fc8e8", "9a6cf0"))])
dunes = [sphere((x, y, -.3), (w, 2.2, h), clay(c, scale=1.2), 48) for x, y, w, h, c in ((-4, 8, 4.4, 2.4, "e79a4c"), (3.5, 9.5, 5.2, 3.0, "f0aa58"), (0, 6.5, 3.4, 1.0, "f3b566"))]
kas = [cube((2.7, 6.2, 1.5), (1.9, 1.4, 3.0), clay("c9703c"), .1), cube((1.8, 6.0, 2.0), (.8, 1.0, 4.0), clay("d77c46"), .08), cube((3.7, 6.0, 1.9), (.8, 1.0, 3.8), clay("d77c46"), .08)]
kas += [cube((x, 5.7, z), (.22, .5, .3), clay("d77c46"), .04) for x, z in ((1.55, 4.12), (2.05, 4.12), (3.45, 3.92), (3.95, 3.92), (2.35, 3.1), (2.75, 3.1), (3.15, 3.1))] + [sphere((2.75, 5.52, .75), (.36, .1, .75), clay("5a2c1c"), 32)]
place["ma"] = group(ground("f3bd74"), sky("ffc98a", .2), *dunes, *kas, *palm(-3.2, 4.4, 3.8), sphere((-1.6, 12.2, 7.4), 1.0, clay("fff0a0", emit=1.2), 40))
city = []
for x, y, w, h, c in ((-4.2, 8, 1.8, 5.2, "d86a4a"), (-2.4, 9, 1.7, 7.0, "4a7ad0"), (-.6, 9.5, 1.6, 5.8, "e8b04a"), (1.1, 9, 1.7, 8.0, "7a6ad0"), (2.9, 8.5, 1.8, 6.0, "4ab0a0"), (4.7, 8, 1.8, 7.4, "d8607a")):
    city.append(cube((x, y, h / 2), (w, w, h), clay(c), .1))
    city += [cube((x + a * w * .27, y - w / 2 - .01, z), (.3, .06, .42), clay("fff0a8", emit=.7), .03) for a in (-1, 0, 1) for z in [.9 + .85 * j for j in range(int((h - 1) / .85))]]
road = cube((0, 4.6, .03), (60, 2.2, .06), clay("4a4d5a"), .02)
cab = [cube((-3.0, 4.4, .55), (2.2, 1.0, .55), clay("ffc928"), .18), cube((-3.0, 4.4, 1.0), (1.2, .9, .5), clay("ffc928"), .16), *[cyl((-3.0 + a, 3.88, .3), .27, .18, dark, (PI / 2, 0, 0), .05) for a in (-.65, .65)], cube((-3.0, 3.97, 1.02), (.95, .06, .3), clay("bfe4ff"), .04)]
place["us"] = group(ground("a9c98a"), sky("8fd4ff"), road, *cab, *city, *cloud(-2.6, 12.2, 9.6, .8), *cloud(3.2, 12.2, 9.9, .7))
# Prague: red roofs, two dark towers with points, a stone bridge over the river
roof, stone, slate = clay("d2553a"), clay("c9ad84"), clay("4a4658")
prague = [cube((0, 5.4, .05), (60, 2.2, .12), clay("4aa6d8", scale=1.3, bump=.9, dist=.2), .03)]
for x, y, w, h, c in ((-4.3, 8.2, 1.9, 2.6, "f2d48a"), (-2.5, 8.6, 1.7, 3.3, "f0b8a0"), (3.0, 8.4, 1.8, 2.9, "bfd8a8"), (4.7, 8.2, 1.8, 3.5, "f2d48a")):
    prague += house(x, y, w, h, clay(c), roof) + [cube((x + a * w * .25, y - w / 2 - .01, z), (.3, .06, .45), clay("fff0a8", emit=.6), .03) for a in (-1, 1) for z in (h * .45, h * .78)]
for x in (-.75, .95):
    prague += [cube((x, 9.6, 3.0), (1.25, 1.25, 6.0), stone, .08), cone((x, 9.6, 7.1), .82, .04, 2.3, slate, 6), sphere((x, 9.6, 8.3), .12, clay("ffd23a", emit=.8), 16)]
    prague += [cone((x + a, 9.1, 6.5), .2, .02, .95, slate, 6) for a in (-.52, .52)] + [cube((x, 8.96, z), (.36, .06, .75), clay("fff0a8", emit=.6), .06) for z in (3.6, 5.0)]
prague += [cube((.1, 9.7, 1.9), (1.0, 1.0, 3.8), stone, .06), cube((0, 5.2, 1.28), (14, .9, .42), stone, .06), cube((0, 4.78, 1.55), (14, .14, .26), stone, .04)]
prague += [cube((x, 5.2, .6), (.7, 1.0, 1.2), stone, .08) for x in (-5.1, -3.4, -1.7, 0, 1.7, 3.4, 5.1)]
place["cz"] = group(ground("a8c98a"), sky("9ad0f2"), *prague, *cloud(-2.8, 12.2, 8.6, .9), *cloud(3.2, 12.2, 9.3, .8))
tree = pine(0, 5.2, 7.2, False)
cols = ["ff4040", "ffc83a", "4ab4ff", "ff7ad0", "ffffff"]
for k in range(46):
    z = 1.7 + 4.6 * k / 46
    a, r = k * 2.4, 2.35 * (1 - (z - 1.2) / 6.6)
    if math.sin(a) < .4:
        tree.append(sphere((r * math.cos(a), 5.2 + r * math.sin(a), z), .16, clay(cols[k % 5], emit=.9), 16))
tree.append(sphere((0, 5.1, 7.6), .36, clay("ffd23a", emit=2), 24))
gifts = []
for x, y, q, c in ((-2.5, 3.6, 1.0, "2f7bff"), (-1.5, 3.2, .7, "ff9a2e"), (2.4, 3.4, 1.1, "e84aa8"), (1.4, 3.0, .7, "39b36a")):
    gifts += [cube((x, y, q / 2), (q, q, q), clay(c), .07), cube((x, y, q / 2), (q * .2, q * 1.04, q * 1.04), cream, .02)]
place["square"] = group(ground("eef6ff"), sky("2b6f8c", .15), *tree, *gifts, *house(-4.4, 8, 2.4, 2.6, clay("c9543c"), cream), *house(4.4, 8, 2.4, 2.9, clay("e0a040"), cream))
flakes = [sphere((0, 0, 0), .06, clay("ffffff", emit=.5), 10) for _ in range(60)]
snowy = group(*flakes)


def snowfall(t):
    for k, o in enumerate(flakes):
        o.location = -4 + 8 * ((k * .381) % 1) + .15 * math.sin(t * 2 + k), -2.5 + 11 * ((k * .617) % 1), 9 - 9 * ((k * .277 + t * .13) % 1)


# ---------------------------------------------------------------- the gifts (they stand on z = 0)
def burger():
    p = [sphere((0, 0, .28), (1.0, 1.0, .30), clay("d98a3c"), 56)]
    z = .5
    for k in range(3):
        p.append(cyl((0, 0, z + .1), 1.02, .22, clay("6b3a22", bump=1, scale=6), bev=.08))
        p.append(cube((0, 0, z + .24), (1.5, 1.5, .06), clay("ffc42e"), .02, (0, 0, .4 + k * .5)))
        p.append(tube([((1.0 + .09 * (j % 2)) * math.cos(j * PI / 9), (1.0 + .09 * (j % 2)) * math.sin(j * PI / 9), z + .36 + .07 * (j % 2)) for j in range(18)], .09, clay("63c04a"), True))
        p.append(cyl((0, 0, z + .4), .93, .12, clay("e8443a"), bev=.04))
        z += .5
    p.append(sphere((0, 0, z + .02), (1.08, 1.08, .66), clay("d98a3c"), 56))
    p.append(cyl((0, 0, z - .02), 1.0, .12, clay("d98a3c"), bev=.05))
    for k in range(26):
        a, r = k * 2.4, .92 * math.sqrt((k + .5) / 26)
        p.append(sphere((r * math.cos(a), r * math.sin(a), z + .02 + .66 * math.sqrt(max(0, 1 - (r / 1.08) ** 2))), (.07, .05, .035), cream, 12))
    return group(*p)


def karaoke():
    p = [cube((0, 0, 1.1), (1.5, 1.0, 2.2), clay("6a3fd0"), .12), cube((0, -.5, 1.88), (1.2, .06, .5), clay("22e0ff", emit=1.0), .04)]
    for z, r in ((.55, .42), (1.25, .28)):
        p += [cyl((0, -.5, z), r, .12, clay("26222e"), (PI / 2, 0, 0), .04), sphere((0, -.56, z), (r * .5, .1, r * .5), clay("ff4fa8"), 28)]
    p.append(words("LA LA", .3, cream, (0, -.55, 1.88), .03))
    p += [tube([(1.15, -.35, .05), (1.15, -.35, 1.0), (1.12, -.35, 1.75)], .05, clay("c8c8d4")), cyl((1.15, -.35, .05), .32, .1, clay("c8c8d4"), bev=.03), sphere((1.08, -.38, 1.95), (.19, .19, .24), clay("3a3a46", bump=1, scale=12), 28)]
    disco = sphere((0, 0, 2.62), .42, clay("ff8ad0", emit=.5), 12)
    return group(*p, disco, *[sphere((.46 * math.cos(k * 2.4) * math.sin(k * .5 + .4), .46 * math.sin(k * 2.4) * math.sin(k * .5 + .4), 2.62 + .4 * math.cos(k * .5 + .4)), .08, clay(cols[k % 5], emit=1.2), 10) for k in range(6)])


def note(x, y, z, m):
    return group(sphere((0, 0, 0), (.16, .08, .12), m, 20), tube([(.13, 0, 0), (.13, 0, .2), (.13, 0, .55)], .035, m), tube([(.13, 0, .55), (.25, 0, .5), (.32, 0, .34)], .04, m), loc=(x, y, z))


def sauna():
    p = [cube((0, 0, .18 + .24 * k), (1.9, 1.3, .25), clay("b87440" if k % 2 else "c98450", scale=5), .1) for k in range(7)]
    p += [cube((0, 0, 1.8), (1.9, 1.3, .1), clay("b87440"), .03)]
    for s in (-1, 1):
        p.append(cube((s * .55, 0, 2.12), (1.42, 1.65, .16), clay("d0453a"), .05, (0, s * .55, 0)))
    p += [cube((-.35, -.66, .75), (.62, .1, 1.3), clay("7a4526"), .05), cube((.48, -.66, 1.1), (.5, .1, .45), clay("ffd76a", emit=1.2), .04), cyl((.55, .1, 2.6), .14, .8, clay("5a5a66"), bev=.03),
          cyl((1.2, -.45, .22), .24, .42, clay("c98450"), bev=.04), words("SAUNA", .3, cream, (0, -.76, 1.62), .03)]
    return group(*p)


def tea():
    glass = clay("8fd4a0", emit=.15, rough=.25)
    p = [cyl((0, 0, .06), 1.35, .12, clay("d8a83a", rough=.3), bev=.05)]
    p += [cone((.62, -.45, .62), .30, .42, 1.0, glass), tube([(.62 + .40 * math.cos(a), -.45 + .40 * math.sin(a), 1.12) for a in (k * PI / 5 for k in range(10))], .05, clay("ffd24a", rough=.3), True)]
    p += [sphere((.62 + a, -.5, 1.2), (.17, .05, .11), clay("3aa84e"), 16) for a in (-.14, .1)]
    silver = clay("cfd6e4", rough=.28)
    p += [sphere((-.42, .1, .85), (.72, .72, .68), silver, 48), cone((-.42, .1, 1.62), .44, .06, .62, silver), sphere((-.42, .1, 1.98), .1, clay("d8a83a"), 20),
          tube([(.12, .0, .75), (.4, -.02, .9), (.5, -.03, 1.35), (.72, -.05, 1.62)], .11, silver), tube([(-1.0, .1, 1.2), (-1.35, .1, 1.3), (-1.45, .1, .85), (-1.05, .1, .55)], .08, silver)]
    return group(*p)


def tiny_car():
    m, glass = clay("e8443a"), clay("bfe4ff", emit=.15)
    p = [cube((0, 0, .36), (1.35, .72, .34), m, .14), cube((-.05, 0, .66), (.78, .64, .40), m, .16), cube((-.05, -.31, .68), (.60, .06, .24), glass, .05), cube((.33, 0, .68), (.06, .48, .24), glass, .04)]
    for a in (-.42, .42):
        p += [cyl((a, -.34, .20), .20, .14, dark, (PI / 2, 0, 0), .05), cyl((a, -.42, .20), .09, .06, cream, (PI / 2, 0, 0), .02), cyl((a, .34, .20), .20, .14, dark, (PI / 2, 0, 0), .05)]
    return group(*p, sphere((.66, -.22, .40), .09, clay("fff0a8", emit=1.2), 16), sphere((.66, .22, .40), .09, clay("fff0a8", emit=1.2), 16), tube([(-.62, -.1, .3), (-.72, -.1, .3), (-.8, -.1, .3)], .05, clay("5a5a66")))


gift = [burger(), karaoke(), sauna(), tea(), tiny_car()]
steam = [sphere((0, 0, 0), .2, clay("ffffff", emit=.35), 20) for _ in range(7)]
steamg = group(*steam)
notes = [note(0, 0, 0, clay(c, emit=.5)) for c in ("ff4fa8", "ffd23a", "35c8ff", "7be08a")]
noteg = group(*notes)
drops = [sphere((0, 0, 0), (.07, .06, .12), clay("6cc8ff", emit=.3), 16) for _ in range(6)]
dropg = group(*drops)
ICE = group(*[cube((0, 0, 0), (.3, .3, .3), clay("c8ecff", emit=.2, rough=.2), .05) for _ in range(1)])
BW = 1.7
boxes = []
for c, c2 in (("ff4f5e", "fff7ea"), ("2f7bff", "ffd23a"), ("39b36a", "fff7ea"), ("ff9a2e", "d5232c"), ("7a5ad8", "ffd23a")):
    b = [cube((0, 0, .55), (BW, BW * .8, 1.1), clay(c), .08), cube((0, 0, .55), (.3, BW * .8 + .06, 1.13), clay(c2), .03)]
    l = [cube((0, 0, .12), (BW + .16, BW * .8 + .16, .26), clay(c), .08), cube((0, 0, .12), (.3, BW * .8 + .22, .3), clay(c2), .03),
         *[tube([(0, 0, .26), (s * .15, 0, .42), (s * .5, 0, .66), (s * .62, 0, .4), (s * .3, 0, .27), (0, 0, .26)], .09, clay(c2)) for s in (-1, 1)]]
    boxes.append((group(*b), group(*l)))

# ---------------------------------------------------------------- light
world("bcd2ff", .62)
area((-5, -6, 9.5), (0, 0, 1.5), 2.0, 1900, "ffe6c6")
area((6, -5, 5), (0, 0, 1.5), 4, 420, "cfe0ff")
area((0, 5, 13), (0, 11, 5), 9, 1100, "ffffff")
GX, GY = -.95, -.55                                                 # where the present stands


def quiet():
    for e in (*place.values(), snowy, *gift, steamg, noteg, dropg, ICE, *[q for b in boxes for q in b], *[b.root for b in ball.values()]):
        show(e, False)


def crowd(t, v, jump=.35):
    for k, cc in enumerate(("us", "ph", "fi", "ma", "cz")):
        b = ball[cc]
        show(b.root, True)
        a = v * 2 * PI + k * PI * .4
        h = jump * abs(math.sin(a))
        b.pose((-1.8, -.95, 0, .95, 1.8)[k], (-.1, -.85, -.15, -.85, -.1)[k], h, .5, (.15, .08, 0, -.08, -.15)[k], .16 * max(0, 1 - h * 9), (.5 * math.sin(a), .15), wide=.5, talk=abs(math.sin(a)), arms=.4 + .6 * abs(math.sin(a)), step=a)


def pose(f):
    quiet()
    for m in boil:
        q = random.Random(f * 7919)
        m.inputs["Location"].default_value = (q.uniform(-.05, .05), q.uniform(-.05, .05), q.uniform(-.05, .05))
    t = f / FPS
    if f >= STORY or t < T0 - 1e-6:
        show(place["square"], True)
        show(snowy, True)
        snowfall(t if t < T0 else RUN + (f - STORY) / FPS)
        aim((0, -12.4, 3.5), (0, .4, 3.0), 49, 1.6, (0, -.7, .6))
        if f >= STORY:
            crowd(t, (f - STORY) / 12, .42)
        else:                                                       # they drop in one by one
            crowd(t, t * .9, .30)
            for k, cc in enumerate(("us", "ph", "fi", "ma", "cz")):
                u = (t + .12 - (0, .28, .56, .84, 1.12)[k]) / .3
                if u < 1:
                    ball[cc].root.location.z += 6.5 * (1 - max(0, u)) ** 2 if k or t > .01 else 0
        return
    k = max(j for j, q in enumerate(R) if q[0] <= t + 1e-6)
    a, opn, react, end = R[k]
    g, r = (("us", "ph"), ("ph", "fi"), ("fi", "ma"), ("ma", "cz"), ("cz", "us"))[k]
    v, o, w = t - a, t - opn, t - react
    show(place[r], True)
    if r == "fi":
        show(snowy, True)
        snowfall(t)
    aim((.05 + .1 * math.sin(v * .5), -12.2 + .35 * ease(v / 5), 3.3), (.05, .2, 2.85), 49, 1.5, (.6, -.6, 1.2))
    G, W = ball[g], ball[r]
    show(G.root, True)
    show(W.root, True)
    box, lid = boxes[k]
    show(box, True)
    slide = 1 - ease(v / .35)
    bx = GX - 4 * slide
    shake = .05 * math.sin(t * 40) if -.5 < o < 0 else 0
    box.location = bx + shake, GY, 0
    if o < 0:
        show(lid, True)
        lid.location, lid.rotation_euler = (bx + shake, GY, 1.08 + (.06 * abs(math.sin(t * 30)) if o > -.5 else 0)), (0, 0, 0)
    elif o < .6:
        show(lid, True)
        lid.location, lid.rotation_euler = (bx - 3.6 * o, GY + 1.5 * o, 1.1 + 9 * o - 9 * o * o), (0, -5 * o, 0)
    hop = lambda s, h: h * abs(math.sin(s))                         # noqa: E731
    # the one who gives stands in front and is proud
    gx = -1.42 - 2.4 * slide
    h = hop(t * 6, .16 if o < 0 else .3)
    G.pose(gx, -2.15, h, .46, .55, .1 * max(0, 1 - h * 9), (.8, .3 if o < 0 else .5), talk=.4 + .5 * abs(math.sin(t * 9)) if o > 0 else .3, wide=.4 if o > 0 else 0, arms=.9 if o > 0 else .1, step=t * 6)
    if o >= 0:
        z = back(o / .33) * (1.0, .98, 1.02, 1.0, 1.0)[k]
        show(gift[k], True)
        gift[k].scale = (max(.01, z),) * 3
        gift[k].location = GX, GY, 1.1 + (0 if w < 0 else .04 * abs(math.sin(w * 7)))
        gift[k].rotation_euler = 0, 0, .22 + .1 * math.sin(o * 3)
    # the one who gets it
    if o < 0:
        h = hop(t * 7, .22)
        W.pose(1.12, -.35, h, .98, -.28, .1 * max(0, 1 - h * 9), (-.8, -.2), talk=.5, wide=.5, arms=.7, step=t * 7, blink=1 if .55 < v < .7 else 0)
    elif w < 0:
        W.pose(1.12, -.35, .3 * math.sin(PI * min(1, o / .4)), .98, -.28, 0, (-.9, .5), wide=1, talk=.9, arms=1, step=o * 3)
    else:
        q = ease(w / .2)
        if k in (0, 4):                                             # looks everywhere for the rice / the rest of the car
            W.pose(1.12, -.35, 0, .98, -.28 + .35 * math.sin(w * 6), .05 * q, (math.sin(w * 6), -.5), sad=q, talk=abs(math.sin(w * 11)), arms=.2 + .4 * math.sin(w * 6), step=w * 6)
        elif k == 1:                                                # shy: gets smaller and smaller
            W.pose(1.12 + .25 * q, -.35, 0, .98 - .22 * ease(w / 1.2), -.28 + .5 * q, .10 * q + .02 * math.sin(w * 30), (.8 * q, -.6), sad=q, talk=.2, arms=.95 * q, step=0, blink=1 if .9 < w < 1.1 else 0)
        elif k == 2:                                                # melts
            m = ease(w / 1.5)
            W.pose(1.12, -.35, 0, .98 * (1 + .12 * m), -.28, .08 + .34 * m, (-.2, .3), sad=q, talk=abs(math.sin(w * 6)), arms=-.6 * m, step=0)
        else:                                                       # wants something else
            h = hop(w * 8, .14)
            W.pose(1.12, -.35, h, .98, -.28, .08 * max(0, 1 - h * 9), (-.9, .2), sad=q * .95, talk=abs(math.sin(w * 11)), arms=.8 * abs(math.sin(w * 8)), step=w * 8)
    if k in (2, 3) and o > .3:
        show(steamg, True)
        x0, y0, z0 = (GX + .5, GY + .2, 4.2) if k == 2 else (GX + .7, GY - .3, 2.5)
        for j, s in enumerate(steam):
            u = (o * .7 + j / 7) % 1
            s.location = x0 + .22 * math.sin(u * 7 + j), y0, z0 + 1.7 * u
            s.scale = (max(.02, (.10 + .22 * u) * min(1, (1 - u) * 4)),) * 3
    if k == 1 and o > .2:
        show(noteg, True)
        for j, s in enumerate(notes):
            u = (o * .6 + j / 4) % 1
            s.location = GX - .9 + .62 * j + .15 * math.sin(u * 9), GY - .5, 3.2 + 1.6 * u
            s.scale = (1.25 * min(1, u * 6, (1 - u) * 5) + .01,) * 3
    if k == 2 and w > .1:
        show(dropg, True)
        for j, s in enumerate(drops):
            u = (w * 1.1 + j / 6) % 1
            s.location = 1.12 + (-1, 1)[j % 2] * (.62 + .28 * ((j * .37) % 1)), -1.25, 2.0 - 1.7 * u * u - .1 * (j % 3)
            q = 1.25 * min(1, (1 - u) * 5) + .01
            s.scale = .07 * q, .06 * q, .12 * q                         # (a full-size drop hides the whole country)


def cover():
    pose(round((R[0][2] + .9) * FPS))
    aim((0, -12.2, 3.6), (.05, .2, 3.4), 50, 1.6, (.6, -.6, 1.2))


def solid():
    """Curves become meshes: Blender sometimes drew an arm or a brow (a curve) as a giant ball in the first picture of a scene."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in [o for o in bpy.data.objects if o.type in ("CURVE", "FONT")]:
        n = bpy.data.objects.new(o.name, bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg))
        sc.collection.objects.link(n)
        n.parent, n.location, n.scale = o.parent, o.location, o.scale
        n.rotation_mode, n.rotation_euler = o.rotation_mode, o.rotation_euler
        n.data.polygons.foreach_set("use_smooth", [o.type == "CURVE"] * len(n.data.polygons))
        bpy.data.objects.remove(o)


solid()
K.render(OUT, WIDTH, SAMPLES, FPS, exposure=.22)
if WHICH == "cover":
    cover()
    K.shoot(OUT, "cover.jpg")
else:
    todo = T.get("todo")                                            # only these pictures (after a change), numbered from 0
    for f in K.frames(WHICH, len(todo) if todo and "/" in WHICH else STORY + 12):
        pose(todo[f] if todo and "/" in WHICH else f)
        K.shoot(OUT, f"{f:05d}.jpg")
