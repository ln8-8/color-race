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

W, H = 1080, 1920                    # the screen (portrait for Shorts, landscape for long videos)
FW, FH, FHUD = 1080, 1920, 250       # the "field" penalties / bowling / football are designed on (portrait)
FPS, SUB = F.FPS, 4
OL = (22, 22, 28)
HUD_H = 250
LAND = False
HOOP, BB_FLOOR, BB_SPOTS = (820, 760), 1640, [560, 380, 230, 110, 60]


def _set_layout(layout):
    global W, H, HUD_H, LAND, HOOP, BB_FLOOR, BB_SPOTS
    LAND = layout == "landscape"
    W, H = (1920, 1080) if LAND else (1080, 1920)
    HUD_H = 170 if LAND else 250
    if LAND:
        HOOP, BB_FLOOR = (1560, 430), 1000
        BB_SPOTS = [int(HOOP[0] - d_ * 1.25) for d_ in (260, 440, 590, 710, 760)]
    else:
        HOOP, BB_FLOOR, BB_SPOTS = (820, 760), 1640, [560, 380, 230, 110, 60]


class Stage:
    """Shows a portrait-designed field on the screen. Portrait: as it is. Landscape: the field region `crop` is
    turned 90 degrees clockwise (its top - the goal / the pins - goes to the right), scaled to fit under the HUD,
    and the flag balls are drawn upright on top at the mapped positions."""

    def __init__(self, crop, backdrop=None):
        self.crop = crop
        if LAND:
            x0, y0, x1, y1 = crop
            self.s = min(W / (y1 - y0), (H - HUD_H) / (x1 - x0))
            self.ow, self.oh = int((y1 - y0) * self.s), int((x1 - x0) * self.s)
            self.ox, self.oy = (W - self.ow) / 2, HUD_H + (H - HUD_H - self.oh) / 2
            self.base = backdrop
        else:
            self.s = 1.0

    def pt(self, x, y):
        if not LAND:
            return x, y
        x0, y0, x1, y1 = self.crop
        return self.ox + (y1 - y) * self.s, self.oy + (x - x0) * self.s

    def frame(self, fld):
        if not LAND:
            return fld
        img = self.base.copy()
        part = fld.crop(tuple(int(v) for v in self.crop)).rotate(-90, expand=True)
        img.paste(part.resize((self.ow, self.oh), Image.BILINEAR), (int(self.ox), int(self.oy)))
        return img

    def ball(self, show, img, cc, x, y, r, angle=0.0, scale=1.0, label=None, shadow=True):
        px, py = self.pt(x, y)
        ball(show, img, cc, px, py, r * self.s, angle, scale, label, shadow)


def land_backdrop(top=(30, 34, 52), bottom=(12, 12, 22), crowd=True, fx=None):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=_mix(top, bottom, y / H))
    if crowd and fx:
        for _ in range(1400):
            px, py = fx.uniform(0, W), fx.uniform(HUD_H - 30, H)
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=_mix(fx.choice([(220, 60, 60), (240, 240, 240), (60, 100, 220),
                                                                                (250, 200, 40)]), top, 0.5))
    return img
