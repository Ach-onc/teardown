// The dive: from the phone, into its main chip, down to single atoms. One place, built to scale; nothing is swapped for a picture.
// The camera stays where it is and the world grows around the spot we are heading for, so numbers never get too small to handle.
import * as THREE from 'three';
import { rng, DIE, SPOT, BLOCKS } from './chipface.js';
const V = (...a) => new THREE.Vector3(...a), { min, max, abs, hypot, sqrt, PI } = Math, clamp = (x, a = 0, b = 1) => min(b, max(a, x)), ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const MM = 3.377, D = 118, TALL = 2 * D * Math.tan(12 * PI / 180);            // millimetres in one unit of the phone model, camera distance, height of the view in units
const T = V(-DIE[0] / 2 + SPOT[0], DIE[1] / 2 - SPOT[1], 0).multiplyScalar(.001), H = 14500;    // the spot on the chip in mm; how thick the wiring is in nm
const Q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V(0, 0, -1), V(0, 1, 0), V(1, 0, 0)));      // the chip faces +x in the phone model
// Wiring layers, bottom to top: distance between wires, height of the bottom, thickness (nm). Typical figures for this kind of chip.
export const LAYERS = [[28, 90, 26], [34, 142, 30], [35, 204, 32], [42, 268, 38], [48, 344, 44], [76, 440, 70], [76, 572, 70], [76, 704, 70], [76, 836, 70], [126, 985, 115], [126, 1215, 115], [360, 1620, 330], [360, 2270, 330], [720, 3200, 660], [720, 4500, 660], [2800, 6900, 2200], [2800, 11000, 2200]];
// one timeline runs everything: [time, zoom (powers of ten), lid off, memory off, chip flipped]
const KEYS = [[0, 0, 0, 0, 0], [1, .62, 0, 0, 0], [1.7, .74, 1, 0, 0], [2.4, .92, 1, 1, 0], [3.3, 1.02, 1, 1, 1], [4.2, 1.75, 1, 1, 1], [5.2, 2.85, 1, 1, 1], [6.1, 3.65, 1, 1, 1], [7.6, 4.75, 1, 1, 1], [9, 5.75, 1, 1, 1], [10.2, 6.62, 1, 1, 1], [11.4, 7.5, 1, 1, 1], [12, 7.92, 1, 1, 1]];
export const END = 12;
function at(u) {
  let i = 0; while (i < KEYS.length - 2 && u > KEYS[i + 1][0]) i++; const a = KEYS[i], b = KEYS[i + 1], h = b[0] - a[0], t = clamp((u - a[0]) / h), d = (p, q) => (q[1] - p[1]) / (q[0] - p[0]);
  const m0 = i ? 2 / (1 / d(KEYS[i - 1], a) + 1 / d(a, b)) : d(a, b), m1 = KEYS[i + 2] ? 2 / (1 / d(a, b) + 1 / d(b, KEYS[i + 2])) : d(a, b) * .6, t2 = t * t, t3 = t2 * t, e = t * t * (3 - 2 * t);
  return { s: (2 * t3 - 3 * t2 + 1) * a[1] + (t3 - 2 * t2 + t) * h * m0 + (3 * t2 - 2 * t3) * b[1] + (t3 - t2) * h * m1, lid: a[2] + (b[2] - a[2]) * e, mem: a[3] + (b[3] - a[3]) * e, flip: a[4] + (b[4] - a[4]) * e };
}
export const STOPS = [
  [1, 'Main board', 'The computer inside the phone. A black cover hides the important part.'],
  [2.4, 'The processor', 'The top half is memory. It sits right on the chip, so data has less than a millimetre to travel.'],
  [3.55, 'The chip, turned over', 'Chips are mounted face down. This is the side with the circuits: 11.8 billion switches on something smaller than a fingernail.'],
  [4.7, 'A fast core', 'The tidy blocks are memory. The messy parts do the thinking.'],
  [6, 'Through the surface', 'From here we pass straight through, like a ghost. A human hair would cover this whole picture.'],
  [7.6, 'The wiring', 'Layers of copper, thick at the top and finer below. All of it only connects the switches at the bottom.'],
  [9.2, 'Smaller than light', 'Light waves are too big to show anything this small. Electron microscopes can, but without colour.'],
  [10.3, 'One switch', 'The thin ridge carries the current. The walls across it are the gates that turn it on and off, billions of times a second.'],
  [12, 'Atoms', 'Solid silicon, every atom held by four others. The orange one is phosphorus, put there on purpose to help current flow. There is nothing smaller to build with.'],
];
export const SEM = { value: 0 }, JIT = { value: 0 };
export const patchSem = s => { s.uniforms.uSem = SEM; s.fragmentShader = s.fragmentShader.replace('void main() {', 'uniform float uSem;\nvoid main() {').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += uSem * (diffuseColor.rgb * .7 + .16) * pow(1. - abs(dot(normal, normalize(vViewPosition))), 2.2);'); };
// Phasing: 1 = solid, 0 = gone. In between, some of the samples of every pixel see through it. The pattern changes with every picture, so it averages out to clear glass.
const MIST = 'uniform float uFade,uJit;float mist(){return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))+uJit);}\nvoid main() {';
export const phase = (s, u) => { s.uniforms.uFade = u; s.uniforms.uJit = JIT; s.fragmentShader = s.fragmentShader.replace('void main() {', MIST).replace('#include <opaque_fragment>', '#include <opaque_fragment>\n gl_FragColor.a = uFade > .999 ? 1. : clamp(uFade + (mist() - .5) * .3 * step(.001, uFade), 0., 1.);'); };
export const phaseShadow = (s, u) => { s.uniforms.uFade = u; s.uniforms.uJit = JIT; s.fragmentShader = s.fragmentShader.replace('void main() {', MIST + ' if (uFade < .999 && mist() > uFade) discard;'); };
// a block with soft edges that stay the same width however long the block is
const edges = s => { s.vertexShader = s.vertexShader.replace('void main() {', 'attribute vec3 corner;\nvoid main() {\n vec3 iS = vec3(length(instanceMatrix[0].xyz), length(instanceMatrix[1].xyz), length(instanceMatrix[2].xyz)); float iB = min(iS.x, min(iS.y, iS.z)) * .17;').replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normal * iS;').replace('#include <begin_vertex>', 'vec3 transformed = (corner * (iS * .5 - iB) + normal * iB) / iS;'); };
const blockGeo = (() => {
  const P = [], N = [], I = [], id = (c, a) => (c[0] > 0 ? 4 : 0) * 3 + (c[1] > 0 ? 2 : 0) * 3 + (c[2] > 0 ? 1 : 0) * 3 + a, C = []; for (let i = 0; i < 8; i++) C.push([i & 4 ? 1 : -1, i & 2 ? 1 : -1, i & 1 ? 1 : -1]); for (const c of C) for (let a = 0; a < 3; a++) { P.push(...c); N.push(...[0, 1, 2].map(k => k === a ? c[a] : 0)); }
  const pos = i => V(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]).multiplyScalar(.7).add(V(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]).multiplyScalar(.3)), tri = (a, b, c) => { const p = pos(a), n = pos(b).sub(p).cross(pos(c).sub(p)); n.dot(pos(a).add(pos(b)).add(pos(c))) > 0 ? I.push(a, b, c) : I.push(a, c, b); }, quad = (a, b, c, d) => { tri(a, b, c); tri(b, c, d); }, set = (o) => [0, 1, 2].map(k => o[k]);
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) { const b = (a + 1) % 3, c = (a + 2) % 3, q = (x, y) => { const o = []; o[a] = s; o[b] = x; o[c] = y; return id(set(o), a); }; quad(q(-1, -1), q(1, -1), q(-1, 1), q(1, 1)); }
  for (let a = 0; a < 3; a++) for (const x of [-1, 1]) for (const y of [-1, 1]) { const b = (a + 1) % 3, c = (a + 2) % 3, q = (s, ax) => { const o = []; o[a] = s; o[b] = x; o[c] = y; return id(set(o), ax); }; quad(q(-1, b), q(1, b), q(-1, c), q(1, c)); } for (const c of C) tri(id(c, 0), id(c, 1), id(c, 2));
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('corner', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); return g;
})();
// blocks: a list of [x, y, z, size x, size y, size z, brightness], nearest to the spot first, so far ones can be left out
const reachOf = b => hypot(max(0, abs(b[0]) - b[3] / 2), max(0, abs(b[1]) - b[4] / 2));
export function blocks(list, look) {
  const u = { value: 1 }, m = new THREE.MeshStandardMaterial({ ...look, alphaToCoverage: true }), dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); m.onBeforeCompile = s => { edges(s); patchSem(s); phase(s, u); }; dm.onBeforeCompile = s => { edges(s); phaseShadow(s, u); }; m.customProgramCacheKey = dm.customProgramCacheKey = () => 'blocks';
  list = list.map(b => [reachOf(b), b]).sort((a, b) => a[0] - b[0]); const o = new THREE.InstancedMesh(blockGeo.clone(), m, list.length), M = new THREE.Matrix4(), c = new THREE.Color();
  list.forEach(([, b], i) => { M.makeScale(b[3], b[4], b[5]).setPosition(b[0], b[1], b[2]); o.setMatrixAt(i, M); o.setColorAt(i, c.setScalar(b[6] ?? 1)); }); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.customDepthMaterial = dm; o.userData = { fade: u, far: Float32Array.from(list, l => l[0]) }; return o;
}
// draw only what is within r of the spot
export const within = (o, r) => { const f = o.userData.far; let a = 0, b = f.length; while (a < b) { const m = a + b >> 1; f[m] <= r ? a = m + 1 : b = m; } o.count = a; };
// balls: a list of [x, y, z, size]. The graphics card does the growing and shrinking (userData.r), so it costs nothing.
export const balls = (list, r, detail, look) => {
  list = list.map(p => [hypot(p[0], p[1]), p]).sort((a, b) => a[0] - b[0]); const far = Float32Array.from(list, l => l[0]); list = list.map(l => l[1]);
  const u = { value: r }, grow = s => { s.uniforms.uR = u; s.vertexShader = s.vertexShader.replace('void main() {', 'uniform float uR;\nvoid main() {').replace('#include <begin_vertex>', 'vec3 transformed = position * uR;'); }, m = new THREE.MeshStandardMaterial(look), dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); m.onBeforeCompile = s => { grow(s); patchSem(s); }; dm.onBeforeCompile = grow; m.customProgramCacheKey = dm.customProgramCacheKey = () => 'balls';
  const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, detail), m, list.length), M = new THREE.Matrix4(); list.forEach((p, i) => { const s = p[3] ?? 1; M.makeScale(s, s, s).setPosition(p[0], p[1], p[2]); o.setMatrixAt(i, M); }); o.customDepthMaterial = dm; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.userData = { r: u, far }; return o;
};

