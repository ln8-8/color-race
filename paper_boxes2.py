"""Mystery boxes 2: a pop-up book of cut paper, the picture only (paper_boxes2_finish.py adds words and sound).
  python paper_boxes2.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70", "heads" or "cover"
Everything is paper and stands up like a page of a pop-up book. After the story come 24 pictures of the ending, which loop."""
import json
import math
import os
import random
import sys

import bpy

import style_kit as K
from style_kit import PI, aim, area, cube, mat, put, sc, tube, words, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, LOOP = 24, 24
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "paper_boxes2.json")))
T0, R, RUN, TWIST = T["t0"], T["rounds"], T["run"], T["twist"]
STORY = math.ceil(RUN * FPS)
WHO = ["fr", "kr", "mx", "it", "ca", "gb"]
WIN = [False, True, False, False, True, True]
COLS = ["2a7de1", "f7b718", "19a974", "e8384f", "8d4fd3", "ff6f3c"]
SIZE = [.95, 1.02, .95, 1.0, 1.0, 1.42]
BX, BY, MX = -1.12, .35, 1.28
rng = random.Random(12)
_m = {}


def paper(col, emit=0):
    if (col, emit) not in _m:
        _m[col, emit] = mat(col, .92, 0, bump=.22, scale=26, dist=.02, emit=emit)
        next(x for x in _m[col, emit].node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = .15
    return _m[col, emit]


ease = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, u)))   # noqa: E731


def back(u):
    u = min(1, max(0, u)) - 1
    return 1 + 2.7 * u ** 3 + 1.7 * u * u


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


def disc(x, y, z, r, m, t=.07, v=72):
    """A round piece of thick paper which looks at the camera."""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=t, rotation=(PI / 2, 0, 0), vertices=v)
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = .012, 2
    o.location = x, y, z
    return put(o, m, False)


def cut(pts, m, x=0, y=0, z=0, t=.07):
    """Any shape cut out of paper: points (x, z)."""
    return K.poly(pts, t / 2, m, (x, y, z), bev=.008)


def smooth(pts, n=8):
    """A soft line through the points (closed)."""
    out, k = [], len(pts)
    for i in range(k):
        a, b, c, d = (pts[(i + j) % k] for j in (-1, 0, 1, 2))
        for q in range(n):
            u = q / n
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3) for j in (0, 1)))
    return out


def arc(r, a, b, n=24, x=0, z=0, sz=1.0):
    return [(x + r * math.cos(a + (b - a) * k / n), z + sz * r * math.sin(a + (b - a) * k / n)) for k in range(n + 1)]


white, black, cream, gold = paper("fffaf0"), paper("1a1622"), paper("ffedc9"), paper("ffb914")


