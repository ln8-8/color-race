"""COUNTRY OLYMPICS — sports mini-games with country balls, for Shorts (portrait 1080x1920).

  penalties  ⚽  Penalty shootout: everybody shoots at once while many are left, then one by one.
                 Score = you stay in; miss or saved = out. The last scorer standing wins.
  sumo       🥋  Sumo ring: all countries in a shrinking ring, charging at each other. Last one inside wins.
  bowling    🎳  Bowling duels: 8 countries, two lanes side by side, knockout bracket (quarter, semi, final).

Every event awards medals (gold / silver / bronze = meta["podium"]) for the Olympics medal table.
Same interface as factory2d / marble2d (render_video / pick_seed / meta). Use engine(sport) in daily.py.
"""
import math
import os
import random
import subprocess
import wave

import numpy as np
import pymunk
from PIL import Image, ImageDraw, ImageFilter

import factory2d as F
from countries import COUNTRIES

W, H = 1080, 1920
FPS, SUB = F.FPS, 4
OL = (22, 22, 28)
HUD_H = 250
SPORTS = ["penalties", "sumo", "bowling"]
INFO = {
    "penalties": dict(title="Penalty Shootout", venue="Stadium", icon="⚽", n=32),
    "sumo": dict(title="Sumo Ring", venue="Sumo Arena", icon="🥋", n=32),
    "bowling": dict(title="Bowling Duels", venue="Bowling Alley", icon="🎳", n=8),
}
POINTS = [10, 7, 5, 4, 3, 3, 2, 2]
SUMO_POWER, SUMO_SHRINK, SUMO_BOUNCE = 150, 10.0, 0.5          # participation points by final position (medal ties are broken by these)


def _mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def shadow_sprite(r, cache={}):
    r = int(r)
    if r not in cache:
        s = Image.new("RGBA", (2 * r + 40, 2 * r + 40), (0, 0, 0, 0))
        ImageDraw.Draw(s).ellipse([20, 24, 2 * r + 20, 2 * r + 22], fill=(0, 0, 0, 90))
        cache[r] = s.filter(ImageFilter.GaussianBlur(6))
    return cache[r]


def pick_field(rng, n, long_pool=False):
    """The countries taking part (World Cup / Olympics roster if there is one)."""
    if F.CUP.get("roster"):
        by = {c[0]: c for c in COUNTRIES}
        field = [by[c] for c in F.CUP["roster"] if c in by]
        rng.shuffle(field)
        return field[:n]
    pool = [c for c in COUNTRIES if c[0] in F.POPULAR]
    others = [c for c in COUNTRIES if c[0] not in F.POPULAR]
    rng.shuffle(pool)
    rng.shuffle(others)
    k = int(n * 0.7)
    field = pool[:k] + others[:n - k]
    rng.shuffle(field)
    return field


