"""The pause game in plush 3D, the picture only (plush_dark_finish.py adds words and sound).
  python plush_dark.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS", "3,40,70" or "cover"
In the dark there are only the moon, the tree and the eyes. After the story come 30 frames of the ending, which loop."""
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

import plush_kit as K
from plush_kit import PI, Ball, aim, cube, cyl, ease, empty, group, hopping, mat, profile, put, rgb, sc, show, sphere, tube

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, LOOP = 30, 30
T = json.load(open(os.path.join(K.HERE, "plush_dark.json")))
OFF, R, RUN = T["off"], T["rounds"], T["run"]
STORY = math.ceil(RUN * FPS)
CROWD = ["it", "us", "sk", "gb", "eg"]
HERO = [("it", .45, -.1, 1.15, -.05), ("eg", 1.0, -.1, 1.05, -.30), ("sk", .85, -.1, 1.08, -.12)]
SLEEP = [("us", -1.72, -1.75, .50), ("gb", 2.02, -1.55, .46)]
CAM, AT = Vector((.10, -13.0, 3.4)), Vector((.08, .3, 2.25))

red, fluff = mat("hatred", "d0101e", .9, sheen=.15, bump=.5, scale=14)[0], mat("fluff", "ffffff", 1, sheen=.3, bump=.8, scale=16, emit=.28)[0]
balls = {cc: Ball(cc, 0, 0, .1, 1) for cc in (*CROWD, "si")}


def make_hat(b):
    """A Santa hat; its own top end can swing."""
    e = group(tube([(0, 0, .02), (0, 0, .05), (0, 0, .25), (.04, 0, .50), (.20, 0, .72), (.46, 0, .74), (.60, 0, .56), (.61, 0, .53)], .56, red, [1.02, 1.0, .82, .60, .40, .25, .13, .08]), sphere((.62, -.02, .46), .15, fluff, 32),
              *[sphere((.60 * math.cos(a), .60 * math.sin(a), .05 + .02 * math.sin(3 * a)), (.17, .17, .15), fluff, 24) for a in (k * PI / 9 for k in range(18))])
    e.parent, e.location, e.rotation_euler = b.root, (.06, .10, .80), (-.10, .10, 0)
    return e


hats = {cc: make_hat(balls[cc]) for cc in CROWD}
# Slovakia's beard and the closed eyes of those who sleep
rng = random.Random(2)
puffs = []
for k in range(15):
    a = PI * (k + .5) / 15
    x, z = -.66 * math.cos(a), -.22 - .50 * math.sin(a)
    y = -math.sqrt(max(.05, 1 - x * x - z * z)) - .03
    puffs.append(sphere((x, y, z), (.15, .13, .16 + .03 * math.sin(a)), fluff, 24))
    if 2 < k < 12:
        puffs.append(sphere((x * .72, y + .02, z - .16 * math.sin(a)), (.15, .13, .17), fluff, 24))
for s in (-1, 1):
    puffs.append(tube([(s * .02, -.99, -.25), (s * .02, -.99, -.25), (s * .20, -1.0, -.22), (s * .38, -.93, -.27), (s * .45, -.90, -.22), (s * .45, -.90, -.22)], .085, fluff, [.8, 1, 1.1, .8, .3, .2]))
puffs.append(sphere((0, -.48, -.72), (.78, .54, .43), fluff, 64))
puffs += [sphere((.62 * math.cos(a) * (.6 + .4 * (k % 2)), -.94 + .22 * abs(math.cos(a)), -.62 - .36 * math.sin(a) * (.7 + .3 * (k % 2))), (.17, .13, .17), fluff, 24) for k, a in ((k, PI * (k + .5) / 13) for k in range(13))]
beard = group(*puffs)
beard.parent = balls["sk"].root
lashes = {}
for cc, *_ in SLEEP:
    lashes[cc] = group(*[tube([(s * .33 - .2, -.92, .14), (s * .33 - .2, -.92, .14), (s * .33, -.97, -.02), (s * .33 + .2, -.92, .14), (s * .33 + .2, -.92, .14)], .045, mat("lash", "fff8ee", .6, emit=.3)[0]) for s in (-1, 1)])
    lashes[cc].parent = balls[cc].root


