"""Score, foley, river and voice for THE PAPER RIVER CUP -> out/mix.wav (48 kHz stereo).
All synthesized (numpy/scipy) from the picture's own events (events.json from core/render/events.mjs):
the current on screen drives a three-band river noise and a whistle; E minor, low strings, plucks and mallets;
silence before the verdict; low piano and timpani on it."""
import json, os
import numpy as np, soundfile as sf, soxr
from scipy.signal import butter, sosfilt, lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
E = json.load(open(os.path.join(HERE, 'events.json')))
DUR, EV = E['dur'], E['ev']
N = int((DUR + 0.5) * SR)
rng = np.random.default_rng(11)
mus = np.zeros((N, 2)); fol = np.zeros((N, 2)); riv = np.zeros((N, 2)); voc = np.zeros((N, 2))
T = np.arange(N) / SR

def tt(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lpf(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hpf(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def env(d, a=0.005, dec=4.0): t = tt(d); return np.minimum(1, t / a) * np.exp(-t * dec)
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def add(buf, x, t, g=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= N: return
    if i < 0: x = x[-i:]; i = 0
    x = np.asarray(x[: N - i]) * g
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(x), 0] += x * l * 1.414; buf[i:i + len(x), 1] += x * r * 1.414

# ------------------------------------------------------------ instruments
def pluck(f, d=1.6, bright=0.5, dec=0.996):
    P = max(2, int(SR / f))
    x = np.zeros(int(d * SR)); x[:P] = lpf(rng.uniform(-1, 1, P), 1000 + 6000 * bright, 1)
    a = np.zeros(P + 2); a[0] = 1; a[P] = -dec / 2; a[P + 1] = -dec / 2
    y = lfilter([1], a, x)
    return y / (np.abs(y).max() + 1e-9) * env(d, 0.002, 1.2)

def harp(f, d=2.2): return pluck(f, d, 0.35, 0.998) * 0.8 + np.sin(2 * np.pi * f * tt(d)) * env(d, 0.004, 2.0) * 0.25

def mallet(f, d=2.0):
    t = tt(d); trem = 1 + 0.25 * np.sin(2 * np.pi * 5.5 * t)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 6)) * env(d, 0.002, 1.6) * trem

def strings(notes, d, a=0.8, rel=1.0, bright=1800):
    t = tt(d); y = np.zeros(len(t))
    for n in notes:
        f = midi(n)
        for det in (-0.12, 0.0, 0.11):
            ph = rng.uniform(0, 1)
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t + ph * 6)
            y += 2 * ((f * 2 ** (det / 12) * vib * t + ph) % 1) - 1
    y = lpf(y, bright, 2)
    e = np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / rel))
    return y * e / (len(notes) * 3)

def piano(f, d=3.5):
    t = tt(d); y = sum(a * np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (1.2 + 0.9 * k)) for k, a in [(1, 1), (2, .5), (3, .3), (4, .18), (5, .1)])
    return y * np.minimum(1, t / 0.003)

def timpani(f=82.4, d=2.2):
    t = tt(d); fr = f * (1 + 0.05 * np.exp(-t * 20))
    y = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 2.2) + 0.3 * lpf(rng.standard_normal(len(t)), 400) * np.exp(-t * 18)
    return y

def harmonic(f, d):
    t = tt(d); return np.sin(2 * np.pi * f * t + 0.003 * np.sin(2 * np.pi * 5 * t) * 40) * np.minimum(1, t / 1.2) * np.minimum(1, (d - t) / 1.0)

# ------------------------------------------------------------ foley
def nz(d): return rng.standard_normal(int(d * SR))
def pen(d=0.75):
    x = bp(nz(d), 2500, 7000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * tt(d))))
    return x * np.minimum(1, tt(d) / 0.03) * np.minimum(1, (d - tt(d)) / 0.1)
def paper(d=0.35): return bp(nz(d), 1200, 6000) * env(d, 0.01, 9) * (0.6 + 0.4 * rng.uniform(0, 1, int(d * SR)))
def stamp(soft=0):
    d = 0.4; t = tt(d)
    body = np.sin(2 * np.pi * np.cumsum(140 * np.exp(-t * 8) + 60) / SR) * np.exp(-t * 14)
    return body * (0.6 if soft else 1) + bp(nz(d), 800, 5000) * np.exp(-t * 40) * 0.5
