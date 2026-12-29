"""The big race: 197 glass marbles, four boards, 197 > 100 > 40 > 10 > 1. Physics only; nobody is chosen, the winner comes out of it.
  python glass_world_sim.py SEED glass_world.npz      python glass_world_sim.py scan 24
A board lies in x (across, -HALF..HALF) and s (down the hill). Gravity pulls along s."""
import json
import math
import sys

import numpy as np

FPS, HZ = 24, 240
RAD, HALF = .36, 6.6
QUOTA = [100, 40, 10, 1]
G = 3.3
GATE = 1.6                                                           # seconds before the start gate opens
PEN = 9.5                                                           # behind the finish line
# the parts of a board. peg: x, s, radius, bounce; bar: x0, s0, x1, s1; spin: x, s, arm, turns/s, arms; slide: s, half length, how far, seconds; hole: x, s, radius
TOP = 11.0                                                          # where the start gate is


def pegs(s, rows, step=2.2, r=.2, gap=1.75, b=.55):
    return [("peg", x, s + step * j, r, b) for j in range(rows) for x in np.arange(-HALF + (gap if j % 2 else gap / 2) + .15, HALF - .3, gap)]


def funnel(s, w, x=0.0, d=.55):
    """Two walls that lead to a gap of width w around x."""
    return [("bar", -HALF, s - (x - w / 2 + HALF) * d, x - w / 2, s), ("bar", HALF, s - (HALF - x - w / 2) * d, x + w / 2, s)]


def split(s, x=0.0, w=2.2, d=.8):
    """A roof that sends marbles left and right."""
    return [("bar", x, s, x - w, s + w * d), ("bar", x, s, x + w, s + w * d)]


def wedges(*ss, w=1.5, d=.75):
    """Small ramps at both walls: nobody slides down the wall past everything."""
    return [q for s in ss for q in (("bar", -HALF, s, -HALF + w, s + w * d), ("bar", HALF, s, HALF - w, s + w * d))]


def zig(s, n, reach=8.6, pitch=4.6, d=.42):
    return [q for j in range(n) for q in [("bar", -HALF, s + pitch * j, -HALF + reach, s + pitch * j + reach * d) if j % 2 == 0 else ("bar", HALF, s + pitch * j, HALF - reach, s + pitch * j + reach * d)]]


BOARDS = [
    {"len": 74, "parts": wedges(27.6, 39, 49, 67.6) + pegs(16, 5) + [("spin", -3.3, 31, 2.1, .45, 2), ("spin", 3.3, 31, 2.1, -.45, 2)] + split(36.5, 0, 2.4) + pegs(42, 3, gap=2.1, r=.26) + [("spin", 0, 53, 2.6, .5, 2), ("peg", -4.6, 53, .7, 1.1), ("peg", 4.6, 53, .7, 1.1)] + pegs(59, 4, gap=1.9)},
    {"len": 84, "parts": wedges(26, 40, 74.5) + [("peg", x, s, .62, 1.15) for s, xs in ((16, (-4.4, 0, 4.4)), (19.4, (-2.2, 2.2)), (22.8, (-4.4, 0, 4.4))) for x in xs] + funnel(33, 4.6) + [("spin", 0, 37.4, 2.3, .55, 3)] + [("hole", x, s, .6) for x, s in ((-3.6, 45), (3.6, 45), (0, 49))]
     + zig(54, 2, 7.6) + pegs(64.5, 5, gap=1.9) + [("spin", -3.4, 77.5, 2.0, -.6, 2), ("spin", 3.4, 77.5, 2.0, .6, 2)]},
    {"len": 88, "parts": wedges(23, 37.5, 58.5, 73) + [("slide", 17, 1.7, 4.4, 3.2), ("slide", 21, 1.7, -4.4, 2.8)] + split(25.5, -3.3, 1.6) + split(25.5, 3.3, 1.6) + pegs(31, 3, gap=2.2, r=.3) + zig(40, 2, 8.2) + pegs(50.5, 4, gap=2.0) + [("spin", 0, 61.5, 3.0, .5, 2)] + [("hole", x, s, .8) for x, s in ((-4.2, 66), (0, 66.8), (4.2, 66), (-2.2, 70.5), (2.2, 70.5))]
     + funnel(77.5, 3.6) + [("slide", 81.5, 1.3, 3.0, 2.2)]},
    {"len": 112, "parts": wedges(24, 42, 61.5, 81, 96, 105.5) + pegs(17, 3, gap=2.2, r=.26) + [("spin", -3.3, 27.5, 2.3, .55, 2), ("spin", 3.3, 27.5, 2.3, -.55, 2)] + [("peg", x, s, .62, 1.15) for s, xs in ((33, (-2.4, 2.4)), (36.4, (-4.7, 0, 4.7)), (39.8, (-2.4, 2.4))) for x in xs] + zig(45, 2, 8.0)
     + pegs(55.5, 3, gap=2.0) + [("hole", 0, 66.5, .6)] + [("slide", 71, 1.8, 4.2, 2.6)] + pegs(74.5, 3, gap=2.0) + funnel(85, 3.8) + [("spin", 0, 89.2, 2.1, .7, 3)] + split(94, 0, 2.0) + pegs(99, 3, gap=2.2, r=.26)},
]


