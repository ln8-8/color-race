"""Mystery boxes in plush 3D, the picture only (plush_boxes_finish.py adds words and sound).
  python plush_boxes.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70", "heads" or "cover"
The times come from plush_boxes.json. After the story come 24 frames of the ending, which loop."""
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

import plush_kit as K
from plush_kit import Ball, aim, back, cube, ease, empty, hopping, mat, put, rgb, sc, sphere, tube

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, LOOP = 24, 24
T = json.load(open(os.path.join(K.HERE, "plush_boxes.json")))
T0, R, RUN = T["t0"], T["rounds"], T["run"]
STORY = math.ceil(RUN * FPS)
WHO = ["de", "jp", "us", "br", "in", "am"]
WIN = [False, True, False, False, True, True]
COLS = ["e0262e", "2f7bff", "8a4bff", "16a36a", "e84aa8", "19b5c9"]
SIZE = [.97, 1.02, 1.04, 1.0, .92, .40]
BX, BY, MX = -1.12, .45, 1.22                                       # the box; the country
FONT = bpy.data.fonts.load(os.path.join(K.HERE, "assets", "font.otf"))
PI = math.pi


def words(s, size, m, depth=.03):
    cu = bpy.data.curves.new("w", "FONT")
    cu.body, cu.font, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = s, FONT, size, depth, .012, 3
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.materials.append(m)
    o = bpy.data.objects.new("w", cu)
    sc.collection.objects.link(o)
    o.rotation_euler = PI / 2, 0, 0
    return o


def cyl(loc, r, h, m, rot=(0, 0, 0), bev=.02):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=64)
    o = bpy.context.object
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = bev, 4
    return put(o, m)


def group(*parts):
    e = empty()
    for p in parts:
        p.parent = e
    return e


def show(root, on):
    for o in (root, *root.children_recursive):
        o.hide_render = not on


# ---------------------------------------------------------------- boxes
gold, cream = mat("gold2", "ffc93a", .35, coat=.5, sheen=.3)[0], mat("cream", "fffaf0", .4, coat=.4, emit=.15)[0]


class Gift:
    def __init__(self, k):
        paper, dark = mat("p%d" % k, COLS[k], .38, coat=.45)[0], mat("i%d" % k, "4a1520", .8)[0]
        s, t = 1.55, .07
        body = [cube((x, y, .78), (a + t, b + t if b == t else b, 1.5), paper, .025) for x, y, a, b in ((0, -s / 2, s, t), (0, s / 2, s, t), (-s / 2, 0, t, s), (s / 2, 0, t, s))]
        body.append(cube((0, 0, .1), (s, s, .08), dark, .01))
        q = words("?", 1.35, cream, .05)
        q.location = 0, -s / 2 - .09, .72
        lid = [cube((0, 0, 0), (s + .24, s + .24, .34), paper, .04), cube((0, 0, 0), (.36, s + .29, .37), gold, .02), cube((0, 0, 0), (s + .29, .36, .37), gold, .02)]
        for g in (-1, 1):
            lid.append(tube([(0, 0, .18), (g * .25, 0, .62), (g * .72, 0, .72), (g * .78, 0, .36), (g * .3, 0, .2), (0, 0, .18)], .085, gold))
        lid.append(sphere((0, 0, .24), (.17, .15, .13), gold, 32))
        self.lid, self.root = group(*lid), group(*body, q)
        self.lid.parent = self.root
        self.moving = [self.root, self.lid]

    def pose(self, x, y, z, size, shake=0.0, o=-1.0, puff=0.0, rattle=0.0):
        """o = seconds since it opened."""
        self.root.location, self.root.rotation_euler = (x + .03 * shake, y, z), (0, .07 * shake, .03 * shake)
        self.root.scale = size * (1 + puff * .5), size * (1 + puff * .5), size * (1 - puff)
        if o < 0:
            self.lid.location, self.lid.rotation_euler = (.05 * shake, 0, 1.64 + rattle), (.03 * shake, .1 * shake, .03 * shake)
        else:                                                       # flies up and lands behind the box
            u = min(1, o / .62)
            self.lid.location = -.62 * ease(u), 1.35 * ease(u), 1.64 + 4.6 * u * (1 - u) - .6 * u + .1 * math.exp(-max(0, o - .62) * 9) * abs(math.sin(max(0, o - .62) * 16))
            self.lid.rotation_euler = .95 * u + 2 * PI * ease(u) - 2 * PI * (u >= 1), -.18 * u, .12 * u


