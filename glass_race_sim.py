"""The marble race, physics only: spheres in a wooden U-shaped run with pegs and spinners. No winner is chosen: it comes out of the physics.
  python glass_race_sim.py SEED glass_race.json      python glass_race_sim.py scan 40"""
import json
import math
import sys

import numpy as np

FPS, SUB = 30, 10
RAD, RW = .30, 1.12                                                  # a marble, the run (inside)
G, ROLL = 17.0, 5 / 7
CC = ["PH", "MA", "US", "IN", "BR", "JP", "DE", "MX"]
START, FINISH, END = 3.2, 92.0, 97.5                                # metres along the run
# posts in the run: (s, sideways); spinners: (s, turns per second, arm)
PEGS = [(23, -.45), (25.5, .45), (54, .45), (56.5, -.45), (78, 0)]
SPIN = [(39.0, 1.0, .5), (67.0, -1.2, .5)]
PEG_R, ARM_R = .075, .06


def raw(u):
    """The middle line of the run, u = 0..1: it swings from side to side on its way down."""
    y = -84 * u
    x = 4.2 * math.sin(u * 2 * math.pi * 2.6) * min(1, u * 9) * min(1, (1 - u) * 7) + 1.3 * math.sin(u * 2 * math.pi * 5.3 + 1) * min(1, u * 9) * min(1, (1 - u) * 7)
    z = 24.2 - 21.6 * u - 1.1 * math.sin(min(1, u * 14) * math.pi / 2)
    if u > .955:
        z += (u - .955) ** 2 * 330
    return x, y, z


_p = np.array([raw(k / 6000) for k in range(6001)])
_s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))])
LEN = _s[-1]
DS = .05
_g = np.arange(0, LEN, DS)
P = np.stack([np.interp(_g, _s, _p[:, k]) for k in range(3)], 1)
T = np.gradient(P, DS, axis=0)
T /= np.linalg.norm(T, axis=1)[:, None]
N = np.cross(T, (0, 0, 1))
N /= np.linalg.norm(N, axis=1)[:, None]
U = np.cross(N, T)


def at(s):
    q = min(len(P) - 2, max(0, s / DS))
    k = int(q)
    f = q - k
    return tuple(a[k] * (1 - f) + a[k + 1] * f for a in (P, T, N, U))


def spin_angle(j, t):
    return 2 * math.pi * SPIN[j][1] * t


