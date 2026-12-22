"""The marble simulation -> data/sim.json (module heights, tilt, shutters, ball positions and rotations at 48 Hz) + key times.
Balls roll and fall by the numbers in parts.json; gravity is slowed to 900 mm/s2 so a fall can be read (slow motion)."""
import json, os, math
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(os.path.join(HERE, 'parts.json')))
G, R, RI, FL, GAP = 900.0, P['ball_d']/2, P['inner_d']/2, P['floor'], P['gap']
HZ = 48; DUR = 48.6; N = int(DUR*HZ)+1; SUB = 10; DT = 1/(HZ*SUB)
M = P['modules']; Y0 = {'base': 0, 'funnel': M['base'], 'table': M['base']+M['funnel'], 'wheel': M['base']+M['funnel']+M['table']}
NAMES = ['Egypt', 'Vietnam', 'Iraq', 'Mexico', 'Netherlands', 'India', 'Jamaica', 'Pakistan']   # spoken order = pocket order
T = dict(load=0.12, loadStep=0.17, up=11.2, spin0=15.3, spin1=18.5, shut1=18.75, tilt0=22.6, fspin=30.6, rel=32.2, down=41.4)
ss = lambda x: (lambda x: x*x*(3-2*x))(min(1, max(0, x)))
def eio(x): x = min(1, max(0, x)); return 4*x**3 if x < .5 else 1-(-2*x+2)**3/2
UP = {'wheel': 0, 'table': .18, 'funnel': .36}; ORDER = {'funnel': 1, 'table': 2, 'wheel': 3}
def off(k, t):
    if k == 'base': return 0.0
    a = eio((t-T['up']-UP[k])/1.7)
    d = eio((t-T['down']-{'funnel': 0, 'table': .3, 'wheel': .6}[k])/1.25)
    fl = 1.0*math.sin(t*2.0+ORDER[k])*a*a*(1-d)*(1-ss((t-14)/.6)+0)
    return GAP*ORDER[k]*a*(1-d)+fl
def spin(t):                         # wheel angle (rad): stops on a pocket
    x = min(1, max(0, (t-T['spin0'])/(T['spin1']-T['spin0'])))
    e = x*x*(2.2-1.2*x) if False else (1-(1-x)**2.6)*ss(x*3.2)
    return e*(2*math.pi*13/8)
def edge(d, Rh):                     # ball over a hole edge: height lost, inward acceleration
    q = Rh-d
    if q <= 0: return 0.0, 0.0
    h = math.sqrt(max(1e-3, R*R-q*q)); return h-R, G*min(q/h, 3.0)
pr = lambda a, r: np.array([math.cos(math.radians(a))*r, math.sin(math.radians(a))*r])

# ---- round 2: four balls on a tipping plate
HOLES = [pr(*h) for h in P['table']['holes']]; RH = P['table']['hole_d']/2
PINS = [(pr(a, r), rr) for a, r, rr in P['table']['pins']]
def tilt(t, q):                      # tilt vector (rad) of the plate
    a = q[0]*ss(t/.7); th = q[1]+q[2]*t+q[3]*math.sin(q[4]*t)
    return np.array([a*math.cos(th), a*math.sin(th)])