const top = i => LAYERS[i][1] + LAYERS[i][2], GONE = 1.35, SOLID = 2.6;            // a layer is solid until the picture is 2.6 times as tall as the layer is high, and gone at 1.35
function wiring() {
  const all = LAYERS.map(([p, z, t], i) => {
    const r = rng(500 + i), R1 = 2.3 * SOLID * top(min(i + 4, LAYERS.length - 1)) * (i > 13 ? 2 : 1), tracks = new Map(), n = Math.ceil(R1 / p);
    for (let j = -n; j <= n; j++) { const y = (j + .5) * p, rail = i > 4 && ((j % 8) + 8) % 8 === 0, segs = [], e = sqrt(max(0, R1 * R1 - y * y)), w = p * (rail ? .74 : .52); let a = -e; while (a < e) { const b = min(e, a + (rail ? 2 * e : p * (4 + r() * r() * (i > 10 ? 70 : 38)))); segs.push([a, b]); a = b + p * (r() < (i > 12 ? .3 : .42) ? 5 + r() * 16 : .7 + r() * 1.8); } tracks.set(j, { y, w, segs }); }
    return { p, z, t, along: i % 2, R1, tracks, r };
  });
  return all.map((L, i) => {
    const out = [], up = all[i + 1], put = (a, y, z, l, w, t, k) => out.push(L.along ? [y, a, z, w, l, t, k] : [a, y, z, l, w, t, k]), v = L.p * .42;
    for (const { y, w, segs } of L.tracks.values()) for (const [a, b] of segs) { put((a + b) / 2, y, L.z + L.t / 2, b - a, w, L.t, .8 + L.r() * .34);
      if (up) for (let k = Math.ceil(a / up.p); k < b / up.p; k++) { const x = (k + .5) * up.p, tr = up.tracks.get(k), h = up.z - L.z - L.t; if (!tr || x > b - v || x < a + v || L.r() > .2) continue; if (tr.segs.some(([c, d]) => y > c + v && y < d - v)) put(x, y, L.z + L.t + h * .5, v, v, h * 1.04, .95 + L.r() * .2); } }
    const low = i < 3, o = blocks(out, { color: low ? '#b98a72' : i > 14 ? '#d99a72' : '#d0815a', metalness: 1, roughness: low ? .42 : .34, envMapIntensity: 1.5 }); Object.assign(o.userData, { R1: L.R1, top: top(i), p: L.p, tone: o.material.color.clone() }); o.renderOrder = -i;          // top layers first, so what they hide is never coloured in
    return o;
  });
}
// The switches: thin ridges of silicon ("fins") with gates across them. We come down in the gap between two gates.
const FIN = 6.5, FIN_H = 50, GATE = 51, ROW = 210, FINS = [0, 28, 98, 126], half = z => z > .02 ? -1 : FIN / 2 * (z < -2.4 ? 1 : sqrt(max(0, 1 - ((z + 2.4) / 2.45) ** 4)));
function switches() {
  const g = new THREE.Group(), R = 1100, r = rng(77), fins = [], gates = [], caps = [], epi = [], con = [], shell = [], core = [], lump = [];
  for (let k = -8; k <= 8; k++) for (const f of FINS) { const y = k * ROW + f, e = sqrt(max(0, R * R - y * y)); if (!e) continue; const z = -FIN_H / 2 - .12, w = FIN - .3; if (y === 0 || y === 28) { const l = e - 17, x = 17 + l / 2; fins.push([x, y, z, l, w, FIN_H, 1], [-x, y, z, l, w, FIN_H, 1]); core.push([0, y, z, 34, w, FIN_H, 1]); } else fins.push([0, y, z, 2 * e, w, FIN_H, 1]); }
  for (let j = -30; j < 30; j++) { const x = (j + .5) * GATE; if (abs(x) > R) continue; for (let k = -8; k <= 8; k++) for (const [y0, y1] of [[-22, 50], [76, 148]]) { const y = k * ROW + (y0 + y1) / 2, l = y1 - y0, far = hypot(x, y); if (far > R) continue; const one = far > 260 && r() < .5 ? 26 : 0, L = l + one;
    gates.push([x, y + one / 2, -13, 11, L, 74, .9 + r() * .2]); caps.push([x, y + one / 2, 27, 11, L, 6, 1]); for (const s of [-1, 1]) shell.push([x + s * 7.3, y + one / 2, -12.5, 3.4, L, 75, 1]);
    const mid = x + GATE / 2, near = abs(mid) < 30 && abs(y - 14) < 60; for (const f of [y0 + 22, y0 + 50]) (near ? lump : epi).push([mid, k * ROW + f, -14, 31, 21, 34, .9 + r() * .2]); if (r() < .86) con.push([mid, y, 24, 17, l * (.6 + r() * .36), 44, .9 + r() * .2]); if (r() < .5) con.push([mid, y + (r() - .5) * 30, 66, 13, 13, 48, 1.1]); } }
  const floor = blocks([[0, 0, -FIN_H - 30, R * 2, R * 2, 60, 1]], { color: '#3d434d', roughness: .85, metalness: 0 });
  const fin = { color: '#8f9cb0', roughness: .4, metalness: .25 }, mid = blocks(core, fin), hot = { color: '#a7a0b8', roughness: .45, metalness: .2 }, over = blocks(lump, hot), contacts = blocks(con, { color: '#c9c3bb', roughness: .34, metalness: 1 }); Object.assign(g.userData, { mid, over, contacts }); g.add(floor, mid, over, contacts, blocks(fins, fin), blocks(gates, { color: '#b9bcc4', roughness: .36, metalness: .9 }), blocks(caps, { color: '#6f7683', roughness: .6 }), blocks(shell, { color: '#59606e', roughness: .7 }), blocks(epi, hot)); return g;
}
// Silicon atoms at their real places in the crystal. Only the skin of a ridge is built, plus everything close to the spot.
function atoms() {
  const a = .5431, base = [[0, 0, 0], [0, .5, .5], [.5, 0, .5], [.5, .5, 0]], X = 17.2, skin = [], side = [], near = [], N = 2.5, c = sqrt(.5), inside = (y, z) => abs(y) <= half(z) && z > -FIN_H; const all = Math.ceil((X + 4) / a / c), Z = -30;
  for (let i = -all; i <= all; i++) for (let j = i - 11; j <= i + 11; j++) for (let k = Math.floor(Z / a); k <= 0; k++) for (const b of base) for (const q of [0, .25]) {
    const u = (i + b[0] + q) * a, v = (j + b[1] + q) * a, x = (u + v) * c, y = (u - v) * c, z = (k + b[2] + q) * a - .02; if (abs(x) > X || !inside(y, z)) continue; const d = hypot(x, y, z); if (d < N) { near.push([x, y, z]); continue; }
    if (inside(y + .42, z) && inside(y - .42, z) && inside(y, z + .42) && inside(y + .3, z + .35) && inside(y - .3, z + .35) && d > N + .35) continue; (d < 7 ? skin : side).push([x, y, z]); if (z > -11) (side.next ??= []).push([x, y, z]); }
  near.sort((p, q) => hypot(...p) - hypot(...q)); const odd = near.find(p => p[2] < -.1 && p[2] > -.45 && p[0] > .22 && p[0] < .75 && abs(p[1]) < .45) || near[3], rest = near.filter(p => p !== odd), sticks = [], M = [];
  const pool = [...near, ...skin.filter(p => hypot(...p) < N + .5)]; near.forEach((p, i) => pool.forEach((q, j) => { if (j <= i) return; const l = hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); if (l < .25) sticks.push([p, q]); }));
  const r = rng(31), coat = []; for (const s of [-1, 1]) for (let y = -9; y < 24; y += .3) for (let z = -14; z < 24.4; z += .3) for (const k of [0, 1]) if (r() < (k ? .2 : .97)) coat.push([s * (16.52 - k * .17 - r() * .1), y + r() * .16, z + r() * .16, .9 + r() * .35]);
  const grey = { color: '#8492a8', roughness: .36, metalness: .15 }, g = new THREE.Group(), A = balls(rest.filter(p => hypot(...p) < 1.3), .128, 3, grey), A2 = balls(rest.filter(p => hypot(...p) >= 1.3), .128, 2, grey), B = balls(skin, .128, 1, grey), C = balls(side, .128, 0, grey), E = balls([odd], .128, 4, { color: '#ff6a1a', roughness: .35, emissive: '#ff4a00', emissiveIntensity: .25 }), n = side.next;
  const nx = [28].map(y => { const o = balls(n, .128, 0, grey); o.position.y = y; return o; });
  const cyl = new THREE.CylinderGeometry(1, 1, 1, 14, 1, true).rotateX(PI / 2), mat = new THREE.MeshStandardMaterial({ color: '#7f8a9b', roughness: .5 }); mat.onBeforeCompile = patchSem; const S = new THREE.InstancedMesh(cyl, mat, sticks.length), m = new THREE.Matrix4(), up = V(0, 0, 1); sticks.forEach(([p, q], i) => { const d = V(...q).sub(V(...p)); m.compose(V(...p).addScaledVector(d, .5), new THREE.Quaternion().setFromUnitVectors(up, d.clone().normalize()), V(.026, .026, d.length())); S.setMatrixAt(i, m); }); S.castShadow = S.receiveShadow = true; S.frustumCulled = false;
  const W = balls(coat, .128, 0, { color: '#5b6271', roughness: .6 }); g.add(A, A2, B, C, E, S, W, ...nx); g.userData = { close: [A, A2, E], far: [B, C, W, ...nx], S, count: rest.length + skin.length + side.length + n.length + coat.length }; return g;
}
// the chip's face: a sheet with a hole in it, coloured by the drawings from chipface.js, with the rainbow sheen that fine wiring gives off
const SIZES = [11400, 2300, 460, 90];
function face(lamp, drawn) {
  const rim = .01, P = [], I = [], A = 96, n = 60, hx = DIE[0] / 2, hy = DIE[1] / 2, tx = T.x * 1000, ty = T.y * 1000;
  for (let i = 0; i <= n; i++) for (let j = 0; j < A; j++) { const a = j / A * 2 * PI, r = rim * (16000 / rim) ** (i / n), x = Math.cos(a) * r, y = Math.sin(a) * r, k = min(1, x > 0 ? (hx - tx) / x : x < 0 ? (-hx - tx) / x : 9, y > 0 ? (hy - ty) / y : y < 0 ? (-hy - ty) / y : 9); P.push(x * k, y * k, H / 1000); }
  for (let i = 0; i < n; i++) for (let j = 0; j < A; j++) { const a = i * A + j, b = i * A + (j + 1) % A; I.push(a, a + A, b, b, a + A, b + A); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals();
  const sizes = SIZES, tex = drawn.map(b => { const t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; return t; });
  const m = new THREE.MeshStandardMaterial({ color: '#fff', roughness: .34, metalness: .72, alphaToCoverage: true }), fade = { value: 1 }, u = { t0: { value: tex[0] }, t1: { value: tex[1] }, t2: { value: tex[2] }, t3: { value: tex[3] }, off: { value: new THREE.Vector2(tx, ty) }, lampDir: lamp, sheen: { value: 1 } };
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vP;varying vec3 vA,vB;\nvoid main() {vP=position.xy;vA=normalMatrix*vec3(1.,0.,0.);vB=normalMatrix*vec3(0.,1.,0.);');
    s.fragmentShader = s.fragmentShader.replace('void main() {', `varying vec2 vP;varying vec3 vA,vB;uniform sampler2D t0,t1,t2,t3;uniform vec2 off;uniform vec3 lampDir;uniform float sheen;
vec3 wave(float l){return vec3(exp(-pow((l-.62)/.055,2.))+.25*exp(-pow((l-.44)/.03,2.)),exp(-pow((l-.545)/.05,2.)),exp(-pow((l-.46)/.045,2.)));}
vec3 bow(float a,float d){vec3 c=vec3(0.);for(int i=1;i<6;i++)c+=wave(abs(a)*d/float(i))/float(i);return c;}
vec3 near(sampler2D t,vec3 c,float s){vec2 q=vP/s+.5;float e=.5-max(abs(q.x-.5),abs(q.y-.5));vec3 n=texture2D(t,q).rgb;return mix(c,n,smoothstep(0.,.09,e));}
void main() {`).replace('#include <map_fragment>', `vec3 fc=texture2D(t0,(vP+off)/${sizes[0]}.+.5).rgb;fc=near(t1,fc,${sizes[1]}.);fc=near(t2,fc,${sizes[2]}.);fc=near(t3,fc,${sizes[3]}.);diffuseColor.rgb*=fc*1.25;`)
      .replace('#include <emissivemap_fragment>', `vec3 hv=normalize((viewMatrix*vec4(lampDir,0.)).xyz)+normalize(vViewPosition);float ha=dot(hv,normalize(vA)),hb=dot(hv,normalize(vB)),gd=1.1+fc.b*2.2;totalEmissiveRadiance+=sheen*(.25+fc)*(bow(ha,gd)*exp(-hb*hb*7.)+bow(hb,gd*.8)*exp(-ha*ha*7.))*.55;`); phase(s, fade); };
  const o = new THREE.Mesh(g, m), dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); dm.onBeforeCompile = s => phaseShadow(s, fade); o.customDepthMaterial = dm; o.receiveShadow = o.castShadow = true; o.frustumCulled = false; const G = new THREE.Group(); G.add(o); G.scale.setScalar(1000); G.userData = { u, tex, fade }; return G;
}
// Everything around the chip, in millimetres: cover, small parts, the memory on top, the green carrier. z = 0 is where the switches are.
function parcel() {
  const g = new THREE.Group(), r = rng(9), W = 15.3, Hh = 18, PW = 12.4, PH = 13.4, base = -1, body = [], ends = [], dark = [], text = (lines, w, h, col = '#8e8a84') => { const c = document.createElement('canvas'); c.width = 1024; c.height = Math.round(1024 * h / w); const x = c.getContext('2d'); x.fillStyle = col; x.textBaseline = 'middle'; lines.forEach(([t, s, y]) => { x.font = `600 ${s}px "Segoe UI",sans-serif`; x.fillText(t, 90, y * c.height); }); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: .6, polygonOffset: true, polygonOffsetFactor: -2 })); m.receiveShadow = true; return m; };
  g.add(blocks([[0, 0, base + .12, W, Hh, .24, 1]], { color: '#131a17', roughness: .42, metalness: .1 })); const chips = [[-4.6, 7.9, 3.4, 1.7], [.4, 7.85, 2.2, 1.6], [4.9, 7.9, 3.6, 1.6], [-4.9, -7.9, 2.8, 1.6], [-.6, -7.85, 3, 1.7], [4.4, -7.9, 2.4, 1.6]]; for (const [x, y, w, h] of chips) dark.push([x, y, base + .45, w, h, .42, .8 + r() * .5]);
  for (let x = -7.2; x < 7.3; x += .62) for (let y = -8.6; y < 8.7; y += .43) { if (abs(x) < 6.6 && abs(y) < 6.95) continue; if (chips.some(c => abs(x - c[0]) < c[2] / 2 + .32 && abs(y - c[1]) < c[3] / 2 + .2) || r() < .16) continue; const big = 1, l = .45, w = .24, z = base + .24 + .14 * big; body.push([x, y, z, l * .56, w, .27 * big, .75 + r() * .5]); for (const s of [-1, 1]) ends.push([x + s * l * .4, y, z, l * .2, w * 1.04, .29 * big, 1]); }
  g.add(blocks(body, { color: '#8a6a4c', roughness: .55 }), blocks(ends, { color: '#d8d8d8', roughness: .28, metalness: 1 }), blocks(dark, { color: '#1b1c20', roughness: .5 }));
  const carrier = blocks([[0, 0, -.52, PW, PH, .44, 1]], { color: '#12332b', roughness: .38, metalness: .1 }), pads = [], dots = []; for (let i = -11; i < 12; i++) for (let j = -12; j < 13; j++) if (abs(i * .53) > 4.6 || abs(j * .53) > 5.8) pads.push([i * .53, j * .53, -.24, 1]); for (let x = -3.9; x < 4; x += .15) for (let y = -5.2; y < 5.25; y += .15) if (r() < .93) dots.push([x, y, -.295, 1]); g.add(balls(dots, .045, 1, { color: '#d9a066', roughness: .3, metalness: 1 })); const solder = balls(pads, .17, 2, { color: '#dfe2e6', roughness: .22, metalness: 1 });
  const mem = new THREE.Group(); mem.add(blocks([[0, 0, .5, PW, PH, .72, 1]], { color: '#17181b', roughness: .46 }), blocks([[0, 0, .1, PW, PH, .1, 1]], { color: '#164237', roughness: .5 })); const mark = text([['APL1W01', 150, .3], ['4 GB  LPDDR4', 84, .47]], 11.4, 11.4); mark.position.z = .868; mem.add(mark); const under = pads.map(p => [p[0], p[1], .04, 1]); mem.add(balls(under, .13, 2, { color: '#dfe2e6', roughness: .22, metalness: 1 }));
  const lid = new THREE.Group(); lid.add(blocks([[0, 0, 1.05, W, Hh, .22, 1]], { color: '#1a1918', roughness: .62, metalness: .1 })); for (const [x, y, w, h] of [[0, Hh / 2 - .15, W, .3], [0, -Hh / 2 + .15, W, .3], [W / 2 - .15, 0, .3, Hh], [-W / 2 + .15, 0, .3, Hh]]) lid.add(blocks([[x, y, .06, w, h, 2, 1]], { color: '#a9a7a2', roughness: .3, metalness: 1 }));
  const die = new THREE.Group(), back = blocks([[0, 0, -.125, DIE[0] / 1000, DIE[1] / 1000, .25, 1]], { color: '#8d97a8', roughness: .2, metalness: .95, envMapIntensity: 1.2 }); die.add(back);
  g.add(carrier, solder, mem, lid, die); g.userData = { mem, lid, die }; return g;
}
// ---- the dive itself ----
export function makeDive(v) {
  const root = new THREE.Group(), deep = new THREE.Group(); root.visible = false; let built = null; const P = V(), F = new THREE.Quaternion(), lampDir = v.haze.L; v.scene.add(root); root.add(deep); const dark = new THREE.Mesh(new THREE.PlaneGeometry(4e6, 4e6), new THREE.MeshBasicMaterial({ color: '#050302' })); dark.position.z = -150; deep.add(dark);
  const d = { on: false, u: 0, s: 0, k: 1, P, D, TALL, MM };
  // the drawings start as soon as the phone is on screen, so they are usually ready before anyone asks for them
  let drawn; d.draw = () => drawn ??= Promise.all([0, 1, 2, 3].map(i => new Promise((ok, no) => { const w = new Worker(URL.createObjectURL(new Blob([window.FACE], { type: 'text/javascript' }))); w.onmessage = e => { ok(e.data[1]); w.terminate(); }; w.onerror = no; w.postMessage([[i, SIZES[i], i ? SPOT[0] : DIE[0] / 2, i ? SPOT[1] : DIE[1] / 2, i ? 2048 : 4096]]); })));
  d.build = async () => {
    if (built) return; const pics = await d.draw(), breath = () => new Promise(r => setTimeout(r)); const pack = parcel(); await breath(); const w = wiring(), sw = switches(); await breath(); const at = atoms(); await breath(); const f = face(lampDir, pics); root.add(pack); deep.add(...w, sw, at, f); d.atoms = at.userData.count;
    for (const t of f.userData.tex) { v.r.initTexture(t); await breath(); } built = { pack, w, sw, at, f }; root.visible = true; await v.r.compileAsync(root, v.cam, v.scene); root.visible = d.on;
  };
  const M = p => p.applyQuaternion(Q);
  // put the whole world in place for time u. stageAt(k, p) places the phone: scale k, with its chip socket at p.
  d.pose = (u, stageAt) => {
    d.u = u; const q = at(u), s = q.s, k = d.k = 10 ** s, un = k / MM, c = V(0, 0, 0).lerp(T, ss(2.9, 4.2, u)); d.s = s; const { pack, w, sw, at: A, f } = built, nm = un * 1e-6; d.nm = TALL / nm;                      // d.nm: how much the picture shows, top to bottom
    stageAt(k, M(V(0, 0, -1).sub(c)).multiplyScalar(un).add(P), s < 1.9);
    pack.visible = s < 2.7; pack.quaternion.copy(Q); pack.scale.setScalar(un); pack.position.copy(M(c.clone().negate())).multiplyScalar(un).add(P); const { mem, lid, die } = pack.userData;
    lid.visible = q.lid < .999; lid.position.set(-q.lid * 6, q.lid ** 1.5 * 44, q.lid * 16); lid.rotation.set(-q.lid * .7, q.lid * .3, 0); mem.visible = q.mem < .999; mem.position.set(q.mem ** 1.6 * 26, q.mem * 6, sqrt(q.mem) * 7); mem.rotation.set(q.mem * .3, q.mem * .9, 0);
    const a = PI * (1 - q.flip), rise = Math.sin(PI * q.flip) * 5.4, off = V(0, 0, -.125); die.position.set(0, 0, rise).add(off); die.rotation.set(0, a, 0); die.position.add(V(0, 0, .125).applyAxisAngle(V(0, 1, 0), a));
    F.setFromAxisAngle(V(0, 1, 0), a); deep.quaternion.copy(Q).multiply(F); deep.scale.setScalar(nm); const o = T.clone().sub(off).applyQuaternion(F).add(off).add(V(0, 0, rise)).sub(c); if (u >= 4.2) o.set(0, 0, 0); deep.position.copy(M(o)).multiplyScalar(un).add(P);
    const V0 = d.nm, down = q.flip === 1, seen = 2.1 * V0; f.userData.u.sheen.value = 1 - ss(1.7, 2.9, s) * .85; f.userData.fade.value = ss(24e3, 66e3, V0); f.visible = V0 > 24e3; dark.visible = down && V0 < 2e5;
    let depth = 0; [...w].reverse().forEach(m => { const x = m.userData,          // from the top down: under six layers there is nothing left to see
      a = ss(GONE, SOLID, V0 / x.top); x.fade.value = a; m.material.color.copy(x.tone).multiplyScalar(1 / (1 + .2 * max(0, V0 / x.top - 3.2)));          /* the deeper, the darker */ m.visible = down && V0 < 1.1e5 && a > .004 && x.p * nm > .24 && depth < 6; if (m.visible && a > .5) depth++; m.castShadow = depth < 4; if (m.visible) within(m, seen); });
    const S = sw.userData; sw.visible = down && V0 < 2600; if (sw.visible) { for (const m of sw.children) within(m, seen); S.contacts.userData.fade.value = ss(125, 235, V0); S.contacts.visible = V0 > 125; S.over.userData.fade.value = ss(62, 105, V0); S.over.visible = V0 > 62; } dark.scale.setScalar(V0 * 1e-5); dark.position.z = -min(150, max(6, V0 * 5));
    const grow = 1 - ss(60, 130, V0); v.key.intensity = 6 - 2.6 * (1 - ss(300, 1000, V0)); A.visible = grow > .02; S.mid.visible = grow < .995;
    if (A.visible) { const open = 1 - ss(2.6, 7, V0), near = .128 * grow - .058 * open, far = .128 * grow; for (const m of A.userData.close) m.userData.r.value = near; for (const m of A.userData.far) { m.userData.r.value = far; within(m, seen); } A.userData.S.visible = open > .01; }
    SEM.value = 1 - ss(420, 1100, V0); v.film.uniforms.sem.value = SEM.value; v.film.uniforms.keep.value = 1 - ss(20, 60, V0); v.film.enabled = d.on;
  };
  d.lag = p => root.position.copy(p);
  // the way we look at it: straight on for the chip, then leaning over the hole. [turn sideways, lean]
  d.angle = u => { const K = [[0, -.5, .1], [1, -.35, .16], [2.4, -.34, .3], [3.3, -.26, .2], [4.2, -.2, .32], [6, -.4, .6], [7.6, -.55, .64], [9.2, -.4, .66], [10.3, -.3, .62], [12, -.42, .5]]; let i = 0; while (i < K.length - 2 && u > K[i + 1][0]) i++; const t = ss(K[i][0], K[i + 1][0], u); return [K[i][1] + (K[i + 1][1] - K[i][1]) * t, K[i][2] + (K[i + 1][2] - K[i][2]) * t]; };
  // the lamp hangs over the chip instead of following the camera, high enough to reach the bottom of the hole
  d.light = () => { const g = ss(.3, 1.2, d.s), deepness = ss(5.3, 6.2, d.s), L = V(-.62 + .34 * deepness, .55 + .12 * deepness, .62 + .06 * deepness).normalize(); M(L); v.light(PI / 2, P, 26, L, M(V(.72, .3, .3).normalize())); v.haze.amt.value = .15 * (1 - ss(.3, 2, d.s)); v.haze.even.value = g; };
  d.show = on => { d.on = on; root.visible = on; v.film.enabled = on; if (!on) { SEM.value = 0; v.haze.amt.value = .15; v.haze.even.value = 0; v.key.intensity = 6; } };
  d.spot = (x, y) => { const p = V((x - DIE[0] / 2) / 1000, (DIE[1] / 2 - y) / 1000, .0145).sub(V(0, 0, 0).lerp(T, ss(2.9, 4.2, d.u))); return M(p).multiplyScalar(d.k / MM).add(P); };
  d.names = BLOCKS.filter(b => b[5]).map(b => [b[5], b[0] + b[2] / 2, b[1] + b[3] / 2]);
  return d;
}
export const label = nm => nm < 1 ? `${+(nm).toPrecision(1)} nm` : nm < 1e3 ? `${Math.round(nm)} nm` : nm < 1e6 ? `${Math.round(nm / 1e3)} µm` : `${Math.round(nm / 1e6)} mm`;
