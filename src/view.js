// Renderer, lights, camera, background and the image passes.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import { N8AOPass } from 'n8ao';
const { sin, cos, hypot, PI } = Math;

const VS = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
// lens blur: each pixel gathers light from its neighbours that are out of focus
const LENS = { uniforms: { tDiffuse: { value: null }, tDepth: { value: null }, res: { value: new THREE.Vector2() }, near: { value: 1 }, far: { value: 1200 }, focus: { value: 100 }, k: { value: 0 }, maxr: { value: 16 } }, vertexShader: VS, fragmentShader: `
varying vec2 u;uniform sampler2D tDiffuse,tDepth;uniform vec2 res;uniform float near,far,focus,k,maxr;
float dist(vec2 p){float z=texture2D(tDepth,p).x*2.-1.;return 2.*near*far/(far+near-z*(far-near));}
float coc(float d){return clamp(abs(d-focus)/d*k,0.,maxr);}
void main(){vec3 c=texture2D(tDiffuse,u).rgb;float d0=dist(u),s0=coc(d0),t=1.;vec3 sum=min(c,vec3(7.));
 float big=max(s0,2.);for(int i=0;i<8;i++){float a=float(i)*.7854;big=max(big,coc(dist(u+vec2(cos(a),sin(a))*maxr*.6/res)));}
 if(big<.9){gl_FragColor=vec4(c,1.);return;}
 float g=fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))))*6.28;
 for(int i=1;i<44;i++){float r=sqrt(float(i)/44.)*big,a=float(i)*2.39996+g;vec2 p=u+vec2(cos(a),sin(a))*r/res;float d=dist(p),s=coc(d);if(d>d0)s=clamp(s,0.,s0*2.);float m=smoothstep(r-.6,r+.6,s);sum+=mix(sum/t,min(texture2D(tDiffuse,p).rgb,vec3(7.)),m);t+=1.;}
 gl_FragColor=vec4(sum/t,1.);}` };
// a line around the chosen part, drawn just outside its edge so the part itself stays clean
const MARK = { uniforms: { tDiffuse: { value: null }, m: { value: null }, px: { value: new THREE.Vector2() }, w: { value: 3 }, col: { value: new THREE.Color('#ff6a1a') }, k: { value: 1 } }, vertexShader: VS, fragmentShader: `
varying vec2 u;uniform sampler2D tDiffuse,m;uniform vec2 px;uniform float w,k;uniform vec3 col;
void main(){vec3 c=texture2D(tDiffuse,u).rgb;float in0=texture2D(m,u).r,line=0.,glow=0.;
 for(int i=0;i<24;i++){float a=float(i)*.2618;vec2 d=vec2(cos(a),sin(a))*px;line=max(line,max(texture2D(m,u+d*w).r,texture2D(m,u+d*w*.5).r));glow+=texture2D(m,u+d*w*2.2).r+texture2D(m,u+d*w*3.6).r+texture2D(m,u+d*w*5.2).r;}
 float o=1.-in0;c=mix(c,col,o*k*min(.55,glow/72.*1.1));c=mix(c,col,o*k*line);gl_FragColor=vec4(c,1.);}` };
export const APERTURE = .7;                                       // lens opening in millimetres

