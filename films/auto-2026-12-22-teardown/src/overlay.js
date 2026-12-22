// Labels anchored to 3D points, dimension lines, title lines, subtitles. All numbers are read from parts.json.
import * as THREE from 'three';
import { clamp, seg, ss, eo } from '/core/lib.js';
import { LBL, NAME_T } from './timeline.js';
const W = 1080, H = 1920, g = document.getElementById('ov').getContext('2d');
const SANS = '"Inter", sans-serif', MONO = '"JBMono", monospace', INK = '#f1efe9', DIM = 'rgba(241,239,233,.68)', ACC = '#58d3ff', LINE = 'rgba(241,239,233,.75)';
let CUES = [], P, D, texts = [], CAM; const v3 = new THREE.Vector3();
export async function initOverlay(p, d) { P = p; D = d; CUES = await (await fetch('cues.json')).json(); }
export const overlayTexts = () => texts;
const proj = (x, y, z) => { v3.set(x, y, z).project(CAM); return [(v3.x + 1) / 2 * W, (1 - v3.y) / 2 * H]; };
const fade = (t, a, d = .25) => ss(seg(t, a, a + d)), win = (t, a, b, d = .25) => Math.min(fade(t, a, d), 1 - fade(t, b - d, d));
const shadow = (on = 1) => { g.shadowColor = `rgba(0,0,0,${.85 * on})`; g.shadowBlur = 14 * on; };
const reg = (id, text, x0, y0, x1, y1, pass) => texts.push({ id, text, x0: Math.max(0, x0), y0, x1: Math.min(W, x1), y1, ...(pass ? { pass: true } : {}) });
function text(id, s, x, y, font, col, al, a = 1, pass = false) { if (a <= .01) return 0; g.globalAlpha = a; g.font = font; g.textAlign = al; g.fillStyle = col; shadow(); g.fillText(s, x, y); shadow(0); const w = g.measureText(s).width, x0 = al === 'center' ? x - w / 2 : al === 'right' ? x - w : x; if (a > .99) reg(id, s, x0, y - 40, x0 + w, y + 10, pass); return w; }
function leader(a, pts) { g.globalAlpha = a; g.strokeStyle = LINE; g.lineWidth = 2; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke(); g.fillStyle = INK; g.beginPath(); g.arc(...pts[0], 4.5, 0, 7); g.fill(); }
function column(t, id, t0, t1, a, x, y, idx, name, lines) {      // index / name / specs, leader from the part
  const al = win(t, t0, t1), k = eo(seg(t, t0, t0 + .35)); if (al <= 0) return;
  const ex = x - 40, L1 = Math.hypot(ex - a[0], y - a[1]) , p = [a, [a[0] + (ex - a[0]) * k, a[1] + (y - a[1]) * k]]; if (k > .98) p.push([x - 12, y]); leader(al, p);
  const dx = (1 - k) * 10; text(id + 'i', idx, x + dx, y - 4, `600 28px ${MONO}`, ACC, 'left', al, true); const iw = idx ? 48 : 0;
  text(id, name, x + iw + dx, y + 2, `600 42px ${SANS}`, INK, 'left', al * k);
  lines.forEach((l, i) => text(id + 's' + i, l, x + iw + dx, y + 46 + i * 40, `500 30px ${MONO}`, DIM, 'left', al * k)); }
function dim(t, id, t0, t1, A, B, s, side) {
  const al = win(t, t0, t1), k = eo(seg(t, t0, t0 + .5)); if (al <= 0) return; const a = proj(...A), b = proj(...B), mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
  g.globalAlpha = al; g.strokeStyle = ACC; g.lineWidth = 2.6; g.beginPath(); g.moveTo(mx + (a[0] - mx) * k, my + (a[1] - my) * k); g.lineTo(mx + (b[0] - mx) * k, my + (b[1] - my) * k); g.stroke();
  let an = Math.atan2(b[1] - a[1], b[0] - a[0]); for (const p of [a, b]) { g.save(); g.translate(...p); g.rotate(an + Math.PI / 2); g.beginPath(); g.moveTo(-11 * k, 0); g.lineTo(11 * k, 0); g.stroke(); g.restore(); }
  if (an > Math.PI / 2) an -= Math.PI; if (an < -Math.PI / 2) an += Math.PI; g.save(); g.translate(mx, my); g.rotate(an); g.font = `600 34px ${MONO}`; const w = g.measureText(s).width;
  g.globalAlpha = al * fade(t, t0 + .3); g.fillStyle = 'rgba(14,15,17,.78)'; g.fillRect(-w / 2 - 12, side * 32 - 24, w + 24, 48); g.fillStyle = INK; g.textAlign = 'center'; g.fillText(s, 0, side * 32 + 12); g.restore();
  if (al > .99) reg(id, s, mx - w / 2, my - 50, mx + w / 2, my + 50); }
