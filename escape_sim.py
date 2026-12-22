"""ESCAPE long videos, part 1: the race. Marbles roll sideways through zones while a danger chases them from the left.

Every zone is simulated first (60 states per second) and drawn later, so the picture can be rendered in parallel, in any
size, and in slow motion. The race is real physics; the danger keeps the pressure on by staying close to the last marble."""
import math
import random

import pymunk

FPS, SUB = 60, 4
CEIL = 800                       # height of the tunnel above the floor

# name, danger, how many get out (start field: 40)
PYRAMID = [
    dict(key="sand", title="THE SAND FLOOD", out=32),
    dict(key="scarab", title="SCARAB TUNNEL", out=25),
    dict(key="boulder", title="THE GIANT BOULDER", out=18),
    dict(key="poison", title="POISON RIVER", out=12),
    dict(key="spikes", title="THE CRUSHING WALL", out=8),
    dict(key="fire", title="HALL OF FIRE", out=5),
    dict(key="mummy", title="THE MUMMY KING", out=1),
]
SHIP = [
    dict(key="flood", title="THE SHIP IS SINKING", out=32),
    dict(key="ghosts", title="GHOST CREW", out=25),
    dict(key="cannon", title="RUNAWAY CANNON", out=18),
    dict(key="shark", title="THE SHARK", out=12),
    dict(key="storm", title="LIGHTNING STORM", out=8),
    dict(key="captain", title="CAPTAIN BONES", out=5),
    dict(key="kraken", title="THE KRAKEN", out=1),
]
PARTS = ["bumps", "steps", "wheel", "pegs", "hammer", "gate", "jump", "fork", "washboard"]
SHIP_PARTS = ["bumps", "steps", "wheel", "pegs", "hammer", "hatches", "jump", "fork", "trampoline", "hatches"]