# ---------------------------------------------------------------- the presents, round 0, 0, 0, about 1.8 high or wide
def make_sock():
    sm, b, n, l = mat("sock", None, .95, sheen=.7)
    tc, w = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexWave")
    w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Phase Offset"].default_value = "Z", .62, 1.2
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT"
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = rgb("f6efe0"), .55, rgb("2f6fe0")
    kn, u = n.new("ShaderNodeTexWave"), n.new("ShaderNodeBump")
    kn.bands_direction, kn.inputs["Scale"].default_value, kn.inputs["Distortion"].default_value, kn.inputs["Detail Scale"].default_value = "Z", 9, 2, 6
    u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = .6, .04
    for a, c in ((tc.outputs["Object"], w.inputs[0]), (w.outputs["Fac"], r.inputs[0]), (r.outputs[0], b.inputs["Base Color"]), (tc.outputs["Object"], kn.inputs[0]), (kn.outputs["Fac"], u.inputs["Height"]), (u.outputs["Normal"], b.inputs["Normal"])):
        l.new(a, c)
    e = group(tube([(0, 0, 1.25), (0, 0, 1.2), (0, 0, .75), (0, 0, .3), (.02, 0, -.08), (.2, 0, -.34), (.52, 0, -.42), (.84, 0, -.42), (.92, 0, -.42)], .34, sm, [1, 1, .94, .9, .98, 1.05, 1, .86, .45]),
              tube([(0, 0, 1.18), (0, 0, 1.2), (0, 0, 1.42), (0, 0, 1.44)], .39, mat("cuff", "f6efe0", .95, sheen=.7, bump=.8, scale=20)[0]),
              sphere((.86, 0, -.42), (.33, .32, .32), mat("toe", "2f6fe0", .95, sheen=.7, bump=.8, scale=20)[0], 48),
              sphere((.02, -.335, .02), (.1, .03, .1), mat("hole", "f0b48c", .6, sss=.3)[0], 24))
    for o in e.children:
        o.location += Vector((-.25, 0, -.35))
    return e


def make_pad():
    w, d = mat("padw", "f4f6fc", .3, coat=.5)[0], mat("padd", "262b40", .4, coat=.3)[0]
    p = [sphere((0, 0, .08), (.98, .30, .46), w)]
    for s in (-1, 1):
        p.append(tube([(s * .55, 0, .15), (s * .6, 0, .12), (s * .82, -.02, -.25), (s * .9, -.02, -.62), (s * .9, -.02, -.66)], .30, w, [1.1, 1.15, 1.0, .75, .35]))
        p.append(cyl((s * .32, -.30, -.10), .17, .16, d, (PI / 2, 0, 0)))
        p.append(sphere((s * .32, -.42, -.10), (.15, .07, .15), mat("stick", "4a5273", .5)[0], 32))
        p.append(cube((s * .62, .02, .50), (.42, .22, .14), d, .05))
    p += [cube((-.60, -.29, .20), (.36, .10, .12), d, .03), cube((-.60, -.29, .20), (.12, .10, .36), d, .03)]
    for k, c in enumerate(("ff4b6a", "35d06a", "3aa0ff", "ffd23a")):
        p.append(sphere((.60 + .15 * math.cos(k * PI / 2), -.27, .20 + .15 * math.sin(k * PI / 2)), (.075, .07, .075), mat("b" + c, c, .25, coat=.6, emit=.3)[0], 24))
    p.append(sphere((0, -.27, .28), (.07, .04, .07), mat("lamp", "58d6ff", .3, emit=4)[0], 24))
    return group(*p)


def make_fry():
    f = cube((0, 0, 0), (.44, .40, 2.0), mat("fry", "ffb400", .55, sss=.1, bump=.5, scale=6, emit=.22)[0], .07)
    end = mat("fryend", "c9720c", .6, bump=.6, scale=9)[0]
    for o in (a := [cube((0, 0, s * .96), (.40, .36, .13), end, .05) for s in (-1, 1)]):
        o.name = "end"
    return group(f, *a)


