// Better surfaces for models that came with plain colours. The fine texture is worked out on the part itself, so no pictures are needed.
import * as THREE from 'three';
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
export function finish(old, look, k, axis) {
  if (look.finish === 'own') { const m = old.clone(); if (look.color) m.color.set(look.color); if (look.plain) m.map = m.normalMap = m.metalnessMap = m.roughnessMap = m.aoMap = null; for (const p of ['roughness', 'metalness', 'opacity', 'envMapIntensity']) if (look[p] != null) m[p] = look[p]; if (look.glow) { m.emissive.set(look.glow); m.emissiveIntensity = look.power ?? 1; } return m; }          // the model's own surface with a few values changed
  if (look.finish === 'glass') return new THREE.MeshPhysicalMaterial({ name: old.name, color: look.color || '#0a0d12', metalness: 0, roughness: look.roughness ?? .02, transparent: true, opacity: look.opacity ?? .4, depthWrite: false, specularIntensity: 1, ior: 1.7, iridescence: look.coat ?? .9, iridescenceIOR: 1.6, iridescenceThicknessMinimum: 220, iridescenceThicknessMaximum: 220, envMapIntensity: 1.6 });
  const [o, kind, amp, wear] = KINDS[look.finish], m = new THREE.MeshPhysicalMaterial({ ...o, name: old.name, color: look.color ? new THREE.Color(look.color) : old.color.clone(), map: look.plain ? null : old.map || null, normalMap: look.plain ? null : old.normalMap || null, side: old.side }); for (const p of ['roughness', 'metalness', 'clearcoat']) if (look[p] != null) m[p] = look[p]; return detail(m, kind, look.bump ?? amp, look.wear ?? wear, k, axis);
}
// the directions a piece is thinnest and longest in, from its points
export function shape(meshes) {
  const S = new Float64Array(6), c = new THREE.Vector3(), v = new THREE.Vector3(), P = []; for (const m of meshes) { const a = m.geometry.attributes.position, st = Math.max(1, a.count / 1500 | 0); for (let i = 0; i < a.count; i += st) P.push(v.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld).clone()); }
  for (const p of P) c.add(p); c.divideScalar(P.length); for (const p of P) { p.sub(c); S[0] += p.x * p.x; S[1] += p.x * p.y; S[2] += p.x * p.z; S[3] += p.y * p.y; S[4] += p.y * p.z; S[5] += p.z * p.z; }
  const mul = (v, M) => v.set(M[0] * v.x + M[1] * v.y + M[2] * v.z, M[1] * v.x + M[3] * v.y + M[4] * v.z, M[2] * v.x + M[4] * v.y + M[5] * v.z), tr = S[0] + S[3] + S[5], inv = [tr - S[0], -S[1], -S[2], tr - S[3], -S[4], tr - S[5]], run = (M, no) => { const x = new THREE.Vector3(.53, .61, .59); for (let i = 0; i < 90; i++) { if (no) x.addScaledVector(no, -x.dot(no)); mul(x, M).normalize(); } return x; };
  const long = run(S), thin = run(inv, long), size = d => Math.sqrt(P.reduce((s, p) => s + p.dot(d) ** 2, 0) / P.length), wide = new THREE.Vector3().crossVectors(long, thin); return { thin, long, flat: size(thin) / (size(wide) || 1) };
}
