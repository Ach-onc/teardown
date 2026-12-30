// Living surfaces: muscle with its fibres, bone, organs, brain. The model brings a colour for every point (and how much of it is tendon),
// and for muscles where each point lies along and across the muscle, so the fibres follow its real shape. Everything finer is worked out here.
import * as THREE from 'three';
// uK is always 1. The compiler does not know that, so it keeps the loops as loops and is done much sooner.
const NOISE = `uniform int uK;float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec2 vo(vec3 p){vec3 i=floor(p),f=p-i;float a=9.,b=9.;for(int k=0;k<27*uK;k++){vec3 g=vec3(k%3,(k/3)%3,k/9)-1.,o=vec3(h3(i+g),h3(i+g+31.7),h3(i+g+57.3));float d=length(g+o-f);if(d<a){b=a;a=d;}else b=min(b,d);}return vec2(a,b-a);}
float see(float size,vec3 q){return smoothstep(1.6,4.,size/max(1e-6,length(fwidth(q))));}          // 0 when a detail of this size is too small to draw
float feel(float size,vec3 q){return smoothstep(4.,14.,size/max(1e-6,length(fwidth(q))));}          // the same for bumps, which need more room or they turn into blocks
float vein(vec3 p,float s,float w){vec3 q=p/s+.35*vec3(n3(p/s*1.7),n3(p/s*1.7+9.),n3(p/s*1.7+19.));return (1.-smoothstep(w*.4,w,abs(n3(q)-.5)))*smoothstep(.35,.6,n3(q*.6+40.));}`;
// for each kind: how wet, and code that changes c (colour), h (height in millimetres) and r (roughness). p = place in millimetres, q = place in the muscle, t = tendon
const MUSCLE = `float a=n3(vec3(q.xy*.3,q.z*.014)),b=n3(vec3(q.xy*.95,q.z*.03)+7.),f=n3(vec3(q.xy*2.9,q.z*.07)+17.),wa=see(3.3,q),wb=see(1.05,q),wf=see(.35,q),s=1.-t;
  c*=1.+s*(wa*(a-.5)*.75+wb*(b-.5)*.7+wf*(f-.5)*.45)+t*(wb*(b-.5)*.28+wf*(f-.5)*.25);c=mix(c,c*vec3(1.35,1.7,1.65)+vec3(.05,.03,.025),s*wa*smoothstep(.62,.8,a)*.55);c*=.9+.25*n3(p*.03);h=wa*a*.55*(.35+.65*s)+wb*b*.3+wf*f*.09;r=mix(.38,.3,t)+.12*(b-.5);`;