class Face:
    """A country cut out of paper; its feet are at the origin, so that it can stand up from the ground."""

    def __init__(self, cc, col):
        m = paper(col)
        self.root = empty()
        self.top = empty((0, 0, 1.08), self.root)
        f = mat(None, .92, 0, flag=cc, fs=.49, emit=.06)
        self.eye, self.pupil, self.hand, self.foot, self.brow, self.tear = [], [], [], [], [], []
        for o in (disc(0, .09, 0, 1.10, white, .08), disc(0, 0, 0, 1.0, f, .08)):
            o.parent = self.top
        for s in (-1, 1):
            e = empty((s * .34, -.09, .18), self.top)
            disc(0, 0, 0, .31, white, .06, 48).parent = e
            p = empty((0, -.06, 0), e)
            disc(0, 0, 0, .165, black, .05, 40).parent = p
            disc(-.055, -.04, .06, .05, white, .02, 20).parent = p
            b = group(cut([(-.20, -.035), (.20, -.035), (.20, .045), (-.20, .045)], black, t=.05))
            b.parent = self.top
            h = group(disc(0, 0, 0, .25, white, .06, 40), disc(0, -.05, 0, .20, m, .06, 40))
            h.parent = self.top
            g = group(cut(arc(.36, 0, PI, 20), m, t=.10))
            g.parent = self.root
            q = group(cut(smooth([(0, .20), (.10, -.02), (0, -.13), (-.10, -.02)]), paper("3fb2ff", .15), t=.05))
            q.parent = self.top
            for lst, o in ((self.eye, e), (self.pupil, p), (self.hand, h), (self.foot, g), (self.brow, b), (self.tear, q)):
                lst.append(o)
        self.mouth = group(cut(arc(.32, PI, 2 * PI, 24), paper("5a1020"), t=.05), cut(arc(.17, 0, PI, 16, 0, -.25, .7), paper("ff5a6e"), 0, -.045, 0, .04))
        self.mouth.parent = self.top

    def pose(self, x, y, z, r, look=(0, 0), wide=0.0, talk=.4, blink=0.0, sq=0.0, arms=0.0, lean=0.0, turn=0.0, step=0.0, sad=0.0, lie=0.0, tears=None):
        """lie = 1: flat on the ground, 0: stands."""
        e = self.root
        e.location, e.scale, e.rotation_euler = (x, y, z), (r * (1 + sq * .5), r, r * (1 - sq)), (-lie * PI / 2, lean, turn)
        for k, s in enumerate((-1, 1)):
            q = 1 + .16 * wide
            self.eye[k].scale = q, 1, q * (1 - .92 * blink)
            self.pupil[k].location = look[0] * .12, -.06, look[1] * .12
            self.brow[k].location, self.brow[k].rotation_euler = (s * .36, -.12, .62 + .10 * wide), (0, s * (.42 * sad + .05), 0)
            a = arms + .14 * math.sin(step + k * 2)
            self.hand[k].location = s * 1.22 * math.cos(a * .8), -.14, 1.22 * math.sin(a * .8) - .12
            self.foot[k].location = s * .44, -.12, .0 + .12 * max(0, math.sin(step + k * PI))
            show(self.tear[k], tears is not None and not self.root.children[0].hide_render)
            if tears is not None:
                u = (tears * 1.5 + .5 * k) % 1
                self.tear[k].location, self.tear[k].scale = (s * (.42 + .22 * u), -.18, .05 - .85 * u), (min(1, u * 5) * 1.1,) * 3
        self.mouth.location, self.mouth.scale = (0, -.08, -.26 - .24 * (sad > .5)), (1 - .25 * sad, 1, (.45 + .75 * talk) * (-1 if sad > .5 else 1))


face = [Face(cc, c) for cc, c in zip(WHO, ("2f55c8", "d23a4e", "0f9a5a", "20a04c", "e0342e", "2b3f9a"))]


class Box:
    """A paper box with two flaps."""

    def __init__(self, k):
        m, d = paper(COLS[k]), paper("4a2a22")
        s, h, t = 1.5, 1.42, .05
        self.root = empty()
        p = [cube((0, -s / 2, h / 2), (s, t, h), m, .01), cube((0, s / 2, h / 2), (s, t, h), m, .01), cube((-s / 2, 0, h / 2), (t, s, h), m, .01), cube((s / 2, 0, h / 2), (t, s, h), m, .01), cube((0, 0, .06), (s - .1, s - .1, .04), d, 0)]
        p += [disc(0, -s / 2 - .06, .70, .50, cream, .05), words("?", .95, paper(COLS[k]), (0, -s / 2 - .11, .70), .02, .005)]
        n = 11                                                      # a border of small paper scallops
        p += [disc(-s / 2 + s * (i + .5) / n, -s / 2 - .035, h - .10, .085, cream, .03, 20) for i in range(n)]
        for o in p:
            o.parent = self.root
        self.flap = []
        for q in (-1, 1):
            f = empty((q * s / 2, 0, h + .02), self.root)
            cube((-q * s / 4, 0, .02), (s / 2 - .01, s + .06, .05), m, .01).parent = f
            cube((-q * s / 4, 0, .055), (s / 2 - .01, .26, .03), cream, .005).parent = f
            self.flap.append(f)
        bow = [cut(smooth([(0, 0), (q * .28, .34), (q * .66, .36), (q * .60, .04), (q * .26, -.02)]), cream, 0, -.02 * q, .08, .05) for q in (-1, 1)] + [disc(0, -.08, .13, .13, gold, .05, 32)]
        self.bow = group(*bow)
        self.bow.parent = self.root

    def pose(self, x, y, z, size, shake=0.0, o=-1.0, puff=0.0, rattle=0.0, lie=0.0):
        e = self.root
        e.location, e.scale, e.rotation_euler = (x + .03 * shake, y, z), (size * (1 + puff * .5), size, size * max(.02, 1 - puff) * max(.03, 1 - lie)), (0, .06 * shake, .03 * shake)
        u = back(o / .3) if o > 0 else 0
        for q, f in zip((-1, 1), self.flap):
            f.rotation_euler = 0, q * (2.15 * u + rattle), 0
        v = max(0, o)
        self.bow.location, self.bow.rotation_euler = (.5 * v * 2, .6 * v, 1.46 + rattle * .4 + 7 * v - 9 * v * v), (0, v * 9, 0)
        if o > .85:
            show(self.bow, False)


