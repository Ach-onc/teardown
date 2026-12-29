// The page: loads a model, takes it apart, and keeps improving the picture while nothing moves.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { makeView } from './view.js';
import { loadReal } from './real.js';
import { shape } from './finish.js';
import { makeDive, STOPS, END, label } from './dive.js';
const $ = s => document.querySelector(s), MODELS = window.LIBRARY, v = makeView($('#stage canvas')), { scene, cam, key, floor } = v, ctl = new OrbitControls(cam, v.r.domElement); ctl.enableDamping = true; ctl.maxPolarAngle = 1.75;
const R = 24;                   // every model is shown at the same size, so one set of studio lights suits them all
let parts = [], model, move = () => {}, asked = '', open = 0, target = 0, sel = null, alone = null, fly = null, zoom = 0, zoomTo = 0, spot = null, refit = false, pull = 0, stage, still = 0, shot = null, count = 0; const FRAMES = 128;
const ease = t => t * t * (3 - 2 * t), V = (...a) => new THREE.Vector3(...a), boxOf = ms => { const b = new THREE.Box3(); for (const m of ms) b.expandByObject(m); return b; }, ballOf = ms => boxOf(ms).getBoundingSphere(new THREE.Sphere()), shown = () => alone ? alone.meshes : parts.flatMap(p => p.meshes), wake = () => { still = 0; if (shot) { shot.done(); shot = null; } };
async function load(slug) {
  if (dive.on) leave(true);   asked = slug; $('#wait').hidden = false; const card = MODELS[slug]; let got; try { got = await loadReal(slug, card); } catch (e) { console.error(e); $('#wait').textContent = 'This model did not load.'; return; } if (asked !== slug) return; $('#wait').hidden = true;
  wake(); model = card; if (stage) { scene.remove(stage); stage.traverse(m => { m.geometry?.dispose(); for (const t of [m.material].flat()) if (t) { for (const k in t) if (t[k]?.isTexture) t[k].dispose(); t.dispose(); } }); } sel = alone = fly = spot = null; refit = false; document.body.classList.remove('alone'); parts = got.parts; move = got.pose; stage = new THREE.Group(); stage.add(got.wrap); move(0); stage.updateMatrixWorld(true);
  stage.scale.setScalar(R / new THREE.Box3().setFromObject(stage).getBoundingSphere(new THREE.Sphere()).radius); stage.updateMatrixWorld(true); scene.add(stage); $('#pick').value = slug;
  $('h1').textContent = model.title; $('#sum').textContent = model.summary; $('#by').href = model.source; $('#by').textContent = `3D model by ${model.author}, ${model.licence}`; $('#list').replaceChildren(...parts.map(p => { const b = document.createElement('button'); b.textContent = p.name + (p.raw.size > 1 ? ` (${p.raw.size})` : ''); b.onclick = () => choose(p); p.b = b; return b; }));
  open = target = 0; $('#x').value = 0; v.drop(...drop(), !model.seen); model.seen = true; frame(); glow(null); $('#go').hidden = slug !== 'iphone-12'; if (slug === 'iphone-12') setTimeout(() => dive.draw(), 1500);
}
const pose = () => { const c = sel && !alone && !refit && ballOf(sel.meshes).center; move(open); stage.updateMatrixWorld(true); if (c) { c.sub(ballOf(sel.meshes).center).negate(); ctl.target.add(c); cam.position.add(c); if (fly) { fly.b.add(c); fly.a.add(c); } } };
const drop = () => model.back || ['#cfc4b6', '#85776a'], PLAIN = [['#ece7dd', '#b3aa9b'], ['#46535c', '#1b2329']];
// Zoom runs from 'everything in the picture' (0) to 'right up close' (1); below 0 is a little further away.
const span = () => [fit.d, alone ? Math.max(6, fit.d / 14) : Math.min(Math.max(4, fit.d / 30), sel ? Math.max(.8, ballOf(sel.meshes).radius * 2.2) : 1e3)], away = z => { const [f, n] = span(); return Math.min(Math.max(f, 340), f * (n / f) ** z); }, zoomAt = d => { const [f, n] = span(); return Math.min(1, Math.max(-.25, Math.log(d / f) / Math.log(n / f))); };
const setZoom = z => { zoom = zoomTo = z; }, dist = () => cam.position.distanceTo(ctl.target), facing = () => cam.position.clone().sub(ctl.target).normalize();
// Zoom to distance d. Going in, the spot under the cursor stays exactly under the cursor. Going out runs the same path backwards, so it always ends on the whole model.
function dolly(d) {
  const now = dist(), dir = facing(); if (d < now && spot) ctl.target.sub(spot.p).multiplyScalar(d / now).add(spot.p);
  else if (d > now) ctl.target.sub(fit.c).multiplyScalar(Math.max(.7, Math.min(1, (1 - d / fit.d) / Math.max(1e-6, 1 - now / fit.d)))).add(fit.c);
  cam.position.copy(ctl.target).addScaledVector(dir, d);
}
// What is under the cursor? A part if there is one, or else the same spot in mid-air, at the depth of the nearest part.
function aimAt(x, y) {
  const h = hit(x, y); if (h) return { p: h.point.clone(), on: true }; if (sel && !alone) return { p: ballOf(sel.meshes).center, on: true };        // empty space with a part chosen: go for that part
  const f = facing().negate(), o = ray.ray.origin.clone(), u = ray.ray.direction.clone(); let best = 40, t = ctl.target.clone().sub(o).dot(f); const b = v.r.domElement.getBoundingClientRect(), px = b.height / 2 / Math.tan(cam.fov * Math.PI / 360);
  for (const m of shown()) { const s = ballOf([m]), z = s.center.clone().sub(o).dot(f), gap = (ray.ray.distanceToPoint(s.center) - s.radius) * px / z; if (z > 0 && gap < best) { best = gap; t = z; } }
  const p = o.addScaledVector(u, t / u.dot(f)), q = p.clone().sub(fit.c); if (q.length() > lamp.radius) p.copy(fit.c).add(q.setLength(lamp.radius)); return { p, on: false };
}
// how far back the camera must be so everything shown is in the picture; fill = how much of the screen it may take
function reach(dir, c, fill = .8) {
  const right = V().crossVectors(V(0, 1, 0), dir).normalize(), up = V().crossVectors(dir, right), ty = Math.tan(cam.fov * Math.PI / 360) * fill, tx = ty * cam.aspect * 1.08, q = V(); let d = 10;
  for (const m of shown()) { const b = new THREE.Box3().expandByObject(m); for (let i = 0; i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).sub(c); d = Math.max(d, q.dot(dir) + Math.max(Math.abs(q.dot(right)) / tx, Math.abs(q.dot(up)) / ty)); } } return d;
}
let fit = { c: V(), d: 100 };
let lamp; const lights = () => dive.on ? dive.light() : v.light(Math.atan2(cam.position.x - ctl.target.x, cam.position.z - ctl.target.z), lamp.center, lamp.radius);
// the floor and the lamp follow whatever is on show
function ground() {
  const b = boxOf(shown()), s = b.getBoundingSphere(new THREE.Sphere()), k = Math.max(1, s.radius / R), c = key.shadow.camera; floor.position.y = b.min.y - .05; lamp = s; lights(); c.left = c.bottom = -s.radius * 1.9; c.right = c.top = s.radius * 1.9; c.near = 5; c.far = 260 * k; c.updateProjectionMatrix(); v.dirty = true; return s;
}
function frame() {
  const s = ground(), dir = V(...(model.view || [-.36, .36, .86])).normalize(); fit = { c: s.center, d: reach(dir, s.center, alone ? .9 : .8) }; fly = spot = null; setZoom(0); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(dir, fit.d);
}
// Work out the fit again for the current pose and angle. keep = how much of the zoom and of the offset survives: 1 keeps the view as it was, less moves it towards 'everything in the picture'.
// A part can shoot out suddenly. So the camera looks ahead to where the bar is going and starts backing off early, but it is never closer than what fits right now.
function follow(keep, dt = 1e3) {
  const dir = facing(), off = ctl.target.clone().sub(fit.c).multiplyScalar(keep), l = Math.log(dist() / fit.d) * keep, s = ground(), c = fit.c.clone().lerp(s.center, 1 - Math.exp(-dt * 14)), need = reach(dir, c, alone ? .9 : .8), goal = dt < 1 && open !== target ? ahead.d : need, d = Math.max(dt < 1 ? reach(dir, c, .89) : need, fit.d * (goal / fit.d) ** pace(dt));
  fit = { c, d }; ctl.target.copy(c).add(off); cam.position.copy(ctl.target).addScaledVector(dir, d * Math.exp(l)); setZoom(zoomAt(dist())); return off.length() < .03 && Math.abs(l) < .002 && Math.abs(d / need - 1) < .002 && c.distanceTo(s.center) < .03;
}
const pace = dt => 1 - Math.exp(-dt * 10 * Math.min(1, .15 + pull / .2));          // how quickly the camera backs off: a gentle start, then quicker
// Camera and parts move together: a part only flies out as fast as the picture has room for it.
function advance(go, dt) {
  const dir = facing(), room = fit.d * Math.max(Math.exp(dt * 1.5), (ahead.d / fit.d) ** pace(dt));          // always a little room, or the parts could get stuck halfway
  for (let i = 0; i < 5; i++) { move(open + go); stage.updateMatrixWorld(true); const c = fit.c.clone().lerp(boxOf(shown()).getBoundingSphere(new THREE.Sphere()).center, 1 - Math.exp(-dt * 14)); if (reach(dir, c, .89) <= room) break; go /= 2; } return go;
}
let ahead = { x: -1, d: 100, dir: V() };
function lookAhead() {
  const dir = facing(); if (ahead.x === target && ahead.of === stage && ahead.dir.dot(dir) > .9999) return; move(target); stage.updateMatrixWorld(true); ahead = { x: target, of: stage, dir, d: reach(dir, boxOf(shown()).getBoundingSphere(new THREE.Sphere()).center) };
}
// the fit for the angle we are looking from now, without moving the camera
const measure = () => { const go = zoomTo - zoom; fit = { c: lamp.center.clone(), d: reach(facing(), lamp.center, alone ? .9 : .8) }; setZoom(zoomAt(dist())); zoomTo = Math.min(1, Math.max(-.25, zoom + go)); };
// glide the camera to look at c, from direction dir, at distance d
const glide = (c, dir, d, time = .7) => { fly = { t: 0, time, a: ctl.target.clone(), b: c.clone(), u: cam.position.clone().sub(ctl.target).normalize(), w: dir.clone().normalize(), d0: cam.position.distanceTo(ctl.target), d1: d }; wake(); };
function step(dt) {
  if (!fly) return; const f = fly; f.t = Math.min(1, f.t + dt / f.time); const e = ease(f.t), n = f.u.clone().lerp(f.w, e); if (n.lengthSq() < .01) n.copy(f.w); ctl.target.lerpVectors(f.a, f.b, e); cam.position.copy(ctl.target).addScaledVector(n.normalize(), f.d0 * (f.d1 / f.d0) ** e); if (f.t === 1) fly = null; wake();
}
function glow(ms) {
  v.mark(ms, model.mark || '#ff6a1a'); for (const p of parts) p.b.className = sel?.part === p ? 'on' : '';
  $('#card').hidden = !sel; if (!sel) return; $('#card h2').textContent = sel.part.name; $('#card p').textContent = sel.part.does; $('#card small').textContent = alone ? '' : 'Click it again to see it on its own.'; sel.part.b.scrollIntoView({ block: 'nearest' });
}
// First click: the part glows, and becomes the centre that you turn around, zoom into and focus on. Second click: the part on its own.
function pick(part, mesh) {
  wake(); spot = null; refit = false; if (!part) { if (sel) { sel = null; const s = ground(), dir = cam.position.clone().sub(ctl.target).normalize(); fit = { c: s.center, d: reach(dir, s.center) }; setZoom(0); glide(s.center, dir, fit.d); } return glow(null); }
  sel = { part, meshes: mesh ? part.meshes.filter(m => m.userData.raw === mesh.userData.raw) : part.meshes, whole: !mesh }; glow(sel.meshes); const s = ballOf(sel.meshes), d = cam.position.distanceTo(ctl.target); const to = Math.min(d, Math.max(s.radius * 7, d * .5)); fit.d = Math.max(fit.d, d); setZoom(zoomAt(to)); glide(s.center, cam.position.clone().sub(ctl.target), to);
}
function choose(p) { if (alone) { if (sel.part === p) return; const old = alone; back(true); pick(p); solo(); alone.home = old.home; } else if (sel?.part === p) solo(); else pick(p); }
function solo() {
  spot = null; refit = false; const home = { p: cam.position.clone(), t: ctl.target.clone() }; let ms = sel.meshes;
  if (sel.whole && sel.part.one) { const o = ms.map(m => [ballOf([m]).radius, m]).sort((a, b) => a[0] - b[0]); ms = [o[o.length >> 1][1]]; }          // screws and the like: show a typical one
  else if (sel.whole) { move(0); stage.updateMatrixWorld(true); }                                                                                       // a part made of several pieces: show it put together
  const s = ballOf(ms), k = R / s.radius; alone = { meshes: ms, home, scale: stage.scale.x }; for (const p of parts) for (const m of p.meshes) m.visible = ms.includes(m);
  // blow the part up to the size the studio lights were made for
  stage.scale.multiplyScalar(k); stage.position.copy(s.center).multiplyScalar(1 - k); stage.updateMatrixWorld(true); document.body.classList.add('alone'); glow(null);
  const u = cam.position.clone().sub(ctl.target).normalize(), f = shape(ms), n = f.thin.multiplyScalar(f.thin.dot(u) < 0 ? -1 : 1), dir = f.flat < .55 && n.dot(u) < .75 ? n.multiplyScalar(.8).addScaledVector(u, .6) : u; if (dir.y < .12) dir.y = .12; dir.normalize();
  const c = ground().center; ctl.target.copy(c); cam.position.copy(c).addScaledVector(u, Math.min(330, Math.max(150, home.p.distanceTo(home.t) * k))); fit = { c, d: reach(dir, c, .9) }; setZoom(0); const keep = [cam.position.clone(), ctl.target.clone()]; cam.position.copy(c).addScaledVector(dir, fit.d); cam.lookAt(c); cam.updateMatrixWorld(); lights(); const opts = [drop(), ...PLAIN], bad = v.clash(ms, opts), best = bad[0] < .1 ? 0 : bad.indexOf(Math.min(...bad)); v.drop(...opts[best]); alone.bad = bad[best]; cam.position.copy(keep[0]); ctl.target.copy(keep[1]); glide(c, dir, fit.d, .8);
}
function back(quiet) {
  if (!alone) return; spot = null; const h = alone.home; stage.scale.setScalar(alone.scale); stage.position.set(0, 0, 0); alone = null; document.body.classList.remove('alone'); v.drop(...drop()); for (const p of parts) for (const m of p.meshes) m.visible = true; move(open); stage.updateMatrixWorld(true); const g = ground(); glow(sel.meshes); fly = null; ctl.target.copy(h.t); cam.position.copy(h.p); fit = { c: g.center, d: reach(h.p.clone().sub(h.t).normalize(), g.center) }; setZoom(zoomAt(h.p.distanceTo(h.t))); wake(); if (quiet) return;
  const s = ballOf(sel.meshes); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(h.p.clone().sub(h.t).normalize(), Math.max(s.radius * 3, 8)); glide(h.t, h.p.clone().sub(h.t), h.p.distanceTo(h.t));
}
const ray = new THREE.Raycaster(); let down;
const hit = (x, y) => { cam.updateMatrixWorld(); const b = v.r.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), cam); return stage && ray.intersectObjects(shown(), false)[0]; };
let last = [0, 0, 0]; v.r.domElement.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]); 
// stop a model that is still coasting after a spin
const rest = () => { const a = cam.position.clone(), b = ctl.target.clone(); ctl.enableDamping = false; ctl.update(); cam.position.copy(a); ctl.target.copy(b); ctl.update(); ctl.enableDamping = true; };
// Scroll zooms in on whatever the cursor points at, and eases into it. The bar takes the model apart.
let mouse = null, clicked = null; v.r.domElement.addEventListener('pointermove', e => { if (!mouse || Math.hypot(e.clientX - mouse[0], e.clientY - mouse[1]) > 2) { if (spot) spot.old = true; } });
ctl.addEventListener('start', () => { if (spot) spot.old = true; }); ctl.addEventListener('end', () => { ctl.enableZoom = false; }); v.r.domElement.addEventListener('pointerdown', e => { ctl.enableZoom = e.pointerType === 'touch'; if (stage) rest(); }, true);
ctl.enableZoom = false; ctl.zoomToCursor = true; v.r.domElement.addEventListener('wheel', e => {
  e.preventDefault(); if (!stage) return; if (dive.on) { play(false); goal = Math.min(END, Math.max(0, goal - Math.max(-240, Math.min(240, e.deltaY * (e.deltaMode === 1 ? 33 : 1))) * .0022)); return wake(); } rest(); const d = Math.max(-240, Math.min(240, e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1))), [f, n] = span(); wake(); refit = false; if (fly) { fly = null; spot = null; }
  if (d < 0 && (!spot || spot.old || spot.out)) { mouse = [e.clientX, e.clientY]; const same = sel && !alone && clicked && Math.hypot(mouse[0] - clicked[0], mouse[1] - clicked[1]) < 5; measure(); spot = same ? { p: ballOf(sel.meshes).center, on: true } : aimAt(...mouse); }     // just clicked a part and the mouse has not moved: zoom in on that part
  else if (d > 0 && !spot?.out) { measure(); spot = { ...spot, out: true }; }
  zoomTo = Math.min(1, Math.max(-.25, zoomTo - d * (e.ctrlKey ? .012 : .002) / Math.log(f / n)));
}, { passive: false });

