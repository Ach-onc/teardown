// Rounds off blocky curves. A 3D model is flat triangles; this splits each one into four and bends the new points onto the curve
// that the old ones were hinting at. Sharp edges stay sharp, flat faces stay flat.
import * as THREE from 'three';
const COS = a => Math.cos(a * Math.PI / 180);
function weld(g) {
  const p = g.attributes.position, n = g.attributes.normal, uv = g.attributes.uv, ix = g.index, C = ix ? ix.count : p.count; g.computeBoundingBox(); const s = 1e5 / (g.boundingBox.getSize(new THREE.Vector3()).length() || 1), seen = new Map(), P = [], id = new Int32Array(p.count).fill(-1);
  const at = i => { if (id[i] < 0) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = Math.round(x * s) + ',' + Math.round(y * s) + ',' + Math.round(z * s); let j = seen.get(k); if (j === undefined) { seen.set(k, j = P.length / 3); P.push(x, y, z); } id[i] = j; } return id[i]; };
  const F = [], U = uv ? [] : null, N = []; for (let c = 0; c + 2 < C; c += 3) { const v = [0, 1, 2].map(k => ix ? ix.getX(c + k) : c + k), w = v.map(at); if (w[0] === w[1] || w[1] === w[2] || w[0] === w[2]) continue; F.push(...w); for (const i of v) { if (U) U.push(uv.getX(i), uv.getY(i)); N.push(n ? n.getX(i) : 0, n ? n.getY(i) : 0, n ? n.getZ(i) : 0); } }
  return { P, F, U, N };
}
const faceNormals = (P, F) => { const N = new Float64Array(F.length), A = new Float64Array(F.length / 3); for (let f = 0; f < F.length; f += 3) { const a = F[f] * 3, b = F[f + 1] * 3, c = F[f + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z) || 1; N[f] = x / l; N[f + 1] = y / l; N[f + 2] = z / l; A[f / 3] = l; } return [N, A]; };
function edges(F, V) { const E = new Map(); for (let f = 0; f < F.length; f += 3) for (let k = 0; k < 3; k++) { const a = F[f + k], b = F[f + (k + 1) % 3], key = a < b ? a * V + b : b * V + a, e = E.get(key); if (e) e.c.push(f + k); else E.set(key, { a: Math.min(a, b), b: Math.max(a, b), c: [f + k], sharp: false }); } return E; }
// the smooth normal at every corner: neighbours across soft edges are averaged, across sharp edges they are not
function patches(F, E, FN, FA) { const up = new Int32Array(F.length / 3).map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; for (const e of E.values()) if (e.c.length === 2) { const f = e.c[0] / 3 | 0, g = e.c[1] / 3 | 0; if (FN[f * 3] * FN[g * 3] + FN[f * 3 + 1] * FN[g * 3 + 1] + FN[f * 3 + 2] * FN[g * 3 + 2] > .99990) up[root(f)] = root(g); } const A = new Float64Array(up.length); for (let f = 0; f < up.length; f++) A[root(f)] += FA[f]; return A.map((_, f) => A[root(f)]); }
function cornerNormals(P, F, E, FN, FA) {
  FA = patches(F, E, FN, FA);
  const up = new Int32Array(F.length).map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, nx = c => c - c % 3 + (c + 1) % 3;
  for (const e of E.values()) if (!e.sharp && e.c.length === 2) { const [c, d] = e.c; for (const v of [e.a, e.b]) up[root(F[c] === v ? c : nx(c))] = root(F[d] === v ? d : nx(d)); }
  const S = new Float64Array(F.length * 3); for (let c = 0; c < F.length; c++) { const f = c - c % 3, o = F[c] * 3, p = F[nx(c)] * 3, q = F[nx(nx(c))] * 3, ux = P[p] - P[o], uy = P[p + 1] - P[o + 1], uz = P[p + 2] - P[o + 2], vx = P[q] - P[o], vy = P[q + 1] - P[o + 1], vz = P[q + 2] - P[o + 2], w = Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy + uz * vz) / ((Math.hypot(ux, uy, uz) * Math.hypot(vx, vy, vz)) || 1)))) * FA[f / 3], r = root(c) * 3; S[r] += FN[f] * w; S[r + 1] += FN[f + 1] * w; S[r + 2] += FN[f + 2] * w; }
  const R = new Int32Array(F.length); for (let c = 0; c < F.length; c++) R[c] = root(c); for (let c = 0; c < F.length; c++) if (R[c] === c) { const l = Math.hypot(S[c * 3], S[c * 3 + 1], S[c * 3 + 2]) || 1; S[c * 3] /= l; S[c * 3 + 1] /= l; S[c * 3 + 2] /= l; } return [R, S];
}
export function smooth(g, { want = .0022, most = 40000, levels = 3 } = {}) {
  let { P, F, U, N } = weld(g); if (!F.length) return g; const size = new THREE.Box3().setFromBufferAttribute(g.attributes.position).getSize(new THREE.Vector3()).length() / 2; let E = edges(F, P.length / 3), [FN, FA] = faceNormals(P, F); const nx = c => c - c % 3 + (c + 1) % 3;
  // an edge is sharp where the author split the shading and the faces really do meet at an angle
  const split = (c, d) => N[c * 3] * N[d * 3] + N[c * 3 + 1] * N[d * 3 + 1] + N[c * 3 + 2] * N[d * 3 + 2] < .996;
  for (const e of E.values()) { if (e.c.length !== 2) { e.sharp = true; continue; } const [c, d] = e.c, f = c - c % 3, h = d - d % 3, dot = FN[f] * FN[h] + FN[f + 1] * FN[h + 1] + FN[f + 2] * FN[h + 2], ca = F[c] === e.a ? c : nx(c), cb = F[c] === e.a ? nx(c) : c, da = F[d] === e.a ? d : nx(d), db = F[d] === e.a ? nx(d) : d; e.sharp = dot < COS(62) || dot < COS(26) && (split(ca, da) || split(cb, db)); }
  let done = 0, R, S, first = 0;
  for (; ;) {
    [R, S] = cornerNormals(P, F, E, FN, FA); if (done >= levels || F.length / 3 * 4 > most) break;
    // which sharp edge carries on from this one at each end
    const line = new Map(), add = (v, w) => { const l = line.get(v); if (l) l.push(w); else line.set(v, [w]); }; for (const e of E.values()) if (e.sharp) { add(e.a, e.b); add(e.b, e.a); }
    const on = (a, b) => { const l = line.get(b); if (!l || l.length !== 2) return -1; const c = l[0] === a ? l[1] : l[0], ux = P[b * 3] - P[a * 3], uy = P[b * 3 + 1] - P[a * 3 + 1], uz = P[b * 3 + 2] - P[a * 3 + 2], vx = P[c * 3] - P[b * 3], vy = P[c * 3 + 1] - P[b * 3 + 1], vz = P[c * 3 + 2] - P[b * 3 + 2], lu = Math.hypot(ux, uy, uz), lv = Math.hypot(vx, vy, vz); return (ux * vx + uy * vy + uz * vz) / (lu * lv || 1) > COS(done ? 40 : 52) ? c : -1; };
    let worst = 0; const M = [];
    for (const e of E.values()) { const a = e.a * 3, b = e.b * 3, d = [P[b] - P[a], P[b + 1] - P[a + 1], P[b + 2] - P[a + 2]], len = Math.hypot(...d), m = [0, 0, 0];
      if (e.sharp) { const p = on(e.b, e.a), q = on(e.a, e.b);
        // tangent at a shared point = direction of the circle through the three points; then a Hermite curve between
        const tan = (o, v, w) => { const l1 = Math.hypot(P[v * 3] - P[o * 3], P[v * 3 + 1] - P[o * 3 + 1], P[v * 3 + 2] - P[o * 3 + 2]) || 1, l2 = Math.hypot(P[w * 3] - P[v * 3], P[w * 3 + 1] - P[v * 3 + 1], P[w * 3 + 2] - P[v * 3 + 2]) || 1; const a = l1 > 2.2 * l2 ? 1 : l2 > 2.2 * l1 ? 0 : l2 / (l1 + l2), t = [0, 1, 2].map(k => (P[v * 3 + k] - P[o * 3 + k]) / l1 * a + (P[w * 3 + k] - P[v * 3 + k]) / l2 * (1 - a)), l = Math.hypot(...t) || 1; return t.map(x => x / l); };          // a long straight side stays straight, and the curve next to it starts in its direction
        const u = d.map(x => x / (len || 1)), t0 = p >= 0 ? tan(p, e.a, e.b) : null, t1 = q >= 0 ? tan(e.a, e.b, q) : null, mir = t => { const k = 2 * (t[0] * u[0] + t[1] * u[1] + t[2] * u[2]); return t.map((x, i) => k * u[i] - x); }, A = t0 || (t1 && mir(t1)), B = t1 || (t0 && mir(t0)); if (A) for (let k = 0; k < 3; k++) m[k] = (A[k] - B[k]) * len / 8;
      } else { const c = e.c[0], ca = F[c] === e.a ? c : nx(c), cb = F[c] === e.a ? nx(c) : c, i = R[ca] * 3, j = R[cb] * 3, x = d[0] * S[i] + d[1] * S[i + 1] + d[2] * S[i + 2], y = d[0] * S[j] + d[1] * S[j + 1] + d[2] * S[j + 2]; for (let k = 0; k < 3; k++) m[k] = (y * S[j + k] - x * S[i + k]) / 8; }
      const h = Math.hypot(...m); if (h > len * .22) for (let k = 0; k < 3; k++) m[k] *= len * .22 / h; worst = Math.max(worst, Math.min(h, len * .22)); M.push(m); }
    if (!done) first = worst / size; if (worst / size < want) break;
    const V = P.length / 3, key = (a, b) => a < b ? a * V + b : b * V + a, mid = new Map(); let i = 0; for (const [k, e] of E) { const m = M[i++]; mid.set(k, P.length / 3); P.push((P[e.a * 3] + P[e.b * 3]) / 2 + m[0], (P[e.a * 3 + 1] + P[e.b * 3 + 1]) / 2 + m[1], (P[e.a * 3 + 2] + P[e.b * 3 + 2]) / 2 + m[2]); }
    const G = new Array(F.length * 4), W = U && new Array(U.length * 4); let o = 0; const put = (v, x, y) => { G[o] = v; if (W) { W[o * 2] = x; W[o * 2 + 1] = y; } o++; };
    for (let f = 0; f < F.length; f += 3) { const [a, b, c] = [F[f], F[f + 1], F[f + 2]], ab = mid.get(key(a, b)), bc = mid.get(key(b, c)), ca = mid.get(key(c, a)), t = U ? U.slice(f * 2, f * 2 + 6) : [0, 0, 0, 0, 0, 0], A = [t[0], t[1]], B = [t[2], t[3]], C = [t[4], t[5]], h = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], AB = h(A, B), BC = h(B, C), CA = h(C, A); put(a, ...A); put(ab, ...AB); put(ca, ...CA); put(ab, ...AB); put(b, ...B); put(bc, ...BC); put(ca, ...CA); put(bc, ...BC); put(c, ...C); put(ab, ...AB); put(bc, ...BC); put(ca, ...CA); }
    const hard = new Set(), V2 = P.length / 3, key2 = (a, b) => a < b ? a * V2 + b : b * V2 + a; for (const [k, e] of E) if (e.sharp) { const m = mid.get(k); hard.add(key2(e.a, m)); hard.add(key2(m, e.b)); }
    F = G; U = W; E = edges(F, V2); for (const [k, e] of E) e.sharp = e.c.length !== 2 || hard.has(k); [FN, FA] = faceNormals(P, F); done++;
  }
  if (!done) return Object.assign(g, { userData: { ...g.userData, bend: first, levels: 0 } });
  // back to a normal mesh, sharing points where shading and picture position agree
  const at = new Map(), idx = new Uint32Array(F.length), op = [], on = [], ou = []; for (let c = 0; c < F.length; c++) { const r = R[c], k = U ? r + '|' + Math.round(U[c * 2] * 1e5) + '|' + Math.round(U[c * 2 + 1] * 1e5) : r; let j = at.get(k); if (j === undefined) { at.set(k, j = op.length / 3); const v = F[c] * 3; op.push(P[v], P[v + 1], P[v + 2]); on.push(S[r * 3], S[r * 3 + 1], S[r * 3 + 2]); if (U) ou.push(U[c * 2], U[c * 2 + 1]); } idx[c] = j; }
  const n = new THREE.BufferGeometry(); n.setAttribute('position', new THREE.Float32BufferAttribute(op, 3)); n.setAttribute('normal', new THREE.Float32BufferAttribute(on, 3)); if (U) n.setAttribute('uv', new THREE.Float32BufferAttribute(ou, 2)); n.setIndex(new THREE.BufferAttribute(idx, 1)); n.computeBoundingBox(); n.computeBoundingSphere(); n.userData = { bend: first, levels: done }; return n;
}