# ---------------------------------------------------------------- the pineapple pizza
def wedge(r, a0, a1, h, m, bev=.02):
    n = 40
    pts = [(0, 0)] + [(r * math.cos(a0 + (a1 - a0) * k / n), r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    me = bpy.data.meshes.new("w")
    v = [(x, y, z) for z in (0, h) for x, y in pts]
    q = len(pts)
    me.from_pydata(v, [], [tuple(reversed(range(q))), tuple(range(q, 2 * q))] + [(k, (k + 1) % q, q + (k + 1) % q, q + k) for k in range(q)])
    o = bpy.data.objects.new("w", me)
    sc.collection.objects.link(o)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = bev, 3
    return put(o, m, False)


dough, cheese, pine, ham, leaf = mat("dough", "d9943f", .8, bump=.8, scale=9, sss=.1)[0], mat("cheese", "ffc93a", .4, coat=.3, bump=1, scale=7, sss=.15)[0], mat("pine", "ffe83a", .35, coat=.4, sss=.3, emit=.12)[0], mat("ham", "f0788a", .5, sss=.2)[0], mat("leaf", "2f9a3e", .6)[0]


def pizza(r, a0, a1, seed, n):
    q = random.Random(seed)
    p = [wedge(r, a0, a1, .09, dough), wedge(r * .88, a0 + .02, a1 - .02, .13, cheese, .03)]
    p.append(tube([(r * .95 * math.cos(a0 + (a1 - a0) * k / 24), r * .95 * math.sin(a0 + (a1 - a0) * k / 24), .10) for k in range(25)], .10, dough))
    for k in range(n):
        a, d = a0 + (a1 - a0) * ((k * .618 + .1) % .84 + .08), r * (.30 + .50 * ((k * .43) % 1))
        x, y = d * math.cos(a), d * math.sin(a)
        if k % 3 == 2:
            p.append(cube((x, y, .15), (.20, .20, .05), ham, .02, (0, 0, q.random() * 3)))
        else:                                                       # a chunk of pineapple
            o = wedge(.19, 0, 1.15, .11, pine, .025)
            o.location, o.rotation_euler = (x, y, .12), (0, 0, q.random() * 6)
            p.append(o)
    return group(*p)


card = mat("cardboard", "c79a63", .85, bump=.3, scale=20)[0]
whole = pizza(.78, .55, 2 * PI - .05, 3, 17)
whole.location, whole.rotation_euler = (0, 0, .10), (0, 0, .75 * PI)
base, lidc = cube((0, 0, .04), (1.85, 1.75, .08), card, .02), cube((0, 1.02, .82), (1.85, .07, 1.65), card, .02, (-.16, 0, 0))
boxed = group(whole, base, lidc, *[cube((s * .92, 0, .12), (.05, 1.75, .22), card, .01) for s in (-1, 1)])
bite = pizza(.95, -.32, .32, 5, 5)
fruitm, b, n, l = mat("fruit", "e8a01e", .55, sheen=.1)
v = n.new("ShaderNodeTexVoronoi")
v.inputs["Scale"].default_value = 7
u = n.new("ShaderNodeBump")
u.inputs["Strength"].default_value, u.inputs["Distance"].default_value, u.invert = 1, .12, True
c = n.new("ShaderNodeTexCoord")
l.new(c.outputs["Object"], v.inputs["Vector"])
l.new(v.outputs["Distance"], u.inputs["Height"])
l.new(u.outputs["Normal"], b.inputs["Normal"])
leaves = []
for k in range(16):
    a, h, w = k * 2.4, .42 + .30 * (k / 16), .34 * (1 - k / 18)
    leaves.append(tube([(0, 0, .62), (0, 0, .62), (w * .5 * math.cos(a), w * .5 * math.sin(a), .72 + h * .55), (w * 1.3 * math.cos(a), w * 1.3 * math.sin(a), .72 + h), (w * 1.35 * math.cos(a), w * 1.35 * math.sin(a), .73 + h)], .075, leaf, [1, 1, 1.1, .25, .05]))
fruit = group(sphere((0, 0, 0), (.42, .42, .62), fruitm, 64), *leaves)
crumbs = [sphere((rng.uniform(-1.2, 1.5), rng.uniform(-1.9, -1.25), .13), (rng.uniform(.03, .07), rng.uniform(.03, .06), .03), (dough, pine)[k % 2], 12) for k in range(16)]
snack = group(*crumbs)

# ---------------------------------------------------------------- the snowman
snow, coal, carrot = mat("snowb", "f4f9ff", .75, sss=.35, bump=.5, scale=5)[0], mat("coal", "17171d", .6, bump=.5)[0], mat("carrot", "ff7d1f", .5, bump=.6, scale=12)[0]
stick = mat("stick", "6e4424", .85, bump=1, scale=14)[0]
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=.085, radius2=.012, depth=.50, location=(.05, -.62, 2.42), rotation=(PI / 2, 0, .1))
nose = put(bpy.context.object, carrot)
man = [sphere((0, 0, .66), (.80, .78, .70), snow, 96), sphere((0, 0, 1.62), (.60, .58, .56), snow, 96), sphere((0, 0, 2.42), (.46, .45, .44), snow, 96), nose]
man += [sphere((s * .16, -.40, 2.55), (.065, .05, .075), coal, 24) for s in (-1, 1)] + [sphere((.02, -.56, z), .06, coal, 24) for z in (1.42, 1.66, 1.88)]
man += [sphere((.05 + .26 * math.sin(a), -.41 + .05 * abs(math.sin(a)), 2.36 - .15 * math.cos(a)), .034, coal, 16) for a in (-.95, -.5, 0, .5, .95)]
for pts in ([(-.5, 0, 1.75), (-.5, 0, 1.75), (-.85, -.1, 1.95), (-1.1, -.15, 2.35), (-1.1, -.15, 2.35)], [(-.95, -.12, 2.1), (-.95, -.12, 2.1), (-1.1, -.12, 2.12), (-1.25, -.15, 2.2), (-1.25, -.15, 2.2)], [(.5, 0, 1.75), (.5, 0, 1.75), (.8, -.35, 1.72), (1.15, -.6, 1.92), (1.15, -.6, 1.92)]):
    man.append(tube(pts, .045, stick, [1.1, 1.1, 1, .7, .5]))
man.append(tube([(.44 * math.cos(a), .43 * math.sin(a), 2.06) for a in (k * PI / 4 for k in range(8))], .12, red, cyc=True))
man += [cube((.22, -.52, 1.78), (.20, .09, .56), red, .03, (.12, .12, 0)), cyl((0, 0, 2.80), .52, .06, coal), cyl((0, 0, 3.10), .34, .60, coal, bev=.04), cyl((0, 0, 2.90), .35, .13, red, bev=.02)]
snowman = group(*man)
pinkm = mat("heart", "ff1440", .35, coat=.6, emit=.12)[0]
hearts = [profile([(0, -.42), (.46, .08), (.30, .40), (0, .24), (-.30, .40), (-.46, .08)], .06, .06, pinkm) for _ in range(3)]

# ---------------------------------------------------------------- the sack
sackm = mat("sack", "a8713a", .95, sheen=.4, bump=1.2, scale=18)[0]
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48)
o = bpy.context.object
for v in o.data.vertices:
    x, y, z = v.co
    a = math.atan2(y, x)
    k = 1 + .05 * math.sin(a * 7 + z * 3) * (z > -.6)
    k *= 1 - .22 * max(0, z) ** 2 + (.35 if z > .93 else 0)
    v.co = x * k * .98, y * k * .85, max(-.80, z) * 1.0
