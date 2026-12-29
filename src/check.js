// Measures what is wrong with a design while it is closed: parts inside each other, parts touching nothing, and parts that cannot come out.
import * as THREE from 'three';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';
THREE.Mesh.prototype.raycast = acceleratedRaycast;
const v = new THREE.Vector3(), DIR = new THREE.Vector3(.5773, .5211, .6287).normalize(), ray = new THREE.Raycaster();
function samples(meshes, n) {                                        // points spread over the part's surface
  const out = [], each = Math.max(24, n / meshes.length | 0);
  for (const m of meshes) { const g = m.geometry, P = g.attributes.position, I = g.index, T = (I ? I.count : P.count) / 3, at = k => I ? I.getX(k) : k, A = new Float64Array(T); let sum = 0; const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
    const tri = t => { a.fromBufferAttribute(P, at(t * 3)); b.fromBufferAttribute(P, at(t * 3 + 1)); c.fromBufferAttribute(P, at(t * 3 + 2)); };
    for (let t = 0; t < T; t++) { tri(t); sum += v.copy(b).sub(a).cross(c.clone().sub(a)).length(); A[t] = sum; }
    for (let i = 0, t = 0; i < each; i++) { const w = (i + .5) / each * sum; while (t < T - 1 && A[t] < w) t++; tri(t); const p = (i * .618) % 1, q = (i * .3819) % 1, [x, y] = p + q > 1 ? [1 - p, 1 - q] : [p, q]; out.push(a.clone().addScaledVector(b.sub(a), x).addScaledVector(c.sub(a), y).applyMatrix4(m.matrixWorld)); } }
  return out;
}
export function check(parts) {
  const L = parts.map(p => { const meshes = []; p.o.updateWorldMatrix(true, true); p.o.traverse(m => m.isMesh && !m.userData.decal && meshes.push(m)); for (const m of meshes) m.geometry.boundsTree ??= new MeshBVH(m.geometry);
    return { p, id: p.d.id, name: p.d.name, meshes, boxes: meshes.map(m => new THREE.Box3().setFromObject(m)), box: new THREE.Box3().setFromObject(p.o) }; }).filter(l => l.meshes.length);
  for (const l of L) l.pts = samples(l.meshes, 220);
  const depth = (pt, m) => { ray.set(pt, DIR); ray.far = 1e5; if (ray.intersectObject(m, false).length % 2 === 0) return 0;            // odd number of walls crossed = inside
    const r = {}; m.geometry.boundsTree.closestPointToPoint(m.worldToLocal(v.copy(pt)), r); return r.distance; };
  const out = { overlaps: [], floating: [], blocked: [] };
  for (const a of L) for (const b of L) if (a !== b && a.box.intersectsBox(b.box)) {
    let n = 0, deep = 0; for (const q of a.pts) { let d = 0; b.meshes.forEach((m, i) => { if (b.boxes[i].containsPoint(q)) d = Math.max(d, depth(q, m)); }); if (d > .4) { n++; deep = Math.max(deep, d); } }
    if (n / a.pts.length > .04) out.overlaps.push({ part: a.id, inside: b.id, percent: Math.round(n / a.pts.length * 100), deepest_mm: +deep.toFixed(1) });
  }
  for (const a of L) { let best = 1e9, who = ''; const near = a.pts.filter((_, i) => i % 2 === 0);
    for (const b of L) if (a !== b && a.box.distanceToPoint(b.box.clampPoint(a.box.getCenter(new THREE.Vector3()), new THREE.Vector3())) < best) for (const m of b.meshes) for (const q of near) { const r = {}; m.geometry.boundsTree.closestPointToPoint(m.worldToLocal(v.copy(q)), r); if (r.distance < best) { best = r.distance; who = b.id; } if (best < .5) break; }
    if (best > 2) out.floating.push({ part: a.id, gap_mm: +best.toFixed(1), nearest: who }); }
  for (const a of L) { const dir = a.p.v.clone(), len = dir.length(); if (len < 1) continue; dir.divideScalar(len); const hit = {};
    for (const q of a.pts.filter((_, i) => i % 4 === 0)) { ray.set(q, dir); ray.far = len; for (const b of L) if (b !== a && b.p.step > a.p.step && ray.intersectObjects(b.meshes, false).some(h => h.distance > 1.5)) hit[b.id] = (hit[b.id] || 0) + 1; }
    for (const [id, n] of Object.entries(hit)) if (n / (a.pts.length / 4) > .35) out.blocked.push({ part: a.id, by: id }); }
  out.overlaps.sort((x, y) => y.percent * y.deepest_mm - x.percent * x.deepest_mm);
  const all = new THREE.Box3(); L.forEach(l => all.union(l.box)); out.size_mm = all.getSize(new THREE.Vector3()).toArray().map(Math.round); return out;
}