def spin_angle(p, t):
    return 2 * math.pi * p[4] * t


def slide_x(p, t):
    return p[3] * math.sin(2 * math.pi * t / p[4])


def smooth(a, n=33):
    g = np.exp(-np.linspace(-2.2, 2.2, n) ** 2 / 1.4)
    return np.convolve(np.pad(a, n // 2, "edge"), g / g.sum(), "valid")


TILT = math.radians(17)
LENS = 50


def world(x, s, h):
    """From the board (across, down the hill, above it) to the world."""
    y = -s
    return np.stack([np.asarray(x, float), y * math.cos(TILT) - h * math.sin(TILT), y * math.sin(TILT) + h * math.cos(TILT)], -1)


def camera(k, x, first, shut):
    """Every picture of a round: camera place and what it looks at, both on the board (x, s, h). x = pictures x marbles x (x, s, fallen); first, shut in seconds."""
    F, n = BOARDS[k]["len"], len(x)
    cs, cx = np.zeros(n), np.zeros(n)
    for f in range(n):
        s = np.where(x[f, :, 2] > 0, -99, x[f, :, 1])
        o = np.argsort(-s)[:6]
        w = np.array([.42, .2, .14, .1, .08, .06])[:len(o)] * np.clip(1 - (s[o[0]] - s[o] - 4) / 5, 0, 1)
        w /= w.sum()
        cs[f], cx[f] = (s[o] * w).sum(), (x[f, o, 0] * w).sum()
    t = np.arange(n) / FPS
    cs = np.minimum(cs, F - (.4 if k < 3 else .8))
    cs = smooth(np.where(t < GATE, TOP - (2.2 if k == 0 else .6), cs), 41)
    cx = smooth(np.clip(cx, -4, 4) * np.clip(1 - (cs - F + 9) / 7, 0, 1), 61)
    near = np.zeros(n)
    if k == 3:                                                      # to the podium
        u = np.clip((t - first - .5) / 2.2, 0, 1)
        near = u * u * (3 - 2 * u)
        cs = cs * (1 - near) + (F + 4.6) * near
    wide = smooth(np.clip(1 - (t - GATE + .5) / 2.0, 0, 1), 25) * (1 if k == 0 else .35)
    a = .22 * np.sin((t - first) * .45) * near                      # a slow walk around the winner
    dist = 9.2 + 6.0 * wide - 5.2 * near
    pos = np.stack([.42 * cx + np.sin(a) * dist, cs + np.cos(a) * dist, 9.4 + 4.6 * wide - 7.1 * near], 1)
    see = np.stack([.62 * cx, cs - (1.7 - 1.3 * wide) * (1 - near), .0 + .55 * near], 1)
    return pos, see


def project(pos, see, p, w=1920, h=1080):
    """Where a point of the board lands in the picture (sensor 36 mm high): x, y, pixels for one unit."""
    a, b, q = world(*pos), world(*see), world(*p)
    d = (b - a) / np.linalg.norm(b - a)
    r = np.cross(d, (0, 0, 1))
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    q = q - a
    z = float(q @ d)
    m = LENS / 36 * h / max(z, .1)
    return w / 2 + float(q @ r) * m, h / 2 - float(q @ u) * m, m


SLOW, BEFORE, AFTER = 4, 1.6, .16                                      # the replay of the finish: 4 times slower, from 1.5 s before to 0.16 s after


def replay(r):
    """The last moments of the final again: (pictures x marbles x 3), the times, camera places and views."""
    first = r["t"][0]
    t = np.arange(first - BEFORE, first + AFTER, 1 / FPS / SLOW)
    g = np.arange(len(r["x"])) / FPS
    x = np.stack([np.stack([np.interp(t, g, r["x"][:, j, c]) for c in range(3)], 1) for j in range(r["x"].shape[1])], 1)
    F = BOARDS[3]["len"]
    n = len(t)
    two = np.argsort(-r["x"][int(first * FPS), :, 1])[:2]           # both rivals stay in the picture
    s = smooth(np.minimum(x[:, two, 1].max(1), F - .2), 41)
    cx = smooth(x[:, two, 0].mean(1), 61)
    u = np.linspace(0, 1, n)
    pos = np.stack([cx + 1.8 - 1.6 * u, s + 6.6 - .5 * u, 4.0 + 0 * u], 1)
    return x, t, pos, np.stack([cx, s - .1, .2 + 0 * u], 1)


def load(path):
    """The four rounds as saved: x (pictures x marbles x 3), who, done, t, fell, hits, shut, lead; and the first picture of each."""
    d = np.load(path)
    cc, meta, out, at = [str(c) for c in d["cc"]], json.loads(str(d["meta"])), [], 0
    for k, m in enumerate(meta):
        m["x"], m["who"], m["at"] = d[f"x{k}"] / 1000, [cc[i] for i in d[f"who{k}"]], at
        at += len(m["x"])
        out.append(m)
    return out, at


def codes():
    import escape as X
    return list(X.NAME)


def round_(k, who, rng):
    """One round: a list of (x, s, state) per picture, the order of arrival, who fell, the bumps."""
    import pymunk
    sp = pymunk.Space()
    sp.gravity, sp.iterations, sp.damping = (0, G), 14, .80
    b = BOARDS[k]
    F = b["len"]
    st = sp.static_body

    def seg(a, c, r=.12, e=.35):
        q = pymunk.Segment(st, a, c, r)
        q.elasticity, q.friction = e, .05
        sp.add(q)
        return q
    for x in (-1, 1):
        seg((x * (HALF + .3), -4), (x * (HALF + .3), F + PEN), .3)
    seg((-HALF, F + PEN + .3), (HALF, F + PEN + .3), .3)
    gate, holes, moving = seg((-HALF, TOP), (HALF, TOP)), [], []
    for p in b["parts"]:
        if p[0] == "peg":
            q = pymunk.Circle(st, p[3], (p[1], p[2]))
            q.elasticity, q.friction = p[4], .05
            sp.add(q)
        elif p[0] == "bar":
            seg(p[1:3], p[3:5])
        elif p[0] == "hole":
            holes.append(p[1:])
        else:
            bd = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            if p[0] == "spin":
                bd.position = p[1:3]
                sh = [pymunk.Segment(bd, (0, 0), (p[3] * math.cos(a), p[3] * math.sin(a)), .14) for a in (2 * math.pi * j / p[5] for j in range(p[5]))]
                bd.angular_velocity = 2 * math.pi * p[4]
            else:
                bd.position = (0, p[1])
                sh = [pymunk.Segment(bd, (-p[2], 0), (0, -.55), .14), pymunk.Segment(bd, (0, -.55), (p[2], 0), .14)]
            for q in sh:
                q.elasticity, q.friction = .5, .05
            sp.add(bd, *sh)
            moving.append((p, bd))
    n = len(who)
    per = 17
    slots = [(-HALF + .42 + .735 * (j % per), TOP - .55 - .74 * (j // per)) for j in range(n)] if n > per else [((j - (n - 1) / 2) * min(1.1, 12 / n), TOP - .5) for j in range(n)]
    if n % per and n > per:                                         # the last row in the middle
        for j in range(n - n % per, n):
            slots[j] = (slots[j][0] + .735 * (per - n % per) / 2, slots[j][1])
    if n < 60 and n > per:                                          # looser rows
        slots = [((j % 10 - 4.5) * 1.25 + (.3 if j // 10 % 2 else -.3), TOP - .55 - 1.0 * (j // 10)) for j in range(n)]
    order = rng.permutation(n)
    balls = []
    for j in range(n):
        bd = pymunk.Body(1, pymunk.moment_for_circle(1, 0, RAD))
        bd.position = (slots[order[j]][0] + rng.normal(0, .01), slots[order[j]][1])
        q = pymunk.Circle(bd, RAD)
        q.elasticity, q.friction = .45, .05
        q.who = j
        sp.add(bd, q)
        balls.append((bd, q))
    hits, t = [], 0.0

    def bump(arb, _space, _data):
        v = arb.total_impulse.length
        if v > 1.6 and arb.is_first_contact:
            w = [q.who for q in arb.shapes if hasattr(q, "who")]
            hits.append((round(sp.t, 3), round(min(1, v / 7), 2), w[0] if w else 0, len(w)))
    sp.t = 0.0
    if hasattr(sp, "on_collision"):
        sp.on_collision(None, None, post_solve=bump)
    else:
        sp.add_default_collision_handler().post_solve = bump
    done, fell, out, shut, vis = [], {}, [], None, np.zeros(n)
    dt, tick = 1 / HZ, HZ // FPS
    quota = QUOTA[k]
    while True:
        out.append(np.array([[*bd.position, f] for (bd, _), f in zip(balls, vis)]))
        for _ in range(tick):
            t += dt
            sp.t = t
            if gate is not None and t > GATE:
                sp.remove(gate)
                gate = None
            for p, bd in moving:
                if p[0] == "slide":
                    bd.velocity = ((slide_x(p, t + dt) - slide_x(p, t)) / dt, 0)
                    bd.position = (slide_x(p, t), p[1])
            sp.step(dt)
            now = []
            for j, (bd, q) in enumerate(balls):
                x, s = bd.position
                if j in fell:
                    vis[j] = t - fell[j][0]
                    continue
                if j in done:
                    if k == 3:                                      # the winner rolls to the podium
                        bd.velocity = bd.velocity * (1 - 2.2 * dt) + pymunk.Vec2d(-x * 9, (F + 4.6 - s) * 9 - G) * dt
                    else:
                        bd.velocity *= 1 - .5 * dt
                    continue
                for hx, hs, hr in holes:
                    if math.hypot(x - hx, s - hs) < hr * .82:
                        fell[j] = (t, hx, hs)
                        sp.remove(bd, q)
                        break
                else:
                    if s > F + .1:
                        now.append((s, j))
                    v = bd.velocity.length
                    if v < .25 and t > GATE + 2 and s < F - 3 and rng.random() < dt * 1.5:     # a shy marble gets a nudge
                        bd.velocity += pymunk.Vec2d(rng.choice((-1, 1)) * 2.2, -1.2)
            for s, j in sorted(now, reverse=True):
                if len(done) < quota:
                    done.append(j)
                    round_.t.append(round(t, 3))
                else:
                    balls[j][0].position = (balls[j][0].position[0], F - RAD - .2)
            if shut is None and len(done) == quota:
                shut = t
                seg((-HALF, F - .1), (HALF, F - .1), .14)
        if shut is not None and t > shut + (2.6 if k < 3 else 11.0):
            break
        if t > 90 or n - len(fell) < quota:
            print("round", k + 1, "failed: secs", round(t), "fell", len(fell), "home", len(done), file=sys.stderr)
            return None
    return np.array(out), done, fell, hits, shut


def race(seed):
    rng = np.random.default_rng(seed)
    who, res = np.arange(197), []
    for k in range(4):
        round_.t = []
        r = round_(k, who, rng)
        if r is None:
            return None
        out, done, fell, hits, shut = r
        res.append({"who": who.copy(), "x": out, "done": list(done), "t": list(round_.t), "fell": fell, "hits": hits, "shut": shut})
        who = who[np.array(done)]
    return res


def leaders(r):
    """Who is first, when (changes that last half a second)."""
    s = r["x"][:, :, 1].copy()
    s[r["x"][:, :, 2] > 0] = -9
    for j, t in zip(r["done"], r["t"]):
        s[int(t * FPS) + 1:, j] = 1000 - t
    a = s.argmax(1)
    out = []
    for f in range(int(GATE * FPS) + 12, len(a) - 12):
        if (not out or out[-1][1] != a[f]) and (a[f:f + 12] == a[f]).all():
            out.append((round(f / FPS, 2), int(a[f])))
    return out


def one(seed):
    cc, r = codes(), race(seed)
    if r is None:
        return seed, "failed"
    w = cc[r[3]["who"][r[3]["done"][0]]]
    f = r[3]["x"][int(r[3]["t"][0] * FPS)]
    gap = np.sort(np.where(f[:, 2] > 0, -9, f[:, 1]))[::-1][:3]
    return seed, w, "secs", [round(len(q["x"]) / FPS, 1) for q in r], "first/shut", [(q["t"][0], round(q["shut"], 1)) for q in r], "fell", [len(q["fell"]) for q in r], "leads", [len(leaders(q)) for q in r], "final", [(cc[r[3]["who"][j]], t) for t, j in leaders(r[3])][-5:], "gap", round(gap[0] - gap[1], 1)


def main():
    if sys.argv[1] == "scan":
        import multiprocessing as mp
        a, b = map(int, sys.argv[2].split("-"))
        with mp.Pool(4) as p:
            for r in p.imap_unordered(one, range(a, b)):
                print(*r, flush=True)
        return
    r = race(int(sys.argv[1]))
    d = {"cc": np.array(codes())}
    for k, q in enumerate(r):
        d[f"x{k}"] = np.round(q["x"] * [1000, 1000, 1000]).astype(np.int32)
        d[f"who{k}"] = q["who"].astype(np.uint8)
    d["meta"] = np.array(json.dumps([{"done": [int(a) for a in q["done"]], "t": q["t"], "fell": {int(a): [round(float(c), 3) for c in b] for a, b in q["fell"].items()}, "hits": q["hits"], "shut": q["shut"], "lead": leaders(q)} for q in r]))
    np.savez_compressed(sys.argv[2], **d)
    print(one(int(sys.argv[1])))


if __name__ == "__main__":
    main()
