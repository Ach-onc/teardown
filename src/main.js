// The page: loads a model, takes it apart, and keeps improving the picture while nothing moves.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { makeView } from './view.js';
import { loadReal } from './real.js';
import { shape } from './finish.js';
import { makeDive, STOPS, END, label, JIT } from './dive.js';
import { makeGrain } from './grain.js';
import { makeHome } from './home.js';
const $ = s => document.querySelector(s), MODELS = window.LIBRARY, v = makeView($('#stage canvas')), { scene, cam, key, floor } = v, ctl = new OrbitControls(cam, v.r.domElement); ctl.enableDamping = true; ctl.maxPolarAngle = 1.75;
const R = 24;                   // every model is shown at the same size, so one set of studio lights suits them all
let parts = [], model, move = () => {}, asked = '', open = 0, target = 0, sel = null, alone = null, fly = null, zoom = 0, zoomTo = 0, spot = null, refit = false, pull = 0, stage, still = 0, shot = null, count = 0; const FRAMES = 72;
const ease = t => t * t * (3 - 2 * t), V = (...a) => new THREE.Vector3(...a), boxOf = ms => { const b = new THREE.Box3(); for (const m of ms) b.expandByObject(m); return b; }, ballOf = ms => boxOf(ms).getBoundingSphere(new THREE.Sphere()), shown = () => alone ? alone.meshes : parts.flatMap(p => p.meshes), wake = () => { still = 0; if (shot) { shot.done(); shot = null; } };
async function load(slug) {
  if (deep) rise(); if (dive.on) leave(true);   asked = slug; $('#wait').textContent = 'Loading the model'; $('#wait').hidden = false; title(slug); const card = MODELS[slug]; let got; try { got = await loadReal(slug, card); } catch (e) { console.error(e); $('#wait').textContent = 'This model did not load.'; return; } if (asked !== slug) return; $('#wait').hidden = true;
  wake(); model = card; if (stage) { scene.remove(stage); stage.traverse(m => { m.geometry?.dispose(); for (const t of [m.material].flat()) if (t) { for (const k in t) if (t[k]?.isTexture) t[k].dispose(); t.dispose(); } }); } sel = alone = fly = spot = null; refit = false; document.body.classList.remove('alone'); parts = got.parts; move = got.pose; stage = new THREE.Group(); stage.add(got.wrap); move(0); stage.updateMatrixWorld(true);
  stage.scale.setScalar(R / new THREE.Box3().setFromObject(stage).getBoundingSphere(new THREE.Sphere()).radius); stage.updateMatrixWorld(true); one = stage.scale.x; NM = (card.step ?? card.mm / Math.max(...new THREE.Box3().setFromObject(stage).getSize(V()).toArray())) * 1e6; scene.add(stage);
  $('#list').replaceChildren(...parts.map(p => { const b = document.createElement('button'); b.textContent = p.name + (p.raw.size > 1 ? ` (${p.raw.size})` : ''); b.onclick = () => { if (innerWidth < 760) $('#names').click(); if (deep) rise(); choose(p); }; p.b = b; return b; }));
  open = target = 0; $('#x').value = 0; shows(); v.drop(...drop(), !model.seen); model.seen = true; frame(); glow(null); $('#go').hidden = !card.chip; setTimeout(async () => { if (card.chip && asked === slug) dive.draw(); for (const k of card.warm || []) { if (asked !== slug) return; await grain.warm(k); await new Promise(r => setTimeout(r, 400)); } }, 1500);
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
let lamp; const lights = () => dive.on ? dive.light() : deep ? deepLight() : v.light(Math.atan2(cam.position.x - ctl.target.x, cam.position.z - ctl.target.z), lamp.center, lamp.radius);
// the floor and the lamp follow whatever is on show
function ground() {
  const b = boxOf(shown()), s = b.getBoundingSphere(new THREE.Sphere()), k = Math.max(1, s.radius / R), c = key.shadow.camera; floor.position.y = b.min.y - .05; lamp = s; lights(); c.left = c.bottom = -s.radius * 1.9; c.right = c.top = s.radius * 1.9; c.near = 5; c.far = 260 * k; c.updateProjectionMatrix(); v.dirty = true; return s;
}
function frame() {
  const s = ground(), dir = V(...(model.view || [-.36, .36, .86])).normalize(); fit = { c: s.center, d: reach(dir, s.center, alone ? .9 : .8) }; fly = spot = null; setZoom(0); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(dir, fit.d); cam.lookAt(s.center); cam.updateMatrixWorld();          // look the right way at once, not on the next frame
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
  $('#card').hidden = !sel; document.body.classList.toggle('picked', !!sel); if (!sel) return; $('#card h2').textContent = sel.part.name; $('#card p').textContent = sel.part.does; $('#card small').textContent = alone ? '' : 'Click it again to see it on its own.'; if (document.body.classList.contains('listing')) sel.part.b.scrollIntoView({ block: 'nearest' });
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
  else { move(sel.whole ? 0 : open, true); stage.updateMatrixWorld(true); }                                                                                       // a part made of several pieces: show it put together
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
  e.preventDefault(); if (!stage) return; if (dive.on) { play(false); goal = Math.min(END, Math.max(0, goal - Math.max(-240, Math.min(240, e.deltaY * (e.deltaMode === 1 ? 33 : 1))) * .0022)); return wake(); } if (deep) return deeper(e); rest(); const d = Math.max(-240, Math.min(240, e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1))), [f, n] = span(); wake(); refit = false; if (fly) { fly = null; spot = null; }
  if (d < 0 && zoom > .93 && zoomTo > .98 && spot && !spot.old && !spot.out && sink()) return deeper(e);
  if (d < 0 && (!spot || spot.old || spot.out)) { mouse = [e.clientX, e.clientY]; const same = sel && !alone && clicked && Math.hypot(mouse[0] - clicked[0], mouse[1] - clicked[1]) < 5; measure(); spot = same ? { p: ballOf(sel.meshes).center, on: true } : aimAt(...mouse); }     // just clicked a part and the mouse has not moved: zoom in on that part
  else if (d > 0 && !spot?.out) { measure(); spot = { ...spot, out: true }; }
  zoomTo = Math.min(1, Math.max(-.25, zoomTo - d * (e.ctrlKey ? .012 : .002) / Math.log(f / n))); if (d < 0 && zoomTo > .12) getReady();
}, { passive: false });