class Show:
    """Shared video plumbing: frame writer, timeline, HUD, big pop-up texts."""

    def __init__(self, render, out_dir, name, preview=False):
        self.render, self.preview = render, preview
        self.frame_no = 0
        self.events, self.chapters = [], []
        self.balls = F.Balls() if render else None
        self.pops = []                       # (text, sub, colour, t0, dur)
        os.makedirs(out_dir, exist_ok=True)
        self.stem = os.path.join(out_dir, name)
        self.silent, self.wav, self.mp4 = self.stem + "_v.mp4", self.stem + ".wav", self.stem + ".mp4"
        self.ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                                    "-crf", "20", "-pix_fmt", "yuv420p", self.silent], stdin=subprocess.PIPE) if render else None

    def t(self):
        return self.frame_no / FPS

    def emit(self, img):
        if self.render and (not self.preview or self.frame_no % 10 == 0):
            self.ff.stdin.write(img.tobytes())
        self.frame_no += 1

    def skip(self, seconds):
        self.frame_no += int(seconds * FPS)

    def ev(self, kind, extra=0):
        self.events.append((self.t(), kind, extra))

    def pop(self, text, sub="", col=(255, 220, 50), dur=0.9):
        self.pops.append((text, sub, col, self.t(), dur))

    def draw_pops(self, d, cy=H * 0.47):
        now = self.t()
        self.pops = [p for p in self.pops if now - p[3] < p[4]]
        for text, sub, col, t0, dur in self.pops[-1:]:
            u = (now - t0) / dur
            pop = min(1, (now - t0) / 0.12) * (1 + 0.08 * math.sin((now - t0) * 20) * (1 - u))
            F.text_c(d, (W / 2, cy), text, 150 * pop, col, stroke=14, max_w=W - 60)
            if sub:
                F.text_c(d, (W / 2, cy + 110), sub, 60, (255, 255, 255), stroke=7, max_w=W - 80)

    def hud(self, d, img, line1, line2, sport):
        d.rounded_rectangle([20, 14, W - 20, HUD_H - 60], 34, fill=(16, 18, 28), outline=(255, 220, 50), width=4)
        F.text_c(d, (W / 2, 60), F.CUP.get("banner", "COUNTRY OLYMPICS"), 64, (255, 220, 50), stroke=7, max_w=W - 80)
        F.text_c(d, (W / 2, 128), line1, 44, (255, 255, 255), stroke=0, max_w=W - 80)
        if line2:
            F.text_c(d, (W / 2, HUD_H - 22), line2, 46, (255, 255, 255), stroke=6, max_w=W - 60)

    def hook(self, d, now, l1, l2, l3="FIND YOUR COUNTRY"):
        if now > 2.6:
            return
        cy = H * 0.5
        pop = min(1, now / 0.15)
        wob = 1 + 0.04 * math.sin(now * 14)
        F.text_c(d, (W / 2, cy - 90), l1, 110 * pop * wob, (255, 220, 50), stroke=12, max_w=W - 60)
        F.text_c(d, (W / 2, cy + 25), l2, 96 * pop * wob, (255, 255, 255), stroke=12, max_w=W - 60)
        if now > 0.6 and l3:
            F.text_c(d, (W / 2, cy + 135), l3, 60, (255, 220, 50), stroke=8, max_w=W - 60)

    def finish(self, rng):
        total = self.t()
        if not self.render:
            return total, None
        self.ff.stdin.close()
        self.ff.wait()
        audio = F.build_audio(total, self.events, rng)
        with wave.open(self.wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(F.SR)
            wf.writeframes(audio.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", self.silent, "-i", self.wav, "-c:v", "copy", "-c:a",
                        "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", self.mp4], check=True)
        os.remove(self.silent)
        os.remove(self.wav)
        return total, self.mp4


def ball(show, img, cc, x, y, r, angle=0.0, scale=1.0, label=None, shadow=True):
    rr = max(4, r * scale)
    if shadow:
        sh = shadow_sprite(rr)
        img.paste(sh, (int(x - rr - 20 + 6), int(y - rr - 20 + 6)), sh)
    spr = show.balls.sprite(cc, rr, angle)
    img.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
    if label:
        F.text_c(ImageDraw.Draw(img), (x, y + rr + 18), label, 26, (255, 255, 255), stroke=4)


