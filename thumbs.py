"""Clickable thumbnails for the long videos (1920x1080), different every time.

Templates: "vs" (two giant flags + VS), "mystery" (podium, #1 hidden behind a "?"), "find" (wall of flags, red circle and
arrow on one), "newyear" (fireworks, 00:00). Big 2-4 word text with thick outlines, bright sunburst backgrounds, an
emoji. The seed picks the template variant, colours, text and countries, so no two videos look the same.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFont

import factory2d as F

W, H = 1920, 1080
OL = (10, 10, 14)
SCHEMES = [((255, 214, 0), (255, 120, 0)), ((0, 200, 255), (0, 90, 220)), ((255, 60, 90), (150, 0, 60)),
           ((120, 255, 120), (0, 150, 70)), ((190, 90, 255), (80, 20, 180)), ((255, 150, 40), (200, 30, 30))]
VS_TEXT = ["WHO WINS?", "ONLY 1 WINS!", "FINAL BATTLE!", "WHO SURVIVES?"]
FIND_TEXT = ["FIND YOURS!", "IS YOURS HERE?", "ONLY 1 SURVIVES", "197 COUNTRIES!"]
EMOJI = ["😱", "🔥", "🏆", "😳", "⚡"]


def sunburst(c1, c2, cx=W / 2, cy=H / 2, rays=24):
    img = Image.new("RGB", (W, H), c2)
    d = ImageDraw.Draw(img)
    R = 2400
    for k in range(rays):
        a0, a1 = 2 * math.pi * k / rays, 2 * math.pi * (k + 0.5) / rays
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1))],
                  fill=c1)
    vign = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(vign)
    for k in range(30):
        dv.ellipse([cx - 1500 + k * 40, cy - 1100 + k * 30, cx + 1500 - k * 40, cy + 1100 - k * 30], fill=int(k * 4))
    return Image.composite(img, Image.new("RGB", (W, H), F._mix(c2, (0, 0, 0), 0.5)), vign.point(lambda v: min(255, v * 2 + 60)))


def big_text(d, xy, s, size, fill=(255, 255, 255), stroke=16, max_w=W - 120):
    F.text_c(d, xy, s, size, fill, stroke=stroke, sf=OL, max_w=max_w)


def emoji(img, ch, x, y, size):
    ef = ImageFont.truetype(next(p for p in F.EMOJI_FONTS if __import__("os").path.exists(p)), 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=ef, embedded_color=True)
    im = im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)
    img.paste(im, (int(x - size / 2), int(y - size / 2)), im)


def flag_ball(balls, img, cc, x, y, r, angle=0):
    sh = Image.new("RGBA", (int(2 * r + 60), int(2 * r + 60)), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([30, 40, 2 * r + 30, 2 * r + 36], fill=(0, 0, 0, 110))
    img.paste(sh, (int(x - r - 30 + 14), int(y - r - 30 + 14)), sh)
    spr = balls.sprite(cc, r, angle)
    img.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)


def make(kind, path, seed, codes, title=None, mystery=None, balls=None):
    """kind: games / classic / data / newyear. codes: countries to feature (best first). mystery: (#2, #3) for data."""
    rng = random.Random(seed)
    balls = balls or F.Balls()
    c1, c2 = rng.choice(SCHEMES)
    if kind == "data":
        img = sunburst(c1, c2, W / 2, H * 0.6)
        d = ImageDraw.Draw(img)
        a, b = (mystery or codes[1:3])[:2]
        for x, h, cc, lab in ((W / 2 - 430, 300, a, "2"), (W / 2 + 430, 220, b, "3")):     # podium
            d.rectangle([x - 190, H - h, x + 190, H], fill=(245, 245, 250), outline=OL, width=8)
            big_text(d, (x, H - h / 2), lab, 130, (40, 40, 60), stroke=0)
            flag_ball(balls, img, cc, x, H - h - 150, 140, rng.uniform(-10, 10))
        d.rectangle([W / 2 - 220, H - 420, W / 2 + 220, H], fill=(255, 215, 40), outline=OL, width=8)
        big_text(d, (W / 2, H - 210), "1", 170, (120, 80, 0), stroke=0)
        gx, gy = W / 2, H - 600                                                    # the hidden #1
        for k in range(8, 0, -1):
            rr = 180 + k * 14
            d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=F._mix((255, 255, 200), c1, k / 8))
        d.ellipse([gx - 175, gy - 175, gx + 175, gy + 175], fill=(30, 30, 40), outline=OL, width=10)
        big_text(d, (gx, gy), "?", 300, (255, 220, 50), stroke=14)
        big_text(d, (W / 2, 110), title or rng.choice(["WHO IS #1?", "#1 WILL SHOCK YOU", "GUESS #1!"]), 150, (255, 255, 255))
        emoji(img, rng.choice(["😱", "🤯", "😳"]), W - 190, 190, 210)
    elif kind == "newyear":
        img = sunburst((40, 30, 110), (8, 6, 30), W / 2, H * 0.45, 30)
        d = ImageDraw.Draw(img)
        for _ in range(7):                                                         # fireworks
            fx_, fy_ = rng.uniform(150, W - 150), rng.uniform(120, 560)
            col = rng.choice([(255, 80, 80), (255, 220, 60), (90, 200, 255), (120, 255, 140), (255, 120, 230)])
            for k in range(36):
                a = 2 * math.pi * k / 36
                d.line([(fx_ + 30 * math.cos(a), fy_ + 30 * math.sin(a)), (fx_ + 140 * math.cos(a), fy_ + 140 * math.sin(a))],
                       fill=col, width=7)
        big_text(d, (W / 2, 330), "00:00", 300, (255, 255, 255))
        big_text(d, (W / 2, 120), title or "WHO'S FIRST?", 150, (255, 220, 50))
        for k, cc in enumerate(codes[:4]):
            flag_ball(balls, img, cc, W / 2 + (k - 1.5) * 400, 820, 150, rng.uniform(-12, 12))
        emoji(img, "🎆", 180, 180, 220)
    elif kind == "games" or (kind == "classic" and rng.random() < 0.5):
        img = Image.new("RGB", (W, H))
        left, right = sunburst(c1, c2, W * 0.25, H / 2), sunburst(*rng.choice([s for s in SCHEMES if s != (c1, c2)]), W * 0.75, H / 2)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).polygon([(0, 0), (W * 0.56, 0), (W * 0.44, H), (0, H)], fill=255)
        img = Image.composite(left, right, mask)
        d = ImageDraw.Draw(img)
        d.line([(W * 0.56, 0), (W * 0.44, H)], fill=(255, 255, 255), width=22)
        a, b = codes[0], codes[1]
        flag_ball(balls, img, a, W * 0.23, H * 0.58, 300, rng.uniform(-15, 15))
        flag_ball(balls, img, b, W * 0.77, H * 0.58, 300, rng.uniform(-15, 15))
        bolt = [(W / 2 - 40, H * 0.28), (W / 2 + 70, H * 0.28), (W / 2 + 10, H * 0.5), (W / 2 + 90, H * 0.5),
                (W / 2 - 70, H * 0.86), (W / 2 - 10, H * 0.58), (W / 2 - 90, H * 0.58)]
        d.polygon(bolt, fill=(255, 230, 40), outline=OL, width=8)
        big_text(d, (W / 2, H * 0.57), "VS", 240, (255, 255, 255), stroke=18)
        big_text(d, (W / 2, 115), title or rng.choice(VS_TEXT), 150, (255, 255, 255))
        emoji(img, rng.choice(EMOJI), 150, H - 150, 200)
    else:                                                                          # "find": wall of flags + circle
        img = sunburst(c1, c2)
        d = ImageDraw.Draw(img)
        pick = rng.randrange(min(len(codes), 24))
        spots = []
        for k, cc in enumerate(codes[:24]):
            x = 170 + (k % 8) * 225 + (110 if (k // 8) % 2 else 0)
            y = 400 + (k // 8) * 230
            spots.append((x, y))
            flag_ball(balls, img, cc, x, y, 95, rng.uniform(-20, 20))
        px, py = spots[pick]
        d.ellipse([px - 135, py - 135, px + 135, py + 135], outline=(255, 30, 30), width=18)
        ax, ay = px + (260 if px < W / 2 else -260), py - 230                    # red arrow pointing at it
        d.line([(ax, ay), (px + (110 if px < W / 2 else -110), py - 110)], fill=(255, 30, 30), width=26)
        tip = (px + (100 if px < W / 2 else -100), py - 100)
        d.polygon([tip, (tip[0] + (70 if px < W / 2 else -70), tip[1] - 10), (tip[0] + (10 if px < W / 2 else -10), tip[1] - 70)],
                  fill=(255, 30, 30))
        big_text(d, (W / 2, 130), title or rng.choice(FIND_TEXT), 160, (255, 255, 255))
        emoji(img, rng.choice(EMOJI), W - 160, 150, 190)
    img.convert("RGB").save(path, quality=92)
    return path