class Zone:
    """The course of one zone: a floor polyline going down to the right plus moving parts."""

    def __init__(self, rng, length, r, parts=PARTS):
        self.rng, self.r = rng, r
        self.space = pymunk.Space()
        self.space.gravity = (0, 1500)
        self.space.iterations = 14
        self.floor = [(-900.0, -60.0), (0.0, 0.0)]
        self.kin = []            # (kind, body, data)
        self.pegs = []           # (x, y, radius)
        self.boosts = []         # (x0, x1, y0, y1)
        self.parts_at = []       # (x0, x1, part)
        self.plats = []          # extra static platforms [(a, b)]
        self.run(1500, 0.06)
        last = None
        while self.x < length:
            kind = rng.choice([p for p in parts if p != last])
            last = kind
            x_start = self.x
            getattr(self, "_" + kind)()
            self.parts_at.append((x_start, self.x, kind))
            self.run(rng.uniform(350, 600), rng.uniform(0.07, 0.12))
        self.exit_x = self.x + 250
        self.run(2600, 0.03)
        st = self.space.static_body
        for a, b in zip(self.floor, self.floor[1:]):
            self._seg(st, a, b, 14)
            self._seg(st, (a[0], a[1] - CEIL), (b[0], b[1] - CEIL), 14)      # roof
        self._seg(st, (-900, -60), (-900, -1000), 14)

    def _seg(self, body, a, b, rad, el=0.25, fr=0.35):
        s = pymunk.Segment(body, a, b, rad)
        s.elasticity, s.friction = el, fr
        if body.body_type == pymunk.Body.KINEMATIC:
            s.filter = pymunk.ShapeFilter(categories=2)      # moving parts: a marble that fell behind passes through
        else:
            s.filter = pymunk.ShapeFilter(categories=4)
        self.space.add(s)
        return s

    @property
    def x(self):
        return self.floor[-1][0]

    @property
    def y(self):
        return self.floor[-1][1]

    def run(self, dx, slope):
        self.floor.append((self.x + dx, self.y + dx * slope))

    def floor_y(self, x):
        f = self.floor
        lo, hi = 0, len(f) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if f[m][0] <= x:
                lo = m
            else:
                hi = m
        (x0, y0), (x1, y1) = f[lo], f[hi]
        return y0 + (y1 - y0) * min(1, max(0, (x - x0) / max(1e-6, x1 - x0)))

    # ------------------------------------------------ parts
    def _bumps(self):
        n, x0, y0 = self.rng.choice([2, 3]), self.x, self.y
        w = 460
        for k in range(1, n * 12 + 1):
            u = k / 12
            self.floor.append((x0 + u * w, y0 + u * w * 0.1 - 62 * (1 - math.cos(u * 2 * math.pi)) / 2))

    def _washboard(self):
        for _ in range(9):
            self.floor.append((self.x + 55, self.y - 14))
            self.floor.append((self.x + 55, self.y + 30))

    def _steps(self):
        for _ in range(self.rng.choice([4, 5, 6])):
            self.floor.append((self.x + 230, self.y + 8))
            self.floor.append((self.x + 6, self.y + 85))

    def _wheel(self):
        """A big paddle wheel that throws the marbles forward (or holds them up for a moment)."""
        self.run(500, 0.06)
        for k in range(self.rng.choice([1, 2])):
            x, y, L = self.x, self.floor_y(self.x) - 235, 205
            b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            b.position = (x, y)
            b.angular_velocity = -1.5 - 0.4 * k
            self.space.add(b)
            for a in range(4):
                self._seg(b, (0, 0), (L * math.cos(a * math.pi / 2), L * math.sin(a * math.pi / 2)), 11)
            self.kin.append(("wheel", b, dict(L=L)))
            self.run(620, 0.07)

    def _pegs(self):
        """A cliff: the marbles fall through a field of pegs."""
        self.run(120, 0.02)
        x0, y0 = self.x, self.y
        self.floor.append((x0 + 60, y0 + 330))
        self.floor.append((x0 + 800, y0 + 430))
        st = self.space.static_body
        for row in range(3):
            for col in range(4):
                px, py = x0 + 150 + col * 165 + (82 if row % 2 else 0), y0 - 40 + row * 125
                c = pymunk.Circle(st, 15, (px, py))
                c.elasticity, c.friction = 0.7, 0.1
                c.filter = pymunk.ShapeFilter(categories=2)
                self.space.add(c)
                self.pegs.append((px, py, 15))

    def _hammer(self):
        """Swinging hammers over the road."""
        for k in range(self.rng.choice([1, 2])):
            self.run(420, 0.08)
            px, py = self.x, self.floor_y(self.x) - 640
            b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            b.position = (px, py)
            self.space.add(b)
            c = pymunk.Circle(b, 66, (0, 510))
            c.elasticity, c.friction = 0.6, 0.2
            c.filter = pymunk.ShapeFilter(categories=2)
            self.space.add(c)
            self.kin.append(("hammer", b, dict(ph=k * 1.7 + self.rng.uniform(0, 3), w=2.0, amp=0.62, L=510, R=66)))
        self.run(300, 0.08)

    def _gate(self):
        """A stone door that opens and closes."""
        self.run(520, 0.09)
        gx, gy = self.x, self.floor_y(self.x)
        b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        b.position = (gx, gy)
        self.space.add(b)
        s = pymunk.Poly(b, [(-32, -420), (32, -420), (32, -14), (-32, -14)])
        s.friction = 0.2
        s.filter = pymunk.ShapeFilter(categories=2)
        self.space.add(s)
        self.kin.append(("gate", b, dict(y=gy, ph=self.rng.uniform(0, 2))))
        self.run(420, 0.1)

    def _jump(self):
        """A ramp and a gap the marbles fly over (with a soft landing below)."""
        self.run(420, 0.22)
        self.boosts.append((self.x - 400, self.x - 60, self.y - 320, self.y + 40))
        for k in range(1, 7):
            self.floor.append((self.x + 40, self.y - 4 * k))
        self.floor.append((self.x + 30, self.y + 210))
        self.run(560, 0.05)

    def _fork(self):
        """Two ways: a fast upper bridge and a slow road below it."""
        self.run(260, 0.05)
        x0, y0 = self.x, self.y
        self.floor.append((x0 + 90, y0 + 300))
        a, b = (x0 + 190, y0 + 25), (x0 + 1150, y0 + 130)
        self.plats.append((a, b))
        self._seg(self.space.static_body, a, b, 13).filter = pymunk.ShapeFilter(categories=2)
        self.boosts.append((x0 + 260, x0 + 800, y0 - 200, y0 + 110))
        for _ in range(6):
            self.floor.append((self.x + 95, self.y - 10))
            self.floor.append((self.x + 95, self.y + 34))

    def _hatches(self):
        """Lids in the floor that rise and fall one after another."""
        self.run(260, 0.08)
        for k in range(3):
            self.run(230, 0.08)
            x, y = self.x, self.y
            b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            b.position = (x, y)
            self.space.add(b)
            s = pymunk.Poly(b, [(-70, -8), (-46, -30), (46, -30), (70, -8), (70, 150), (-70, 150)])
            s.friction, s.elasticity = 0.2, 0.3
            s.filter = pymunk.ShapeFilter(categories=2)
            self.space.add(s)
            self.kin.append(("hatch", b, dict(y=y, ph=k * 1.1)))
        self.run(260, 0.1)

    def _trampoline(self):
        """Tight sails that throw the marbles up and on."""
        self.run(300, 0.12)
        for _ in range(2):
            a = (self.x + 30, self.y - 6)
            self.run(330, 0.05)
            b = (self.x - 30, self.y - 10)
            sg = self._seg(self.space.static_body, a, b, 14, el=1.9)
            sg.filter = pymunk.ShapeFilter(categories=2)
            self.plats.append((a, b))
            self.run(260, 0.1)

    def step(self, t, dt):
        for kind, b, d in self.kin:
            if kind == "hammer":
                b.angle = d["amp"] * math.sin(t * d["w"] + d["ph"])
                b.angular_velocity = d["amp"] * d["w"] * math.cos(t * d["w"] + d["ph"])
            elif kind == "hatch":
                target = d["y"] + 24 - 120 * max(0, math.sin(t * 2.1 - d["ph"]))
                b.velocity = (0, (target - b.position.y) / dt * 0.2)
            elif kind == "gate":
                u = (math.sin((t + d["ph"]) * 1.9) + 1) / 2
                target = d["y"] - 330 * min(1, u * 1.5)
                b.velocity = (0, (target - b.position.y) / dt * 0.2)
        self.space.step(dt)