# =============================================================== SUMO
def sumo(show, field, pyr, fx):
    """Battle royale in a shrinking ring. Returns the ranking (winner first)."""
    n = len(field)
    info = {c[0]: c for c in field}
    r = 34 if n > 20 else 42
    cx, cy, R0 = W / 2, 1090, 470
    space = pymunk.Space()
    space.damping = 0.35
    bodies = {}
    pts = []
    for c in field:
        for _ in range(500):
            a, d = pyr.uniform(0, 6.283), math.sqrt(pyr.random()) * (R0 * 0.82)
            p = (cx + d * math.cos(a), cy + d * math.sin(a))
            if all(math.dist(p, q) > 2 * r + 6 for q in pts):
                break
        pts.append(p)
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r))
        b.position = p
        s = pymunk.Circle(b, r)
        s.elasticity, s.friction = SUMO_BOUNCE, 0.3
        space.add(b, s)
        bodies[c[0]] = [b, s, pyr.uniform(0.2, 1.0)]       # next charge time
    out, falling = [], []                                  # elimination order; (cc, x, y, vx, vy, t0)
    bg = None
    if show.render:
        bg = Image.new("RGB", (W, H), (30, 22, 20))
        d = ImageDraw.Draw(bg)
        for y in range(0, H, 4):                               # warm arena light
            d.rectangle([0, y, W, y + 4], fill=_mix((58, 36, 30), (18, 12, 14), abs(y - cy) / H * 1.6))
        for _ in range(900):                                   # the crowd
            a, rr = fx.uniform(0, 6.283), fx.uniform(R0 + 90, 1200)
            px, py = cx + rr * math.cos(a), cy + rr * math.sin(a) * 1.05
            if HUD_H - 40 < py < H:
                col = fx.choice([(200, 70, 60), (230, 200, 90), (80, 120, 200), (220, 220, 220), (90, 170, 100)])
                d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=_mix(col, (30, 22, 20), 0.55))
        d.ellipse([cx - R0 - 60, cy - R0 - 60, cx + R0 + 60, cy + R0 + 60], fill=(120, 86, 52))    # raised platform
        for k in range(30, 0, -1):                             # sand, lighter in the middle
            rr = (R0 + 30) * k / 30
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=_mix((214, 182, 128), (238, 214, 166), 1 - k / 30))
        for k in range(60):                                    # straw rope (tawara)
            a0, a1 = k * 6, k * 6 + 5
            d.arc([cx - R0, cy - R0, cx + R0, cy + R0], a0, a1, fill=(196, 168, 96), width=26)
        d.ellipse([cx - R0 - 13, cy - R0 - 13, cx + R0 + 13, cy + R0 + 13], outline=OL, width=4)
        for sx in (-1, 1):                                     # the two white start lines
            d.rectangle([cx + sx * 70 - 8, cy - 40, cx + sx * 70 + 8, cy + 40], fill=(250, 250, 250))
    t, dt = 0.0, 1 / FPS
    show.ev("go")
    final_called = False
    while len(bodies) > 1:
        R = max(2.6 * r, R0 - SUMO_SHRINK * t)
        power = SUMO_POWER + 9 * t
        for cc, (b, s, nxt) in list(bodies.items()):           # charge at a rival (often a near one)
            if t >= nxt:
                rivals = sorted((math.dist(b.position, o[0].position), oc) for oc, o in bodies.items() if oc != cc)
                if rivals:
                    pick = rivals[min(len(rivals) - 1, int(pyr.random() ** 2 * min(5, len(rivals))))][1]
                    tgt = bodies[pick][0].position
                    dx, dy = tgt.x - b.position.x, tgt.y - b.position.y
                    L_ = math.hypot(dx, dy) or 1
                    ang = math.atan2(dy, dx) + pyr.uniform(-0.25, 0.25)
                    b.apply_impulse_at_local_point((power * math.cos(ang), power * math.sin(ang)))
                bodies[cc][2] = t + pyr.uniform(0.45, 1.1)
            # the ring's edge pushes a little toward the middle when it shrinks (so nobody is out just by standing)
        for _ in range(SUB):
            space.step(dt / SUB)
        for cc, (b, s, nxt) in list(bodies.items()):
            dd = math.dist(b.position, (cx, cy))
            if dd > R + r * 0.35 and len(bodies) > 1:
                space.remove(b, s)
                del bodies[cc]
                out.append(cc)
                v = b.velocity
                falling.append([cc, b.position.x, b.position.y, v.x * 0.6 + (b.position.x - cx) * 1.2,
                                v.y * 0.6 + (b.position.y - cy) * 1.2, show.t()])
                show.ev("shred")
                if len(bodies) <= 6 or pyr.random() < 0.35:
                    show.pop("OUT!", info[cc][2], (255, 80, 70), 0.7)
        if len(bodies) == 2 and not final_called:
            final_called = True
            show.pop("FINAL 2!", " vs ".join(info[c][1] for c in bodies), (255, 220, 50), 1.2)
            show.ev("level")
        if t > 70:
            raise RuntimeError("sumo did not finish")
        if show.render:
            img = bg.copy()
            d = ImageDraw.Draw(img)
            # danger zone outside the shrinking edge
            if R < R0:
                d.ellipse([cx - R0, cy - R0, cx + R0, cy + R0], outline=(200, 40, 40), width=int(min(R0 - R, 400)))
                d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(255, 70, 60), width=9)
                pulse = 6 + 4 * math.sin(t * 8)
                d.ellipse([cx - R - pulse, cy - R - pulse, cx + R + pulse, cy + R + pulse], outline=(255, 160, 120), width=3)
            for f in falling:                                  # knocked-out balls fly off and shrink
                cc, x, y, vx, vy, t0 = f
                u = (show.t() - t0) / 0.7
                if u < 1:
                    ball(show, img, cc, x + vx * u * 0.7, y + vy * u * 0.7, r, scale=1 - 0.6 * u, shadow=False)
            for cc, (b, s, nxt) in bodies.items():
                lab = info[cc][1] if len(bodies) <= 12 else None
                ball(show, img, cc, b.position.x, b.position.y, r, -math.degrees(b.angle), label=lab)
            show.hud(d, img, f"SUMO RING  ·  {len(bodies)} LEFT", "Pushed out of the ring = OUT", "sumo")
            show.hook(d, t, "LAST ONE IN", "THE RING WINS!")
            show.draw_pops(d, cy=H * 0.30)
            show.emit(img)
        else:
            show.frame_no += 1
        t += dt
    winner = next(iter(bodies))
    return [winner] + out[::-1]


# =============================================================== PENALTIES
GOAL_Y, POST_W = 520, 210            # goal line, half the goal width