sack = group(put(o, sackm), tube([(.56 * math.cos(a), .48 * math.sin(a), .80 + .05 * math.sin(3 * a)) for a in (k * PI / 5 for k in range(10))], .13, sackm, cyc=True))
sack.location = -1.05, .55, .90
wraps = []
for k, (x, y, z, s, c, rx, ry) in enumerate(((-1.42, .45, 1.95, .62, "8a4bff", .2, -.3), (-.68, .50, 2.0, .66, "2f7bff", .1, .30), (-1.05, .30, 2.22, .70, "ffb52e", -.1, .06))):
    m, w = mat("w" + c, c, .38, coat=.45)[0], mat("ww" + c, "fff6e4", .4, coat=.4)[0]
    p = [cube((0, 0, 0), (s, s, s), m, .03), cube((0, 0, 0), (s * .2, s * 1.04, s * 1.04), w, .01), cube((0, 0, 0), (s * 1.04, s * .2, s * 1.04), w, .01)]
    p += [tube([(0, 0, s * .5), (g * .12, 0, s * .5 + .22), (g * .34, 0, s * .5 + .24), (g * .36, 0, s * .5 + .08), (0, 0, s * .5)], .045, w) for g in (-1, 1)]
    wraps.append(group(*p))
    wraps[-1].location, wraps[-1].rotation_euler = (x, y, z), (rx, ry, .2 * k)
loot = group(*[w for w in wraps], sack)

