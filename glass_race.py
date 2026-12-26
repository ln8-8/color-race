"""Country marble race on a wooden run, the picture only (glass_race_finish.py adds words and sound).
  python glass_race.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70" or "cover"
The race itself is in glass_race.json (glass_race_sim.py)."""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

import glass_race_sim as G
import style_kit as K
from style_kit import PI, area, black, cam, co, cube, cyl, mat, put, rgb, sc, sphere, tube, woodmat, words, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "glass_race.json")))
X, Q, S = np.array(D["x"]), np.array(D["q"]), np.array(D["s"])
TOTAL = len(X)
rng = random.Random(7)

# ---------------------------------------------------------------- the run
RW, WALL, H = G.RW, .15, .30                                        # inside radius, wall, straight part of the wall
arc = [PI + PI * k / 24 for k in range(25)]
prof = [(-RW, RW + H), *[(RW * math.cos(a), RW + RW * math.sin(a)) for a in arc], (RW, RW + H), (RW + WALL / 2, RW + H + .06), (RW + WALL, RW + H),
        *[((RW + WALL) * math.cos(a), RW + (RW + WALL) * math.sin(a)) for a in reversed(arc)], (-RW - WALL, RW + H), (-RW - WALL / 2, RW + H + .06)]
L = np.concatenate([[0], np.cumsum([math.dist(prof[k], prof[(k + 1) % len(prof)]) for k in range(len(prof))])])


def sweep(shape, s0, s1, m, ds=.25, closed=True, lift=0.0, pick=None):
    n, k = int((s1 - s0) / ds) + 1, len(shape)
    v, f, uv = [], [], []
    for i in range(n):
        p, _t, nn, u = G.at(s0 + (s1 - s0) * i / (n - 1))
        for a, b in shape:
            v.append(tuple(p + nn * a + u * (b + lift)))
    for i in range(n - 1):
        for j in range(k if closed else k - 1):
            j2 = (j + 1) % k
            f.append((i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j))
            uv += [(L[j], i * ds), (L[j + 1], i * ds), (L[j + 1], (i + 1) * ds), (L[j], (i + 1) * ds)]
    if closed:
        f += [tuple(range(k - 1, -1, -1)), tuple((n - 1) * k + j for j in range(k))]
        uv += [prof[j] for j in range(k - 1, -1, -1)] + [prof[j] for j in range(k)]
    me = bpy.data.meshes.new("run")
    me.from_pydata(v, [], f)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [q for a in uv for q in a])
    me.update()
    o = bpy.data.objects.new("run", me)
    sc.collection.objects.link(o)
    put(o, m)
    if pick:
        o.data.materials.append(pick[0])
        for q, p in enumerate(o.data.polygons):
            p.material_index = pick[1](q)
    return o