def run(seed, secs=30):
    rng = np.random.default_rng(seed)
    n = len(CC)
    order = rng.permutation(n)
    s = np.zeros(n)
    x, v, w = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros((n, 3))
    rot = np.tile(np.array([1., 0, 0, 0]), (n, 1))
    for k, i in enumerate(order):
        s[i] = START - .66 * (k // 2) - .02 * (k % 2)
        p, _, nn, u = at(s[i])
        x[i] = p + u * (RW - math.sqrt((RW - RAD) ** 2 - .34 ** 2)) + nn * (.34 if k % 2 else -.34) + rng.normal(0, .004, 3)
    for i in range(n):                                              # flags start upright, a little turned
        a = rng.uniform(-.5, .5)
        rot[i] = (math.cos(a / 2), 0, 0, math.sin(a / 2))
    dt = 1 / FPS / SUB
    out, hits, done, t = [], [], {}, 0.0
    mu = rng.uniform(.998, 1.002, n)
    go = 1.7                                                        # the gate opens
    while t < secs:
        out.append((s.copy(), x.copy(), rot.copy()))
        for _ in range(SUB):
            t += dt
            a = np.tile(np.array([0, 0, -G * ROLL]), (n, 1))
            v += a * dt
            sp = np.linalg.norm(v, axis=1)
            v *= (1 - dt * (.045 * sp * mu + .02))[:, None]
            x += v * dt
            for i in range(n):
                for _ in range(2):
                    p, tt, nn, u = at(s[i])
                    s[i] += float(np.dot(x[i] - p, tt))
                p, tt, nn, u = at(s[i])
                if s[i] > FINISH and i not in done:
                    done[i] = t
                if s[i] > FINISH + .6:
                    v[i] *= 1 - 1.5 * dt
                if t < go and s[i] > START:
                    x[i] -= tt * (s[i] - START)
                    v[i] -= tt * max(0, np.dot(v[i], tt))
                if s[i] > END:
                    x[i] -= tt * (s[i] - END)
                    v[i] -= tt * 1.25 * max(0, np.dot(v[i], tt))
                q = x[i] - (p + u * RW)
                b, h = float(np.dot(q, nn)), float(np.dot(q, u))
                m = nn * b + (u * h if h < 0 else 0)                # round at the bottom, straight walls above
                d = float(np.linalg.norm(m))
                if d > RW - RAD:
                    e = m / d
                    x[i] -= e * (d - (RW - RAD))
                    c = float(np.dot(v[i], e))
                    if c > 0:
                        v[i] -= e * c * (1.25 if c > .8 else 1)
                        if c > 1.3:
                            hits.append((t, .4 * min(1, c / 4), i))
                    # rolling: turn speed from speed and contact normal
                    w[i] = np.cross(-e, v[i]) / RAD
                posts = [(ps, px, 0) for ps, px in PEGS if abs(ps - s[i]) < 1.2]
                for ps, px, _k in posts:
                    p2, t2, n2, _u = at(ps)
                    c = p2 + n2 * px
                    q = x[i] - c
                    q = q - np.array([0, 0, q[2]])
                    d = float(np.linalg.norm(q))
                    if d < RAD + PEG_R:
                        e = q / d
                        x[i] += e * (RAD + PEG_R - d)
                        c = float(np.dot(v[i], e))
                        if c < 0:
                            v[i] -= 1.45 * c * e
                            v[i] += np.cross(e, (0, 0, 1)) * rng.normal(0, .12)
                            if c < -.6:
                                hits.append((t, min(1, -c / 3), i))
                for j, (ps, rps, arm) in enumerate(SPIN):
                    if abs(ps - s[i]) > 1.4:
                        continue
                    p2, t2, n2, u2 = at(ps)
                    an = spin_angle(j, t)
                    dr = t2 * math.cos(an) + n2 * math.sin(an)
                    q = x[i] - p2
                    k = max(-arm, min(arm, float(np.dot(q, dr))))
                    c = p2 + dr * k
                    q = x[i] - c
                    q = q - u2 * np.dot(q, u2)
                    d = float(np.linalg.norm(q))
                    if d < RAD + ARM_R and d > 1e-6:
                        e = q / d
                        x[i] += e * (RAD + ARM_R - d)
                        va = 2 * math.pi * rps * k * (-t2 * math.sin(an) + n2 * math.cos(an))
                        c = float(np.dot(v[i] - va, e))
                        if c < 0:
                            v[i] -= 1.35 * c * e
                            if c < -.6:
                                hits.append((t, min(1, -c / 3), i))
            for i in range(n):
                for j in range(i + 1, n):
                    q = x[j] - x[i]
                    d = float(np.linalg.norm(q))
                    if d < 2 * RAD:
                        e = q / d
                        o = (2 * RAD - d) / 2
                        x[i] -= e * o
                        x[j] += e * o
                        c = float(np.dot(v[j] - v[i], e))
                        if c < 0:
                            v[i] += e * c * .93
                            v[j] -= e * c * .93
                            if c < -.35:
                                hits.append((t, min(1, -c / 2.5), i))
            for i in range(n):
                a = float(np.linalg.norm(w[i])) * dt
                if a > 1e-9:
                    e = w[i] / np.linalg.norm(w[i])
                    q1 = np.array([math.cos(a / 2), *(e * math.sin(a / 2))])
                    a1, b1, c1, d1 = q1
                    a2, b2, c2, d2 = rot[i]
                    rot[i] = (a1 * a2 - b1 * b2 - c1 * c2 - d1 * d2, a1 * b2 + b1 * a2 + c1 * d2 - d1 * c2, a1 * c2 - b1 * d2 + c1 * a2 + d1 * b2, a1 * d2 + b1 * c2 - c1 * b2 + d1 * a2)
                    rot[i] /= np.linalg.norm(rot[i])
        if len(done) >= 3 and t > sorted(done.values())[0] + 4.6:
            break
    return out, hits, done, t


def story(out, done):
    """Who leads when (only changes that last)."""
    lead, last = [], None
    for f, (s, *_r) in enumerate(out):
        k = int(np.argmax(s))
        if k != last and all(int(np.argmax(out[min(len(out) - 1, f + j)][0])) == k for j in (3, 6, 10)):
            lead.append((round(f / FPS, 2), CC[k]))
            last = k
    return lead


def far(s):
    """Like at(s), also beyond the end of the run."""
    p, t, n, u = at(s)
    return p + t * max(0, s - LEN), t, n, u


def camera(S, X):
    """Every frame: where the camera is, what it looks at. It drives in front of the leaders and looks back. S, X = frames x marbles."""
    g = np.exp(-np.linspace(-2.2, 2.2, 33) ** 2 / 1.4)
    sm = lambda a: np.convolve(np.pad(a, 16, "edge"), g / g.sum(), "valid")        # noqa: E731
    lead, see = [], []
    for s, x in zip(S, X):
        o = np.argsort(-s)[:4]
        w = np.array([.50, .27, .14, .09]) * np.clip(1 - (s[o[0]] - s[o] - 3) / 4, 0, 1)     # those far behind do not count
        w /= w.sum()
        lead.append(min(float((s[o] * w).sum()), 96.2))
        see.append((x[o] * w[:, None]).sum(0))
    lead, see = sm(np.array(lead)), np.array(see)
    see = np.stack([sm(see[:, k]) for k in range(3)], 1)
    pos = np.array([far(q + 7.6)[0] + np.array([0, 0, 5.7]) for q in lead])
    pos[:, 0] = .45 * pos[:, 0] + .55 * see[:, 0]
    return np.stack([sm(pos[:, k]) for k in range(3)], 1), see + np.array([0, 0, .55])


def project(pos, see, lens, x, w=1080, h=1920):
    """Where a point lands in the picture (sensor 36 mm high)."""
    d = see - pos
    d = d / np.linalg.norm(d)
    r = np.cross(d, (0, 0, 1))
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    q = x - pos
    z = float(np.dot(q, d))
    k = lens / 36 * h / max(z, .1)
    return w / 2 + float(np.dot(q, r)) * k, h / 2 - float(np.dot(q, u)) * k, k


LENS = 40


def main():
    if sys.argv[1] == "scan":
        import multiprocessing as mp
        with mp.Pool(4) as p:
            for r in p.imap_unordered(one, range(int(sys.argv[2]))):
                print(*r, flush=True)
        return
    out, hits, done, t = run(int(sys.argv[1]))
    rank = sorted(done, key=done.get)
    json.dump({"fps": FPS, "cc": CC, "s": [[round(float(a), 3) for a in q[0]] for q in out], "x": [[[round(float(b), 4) for b in a] for a in q[1]] for q in out],
               "q": [[[round(float(b), 4) for b in a] for a in q[2]] for q in out], "hits": [(round(a, 3), round(b, 2), c) for a, b, c in hits],
               "done": {CC[k]: round(done[k], 3) for k in rank}, "lead": story(out, done)}, open(sys.argv[2], "w"), separators=(",", ":"))
    print(len(out), "frames", {CC[k]: round(done[k], 2) for k in rank}, story(out, done))


def one(seed):
    out, hits, done, t = run(seed)
    d = sorted(done.values())
    return seed, len(out), len(done), "win", CC[min(done, key=done.get)] if done else None, round(d[0], 2) if d else None, "gap", round(d[1] - d[0], 2) if len(d) > 1 else None, len(story(out, done)), len(hits), story(out, done)[-5:]


if __name__ == "__main__":
    main()