# ---------------------------------------------------------------- the pages behind
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, 0))
put(bpy.context.object, paper("f6c98a"), False)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 8.4, 10), rotation=(PI / 2, 0, 0))
put(bpy.context.object, paper("29b3b0"), False)
turned = lambda p, a: [(x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)) for x, z in p]   # noqa: E731
sun = group(*[cut(turned([(-.24, 2.05), (.24, 2.05), (0, 2.95)], 2 * PI * k / 16), gold) for k in range(16)], disc(0, -.10, 0, 1.95, paper("ffc400"), .08, 96), disc(0, -.2, 0, 1.55, paper("ffdc4a"), .08, 96), loc=(0, 7.7, 5.0))


def hill(col, y, h, w, ph, amp=.35):
    pts = [(-9 + .3 * i, h + amp * math.sin(i * .3 * w + ph) + .4 * amp * math.sin(i * .3 * w * 2.3 + ph * 2)) for i in range(61)]
    return cut([(-9, -.2), *pts, (9, -.2)], paper(col), 0, y, 0, .10)


hill("ff8f5a", 7.0, 3.2, .75, .6, .7), hill("f2566b", 6.2, 2.35, .95, 2.2, .55), hill("a93a84", 5.4, 1.55, 1.1, 4.4, .42), hill("5a2d82", 4.6, .75, 1.3, 1.0, .25)


def tree(x, y, s, col):
    g = group(cube((0, 0, .3), (.14, .06, .6), paper("6a3b20"), 0), *[cut([(-.62 + .13 * k, 0), (.62 - .13 * k, 0), (0, .95)], paper(col), 0, -.05 * k, .45 + .48 * k, .05) for k in range(3)], loc=(x, y, 0))
    g.scale = s, s, s
    return g


trees = [tree(x, y, s, c) for x, y, s, c in ((-3.1, 4.0, 1.15, "0f8f7c"), (-2.35, 3.7, .8, "14a88f"), (3.15, 4.0, 1.25, "0f8f7c"), (2.4, 3.6, .75, "14a88f"))]


def cloud(x, y, z, s):
    g = group(*[disc(a, b, c, d, white, .07, 48) for a, b, c, d in ((-.75, 0, 0, .42), (-.2, -.05, .22, .55), (.42, .02, .12, .48), (.9, -.04, -.04, .34))], cube((.05, -.02, -.22), (1.75, .07, .38), white, .02), cube((0, .06, 3.4), (.02, .02, 6.4), cream, 0), loc=(x, y, z))
    g.scale = s, s, s
    return g


clouds = [cloud(-2.55, 6.4, 6.4, .95), cloud(2.7, 6.1, 5.7, .85), cloud(-2.9, 5.7, 4.2, .55), cloud(2.9, 6.6, 7.9, .8)]


# ---------------------------------------------------------------- the presents, round 0, 0, 0, about 1.7 high or wide
def make_sock():
    q = smooth([(-.42, .85), (.22, .85), (.22, .1), (.36, -.22), (.86, -.36), (.92, -.66), (.55, -.82), (-.02, -.74), (-.38, -.42), (-.42, .1)])
    p = [cut(q, white, t=.09)]
    p += [cube((-.10, -.06, z), (.60, .04, .16), paper("3a66e8"), .005) for z in (.42, .08)]
    p += [cube((-.10, -.08, .80), (.80, .08, .28), paper("3a66e8"), .02), cut(smooth([(.48, -.30), (.86, -.36), (.92, -.66), (.55, -.80)]), paper("3a66e8"), 0, -.06, 0, .05), disc(.02, -.07, -.42, .12, black, .04, 32), disc(.02, -.09, -.42, .09, paper("f2b48a"), .04, 32)]
    return group(*p)


