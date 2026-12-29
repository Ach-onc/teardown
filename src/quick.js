// Finding what is under the cursor means checking every triangle, and some parts have hundreds of thousands. So a big part is seen as blocks of 200 triangles,
// each with a box around it, and only the blocks whose box the line of sight passes through are checked. Same answer, about a hundred times faster.
import * as THREE from 'three';
const STEP = 600, inv = new THREE.Matrix4(), ray = new THREE.Ray(), known = new WeakMap(), whole = THREE.Mesh.prototype.raycast;
function boxes(g) {
  let B = known.get(g); if (B) return B; const ix = g.index, P = g.attributes.position, n = ix ? ix.count : P.count, k = Math.ceil(n / STEP); B = new Float32Array(k * 6);
  for (let b = 0; b < k; b++) { let x0 = 1e30, y0 = 1e30, z0 = 1e30, x1 = -1e30, y1 = -1e30, z1 = -1e30; for (let i = b * STEP, e = Math.min(n, i + STEP); i < e; i++) { const v = ix ? ix.getX(i) : i, x = P.getX(v), y = P.getY(v), z = P.getZ(v); if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; } B.set([x0, y0, z0, x1, y1, z1], b * 6); }
  known.set(g, B); return B;
}
export function quick(mesh) {
  const g = mesh.geometry; if ((g.index || g.attributes.position).count < 9000) return;
  mesh.raycast = function (rc, hits) {
    const g = this.geometry, B = boxes(g), old = { ...g.drawRange }, slack = 1e-4 * (g.boundingSphere || (g.computeBoundingSphere(), g.boundingSphere)).radius; ray.copy(rc.ray).applyMatrix4(inv.copy(this.matrixWorld).invert());
    const o = ray.origin.toArray(), d = ray.direction.toArray().map(x => 1 / (Math.abs(x) < 1e-12 ? 1e-12 : x)), k = B.length / 6;
    const hit = b => { let a = 0, z = 1e30; for (let i = 0; i < 3; i++) { const p = (B[b * 6 + i] - slack - o[i]) * d[i], q = (B[b * 6 + 3 + i] + slack - o[i]) * d[i]; a = Math.max(a, Math.min(p, q)); z = Math.min(z, Math.max(p, q)); } return a <= z; };
    for (let b = 0; b < k; b++) { if (!hit(b)) continue; let e = b + 1; while (e < k && hit(e)) e++; g.setDrawRange(b * STEP, (e - b) * STEP); whole.call(this, rc, hits); b = e; }
    g.setDrawRange(old.start, old.count);
  };
}
