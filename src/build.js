// Turns a parts list (JSON from the AI) into 3D meshes. Anything malformed is skipped, never fatal.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { TessellateModifier } from 'three/examples/jsm/modifiers/TessellateModifier.js';
import { mergeVertices, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
const { PI, cos, sin, min, max, abs } = Math, rad = PI / 180;
const num = (v, d) => Number.isFinite(+v) && v !== null ? +v : d, vec = (a, d = [0, 0, 0]) => d.map((x, i) => num(a?.[i], x));
const pos = (v, d) => max(.05, abs(num(v, d)));

const LOOK = {
  matte_plastic: { roughness: .62, metalness: 0 }, gloss_plastic: { roughness: .22, metalness: 0, clearcoat: .6, clearcoatRoughness: .12 },
  clear_plastic: { roughness: .08, metalness: 0, transparent: true, opacity: .35 }, rubber: { roughness: .88, metalness: 0 },
  steel: { roughness: .24, metalness: 1 }, brushed_steel: { roughness: .4, metalness: 1 }, brass: { roughness: .27, metalness: 1 }, copper: { roughness: .3, metalness: 1 },
  aluminium: { roughness: .36, metalness: 1 }, glass: { roughness: .03, metalness: 0, transparent: true, opacity: .3, clearcoat: 1 },
  pcb: { roughness: .42, metalness: .05, clearcoat: .5, clearcoatRoughness: .3 }, gold: { roughness: .2, metalness: 1 }, leather: { roughness: .72, metalness: 0 },
  battery: { roughness: .35, metalness: .1, clearcoat: .4 }, magnet: { roughness: .3, metalness: .9 } };
const TINT = { steel: '#c9ccd1', brushed_steel: '#b6b9be', brass: '#e0b060', copper: '#d08a5c', aluminium: '#cfd2d6', gold: '#f0c274' };
// fine moulded-plastic grain, so big plastic areas do not look like flat paint
const grain = (() => { const n = 256, d = new Uint8Array(n * n * 4); let s = 7; const r = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < n * n; i++) { d[i * 4] = 128 + (r() - .5) * 60; d[i * 4 + 1] = 128 + (r() - .5) * 60; d[i * 4 + 2] = 250; d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(.12, .12); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t; })();
function material(name, color) {
  const look = LOOK[name] || LOOK.matte_plastic, m = new THREE.MeshPhysicalMaterial({ ...look, side: THREE.DoubleSide });
  m.color.set(/^#[0-9a-f]{6}$/i.test(color || '') && !(look.metalness === 1 && !color) ? color : TINT[name] || '#777777');
  if (['matte_plastic', 'rubber', 'leather'].includes(name)) { m.normalMap = grain; m.normalScale.set(.35, .35); }
  return m;
}
const lathe = (p, seg = 72) => new THREE.LatheGeometry(p.map(([r, y]) => new THREE.Vector2(max(0, r), y)), seg);
function outline(pts, smooth) {
  const v = pts.filter(p => Array.isArray(p)).map(p => new THREE.Vector2(num(p[0], 0), num(p[1], 0)));
  if (v.length > 2 && v[0].distanceTo(v.at(-1)) < .01) v.pop();
  if (v.length < 3) throw Error('outline too short');
  if (!smooth) return v;
  const c = new THREE.CatmullRomCurve3(v.map(p => new THREE.Vector3(p.x, p.y, 0)), true, 'centripetal');
  return c.getPoints(min(240, v.length * 8)).slice(0, -1).map(p => new THREE.Vector2(p.x, p.y));
}
function inset(v, t) {                                               // move an outline inwards by t
  const area = THREE.ShapeUtils.area(v), s = area > 0 ? 1 : -1, n = v.length;
  return v.map((p, i) => { const a = v[(i + n - 1) % n], b = v[(i + 1) % n], e1 = p.clone().sub(a).normalize(), e2 = b.clone().sub(p).normalize();
    const k = new THREE.Vector2(-(e1.y + e2.y), e1.x + e2.x), l = k.length() || 1; k.divideScalar(l); return p.clone().addScaledVector(k, s * t / max(.4, l / 2)); });
}
const slab = (pts, holes, depth, bevel) => {
  const s = new THREE.Shape(pts); s.holes = holes; const b = max(0, min(bevel, depth * .45));
  const g = new THREE.ExtrudeGeometry(s, { depth: max(.05, depth - 2 * b), bevelEnabled: b > 0, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: 5, curveSegments: 24 });
  g.translate(0, 0, -(depth - 2 * b) / 2); return g;
};
function hole(h) {
  if (h.w) { const w = h.w / 2, k = num(h.h, h.w) / 2; return new THREE.Path([[-w, -k], [-w, k], [w, k], [w, -k]].map(([x, y]) => new THREE.Vector2(num(h.x, 0) + x, num(h.y, 0) + y))); }
  const p = new THREE.Path(); p.absarc(num(h.x, 0), num(h.y, 0), pos(h.r, 1), 0, PI * 2, true); return p;
}
// Bulge a face outward: each point moves by how far it is from the outline, so shells keep their thickness.
function dome(g, edge, height, width, dir) {
  const size = new THREE.Box3().setFromPoints(edge.map(p => new THREE.Vector3(p.x, p.y, 0))).getSize(new THREE.Vector3()), step = max(1.2, max(size.x, size.y) / 45);
  g = new TessellateModifier(step, 16).modify(g.index ? g.toNonIndexed() : g); const P = g.attributes.position, n = edge.length;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i); let d = 1e9;
    for (let k = 0; k < n; k++) { const a = edge[k], b = edge[(k + 1) % n], ux = b.x - a.x, uy = b.y - a.y, t = max(0, min(1, ((x - a.x) * ux + (y - a.y) * uy) / (ux * ux + uy * uy || 1))); d = min(d, Math.hypot(x - a.x - t * ux, y - a.y - t * uy)); }
    const q = 1 - min(1, d / width); P.setZ(i, P.getZ(i) + dir * height * Math.sqrt(1 - q * q)); }
  g.deleteAttribute('normal'); g.deleteAttribute('uv'); g.deleteAttribute('uv1'); g = toCreasedNormals(mergeVertices(g, .01), .7); g.userData.keep = true; return g;
}
const MAKE = {
  box(s) { const [x, y, z] = vec(s.size, [10, 10, 10]).map(v => pos(v, 1)); return [new RoundedBoxGeometry(x, y, z, 4, min(num(s.r, .3) || .05, min(x, y, z) * .49))]; },
  ellipsoid(s) { const g = new THREE.SphereGeometry(.5, 56, 36); g.scale(...vec(s.size, [10, 10, 10])); return [g]; },
  cylinder(s) {
    const r = pos(s.r, 5), t = pos(s.r2 ?? r, r), h = pos(s.h, 5), i = max(0, min(num(s.hole, 0), min(r, t) * .97)), b = max(.02, min(num(s.bevel, min(r, h) * .06), h * .4, (min(r, t) - i) * .45));
    return [lathe([[i, -h / 2], [r - b, -h / 2], [r, -h / 2 + b], [t, h / 2 - b], [t - b, h / 2], [i, h / 2], ...(i ? [[i, -h / 2]] : [])].flatMap(p => [p, p]))];
  },
  lathe(s) { return [lathe(s.profile.map(p => vec(p, [0, 0])).flatMap(p => [p, p]))]; },
  extrude(s) {
    const o = outline(s.outline, s.smooth), d = pos(s.depth, 2), w = num(s.hollow, 0), H = (s.holes || []).map(hole), b = num(s.bevel, min(.4, d * .15));
    if (!w || w * 2 >= d) { const g = slab(o, H, d, b); return [num(s.dome, 0) > 0 ? dome(g, o, num(s.dome, 0), pos(s.dome_width, 18), s.open === '+z' ? -1 : 1) : g]; }
    const back = s.open === '-z' ? 1 : -1, floor = slab(o, H, w, min(b, w * .45)), wall = slab(o, [new THREE.Path(inset(o, w).reverse())], d - w * .5, min(b, w * .4));
    floor.translate(0, 0, back * (d - w) / 2); if (num(s.dome, 0) > 0) return [dome(floor, o, num(s.dome, 0), pos(s.dome_width, 18), back), wall.translate(0, 0, -back * w * .25)]; wall.translate(0, 0, -back * w * .25); return [floor, wall];
  },
  tube(s) { const c = new THREE.CatmullRomCurve3(s.path.map(p => new THREE.Vector3(...vec(p))), false, 'centripetal'); return [new THREE.TubeGeometry(c, min(200, s.path.length * 14), pos(s.r, .6), 14)]; },
  spring(s) { const r = pos(s.r, 3), h = pos(s.h, 8), n = min(40, pos(s.turns, 6)), P = []; for (let i = 0; i <= n * 16; i++) { const a = i / 16 * 2 * PI; P.push(new THREE.Vector3(cos(a) * r, (i / (n * 16) - .5) * h, sin(a) * r)); } return [new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P), min(900, n * 24 | 0), pos(s.wire, .5) / 2, 8)]; },
  gear(s) {
    const r = pos(s.r, 6), n = max(6, min(120, num(s.teeth, 18) | 0)), t = min(r * .3, 2.2 * r / n * 1.1), P = [];
    for (let i = 0; i < n; i++) for (const [f, k] of [[-.27, 0], [-.13, 1], [.13, 1], [.27, 0]]) { const a = (i + f) / n * 2 * PI, q = r - (1 - k) * t; P.push(new THREE.Vector2(cos(a) * q, sin(a) * q)); }
    const g = slab(P, s.hole ? [hole({ r: min(s.hole, r * .7) })] : [], pos(s.h, 3), .12); g.rotateX(-PI / 2); return [g];
  },
  screw(s) {
    const r = pos(s.r, 1.2), h = pos(s.h, 8), k = r * 1.3, head = lathe([[0, h / 2 - k * .35], [r * .5, h / 2 - k * .35], [r * .55, h / 2], [r * 1.7, h / 2 - .05 * k], [r * 1.9, h / 2 - k * .4], [r * 1.9, h / 2 - k], [0, h / 2 - k]].flatMap(p => [p, p]), 40), P = [];
    const y0 = h / 2 - k, L = h - k, n = max(3, min(24, L / (r * .7) | 0)); for (let i = 0; i <= n; i++) { const y = y0 - i / n * L * .93; P.push([r, y], [r * .72, y - L / n * .45]); } P.push([0, -h / 2]);
    return [head, lathe([[0, y0], ...P], 24)];
  } };

export function buildPart(p, warn = () => {}) {
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
  for (const s of p.shapes || []) try {
    const name = s.material || p.material, mat = material(name, s.color || p.color);
    for (const g of MAKE[s.type](s)) {
      if (!g.userData.keep) g.computeVertexNormals(); const a = g.attributes.position.array; if (a.some(v => !Number.isFinite(v))) throw Error('bad numbers');
      const m = new THREE.Mesh(g, mat); m.position.set(...vec(s.pos)); m.rotation.set(...vec(s.rot).map(v => v * rad)); m.castShadow = m.receiveShadow = !mat.transparent; body.add(m);
    }
  } catch (e) { warn(`${p.id}/${s.type}: ${e.message}`); }
  const copies = Array.isArray(p.copies) && p.copies.length ? p.copies : null;
  if (copies) { copies.slice(0, 40).forEach((c, i) => { const k = i ? body.clone() : body; k.position.set(...vec(c)); root.add(k); }); }
  return root;
}