def penalties(show, field, pyr, fx):
    """Everybody shoots at once while many are left, then one at a time. Scorers stay in."""
    info = {c[0]: c for c in field}
    alive = [c[0] for c in field]
    out_order = []
    cx = W / 2
    bg = None
    if show.render:
        bg = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(bg)
        for k in range(0, H, 120):                             # striped grass
            d.rectangle([0, k, W, k + 120], fill=(58, 150, 70) if (k // 120) % 2 else (66, 162, 78))
        d.rectangle([cx - 420, GOAL_Y, cx + 420, GOAL_Y + 420], outline=(240, 240, 240), width=8)   # penalty box
        d.rectangle([cx - 210, GOAL_Y, cx + 210, GOAL_Y + 150], outline=(240, 240, 240), width=8)   # goal area
        d.arc([cx - 230, GOAL_Y + 300, cx + 230, GOAL_Y + 640], 20, 160, fill=(240, 240, 240), width=8)
        d.line([(0, GOAL_Y), (W, GOAL_Y)], fill=(240, 240, 240), width=8)
        d.ellipse([cx - 12, 1420 - 12, cx + 12, 1420 + 12], fill=(250, 250, 250))                  # penalty spot
        # the goal: net behind the line
        d.rectangle([cx - POST_W, GOAL_Y - 150, cx + POST_W, GOAL_Y], fill=(40, 110, 50))
        for x in range(int(cx - POST_W), int(cx + POST_W) + 1, 22):
            d.line([(x, GOAL_Y - 150), (x, GOAL_Y)], fill=(225, 235, 225), width=2)
        for y in range(GOAL_Y - 150, GOAL_Y + 1, 22):
            d.line([(cx - POST_W, y), (cx + POST_W, y)], fill=(225, 235, 225), width=2)
        d.rectangle([cx - POST_W - 10, GOAL_Y - 156, cx + POST_W + 10, GOAL_Y - 146], fill=(250, 250, 250))
        for sx in (-1, 1):
            d.rectangle([cx + sx * POST_W - 10, GOAL_Y - 156, cx + sx * POST_W + 10, GOAL_Y + 10], fill=(250, 250, 250),
                        outline=OL, width=3)
        for k in range(9):                                     # crowd stands at the top
            d.rectangle([0, HUD_H - 60 + k * 22, W, HUD_H - 60 + k * 22 + 22], fill=_mix((40, 44, 60), (70, 76, 96), k / 9))
    rnd = 0
    t_total = 0.0
    while len(alive) > 1:
        rnd += 1
        group = len(alive) > 8
        r = 26 if len(alive) > 16 else 32 if group else 40
        keeper_w = 70 if group else 64
        shooters = list(alive) if group else list(alive)
        scored, missed = [], []
        if not group:
            show.pop("SUDDEN DEATH!" if len(alive) == 2 else f"{len(alive)} LEFT", "Miss and you are out", (255, 220, 50), 1.0)
        # in group rounds everybody shoots together; otherwise one after another
        queue = [shooters] if group else [[s] for s in shooters]
        for batch in queue:
            space = pymunk.Space()
            space.damping = 0.75
            kb = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            kb.position = (cx, GOAL_Y + 30)
            ks = pymunk.Segment(kb, (-keeper_w, 0), (keeper_w, 0), 26)
            ks.elasticity = 0.8
            space.add(kb, ks)
            for sx in (-1, 1):                                 # posts
                p = pymunk.Circle(space.static_body, 11, (cx + sx * POST_W, GOAL_Y))
                p.elasticity = 0.9
                space.add(p)
            balls_ = {}
            cols = max(1, min(len(batch), 8))
            for k, cc in enumerate(batch):
                b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r))
                if group:
                    b.position = (cx + ((k % cols) - (cols - 1) / 2) * (2 * r + 30) + pyr.uniform(-6, 6),
                                  1420 + (k // cols) * (2 * r + 24))
                else:
                    b.position = (cx, 1420)
                s = pymunk.Circle(b, r)
                s.elasticity, s.friction = 0.6, 0.4
                space.add(b, s)
                aim = cx + pyr.uniform(-POST_W - 90, POST_W + 90)
                spd = pyr.uniform(1700, 2200)
                delay = (k * 0.05 if group else 0.55)
                balls_[cc] = [b, s, aim, spd, delay, False]
            t, dt, end_t = 0.0, 1 / FPS, None
            dive = cx
            guess = None
            resolved = {}
            while True:
                for cc, v in balls_.items():                   # kick
                    b, s, aim, spd, delay, kicked = v
                    if not kicked and t >= delay:
                        dx, dy = aim - b.position.x, GOAL_Y - 60 - b.position.y
                        L_ = math.hypot(dx, dy)
                        b.velocity = (dx / L_ * spd, dy / L_ * spd)
                        v[5] = True
                        show.ev("go")
                if group:
                    # keeper: moves toward the ball that will arrive first
                    flying = [(v[0].position.y, v) for cc, v in balls_.items() if v[5] and cc not in resolved]
                    if flying:
                        _, v = min(flying, key=lambda q: q[0])
                        b = v[0]
                        if b.velocity.y < -50:
                            tt_ = (b.position.y - GOAL_Y) / max(1, -b.velocity.y)
                            dive = b.position.x + b.velocity.x * tt_
                    else:
                        dive = cx + math.sin(t * 3) * 60
                    vmax = 800
                else:
                    # a real penalty: the keeper guesses a side when the ball is kicked (right ~45% of the time)
                    if guess is None and t >= 0.55:
                        aim_side = max(-1, min(1, round((balls_[batch[0]][2] - cx) / (POST_W * 0.55))))
                        side = aim_side if pyr.random() < 0.45 else pyr.choice([s_ for s_ in (-1, 0, 1) if s_ != aim_side])
                        guess = cx + side * (POST_W - 70)
                    dive = guess if guess is not None else cx + math.sin(t * 4) * 30
                    vmax = 950 if t > 0.62 else 120
                kx = kb.position.x
                step = max(-vmax, min(vmax, (dive - kx) * 9))
                kb.velocity = (step, 0)
                if abs(kb.position.x - cx) > POST_W - 40:
                    kb.velocity = (min(0, step) if kb.position.x > cx else max(0, step), 0)
                for _ in range(SUB):
                    space.step(dt / SUB)
                for cc, v in balls_.items():
                    b = v[0]
                    if cc in resolved or not v[5]:
                        continue
                    if b.position.y < GOAL_Y - 10:
                        if abs(b.position.x - cx) < POST_W - 8:
                            resolved[cc] = "goal"
                            show.ev("qualify")
                            if not group:
                                show.pop("GOAL!", info[cc][2], (90, 240, 110), 1.0)
                        else:
                            resolved[cc] = "miss"
                            show.ev("gate")
                            if not group:
                                show.pop("MISS!", info[cc][2], (255, 80, 70), 1.0)
                    elif (b.velocity.length < 120 or b.velocity.y > 0 or not (0 < b.position.x < W)
                          or b.position.y > H) and t > v[4] + 0.3:
                        resolved[cc] = "saved"
                        show.ev("gate")
                        if not group:
                            show.pop("SAVED!", info[cc][2], (255, 140, 60), 1.0)
                if len(resolved) == len(balls_) and end_t is None:
                    end_t = t
                if end_t is not None and t > end_t + (0.7 if not group else 0.9):
                    break
                if t > 6:
                    for cc in balls_:
                        resolved.setdefault(cc, "saved")
                    break
                if show.render:
                    img = bg.copy()
                    d = ImageDraw.Draw(img)
                    kx, ky = kb.position
                    d.rounded_rectangle([kx - keeper_w - 26, ky - 26, kx + keeper_w + 26, ky + 26], 26, fill=OL)
                    d.rounded_rectangle([kx - keeper_w - 20, ky - 20, kx + keeper_w + 20, ky + 20], 20, fill=(255, 140, 30))
                    for sx in (-1, 1):
                        gx = kx + sx * (keeper_w + 8)
                        d.ellipse([gx - 26, ky - 26, gx + 26, ky + 26], fill=OL)
                        d.ellipse([gx - 20, ky - 20, gx + 20, ky + 20], fill=(250, 250, 250))
                    F.text_c(d, (kx, ky), "GK", 30, (255, 255, 255), stroke=3)
                    for cc, v in balls_.items():
                        b = v[0]
                        res = resolved.get(cc)
                        if res == "goal" and b.position.y < GOAL_Y - 150:
                            b.position = (b.position.x, GOAL_Y - 150)
                            b.velocity = (0, 0)
                        lab = info[cc][1] if (not group or len(batch) <= 12) else None
                        ball(show, img, cc, b.position.x, b.position.y, r, -math.degrees(b.angle), label=lab)
                    sc = sum(1 for x in resolved.values() if x == "goal")
                    line2 = (f"ROUND {rnd}: {sc} GOALS" if group else
                             f"{info[batch[0]][2]} SHOOTS")
                    show.hud(d, img, f"PENALTY SHOOTOUT  ·  {len(alive)} LEFT", line2, "penalties")
                    show.hook(d, t_total, "ONLY 1 OF 32", "SCORES LAST!", "FIND YOUR COUNTRY")
                    show.draw_pops(d, cy=H * 0.58)
                    show.emit(img)
                else:
                    show.frame_no += 1
                t += dt
                t_total += dt
            for cc in batch:
                (scored if resolved.get(cc) == "goal" else missed).append(cc)
        if group:
            show.pop(f"{len(scored)} GOALS!", f"{len(missed)} countries are out", (90, 240, 110), 1.1)
            if show.render:
                for _ in range(int(0.5 * FPS)):
                    show.emit(img)
            else:
                show.skip(0.5)
        if scored and missed:                                  # misses are out (if everybody missed or scored: again)
            pyr.shuffle(missed)
            out_order += missed
            alive = [c for c in alive if c in scored]
        if rnd > 14:
            raise RuntimeError("penalties did not finish")
    return [alive[0]] + out_order[::-1]


# =============================================================== BOWLING
LANE_W, LANE_TOP, LANE_BOT = 330, 330, 1700
PIN_R, BALL_R = 17, 34
BOWL_HOOK, BOWL_AIM = 400, 75


def lane_x(k):
    return W / 2 + (-1 if k == 0 else 1) * 262


def bowl_frame(lanes, pins_xy):
    """Static picture of the two lanes."""
    bg = Image.new("RGB", (W, H), (20, 16, 30))
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=_mix((44, 24, 70), (12, 10, 22), y / H))
    for k in range(2):
        x = lane_x(k)
        d.rounded_rectangle([x - LANE_W / 2 - 52, LANE_TOP - 90, x + LANE_W / 2 + 52, LANE_BOT + 70], 30, fill=(46, 46, 56))
        for side in (-1, 1):                                   # gutters
            gx = x + side * (LANE_W / 2 + 24)
            d.rounded_rectangle([gx - 22, LANE_TOP - 80, gx + 22, LANE_BOT + 60], 22, fill=(26, 26, 32))
        for b_ in range(13):                                   # maple boards
            bx = x - LANE_W / 2 + b_ * LANE_W / 13
            d.rectangle([bx, LANE_TOP - 70, bx + LANE_W / 13, LANE_BOT + 50],
                        fill=_mix((226, 186, 128), (204, 160, 104), (b_ % 3) / 3))
        d.rectangle([x - LANE_W / 2, LANE_BOT - 160, x + LANE_W / 2, LANE_BOT - 152], fill=(200, 40, 40))   # foul line
        for j in range(5):                                     # aiming arrows
            ax = x + (j - 2) * 46
            ay = 1180 + abs(j - 2) * 30
            d.polygon([(ax, ay - 22), (ax - 10, ay + 6), (ax + 10, ay + 6)], fill=(120, 70, 40))
        for px, py in pins_xy[k]:                              # pin deck spots
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(170, 130, 90))
        d.rectangle([x - LANE_W / 2 - 52, LANE_TOP - 150, x + LANE_W / 2 + 52, LANE_TOP - 90], fill=(14, 12, 20))
    return bg


