// The page: loads a model, takes it apart, and keeps improving the picture while nothing moves.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { makeView } from './view.js';
import { loadReal } from './real.js';
const $ = s => document.querySelector(s), MODELS = window.LIBRARY, v = makeView($('#stage canvas')), { scene, cam, key, floor } = v, ctl = new OrbitControls(cam, v.r.domElement); ctl.enableDamping = true; ctl.maxPolarAngle = 1.75;
const R = 24, LAMP = new THREE.Vector3(-42, 74, 58);                   // every model is shown at the same size, so one set of studio lights suits them all
let parts = [], model, move = () => {}, asked = '', open = 0, target = 0, picked = null, stage, still = 0, shot = null, count = 0; const FRAMES = 128;
const ease = t => t * t * (3 - 2 * t), wake = () => { still = 0; if (shot) { shot.done(); shot = null; } };
async function load(slug) {
  asked = slug; $('#wait').hidden = false; const card = MODELS[slug]; let got; try { got = await loadReal(slug, card); } catch (e) { console.error(e); $('#wait').textContent = 'This model did not load.'; return; } if (asked !== slug) return; $('#wait').hidden = true;
  wake(); model = card; if (stage) { scene.remove(stage); stage.traverse(m => { m.geometry?.dispose(); m.material?.map?.dispose(); m.material?.dispose(); }); } picked = null; parts = got.parts; move = got.pose; stage = new THREE.Group(); stage.add(got.wrap); move(0); stage.updateMatrixWorld(true);
  stage.scale.setScalar(R / new THREE.Box3().setFromObject(stage).getBoundingSphere(new THREE.Sphere()).radius); scene.add(stage); $('#pick').value = slug;
  $('h1').textContent = model.title; $('#sum').textContent = model.summary; $('#by').href = model.source; $('#by').textContent = `3D model by ${model.author}, ${model.licence}`; $('#list').replaceChildren(...parts.map(p => { const b = document.createElement('button'); b.textContent = p.name + (p.raw.size > 1 ? ` (${p.raw.size})` : ''); b.onclick = () => pick(p); p.b = b; return b; }));
  open = target = 0; $('#x').value = 0; frame(true); pick(null);
}
const pose = () => { move(open); stage.updateMatrixWorld(true); };
// how far back the camera must be so every part is in the picture, with a margin
function reach(dir, s) {
  const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), dir).normalize(), up = new THREE.Vector3().crossVectors(dir, right), ty = Math.tan(cam.fov * Math.PI / 360) * .8, tx = ty * cam.aspect * 1.08, q = new THREE.Vector3(); let d = 10;
  for (const p of parts) { const b = new THREE.Box3(); for (const m of p.meshes) b.expandByObject(m); for (let i = 0; i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).sub(s.center); d = Math.max(d, q.dot(dir) + Math.max(Math.abs(q.dot(right)) / tx, Math.abs(q.dot(up)) / ty)); } } return d;
}
let fit = { c: new THREE.Vector3(), d: 100 };
function frame(jump) {
  const b = new THREE.Box3().setFromObject(stage), s = b.getBoundingSphere(new THREE.Sphere()), dir = jump ? new THREE.Vector3(...(model.view || [-.36, .36, .86])).normalize() : cam.position.clone().sub(ctl.target).normalize(), d = reach(dir, s); fit = { c: s.center, d }; ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(dir, d);
  floor.position.y = b.min.y - .05; const k = Math.max(1, s.radius / R), c = key.shadow.camera; key.position.copy(LAMP).multiplyScalar(k).add(s.center); key.target.position.copy(s.center); key.target.updateMatrixWorld(); c.left = c.bottom = -s.radius * 1.9; c.right = c.top = s.radius * 1.9; c.near = 5; c.far = 260 * k; c.updateProjectionMatrix(); v.dirty = true;
}
function pick(p) {
  wake(); picked = p; for (const q of parts) { q.b.className = q === p ? 'on' : ''; for (const m of q.meshes) { const x = m.material; if (!x.emissive) continue; x.userData.e ??= [x.emissive.getHex(), x.emissiveIntensity, x.emissiveMap]; x.emissive.set(q === p ? '#ff7a2a' : x.userData.e[0]); x.emissiveIntensity = q === p ? .22 : x.userData.e[1]; const map = q === p ? null : x.userData.e[2]; if (x.emissiveMap !== map) { x.emissiveMap = map; x.needsUpdate = true; } } }
  $('#card').hidden = !p; if (!p) return; $('#card h2').textContent = p.name; $('#card p').textContent = p.does; p.b.scrollIntoView({ block: 'nearest' });
}
const ray = new THREE.Raycaster(); let down;
const hit = (x, y) => { const b = v.r.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), cam); return stage && ray.intersectObject(stage, true)[0]; };
v.r.domElement.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]);
v.r.domElement.addEventListener('pointerup', e => { if (Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return; const o = hit(e.clientX, e.clientY)?.object; pick(parts.find(p => p.meshes.includes(o)) || null); });
$('#x').oninput = e => { target = +e.target.value; wake(); }; $('#pick').onchange = e => load(e.target.value); for (const k in MODELS) $('#pick').add(new Option(MODELS[k].title, k));
ctl.addEventListener('change', () => { if (!busy) wake(); }); addEventListener('resize', () => { wake(); v.resize(); frame(false); });
// While nothing moves, take the same picture again and again through slightly different spots of the lens and the lamp, and average them.
let busy = false;
function expose(n) {
  busy = true; const p = cam.position.clone(), l = key.position.clone();
  if (!shot) { const q = v.r.getDrawingBufferSize(new THREE.Vector2()); v.focus = focus(); shot = v.exposure(q.x, q.y, { lamp: 15, aperture: .5 }); count = 0; }
  for (let i = 0; i < n; i++) { shot.add(); cam.position.copy(p); key.position.copy(l); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); count++; } shot.develop(); busy = false;
}
const focus = () => { const b = v.r.domElement.getBoundingClientRect(), h = hit(b.left + b.width / 2, b.top + b.height / 2); return Math.max(10, (h ? h.distance : fit.d) * .985); };
v.quality(0); v.resize(); load(Object.keys(MODELS)[0]);
function tick() {
  if (!stage) return;
  if (Math.abs(target - open) > .0005) { open += (target - open) * .12; if (Math.abs(target - open) <= .0005) open = target; pose(); frame(false); wake(); }
  if (!shot) ctl.update(); if (still++ < 12) { v.focus += (focus() - v.focus) * .3; v.render(); } else if (count < FRAMES || !shot) expose(3);
}
v.r.setAnimationLoop(tick);
const VIEWS = { front: [0, .05, 1], back: [0, .05, -1], left: [-1, .05, .01], right: [1, .05, .01], top: [0, 1, .01], corner: [-.36, .36, .86] };
window.T = { v, load, aim(c, r) { ctl.target.set(...c); cam.position.copy(ctl.target).addScaledVector(new THREE.Vector3(-.5, .45, .75).normalize(), Math.max(r * 4.2, .5)); ctl.update(); wake(); }, raw: () => parts.flatMap(p => [...p.raw].map(r => [r, p.name])), only(r) { const b = new THREE.Box3(); for (const p of parts) for (const m of p.meshes) { m.visible = !r || m.userData.raw === r; if (m.visible) b.expandByObject(m); } const s = b.getBoundingSphere(new THREE.Sphere()); return [s.center.toArray().map(x => +x.toFixed(1)), +s.radius.toFixed(2)]; }, parts: () => parts.map(p => [p.name, p.raw.size, p.does ? 1 : 0]), set(x) { open = target = x; $('#x').value = x; pose(); frame(true); wake(); }, look(n, zoom = 1) { frame(true); const c = fit.c; cam.position.copy(c).addScaledVector(new THREE.Vector3(...(VIEWS[n] || n)).normalize(), fit.d / zoom); ctl.target.copy(c); ctl.update(); wake(); },
  near(name, zoom, dir) { const b = new THREE.Box3(); for (const m of parts.find(p => p.name === name).meshes) b.expandByObject(m); const s = b.getBoundingSphere(new THREE.Sphere()); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(new THREE.Vector3(...dir).normalize(), s.radius * zoom); ctl.update(); wake(); }, spread(n) { const r = []; for (let i = 0; i <= n; i++) { move(i / n); stage.updateMatrixWorld(true); r.push(+new THREE.Box3().setFromObject(stage).getSize(new THREE.Vector3()).length().toFixed(1)); } move(open); return r; },
  photo(n) { v.r.setAnimationLoop(null); wake(); for (let i = 0; i < 3; i++) v.render(); expose(n); }, live() { wake(); v.r.setAnimationLoop(tick); } };
