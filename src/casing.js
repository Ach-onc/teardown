// Smooth moulded casings. The outline is inflated like a cushion, hollowed out, holes are cut for the buttons, and every edge is rounded.
import * as THREE from 'three';
const { min, max, abs, hypot, ceil, floor, sqrt, pow } = Math;
const smax = (a, b, k) => { const h = max(k - abs(a - b), 0) / k; return max(a, b) + h * h * k * .25; };
export function polyDist(P, x, y) {                                  // distance to a closed outline, negative inside
  let d = 1e9, inside = false;
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
    const a = P[i], b = P[j], ex = b.x - a.x, ey = b.y - a.y, wx = x - a.x, wy = y - a.y, t = max(0, min(1, (wx * ex + wy * ey) / (ex * ex + ey * ey || 1)));
    d = min(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2);
    if ((a.y > y) !== (b.y > y) && x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x) inside = !inside;
  }
  return inside ? -sqrt(d) : sqrt(d);
}
// Open side at z = 0, solid face toward +z at z = height.
export function casing(outline, height, soft, wall, holes = []) {
  const box = new THREE.Box2().setFromPoints(outline), size = box.getSize(new THREE.Vector2()), h = max(.4, min(1.3, max(size.x, size.y) / 210)), L = max(1.2, soft / 2), N = 2.5;
  const x0 = box.min.x - 3 * h, y0 = box.min.y - 3 * h, z0 = -2.5 * h, nx = ceil(size.x / h) + 7, ny = ceil(size.y / h) + 7, nz = ceil(height / h) + 7, sl = nx * ny;
  // 1. a smooth "how deep inside am I" map: 0 at the edge, 1 well inside, with no ridges down the middle of the handles
  const phi = new Float32Array(sl), inn = new Uint8Array(sl), cut = new Float32Array(sl).fill(1e3);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = x0 + i * h, y = y0 + j * h, d = polyDist(outline, x, y), o = j * nx + i; inn[o] = d < 0; phi[o] = d < 0 ? 1 - Math.exp(d / L) : -d / L; for (const q of holes) cut[o] = min(cut[o], polyDist(q, x, y)); }
  const k = h * h / (L * L);
  for (let it = 0; it < 160; it++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const o = j * nx + i; if (inn[o]) phi[o] += 1.7 * ((phi[o - 1] + phi[o + 1] + phi[o - nx] + phi[o + nx] + k) / (4 + k) - phi[o]); }
  // 2. the solid, as distance to its surface at every grid point
  const D = new Float32Array(sl * nz);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const o = j * nx + i, s = max(1e-4, 1 - phi[o]), at = (a, b) => phi[max(0, min(ny - 1, b)) * nx + max(0, min(nx - 1, a))], gs = hypot(at(i + 1, j) - at(i - 1, j), at(i, j + 1) - at(i, j - 1)) / (2 * h);
    for (let c = 0; c < nz; c++) { const z = z0 + c * h, t = max(1e-4, z / height), q = pow(s, N) + pow(t, N), F = pow(q, 1 / N) - 1, e = pow(q, 1 / N - 1), g = max(hypot(e * pow(s, N - 1) * gs, e * pow(t, N - 1) / height), .5 / height), d = F / g;
      let v = max(d, -(d + wall)); if (cut[o] < 6 && d < 0) { const top = height * pow(max(0, 1 - pow(s, N)), 1 / N); v = min(v, max(abs(cut[o] - .7) - .7, z - top, top - 5.5 - z)); } v = smax(v, -z, .7); if (cut[o] < 6) v = smax(v, -cut[o], .55); D[c * sl + o] = v; }
  }
  return nets(D, nx, ny, nz, h, x0, y0, z0);
}
function nets(D, nx, ny, nz, h, x0, y0, z0) {                         // grid of distances -> smooth mesh ("surface nets")
  const sl = nx * ny, id = new Int32Array(D.length).fill(-1), P = [], I = [], E = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]], O = [0, 1, nx, nx + 1, sl, sl + 1, sl + nx, sl + nx + 1];
  for (let c = 0; c < nz - 1; c++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const o = c * sl + j * nx + i; let m = 0; for (let q = 0; q < 8; q++) if (D[o + O[q]] < 0) m |= 1 << q; if (!m || m === 255) continue;
    let x = 0, y = 0, z = 0, n = 0; for (const [a, b] of E) { const da = D[o + O[a]], db = D[o + O[b]]; if ((da < 0) === (db < 0)) continue; const t = da / (da - db); x += (a & 1) + ((b & 1) - (a & 1)) * t; y += (a >> 1 & 1) + ((b >> 1 & 1) - (a >> 1 & 1)) * t; z += (a >> 2) + ((b >> 2) - (a >> 2)) * t; n++; }
    id[o] = P.length / 3; P.push(i + x / n, j + y / n, c + z / n);
  }
  const S = (x, y, z) => { const i = max(0, min(nx - 2, floor(x))), j = max(0, min(ny - 2, floor(y))), c = max(0, min(nz - 2, floor(z))), u = x - i, v = y - j, w = z - c, o = c * sl + j * nx + i, l = (a, b, t) => a + (b - a) * t; return l(l(l(D[o], D[o + 1], u), l(D[o + nx], D[o + nx + 1], u), v), l(l(D[o + sl], D[o + sl + 1], u), l(D[o + sl + nx], D[o + sl + nx + 1], u), v), w); };
  const G = new Float32Array(P.length);
  for (let q = 0; q < P.length; q += 3) for (let pass = 0; pass < 2; pass++) { const [x, y, z] = [P[q], P[q + 1], P[q + 2]], e = pass ? .8 : .5; let a = S(x + e, y, z) - S(x - e, y, z), b = S(x, y + e, z) - S(x, y - e, z), c = S(x, y, z + e) - S(x, y, z - e); const l = hypot(a, b, c) || 1; a /= l; b /= l; c /= l;
    if (!pass) { const t = max(-.5, min(.5, S(x, y, z) / h)); P[q] -= a * t; P[q + 1] -= b * t; P[q + 2] -= c * t; } else { G[q] = a; G[q + 1] = b; G[q + 2] = c; } }
  const quad = (a, b, c, d) => { if (min(a, b, c, d) < 0) return; const f = (p, q, r) => { const [ax, ay, az, bx, by, bz, cx, cy, cz] = [p, q, r].flatMap(v => [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]]), ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az; const s = (uy * vz - uz * vy) * G[p * 3] + (uz * vx - ux * vz) * G[p * 3 + 1] + (ux * vy - uy * vx) * G[p * 3 + 2]; s >= 0 ? I.push(p, q, r) : I.push(p, r, q); }; f(a, b, c); f(a, c, d); };
  for (let c = 1; c < nz - 1; c++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const o = c * sl + j * nx + i, s = D[o] < 0;
    if (s !== D[o + 1] < 0) quad(id[o], id[o - nx], id[o - nx - sl], id[o - sl]); if (s !== D[o + nx] < 0) quad(id[o], id[o - 1], id[o - 1 - sl], id[o - sl]); if (s !== D[o + sl] < 0) quad(id[o], id[o - 1], id[o - 1 - nx], id[o - nx]); }
  const A = new Float32Array(P.length); for (let q = 0; q < P.length; q += 3) { A[q] = x0 + P[q] * h; A[q + 1] = y0 + P[q + 1] * h; A[q + 2] = z0 + P[q + 2] * h; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(A, 3)); g.setAttribute('normal', new THREE.BufferAttribute(G, 3)); g.setIndex(I); return g;
}
// --- where do buttons poke through this casing? Returns one outline per opening, with a little air around it.
export function hull(pts) {
  const p = pts.slice().sort((a, b) => a.x - b.x || a.y - b.y), X = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x), half = l => { const r = []; for (const q of l) { while (r.length > 1 && X(r.at(-2), r.at(-1), q) <= 1e-6) r.pop(); r.push(q); } r.pop(); return r; };
  return p.length < 3 ? p : [...half(p), ...half(p.reverse())];
}
export function openings(toLocal, height, wall, outline, others, gap = .3) {
  const out = [], v = new THREE.Vector3(), box = new THREE.Box2().setFromPoints(outline), whole = box.getSize(new THREE.Vector2()), area = whole.x * whole.y;
  for (const o of others) { let mine = [];
    for (const m of o.meshes) { const M = toLocal.clone().multiply(m.matrixWorld), P = m.geometry.attributes.position, up = []; let lo = 1e9, hi = -1e9; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(M); lo = min(lo, v.z); hi = max(hi, v.z); if (v.z > height - wall - 1) up.push(new THREE.Vector2(v.x, v.y)); }
      if (lo > height - wall * .5 || hi < height + .15 || up.length < 3) continue; const H = hull(up); if (H.length < 3 || H.some(p => polyDist(outline, p.x, p.y) > -1.2)) continue; mine.push(H); }
    for (let again = true; again;) { again = false; for (let a = 0; a < mine.length && !again; a++) for (let b = a + 1; b < mine.length; b++) if (mine[a].some(p => polyDist(mine[b], p.x, p.y) < 1) || mine[b].some(p => polyDist(mine[a], p.x, p.y) < 1)) { mine[a] = hull([...mine[a], ...mine[b]]); mine.splice(b, 1); again = true; break; } }
    for (const H of mine) { const s = new THREE.Box2().setFromPoints(H).getSize(new THREE.Vector2()); if (s.x * s.y > area * .3) continue; const c = H.reduce((a, p) => a.add(p), new THREE.Vector2()).divideScalar(H.length); out.push(H.map(p => p.clone().add(p.clone().sub(c).setLength(gap)))); } }
  return out;
}
