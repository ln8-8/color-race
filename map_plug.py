"""The Netherlands pulls the plug out of the sea: a story on a 3D map, the picture only (map_plug_finish.py adds the few words and the sound).
  python map_plug.py OUT WIDTH SAMPLES FRAMES      FRAMES = "SHARD/SHARDS" or "3,40,70"
Map outlines: Natural Earth (public domain), cut by map_make.py. x = east, y = north, one unit = one degree of latitude, (0, 0) = 52 N 0 E."""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

import style_kit as K
from style_kit import PI, area, cam, co, cube, cyl, mat, poly, sc, sphere, tube, world

OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, END = 24, 18.0
rng = random.Random(5)
MAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "map_channel.json")))
HOLE = Vector((1.75, 2.35, -.8))
POP = 1.5
ease = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, u)))   # noqa: E731


def back(u):
    u = min(1, max(0, u)) - 1
    return 1 + 2.7 * u ** 3 + 1.7 * u * u


def lerp(a, b, u):
    return a + (b - a) * u


def path(keys, t):
    """Smooth between (time, value) keys; a value is a number or a tuple."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t < b:
            u = ease((t - a) / (b - a))
            return tuple(lerp(x, y, u) for x, y in zip(p, q)) if isinstance(p, tuple) else lerp(p, q, u)
    return keys[-1][1]


def group(*parts, parent=None):
    e = bpy.data.objects.new("e", None)
    sc.collection.objects.link(e)
    e.parent = parent
    for o in parts:
        o.parent = e
    return e


def show(e, on):
    for o in (e, *e.children_recursive):
        o.hide_render = not on


def paint(m, col):
    next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = col


# ---------------------------------------------------------------- the world
world("cfe6ff", .75)
area((12, 3, 12), (1, 0, 0), 9, 900, "bcd4ff")
_s = bpy.data.lights.new("sun", "SUN")
_s.energy, _s.angle, _s.color = 4.2, .07, K.rgb("ffeccd")[:3]
_o = bpy.data.objects.new("sun", _s)
sc.collection.objects.link(_o)
_o.rotation_euler = Vector((.55, .60, -1.0)).to_track_quat("-Z", "Y").to_euler()
LAND = {"gb": "8fc46a", "ie": "6fb58a", "fr": "e8c25a", "be": "e59a56", "nl": "f07f3c", "de": "c9a27a", "lu": "a9c27a", "ch": "d98a80", "es": "e0a45a", "it": "9cc07a", "at": "d3b088",
        "no": "a8b7c9", "se": "b9c48f", "dk": "d98f7f", "pl": "c7b3a0", "cz": "b5a6c2"}
for cc, polys in MAP.items():
    m = mat(LAND.get(cc, "bdb49a"), .55, .25, bump=.12, scale=3, dist=.03)
    for p in polys:
        poly(p if False else [(x, y - 52) for x, y in p], .40, m, (0, 0, -.42), (0, 0, 0), .02)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=60, location=(0, 0, -.80))
bed = bpy.context.object
from mathutils import noise  # noqa: E402
for v in bed.data.vertices:
    v.co.z += .10 * noise.noise(Vector((v.co.x * .55, v.co.y * .55, 1))) + .03 * noise.noise(Vector((v.co.x * 2.2, v.co.y * 2.2, 4)))
K.put(bed, mat("dcb679", .75, .15, bump=.25, scale=14, dist=.03))
WATER = mat("2f9be0", .07, .5, bump=.35, scale=2.4, dist=.05)
sea = K.plane(0, WATER, 90)
BUMP = next(x for x in WATER.node_tree.nodes if x.type == "TEX_NOISE")
BUMP.noise_dimensions = "4D"

hole = group(cyl((0, 0, .0), .40, .10, mat("d5dbe2", .18, .5, .9)), cyl((0, 0, .03), .31, .08, mat("05060a", .9)),
             cube((0, 0, .08), (.60, .05, .03), mat("aeb6c0", .2, .4, .9), .01), cube((0, 0, .08), (.05, .60, .03), mat("aeb6c0", .2, .4, .9), .01))
hole.location = HOLE + Vector((0, 0, .06))
rubber, steel = mat("22242c", .35, .4), mat("dfe4ea", .15, .4, 1)
plug = group(cyl((0, 0, 0), .34, .22, rubber, bev=.05), cyl((0, 0, .13), .40, .08, rubber, bev=.03), K.tube([(.13 * math.cos(a * PI / 8), 0, .28 + .13 * math.sin(a * PI / 8)) for a in range(16)], .03, steel, True))
rope = cyl((0, 0, 0), .035, 1, mat("f3e2b8", .7), bev=0, v=12)
foam = mat("ffffff", .4, .2)
swirl = group(*[tube([((.35 + .13 * i + .5 * j) * math.cos(i * .42 + j * 2.1 + k * PI), (.35 + .13 * i + .5 * j) * math.sin(i * .42 + j * 2.1 + k * PI), .03) for i in range(9)], .035, foam) for j in range(3) for k in range(2)])


def boat(col):
    hull = poly([(-.42, .14), (.46, .14), (.34, -.14), (-.32, -.14)], .13, mat(col, .3, .6), (0, 0, 0), bev=.03)
    return group(hull, cube((-.05, 0, .24), (.34, .2, .2), mat("ffffff", .4, .4), .03), cyl((.02, 0, .42), .05, .2, mat("e8443a", .3, .5)))


boats = [(boat("e8443a"), (.95, 3.9), .5), (boat("2b6cd8"), (-.35, -2.15), -.35)]
fish = group(sphere((0, 0, 0), (.24, .10, .15), mat("ff8a2a", .3, .6), 24), poly([(0, 0), (.18, .14), (.18, -.14)], .02, mat("ff6a1a", .3, .6), (.18, 0, 0)), sphere((-.13, -.09, .04), .035, K.black, 12))


def mill():
    b, r = mat("f6efe2", .6), mat("c9452f", .5)
    tower = cyl((0, 0, .42), .2, .84, b, bev=.02, v=8)
    top = sphere((0, 0, .86), (.2, .2, .15), r, 20)
    arms = group(*[cube((.36 * math.cos(a), 0, .36 * math.sin(a)), (.68, .03, .13), mat("fdfaf2", .5), .01, (0, -a, 0)) for a in (0, PI / 2, PI, PI * 1.5)], sphere((0, -.02, 0), .06, r, 12))
    arms.location = (0, -.25, .86)
    g = group(tower, top)
    arms.parent = g
    return g, arms


mills = [(*mill(), p, d) for p, d in (((2.35, 1.25), 0), ((1.05, 1.1), .25), ((2.75, 3.3), .5), ((.75, 3.0), .7))]
tulips = []
stem = mat("3f9a45", .6)
for k in range(46):
    x, y = 1.05 + .23 * (k % 9), [.35, 1.75, 1.98, 3.75, 3.98, 2.9][k // 9]
    if k // 9 == 0:
        x += .35
    g = group(cyl((0, 0, .10), .018, .2, stem, bev=0, v=8), sphere((0, 0, .25), (.07, .07, .09), mat(["ff4f6a", "ffc52e", "ff8a2a", "d65ad0"][k // 9 % 4], .4, .3), 14))
    tulips.append((g, (x + rng.uniform(-.04, .04), y + rng.uniform(-.04, .04)), rng.uniform(0, .8)))


class Ball:
    """A country: a flag ball with eyes, brows and a mouth that can change in every picture."""
    def __init__(self, cc, r, hat):
        self.r, self.e = r, group()
        self.body = group(sphere((0, 0, 0), 1, mat(None, .22, .6, flag=cc, fs=.5), 64), parent=self.e)
        dark = mat("17161c", .4, .4)
        self.eye, self.pup, self.brow = [], [], []
        for s in (-1, 1):
            self.eye.append(group(sphere((0, 0, 0), (.31, .16, .37), K.white, 40), parent=self.body))
            self.eye[-1].location = (s * .335, -.86, .20)
            self.pup.append(group(sphere((0, 0, 0), (.15, .07, .18), K.black, 24), sphere((.05, -.05, .08), .045, K.white, 12), parent=self.eye[-1]))
            self.brow.append(group(tube([(-.26, 0, 0), (0, -.03, .05), (.26, 0, 0)], .055, dark), parent=self.body))
        self.mouth = group(sphere((0, 0, 0), (.24, .10, .22), mat("4a0f1a", .4), 28), sphere((0, -.05, -.10), (.15, .07, .08), mat("ff6b7d", .4), 20), parent=self.body)
        self.mouth.location = (0, -.93, -.33)
        self.hat = group(*hat, parent=self.body)

    def pose(self, loc, look=(0, 0), opened=1, brow=0, lift=0, mouth=.25, wide=1, lean=0, turn=0, squash=0, shake=0, pupil=1, t=0):
        """brow > 0 angry, < 0 worried; lift = brows up; mouth 0..1; squash > 0 flat."""
        r = self.r
        self.e.location = (loc[0] + shake * math.sin(t * 60) * .05, loc[1], loc[2] + r * (1 - squash) * .97)
        self.e.scale = (r * (1 + squash * .6), r * (1 + squash * .6), r * (1 - squash))
        self.body.rotation_euler = (-.50, lean, turn)
        blink = 1 if (t * 1.0 + self.r * 7) % 2.7 > .11 else .06
        for k, s in enumerate((-1, 1)):
            self.eye[k].scale = (1, 1, max(.05, opened * blink))
            self.pup[k].location = (look[0] * .13, -.135, look[1] * .15)
            self.pup[k].scale = (pupil,) * 3
            self.brow[k].location = (s * .335, -.95, .64 + lift * .12 - max(0, brow) * .10)
            self.brow[k].rotation_euler = (0, s * -brow * .55, 0)
        self.mouth.scale = (wide, 1, max(.12, mouth * 1.5))


hatm, band = mat("1b1c24", .35, .5), mat("c9303a", .5)
UK = Ball("gb", 1.22, [cyl((0, .12, .98), .62, .07, hatm, bev=.03), cyl((0, .12, 1.36), .42, .72, hatm, bev=.04), cyl((0, .12, 1.09), .43, .15, band, bev=.01)])
FR = Ball("fr", 1.27, [sphere((.12, .05, .93), (.66, .62, .22), mat("23315e", .8), 36), cyl((.12, .05, 1.16), .04, .16, mat("23315e", .8)),
                       tube([(-.42, -1.0, -.10), (-.22, -1.06, -.20), (0, -1.06, -.11), (.22, -1.06, -.20), (.42, -1.0, -.10)], .05, hatm)])
NL = Ball("nl", 1.14, [sphere((0, .08, .72), (.76, .74, .42), mat("ff7a1a", .85, bump=.5, scale=30), 40), sphere((0, .08, 1.2), .17, mat("ffffff", .9, bump=.6, scale=30), 24)])
bag = mat("e0a24e", .6, .2, bump=.2, scale=9)
baguette = group(sphere((0, 0, 0), (.17, .17, .95), bag, 32), *[cube((0, -.15, z), (.24, .05, .06), mat("f6d9a0", .7), .02, (0, .5, 0)) for z in (-.5, -.17, .17, .5)])
china, blue = mat("fbfaf6", .15, .9), mat("2f63c9", .2, .8)
pot = group(sphere((0, 0, 0), (.62, .62, .52), china, 40), cyl((0, 0, .50), .30, .08, blue, bev=.03), sphere((0, 0, .62), .10, blue, 20), cyl((0, 0, -.02), .625, .10, blue, bev=.02),
            tube([(.50, 0, -.10), (.80, 0, .02), (.92, 0, .30), (1.10, 0, .42)], .11, china), tube([(-.50, 0, .28), (-.92, 0, .30), (-.95, 0, -.15), (-.52, 0, -.25)], .07, china))
TEA = mat("b06a2a", .1, .6)
pour = cyl((0, 0, 0), .10, 1, TEA, bev=0, v=20)
cup = group(cyl((0, 0, 0), .26, .30, china, bev=.05), cyl((0, 0, .13), .21, .06, TEA, bev=0), tube([(.24, 0, .08), (.42, 0, .08), (.42, 0, -.10), (.24, 0, -.08)], .035, china))


def stick(o, a, b):
    a, b = Vector(a), Vector(b)
    o.location, o.rotation_euler, o.scale.z = (a + b) / 2, (b - a).to_track_quat("Z", "Y").to_euler(), (b - a).length


def hop(t, a, b, n, h):
    return abs(math.sin((t - a) / (b - a) * n * PI)) * h if a < t < b else 0


LEVEL = [(0, -.10), (POP, -.10), (5.0, -1.15), (13.2, -1.15), (17.2, -.10)]
CAM = [(0, ((1.0, -15.4, 18.0), (1.35, .55, 0))), (1.3, ((1.2, -14.4, 17.0), (1.45, .85, 0))), (3.2, ((1.0, -15.8, 18.4), (1.25, .5, 0))), (7.3, ((.9, -15.6, 18.2), (1.15, .45, 0))),
       (8.3, ((.4, -15.0, 15.2), (.45, -1.6, 0))), (10.2, ((-.4, -13.6, 14.2), (-.35, -.4, 0))), (12.8, ((-.45, -12.4, 13.2), (-.45, -.05, 0))), (14.0, ((.9, -15.8, 18.4), (1.05, .45, 0))), (END, ((1.0, -15.4, 18.0), (1.35, .55, 0)))]
P_UK, P_NL, P_FR = (-1.05, .3), (3.95, .1), (1.0, -4.35)
BLUE, BROWN = K.rgb("2f9be0"), K.rgb("a8622a")


def scene(t):
    lvl = path(LEVEL, t)
    sea.location.z = lvl
    sea.hide_render = lvl < -1.1
    BUMP.inputs["W"].default_value = t * .7
    paint(WATER, tuple(lerp(a, b, ease((t - 13.0) / .3) * (1 - ease((t - 17.0) / .9))) for a, b in zip(BLUE, BROWN)))
    gone = min(1, max(0, (t - POP) / 3.5))
    # the plug: two pulls, then it flies to the Netherlands
    tug = .10 * max(0, math.sin((t - .25) * 2 * PI / .62)) * (t < POP) * (t > .25)
    u = min(1, max(0, (t - POP) / .9))
    a = HOLE + Vector((0, 0, .72 + tug * 1.2))
    b = Vector((P_NL[0] - .75, P_NL[1] - 1.25, .15))
    pl = a.lerp(b, u) + Vector((0, 0, 3.4 * math.sin(u * PI)))
    plug.location, plug.rotation_euler = pl, (0, u * 2 * PI + (PI * .5 if u >= 1 else 0) * 0, u * 1.0)
    rope.hide_render = u >= 1
    stick(rope, pl + Vector((0, 0, .38)), (P_NL[0] - .55, P_NL[1] - .7, .75))
    show(swirl, POP < t < 6 and lvl > -.68)
    swirl.location, swirl.rotation_euler.z = (HOLE.x, HOLE.y, lvl + .03), t * 9
    swirl.scale = (min(1, (t - POP) * 3 + .01) * (1 - .4 * gone),) * 2 + (1,)
    for o, (x, y), tilt in boats:
        z = max(lvl, -.62)
        dry = ease((-.55 - lvl) / .25)
        o.location = (x + .12 * math.sin(t * 1.2 + x), y, z + .10 + .03 * math.sin(t * 3 + y) * (1 - dry))
        o.rotation_euler = (.1 * math.sin(t * 2.2 + y) * (1 - dry), tilt * dry * 1.2, .25 * tilt)
    on = 3.4 < t < 13.6
    show(fish, on)
    fish.location = (.55, 1.9, -.62 + abs(math.sin(t * 7)) * .55 * (1 if t % 2.2 < 1.5 else .15))
    fish.rotation_euler = (0, math.sin(t * 14) * .5, .4)
    for g, arms, (x, y), d in mills:
        s = back((t - 5.3 - d) / .35) * (1 - ease((t - 14.2 - d * .6) / .8) * 0)
        show(g, s > .01)
        g.location, g.scale = (x, y, -.75), (max(.01, s) * 1.12,) * 3
        arms.rotation_euler.y = t * 2.6 + d * 5
    for g, (x, y), d in tulips:
        s = back((t - 5.4 - d) / .25)
        show(g, s > .01)
        g.location, g.scale = (x, y, -.75), (max(.01, s) * 1.35,) * 3
    # ------------------------------------------------ the countries
    pull = tug * 1.2
    nlz = hop(t, 2.9, 5.2, 4, .75) + hop(t, 6.3, 7.3, 2, .35)
    n = dict(look=(-.8, .3), mouth=.25, brow=0)
    if t < POP:
        n = dict(look=(-.9, .5), brow=.7, mouth=.10 + pull, lean=.10 + pull * 2.2, squash=pull * .8, opened=.75)
    elif t < 2.9:
        n = dict(look=(-.4, .9 if t < 2.3 else 0), lift=.8, mouth=.55, squash=.18 * math.exp(-(t - POP) * 6) if t > POP else 0)
    elif t < 7.3:
        n = dict(look=(-.7, .1), lift=.6, mouth=.75, wide=1.25, lean=.12 * math.sin(t * 9))
    elif t < 13.2:
        n = dict(look=(-1, -.4), lift=.4, mouth=.2)
    else:
        n = dict(look=(-.9, .2), brow=-.9, lift=.5, mouth=.6, shake=.7)
    NL.pose((*P_NL, nlz), t=t, **n)
    # the United Kingdom: calm with its tea, then not calm at all
    x, y, z = *P_UK, 0
    if t < POP + .5:
        k = dict(look=(.1, -.2), opened=.55, mouth=.12)
    elif t < 4.6:
        k = dict(look=(.9, .5 - .5 * gone), lift=.7, mouth=.18 + .25 * gone, pupil=1 - .25 * gone)
    elif t < 7.7:
        k = dict(look=(1, 0), brow=1, mouth=.55 + .35 * abs(math.sin(t * 9)) * (4.7 < t < 6.2), wide=1.2, shake=1 if t < 6.2 else 0)
        z = hop(t, 4.7, 6.1, 3, .25)
    elif t < 9.4:
        k = dict(look=(.6, -1), lift=.9, mouth=.12, pupil=.8)
    elif t < 11.2:
        k = dict(look=(1 if t > 10.2 else .7, -.2 if t > 10.2 else -.8), lift=1, brow=-.5, mouth=.22, pupil=.5, opened=1.15)
    elif t < 13.0:
        k = dict(look=(.2, .3), lift=1, brow=-1, mouth=1.0 + .1 * math.sin(t * 40), wide=1.35, shake=1.4, pupil=.45, opened=1.2)
    else:
        k = dict(look=(.9, .2), brow=.9, mouth=.35, lean=.12)
    UK.pose((x, y, z), t=t, **k)
    show(cup, t < 4.7 + .7)
    cu = min(1, max(0, (t - 4.7) / .7))
    cup.location = (x + 1.2 - cu * 1.2, y - .75 - cu * .6, .55 + .06 * math.sin(t * 2) + 2.2 * math.sin(cu * PI) - cu * .3)
    cup.rotation_euler = (0, cu * 7, 0)
    # France walks over the dry sea
    fx, fy = path([(8.7, P_FR), (10.2, (1.15, -1.45))], t)
    fz = hop(t, 8.7, 10.2, 4, .55) + hop(t, 7.6, 8.4, 1, .3)
    f = dict(look=(-.2, .6), mouth=.15)
    if t > 7.5:
        f = dict(look=(-.7, .8), lift=.8, mouth=.55 + .3 * abs(math.sin(t * 8)) * (t < 8.7 or 10.3 < t < 11.3), wide=1.25, lean=-.10 * math.sin(t * 8) * (t < 11.4))
    if t > 13.2:
        f = dict(look=(.3, -.9), lift=.5, mouth=.2)
        fz = max(0, lvl + .78) * .9 + .05 * math.sin(t * 4)
    seabed = -.70 * ease((fy + 2.9) / .35) * (1 - ease((fy + 1.75) / .3))
    FR.pose((fx, fy, fz + seabed * (t < 13.2)), t=t, **f)
    show(baguette, t > 7.4)
    w = t > 13.4
    baguette.location = (fx + 1.12, fy - .9, fz + 1.05 - (.35 * abs(math.sin((t - 13.4) * 2.4)) if w else 0))
    baguette.rotation_euler = (-.3, (.35 + .25 * math.sin(t * 8)) if not w else 2.6, 0)
    # tea back into the sea
    q = back((t - 13.0) / .4) * (1 - ease((t - 16.9) / .4))
    show(pot, q > .02)
    show(pour, 13.5 < t < 16.9)
    tip = ease((t - 13.2) / .4)
    pot.location, pot.scale, pot.rotation_euler = (.35, 1.05, 2.5), (max(.01, q) * 1.25,) * 3, (-.25, .75 * tip, .15)
    stick(pour, (1.62, 1.1, 1.75), (1.72, 1.35, max(-.78, lvl)))
    pour.scale.x = pour.scale.y = 1 + .15 * math.sin(t * 30)
    pos, at = path([(k_, v[0]) for k_, v in CAM], t), path([(k_, v[1]) for k_, v in CAM], t)
    kick = .12 * math.exp(-(t - POP) * 5) * math.sin(t * 70) if t > POP else 0
    co.location = Vector(pos) + Vector((kick, 0, kick))
    co.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


cam.lens, cam.dof.use_dof = 50, False
K.render(OUT, WIDTH, SAMPLES, FPS, thr=.05, bounces=4, exposure=.45)
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Standard", "Medium High Contrast", -.55
if WHICH == "heads":                                                # where the heads are in every picture, for the speech
    from bpy_extras.object_utils import world_to_camera_view as see
    sc.render.resolution_y = WIDTH * 16 // 9
    out = []
    for f in range(round(END * FPS)):
        scene(f / FPS)
        bpy.context.view_layer.update()
        out.append([[round(q, 4) for q in see(sc, co, b.e.matrix_world.translation + Vector((0, .3, b.r * (1.35 if b is UK else .95))))[:2]] for b in (NL, UK, FR)])
    json.dump(out, open("map_plug.json", "w"))
    sys.exit()
for f in K.frames(WHICH, round(END * FPS)):
    scene(f / FPS)
    K.shoot(OUT, f"{f:05d}.jpg")
