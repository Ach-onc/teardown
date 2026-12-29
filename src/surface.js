// What things are made of. The fine texture is worked out in millimetres on the part itself, so any shape gets it without needing a picture wrapped around it.
import * as THREE from 'three';
const NOISE = `varying vec3 vMm;uniform mat3 normalMatrix;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float bumpAt(vec3 p){
#if KIND==1
 return n3(p*5.2)+.6*n3(p*11.);
#elif KIND==2
 return n3(vec3(length(p.xz)*9.,p.y*9.,3.))+.6*n3(vec3(length(p.xz)*23.,p.y*23.,7.));
#else
 float a=n3(p*1.5),b=n3(p*.8+9.);return abs(a-.5)*1.5+abs(b-.5)*1.2+.3*n3(p*5.);
#endif
}`;
function textured(m, kind, amp) {
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMm;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMm=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n#define KIND ${kind}\n${NOISE}`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor*=.88+.26*n3(vMm*.11)*(.6+.8*n3(vMm*.5+4.));')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n{float w=length(fwidth(vMm)),fade=1.-smoothstep(.10,.55,w);if(fade>0.){float e=max(.05,w*.7),b=bumpAt(vMm);vec3 g=vec3(bumpAt(vMm+vec3(e,0,0))-b,bumpAt(vMm+vec3(0,e,0))-b,bumpAt(vMm+vec3(0,0,e))-b)/e;g=normalize(normalMatrix*vec3(1.,0.,0.))*g.x+normalize(normalMatrix*vec3(0.,1.,0.))*g.y+normalize(normalMatrix*vec3(0.,0.,1.))*g.z;normal=normalize(normal-${amp.toFixed(3)}*fade*(g-dot(g,normal)*normal));}}`);
  };
  m.customProgramCacheKey = () => `t${kind}_${amp}`; return m;
}
const P = o => new THREE.MeshPhysicalMaterial(o);
const MAKE = {
  matte_plastic: c => textured(P({ color: c, roughness: .46, specularIntensity: .9 }), 1, .014), gloss_plastic: c => P({ color: c, roughness: .2, clearcoat: 1, clearcoatRoughness: .04 }),
  clear_plastic: c => P({ color: c, roughness: .12, clearcoat: 1, clearcoatRoughness: .03, emissive: c, emissiveIntensity: .06, specularIntensity: 1 }), rubber: c => textured(P({ color: c, roughness: .78, specularIntensity: .6, sheen: .35, sheenRoughness: .6, sheenColor: new THREE.Color('#9a9aa5') }), 1, .025),
  steel: c => P({ color: c, metalness: 1, roughness: .16 }), brushed_steel: c => textured(P({ color: c, metalness: 1, roughness: .3, anisotropy: .5 }), 2, .012), brass: c => textured(P({ color: c, metalness: 1, roughness: .24 }), 2, .008), copper: c => textured(P({ color: c, metalness: 1, roughness: .26 }), 2, .008),
  aluminium: c => textured(P({ color: c, metalness: 1, roughness: .34 }), 1, .02), glass: c => P({ color: '#0b1016', roughness: .02, transparent: true, opacity: .5, clearcoat: 1, clearcoatRoughness: 0, iridescence: .5, iridescenceIOR: 1.6, specularColor: new THREE.Color(c), depthWrite: false }),
  pcb: c => P({ color: c, roughness: .34, clearcoat: .7, clearcoatRoughness: .2 }), gold: c => P({ color: c, metalness: 1, roughness: .16 }), leather: c => textured(P({ color: c, roughness: .58, sheen: .3, sheenRoughness: .5 }), 3, .16),
  battery: c => P({ color: c, roughness: .26, clearcoat: .8, clearcoatRoughness: .1 }), magnet: c => P({ color: c, metalness: .95, roughness: .22 }) };
const METAL = { steel: '#a9acb1', brushed_steel: '#94979c', brass: '#e3b264', copper: '#d98f63', aluminium: '#a8abb0', gold: '#f0c274', magnet: '#a9abb0' };
export function surface(name, color) {
  if (!MAKE[name]) name = 'matte_plastic'; let c = /^#[0-9a-f]{6}$/i.test(color || '') ? color : METAL[name] || '#777777';
  if (METAL[name]) { const a = new THREE.Color(c), l = Math.max(a.r, a.g, a.b), b = new THREE.Color(METAL[name]); if (l < .75) a.lerp(b, .6); c = a; }              // metals named "grey" still have to shine
  else { const a = new THREE.Color(c), l = Math.max(a.r, a.g, a.b); if (l < .022) a.lerp(new THREE.Color('#2b2b2e'), .75); c = a; }                       // real black plastic is dark grey
  const m = MAKE[name](c); m.name = name; return m;
}