v.r.domElement.addEventListener('pointerup', e => { if (dive.on || deep || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return; const o = hit(e.clientX, e.clientY)?.object, again = e.timeStamp - last[2] < 450 && Math.hypot(e.clientX - last[0], e.clientY - last[1]) < 8; last = [e.clientX, e.clientY, e.timeStamp];
  if (alone) { if (!o && !again) back(); } else if (sel && (sel.meshes.includes(o) || again)) solo(); else { pick(parts.find(p => p.meshes.includes(o)) || null, o); clicked = o ? [e.clientX, e.clientY] : null; } });
$('#back').onclick = () => back(); addEventListener('keydown', e => { if (dive.on) { if (e.key === 'Escape') leave(); if (e.key === ' ' && e.target.tagName !== 'BUTTON') play(!playing); return; } if (deep) { if (e.key === 'Escape') deep.to = 0; return wake(); } if (e.key === 'Escape') alone ? back() : pick(null); });
$('#x').oninput = e => { if (e.isTrusted) roll = 0; target = +e.target.value; if (!refit) { refit = true; pull = 0; fly = spot = null; measure(); zoomTo = zoom; } wake(); };
ctl.addEventListener('change', () => { if (!busy) wake(); }); addEventListener('resize', () => { wake(); v.resize(); if (stage && !dive.on && !deep) { fly = null; follow(1); dodge(); } });
// While nothing moves, take the same picture again and again through slightly different spots of the lens and the lamp, and average them.
let busy = false;
function expose(n) {
  busy = true; const p = cam.position.clone(), l = key.position.clone();
  if (!shot) { lights(); l.copy(key.position); const k = Math.min(devicePixelRatio || 1, 2), q = { x: Math.round(v.w * k), y: Math.round(v.h * k) }; v.focus = focus(); shot = v.exposure(q.x, q.y, { lamp: 8, aperture: .5 * v.iris }); count = 0; }
  for (let i = 0; i < n; i++) { JIT.value = (JIT.value + .618034) % 1; shot.add(); cam.position.copy(p); key.position.copy(l); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); count++; } shot.develop(); busy = false;
}
const focus = () => {
  if (dive.on) return dist() * .985; if (deep) return Math.max(9, grain.P.clone().sub(cam.position).dot(facing().negate()));
  if (spot?.on && zoom > .05) { const q = spot.p.clone().project(cam); if (Math.abs(q.x) < 1 && Math.abs(q.y) < 1) return Math.max(cam.near * 1.5, spot.p.clone().sub(cam.position).dot(facing().negate())); }          // zoomed in on something: keep that sharp
  if (sel && !alone) { const c = ballOf(sel.meshes).center, d = c.clone().sub(cam.position); ray.set(cam.position, d.clone().normalize()); const h = ray.intersectObjects(sel.meshes, false)[0]; return Math.max(cam.near * 1.5, h ? h.distance : d.length()); }
  const b = v.r.domElement.getBoundingClientRect(), h = hit(b.left + b.width / 2, b.top + b.height / 2); return Math.max(cam.near * 1.5, (h ? h.distance : dist()) * .985); };
// ---- the dive into the chip (dive.js holds the world; this moves through it) ----
// SOCKET = where the chip sits in the phone model, in the units it is shown at when taken apart.
const dive = makeDive(v), SOCKET = V(11.92, 24.498, 37.39), BOARD = /^motherboard$/; let goal = 0, playing = false, enter = null, held = null, stopNow = -1;
const play = on => { playing = on; $('#play').textContent = on ? 'Pause' : goal >= END - .01 ? 'Play again' : 'Play'; };
async function plunge(slow) {
  if (dive.on || !stage || $('#go').disabled) return; if (deep) rise(); $('#go').disabled = true; if (alone) back(true); pick(null); fly = spot = null; refit = false; $('#wait').textContent = 'Building the chip…'; $('#wait').hidden = false;
  const at = stage; try { await dive.build(); } catch (e) { console.error(e); $('#wait').textContent = 'The chip did not load.'; $('#go').disabled = false; return; } $('#go').disabled = false; if (stage !== at) return;
  $('#wait').hidden = true; $('#wait').textContent = 'Loading the model'; document.body.classList.add('diving'); v.resize(); held = { scale: stage.scale.x, cull: ctl.enablePan, floor: floor.position.y }; wake(); dive.P.copy(SOCKET); dive.show(true); enter = { t: 0, open, target: ctl.target.clone(), dir: facing(), d: dist() }; goal = 0; stopNow = -1; ctl.enablePan = false; play(slow !== true); if (slow === true) goal = 1; target = 1; $('#x').value = 1; dive.pose(0, seat);
}
// parts that hang in front of the main board fly aside to let the camera through
const clear = q => { for (const p of parts) for (const m of p.meshes) { const u = m.userData, home = u.home ??= m.position.clone(); m.position.copy(home); if (q > 0 && !BOARD.test(u.raw)) { u.way ??= Math.sign(ballOf([m]).center.z - SOCKET.z - 1.5) || 1; const k = m.parent; m.position.add(k.worldToLocal(k.localToWorld(V()).add(V(0, 0, u.way * q * q * 95)))); } m.visible = q < .98 || BOARD.test(u.raw); } };
// the same spot on the board, in the board's own measurements, so the chip travels with it while the phone opens
const ON_BOARD = V(.1352, -2.2311, 8.3557), board = () => { for (const p of parts) for (const m of p.meshes) if (BOARD.test(m.userData.raw)) return m; };
// put the phone so that its chip socket sits at p, k times as big as normal
function seat(k, p, seen) { stage.visible = seen; if (open === 1) dive.lag(V()); if (!seen) return; stage.scale.setScalar(held.scale); stage.position.set(0, 0, 0); stage.updateMatrixWorld(true); move(open); clear(ease(Math.min(1, dive.u / .9))); stage.updateMatrixWorld(true); dive.lag(open < 1 ? board().localToWorld(ON_BOARD.clone()).sub(SOCKET) : V()); stage.scale.setScalar(held.scale * k); stage.position.copy(p).addScaledVector(SOCKET, -k); stage.updateMatrixWorld(true); floor.position.y = p.y + (held.low - SOCKET.y) * k; }
function leave(now) {
  if (!dive.on) return; said = ''; dive.show(false); v.every = 1; document.body.classList.remove('diving'); stage.visible = true; stage.scale.setScalar(held.scale); stage.position.set(0, 0, 0); clear(0); ctl.enablePan = held.cull; ctl.minAzimuthAngle = -Infinity; ctl.maxAzimuthAngle = Infinity; ctl.minPolarAngle = 0; ctl.maxPolarAngle = 1.75; v.resize(); open = target = 1; $('#x').value = 1; move(1); stage.updateMatrixWorld(true); wake(); if (!now) frame(); }