def drop():
    d = 0.3; t = tt(d); f = 1400 * np.exp(-t * 18) + 500
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.002, 14) * 0.6 + bp(nz(d), 2000, 8000) * np.exp(-t * 50) * 0.3
def whoosh(d=1.4):
    t = tt(d); x = nz(d); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    lo = bp(x, 200, 900) ; hi = bp(x, 900, 3500)
    s = t / d
    return (lo * (1 - s) + hi * s) * e
def boom():
    d = 1.6; t = tt(d)
    return lpf(np.sin(2 * np.pi * np.cumsum(55 + 30 * np.exp(-t * 6)) / SR) * np.exp(-t * 2.5) + 0.5 * lpf(nz(d), 200) * np.exp(-t * 4), 300)
def gurgle(d=1.6):
    y = np.zeros(int(d * SR))
    for k in range(14):
        t0 = rng.uniform(0, d - 0.12); dd = rng.uniform(0.04, 0.1); f0 = rng.uniform(300, 900)
        t = tt(dd); b = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 2.5 * t / dd)) / SR) * np.sin(np.pi * t / dd)
        i = int(t0 * SR); y[i:i + len(b)] += b * rng.uniform(0.3, 1)
    return y + lpf(nz(d), 300) * 0.3 * np.sin(np.pi * tt(d) / d)

# ------------------------------------------------------------ the river (driven by the current on screen)
W_ = [e for e in EV if e['type'] == 'w']
tw = np.array([e['t'] for e in W_]); mean = np.array([e['mean'] for e in W_]); mx = np.array([e['max'] for e in W_])
pan = np.array([e['pan'] for e in W_]); vort = np.array([e['vort'] for e in W_])
def curve(a): return np.interp(T, tw, a)
cm, cx, cp, cv = curve(mean), curve(mx), curve(pan), curve(vort)
gust = 1 + 0.18 * np.sin(2 * np.pi * 0.23 * T) + 0.1 * np.sin(2 * np.pi * 0.61 * T + 1)
x = rng.standard_normal(N)
body = bp(x, 90, 420) * (0.5 * cm / 3) * gust
mid = bp(rng.standard_normal(N), 400, 1600) * (0.35 * (cm / 3) ** 1.5) * gust
air = bp(rng.standard_normal(N), 1800, 6500) * (0.12 * (cm / 3) ** 2) * gust
# whistle: pitch follows the strongest value (~400 Hz + 24 Hz per m/s)
f_wh = 400 + 24 * cx * 0.514
wh = bp(rng.standard_normal(N), 1, 2, 1) * 0  # placeholder for shape
ph = 2 * np.pi * np.cumsum(f_wh * (1 + 0.004 * np.sin(2 * np.pi * 3.1 * T))) / SR
wh = np.sin(ph) * 0.035 * np.clip((cx - 3.2) / 2.0, 0, 1)
swirl = bp(rng.standard_normal(N), 150, 700) * 0.25 * cv * (1 + 0.5 * np.sin(2 * np.pi * 0.9 * T))
rv = body + mid + air + wh + swirl
pl = np.clip(cp * 0.5, -0.6, 0.6)
riv[:, 0] = rv * np.cos((pl + 1) * np.pi / 4) * 1.414
riv[:, 1] = rv * np.sin((pl + 1) * np.pi / 4) * 1.414

# ------------------------------------------------------------ events
evt = {}
for e in EV:
    evt.setdefault(e['type'], []).append(e)
def times(k): return [e['t'] for e in evt.get(k, [])]
FIN = times('finish')[0]
OVT = times('overtake')[0]
SIL0, SIL1 = 38.9, FIN  # the breath before the verdict