const KIND = {
  muscle: [.62, MUSCLE], tendon: [.7, MUSCLE], scalp: [.5, MUSCLE],
  bone: [.18, `float a=n3(p*.05),b=n3(p*.3),e=n3(p*1.3),d=vo(p*.55).x,w=see(1.8,p);c*=.86+.26*a;c=mix(c,c*vec3(.78,.62,.42),.55*smoothstep(.5,.85,b)*smoothstep(.35,.75,a));c*=1.-w*.4*(1.-smoothstep(.08,.2,d));h=.22*b*see(3.3,p)+.1*e*see(.8,p)-w*.35*(1.-smoothstep(.05,.22,d));r=.52+.14*b;`],
  tooth: [.9, `c*=.94+.1*n3(p*.6);h=.02*n3(p*2.);r=.22;`], gum: [.9, `c*=.85+.3*n3(p*.5);h=.12*n3(p*1.6)*see(.6,p);r=.3;`],
  cartilage: [.7, `c*=.9+.16*n3(p*.12);h=.1*n3(p*.9)*see(1.1,p);r=.34;`],
  eye: [1, `vec3 d=normalize(q);float a=acos(clamp(d.z,-1.,1.)),g=atan(d.y,d.x);float vv=vein(p,5.,.06)*smoothstep(.55,1.1,a);c=mix(c,vec3(.5,.05,.03),.55*vv);float i=1.-smoothstep(.475,.5,a),st=n3(vec3(g*22.,a*9.,3.))*.7+n3(vec3(g*60.,a*14.,8.))*.4;vec3 ir=mix(vec3(.045,.12,.16),vec3(.2,.36,.4),st)*(.45+1.1*smoothstep(.5,.4,a));ir=mix(vec3(.22,.12,.04)*(.6+st),ir,smoothstep(.2,.31,a));c=mix(c,ir,i);c*=1.-i*(1.-smoothstep(.17,.19,a));r=.06;h=0.;`],
  nerve: [.6, `c*=.88+.24*n3(p*.2);c=mix(c,vec3(.45,.09,.06),.45*vein(p,9.,.05));h=.2*n3(p*.7)*see(1.4,p);r=.36;`],
  brain: [.8, `c*=.86+.26*n3(p*.08);float v=vein(p,17.,.045),w=vein(p+30.,7.,.05);c=mix(c,vec3(.33,.03,.04),.8*v);c=mix(c,vec3(.45,.09,.08),.5*w*see(1.,p));h=.5*v+.25*w+.12*n3(p*1.1)*see(1.,p);r=.3;`],
  cerebellum: [.75, `float l=sin(p.y*2.4+2.6*n3(p*.07)+1.2*n3(p*.3)),w=see(2.6,p);c*=1.+w*.26*l;c*=.9+.2*n3(p*.1);h=w*.5*l;r=.34;`],
  deepbrain: [.7, `c*=.86+.28*n3(p*.15);h=.2*n3(p*.6)*see(1.6,p);r=.36;`],
  heart: [.85, `float a=n3(vec3(p.xy*mat2(.8,-.6,.6,.8)*vec2(.09,.5),p.z*.4)),g=smoothstep(.52,.68,n3(p*.045)+.22*n3(p*.22)-.05);c*=.75+.6*a;c=mix(c,vec3(.62,.38,.12)*(.8+.4*n3(p*.5)),g*.85);c=mix(c,vec3(.3,.02,.03),.6*vein(p,12.,.05));h=.6*a*see(2.,p)*(1.-g)+g*(1.1*vo(p*.32).y+.5);r=.3;`],
  artery: [.85, `c*=.85+.3*n3(p*.25);h=.1*n3(vec3(p*1.4))*see(.7,p);r=.28;`], vein: [.85, `c*=.85+.3*n3(p*.25);h=.1*n3(vec3(p*1.4))*see(.7,p);r=.3;`],
  lung: [.8, `vec2 v=vo(p*.085+.3*vec3(n3(p*.16),n3(p*.16+5.),n3(p*.16+9.)));vec2 u=vo(p*.5);float e=1.-smoothstep(.01,.07,v.y),a=n3(p*.05),w=see(2.,p);c*=.8+.38*a;c=mix(c,c*vec3(.55,.42,.5),smoothstep(.55,.8,n3(p*.02+4.))*.45);c=mix(c,c*vec3(.4,.3,.38),e*(.35+.4*n3(p*.11)));c*=1.+w*.14*(smoothstep(0.,.3,u.y)-.6);h=-.12*e+feel(2.,p)*.1*smoothstep(0.,.4,u.y)+.35*n3(p*.07);r=.27;`],
  fat: [.7, `vec2 v=vo(p*.3);c*=.8+.35*n3(p*.2)+.15*v.y;h=.9*v.y*see(3.,p);r=.34;`],
  gut: [.95, `float v=vein(p,14.,.05),w=vein(p+20.,5.,.06)*see(.8,p);c*=.86+.28*n3(p*.09);c=mix(c,vec3(.42,.04,.05),.7*v);c=mix(c,vec3(.5,.1,.08),.4*w);h=.4*v+.25*n3(p*.5)*see(2.,p);r=.26;`],
  liver: [.95, `vec2 v=vo(p*.62);c*=.82+.36*n3(p*.035);c*=1.+see(1.6,p)*(.32*smoothstep(0.,.3,v.y)-.2);h=.14*v.y*feel(1.6,p)+.35*n3(p*.12);r=.24;`],
  gall: [.95, `c*=.75+.5*n3(p*.1);h=.2*n3(p*.5);r=.2;`], pancreas: [.8, `vec2 v=vo(p*.24);c*=.72+.6*smoothstep(0.,.35,v.y);h=1.5*smoothstep(0.,.4,v.y);r=.32;`],
  kidney: [.95, `c*=.82+.34*n3(p*.06);c=mix(c,vec3(.3,.02,.03),.35*vein(p,8.,.05));h=.2*n3(p*.4);r=.24;`] };