v.r.domElement.addEventListener('pointerup', e => { if (dive.on || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return; const o = hit(e.clientX, e.clientY)?.object, again = e.timeStamp - last[2] < 450 && Math.hypot(e.clientX - last[0], e.clientY - last[1]) < 8; last = [e.clientX, e.clientY, e.timeStamp];
  if (alone) { if (!o && !again) back(); } else if (sel && (sel.meshes.includes(o) || again)) solo(); else { pick(parts.find(p => p.meshes.includes(o)) || null, o); clicked = o ? [e.clientX, e.clientY] : null; } });
$('#back').onclick = () => back(); addEventListener('keydown', e => { if (dive.on) { if (e.key === 'Escape') leave(); if (e.key === ' ' && e.target.tagName !== 'BUTTON') play(!playing); return; } if (e.key === 'Escape') alone ? back() : pick(null); });
$('#x').oninput = e => { target = +e.target.value; if (!refit) { refit = true; pull = 0; fly = spot = null; measure(); zoomTo = zoom; } wake(); }; $('#pick').onchange = e => load(e.target.value); for (const k in MODELS) $('#pick').add(new Option(MODELS[k].title, k));
ctl.addEventListener('change', () => { if (!busy) wake(); }); addEventListener('resize', () => { wake(); v.resize(); if (stage && !dive.on) { fly = null; follow(1); } });
// While nothing moves, take the same picture again and again through slightly different spots of the lens and the lamp, and average them.
let busy = false;
function expose(n) {
  busy = true; const p = cam.position.clone(), l = key.position.clone();
  if (!shot) { lights(); l.copy(key.position); const q = v.r.getDrawingBufferSize(new THREE.Vector2()); v.focus = focus(); shot = v.exposure(q.x, q.y, { lamp: 8, aperture: .5 * v.iris }); count = 0; }
  for (let i = 0; i < n; i++) { shot.add(); cam.position.copy(p); key.position.copy(l); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); count++; } shot.develop(); busy = false;
}
const focus = () => {
  if (dive.on) return dist() * .985;
  if (spot?.on && zoom > .05) { const q = spot.p.clone().project(cam); if (Math.abs(q.x) < 1 && Math.abs(q.y) < 1) return Math.max(cam.near * 1.5, spot.p.clone().sub(cam.position).dot(facing().negate())); }          // zoomed in on something: keep that sharp
  if (sel && !alone) { const c = ballOf(sel.meshes).center, d = c.clone().sub(cam.position); ray.set(cam.position, d.clone().normalize()); const h = ray.intersectObjects(sel.meshes, false)[0]; return Math.max(cam.near * 1.5, h ? h.distance : d.length()); }
  const b = v.r.domElement.getBoundingClientRect(), h = hit(b.left + b.width / 2, b.top + b.height / 2); return Math.max(cam.near * 1.5, (h ? h.distance : dist()) * .985); };