def make_football():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1)
    o = bpy.context.object
    put(o, mat("leather", "f7f7f4", .45, coat=.2, bump=.15, scale=30)[0])
    o.data.materials.append(mat("patch", "1c1e28", .45, coat=.2)[0])
    g = (1 + 5 ** .5) / 2
    pts = [Vector(p).normalized() for a in (-1, 1) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))]
    for f in o.data.polygons:
        c = Vector(f.center).normalized()
        p = max(pts, key=c.dot)
        near = max((q for q in pts if q is not p and q.dot(p) > .3), key=c.dot)
        d = math.acos(min(1, c.dot(p)))
        ax = (near - p * near.dot(p)).normalized()
        q = c - p * c.dot(p)
        a = math.acos(max(-1, min(1, q.normalized().dot(ax)))) if q.length > 1e-6 else 0
        if d * math.cos(a) < .30:                                   # a pentagon round each of the 12 points
            f.material_index = 1
    for v in o.data.vertices:                                       # no air: sunk, with folds
        x, y, z = v.co
        r = math.hypot(x, y)
        a = math.atan2(y, x)
        v.co.z = z * .42 - (z > 0) * .42 * max(0, 1 - (r / .78) ** 2) + .045 * math.sin(a * 5 + 1) * r + .02 * math.sin(a * 11) * r
        k = 1.08 + .05 * math.sin(a * 3)
        v.co.x, v.co.y = x * k, y * k
    return group(o)