# ---------------------------------------------------------------- the lamp and the light switch
bulbm, bulb = mat("bulb", "ffe7a8", .3, emit=22)[:2]
shade = group(tube([(0, 0, .02), (0, 0, .04), (0, 0, .30), (0, 0, .52), (0, 0, .58)], .5, mat("lampred", "d62a2a", .35, coat=.6)[0], [1.25, 1.2, .85, .30, .12]), tube([(0, 0, .5), (0, 0, .6), (0, 0, 5), (0, 0, 5.1)], .025, coal), sphere((0, 0, -.02), .26, bulbm, 32))
shade.location = .05, 1.2, 4.35
DAY = {o: o.data.energy for o in sc.objects if o.type == "LIGHT"}
K.glowlamp.location = .05, .9, 3.9
K.glowlamp.data.shadow_soft_size = .45
d = bpy.data.lights.new("moon", "AREA")
d.size, d.color = 1.6, (.45, .62, 1)
moon = bpy.data.objects.new("moon", d)
sc.collection.objects.link(moon)
moon.visible_glossy = False
moon.location = -2.35, 4.3, 3.9
moon.rotation_euler = (Vector((-.2, -1.8, 0)) - moon.location).to_track_quat("-Z", "Y").to_euler()
eyem = next(x for x in K.white.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
eyem.inputs["Emission Color"].default_value = (.80, .87, 1, 1)
skyb = next(x for x in bpy.data.materials["sky"].node_tree.nodes if x.type == "BSDF_PRINCIPLED")
fairy = [next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED") for m in bpy.data.materials if m.name[0] == "l" and m.name[1:].isdigit()]
starb = next(x for x in bpy.data.materials["star"].node_tree.nodes if x.type == "BSDF_PRINCIPLED")
snowb = next(x for x in bpy.data.materials["snow"].node_tree.nodes if x.type == "BSDF_PRINCIPLED")
treeb = [(int(m.name[1:]), next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")) for m in bpy.data.materials if m.name[0] == "b" and m.name[1:].isdigit()]


def switch(on, t):
    for o, e in DAY.items():
        o.data.energy = e if on else 0
    K.glowlamp.data.energy = 260 if on else 0
    moon.data.energy = 0 if on else 45
    K.bg.inputs[1].default_value = 1.0 if on else .07
    bulb.inputs["Emission Strength"].default_value = 22 if on else 0
    eyem.inputs["Emission Strength"].default_value = 0 if on else .75
    skyb.inputs["Emission Strength"].default_value = .7 if on else .16
    snowb.inputs["Emission Strength"].default_value = .35 if on else .22
    starb.inputs["Emission Strength"].default_value = 5 if on else .5
    for b in fairy:
        b.inputs["Emission Strength"].default_value = 14 if on else 0
    for k, b in treeb:
        b.inputs["Emission Strength"].default_value = 9 if on else 2.2 + 2.0 * math.sin(t * 2.4 + k * 1.9)


props = [boxed, bite, fruit, snack, snowman, loot, *hearts]


def quiet():
    for r in (*props, *[b.root for b in balls.values()]):
        show(r, False)
    show(shade, True)


def seat(cc, x, y, r, turn=0.0, z=.1):
    b = balls[cc]
    b.x, b.y, b.z, b.r, b.turn = x, y, z, r, turn
    return b


def whole_ball(cc, hat=False, beard_=False, asleep=False):
    b = balls[cc]
    show(b.root, True)
    if cc in hats:
        show(hats[cc], hat)
    if cc == "sk":
        show(beard, beard_)
        if beard_:
            show(b.smile, True)
    if cc in lashes:
        show(lashes[cc], asleep)
        if asleep:
            for e in b.eye:
                show(e, False)


def only_eyes(cc):
    for e in balls[cc].eye:
        show(e, True)


def crowd(t, look, night=False, wide=0.0, blink=None):
    for j, cc in enumerate(CROWD):
        b = seat(cc, -1.86 + .93 * j, -1.1 - .3 * (j % 2), .56, .10 - .05 * j)
        h, q = (0, 0) if night else hopping(t + j * .19, 6.2, .22)
        (only_eyes if night else whole_ball)(*((cc,) if night else (cc, True)))
        b.pose(h, q, look(j), wide=wide, blink=blink(j) if blink else 0, talk=abs(math.sin(t * 8 + j)))
        hats[cc].rotation_euler = -.10, .10 + .12 * math.sin(t * 12.4 + j), 0


def night(t, k):
    a, on, off, _ = R[k]
    cc, x, y, r, turn = HERO[k]
    b = seat(cc, x, y, r, turn)
    only_eyes(cc)
    if t < on:
        v = t - a
        look = (.9 * math.sin(v * 2.6 + k), -.5 if k == 0 else .1) if on - t > .45 else (0, 0)
        b.pose(.03 * abs(math.sin(v * 10)) * (k == 0), 0, look, blink=.9 < v < 1.0)
    else:
        v = t - off
        b.pose(0, 0, (.95 * math.sin(v * 9) if v > .4 else 0, 0), wide=1, blink=.32 < v < .42)


def caught(t, k):
    v = t - R[k][1]
    cc, x, y, r, turn = HERO[k]
    b = seat(cc, x, y, r, turn)
    whole_ball(cc, k == 2, k == 2)
    if k == 0:
        b.pose(0, .02 * math.sin(v * 30), (0, 0), wide=1.1, talk=1.2)
        for p in (boxed, bite, fruit, snack):
            show(p, True)
        boxed.location, boxed.rotation_euler = (-1.18, -.75, .1), (0, 0, .22)
        bite.location, bite.rotation_euler = (x + .05, y - 1.20, .74), (1.12, .50, 0)
        fruit.location, fruit.rotation_euler = (1.98, -1.45, .70), (0, .06, 0)
        snack.location = 0, 0, 0
    elif k == 1:
        b.pose(0, 0, (-.75, .45), wide=.3, talk=1, lean=-.16)
        for p in (snowman, *hearts):
            show(p, True)
        snowman.location, snowman.rotation_euler = (-1.02, .1, .08), (0, .05, .15)
        for h, (hx, hz, s) in zip(hearts, ((.10, 3.42, .52), (.50, 3.72, .32), (-.28, 3.86, .24))):
            h.location, h.scale, h.rotation_euler = (hx, -.5, hz + .05 * math.sin(v * 8 + hx)), (s,) * 3, (PI / 2, .15 - hx, 0)
    else:
        b.pose(0, .02 * math.sin(v * 30), (0, 0), wide=1.1, talk=.9)
        show(loot, True)
        for q, sx, sy, sr in SLEEP:
            s = seat(q, sx, sy, sr, -.15 * sx)
            whole_ball(q, False, asleep=True)
            s.pose(0, .04, (0, 0), talk=.2, lean=.12 * (1 if sx < 0 else -1))
        si = seat("si", -2.30, 5.22, .52, 0, 2.98)
        whole_ball("si")
        si.pose(0, 0, (.8, -.3), wide=.8, talk=1)


def pose(f):
    quiet()
    if f >= STORY:                                                  # the ending: one loop
        u = (f - STORY) / LOOP
        switch(True, 0)
        aim((0, -14.6, 3.4), (0, .3, 3.15), 13.4)
        crowd(0, lambda j: (0, .2))
        for j, cc in enumerate(CROWD):
            a = 2 * PI * (u + j / 5)
            h = .34 * abs(math.sin(a))
            balls[cc].pose(h, .10 * max(0, 1 - h * 9) - .03 * h, (.35 * math.sin(a), .25), talk=abs(math.sin(a)), lean=.06 * math.sin(a), blink=max(0, 1 - abs((u + j * .17) % 1 - .5) / .06))
            hats[cc].rotation_euler = -.10, .10 + .12 * math.sin(a - .6), 0
        K.snowfall(1.0)
        return
    t = f / FPS
    K.snowfall(t)
    k = max([j for j, q in enumerate(R) if q[0] <= t + 1e-6], default=-1)
    z = ease(t / OFF)
    aim((.05, -14.6 + .8 * z, 3.6), (0, .3, 2.45), 13.2) if k < 0 else aim(CAM, AT)
    if k < 0:
        lit = t < OFF
        switch(lit, t)
        v = t - OFF
        if lit:
            crowd(t, lambda j: (math.sin(t * 3.2 + j), .2))
        else:
            crowd(t, lambda j: (.9 * math.sin(v * 3.4 + j * .5), .2), True, 1 if v < .4 else 0, lambda j: .5 + .13 * j < v < .62 + .13 * j)
    else:
        lit = R[k][1] <= t < R[k][2]
        switch(lit, t)
        (caught if lit else night)(t, k)


def shoot(name):
    q = time.time()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("FRAME", name, round(time.time() - q, 1), flush=True)


def cover():
    quiet()
    switch(False, 1.0)
    aim(CAM, AT)
    for cc, x, r, look in (("it", -1.05, .95, .6), ("sk", 1.05, 1.1, -.6)):
        b = seat(cc, x, -.1, r)
        only_eyes(cc)
        b.pose(0, 0, (look, 0), wide=1)
    shoot("cover.jpg")


sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device, cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.max_bounces = "CPU", SAMPLES, True, True, .02, 5
cy.caustics_reflective = cy.caustics_refractive = False
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = WIDTH, WIDTH * 16 // 9
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .3
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 96
os.makedirs(OUT, exist_ok=True)
if WHICH == "cover":
    cover()
else:
    if "/" in WHICH:
        a, n = map(int, WHICH.split("/"))
        todo = range(a, STORY + LOOP, n)
    else:
        todo = [int(q) for q in WHICH.split(",")]
    for f in todo:
        pose(f)
        shoot(f"{f:05d}.jpg")
