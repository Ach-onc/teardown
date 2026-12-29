// Loads a real 3D model made by a person (a .glb file) and splits it into parts using its catalogue card in library/.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
const loader = new GLTFLoader(), files = {};
// each model sits in its own script file, so the page works straight from disk and only loads what you open
const fetchModel = slug => files[slug] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = `models/${slug}.js`; s.onload = () => { const t = window.GLB[slug], b = atob(t), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); delete window.GLB[slug]; ok(a.buffer); }; s.onerror = no; document.head.append(s); });
// Three ways to come apart: the author's own animation, a slide between two poses the author saved, or straight out from the middle.
function motion(root, clips, card, meshes) {
  const how = card.explode;
  if (how === 'animation') { const clip = clips.toSorted((a, b) => b.duration - a.duration)[0], mix = new THREE.AnimationMixer(root), act = mix.clipAction(clip); act.setLoop(THREE.LoopOnce); act.clampWhenFinished = true; act.play(); const a = card.closed ?? 0, b = card.open ?? clip.duration; return t => { act.reset(); act.time = a + (b - a) * t; mix.update(0); }; }
  if (how?.from) { const at = n => { const mix = new THREE.AnimationMixer(root), act = mix.clipAction(clips.find(c => c.name === n)); act.play(); mix.update(0); const s = new Map(); root.traverse(o => s.set(o, [o.position.clone(), o.quaternion.clone(), o.scale.clone()])); act.stop(); return s; }, A = at(how.from), B = at(how.to); return t => { for (const [o, [p, q, k]] of A) { const b = B.get(o); o.position.lerpVectors(p, b[0], t); o.quaternion.slerpQuaternions(q, b[1], t); o.scale.lerpVectors(k, b[2], t); } }; }
  const all = new THREE.Box3().setFromObject(root), mid = all.getCenter(new THREE.Vector3()), list = meshes.map(m => { const c = new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3()).sub(mid), p = m.parent.worldToLocal(c.clone().multiplyScalar(card.spread ?? 1.2).add(m.getWorldPosition(new THREE.Vector3()))); return [m, m.position.clone(), m.position.clone().add(p.sub(m.parent.worldToLocal(m.getWorldPosition(new THREE.Vector3()))))]; });
  return t => list.forEach(([m, a, b]) => m.position.lerpVectors(a, b, t));
}
export async function loadReal(slug, card) {
  const g = await loader.parseAsync((await fetchModel(slug)).slice(0), ''), root = g.scene, wrap = new THREE.Group(), parts = new Map(), meshes = [], drop = []; wrap.add(root); if (card.turn) wrap.rotation.set(...card.turn.map(v => v * Math.PI / 180));
  root.traverse(m => { if (!m.isMesh) return;
    let n = m.name, q = m.parent; if (q?.name && !/^Object_\d+$/.test(q.name) && n.startsWith(q.name + '_')) n = q.name; while (q && q !== root && /^(Object_\d+|)$/.test(n)) { n = q.name; q = q.parent; } n = card.name ? n.replace(new RegExp(card.name), '') : n; if (card.hide && new RegExp(card.hide, 'i').test(n)) return drop.push(m); const hit = card.parts.find(p => new RegExp(p.match, 'i').test(n)), key = hit ? hit.name : n;
    m.material = m.material.clone(); if (m.material.transmission > 0) { m.material.transmission = 0; m.material.transparent = true; m.material.opacity = Math.min(m.material.opacity, .3); } m.castShadow = m.receiveShadow = !m.material.transparent; m.frustumCulled = false; m.userData.raw = n; meshes.push(m);
    if (!parts.has(key)) parts.set(key, { name: hit?.name || n.replace(/[_.]+/g, ' ').trim(), does: hit?.does || '', order: hit ? card.parts.indexOf(hit) : 999, meshes: [], raw: new Set() }); parts.get(key).meshes.push(m); parts.get(key).raw.add(n); });
  drop.forEach(m => m.removeFromParent());
  // leftovers the author forgot far away from the object would spoil the framing
  root.updateMatrixWorld(true); const at = meshes.map(m => new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3())), mid = k => at.map(c => c[k]).sort((x, y) => x - y)[at.length >> 1], C = new THREE.Vector3(mid('x'), mid('y'), mid('z')), far = at.map(c => c.distanceTo(C)), lim = far.toSorted((x, y) => x - y)[far.length * .9 | 0] * 1.5;
  if (card.tidy) meshes.slice().forEach((m, i) => { if (far[i] > lim) { m.removeFromParent(); meshes.splice(meshes.indexOf(m), 1); for (const [k, q] of parts) { q.meshes = q.meshes.filter(x => x !== m); q.raw = new Set(q.meshes.map(x => x.userData.raw)); if (!q.meshes.length) parts.delete(k); } } }); wrap.updateMatrixWorld(true); return { wrap, clips: g.animations, parts: [...parts.values()].sort((a, b) => a.order - b.order), pose: motion(root, g.animations, card, meshes) };
}