light = woodmat("f0cd9c", "d3a066", .36, (5, .55, 1), .35, uv=True)
dark = woodmat("8a5530", "5c351b", .42, (1, 5, 5))
sweep(prof, .2, G.LEN - .1, light)
inner = [(RW * math.cos(a), RW + RW * math.sin(a)) for a in [PI + PI * k / 12 for k in range(13)]]
ink, paper = mat("17161c", .35, .4), mat("f7f3ea", .35, .4)
sweep(inner, G.FINISH - .75, G.FINISH + .75, paper, .375, False, .012, (ink, lambda q: (q % 12 + q // 12) % 2))
for s in np.arange(2, G.LEN, 6.4):                                  # legs
    p, _t, nn, _u = G.at(s)
    for a in (-1, 1):
        q = p + nn * a * .75
        cyl((q[0], q[1], (q[2] - .02) / 2), .13, q[2] - .02, light, bev=0, v=24)
for s in np.arange(4, G.LEN - 2, 3.2):                              # brass bands
    sweep([(a * 1.0, b * 1.0) for a, b in [((RW + WALL + .02) * math.cos(q), RW + (RW + WALL + .02) * math.sin(q)) for q in arc]], s, s + .22, dark, .11, False)

# the pegs, the spinners, the gates
red, blue, yel = mat("e23b32", .22, .6), mat("2a7be0", .22, .6), mat("ffc928", .22, .6)
for k, (s, x) in enumerate(G.PEGS):
    p, _t, nn, _u = G.at(s)
    c = p + nn * x
    cyl((c[0], c[1], c[2] + .62), G.PEG_R, 1.35, (red, blue, yel)[k % 3], v=32)
    sphere((c[0], c[1], c[2] + 1.34), .14, (red, blue, yel)[k % 3], 32)
spin = []
for j, (s, _w, arm) in enumerate(G.SPIN):
    p, t, nn, u = G.at(s)
    e = bpy.data.objects.new("spin", None)
    sc.collection.objects.link(e)
    parts = [cube((0, 0, .38), (2 * arm + .12, .12, .5), (yel, red)[j], .05), cyl((0, 0, .62), .10, 1.3, (red, blue)[j], v=32), sphere((0, 0, 1.3), .15, (red, blue)[j], 32)]
    for o in parts:
        o.parent = e
    e.location = tuple(p)
    e.rotation_mode = "QUATERNION"
    spin.append((e, Vector(t), Vector(nn), Vector(u)))


def arch(s, text, m, mt):
    p, t, nn, _u = G.at(s)
    a = math.atan2(nn[1], nn[0]) + (PI if nn[0] < 0 else 0)
    c, w = Vector(p), 1.75
    out = []
    for q in (-1, 1):
        d = Vector((math.cos(a), math.sin(a), 0)) * w * q
        out.append(cyl(tuple(c + d + Vector((0, 0, 1.2))), .11, 3.2, mt, v=32))
        out.append(sphere(tuple(c + d + Vector((0, 0, 2.95))), .2, yel, 32))
    out.append(cube(tuple(c + Vector((0, 0, 2.45))), (3.7, .16, .78), m, .06, (0, 0, a)))
    f = Vector((math.sin(a), -math.cos(a), 0))
    out.append(words(text, .62, paper, tuple(c + Vector((0, 0, 2.43)) + f * .1), .02, .006, (PI / 2, 0, a)))
    return out


arch(G.FINISH, "FINISH", red, light)
gate_p, gate_t, gate_n, gate_u = G.at(G.START + G.RAD + .08)
ga = math.atan2(gate_n[1], gate_n[0])
gate = cube(tuple(gate_p + np.array([0, 0, .55])), (1.9, .09, .5), red, .04, (0, 0, ga))

# ---------------------------------------------------------------- the marbles
def wrapped(cc):
    """The flag three times around the ball, so it can be read from every side."""
    m = mat(None, .035, 1, flag=cc)
    n, l = m.node_tree.nodes, m.node_tree.links
    im = next(x for x in n if x.type == "TEX_IMAGE")
    uv, sp, jn = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeCombineXYZ")
    x3, fr, y2 = n.new("ShaderNodeMath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    x3.operation, x3.inputs[1].default_value = "MULTIPLY", 3
    fr.operation = "FRACT"
    y2.operation = "MULTIPLY_ADD"                                   # 1.75 v - .375: the flag fills the middle, its edge colours the poles
    y2.inputs[1].default_value, y2.inputs[2].default_value = 1.75, -.375
    l.new(uv.outputs["UV"], sp.inputs[0])
    l.new(sp.outputs["X"], x3.inputs[0])
    l.new(x3.outputs[0], fr.inputs[0])
    l.new(sp.outputs["Y"], y2.inputs[0])
    l.new(fr.outputs[0], jn.inputs["X"])
    l.new(y2.outputs[0], jn.inputs["Y"])
    l.new(jn.outputs[0], im.inputs[0])
    return m


marbles = []
for i, cc in enumerate(D["cc"]):
    o = sphere((0, 0, 0), G.RAD, wrapped(cc.lower()), 72)
    o.rotation_mode = "QUATERNION"
    marbles.append(o)

# ---------------------------------------------------------------- the room: a playroom in the evening
world("8fa9d8", .55)
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, -40, 0))
put(bpy.context.object, woodmat("7a4a2c", "4e2c18", .35, (2.2, .12, 1)))
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 26, 0), rotation=(PI / 2, 0, 0))
put(bpy.context.object, mat("2f7f86", .8)).visible_shadow = False
for x in (-34, 34):
    bpy.ops.mesh.primitive_plane_add(size=400, location=(x, 0, 0), rotation=(0, PI / 2, 0))
    put(bpy.context.object, mat("d9775a" if x < 0 else "e0a04a", .85)).visible_shadow = False
