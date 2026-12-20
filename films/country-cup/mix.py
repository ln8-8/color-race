"""Score, foley and voice for COUNTRY CUP -> out/mix.wav (48 kHz stereo).
Everything is synthesized from the picture's own events (events.json, exported by core/render/events.mjs):
128 BPM, one chord per bar (D major I-V-vi-IV), a flavour per round, foley on every event, the host voice ducking the music."""
import json, os, sys
import numpy as np, soundfile as sf, soxr

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
ev = json.load(open(os.path.join(HERE, 'events.json')))
DUR, EVS = ev['dur'], ev['ev']
BPM = 128; B = 60 / BPM; BAR = 4 * B
at = lambda bar, beat=0: (bar - 1) * BAR + beat * B
N = int((DUR + 1.5) * SR)
mus = np.zeros((N, 2)); fol = np.zeros((N, 2)); voc = np.zeros((N, 2))
rng = np.random.default_rng(7)

def add(buf, x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    x = x[: N - i] * g
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(x), 0] += x * l * 1.414; buf[i:i + len(x), 1] += x * r * 1.414

from scipy.signal import lfilter


class A(np.ndarray):
    """A sound buffer: + pads the shorter one with silence, so sounds of different lengths layer."""
    def __add__(self, o):
        if isinstance(o, np.ndarray) and o.ndim == 1 and len(o) != len(self):
            n = max(len(self), len(o)); a = np.zeros(n); a[:len(self)] = self; b = np.zeros(n); b[:len(o)] = o
            return (a + b).view(A)
        return np.ndarray.__add__(self, o)
    __radd__ = __add__


def tt(d): return np.arange(int(d * SR)) / SR
def env(d, a=0.005, dec=6.0): t = tt(d); return np.minimum(1, t / a) * np.exp(-t * dec)
def sine(f, d, dec=6): t = tt(d); return (np.sin(2 * np.pi * f * t) * env(d, dec=dec)).view(A)
def square(f, d, dec=6): t = tt(d); return (np.sign(np.sin(2 * np.pi * f * t)) * 0.5 * env(d, dec=dec)).view(A)
def saw(f, d, dec=6): t = tt(d); return ((2 * ((f * t) % 1) - 1) * 0.5 * env(d, dec=dec)).view(A)
def tri(f, d, dec=1.5): t = tt(d); return ((2 * np.abs(2 * ((f * t) % 1) - 1) - 1) * env(d, a=0.03, dec=dec)).view(A)
def noise(d, dec=20): return (rng.uniform(-1, 1, int(d * SR)) * env(d, a=0.001, dec=dec)).view(A)
def lp(x, k=0.15): return lfilter([k], [1, -(1 - k)], np.asarray(x)).view(A)
def hp(x, k=0.15): return x - lp(x, k)
def bp(x, k1=0.4, k2=0.08): return lp(x, k1) - lp(x, k2)
def midi(n): return 440 * 2 ** ((n - 69) / 12)

KICK = np.sin(2 * np.pi * np.cumsum(np.geomspace(160, 45, int(0.28 * SR))) / SR) * env(0.28, dec=11)
KICK = np.tanh(KICK * 1.6)
KICK = KICK.view(A)
SNARE = bp(noise(0.22, 18), 0.5, 0.08) * 1.6 + sine(190, 0.12, 25) * 0.4
CLAP = sum(np.pad(bp(noise(0.03, 60), 0.6, 0.1), (int(k * 0.011 * SR), 0)).view(A) for k in range(3))
CLAP = np.concatenate([CLAP, bp(noise(0.2, 16), 0.6, 0.1)])[: int(0.25 * SR)].view(A)
HAT = hp(noise(0.05, 70), 0.35)

