// Simplified flag patches (drawn for this film) and body colours. Each marble carries the patch on six sides.
import * as THREE from 'three';
export const BODY = { Egypt: '#c58a3c', Vietnam: '#d3202a', Iraq: '#6b7078', Mexico: '#0c9a55', Netherlands: '#ff7414', India: '#2b55d8', Jamaica: '#f5c800', Pakistan: '#e9ece4' };
const S = 256;
const star = (g, x, y, r, rot = 0, n = 5) => { g.beginPath(); for (let i = 0; i < n * 2; i++) { const a = rot - Math.PI / 2 + i * Math.PI / n, q = i % 2 ? r * .39 : r; g.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } g.closePath(); g.fill(); };
const hs = (g, cs) => cs.forEach((c, i) => { g.fillStyle = c; g.fillRect(0, S * i / cs.length, S, S / cs.length + 1); });
const vs = (g, cs) => cs.forEach((c, i) => { g.fillStyle = c; g.fillRect(S * i / cs.length, 0, S / cs.length + 1, S); });
const DRAW = {
  Egypt: g => { hs(g, ['#ce1126', '#ffffff', '#111111']); g.fillStyle = '#c09300'; g.beginPath(); g.moveTo(128, 98); g.lineTo(150, 120); g.lineTo(140, 154); g.lineTo(116, 154); g.lineTo(106, 120); g.closePath(); g.fill(); },
  Vietnam: g => { g.fillStyle = '#e02128'; g.fillRect(0, 0, S, S); g.fillStyle = '#ffee00'; star(g, 128, 132, 80); },
  Iraq: g => { hs(g, ['#ce1126', '#ffffff', '#111111']); g.fillStyle = '#007a3d'; for (const x of [62, 113, 164]) g.fillRect(x, 116, 30, 24); },
  Mexico: g => { vs(g, ['#006847', '#ffffff', '#ce1126']); g.fillStyle = '#7a5427'; g.beginPath(); g.arc(128, 122, 22, 0, 7); g.fill(); g.strokeStyle = '#2e8b57'; g.lineWidth = 8; g.beginPath(); g.arc(128, 126, 32, .3, Math.PI - .3); g.stroke(); },
  Netherlands: g => hs(g, ['#ae1c28', '#ffffff', '#21468b']),
  India: g => { hs(g, ['#ff9933', '#ffffff', '#138808']); g.strokeStyle = '#000080'; g.lineWidth = 6; g.beginPath(); g.arc(128, 128, 32, 0, 7); g.stroke(); g.lineWidth = 2.5; for (let i = 0; i < 12; i++) { const a = i * Math.PI / 12; g.beginPath(); g.moveTo(128 - 32 * Math.cos(a), 128 - 32 * Math.sin(a)); g.lineTo(128 + 32 * Math.cos(a), 128 + 32 * Math.sin(a)); g.stroke(); } },
  Jamaica: g => { g.fillStyle = '#009b3a'; g.fillRect(0, 0, S, S); g.fillStyle = '#111'; for (const s of [0, 1]) { g.beginPath(); g.moveTo(s * S, 20); g.lineTo(128, 128); g.lineTo(s * S, S - 20); g.fill(); } g.strokeStyle = '#fed100'; g.lineWidth = 40; g.beginPath(); g.moveTo(0, 0); g.lineTo(S, S); g.moveTo(S, 0); g.lineTo(0, S); g.stroke(); },
  Pakistan: g => { g.fillStyle = '#01411c'; g.fillRect(0, 0, S, S); g.fillStyle = '#fff'; g.fillRect(0, 0, 70, S); g.beginPath(); g.arc(160, 132, 56, 0, 7); g.fill(); g.fillStyle = '#01411c'; g.beginPath(); g.arc(176, 118, 50, 0, 7); g.fill(); g.fillStyle = '#fff'; star(g, 186, 106, 20, .5); },
};
export function flagTexture(name) {
  const c = document.createElement('canvas'); c.width = c.height = S; const g = c.getContext('2d'); DRAW[name](g);
  g.strokeStyle = '#f6f3ea'; g.lineWidth = 12; g.beginPath(); g.arc(128, 128, 122, 0, 7); g.stroke();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; return t;
}
// cap: part of a sphere round +Y with a flat (top view) texture mapping; six of them, readable from every side
export function capGeometry(R, th = .62) {
  const g = new THREE.SphereGeometry(R, 40, 10, 0, Math.PI * 2, 0, th), p = g.attributes.position, uv = g.attributes.uv, m = R * Math.sin(th);
  for (let i = 0; i < p.count; i++) uv.setXY(i, .5 + p.getX(i) / m * .5, .5 - p.getZ(i) / m * .5);
  return g;
}