// ---- the dive into the chip (dive.js holds the world; this moves through it) ----
// SOCKET = where the chip sits in the phone model, in the units it is shown at when taken apart.
const dive = makeDive(v), SOCKET = V(11.92, 24.498, 37.39), BOARD = /^motherboard$/; let goal = 0, playing = false, enter = null, held = null, stopNow = -1;
const play = on => { playing = on; $('#play').textContent = on ? 'Pause' : goal >= END - .01 ? 'Play again' : 'Play'; };
async function plunge() {
  if (dive.on || !stage || $('#go').disabled) return; $('#go').disabled = true; if (alone) back(true); pick(null); fly = spot = null; refit = false; $('#wait').textContent = 'Building the chip…'; $('#wait').hidden = false;
  const at = stage; try { await dive.build(); } catch (e) { console.error(e); $('#wait').textContent = 'The chip did not load.'; $('#go').disabled = false; return; } $('#go').disabled = false; if (stage !== at) return;
  $('#wait').hidden = true; $('#wait').textContent = 'Loading…'; document.body.classList.add('diving'); v.resize(); held = { scale: stage.scale.x, cull: ctl.enablePan, floor: floor.position.y }; wake(); dive.P.copy(SOCKET); dive.show(true); enter = { t: 0, open, target: ctl.target.clone(), dir: facing(), d: dist() }; goal = 0; stopNow = -1; ctl.enablePan = false; play(true); target = 1; $('#x').value = 1; dive.pose(0, seat);
}
// parts that hang in front of the main board fly aside to let the camera through
const clear = q => { for (const p of parts) for (const m of p.meshes) { const u = m.userData, home = u.home ??= m.position.clone(); m.position.copy(home); if (q > 0 && !BOARD.test(u.raw)) { u.way ??= Math.sign(ballOf([m]).center.z - SOCKET.z - 1.5) || 1; const k = m.parent; m.position.add(k.worldToLocal(k.localToWorld(V()).add(V(0, 0, u.way * q * q * 95)))); } m.visible = q < .98 || BOARD.test(u.raw); } };
// the same spot on the board, in the board's own measurements, so the chip travels with it while the phone opens
const ON_BOARD = V(.1352, -2.2311, 8.3557), board = () => { for (const p of parts) for (const m of p.meshes) if (BOARD.test(m.userData.raw)) return m; };
// put the phone so that its chip socket sits at p, k times as big as normal
function seat(k, p, seen) { stage.visible = seen; if (!seen) return; stage.scale.setScalar(held.scale); stage.position.set(0, 0, 0); stage.updateMatrixWorld(true); move(open); clear(ease(Math.min(1, dive.u / .9))); stage.updateMatrixWorld(true); dive.lag(open < 1 ? board().localToWorld(ON_BOARD.clone()).sub(SOCKET) : V()); stage.scale.setScalar(held.scale * k); stage.position.copy(p).addScaledVector(SOCKET, -k); stage.updateMatrixWorld(true); floor.position.y = p.y + (held.low - SOCKET.y) * k; }
function leave(now) {
  if (!dive.on) return; dive.show(false); document.body.classList.remove('diving'); stage.visible = true; stage.scale.setScalar(held.scale); stage.position.set(0, 0, 0); clear(0); ctl.enablePan = held.cull; ctl.minAzimuthAngle = -Infinity; ctl.maxAzimuthAngle = Infinity; ctl.minPolarAngle = 0; ctl.maxPolarAngle = 1.75; v.resize(); open = target = 1; $('#x').value = 1; move(1); stage.updateMatrixWorld(true); wake(); if (!now) frame(); }
