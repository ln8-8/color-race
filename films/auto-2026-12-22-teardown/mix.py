"""Score, foley and voice for THE KNOCKOUT MACHINE -> out/mix.wav (48 kHz stereo). All synthesized from events.json.
Marimba, vibraphone, glockenspiel, round bass, dry kick; D dorian. Rolling noise follows the real ball speeds."""
import json, os
import numpy as np, soundfile as sf, soxr
from scipy.signal import butter, sosfilt, lfilter
H = os.path.dirname(os.path.abspath(__file__)); SR = 48000
E = json.load(open(os.path.join(H, 'events.json'))); D = json.load(open(os.path.join(H, 'data/sim.json'))); DUR, EV = E['dur'], E['ev']
N = int(DUR*SR); T = np.arange(N)/SR; rng = np.random.default_rng(22)
mus, fol, voc = (np.zeros((N, 2)) for _ in range(3))
tt = lambda d: np.arange(int(d*SR))/SR
nz = lambda d: rng.standard_normal(int(d*SR))
bp = lambda x, a, b, o=2: sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
lp = lambda x, f, o=2: sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
hp = lambda x, f, o=2: sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
hz = lambda n: 440*2**((n-69)/12)
def add(buf, x, t, g=1., pan=0.):
    i = int(round(t*SR))
    if i < 0 or i >= N: return
    x = x[:N-i]*g; a = (np.clip(pan, -1, 1)+1)*np.pi/4; buf[i:i+len(x), 0] += x*np.cos(a)*1.414; buf[i:i+len(x), 1] += x*np.sin(a)*1.414
