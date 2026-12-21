// The Paper River Cup — Flow-field Wind Lines, vertical 1080x1920, 30 fps.
// render(t) is stateless: every streamline, stroke and boat is recomputed from t.
import { WORLD } from './data/world.js';
import { CUES, VOICE, DUR } from './data/timeline.js';

const cv = document.getElementById('c');
const SW = innerWidth, SH = innerHeight;
cv.width = SW; cv.height = SH;
const g = cv.getContext('2d');
const Q = new URLSearchParams(location.search);
const NOCAP = Q.get('nocap') === '1';

// ------------------------------------------------------------------ helpers
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1);
const ss = (t) => t * t * (3 - 2 * t);
const eio = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const eo = (t) => 1 - Math.pow(1 - t, 3);
function hash(i, j, k = 0) {
  let h = (i * 374761393 + j * 668265263 + k * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

// ------------------------------------------------------------------ field
const { W, H, C, NX, NY } = WORLD;
function dec(b64, scale) {
  const bin = atob(b64), n = bin.length / 2, out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8);
    if (v > 32767) v -= 65536;
    out[i] = v / scale;
  }
  return out;
}
const UB = dec(WORLD.ub, 1000), VB = dec(WORLD.vb, 1000), UV = dec(WORLD.uv, 1000), VV = dec(WORLD.vv, 1000);
const FR = dec(WORLD.fric, 10000), SD = dec(WORLD.sdf, 10);
let _fx, _fy, _i0;
function cell(x, y) {
  const gx = x / C - 0.5, gy = y / C - 0.5;
  const j0 = clamp(Math.floor(gx), 0, NX - 2), i0 = clamp(Math.floor(gy), 0, NY - 2);
  _fx = clamp(gx - j0, 0, 1); _fy = clamp(gy - i0, 0, 1); _i0 = i0 * NX + j0;
}
function bil(a) {
  const k = _i0, fx = _fx, fy = _fy;
  return (a[k] * (1 - fx) + a[k + 1] * fx) * (1 - fy) + (a[k + NX] * (1 - fx) + a[k + NX + 1] * fx) * fy;
}
function sdfAt(x, y) { cell(x, y); return bil(SD); }
const T = WORLD.times;
function vstr(t) { const u = ss(seg(t, 20.6, 24.6)), d = ss(seg(t, 31.0, 35.0)); return u * (1 - d); }
function relax(t) { return 1 - 0.85 * ss(seg(t, 43.8, 48.3)); }
function ups(t) { return T.UPS_A + (T.UPS_F - T.UPS_A) * ss(seg(t, 30.0, 31.5)); }
// field in knots: out[0..2] = u, v, sdf
const FV = [0, 0, 0];
let FS = 0, FK = 1;
function field(x, y) {
  cell(x, y);
  const f = bil(FR) * FK;
  FV[0] = (bil(UB) + FS * bil(UV)) * f;
  FV[1] = (bil(VB) + FS * bil(VV)) * f;
  FV[2] = bil(SD);
  return FV;
}
function setTime(t) { FS = vstr(t); FK = relax(t); }
// flow clock: integral of ups/UPS_A
const PHI = new Float32Array(Math.ceil(60 * 240) + 2);
for (let i = 1; i < PHI.length; i++) PHI[i] = PHI[i - 1] + ups((i - 0.5) / 240) / T.UPS_A / 240;
const phi = (t) => { const k = clamp(t * 240, 0, PHI.length - 2), i = Math.floor(k); return lerp(PHI[i], PHI[i + 1], k - i); };

// magnitude ramp (knots): ink -> slate -> umber -> ochre -> orange -> vermilion
const GR = [1.0, 2.0, 3.0, 3.8, 4.5, 5.2];
const RAMP = ['#262C38', '#2C3A4A', '#3E525C', '#705C3A', '#9E6828', '#C46C26', '#C83A24'];
const RAMP_LBL = ['<1', '1', '2', '3', '3.8', '4.5', '5.2+'];
function grade(m) { let k = 0; while (k < GR.length && m >= GR[k]) k++; return k; }

// ------------------------------------------------------------------ boats
const BOATS = WORLD.boats;
const TEAM = {
  Iceland: { hull: '#2E5A8C', tag: 'ICELAND', ab: 'ISL', flag: 'is' },
  Germany: { hull: '#7A3A2A', tag: 'GERMANY', ab: 'GER', flag: 'de' },
  Colombia: { hull: '#C9961E', tag: 'COLOMBIA', ab: 'COL', flag: 'co' },
  Poland: { hull: '#A8323A', tag: 'POLAND', ab: 'POL', flag: 'pl' },
};
function boatPos(name, t) {
  const P = BOATS[name];
  if (t <= P[0][0]) return [P[0][1], P[0][2]];
  const k = (t - P[0][0]) * 30;
  const i = clamp(Math.floor(k), 0, P.length - 2), f = clamp(k - i, 0, 1);
  return [lerp(P[i][1], P[i + 1][1], f), lerp(P[i][2], P[i + 1][2], f)];
}
function boatVel(name, t) {
  const a = boatPos(name, t - 0.2), b = boatPos(name, t + 0.2);
  return [(b[0] - a[0]) / 0.4, (b[1] - a[1]) / 0.4];
}