# ---- arrangement: mode per bar
PLAN = {1: 'open', 2: 'open', 3: 'jingle', 4: 'jingle'}
for b in range(5, 9): PLAN[b] = 'funk'
PLAN[9] = 'jingle'
for b in range(10, 14): PLAN[b] = 'heavy'
PLAN[14] = 'jingle'; PLAN[15] = 'jingle'
for b in range(16, 20): PLAN[b] = 'electro'
PLAN[20] = 'silence'
for b in (21, 22, 23, 24): PLAN[b] = 'finale'
PROG = [62, 69, 71, 67]          # D A Bm G (roots, MIDI), one chord per bar
QUAL = [0, 0, 1, 0]               # 1 = minor
for bar in range(1, 25):
    mode = PLAN[bar]; t0 = at(bar)
    if mode == 'silence': continue
    key = 2 if bar >= 16 else 0
    root = PROG[(bar - 1) % 4] + key; third = 3 if QUAL[(bar - 1) % 4] else 4
    chord = [root, root + third, root + 7]
    big = mode == 'finale'
    # drums
    for b in range(4):
        tb = t0 + b * B
        if mode in ('funk', 'heavy', 'electro', 'finale') or (mode == 'open' and bar == 2):
            if mode in ('electro', 'finale') or b in (0, 2) or (mode == 'funk' and b == 3):
                add(mus, KICK, tb, 0.9)
            if b in (1, 3): add(mus, CLAP if mode in ('electro', 'finale') else SNARE, tb, 0.55, 0.1)
            for h in range(2 if mode != 'electro' else 4):
                add(mus, HAT, tb + h * B / (2 if mode != 'electro' else 4), 0.22 if h % 2 else 0.14, 0.35)
        elif mode == 'jingle':
            if b == 0: add(mus, KICK, tb, 0.9)
            for r in range(4): add(mus, SNARE, tb + r * B / 4, 0.12 + 0.08 * b + 0.03 * r)
    # pad (triangle, quiet), bass, lead per flavour
    for n in chord: add(mus, tri(midi(n), BAR, 1.0) * 0.07 * (1.4 if big else 1), t0, 1, (n % 3 - 1) * 0.3)
    bassn = midi(root - 24)
    if mode == 'funk':
        for b, l in [(0, .4), (0.75, .2), (1.5, .3), (2, .4), (2.75, .2), (3.5, .25)]:
            x = saw(bassn * (2 if b in (0.75, 2.75) else 1), l, 7); add(mus, x + 0.5 * sine(bassn * 2, l, 7), t0 + b * B, 0.32)
    elif mode == 'heavy':
        for b in range(4):
            add(mus, saw(bassn, B * 0.9, 4), t0 + b * B, 0.3)
            if b in (0, 2):
                st = sum(saw(midi(n) * (1 + d), 0.3, 9) for n in chord for d in (-0.004, 0.004))
                add(mus, st * 0.12, t0 + b * B, 1, 0.0)
    elif mode in ('electro', 'finale'):
        for e in range(8): add(mus, square(bassn * (1 if e % 2 == 0 else 2), B / 2, 8) * 0.5 + sine(bassn, B / 2, 6) * 0.4, t0 + e * B / 2, 0.3)
        arp = chord + [chord[0] + 12]
        for e in range(16 if mode == 'electro' else 8):
            n = arp[e % 4] + 12
            add(mus, square(midi(n), B / 4 * 0.9 if mode == 'electro' else B / 2, 12), t0 + e * B / (4 if mode == 'electro' else 2), 0.08, 0.4 * ((e % 2) * 2 - 1))
        if big:
            mel = [chord[2] + 12, chord[1] + 12, chord[0] + 12, chord[1] + 12]
            for b, n in enumerate(mel): add(mus, square(midi(n), B * 0.9, 3) * 0.6 + sine(midi(n) * 2, B * 0.9, 4) * 0.3, t0 + b * B, 0.12)
    elif mode == 'open':
        for b in range(4): add(mus, sine(midi(chord[b % 3] + 24), 0.5, 5), t0 + b * B, 0.12, 0.3)   # music-box bell
    elif mode == 'jingle':
        for k in range(4):                                       # rising brass
            n = chord[k % 3] + 12 + (k // 3) * 12
            add(mus, sum(saw(midi(n) * (1 + d), B * 0.8, 5) for d in (-0.005, 0.005)) * 0.13, t0 + k * B, 1)

# ---- foley from the picture's events
def boing(f, d=0.3): t = tt(d); return (np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t * 18)) * (1 + 0.04 * np.sin(t * 60))) / SR) * env(d, dec=10)).view(A)
SFX = {
    'pop':     lambda e: sine(e.get('f', 880), 0.12, 30) + sine(e.get('f', 880) * 2, 0.06, 50) * 0.3,
    'drop':    lambda e: sine(e.get('f', 660), 0.15, 20) * 0.7 + boing(160, 0.3) * 0.6,
    'boing':   lambda e: boing(e.get('f', 500), 0.25) * 0.5,
    'stamp':   lambda e: np.tanh(sine(70, 0.25, 14) * 2) * 0.8 + bp(noise(0.12, 30)) * 0.6,
    'whoosh':  lambda e: bp(noise(0.45, 4), 0.25, 0.05) * np.sin(np.linspace(0, np.pi, int(0.45 * SR))) * 1.4,
    'rope':    lambda e: bp(noise(0.14, 25), 0.3, 0.06) * 0.8,
    'thud':    lambda e: np.tanh(sine(55, 0.3, 10) * 3) * 0.9,
    'buzzer':  lambda e: lp(square(110, 0.45, 2), 0.3) * 0.7,
    'creak':   lambda e: lp(saw(e.get('f', 220), 0.2, 9), 0.2) * 0.8,
    'splat':   lambda e: lp(noise(0.3, 9), 0.2) * 1.2 + sine(80, 0.2, 15) * 0.6,
    'ding':    lambda e: sine(e.get('f', 1046), 0.6, 4) * 0.5 + sine(e.get('f', 1046) * 2.76, 0.3, 8) * 0.15,
    'kick':    lambda e: np.tanh(sine(90, 0.12, 25) * 2) * 0.7 + bp(noise(0.04, 60)) * 0.3,
    'swish':   lambda e: hp(noise(0.25, 10), 0.25) * 0.6,
    'clang':   lambda e: sum(sine(f, 0.9, 3.5) * a for f, a in [(523, .5), (1376, .35), (2210, .25), (3170, .15)]) * 0.8,
    'crash':   lambda e: hp(noise(1.6, 2.2), 0.3) * 0.5,
    'shutter': lambda e: np.concatenate([hp(noise(0.02, 80), 0.4), np.zeros(int(0.05 * SR)), hp(noise(0.03, 60), 0.4)]) * 0.9,
    'jingle':  lambda e: np.zeros(10),
}
for e in EVS:
    f = SFX.get(e['type'])
    if f: add(fol, f(e), e['t'], 0.55, ((hash(e['type']) % 7) - 3) * 0.08)