def make_robot():
    g, d, r = paper("9fb4c8"), paper("56697d"), paper("ff4f5e")
    p = [cube((0, 0, -.22), (.95, .10, .85), g, .03), cube((0, -.07, -.20), (.66, .05, .50), d, .02), cube((0, -.02, .55), (.82, .12, .58), g, .03), cube((0, 0, .92), (.05, .05, .22), d, 0), disc(0, -.02, 1.06, .10, r, .06, 32), cube((0, -.10, .42), (.42, .04, .08), d, .01)]
    for s in (-1, 1):
        p += [disc(s * .19, -.10, .63, .15, white, .04, 32), disc(s * .19, -.13, .63, .08, black, .04, 24), cube((s * .62, 0, -.10), (.18, .08, .62), d, .02), disc(s * .62, -.04, -.46, .14, r, .06, 32), cube((s * .24, 0, -.80), (.24, .10, .36), d, .02), cube((s * .27, -.05, -.98), (.38, .14, .12), r, .02)]
        p.append(disc(s * .47, .02, .56, .12, r, .06, 32))
    p += [disc(-.18 + .18 * k, -.11, -.10, .065, paper(c), .04, 20) for k, c in enumerate(("ffd23f", "35d06a", "ff4f5e"))] + [cube((0, -.10, -.34), (.46, .04, .08), paper("7fe3ff", .3), .01)]
    return group(*p)


def make_banana():
    q = smooth([(-.95, .42), (-.62, -.22), (.02, -.55), (.62, -.40), (.98, .22), (.92, .36), (.50, .08), (0, -.02), (-.45, .16), (-.78, .55)])
    return group(cut(q, paper("ffd52e"), t=.09), cut(smooth([(-.80, .28), (-.55, -.12), (.02, -.40), (.60, -.26), (.86, .16), (.52, -.10), (.02, -.26), (-.46, -.02)]), paper("f2b20f"), 0, -.06, 0, .04),
                 cut([(-1.02, .40), (-.80, .56), (-.84, .72), (-1.04, .66)], paper("7a4a1c"), 0, -.03, 0, .10), cut([(.90, .20), (1.04, .30), (.95, .42), (.86, .36)], paper("7a4a1c"), 0, -.03, 0, .10), disc(.05, -.08, -.30, .13, paper("e8384f"), .03, 32))


def make_umbrella():
    r, d = paper("e8384f"), paper("ff8d9a")
    p = []
    for k in range(5):                                              # one piece is gone, one hangs down
        if k == 3:
            continue
        a, b = PI - k * PI / 5, PI - (k + 1) * PI / 5
        m = (a + b) / 2
        g = cut([(0, 0), *arc(1.02, a, b, 10), (.80 * math.cos(m), .80 * math.sin(m) - .02)][:12], (r, d)[k % 2], 0, -.03 * (k % 2), .12, .05)
        if k == 4:
            g.location, g.rotation_euler = (.12, -.10, -.02), (PI / 2, .75, 0)
        p.append(g)
    p += [tube([(0, .04, 1.05), (0, .04, 1.05), (0, .04, 0), (.03, .04, -.75), (.03, .04, -.75)], .035, black), tube([(.03, .04, -.75), (.03, .04, -.75), (.03, .04, -1.0), (.20, .04, -1.08), (.34, .04, -.98), (.34, .04, -.86), (.34, .04, -.86)], .055, paper("7a4a1c")),
          tube([(0, .02, .12), (0, .02, .12), (.45, .0, .78), (.55, .0, .62), (.55, .0, .62)], .022, black), tube([(0, .02, .12), (0, .02, .12), (.62, .0, .62), (.85, .0, .70), (.85, .0, .70)], .022, black)]
    return group(*p)


def make_crown():
    q = [(-.92, -.50), (.92, -.50), (1.05, .55), (.52, .10), (0, .85), (-.52, .10), (-1.05, .55)]
    p = [cut(q, gold, t=.10), cube((0, -.08, -.42), (1.90, .06, .26), paper("ff9d0a"), .02)] + [disc(x, -.06, z, .13, paper(c), .06, 32) for x, z, c in ((-1.05, .60, "e8384f"), (0, .92, "2a7de1"), (1.05, .60, "e8384f"))]
    p += [disc(x, -.13, -.42, .10, paper(c), .04, 28) for x, c in ((-.66, "19a974"), (-.22, "e8384f"), (.22, "2a7de1"), (.66, "19a974"))] + [cut([(0, .26), (.18, 0), (0, -.26), (-.18, 0)], paper("7fe3ff"), 0, -.09, .12, .05)]
    return group(*p)