def partials(f, d, ps): t = tt(d); return sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t/tau) for k, a, tau in ps)*np.minimum(1, t/.0015)
marimba = lambda n: partials(hz(n), .9, [(1, 1, .22), (3.93, .3, .05), (9.2, .1, .02)])
glock = lambda n: partials(hz(n), 1.6, [(1, 1, .5), (2.76, .4, .2), (5.4, .2, .08)])
def vibes(n, d=3.): t = tt(d); return partials(hz(n), d, [(1, 1, 1.1), (3.98, .16, .25)])*(1+.22*np.sin(2*np.pi*4.6*t))
def pad(ns, d, a=.6, r=.6): t = tt(d); y = sum(np.sin(2*np.pi*hz(n)*t+k)+.3*np.sin(4*np.pi*hz(n)*t+.4*np.sin(2*np.pi*.7*t)) for k, n in enumerate(ns)); return y/len(ns)*np.minimum(1, t/a)*np.minimum(1, (d-t)/r)
bass = lambda n, d=.45: partials(hz(n), d, [(1, 1, .25), (2, .5, .16), (3, .22, .09)])
def kick(): t = tt(.22); return np.sin(2*np.pi*(52*t+9*(1-np.exp(-t*38))))*np.exp(-t*17)
shaker = lambda: hp(nz(.05), 6000)*np.exp(-tt(.05)*90)
# foley
def clack(p=1., hard=1.): d = .12; t = tt(d); return bp(nz(d), 1500, 7000)*np.exp(-t*280)*.7*hard+sum(a*np.sin(2*np.pi*f*p*t+k)*np.exp(-t/u) for k, (f, a, u) in enumerate([(2350, .5, .013), (4100, .3, .008), (760, .45, .02), (240, .4, .024)]))
def ring(f=1900, d=1.8): t = tt(d); return sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t/u) for k, a, u in [(1, 1, .5), (1.52, .5, .35), (2.63, .4, .2), (4.1, .2, .1)])*np.minimum(1, t/.001)
def thud(f=80): d = .4; t = tt(d); return np.sin(2*np.pi*f*t*(1-.25*t))*np.exp(-t*13)+lp(nz(d), 350)*np.exp(-t*40)*.8
def swoosh(d=.9, a=350, b=3200): t = tt(d)/d; x = nz(d); return (bp(x, a, a*3)*(1-t)+bp(x, b/2.5, b)*t)*np.sin(np.pi*t)**2
def slide(): d = .28; t = tt(d); return bp(nz(d), 900, 3800)*np.sin(np.pi*t/d)*.8+np.pad(clack(.7), (0, 0))[:1].sum()*0
tick = lambda: bp(nz(.03), 3000, 9000)*np.exp(-tt(.03)*260)
def pen(): d = .5; t = tt(d); return bp(nz(d), 4000, 9000)*np.sin(np.pi*t/d)**.6*(.7+.3*np.sin(2*np.pi*23*t))
ev = {}
for e in EV: ev.setdefault(e['type'], []).append(e)
t1 = lambda k, i=0: ev[k][i]['t']
LAND, WIN, DOWN, UP, REL = D['land'], D['tw'], D['T']['down'], D['T']['up'], D['T']['rel']
# ---- music
for e in ev['load']: add(mus, glock([74, 76, 77, 79, 81, 83, 84, 86][e['i']]), e['t'], .2, e['pan'])
add(mus, pad([50, 57, 64], 4.6), 0, .16)
def groove(a, b, bpm, prog, lvl=1., dense=False, drums=True):
    s = 60/bpm/2; k = 0
    while a+k*s < b-.02:
        t = a+k*s; ch = prog[(k//8) % len(prog)]; r = ch[0]; pat = [0, 2, 1, 3, 2, 1, 3, 2]
        add(mus, marimba(ch[pat[k % 8]]+12), t, .3*lvl*(1.15 if k % 4 == 0 else .85), -.3+.2*(k % 3))
        if dense and k % 2: add(mus, marimba(ch[(k*3) % 4]+24), t+s/2, .13*lvl, .4)
        if k % 4 == 0 or (dense and k % 8 == 6): add(mus, bass(r-12), t, .42*lvl)
        if drums and k % 4 == 0: add(mus, kick(), t, .42*lvl)
        if drums and k % 2: add(mus, shaker(), t, .1*lvl, .3)
        k += 1
Dm, F, G, Am, Bb = [50, 57, 60, 65], [53, 57, 60, 64], [55, 59, 62, 65], [57, 60, 64, 67], [50, 55, 59, 64]
groove(4.44, UP-.45, 108, [Dm, G, Dm, F], .7, drums=False)
for k, n in enumerate([62, 69, 74, 77, 81]): add(mus, vibes(n), UP+.3+k*.18, .15, k*.2-.4)      # first music after the near-silence
add(mus, pad([50, 57, 64, 69], 4.4, 1.2, .8), UP+.2, .24)
groove(15.3, 18.6, 108, [Dm, F], .9)
groove(19.6, 28.6, 108, [Dm, G, F, Am], .95, dense=True)
add(mus, pad([57, 60, 64], 1.8, .3, .5), 28.7, .2); groove(30.6, REL, 126, [Dm], .7)
groove(REL, WIN-.15, 126, [F, G, Am, Am], 1.05, dense=True)
for k, n in enumerate([62, 65, 69, 74, 77, 81]): add(mus, vibes(n, 3.6), LAND+.1+k*.05, .2, k*.15-.35)
add(mus, bass(38, .9), LAND+.1, .5); add(mus, pad([50, 57, 62, 65], 4.6, .8, 1), LAND+.3, .2)
groove(DOWN, 43.6, 108, [Dm], .7, drums=False)
groove(44.1, 47.2, 108, [F, G], .85)
for k, n in enumerate([62, 69, 74, 78, 81]): add(mus, vibes(n, 2), 47.25+k*.03, .2)
# ---- foley
for e in ev['load']: add(fol, clack(1+.05*(e['i'] % 4)), e['t'], .55, e['pan'])
for e in ev['tick']: add(fol, tick(), e['t'], .22)
for e in ev['pen']: add(fol, pen(), e['t'], .16, .2)
for i, e in enumerate(ev['launch']): add(fol, clack(.6), e['t'], .5); add(fol, swoosh(1.2), e['t'], .3, .3-.3*i)
for i, e in enumerate(ev['land']): add(fol, swoosh(.9, 300, 2200), e['t']-.95, .22); add(fol, thud(95-8*i), e['t'], .6); add(fol, clack(.55), e['t'], .5)
for e in ev['click']: add(fol, clack(1.25, .5), e['t'], .2)
for e in ev['shutter']+ev['plug']+ev['release']: add(fol, slide(), e['t'], .4); add(fol, clack(.75), e['t']+.24, .3)
for e in ev['hit']: add(fol, clack(.8), e['t'], .7, e['pan']); add(fol, thud(120), e['t'], .35, e['pan']); add(fol, clack(.95, .6), e['t']+.36, .25, e['pan'])
for e in ev['drop']: add(fol, swoosh(.5, 500, 2600), e['t'], .22)
for k, g, p in (('ball', .55, 1.3), ('pin', .5, 1.7), ('wall', .4, .7)):
    last = -1
    for e in ev.get(k, []):
        if e['t']-last > .04: add(fol, clack(p), e['t'], g*(.25+.75*e['v'])); last = e['t']
for e in ev['pin']: add(fol, ring(3100, .5), e['t'], .06*(.3+e['v']))
for e in ev['lip']: add(fol, clack(.65), e['t'], .4)
add(fol, swoosh(1.5), ev['fspin'][0]['t'], .2); add(fol, swoosh(.7, 400, 2000), WIN, .2)
add(fol, ring(), LAND, .34); add(fol, thud(70), LAND, .6); add(fol, clack(.9), LAND, .6)
for a, b, g in ((13., 14.4, .0), (38.4, 40.1, .2)): add(fol, swoosh(b-a), a, g)
sp = np.array(D['roll']); x = np.arange(len(sp))/D['hz']; r2, r3 = np.interp(T, x, sp[:, 0]), np.interp(T, x, sp[:, 1])
n = rng.standard_normal(N); lo, hi = bp(n, 160, 700), bp(n, 700, 2400)
roll = lo*np.clip(r2/300, 0, 1)*.24+hi*np.clip(r2/400, 0, 1)**1.5*.1+lo*np.clip(r3/300, 0, 1)*.2+hi*np.clip(r3/330, 0, 1)*.2
sv = np.interp(T, x[:-1]+.01, np.abs(np.diff(np.array(D['spin'])))*D['hz']); roll += bp(n, 300, 1500)*np.clip(sv/8, 0, 1)*.13
ro = ev['rollout'][0]['t']; roll += lo*np.exp(-((T-ro-.75)/.38)**2)*.2
fol += roll[:, None]
fol += (lp(n, 300)*.006)[:, None]     # room tone
# ---- voice
for l in ev['voice']:
    w, sr = sf.read(os.path.join(H, 'voices', l['id']+'.wav')); w = soxr.resample(w if w.ndim == 1 else w.mean(1), sr, SR); w = hp(w/np.abs(w).max(), 80)
    e = np.sqrt(lfilter([.004], [1, -.996], w*w)+1e-9); w = w*np.minimum(1, (.14/np.maximum(e, 1e-4))**.6); add(voc, w/np.sqrt(np.mean(w[np.abs(w) > .02]**2))*.14, l['t'])
en = lfilter([1/(.09*SR)], [1, -(1-1/(.09*SR))], np.abs(voc[:, 0])); duck = 1-.5*np.clip(en/.05, 0, 1)
sp_ = np.abs(en) > .03; rms = lambda y: np.sqrt(np.mean(y**2)+1e-12)
mus = np.stack([hp(mus[:, c], 45) for c in (0, 1)], 1)*duck[:, None]; mus *= rms(voc[sp_])/rms(mus[sp_])*10**(-10.5/20)
fol = fol*(1-.3*np.clip(en/.05, 0, 1))[:, None]*.85
mix = voc+mus+fol; mix *= np.minimum(1, (DUR-T)/.5)[:, None]
db = lambda y: 20*np.log10(rms(y))
print('voice %.1f music %.1f foley %.1f dB; <60 Hz %.1f dB under full; near-silence %.1f dB' % (db(voc[sp_]), db(mus[sp_]), db(fol[sp_]), db(mix)-db(lp(mix[:, 0], 60, 4)), db(mix[int((WIN+.1)*SR):int((LAND-.05)*SR)])))
os.makedirs(H+'/out', exist_ok=True); sf.write(H+'/out/mix.wav', (mix*.7/np.abs(mix).max()).astype(np.float32), SR)