def run_zone(seed, codes, out, length, r, final=False, base_speed=400, parts=PARTS):
    """Simulates one zone. Returns a dict with the states of every frame and what happened."""
    rng = random.Random(seed)
    z = Zone(rng, length, r, parts)
    order = list(codes)
    rng.shuffle(order)
    rows = 5
    bodies, wob = {}, {}
    for k, cc in enumerate(order):
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r))
        x = 60 + (k // rows) * (2 * r + 8)
        b.position = (x, z.floor_y(x) - r - 20 - (k % rows) * (2 * r + 4))
        s = pymunk.Circle(b, r)
        s.elasticity, s.friction = 0.35, 0.5
        z.space.add(b, s)
        bodies[cc] = (b, s)
        wob[cc] = [(rng.uniform(0.05, 0.16), rng.uniform(0, 6.3), rng.uniform(0.1, 0.4)) for _ in range(3)]
    expected = length / base_speed
    danger = -1000.0
    need = len(codes) - out
    frames, events, safe, caught = [], [], [], []
    cam, still, t, last_due = None, {}, 0.0, 0
    f, end_f, door_f = 0, None, 0
    while True:
        xs = sorted(b.position.x for b, _ in bodies.values())
        if xs:
            med, last, lead = xs[len(xs) // 2], xs[0], xs[-1]
        # ---- drive every marble along the road
        for cc, (b, s) in bodies.items():
            w = sum(a * math.sin(q * t + p) for a, p, q in wob[cc])
            v = base_speed * (1 + w) * min(2.2, max(0.03, 1 - (b.position.x - med) / (850 if len(bodies) > 6 else 600)))
            lag, kicks = med - b.position.x, still.get(("n", cc), 0)
            mask = 4 if lag > 800 or kicks >= 3 else 5 if lag > 380 or kicks >= 2 else 7     # stragglers get a free road
            s.filter = pymunk.ShapeFilter(categories=1, mask=mask)
            if b.position.x < danger + 130 and len(caught) >= last_due:      # a narrow escape
                v = base_speed * 2.0
            if t < 1.0:
                v = 0
            for x0, x1, y0, y1 in z.boosts:
                if x0 < b.position.x < x1 and y0 < b.position.y < y1:
                    v = base_speed * (2.3 if b.position.x < med + 500 else 0.6)
            dv = v - b.velocity.x
            b.force = (max(-800, min(1300, dv * 6)), 0)
            best, since = still.get(cc, (-1e9, 0.0))              # no progress for a second: a kick, stronger each time
            if b.position.x > best + 50:
                still[cc] = (b.position.x, t)
                still["n", cc] = max(0, still.get(("n", cc), 0) - 0.12)
            elif t > 1.5 and t - since > 0.9:
                n = still["n", cc] = still.get(("n", cc), 0) + 1
                b.velocity = (rng.uniform(260, 380) + 60 * n, -rng.uniform(420, 600) - 90 * min(n, 5))
                still[cc] = (best, t)
        # ---- the danger: always close to the last marble, and it must catch `need` of them by the exit
        due = 0
        if t > 2.0 and xs:
            p = (med / z.exit_x - 0.10) / (0.84 if final else 0.76)        # spread along the whole zone
            due = (need - 1) * min(1, p) + 0.01 if t > 6 and p > 0 else 0
            last_due = due
            gap = 270 if len(caught) >= due else -60
            want = last - gap
            vlast = min((b for b, _ in bodies.values()), key=lambda b: b.position.x).velocity.x
            speed = max(0, min(base_speed * 2.4, max(60, vlast) + (want - danger) * 1.3))
            danger += speed / FPS
            if len(caught) >= due and danger > last - 90:              # never runs over a marble it does not catch
                danger = max(danger - 9, last - 90)
        for cc in sorted(bodies, key=lambda c: bodies[c][0].position.x):
            b, s = bodies[cc]
            if b.position.x < danger and len(caught) < min(need, due) and t > 6:
                z.space.remove(b, s)
                caught.append(cc)
                events.append((f, "caught", cc, b.position.x, b.position.y))
                del bodies[cc]
        for cc in sorted(bodies, key=lambda c: -bodies[c][0].position.x):
            b, s = bodies[cc]
            if b.position.x > z.exit_x and len(safe) < out:
                z.space.remove(b, s)
                safe.append(cc)
                events.append((f, "safe", cc, b.position.x, b.position.y))
                del bodies[cc]
        if len(safe) >= out and end_f is None:                    # the door closes: whoever is left is caught
            end_f = f + int(FPS * (2.4 if not final else 1.6))
            door_f = f
            events.append((f, "door", None, z.exit_x, 0))
            for cc in list(bodies):
                caught.append(cc)
        for _ in range(SUB):
            z.step(t, 1 / FPS / SUB)
            t += 1 / FPS / SUB
        if end_f is None and xs:
            focus = max(last + 500, med - 420)          # the danger stays in the picture
            cam = focus if cam is None else cam + max(-14, min(14, (focus - cam) * 0.05))
        frames.append(dict(b={cc: (round(b.position.x, 1), round(b.position.y, 1), round(b.angle, 3))
                              for cc, (b, s) in bodies.items()},
                           k=[(round(b.position.x, 1), round(b.position.y, 1), round(b.angle, 3)) for _, b, _ in z.kin],
                           d=round(danger, 1), cam=round(cam, 1), door=min(1.0, max(0.0, (f - door_f - 14) / 26)) if end_f else 0.0))
        f += 1
        if end_f is not None and f >= end_f:
            break
        if f > FPS * expected * 2.2:
            raise RuntimeError(f"zone too long: {len(safe)} safe, {len(caught)} caught, lead {lead:.0f}/{z.exit_x:.0f}")
    return dict(frames=frames, events=events, safe=safe, caught=caught, exit=z.exit_x, r=r, floor=z.floor, pegs=z.pegs,
                boosts=z.boosts, plats=z.plats, kin=[(k, d) for k, _, d in z.kin])


def run_show(seed, codes, zones=PYRAMID, seconds=52, parts=PARTS):
    """All zones; the survivors of one zone start the next."""
    alive, res = list(codes), []
    for k, zn in enumerate(zones):
        r = 34 if len(alive) > 30 else 38 if len(alive) > 20 else 44 if len(alive) > 12 else 52
        for tries in range(12):
            try:
                z = run_zone(seed * 1000 + k * 50 + tries, alive, zn["out"], 400 * (seconds - 6 if k < 3 else seconds * 1.35 if zn["out"] == 1 else seconds), r, zn["out"] == 1, parts=parts)
                break
            except RuntimeError as e:
                print("retry", zn["key"], e, flush=True)
        else:
            raise RuntimeError("no good race for " + zn["key"])
        z.update(zn)
        z["start"] = list(alive)
        res.append(z)
        alive = z["safe"]
    return res


if __name__ == "__main__":
    import sys
    import time
    from factory2d import POPULAR
    t0 = time.time()
    codes = sorted(POPULAR) + ["AM", "GR", "PT", "GH"]
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    zn = PYRAMID[k]
    n = ([40] + [z["out"] for z in PYRAMID])[k]
    z = run_zone(100 + k, codes[:n], zn["out"], 400 * 52, 40, zn["out"] == 1)
    print(zn["key"], "video s", len(z["frames"]) / FPS, "cpu", round(time.time() - t0, 1), "caught at",
          [round(e[0] / FPS) for e in z["events"] if e[1] == "caught"], "safe at",
          [round(e[0] / FPS) for e in z["events"] if e[1] == "safe"],
          "spread", [int(max(b[0] for b in f["b"].values()) - min(b[0] for b in f["b"].values())) for f in z["frames"][::600] if f["b"]])