const heading = ([a, b]) => V(Math.cos(a) * Math.cos(b), -Math.sin(b), -Math.sin(a) * Math.cos(b)).normalize();
function diving(dt) {
  v.every = enter ? 1 : 2;          // shadows every second picture: nobody can tell, and they cost as much as the picture itself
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
// turning must not take the camera into a wall: less room to the side between the gates, and never too low, or it would touch the layer below
function hold() {
  if (enter) return; const d = facing(), u = dive.u, mix = (a, b, x) => Math.min(1, Math.max(0, (x - a) / (b - a))), narrow = mix(8.9, 9.7, u) * (1 - mix(11.1, 11.7, u)), side = .85 - .43 * narrow, most = 1;
  let a = Math.atan2(-d.z, d.x), b = Math.asin(-d.y); const a0 = a, b0 = b; a = Math.max(-side, Math.min(side, a)); const t = Math.acos(Math.cos(a) * Math.cos(b)); if (t > most) { a *= most / t; b *= most / t; } if (a !== a0 || b !== b0) { cam.position.copy(ctl.target).addScaledVector(heading([a, b]), dive.D); cam.lookAt(ctl.target); }
}
let said = '', saying; const say = (id, a, b, c) => { if (id === said) return; const s = $('#say'), first = !said; said = id; s.style.opacity = 0; clearTimeout(saying); saying = setTimeout(() => { s.querySelector('h2').textContent = a; s.querySelector('p').textContent = b; s.querySelector('small').textContent = c; s.style.opacity = 1; }, first ? 0 : 260); };
// the scale bar, for a picture that is `tall` nm high
const ruler = tall => { const px = tall / v.h, want = px * 130, p = 10 ** Math.floor(Math.log10(want)), n = [5, 2, 1].find(q => q * p <= want) * p; $('#size span').textContent = label(n); $('#size i').style.width = n / px + 'px'; };
let shownTags = false; const tags = dive.names.map(([n, x, y]) => { const e = document.createElement('span'); e.textContent = n; $('#tags').append(e); return [e, x, y]; });
STOPS.forEach(([u, n], i) => { const b = document.createElement('button'); b.textContent = n; b.onclick = () => { play(false); goal = u; wake(); }; $('#rail').append(b); });
function captions() {
  const u = dive.u; let i = 0; while (i < STOPS.length - 1 && u > (STOPS[i][0] + STOPS[i + 1][0]) / 2) i++; if (i !== stopNow) { stopNow = i; say('dive' + i, STOPS[i][1], STOPS[i][2], u > 2.5 ? 'A typical chip, not an exact copy of this one.' : ''); [...$('#rail').children].forEach((b, j) => b.className = j === i ? 'on' : ''); }
  ruler(dive.TALL * dive.MM * 1e6 / dive.k);
  const on = u > 3.28 && u < 4.05; if (on || shownTags) { shownTags = on; const o = on ? Math.min(1, (u - 3.28) * 8, (4.05 - u) * 6) : 0; cam.updateMatrixWorld(); for (const [e, x, y] of tags) { e.style.opacity = o; if (!on) continue; const q = dive.spot(x, y).project(cam); e.style.left = (q.x + 1) / 2 * v.w + 'px'; e.style.top = (1 - q.y) / 2 * v.h + 'px'; } }
}
// ---- zooming into any surface (grain.js draws it; this finds out what the cursor is on, and grows the world around that point) ----
// The camera stops at a fixed distance and everything else gets bigger, because numbers a billion times apart do not fit in one picture.
const grain = makeGrain(v), FAR = 1200, up10 = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }; let deep = null, one = 1, NM = 1e6;          // NM: one step in the scene is this many nanometres on the real thing
const perStep = () => NM * one / stage.scale.x, tex = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
// what the ray lands on. Looking at the display goes through the cover glass to the pixels.
function touch(o, dir) { ray.set(o, dir); ray.near = deep ? 5 : cam.near; const h = ray.intersectObjects(shown(), false); ray.near = 0; if (!h.length) return null; const lit = model.through && h.find(q => q.object.material.name === model.through); return lit && h[0].object.userData.raw === lit.object.userData.raw && h[0].object !== lit.object && (lit.distance - h[0].distance) * perStep() < 2.5e6 ? lit : h[0]; }
// The material at that spot. The model's card has rules (piece, material, a condition on the colour); without a match the look of the surface decides.
const small = new WeakMap(), peek = (map, u, w) => {          // the colour at one spot of a surface photo, read from a small copy that is made once
  const I = map.image, fr = x => x - Math.floor(x); let s = small.get(I); if (!s) { const k = Math.min(1, 1024 / Math.max(I.width, I.height)), W = Math.max(1, Math.round(I.width * k)), L = Math.max(1, Math.round(I.height * k)); tex.canvas.width = W; tex.canvas.height = L; tex.imageSmoothingQuality = 'high'; tex.drawImage(I, 0, 0, W, L); small.set(I, s = { W, L, d: tex.getImageData(0, 0, W, L).data, r: k < 1 ? 0 : 1 }); tex.canvas.width = tex.canvas.height = 1; }
  const x = Math.min(s.W - 1, fr(u) * s.W | 0), y = Math.min(s.L - 1, fr(map.flipY ? 1 - w : w) * s.L | 0), sum = [0, 0, 0, 0]; let n = 0; for (let j = Math.max(0, y - s.r); j <= Math.min(s.L - 1, y + s.r); j++) for (let i = Math.max(0, x - s.r); i <= Math.min(s.W - 1, x + s.r); i++, n++) for (let c = 0; c < 4; c++) sum[c] += s.d[(j * s.W + i) * 4 + c]; return sum.map(q => q / n / 255);
};
function matter(h) {
  const m = h.object, M = m.material, raw = m.userData.raw, name = M.name, step = perStep(), P = m.geometry.attributes.position, f = h.face, [A, B, C] = [f.a, f.b, f.c].map(i => m.localToWorld(V().fromBufferAttribute(P, i))), E = B.clone().sub(A), F = C.clone().sub(A), n = V().crossVectors(E, F).normalize(); if (n.dot(ray.ray.direction) > 0) n.negate();
  const out = { p: h.point.clone(), n, base: M.color.clone() }, map = M.map, c = M.color.clone(), any = map || M.metalnessMap; let metal = M.metalness, at, along;
  if (any) {
    const uvOf = T => { const U = m.geometry.attributes[T.channel ? 'uv' + T.channel : 'uv']; T.updateMatrix(); const [a, d, e] = [f.a, f.b, f.c].map(i => new THREE.Vector2().fromBufferAttribute(U, i).applyMatrix3(T.matrix)); d.sub(a); e.sub(a); return [a, d, e]; }, g = [E.dot(E), E.dot(F), F.dot(F)], det = g[0] * g[2] - g[1] * g[1], solve = q => { const x = q.dot(E), y = q.dot(F), i = (x * g[2] - y * g[1]) / det, j = (y * g[0] - x * g[1]) / det; return [i, j]; }, [a, d, e] = uvOf(any); along = q => { const [i, j] = solve(q); return [d.x * i + e.x * j, d.y * i + e.y * j]; };
    const o = along(h.point.clone().sub(A)); at = [a.x + o[0], a.y + o[1]]; if (map) { const k = peek(map, ...at); c.multiply(new THREE.Color().setRGB(k[0], k[1], k[2], THREE.SRGBColorSpace)); } if (M.metalnessMap) metal *= peek(M.metalnessMap, ...at)[2];
  }
  let ends = 0; if (M.vertexColors) { const K = m.geometry.attributes.color, g = [0, 0, 0]; for (const i of [f.a, f.b, f.c]) { g[0] += K.getX(i) / 3; g[1] += K.getY(i) / 3; g[2] += K.getZ(i) / 3; ends += (K.itemSize > 3 ? K.getW(i) : 0) / 3; } c.multiply(new THREE.Color(...g)); if (ends > .5 && name === 'muscle') c.set('#cdb99b'); out.base.copy(c); }          // living things carry their colour point by point
  const light = Math.max(c.r, c.g, c.b), is = { tendon: ends > .5, warm: c.r > c.b * 1.9 && light > .12, light: light > .3, bright: light > .55, dark: light < .1, metal: metal > .5, dull: metal <= .5, green: c.g > c.r * 1.25 && c.g > c.b * 1.1, half: light >= .45, white: light > .45 && Math.min(c.r, c.g, c.b) > light * .7 }, holds = w => !w || w.split(' ').every(x => x[0] === '!' ? !is[x.slice(1)] : is[x]); out.colour = [c.r, c.g, c.b].map(x => +x.toFixed(3));
  const rule = (model.matter || []).find(r => (!r.piece || new RegExp(r.piece).test(raw)) && (!r.material || new RegExp(r.material).test(name)) && holds(r.if)); out.kind = window.T?.force || rule?.kind || (is.metal ? is.warm ? 'gold' : 'steel' : is.green ? 'board' : 'plastic');
  let t = Math.abs(n.y) < .9 ? V().crossVectors(V(0, 1, 0), n).normalize() : V(1, 0, 0).addScaledVector(n, -n.x).normalize(); if (rule?.round) { const q = h.point.clone().sub(ballOf([m]).center); q.addScaledVector(n, -q.dot(n)); if (q.length() > 1e-6) t = V().crossVectors(n, q).normalize(); }          // round: the pattern runs in rings around the middle of the piece
  const run = rule?.along && m.geometry.attributes._fibre; if (run) { const [q, d, e] = [f.a, f.b, f.c].map(i => run.getZ(i)), g = [E.dot(E), E.dot(F), F.dot(F)], det = g[0] * g[2] - g[1] * g[1], y = d - q, z = e - q, w = V().addScaledVector(E, (y * g[2] - z * g[1]) / det).addScaledVector(F, (z * g[0] - y * g[1]) / det); if (w.length() > 1e-9) t = w.normalize(); }          // the pattern follows the fibres
  const b = V().crossVectors(n, t); out.t = t; if (map) { const ut = along(t), ub = along(b); out.pic = map; out.at = at; out.jac = [ut[0], ub[0], ut[1], ub[1]].map(x => x / step); }
  // how far is it flat around here? Try smaller and smaller rings until all of the ring lies on the same surface
  const q = new THREE.Raycaster(); const tiny = model.mm < .01; out.rho = tiny ? 14 : 4e4; for (const mm of tiny ? [1.2e-4, 6e-5, 3e-5] : [2.4, 1.2, .6, .3, .15, .07]) { const r = mm * 1e6 / step; if (r > 12) continue; let ok = true; for (let i = 0; i < 6 && ok; i++) { const w = i * 1.047, z = h.point.clone().addScaledVector(t, Math.cos(w) * r).addScaledVector(b, Math.sin(w) * r).addScaledVector(n, r); q.set(z, n.clone().negate()); q.far = r * 2; const j = q.intersectObject(m, false)[0]; ok = !!j && Math.abs(j.distance - r) < r * .05; } if (ok) { out.rho = mm * 1e6; break; } }
  const L = m.worldToLocal(h.point.clone()).multiplyScalar(step * m.getWorldScale(V()).x); out.off = [L.x + L.z * .37, L.y - L.z * .61]; return out;
}
let gotReady = null; const getReady = () => { if (!spot?.on || gotReady === spot) return; gotReady = spot; const h = touch(cam.position, spot.p.clone().sub(cam.position).normalize()); if (h) grain.warm(matter(h).kind); };          // the shaders take a moment, so start early
function sink() {
  const h = touch(cam.position, spot.p.clone().sub(cam.position).normalize()); if (!h) return false; const b = model.chip && board(); if (b && open > .99 && BOARD.test(h.object.userData.raw) && b.localToWorld(ON_BOARD.clone()).distanceTo(h.point) * perStep() < 7.5e6) { plunge(true); return false; }
  const M = matter(h), C = cam.position.clone(), f = grain.D / h.point.distanceTo(C), big = q => q.sub(C).multiplyScalar(f).add(C); wake(); fly = null; refit = false;
  deep = { s: 0, to: 0, f, S0: stage.scale.x, p0: stage.position.clone(), floor: floor.position.y, on: false, casts: null }; stage.scale.multiplyScalar(f); big(stage.position); big(floor.position); floor.scale.setScalar(f); big(ctl.target); M.p = big(M.p); if (M.jac) M.jac = M.jac.slice(); stage.updateMatrixWorld(true);
  Object.assign(deep, { S1: stage.scale.x, p1: stage.position.clone(), f1: floor.position.clone(), c1: big(lamp.center.clone()), r1: lamp.radius * f, nm0: grain.TALL * perStep(), L: ctl.target.distanceTo(C) }); deep.end = Math.log10(deep.nm0 / 1.7); grain.start(M); place(); said = ''; return true;
}
// scroll: deeper, or back out. Moving the mouse first aims at another spot.
function deeper(e) {
  const d = Math.max(-240, Math.min(240, e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1))) * (e.ctrlKey ? 6 : 1), g = deep; wake(); rest();
  if (d < 0 && spot?.old && grain.nm > 30) { mouse = [e.clientX, e.clientY]; aimDeep(...mouse); } if (d < 0 && spot) spot.old = false; g.to = Math.min(g.end, Math.max(0, g.to - d * .0019));
}
function aimDeep(x, y) {
  cam.updateMatrixWorld(); const b = v.r.domElement.getBoundingClientRect(), g = deep, k = 10 ** g.s, P = grain.P.clone(); ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), cam); const o = ray.ray.origin.clone(), u = ray.ray.direction.clone(); let N, M;
  if (grain.nm < grain.rho * .7) { const c = u.dot(grain.n); if (c > -.05) return; N = o.clone().addScaledVector(u, P.clone().sub(o).dot(grain.n) / c); const w = N.clone().sub(P); if (w.length() > grain.TALL * 1.5) return; const nm = grain.nm / grain.TALL; grain.shift(w.dot(grain.t) * nm, w.dot(grain.b) * nm, N); }
  else { const h = touch(o, u); if (!h) return; M = matter(h); N = M.p; grain.start(M); }
  for (const q of [g.p1, g.f1, g.c1]) q.sub(P).multiplyScalar(k).add(P).sub(N).divideScalar(k).add(N); g.L = cam.position.distanceTo(ctl.target); place();
}
function place() {
  const g = deep, k = 10 ** g.s, nm = g.nm0 / k, P = grain.P, put = q => q.clone().sub(P).multiplyScalar(k).add(P), shade = g.s < .5; stage.visible = nm > grain.cut; if (stage.visible) { stage.scale.setScalar(g.S1 * k); stage.position.copy(put(g.p1)).addScaledVector(grain.n, -grain.under(nm)); stage.updateMatrixWorld(true); } floor.visible = g.s < .9; floor.position.copy(put(g.f1)); floor.scale.setScalar(g.f * k);
  if (g.shade !== shade) { g.shade = shade; g.casts ??= shown().filter(m => m.castShadow); for (const m of g.casts) m.castShadow = shade; } key.shadow.intensity = g.s < .5 ? 1 - up10(.05, .48, g.s) : up10(.55, 1.1, g.s);          // the phone's own shadows melt away, then the surface throws its own
  grain.pose(nm); v.film.enabled = g.s > .3; v.more = 1 + .475 * (1 - up10(0, 1, g.s)); v.ao.configuration.aoRadius = 2.2 * g.f ** (1 - up10(0, .6, g.s)); cam.near = 5; cam.far = stage.visible ? FAR * Math.max(g.f, 1) : FAR; cam.updateProjectionMatrix(); document.body.classList.toggle('micro', g.s > .12); if (g.s > .12 !== g.on) { g.on = g.s > .12; if (g.on) v.mark([]); else glow(sel ? sel.meshes : null); }
}
function deepLight() {
  const g = deep, k = 10 ** g.s, q = 1 - up10(0, .4, g.s), P = grain.P, c = P.clone().addScaledVector(g.c1.clone().sub(P), k * q), r = 26 + (g.r1 * k - 26) * q, h = Math.atan2(cam.position.x - ctl.target.x, cam.position.z - ctl.target.z), e = up10(.2, 1.2, g.s), n = grain.n, side = V().setFromMatrixColumn(cam.matrixWorld, 0), over = V().setFromMatrixColumn(cam.matrixWorld, 1); side.addScaledVector(n, -side.dot(n)).normalize(); over.addScaledVector(n, -over.dot(n)); v.light(h, c, r);
  const K = v.haze.L.value.clone().lerp(n.clone().multiplyScalar(.62).addScaledVector(side, -.62).addScaledVector(over, .42).normalize(), e).normalize(), W = v.rim.position.clone().sub(c).normalize().lerp(n.clone().multiplyScalar(.4).addScaledVector(side, .8).addScaledVector(over, .3).normalize(), e).normalize(); v.light(h, c, r, K, W);
  { const z = facing(); z.addScaledVector(n, -z.dot(n)).addScaledVector(over, -.05).normalize(); const to = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(n, z), n, z)); scene.environmentRotation.setFromQuaternion(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), h).slerp(to, e)); }          // the reflections turn along, or a surface that faces down would only mirror the dark floor
  v.haze.amt.value = .15 * (1 - up10(.1, .9, g.s)); const s = key.shadow.camera; if (Math.abs(s.top - r * 1.9) > r * .01) { s.left = s.bottom = -r * 1.9; s.right = s.top = r * 1.9; s.near = 5; s.far = 260 * Math.max(1, r / 24); s.updateProjectionMatrix(); key.shadow.normalBias = .035 * Math.max(1, r / 34); v.dirty = true; }
}
// back to the normal phone: undo the growing, and put the camera where it would have been
function rise() {
  wake(); const g = deep, back = q => q.sub(g.p1).divideScalar(g.S1).multiplyScalar(g.S0).add(g.p0); g.s = 0; place(); back(cam.position); back(ctl.target); deep = null; grain.stop(); for (const m of g.casts || []) m.castShadow = true; stage.visible = true; stage.scale.setScalar(g.S0); stage.position.copy(g.p0); stage.updateMatrixWorld(true); floor.visible = true; floor.scale.setScalar(1); floor.position.set(0, g.floor, 0);
  v.more = 1; v.ao.configuration.aoRadius = 2.2; key.shadow.intensity = 1; key.shadow.normalBias = .035; v.haze.amt.value = .15; cam.far = FAR; cam.near = Math.min(5, Math.max(.08, dist() * .06)); cam.updateProjectionMatrix(); document.body.classList.remove('micro'); said = ''; ctl.maxPolarAngle = 1.75; ctl.minPolarAngle = 0; v.every = 1; ground(); setZoom(zoomAt(dist())); spot = null; gotReady = null; wake();
}
function sinking(dt) {
  if (deep.s !== deep.to) wake(); const g = deep, was = g.s; g.s += (g.to - g.s) * (1 - Math.exp(-dt * 7)); if (!grain.ready) { g.s = Math.min(g.s, Math.max(was, Math.log10(g.nm0 / (grain.rho * 1.6)))); wake(); } if (Math.abs(g.to - g.s) < .0006) g.s = g.to; const ds = g.s - was;
  if (ds) { if (ds > 0) { const e = Math.exp(-3 * ds), dir = facing(), T = ctl.target.clone().sub(grain.P).multiplyScalar(e).add(grain.P); g.L = grain.D + (g.L - grain.D) * e; ctl.target.copy(T); cam.position.copy(T).addScaledVector(dir, g.L); } place(); wake(); } if (grain.settle(dt)) wake();
  if (g.to === 0 && g.s === 0 && was > 0) return rise(); v.every = 2; ctl.minPolarAngle = .02; ctl.maxPolarAngle = Math.PI - .02; ctl.minDistance = .1; ctl.maxDistance = 1e6; const [i, a, b, c] = grain.caption(); if (g.on) say(grain.kind + i, a, b, c); ruler(grain.nm);
}
// never look along the surface, or under it
function above() { const g = deep, d = facing(), n = grain.n, a = Math.acos(Math.min(1, Math.max(-1, d.dot(n)))), most = 1.5 - .5 * up10(0, 1, g.s); if (a > most) { const far = dist(), q = d.clone().addScaledVector(n, -d.dot(n)).normalize(); cam.position.copy(ctl.target).addScaledVector(n.clone().multiplyScalar(Math.cos(most)).addScaledVector(q, Math.sin(most)), far); cam.lookAt(ctl.target); } }
$('#go').onclick = () => plunge(); $('#out').onclick = () => { if (deep) { deep.to = 0; wake(); } else leave(); }; $('#play').onclick = () => { if (goal >= END - .01) { goal = 0; dive.pose(0, seat); const d = heading(dive.angle(0)); cam.position.copy(ctl.target).addScaledVector(d, dive.D); wake(); } play(!playing); };
// ---- the page around it ----
const body = document.body.classList, NAMES = Object.keys(MODELS), home = makeHome(MODELS), plate = $('#still'), quiet = matchMedia('(prefers-reduced-motion:reduce)').matches; let scrolled = 0, roll = 0, shownOpen = -1;
// The device stands a little to the right and up, so its name has room. Up close, under the microscope and in the chip it is back in the middle.
let lean = -1, aside = 0, given = .04, spare = 9, home0;
// how much window is left on its right side when all of it is in the picture
const room = () => { const dir = facing(), right = V().crossVectors(V(0, 1, 0), dir).normalize(), tx = Math.tan(cam.fov * Math.PI / 360) * cam.aspect, q = V(); let far = -1; for (const m of shown()) for (let i = 0, b = boxOf([m]); i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).sub(fit.c); far = Math.max(far, q.dot(right) / (fit.d - q.dot(dir)) / tx); } return (1 - far) / 2; };
const leaning = () => { const moving = refit || open !== target; if (lean >= 0 && (still > 4 || (!moving && !deep && !dive.on && (zoom > .02 || Math.abs(zoomTo - zoom) > .0004)))) return;          // it holds still while you zoom in, or the spot under the cursor would slide away
  const k = innerWidth < 760 ? 0 : dive.on ? enter ? 1 - ease(enter.t) : 0 : deep ? 1 - up10(0, .6, deep.s) : 1; let want = .04 + (alone ? 0 : aside * (1 - ease(Math.min(1, open * 2)))), most = 1; if (k && !alone && home0) most = Math.max(0, room() + Math.max(-.012, .04 + aside - spare)); want = Math.min(want, most); given = lean < 0 ? want : given + Math.max(-.01, Math.min(.01, want - given)); if (moving) given = Math.min(given, most); let x = given; x *= k; if (k + x === lean) return; lean = k + x; cam.view = { enabled: k > 0, fullWidth: 1, fullHeight: 1, offsetX: -x, offsetY: .022 * k, width: 1, height: 1 }; cam.updateProjectionMatrix(); wake(); };