def make_key():
    p = [cut([*arc(.44, 0, 2 * PI, 40, -.55)], gold, t=.10), disc(-.55, -.07, 0, .22, paper("a93a84"), .05, 40), cube((.32, 0, 0), (1.05, .10, .19), gold, .02), cube((.62, 0, -.20), (.16, .10, .32), gold, .02), cube((.84, 0, -.16), (.16, .10, .24), gold, .02), disc(-.55, -.11, 0, .10, white, .04, 24)]
    return group(*p)


def make_castle():
    a, b, c = paper("e9dcf5"), paper("c9b2e6"), paper("e8384f")
    p = []

    def tower(x, y, w, h, m, roof=True):
        p.append(cube((x, y, h / 2), (w, .10, h), m, .01))
        n = 3
        p.extend(cube((x - w / 2 + w * (i + .5) / n, y, h + .10), (w / n * .6, .10, .22), m, .005) for i in range(n))
        if roof:
            p.append(cut([(-w * .68, 0), (w * .68, 0), (0, w * 1.5)], c, x, y - .04, h + .16, .06))
            p.append(cube((x, y, h + w * 1.5 + .4), (.04, .04, .6), black, 0))
            p.append(cut([(0, 0), (.5, .16), (0, .32)], gold, x, y, h + w * 1.5 + .38, .04))
        p.append(cut([(-.11, -.2), (.11, -.2), *arc(.11, 0, PI, 10, 0, .06)], black, x, y - .08, h * .72, .04))

    tower(-1.9, .1, .85, 3.2, b), tower(1.9, .1, .85, 3.2, b), tower(0, .2, 1.2, 4.0, b)
    tower(-1.05, -.1, .8, 2.5, a), tower(1.05, -.1, .8, 2.5, a)
    p.append(cube((0, -.25, .85), (3.0, .10, 1.7), a, .01))
    p.extend(cube((-1.35 + .45 * i, -.25, 1.8), (.26, .10, .22), a, .005) for i in range(7))
    p.append(cut([(-.42, 0), (.42, 0), *arc(.42, 0, PI, 16, 0, .75)], paper("7a4a1c"), 0, -.33, 0, .05))
    return group(*p)


items = [make_sock(), make_robot(), make_banana(), make_umbrella(), make_crown(), make_key()]
castle = make_castle()
boxes = [Box(k) for k in range(6)]
moth = [group(cut(smooth([(0, -.05), (s * .30, .30), (s * .52, .12), (s * .34, -.10), (s * .30, -.32), (s * .06, -.14)]), paper("b9a7c9"), t=.03)) for s in (-1, 1)]
mothb = group(*moth, cube((0, -.02, 0), (.07, .07, .42), black, .02))
green, pale = paper("3fae5c"), paper("d8f5d6")
bills = [group(cube((0, 0, 0), (1.05, .03, .54), pale, .005), cube((0, -.006, 0), (.95, .035, .44), green, .005), words("$100", .32, pale, (0, -.035, 0), .004, .002)) for _ in range(6)]
bits = [paper(c, .12) for c in ("ff3a4a", "ffd23a", "ffffff", "41c0ff", "35d06a")]
confetti = [(cube((0, 0, 0), (.17, .012, .11), bits[k % 5], 0), rng.uniform(-2.3, 2.3), rng.uniform(3.2, 6.6), rng.uniform(-1.4, 1.2), rng.uniform(4, 11)) for k in range(80)]
rain = [cut(smooth([(0, .18), (.08, -.02), (0, -.11), (-.08, -.02)]), paper("4fc0ff", .1), t=.04) for _ in range(9)]
rainm = group(*rain)
glint = [group(cut([(0, .26), (.05, .05), (.26, 0), (.05, -.05), (0, -.26), (-.05, -.05), (-.26, 0), (-.05, .05)], paper("ffffff", 1.2), t=.03)) for _ in range(5)]

