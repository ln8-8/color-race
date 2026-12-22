// THE KNOCKOUT MACHINE: a marble machine taken apart. render(t) draws one frame; all motion comes from data/sim.json.
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';
import { makePost } from './post.js';
import { clamp, lerp, seg, ss, eio, track } from '/core/lib.js';
import { BODY, flagTexture, capGeometry } from './flags.js';
import { initOverlay, drawOverlay, overlayTexts } from './overlay.js';
import { CAM, VO, LBL, NAME_T } from './timeline.js';
const W = 1080, H = 1920, Q = new URLSearchParams(location.search), SSAA = Number(Q.get('ssaa') || 1), AO = Q.get('ao') !== '0';
const J = f => fetch(f).then(r => r.json());
const [P, D] = await Promise.all([J('parts.json'), J('data/sim.json')]);
window.DUR = D.dur; window.EV = [...D.ev];
VO.forEach(([id, t]) => EV.push({ t, type: 'voice', id }));
NAME_T.forEach((t, i) => EV.push({ t: +(t + .05).toFixed(2), type: 'tick', i }));
for (let i = 0; i < 3; i++) EV.push({ t: +(LBL.layers[0] + i * .15).toFixed(2), type: 'tick', i: 8 + i });
for (let i = 0; i < 4; i++) EV.push({ t: +(LBL.out[0] + i * .22).toFixed(2), type: 'tick', i: 8 + i });
for (let i = 0; i < 2; i++) EV.push({ t: +(LBL.dim[0] + i * .45).toFixed(2), type: 'pen' });
EV.sort((a, b) => a.t - b.t);

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(SSAA); renderer.setSize(W, H);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('stage').appendChild(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, W / H, 20, 4000);
const post = makePost(renderer, scene, camera, W, H, { ssaa: SSAA, ao: AO, aoRadius: 7, aoThickness: 6, aoScale: 1.5, aoAmt: .75 });
post.bloom.strength = .22; post.bloom.radius = .45; post.bloom.threshold = 1.7;
post.vig.uniforms.amt.value = .3; post.vig.uniforms.contrast.value = .08; post.vig.uniforms.warm.value = .1;
{ const c = document.createElement('canvas'); c.width = 540; c.height = 960; const g = c.getContext('2d'), r = g.createRadialGradient(270, 420, 30, 270, 460, 760);
  r.addColorStop(0, '#3a3c41'); r.addColorStop(.45, '#26282c'); r.addColorStop(1, '#0d0e10'); g.fillStyle = r; g.fillRect(0, 0, 540, 960);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; scene.background = t; }
const hdr = await new RGBELoader().loadAsync('/core/assets/polyhaven/photo_studio_loft_hall_2k.hdr'); hdr.mapping = THREE.EquirectangularReflectionMapping;
scene.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(hdr).texture; scene.environmentIntensity = .5; scene.environmentRotation = new THREE.Euler(0, 1.9, 0);
RectAreaLightUniformsLib.init();
const key = new THREE.DirectionalLight('#fff1e2', 1.9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -110, right: 110, top: 110, bottom: -110, near: 40, far: 900 }); key.shadow.bias = -.0004; key.shadow.normalBias = .25; key.shadow.radius = 4; scene.add(key, key.target);
const rim = new THREE.RectAreaLight('#dfe9ff', 5, 260, 120); scene.add(rim);
scene.add(new THREE.HemisphereLight('#d3dbe6', '#2a2620', .5));

// ---------- the machine, built from parts.json ----------
const RO = P.outer_d / 2, RI = P.inner_d / 2, FL = P.floor, R = P.ball_d / 2, mod = P.modules, Y0 = D.Y0;
const std = o => new THREE.MeshPhysicalMaterial(o);
const M = {
  shell: std({ color: '#d8d6cf', roughness: .55, clearcoat: .2, clearcoatRoughness: .5 }), dark: std({ color: '#3d4249', roughness: .5, metalness: .35, clearcoat: .25, clearcoatRoughness: .45 }),
  alu: std({ color: '#aeb4bb', roughness: .38, metalness: .85 }), wheel: std({ color: '#e4e1d8', roughness: .5, clearcoat: .3, clearcoatRoughness: .4 }),
  funnel: std({ color: '#c9ccd0', roughness: .42, metalness: .25, clearcoat: .4, clearcoatRoughness: .35, side: THREE.DoubleSide }), brass: std({ color: '#c39a55', roughness: .32, metalness: 1 }),
  acc: std({ color: '#35b9ea', roughness: .4, clearcoat: .5, emissive: '#1590c4', emissiveIntensity: .35 }),
  clear: std({ color: '#cfe3ee', roughness: .12, transparent: true, opacity: .13, depthWrite: false, side: THREE.DoubleSide, envMapIntensity: 1.6 }),
  mark: std({ color: '#565c64', roughness: .6 }), hole: std({ color: '#15171a', roughness: .8 }) };
