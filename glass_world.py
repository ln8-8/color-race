"""The big glass marble race, the picture only (glass_world_finish.py adds words and sound). 16:9.
  python glass_world.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS" or "3,900"
The race is in glass_world.npz (glass_world_sim.py): four boards, each in its own world."""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

import glass_world_sim as G
import style_kit as K
from style_kit import PI, cam, co, cube, cyl, mat, poly, put, rgb, sc, sphere, tube, woodmat, words, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
D, TOTAL = G.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "glass_world.npz"))
HALF, RAD = G.HALF, G.RAD
KEEP = set(bpy.data.objects)                                        # the camera


def clear():
    for o in list(bpy.data.objects):
        if o not in KEEP:
            bpy.data.objects.remove(o)
    for a in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights):
        for q in list(a):
            if not q.users:
                a.remove(q)


def wrapped(cc):
    """The flag three times around the ball, so it can be read from every side."""
    m = mat(None, .035, 1, flag=cc)
    n, l = m.node_tree.nodes, m.node_tree.links
    im = next(x for x in n if x.type == "TEX_IMAGE")
    uv, sp, jn = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeCombineXYZ")
    x3, fr, y2 = n.new("ShaderNodeMath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    x3.operation, x3.inputs[1].default_value = "MULTIPLY", 3
    fr.operation = "FRACT"
    y2.operation = "MULTIPLY_ADD"
    y2.inputs[1].default_value, y2.inputs[2].default_value = 1.75, -.375
    l.new(uv.outputs["UV"], sp.inputs[0])
    l.new(sp.outputs["X"], x3.inputs[0])
    l.new(x3.outputs[0], fr.inputs[0])
    l.new(sp.outputs["Y"], y2.inputs[0])
    l.new(fr.outputs[0], jn.inputs["X"])
    l.new(y2.outputs[0], jn.inputs["Y"])
    l.new(jn.outputs[0], im.inputs[0])
    return m


def sun(e, ang, col, d):
    q = bpy.data.lights.new("sun", "SUN")
    q.energy, q.angle, q.color = e, ang, rgb(col)[:3]
    o = bpy.data.objects.new("sun", q)
    sc.collection.objects.link(o)
    o.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()


def beside(rng, F, step, lo=8.6, hi=12):
    """Places on both sides of the board: x, y, near (0) or far (1)."""
    s = -4.0
    while s < F + 16:
        for side in (-1, 1):
            yield side * rng.uniform(lo, hi), -s + rng.uniform(-1, 1), 0
            yield side * rng.uniform(hi + 2, hi + 11), -s + rng.uniform(-2, 2), 1
        s += step


def star(r, k=.45):
    return [(r * math.sin(j * PI / 5) * (1 if j % 2 == 0 else k), r * math.cos(j * PI / 5) * (1 if j % 2 == 0 else k)) for j in range(10)]


def build(k):
    """The board and the world of round k. Everything stands on the board: x, -s, height; a parent tilts it all."""
    clear()
    rng = random.Random(20 + k)
    F, parts = G.BOARDS[k]["len"], G.BOARDS[k]["parts"]
    if k == 0:                                                      # a playroom: wood and toy blocks
        world("a9c4ee", .75)
        sun(3.4, .08, "ffe2b8", (.5, .9, -1.3))
        floor, rail, ground = woodmat("efc890", "d5a468", .38, (.5, 3.2, 1)), mat("e8443a", .25, .7), mat("5fb56a", .9)
        cols = [mat(c, .25, .7) for c in ("2f7be8", "ffc62e", "e8443a", "39b36a", "ff8a3c", "a45cf0")]
        moving = [cols[1], cols[0]]
    elif k == 1:                                                    # candy
        world("ffd3ea", .8)
        sun(3.2, .10, "fff0dc", (-.5, .9, -1.3))
        floor, rail, ground = mat("ff9fc4", .35, .5), mat("ff5fa2", .2, .9), mat("ffb3d4", .8)
        cols = [mat(c, .16, 1) for c in ("ff4f7a", "46c9b8", "ffd23a", "8d6bff", "ff8a3c")]
        moving = [cols[1], cols[3]]
    elif k == 2:                                                    # ice
        world("bfe0ff", .85)
        sun(3.0, .12, "fff6e6", (.6, .8, -1.2))
        floor, rail, ground = mat("a9d8f7", .10, .8), mat("f6fbff", .5, .2), mat("f2f8ff", .8)
        cols = [mat(c, .12, 1) for c in ("2b8cff", "12c2d8", "6b7bff", "ff6a5e")]
        moving = [cols[3], cols[0]]
    else:                                                           # a neon night
        world("6a58d8", .75)
        sun(3.0, .2, "e6e0ff", (-.4, .9, -1.4))
        floor, rail, ground = mat("1c1a4a", .16, .8), mat("ff3fb4", .3, emit=1.0), mat("0d0b2a", .5)
        cols = [mat(c, .3, emit=.9) for c in ("35e0ff", "ff4fc4", "ffe14a", "6dff9a")]
        moving = [cols[2], cols[0]]
    ink, paper, gold = mat("17161c", .3, .5), mat("f7f3ea", .3, .5), mat("ffc23a", .16, .4, 1)
    L = F + G.PEN + 4.6
    mid = -(L / 2 - 4.3)
    cube((0, mid, -.25), (2 * HALF + .2, L, .5), floor, .04)
    for x in (-1, 1):
        cube((x * (HALF + .3), mid, .22), (.6, L + .6, 1.35), rail, .16)
    for y in (4.3 + .3, mid - L / 2 - .3):
        cube((0, y, .22), (2 * HALF + 1.2, .6, 1.35), rail, .16)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, mid, -2.2))
    g = put(bpy.context.object, ground, False)
    g.scale = (260, L + 170, 1)
    spins, slides, j = [], [], 0
    for p in parts:
        c = cols[j % len(cols)]
        j += 1
        if p[0] == "peg":
            _, x, s, r, b = p
            if b > 1:                                               # a bumper
                cyl((x, -s, .3), r, .7, c, bev=.12)
                cyl((x, -s, .62), r * .72, .16, paper if k < 3 else ink, bev=.05)
                poly(star(r * .5), .03, gold, (x, -s, .72), (0, 0, 0))
            else:
                cyl((x, -s, .42), r, .95, c, bev=.05, v=28)
                sphere((x, -s, .9), r * 1.25, c, 24)
        elif p[0] == "bar":
            a, b = np.array(p[1:3]), np.array(p[3:5])
            m, d = (a + b) / 2, b - a
            cube((m[0], -m[1], .32), (float(np.hypot(*d)) + .22, .26, .85), c, .08, (0, 0, -math.atan2(d[1], d[0])))
        elif p[0] == "hole":
            _, x, s, r = p
            cyl((x, -s, .012), r, .02, mat("050409", .9), bev=0, v=64)
            tube([((r + .06) * math.cos(a) + x, (r + .06) * math.sin(a) - s, .03) for a in (2 * PI * q / 16 for q in range(16))], .07, moving[0], True)
        else:
            e = bpy.data.objects.new("e", None)
            sc.collection.objects.link(e)
            e.location = (0 if p[0] == "slide" else p[1], -(p[1] if p[0] == "slide" else p[2]), 0)
            if p[0] == "spin":
                own = [cyl((0, 0, .5), .34, 1.1, paper, bev=.08), sphere((0, 0, 1.05), .24, gold, 24)]
                for q in range(p[5]):
                    a = -2 * PI * q / p[5]
                    own.append(cube((p[3] / 2 * math.cos(a), p[3] / 2 * math.sin(a), .42), (p[3] + .2, .28, .6), moving[q % 2], .1, (0, 0, a)))
                spins.append((e, p))
            else:
                w, a = p[2], math.atan2(.55, p[2])
                own = [cube((x * w / 2, .275, .42), (math.hypot(w, .55) + .2, .28, .75), moving[0], .1, (0, 0, -x * a)) for x in (-1, 1)] + [sphere((0, .5, .95), .2, gold, 20)]
                slides.append((e, p))
                cube((0, -p[1], .01), (2 * HALF, .10, .03), ink, 0)
            for o in own:
                o.parent = e
    # start and finish
    bw = 2 * HALF / 22
    for a in range(22):
        for b in range(3):
            cube((-HALF + bw * (a + .5), -(F - .3) - bw * b, .012), (bw, bw, .02), (ink, paper)[(a + b) % 2], 0)
    for x in (-1, 1):
        cyl((x * (HALF + .3), -F, 2.0), .26, 4.2, paper, bev=.05)
        sphere((x * (HALF + .3), -F, 4.25), .42, gold, 32)
    words(("TOP 100", "TOP 40", "TOP 10", "WINNER")[k], 2.6, (gold if k == 3 else cols[0]), (0, -(F + 3.6 if k < 3 else F + 7.6), .02), .03, .015, (0, 0, 0))
    start = cube((0, -G.TOP, .3), (2 * HALF, .22, .7), moving[0], .06)
    end = cube((0, -(F - .1), .4), (2 * HALF, .3, .95), rail, .08)
    if k == 3:                                                      # the podium of the winner
        cyl((0, -(F + 4.6), .05), 1.75, .10, mat("ffc23a", .3, .8, emit=.5), bev=.04, v=96)
        cyl((0, -(F + 4.6), .08), 1.5, .09, mat("7a2bff", .2, 1), bev=.02, v=96)
        q = bpy.data.lights.new("spot", "AREA")
        q.size, q.energy, q.color = 3, 900, (1, .95, .85)
        o = bpy.data.objects.new("spot", q)
        sc.collection.objects.link(o)
        o.parent, o.location, o.rotation_euler = None, G.world(0, F + 8.5, 6.5), (math.radians(-28), 0, 0)
        poly(star(1.35), .02, mat("ffd23a", .3, .8, emit=.5), (0, -(F + 4.6), .13), (0, 0, 0))
    # the world beside the board
    z = -2.2
    if k == 0:
        for x, y, far in beside(rng, F, 5.2):
            w, q = (rng.uniform(1.9, 2.6), rng.randrange(1, 3)) if not far else (rng.uniform(3, 4.4), rng.randrange(1, 4))
            for h in range(q):
                cube((x, y, z + w * (h + .5)), (w,) * 3, rng.choice(cols), w * .07, (0, 0, rng.uniform(-.5, .5)))
            c = rng.choice(cols)
            sphere((x, y, z + w * q + w * .4), w * .4, c, 40)
    elif k == 1:
        for x, y, far in beside(rng, F, 4.6):
            c, h = rng.choice(cols), rng.uniform(2.6, 4.2) * (1.5 if far else 1)
            kind = rng.randrange(3)
            if kind == 0:                                           # a lollipop
                r = h * .34
                cyl((x, y, z + h / 2), .11, h, paper, v=16)
                cyl((x, y, z + h + r * .5), r, .5, c, (PI / 2, 0, 0), .14, 64)
                a = [((.12 + .78 * q / 40) * r * math.cos(q * .42), y - .30, z + h + r * .5 + (.12 + .78 * q / 40) * r * math.sin(q * .42)) for q in range(41)]
                tube([(x + u, v, w) for u, v, w in a], .09, paper)
            elif kind == 1:                                         # a gumdrop
                r = h * .42
                sphere((x, y, z + r * .55), (r, r, r * 1.25), c, 40)
            else:                                                   # a candy cane
                pts = [(x, y, z), (x, y, z), (x, y, z + h * .5), (x, y, z + h), (x + .35, y, z + h + .75), (x + 1.05, y, z + h + .75), (x + 1.3, y, z + h + .1), (x + 1.3, y, z + h - .25), (x + 1.3, y, z + h - .25)]
                tube(pts, .24, paper)
                for q in range(int(h / .62)):
                    cyl((x, y, z + .3 + q * .62), .262, .26, cols[0], (.5, 0, 0), .03, 24)
    elif k == 2:
        pine, ice = mat("2f9a78", .7), mat("8fd4ff", .06, 1, trans=.35)
        for x, y, far in beside(rng, F, 4.4):
            h = rng.uniform(3.0, 4.6) * (1.6 if far else 1)
            if rng.random() < .62:                                  # a snowy tree
                cyl((x, y, z + .3), .22, .8, mat("7a4a2c", .8), v=16)
                for q in range(3):
                    w = h * (.36 - .09 * q)
                    for m, up, f in ((pine, 0, 1), (rail, h * .085, .80)):
                        bpy.ops.mesh.primitive_cone_add(radius1=w * f, radius2=.02, depth=h * .42 * f, location=(x, y, z + .7 + h * (.21 + .25 * q) + up), vertices=40)
                        put(bpy.context.object, m)
            else:                                                   # ice crystals
                for q in range(4):
                    a = rng.uniform(0, 6.28)
                    r, u = h * rng.uniform(.10, .16), h * rng.uniform(.5, .95)
                    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r * .35, depth=u, location=(x + .7 * math.cos(a), y + .7 * math.sin(a), z + u / 2), vertices=6, rotation=(.25 * math.sin(a), .25 * math.cos(a), a))
                    put(bpy.context.object, ice, False)
    else:
        tower = [mat(c, .3, .6) for c in ("251f66", "31246f", "1b2a6e")]
        for x, y, far in beside(rng, F, 5.0):
            w, h = rng.uniform(2.0, 2.8) * (1.4 if far else 1), rng.uniform(2.4, 4.6) * (2 if far else 1)
            c = rng.choice(cols)
            cube((x, y, z + h / 2), (w, w, h), rng.choice(tower), .06)
            for q in range(int(h / .8)):
                cube((x, y, z + .5 + q * .8), (w + .05, w + .05, .09), c if q % 2 else rng.choice(cols), 0)
            cube((x, y, z + h + .06), (w + .1, w + .1, .12), c, 0)
    K.solid()
    root = bpy.data.objects.new("root", None)
    sc.collection.objects.link(root)
    balls = []
    base = sphere((0, 0, 0), RAD, mat("ffffff"), 40)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for cc in D[k]["who"]:
        o = base.copy()
        o.data = base.data.copy()
        o.data.materials[0] = wrapped(cc.lower())
        o.rotation_mode = "QUATERNION"
        sc.collection.objects.link(o)
        balls.append(o)
    bpy.data.objects.remove(base)
    for o in bpy.data.objects:
        if o not in KEEP and o is not root and o.parent is None and o.type != "LIGHT":
            o.parent = root
    root.rotation_euler = (G.TILT, 0, 0)
    return balls, spins, slides, start, end


