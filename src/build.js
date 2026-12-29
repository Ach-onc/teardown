// Turns a parts list (JSON from the AI) into 3D. Shapes it recognises (boards, chips, motors, batteries, screws) come from the kit. Anything malformed is skipped, never fatal.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { TessellateModifier } from 'three/examples/jsm/modifiers/TessellateModifier.js';
import { mergeVertices, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { casing, openings, polyDist } from './casing.js';
import { surface } from './surface.js';
import * as kit from './kit.js';
const { PI, cos, sin, min, max, abs, sqrt, hypot, sign } = Math, rad = PI / 180;
const num = (v, d) => Number.isFinite(+v) && v !== null && v !== '' ? +v : d, vec = (a, d = [0, 0, 0]) => d.map((x, i) => num(a?.[i], x)), pos = (v, d) => max(.05, abs(num(v, d)));
const V2 = (x, y) => new THREE.Vector2(x, y), V3 = a => new THREE.Vector3(...a), PLASTIC = /plastic|rubber/, METAL = /steel|alumin|magnet|metal/;

function outline(pts, smooth) {
  const v = (pts || []).filter(Array.isArray).map(p => V2(num(p[0], 0), num(p[1], 0))); if (v.length > 2 && v[0].distanceTo(v.at(-1)) < .01) v.pop();
  if (v.length < 3) throw Error('outline too short'); if (THREE.ShapeUtils.area(v) < 0) v.reverse(); if (!smooth) return v;
  return new THREE.CatmullRomCurve3(v.map(p => new THREE.Vector3(p.x, p.y, 0)), true, 'centripetal').getPoints(min(300, v.length * 10)).slice(0, -1).map(p => V2(p.x, p.y));
}
function inset(v, t) { const n = v.length; return v.map((p, i) => { const e1 = p.clone().sub(v[(i + n - 1) % n]).normalize(), e2 = v[(i + 1) % n].clone().sub(p).normalize(), k = V2(-(e1.y + e2.y), e1.x + e2.x), l = k.length() || 1; return p.clone().addScaledVector(k.divideScalar(l), t / max(.4, l / 2)); }); }
const path = q => new THREE.Path(q);
const slab = (pts, holes, depth, bevel) => {
  const s = new THREE.Shape(pts); s.holes = holes; const b = max(0, min(bevel, depth * .45)), g = new THREE.ExtrudeGeometry(s, { depth: max(.05, depth - 2 * b), bevelEnabled: b > 0, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: 5, curveSegments: 32 });
  g.translate(0, 0, -(depth - 2 * b) / 2); return g;
};
const ring = h => { const x = num(h.x, 0), y = num(h.y, 0); if (h.w) { const w = h.w / 2, k = num(h.h, h.w) / 2, r = min(w, k) * .25, o = []; for (const [sx, sy, a] of [[1, 1, 0], [-1, 1, 1], [-1, -1, 2], [1, -1, 3]]) for (let i = 0; i <= 6; i++) { const t = (a + i / 6) * PI / 2; o.push(V2(x + sx * (w - r) + cos(t) * r, y + sy * (k - r) + sin(t) * r)); } return o; } const r = pos(h.r, 1); return Array.from({ length: 48 }, (_, i) => V2(x + cos(i / 24 * PI) * r, y + sin(i / 24 * PI) * r)); };
function dome(g, edge, height, width) {                                 // bulge the top face of a solid block
  const s = new THREE.Box2().setFromPoints(edge).getSize(V2(0, 0)); g = new TessellateModifier(max(1.2, max(s.x, s.y) / 45), 16).modify(g.index ? g.toNonIndexed() : g); const P = g.attributes.position;
  for (let i = 0; i < P.count; i++) { const q = 1 - min(1, max(0, -polyDist(edge, P.getX(i), P.getY(i))) / width); P.setZ(i, P.getZ(i) + height * sqrt(1 - q * q)); }
  for (const a of ['normal', 'uv', 'uv1']) g.deleteAttribute(a); return toCreasedNormals(mergeVertices(g, .01), .7);
}
// Shapes with one wide-open side. They are made face up (open side at z = 0) and then turned to where they belong.
function shell(s, p, cuts) {
  const d = pos(s.depth, 2), w = min(num(s.hollow, 0), d * .45), up = num(s.dome, 0), f = s.facing, o0 = outline(s.outline, s.smooth), o = f < 0 ? o0.map(q => V2(-q.x, q.y)).reverse() : o0;
  const H = [...(s.holes || []).map(ring).map(q => f < 0 ? q.map(v => V2(-v.x, v.y)) : q), ...(cuts || [])]; let g;
  if (PLASTIC.test(s.material || p.material) && (up > 0 || s.smooth)) g = [casing(o, d + max(0, up), up > 0 ? pos(s.dome_width, 18) : 6, max(1.2, w), H)];
  else { const b = min(num(s.bevel, .5) || .3, w * .45), fl = slab(o, H.filter(h => h.every(q => polyDist(o, q.x, q.y) < -w - .3)).map(path), w, b), wl = slab(o, [path(inset(o, w).reverse())], d - w * .5, b); fl.translate(0, 0, d - w / 2); wl.translate(0, 0, (d - w * .5) / 2); g = [fl, wl]; }
  for (const q of g) { q.translate(0, 0, -d / 2); if (f < 0) q.rotateY(PI); } return g;
}
const MAKE = {
  box(s, p, mat) {
    const z = vec(s.size, [10, 10, 10]).map(v => pos(v, 1)), name = s.material || p.material, c = new THREE.Color(s.color || '#888888');
    if (p.material === 'pcb' && s !== p.board && z[2] <= min(z[0], z[1])) { const up = sign(vec(s.pos)[2] - vec(p.board?.pos)[2]) || 1; if (PLASTIC.test(name) && c.r + c.g + c.b < .5 && min(z[0], z[1]) > 3 && z[2] <= 3) return kit.chip(z, up, s.label || 'IC'); if (METAL.test(name) && min(z[0], z[1]) > 5) return kit.can(z); }
    return new RoundedBoxGeometry(...z, 6, min(max(.25, num(s.r, .5)), min(...z) * .49));
  },
  ellipsoid(s) { const g = new THREE.SphereGeometry(.5, 72, 48); g.scale(...vec(s.size, [10, 10, 10])); return g; },
  cylinder(s, p) {
    const r = pos(s.r, 5), t = pos(s.r2 ?? r, r), h = pos(s.h, 5), i = max(0, min(num(s.hole, 0), min(r, t) * .97)), name = s.material || p.material, out = V3(vec(s.pos)), big = !(p.shapes || []).some(q => q !== s && q.type === 'cylinder' && pos(q.r, 0) > r * 1.05);
    const axis = V3([0, 1, 0]).applyEuler(new THREE.Euler(...vec(s.rot).map(v => v * rad))), buddy = (p.shapes || []).filter(q => q !== s && pos(q.r, 0) < r * .7 && V3(vec(q.pos)).distanceTo(out) < h * .5 + r * 1.5).map(q => V3(vec(q.pos)).sub(out).dot(axis))[0] || 1;
    if (!i && t === r && big && /motor|rumble/i.test(p.id + p.name) && METAL.test(name) && r > 2) return kit.motor(r, h, buddy);
    if (!i && t === r && big && name === 'battery' && h > r * 2) return kit.cell(r, h, buddy);
    const key = /gloss|clear/.test(name) && !i && h < r * 3, k = key ? min(r * .3, h * .35) : num(s.bevel, min(r, h) * .1), y = key ? r * .07 : 0;
    return kit.turned([[i, -h / 2 - y], [r * .5, -h / 2 - y * .8], [r, -h / 2], [t, h / 2], [t * .5 + i * .5, h / 2 + y * .8], [i, h / 2 + y], ...(i ? [[i, -h / 2 - y]] : [])], max(.12, k), 96, name === 'rubber' && r > 4 ? 48 : 0);
  },
  lathe(s, p) { const q = s.profile.map(a => vec(a, [0, 0])); return kit.turned(q, max(.3, max(...q.map(a => a[0])) * .06), 96, (s.material || p.material) === 'rubber' ? 48 : 0); },
  extrude(s, p, mat, cuts) {
    if (s.facing) return shell(s, p, cuts); const o = outline(s.outline, s.smooth), d = pos(s.depth, 2), H = (s.holes || []).map(ring);
    if (s === p.board) { const top = vec(s.pos)[2]; return kit.board(o, H.map(path), d, slab, s.color || p.color, p.shapes.filter(q => q !== s && !q.rot?.some?.(v => v % 90)).map(q => { const [x, y, z] = vec(q.pos), k = q.size ? vec(q.size) : [2 * pos(q.r, 1), 2 * pos(q.r, 1)], [a, b] = vec(s.pos); return { side: z >= top ? 1 : -1, rect: z >= top ? [x - a - k[0] / 2, y - b - k[1] / 2, x - a + k[0] / 2, y - b + k[1] / 2] : [-(x - a) - k[0] / 2, y - b - k[1] / 2, -(x - a) + k[0] / 2, y - b + k[1] / 2] }; }), p.id); }
    const g = slab(o, H.map(path), d, num(s.bevel, min(.6, d * .2))); return num(s.dome, 0) > 0 ? dome(g, o, num(s.dome, 0), pos(s.dome_width, 18)) : g;
  },
  tube(s) { return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(s.path.map(a => V3(vec(a))), false, 'centripetal'), min(260, s.path.length * 18), pos(s.r, .6), 18); },
  spring(s) { const r = pos(s.r, 3), h = pos(s.h, 8), n = min(40, pos(s.turns, 6)), q = []; for (let i = 0; i <= n * 18; i++) { const a = i / 18 * 2 * PI, u = i / (n * 18), e = min(1, u * n, (1 - u) * n); q.push(new THREE.Vector3(cos(a) * r, (u - .5) * h * (.86 + .14 * e), sin(a) * r)); } return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(q), min(1100, n * 30 | 0), pos(s.wire, .5) / 2, 10); },
  gear(s) {
    const r = pos(s.r, 6), n = max(6, min(120, num(s.teeth, 18) | 0)), t = min(r * .3, 2.4 * r / n), q = []; for (let i = 0; i < n; i++) for (const [f, k] of [[-.28, 0], [-.22, .35], [-.12, 1], [.12, 1], [.22, .35], [.28, 0]]) { const a = (i + f) / n * 2 * PI, u = r - (1 - k) * t; q.push(V2(cos(a) * u, sin(a) * u)); }
    const H = [], c = max(num(s.hole, 0), r * .08); H.push(path(ring({ r: min(c, r * .6) }))); if (r > 7) for (let i = 0; i < 5; i++) { const a = i / 5 * 2 * PI, m = (c + r - t) * .52; H.push(path(ring({ x: cos(a) * m, y: sin(a) * m, r: min((r - t - c) * .3, m * .45) }))); }
    const g = slab(q, H, pos(s.h, 3), .14); g.rotateX(-PI / 2); return g;
  },
  screw(s, p, mat) { return kit.screw(pos(s.r, 1.2), pos(s.h, 8), mat); } };
