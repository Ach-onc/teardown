// The parts kit: things that turn up inside everything, built once with care. The AI only says where they go and how big they are.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { polyDist } from './casing.js';
import { surface } from './surface.js';
const { PI, cos, sin, min, max, abs, hypot, round } = Math;
export const random = seed => { let s = 7; for (const c of String(seed)) s = (s * 31 + c.charCodeAt(0)) % 2147483647; return () => (s = s * 16807 % 2147483647) / 2147483647; };

// --- profiles with softened corners: a hard edge never catches the light, and that is what makes a model look like a toy
export function soften(p, r) {
  const v = p.map(([x, y]) => new THREE.Vector2(max(0, x), y)).filter((q, i, a) => !i || q.distanceTo(a[i - 1]) > 1e-3), out = [];
  v.forEach((q, i) => { const a = v[i - 1], b = v[i + 1]; if (!a || !b) return out.push(q); const u = a.clone().sub(q), w = b.clone().sub(q), t = min(r, u.length() * .45, w.length() * .45); u.setLength(t); w.setLength(t); for (let k = 0; k <= 5; k++) { const s = k / 5; out.push(q.clone().addScaledVector(u, (1 - s) ** 2).addScaledVector(w, s * s)); } });
  return out;
}
export function turned(p, r = .5, seg = 96, knurl = 0) {
  const g = new THREE.LatheGeometry(soften(p, r), knurl ? knurl * 6 : seg), P = g.attributes.position; if (!knurl) return g;
  let R = 0; for (let i = 0; i < P.count; i++) R = max(R, hypot(P.getX(i), P.getZ(i)));
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), z = P.getZ(i), q = hypot(x, z), w = max(0, min(1, (q - R * .93) / (R * .05))); if (w) { const k = 1 - w * min(.03, .22 / R) * (.5 + .5 * cos(Math.atan2(z, x) * knurl)); P.setX(i, x * k); P.setZ(i, z * k); } }
  g.computeVertexNormals(); return g;
}
const canvas = (w, h, draw, srgb = true) => { const c = document.createElement('canvas'); c.width = max(2, round(w)); c.height = max(2, round(h)); draw(c.getContext('2d'), c.width, c.height); const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const FONT = '600 100px "Segoe UI",Arial,sans-serif';
export function label(text, height, color = '#ffffff') {
  const t = canvas(64 * max(1.2, text.length * .72 + .4), 80, (c, w, h) => { c.font = FONT.replace('100', '62'); c.fillStyle = color; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, w / 2, h / 2 + 3, w); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(height * t.image.width / t.image.height, height), new THREE.MeshPhysicalMaterial({ map: t, transparent: true, roughness: .4, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, depthWrite: false })); m.userData.decal = true; return m;
}
const mesh = (g, m) => new THREE.Mesh(g, m), at = (m, x, y, z) => (m.position.set(x, y, z), m);

// --- circuit board: solder mask, traces, holes and lettering drawn on, small components standing up from it
export function board(outline, holes, depth, slab, color, busy, seed) {
  const rnd = random(seed), box = new THREE.Box2().setFromPoints(outline), w = box.max.x - box.min.x, h = box.max.y - box.min.y, px = min(26, 2600 / max(w, h)), g = slab(outline, holes, depth, .12), group = new THREE.Group();
  const free = (x, y, r, list) => polyDist(outline, x, y) < -r - .8 && !list.some(b => x > b[0] - r && x < b[2] + r && y > b[1] - r && y < b[3] + r);
  const base = new THREE.Color(color || '#14532d'); { const q = {}; base.getHSL(q); base.setHSL(q.h, min(.75, q.s), min(.055, max(.03, q.l))); }
  const tone = k => '#' + base.clone().multiplyScalar(k).getHexString(), small = { silver: [], black: [], tan: [] };
  const face = side => {
    const list = busy.filter(b => b.side === side).map(b => b.rect), spots = [], tries = min(900, w * h / 6);
    for (let i = 0; i < tries && spots.length < min(150, w * h / 42); i++) { const big = rnd() < .08, x = box.min.x + round(rnd() * w / 1.27) * 1.27, y = box.min.y + round(rnd() * h / 1.27) * 1.27, s = big ? [3.4, 2.6, 1.6] : rnd() < .5 ? [1.6, .8, .45] : [1.6, .85, .8], turn = rnd() < .5; if (!free(x, y, big ? 2.4 : 1.25, list)) continue; const a = turn ? s[1] : s[0], b = turn ? s[0] : s[1]; list.push([x - a / 2 - .5, y - b / 2 - .5, x + a / 2 + .5, y + b / 2 + .5]); spots.push({ x, y, s, turn, kind: big ? 'black' : s[2] > .5 ? 'tan' : 'black' }); }
    for (const p of spots) { const [a, b, c] = p.s, add = (k, sx, sy, sz, ox) => { const q = new THREE.BoxGeometry(sx, sy, sz); q.translate(ox, 0, sz / 2); if (p.turn) q.rotateZ(PI / 2); q.translate(p.x, p.y, depth / 2); if (side < 0) q.rotateY(PI), q.translate(2 * 0, 0, 0); small[k].push(q); }; add(p.kind, a * .62, b, c, 0); add('silver', a * .2, b * 1.01, c * 1.02, -a * .4); add('silver', a * .2, b * 1.01, c * 1.02, a * .4); }
    const S = side < 0 ? -1 : 1, plan = (c, metal) => {
      c.fillStyle = metal ? '#00ff00' : tone(1); c.fillRect(0, 0, w * px, h * px); c.setTransform(px, 0, 0, -px, -box.min.x * px, box.max.y * px); c.lineCap = c.lineJoin = 'round'; const r2 = random(seed + side);
      if (!metal) { c.strokeStyle = tone(1.55); for (let i = 0; i < w * h / 26; i++) { let x = box.min.x + r2() * w, y = box.min.y + r2() * h, a = (r2() * 8 | 0) * PI / 4; c.lineWidth = r2() < .15 ? .7 : .24; c.beginPath(); c.moveTo(x, y); for (let k = 0; k < 4; k++) { const l = 2 + r2() * 9; x += cos(a) * l; y += sin(a) * l; c.lineTo(x, y); a += (r2() < .5 ? 1 : -1) * PI / 4; } c.stroke(); } }
      const pad = (x, y, a, b) => { c.fillStyle = metal ? '#0040ff' : '#cfcfc9'; c.fillRect(x - a / 2, y - b / 2, a, b); }, dot = (x, y, r, col) => { c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
      for (let i = 0; i < w * h / 30; i++) { const x = box.min.x + r2() * w, y = box.min.y + r2() * h; dot(x, y, .42, metal ? '#0050ff' : '#d8b25e'); dot(x, y, .18, metal ? '#00ff00' : '#0c0f0c'); }
      const ink = '#dfe6dd', text = (t, x, y, s) => { if (metal) return; c.save(); c.translate(x, y); c.scale(s / 100, -s / 100); c.font = FONT; c.fillStyle = ink; c.textAlign = 'center'; c.fillText(t, 0, 35); c.restore(); };
      let n = 1; for (const p of spots) { const [a, b] = p.s; for (const e of [-1, 1]) p.turn ? pad(p.x, p.y + e * a * .46, b * 1.15, a * .34) : pad(p.x + e * a * .46, p.y, a * .34, b * 1.15); if (r2() < .35) text((p.kind === 'tan' ? 'C' : 'R') + n++, p.x, p.y + (p.turn ? a : b) * .5 + .95, 1); }
      let u = 1; for (const b of busy.filter(b => b.side === side)) { const [x1, y1, x2, y2] = b.rect.map((v, i) => v + (i < 2 ? -.9 : .9)); if (!metal) { c.strokeStyle = ink; c.lineWidth = .16; c.strokeRect(x1, y1, x2 - x1, y2 - y1); } text('U' + u++, x1 + 1.6, y2 + .9, 1.3); }
    };
    const map = canvas(w * px, h * px, c => plan(c, false)), mr = canvas(w * px, h * px, c => plan(c, true), false), m = surface('pcb', '#ffffff'); m.map = map; m.roughnessMap = m.metalnessMap = mr; m.roughness = .42; m.metalness = 1; return m;
  };
  const mats = [face(1), face(-1), surface('matte_plastic', '#8f8a55')], Q = g.attributes.position, N = [[], [], []], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i < Q.count; i += 3) { a.fromBufferAttribute(Q, i); b.fromBufferAttribute(Q, i + 1).sub(a); c.fromBufferAttribute(Q, i + 2).sub(a); const z = b.cross(c).normalize().z; N[z > .9 ? 0 : z < -.9 ? 1 : 2].push(i, i + 1, i + 2); }
  const uv = new Float32Array(Q.count * 2); for (let i = 0; i < Q.count; i++) { uv[i * 2] = (Q.getX(i) - box.min.x) / w; uv[i * 2 + 1] = (Q.getY(i) - box.min.y) / h; }
  N[1].forEach(i => { uv[i * 2] = (-Q.getX(i) - box.min.x) / w; });                       // the back is drawn as seen from behind
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.computeVertexNormals(); g.setIndex(N.flat()); g.clearGroups(); let o = 0; N.forEach((l, i) => { g.addGroup(o, l.length, i); o += l.length; }); group.add(mesh(g, mats));
  for (const [k, mat] of [['silver', surface('steel', '#d5d5d2')], ['black', surface('matte_plastic', '#1b1b1d')], ['tan', surface('matte_plastic', '#a98a63')]]) if (small[k].length) group.add(mesh(mergeGeometries(small[k]), mat));
  return group;
}
export function chip([x, y, z], up, name) {                            // black package with bent legs, a dot and a printed name
  const g = new THREE.Group(), t = max(.7, min(z, 2.4)), four = min(x, y) > 8, legs = [], lead = (px, py, a) => { const b = new THREE.BoxGeometry(1, .34, .16); b.translate(.35, 0, -t * .38); const c = new THREE.BoxGeometry(.16, .34, t * .4); c.translate(-.1, 0, -t * .2); for (const q of [b, c]) { q.rotateZ(a); q.translate(px, py, 0); legs.push(q); } };
  for (let v = -y / 2 + 1; v <= y / 2 - .9; v += .8) { lead(x / 2, v, 0); lead(-x / 2, v, PI); } if (four) for (let u = -x / 2 + 1; u <= x / 2 - .9; u += .8) { lead(u, y / 2, PI / 2); lead(u, -y / 2, -PI / 2); }
  g.add(mesh(new RoundedBoxGeometry(x, y, t * .86, 3, .22), surface('matte_plastic', '#17181a')), mesh(mergeGeometries(legs), surface('steel', '#d9d9d6')));
  const l = label(name, min(y * .3, x / (name.length * .62)), '#a5a8a6'); l.position.z = t * .43 + .02; g.add(l, at(mesh(new THREE.CircleGeometry(.45, 24), surface('gloss_plastic', '#0a0a0b')), -x / 2 + 1.3, y / 2 - 1.3, t * .43 + .015)); if (up < 0) g.rotation.y = PI; return g;
}
export function can([x, y, z]) {                                       // stamped metal cover
  const g = new THREE.Group(), m = surface('brushed_steel'); g.add(mesh(new RoundedBoxGeometry(x, y, z, 5, min(.7, z * .3)), m));
  for (const s of [-1, 1]) g.add(at(mesh(new RoundedBoxGeometry(x * .74, y * .74, .3, 3, .14), m), 0, 0, s * z / 2)); return g;
}
export function motor(r, h, front) {                                   // steel can, bearing boss, plastic back with two terminals
  const g = new THREE.Group(), steel = surface('brushed_steel'), dark = surface('matte_plastic', '#1d1d1f'), b = r * .3;
  g.add(mesh(turned([[0, -h * .42], [r * .97, -h * .42], [r, -h * .4], [r, h / 2 - r * .1], [r * .9, h / 2], [b * 1.7, h / 2], [b * 1.6, h / 2 - .3], [b * 1.2, h / 2 - .3], [b * 1.1, h / 2 + r * .1], [b * .5, h / 2 + r * .1], [b * .5, h / 2 - .2], [0, h / 2 - .2]], r * .09), steel));
  g.add(mesh(turned([[0, -h / 2], [r * .84, -h / 2], [r * .92, -h * .47], [r * .92, -h * .4], [0, -h * .4]], .3), dark), mesh(turned([[r * .985, -h * .3], [r * 1.012, -h * .3], [r * 1.012, -h * .27], [r * .985, -h * .27]], .1), steel));
  for (const s of [-1, 1]) { g.add(at(mesh(new RoundedBoxGeometry(.4, r * .34, r * .3, 2, .1), surface('copper')), s * r * .5, -h / 2 - r * .13, 0)); const v = mesh(new THREE.CylinderGeometry(r * 1.004, r * 1.004, h * .3, 24, 1, true, s * PI / 2 - .22, .44), dark); v.position.y = h * .08; g.add(v); }
  if (front < 0) g.rotation.x = PI; return g;
}
export function cell(r, h, plus) {                                     // AA-style battery in a printed sleeve
  const g = new THREE.Group(), k = 22, sleeve = surface('battery', '#ffffff');
  sleeve.map = canvas(2 * PI * r * k, h * k, (c, w, H) => { c.fillStyle = '#17181b'; c.fillRect(0, 0, w, H); const q = c.createLinearGradient(0, 0, 0, H * .3); q.addColorStop(0, '#d98a3d'); q.addColorStop(1, '#b8652a'); c.fillStyle = q; c.fillRect(0, 0, w, H * .27); c.fillStyle = '#f1e9da'; c.fillRect(0, H * .27, w, H * .012); const aa = h / r > 6.2 && h / r < 7.6; for (const x of [.25, .75]) { c.save(); c.translate(w * x, H * .62); c.rotate(-PI / 2); c.textAlign = 'center'; c.fillStyle = '#f1e9da'; c.font = `700 ${r * k * .95}px "Segoe UI",Arial`; if (aa) c.fillText('AA', -H * .1, r * k * .1); c.font = `400 ${r * k * .34}px "Segoe UI",Arial`; if (aa) c.fillText('1.5 V  ALKALINE', -H * .02, r * k * .62); c.restore(); c.font = `700 ${r * k * .9}px Arial`; c.textAlign = 'center'; c.fillStyle = '#17181b'; c.fillText('+', w * x, H * .17); } });
  const s = new THREE.CylinderGeometry(r, r, h * .965, 72, 1, true); g.add(mesh(s, sleeve));
  for (const e of [-1, 1]) { const c = mesh(turned([[0, h * .47], [r * .55, h * .47], [r * .6, h * .488], [r * .86, h * .49], [r, h * .4825]], .25), surface('steel')); if (e < 0) c.rotation.x = PI; g.add(c); }
  g.add(mesh(turned([[0, h / 2 + .9], [r * .36, h / 2 + .9], [r * .38, h * .47]], .3), surface('steel', '#d0d1d3'))); if (plus < 0) g.rotation.x = PI; return g;
}
export function screw(r, h, mat) {                                     // rounded head with a six-point star socket, real spiral thread
  const g = new THREE.Group(), k = r * 1.25, top = h / 2, R = r * 1.95, s = r * 1.02;
  g.add(mesh(turned([[s, top - .02], [r * 1.3, top], [R * .92, top - k * .3], [R, top - k * .75], [R * .97, top - k], [0, top - k]], k * .22, 56), mat));
  const star = new THREE.Path(); for (let i = 0; i <= 72; i++) { const a = i / 72 * 2 * PI, q = s * (.79 + .13 * cos(6 * a)); i ? star.lineTo(cos(a) * q, sin(a) * q) : star.moveTo(cos(a) * q, sin(a) * q); } const disc = new THREE.Shape().absarc(0, 0, s * 1.01, 0, 2 * PI); disc.holes = [star];
  const d = new THREE.ExtrudeGeometry(disc, { depth: k * .7, bevelEnabled: false, curveSegments: 36 }); d.rotateX(-PI / 2); d.translate(0, top - k * .7 - .02, 0); g.add(mesh(d, mat)); const f = new THREE.CircleGeometry(s, 24); f.rotateX(-PI / 2); f.translate(0, top - k * .62, 0); g.add(mesh(f, surface('matte_plastic', '#1a1a1a')));
  const L = h - k, y0 = top - k, core = r * .78; g.add(mesh(turned([[0, y0 + .1], [core, y0 + .1], [core, -h / 2 + r * .7], [0, -h / 2]], .1, 32), mat));
  const pitch = r * .62, turns = min(26, L * .9 / pitch), pts = []; for (let i = 0; i <= turns * 14; i++) { const a = i / 14 * 2 * PI, e = min(1, (turns * 14 - i) / 16); pts.push(new THREE.Vector3(cos(a) * core * (.7 + .3 * e), y0 - .3 - i / 14 * pitch, sin(a) * core * (.7 + .3 * e))); }
  if (pts.length > 3) { const t = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), pts.length, r * .25, 4); g.add(mesh(t, mat)); } return g;
}