function tag(s, x, y, a, o = {}) {       // country name on a leader above (or outside) its marble
  if (a <= .01) return; const { dx = 0, dy = -62, col = INK, size = 36 } = o; const tx = clamp(x + dx, 120, W - 120), ty = y + dy;
  g.globalAlpha = a * .8; g.strokeStyle = LINE; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(tx, ty + (dy < 0 ? 10 : -34)); g.stroke();
  g.font = `650 ${size}px ${SANS}`; const w = g.measureText(s).width; g.globalAlpha = a * .62; g.fillStyle = '#0e0f11'; g.beginPath(); g.roundRect(tx - w / 2 - 12, ty - size + 1, w + 24, size + 14, 8); g.fill();
  text('tag' + s, s, tx, ty + 2, `650 ${size}px ${SANS}`, col, 'center', a, true); }
function plateBox(cx, y, hw, h, a) { g.globalAlpha = a; g.fillStyle = '#0e0f11'; g.beginPath(); g.roundRect(cx - hw, y, hw * 2, h, 18); g.fill(); }
function wash(cy, rx, ry, a) { g.save(); g.globalAlpha = a; g.translate(W / 2, cy); g.scale(rx, ry); const r = g.createRadialGradient(0, 0, 0, 0, 0, 1); r.addColorStop(0, 'rgba(10,11,13,.82)'); r.addColorStop(.55, 'rgba(10,11,13,.6)'); r.addColorStop(1, 'rgba(10,11,13,0)'); g.fillStyle = r; g.beginPath(); g.arc(0, 0, 1, 0, 7); g.fill(); g.restore(); }
const title = (t, id, t0, t1, a, b) => { const k = win(t, t0, t1, .22); if (k <= 0) return; g.font = `700 66px ${SANS}`; plateBox(W / 2, 252, g.measureText(b).width / 2 + 34, 146, k * .66); text(id + 'a', a, W / 2, 300, `600 34px ${MONO}`, ACC, 'center', k); text(id, b, W / 2, 372, `700 66px ${SANS}`, INK, 'center', k); };
export function drawOverlay(t, cam, balls, Mo) {
  CAM = cam; texts = []; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.textBaseline = 'alphabetic';
  const T = D.T, bp = i => { const p = balls[i].position; return proj(p.x, p.y + P.ball_d * .35, p.z); }, N = D.names.map(s => s.toUpperCase());
  // titles
  title(t, 'hook', -.3, 4.3, '8 COUNTRIES', 'Only 1 gets out');
  title(t, 'r1', 15.9, 19.0, 'ROUND 1', '8 marbles, 4 holes'); title(t, 'r2', 22.7, 26.2, 'ROUND 2', '4 marbles, 2 holes'); title(t, 'r3', 30.9, 34.2, 'FINAL', '2 marbles, 1 hole');
  title(t, 'win', D.land + .1, 39.15, 'SURVIVOR', 'Mexico'); title(t, 'ask', 44.7, 48.8, 'WHO PLAYS NEXT?', 'Comment your country');
  // names round the wheel, as they are spoken
  const c0 = proj(0, Mo.wheel.position.y + 10, 0), ring = (i, a, col) => { const p = bp(i), up = p[1] < c0[1] ? -1 : 1, d = p[0] - c0[0]; tag(N[i], p[0], p[1], a, { dx: d * .28, dy: up < 0 ? -78 - 40 * (1 - Math.min(1, Math.abs(d) / 160)) : 128 + 46 * (1 - Math.min(1, Math.abs(d) / 160)), col, size: 34 }); };
  if (t < 11.6) N.forEach((_, i) => ring(i, win(t, NAME_T[i], 11.5, .2)));
  const inn = D.t0.map(e => e[0]); if (t > 18.4 && t < 20.2) N.forEach((_, i) => { if (!inn.includes(i)) ring(i, win(t, 18.7, 19.75, .15)); });
  // rounds 2 and 3: tags follow the marbles, pushed apart when they meet
  const follow = (ids, a) => { const q = ids.map(i => ({ i, p: bp(i) })).sort((u, v) => u.p[1] - v.p[1] || u.i - v.i); const L = q.map(o => [clamp(o.p[0], 120, W - 120), o.p[1] - 66]);
    for (let k = 0; k < 8; k++) for (let m = 0; m < q.length; m++) for (let n = m + 1; n < q.length; n++) { const dx = L[m][0] - L[n][0], dy = L[n][1] - L[m][1]; const ox = 210 - Math.abs(dx), oy = 58 - Math.abs(dy); if (ox > 0 && oy > 0) { const s = oy / 2 * Math.min(1, ox / 60); L[m][1] -= s; L[n][1] += s * .2; } }
    q.forEach((o, m) => tag(N[o.i], o.p[0], o.p[1], a(o.i), { dx: L[m][0] - o.p[0], dy: L[m][1] - o.p[1], col: INK })); };
  if (t > 19.6 && t < 29.4) follow(inn, i => { const d = D.tdrop.find(e => e[0] === i); return win(t, 19.9, d ? d[2] + .1 : 29.2, .2); });
  if (t > 29.4 && t < D.tw + 2) follow(D.fid, i => i === D.names.indexOf('Mexico') ? win(t, 29.8, D.tw + .05, .2) : win(t, 29.8, D.tw + .45, .2));
  // the three layers, and the stack as a scoreboard
  const at = (k, y) => { const r = P.outer_d / 2 * .99, A = Math.atan2(cam.position.x, cam.position.z) + 1.2; return proj(Math.sin(A) * r, Mo[k].position.y + y, Math.cos(A) * r); };
  const hd = `Ø ${P.wheel.hole_d} mm`, L = LBL.layers;
  [['wheel', '01', 'The wheel', `${P.wheel.holes.length} holes`], ['table', '02', 'The table', `${P.table.holes.length} holes`], ['funnel', '03', 'The funnel', '1 hole']].forEach(([k, i, n, s], j) => { const a = at(k, 8); column(t, 'lay' + j, L[0] + j * .15, L[1], a, 660, a[1] - 40, i, n, [s]); });
  if (t > L[0] && t < L[1]) { const y = at('base', 8)[1], k = win(t, L[0] + 1, L[1]); text('model1', 'Our own model,', 708, y - 10, `500 28px ${MONO}`, DIM, 'left', k, true); text('model2', 'made for this film', 708, y + 28, `500 28px ${MONO}`, DIM, 'left', k, true); }
  const O = LBL.out, outs = i => N.filter((_, j) => !inn.includes(j)), lost2 = inn.filter(i => !D.fid.includes(i)).map(i => N[i]);
  const rows = [['wheel', 'x4', 'Out', N.filter((_, j) => !inn.includes(j))], ['table', 'x2', 'Out', lost2], ['funnel', 'x1', 'Out', ['INDIA']], ['base', '', 'Mexico', []]];
  rows.forEach(([k, i, n, ls], j) => { const a0 = O[0] + j * .22, al = win(t, a0, O[1]); if (al <= 0) return; const a = at(k, 8), y = a[1] - (k === 'wheel' ? 90 : 20), x = 660, kk = eo(seg(t, a0, a0 + .35)); leader(al, [a, [x - 14, y - 12]]);
    if (k === 'base') text('o' + j, 'MEXICO', x, y, `700 48px ${SANS}`, ACC, 'left', al * kk, true); else ls.forEach((s, m) => text('o' + j + m, s, x, y + m * 44, `600 34px ${SANS}`, INK, 'left', al * kk, true)); });
  // dimensions on the closed machine
  const B = LBL.dim, R = P.outer_d / 2, hh = Object.values(P.modules).reduce((a, b) => a + b), A = Math.atan2(cam.position.x, cam.position.z), rx = Math.cos(A), rz = -Math.sin(A);
  dim(t, 'dimH', B[0] + .45, B[1] + .5, [rx * (R + 9), 0, rz * (R + 9)], [rx * (R + 9), hh, rz * (R + 9)], `${hh} mm`, 1);
  dim(t, 'dimW', B[0], B[1] + .5, [-rx * R, hh + 12, -rz * R], [rx * R, hh + 12, rz * R], `Ø ${P.outer_d} mm`, -1);
  // subtitles
  for (const c of CUES) { if (t < c.t0 || t > c.t1) continue; const k = win(t, c.t0, c.t1, .12), ws = c.text.split(' '); g.font = `600 50px ${SANS}`; let ls = [c.text];
    if (g.measureText(c.text).width > 900) { let best = 1e9; for (let i = 1; i < ws.length; i++) { const a = ws.slice(0, i).join(' '), b = ws.slice(i).join(' '), m = Math.max(g.measureText(a).width, g.measureText(b).width); if (m < best) { best = m; ls = [a, b]; } } }
    { const mw = Math.max(...ls.map(l => g.measureText(l).width)); wash(1584 - (ls.length - 1) * 32, mw * .5 + 150, 78 + 44 * ls.length, k); }
    ls.forEach((l, i) => text('sub' + i, l, W / 2, 1600 - (ls.length - 1 - i) * 64, `600 50px ${SANS}`, INK, 'center', k, true)); }
  g.globalAlpha = 1;
}
