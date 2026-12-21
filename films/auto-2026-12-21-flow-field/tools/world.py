"""Builds the Paper River: geography (signed distance), the current (stream function, Laplace + a Poisson whirlpool),
bank friction, and the boats' trajectories integrated through the same field. Writes data/world.js.
Run with the library's python: $LIB/.venv/bin/python tools/world.py"""
import base64
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, C = 1200, 2600, 4          # world units, cell size
NX, NY = W // C, H // C
SS = 4                           # supersampling for the mask

# ---------------------------------------------------------------- geography
def wig(y, a, f, p):
    return a * np.sin(y * f + p)

def bank_l(y):  # west outer bank x(y)
    k = [(0, -60), (230, -60), (330, 420), (520, 468), (700, 455), (820, 300), (900, 140), (1050, 120),
         (1180, 170), (1400, 175), (1800, 160), (2200, 175), (2600, 170)]
    ys, xs = zip(*k)
    return np.interp(y, ys, xs) + wig(y, 10, 0.011, 1.0)

def bank_r(y):
    k = [(0, 1260), (230, 1260), (330, 780), (520, 732), (700, 748), (820, 900), (900, 1060), (1050, 1085),
         (1180, 1030), (1400, 1020), (1800, 1045), (2200, 1025), (2600, 1030)]
    ys, xs = zip(*k)
    return np.interp(y, ys, xs) + wig(y, 10, 0.013, 2.0)

def island(y):  # central island half-width; tip at y=1190
    k = [(1190, 0), (1215, 55), (1280, 78), (1500, 82), (2000, 75), (2600, 80)]
    ys, xs = zip(*k)
    return np.where(y < 1190, -1, np.interp(y, ys, xs) + wig(y, 6, 0.017, 0.4))

ROCK = (345.0, 1760.0, 52.0)
VORTEX = (858.0, 1790.0, 62.0)