SPORTS = ["penalties", "sumo", "bowling", "skijump", "football", "basketball"]
INFO = {
    "penalties": dict(title="Penalty Shootout", venue="Stadium", icon="⚽", n=32),
    "sumo": dict(title="Sumo Ring", venue="Sumo Arena", icon="🥋", n=32),
    "bowling": dict(title="Bowling Duels", venue="Bowling Alley", icon="🎳", n=8),
    "skijump": dict(title="Ski Jump", venue="Ski Jump Hill", icon="⛷️", n=7),
    "football": dict(title="Football Race", venue="Football Stadium", icon="⚽", n=32),
    "basketball": dict(title="Basketball Shootout", venue="Basketball Arena", icon="🏀", n=16),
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
        if self.render:
            if getattr(self, "first", None) is None:
                self.first = img.copy()
            self.last = img
        self.frame_no += 1

    def skip(self, seconds):
        self.frame_no += int(seconds * FPS)

    def ev(self, kind, extra=0):
        self.events.append((self.t(), kind, extra))

    def pop(self, text, sub="", col=(255, 220, 50), dur=0.9):
        self.pops.append((text, sub, col, self.t(), dur))

    def draw_pops(self, d, cy=None, cx=None, maxw=None):
        now = self.t()
        cy = H * 0.47 if cy is None else cy
        cx = W / 2 if cx is None else cx
        maxw = W - 60 if maxw is None else maxw
        self.pops = [p for p in self.pops if now - p[3] < p[4]]
        for text, sub, col, t0, dur in self.pops[-1:]:
            u = (now - t0) / dur
            pop = min(1, (now - t0) / 0.12) * (1 + 0.08 * math.sin((now - t0) * 20) * (1 - u))
            F.text_c(d, (cx, cy), text, 150 * pop, col, stroke=14, max_w=maxw)
            if sub:
                F.text_c(d, (cx, cy + 110), sub, 60, (255, 255, 255), stroke=7, max_w=maxw)

    def hud(self, d, img, line1, line2, sport):
        if LAND:
            d.rounded_rectangle([20, 12, W - 20, 112], 30, fill=(16, 18, 28), outline=(255, 220, 50), width=4)
            F.text_c(d, (W / 2, 44), F.CUP.get("banner", "COUNTRY OLYMPICS"), 50, (255, 220, 50), stroke=5, max_w=W - 80)
            F.text_c(d, (W / 2, 88), line1, 34, (255, 255, 255), stroke=0, max_w=W - 80)
            if line2:
                F.text_c(d, (W / 2, 142), line2, 40, (255, 255, 255), stroke=6, max_w=W - 60)
            return
        d.rounded_rectangle([20, 14, W - 20, HUD_H - 60], 34, fill=(16, 18, 28), outline=(255, 220, 50), width=4)
        F.text_c(d, (W / 2, 60), F.CUP.get("banner", "COUNTRY OLYMPICS"), 64, (255, 220, 50), stroke=7, max_w=W - 80)
        F.text_c(d, (W / 2, 128), line1, 44, (255, 255, 255), stroke=0, max_w=W - 80)
        if line2:
            F.text_c(d, (W / 2, HUD_H - 22), line2, 46, (255, 255, 255), stroke=6, max_w=W - 60)

    def hook(self, d, now, l1, l2, l3="FIND YOUR COUNTRY", cy=None):
        favs = F.CUP.get("favs")
        if favs and 2.6 <= self.t() < 6.5 and not LAND and self.render:
            F.draw_favourites(d, d._image, self.balls, W, H - 330, favs, self.t() - 2.6)
        if now > 2.6:
            return
        cy = H * 0.5 if cy is None else cy
        pop = min(1, now / 0.15)
        wob = 1 + 0.04 * math.sin(now * 14)
        F.text_c(d, (W / 2, cy - 90), l1, 110 * pop * wob, (255, 220, 50), stroke=12, max_w=W - 60)
        F.text_c(d, (W / 2, cy + 25), l2, 96 * pop * wob, (255, 255, 255), stroke=12, max_w=W - 60)
        if now > 0.6 and l3:
            F.text_c(d, (W / 2, cy + 160), l3, 60, (255, 220, 50), stroke=8, max_w=W - 60)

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
    cx, cy = W / 2, (1090 if not LAND else HUD_H + (H - HUD_H) / 2)
    R0 = 470 if not LAND else min(470, (H - HUD_H) / 2 - 55)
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
            a, rr = fx.uniform(0, 6.283), fx.uniform(R0 + 90, 1200 if not LAND else 1150)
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
            show.hook(d, t, "YOUR COUNTRY COULD", "LOSE IN 5 SECONDS", "WHICH ONE SURVIVES?")
            if LAND:
                show.draw_pops(d, cy=H * 0.5, cx=W * 0.17, maxw=W * 0.3)
            else:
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
    cx = FW / 2
    bg = None
    stage = Stage((90, 190, 990, 1710), land_backdrop((34, 70, 44), (16, 40, 24), True, fx) if LAND else None)
    if show.render:
        bg = Image.new("RGB", (FW, FH))
        d = ImageDraw.Draw(bg)
        for k in range(0, FH, 120):                            # striped grass
            d.rectangle([0, k, FW, k + 120], fill=(58, 150, 70) if (k // 120) % 2 else (66, 162, 78))
        d.rectangle([cx - 420, GOAL_Y, cx + 420, GOAL_Y + 420], outline=(240, 240, 240), width=8)   # penalty box
        d.rectangle([cx - 210, GOAL_Y, cx + 210, GOAL_Y + 150], outline=(240, 240, 240), width=8)   # goal area
        d.arc([cx - 230, GOAL_Y + 300, cx + 230, GOAL_Y + 640], 20, 160, fill=(240, 240, 240), width=8)
        d.line([(0, GOAL_Y), (FW, GOAL_Y)], fill=(240, 240, 240), width=8)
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
            d.rectangle([0, FHUD - 60 + k * 22, FW, FHUD - 60 + k * 22 + 22], fill=_mix((40, 44, 60), (70, 76, 96), k / 9))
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
                    elif (b.velocity.length < 120 or b.velocity.y > 0 or not (0 < b.position.x < FW)
                          or b.position.y > FH) and t > v[4] + 0.3:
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
                    img = stage.frame(img)
                    d = ImageDraw.Draw(img)
                    F.text_c(d, stage.pt(kx, ky), "GK", 30, (255, 255, 255), stroke=3)
                    for cc, v in balls_.items():
                        b = v[0]
                        res = resolved.get(cc)
                        if res == "goal" and b.position.y < GOAL_Y - 150:
                            b.position = (b.position.x, GOAL_Y - 150)
                            b.velocity = (0, 0)
                        lab = info[cc][1] if (not group or len(batch) <= 12) else None
                        stage.ball(show, img, cc, b.position.x, b.position.y, r, -math.degrees(b.angle), label=lab)
                    sc = sum(1 for x in resolved.values() if x == "goal")
                    line2 = (f"ROUND {rnd}: {sc} GOALS" if group else
                             f"{info[batch[0]][2]} SHOOTS")
                    show.hud(d, img, f"PENALTY SHOOTOUT  ·  {len(alive)} LEFT", line2, "penalties")
                    show.hook(d, t_total, "31 OF 32 COUNTRIES", "WILL MISS.", "WHICH ONE ARE YOU?")
                    show.draw_pops(d, cy=H * (0.5 if LAND else 0.58))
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
SJ_SPEED = 2.5                       # ski-jump flight shown this many times faster than real
FB_PUSH, FB_DAMP, FB_TIME = 850, 0.75, 7.5
BOWL_HOOK, BOWL_AIM = 400, 75


def lane_x(k):
    return FW / 2 + (-1 if k == 0 else 1) * 262


def bowl_frame(lanes, pins_xy):
    """Static picture of the two lanes."""
    bg = Image.new("RGB", (FW, FH), (20, 16, 30))
    d = ImageDraw.Draw(bg)
    for y in range(0, FH, 4):
        d.rectangle([0, y, FW, y + 4], fill=_mix((44, 24, 70), (12, 10, 22), y / FH))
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
    stage = Stage((40, LANE_TOP - 150, 1040, LANE_BOT + 20), land_backdrop((44, 24, 70), (12, 10, 22)) if LAND else None)
    best = {}                                                  # best score per player (bronze tiebreak)
    lost = {}                                                  # player -> round index lost in
    rounds = ["QUARTER-FINALS", "SEMI-FINALS", "THE FINAL"]
    ri = 0
    while len(players) > 1:
        show.pop(rounds[ri] if len(players) <= 8 else "ROUND", f"{len(players)} countries left", (255, 220, 50), 1.0)
        if show.render:
            img = stage.frame(bg.copy())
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
                score = throw_pair(show, bg, info, (a, b_), spots, pyr, rounds[ri], players, stage)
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
                img = stage.frame(bg.copy())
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


def throw_pair(show, bg, info, pair, spots, pyr, rname, players, stage):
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
            img = stage.frame(img)
            d = ImageDraw.Draw(img)
            for k, v in enumerate(balls_):
                b = v[0]
                stage.ball(show, img, pair[k], b.position.x, b.position.y, BALL_R, -math.degrees(b.angle))
            for k in range(2):                                 # score boards (under the lanes / left of them)
                if LAND:
                    x, yb = 130, stage.pt(lane_x(k), LANE_BOT)[1]
                    box = [x - 115, yb - 100, x + 115, yb + 100]
                    pos_f, pos_n, pos_s = (x - 55, yb - 45), (x + 30, yb - 45), (x, yb + 40)
                else:
                    x, yb = lane_x(k), LANE_BOT + 145
                    box = [x - 200, yb - 55, x + 200, yb + 55]
                    pos_f, pos_n, pos_s = (x - 150, yb), (x - 30, yb), (x + 130, yb)
                d.rounded_rectangle(box, 26, fill=(16, 18, 28),
                                    outline=(255, 220, 50) if down[k] >= down[1 - k] and t > 2.2 else (80, 84, 100), width=4)
                spr = show.balls.sprite(pair[k], 34)
                img.paste(spr, (int(pos_f[0] - spr.width / 2), int(pos_f[1] - spr.height / 2)), spr)
                F.text_c(d, pos_n, info[pair[k]][1], 46, (255, 255, 255), stroke=0)
                F.text_c(d, pos_s, str(down[k]), 70, (255, 220, 50), stroke=5)
            show.hud(d, img, f"BOWLING DUELS  ·  {rname}", f"{info[pair[0]][2]}  vs  {info[pair[1]][2]}", "bowling")
            show.draw_pops(d, cy=H * (0.5 if LAND else 0.40))
            show.emit(img)
        else:
            show.frame_no += 1
        t += dt
    return down


# =============================================================== SKI JUMP
# A large hill in metres (x right, y down, table edge at 0,0), drawn at SJ_S px per metre; the camera follows the jumper.
SJ_S = 9.0                            # px per metre
SJ_K, SJ_HS = 120, 137                # K-point and hill size (m)
SJ_OX, SJ_OY = 95.0, 130.0            # world offset (m) so everything has positive pixel coords
_SJ_XS = [i * 0.25 for i in range(0, 960)]
_SJ_YS = [3.0]


def _sj_theta(x):
    if x < 35:
        return math.radians(36) * (0.5 - 0.5 * math.cos(math.pi * x / 35))
    if x < 105:
        return math.radians(36)
    if x < 170:
        return math.radians(36) * (0.5 + 0.5 * math.cos(math.pi * (x - 105) / 65))
    return 0.0


for _i in range(1, len(_SJ_XS)):
    _SJ_YS.append(_SJ_YS[-1] + math.tan(_sj_theta(_SJ_XS[_i - 1])) * 0.25)
_SJ_D = [0.0]
for _i in range(1, len(_SJ_XS)):
    _SJ_D.append(_SJ_D[-1] + math.hypot(0.25, _SJ_YS[_i] - _SJ_YS[_i - 1]))


def sj_hy(x):
    return _SJ_YS[min(len(_SJ_XS) - 1, max(0, int(x / 0.25)))]


def sj_dist(x):
    return _SJ_D[min(len(_SJ_XS) - 1, max(0, int(x / 0.25)))]


def sj_x_at(dist):
    for i, d in enumerate(_SJ_D):
        if d >= dist:
            return _SJ_XS[i]
    return _SJ_XS[-1]


def sj_px(x, y):
    return ((x + SJ_OX) * SJ_S, (y + SJ_OY) * SJ_S)


SJ_INRUN = [(-80 * math.cos(math.radians(35)), -80 * math.sin(math.radians(35)) - 6 * math.tan(math.radians(11))),
            (-6.0, -6 * math.tan(math.radians(11))), (0.0, 0.0)]


def sj_world(fx):
    """The whole hill pre-drawn once; the camera crops it."""
    Wd, Hd = int(340 * SJ_S), int(330 * SJ_S)
    img = Image.new("RGB", (Wd, Hd))
    d = ImageDraw.Draw(img)
    for y in range(0, Hd, 4):
        d.rectangle([0, y, Wd, y + 4], fill=_mix((70, 130, 210), (200, 225, 248), min(1, y / (Hd * 0.75))))
    for k in range(9):                                         # far mountains
        mx, mh = fx.uniform(0, Wd), fx.uniform(500, 900)
        base = sj_px(0, 60)[1] + fx.uniform(0, 300)
        d.polygon([(mx - mh * 1.3, base), (mx, base - mh), (mx + mh * 1.3, base)], fill=(178, 198, 226))
        d.polygon([(mx - mh * 0.28, base - mh * 0.78), (mx, base - mh), (mx + mh * 0.28, base - mh * 0.78)], fill=(246, 250, 255))
    for k in range(260):                                       # spruce forest behind the hill
        x = fx.uniform(-90, 240)
        gy = sj_hy(max(0, x)) if x > 0 else 5
        px, py = sj_px(x, gy - fx.uniform(1, 18))
        h = fx.uniform(60, 150)
        d.polygon([(px - h * 0.32, py), (px, py - h), (px + h * 0.32, py)], fill=_mix((30, 80, 50), (20, 50, 36), fx.random()))
        d.polygon([(px - h * 0.2, py - h * 0.5), (px, py - h), (px + h * 0.2, py - h * 0.5)], fill=(236, 244, 250))
    # in-run tower: truss under the track
    (ax, ay), (bx, by), (cx_, cy_) = [sj_px(*p) for p in SJ_INRUN]
    ground = sj_px(0, 8)[1]
    for k in range(0, 13):
        u = k / 12
        x = ax + (bx - ax) * u
        y = ay + (by - ay) * u
        d.line([(x, y + 20), (x, ground + 200)], fill=(90, 96, 110), width=10)
        if k < 12:
            x2, y2 = ax + (bx - ax) * (k + 1) / 12, ay + (by - ay) * (k + 1) / 12
            d.line([(x, y + 20), (x2, ground + 200)], fill=(120, 126, 140), width=5)
            d.line([(x, ground + 200), (x2, y2 + 20)], fill=(120, 126, 140), width=5)
    d.polygon([(ax - 120, ay - 60), (ax + 40, ay - 60), (ax + 40, ay + 20), (ax - 120, ay + 20)], fill=(200, 60, 50))   # start hut
    d.rectangle([ax - 100, ay - 40, ax - 20, ay], fill=(240, 240, 250))
    # landing hill (snow) + outrun
    pts = [sj_px(x, sj_hy(x)) for x in _SJ_XS[::4]]
    d.polygon([sj_px(-2, 4)] + pts + [(pts[-1][0], Hd), (sj_px(-2, 4)[0], Hd)], fill=(246, 250, 255))
    for k in range(1, 7):                                      # soft blue shading under the surface
        d.line([(p[0], p[1] + k * 18) for p in pts], fill=_mix((206, 222, 240), (246, 250, 255), k / 7), width=18)
    d.line(pts, fill=(255, 255, 255), width=6)
    # side boards along the landing hill (sponsor panels) + posts
    for k in range(0, 40):
        x0, x1 = k * 4.5, k * 4.5 + 4.3
        if x1 > 190:
            break
        p0 = sj_px(x0, sj_hy(x0) - 1.1)
        p1 = sj_px(x1, sj_hy(x1) - 1.1)
        q0 = sj_px(x0, sj_hy(x0) - 0.15)
        q1 = sj_px(x1, sj_hy(x1) - 0.15)
        d.polygon([p0, p1, q1, q0], fill=[(30, 90, 200), (250, 250, 250), (220, 40, 50)][k % 3], outline=OL)
    # distance lines (every 10 m) with numbers, K-point (red) and HS (orange)
    for m in range(60, 151, 10):
        x = sj_x_at(m)
        y = sj_hy(x)
        col = (60, 120, 220)
        p, q = sj_px(x, y - 0.1), sj_px(x + 1.4, y + 1.6)
        d.line([p, q], fill=col, width=6)
        F.text_c(d, sj_px(x, y - 3.0), f"{m}", 34, col, stroke=0)
    for m, col, lab in ((SJ_K, (220, 30, 40), "K"), (SJ_HS, (255, 150, 20), "HS")):
        x = sj_x_at(m)
        y = sj_hy(x)
        d.line([sj_px(x, y - 0.1), sj_px(x + 2.0, y + 2.4)], fill=col, width=12)
        F.text_c(d, sj_px(x - 1.5, y - 5.5), lab, 40, col, stroke=4)
    # outrun: crowd stands + flags + finish barrier
    yo = sj_hy(200)
    for row in range(8):
        for k in range(160):
            px, py = sj_px(172 + k * 0.42 + (row % 2) * 0.2, yo - 2 - row * 1.3)
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=fx.choice([(220, 60, 60), (60, 100, 220), (250, 200, 40),
                                                                        (40, 160, 90), (240, 240, 240), (240, 140, 40)]))
    for k in range(10):
        px, py = sj_px(176 + k * 6, yo - 13)
        d.line([(px, py), (px, py + 60)], fill=(60, 60, 60), width=4)
        d.rectangle([px, py, px + 40, py + 26], fill=fx.choice([(220, 40, 50), (30, 90, 200), (250, 250, 250), (40, 160, 90)]))
    # table edge
    d.line([sj_px(-6, -6 * math.tan(math.radians(11))), sj_px(0, 0)], fill=(255, 255, 255), width=10)
    d.line([(ax, ay), (bx, by), (cx_, cy_)], fill=OL, width=30)
    d.line([(ax, ay - 6), (bx, by - 6), (cx_, cy_ - 6)], fill=(235, 240, 248), width=18)
    d.line([(ax, ay - 12), (bx, by - 12), (cx_, cy_ - 12)], fill=(140, 180, 230), width=4)     # the ski tracks
    return img


def draw_skier(d, img, show, cc, sx, sy, r, ski_ang, v_shape, crash_rot=0.0):
    """Just the flag ball (no skis)."""
    ball(show, img, cc, sx, sy, r, crash_rot, shadow=False)


def skijump(show, field, pyr, fx):
    """Everyone jumps once, the best 3 jump again; total distance wins."""
    info = {c[0]: c for c in field}
    r = 36
    world = sj_world(fx) if show.render else None
    results = {}
    cam = [None]

    def simulate(cc):
        skill = pyr.gauss(0, 1)
        v0 = 25.3 + 0.62 * skill + pyr.uniform(-0.25, 0.25)
        wind = round(pyr.uniform(-1.4, 1.8), 1)
        ang = math.radians(-11)
        vx, vy = v0 * math.cos(ang), -v0 * math.sin(ang) - 2.6
        x = y = 0.0
        path, dt = [], 1 / 240
        while y < sj_hy(x) or x < 1:
            v = math.hypot(vx, vy)
            vx += (-0.0016 * v * vx) * dt
            vy += (9.81 - 0.0075 * (1 + 0.05 * wind) * vx * vx - 0.0016 * v * vy) * dt
            x += vx * dt
            y += vy * dt
            path.append((x, y, vx, vy))
            if x > 220:
                break
        dist = round(sj_dist(x) * 2) / 2
        crash = dist > SJ_HS + 4 or pyr.random() < 0.04
        return dict(v0=v0, wind=wind, path=path, dist=dist, crash=crash)

    def show_jump(cc, rnd, idx, n_jumps, J):
        flight = J["path"][::int(240 / FPS * SJ_SPEED)]
        n_in, n_out = int(0.7 * FPS), int(0.9 * FPS)
        if not show.render:
            show.skip((n_in + len(flight) + n_out) / FPS)
            return
        board = sorted(results.items(), key=lambda kv: -sum(kv[1]))
        best_total = sum(board[0][1]) if board else None
        spray = []
        (ax, ay), (bx, by), _ = SJ_INRUN
        for f in range(n_in + len(flight) + n_out):
            if f < n_in:                                       # in-run: accelerate down the track
                u = (f / n_in) ** 2
                if u < 0.93:
                    x, y = ax + (bx - ax) * u / 0.93, ay + (by - ay) * u / 0.93
                    ang = math.atan2(by - ay, bx - ax)
                else:
                    x, y = bx + (0 - bx) * (u - 0.93) / 0.07, by + (0 - by) * (u - 0.93) / 0.07
                    ang = math.radians(11)
                state, rot = "inrun", 0
                ypx_off = -r - 4
            elif f < n_in + len(flight):
                x, y, vx, vy = flight[f - n_in]
                ang = math.atan2(vy, vx) * 0.5
                state, rot = "flight", 0
                ypx_off = -r * 0.9
            else:
                k = f - n_in - len(flight)
                lx = flight[-1][0] if flight else 0
                x = lx + (k / n_out) * (12 if not J["crash"] else 6)
                y = sj_hy(x)
                ang = _sj_theta(x)
                state = "land"
                rot = k * 35 if J["crash"] else 0
                ypx_off = -r - 4
                if k < 10:
                    for _ in range(6):
                        spray.append([x, y, fx.uniform(-9, -3), fx.uniform(-9, -2), f])
            px, py = sj_px(x, y)
            target = (px - W * 0.42, py - H * 0.60)
            if cam[0] is None:
                cam[0] = list(target)
            cam[0][0] += (target[0] - cam[0][0]) * 0.35
            cam[0][1] += (target[1] - cam[0][1]) * 0.35
            cx0, cy0 = int(cam[0][0]), int(cam[0][1])
            cx0 = max(0, min(world.width - W, cx0))
            cy0 = max(0, min(world.height - H, cy0))
            img = world.crop((cx0, cy0, cx0 + W, cy0 + H))
            d = ImageDraw.Draw(img)
            for p in spray:                                    # snow spray
                age = (f - p[4]) / FPS
                if age < 0.6:
                    sx_, sy_ = sj_px(p[0] + p[2] * age, p[1] + p[3] * age + 9 * age * age)
                    rr = 7 * (1 - age)
                    d.ellipse([sx_ - cx0 - rr, sy_ - cy0 - rr, sx_ - cx0 + rr, sy_ - cy0 + rr], fill=(255, 255, 255))
            if J["crash"] and state == "land":
                k = f - n_in - len(flight)
                ball(show, img, cc, px - cx0, py - cy0 - r, r, rot)
            else:
                draw_skier(d, img, show, cc, px - cx0, py - cy0 + ypx_off, r, ang, state == "flight")
            # live distance counter during the flight
            if state == "flight" and show.t() > 2.6:           # (not while the opening hook is on screen)
                F.text_c(d, (W / 2, HUD_H + 60), f"{sj_dist(max(0, x)):.1f} m", 90, (255, 255, 255), stroke=10)
            if state == "land":
                k = f - n_in - len(flight)
                pop = min(1, k / 4)
                F.text_c(d, (W / 2, H * 0.27), "CRASH!" if J["crash"] else f"{J['dist']:.1f} m", 150 * pop,
                         (255, 80, 70) if J["crash"] else (255, 220, 50), stroke=14)
                total = J["dist"] + (results[cc][0] if rnd and cc in results else 0)
                if not J["crash"] and (best_total is None or total > best_total) and k > 6:
                    F.text_c(d, (W / 2, H * 0.27 + 120), "NEW LEADER!", 76, (40, 220, 90), stroke=8)
            # TV lower third: flag, name, speed, wind
            d.rounded_rectangle([24, H - 250, W - 24, H - 60], 30, fill=(14, 16, 26), outline=(255, 220, 50), width=4)
            spr = show.balls.sprite(cc, 48)
            img.paste(spr, (int(100 - spr.width / 2), int(H - 155 - spr.height / 2)), spr)
            F.text_c(d, (170, H - 190), info[cc][2], 54, (255, 255, 255), stroke=0, anchor="lm", max_w=560)
            F.text_c(d, (170, H - 118), f"{'FINAL ROUND' if rnd else 'ROUND 1'}  ·  JUMP {idx}/{n_jumps}", 34,
                     (190, 196, 214), stroke=0, anchor="lm")
            if f >= n_in:
                F.text_c(d, (W - 60, H - 190), f"{J['v0'] * 3.6:.1f} km/h", 44, (255, 220, 50), stroke=0, anchor="rm")
            wc = (90, 230, 120) if J["wind"] >= 0 else (240, 90, 80)
            F.text_c(d, (W - 60, H - 118), f"WIND {'+' if J['wind'] >= 0 else ''}{J['wind']:.1f} m/s", 36, wc, stroke=0,
                     anchor="rm")
            # leaderboard
            if board:
                d.rounded_rectangle([W - 380, HUD_H + 130, W - 20, HUD_H + 215 + (min(5, len(board)) - 1) * 56 + 42], 22,
                                    fill=(14, 16, 26))
                F.text_c(d, (W - 200, HUD_H + 165), "LEADERBOARD", 32, (255, 220, 50), stroke=0)
            for k2, (c2, js) in enumerate(board[:5]):
                yy = HUD_H + 215 + k2 * 56
                F.text_c(d, (W - 352, yy), f"{k2 + 1}", 30, (255, 220, 50), stroke=0)
                spr = show.balls.sprite(c2, 19)
                img.paste(spr, (int(W - 305 - spr.width / 2), int(yy - spr.height / 2)), spr)
                F.text_c(d, (W - 272, yy), info[c2][1], 30, (255, 255, 255), stroke=0, anchor="lm")
                F.text_c(d, (W - 44, yy), f"{sum(js):.1f}", 30, (255, 255, 255), stroke=0, anchor="rm")
            show.hud(d, img, f"SKI JUMP  ·  K{SJ_K}  ·  HS{SJ_HS}", "", "skijump")
            show.hook(d, show.t(), "YOUR COUNTRY COULD", "CRASH ON THIS HILL", "WHICH ONE FLIES?", cy=H * 0.27)
            show.draw_pops(d)
            show.emit(img)

    order = [c[0] for c in field]
    for idx, cc in enumerate(order):
        J = simulate(cc)
        if J["crash"]:
            J["dist"] = max(40.0, J["dist"] - 50)
        show.ev("go")
        show_jump(cc, 0, idx + 1, len(order), J)
        show.ev("gate" if J["crash"] else "qualify")
        results[cc] = [J["dist"]]
    finalists = sorted(order, key=lambda c: -results[c][0])[:3][::-1]   # best last
    show.pop("FINAL ROUND!", "The top 3 jump again", (255, 220, 50), 1.0)
    for idx, cc in enumerate(finalists):
        J = simulate(cc)
        if J["crash"]:
            J["dist"] = max(40.0, J["dist"] - 50)
        show.ev("go")
        show_jump(cc, 1, idx + 1, len(finalists), J)
        show.ev("gate" if J["crash"] else "qualify")
        results[cc].append(J["dist"])
    return sorted(order, key=lambda c: (-(c in finalists), -sum(results[c])))


# =============================================================== FOOTBALL GOAL RACE
def football(show, field, pyr, fx):
    """All balls dribble toward the goal past defenders; the first half in the net go through, until one is left."""
    info = {c[0]: c for c in field}
    alive = [c[0] for c in field]
    out_order = []
    cx, X0, X1 = FW / 2, 60, FW - 60
    GW = 250                                               # half the goal width
    goal_y, start_y = 470, 1330
    bg = None
    stage = Stage((40, 190, 1040, 1560), land_backdrop((34, 70, 44), (16, 40, 24), True, fx) if LAND else None)
    if show.render:
        bg = Image.new("RGB", (FW, FH))
        d = ImageDraw.Draw(bg)
        for k in range(0, FH, 110):
            d.rectangle([0, k, FW, k + 110], fill=(56, 148, 68) if (k // 110) % 2 else (64, 160, 76))
        d.rectangle([X0, goal_y, X1, FH - 60], outline=(240, 240, 240), width=8)
        d.rectangle([cx - 330, goal_y, cx + 330, goal_y + 300], outline=(240, 240, 240), width=7)
        d.ellipse([cx - 150, 1500 - 150, cx + 150, 1500 + 150], outline=(240, 240, 240), width=7)
        d.line([(X0, 1500), (X1, 1500)], fill=(240, 240, 240), width=7)
        d.rectangle([cx - GW, goal_y - 120, cx + GW, goal_y], fill=(40, 110, 50))
        for x in range(int(cx - GW), int(cx + 191), 20):
            d.line([(x, goal_y - 120), (x, goal_y)], fill=(225, 235, 225), width=2)
        for y in range(goal_y - 120, goal_y + 1, 20):
            d.line([(cx - GW, y), (cx + GW, y)], fill=(225, 235, 225), width=2)
        for sx in (-1, 1):
            d.rectangle([cx + sx * GW - 10, goal_y - 126, cx + sx * GW + 10, goal_y + 8], fill=(250, 250, 250), outline=OL, width=3)
        d.rectangle([0, FHUD - 60, FW, goal_y - 140], fill=(46, 50, 66))
        for k in range(500):
            px, py = fx.uniform(0, FW), fx.uniform(FHUD - 50, goal_y - 150)
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=fx.choice([(220, 60, 60), (240, 240, 240), (60, 100, 220), (250, 200, 40)]))
    li = 0
    while len(alive) > 1:
        n = len(alive)
        quota = max(1, n // 4 if n > 8 else n // 2)
        r = 26 if n > 16 else 32 if n > 8 else 40
        space = pymunk.Space()
        space.damping = FB_DAMP
        sb = space.static_body
        walls = [((X0, goal_y), (cx - GW, goal_y)), ((cx + GW, goal_y), (X1, goal_y)), ((X0, goal_y), (X0, FH - 60)),
                 ((X1, goal_y), (X1, FH - 60)), ((X0, FH - 60), (X1, FH - 60)),
                 ((cx - GW, goal_y - 125), (cx + GW, goal_y - 125)), ((cx - GW, goal_y - 125), (cx - GW, goal_y)),
                 ((cx + GW, goal_y - 125), (cx + GW, goal_y))]
        for a, b in walls:
            s = pymunk.Segment(sb, a, b, 8)
            s.elasticity = 0.7
            space.add(s)
        defenders = []
        rows = [goal_y + 300, goal_y + 580]
        for j, yy in enumerate(rows):
            k_n = 2 + (j % 2) + (1 if n <= 8 else 0)
            for k in range(k_n):
                b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
                x0 = X0 + (X1 - X0) * (k + 0.5) / k_n
                b.position = (x0, yy)
                s = pymunk.Circle(b, 34)
                s.elasticity = 0.45
                space.add(b, s)
                defenders.append([b, x0, yy, pyr.uniform(0.8, 1.6) * pyr.choice([-1, 1]), pyr.uniform(0, 6.28),
                                  (X1 - X0) / k_n * 0.42])
        kb = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        kb.position = (cx, goal_y + 30)
        ks = pymunk.Segment(kb, (-45, 0), (45, 0), 22)
        ks.elasticity = 0.8
        space.add(kb, ks)
        bodies = {}
        cols = max(1, int((X1 - X0 - 40) // (2 * r + 10)))
        for k, cc in enumerate(alive):
            b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r))
            b.position = (X0 + 30 + r + (k % cols) * (2 * r + 10) + pyr.uniform(-4, 4), start_y + (k // cols) * (2 * r + 10))
            s = pymunk.Circle(b, r)
            s.elasticity, s.friction = 0.6, 0.4
            space.add(b, s)
            bodies[cc] = [b, s, pyr.uniform(0.0, 0.4)]
        scored = []
        t, dt = 0.0, 1 / FPS
        show.ev("level", li)
        show.pop("THE FINAL!" if quota == 1 else f"LEVEL {li + 1}", "First into the net wins!" if quota == 1 else
                 f"First {quota} of {n} into the net go through", (255, 220, 50), 1.0)
        while len(scored) < quota:
            for b, x0, yy, w, ph, amp in defenders:
                b.position = (x0 + amp * math.sin(t * w + ph), yy)
                b.velocity = (amp * w * math.cos(t * w + ph), 0)
            ball_ys = [(v[0].position.y, v[0].position.x) for v in bodies.values()]
            if ball_ys:
                lead_x = min(ball_ys)[1]
                kx = kb.position.x
                kb.velocity = (max(-260, min(260, (lead_x - kx) * 4)), 0)
                if abs(kx - cx) > 120:
                    kb.velocity = (min(0, kb.velocity.x) if kx > cx else max(0, kb.velocity.x), 0)
            for cc, v in bodies.items():                       # dribble: a kick toward the goal now and then
                b = v[0]
                if t >= v[2]:
                    near = b.position.y < goal_y + 380
                    tx = cx + pyr.uniform(-GW + 60, GW - 60) * (0.8 if near else 1.0)
                    dx, dy = tx - b.position.x, goal_y - 80 - b.position.y
                    L_ = math.hypot(dx, dy) or 1
                    pw = pyr.uniform(0.8, 1.2) * FB_PUSH * (1.2 if near else 1.0)
                    spread = 60 if near else 140
                    b.apply_impulse_at_local_point((dx / L_ * pw + pyr.uniform(-spread, spread), dy / L_ * pw))
                    v[2] = t + pyr.uniform(0.25, 0.5) if near else t + pyr.uniform(0.35, 0.75)
            for _ in range(SUB):
                space.step(dt / SUB)
            for cc, v in list(bodies.items()):
                b = v[0]
                if b.position.y < goal_y - 10 and abs(b.position.x - cx) < GW and len(scored) < quota:
                    space.remove(b, v[1])
                    del bodies[cc]
                    scored.append(cc)
                    show.ev("qualify", li)
                    if quota <= 4:
                        show.pop("GOAL!", info[cc][2], (90, 240, 110), 0.9)
            if t > FB_TIME and len(scored) < quota:            # time up: the closest to the goal go through
                rest_ = sorted(bodies, key=lambda c: bodies[c][0].position.y)[:quota - len(scored)]
                for cc in rest_:
                    space.remove(bodies[cc][0], bodies[cc][1])
                    del bodies[cc]
                    scored.append(cc)
                show.pop("TIME UP!", "The closest go through", (255, 220, 50), 0.9)
                show.ev("gate")
            if show.render:
                img = bg.copy()
                d = ImageDraw.Draw(img)
                for b, *_ in defenders:
                    x, y = b.position
                    d.ellipse([x - 40, y - 40, x + 40, y + 40], fill=OL)
                    d.ellipse([x - 34, y - 34, x + 34, y + 34], fill=(220, 40, 50))
                    d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(250, 250, 250))
                kx, ky = kb.position
                d.rounded_rectangle([kx - 70, ky - 24, kx + 70, ky + 24], 24, fill=OL)
                d.rounded_rectangle([kx - 64, ky - 18, kx + 64, ky + 18], 18, fill=(255, 140, 30))
                img = stage.frame(img)
                d = ImageDraw.Draw(img)
                F.text_c(d, stage.pt(kx, ky), "GK", 30, (255, 255, 255), stroke=3)
                for cc, v in bodies.items():
                    b = v[0]
                    lab = info[cc][1] if len(bodies) <= 12 else None
                    stage.ball(show, img, cc, b.position.x, b.position.y, r, -math.degrees(b.angle), label=lab)
                show.hud(d, img, f"FOOTBALL RACE  ·  {'THE FINAL' if quota == 1 else f'LEVEL {li + 1}'}",
                         f"IN THE NET: {len(scored)}/{quota}", "football")
                show.hook(d, show.t(), "YOUR COUNTRY COULD", "LOSE IN 5 SECONDS", "WHICH ONE SCORES?")
                show.draw_pops(d, cy=H * (0.5 if LAND else 0.62))
                show.emit(img)
            else:
                show.frame_no += 1
            t += dt
        rest = sorted(bodies, key=lambda c: bodies[c][0].position.y)     # closest to the goal ranks higher
        out_order += rest[::-1]
        if quota > 1:
            show.pop(f"{len(rest)} OUT!", "", (255, 80, 70), 0.7)
        if show.render:
            for _ in range(int(0.4 * FPS)):
                show.emit(img)
        else:
            show.skip(0.4)
        alive = scored
        li += 1
    return [alive[0]] + out_order[::-1]


# =============================================================== BASKETBALL
RIM_HALF = 58                        # HOOP (rim centre), BB_FLOOR, BB_SPOTS: see _set_layout


def basketball(show, field, pyr, fx):
    """Everybody shoots; scorers stay, misses are out; the shot gets longer every round."""
    info = {c[0]: c for c in field}
    alive = [c[0] for c in field]
    out_order = []
    floor = BB_FLOOR
    spots = list(zip(BB_SPOTS, ["FREE THROW", "MID RANGE", "THREE POINTER", "DEEP THREE", "HALF COURT!"]))
    lift = 260 if not LAND else 200                            # release height above the floor
    r = 30
    bg = None
    if show.render:
        bg = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(bg)
        for y in range(0, H, 4):
            d.rectangle([0, y, W, y + 4], fill=_mix((30, 26, 48), (12, 10, 20), y / H))
        for k in range(700):                                   # crowd
            px, py = fx.uniform(0, W), fx.uniform(HUD_H - 40, floor - 390)
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=_mix(fx.choice([(220, 60, 60), (240, 240, 240), (60, 100, 220),
                                                                                    (250, 200, 40)]), (30, 26, 48), 0.5))
        for k in range(14):                                    # wooden floor
            d.rectangle([0, floor + k * 22, W, floor + k * 22 + 22], fill=_mix((214, 160, 100), (190, 136, 80), (k % 3) / 3))
        d.line([(0, floor), (W, floor)], fill=(250, 250, 250), width=6)
        for x_, nm in spots[:4]:
            d.line([(x_, floor - 4), (x_, floor + 30)], fill=(250, 250, 250), width=5)
        bx = HOOP[0] + RIM_HALF + 40                           # pole, backboard, red square
        d.rectangle([bx + 40, HOOP[1] - 20, bx + 60, floor], fill=(70, 74, 90))
        d.rectangle([bx - 6, HOOP[1] - 230, bx + 18, HOOP[1] + 40], fill=OL)
        d.rectangle([bx - 2, HOOP[1] - 226, bx + 14, HOOP[1] + 36], fill=(245, 245, 250))
        d.rectangle([bx - 2, HOOP[1] - 120, bx + 14, HOOP[1] - 10], outline=(220, 40, 40), width=5)
    rnd = 0
    while len(alive) > 1:
        sx, spot_name = spots[min(rnd, len(spots) - 1)]
        one_by_one = len(alive) <= 4
        space = pymunk.Space()
        space.gravity = (0, 1800)
        sb = space.static_body
        bx = HOOP[0] + RIM_HALF + 40
        for p in ((HOOP[0] - RIM_HALF, HOOP[1]), (HOOP[0] + RIM_HALF, HOOP[1])):
            c = pymunk.Circle(sb, 7, p)
            c.elasticity = 0.6
            space.add(c)
        board = pymunk.Segment(sb, (bx + 4, HOOP[1] - 226), (bx + 4, HOOP[1] + 36), 8)
        board.elasticity = 0.7
        fl = pymunk.Segment(sb, (-400, floor), (W + 400, floor), 6)
        fl.elasticity = 0.6
        space.add(board, fl)
        show.pop(spot_name, f"{len(alive)} left · miss and you're out", (255, 220, 50), 1.0)
        shots = {}
        made = []
        t, dt = 0.0, 1 / FPS
        gap = 0.9 if one_by_one else 0.3
        for k, cc in enumerate(alive):
            # perfect-ish arc to the hoop, with an error that grows with the distance
            T = (1.0 + (HOOP[0] - sx) / 1400) * (1 if not LAND else 0.85)
            x0, y0 = sx, floor - lift
            vx = (HOOP[0] - x0) / T
            vy = (HOOP[1] - y0 - 0.5 * 1800 * T * T) / T
            err = 0.025 + 0.02 * rnd
            vx *= 1 + pyr.gauss(0, err)
            vy *= 1 + pyr.gauss(0, err * 0.8)
            shots[cc] = dict(t0=0.5 + k * gap, v=(vx, vy), body=None, res=None, above=False, swish=True)
        end_t = 0.5 + len(alive) * gap + 2.2
        while t < end_t:
            for cc, sh in shots.items():
                if sh["body"] is None and t >= sh["t0"]:
                    b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r))
                    b.position = (sx, floor - lift)
                    b.velocity = sh["v"]
                    s = pymunk.Circle(b, r)
                    s.elasticity, s.friction = 0.55, 0.5
                    space.add(b, s)
                    sh["body"] = (b, s)
                    show.ev("go")
            for _ in range(SUB):
                space.step(dt / SUB)
            for cc, sh in shots.items():
                if not sh["body"] or sh["res"]:
                    continue
                b = sh["body"][0]
                x, y = b.position
                if y < HOOP[1] - 10:
                    sh["above"] = True
                if abs(x - HOOP[0]) < RIM_HALF + r + 8 and abs(y - HOOP[1]) < r + 12:
                    sh["swish"] = sh["swish"] and abs(x - HOOP[0]) < RIM_HALF - r + 4
                if sh["above"] and HOOP[1] + 4 < y < HOOP[1] + 60 and abs(x - HOOP[0]) < RIM_HALF - 6 and b.velocity.y > 0:
                    sh["res"] = "in"
                    made.append(cc)
                    show.ev("qualify")
                    if one_by_one or pyr.random() < 0.25:
                        show.pop("SWISH!" if sh["swish"] else "SCORES!", info[cc][2], (90, 240, 110), 0.8)
                elif y > floor - r - 5 or x > W + 200 or x < -200:
                    sh["res"] = "miss"
                    show.ev("gate")
                    if one_by_one:
                        show.pop("MISS!", info[cc][2], (255, 80, 70), 0.8)
            if show.render:
                img = bg.copy()
                d = ImageDraw.Draw(img)
                for cc, sh in shots.items():                   # waiting shooters stand at the spot
                    if sh["body"] is None:
                        ball(show, img, cc, sx, floor - r, r)
                        break
                for cc, sh in shots.items():
                    if sh["body"]:
                        b = sh["body"][0]
                        if sh["res"] and b.position.y > floor - r - 6 and t > sh["t0"] + 2.5:
                            continue
                        ball(show, img, cc, b.position.x, b.position.y, r, -math.degrees(b.angle),
                             label=info[cc][1] if one_by_one or len(alive) <= 8 else None)
                # rim + net in front of the balls
                d.line([(HOOP[0] - RIM_HALF, HOOP[1]), (HOOP[0] + RIM_HALF, HOOP[1])], fill=(240, 100, 30), width=12)
                swing = 6 * math.sin(t * 9) if any(s_["res"] == "in" and t - s_["t0"] < 2 for s_ in shots.values()) else 0
                for k in range(7):
                    xa = HOOP[0] - RIM_HALF + k * (2 * RIM_HALF) / 6
                    xb = HOOP[0] - RIM_HALF * 0.6 + k * (1.2 * RIM_HALF) / 6 + swing
                    d.line([(xa, HOOP[1] + 4), (xb, HOOP[1] + 80)], fill=(245, 245, 245), width=3)
                d.line([(HOOP[0] - RIM_HALF * 0.85, HOOP[1] + 40), (HOOP[0] + RIM_HALF * 0.85, HOOP[1] + 40)], fill=(245, 245, 245), width=3)
                show.hud(d, img, f"BASKETBALL  ·  {spot_name}  ·  {len(alive)} LEFT", f"SCORED: {len(made)}", "basketball")
                show.hook(d, show.t(), "15 OF 16 COUNTRIES", "WILL MISS.", "WHICH ONE ARE YOU?")
                if LAND:
                    show.draw_pops(d, cy=H * 0.5, cx=W * 0.3, maxw=W * 0.5)
                else:
                    show.draw_pops(d, cy=H * 0.36)
                show.emit(img)
            else:
                show.frame_no += 1
            t += dt
        missed = [c for c in alive if c not in made]
        if made and missed:
            pyr.shuffle(missed)
            out_order += missed
            alive = [c for c in alive if c in made]
            rnd += 1
        elif not made:
            show.pop("NOBODY SCORED!", "Shoot again", (255, 220, 50), 0.8)
        else:
            rnd += 1                                           # everybody scored: step back
        if rnd > 12 or show.t() > 90:
            raise RuntimeError("basketball did not finish")
    return [alive[0]] + out_order[::-1]


# =============================================================== the video
def render_video(seed, out_dir, n_start=32, layout="portrait", preview=False, render=True, name=None, theme=None,
                 cup=None, sport="sumo"):
    _set_layout(layout)
    F.CUP.clear()
    F.CUP.update(cup or {})
    F.T.clear()
    F.T.update(F.THEMES["factory"])
    F.T.update(title=INFO[sport]["venue"], pit="")
    rng = np.random.default_rng(seed)
    pyr = random.Random(seed)
    fx = random.Random(seed + 1)
    field = pick_field(pyr, INFO[sport]["n"])
    if F.CUP:
        F.CUP["favs"] = F.favourites([c[0] for c in field])
    show = Show(render, out_dir, name or f"{sport}_{seed}", preview)
    show.chapters.append((0.0, INFO[sport]["title"]))
    order = {"sumo": sumo, "penalties": penalties, "bowling": bowling, "skijump": skijump, "football": football,
             "basketball": basketball}[sport](show, field, pyr, fx)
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
        F.draw_outro(champ, base, show.balls, show.emit, W, H, LAND, pyr)
        if not LAND:                                           # seamless loop back to the start
            for fr in F.loop_frames(show.last, show.first):
                show.emit(fr)
    else:
        show.skip(F.outro_seconds(LAND) + (14 / FPS if not LAND else 0))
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