# ---------------------------------------------------------------- light: one strong lamp from the left, so that every sheet throws a shadow
world("ffe6cc", .55)
area((-5.5, -8, 9.5), (0, 1, 2), 1.6, 1750, "fff2dd")
area((6, -7, 4), (0, 0, 2), 4, 330, "ffd0e6")
area((-3, 1.5, 9), (0, 7, 4), 2, 520, "fff0d0")
K.solid()
rain = list(rainm.children)


def quiet():
    for root in (*items, castle, mothb, rainm, *[b.root for b in boxes], *[b.root for b in face], *bills, *glint, *[c[0] for c in confetti]):
        show(root, False)


def hopping(t, sp, h):
    s = abs(math.sin(t * sp))
    return h * s, .10 * max(0, 1 - s * 4)


def winks(t, k):
    return max(0, 1 - abs((t + k * .7) % 1.9 - .9) / .07)


def look_at(p=(0, -12.4, 3.5), q=(0, .4, 3.0)):
    aim((p[0], p[1], p[2] - .36), (q[0], q[1], q[2] - .36), 49, 5.6, (0, -.2, 1.5))


def crowd():
    for k, b in enumerate(face):
        show(b.root, True)
        yield k, b, (-1.86 + .745 * k, -1.45 - .3 * (k % 2), .02, .37)


SPOTS = [(-1.1, 0), (0, 0), (1.1, 0), (-.56, 1), (.56, 1), (0, 2)]


def intro(t):
    look_at((0, -12.4 + .5 * ease(t / T0), 3.5))
    pay = T0 * .6
    for k, g in enumerate(boxes):                                   # the boxes unfold, one on the other
        u = (t + .5 - .13 * k) / .3
        if u <= 0:
            continue
        x, row = SPOTS[k]
        show(g.root, True)
        sway = .05 * row * math.sin(t * 3.2)
        g.pose(x + sway, .75, .02 + .93 * row, .64 if k < 5 else 1.02, shake=.35 * math.sin(t * 18 + k * 2), lie=1 - back(u), rattle=.05 * abs(math.sin(t * 12 + k)))
    for k, b, (x, y, z, r) in crowd():
        h, q = hopping(t + k * .23, 6.5, .17)
        w = (t - pay - .05 * k) / .6                                # everybody pays
        b.pose(x, y, z + h, r, (-.25 * (k - 2.5) * .8, .7), blink=winks(t, k), talk=abs(math.sin(t * 9 + k)), sq=q, wide=.5 * (0 < w < 1.5), arms=.5, step=t * 9 + k, lie=max(0, 1 - back((t + .35 - .05 * k) / .35)))
        if 0 < w < 1:
            show(bills[k], True)
            bills[k].location = x + (SPOTS[k][0] - x) * w, -1.95 + 2.2 * w, .9 + 3.4 * w - 2.3 * w * w
            bills[k].rotation_euler, bills[k].scale = (.3 * math.sin(w * 9), w * 2 * PI, .3), (.75 * (1 - .35 * w),) * 3


def ending(u):
    """u = 0...1, one loop."""
    look_at()
    show(castle, True)
    castle.location, castle.scale, castle.rotation_euler = (0, 3.2, 0), (.80,) * 3, (0, 0, 0)
    for k, b, (x, y, z, r) in crowd():
        a = 2 * PI * (u + k / 6)
        h = .34 * abs(math.sin(a))
        b.pose(x, y, z + h, r, (.35 * math.sin(a), .25), talk=abs(math.sin(a)), lean=.06 * math.sin(a), sq=.10 * max(0, 1 - h * 9), arms=.5 + .5 * abs(math.sin(a)), step=a)


