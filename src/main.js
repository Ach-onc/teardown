// The page: loads a model, takes it apart, and keeps improving the picture while nothing moves.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { makeView } from './view.js';
import { loadReal } from './real.js';
import { shape } from './finish.js';
const $ = s => document.querySelector(s), MODELS = window.LIBRARY, v = makeView($('#stage canvas')), { scene, cam, key, floor } = v, ctl = new OrbitControls(cam, v.r.domElement); ctl.enableDamping = true; ctl.maxPolarAngle = 1.75;
const R = 24, LAMP = new THREE.Vector3(-42, 74, 58);                   // every model is shown at the same size, so one set of studio lights suits them all
let parts = [], model, move = () => {}, asked = '', open = 0, target = 0, sel = null, alone = null, fly = null, stage, still = 0, shot = null, count = 0; const FRAMES = 128;
const ease = t => t * t * (3 - 2 * t), V = (...a) => new THREE.Vector3(...a), boxOf = ms => { const b = new THREE.Box3(); for (const m of ms) b.expandByObject(m); return b; }, ballOf = ms => boxOf(ms).getBoundingSphere(new THREE.Sphere()), shown = () => alone ? alone.meshes : parts.flatMap(p => p.meshes), wake = () => { still = 0; if (shot) { shot.done(); shot = null; } };
async function load(slug) {
  asked = slug; $('#wait').hidden = false; const card = MODELS[slug]; let got; try { got = await loadReal(slug, card); } catch (e) { console.error(e); $('#wait').textContent = 'This model did not load.'; return; } if (asked !== slug) return; $('#wait').hidden = true;
  wake(); model = card; if (stage) { scene.remove(stage); stage.traverse(m => { m.geometry?.dispose(); m.material?.map?.dispose(); m.material?.dispose(); }); } sel = alone = fly = null; document.body.classList.remove('alone'); parts = got.parts; move = got.pose; stage = new THREE.Group(); stage.add(got.wrap); move(0); stage.updateMatrixWorld(true);
  stage.scale.setScalar(R / new THREE.Box3().setFromObject(stage).getBoundingSphere(new THREE.Sphere()).radius); scene.add(stage); $('#pick').value = slug;
  $('h1').textContent = model.title; $('#sum').textContent = model.summary; $('#by').href = model.source; $('#by').textContent = `3D model by ${model.author}, ${model.licence}`; $('#list').replaceChildren(...parts.map(p => { const b = document.createElement('button'); b.textContent = p.name + (p.raw.size > 1 ? ` (${p.raw.size})` : ''); b.onclick = () => choose(p); p.b = b; return b; }));
  open = target = 0; $('#x').value = 0; frame(true); glow(null);
}
const pose = () => { const c = sel && !alone && ballOf(sel.meshes).center; move(open); stage.updateMatrixWorld(true); if (c) { c.sub(ballOf(sel.meshes).center).negate(); ctl.target.add(c); cam.position.add(c); if (fly) { fly.b.add(c); fly.a.add(c); } } };
// how far back the camera must be so everything shown is in the picture; fill = how much of the screen it may take
function reach(dir, c, fill = .8) {
  const right = V().crossVectors(V(0, 1, 0), dir).normalize(), up = V().crossVectors(dir, right), ty = Math.tan(cam.fov * Math.PI / 360) * fill, tx = ty * cam.aspect * 1.08, q = V(); let d = 10;
  for (const m of shown()) { const b = new THREE.Box3().expandByObject(m); for (let i = 0; i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).sub(c); d = Math.max(d, q.dot(dir) + Math.max(Math.abs(q.dot(right)) / tx, Math.abs(q.dot(up)) / ty)); } } return d;
}
let fit = { c: V(), d: 100 };
// the floor and the lamp follow whatever is on show
function ground() {
  const b = boxOf(shown()), s = b.getBoundingSphere(new THREE.Sphere()), k = Math.max(1, s.radius / R), c = key.shadow.camera; floor.position.y = b.min.y - .05; key.position.copy(LAMP).multiplyScalar(k).add(s.center); key.target.position.copy(s.center); key.target.updateMatrixWorld(); c.left = c.bottom = -s.radius * 1.9; c.right = c.top = s.radius * 1.9; c.near = 5; c.far = 260 * k; c.updateProjectionMatrix(); v.dirty = true; return s;
}
function frame(jump) {
  const s = ground(); if (sel && !alone && !jump) return; const dir = jump ? V(...(model.view || [-.36, .36, .86])).normalize() : cam.position.clone().sub(ctl.target).normalize(), d = reach(dir, s.center, alone ? .9 : .8); fit = { c: s.center, d }; fly = null; ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(dir, d);
}
// glide the camera to look at c, from direction dir, at distance d
const glide = (c, dir, d, time = .7) => { fly = { t: 0, time, a: ctl.target.clone(), b: c.clone(), u: cam.position.clone().sub(ctl.target).normalize(), w: dir.clone().normalize(), d0: cam.position.distanceTo(ctl.target), d1: d }; wake(); };
function step(dt) {
  if (!fly) return; const f = fly; f.t = Math.min(1, f.t + dt / f.time); const e = ease(f.t), n = f.u.clone().lerp(f.w, e); if (n.lengthSq() < .01) n.copy(f.w); ctl.target.lerpVectors(f.a, f.b, e); cam.position.copy(ctl.target).addScaledVector(n.normalize(), f.d0 * (f.d1 / f.d0) ** e); if (f.t === 1) fly = null; wake();
}
function glow(ms) {
  for (const p of parts) { p.b.className = sel?.part === p ? 'on' : ''; for (const m of p.meshes) { const x = m.material, on = !!ms?.includes(m); if (!x.emissive) continue; x.userData.e ??= [x.emissive.getHex(), x.emissiveIntensity, x.emissiveMap]; x.emissive.set(on ? '#ff7a2a' : x.userData.e[0]); x.emissiveIntensity = on ? .22 : x.userData.e[1]; const map = on ? null : x.userData.e[2]; if (x.emissiveMap !== map) { x.emissiveMap = map; x.needsUpdate = true; } } }
  $('#card').hidden = !sel; if (!sel) return; $('#card h2').textContent = sel.part.name; $('#card p').textContent = sel.part.does; $('#card small').textContent = alone ? '' : 'Click it again to see it on its own.'; sel.part.b.scrollIntoView({ block: 'nearest' });
}
// First click: the part glows, and becomes the centre that you turn around, zoom into and focus on. Second click: the part on its own.
function pick(part, mesh) {
  wake(); if (!part) { if (sel) { sel = null; const s = ground(), dir = cam.position.clone().sub(ctl.target).normalize(); fit = { c: s.center, d: reach(dir, s.center) }; glide(s.center, dir, fit.d); } return glow(null); }
  sel = { part, meshes: mesh ? part.meshes.filter(m => m.userData.raw === mesh.userData.raw) : part.meshes, whole: !mesh }; glow(sel.meshes); const s = ballOf(sel.meshes), d = cam.position.distanceTo(ctl.target); glide(s.center, cam.position.clone().sub(ctl.target), Math.min(d, Math.max(s.radius * 7, d * .5)));
}
function choose(p) { if (alone) { if (sel.part === p) return; const old = alone; back(true); pick(p); solo(); alone.home = old.home; } else if (sel?.part === p) solo(); else pick(p); }
function solo() {
  const home = { p: cam.position.clone(), t: ctl.target.clone() }; let ms = sel.meshes;
  if (sel.whole && sel.part.one) { const o = ms.map(m => [ballOf([m]).radius, m]).sort((a, b) => a[0] - b[0]); ms = [o[o.length >> 1][1]]; }          // screws and the like: show a typical one
  else if (sel.whole) { move(0); stage.updateMatrixWorld(true); }                                                                                       // a part made of several pieces: show it put together
  const s = ballOf(ms), k = R / s.radius; alone = { meshes: ms, home, scale: stage.scale.x }; for (const p of parts) for (const m of p.meshes) m.visible = ms.includes(m);
  // blow the part up to the size the studio lights were made for
  stage.scale.multiplyScalar(k); stage.position.copy(s.center).multiplyScalar(1 - k); stage.updateMatrixWorld(true); document.body.classList.add('alone'); glow(null);
  const u = cam.position.clone().sub(ctl.target).normalize(), f = shape(ms), n = f.thin.multiplyScalar(f.thin.dot(u) < 0 ? -1 : 1), dir = f.flat < .55 && n.dot(u) < .75 ? n.multiplyScalar(.8).addScaledVector(u, .6) : u; if (dir.y < .12) dir.y = .12; dir.normalize();
  const c = ground().center; ctl.target.copy(c); cam.position.copy(c).addScaledVector(u, Math.min(330, Math.max(150, home.p.distanceTo(home.t) * k))); fit = { c, d: reach(dir, c, .9) }; glide(c, dir, fit.d, .8);
}
function back(quiet) {
  if (!alone) return; const h = alone.home; stage.scale.setScalar(alone.scale); stage.position.set(0, 0, 0); alone = null; document.body.classList.remove('alone'); for (const p of parts) for (const m of p.meshes) m.visible = true; move(open); stage.updateMatrixWorld(true); ground(); glow(sel.meshes); fly = null; ctl.target.copy(h.t); cam.position.copy(h.p); wake(); if (quiet) return;
  const s = ballOf(sel.meshes); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(h.p.clone().sub(h.t).normalize(), Math.max(s.radius * 3, 8)); glide(h.t, h.p.clone().sub(h.t), h.p.distanceTo(h.t));
}
const ray = new THREE.Raycaster(); let down;
const hit = (x, y) => { const b = v.r.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), cam); return stage && ray.intersectObjects(shown(), false)[0]; };
let last = [0, 0, 0]; v.r.domElement.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]); v.r.domElement.addEventListener('wheel', () => fly = null, { passive: true });
v.r.domElement.addEventListener('pointerup', e => { if (Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return; const o = hit(e.clientX, e.clientY)?.object, again = e.timeStamp - last[2] < 450 && Math.hypot(e.clientX - last[0], e.clientY - last[1]) < 8; last = [e.clientX, e.clientY, e.timeStamp];
  if (alone) { if (!o && !again) back(); } else if (sel && (sel.meshes.includes(o) || again)) solo(); else pick(parts.find(p => p.meshes.includes(o)) || null, o); });
$('#back').onclick = () => back(); addEventListener('keydown', e => { if (e.key === 'Escape') alone ? back() : pick(null); });
$('#x').oninput = e => { target = +e.target.value; wake(); }; $('#pick').onchange = e => load(e.target.value); for (const k in MODELS) $('#pick').add(new Option(MODELS[k].title, k));
ctl.addEventListener('change', () => { if (!busy) wake(); }); addEventListener('resize', () => { wake(); v.resize(); frame(false); });
// While nothing moves, take the same picture again and again through slightly different spots of the lens and the lamp, and average them.
let busy = false;
function expose(n) {
  busy = true; const p = cam.position.clone(), l = key.position.clone();
  if (!shot) { const q = v.r.getDrawingBufferSize(new THREE.Vector2()); v.focus = focus(); shot = v.exposure(q.x, q.y, { lamp: 15, aperture: .5 * v.iris }); count = 0; }
  for (let i = 0; i < n; i++) { shot.add(); cam.position.copy(p); key.position.copy(l); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); count++; } shot.develop(); busy = false;
}
const focus = () => {
  if (sel && !alone) { const c = ballOf(sel.meshes).center, d = c.clone().sub(cam.position); ray.set(cam.position, d.clone().normalize()); const h = ray.intersectObjects(sel.meshes, false)[0]; return Math.max(cam.near * 1.5, h ? h.distance : d.length()); }
  const b = v.r.domElement.getBoundingClientRect(), h = hit(b.left + b.width / 2, b.top + b.height / 2); return Math.max(cam.near * 1.5, (h ? h.distance : fit.d) * .985); };