// and if it still stands behind its own name, it moves over until it does not (as far as the window allows)
function dodge() {
  aside = 0; spare = 9; lean = -1; leaning(); if (innerWidth < 760 || !home0 || open > .03) return; const eye = cam.clone(); eye.position.copy(home0.c).addScaledVector(home0.dir, fit.d); eye.lookAt(home0.c); eye.updateMatrixWorld(); eye.updateProjectionMatrix(); stage.updateMatrixWorld(true);
  const W = innerWidth, H = innerHeight, text = ['#what h1', '#sum'].map(s => { const r = document.createRange(); r.selectNodeContents($(s)); return r.getBoundingClientRect(); }), p = ctl.target.clone(); let need = 0, far = 0;
  stage.traverse(m => {
    if (!m.isMesh || !m.visible) return; const a = m.geometry.attributes.position, step = Math.max(1, Math.floor(a.count / 500)), q = []; for (let i = 0; i < a.count; i += step) { p.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld).project(eye); q.push([(p.x + 1) / 2 * W, (1 - p.y) / 2 * H]); far = Math.max(far, q.at(-1)[0]); }
    q.sort((a, b) => a[1] - b[1]); const edge = []; for (const b of q) { while (edge.length > 1) { const [o, a] = edge.slice(-2); if ((a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]) >= 0) edge.pop(); else break; } edge.push(b); }          // its left outline
    for (const r of text) for (let i = 1; i < edge.length; i++) { const [a, b] = [edge[i - 1], edge[i]], t = r.top - 8, u = r.bottom + 8; if (b[1] < t || a[1] > u) continue; const at = y => a[0] + (b[0] - a[0]) * (Math.min(b[1], Math.max(a[1], y)) - a[1]) / (b[1] - a[1] || 1); need = Math.max(need, r.right + 22 - Math.min(at(t), at(u))); }
  });
  spare = room(); aside = Math.min(.16, Math.max(0, Math.min(need, W - 28 - far) / W)); lean = -1; leaning();
}
// the name, the slider and the little details that stretch along with the device
function shows() { if (open === shownOpen) return; shownOpen = open; document.documentElement.style.setProperty('--open', open.toFixed(3)); body.toggle('opened', open > .03); $('#all').textContent = target > .5 ? 'Put together' : 'Take apart'; }
function title(slug) {
  const m = MODELS[slug], i = NAMES.indexOf(slug), n = NAMES[(i + 1) % NAMES.length], p = NAMES.at(i - 1); if (!body.contains('device')) { scrolled = scrollY; body.add('device'); v.resize(); v.r.setAnimationLoop(tick); } document.title = `${m.title}, taken apart`; if (location.hash.slice(1) !== slug) history.replaceState(null, '', '#' + slug);
  $('#what h1').textContent = m.title; $('#sum').textContent = m.summary; $('#by').href = m.source; $('#by').textContent = `3D model by ${m.author}, ${m.licence}`; $('#go').hidden = true; $('#next').href = '#' + n; $('#next b').textContent = MODELS[n].title; $('#prev').href = '#' + p; $('#prev').title = MODELS[p].title;
}
// The photo on a tile grows until it fills the window, and then the real thing takes its place. from = where the tile is.
// The big photo is twice as wide as it is high. Its middle is exactly the photo on the tile.
const cover = () => { const h = Math.max(innerHeight, innerWidth / 2); return { h, w: h * 2, x: innerWidth / 2 - h, y: (innerHeight - h) / 2 }; }, onto = (r, c) => { const s = r.height / c.h; return `translate(${r.left + r.width / 2 - c.w * s / 2 - c.x}px,${r.top - c.y}px) scale(${s})`; };
function poster(slug, from) { const c = cover(), i = plate.firstElementChild; i.getAnimations().forEach(a => a.cancel()); plate.getAnimations().forEach(a => a.cancel()); i.src = `pics/${slug}.webp`; const big = new Image(); big.src = `pics/${slug}-wide.webp`; big.decode().then(() => { if (asked === slug) i.src = big.src; }).catch(() => {}); Object.assign(i.style, { left: c.x + 'px', top: c.y + 'px', width: c.w + 'px', height: c.h + 'px', objectFit: 'contain' }); plate.style.opacity = 1; return from && !quiet ? i.animate([{ transform: onto(from, c), clipPath: 'inset(0 12.5%)' }, { transform: 'none', clipPath: 'inset(0)' }], { duration: 620, easing: 'cubic-bezier(.3,.7,.1,1)' }).finished.catch(() => {}) : i.decode().catch(() => {}); }
let building = 0;                           // the shaders are being built, so nothing is drawn yet
async function visit(slug) {
  const from = !body.contains('device') && home.tile(slug)?.getBoundingClientRect(); roll = 0; if (deep) rise(); if (dive.on) leave(true); asked = slug; const grown = poster(slug, from); body.remove('picked', 'alone', 'opened', 'listing'); $('#names').ariaExpanded = 'false'; $('#card').hidden = true; title(slug); $('#wait').textContent = 'Loading the model'; $('#wait').hidden = false; await grown; if (asked !== slug) return;
  await load(slug); if (asked !== slug || !stage) return; const c = ctl.target.clone(), dir = facing(), d = fit.d; home0 = { c, dir }; dodge(); cam.position.copy(c).addScaledVector(dir, d * .84); fly = null; lights(); $('#wait').hidden = false; building++; try { await v.warm(); } finally { building--; } if (asked !== slug) return; $('#wait').hidden = true; for (let i = 0; i < 2; i++) v.render(); glide(c, dir, d, 1.1); plate.style.opacity = 0; plate.animate([{ opacity: 1 }, { opacity: 0 }], { duration: quiet ? 1 : 420, easing: 'ease-out' });
}
function depart() {
  if (!body.contains('device')) return; const slug = asked; roll = 0; if (deep) rise(); if (dive.on) leave(true); asked = ''; fly = null; $('#wait').hidden = true; v.r.setAnimationLoop(null); body.remove('device', 'listing'); document.title = 'Teardown'; scrollTo(0, scrolled); home.show(); plate.style.opacity = 0;
  const a = home.tile(slug); if (!a) return; let r = a.getBoundingClientRect(); if (r.bottom < 90 || r.top > innerHeight - 60) { scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); r = a.getBoundingClientRect(); } a.focus({ preventScroll: true });
  if (!quiet) { const c = cover(); a.style.zIndex = 9; a.parentElement.style.overflow = 'visible'; const s = c.h / r.height; a.animate([{ transformOrigin: '0 0', transform: `translate(${innerWidth / 2 - r.width * s / 2 - r.left}px,${c.y - r.top}px) scale(${s})` }, { transformOrigin: '0 0', transform: 'none' }], { duration: 560, easing: 'cubic-bezier(.3,.7,.1,1)' }).finished.catch(() => {}).then(() => { a.style.zIndex = ''; a.parentElement.style.overflow = ''; }); }
}
const route = () => { const k = location.hash.slice(1); if (MODELS[k]) { if (k !== asked) visit(k); } else depart(); }; addEventListener('hashchange', route);
$('#home').onclick = e => { e.preventDefault(); if (location.hash) history.pushState(null, '', location.pathname + location.search); depart(); }; addEventListener('popstate', route);
$('#names').onclick = () => { const on = body.toggle('listing'); $('#names').ariaExpanded = String(on); if (on && sel) sel.part.b.scrollIntoView({ block: 'center' }); };
// the button beside the bar plays the whole thing, slowly
$('#all').onclick = () => { const x = $('#x'), a = +x.value, b = target > .5 ? 0 : 1, id = roll = performance.now(), T = 3400 * Math.abs(b - a) + 1; const go = t => { if (roll !== id) return; const k = Math.min(1, Math.max(0, (t - id) / T)); x.value = a + (b - a) * ease(k); x.dispatchEvent(new Event('input')); if (k < 1) requestAnimationFrame(go); else { roll = 0; shownOpen = -1; } }; requestAnimationFrame(go); };
v.quality(0); v.resize();
let then = 0, looked = 0, sharpAt = 100;                              // finding what to focus on is slow, so only a few times a second
const soft = dt => { dt = Math.min(dt, .034); pull += dt; return Math.exp(-dt * 6 * Math.min(1, pull / .45)); };          // pull back gently at first, then quicker
function tick(now = performance.now()) {
  // 80 pictures a second is plenty, and 55 to 75 in the dive, whatever the screen can divide evenly: more only makes heat
  shows(); if (!stage || building || now - then < (dive.on || deep ? 12.5 : 10.5)) return; if (dive.on || deep) leaning(); JIT.value = (JIT.value + .618034) % 1; const dt = Math.min(.05, (now - then) / 1000); then = now; ctl.dampingFactor = 1 - Math.exp(-dt * 8.4); if (v.fade(dt)) wake(); if (dive.on) { diving(Math.min(dt, .034)); if (!shot) { ctl.update(); hold(); } if (still++ < 12) { v.focus = focus(); lights(); v.render(); } else if (count < FRAMES || !shot) expose(1); return; }
  if (deep) { sinking(Math.min(dt, .034)); if (deep) { if (!shot) { ctl.update(); above(); } if (still++ < 12) { v.focus = focus(); lights(); v.render(); } else if (count < FRAMES || !shot) expose(1); return; } } step(dt);
  if (ctl.enableZoom) { setZoom(zoomAt(dist())); refit = false; }          // two fingers on a touch screen: the controls do the zooming themselves
  if (!fly && Math.abs(zoomTo - zoom) > .0004) { wake(); zoom += (zoomTo - zoom) * .22; if (Math.abs(zoomTo - zoom) <= .0004) zoom = zoomTo; dolly(away(zoom)); }
  const D = cam.position.distanceTo(ctl.target), near = Math.min(5, Math.max(.08, D * .06)); if (Math.abs(near - cam.near) > near * .1) { cam.near = near; cam.updateProjectionMatrix(); } ctl.minDistance = .5; ctl.maxDistance = Math.max(390, fit.d * 1.1);
  if (Math.abs(target - open) > .0005) { { const go = (target - open) * (1 - Math.exp(-dt * 16)), top = Math.max(.004, dt * 1.8); const by = Math.max(-top, Math.min(top, go)); if (refit) lookAhead(); open += refit ? advance(by, Math.min(dt, .034)) : by; }          // eased, with a top speed so parts never teleport
    if (Math.abs(target - open) <= .0005) open = target; pose(); if (refit) follow(soft(dt), Math.min(dt, .034)); else { ground(); measure(); } wake(); } else if (refit) { refit = !follow(soft(dt), Math.min(dt, .034)); wake(); }
  else if (still < 3 && !fly && !sel && !alone && !shot && Math.abs(zoom) < .02 && zoomTo === zoom) { const d = reach(facing(), fit.c); if (d > dist() * 1.0005) { fit.d = d; setZoom(0); dolly(d); } }          // turning it: back off if a part would leave the picture
  if (!shot) ctl.update(); leaning(); if (still++ < 12) { if (refit) sharpAt = dist() * .985; else if (now - looked > 160) { sharpAt = focus(); looked = now; } v.focus += (sharpAt - v.focus) * .3; lights(); v.render(); } else if (count < FRAMES || !shot) expose(2);
}
if (location.hash) route();
const VIEWS = { front: [0, .05, 1], back: [0, .05, -1], left: [-1, .05, .01], right: [1, .05, .01], top: [0, 1, .01], corner: [-.36, .36, .86] };
window.T = { v, load, visit: async k => { await visit(k); T.land(); }, slug: () => asked, dive, plunge, leave, grain, deep: () => deep && { s: deep.s, to: deep.to, end: deep.end, nm: grain.nm, kind: grain.kind, rho: grain.rho, ready: grain.ready }, dip(x, y) { spot = aimAt(x, y); if (!spot.on) return null; const h = touch(cam.position, spot.p.clone().sub(cam.position).normalize()), M = matter(h); return [M.kind, h.object.userData.raw, h.object.material.name, M.colour, M.rho]; }, sink(x, y) { if (x != null) spot = aimAt(x, y); return sink(); }, go(s) { deep.to = s; }, fall(nm) { wake(); deep.to = deep.s = Math.log10(deep.nm0 / nm); const d = facing(); ctl.target.copy(grain.P); cam.position.copy(grain.P).addScaledVector(d, grain.D); deep.L = grain.D; place(); ctl.update(); above(); sinking(0); wake(); }, tilt(a, b) { wake(); const n = grain.n, d = n.clone().multiplyScalar(Math.cos(a)).addScaledVector(grain.t, Math.sin(a) * Math.sin(b)).addScaledVector(grain.b, -Math.sin(a) * Math.cos(b)); cam.position.copy(ctl.target).addScaledVector(d, grain.D); ctl.update(); wake(); }, rise, at(u) { wake(); enter = null; open = 1; held.low = held.floor; play(false); goal = u; ctl.target.copy(dive.P); dive.pose(u, seat); ctl.minPolarAngle = 0; ctl.maxPolarAngle = 3; ctl.minAzimuthAngle = -Infinity; ctl.maxAzimuthAngle = Infinity; cam.position.copy(ctl.target).addScaledVector(heading(dive.angle(u)), dive.D); ctl.minDistance = ctl.maxDistance = dive.D; cam.near = 5; ctl.update(); captions(); wake(); }, under(x, y) { const h = hit(x, y); return h && [h.point.toArray(), parts.find(p => p.meshes.includes(h.object)).name]; }, screen(p) { cam.updateMatrixWorld(); const q = V(...p).project(cam), b = v.r.domElement.getBoundingClientRect(); return [b.left + (q.x + 1) / 2 * b.width, b.top + (1 - q.y) / 2 * b.height]; }, edge() { cam.updateMatrixWorld(); const q = V(); let e = 0; for (const m of shown()) for (let i = 0, b = boxOf([m]); i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); e = Math.max(e, Math.abs(q.x), Math.abs(q.y)); } return e; }, inner: () => [fit.d, zoom, zoomTo, refit, pull, ctl.target.distanceTo(fit.c)].map(x => +(+x).toFixed(3)), calm: () => still > 3 && !fly && !refit && Math.abs(zoomTo - zoom) < .0005 && Math.abs(target - open) < .0006, open: () => [open, target], clash: drops => parts.map(p => [p.name, v.clash(p.meshes, drops)]), looks: () => ({ bad: alone?.bad, back: [v.back.material.uniforms.a.value.getHexString(), v.back.material.uniforms.b.value.getHexString()] }), zoom: z => { zoomTo = z; }, now: () => { v.fade(1); wake(); }, state: () => ({ sel: sel && [sel.part.name, sel.meshes.length], alone: alone && alone.meshes.length, target: ctl.target.toArray(), centre: sel && ballOf(sel.meshes).center.toArray(), dist: cam.position.distanceTo(ctl.target), focus: v.focus, flying: !!fly, box: (() => { cam.updateMatrixWorld(); const q = V(); let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const m of shown()) for (let i = 0, b = boxOf([m]); i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); } return [(x1 - x0) / 2, (y1 - y0) / 2]; })() }), choose: n => choose(parts.find(p => p.name === n)), back: () => back(), land() { if (fly) { fly.t = 1; step(0); } ctl.update(); }, aim(c, r) { wake(); ctl.target.set(...c); cam.position.copy(ctl.target).addScaledVector(new THREE.Vector3(-.5, .45, .75).normalize(), Math.max(r * 4.2, .5)); ctl.update(); wake(); }, raw: () => parts.flatMap(p => [...p.raw].map(r => [r, p.name])), only(r) { const b = new THREE.Box3(); for (const p of parts) for (const m of p.meshes) { m.visible = !r || m.userData.raw === r; if (m.visible) b.expandByObject(m); } const s = b.getBoundingSphere(new THREE.Sphere()); return [s.center.toArray().map(x => +x.toFixed(1)), +s.radius.toFixed(2)]; }, parts: () => parts.map(p => [p.name, p.raw.size, p.does ? 1 : 0]), set(x) { wake(); open = target = x; $('#x').value = x; refit = false; pose(); frame(); wake(); }, look(n, zoom = 1) { wake(); frame(); const c = fit.c; cam.position.copy(c).addScaledVector(new THREE.Vector3(...(VIEWS[n] || n)).normalize(), fit.d / zoom); ctl.target.copy(c); ctl.update(); wake(); },
  near(name, zoom, dir) { wake(); const b = new THREE.Box3(); for (const m of parts.find(p => p.name === name).meshes) b.expandByObject(m); const s = b.getBoundingSphere(new THREE.Sphere()); ctl.target.copy(s.center); cam.position.copy(s.center).addScaledVector(new THREE.Vector3(...dir).normalize(), s.radius * zoom); ctl.update(); setZoom(zoomAt(dist())); wake(); }, spread(n) { const r = []; for (let i = 0; i <= n; i++) { move(i / n); stage.updateMatrixWorld(true); r.push(+new THREE.Box3().setFromObject(stage).getSize(new THREE.Vector3()).length().toFixed(1)); } move(open); return r; },
  // for posters.py: put the camera somewhere, and draw the device as a white shape on black (to cut it out of its picture)
  place(p, c) { cam.view = null; cam.updateProjectionMatrix(); wake(); fly = null; ctl.target.set(...c); cam.position.set(...p); cam.lookAt(ctl.target); cam.updateMatrixWorld(); },
  cutout(k) { const { r } = v, w = new THREE.MeshBasicMaterial({ color: '#fff', side: THREE.DoubleSide, toneMapped: false }); v.back.visible = floor.visible = false; scene.overrideMaterial = w; r.setPixelRatio(1); r.setSize(v.w * k, v.h * k, false); r.setRenderTarget(null); r.setClearColor(0, 1); r.clear(); r.render(scene, cam); scene.overrideMaterial = null; v.back.visible = floor.visible = true; w.dispose(); },
  photo(n) { v.r.setAnimationLoop(null); wake(); lights(); for (let i = 0; i < 3; i++) v.render(); expose(n); }, live() { wake(); v.r.setAnimationLoop(tick); } };