# ---- crowd bed (band-passed noise swells), louder in the final
crowd = bp(rng.uniform(-1, 1, N), 0.12, 0.02) * 0.10
lvl = np.ones(N) * 0.6; lvl[int(at(16) * SR):] = 1.0; lvl[int(at(20) * SR):int(at(21) * SR)] = 0.15; lvl[int(at(21) * SR):int(at(22) * SR)] = 2.2
for c in (0, 1): fol[:, c] += crowd * lvl

# ---- voice: compress, place, duck the music under it
lines = {l['id']: l for l in json.load(open(os.path.join(HERE, 'voices', 'lines.json')))}
duck = np.zeros(N)
for e in EVS:
    if e['type'] != 'voice': continue
    x, sr = sf.read(os.path.join(HERE, 'voices', e['id'] + '.wav'))
    if x.ndim > 1: x = x.mean(1)
    x = soxr.resample(x, sr, SR)
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 2.2) * 0.9          # soft compression
    add(voc, x, e['t'], 0.9)
    i0, i1 = int(e['t'] * SR), min(N, int(e['t'] * SR) + len(x))
    duck[max(0, i0 - int(0.05 * SR)):i1 + int(0.15 * SR)] = 1
k = np.ones(int(0.08 * SR)) / int(0.08 * SR)
duck = np.convolve(duck, k, 'same')
mus *= (1 - 0.6 * duck)[:, None]

# ---- master: fade the last half bar, soft clip
mix = mus * 0.9 + fol * 0.8 + voc * 1.25
fade = np.ones(N); i0 = int((DUR - 0.9) * SR); fade[i0:] = np.clip(1 - (np.arange(N - i0) / (0.9 * SR)), 0, 1)
mix *= fade[:, None]
mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.3) * 0.89
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix[: int(DUR * SR)], SR, subtype='PCM_24')
print('mix ok', round(DUR, 2), 's')
