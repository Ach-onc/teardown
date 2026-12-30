// Loads a real 3D model made by a person (a .glb file) and splits it into parts using its catalogue card in library/.
import * as THREE from 'three';
import { layers } from './apart.js';
import { finish, shape } from './finish.js';
import { quick } from './quick.js';
import { lcd } from './lcd.js';
// look.screen = [across, up]: lay the picture flat over the whole piece once and let it shine, for screens whose own picture is stretched
function lay(m, [a, b]) {
  const g = m.geometry = m.geometry.clone(), P = g.attributes.position, get = { x: i => P.getX(i), y: i => P.getY(i), z: i => P.getZ(i) }, uv = new Float32Array(P.count * 2);
  [a, b].forEach((n, k) => { const s = n[0] === '-' ? -1 : 1, f = get[n.at(-1)], all = Array.from({ length: P.count }, (_, i) => s * f(i)), lo = Math.min(...all), size = Math.max(...all) - lo; all.forEach((x, i) => { uv[i * 2 + k] = (x - lo) / size; }); });
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); const t = m.material.map = m.material.map.clone(); t.offset.set(0, 0); t.repeat.set(1, 1); t.rotation = 0; t.matrixAutoUpdate = true; t.needsUpdate = true; m.material.emissiveMap = t; m.material.emissive.set('#ffffff'); m.material.emissiveIntensity = .55; m.material.color.set('#444444');
}
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
const loader = new GLTFLoader(), files = {};
// each model sits in its own script file, so the page works straight from disk and only loads what you open
const fetchModel = slug => files[slug] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = `models/${slug}.js`; s.onload = () => { const t = window.GLB[slug], b = atob(t), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); delete window.GLB[slug]; new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer().then(ok, no); }; s.onerror = no; document.head.append(s); });
// The iPhone's author animated it, so it plays that. Everything else is taken apart by apart.js in the same style.
function played(root, clips, card) {
  const clip = clips.toSorted((a, b) => b.duration - a.duration)[0], mix = new THREE.AnimationMixer(root), act = mix.clipAction(clip); act.setLoop(THREE.LoopOnce); act.clampWhenFinished = true; act.play(); const a = card.closed ?? 0, b = card.open ?? clip.duration;
  return t => { act.reset(); act.time = a + (b - a) * t; mix.update(0); };
}
// put the model in the closed pose its author saved, and turn bendy meshes into plain ones that can be moved freely
function settle(root, clips, card) {
  const clip = clips.find(c => c.name === card.pose) || (card.pose === 'start' && clips.toSorted((a, b) => b.duration - a.duration)[0]); if (clip) { const mix = new THREE.AnimationMixer(root); mix.clipAction(clip).play(); mix.update(0); } root.updateMatrixWorld(true);
  const bendy = []; root.traverse(m => { if (m.isMesh && (m.isSkinnedMesh || m.morphTargetInfluences?.length)) bendy.push(m); });
  for (const m of bendy) { const g = m.geometry.clone(), a = g.attributes.position, out = new Float32Array(a.count * 3), v = new THREE.Vector3(); for (let i = 0; i < a.count; i++) m.getVertexPosition(i, v).toArray(out, i * 3); g.setAttribute('position', new THREE.BufferAttribute(out, 3)); g.morphAttributes = {}; g.deleteAttribute('skinIndex'); g.deleteAttribute('skinWeight'); g.computeVertexNormals(); g.computeBoundingBox(); g.computeBoundingSphere(); const n = new THREE.Mesh(g, m.material); n.name = m.name; n.position.copy(m.position); n.quaternion.copy(m.quaternion); n.scale.copy(m.scale); m.parent.add(n); m.removeFromParent(); }
}
export async function loadReal(slug, card) {
  const g = await loader.parseAsync((await fetchModel(slug)).slice(0), ''), root = g.scene, wrap = new THREE.Group(), parts = new Map(), meshes = [], drop = []; wrap.add(root); if (card.stand) { const z = new THREE.Vector3(...card.stand.front).normalize(), y = new THREE.Vector3(...card.stand.up); y.addScaledVector(z, -y.dot(z)).normalize(); wrap.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z).transpose()); }
  if (!card.animated) settle(root, g.animations, card);
  root.traverse(m => { if (!m.isMesh) return;
    let n = m.name, q = m.parent; if (q?.name && !/^Object_\d+$/.test(q.name) && n.startsWith(q.name + '_')) n = q.name; while (q && q !== root && /^(Object_\d+|)$/.test(n)) { n = q.name; q = q.parent; } n = card.name ? n.replace(new RegExp(card.name), '') : n; if (card.hide && new RegExp(card.hide, 'i').test(n)) return drop.push(m); const hit = card.parts.find(p => new RegExp(p.match, 'i').test(n)), key = hit ? hit.name : n;
    m.material = m.material.clone(); if (m.material.transmission > 0) { m.material.transmission = 0; m.material.transparent = true; m.material.opacity = Math.min(m.material.opacity, .3); } if (card.solid && new RegExp(card.solid).test(n)) Object.assign(m.material, { transparent: false, opacity: 1, depthWrite: true }); if (card.double && new RegExp(card.double).test(n)) m.material.side = THREE.DoubleSide; m.castShadow = m.receiveShadow = !m.material.transparent; m.frustumCulled = false; m.userData.raw = n; meshes.push(m);
    if (!parts.has(key)) parts.set(key, { name: hit?.name || n.replace(/[_.]+/g, ' ').trim(), does: hit?.does || '', order: hit ? card.parts.indexOf(hit) : 999, one: !!hit?.one, meshes: [], raw: new Set() }); parts.get(key).meshes.push(m); parts.get(key).raw.add(n); });
  drop.forEach(m => m.removeFromParent());
  // leftovers the author forgot far away from the object would spoil the framing
  root.updateMatrixWorld(true); const at = meshes.map(m => new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3())), mid = k => at.map(c => c[k]).sort((x, y) => x - y)[at.length >> 1], C = new THREE.Vector3(mid('x'), mid('y'), mid('z')), far = at.map(c => c.distanceTo(C)), lim = far.toSorted((x, y) => x - y)[far.length * .9 | 0] * 1.5;
  if (card.tidy) meshes.slice().forEach((m, i) => { if (far[i] > lim) { m.removeFromParent(); meshes.splice(meshes.indexOf(m), 1); for (const [k, q] of parts) { q.meshes = q.meshes.filter(x => x !== m); q.raw = new Set(q.meshes.map(x => x.userData.raw)); if (!q.meshes.length) parts.delete(k); } } }); wrap.updateMatrixWorld(true); const list = [...parts.values()].sort((a, b) => a.order - b.order);
  if (card.look) { const k = 24 / new THREE.Box3().setFromObject(wrap).getBoundingSphere(new THREE.Sphere()).radius; for (const m of meshes) { const look = card.look.find(l => (!l.material || new RegExp(l.material).test(m.material.name)) && (!l.piece || new RegExp(l.piece).test(m.userData.raw))); if (!look) continue; const w = new THREE.Matrix3().setFromMatrix4(m.matrixWorld), s = shape([m]), own = d => d.clone().applyMatrix3(w.clone().transpose()).normalize(); m.material = finish(m.material, look, k * m.matrixWorld.getMaxScaleOnAxis(), own(s.thin), own(s.long), own(new THREE.Vector3().crossVectors(s.long, s.thin)));
    if (look.lcd) m.material.map = lcd(look.lcd, look.paper, look.ink); if (look.screen && m.material.map) lay(m, look.screen); } }
  meshes.forEach(quick);
  return { wrap, parts: list, pose: card.animated ? played(root, g.animations, card) : layers(meshes, card, m => list.find(p => p.meshes.includes(m)).name) };
}