const heading = ([a, b]) => V(Math.cos(a) * Math.cos(b), -Math.sin(b), -Math.sin(a) * Math.cos(b)).normalize();
function diving(dt) {
  if (enter) {          // open the phone and swing round to face the board
    enter.t = Math.min(1, enter.t + dt / 2.6); const e = ease(enter.t); open = Math.max(enter.open, Math.min(1, ease(Math.min(1, enter.t * 1.35)))); held.low = held.floor; dive.pose(0, seat); const b = boxOf(shown()); held.low = held.floor = b.min.y - .05; floor.position.y = held.low;
    const dir = enter.dir.clone().lerp(heading(dive.angle(0)), e).normalize(); ctl.target.lerpVectors(enter.target, dive.P, e); cam.position.copy(ctl.target).addScaledVector(dir, enter.d * (dive.D / enter.d) ** e); if (enter.t === 1) enter = null; wake();
  } else {
    if (playing) { goal = Math.min(END, goal + dt * .27); if (goal === END) play(false); }
    const was = dive.u; let u = was + (goal - was) * (playing ? 1 : 1 - Math.exp(-dt * 7)); if (Math.abs(goal - u) < .0004) u = goal;
    if (u !== was) { const a = dive.angle(was), b = dive.angle(u), s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)); s.theta += b[0] - a[0]; s.phi += b[1] - a[1]; cam.position.setFromSpherical(s).add(ctl.target); dive.pose(u, seat); wake(); }
    ctl.minAzimuthAngle = Math.PI / 2 - .85; ctl.maxAzimuthAngle = Math.PI / 2 + .85; ctl.minPolarAngle = Math.PI / 2 - .7; ctl.maxPolarAngle = Math.PI / 2 + .8;
  }
  ctl.minDistance = ctl.maxDistance = enter ? 0 : dive.D; if (enter) ctl.maxDistance = 1e4; lamp = { center: dive.P, radius: 26 }; const c = key.shadow.camera, r = 26 * 1.9; if (c.top !== r) { c.left = c.bottom = -r; c.right = c.top = r; c.near = 5; c.far = 300; c.updateProjectionMatrix(); } captions();
}
// turning must not take the camera into a wall: less room to the side between the gates, and never lower than the slope of the hole
function hold() {
  if (enter) return; const d = facing(), u = dive.u, mix = (a, b, x) => Math.min(1, Math.max(0, (x - a) / (b - a))), narrow = mix(8.9, 9.7, u) * (1 - mix(11.1, 11.7, u)), hole = mix(5, 5.8, u), side = .85 - .43 * narrow, most = 1.15 - .3 * hole;
  let a = Math.atan2(-d.z, d.x), b = Math.asin(-d.y); const a0 = a, b0 = b; a = Math.max(-side, Math.min(side, a)); const t = Math.acos(Math.cos(a) * Math.cos(b)); if (t > most) { a *= most / t; b *= most / t; } if (a !== a0 || b !== b0) { cam.position.copy(ctl.target).addScaledVector(heading([a, b]), dive.D); cam.lookAt(ctl.target); }
}
let shownTags = false; const tags = dive.names.map(([n, x, y]) => { const e = document.createElement('span'); e.textContent = n; $('#tags').append(e); return [e, x, y]; });
STOPS.forEach(([u, n], i) => { const b = document.createElement('button'); b.textContent = n; b.onclick = () => { play(false); goal = u; wake(); }; $('#rail').append(b); });
function captions() {
  const u = dive.u; let i = 0; while (i < STOPS.length - 1 && u > (STOPS[i][0] + STOPS[i + 1][0]) / 2) i++; if (i !== stopNow) { stopNow = i; const s = $('#say'); s.style.opacity = 0; setTimeout(() => { s.querySelector('h2').textContent = STOPS[i][1]; s.querySelector('p').textContent = STOPS[i][2]; s.style.opacity = 1; }, stopNow < 0 ? 0 : 260); [...$('#rail').children].forEach((b, j) => b.className = j === i ? 'on' : ''); }
  const h = v.h, px = dive.TALL * dive.MM * 1e6 / dive.k / h, want = px * 130, p = 10 ** Math.floor(Math.log10(want)), n = [5, 2, 1].find(q => q * p <= want) * p; $('#size span').textContent = label(n); $('#size i').style.width = n / px + 'px';
  const on = u > 3.28 && u < 4.05; if (on || shownTags) { shownTags = on; const o = on ? Math.min(1, (u - 3.28) * 8, (4.05 - u) * 6) : 0; cam.updateMatrixWorld(); for (const [e, x, y] of tags) { e.style.opacity = o; if (!on) continue; const q = dive.spot(x, y).project(cam); e.style.left = (q.x + 1) / 2 * v.w + 'px'; e.style.top = (1 - q.y) / 2 * v.h + 'px'; } }
}
$('#go').onclick = plunge; $('#out').onclick = () => leave(); $('#play').onclick = () => { if (goal >= END - .01) { goal = 0; dive.pose(0, seat); const d = heading(dive.angle(0)); cam.position.copy(ctl.target).addScaledVector(d, dive.D); wake(); } play(!playing); };
v.quality(0); v.resize(); load(Object.keys(MODELS)[0]);
let then = 0, looked = 0, sharpAt = 100;                              // finding what to focus on is slow, so only a few times a second
const soft = dt => { dt = Math.min(dt, .034); pull += dt; return Math.exp(-dt * 6 * Math.min(1, pull / .45)); };          // pull back gently at first, then quicker
function tick(now = performance.now()) {
  // in the dive 80 pictures a second is plenty, more only makes heat
  if (!stage || (dive.on && now - then < 10.5)) return; const dt = Math.min(.05, (now - then) / 1000); then = now; ctl.dampingFactor = 1 - Math.exp(-dt * 8.4); if (v.fade(dt)) wake(); if (dive.on) { diving(Math.min(dt, .034)); if (!shot) { ctl.update(); hold(); } if (still++ < 12) { v.focus = focus(); lights(); v.render(); } else if (count < FRAMES || !shot) expose(3); return; } step(dt);
  if (ctl.enableZoom) { setZoom(zoomAt(dist())); refit = false; }          // two fingers on a touch screen: the controls do the zooming themselves
  if (!fly && Math.abs(zoomTo - zoom) > .0004) { wake(); zoom += (zoomTo - zoom) * .22; if (Math.abs(zoomTo - zoom) <= .0004) zoom = zoomTo; dolly(away(zoom)); }
  const D = cam.position.distanceTo(ctl.target), near = Math.min(5, Math.max(.08, D * .06)); if (Math.abs(near - cam.near) > near * .1) { cam.near = near; cam.updateProjectionMatrix(); } ctl.minDistance = .5; ctl.maxDistance = Math.max(390, fit.d * 1.1);
  if (Math.abs(target - open) > .0005) { { const go = (target - open) * (1 - Math.exp(-dt * 16)), top = Math.max(.004, dt * 1.8); const by = Math.max(-top, Math.min(top, go)); if (refit) lookAhead(); open += refit ? advance(by, Math.min(dt, .034)) : by; }          // eased, with a top speed so parts never teleport
    if (Math.abs(target - open) <= .0005) open = target; pose(); if (refit) follow(soft(dt), Math.min(dt, .034)); else { ground(); measure(); } wake(); } else if (refit) { refit = !follow(soft(dt), Math.min(dt, .034)); wake(); }
  else if (still < 3 && !fly && !sel && !alone && !shot && Math.abs(zoom) < .02 && zoomTo === zoom) { const d = reach(facing(), fit.c); if (d > dist() * 1.0005) { fit.d = d; setZoom(0); dolly(d); } }          // turning it: back off if a part would leave the picture
  if (!shot) ctl.update(); if (still++ < 12) { if (refit) sharpAt = dist() * .985; else if (now - looked > 160) { sharpAt = focus(); looked = now; } v.focus += (sharpAt - v.focus) * .3; lights(); v.render(); } else if (count < FRAMES || !shot) expose(3);
}
v.r.setAnimationLoop(tick);
const VIEWS = { front: [0, .05, 1], back: [0, .05, -1], left: [-1, .05, .01], right: [1, .05, .01], top: [0, 1, .01], corner: [-.36, .36, .86] };
window.T = { v, load, dive, plunge, leave, at(u) { enter = null; open = 1; held.low = held.floor; play(false); goal = u; ctl.target.copy(dive.P); dive.pose(u, seat); ctl.minPolarAngle = 0; ctl.maxPolarAngle = 3; ctl.minAzimuthAngle = -Infinity; ctl.maxAzimuthAngle = Infinity; cam.position.copy(ctl.target).addScaledVector(heading(dive.angle(u)), dive.D); ctl.minDistance = ctl.maxDistance = dive.D; cam.near = 5; ctl.update(); captions(); wake(); }, under(x, y) { const h = hit(x, y); return h && [h.point.toArray(), parts.find(p => p.meshes.includes(h.object)).name]; }, screen(p) { cam.updateMatrixWorld(); const q = V(...p).project(cam), b = v.r.domElement.getBoundingClientRect(); return [b.left + (q.x + 1) / 2 * b.width, b.top + (1 - q.y) / 2 * b.height]; }, edge() { cam.updateMatrixWorld(); const q = V(); let e = 0; for (const m of shown()) for (let i = 0, b = boxOf([m]); i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); e = Math.max(e, Math.abs(q.x), Math.abs(q.y)); } return e; }, inner: () => [fit.d, zoom, zoomTo, refit, pull, ctl.target.distanceTo(fit.c)].map(x => +(+x).toFixed(3)), calm: () => still > 3 && !fly && !refit && Math.abs(zoomTo - zoom) < .0005 && Math.abs(target - open) < .0006, open: () => [open, target], clash: drops => parts.map(p => [p.name, v.clash(p.meshes, drops)]), looks: () => ({ bad: alone?.bad, back: [v.back.material.uniforms.a.value.getHexString(), v.back.material.uniforms.b.value.getHexString()] }), zoom: z => { zoomTo = z; }, now: () => { v.fade(1); wake(); }, state: () => ({ sel: sel && [sel.part.name, sel.meshes.length], alone: alone && alone.meshes.length, target: ctl.target.toArray(), centre: sel && ballOf(sel.meshes).center.toArray(), dist: cam.position.distanceTo(ctl.target), focus: v.focus, flying: !!fly, box: (() => { cam.updateMatrixWorld(); const q = V(); let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const m of shown()) for (let i = 0, b = boxOf([m]); i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); } return [(x1 - x0) / 2, (y1 - y0) / 2]; })() }), choose: n => choose(parts.find(p => p.name === n)), back: () => back(), land() { if (fly) { fly.t = 1; step(0); } ctl.update(); }, aim(c, r) { ctl.target.set(...c); cam.position.copy(ctl.target).addScaledVector(new THREE.Vector3(-.5, .45, .75).normalize(), Math.max(r * 4.2, .5)); ctl.update(); wake(); }, raw: () => parts.flatMap(p => [...p.raw].map(r => [r, p.name])), only(r) { const b = new THREE.Box3(); for (const p of parts) for (const m of p.meshes) { m.visible = !r || m.userData.raw === r; if (m.visible) b.expandByObject(m); } const s = b.getBoundingSphere(new THREE.Sphere()); return [s.center.toArray().map(x => +x.toFixed(1)), +s.radius.toFixed(2)]; }, parts: () => parts.map(p => [p.name, p.raw.size, p.does ? 1 : 0]), set(x) { open = target = x; $('#x').value = x; refit = false; pose(); frame(); wake(); }, look(n, zoom = 1) { frame(); const c = fit.c; cam.position.copy(c).addScaledVector(new THREE.Vector3(...(VIEWS[n] || n)).normalize(), fit.d / zoom); ctl.target.copy(c); ctl.update(); wake(); },
  near(name, zoom, dir) { const b = new THREE.Box3(); for (const m of parts.find(p => p.name === name).meshes) b.expandByObject(m); const s = b.getBoundingSphere(new THREE.Sphere()); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(new THREE.Vector3(...dir).normalize(), s.radius * zoom); ctl.update(); wake(); }, spread(n) { const r = []; for (let i = 0; i <= n; i++) { move(i / n); stage.updateMatrixWorld(true); r.push(+new THREE.Box3().setFromObject(stage).getSize(new THREE.Vector3()).length().toFixed(1)); } move(open); return r; },
  photo(n) { v.r.setAnimationLoop(null); wake(); lights(); for (let i = 0; i < 3; i++) v.render(); expose(n); }, live() { wake(); v.r.setAnimationLoop(tick); } };