def make_ring():
    g = mat("ringg", "ffb92e", .16, metal=1)[0]
    bpy.ops.mesh.primitive_torus_add(major_radius=.60, minor_radius=.115, location=(0, 0, -.38), rotation=(PI / 2, 0, 0), major_segments=96, minor_segments=24)
    t = put(bpy.context.object, g)
    vs, fs, n = [(0, 0, -.62)], [], 10
    for r, z in ((.62, 0), (.40, .24)):
        vs += [(r * math.cos(2 * PI * k / n), r * math.sin(2 * PI * k / n), z) for k in range(n)]
    for k in range(n):
        q = (k + 1) % n
        fs += [(0, 1 + q, 1 + k), (1 + k, 1 + q, 1 + n + q, 1 + n + k)]
    fs.append(tuple(range(1 + n, 1 + 2 * n)))
    me = bpy.data.meshes.new("gem")
    me.from_pydata(vs, [], fs)
    o = bpy.data.objects.new("gem", me)
    sc.collection.objects.link(o)
    tints = [mat("gem%d" % k, c, .05, coat=1, emit=e)[0] for k, (c, e) in enumerate((("9fe8ff", .5), ("5cc4f5", .4), ("dff8ff", .7), ("7fd6ff", .5)))]
    for m in tints:
        me.materials.append(m)
    for k, f in enumerate(me.polygons):
        f.material_index = (k * 7 + k // 3) % 4 if k < 2 * n else 2
    o.location, o.rotation_euler = (0, 0, .62), (.12, 0, .2)
    claws = [tube([(x, y, .22), (x, y, .22), (x * 1.9, y * 1.9, .5), (x * 2.35, y * 2.35, .68), (x * 2.35, y * 2.35, .68)], .035, g) for x, y in ((.2, -.18), (-.2, -.18), (.2, .18), (-.2, .18))]
    return group(t, o, *claws)


def profile(pts, half, bevel, m):
    cu = bpy.data.curves.new("p", "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", half, bevel, 6
    s = cu.splines.new("BEZIER")
    s.bezier_points.add(len(pts) - 1)
    s.use_cyclic_u = True
    for p, (x, y) in zip(s.bezier_points, pts):
        p.co, p.handle_left_type, p.handle_right_type = (x, y, 0), "AUTO", "AUTO"
    s.resolution_u = 12
    cu.materials.append(m)
    o = bpy.data.objects.new("p", cu)
    sc.collection.objects.link(o)
    o.rotation_euler = PI / 2, 0, 0
    return o


wheels = []


def make_car():
    """Its nose points to +x; stands on z = 0."""
    red, glass, tyre, rim, d = mat("carred", "f01f30", .18, coat=1)[0], mat("glass", "18243c", .06, coat=1)[0], mat("tyre", "17171c", .8)[0], mat("rim", "dfe4ee", .2, metal=.9)[0], mat("card", "20222c", .5)[0]
    p = [profile([(-1.42, .34), (-1.46, .68), (-1.0, .80), (-.2, .78), (.5, .72), (1.2, .58), (1.46, .42), (1.40, .24), (0, .20), (-1.3, .22)], .56, .09, red),
         profile([(-.95, .74), (-.55, 1.10), (.02, 1.16), (.42, .98), (.74, .68), (0, .62)], .40, .10, glass),
         profile([(-.80, .98), (-.45, 1.17), (.02, 1.21), (.26, 1.13), (0, 1.11), (-.45, 1.09)], .34, .05, red)]
    p += [cube((-1.28, 0, 1.12), (.30, 1.25, .06), d, .02), cube((-1.24, .4, .94), (.08, .06, .34), d, .01), cube((-1.24, -.4, .94), (.08, .06, .34), d, .01)]
    for y in (-.14, .14):
        p.append(cube((1.0, y, .685), (.55, .14, .03), mat("stripe", "fff8ea", .3, coat=1)[0], .01, (0, .24, 0)))
    for s in (-1, 1):
        p.append(sphere((1.34, s * .42, .52), (.13, .15, .08), mat("head", "fff6c4", .2, emit=5)[0], 32))
        p.append(cube((-1.50, s * .40, .60), (.05, .26, .09), mat("tail", "ff5a3a", .2, emit=3)[0], .02))
        for x in (-.88, .90):
            w = group(cyl((0, 0, 0), .33, .24, tyre, (PI / 2, 0, 0), .06), cyl((0, s * .10, 0), .20, .10, rim, (PI / 2, 0, 0), .03), *[cube((.11 * math.cos(a), s * .16, .11 * math.sin(a)), (.17, .03, .05), d, .01, (0, -a, 0)) for a in (0, 2.094, 4.189)])
            w.location = x, s * .60, .33
            wheels.append(w)
            p.append(w)
    return group(*p)


items = [make_sock(), make_pad(), make_fry(), make_football(), make_ring(), make_car()]
gifts = [Gift(k) for k in range(6)]
balls = [Ball(cc, 0, 0, .1, 1.08) for cc in WHO]
green, pale = mat("bill", "4fbf6a", .7, sheen=.2)[0], mat("billp", "d8f5d6", .7)[0]
bills = []
for _ in range(6):
    w = words("$100", .34, pale, .005)
    w.location = 0, -.035, 0
    bills.append(group(cube((0, 0, 0), (1.05, .03, .54), pale, .02), cube((0, -.004, 0), (.97, .035, .46), green, .02), w))
rng = random.Random(5)
paperbits = [mat("c" + c, c, .5, emit=.35)[0] for c in ("ff3a4a", "ffd23a", "ffffff", "41c0ff", "35d06a")]
confetti = [(cube((0, 0, 0), (.15, .015, .09), paperbits[k % 5], .003), rng.uniform(-2.2, 2.2), rng.uniform(3.2, 6.8), rng.uniform(-1.4, 1.2), rng.uniform(4, 11)) for k in range(70)]
starm = mat("spark", "ffffff", .3, emit=9)[0]
sparks = [group(sphere((0, 0, 0), (.022, .02, .20), starm, 16), sphere((0, 0, 0), (.20, .02, .022), starm, 16)) for _ in range(5)]
shelf = group(cube((.95, 4.55, 1.75), (2.5, 1.1, .16), mat("shelf", "c98a4c", .45, coat=.3, bump=.3, scale=5)[0], .04), *[cube((x, 4.75, 1.42), (.12, .7, .5), mat("sh2", "8a5028", .5)[0], .03) for x in (.05, 1.85)])
black = K.black
moving = [K.co, *K.flakes, *wheels, *items, *bills, *sparks, *[c[0] for c in confetti], *[m for g in gifts for m in g.moving], *[m for b in balls for m in b.moving]]


def seat(b, x, y, z, r, turn=0.0):
    b.x, b.y, b.z, b.r, b.turn = x, y, z, r, turn


def winks(t, k):
    return max(0, 1 - abs((t + k * .7) % 1.9 - .9) / .07)


def quiet():
    for root in (*items, *[g.root for g in gifts], *[b.root for b in balls], *bills, *sparks, *[c[0] for c in confetti], shelf):
        show(root, False)
    K.glowlamp.data.energy = 0


def crowd(t, joy=0.0):
    """All six in one row, in front."""
    for k, b in enumerate(balls):
        show(b.root, True)
        seat(b, -2.15 + .86 * k, -1.5 - .25 * (k % 2), .1, .44, .12 - .05 * k)
        yield k, b


def intro(t):
    aim((.0, -16.2 + .9 * ease(t / T0), 3.9), (0, .3, 2.15 - .1 * ease(t / T0)), 15.2)
    pay = T0 * .6
    spots = [(-1.18, 0), (0, 0), (1.18, 0), (-.6, 1), (.6, 1), (0, 2)]
    for k, g in enumerate(gifts):                                   # the boxes fall in, one after the other
        u = min(1, max(0, (t + .55 - .13 * k) / .3))
        x, row = spots[k]
        show(g.root, True)
        q = max(0, t + .55 - .13 * k - .3)
        g.pose(x, .75, .1 + 1.16 * row + 9 * (1 - u) ** 2, .62 * (1 if k < 5 else .62), shake=.5 * math.sin(t * 20 + k * 2) * (u >= 1), puff=.12 * math.exp(-q * 12) * math.cos(q * 26) * (u >= 1), rattle=.05 * abs(math.sin(t * 12 + k)))
    for k, b in crowd(t):
        h, q = hopping(t + k * .23, 6.5, .17)
        w = (t - pay - .05 * k) / .6                                # everybody pays
        b.pose(h, q, (-.25 * (k - 2.5) * .8, .7), blink=winks(t, k), talk=abs(math.sin(t * 9 + k)), wide=.4 * (0 < w < 1.5))
        if 0 < w < 1:
            show(bills[k], True)
            x0 = b.x
            bills[k].location = x0 + (spots[k][0] - x0) * w, -1.9 + 2.2 * w, 1.0 + 3.4 * w - 2.3 * w * w
            bills[k].rotation_euler = .3 * math.sin(w * 9), w * 2 * PI, .3
            bills[k].scale = (.75 * (1 - .35 * w),) * 3


def ending(u):
    """u = 0...1, one loop."""
    aim((0, -15.3, 3.4), (0, .3, 3.15), 13.9)
    for k, b in crowd(u):
        a = 2 * PI * (u + k / 6)
        h = .34 * abs(math.sin(a))
        b.pose(h, .10 * max(0, 1 - h * 9) - .03 * h, (.35 * math.sin(a), .25), talk=abs(math.sin(a)), lean=.06 * math.sin(a), blink=max(0, 1 - abs((u + k * .17) % 1 - .5) / .06))


def play(k, t):
    a, opn, cash, end = R[k]
    v, o, re = t - a, t - opn, t - cash
    win, small, size, me, gift, item = WIN[k], k == 5, SIZE[k], balls[k], gifts[k], items[k]
    show(shelf, True)
    # camera: in while the box shakes, closer to the face for the reaction
    near = max(0, 1 - (opn - t) / .9) if o < 0 else 0
    z = ease(re / .5)
    p0, q0 = Vector((.10, -13.7, 3.5)), Vector((.05, .3, 2.22))
    if small and o < 0:
        q = ease((v - .6) / 1.0)
        p0, q0 = p0.lerp(Vector((.05, -11.3, 2.8)), q), q0.lerp(Vector((.12, .3, 1.85)), q)
    p1, q1 = (Vector((.12, -14.3, 3.5)), Vector((.10, .3, 2.2))) if small else (Vector((.20, -12.5, 3.0)), Vector((.09, .3, 2.12)))
    p, q = p0.lerp(p1, z), q0.lerp(q1, z)
    p.y += .5 * near
    e = .05 * math.exp(-max(0, o) * 8) * (o > 0)
    p += Vector((e * math.sin(o * 70), 0, e * math.cos(o * 60)))
    aim(p, q)
    # the box
    fall = max(0, (.45 - v) / .45)
    shake = (.12 * (v > .5) + near) * math.sin(t * 46) if o < 0 else 0
    land = .14 * math.exp(-max(0, v - .45) * 11) * math.cos(max(0, v - .45) * 24) * (v > .45)
    puff = land if o < 0 else .16 * math.exp(-o * 7) * math.cos(o * 20)
    if not (small and o > .10):
        show(gift.root, True)
        gift.pose(BX, BY, .1 + 7 * fall ** 2 + .16 * near * abs(math.sin(t * 23)) * (o < 0), size, shake, o, puff, .06 * near * abs(math.sin(t * 23 + .5)))
    K.glowlamp.data.energy = 60 + 260 * math.exp(-o * 2.5) if o > 0 else 0
    # the present
    if o > 0:
        show(item, True)
        s = back(o / .45)
        wob = .5 * math.exp(-o * 3) * math.sin(o * 13)
        if small:                                                   # the car grows out of the tiny box
            item.location = BX - .10, BY - .35, .1 + .55 * 4 * min(1, o / .5) * (1 - min(1, o / .5)) + .012 * math.sin(t * 46)
            item.scale = (max(.05, .98 * s),) * 3
            item.rotation_euler = 0, -.05 * wob, -.62 + .10 * math.sin(o * 1.6) - .8 * (1 - ease(o / .6))
            for w in wheels:
                w.rotation_euler = 0, t * 9, 0
        else:
            top = 2.62
            item.location = BX - .02, BY - .25, .8 + (top - .8) * s + .05 * math.sin(t * 3.4) * (o > .5)
            item.scale = (max(.05, (.35 + .65 * s) * (.92, .95, .80, .86, .92)[k]),) * 3
            item.rotation_euler = [(0, .18 + wob, -.25 + .12 * math.sin(t * 2.1)), (.25, .10 + wob, .25 * math.sin(t * 2.4)), (0, .38 + wob, .4 * t), (.62, wob * .6, .5 * math.sin(t * 1.7)), (.05, wob * .6, .9 * math.sin(t * 1.9))][k]
        if k == 4 or small:
            for j, w in enumerate(sparks):
                show(w, True)
                q = max(0, math.sin(t * 5.2 + j * 1.9))
                x, zz = ((-.75, .85), (.72, 1.0), (-.2, 1.35), (.78, .2), (-.8, -.3))[j] if not small else ((-1.2, 1.1), (.9, 1.0), (0, 1.75), (1.3, .3), (-1.35, .3))[j]
                w.location = BX + x, BY - 1.1, (2.62 if not small else .55) + zz
                w.scale, w.rotation_euler = (max(.001, 1.25 * q),) * 3, (0, t * 1.2 + j, 0)
    # the money
    w = (v - .5) / .42
    if 0 < w < 1:
        show(bills[0], True)
        bills[0].location = MX - .8 + (BX - MX + .8) * w, -1.0 + 1.0 * w, 1.6 + 5.2 * w * (1 - w) * 1.0 + .35 * w
        bills[0].rotation_euler, bills[0].scale = (.2, -w * 2 * PI, .2), (1.15 - .75 * w * w,) * 3
    # the country
    seat(me, MX + (.36 * ease(o / .3) if small else 0), -.1, .1, 1.08, -.22)
    show(me.root, True)
    blink = max(0, 1 - abs(v - 1.0) / .07, 1 - abs(re + .06) / .08)
    if o < 0:                                                       # hops in, pays, cannot stand still
        come = max(0, 1 - v / .45)
        h, q = hopping(v, 7.2, .20 + .35 * (come > 0))
        me.pose(h, q, (-.75, -.1 - .3 * small), blink=blink, talk=.3 + .5 * near, lean=-.05 + .04 * math.sin(v * 7.2) - .3 * come, dx=3.6 * come, wide=.7 * near)
    elif re < 0:
        u = min(1, o / .5)
        m = max(0, o - .5)
        me.pose(2.2 * u * (1 - u), -.10 * math.sin(PI * u) + .20 * math.exp(-m * 9) * math.cos(m * 24) * (o > .5), (-.8 * ease(o / .2), (.85 if not small else .1) * ease(o / .25)),
                wide=ease(o / .15) * (1 - .4 * ease(o - .5)), blink=blink, talk=1, lean=-.10 * ease(o / .3))
    elif win:                                                       # jumps for joy
        h = .62 * abs(math.sin(re * 6.6))
        me.pose(h, .16 * max(0, 1 - h * 6) - .06 * h, (-.5 + .5 * math.sin(re * 5), .2), wide=.35, blink=0, talk=1, lean=.13 * math.sin(re * 6.6))
    else:
        s = ease(re / .4)
        sob = abs(math.sin(re * 8.5)) * s
        me.pose(0, .13 * s + .05 * sob, (-.75 + .75 * ease((re - .55) / .25), .8 - .9 * ease((re - .55) / .25)), sad=s, wide=.5 * s, blink=blink, talk=.5 * sob, tears=(re - .15) * .95 if re > .15 else None,
                lean=-.10 + .10 * s, dx=.012 * math.sin(re * 50) * s)
    for n, j in enumerate(((k + 2) % 6, (k + 4) % 6)):              # two others watch: they laugh, or cannot believe it
        b = balls[j]
        show(b.root, True)
        seat(b, .33 + 1.24 * n, 4.35, 1.83, .54, .1 - .2 * n)
        if re < .15:
            h, q = hopping(t + n * .9, 5.2, .06)
            b.pose(h, q, (-.55, -.5), blink=winks(t, n), talk=.3, wide=.6 * ease(o / .2))
        elif win:
            b.pose(0, 0, (-.6, -.5), wide=1.0, talk=1.2, blink=winks(t, n))
        else:
            h, q = hopping(t + n * .9, 11, .13)
            b.pose(h, q, (.25 - .3 * n, -.7), talk=abs(math.sin(t * 13 + n)))
    if win and re > 0:
        for c, vx, vz, y, w in confetti:
            show(c, True)
            zz = 1.6 + vz * re - 3.4 * re * re
            c.location, c.rotation_euler = (.1 + vx * min(re, .9) * 1.3, y - .8, max(.13, zz)), (re * w, re * w * .7, w)


def pose(f, dt=0.0):
    t = f / FPS
    if f >= STORY:
        ending(((f - STORY + dt) / LOOP) % 1)
    elif t < T0:
        intro(max(0, t + dt / FPS))
    else:
        play(max(k for k in range(6) if R[k][0] <= t), t + dt / FPS)
    K.snowfall(t + dt / FPS)


def setup():
    cy = sc.cycles
    sc.render.engine = "CYCLES"
    cy.device, cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.max_bounces = "CPU", SAMPLES, True, True, .03, 5
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = WIDTH, WIDTH * 16 // 9
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .3
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 96


def shoot(name):
    q = time.time()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("FRAME", name, round(time.time() - q, 1), flush=True)


def heads():
    """Little faces for the score at the top: happy and sad, on nothing."""
    keep = {o for b in balls for o in (b.root, *b.root.children_recursive)}
    for o in sc.objects:
        o.hide_render = o.type not in ("LIGHT", "CAMERA")
    sc.render.film_transparent, sc.render.resolution_x, sc.render.resolution_y = True, 200, 200
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    K.cam.dof.use_dof = False
    aim((0, -14, 1.3), (0, 0, 1.18))
    K.cam.lens = 200
    for b, cc in zip(balls, WHO):
        for o in keep:
            o.hide_render = True
        show(b.root, True)
        seat(b, 0, 0, .1, 1.08)
        for mood in ("happy", "sad"):
            b.pose(look=(0, 0) if mood == "happy" else (0, -.6), sad=mood == "sad", talk=.8, tears=.45 if mood == "sad" else None)
            bpy.context.view_layer.update()
            shoot(f"{cc}_{mood}.png")


def cover():
    show(shelf, False)
    aim((0, -13.0, 3.0), (0, .3, 2.75))
    for k, x in ((1, -1.45), (0, 1.45)):
        show(gifts[k].root, True)
        gifts[k].pose(x, .9, .1, .98)
    b = balls[5]
    show(b.root, True)
    seat(b, 0, -1.3, .1, .95)
    b.pose(look=(.2, .7), wide=1, talk=1.2)
    shoot("cover.jpg")


setup()
quiet()
os.makedirs(OUT, exist_ok=True)
if WHICH == "heads":
    heads()
elif WHICH == "cover":
    cover()
else:
    if "/" in WHICH:
        a, n = map(int, WHICH.split("/"))
        todo = range(a, STORY + LOOP, n)
    else:
        todo = [int(q) for q in WHICH.split(",")]
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .35
    for f in todo:
        at = 10 * (f + 1)
        for d in (-1, 1, 0):                                        # only round this picture, so that a cut is never blurred
            quiet()
            pose(f, d)
            for m in moving:
                for ch in ("location", "rotation_euler", "scale"):
                    m.keyframe_insert(ch, frame=at + d)
        sc.frame_set(at)
        shoot(f"{f:05d}.jpg")