def pin_spots(k):
    x = lane_x(k)
    spots = []
    for row in range(4):
        for j in range(row + 1):
            spots.append((x + (j - row / 2) * 62, 560 - row * 54))
    return spots


def bowling(show, field, pyr, fx):
    """8 countries, knockout duels on two lanes. Returns the ranking (winner first)."""
    info = {c[0]: c for c in field}
    players = [c[0] for c in field][:8]
    spots = [pin_spots(0), pin_spots(1)]
    bg = bowl_frame(2, spots) if show.render else None
    best = {}                                                  # best score per player (bronze tiebreak)
    lost = {}                                                  # player -> round index lost in
    rounds = ["QUARTER-FINALS", "SEMI-FINALS", "THE FINAL"]
    ri = 0
    while len(players) > 1:
        show.pop(rounds[ri] if len(players) <= 8 else "ROUND", f"{len(players)} countries left", (255, 220, 50), 1.0)
        if show.render:
            img = bg.copy()
            d = ImageDraw.Draw(img)
            show.hud(d, img, f"BOWLING DUELS  ·  {rounds[ri]}", "", "bowling")
            show.draw_pops(d)
            for _ in range(int(0.5 * FPS)):
                show.emit(img)
        else:
            show.skip(0.5)
        winners = []
        for m in range(0, len(players), 2):
            a, b_ = players[m], players[m + 1]
            while True:
                score = throw_pair(show, bg, info, (a, b_), spots, pyr, rounds[ri], players)
                best[a] = max(best.get(a, 0), score[0])
                best[b_] = max(best.get(b_, 0), score[1])
                if score[0] != score[1]:
                    break
                show.pop("TIE!", "Roll again", (255, 220, 50), 0.8)
            w, l_ = (a, b_) if score[0] > score[1] else (b_, a)
            winners.append(w)
            lost[l_] = ri
            show.pop(info[w][2], "WINS THE DUEL!", (90, 240, 110), 1.0)
            show.ev("qualify")
            if show.render:
                img = bg.copy()
                d = ImageDraw.Draw(img)
                show.hud(d, img, f"BOWLING DUELS  ·  {rounds[ri]}", f"{info[a][1]} {score[0]} - {score[1]} {info[b_][1]}", "bowling")
                ball(show, img, w, W / 2, H * 0.58, 90)
                show.draw_pops(d, cy=H * 0.42)
                for _ in range(int(0.55 * FPS)):
                    show.emit(img)
            else:
                show.skip(0.55)
        players = winners
        ri += 1
    order = [players[0]]
    for k in range(ri - 1, -1, -1):                            # later rounds first, then the best score
        order += sorted([p for p, r_ in lost.items() if r_ == k], key=lambda p: -best.get(p, 0))
    return order