export function makeView(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = .95; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 5, 1200);
  const pm = new THREE.PMREMGenerator(r), envDay = pm.fromEquirectangular(studio()).texture;
  scene.environment = envDay; scene.environmentIntensity = 1;
  const key = new THREE.DirectionalLight('#fff1df', 1.5); key.position.set(-48, 62, 72); key.castShadow = true; key.shadow.mapSize.set(4096, 4096); key.shadow.radius = 5; key.shadow.normalBias = .035; key.shadow.bias = -.0002;
  Object.assign(key.shadow.camera, { left: -34, right: 34, top: 34, bottom: -34, near: 10, far: 320 }); scene.add(key, key.target);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200), new THREE.ShadowMaterial({ opacity: .42, color: '#241a12' })); floor.rotation.x = -PI / 2; floor.receiveShadow = true; scene.add(floor);
  const back = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { a: { value: new THREE.Color('#cfc4b6') }, b: { value: new THREE.Color('#85776a') }, res: { value: new THREE.Vector2(1, 1) }, c: { value: new THREE.Vector2(.5, .56) } }, vertexShader: 'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `uniform vec3 a,b;uniform vec2 res,c;float h(vec2 p){return fract(sin(dot(p,vec2(12.9,78.2)))*43758.5);}void main(){vec2 u=gl_FragCoord.xy/res;u-=c;u.x*=res.x/res.y;float d=smoothstep(.05,1.05,length(u*vec2(.85,1.)));gl_FragColor=vec4(mix(a,b,d)+(h(gl_FragCoord.xy)-.5)/200.,1.);}` }));
  back.renderOrder = -10; back.frustumCulled = false; scene.add(back);
  const comp = new EffectComposer(r, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 0 })), ao = new N8AOPass(scene, cam, 4, 4);
  Object.assign(ao.configuration, { aoRadius: 2.2, distanceFalloff: 1, intensity: 3.2, gammaCorrection: false, halfRes: true, transparencyAware: false, color: new THREE.Color('#1a0d08') }); ao.setQualityMode('Medium'); ao.beautyRenderTarget.samples = 4;
  const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .07, .35, 2.4);
  const lens = new ShaderPass(LENS); lens.uniforms.near.value = cam.near; lens.uniforms.far.value = cam.far;
  const plain = new RenderPass(scene, cam); plain.enabled = false; comp.addPass(plain); comp.addPass(ao); comp.addPass(lens); comp.addPass(bloom); const outPass = new OutputPass(), mark = new ShaderPass(MARK), mask = new THREE.WebGLRenderTarget(4, 4, { samples: 4 }), white = new THREE.MeshBasicMaterial({ color: '#fff', side: THREE.DoubleSide }); mark.enabled = false; comp.addPass(outPass); comp.addPass(mark);
  const v = { lens, focus: 100, blur: true, r, scene, cam, key, floor, back, comp, ao, bloom, envDay, scale: 1, w: 0, h: 0 };
  v.resize = () => { const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight, pr = Math.min(devicePixelRatio || 1, 2) * v.scale; v.w = w; v.h = h; r.setPixelRatio(pr); r.setSize(w, h, false); comp.setPixelRatio(pr); comp.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); back.material.uniforms.res.value.set(w * pr, h * pr); };
  // choose what gets the line around it (nothing = no line)
  let marked = []; v.mark = (ms, col) => { for (const m of marked) m.layers.disable(1); marked = ms || []; for (const m of marked) m.layers.enable(1); mark.enabled = marked.length > 0; if (col) mark.uniforms.col.value.set(col).convertLinearToSRGB(); };
  const cut = new THREE.Color(), drawMask = () => { if (!mark.enabled) return; const w = comp.renderTarget1.width, h = comp.renderTarget1.height; if (mask.width !== w || mask.height !== h) mask.setSize(w, h); mark.uniforms.m.value = mask.texture; mark.uniforms.px.value.set(1 / w, 1 / h); mark.uniforms.w.value = Math.max(2, h / 400); const a = r.getClearAlpha(), l = cam.layers.mask; r.getClearColor(cut); scene.overrideMaterial = white; cam.layers.set(1); r.setRenderTarget(mask); r.setClearColor(0, 1); r.clear(); r.render(scene, cam); r.setRenderTarget(null); r.setClearColor(cut, a); cam.layers.mask = l; scene.overrideMaterial = null; };
  // how well some pieces stand out from a backdrop: the share of their edge that nearly has the same colour (0 = all clear, 1 = invisible)
  const TS = 128, tiny = new THREE.WebGLRenderTarget(TS, TS), px = new Uint8Array(TS * TS * 4), lab = (R, G, B) => { const t = x => { x *= .57; return Math.min(1, (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)); }; R = t(R); G = t(G); B = t(B); const f = x => x > .008856 ? Math.cbrt(x) : 7.787 * x + .138, X = f((.4124 * R + .3576 * G + .1805 * B) / .9505), Y = f(.2126 * R + .7152 * G + .0722 * B), Z = f((.0193 * R + .1192 * G + .9505 * B) / 1.089); return [116 * Y - 16, 500 * (X - Y), 200 * (Y - Z)]; };
  v.clash = (ms, drops) => {
    const all = [], a = r.getClearAlpha(), as = cam.aspect; r.getClearColor(cut); scene.traverse(o => { if (o.isMesh) { all.push([o, o.visible]); o.visible = false; } }); for (const m of ms) m.visible = true; r.setRenderTarget(tiny); r.setClearColor(0, 0); r.clear(); r.render(scene, cam); r.readRenderTargetPixels(tiny, 0, 0, TS, TS, px); r.setRenderTarget(null); r.setClearColor(cut, a); for (const [o, s] of all) o.visible = s;
    const n = drops.map(() => 0), B = drops.map(d => { const p = new THREE.Color(d[0]), q = new THREE.Color(d[1]); p.lerp(q, .35); return lab(p.r, p.g, p.b); }); let e = 0; for (let y = 1; y < TS - 1; y++) for (let x = 1; x < TS - 1; x++) { const i = (y * TS + x) * 4; if (px[i + 3] < 90 || (px[i - 1] > 90 && px[i + 7] > 90 && px[i + 3 - TS * 4] > 90 && px[i + 3 + TS * 4] > 90)) continue; e++; const c = lab(px[i] / 255, px[i + 1] / 255, px[i + 2] / 255); B.forEach((b, j) => { if (Math.hypot(c[0] - b[0], c[1] - b[1], c[2] - b[2]) < 17) n[j]++; }); } return n.map(k => e ? k / e : 1);
  };
  // the backdrop fades from one colour pair to the next
  let want = null; v.drop = (a, b, now) => { want = [new THREE.Color(a), new THREE.Color(b)]; if (now) { back.material.uniforms.a.value.copy(want[0]); back.material.uniforms.b.value.copy(want[1]); want = null; } };
  v.fade = dt => { if (!want) return false; const u = back.material.uniforms, k = Math.min(1, dt * 6); u.a.value.lerp(want[0], k); u.b.value.lerp(want[1], k); if (Math.abs(u.a.value.r - want[0].r) + Math.abs(u.a.value.g - want[0].g) + Math.abs(u.b.value.b - want[1].b) < .004) { u.a.value.copy(want[0]); u.b.value.copy(want[1]); want = null; } return true; };
  // quality: 0 everything (gaming graphics) ... 4 bare but smooth
  v.level = -1; v.every = 1; let tick = 0;
  v.quality = n => {
    n = Math.max(0, Math.min(4, n)); if (n === v.level) return; v.level = n; v.scale = [1, .85, .8, .62, .5][n]; v.blur = n < 2; v.every = [1, 1, 2, 3, 5][n]; bloom.enabled = n < 4;
    key.shadow.mapSize.setScalar([4096, 2048, 2048, 1024, 1024][n]); key.shadow.map?.dispose(); key.shadow.map = null; key.shadow.radius = [5, 3.5, 3, 2, 2][n]; ao.beautyRenderTarget.dispose(); ao.beautyRenderTarget.samples = n < 3 ? 4 : 2;
    ao.setQualityMode(n < 2 ? 'Medium' : 'Low'); ao.configuration.aoSamples = [16, 12, 6, 4, 4][n]; ao.configuration.denoiseIterations = n < 2 ? 2 : 1; v.simple = n > 2; r.shadowMap.needsUpdate = true; if (v.w) v.resize();
  };
  v.aim = () => { const u = lens.uniforms; u.tDepth.value = ao.beautyRenderTarget.depthTexture; u.res.value.set(ao.beautyRenderTarget.width, ao.beautyRenderTarget.height); u.focus.value = v.focus; const H = u.res.value.y; u.maxr.value = H * .02; u.near.value = cam.near; v.iris = Math.min(1, v.focus / 80); u.k.value = APERTURE * v.iris * .5 * H / (2 * Math.tan(cam.fov * Math.PI / 360) * v.focus); lens.enabled = v.blur && u.k.value * .25 > .35; };
  // build all the shaders side by side before the first frame, instead of one after another during it
  v.warm = async () => { const t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); r.setRenderTarget(t); const done = r.compileAsync(scene, cam); r.setRenderTarget(null); await done; t.dispose(); };
  v.render = () => { r.shadowMap.autoUpdate = false; if (tick++ % v.every === 0 || v.dirty) r.shadowMap.needsUpdate = true; v.aim(); drawMask(); comp.render(); };
  { const g = r.getContext(), e = g.getExtension('WEBGL_debug_renderer_info'); v.gpu = String(g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER)); }
  // --- photo: the same picture taken hundreds of times through different spots of the lens and the lamp, then averaged
  const quad = m => new FullScreenQuad(m), add = quad(new THREE.ShaderMaterial({ uniforms: { t: { value: null } }, vertexShader: VS, fragmentShader: 'varying vec2 u;uniform sampler2D t;void main(){vec3 c=texture2D(t,u).rgb;gl_FragColor=vec4(min(c,vec3(12.)),1.);}', blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false }));
  v.exposure = function (w, h, { aperture = APERTURE, lamp = 13, clean = true } = {}) {
    const keep = { pr: r.getPixelRatio(), pos: cam.position.clone(), key: key.position.clone(), rad: key.shadow.radius, asp: cam.aspect, half: ao.configuration.halfRes };
    r.setPixelRatio(1); r.setSize(w, h, false); comp.setPixelRatio(1); comp.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); back.material.uniforms.res.value.set(w, h); key.shadow.radius = 1.5; r.shadowMap.autoUpdate = true; ao.configuration.halfRes = false;
    const o = { type: THREE.FloatType, depthBuffer: false }, sum = new THREE.WebGLRenderTarget(w, h, o), one = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false }); let n = 0;
    r.setRenderTarget(sum); r.setClearColor(0, 1); r.clear(); r.setRenderTarget(null);
    const ha = (i, b) => { let f = 1, x = 0; while (i > 0) { f /= b; x += f * (i % b); i = i / b | 0; } return x; }, right = new THREE.Vector3(), up = new THREE.Vector3(), z = new THREE.Vector3();
    const avg = new ShaderPass({ uniforms: { tDiffuse: { value: null }, t: { value: sum.texture }, k: { value: 1 } }, vertexShader: VS, fragmentShader: 'varying vec2 u;uniform sampler2D t;uniform float k;void main(){gl_FragColor=vec4(texture2D(t,u).rgb*k,1.);}' });
    return {
      moved() { keep.pos.copy(cam.position); keep.key.copy(key.position); },           // call after the scene moved (film)
      add() {
        n++; const a = ha(n, 2) * Math.PI * 2, q = Math.sqrt(ha(n, 3)) * aperture * .5, dx = Math.cos(a) * q, dy = Math.sin(a) * q; cam.position.copy(keep.pos); cam.updateMatrixWorld(); cam.matrixWorld.extractBasis(right, up, z); cam.position.addScaledVector(right, dx).addScaledVector(up, dy); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
        const e = cam.projectionMatrix.elements; e[8] += -e[0] * dx / v.focus + (ha(n, 5) - .5) * 2 / w; e[9] += -e[5] * dy / v.focus + (ha(n, 7) - .5) * 2 / h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
        const b = ha(n, 11) * Math.PI * 2, s = Math.sqrt(ha(n, 13)) * lamp; key.position.copy(keep.key).add(z.set(Math.cos(b) * s, Math.sin(b) * s * .7, -Math.sin(b) * s * .6));
        ao.render(r, one, one, 0, false); add.material.uniforms.t.value = one.texture; const ac = r.autoClear; r.autoClear = false; r.setRenderTarget(sum); add.render(r); r.setRenderTarget(null); r.autoClear = ac; return n;
      },
      develop() { avg.uniforms.k.value = 1 / n; avg.uniforms.t.value = sum.texture; const p = comp.passes; drawMask(); comp.passes = [avg, bloom, outPass, mark]; comp.render(); comp.passes = p; },
      clear() { n = 0; r.setRenderTarget(sum); r.clear(); r.setRenderTarget(null); },
      done() { cam.position.copy(keep.pos); key.position.copy(keep.key); key.shadow.radius = keep.rad; ao.configuration.halfRes = keep.half; sum.dispose(); one.dispose(); avg.dispose(); r.setPixelRatio(keep.pr); v.resize(); },
    };
  };
  return v;
}