const mesh = (g, m, y = 0) => { const o = new THREE.Mesh(g, m); o.position.y = y; o.castShadow = o.receiveShadow = true; return o; };
const pr = (a, r) => [Math.cos(a * Math.PI / 180) * r, Math.sin(a * Math.PI / 180) * r];
// plate: a disc with round holes ([x, z, r]); extruded along Y. Shape y = −z so the plate reads the same from above
function plate(rad, holes, h, bev = .5) {
  const s = new THREE.Shape(); s.absarc(0, 0, rad, 0, Math.PI * 2, false);
  for (const [x, z, r] of holes) { const p = new THREE.Path(); p.absarc(x, -z, r, 0, Math.PI * 2, true); s.holes.push(p); }
  const g = new THREE.ExtrudeGeometry(s, { depth: h - 2 * bev, bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelOffset: -bev, bevelSegments: 2, curveSegments: 72 });
  g.rotateX(-Math.PI / 2); g.translate(0, bev, 0); return g;
}
const clears = [];
function shell(g, h, gapFront = false) {      // clear wall + white lip
  const len = gapFront ? Math.PI * 2 - .44 : Math.PI * 2, st = gapFront ? .22 : 0;
  const c = new THREE.Mesh(new THREE.CylinderGeometry(RO - 1.5, RO - 1.5, h - FL - 2.4, 96, 1, true, st, len), M.clear); c.position.y = FL + (h - FL - 2.4) / 2; c.renderOrder = 5; g.add(c); clears.push(c);
  const lip = new THREE.LatheGeometry([[RI, 0], [RO, 0], [RO, 2], [RO - .5, 2.4], [RI + .5, 2.4], [RI, 2], [RI, 0]].map(p => new THREE.Vector2(...p)), 96); g.add(mesh(lip, M.shell, h - 2.4));
}
const Mo = {}; for (const k of ['base', 'funnel', 'table', 'wheel']) { Mo[k] = new THREE.Group(); scene.add(Mo[k]); }
// wheel: floor with four holes, a shutter ring under it, the eight-pocket wheel with its knob
const wheel = new THREE.Group(), shutter = new THREE.Group();
{ const hr = P.wheel.hole_d / 2, pk = P.wheel.pocket_r;
  Mo.wheel.add(mesh(plate(RO, P.wheel.holes.map(k => [...pr(45 * k, pk), hr]), FL), M.dark)); shell(Mo.wheel, mod.wheel);
  for (const k of P.wheel.holes) { const [x, z] = pr(45 * k, pk), t = mesh(new THREE.TorusGeometry(hr + .5, .5, 8, 48), M.acc, FL); t.rotation.x = Math.PI / 2; t.position.x = x; t.position.z = z; Mo.wheel.add(t); }
  shutter.add(mesh(plate(RI - 2, P.wheel.holes.map(k => [...pr(45 * k, pk), hr + .4]), 1.2, .2), M.acc, -1.4)); Mo.wheel.add(shutter);
  wheel.add(mesh(plate(RI - 1, [...Array(8)].map((_, k) => [...pr(45 * k, pk), R + 1]), 6, .8), M.wheel, FL + .4));
  wheel.add(mesh(new THREE.CylinderGeometry(9, 10, 7, 48), M.alu, FL + 9)); wheel.add(mesh(new THREE.CylinderGeometry(6.5, 7, 5, 48), M.acc, FL + 14.5));
  const arm = mesh(new THREE.BoxGeometry(20, 2.2, 3.4), M.alu, FL + 13); wheel.add(arm); Mo.wheel.add(wheel); }