def throw_pair(show, bg, info, pair, spots, pyr, rname, players):
    space = pymunk.Space()
    space.damping = 0.72
    pins = [[], []]
    for k in range(2):
        x = lane_x(k)
        for side in (-1, 1):                                   # gutter walls (outside the gutters)
            gx = x + side * (LANE_W / 2 + 50)
            s = pymunk.Segment(space.static_body, (gx, LANE_TOP - 140), (gx, LANE_BOT + 80), 6)
            s.elasticity = 0.4
            space.add(s)
        back = pymunk.Segment(space.static_body, (x - LANE_W / 2 - 50, LANE_TOP - 140), (x + LANE_W / 2 + 50, LANE_TOP - 140), 6)
        space.add(back)
        for px, py in spots[k]:
            b = pymunk.Body(0.35, pymunk.moment_for_circle(0.35, 0, PIN_R))
            b.position = (px, py)
            s = pymunk.Circle(b, PIN_R)
            s.elasticity, s.friction = 0.5, 0.4
            space.add(b, s)
            pins[k].append((b, (px, py)))
    balls_ = []
    for k in range(2):
        b = pymunk.Body(6, pymunk.moment_for_circle(6, 0, BALL_R))
        b.position = (lane_x(k) + pyr.uniform(-60, 60), LANE_BOT - 60)
        s = pymunk.Circle(b, BALL_R)
        s.elasticity, s.friction = 0.2, 0.5
        space.add(b, s)
        hook = pyr.uniform(-BOWL_HOOK, BOWL_HOOK)
        aim = lane_x(k) + pyr.gauss(0, BOWL_AIM) - hook * 0.09      # good bowlers aim against their hook
        spd = pyr.uniform(2300, 2800)
        dx, dy = aim - b.position.x, 560 - b.position.y
        L_ = math.hypot(dx, dy)
        balls_.append([b, (dx / L_ * spd, dy / L_ * spd), hook, k * 0.15 + 0.35, False, False])
    t, dt = 0.0, 1 / FPS
    down = [0, 0]
    strike_called = [False, False]
    while t < 2.5:
        for v in balls_:
            b, vel, hook, delay, rolled, gut = v
            if not rolled and t >= delay:
                b.velocity = vel
                v[4] = True
                show.ev("go")
            if rolled and b.position.y > 400:
                k = balls_.index(v)
                if abs(b.position.x - lane_x(k)) > LANE_W / 2 and not gut:   # in the gutter: no hook, goes straight
                    v[5] = True
                    b.velocity = (0, min(-900, b.velocity.y))
                if not v[5]:
                    b.apply_force_at_local_point((hook * 6, 0))
        for _ in range(SUB):
            space.step(dt / SUB)
        for k in range(2):
            down[k] = sum(1 for b, p in pins[k] if math.dist(b.position, p) > 30)
            if down[k] == 10 and not strike_called[k] and t > 1.0:
                strike_called[k] = True
                show.pop("STRIKE!", info[pair[k]][2], (255, 220, 50), 1.0)
                show.ev("win")
        if show.render:
            img = bg.copy()
            d = ImageDraw.Draw(img)
            for k in range(2):
                for b, p in pins[k]:
                    x, y = b.position
                    tilt = min(1, math.dist(b.position, p) / 40)
                    d.ellipse([x - PIN_R - 3, y - PIN_R - 3, x + PIN_R + 3, y + PIN_R + 3], fill=OL)
                    d.ellipse([x - PIN_R, y - PIN_R, x + PIN_R, y + PIN_R], fill=_mix((250, 250, 250), (200, 200, 205), tilt))
                    d.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(220, 40, 40), width=4)
            for k, v in enumerate(balls_):
                b = v[0]
                ball(show, img, pair[k], b.position.x, b.position.y, BALL_R, -math.degrees(b.angle))
            for k in range(2):                                 # score boards under the lanes
                x = lane_x(k)
                d.rounded_rectangle([x - 200, LANE_BOT + 90, x + 200, LANE_BOT + 200], 26, fill=(16, 18, 28),
                                    outline=(255, 220, 50) if down[k] >= down[1 - k] and t > 2.2 else (80, 84, 100), width=4)
                spr = show.balls.sprite(pair[k], 34)
                img.paste(spr, (int(x - 150 - spr.width / 2), int(LANE_BOT + 145 - spr.height / 2)), spr)
                F.text_c(d, (x - 30, LANE_BOT + 145), info[pair[k]][1], 46, (255, 255, 255), stroke=0)
                F.text_c(d, (x + 130, LANE_BOT + 145), str(down[k]), 70, (255, 220, 50), stroke=5)
            show.hud(d, img, f"BOWLING DUELS  ·  {rname}", f"{info[pair[0]][2]}  vs  {info[pair[1]][2]}", "bowling")
            show.draw_pops(d, cy=H * 0.40)
            show.emit(img)
        else:
            show.frame_no += 1
        t += dt
    return down