def roll(x, seed):
    """How each marble has turned by each picture: rolling without slipping."""
    rng = np.random.default_rng(seed)
    n, m = x.shape[:2]
    a = rng.uniform(-math.pi, math.pi, m)
    q = np.zeros((n, m, 4))
    q[0] = np.stack([np.cos(a / 2), 0 * a, 0 * a, np.sin(a / 2)], 1)
    d = np.diff(x[:, :, :2], axis=0)
    dx, dy = d[:, :, 0], -d[:, :, 1]
    L = np.hypot(dx, dy) + 1e-9
    h = L / RAD / 2
    w1, x1, y1 = np.cos(h), np.sin(h) * -dy / L, np.sin(h) * dx / L          # axis = up x direction
    for f in range(n - 1):
        w2, x2, y2, z2 = q[f].T
        A, B, C = w1[f], x1[f], y1[f]
        q[f + 1] = np.stack([A * w2 - B * x2 - C * y2, A * x2 + B * w2 + C * z2, A * y2 - B * z2 + C * w2, A * z2 + B * y2 - C * x2], 1)
    return q


class Round:
    """k = 0..3 the rounds, 4 = the slow replay of the finish."""
    def __init__(self, k):
        self.k, r = k, D[min(k, 3)]
        self.x, self.fell, self.shut = r["x"], {int(a): b for a, b in r["fell"].items()}, r["shut"]
        self.q = roll(self.x, k)
        self.times = np.arange(len(self.x)) / G.FPS
        if k == 4:
            self.x, self.times, self.pos, self.see = G.replay(r)
            self.q = roll(self.x, 3)
        else:
            self.pos, self.see = G.camera(k, self.x, r["t"][0], r["shut"])
        if k == 3:                                                  # on the podium the winner turns slowly, its flag upright
            w = r["done"][0]
            for f, t in enumerate(self.times):
                u = min(1, max(0, (t - r["t"][0] - 1.6) / 1.4))
                if u > 0:
                    a = (t - r["t"][0]) * .8
                    self.q[f][w] = Quaternion(self.q[f][w]).slerp(Quaternion((0, 0, 1), a), u * u * (3 - 2 * u))
        self.balls, self.spins, self.slides, self.start, self.end = build(min(k, 3))

    def key(self, f, at):
        """All that moves, for picture f of this round (clamped)."""
        f = min(len(self.x) - 1, max(0, f))
        t = float(self.times[f])
        for j, o in enumerate(self.balls):
            x, s, v = self.x[f][j]
            h = RAD
            if v > 0:                                               # down the hole
                _, hx, hs = self.fell[j]
                u = min(1, v / .18)
                x, s, h = x + (hx - x) * u, s + (hs - s) * u, RAD - 6 * v * v
            o.location = (x, -s, max(-1.6, h))
            q = Quaternion(self.q[f][j])
            if at > 1 and o.rotation_quaternion.dot(q) < 0:
                q.negate()
            o.rotation_quaternion = q
            o.keyframe_insert("location", frame=at)
            o.keyframe_insert("rotation_quaternion", frame=at)
            if at == 2:
                o.hide_render = bool(v > .5)
        for e, p in self.spins:
            e.rotation_euler = (0, 0, -G.spin_angle(p, t))
            e.keyframe_insert("rotation_euler", frame=at)
        for e, p in self.slides:
            e.location.x = G.slide_x(p, t)
            e.keyframe_insert("location", frame=at)
        u = min(1, max(0, (t - G.GATE) / .2))
        self.start.location.z = .3 - 1.2 * u
        self.start.keyframe_insert("location", frame=at)
        u = 0 if self.k == 4 else min(1, max(0, (t - self.shut + .04) / .12))
        self.end.location.z = -.7 + 1.1 * u
        self.end.keyframe_insert("location", frame=at)
        a, b = Vector(G.world(*self.pos[f])), Vector(G.world(*self.see[f]))
        q = (b - a).to_track_quat("-Z", "Y")
        if at > 1 and co.rotation_quaternion.dot(q) < 0:
            q.negate()
        co.location, co.rotation_quaternion = a, q
        co.keyframe_insert("location", frame=at)
        co.keyframe_insert("rotation_quaternion", frame=at)


cam.lens, cam.dof.use_dof = G.LENS, False
co.rotation_mode = "QUATERNION"
K.render(OUT, WIDTH, SAMPLES, G.FPS, thr=.05, bounces=3, exposure=.15, ratio=(16, 9))
sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .35
now = None
AT = [r["at"] for r in D] + [TOTAL]
for f in sorted(K.frames(WHICH, TOTAL + len(G.replay(D[3])[1]))):
    k = max(j for j, a in enumerate(AT) if a <= f)
    if now is None or now.k != k:
        now = Round(k)
    for q in (0, 1, 2):
        now.key(f - AT[k] - 1 + q, q + 1)
    sc.frame_set(2)
    K.shoot(OUT, f"{f:05d}.jpg")
