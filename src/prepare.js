// Used once by prepare.py, not by the page: rounds the pieces of one model and hands the new points back.
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { smooth } from './smooth.js';
const b64 = a => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); };
window.prepare = async (url, opt) => {
  const g = await new GLTFLoader().parseAsync(await (await fetch(url)).arrayBuffer(), ''), out = [], seen = new Set(), skip = opt.skip && new RegExp(opt.skip); g.scene.traverse(m => { if (!m.isMesh || m.isSkinnedMesh || m.morphTargetInfluences?.length || skip?.test(m.name + ' ' + m.parent.name)) return; const a = g.parser.associations.get(m), key = a.meshes + ',' + (a.primitives ?? 0); if (seen.has(key)) return; seen.add(key); const n = smooth(m.geometry, opt), u = n.userData, old = (m.geometry.index?.count || m.geometry.attributes.position.count) / 3, r = { mesh: a.meshes, prim: a.primitives ?? 0, name: m.parent.name || m.name, bend: u.bend, levels: u.levels, old }; if (u.levels) { r.p = b64(n.attributes.position.array); r.n = b64(n.attributes.normal.array); r.u = n.attributes.uv ? b64(n.attributes.uv.array) : null; r.i = b64(n.index.array); r.tris = n.index.count / 3; } out.push(r); }); return out;
};