toy = [mat(c, .3, .5) for c in ("e8443a", "2f7be8", "ffc62e", "39b36a", "a45cf0", "ff8a3c", "f7f1e6", "ff7ab4")]
glow = [mat(c, .3, emit=11) for c in ("ffcf7a", "ff7a5a", "7ac8ff", "ffe08a")]
for y in range(18, -112, -7):                                       # towers of toy blocks, balls and cones beside the run
    top = float(np.interp(-y, -G.P[:, 1], G.P[:, 2]))
    cx = float(np.interp(-y, -G.P[:, 1], G.P[:, 0]))
    for side in (-1, 1):
        x0 = cx + side * rng.uniform(5.2, 8.2)
        z, h = 0, max(2.0, top + rng.uniform(-6.5, -1.2))
        kind = rng.randrange(3)
        w = rng.uniform(2.0, 2.7)
        while z < h:
            if kind == 0:
                cube((x0 + rng.uniform(-.15, .15), y + rng.uniform(-.15, .15), z + w / 2), (w, w, w), rng.choice(toy), .16, (0, 0, rng.uniform(-.35, .35)))
                z += w
            elif kind == 1:                                         # books
                q = rng.uniform(.45, .8)
                r = rng.uniform(-.25, .25)
                cube((x0, y, z + q / 2), (3.6, 2.6, q), rng.choice(toy), .05, (0, 0, r))
                cube((x0 + .06, y - .05, z + q / 2), (3.6, 2.6, q * .72), paper, 0, (0, 0, r))
                z += q
            else:
                cyl((x0, y, z + 1.1), w * .5, 2.2, rng.choice(toy), bev=.1, v=48)
                z += 2.2
        if kind != 1:
            sphere((x0, y, z + w * .42), w * .42, rng.choice(toy), 48)
    for side in (-1, 1):                                            # a big far tower
        x0 = side * rng.uniform(17, 26)
        z = 0
        while z < top + rng.uniform(-4, 5):
            w = 4.6
            cube((x0, y, z + w / 2), (w, w, w), rng.choice(toy), .3, (0, 0, rng.uniform(-.4, .4)))
            z += w
for side in (-1, 1):                                                # fairy lights along the run
    pts = []
    for k, s in enumerate(np.arange(-2, G.LEN, 1.15)):
        p, _t, nn, _u = G.at(s)
        q = p + nn * side * 3.1 + np.array([0, 0, 1.5 - .55 * math.sin(PI * ((k % 6) / 6))])
        pts.append(tuple(q))
        sphere((q[0], q[1], q[2] - .1), .11, glow[k % 4], 16)
        if k % 6 == 0:
            cyl((q[0], q[1], q[2] / 2), .05, q[2], light, bev=0, v=12)
    tube(pts, .018, black)
for k in range(70):                                                 # lights on the back wall
    sphere((rng.uniform(-30, 30), 25.4, rng.uniform(12, 44)), rng.uniform(.18, .34), glow[k % 4], 16)
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle, d.color = 3.6, .09, (1, .86, .68)
o = bpy.data.objects.new("sun", d)
sc.collection.objects.link(o)
o.rotation_euler = Vector((.55, 1, -1.25)).to_track_quat("-Z", "Y").to_euler()
d = bpy.data.lights.new("fill", "SUN")
d.energy, d.angle, d.color = .8, .6, (.65, .78, 1)
o = bpy.data.objects.new("fill", d)
sc.collection.objects.link(o)
o.rotation_euler = Vector((-1, .4, -.7)).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- movement, with motion blur
POS, SEE = G.camera(S, X)
cam.lens = G.LENS
cam.dof.use_dof, cam.dof.aperture_fstop = True, .42
co.rotation_mode = "QUATERNION"


def key(f, at):
    """All that moves, for picture f (clamped)."""
    f = min(TOTAL - 1, max(0, f))
    t = f / G.FPS
    for i, m in enumerate(marbles):
        q = Quaternion(Q[f][i])
        if at > 1 and m.rotation_quaternion.dot(q) < 0:
            q.negate()
        m.location, m.rotation_quaternion = X[f][i], q
        m.keyframe_insert("location", frame=at)
        m.keyframe_insert("rotation_quaternion", frame=at)
    for j, (e, a, b, c) in enumerate(spin):
        an = G.spin_angle(j, t)
        x = a * math.cos(an) + b * math.sin(an)
        y = c.cross(x)
        from mathutils import Matrix
        q = Matrix((x, y, c)).transposed().to_quaternion()
        if at > 1 and e.rotation_quaternion.dot(q) < 0:
            q.negate()
        e.rotation_quaternion = q
        e.keyframe_insert("rotation_quaternion", frame=at)
    u = min(1, max(0, (t - 1.62) / .22))
    gate.location = Vector(gate_p) + Vector((0, 0, .55 + 1.7 * u * u))
    gate.keyframe_insert("location", frame=at)
    q = (Vector(SEE[f]) - Vector(POS[f])).to_track_quat("-Z", "Y")
    if at > 1 and co.rotation_quaternion.dot(q) < 0:
        q.negate()
    co.location, co.rotation_quaternion = POS[f], q
    co.keyframe_insert("location", frame=at)
    co.keyframe_insert("rotation_quaternion", frame=at)
    cam.dof.focus_distance = float(np.linalg.norm(X[f][int(np.argmax(S[f]))] - POS[f]))
    cam.dof.keyframe_insert("focus_distance", frame=at)


K.render(OUT, WIDTH, SAMPLES, exposure=.2)
sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .45
for f in ([0] if WHICH == "cover" else K.frames(WHICH, TOTAL)):
    for k in (0, 1, 2):
        key(f - 1 + k, k + 1)
    sc.frame_set(2)
    K.shoot(OUT, f"{f:05d}.jpg")