// molecules: here a millimetre in the code is one ångström, so an atom is about 3 across
KIND.protein = [.35, `float w=feel(3.2,p),a=n3(p*.045),b=n3(p*.12),d=1.;if(w>0.)d=vo(p*.31).x;d=1.-min(1.,d*d*1.5);c*=.86+.2*a+.12*b;c*=1.+w*.55*(d-.5);h=w*1.5*d+1.6*b*feel(9.,p);r=.42;`];
KIND.dna = [.5, `float f=atan(q.y,q.x)+q.z*.18480,g=.5+.5*cos(f),g2=.5+.5*cos(f+2.5),w=see(20.,vec3(q.z,0.,0.)),B=feel(24.,vec3(q.z,0.,0.)),k=max(smoothstep(.45,.9,g),smoothstep(.45,.9,g2));c*=mix(.95,.42+.75*k,w);c=mix(c,c*vec3(1.12,1.25,1.35)+.03,w*k*.5);h=B*3.2*k;r=.36;`];
// the cell's skin: two layers of fat molecules, each a head (8 ångström wide) with two tails. t = 0 on the cut edge, where q = along the edge and across it
KIND.lipid = [.6, `if(t>.5){float w=feel(8.,p),b=n3(p*.006),d=1.;if(w>0.)d=vo(p*.125).x;d=1.-min(1.,d*d*1.4);c*=.82+.3*b+.12*n3(p*.03);c=mix(c,c*vec3(1.05,.85,.6),smoothstep(.55,.8,n3(p*.011+9.))*.35);c*=1.+w*.5*(d-.45);h=w*3.*d+5.*n3(p*.02);r=.36;}
  else{float x=q.x/8.,y=abs(q.y),i=floor(x),f=fract(x)-.5,o=h3(vec3(i,sign(q.y),3.))*3.-1.5,H=length(vec2(f*8.,y-20.5-o)),w=see(8.,vec3(q.x,0.,0.)),s=smoothstep(4.4,3.4,H),tl=smoothstep(1.4,.6,abs(abs(f*8.+sin(q.y*.7+i)*.5)-1.9))*step(y,18.+o);vec3 k=mix(vec3(.12,.09,.04),vec3(.62,.5,.25),tl);k=mix(k,vec3(.72,.55,.3)*1.1,s);c=mix(mix(vec3(.3,.23,.1),c,smoothstep(14.,17.,y)),k,w);h=feel(8.,vec3(q.x,0.,0.))*2.*(s+.4*tl);r=.45;}`];
// plants: the colour comes from the photographs of the real one, only what is too small for them is added
KIND.petal = [.25, `float w=see(.077,p),B=feel(.077,p),a=n3(p*1.6),d=1.;if(w>0.)d=vo(p*13.).x;d=1.-min(1.,d*d*1.6);c*=.93+.14*a;c*=1.+w*.3*(d-.5);h=B*.035*d+.05*n3(p*1.1);r=.5-.1*a;`];
KIND.stamen = [.15, `float w=see(.125,p),d=1.;if(w>0.)d=vo(p*8.).x;d=1.-min(1.,d*d*1.6);c*=1.+w*.45*(d-.5);h=feel(.125,p)*.06*d;r=.6;`];
KIND.leaf = [.3, `float w=see(.09,p),d=1.,a=n3(p*.9);if(w>0.)d=vo(p*11.).x;d=1.-min(1.,d*d*1.6);c*=.9+.2*a;c*=1.+w*.3*(d-.5);h=feel(.09,p)*.03*d+.05*n3(p*1.4);r=.42;`];
KIND.stomach = KIND.colon = KIND.gut; KIND.spleen = KIND.kidney;
export function flesh(old, look) {
  const [wet, code] = KIND[look.as], m = new THREE.MeshPhysicalMaterial({ name: old.name, color: look.color || '#fff', vertexColors: true, metalness: 0, roughness: .4, clearcoat: wet, clearcoatRoughness: .2, specularIntensity: .8, sheen: old.map ? .5 : .22, sheenRoughness: .55, sheenColor: new THREE.Color('#d9766a'), side: THREE.DoubleSide }), mm = look.mm ?? 1000;
  if (/bone|tooth|cartilage|eye|protein|dna|lipid|leaf|stamen/.test(look.as)) m.sheen = 0;
  if (old.map) { m.map = old.map; m.vertexColors = false; m.sheenColor.set(look.as === 'leaf' ? '#a8c878' : '#ffb27a'); }
  m.onBeforeCompile = s => { s.uniforms.uMm = { value: mm }; s.uniforms.uK = { value: 1 };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 _fibre;varying vec3 vP,vQ;uniform float uMm;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=position*uMm;vQ=_fibre;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vP,vQ;\n${NOISE}\nvoid live(vec3 p,vec3 q,float t,inout vec3 c,out float h,out float r){h=0.;${code}}`)
      .replace('#include <color_fragment>', `vec3 lc=diffuseColor.rgb${old.map ? '' : '*vColor.rgb'};float lh,lr;live(vP,vQ,${old.map ? '0.' : 'vColor.a'},lc,lh,lr);diffuseColor.rgb=max(lc,0.);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(lr,.05,1.);')
      .replace('#include <normal_fragment_maps>', `{vec3 a=dFdx(vViewPosition),b=dFdy(vViewPosition);float u=length(dFdx(vP))/max(1e-9,length(a));vec3 A=cross(b,normal),B=cross(normal,a);float D=dot(a,A);vec3 g=sign(D)*(dFdx(lh)*A+dFdy(lh)*B)/max(abs(D),1e-12)/u;g*=min(1.,1.1/max(1e-6,length(g)));normal=normalize(normal+g*${(look.bump ?? 1).toFixed(2)});}`); };
  m.customProgramCacheKey = () => `flesh${look.as}${look.bump ?? 1}`; return m;
}
