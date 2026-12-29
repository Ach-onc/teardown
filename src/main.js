// The page: loads a model, takes it apart, and keeps improving the picture while nothing moves.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { makeView } from './view.js';
import { buildModel } from './build.js';
import { check } from './check.js';
const $ = s => document.querySelector(s), MODELS = window.MODELS, warnings = [], v = makeView($('#stage canvas')), { scene, cam, key, floor } = v, ctl = new OrbitControls(cam, v.r.domElement); ctl.enableDamping = true; ctl.maxPolarAngle = 1.75;
const R = 24, LAMP = new THREE.Vector3(-42, 74, 58);                   // every model is shown at the same size, so one set of studio lights suits them all
let parts = [], model, open = 0, target = 0, picked = null, stage, still = 0, shot = null, count = 0; const FRAMES = 128;
const ease = t => t * t * (3 - 2 * t), wake = () => { still = 0; if (shot) { shot.done(); shot = null; } };
function load(slug) {
  wake(); model = MODELS[slug]; if (stage) { scene.remove(stage); stage.traverse(m => { m.geometry?.dispose(); [m.material].flat().forEach(x => { x?.map?.dispose(); x?.dispose(); }); }); } stage = new THREE.Group(); warnings.length = 0; picked = null;
  parts = buildModel(model, w => warnings.push(slug + ' ' + w)).map((o, i) => { const d = model.parts[i]; stage.add(o); return { d, o, v: new THREE.Vector3(...[0, 1, 2].map(k => +d.explode?.[k] || 0)), step: +d.step || 1 }; });
  const last = Math.max(...parts.map(p => p.step)); parts.forEach(p => p.k = last > 1 ? (p.step - 1) / (last - 1) : 0); stage.scale.setScalar(R / new THREE.Box3().setFromObject(stage).getBoundingSphere(new THREE.Sphere()).radius); scene.add(stage);
  $('h1').textContent = model.title; $('#sum').textContent = model.summary; $('#list').replaceChildren(...parts.map(p => { const b = document.createElement('button'); b.textContent = p.d.name; b.onclick = () => pick(p); p.b = b; return b; }));
  open = target = 0; $('#x').value = 0; pose(); frame(true); pick(null);
}
const pose = () => { for (const p of parts) p.o.position.copy(p.v).multiplyScalar(ease(Math.min(1, Math.max(0, open * 1.7 - p.k * .7)))); };
// how far back the camera must be so every part is in the picture, with a margin
function reach(dir, s) {
  const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), dir).normalize(), up = new THREE.Vector3().crossVectors(dir, right), ty = Math.tan(cam.fov * Math.PI / 360) * .8, tx = ty * cam.aspect * 1.08, q = new THREE.Vector3(); let d = 10;
  for (const p of parts) { const b = new THREE.Box3().setFromObject(p.o); for (let i = 0; i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).sub(s.center); d = Math.max(d, q.dot(dir) + Math.max(Math.abs(q.dot(right)) / tx, Math.abs(q.dot(up)) / ty)); } } return d;
}
let fit = { c: new THREE.Vector3(), d: 100 };
function frame(jump) {
  const b = new THREE.Box3().setFromObject(stage), s = b.getBoundingSphere(new THREE.Sphere()), dir = jump ? new THREE.Vector3(-.36, .36, .86).normalize() : cam.position.clone().sub(ctl.target).normalize(), d = reach(dir, s); fit = { c: s.center, d }; ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(dir, d);
  floor.position.y = b.min.y - .05; const k = Math.max(1, s.radius / R), c = key.shadow.camera; key.position.copy(LAMP).multiplyScalar(k).add(s.center); key.target.position.copy(s.center); key.target.updateMatrixWorld(); c.left = c.bottom = -s.radius * 1.9; c.right = c.top = s.radius * 1.9; c.near = 5; c.far = 260 * k; c.updateProjectionMatrix(); v.dirty = true;
}
function pick(p) {
  wake(); picked = p; for (const q of parts) { q.b.className = q === p ? 'on' : ''; q.o.traverse(m => { if (m.isMesh) for (const x of [m.material].flat()) if (x.emissive) { x.userData.e ??= [x.emissive.getHex(), x.emissiveIntensity]; x.emissive.set(q === p ? '#ff7a2a' : x.userData.e[0]); x.emissiveIntensity = q === p ? .16 : x.userData.e[1]; } }); }
  $('#card').hidden = !p; if (!p) return; const s = model.sources?.[p.d.source]; $('#card h2').textContent = p.d.name; $('#card p').textContent = p.d.does;
  const a = $('#card a'); a.textContent = !s ? 'Best guess: no source names this part' : (s.exact ? 'Confirmed: ' : 'Typical for this kind of thing: ') + s.title; if (s && /^https:\/\/(www\.ifixit\.com|en\.wikipedia\.org)\//.test(s.url)) a.href = s.url; else a.removeAttribute('href');
}
const ray = new THREE.Raycaster(); let down;
const hit = (x, y) => { const b = v.r.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), cam); return ray.intersectObject(stage, true)[0]; };
v.r.domElement.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]);
v.r.domElement.addEventListener('pointerup', e => { if (Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return; let o = hit(e.clientX, e.clientY)?.object; while (o && o.parent !== stage) o = o.parent; pick(parts.find(p => p.o === o) || null); });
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
  if (Math.abs(target - open) > .0005) { open += (target - open) * .12; if (Math.abs(target - open) <= .0005) open = target; pose(); frame(false); wake(); }
  if (!shot) ctl.update(); if (still++ < 12) { v.focus += (focus() - v.focus) * .3; v.render(); } else if (count < FRAMES || !shot) expose(3);
}
v.r.setAnimationLoop(tick);
const VIEWS = { front: [0, .05, 1], back: [0, .05, -1], left: [-1, .05, .01], right: [1, .05, .01], top: [0, 1, .01], corner: [-.36, .36, .86] };
window.T = { v, load, warnings, check() { wake(); const k = stage.scale.x; stage.scale.setScalar(1); stage.updateMatrixWorld(true); const r = check(parts); stage.scale.setScalar(k); stage.updateMatrixWorld(true); return r; },
  set(x) { open = target = x; $('#x').value = x; pose(); frame(true); wake(); }, look(n, zoom = 1) { frame(true); const c = fit.c; cam.position.copy(c).addScaledVector(new THREE.Vector3(...(VIEWS[n] || n)).normalize(), fit.d / zoom); ctl.target.copy(c); ctl.update(); wake(); },
  near(id, zoom, dir) { const b = new THREE.Box3().setFromObject(parts.find(p => p.d.id === id).o), s = b.getBoundingSphere(new THREE.Sphere()); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(new THREE.Vector3(...dir).normalize(), s.radius * zoom); ctl.update(); wake(); }, photo(n) { v.r.setAnimationLoop(null); wake(); for (let i = 0; i < 3; i++) v.render(); expose(n); }, live() { wake(); v.r.setAnimationLoop(tick); }, pick: i => pick(parts[i]) };
