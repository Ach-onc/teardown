// Renderer, lights, camera, background and the image passes.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { FullScreenQuad, Pass } from 'three/examples/jsm/postprocessing/Pass.js';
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
 for(int i=1;i<24;i++){float r=sqrt(float(i)/24.)*big,a=float(i)*2.39996+g;vec2 p=u+vec2(cos(a),sin(a))*r/res;float d=dist(p),s=coc(d);if(d>d0)s=clamp(s,0.,s0*2.);float m=smoothstep(r-.6,r+.6,s);sum+=mix(sum/t,min(texture2D(tDiffuse,p).rgb,vec3(7.)),m);t+=1.;}
 gl_FragColor=vec4(sum/t,1.);}` };
// a line around the chosen part, drawn just outside its edge so the part itself stays clean
const MARK = { uniforms: { tDiffuse: { value: null }, m: { value: null }, px: { value: new THREE.Vector2() }, w: { value: 3 }, col: { value: new THREE.Color('#ff6a1a') }, k: { value: 1 } }, vertexShader: VS, fragmentShader: `
varying vec2 u;uniform sampler2D tDiffuse,m;uniform vec2 px;uniform float w,k;uniform vec3 col;
void main(){vec3 c=texture2D(tDiffuse,u).rgb;float in0=texture2D(m,u).r,line=0.,glow=0.;
 for(int i=0;i<24;i++){float a=float(i)*.2618;vec2 d=vec2(cos(a),sin(a))*px;line=max(line,max(texture2D(m,u+d*w).r,texture2D(m,u+d*w*.5).r));glow+=texture2D(m,u+d*w*2.2).r+texture2D(m,u+d*w*3.6).r+texture2D(m,u+d*w*5.2).r;}
 float o=1.-in0;c=mix(c,col,o*k*min(.55,glow/72.*1.1));c=mix(c,col,o*k*line);gl_FragColor=vec4(c,1.);}` };
// the electron microscope look for things smaller than light: no colour, bright edges, a little grain. keep = let orange through
const FILM = { uniforms: { tDiffuse: { value: null }, sem: { value: 0 }, keep: { value: 0 } }, vertexShader: VS, fragmentShader: `
varying vec2 u;uniform sampler2D tDiffuse;uniform float sem,keep;float h(vec2 p){return fract(sin(dot(p,vec2(12.9,78.2)))*43758.5);}
void main(){vec3 c=texture2D(tDiffuse,u).rgb;float g=dot(c,vec3(.34,.5,.16));vec3 e=mix(vec3(.035,.05,.075),vec3(.97,.985,1.),pow(clamp(g*1.34,0.,1.),1.3));e+=(h(gl_FragCoord.xy)-.5)*.03;float o=keep*smoothstep(.12,.34,c.r-c.b);e=mix(e,c,o);
 c=mix(c,e,sem);float d=length((u-.5)*vec2(1.1,1.));c*=1.-.42*smoothstep(.35,.85,d);gl_FragColor=vec4(c,1.);}` };
// the lamp's beam in thin haze: walk along each line of sight and add up the light, skipping the places where a part is in the way.
// It also lights the patch of floor that the beam lands on.
// A strong lamp in flat polished metal is a blinding white patch. Cap the lamp's mirror image, so metal glints and still shows its shape.
{ const k = 'lights_physical_pars_fragment'; THREE.ShaderChunk[k] = THREE.ShaderChunk[k].replace(/(reflectedLight\.directSpecular|clearcoatSpecularDirect) \+= ([^;]+);/g, (_, a, b) => `${a} += min( ${b}, vec3( .5 ) );`); }
const HAZE = { D: { value: null }, S: { value: null }, SM: { value: new THREE.Matrix4() }, inv: { value: new THREE.Matrix4() }, eye: { value: new THREE.Vector3() }, c: { value: new THREE.Vector3() }, L: { value: new THREE.Vector3(0, 1, 0) }, rad: { value: 24 }, fy: { value: 0 }, col: { value: new THREE.Color('#ffd9a3') }, paper: { value: new THREE.Color() }, amt: { value: .15 }, pool: { value: 1.05 }, j: { value: 0 }, steps: { value: 20 }, even: { value: 0 } };
const HAZE_FS = `varying vec2 u;uniform sampler2D D;uniform highp sampler2DShadow S;uniform mat4 SM,inv;uniform vec3 eye,c,L,col,paper;uniform float rad,fy,amt,pool,j,even;uniform int steps;
float lit(vec3 p){vec3 q=(SM*vec4(p,1.)).xyz;if(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(1.))))return 1.;return textureLod(S,vec3(q.xy,q.z-.0008),0.);}
float beam(vec3 p){vec3 q=p-c;float h=dot(q,L),r=length(q-L*h),w=rad*(.98-.16*h/rad);return smoothstep(w,w*.3,r)*clamp(.75+.22*h/rad,.2,1.6);}
void main(){vec4 p=inv*vec4(vec3(u,texture2D(D,u).x)*2.-1.,1.);vec3 e=p.xyz/p.w,d=e-eye;float len=length(d);d/=len;vec3 o=eye-c;float b=dot(o,d),k=b*b-dot(o,o)+rad*rad*12.;vec3 sum=vec3(0.);bool floorHit=abs(e.y-fy)<rad*.004;
 if(k>0.){k=sqrt(k);float a=max(0.,-b-k),z=min(len,-b+k),g=fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))+j);if(z>a){float st=(z-a)/float(steps),s=0.;for(int i=0;i<steps;i++){vec3 q=eye+d*(a+(float(i)+g)*st);float m=beam(q);if(m>.004)s+=m*lit(q);}sum+=col*s*st/rad*amt*(floorHit||distance(e,c)>rad*1.1?1.:mix(.2,1.,even));}}
 if(floorHit)sum+=paper*col*pool*beam(e)*lit(e+L*rad*.01);
 gl_FragColor=vec4(sum,1.);}`;
// how much darker the backdrop is than its card says, in the middle and at the edges: the lamp has to look like the brightest thing in the room
const DIM = [.46, .16];
export const APERTURE = .7;                                       // lens opening in millimetres

export function makeView(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = .95; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 5, 1200);
  const pm = new THREE.PMREMGenerator(r), envDay = pm.fromEquirectangular(studio()).texture;
  scene.environment = envDay; scene.environmentIntensity = 1;
  // three lights, like a film set: a strong warm lamp from the side, a cool one behind that draws the edges, and very little fill
  const key = new THREE.DirectionalLight('#ffdcae', 6), rim = new THREE.DirectionalLight('#a9ccff', 3.2); key.position.set(-48, 62, 72); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 5; key.shadow.normalBias = .035; key.shadow.bias = -.0002;
  Object.assign(key.shadow.camera, { left: -34, right: 34, top: 34, bottom: -34, near: 10, far: 320 }); scene.add(key, key.target, rim, rim.target);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200), new THREE.ShadowMaterial({ opacity: .7, color: '#140d08' })); floor.rotation.x = -PI / 2; floor.receiveShadow = true; scene.add(floor);
  const back = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { dim: { value: new THREE.Vector2(...DIM) }, a: { value: new THREE.Color('#cfc4b6') }, b: { value: new THREE.Color('#85776a') }, res: { value: new THREE.Vector2(1, 1) }, c: { value: new THREE.Vector2(.5, .56) } }, vertexShader: 'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `uniform vec3 a,b;uniform vec2 res,c,dim;float h(vec2 p){return fract(sin(dot(p,vec2(12.9,78.2)))*43758.5);}void main(){vec2 u=gl_FragCoord.xy/res;u-=c;u.x*=res.x/res.y;float d=smoothstep(.05,1.05,length(u*vec2(.85,1.)));gl_FragColor=vec4(mix(a*dim.x,b*dim.y,d)+(h(gl_FragCoord.xy)-.5)/200.,1.);}` }));
  back.renderOrder = -10; back.frustumCulled = false; scene.add(back);
  const comp = new EffectComposer(r, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 0 })), ao = new N8AOPass(scene, cam, 4, 4);
  Object.assign(ao.configuration, { aoRadius: 2.2, distanceFalloff: 1, intensity: 3.2, gammaCorrection: false, halfRes: true, transparencyAware: false, color: new THREE.Color('#1a0d08') }); ao.setQualityMode('Medium'); ao.beautyRenderTarget.samples = 4;
  const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .12, .5, 2);
  const lens = new ShaderPass(LENS); lens.uniforms.near.value = cam.near; lens.uniforms.far.value = cam.far;
  const plain = new RenderPass(scene, cam); plain.enabled = false; comp.addPass(plain); comp.addPass(ao); comp.addPass(lens);
  const hazeQuad = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: HAZE, vertexShader: VS, fragmentShader: HAZE_FS, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false, toneMapped: false }));
  const haze = (into, n) => { if (!key.shadow.map || v.level > 2 || HAZE.amt.value < .004) return; HAZE.D.value = ao.beautyRenderTarget.depthTexture; HAZE.S.value = key.shadow.map.depthTexture; HAZE.SM.value.copy(key.shadow.matrix); HAZE.inv.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); HAZE.eye.value.setFromMatrixPosition(cam.matrixWorld); HAZE.fy.value = floor.position.y; HAZE.paper.value.copy(back.material.uniforms.a.value).multiplyScalar(DIM[0]); HAZE.j.value = n * .618 % 1; HAZE.steps.value = n ? 14 : 12; const c = r.autoClear; r.autoClear = false; r.setRenderTarget(into); hazeQuad.render(r); r.setRenderTarget(null); r.autoClear = c; };
  const hazePass = new Pass(); hazePass.needsSwap = false; hazePass.render = (_, write, read) => haze(read, 0); comp.addPass(hazePass); comp.addPass(bloom); const outPass = new OutputPass(), mark = new ShaderPass(MARK), mask = new THREE.WebGLRenderTarget(4, 4, { samples: 4 }), white = new THREE.MeshBasicMaterial({ color: '#fff', side: THREE.DoubleSide }); mark.enabled = false; comp.addPass(outPass); comp.addPass(mark); const film = new ShaderPass(FILM); film.enabled = false; comp.addPass(film);
  const v = { film, lens, focus: 100, more: 1, blur: true, r, scene, cam, key, floor, back, comp, ao, bloom, envDay, rim, haze: HAZE, dim: back.material.uniforms.dim.value, scale: 1, w: 0, h: 0 };
  v.resize = () => { const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight, pr = Math.min(devicePixelRatio || 1, 2) * v.scale; v.w = w; v.h = h; r.setPixelRatio(pr); r.setSize(w, h, false); comp.setPixelRatio(pr); comp.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); back.material.uniforms.res.value.set(w * pr, h * pr); };
  // The lights hang off the camera's heading, so it feels like turning the object under a fixed lamp, and it is well lit from every side.
  const KEY = new THREE.Vector3(-.74, .62, .36).normalize(), RIM = new THREE.Vector3(.62, .42, -.72).normalize(), UP = new THREE.Vector3(0, 1, 0);
  v.light = (heading, c, radius, K, R) => { back.position.copy(cam.position); const k = Math.max(1, radius / 24) * 103; if (K) HAZE.L.value.copy(K); else HAZE.L.value.copy(KEY).applyAxisAngle(UP, heading); HAZE.c.value.copy(c); HAZE.rad.value = radius; key.position.copy(HAZE.L.value).multiplyScalar(k).add(c); key.target.position.copy(c); (R ? rim.position.copy(R) : rim.position.copy(RIM).applyAxisAngle(UP, heading)).multiplyScalar(k).add(c); rim.target.position.copy(c); key.target.updateMatrixWorld(); rim.target.updateMatrixWorld(); scene.environmentRotation.set(0, heading, 0); };
  // choose what gets the line around it (nothing = no line)
  let marked = []; v.mark = (ms, col) => { for (const m of marked) m.layers.disable(1); marked = ms || []; for (const m of marked) m.layers.enable(1); mark.enabled = marked.length > 0; if (col) mark.uniforms.col.value.set(col).convertLinearToSRGB(); };
  const cut = new THREE.Color(), drawMask = () => { if (!mark.enabled) return; const w = comp.renderTarget1.width, h = comp.renderTarget1.height; if (mask.width !== w || mask.height !== h) mask.setSize(w, h); mark.uniforms.m.value = mask.texture; mark.uniforms.px.value.set(1 / w, 1 / h); mark.uniforms.w.value = Math.max(2, h / 400); const a = r.getClearAlpha(), l = cam.layers.mask; r.getClearColor(cut); scene.overrideMaterial = white; cam.layers.set(1); r.setRenderTarget(mask); r.setClearColor(0, 1); r.clear(); r.render(scene, cam); r.setRenderTarget(null); r.setClearColor(cut, a); cam.layers.mask = l; scene.overrideMaterial = null; };
  // how well some pieces stand out from a backdrop: the share of their edge that nearly has the same colour (0 = all clear, 1 = invisible)
  const TS = 128, tiny = new THREE.WebGLRenderTarget(TS, TS), px = new Uint8Array(TS * TS * 4), lab = (R, G, B) => { const t = x => { x *= .57; return Math.min(1, (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)); }; R = t(R); G = t(G); B = t(B); const f = x => x > .008856 ? Math.cbrt(x) : 7.787 * x + .138, X = f((.4124 * R + .3576 * G + .1805 * B) / .9505), Y = f(.2126 * R + .7152 * G + .0722 * B), Z = f((.0193 * R + .1192 * G + .9505 * B) / 1.089); return [116 * Y - 16, 500 * (X - Y), 200 * (Y - Z)]; };
  v.clash = (ms, drops) => {
    const all = [], a = r.getClearAlpha(), as = cam.aspect; r.getClearColor(cut); scene.traverse(o => { if (o.isMesh) { all.push([o, o.visible]); o.visible = false; } }); for (const m of ms) m.visible = true; r.setRenderTarget(tiny); r.setClearColor(0, 0); r.clear(); r.render(scene, cam); r.readRenderTargetPixels(tiny, 0, 0, TS, TS, px); r.setRenderTarget(null); r.setClearColor(cut, a); for (const [o, s] of all) o.visible = s;
    const n = drops.map(() => 0), B = drops.map(d => { const p = new THREE.Color(d[0]), q = new THREE.Color(d[1]); p.multiplyScalar(DIM[0]).lerp(q.multiplyScalar(DIM[1]), .35).add(q.copy(HAZE.col.value).multiplyScalar(HAZE.amt.value * 1.1)); return lab(p.r, p.g, p.b); }); let e = 0; for (let y = 1; y < TS - 1; y++) for (let x = 1; x < TS - 1; x++) { const i = (y * TS + x) * 4; if (px[i + 3] < 90 || (px[i - 1] > 90 && px[i + 7] > 90 && px[i + 3 - TS * 4] > 90 && px[i + 3 + TS * 4] > 90)) continue; e++; const c = lab(px[i] / 255, px[i + 1] / 255, px[i + 2] / 255); B.forEach((b, j) => { if (Math.hypot(c[0] - b[0], c[1] - b[1], c[2] - b[2]) < 17) n[j]++; }); } return n.map(k => e ? k / e : 1);
  };
  // the backdrop fades from one colour pair to the next
  let want = null; v.drop = (a, b, now) => { want = [new THREE.Color(a), new THREE.Color(b)]; if (now) { back.material.uniforms.a.value.copy(want[0]); back.material.uniforms.b.value.copy(want[1]); want = null; } };
  v.fade = dt => { if (!want) return false; const u = back.material.uniforms, k = Math.min(1, dt * 6); u.a.value.lerp(want[0], k); u.b.value.lerp(want[1], k); if (Math.abs(u.a.value.r - want[0].r) + Math.abs(u.a.value.g - want[0].g) + Math.abs(u.b.value.b - want[1].b) < .004) { u.a.value.copy(want[0]); u.b.value.copy(want[1]); want = null; } return true; };
  // quality: 0 everything (gaming graphics) ... 4 bare but smooth
  v.level = -1; v.every = 1; let tick = 0;
  v.quality = n => {
    n = Math.max(0, Math.min(4, n)); if (n === v.level) return; v.level = n; v.scale = [.74, .7, .64, .56, .5][n];          // while moving; a still picture is always drawn at full sharpness
    v.blur = n < 2; v.every = [1, 1, 2, 3, 5][n]; bloom.enabled = n < 4;
    key.shadow.mapSize.setScalar([2048, 2048, 2048, 1024, 1024][n]); key.shadow.map?.dispose(); key.shadow.map = null; key.shadow.radius = [3, 3, 3, 2, 2][n]; ao.beautyRenderTarget.dispose(); ao.beautyRenderTarget.samples = n < 3 ? 4 : 2;
    ao.setQualityMode(n < 2 ? 'Medium' : 'Low'); ao.configuration.aoSamples = [16, 12, 6, 4, 4][n]; ao.configuration.denoiseIterations = n < 2 ? 2 : 1; v.simple = n > 2; r.shadowMap.needsUpdate = true; if (v.w) v.resize();
  };
  v.aim = () => { const u = lens.uniforms; u.tDepth.value = ao.beautyRenderTarget.depthTexture; u.res.value.set(ao.beautyRenderTarget.width, ao.beautyRenderTarget.height); u.focus.value = v.focus; const H = u.res.value.y; u.maxr.value = H * .02; u.near.value = cam.near; v.iris = Math.min(1, v.focus / 80) * v.more; u.far.value = cam.far; u.k.value = APERTURE * v.iris * .5 * H / (2 * Math.tan(cam.fov * Math.PI / 360) * v.focus); lens.enabled = v.blur && u.k.value * .25 > .35; };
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
        ao.render(r, one, one, 0, false); haze(one, n); add.material.uniforms.t.value = one.texture; const ac = r.autoClear; r.autoClear = false; r.setRenderTarget(sum); add.render(r); r.setRenderTarget(null); r.autoClear = ac; return n;
      },
      develop() { avg.uniforms.k.value = 1 / n; avg.uniforms.t.value = sum.texture; const p = comp.passes; drawMask(); comp.passes = [avg, bloom, outPass, mark, film]; comp.render(); comp.passes = p; },
      clear() { n = 0; r.setRenderTarget(sum); r.clear(); r.setRenderTarget(null); },
      done() { cam.position.copy(keep.pos); key.position.copy(keep.key); key.shadow.radius = keep.rad; ao.configuration.halfRes = keep.half; sum.dispose(); one.dispose(); avg.dispose(); r.setPixelRatio(keep.pr); v.resize(); },
    };
  };
  return v;
}

// The studio: a few big soft lights around the watch, as a picture the metal reflects.
export function studio(bg = [.12, .115, .12], lights = 1) {
  const W = 1024, H = 512, d = new Float32Array(W * H * 4), norm = v => { const l = hypot(...v); return v.map(x => x / l); };
  const box = (dir, up, w, h, soft, col) => { const n = norm(dir), u0 = norm(up), r = norm([u0[1] * n[2] - u0[2] * n[1], u0[2] * n[0] - u0[0] * n[2], u0[0] * n[1] - u0[1] * n[0]]), u = [n[1] * r[2] - n[2] * r[1], n[2] * r[0] - n[0] * r[2], n[0] * r[1] - n[1] * r[0]]; return { n, r, u, w, h, soft, col }; };
  const L = [
    box([-.75, .72, .5], [0, 0, 1], .55, .45, .34, [4.4, 3.8, 3.0]),       // the strong lamp, up and to the left
    box([.75, 1.0, -1], [0, 1, 0], .3, .45, .2, [1.7, 2.1, 2.7]),          // cool strip behind on the right, for the edges. Kept high, or glass mirrors it
    box([-.42, -.34, 1], [0, 1, 0], .2, .3, .5, [2.1, 1.9, 1.65]),         // soft low cards in front: upright flat faces mirror these, which gives steel its sheen
    box([.85, -.3, 1], [.2, 1, 0], .06, .5, .22, [1.3, 1.4, 1.5]),
    box([1.3, .1, .6], [0, 1, 0], .05, .9, .05, [.9, 1.0, 1.1]),          // thin strip on the right, so dark parts keep a shape
    box([.2, -1.2, .6], [0, 0, 1], .6, .2, .1, [.6, .5, .4]),              // low bounce
    box([-.5, .5, 1], [0, 1, 0], .36, .32, .5, [2.3, 2.05, 1.7]),           // soft card in front: gives flat faces a gradient
    box([-.6, .6, -1], [0, 1, 0], .5, .4, .3, [1.0, .92, .8]),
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
