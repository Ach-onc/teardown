// Better surfaces for models that came with plain colours. The fine texture is worked out on the part itself, so no pictures are needed.
import * as THREE from 'three';
import { flesh } from './flesh.js';
const NOISE = `varying vec3 vMm;uniform mat3 normalMatrix;uniform vec3 uAx;uniform float uK;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float bumpAt(vec3 p){
#if KIND==1
 float d=dot(p,uAx)*6.2+.25*n3(p*.7);return pow(abs(sin(3.14159*d)),.6)*.5+.08*n3(p*9.);
#elif KIND==2
 return .7*n3(p*4.)+.5*n3(p*9.);
#else
 return n3(p*1.1)*1.6+.5*n3(p*3.);
#endif
}`;
// kind 1 = the layer lines of a 3D print, 2 = fine metal or plastic grain, 3 = soft wrinkles; amp = how deep; wear = how uneven the shine is
function detail(m, kind, amp, wear, k, axis) {
  m.onBeforeCompile = s => { s.uniforms.uAx = { value: axis }; s.uniforms.uK = { value: k };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMm;uniform float uK;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMm=position*uK;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n#define KIND ${kind}\n${NOISE}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor*(1.+${wear.toFixed(2)}*(n3(vMm*.35)+.6*n3(vMm*1.3+4.)-.8)),.04,1.);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n{float w=length(fwidth(vMm)),fade=1.-smoothstep(${kind === 3 ? '.3,1.2' : '.05,.16'},w);if(fade>0.){float e=max(.012,w*.6),b=bumpAt(vMm);vec3 g=vec3(bumpAt(vMm+vec3(e,0,0))-b,bumpAt(vMm+vec3(0,e,0))-b,bumpAt(vMm+vec3(0,0,e))-b)/e;g=normalize(normalMatrix*vec3(1.,0.,0.))*g.x+normalize(normalMatrix*vec3(0.,1.,0.))*g.y+normalize(normalMatrix*vec3(0.,0.,1.))*g.z;normal=normalize(normal-${amp.toFixed(3)}*fade*(g-dot(g,normal)*normal));}}`); };
  m.customProgramCacheKey = () => `f${kind}_${amp}_${wear}`; return m;
}
const KINDS = {
  gloss: [{ metalness: .25, roughness: .3, clearcoat: 1, clearcoatRoughness: .12, specularIntensity: 1 }, 1, .035, .6],
  print: [{ metalness: 0, roughness: .36, clearcoat: .45, clearcoatRoughness: .3, specularIntensity: 1 }, 1, .055, .5], steel: [{ metalness: 1, roughness: .24, clearcoat: 0 }, 2, .006, .7], rubber: [{ metalness: 0, roughness: .5, clearcoat: .12, clearcoatRoughness: .5, sheen: .5, sheenRoughness: .5, sheenColor: new THREE.Color('#9ad4e0') }, 3, .05, .4],
  lacquer: [{ metalness: 0, roughness: .42, clearcoat: .6, clearcoatRoughness: .035 }, 2, 0, .25], plastic: [{ metalness: 0, roughness: .34, clearcoat: .25, clearcoatRoughness: .25 }, 2, .008, .5], chrome: [{ metalness: 1, roughness: .1 }, 2, .002, .6], satin: [{ metalness: 0, roughness: .4, clearcoat: .5, clearcoatRoughness: .28 }, 2, .004, .4] };
export function finish(old, look, k, axis, long, wide) {
  if (look.finish === 'flesh') return flesh(old, look);
  if (look.finish === 'wood') return wood(old, look, k, long, wide);
  if (look.finish === 'own') { const m = old.clone(); if (look.color) m.color.set(look.color); if (look.plain) m.map = m.normalMap = m.metalnessMap = m.roughnessMap = m.aoMap = null; for (const p of ['roughness', 'metalness', 'opacity', 'envMapIntensity']) if (look[p] != null) m[p] = look[p]; if (look.glow) { m.emissive.set(look.glow); m.emissiveIntensity = look.power ?? 1; } return m; }          // the model's own surface with a few values changed
  if (look.finish === 'glass') return new THREE.MeshPhysicalMaterial({ name: old.name, color: look.color || '#0a0d12', metalness: 0, roughness: look.roughness ?? .02, transparent: true, opacity: look.opacity ?? .4, depthWrite: false, specularIntensity: 1, ior: 1.7, iridescence: look.coat ?? .9, iridescenceIOR: 1.6, iridescenceThicknessMinimum: 220, iridescenceThicknessMaximum: 220, envMapIntensity: 1.6 });
  const [o, kind, amp, wear] = KINDS[look.finish], m = new THREE.MeshPhysicalMaterial({ ...o, name: old.name, color: look.color ? new THREE.Color(look.color) : old.color.clone(), map: look.plain ? null : old.map || null, normalMap: look.plain ? null : old.normalMap || null, side: old.side }); for (const p of ['roughness', 'metalness', 'clearcoat']) if (look[p] != null) m[p] = look[p]; return detail(m, kind, look.bump ?? amp, look.wear ?? wear, k * (look.fine ?? 1), axis);
}
// polished wood: growth rings cut lengthwise, fine fibres, and planks of a given width (look.plank, 0 = one solid piece); look.grain = how close the rings are
function wood(old, look, k, long, wide) {
  const m = new THREE.MeshPhysicalMaterial({ name: old.name, color: look.color || '#6b3a1c', metalness: 0, roughness: look.roughness ?? .38, clearcoat: look.clearcoat ?? .7, clearcoatRoughness: .16, side: old.side });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, { uAx: { value: long }, uBx: { value: wide }, uK: { value: k }, uW: { value: new THREE.Vector2(look.plank ?? 0, look.grain ?? 1) } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMm;uniform float uK;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMm=position*uK;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n#define KIND 2\n${NOISE}\nuniform vec3 uBx;uniform vec2 uW;`).replace('#include <color_fragment>', `#include <color_fragment>
      {vec3 p=vMm,up=cross(uAx,uBx);float W=uW.x>0.?uW.x:11.,l=dot(p,uAx),b=dot(p,uBx),id=uW.x>0.?floor(b/W):0.,h=dot(p,up),k1=fract(sin(id*12.99+1.)*437.5),k2=fract(sin(id*78.2+2.)*437.5),fw=length(fwidth(p));l+=id*17.3+k1*9.;vec3 q=vec3(b,h,0.)*uW.y;
        vec2 z=vec2(uW.x>0.?(fract(b/W)-.35-.3*k1)*W:b-W*.2,h+W*(.12+.3*k2)+l*(.05+.06*k1)*(k2>.5?1.:-1.)+W*.35*(n3(vec3(l*.11,id*3.1,2.))-.5));      // every plank comes from its own place in the tree
        float r=length(z)*uW.y*(1.1+.25*sin(length(z)*1.7))+.5*n3(vec3(z*.6,l*.08))+.16*n3(vec3(z*2.5,l*.3)),f=fract(r),ring=smoothstep(.1,.8,f)*(1.-smoothstep(.88,1.,f)),far=1.-smoothstep(.25,.9,fw*uW.y*1.3);ring=mix(.4,ring,far);
        float fib=n3(vec3(q.xy*22.,l*.7))*.6+n3(vec3(q.xy*60.,l*1.7))*.4,near=1.-smoothstep(.02,.09,fw*uW.y);diffuseColor.rgb*=pow(mix(vec3(1.2,1.17,1.12),vec3(.6,.54,.5),ring),vec3(1.))*(1.+near*(fib-.5)*.7)*(.78+.44*k2);
        if(uW.x>0.){float e=min(fract(b/uW.x),1.-fract(b/uW.x))*uW.x;diffuseColor.rgb*=1.-.85*(1.-smoothstep(.02,.02+max(.035,fw),e));}}`); };
  m.customProgramCacheKey = () => 'wood'; return m;
}
// the directions a piece is thinnest and longest in, from its points
export function shape(meshes) {
  const S = new Float64Array(6), c = new THREE.Vector3(), v = new THREE.Vector3(), P = []; for (const m of meshes) { const a = m.geometry.attributes.position, st = Math.max(1, a.count / 1500 | 0); for (let i = 0; i < a.count; i += st) P.push(v.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld).clone()); }
  for (const p of P) c.add(p); c.divideScalar(P.length); for (const p of P) { p.sub(c); S[0] += p.x * p.x; S[1] += p.x * p.y; S[2] += p.x * p.z; S[3] += p.y * p.y; S[4] += p.y * p.z; S[5] += p.z * p.z; }
  const mul = (v, M) => v.set(M[0] * v.x + M[1] * v.y + M[2] * v.z, M[1] * v.x + M[3] * v.y + M[4] * v.z, M[2] * v.x + M[4] * v.y + M[5] * v.z), tr = S[0] + S[3] + S[5], inv = [tr - S[0], -S[1], -S[2], tr - S[3], -S[4], tr - S[5]], run = (M, no) => { const x = new THREE.Vector3(.53, .61, .59); for (let i = 0; i < 90; i++) { if (no) x.addScaledVector(no, -x.dot(no)); mul(x, M).normalize(); } return x; };
  const long = run(S), thin = run(inv, long), size = d => Math.sqrt(P.reduce((s, p) => s + p.dot(d) ** 2, 0) / P.length), wide = new THREE.Vector3().crossVectors(long, thin); return { thin, long, flat: size(thin) / (size(wide) || 1) };
}