// ------------------------------------------------------------------ camera (one world -> screen function)
const lookOf = (name, t, ahead = 0) => { const p = boatPos(name, t); return [p[0], p[1] - ahead]; };
function midOf(a, b, t, ahead) { const p = lookOf(a, t, ahead), q = lookOf(b, t, ahead); return [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; }
const SHOTS = [
  // hook: close on the start gates, slow push in
  { t0: -1, t1: 4.6, f: (t) => ({ x: 600, y: 2330 - 40 * seg(t, 0, 4.6), z: lerp(1.14, 1.28, eio(seg(t, 0, 4.6))), r: 0 }) },
  // the river is the bracket: whole map, north up, slow creep
  { t0: 4.0, t1: 9.2, f: (t) => ({ x: 600, y: 1290 - 20 * seg(t, 5, 9), z: lerp(0.7, 0.715, seg(t, 5, 9)), r: 0 }) },
  // semi 1: dive to the west arm, follow
  { t0: 8.4, t1: 20.6, f: (t) => {
    const a = boatPos('Iceland', t), b = boatPos('Germany', t);
    const wI = ss(seg(t, 16.6, 19.0));
    const y = lerp((a[1] + b[1]) / 2, a[1], wI) - lerp(170, 120, wI);
    return { x: lerp(355, 330, wI), y: Math.min(y, 2240), z: lerp(1.55, 1.45, ss(seg(t, 9, 16))), r: -4 * Math.sin(Math.PI * seg(t, 9, 19)) };
  } },
  // semi 2: pan east, orbit round the whirlpool while descending
  { t0: 19.8, t1: 31.0, f: (t) => {
    const c = boatPos('Colombia', t);
    const yv = WORLD.VORTEX[1];
    const ff = ss(seg(t, 26.6, 30.0));
    const y = lerp(Math.max(yv + 10, Math.min(c[1] - 160, 2240)), c[1] - 200, ff);
    return { x: lerp(860, 880, ff), y, z: lerp(1.3, 1.62, ss(seg(t, 20.4, 25.8))) - 0.25 * ff, r: 14 * Math.sin(Math.PI * seg(t, 20.6, 29.6)) };
  } },
  // final: rise and follow up the lake into the narrows
  { t0: 30.2, t1: 40.0, f: (t) => {
    const m = midOf('Iceland', 'Colombia', t, 0);
    return { x: lerp(m[0], 600, ss(seg(t, 33, 37))), y: Math.max(m[1] - 230, 360), z: lerp(1.05, 1.32, ss(seg(t, 31, 38))), r: 0 };
  } },
  // finish line lock, then push in on the winner
  { t0: 39.2, t1: 44.2, f: (t) => {
    const c = boatPos('Colombia', Math.min(t, 41.2));
    const pin = ss(seg(t, 40.1, 41.6));
    return { x: lerp(600, c[0], pin), y: lerp(400, c[1] - 60, pin), z: lerp(1.38, 2.05, pin) + 0.02 * seg(t, 39, 40), r: 0 };
  } },
  // long pull-back to the whole river, hold
  { t0: 43.4, t1: 99, f: (t) => ({ x: 600, y: 1300, z: 0.7 + 0.012 * seg(t, 46.5, 50), r: 0 }) },
];
const BLEND = [[3.9, 5.5], [8.4, 9.8], [19.6, 21.0], [30.2, 31.8], [39.2, 40.0], [43.4, 46.4]];
function camAt(t) {
  let i = 0;
  while (i < BLEND.length && t >= BLEND[i][0]) i++;
  // i = index of the shot we are in (or blending into)
  const s = SHOTS[i].f(t);
  if (i > 0) {
    const [a, b] = BLEND[i - 1];
    if (t < b) {
      const p = SHOTS[i - 1].f(t), w = eio(seg(t, a, b));
      // log-zoom blend; a little pull-back mid-move for the dive/pan transitions
      const zz = Math.exp(lerp(Math.log(p.z), Math.log(s.z), w));
      const dip = (i === 3 ? 0.18 : i === 2 ? 0.06 : 0) * Math.sin(Math.PI * w);
      return { x: lerp(p.x, s.x, w), y: lerp(p.y, s.y, w), z: zz * (1 - dip), r: lerp(p.r, s.r, w) };
    }
  }
  return s;
}
let CAM;
function setCam(c) {
  const cs = Math.cos(c.r * Math.PI / 180), sn = Math.sin(c.r * Math.PI / 180);
  CAM = { ...c, cs, sn };
}
function proj(x, y) {
  const dx = (x - CAM.x) * CAM.z, dy = (y - CAM.y) * CAM.z;
  return [SW / 2 + dx * CAM.cs - dy * CAM.sn, SH / 2 + dx * CAM.sn + dy * CAM.cs];
}
function unproj(sx, sy) {
  const dx = sx - SW / 2, dy = sy - SH / 2;
  return [CAM.x + (dx * CAM.cs + dy * CAM.sn) / CAM.z, CAM.y + (-dx * CAM.sn + dy * CAM.cs) / CAM.z];
}
function worldXf() {
  const z = CAM.z;
  const a = z * CAM.cs, b = z * CAM.sn, c = -z * CAM.sn, d = z * CAM.cs;
  g.setTransform(a, b, c, d, SW / 2 - (a * CAM.x + c * CAM.y), SH / 2 - (b * CAM.x + d * CAM.y));
}

// ------------------------------------------------------------------ the printed world (built once)
const PX = 2; // canvas pixels per world unit
const paper = [236, 224, 196];
let ground;
function buildGround() {
  ground = document.createElement('canvas');
  ground.width = W * PX; ground.height = H * PX;
  const gg = ground.getContext('2d');
  const img = gg.createImageData(ground.width, ground.height);
  const D = img.data;
  for (let py = 0; py < ground.height; py++) {
    const y = (py + 0.5) / PX;
    for (let px = 0; px < ground.width; px++) {
      const x = (px + 0.5) / PX;
      cell(x, y);
      const s = bil(SD);
      let r = paper[0], gC = paper[1], b = paper[2];
      if (s < 0) {
        // land: umber wash + hill shading from the distance field + world-anchored hatching
        const e = 0.6;
        cell(x + e, y); const sx = bil(SD); cell(x, y + e); const sy = bil(SD);
        const gx = (sx - s) / e, gy = (sy - s) / e; // gradient of sdf (points to water)
        const shade = clamp(0.5 + 0.35 * (-gx * 0.6 - gy * 0.8), 0, 1);
        const depth = clamp(-s / 60, 0, 1);
        r = lerp(222, 205, depth) - 14 * (1 - shade); gC = lerp(203, 184, depth) - 14 * (1 - shade); b = lerp(164, 140, depth) - 12 * (1 - shade);
        const h = Math.abs(((x - y) / 7) % 1 + 1) % 1;
        const lineW = 0.09 + 0.06 * depth;
        const hd = clamp((lineW - Math.abs(h - 0.5) + 0.04) / 0.04, 0, 1) * clamp((-s - 5) / 6, 0, 1) * (0.25 + 0.25 * (1 - shade));
        r = lerp(r, 92, hd); gC = lerp(gC, 78, hd); b = lerp(b, 60, hd);
        // relief contours
        for (const c of [-22, -48]) { const k = clamp(1 - Math.abs(s - c) / 0.7, 0, 1) * 0.35; r = lerp(r, 110, k); gC = lerp(gC, 92, k); b = lerp(b, 70, k); }
      } else {
        // water: a faint cool tint, deeper = cooler; dotted depth contours
        const dd = clamp(s / 120, 0, 1);
        r = lerp(232, 222, dd); gC = lerp(224, 220, dd); b = lerp(202, 204, dd);
        for (const c of [22, 55]) {
          const k = clamp(1 - Math.abs(s - c) / 0.8, 0, 1);
          const dot = (Math.floor((x * 0.55 + y * 0.83) / 3) % 2 === 0) ? 1 : 0;
          const kk = k * dot * 0.28; r = lerp(r, 60, kk); gC = lerp(gC, 70, kk); b = lerp(b, 86, kk);
        }
      }
      // coastline: a double line
      const k1 = clamp(1 - Math.abs(s) / 0.9, 0, 1) * 0.92, k2 = clamp(1 - Math.abs(s - 4.5) / 0.55, 0, 1) * 0.5;
      const k = Math.max(k1, k2);
      r = lerp(r, 38, k); gC = lerp(gC, 44, k); b = lerp(b, 56, k);
      const o = (py * ground.width + px) * 4;
      D[o] = r; D[o + 1] = gC; D[o + 2] = b; D[o + 3] = 255;
    }
  }
  gg.putImageData(img, 0, 0);
  gg.scale(PX, PX);
  // printed names on the water (italic, letter-spaced)
  const names = [['Open Sea', 600, 150, 30], ['The Narrows', 600, 560, 24], ['Paper Lake', 520, 1050, 28],
    ['West Arm', 345, 2150, 22], ['East Arm', 855, 2150, 22], ['Long Island', 600, 1700, 17]];
  gg.fillStyle = 'rgba(38,44,56,0.55)';
  for (const [s, x, y, sz] of names) {
    gg.save(); gg.translate(x, y);
    if (s === 'Long Island') gg.rotate(-Math.PI / 2);
    gg.font = `italic 500 ${sz}px News`; gg.letterSpacing = `${sz * 0.25}px`; gg.textAlign = 'center';
    gg.fillText(s, 0, 0); gg.restore();
  }
  // start line (both arms) and finish line: printed double rules
  gg.strokeStyle = 'rgba(38,44,56,0.8)';
  const rule = (x0, x1, y, dash) => {
    gg.setLineDash(dash); gg.lineWidth = 2.2; gg.beginPath(); gg.moveTo(x0, y); gg.lineTo(x1, y); gg.stroke();
    gg.lineWidth = 0.9; gg.beginPath(); gg.moveTo(x0, y + 6); gg.lineTo(x1, y + 6); gg.stroke(); gg.setLineDash([]);
  };
  rule(178, 520, 2412, [10, 7]); rule(682, 1022, 2412, [10, 7]);
  rule(410, 790, 330, []);
  // finish chequer marks at the ends
  for (const x0 of [404, 778]) for (let i = 0; i < 4; i++) { gg.fillStyle = i % 2 ? 'rgba(38,44,56,0.85)' : 'rgba(236,224,196,1)'; gg.fillRect(x0, 314 + i * 8, 12, 8); }
  gg.font = 'italic 600 20px News'; gg.letterSpacing = '6px'; gg.fillStyle = 'rgba(38,44,56,0.85)'; gg.textAlign = 'center';
  gg.fillText('START', 349, 2448); gg.fillText('START', 852, 2448);
  // chart grid ticks on the margins (graticule of the chart, not of any real place)
  gg.strokeStyle = 'rgba(38,44,56,0.18)'; gg.lineWidth = 0.8;
  for (let y = 100; y < H; y += 200) { gg.beginPath(); gg.moveTo(0, y); gg.lineTo(W, y); gg.stroke(); }
  for (let x = 100; x < W; x += 200) { gg.beginPath(); gg.moveTo(x, 0); gg.lineTo(x, H); gg.stroke(); }
}

// screen-space paper fibre and vignette (never moves)
let fibre;
function buildFibre() {
  fibre = document.createElement('canvas'); fibre.width = SW; fibre.height = SH;
  const f = fibre.getContext('2d');
  const img = f.createImageData(SW, SH), D = img.data;
  for (let y = 0; y < SH; y++) for (let x = 0; x < SW; x++) {
    const n = hash(x >> 1, y >> 1, 7) * 0.6 + hash(x >> 3, y, 3) * 0.4;
    const vx = (x / SW - 0.5) * 1.1, vy = (y / SH - 0.5) * 0.85, v = clamp((vx * vx + vy * vy - 0.12) * 1.3, 0, 1);
    const o = (y * SW + x) * 4;
    D[o] = 70; D[o + 1] = 52; D[o + 2] = 30; D[o + 3] = 255 * (0.05 * n + 0.22 * v);
  }
  f.putImageData(img, 0, 0);
}

// ------------------------------------------------------------------ streamlines
const LEVELS = [96, 48, 24, 12];
const TARGET = 34;  // on-screen seed spacing, px
const NSTEP = 10;
const PERIOD = 1.25, STROKE = 0.42; // flow-clock seconds
const fF = (m) => 34 * Math.pow(Math.max(m, 0.02), 0.6); // stroke speed, world units per flow second
let buckets;
function bucket(key) { let p = buckets.get(key); if (!p) { p = []; buckets.set(key, p); } return p; }
const LX = new Float32Array(2 * NSTEP + 1), LY = new Float32Array(2 * NSTEP + 1), LM = new Float32Array(2 * NSTEP + 1), LS = new Float32Array(2 * NSTEP + 1), LT = new Float32Array(2 * NSTEP + 1);

function appearHook(x, y, t) {
  // the hook: one line draws across, then the field multiplies out from it
  if (t > 3.0) return 1;
  const d = Math.abs(y - 2300) + 0.25 * Math.abs(x - 600);
  return ss(seg(t, 0.55 + d / 420, 0.95 + d / 420));
}

function drawField(t, alphaK) {
  const z = CAM.z;
  // visible world bbox
  const cs = [unproj(0, 0), unproj(SW, 0), unproj(0, SH), unproj(SW, SH)];
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (const [x, y] of cs) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  buckets = new Map();
  const ph = phi(t);
  for (let L = 0; L < LEVELS.length; L++) {
    const sp = LEVELS[L];
    const w = clamp(1 - Math.abs(Math.log2(sp * z / TARGET)), 0, 1);
    if (w < 0.01) continue;
    const h = sp * 0.42;
    const m = sp * 4.5;
    const i0 = Math.floor((y0 - m) / sp), i1 = Math.ceil((y1 + m) / sp), j0 = Math.floor((x0 - m) / sp), j1 = Math.ceil((x1 + m) / sp);
    for (let i = Math.max(i0, 0); i <= Math.min(i1, Math.ceil(H / sp)); i++) for (let j = Math.max(j0, 0); j <= Math.min(j1, Math.ceil(W / sp)); j++) {
      const sx = (j + 0.5 + (hash(i, j, L) - 0.5) * 0.8) * sp, sy = (i + 0.5 + (hash(j, i, L + 9) - 0.5) * 0.8) * sp;
      if (sdfAt(sx, sy) < 3) continue;
      const ap = appearHook(sx, sy, t);
      if (ap <= 0.001) continue;
      // integrate both ways, fixed step count (RK2), step shrinks only near calm points
      const c = NSTEP;
      LX[c] = sx; LY[c] = sy;
      for (const dir of [1, -1]) {
        let x = sx, y = sy;
        for (let k = 1; k <= NSTEP; k++) {
          let f = field(x, y); let u = f[0], v = f[1]; let mg = Math.hypot(u, v) + 1e-6;
          const st = h * Math.min(1, mg / 0.35) * dir;
          const mx = x + u / mg * st * 0.5, my = y + v / mg * st * 0.5;
          f = field(mx, my); u = f[0]; v = f[1]; mg = Math.hypot(u, v) + 1e-6;
          x += u / mg * st; y += v / mg * st;
          const idx = c + dir * k; LX[idx] = x; LY[idx] = y;
        }
      }
      // magnitudes, sdf, time of flight
      for (let k = 0; k <= 2 * NSTEP; k++) { const f = field(LX[k], LY[k]); LM[k] = Math.hypot(f[0], f[1]); LS[k] = f[2]; }
      LT[c] = 0;
      for (let k = c + 1; k <= 2 * NSTEP; k++) LT[k] = LT[k - 1] + Math.hypot(LX[k] - LX[k - 1], LY[k] - LY[k - 1]) / fF((LM[k] + LM[k - 1]) / 2);
      for (let k = c - 1; k >= 0; k--) LT[k] = LT[k + 1] - Math.hypot(LX[k] - LX[k + 1], LY[k] - LY[k + 1]) / fF((LM[k] + LM[k + 1]) / 2);
      const seedPh = hash(i * 3 + 1, j * 7 + 2, L) * PERIOD;
      for (let k = 0; k < 2 * NSTEP; k++) {
        const mm = (LM[k] + LM[k + 1]) / 2;
        const u = (k + 0.5) / (2 * NSTEP);
        const taper = Math.pow(Math.sin(Math.PI * u), 0.8);
        const calm = ss(clamp(mm / 0.5, 0, 1));
        const land = clamp(Math.min(LS[k], LS[k + 1]) / 4, 0, 1);
        const a = 0.5 * taper * calm * land * w * ap * alphaK;
        if (a < 0.01) continue;
        const gi = grade(mm);
        const aq = Math.round(a * 40);
        bucket(gi * 10000 + aq * 10 + 0).push(LX[k], LY[k], LX[k + 1], LY[k + 1]);
        // stroke: phase along the time of flight vs the global flow clock
        const tau = (LT[k] + LT[k + 1]) / 2;
        let p = ((ph - tau + seedPh) % PERIOD + PERIOD) % PERIOD; // 0 = head passes now
        if (p < STROKE) {
          const q = p / STROKE;
          const sa = clamp(a * 1.7 * Math.pow(1 - q, 1.3) + 0.0, 0, 1);
          const wq = q < 0.3 ? 3 : q < 0.65 ? 2 : 1;
          const aq2 = Math.round(sa * 40);
          if (aq2 > 0) bucket(gi * 10000 + aq2 * 10 + wq).push(LX[k], LY[k], LX[k + 1], LY[k + 1]);
        }
      }
    }
  }
  worldXf();
  g.lineCap = 'round';
  for (const [key, arr] of buckets) {
    const gi = Math.floor(key / 10000), aq = Math.floor((key % 10000) / 10), wq = key % 10;
    g.strokeStyle = RAMP[gi]; g.globalAlpha = aq / 40;
    g.lineWidth = (wq === 0 ? 1.15 : wq === 1 ? 1.5 : wq === 2 ? 2.1 : 2.8) / z;
    g.beginPath();
    for (let n = 0; n < arr.length; n += 4) { g.moveTo(arr[n], arr[n + 1]); g.lineTo(arr[n + 2], arr[n + 3]); }
    g.stroke();
  }
  g.globalAlpha = 1;
  g.setTransform(1, 0, 0, 1, 0, 0);
}

// the hook's first line: a single streamline drawn across blank paper
function drawFirstLine(t) {
  if (t > 1.6) return;
  const a = 1 - ss(seg(t, 1.0, 1.6));
  const grow = eo(seg(t, 0.05, 0.75));
  setTime(t);
  // trace the streamline through x=600? use the west arm centre line seed and the east one
  worldXf();
  g.strokeStyle = RAMP[2]; g.lineWidth = 2.2 / CAM.z; g.globalAlpha = a; g.lineCap = 'round';
  g.beginPath();
  const xs = [];
  for (let i = 0; i <= 60; i++) xs.push(150 + i * 15);
  const n = Math.max(2, Math.floor(xs.length * grow));
  for (let i = 0; i < n; i++) { const x = xs[i], y = 2300 + 26 * Math.sin(x * 0.012); i ? g.lineTo(x, y) : g.moveTo(x, y); }
  g.stroke(); g.globalAlpha = 1; g.setTransform(1, 0, 0, 1, 0, 0);
}

// ------------------------------------------------------------------ text helpers (all registered for readcheck)
let TX = [];
function reg(id, text, x0, y0, x1, y1, pass) { TX.push({ id, text, x0, y0, x1, y1, pass: !!pass }); }
const INK = '#262C38', VERM = '#B8432A', PAPER = '#ECE0C4';
function cartouche(x, y, w, h, alpha = 1) {
  g.save(); g.globalAlpha = alpha;
  g.fillStyle = 'rgba(240,230,205,0.96)'; g.fillRect(x, y, w, h);
  g.strokeStyle = INK; g.lineWidth = 3; g.strokeRect(x + 4, y + 4, w - 8, h - 8);
  g.lineWidth = 1.2; g.strokeRect(x + 11, y + 11, w - 22, h - 22);
  g.restore();
}
function txt(s, x, y, font, color = INK, align = 'center', ls = 0, alpha = 1) {
  g.save(); g.globalAlpha = alpha; g.font = font; g.fillStyle = color; g.textAlign = align; g.letterSpacing = ls + 'px';
  g.fillText(s, x, y); const w = g.measureText(s).width; g.restore(); return w;
}
function halo(s, x, y, font, align = 'center', ls = 0, alpha = 1) {
  g.save(); g.globalAlpha = alpha * 0.9; g.font = font; g.textAlign = align; g.letterSpacing = ls + 'px';
  g.strokeStyle = 'rgba(236,224,196,0.95)'; g.lineWidth = 9; g.lineJoin = 'round'; g.strokeText(s, x, y); g.restore();
}

// flags as simple patches
function flag(code, x, y, w, h) {
  g.save();
  const r = (c, a, b, cc, d) => { g.fillStyle = c; g.fillRect(x + a * w, y + b * h, cc * w, d * h); };
  if (code === 'is') { r('#02529C', 0, 0, 1, 1); r('#FFFFFF', 0.28, 0, 0.2, 1); r('#FFFFFF', 0, 0.38, 1, 0.24); r('#DC1E35', 0.32, 0, 0.12, 1); r('#DC1E35', 0, 0.44, 1, 0.12); }
  if (code === 'de') { r('#1A1A1A', 0, 0, 1, 1 / 3); r('#DD0000', 0, 1 / 3, 1, 1 / 3); r('#FFCE00', 0, 2 / 3, 1, 1 / 3 + 0.01); }
  if (code === 'co') { r('#FCD116', 0, 0, 1, 0.5); r('#003893', 0, 0.5, 1, 0.25); r('#CE1126', 0, 0.75, 1, 0.25); }
  if (code === 'pl') { r('#FFFFFF', 0, 0, 1, 0.5); r('#DC143C', 0, 0.5, 1, 0.5); }
  g.strokeStyle = INK; g.lineWidth = 1.5; g.strokeRect(x, y, w, h);
  g.restore();
}

// a folded paper boat, side view icon, at screen (sx, sy)
function drawBoat(name, t, alpha = 1, scale = 1) {
  const tm = TEAM[name];
  const p = boatPos(name, t), [sx, sy] = proj(p[0], p[1]);
  const v = boatVel(name, t);
  const vx = (v[0] * CAM.cs - v[1] * CAM.sn);
  const S = clamp(44 * CAM.z, 58, 104) * scale;
  const tilt = clamp(vx / 160, -0.25, 0.25) + 0.05 * Math.sin(t * 3.1 + name.length);
  const bob = 3 * Math.sin(t * 2.4 + name.length * 1.7);
  g.save(); g.globalAlpha = alpha; g.translate(sx, sy + bob); g.rotate(tilt);
  // wake shadow
  g.fillStyle = 'rgba(38,44,56,0.16)'; g.beginPath(); g.ellipse(0, S * 0.08, S * 0.62, S * 0.13, 0, 0, 7); g.fill();
  // sail (paper) with a flag patch
  g.fillStyle = '#F6EEDC'; g.strokeStyle = INK; g.lineWidth = 2; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(-S * 0.3, -S * 0.12); g.lineTo(0, -S * 0.9); g.lineTo(S * 0.3, -S * 0.12); g.closePath(); g.fill(); g.stroke();
  flag(tm.flag, -S * 0.17, -S * 0.5, S * 0.34, S * 0.24);
  // hull
  g.fillStyle = tm.hull;
  g.beginPath(); g.moveTo(-S * 0.62, -S * 0.2); g.lineTo(S * 0.62, -S * 0.2); g.lineTo(S * 0.38, S * 0.1); g.lineTo(-S * 0.38, S * 0.1); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = 'rgba(38,44,56,0.55)'; g.lineWidth = 1.2;
  g.beginPath(); g.moveTo(-S * 0.3, -S * 0.2); g.lineTo(-S * 0.2, S * 0.1); g.moveTo(S * 0.3, -S * 0.2); g.lineTo(S * 0.2, S * 0.1); g.stroke();
  g.restore();
  return [sx, sy + bob, S];
}
function nameTag(name, sx, sy, S, alpha, side = 1, extra = '') {
  const tm = TEAM[name];
  const font = '500 30px Plex';
  g.save(); g.font = font; g.letterSpacing = '3px';
  const label = tm.tag + extra;
  const w = g.measureText(label).width + 26, h = 46;
  const x = side > 0 ? sx + S * 0.55 : sx - S * 0.55 - w, y = sy + S * 0.18;
  g.globalAlpha = alpha;
  g.strokeStyle = INK; g.lineWidth = 1.5; g.beginPath(); g.moveTo(sx + side * S * 0.35, sy + S * 0.05); g.lineTo(side > 0 ? x : x + w, y + h / 2); g.stroke();
  g.fillStyle = 'rgba(244,236,216,0.97)'; g.fillRect(x, y, w, h); g.strokeRect(x, y, w, h);
  g.fillStyle = INK; g.textAlign = 'left'; g.fillText(label, x + 13, y + 33);
  g.restore();
  reg('tag-' + name, label, x, y, x + w, y + h, true);
  return [x, y, w, h];
}
function reading(name, t, sx, sy, S, alpha, side) {
  setTime(t);
  const p = boatPos(name, t), f = field(p[0], p[1]);
  const v = boatVel(name, t);
  const kn = Math.hypot(v[0], v[1]) / ups(t);
  const s = kn.toFixed(1) + ' kn';
  const gi = grade(Math.hypot(f[0], f[1]));
  const x = side > 0 ? sx + S * 0.6 : sx - S * 0.6, y = sy - S * 0.55;
  g.save(); g.globalAlpha = alpha;
  halo(s, x, y, '500 34px Plex', side > 0 ? 'left' : 'right', 1, alpha);
  g.restore();
  txt(s, x, y, '500 34px Plex', RAMP[Math.max(gi, 2)], side > 0 ? 'left' : 'right', 1, alpha);
  reg('rd-' + name, 'kn', x - 60, y - 30, x + 60, y + 6, true);
}

// a printed stamp (verdict) at screen pos
function stamp(text, sub, x, y, t0, t, color = VERM, w = 520) {
  if (t < t0) return;
  const k = eo(seg(t, t0, t0 + 0.25));
  const sc = lerp(1.25, 1, k);
  g.save(); g.translate(x, y); g.scale(sc, sc); g.globalAlpha = k; g.rotate(-0.04);
  const h = sub ? 132 : 92;
  cartouche(-w / 2, -h / 2, w, h);
  g.font = '700 50px News'; g.letterSpacing = '4px'; g.fillStyle = color; g.textAlign = 'center';
  g.fillText(text, 0, sub ? -4 : 16);
  if (sub) { g.font = '500 26px Plex'; g.letterSpacing = '3px'; g.fillStyle = INK; g.fillText(sub, 0, 40); }
  g.restore();
  reg('st-' + text, text + (sub || ''), x - w / 2, y - h / 2, x + w / 2, y + h / 2);
}

// ------------------------------------------------------------------ subtitles
function subtitle(t) {
  if (NOCAP) return;
  const c = CUES.find((c) => t >= c.t0 && t < c.t1);
  if (!c) return;
  const a = Math.min(ss(seg(t, c.t0, c.t0 + 0.15)), 1 - ss(seg(t, c.t1 - 0.15, c.t1)));
  g.save();
  g.font = 'italic 500 52px News';
  const words = c.text.split(' '); const lines = []; let cur = '';
  for (const w of words) { const s = cur ? cur + ' ' + w : w; if (g.measureText(s).width > 900 && cur) { lines.push(cur); cur = w; } else cur = s; }
  lines.push(cur);
  const lh = 64, yBase = 1596 - (lines.length - 1) * lh;
  // soft paper wash: an elliptical fade, no box
  const cy = yBase - 18 + (lines.length - 1) * lh / 2;
  const gr = g.createRadialGradient(SW / 2, cy, 10, SW / 2, cy, 560);
  gr.addColorStop(0, `rgba(238,228,202,${0.92 * a})`); gr.addColorStop(0.55, `rgba(238,228,202,${0.75 * a})`); gr.addColorStop(1, 'rgba(238,228,202,0)');
  g.save(); g.translate(SW / 2, cy); g.scale(1, (lines.length * lh + 90) / 1000); g.translate(-SW / 2, -cy);
  g.fillStyle = gr; g.beginPath(); g.ellipse(SW / 2, cy, 560, 560, 0, 0, 7); g.fill(); g.restore();
  g.fillStyle = INK; g.globalAlpha = a; g.textAlign = 'center';
  lines.forEach((l, i) => g.fillText(l, SW / 2, yBase + i * lh));
  g.restore();
}

// ------------------------------------------------------------------ overlays per section
function legend(t) {
  // the current legend prints swatch by swatch (4.9..6.3), held to 8.9
  if (t < 4.8 || t > 9.3) return;
  const fade = 1 - ss(seg(t, 8.9, 9.3));
  const x = 90, y = 62, w = 900, h = 150;
  cartouche(x, y, w, h, fade * ss(seg(t, 4.8, 5.1)));
  g.save(); g.globalAlpha = fade;
  txt('THE CURRENT · knots', SW / 2, y + 54, '600 34px News', INK, 'center', 3, fade * ss(seg(t, 4.9, 5.2)));
  for (let i = 0; i < 7; i++) {
    const a = ss(seg(t, 5.0 + i * 0.16, 5.2 + i * 0.16)) * fade;
    const sx = x + 40 + i * 118;
    g.globalAlpha = a;
    g.strokeStyle = RAMP[i]; g.lineWidth = 6; g.lineCap = 'round';
    g.beginPath(); g.moveTo(sx, y + 88); g.lineTo(sx + 96, y + 88); g.stroke();
    txt(RAMP_LBL[i], sx + 48, y + 126, '500 26px Plex', INK, 'center', 0, a);
  }
  g.restore();
  reg('legend', 'THE CURRENT · knots <1 1 2 3 3.8 4.5 5.2+', x, y, x + w, y + h);
}
function bracketLabels(t) {
  // pinned labels on the whole-river shot: the river is the bracket
  if (t < 5.0 || t > 9.4) return;
  const fade = 1 - ss(seg(t, 9.0, 9.4));
  const L = [
    ['SEMI-FINAL 1', 'THE ROCK', 345, 1920, 5.3, -1],
    ['SEMI-FINAL 2', 'THE WHIRLPOOL', 858, 1920, 5.7, 1],
    ['THE FINAL', 'THE NARROWS', 600, 640, 6.1, 0],
  ];
  for (const [a, b, wx, wy, t0, side] of L) {
    const [sx, sy] = proj(wx, wy);
    const k = ss(seg(t, t0, t0 + 0.3)) * fade;
    halo(a, sx, sy - 8, '700 36px News', 'center', 3, k); txt(a, sx, sy - 8, '700 36px News', INK, 'center', 3, k);
    halo(b, sx, sy + 30, 'italic 500 30px News', 'center', 2, k); txt(b, sx, sy + 30, 'italic 500 30px News', VERM, 'center', 2, k);
    reg('br-' + a, a + b, sx - 170, sy - 40, sx + 170, sy + 40);
  }
  const [fx, fy] = proj(600, 330);
  const k = ss(seg(t, 6.5, 6.8)) * fade;
  halo('FINISH', fx, fy - 18, '700 30px Plex', 'center', 6, k); txt('FINISH', fx, fy - 18, '700 30px Plex', VERM, 'center', 6, k);
  reg('br-fin', 'FINISH', fx - 90, fy - 50, fx + 90, fy - 10);
}
function hookTitle(t) {
  if (t > 4.6) return;
  const a = ss(seg(t, 0.2, 0.45)) * (1 - ss(seg(t, 4.2, 4.6)));
  const x = 90, y = 150, w = 900, h = 230;
  cartouche(x, y, w, h, a);
  txt('4 COUNTRIES', SW / 2, y + 100, '700 74px News', INK, 'center', 6, a);
  txt('1 RIVER · 1 WAY OUT', SW / 2, y + 168, '500 40px Plex', VERM, 'center', 4, a);
  reg('hook', '4 COUNTRIES 1 RIVER · 1 WAY OUT', x, y, x + w, y + h);
}
function bracketCard(t) {
  // the end card: the bracket, printed row by row, and the question
  if (t < 44.6) return;
  const a = ss(seg(t, 44.6, 45.0));
  const x = 120, y = 560, w = 840, h = 520;
  cartouche(x, y, w, h, a);
  txt('THE PAPER RIVER CUP', SW / 2, y + 82, '700 48px News', INK, 'center', 4, a);
  const rows = [
    ['SEMI 1', 'ICELAND', 'beat Germany at the rock'],
    ['SEMI 2', 'COLOMBIA', 'beat Poland at the whirlpool'],
    ['FINAL', 'COLOMBIA', 'beat Iceland in the narrows'],
  ];
  rows.forEach(([r, wn, how], i) => {
    const k = ss(seg(t, 45.0 + i * 0.25, 45.25 + i * 0.25));
    const yy = y + 160 + i * 96;
    txt(r, x + 60, yy, '500 30px Plex', INK, 'left', 2, k);
    txt(wn, x + 250, yy, '700 40px News', i === 2 ? VERM : INK, 'left', 3, k);
    txt(how, x + 250, yy + 36, 'italic 500 28px News', INK, 'left', 0, k * 0.85);
  });
  const k = ss(seg(t, 45.9, 46.2));
  txt('Which country races next?', SW / 2, y + 465, 'italic 600 40px News', VERM, 'center', 0, k);
  reg('end', 'THE PAPER RIVER CUP SEMI 1 ICELAND beat Germany at the rock SEMI 2 COLOMBIA beat Poland at the whirlpool FINAL COLOMBIA beat Iceland in the narrows', x, y, x + w, y + h - 80, true);
  reg('endq', 'Which country races next?', x, y + 420, x + w, y + h);
  // comment hint
  const k2 = ss(seg(t, 46.4, 46.7));
  halo('comment below ↓', SW / 2, 1240, '500 36px Plex', 'center', 3, k2);
  txt('comment below ↓', SW / 2, 1240, '500 36px Plex', INK, 'center', 3, k2);
  reg('endc', 'comment below ↓', SW / 2 - 200, 1200, SW / 2 + 200, 1250);
}

// ------------------------------------------------------------------ boats & race overlays
function boatsAndRace(t) {
  const appear = (t0) => ss(seg(t, t0, t0 + 0.4));
  const vis = (n) => {
    if (n === 'Germany' || n === 'Iceland') return 1;
    return 1;
  };
  const drawn = {};
  const order = ['Germany', 'Iceland', 'Poland', 'Colombia'];
  for (const n of order) {
    const a = appear(1.0 + order.indexOf(n) * 0.15) * vis(n);
    const out = (n === 'Germany' && t > 20.8) || (n === 'Poland' && t > 31.2);
    if (out) continue;
    drawn[n] = drawBoat(n, t, a);
  }
  // name tags: hook, semis, final
  const tagA = (n) => {
    if (t < 4.6) return ss(seg(t, 1.4 + 0.15 * ['Iceland', 'Germany', 'Poland', 'Colombia'].indexOf(n), 1.8 + 0.15 * ['Iceland', 'Germany', 'Poland', 'Colombia'].indexOf(n)));
    if (n === 'Iceland' || n === 'Germany') return ss(seg(t, 9.6, 10.0)) * (1 - ss(seg(t, 19.6, 20.0))) + (n === 'Iceland' ? ss(seg(t, 31.0, 31.4)) * (1 - ss(seg(t, 43.4, 43.8))) : 0);
    return ss(seg(t, 21.0, 21.4)) * (1 - ss(seg(t, 30.4, 30.8))) + (n === 'Colombia' ? ss(seg(t, 31.0, 31.4)) * (1 - ss(seg(t, 43.4, 43.8))) : 0);
  };
  const side = { Iceland: -1, Germany: 1, Colombia: 1, Poland: -1 };
  for (const n in drawn) {
    const a = tagA(n);
    if (a > 0.02) {
      const [sx, sy, S] = drawn[n];
      let sd = side[n];
      if (t > 31 && n === 'Iceland') sd = -1;
      if (t > 31 && n === 'Colombia') sd = 1;
      nameTag(n, sx, sy, S, a, sd);
    }
  }
  // readings (knots) during the races
  const rd = (n, t0, t1) => ss(seg(t, t0, t0 + 0.3)) * (1 - ss(seg(t, t1 - 0.3, t1)));
  const R = [['Iceland', 10.2, 19.6], ['Germany', 10.2, 19.6], ['Colombia', 21.6, 30.4], ['Poland', 21.6, 30.4], ['Iceland', 31.6, 40.2], ['Colombia', 31.6, 40.2]];
  for (const [n, t0, t1] of R) {
    if (!drawn[n]) continue;
    const a = rd(n, t0, t1);
    if (a < 0.02) continue;
    const [sx, sy, S] = drawn[n];
    reading(n, t, sx, sy, S, a, t > 31 ? (n === 'Iceland' ? -1 : 1) : side[n]);
  }
  // verdict stamps
  if (t > 17.0 && t < 20.6) {
    const k = 1 - ss(seg(t, 20.3, 20.6));
    g.save(); g.globalAlpha = k; stamp('ICELAND ✓', 'THROUGH TO THE FINAL', SW / 2, 300, 17.0, t, VERM, 600); g.restore();
  }
  if (t > 16.2 && t < 20.2) {
    const k = 1 - ss(seg(t, 19.8, 20.2));
    const p = boatPos('Germany', t), [sx, sy] = proj(p[0], p[1]);
    g.save(); g.globalAlpha = k * ss(seg(t, 16.2, 16.5));
    halo('GERMANY · OUT', sx, sy - 120, '700 34px Plex', 'center', 3); txt('GERMANY · OUT', sx, sy - 120, '700 34px Plex', INK, 'center', 3);
    g.restore();
    reg('ger-out', 'GERMANY · OUT', sx - 150, sy - 150, sx + 150, sy - 110, true);
  }
  if (t > 27.4 && t < 30.95) {
    const k = 1 - ss(seg(t, 30.7, 30.95));
    g.save(); g.globalAlpha = k; stamp('COLOMBIA ✓', 'THROUGH TO THE FINAL', SW / 2, 300, 27.4, t, VERM, 620); g.restore();
  }
  if (t > 26.0 && t < 30.8) {
    const k = (1 - ss(seg(t, 30.4, 30.8))) * ss(seg(t, 26.0, 26.3));
    const [sx, sy] = proj(WORLD.VORTEX[0], WORLD.VORTEX[1] - 130);
    g.save(); g.globalAlpha = k;
    halo('POLAND · CAUGHT', sx, sy, '700 34px Plex', 'center', 3); txt('POLAND · CAUGHT', sx, sy, '700 34px Plex', INK, 'center', 3);
    g.restore();
    reg('pol-out', 'POLAND · CAUGHT', sx - 160, sy - 30, sx + 160, sy + 10, true);
  }
  if (t > 31.0 && t < 34.8) {
    const k = ss(seg(t, 31.0, 31.3)) * (1 - ss(seg(t, 34.4, 34.8)));
    stamp('THE FINAL', 'ICELAND vs COLOMBIA', SW / 2, 260, 31.0, t, INK, 600);
    g.save(); g.globalAlpha = 1; g.restore();
    if (k < 1) { /* fade handled by cartouche lifetime */ }
  }
  if (t > 40.13) {
    const k = 1 - ss(seg(t, 44.0, 44.4));
    if (k > 0) { g.save(); g.globalAlpha = k; stamp('COLOMBIA WINS', 'CHAMPION OF THE PAPER RIVER', SW / 2, 330, 40.13, t, VERM, 760); g.restore(); }
  }
}

// ------------------------------------------------------------------ frame
function render(t) {
  TX = [];
  setTime(t);
  setCam(camAt(t));
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.fillStyle = PAPER; g.fillRect(0, 0, SW, SH);
  // the printed world fades in during the hook
  const gA = ss(seg(t, 0.6, 2.2));
  if (gA > 0) {
    worldXf(); g.globalAlpha = gA; g.imageSmoothingQuality = 'high';
    g.fillStyle = 'rgb(218,198,158)'; g.fillRect(-3000, -3000, W + 6000, H + 6000);
    g.fillStyle = 'rgb(232,224,202)'; g.fillRect(-3000, -3000, W + 6000, 3000 + 200);
    g.drawImage(ground, 0, 0, W, H);
    g.globalAlpha = 1; g.setTransform(1, 0, 0, 1, 0, 0);
  }
  drawFirstLine(t);
  setTime(t);
  drawField(t, 1);
  boatsAndRace(t);
  hookTitle(t);
  legend(t);
  bracketLabels(t);
  bracketCard(t);
  subtitle(t);
  g.drawImage(fibre, 0, 0);
}

window.DUR = DUR;
window.render = render;
window.TEXTS = (t) => { render(t); return TX; };

// sound / cue events: the current on screen every 0.1 s + story events
function buildEvents() {
  const ev = [];
  for (let t = 0; t <= DUR; t += 0.1) {
    setTime(t); setCam(camAt(t));
    let sum = 0, n = 0, mx = 0, px = 0;
    for (let i = 0; i < 9; i++) for (let j = 0; j < 16; j++) {
      const [x, y] = unproj((i + 0.5) * SW / 9, (j + 0.5) * SH / 16);
      if (x < 0 || y < 0 || x > W || y > H) continue;
      const f = field(x, y);
      if (f[2] < 0) continue;
      const m = Math.hypot(f[0], f[1]);
      sum += m; n++;
      if (m > mx) { mx = m; px = (i + 0.5) / 9 * 2 - 1; }
    }
    const appear = t < 3 ? ss(seg(t, 0.5, 2.5)) : 1;
    ev.push({ t: +t.toFixed(2), type: 'w', mean: +(n ? sum / n * appear : 0).toFixed(3), max: +(mx * appear).toFixed(3), pan: +px.toFixed(2), vort: +vstr(t).toFixed(3) });
  }
  const E = (t, type, o = {}) => ev.push({ t, type, ...o });
  E(0.05, 'pen'); E(0.25, 'stamp', { soft: 1 });
  for (let i = 0; i < 4; i++) E(1.0 + i * 0.15, 'drop', { i });
  E(3.9, 'whoosh', { d: 1.6 });
  E(4.8, 'paper'); for (let i = 0; i < 7; i++) E(5.0 + i * 0.16, 'row', { i });
  E(5.3, 'label', { i: 0 }); E(5.7, 'label', { i: 1 }); E(6.1, 'label', { i: 2 }); E(6.5, 'label', { i: 3 });
  E(8.4, 'whoosh', { d: 1.4 }); E(9.4, 'start'); E(20.4, 'start');
  // Germany meets the slack water at the rock
  const G = BOATS.Germany; let tStall = 15;
  for (let i = 1; i < G.length; i++) if (G[i][2] === G[i - 1][2] && G[i][0] > 12) { tStall = G[i][0]; break; }
  E(tStall, 'thump');
  E(17.0, 'stamp'); E(17.0, 'through');
  E(19.6, 'whoosh', { d: 1.4 });
  E(25.6, 'gurgle'); E(26.8, 'sling'); E(27.4, 'stamp'); E(27.4, 'through');
  E(30.2, 'whoosh', { d: 1.6 }); E(31.0, 'stamp', { soft: 1 });
  // overtake
  const I = BOATS.Iceland, Cc = BOATS.Colombia;
  let tOv = 37.8;
  for (let t = 32; t < 42; t += 1 / 30) { if (boatPos('Colombia', t)[1] < boatPos('Iceland', t)[1] - 10) { tOv = t; break; } }
  E(+tOv.toFixed(2), 'overtake');
  E(T.FIN, 'finish'); E(T.FIN, 'stamp');
  E(43.4, 'whoosh', { d: 3.0 }); E(44.6, 'paper'); for (let i = 0; i < 3; i++) E(45.0 + i * 0.25, 'row', { i: i + 2 });
  E(45.9, 'ending');
  for (const v of VOICE) E(v.t, 'voice', { id: v.id });
  ev.sort((a, b) => a.t - b.t);
  return ev;
}

(async () => {
  await Promise.all([document.fonts.load('700 40px News'), document.fonts.load('italic 500 40px News'), document.fonts.load('500 30px Plex')]);
  buildGround();
  buildFibre();
  window.EV = buildEvents();
  window.READY = true;
})();