def table(q, start, tmax=8.0):
    X = np.array(start, float); V = np.zeros_like(X); n = len(X); alive = [True]*n; tr = []; ev = []; drops = []; open_ = [True, True]; miss = [None]*n; inside = [[False]*2 for _ in range(n)]
    steps = int(tmax/DT); end = None
    for s in range(steps):
        t = s*DT; tv = tilt(t, q)
        if end is not None: tv = tv*max(0, 1-(t-end)/.6)
        z = np.zeros(n)
        for i in range(n):
            if not alive[i]: continue
            a = G*tv*5/7-V[i]*.35
            if end is not None: a = a-V[i]*3*min(1, (t-end)/.5)
            for h in range(2):
                if not open_[h]: continue
                d = X[i]-HOLES[h]; dd = np.linalg.norm(d); zz, ac = edge(dd, RH)
                if ac: a = a-d/(dd+1e-6)*ac*.72; z[i] = zz
                if dd < RH-1 and not inside[i][h]: inside[i][h] = True
                if dd > RH+3 and inside[i][h]: inside[i][h] = False; miss[i] = t; ev.append((t, 'miss', i))
                if dd < 3.2:
                    alive[i] = False; open_[h] = False; drops.append((t, i, h, V[i].copy())); break
            if not alive[i]: continue
            V[i] += a*DT; X[i] += V[i]*DT
            r = np.linalg.norm(X[i])
            if r > RI-R:
                nrm = X[i]/r; vn = V[i]@nrm; X[i] = nrm*(RI-R)
                if vn > 0: V[i] -= 1.5*vn*nrm; ev.append((t, 'wall', i, vn))
            for p, rr in PINS:
                d = X[i]-p; dd = np.linalg.norm(d)
                if dd < R+rr:
                    nrm = d/dd; vn = V[i]@nrm; X[i] = p+nrm*(R+rr)
                    if vn < 0: V[i] -= 1.6*vn*nrm; ev.append((t, 'pin', i, -vn))
        for i in range(n):
            for j in range(i+1, n):
                if alive[i] and alive[j]:
                    d = X[i]-X[j]; dd = np.linalg.norm(d)
                    if dd < 2*R:
                        nrm = d/(dd+1e-9); vn = (V[i]-V[j])@nrm; X[i] += nrm*(R-dd/2); X[j] -= nrm*(R-dd/2)
                        if vn < 0: V[i] -= .85*vn*nrm; V[j] += .85*vn*nrm; ev.append((t, 'ball', i, -vn))
        if s % SUB == 0: tr.append((X.copy(), z.copy(), list(alive), tv.copy()))
        if len(drops) == 2 and end is None: end = t
        if end is not None and t > end+1.6: break
    return drops, ev, tr, end

# ---- the final: funnel, both balls carried round by the spinning funnel, then released
FN = P['funnel']; RT = FN['throat_d']/2; RIM = P['inner_d']/2
def fh(r):                           # surface height above the module's bottom
    x = max(0, (r-RT)/(RIM-RT)); return FN['throat_h']+(FN['rim_h']-FN['throat_h'])*(.55*x+.45*(1-(1-x)**2.6))
def fs(r): return (fh(r+.05)-fh(r-.05))/.1 if r > RT+.1 else 0
W0 = 3.3                             # funnel speed at release (rad/s)
def funnel(q, a0, tmax=9.0):
    r0 = P['table']['holes'][0][1]
    X = np.array([pr(math.degrees(a), r0) for a in a0]); V = np.array([[-x[1], x[0]] for x in X])*W0
    V[0] *= 1+q[0]; V[1] *= 1+q[1]; tr = []; first = None; win = None; ev = []; close = [None, None]
    for s in range(int(tmax/DT)):
        t = s*DT; z = [0, 0]
        for i in range(2):
            if win and win[1] == i: continue
            r = np.linalg.norm(X[i]); nrm = X[i]/(r+1e-6); sl = fs(r)
            a = -nrm*G*sl/(1+sl*sl)*5/7-V[i]*(q[2]+(2.2*min(1, (t-win[0])) if win else 0))
            if r < RT and not win:
                zz, ac = edge(r, RT); a = a-nrm*ac*.72; z[i] = zz
                if close[i] is None: close[i] = t; ev.append((t, 'lip', i))
                if r < 3.0: win = (t, i, V[i].copy()); continue
            elif win and r < RT+4: a = a-X[i]*8
            V[i] += a*DT; X[i] += V[i]*DT
            r = np.linalg.norm(X[i])
            if r > RIM-R: X[i] *= (RIM-R)/r; V[i] -= 1.3*max(0, V[i]@nrm)*nrm
        if not win:
            d = X[0]-X[1]; dd = np.linalg.norm(d)
            if dd < 2*R:
                nrm = d/(dd+1e-9); vn = (V[0]-V[1])@nrm; X[0] += nrm*(R-dd/2); X[1] -= nrm*(R-dd/2)
                if vn < 0: V[0] -= .9*vn*nrm; V[1] += .9*vn*nrm; ev.append((t, 'ball', 0, -vn))
        if s % SUB == 0: tr.append((X.copy(), list(z)))
        if win and t > win[0]+3.0: break
    return win, close, ev, tr

