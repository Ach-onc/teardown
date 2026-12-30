// Takes any model apart the way the iPhone comes apart: outermost piece first, one after another,
// each lifting straight out of its own layer until every layer floats free of the next.
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), boxOf = ms => { const b = new THREE.Box3(); for (const m of ms) b.expandByObject(m); return b; };
const ease = t => t <= 0 ? 0 : t >= 1 ? 1 : t < .5 ? 4 * t * t * t : 1 - (2 - 2 * t) ** 3 / 2;

// Card settings (card.apart): stay = pieces that never move, rules = who goes where, in order.
// A rule: match, dir ('front', 'back', 'left', 'right', 'up', 'down', 'spoke', 'side', 'out' and 'in' (away from the middle and towards it, left or right), 'away' = straight away from the middle of the piece named in from, in any direction, or [x, y, z]), on (rides on another piece, which may ride on a third; $1 = the first group of match), by (fixed distance), gap,
// together (pieces of the same kind leave as one flat layer; 'all' = everything in this rule does), wave (they start one after another from left to right, this many in one go),
// beat (neighbouring rules with the same beat leave at the same moment),
// flip (it turns over like a page on the way out, together with everything that rides on it),
// stair (pieces in a row, like boards in a rack, rise like steps: the one furthest back goes highest, each step this high).
export function layers(meshes, card, nameOf) {
  const how = card.apart, all = boxOf(meshes), unit = all.getBoundingSphere(new THREE.Sphere()).radius / 24, by = new Map();
  for (const m of meshes) { const n = m.userData.raw; if (!by.has(n)) by.set(n, { n, part: nameOf(m), meshes: [] }); by.get(n).meshes.push(m); }
  const pieces = [...by.values()], stay = new RegExp(how.stay), mid = V(); for (const p of pieces) { p.box = boxOf(p.meshes); p.c = p.box.getCenter(V()); p.r = p.box.getSize(V()).length() / 2; p.stay = stay.test(p.n); }
  const still = pieces.filter(p => p.stay); boxOf(still.flatMap(p => p.meshes)).getCenter(mid);
  const SIDE = { front: V(0, 0, 1), back: V(0, 0, -1), up: V(0, 1, 0), down: V(0, -1, 0), left: V(-1), right: V(1) }, spokes = (how.spokes || []).map(a => V(Math.cos(a * Math.PI / 180), 0, Math.sin(a * Math.PI / 180)));
  const main = how.axis === 'up' ? ['up', 'down'] : ['front', 'back'], rules = how.rules.map((r, i) => ({ ...r, i, re: new RegExp(r.match) }));
  for (const p of pieces) { if (p.stay) continue; const r = p.rule = rules.find(r => r.re.test(p.n) && (!r.where || p.c.clone().sub(mid).dot(SIDE[r.where]) > 0)) || { i: 99 }, off = p.c.clone().sub(mid);
    p.dir = r.dir === 'away' ? p.c.clone().sub((pieces.find(q => new RegExp(r.from).test(q.n)) || { c: mid }).c).normalize() : r.dir === 'spoke' ? spokes.reduce((a, b) => b.dot(off) > a.dot(off) ? b : a) : r.dir === 'side' ? off.setZ(0).normalize() : r.dir === 'out' || r.dir === 'in' ? V(Math.sign(off.x) * (r.dir === 'in' ? -1 : 1)) : (Array.isArray(r.dir) ? V(...r.dir).normalize() : SIDE[r.dir]) || SIDE[off.dot(SIDE[main[0]]) >= 0 ? main[0] : main[1]];
    const at = r.on && new RegExp(r.on.replace(/\$(\d)/g, (_, i) => p.n.match(r.re)[i])); p.on = at && pieces.find(q => q !== p && !q.stay && at.test(q.n)); }
  // how far out each piece goes: past everything already standing in its way, plus a gap
  const span = (b, d) => { let lo = 1e9, hi = -1e9; for (let i = 0; i < 8; i++) { const v = V(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).dot(d); lo = Math.min(lo, v); hi = Math.max(hi, v); } return [lo, hi]; }, lanes = new Map();
  for (const p of pieces) if (!p.stay) { const k = p.dir.toArray().map(x => x.toFixed(2)) + (p.on?.n || ''); if (!lanes.has(k)) lanes.set(k, []); lanes.get(k).push(p); }
  for (const lane of lanes.values()) { const d = lane[0].dir, a = Math.abs(d.y) > .9 ? V(1) : V(0, 1), u = V().crossVectors(a, d).normalize(), w = V().crossVectors(d, u), flat = p => [...span(p.box, u), ...span(p.box, w)], put = (lane[0].on ? [lane[0].on] : still).map(p => [flat(p), span(p.box, d)[1]]);
    // pieces that leave as one layer count as a single block
    const blocks = new Map(); for (const p of lane) { [p.lo, p.hi] = span(p.box, d); p.kind = p.n.replace(/_Metal.*$|[\d_.]+$/g, ''); const k = p.rule.together ? p.rule.i + (p.rule.together === 'all' ? '' : p.kind) : p.n, b = blocks.get(k); if (b) { b.list.push(p); b.box.union(p.box); b.r = Math.max(b.r, p.r); [b.lo, b.hi] = span(b.box, d); } else blocks.set(k, { list: [p], box: p.box.clone(), r: p.r, rule: p.rule, lo: p.lo, hi: p.hi }); }
    // removal order decides what lies outside what: later rules sit further in
    const row0 = [...blocks.values()], rung = p => { const z = x => Math.round(x.box.getCenter(V()).z / unit * 5), all = [...new Set(row0.filter(q => q.rule === p.rule).map(z))].sort((a, b) => b - a); return all.indexOf(z(p)); };
    const row = row0.sort((a, b) => b.rule.i - a.rule.i || a.hi - b.hi);
    for (const p of row) { const f = flat(p), gap = (p.rule.gap ?? how.gap ?? 4) * unit * Math.min(1, Math.max(.4, p.r / (4 * unit))); let o = gap; for (const [q, hi, r] of put) if (!(r && r === p.rule) && f[0] < q[1] && f[1] > q[0] && f[2] < q[3] && f[3] > q[2]) o = Math.max(o, hi + gap - p.lo); o = p.rule.by ? p.rule.by * unit : o; if (p.rule.stair) o += rung(p) * p.rule.stair * unit; for (const q of p.list) { q.by = o; q.top = p.hi; q.mid = p.box.getCenter(V()); } put.push([f, p.hi + o, p.rule.stair && p.rule]); } }
  // who goes when: by rule, outermost first; the same kind of piece at the same depth leaves together, a beat apart
  const go = pieces.filter(p => !p.stay).sort((a, b) => a.rule.i - b.rule.i || (a.rule.stair && b.by - a.by) || (a.rule.wave ? a.c.x - b.c.x : 0) || (a.rule.dir === 'away' ? b.c.y - a.c.y : 0) || (a.rule.dir === 'spoke' ? 0 : b.top - a.top) || b.by - a.by), steps = [];
  for (const p of go) { const key = p.rule.beat || p.rule.together === 'all' ? p.rule.beat || p.rule.i + 'all' : p.rule.i + p.part + (p.rule.together ? p.kind : p.rule.dir === 'spoke' ? '' : Math.round(p.hi / unit / 1.5)), s = steps.find(s => s.key === key && s.list.length < (p.rule.wave || (p.rule.stair || p.rule.beat || p.rule.together === 'all' ? 99 : 14))); if (s) s.list.push(p); else steps.push({ key, list: [p] }); }
  const T = steps.length + 1.1; steps.forEach((s, i) => s.list.forEach((p, j) => { p.t0 = (i + .5 * j / s.list.length) / T; p.len = 1.6 / T; }));
  const q = new THREE.Quaternion(), k = V(), P0 = V(), local = (m, v) => v.clone().applyMatrix3(new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().copy(m.parent.matrixWorld).invert()));
  // flip: the piece turns over on its way out, and takes along everything that rides on it (over = show it turned over right away, for looking at one part)
  const moves = go.flatMap(p => p.meshes.map(m => { const under = []; for (let q = p.on; q; q = q.on) under.push(q); const base = under.at(-1) || p, f = base.rule.flip && { axis: local(m, V(0, 0, 1)).normalize(), c: m.parent.worldToLocal(base.mid.clone()), home: m.quaternion.clone() };
    return { m, p, base, f, at: m.position.clone(), own: local(m, p.dir.clone().multiplyScalar(p.by)), ride: under.map(q => [q, local(m, q.dir.clone().multiplyScalar(q.by))]) }; }));
  return (t, over) => { for (const { m, p, base, f, at, own, ride } of moves) {
    const e = ease((t - p.t0) / p.len), g = (t - base.t0) / base.len, rides = ride.length; m.position.copy(at); if (f) { q.setFromAxisAngle(f.axis, Math.PI * (over ? 1 : ease(g * 1.4 - .4))); if (rides) m.position.addScaledVector(own, e); m.position.sub(f.c).applyQuaternion(q).add(f.c); m.quaternion.copy(q).multiply(f.home); if (!rides) m.position.addScaledVector(own, e); }
    else m.position.addScaledVector(own, e); for (const [q, far] of ride) m.position.addScaledVector(far, ease((t - q.t0) / q.len)); } };
}