# =============================================================== the video
def render_video(seed, out_dir, n_start=32, layout="portrait", preview=False, render=True, name=None, theme=None,
                 cup=None, sport="sumo"):
    assert layout == "portrait"
    F.CUP.clear()
    F.CUP.update(cup or {})
    F.T.clear()
    F.T.update(F.THEMES["factory"])
    F.T.update(title=INFO[sport]["venue"], pit="")
    rng = np.random.default_rng(seed)
    pyr = random.Random(seed)
    fx = random.Random(seed + 1)
    field = pick_field(pyr, INFO[sport]["n"])
    show = Show(render, out_dir, name or f"{sport}_{seed}", preview)
    show.chapters.append((0.0, INFO[sport]["title"]))
    order = {"sumo": sumo, "penalties": penalties, "bowling": bowling}[sport](show, field, pyr, fx)
    info = {c[0]: c for c in field}
    champ = info[order[0]]
    podium = order[:3]
    race_points = {c: (POINTS[k] if k < len(POINTS) else 1) for k, c in enumerate(order)}
    if F.CUP:
        F.CUP["race_points"] = race_points
        F.CUP["podium"] = podium
    show.ev("win")
    show.chapters.append((show.t(), f"Champion: {champ[2].title()}"))
    if render:
        base = Image.new("RGB", (W, H), (18, 20, 30))
        F.draw_outro(champ, base, show.balls, show.emit, W, H, False, pyr)
    else:
        show.skip(F.outro_seconds(False))
    total, mp4 = show.finish(rng)
    meta = {"seed": seed, "style": "sport", "sport": sport, "world": sport, "place": INFO[sport]["venue"], "pit": "",
            "paths": [[sport]], "character": "flags", "layout": layout, "countries": [c[2] for c in field],
            "runners": [c[2] for c in field], "winner": champ[2], "podium": podium,
            "headline": [field[0][0], field[1][0]],
            "eliminated": [[info[c][2], f"#{k + 2}"] for k, c in enumerate(order[1:])],
            "levels": 1, "level_run_seconds": [round(total, 1)], "duration_s": round(total, 1),
            "race_points": race_points,
            "chapters": "\n".join(f"{int(t_ // 60)}:{int(t_ % 60):02d} {n_}" for t_, n_ in show.chapters)}
    if mp4:
        meta["file"] = mp4
    return mp4, meta


def pick_seed(base_seed, n_start, layout, lo, hi, max_level_s, tries=30, avoid_winners=(), avoid_paths=(), cup=None,
              sport="sumo"):
    best = stale = None
    avoid_winners = set(avoid_winners)
    for k in range(tries):
        s = base_seed * 100 + k
        try:
            _, m = render_video(s, "/tmp", n_start, layout, render=False, cup=cup, sport=sport)
        except RuntimeError:
            continue
        if m["winner"] in avoid_winners:
            stale = stale or (s, m)
            continue
        if lo <= m["duration_s"] <= hi:
            return s, m
        if best is None or abs(m["duration_s"] - (lo + hi) / 2) < abs(best[1]["duration_s"] - (lo + hi) / 2):
            best = (s, m)
    return best or stale


class engine:
    """engine("sumo") behaves like a renderer module for daily.py (render_video / pick_seed)."""

    def __init__(self, sport):
        self.sport = sport

    def render_video(self, *a, **k):
        k.setdefault("sport", self.sport)
        return render_video(*a, **k)

    def pick_seed(self, *a, **k):
        k.setdefault("sport", self.sport)
        return pick_seed(*a, **k)