v.quality(0); v.resize(); load(Object.keys(MODELS)[0]);
let then = 0;
function tick(now = performance.now()) {
  if (!stage) return; step(Math.min(.05, (now - then) / 1000)); then = now;
  const D = cam.position.distanceTo(ctl.target), near = Math.min(5, Math.max(.08, D * .06)); if (Math.abs(near - cam.near) > near * .1) { cam.near = near; cam.updateProjectionMatrix(); } ctl.minDistance = alone ? 14 : sel ? Math.max(.6, ballOf(sel.meshes).radius * 1.3) : 12; ctl.maxDistance = 340;
  if (Math.abs(target - open) > .0005) { open += (target - open) * .12; if (Math.abs(target - open) <= .0005) open = target; pose(); frame(false); wake(); }
  if (!shot) ctl.update(); if (still++ < 12) { v.focus += (focus() - v.focus) * .3; v.render(); } else if (count < FRAMES || !shot) expose(3);
}
v.r.setAnimationLoop(tick);
const VIEWS = { front: [0, .05, 1], back: [0, .05, -1], left: [-1, .05, .01], right: [1, .05, .01], top: [0, 1, .01], corner: [-.36, .36, .86] };
window.T = { v, load, state: () => ({ sel: sel && [sel.part.name, sel.meshes.length], alone: alone && alone.meshes.length, target: ctl.target.toArray(), centre: sel && ballOf(sel.meshes).center.toArray(), dist: cam.position.distanceTo(ctl.target), focus: v.focus, flying: !!fly, box: (() => { cam.updateMatrixWorld(); const q = V(); let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const m of shown()) for (let i = 0, b = boxOf([m]); i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); } return [(x1 - x0) / 2, (y1 - y0) / 2]; })() }), choose: n => choose(parts.find(p => p.name === n)), back: () => back(), land() { if (fly) { fly.t = 1; step(0); } ctl.update(); }, aim(c, r) { ctl.target.set(...c); cam.position.copy(ctl.target).addScaledVector(new THREE.Vector3(-.5, .45, .75).normalize(), Math.max(r * 4.2, .5)); ctl.update(); wake(); }, raw: () => parts.flatMap(p => [...p.raw].map(r => [r, p.name])), only(r) { const b = new THREE.Box3(); for (const p of parts) for (const m of p.meshes) { m.visible = !r || m.userData.raw === r; if (m.visible) b.expandByObject(m); } const s = b.getBoundingSphere(new THREE.Sphere()); return [s.center.toArray().map(x => +x.toFixed(1)), +s.radius.toFixed(2)]; }, parts: () => parts.map(p => [p.name, p.raw.size, p.does ? 1 : 0]), set(x) { open = target = x; $('#x').value = x; pose(); frame(true); wake(); }, look(n, zoom = 1) { frame(true); const c = fit.c; cam.position.copy(c).addScaledVector(new THREE.Vector3(...(VIEWS[n] || n)).normalize(), fit.d / zoom); ctl.target.copy(c); ctl.update(); wake(); },
  near(name, zoom, dir) { const b = new THREE.Box3(); for (const m of parts.find(p => p.name === name).meshes) b.expandByObject(m); const s = b.getBoundingSphere(new THREE.Sphere()); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(new THREE.Vector3(...dir).normalize(), s.radius * zoom); ctl.update(); wake(); }, spread(n) { const r = []; for (let i = 0; i <= n; i++) { move(i / n); stage.updateMatrixWorld(true); r.push(+new THREE.Box3().setFromObject(stage).getSize(new THREE.Vector3()).length().toFixed(1)); } move(open); return r; },
  photo(n) { v.r.setAnimationLoop(null); wake(); for (let i = 0; i < 3; i++) v.render(); expose(n); }, live() { wake(); v.r.setAnimationLoop(tick); } };
