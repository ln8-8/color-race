"""Adds words and sound to the plush 3D test picture.  python plush_finish.py picture.mp4 VOICE_DIR out.mp4"""
import os
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import skia

import escape as X
import escape_make as M
import stats_reel as R

src, voice, out = sys.argv[1:4]
W, H, FPS, OPEN, SAD = 1080, 1920, 24, .95, 1.95
hop = np.pi / 7.2
show = SimpleNamespace(run=0, name="santa", say=[(SAD + .12, "sock")], hush=[(SAD - .25, SAD + .2)],
                       ev=[(hop, "thud", 0), (2 * hop, "thud", 0)] + [(.5 + .068 * k, "tick", k) for k in range(6)] + [(OPEN, "win", 0), (OPEN, "whoosh", 0), (OPEN + .5, "thud", 2), (2.85, "fail", 0)])
R.sound(show, voice, out + ".wav")
r = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", src, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
w = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", out + ".wav", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                      "-af", M.loud(out + ".wav"), "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
n = 0
while len(b := r.stdout.read(W * H * 4)) == W * H * 4:
    a, t = np.frombuffer(b, np.uint8).reshape(H, W, 4).copy(), n / FPS
    c = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a).getCanvas()
    if t > OPEN + .3:
        X.text(c, 540, 400, "ONE SOCK", 170 * R.pop(t, OPEN + .3), max_w=960)
    if t > 2.75:
        c.save()
        c.translate(540, 1690)
        c.rotate(-4)
        z = R.pop(t, 2.75)
        c.scale(z, z)
        c.drawRoundRect(skia.Rect.MakeXYWH(-270, -115, 540, 230), 60, 60, X.P(0xFFE5303C))
        X.text(c, 0, 0, "-$99", 180)
        c.restore()
    w.stdin.write(a.tobytes())
    n += 1
w.stdin.close()
w.wait()
os.remove(out + ".wav")
print(n, "frames")