// The studio: a few big soft lights around the watch, as a picture the metal reflects.
export function studio(bg = [.24, .20, .18], lights = 1) {
  const W = 1024, H = 512, d = new Float32Array(W * H * 4), norm = v => { const l = hypot(...v); return v.map(x => x / l); };
  const box = (dir, up, w, h, soft, col) => { const n = norm(dir), u0 = norm(up), r = norm([u0[1] * n[2] - u0[2] * n[1], u0[2] * n[0] - u0[0] * n[2], u0[0] * n[1] - u0[1] * n[0]]), u = [n[1] * r[2] - n[2] * r[1], n[2] * r[0] - n[0] * r[2], n[0] * r[1] - n[1] * r[0]]; return { n, r, u, w, h, soft, col }; };
  const L = [
    box([-.75, .95, .85], [0, 0, 1], .62, .5, .10, [3.4, 3.15, 2.85]),      // key, up and to the left
    box([1.3, .15, .62], [0, 1, 0], .16, .95, .05, [2.6, 2.8, 3.1]),      // tall strip on the right
    box([-1.25, -.55, .5], [0, 1, 0], .12, .6, .06, [1.4, 1.4, 1.55]),
    box([.25, -1.2, .75], [0, 0, 1], .6, .16, .08, [1.1, 1.0, .9]),      // low bounce
    box([-.34, .42, 1], [0, 1, 0], .30, .26, .26, [1.5, 1.45, 1.38]),      // soft card in front: gives flat faces a gradient
    box([-.7, .6, -1], [0, 1, 0], .5, .5, .3, [1.7, 1.6, 1.5]),
    box([.5, -.42, 1], [.3, 1, 0], .05, .5, .05, [.55, .6, .7]),
  ];
  const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const phi = (i + .5) / W * 2 * PI - PI, th = (j + .5) / H * PI - PI / 2, v = [cos(th) * cos(phi), sin(th), cos(th) * sin(phi)];
    const g = .30 + .55 * ss(-.8, 1, v[1]) + .25 * ss(-1, .4, v[2]), c = [bg[0] * g, bg[1] * g, bg[2] * g];
    for (const l of L) { const f = v[0] * l.n[0] + v[1] * l.n[1] + v[2] * l.n[2]; if (f < .15) continue; const x = Math.abs((v[0] * l.r[0] + v[1] * l.r[1] + v[2] * l.r[2]) / f), y = Math.abs((v[0] * l.u[0] + v[1] * l.u[1] + v[2] * l.u[2]) / f); const k = ss(l.w + l.soft, l.w - l.soft, x) * ss(l.h + l.soft, l.h - l.soft, y); if (k > 0) for (let q = 0; q < 3; q++) c[q] += l.col[q] * k * lights; }
    const o = (j * W + i) * 4; d[o] = c[0]; d[o + 1] = c[1]; d[o + 2] = c[2]; d[o + 3] = 1;
  }
  const t = new THREE.DataTexture(d, W, H, THREE.RGBAFormat, THREE.FloatType); t.mapping = THREE.EquirectangularReflectionMapping; t.magFilter = t.minFilter = THREE.LinearFilter; t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; return t;
}