# score -------------------------------------------------------
# hook: harmonic B5 over a low E drone
add(mus, harmonic(midi(83), 4.6) * 0.18, 0.0, pan=0.2)
add(mus, strings([40, 52], 4.8, a=1.0, rel=1.0, bright=700) * 0.9, 0.0)
add(mus, pluck(midi(64), 2.0) * 0.4, 0.05)
# bracket: low strings swell Em - C
add(mus, strings([40, 52, 55, 59], 2.6, a=1.2, rel=0.6) * 0.9, 4.2)
add(mus, strings([36, 48, 55, 60], 2.6, a=0.6, rel=0.9) * 0.9, 6.6)
# races: 100 bpm pulse, pizzicato ostinato, chord pads
B = 0.6
def race(t0, t1, prog, ost, gain=1.0, dbl=False):
    n = int((t1 - t0) / B)
    for k in range(n):
        tb = t0 + k * B
        if SIL0 <= tb < SIL1 + 0.05: continue
        add(mus, pluck(midi(ost[k % len(ost)]), 0.8, 0.45) * 0.32 * gain, tb, pan=-0.25)
        if dbl and k % 2 == 1:
            add(mus, pluck(midi(ost[(k + 2) % len(ost)] + 12), 0.5, 0.6) * 0.16 * gain, tb + B / 2, pan=0.3)
        if k % 4 == 0:
            add(mus, timpani(midi(40), 0.6) * 0.18 * gain, tb)
    bars = n // 4
    for b in range(bars):
        ch = prog[b % len(prog)]
        tb = t0 + b * 4 * B
        d = min(4 * B + 0.3, max(0.1, SIL0 - tb)) if tb < SIL0 else 4 * B + 0.3
        add(mus, strings(ch, d, a=0.25, rel=0.25, bright=1500) * 0.55 * gain, tb)
Em, C_, D_, B7, Am, G_ = [40, 52, 55, 59], [36, 52, 55, 60], [38, 54, 57, 62], [35, 51, 54, 57], [45, 52, 57, 60], [43, 50, 55, 59]
race(9.4, 20.2, [Em, C_, Am, B7], [52, 59, 55, 59])
race(20.4, 30.4, [Em, C_, D_, B7], [52, 59, 55, 59, 54, 59, 55, 59], 1.1, dbl=True)
race(31.0, 39.0, [Am, C_, D_, B7], [57, 64, 60, 64, 62, 66, 64, 66], 1.2, dbl=True)
# the final's rising line
for k, n in enumerate([64, 66, 67, 69, 71, 72, 74, 76]):
    add(mus, strings([n], 1.2, a=0.2, rel=0.4, bright=3000) * 0.25, 31.6 + k * 0.9)
# harp per printed row / label
for e in evt.get('row', []): add(mus, harp(midi([64, 67, 71, 74, 76, 79, 83][e['i'] % 7])) * 0.22, e['t'], pan=0.3)
for e in evt.get('label', []): add(mus, harp(midi([59, 64, 67, 71][e['i']])) * 0.25, e['t'], pan=-0.2)
# mallet on 'through' and the slingshot
for t in times('through'): [add(mus, mallet(midi(n)) * 0.22, t + i * 0.07) for i, n in enumerate([64, 71, 76])]
for t in times('sling'): add(mus, mallet(midi(79)) * 0.2, t)
# overtake: an upward harp run
for k, n in enumerate([64, 66, 67, 71, 74, 76, 79, 83]): add(mus, harp(midi(n), 1.4) * 0.2, OVT - 0.3 + k * 0.06, pan=0.4)
# the verdict: low piano E + timpani + bowed mallet chord
add(mus, piano(midi(28), 4) * 0.55 + piano(midi(40), 4) * 0.35, FIN)
add(mus, timpani(midi(28), 2.5) * 0.6, FIN)
for n in (64, 67, 71, 78): add(mus, mallet(midi(n), 3.5) * 0.12, FIN + 0.02)
# ending: open E minor add9 chord, harp spread, piano on the end card, fade
add(mus, strings([40, 47, 54, 55, 59, 66], 6.0, a=1.5, rel=2.5, bright=1200) * 0.8, 43.3)
for k, n in enumerate([52, 59, 64, 66, 67, 71, 78]): add(mus, harp(midi(n), 2.4) * 0.18, 44.8 + k * 0.12)
add(mus, piano(midi(52), 3) * 0.25 + piano(midi(59), 3) * 0.18, 45.9)
# the breath: music cut
m = np.ones(N); i0, i1 = int(SIL0 * SR), int(SIL1 * SR)
m[i0:i1] = 0; ramp = int(0.08 * SR); m[i0 - ramp:i0] = np.linspace(1, 0, ramp)
mus *= m[:, None]
fade = np.clip((DUR - T) / 1.2, 0, 1); mus *= fade[:, None]