def search(kind, seed, limit=45):      # python tools/sim.py search table|funnel <seed>: time-limited, run several seeds side by side
    import time
    rng = np.random.default_rng(seed); t0 = time.time(); best = (-9, None); n = 0
    ang = [math.radians(45*k) for k in P['wheel']['holes']]; start = [np.array([math.cos(a), math.sin(a)])*P['wheel']['pocket_r'] for a in ang]
    qa = [math.radians(h[0]) for h in P['table']['holes']]
    while time.time()-t0 < limit:
        n += 1
        if kind == 'table':
            q = [rng.uniform(.10, .2), rng.uniform(0, 6.28), float(rng.uniform(.8, 2.2)*rng.choice([-1, 1])), rng.uniform(0, 1.2), rng.uniform(1, 3)]
            dr, ev, tr, end = table(q, start)
            if len(dr) < 2 or dr[0][2] == dr[1][2]: continue
            t1, t2 = dr[0][0], dr[1][0]
            if not (2.2 < t1 < 4.4 and t1+1.1 < t2 < 6.6): continue
            losers = [i for i in range(4) if i not in (dr[0][1], dr[1][1])]
            nm = [e for e in ev if e[1] == 'miss' and e[2] in losers]
            sc = min(2, len(nm))*1.5+min(6, sum(e[1] == 'ball' for e in ev))*.15-abs(t2-5.6)*.4
            info = [t1, t2, [(round(e[0], 2), e[2]) for e in ev if e[1] == 'miss'], [d[1] for d in dr]]
        else:
            q = [rng.uniform(-.12, .12), rng.uniform(-.12, .12), rng.uniform(.3, .9)]
            w, cl, ev, tr = funnel(q, qa)
            if not w or not 3.6 < w[0] < 6.6: continue
            l = 1-w[1]
            lead = np.array([np.linalg.norm(x[0][l])-np.linalg.norm(x[0][w[1]]) for x in tr[:int(w[0]*HZ)]])
            lt = cl[l] is not None and cl[l] < cl[w[1]]-.1 and .35 < w[0]-cl[l] < 1.6
            sc = 2*lt+np.mean(lead < 0)+.15*min(4, np.sum(np.diff(np.sign(lead[HZ//2:])) != 0))-.2*abs(w[0]-5.0)
            info = [w[0], w[1], cl]
        if sc > best[0]: best = (float(sc), q, info)
    print(kind, seed, 'tried', n, best)
    json.dump({'score': best[0], 'q': best[1]}, open(os.path.join(HERE, 'data', f'pick_{kind}_{seed}.json'), 'w'))

# ---- everything on one clock
def qmul(a, b):
    w, x, y, z = a; W, X, Y, Z = b
    return np.array([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W])
def qrot(w, dt):
    a = np.linalg.norm(w)*dt
    if a < 1e-9: return np.array([1., 0, 0, 0])
    n = w/np.linalg.norm(w); return np.concatenate([[math.cos(a/2)], n*math.sin(a/2)])
def face(az, el):                     # turns the marble's top patch to a camera at azimuth/elevation (deg), flag upright
    e = math.radians(90-el); a = math.radians(az)
    return qmul(np.array([math.cos(a/2), 0, math.sin(a/2), 0]), np.array([math.cos(e/2), math.sin(e/2), 0, 0]))
def slerp(a, b, x):
    d = a@b
    if d < 0: b, d = -b, -d
    if d > .9995: r = a+(b-a)*x
    else: th = math.acos(d); r = (math.sin((1-x)*th)*a+math.sin(x*th)*b)/math.sin(th)
    return r/np.linalg.norm(r)
def bounce(t, h, e=.34):             # height above rest, t after leaving at height h (falls, then two small bounces)
    tf = math.sqrt(2*h/G)
    if t < tf: return h-.5*G*t*t
    t -= tf; v = G*tf*e
    for _ in range(3):
        d = 2*v/G
        if t < d: return v*t-.5*G*t*t
        t -= d; v *= e
    return 0.0
def bake():
    pick = json.load(open(os.path.join(HERE, 'data', 'pick.json')))
    ws = P['wheel']['holes']; pr_ = P['wheel']['pocket_r']
    start = [pr(45*k, pr_) for k in ws]
    pk = [(k-5) % 8 for k in ws]     # which pocket (= country) stands over each open hole after 13/8 turns
    dr, ev, tr, end = table(pick['table'], start); print('round 2', [(round(d[0], 2), NAMES[pk[d[1]]], d[2]) for d in dr], [(round(e[0], 2), NAMES[pk[e[2]]]) for e in ev if e[1] == 'miss'])
    fw = [NAMES.index('Mexico'), NAMES.index('India')]
    qa = [math.radians(h[0]) for h in P['table']['holes']]
    win, close, fev, ftr = funnel(pick['funnel'], qa)
    byhole = {d[2]: pk[d[1]] for d in dr}; wi = win[1]
    flip = byhole[wi] != NAMES.index('Mexico')          # the funnel is symmetric: turn the run half round if needed
    fid = [NAMES.index('Mexico') if i == wi else NAMES.index('India') for i in range(2)]
    print('final winner', NAMES[fid[wi]], 'at', win[0], 'lip', close, 'flip', flip)
    # funnel angle
    phi = np.zeros(N); w = 0
    for i in range(1, N):
        t = i/HZ; w = W0*ss((t-T['fspin'])/(T['rel']-T['fspin']-.1))*(1-ss((t-T['rel']-.4)/3)); phi[i] = phi[i-1]+w/HZ
    irel = int(T['rel']*HZ); pe = phi[irel]
    rot = lambda v, a: np.array([v[0]*math.cos(a)-v[1]*math.sin(a), v[0]*math.sin(a)+v[1]*math.cos(a)])
    EVT = []; E = lambda t, ty, **k: EVT.append(dict(t=round(t, 3), type=ty, **{a: (round(float(b), 3) if isinstance(b, (float, np.floating)) else b) for a, b in k.items()}))
    pos = np.zeros((N, 8, 3)); q = np.zeros((N, 8, 4)); tl = np.zeros((N, 2)); state = np.zeros((N, 8), int)
    wy = Y0['wheel']+FL+R; ty = Y0['table']+FL+R; fy = lambda r: Y0['funnel']+fh(r)+R*math.sqrt(1+fs(r)**2); by = FL+2+R-1.5
    tdrop = {d[1]: T['tilt0']+d[0] for d in dr}; hole = {d[1]: d[2] for d in dr}; vd = {d[1]: d[3] for d in dr}
    t0 = {j: T['shut1']+.22+.05*j for j in range(4)}
    tw = T['rel']+win[0]
    hW = 30.0
    H1 = GAP+(wy-ty); H2 = GAP+(ty-fy(P['table']['holes'][0][1]))
    for i in range(N):
        t = i/HZ; o = {k: off(k, t) for k in Y0}
        s = t-T['tilt0']; ks = min(len(tr)-1, max(0, int(round(s*HZ))))
        tv = tr[ks][3] if s > 0 else np.zeros(2); tl[i] = tv
        for b in range(8):
            j = pk.index(b) if b in pk else None
            a = math.radians(45*b)+spin(t); xy = pr(math.degrees(a), pr_)
            if j is None or t < t0[j]:
                lt = T['load']+b*T['loadStep']
                y = wy+o['wheel']+bounce(t-lt+math.sqrt(2*hW/G)*.0, 90) if t > lt else wy+90
                pos[i, b] = [xy[0], y, xy[1]]; state[i, b] = 1; continue
            if t < T['tilt0'] or (j is not None and t < T['tilt0']+.001):
                xy = start[j]; pos[i, b] = [xy[0], ty+o['table']+bounce(t-t0[j], H1), xy[1]]; state[i, b] = 2; continue
            if j not in tdrop or t < tdrop[j]:
                X, z = tr[ks][0][j], tr[ks][1][j]
                y = ty+o['table']+z-(X[0]*tv[0]+X[1]*tv[1]); pos[i, b] = [X[0], y, X[1]]; state[i, b] = 3; continue
            f = fid.index(b); u = t-tdrop[j]; hxy = HOLES[hole[j]]
            if t < T['rel']:
                xs = tr[int(round((tdrop[j]-T['tilt0'])*HZ))-1][0][j]; k = min(1, u/.12)
                xy = rot(xs+(hxy-xs)*k, phi[i]); r = np.linalg.norm(hxy)
                pos[i, b] = [xy[0], fy(r)+o['funnel']+bounce(u, H2), xy[1]]; state[i, b] = 4; continue
            kf = int(round((t-T['rel'])*HZ)); an = pe+(math.pi if flip else 0)
            if b == fid[wi] and t >= tw:
                u = t-tw; xs = ftr[int(win[0]*HZ)-1][0][wi]*max(0, 1-u/.1); xs = rot(xs, an); y1 = fy(3)+o['funnel']-R*.9
                y = by+bounce(u, Y0['funnel']+GAP+3+0-by, .3); xz = [xs[0], xs[1]]
                ro = eio((t-T['down']-2.0)/1.5)               # after closing it rolls out of the front opening
                if ro > 0: xz = [0, 92*ro]; rr = 92*ro; y = by if rr < 8 else (FL+R if rr < 58 else R+FL*max(0, 1-(rr-58)/6)); y = max(y, R)
                pos[i, b] = [xz[0], y, xz[1]]; state[i, b] = 6; continue
            kf = min(kf, len(ftr)-1); X, z = ftr[kf]; Xi = X[f]; r = np.linalg.norm(Xi); x2 = rot(Xi, an)
            settle = ss((t-tw-.3)/1.4) if t > tw else 0
            pos[i, b] = [x2[0], (fy(max(r, RT)) if r >= RT else Y0['funnel']+fh(RT)+R+z[f])+o['funnel'], x2[1]]; state[i, b] = 5
    # rotation from rolling
    for b in range(8):
        cur = face(0, 50); om = np.zeros(3); fwin = None
        for i in range(N):
            if i:
                v = (pos[i, b]-pos[i-1, b])*HZ; st = state[i, b]
                if st in (3, 5) or (st == 6 and abs(v[1]) < 20) : om = np.array([v[2], 0, -v[0]])/R
                elif st in (1,): om = np.array([0, -(spin(i/HZ)-spin((i-1)/HZ))*HZ, 0])
                elif st == 4 and i/HZ > T['fspin']: om = np.array([0, -(phi[i]-phi[i-1])*HZ, 0])
                else: om = om*(.985 if abs(v[1]) > 5 else .6)
                if st == 2 and state[i-1, b] == 1: om = np.array([1.5+.4*b, .4, -1.2])
                cur = qmul(qrot(om, 1/HZ), cur); cur /= np.linalg.norm(cur)
                t = i/HZ
                if b == fid[wi] and t >= tw:       # the survivor lands with its flag to the camera, and rolls out to face it again
                    if fwin is None: fwin = cur.copy()
                    z = pos[i, b][2] if t > T['down']+2 else 0
                    f1 = face(110, 32); ang = (z-92)/R; f2 = qmul(np.array([math.cos(ang/2), math.sin(ang/2), 0, 0]), face(26, 26))
                    cur = slerp(fwin, f1, ss((t-tw)/.55)) if t < T['down'] else slerp(f1, f2, ss((t-T['down'])/1.8))
            q[i, b] = cur
    # events
    for b in range(8): E(T['load']+b*T['loadStep']+math.sqrt(180/G), 'load', i=b, pan=math.cos(math.radians(45*b))*.6)
    for k in ('wheel', 'table', 'funnel'): E(T['up']+UP[k]+.25, 'launch', k=k); E(T['down']+{'funnel': 0, 'table': .3, 'wheel': .6}[k]+1.2, 'land', k=k)
    E(T['spin0'], 'spin', d=T['spin1']-T['spin0']); E(T['shut1'], 'shutter')
    a0 = 0
    for i in range(N):
        a = spin(i/HZ)*8/(2*math.pi)
        if int(a) > a0: a0 = int(a); E(i/HZ, 'click')
    for j in range(4): E(t0[j], 'drop', i=pk[j]); E(t0[j]+math.sqrt(2*H1/G), 'hit', i=pk[j], v=1.0, pan=start[j][0]/70)
    for e in ev:
        t = T['tilt0']+e[0]
        if e[1] in ('pin', 'ball', 'wall') and e[3] > 6: E(t, e[1], v=min(1, e[3]/90), i=pk[e[2]])
        if e[1] == 'miss': E(t, 'miss', i=pk[e[2]])
    for j, t in tdrop.items(): E(t, 'drop', i=pk[j]); E(t+math.sqrt(2*H2/G), 'hit', i=pk[j], v=1.0, pan=HOLES[hole[j]][0]/70); E(t+.35, 'plug')
    E(T['fspin'], 'fspin'); E(T['rel'], 'release')
    for e in fev:
        t = T['rel']+e[0]
        if e[1] == 'ball' and e[3] > 5: E(t, 'ball', v=min(1, e[3]/90), i=0)
        if e[1] == 'lip': E(t, 'lip', i=fid[e[2]])
    E(tw, 'windrop'); land = tw+math.sqrt(2*(Y0['funnel']+GAP+3-by)/G); E(land, 'cup'); E(tw+.4, 'plug'); E(T['down']+2.0, 'rollout')
    EVT.sort(key=lambda e: e['t'])
    sp = np.zeros((N, 2))
    for i in range(1, N):
        for b in range(8):
            if state[i, b] in (3, 5) and state[i-1, b] == state[i, b]: sp[i, 0 if state[i, b] == 3 else 1] += np.linalg.norm((pos[i, b]-pos[i-1, b])[[0, 2]])*HZ
    out = dict(hz=HZ, dur=DUR, names=NAMES, T=T, Y0=Y0, tw=tw, land=land, tdrop=[[pk[j], hole[j], t] for j, t in tdrop.items()], t0=[[pk[j], t0[j]] for j in t0],
        lip=[[fid[i], T['rel']+close[i]] for i in range(2)], flip=bool(flip), fid=fid,
        off={k: [round(off(k, i/HZ), 3) for i in range(N)] for k in ORDER}, spin=[round(spin(i/HZ), 4) for i in range(N)], phi=[round(float(x), 4) for x in phi],
        tilt=np.round(tl, 4).tolist(), pos=np.round(pos, 2).reshape(N, -1).tolist(), q=np.round(q, 4).reshape(N, -1).tolist(),
        fprofile=[[float(r), round(fh(r), 3)] for r in np.linspace(RT, RIM, 40)], ev=EVT, roll=np.round(sp, 1).tolist())
    json.dump(out, open(os.path.join(HERE, 'data', 'sim.json'), 'w'), separators=(',', ':'))
    jump = np.abs(np.diff(pos, axis=0)).max(axis=2); k = np.argwhere(jump > 11); print('jumps', [(round(a/HZ, 2), NAMES[b], round(float(jump[a, b]), 1)) for a, b in k][:12])
    print('tw', tw, 'land', land); print([(e['t'], e['type'], e.get('i')) for e in EVT if e['type'] in ('drop', 'hit', 'miss', 'lip', 'cup')])
if __name__ == '__main__':
    import sys
    if 'search' not in sys.argv: bake()
    if 'search' in sys.argv: search(sys.argv[2], int(sys.argv[3]))