// table: plate with two holes and five brass pins; plugs slide up when a hole has been used
const plugs = [];
{ const hr = P.table.hole_d / 2, hs = P.table.holes.map(h => [...pr(...h), hr]);
  Mo.table.plateG = new THREE.Group(); Mo.table.add(Mo.table.plateG); const G = Mo.table.plateG;
  G.add(mesh(plate(RI - .6, hs, FL), M.dark)); Mo.table.add(mesh(new THREE.LatheGeometry([[RI, 0], [RO, 0], [RO, FL], [RI, FL], [RI, 0]].map(p => new THREE.Vector2(...p)), 96), M.shell)); shell(Mo.table, mod.table);
  for (const [x, z] of hs) { const t = mesh(new THREE.TorusGeometry(hr + .7, .7, 8, 48), M.acc, FL); t.rotation.x = Math.PI / 2; t.position.x = x; t.position.z = z; G.add(t);
    const p = mesh(new THREE.CylinderGeometry(hr - .3, hr - .3, 2, 48), M.acc, -4); p.position.x = x; p.position.z = z; G.add(p); plugs.push(p); }
  for (const [a, r, rr] of P.table.pins) { const [x, z] = pr(a, r), p = mesh(new THREE.CylinderGeometry(rr * .92, rr, 13, 32), rr > 3 ? M.alu : M.brass, FL + 6.5); p.position.x = x; p.position.z = z; G.add(p); const c = mesh(new THREE.SphereGeometry(rr * .92, 24, 12), rr > 3 ? M.alu : M.brass, FL + 13); c.position.x = x; c.position.z = z; G.add(c); } }