def play(k, t):
    a, opn, cash, end = R[k]
    v, o, re = t - a, t - opn, t - cash
    win, last, size, me, gift, item = WIN[k], k == 5, SIZE[k], face[k], boxes[k], items[k]
    near = max(0, 1 - (opn - t) / .9) if o < 0 else 0
    z = ease(re / .5) * (0 if last else 1)
    e = .05 * math.exp(-max(0, o) * 8) * (o > 0)
    look_at((.16 * z + e * math.sin(o * 70), -12.4 + .4 * near + .9 * z, 3.5 - .3 * z + e * math.cos(o * 60)), (.08 * z, .4, 3.0 - .05 * z))
    bx = BX - .12 * last
    # the box unfolds from the page
    up = back(v / .4)
    shake = (.12 * (v > .5) + near) * math.sin(t * 46) if o < 0 else 0
    puff = .14 * math.exp(-o * 7) * math.cos(o * 20) if o > 0 else 0
    show(gift.root, True)
    gift.pose(bx, BY + .25 * last, .02 + .12 * near * abs(math.sin(t * 23)) * (o < 0), size, shake, o, puff, .10 * near * abs(math.sin(t * 23 + .5)), 1 - up)
    # the present
    top = 1.45 * size
    late = o - TWIST if last else o                                 # the last box looks empty first
    if last and 0 < o:
        show(mothb, True)                                           # only a moth lives in it
        mothb.location = bx + .25 * math.sin(o * 5) + .1, BY - .9, 1.8 + 1.15 * o
        mothb.rotation_euler, mothb.scale = (0, .3 * math.sin(o * 7), 0), (1.25,) * 3
        for s, w in zip((-1, 1), moth):
            w.rotation_euler = 0, 0, s * 1.1 * abs(math.sin(o * 22))
    if late > 0:
        show(item, True)
        s = back(late / .45)
        wob = .5 * math.exp(-late * 3) * math.sin(late * 13)
        hz = (3.02, 2.95, 2.82, 3.02, 2.90, 3.32)[k]
        item.location = bx + .02, BY - .30, top * .5 + (hz - top * .5) * s + .05 * math.sin(t * 3.4) * (late > .5)
        item.scale = (max(.05, (.35 + .65 * s) * (.88, .86, .90, .88, .80, .80)[k]),) * 3
        item.rotation_euler = 0, wob + (.10, .06, .12, .08, .06, -.25)[k] * math.sin(t * 2.6), .42 * math.sin(t * 2.0 + 1) + 2 * PI * (1 - ease(late / .5))
        if win:
            for j, w in enumerate(glint):
                show(w, True)
                x, zz = ((-.95, .75), (.92, .95), (-.1, 1.25), (.98, -.2), (-1.0, -.3))[j]
                w.location, w.scale, w.rotation_euler = (bx + x, BY - .9, hz + zz), (max(.001, 1.3 * max(0, math.sin(t * 5.2 + j * 1.9))),) * 3, (0, t * 1.2 + j, 0)
        if k == 3:                                                  # it rains on the umbrella and on its owner
            show(rainm, True)
            for j, w in enumerate(rain):
                u = (late * 1.5 + j * .37) % 1
                w.location = -2.2 + .55 * j, -1.35, 4.35 - 3.2 * u
        if last:                                                    # the castle stands up behind everybody
            u = back((late - .55) / .6)
            if late > .55:
                show(castle, True)
                castle.location, castle.scale, castle.rotation_euler = (.35, 3.2, 0), (.80,) * 3, (-(1 - u) * PI / 2, 0, 0)
    # the money
    w = (v - .5) / .42
    if 0 < w < 1:
        show(bills[0], True)
        bills[0].location = MX - .8 + (bx - MX + .8) * w, -1.1 + 1.0 * w, 1.5 + 5.6 * w * (1 - w) + .5 * w * size
        bills[0].rotation_euler, bills[0].scale = (.2, -w * 2 * PI, .2), (1.1 - .7 * w * w,) * 3
    # the country
    show(me.root, True)
    q = dict(x=MX, y=-.35, z=.02, r=.97, turn=-.16, step=t * 7)
    blink = max(0, 1 - abs(v - 1.0) / .07, 1 - abs(re + .06) / .08)
    if o < 0:                                                       # stands up from the page, pays, cannot stand still
        h, s = hopping(v, 7.2, .18)
        me.pose(**{**q, "z": .02 + h}, look=(-.8, .1 + .3 * last), blink=blink, talk=.3 + .5 * near, sq=s, wide=.7 * near, arms=.2 + .6 * near, lie=1 - back(v / .38), lean=-.05 + .04 * math.sin(v * 7.2))
    elif last and late < 0:                                         # empty?!
        me.pose(**q, look=(-.8, .2), wide=1, sad=ease((o - .25) / .2), talk=.5, blink=1 if .55 < o < .65 else 0, arms=-.1, lean=-.08)
    elif re < 0:
        u = min(1, max(0, late) / .5)
        me.pose(**{**q, "z": .02 + 1.6 * u * (1 - u)}, look=(-.8, .85), wide=1, blink=0, talk=1, arms=.9 * ease(late / .2), lean=-.10 * ease(late / .3))
    elif win:                                                       # jumps for joy
        h = .55 * abs(math.sin(re * 6.6))
        me.pose(**{**q, "z": .02 + h}, look=(-.5 + .5 * math.sin(re * 5), .2), wide=.6, talk=1, sq=.14 * max(0, 1 - h * 6), arms=.95, lean=.13 * math.sin(re * 6.6))
    else:
        s = ease(re / .3)
        sob = abs(math.sin(re * 8.5)) * s
        me.pose(**{**q, "x": MX + .012 * math.sin(re * 50) * s}, look=(-.75 + .75 * ease((re - .55) / .25), .8 - .9 * ease((re - .55) / .25)), sad=s, wide=.3 * s, blink=blink, talk=.3 + .5 * sob, tears=re if re > .15 else None, sq=.10 * s + .04 * sob, arms=-.25 * s, lean=-.10 + .10 * s)
    if not (last and late > .3):
        for n, j in enumerate(((k + 2) % 6, (k + 4) % 6)):          # two others watch from the hill
            b = face[j]
            show(b.root, True)
            h, s = hopping(t + n * .9, 11 if re > .15 and not win else 5.2, .10)
            b.pose(.10 + 2.25 * n, 3.4, .75 + h, .46, (-.5 - .4 * n, -.5), blink=winks(t, n), talk=1 if re > .15 and win else abs(math.sin(t * 13 + n)), wide=.8 * ease(o / .2), sq=s, arms=.3, step=t * 6 + n)
    if win and re > 0:
        for c, vx, vz, y, w in confetti:
            show(c, True)
            c.location, c.rotation_euler = (.1 + vx * min(re, .9) * 1.3, y - .9, max(.06, 1.6 + vz * re - 3.4 * re * re)), (re * w, re * w * .7, w)