const FACE = { front: [0, 0, 1], back: [0, 0, -1], top: [0, 1, 0], bottom: [0, -1, 0], right: [1, 0, 0], left: [-1, 0, 0] };

function place(p, s, warn, cuts) {                                      // one shape -> meshes, standing where they belong
  const mat = surface(s.material || p.material, s.color || p.color), made = MAKE[s.type]?.(s, p, mat, cuts); if (!made) throw Error('unknown shape');
  const h = new THREE.Group(); for (const q of [made].flat()) if (q.isObject3D) h.add(q); else { if (!(q.userData.ok || q.attributes.normal)) q.computeVertexNormals(); if (q.attributes.position.array.some(v => !Number.isFinite(v))) throw Error('bad numbers'); if (s.type === 'extrude' && !s.facing && !s.dome) q.computeVertexNormals(); h.add(new THREE.Mesh(q, mat)); }
  h.position.set(...vec(s.pos)); h.rotation.set(...vec(s.rot).map(v => v * rad)); h.traverse(m => { if (m.isMesh) m.castShadow = m.receiveShadow = !m.userData.decal && !(m.material.transparent); }); return h;
}
export function buildModel(model, warn = () => {}) {
  const all = model.parts.map(p => {
    p.shapes = Array.isArray(p.shapes) ? p.shapes.map(s => ({ ...s })) : []; if (p.material === 'pcb' && !p.shapes.some(s => s.type === 'extrude')) { const b = p.shapes.filter(s => s.type === 'box' && !s.material && Array.isArray(s.size) && s.size[2] <= 3).sort((a, b) => b.size[0] * b.size[1] - a.size[0] * a.size[1])[0]; if (b) { const [x, y, z] = b.size.map(v => v / 2); Object.assign(b, { type: 'extrude', outline: [[-x, -y], [x, -y], [x, y], [-x, y]], depth: z * 2 }); } }
    if (p.material === 'pcb') p.board = p.shapes.filter(s => s.type === 'extrude' && !s.material).sort((a, b) => pos(a.depth, 2) - pos(b.depth, 2))[0];
    for (const s of p.shapes) if (s.type === 'extrude' && num(s.hollow, 0) > 0 && s.hollow * 2 < pos(s.depth, 2)) {               // which way is out? away from the middle of the object
      const out = V3([0, 0, 1]).applyEuler(new THREE.Euler(...vec(s.rot).map(v => v * rad))).dot(V3(vec(s.pos))); s.facing = abs(out) > pos(s.depth, 2) * .25 || !/^[+-]z$/.test(s.open) ? sign(out) || 1 : s.open === '-z' ? 1 : -1; }
    const root = new THREE.Group(), body = new THREE.Group(); root.add(body); return { p, root, body };
  });
  const put = (a, s, cuts) => { try { a.body.add(place(a.p, s, warn, cuts)); } catch (e) { warn(`${a.p.id}/${s.type}: ${e.message}`); } };
  for (const a of all) for (const s of a.p.shapes) if (!s.facing) put(a, s);
  for (const a of all) if (a.body.children.length && Array.isArray(a.p.copies) && a.p.copies.length) a.p.copies.slice(0, 40).forEach((c, i) => { const k = i ? a.body.clone() : a.body; k.position.set(...vec(c)); a.root.add(k); });
  const solid = all.map(a => { a.root.updateMatrixWorld(true); const meshes = []; a.root.traverse(m => m.isMesh && !m.userData.decal && meshes.push(m)); return { a, meshes }; });
  for (const a of all) for (const s of a.p.shapes) if (s.facing) { let cuts = [];                                                  // openings for whatever pokes through
    try { const d = pos(s.depth, 2), M = new THREE.Matrix4().compose(V3(vec(s.pos)), new THREE.Quaternion().setFromEuler(new THREE.Euler(...vec(s.rot).map(v => v * rad))), V3([1, 1, 1])).invert(); if (s.facing < 0) M.premultiply(new THREE.Matrix4().makeRotationY(PI)); M.premultiply(new THREE.Matrix4().makeTranslation(0, 0, d / 2)); const o = outline(s.outline, s.smooth); cuts = openings(M, d + max(0, num(s.dome, 0)), num(s.hollow, 1), s.facing < 0 ? o.map(q => V2(-q.x, q.y)).reverse() : o, solid.filter(q => q.a !== a && !/screw/.test(q.a.p.id))); } catch (e) { warn(`${a.p.id}/openings: ${e.message}`); }
    put(a, s, cuts); }
  for (const a of all) for (const l of a.p.labels || []) try {                                                                     // printed lettering
    const s = a.p.shapes[l.shape], n = V3(FACE[l.face] || FACE.front), b = new THREE.Box3(); a.root.updateMatrixWorld(true); const h = place(a.p, s, warn); h.updateMatrixWorld(true); b.setFromObject(h); const c = b.getCenter(new THREE.Vector3()), e = b.getSize(new THREE.Vector3()); const m = kit.label(String(l.text).slice(0, 14), pos(l.size, 3), l.color), same = a.p.labels.filter(q => q.shape === l.shape && q.face === l.face), k = same.indexOf(l), u = V3(abs(n.x) > .5 ? [0, 0, 1] : [1, 0, 0]), w = V3(abs(n.y) > .5 ? [0, 0, 1] : [0, 1, 0]);
    if (same.length > 1) { const t = PI / 2 - k / same.length * 2 * PI, round = s.type !== 'box'; c.addScaledVector(u, round ? cos(t) * abs(e.dot(u)) * .36 : ((k + .5) / same.length - .5) * abs(e.dot(u))); if (round) c.addScaledVector(w, sin(t) * abs(e.dot(w)) * .36 * (abs(n.y) > .5 ? -1 : 1)); }                  // several on one face: round the dial, or along the row
    const hit = new THREE.Raycaster(c.clone().addScaledVector(n, 500), n.clone().negate()).intersectObject(h, true)[0]; if (!hit) continue;      // land it on the real surface, tilted the same way
    const tilt = hit.face.normal.clone().transformDirection(hit.object.matrixWorld); if (tilt.dot(n) < .5) continue; m.position.copy(hit.point).addScaledVector(tilt, .04); m.up.set(0, abs(n.y) > .5 ? 0 : 1, abs(n.y) > .5 ? -1 : 0); m.lookAt(m.position.clone().add(tilt)); a.body.add(m);
  } catch (e) { warn(`${a.p.id}/label: ${e.message}`); }
  return all.map(a => a.root);
}