// funnel: the lathe profile of the simulation, twelve engraved marks so its turning can be seen, two retracting pegs, throat plug
const rotor = new THREE.Group(), pegs = []; let throat;
{ const pf = D.fprofile, pts = pf.map(p => new THREE.Vector2(...p)); pts.push(new THREE.Vector2(RI, pf.at(-1)[1] - 2)); pts.unshift(new THREE.Vector2(P.funnel.throat_d / 2, 0));
  rotor.add(mesh(new THREE.LatheGeometry(pts, 128), M.funnel)); shell(Mo.funnel, mod.funnel);
  Mo.funnel.add(mesh(new THREE.LatheGeometry([[RO - 7, 0], [RO, 0], [RO, FL], [RO - 7, FL], [RO - 7, 0]].map(p => new THREE.Vector2(...p)), 96), M.shell));
  const hAt = r => { for (let i = 1; i < pf.length; i++) if (r <= pf[i][0]) return lerp(pf[i - 1][1], pf[i][1], (r - pf[i - 1][0]) / (pf[i][0] - pf[i - 1][0])); return pf.at(-1)[1]; };
  for (let i = 0; i < 12; i++) { const vs = [], ix = [], a0 = i * Math.PI / 6; for (let k = 0; k <= 16; k++) { const r = lerp(16, 53, k / 16), a = a0 + (53 - r) * .012; for (const s of [-1, 1]) { const w = s * (.35 + r * .012); vs.push(Math.cos(a) * r - Math.sin(a) * w, hAt(r) + .22, Math.sin(a) * r + Math.cos(a) * w); } if (k) { const b = k * 2; ix.push(b - 2, b - 1, b, b - 1, b + 1, b); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(vs, 3)); g.setIndex(ix); g.computeVertexNormals(); const m = new THREE.Mesh(g, M.mark.clone()); m.material.side = THREE.DoubleSide; m.receiveShadow = true; rotor.add(m); }
  for (const [a, r] of P.table.holes) for (const d of [-13, 13]) { const rr = r - 9, [x, z] = pr(a + d, rr), p = mesh(new THREE.CylinderGeometry(1.3, 1.3, 12, 20), M.acc); p.position.set(x, hAt(rr) + 3, z); p.userData.y = hAt(rr) + 3; rotor.add(p); pegs.push(p); }
  const t = mesh(new THREE.TorusGeometry(P.funnel.throat_d / 2 + .4, .7, 8, 48), M.acc, P.funnel.throat_h); t.rotation.x = Math.PI / 2; rotor.add(t);
  throat = mesh(new THREE.CylinderGeometry(9.7, 9.7, 1.6, 48), M.acc, -6); Mo.funnel.add(throat); Mo.funnel.add(rotor); }
// base: solid floor, a shallow cup ring, clear wall open at the front
{ Mo.base.add(mesh(plate(RO, [], FL), M.dark)); shell(Mo.base, mod.base, true); const t = mesh(new THREE.TorusGeometry(9, .9, 10, 64), M.acc, FL + .1); t.rotation.x = Math.PI / 2; Mo.base.add(t);
  Mo.base.add(mesh(new THREE.CylinderGeometry(20, 21, .8, 64), M.alu, FL)); const ramp = mesh(new THREE.BoxGeometry(20, .3, 40), M.dark, FL + .1); ramp.position.z = 38; Mo.base.add(ramp); }
const ground = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.ShadowMaterial({ opacity: .45 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
// marbles
const balls = D.names.map(n => { const g = new THREE.Group(); g.add(mesh(new THREE.SphereGeometry(R, 48, 32), std({ color: BODY[n], roughness: .22, clearcoat: 1, clearcoatRoughness: .08 })));
  const m = std({ map: flagTexture(n), roughness: .25, clearcoat: 1, clearcoatRoughness: .08 }), cg = capGeometry(R + .03, .74);
  for (const r of [[0, 0, 0], [Math.PI, 0, 0], [Math.PI / 2, 0, 0], [-Math.PI / 2, 0, 0], [0, 0, -Math.PI / 2], [0, 0, Math.PI / 2]]) { const c = new THREE.Mesh(cg, m); c.rotation.set(...r); c.receiveShadow = true; g.add(c); } scene.add(g); return g; });
if (post.dof.ao) { const ao = post.dof.ao, r0 = ao.render.bind(ao); ao.render = (...a) => { clears.forEach(c => c.visible = false); ground.visible = false; r0(...a); clears.forEach(c => c.visible = true); ground.visible = true; }; }

// ---------- time ----------
const smp = (arr, t) => { const x = clamp(t * D.hz, 0, arr.length - 1), i = Math.floor(x); return [arr[i], arr[Math.min(arr.length - 1, i + 1)], x - i]; };
const num = (arr, t) => { const [a, b, f] = smp(arr, t); return a + (b - a) * f; };
const qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), cam = track(CAM.map(k => [k[0], k.slice(1)]));
await initOverlay(P, D);
window.render = t => {
  for (const k of ['wheel', 'table', 'funnel']) Mo[k].position.y = Y0[k] + num(D.off[k], t);
  wheel.rotation.y = -num(D.spin, t); rotor.rotation.y = -num(D.phi, t);
  shutter.rotation.y = lerp(Math.PI / 8, 0, eio(seg(t, D.T.shut1, D.T.shut1 + .28))) + 0;
  { const [a, b, f] = smp(D.tilt, t), G = Mo.table.plateG; G.rotation.set(0, 0, 0); G.rotation.z = -(a[0] + (b[0] - a[0]) * f); G.rotation.x = (a[1] + (b[1] - a[1]) * f); }
  D.tdrop.forEach(([, h, td]) => { plugs[h].position.y = lerp(-4, FL - 1.02, eio(seg(t, td + .3, td + .55))); });
  throat.position.y = lerp(-6, P.funnel.throat_h - 1, eio(seg(t, D.tw + .3, D.tw + .55)));
  pegs.forEach(p => { p.position.y = p.userData.y - 14 * eio(seg(t, D.T.rel - .06, D.T.rel + .1)); });
  { const [a, b, f] = smp(D.pos, t), [c, d] = smp(D.q, t); balls.forEach((g, i) => { g.position.set(...[0, 1, 2].map(k => a[i * 3 + k] + (b[i * 3 + k] - a[i * 3 + k]) * f)); qa.set(c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3], c[i * 4]); qb.set(d[i * 4 + 1], d[i * 4 + 2], d[i * 4 + 3], d[i * 4]); g.quaternion.copy(qa).slerp(qb, f); }); }
  const [az, el, dist, tx, ty, tz, sx, sy] = cam(t), A = az * Math.PI / 180, E = el * Math.PI / 180;
  camera.position.set(tx + dist * Math.cos(E) * Math.sin(A), ty + dist * Math.sin(E), tz + dist * Math.cos(E) * Math.cos(A)); camera.lookAt(tx, ty, tz);
  camera.setViewOffset(W, H, sx, sy, W, H); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  post.dof.focus = dist; post.dof.aper = 1500; post.dof.maxCoc = 9;
  const la = A - .85, wide = seg(dist, 600, 1200), lh = lerp(ty, 190, wide);
  Object.assign(key.shadow.camera, { left: -lerp(100, 130, wide), right: lerp(100, 130, wide), top: lerp(110, 270, wide), bottom: -lerp(110, 270, wide) }); key.shadow.camera.updateProjectionMatrix();
  key.target.position.set(0, lh, 0); key.position.set(220 * Math.sin(la), lh + 300, 220 * Math.cos(la));
  rim.position.set(230 * Math.sin(A + 2.6), ty + 110, 230 * Math.cos(A + 2.6)); rim.lookAt(0, ty, 0);
  if (!Q.has('nogl')) post.composer.render(); drawOverlay(t, camera, balls, Mo);
};
window.TEXTS = () => overlayTexts();
await document.fonts.ready; window.render(Number(Q.get('t') || 0)); window.READY = true;
