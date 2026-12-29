import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { N8AOPass } from 'n8ao';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { buildPart } from './build.js';
import { check } from './check.js';
const $ = s => document.querySelector(s), MODELS = window.MODELS, warnings = [];
const r = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1; $('#stage').append(r.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#d9d6d0'); scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .03).texture; scene.environmentIntensity = .62;
const cam = new THREE.PerspectiveCamera(28, 1, 1, 8000), ctl = new OrbitControls(cam, r.domElement); ctl.enableDamping = true;
const key = new THREE.DirectionalLight('#fff3e2', 1.9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0004; key.shadow.normalBias = .3; scene.add(key, key.target);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({ opacity: .22 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
const comp = new EffectComposer(r, new THREE.WebGLRenderTarget(1, 1, { samples: 4, type: THREE.HalfFloatType })), ao = new N8AOPass(scene, cam, 1, 1); ao.configuration.gammaCorrection = false; ao.configuration.intensity = 2.5; comp.addPass(ao); comp.addPass(new OutputPass());
let parts = [], model, open = 0, target = 0, picked = null, group;
const ease = t => t * t * (3 - 2 * t);
function load(slug) {
  model = MODELS[slug]; if (group) scene.remove(group); group = new THREE.Group(); scene.add(group); warnings.length = 0; picked = null;
  parts = model.parts.map(d => { const o = buildPart(d, w => warnings.push(slug + ' ' + w)); group.add(o); return { d, o, v: new THREE.Vector3(...[0, 1, 2].map(i => +d.explode?.[i] || 0)), step: +d.step || 1 }; });
  const last = Math.max(...parts.map(p => p.step)); parts.forEach(p => p.k = last > 1 ? (p.step - 1) / (last - 1) : 0);
  $('h1').textContent = model.title; $('#sum').textContent = model.summary; $('#list').replaceChildren(...parts.map(p => { const b = document.createElement('button'); b.textContent = p.d.name; b.onclick = () => pick(p); p.b = b; return b; }));
  open = target = 0; $('#x').value = 0; pose(); frame(true); pick(null);
}
function pose() { for (const p of parts) p.o.position.copy(p.v).multiplyScalar(ease(Math.min(1, Math.max(0, (open * 1.7 - p.k * .7))))); }
let fit = { c: new THREE.Vector3(), d: 500 };
function frame(jump) { const b = new THREE.Box3().setFromObject(group), s = b.getBoundingSphere(new THREE.Sphere()); const d = s.radius / Math.sin(cam.fov * Math.PI / 360) / Math.min(1, cam.aspect) * .92; fit = { c: s.center, d }; floor.scale.setScalar(s.radius * 14); floor.position.set(s.center.x, b.min.y - .5, s.center.z);
  if (jump) { cam.position.copy(s.center).add(new THREE.Vector3(.5, .38, .85).normalize().multiplyScalar(d)); ctl.target.copy(s.center); }
  else { const v = cam.position.clone().sub(ctl.target).setLength(d); ctl.target.copy(s.center); cam.position.copy(s.center).add(v); }
  key.position.copy(s.center).add(new THREE.Vector3(.5, 1, .7).multiplyScalar(s.radius * 2)); key.target.position.copy(s.center); const c = key.shadow.camera; c.left = c.bottom = -s.radius * 2.4; c.right = c.top = s.radius * 2.4; c.near = 1; c.far = s.radius * 9; c.updateProjectionMatrix();
  ao.configuration.aoRadius = Math.max(4, s.radius * .06); ao.configuration.distanceFalloff = .6; }
function pick(p) {
  picked = p; for (const q of parts) { q.b.className = q === p ? 'on' : ''; q.o.traverse(m => { if (m.isMesh) { m.material.emissive.set(q === p ? '#ff6a1a' : '#000'); m.material.emissiveIntensity = q === p ? .28 : 0; } }); }
  $('#card').hidden = !p; if (!p) return; const s = model.sources?.[p.d.source]; $('#card h2').textContent = p.d.name; $('#card p').textContent = p.d.does;
  const a = $('#card a'); a.textContent = !s ? 'Best guess: no source names this part' : (s.exact ? 'Confirmed: ' : 'Typical for this kind of thing: ') + s.title; if (s && /^https:\/\/(www\.ifixit\.com|en\.wikipedia\.org)\//.test(s.url)) a.href = s.url; else a.removeAttribute('href');
}
const ray = new THREE.Raycaster(); let down;
r.domElement.onpointerdown = e => down = [e.clientX, e.clientY];
r.domElement.onpointerup = e => { if (Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return; const b = r.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), cam);
  const h = ray.intersectObject(group, true)[0]; let o = h?.object; while (o && o.parent !== group) o = o.parent; pick(parts.find(p => p.o === o) || null); };
$('#x').oninput = e => target = +e.target.value; $('#pick').onchange = e => load(e.target.value);
for (const k in MODELS) $('#pick').add(new Option(MODELS[k].title, k));
function size() { const b = $('#stage').getBoundingClientRect(); r.setSize(b.width, b.height); comp.setPixelRatio(r.getPixelRatio()); comp.setSize(b.width, b.height); cam.aspect = b.width / b.height; cam.updateProjectionMatrix(); }
addEventListener('resize', size); size(); load(Object.keys(MODELS)[0]);
r.setAnimationLoop(() => { if (Math.abs(target - open) > .0005) { open += (target - open) * .12; pose(); frame(false); } ctl.update(); comp.render(); });
// hooks for the screenshot test and the fix round
const VIEWS = { front: [0, .05, 1], back: [0, .05, -1], left: [-1, .05, .01], right: [1, .05, .01], top: [0, 1, .01], corner: [.5, .38, .85] };
window.T = { load, warnings, check: () => check(parts), look(n) { frame(true); const c = fit.c; cam.position.copy(c).add(new THREE.Vector3(...VIEWS[n]).normalize().multiplyScalar(fit.d)); ctl.target.copy(c); ctl.update(); comp.render(); }, set(v) { open = target = v; $('#x').value = v; pose(); frame(true); }, pick: i => pick(parts[i]), boxes: () => parts.map(p => { const b = new THREE.Box3().setFromObject(p.o); return { id: p.d.id, min: b.min.toArray(), max: b.max.toArray() }; }) };