# foley -------------------------------------------------------
for t in times('pen'): add(fol, pen() * 0.25, t)
for e in evt.get('stamp', []): add(fol, stamp(e.get('soft', 0)) * 0.35, e['t'])
for e in evt.get('drop', []): add(fol, drop() * 0.3, e['t'], pan=[-0.5, -0.2, 0.2, 0.5][e['i']])
for e in evt.get('whoosh', []): add(fol, whoosh(e['d']) * 0.22, e['t'])
for t in times('paper'): add(fol, paper() * 0.25, t)
for e in evt.get('row', []): add(fol, paper(0.12) * 0.12, e['t'])
for t in times('start'): add(fol, stamp(1) * 0.25, t); add(fol, drop() * 0.2, t + 0.1)
for t in times('thump'): add(fol, boom() * 0.6, t, pan=-0.2)
for t in times('gurgle'): add(fol, gurgle() * 0.3, t, pan=-0.3)
for t in times('sling'): add(fol, whoosh(0.9) * 0.3, t - 0.3, pan=0.3)
for t in times('overtake'): add(fol, whoosh(1.0) * 0.28, t - 0.5, pan=0.2)
for t in times('finish'): add(fol, boom() * 0.35, t)
fol *= np.clip((DUR - T) / 1.0, 0, 1)[:, None]

# voice -------------------------------------------------------
def comp(x, thr=0.12, ratio=3.0):
    e = np.abs(x); a = np.exp(-1 / (0.004 * SR)); r = np.exp(-1 / (0.08 * SR))
    env_ = lfilter([1 - r], [1, -r], e)
    g = np.where(env_ > thr, (thr + (env_ - thr) / ratio) / (env_ + 1e-9), 1.0)
    return x * g
vmask = np.zeros(N)
for e in evt.get('voice', []):
    w, sr = sf.read(os.path.join(HERE, 'voices', e['id'] + '.wav'))
    if w.ndim > 1: w = w.mean(1)
    w = soxr.resample(w, sr, SR)
    w = comp(w / (np.abs(w).max() + 1e-9) * 0.6)
    add(voc, w, e['t'])
    i = int(e['t'] * SR); vmask[i:i + len(w)] = 1
# duck: music and river give way under every line (300 Hz - 4 kHz mostly; here broadband with a smooth envelope)
k = int(0.12 * SR); sm = np.convolve(vmask, np.ones(k) / k, 'same')
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
vr = rms(voc[vmask > 0])
mr = rms(mus[(vmask > 0) & (T > 9)])
rr = rms(riv)
print('rms voice %.4f music %.4f river %.4f' % (vr, mr, rr))
# balance: voice ~10 dB over music, ~8 dB over the river while speaking
mus *= (1 - 0.45 * sm)[:, None]
riv_mid = np.stack([bp(riv[:, c], 300, 4000) for c in range(2)], 1)
riv = riv - riv_mid * (0.6 * sm)[:, None]
def db(x): return 20 * np.log10(x + 1e-12)
sp = vmask > 0
mus = np.stack([hpf(mus[:, c], 50, 2) for c in range(2)], 1)
riv = np.stack([hpf(riv[:, c], 70, 2) for c in range(2)], 1)
mus *= 10 ** ((db(rms(voc[sp])) - db(rms(mus[sp])) - 10.5) / 20)
riv *= 10 ** ((db(rms(voc[sp])) - db(rms(riv[sp])) - 8.5) / 20)
fol *= 10 ** ((db(rms(voc[sp])) - db(rms(mus[sp])) - 10.5) / 20) * 1.6
mixd = voc * 1.0 + mus * 1.0 + fol * 1.0 + riv * 1.0
print('voice over music %.1f dB, over river %.1f dB' % (db(rms(voc[sp])) - db(rms(mus[sp])), db(rms(voc[sp])) - db(rms(riv[sp]))))
# low end check
lo = rms(lpf(mixd[:, 0], 60, 4)); print('energy <60 Hz %.1f%%' % (100 * (lo / rms(mixd[:, 0])) ** 2))
pk = np.abs(mixd).max(); mixd *= 10 ** (-5 / 20) / pk
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mixd.astype(np.float32), SR)
print('wrote out/mix.wav', mixd.shape[0] / SR)