def land_mask(res):
    """1 = land at resolution res (units per sample)"""
    ys = (np.arange(int(H / res)) + 0.5) * res
    xs = (np.arange(int(W / res)) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    yl = Y[:, :1]
    L = (X < bank_l(yl)) | (X > bank_r(yl))
    hw = island(yl)
    L |= (np.abs(X - 600 - wig(yl, 8, 0.009, 0.0)) < hw)
    # round tip: an ellipse cap
    L |= ((X - 600) / 60) ** 2 + ((Y - 1215) / 30) ** 2 < 1
    L |= (X - ROCK[0]) ** 2 + (Y - ROCK[1]) ** 2 < ROCK[2] ** 2
    # two small islets for texture in the lake / sea
    L |= ((X - 980) / 40) ** 2 + ((Y - 120) / 24) ** 2 < 1
    return L

res = C / SS
Lf = land_mask(res)
# signed distance (units): + in water, - on land
dw = ndimage.distance_transform_edt(~Lf) * res
dl = ndimage.distance_transform_edt(Lf) * res
sdf_f = np.where(Lf, -dl, dw)
sdf = sdf_f.reshape(NY, SS, NX, SS).mean(axis=(1, 3))
land = sdf < 0

# label land components to give each its stream-function constant
lab, n = ndimage.label(land)
def comp_at(x, y):
    return lab[int(y / C), int(x / C)]
psi_fix = {comp_at(20, 1500): 0.0, comp_at(1180, 1500): 1.0, comp_at(600, 1800): 0.5, comp_at(ROCK[0], ROCK[1]): 0.25,
           comp_at(980, 120): None}

# ---------------------------------------------------------------- solve
idx = -np.ones((NY, NX), int)
water = ~land
idx[water] = np.arange(water.sum())
N = int(water.sum())

def boundary_value(i, j, kind):
    """value of psi for a Dirichlet neighbour outside the domain or on land"""
    if kind == 'land':
        v = psi_fix.get(lab[i, j])
        return v
    return None

xc = (np.arange(NX) + 0.5) * C
def open_psi(i, j):
    y = (i + 0.5) * C
    x = xc[j]
    if i < 0:  # top sea: linear across the whole width
        return float(np.clip(x / W, 0, 1))
    # bottom: two arms
    xl, xr = bank_l(H), bank_r(H)
    if x < 600:
        return float(np.clip((x - xl) / (600 - 80 - xl), 0, 1) * 0.5)
    return float(0.5 + np.clip((x - 680) / (xr - 680), 0, 1) * 0.5)

def solve(rhs_fn, fixed):
    rows, cols, vals = [], [], []
    b = np.zeros(N)
    islet_links = {}
    for i in range(NY):
        for j in range(NX):
            k = idx[i, j]
            if k < 0:
                continue
            diag = 0.0
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ii, jj = i + di, j + dj
                if jj < 0 or jj >= NX:          # side walls: zero normal flow -> psi const = wall value
                    v = 0.0 if jj < 0 else 1.0
                    if not fixed:
                        v = 0.0
                    diag += 1; b[k] += v
                    continue
                if ii < 0 or ii >= NY:
                    v = open_psi(ii if ii < 0 else NY, j) if fixed else 0.0
                    diag += 1; b[k] += v
                    continue
                kk = idx[ii, jj]
                if kk >= 0:
                    diag += 1; rows.append(k); cols.append(kk); vals.append(-1.0)
                else:
                    v = psi_fix.get(lab[ii, jj]) if fixed else 0.0
                    if v is None:  # free islet: Neumann (no-flux approx) -> skip the neighbour
                        continue
                    diag += 1; b[k] += v
            rows.append(k); cols.append(k); vals.append(diag)
            b[k] += rhs_fn(i, j) * C * C
    A = sparse.csr_matrix((vals, (rows, cols)), shape=(N, N))
    sol = spsolve(A, b)
    out = np.zeros((NY, NX))
    out[water] = sol
    for lb, v in psi_fix.items():
        if v is not None:
            out[lab == lb] = v if fixed else 0.0
    return out

print('solving base flow', N)
psi_b = solve(lambda i, j: 0.0, True)
vx, vy, vr = VORTEX
def omega(i, j):
    x, y = xc[j], (i + 0.5) * C
    return np.exp(-((x - vx) ** 2 + (y - vy) ** 2) / (2 * vr ** 2)) / (2 * np.pi * vr ** 2)
print('solving whirlpool')
psi_v = solve(omega, False)

def vel(psi):
    gy, gx = np.gradient(psi, C)
    return gy, -gx   # u = dpsi/dy, v = -dpsi/dx

ub, vb = vel(psi_b)
uv, vv = vel(psi_v)
# orient: flow must go toward y=0 (north) in the arms
if vb[int(2000 / C), int(345 / C)] > 0:
    ub, vb = -ub, -vb
# whirlpool turns so that its east side helps the flow north (Colombia's lane): v<0 east of centre
j_e = int((vx + vr * 1.3) / C); i_c = int(vy / C)
if vv[i_c, j_e] > 0:
    uv, vv = -uv, -vv
# scale: model speed -> knots. Set so the arms run ~2.2 kn mid-channel.
arm_speed = np.hypot(ub, vb)[int(2200 / C), int(345 / C)]
KN = 2.2 / arm_speed
ub *= KN; vb *= KN
vspeed = np.hypot(uv, vv)
VK = 3.0 / vspeed.max()  # whirlpool at full strength adds up to 3 kn at its edge
uv *= VK; vv *= VK
fric = 1 - 0.7 * np.exp(-np.clip(sdf, 0, None) / 30)
fric[land] = 0
print('narrows max kn', (np.hypot(ub, vb) * fric)[int(400 / C):int(700 / C)].max(),
      'arm kn', (np.hypot(ub, vb) * fric)[int(2200 / C), int(345 / C)])

# ---------------------------------------------------------------- sampling helpers (same as the page)
def samp(a, x, y):
    gx = x / C - 0.5; gy = y / C - 0.5
    j0 = int(np.clip(np.floor(gx), 0, NX - 2)); i0 = int(np.clip(np.floor(gy), 0, NY - 2))
    fx = np.clip(gx - j0, 0, 1); fy = np.clip(gy - i0, 0, 1)
    return (a[i0, j0] * (1 - fx) * (1 - fy) + a[i0, j0 + 1] * fx * (1 - fy) +
            a[i0 + 1, j0] * (1 - fx) * fy + a[i0 + 1, j0 + 1] * fx * fy)

def vstr(t):  # whirlpool strength over film time (same curve in the page)
    up = np.clip((t - 20.6) / 4.0, 0, 1); up = up * up * (3 - 2 * up)
    dn = np.clip((t - 31.0) / 4.0, 0, 1); dn = dn * dn * (3 - 2 * dn)
    return up * (1 - dn)

def relax(t):  # the field relaxes at the end
    r = np.clip((t - 43.8) / 4.5, 0, 1)
    return 1 - 0.85 * r * r * (3 - 2 * r)

def field(x, y, t):
    s = vstr(t)
    f = samp(fric, x, y) * relax(t)
    return np.array([(samp(ub, x, y) + s * samp(uv, x, y)) * f, (samp(vb, x, y) + s * samp(vv, x, y)) * f])

# ---------------------------------------------------------------- boats
FPS = 30
DT = 1 / FPS
UPS_A, UPS_F = 46.0, 21.0   # world units per second per knot (story speed): semis, final

def ups(t):  # same curve in the page (flow clock)
    r = np.clip((t - 30.0) / 1.5, 0, 1)
    return UPS_A + (UPS_F - UPS_A) * r * r * (3 - 2 * r)

def run(x, y, t0, t1, steer, hold_y=None, ups_k=1.0):
    pts = []
    p = np.array([x, y], float)
    t = t0
    while t < t1 + 1e-9:
        pts.append((round(t, 4), float(p[0]), float(p[1])))
        if hold_y is not None and p[1] <= hold_y:
            t += DT; continue
        def f(q, tt):
            return (field(q[0], q[1], tt) + steer(q, tt)) * ups(tt) * ups_k
        k1 = f(p, t); k2 = f(p + DT / 2 * k1, t + DT / 2); k3 = f(p + DT / 2 * k2, t + DT / 2); k4 = f(p + DT * k3, t + DT)
        p = p + DT / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t += DT
    return pts

zero = lambda q, t: np.zeros(2)

def toward_x(xt, k, t_on=-1, t_off=1e9):
    def s(q, t):
        if t < t_on or t > t_off:
            return np.zeros(2)
        return np.array([np.clip((xt - q[0]) * k, -0.9, 0.9), 0.0])
    return s

def into_vortex(k, t_on):
    def s(q, t):
        if t < t_on:
            return np.zeros(2)
        d = np.array([vx - q[0], vy - q[1]])
        r = np.hypot(*d)
        return d / (r + 1e-6) * np.clip((r - 62.0) * k, -2.5, 2.5)
    return s

FINAL_Y = 960
S1, S2, F0, END = 9.4, 20.4, 31.0, 49.6
boats = {}
def stop_before_rock(pts):
    out = []
    for t, x, y in pts:
        if np.hypot(x - ROCK[0], y - ROCK[1]) < ROCK[2] + 26 and out:
            x, y = out[-1][1], out[-1][2]
        out.append((t, x, y))
    return out
boats['Germany'] = stop_before_rock(run(347.0, 2380, S1, END, zero))
boats['Iceland'] = run(235.0, 2380, S1, F0 - DT / 2, toward_x(250, 0.004, S1, S1 + 4), hold_y=1100)
boats['Colombia'] = run(960.0, 2380, S2, F0 - DT / 2, toward_x(945, 0.01, S2, S2 + 1))
boats['Poland'] = run(800.0, 2380, S2, END, into_vortex(0.05, S2 + 2.4))

def final(ix, cx, push):
    i0 = boats['Iceland'][-1]; c0 = boats['Colombia'][-1]
    I = run(i0[1], i0[2], F0, END, toward_x(ix, 0.006, F0, 60))
    st = toward_x(cx, 0.012, F0, 60)
    Cc = run(c0[1], c0[2], F0, END, lambda q, t: st(q, t) + np.array([0, -push * (1 - relax(t)) * 0 - push]))
    over = next((a[0] for a, b in zip(I, Cc) if b[2] < a[2] - 10), None)
    fin = next((b[0] for b in Cc if b[2] <= 330), None)
    fin_i = next((a[0] for a in I if a[2] <= 330), None)
    return I, Cc, over, fin, fin_i

best = None
for upf in (24.0, 28.0, 32.0, 36.0):
    UPS_F = upf
    for push in (0.0, 0.3, 0.6, 0.9):
        for ix in np.arange(476, 560, 4):
            I, Cc, over, fin, fin_i = final(ix, 600, push)
            if over is None or fin is None:
                continue
            if fin_i is not None and fin_i < fin + 0.5:
                continue
            sc = abs(over - 37.4) + abs(fin - 40.4) + 0.3 * push
            if best is None or sc < best[0]:
                best = (sc, ix, over, fin, fin_i, I, Cc, push, upf)
UPS_F = best[8]
print('final tune ix', best[1], 'overtake', best[2], 'col finish', best[3], 'isl finish', best[4], 'push', best[7], 'UPS_F', best[8])
boats['Iceland'] += best[5]; boats['Colombia'] += best[6]
FIN_T = best[3]
for nm in boats:
    print(nm, [(t, round(x), round(y)) for t, x, y in boats[nm][::60]][:20])

# ---------------------------------------------------------------- write
def b64(a, scale):
    q = np.clip(np.round(a * scale), -32767, 32767).astype('<i2')
    return base64.b64encode(q.tobytes()).decode()

data = {'W': W, 'H': H, 'C': C, 'NX': NX, 'NY': NY, 'VORTEX': VORTEX, 'ROCK': ROCK,
        'q': {'uv': 1000, 'sdf': 10},
        'ub': b64(ub, 1000), 'vb': b64(vb, 1000), 'uv': b64(uv, 1000), 'vv': b64(vv, 1000),
        'fric': b64(fric, 10000), 'sdf': b64(sdf, 10),
        'boats': {k: [[round(t, 3), round(x, 1), round(y, 1)] for t, x, y in v] for k, v in boats.items()},
        'times': {'S1': S1, 'S2': S2, 'F0': F0, 'FIN': FIN_T, 'UPS_A': UPS_A, 'UPS_F': UPS_F}}
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
open(os.path.join(HERE, 'data', 'world.js'), 'w').write('export const WORLD = ' + json.dumps(data) + ';\n')
# a quick look
img = np.zeros((NY, NX, 3), np.uint8)
spd = np.hypot(ub, vb) * fric
img[..., 0] = np.clip(spd / 5 * 255, 0, 255)
img[..., 2] = np.where(land, 120, 0)
im = Image.fromarray(img)
d = ImageDraw.Draw(im)
cols = {'Germany': (255, 255, 0), 'Iceland': (0, 255, 255), 'Colombia': (0, 255, 0), 'Poland': (255, 255, 255)}
for k, v in boats.items():
    d.line([(x / C, y / C) for t, x, y in v], fill=cols[k])
im.save(os.path.join(HERE, 'out_world.png'))
print('ok')