def pose(f):
    quiet()
    t = f / FPS
    sun.rotation_euler = 0, 2 * PI / 16 * (t if f < STORY else (f - STORY) / LOOP), 0
    for k, c in enumerate(clouds):
        c.rotation_euler = 0, .03 * math.sin((t if f < STORY else 0) * 1.4 + k), 0
    if f >= STORY:
        ending((f - STORY) / LOOP)
    elif t < T0:
        intro(t)
    else:
        play(max(k for k in range(6) if R[k][0] <= t), t)


def heads():
    """Little faces for the score at the top: happy and sad, on nothing."""
    for o in sc.objects:
        o.hide_render = o.type not in ("LIGHT", "CAMERA")
    sc.render.film_transparent, sc.render.resolution_x, sc.render.resolution_y = True, 200, 200
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    aim((0, -14, 1.2), (0, 0, 1.02), 200, 64)
    for b, cc in zip(face, WHO):
        for mood in ("happy", "sad"):
            for q in face:
                show(q.root, False)
            show(b.root, True)
            b.pose(0, 0, 0, .98, look=(0, 0) if mood == "happy" else (0, -.6), sad=mood == "sad", talk=.8, tears=.3 if mood == "sad" else None)
            K.shoot(OUT, f"{cc}_{mood}.png")


def cover():
    quiet()
    look_at()
    for k, x, y, z, s in ((5, 0, .9, .02, 1.75),):
        show(boxes[k].root, True)
        boxes[k].pose(x, y, z, s)
    for k, x, r, lx in ((3, -1.55, .62, .6), (4, 1.55, .62, -.6), (0, 0, .70, 0)):
        show(face[k].root, True)
        face[k].pose(x, -1.3 - .3 * (k == 0), .02, r, (lx, .9), wide=1, talk=1.1, arms=.7)


K.render(OUT, WIDTH, SAMPLES, FPS, exposure=-.35)
sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"       # paper keeps its clean colours
if WHICH == "heads":
    heads()
elif WHICH == "cover":
    cover()
    K.shoot(OUT, "cover.jpg")
else:
    for f in K.frames(WHICH, STORY + LOOP):
        pose(f)
        K.shoot(OUT, f"{f:05d}.jpg")
