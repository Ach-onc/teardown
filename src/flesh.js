// Living surfaces: muscle with its fibres, bone, organs, brain. The model brings a colour for every point (and how much of it is tendon),
// and for muscles where each point lies along and across the muscle, so the fibres follow its real shape. Everything finer is worked out here.
import * as THREE from 'three';
// uK is always 1. The compiler does not know that, so it keeps the loops as loops and is done much sooner.
const NOISE = `uniform int uK;float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec2 vo(vec3 p){vec3 i=floor(p),f=p-i;float a=9.,b=9.;for(int k=0;k<27*uK;k++){vec3 g=vec3(k%3,(k/3)%3,k/9)-1.,o=vec3(h3(i+g),h3(i+g+31.7),h3(i+g+57.3));float d=length(g+o-f);if(d<a){b=a;a=d;}else b=min(b,d);}return vec2(a,b-a);}
vec3 cel(vec2 p){vec2 i=floor(p),f=p-i;float a=9.,b=9.,d=0.;for(int k=0;k<9*uK;k++){vec2 g=vec2(k%3,k/3)-1.;vec3 o=fract((i+g).xyx*vec3(.1031,.1030,.0973));o+=dot(o,o.yzx+33.33);o=fract((o.xxy+o.yzz)*o.zyx);float l=length(g+.1+.8*o.xy-f);if(l<a){b=a;a=l;d=o.z;}else b=min(b,l);}return vec3(a,b-a,d);}          // the same in two directions: distance to the middle, to the edge, and a number for each cell
float see(float size,vec3 q){return smoothstep(1.6,4.,size/max(1e-6,length(fwidth(q))));}          // 0 when a detail of this size is too small to draw
float feel(float size,vec3 q){return smoothstep(4.,14.,size/max(1e-6,length(fwidth(q))));}          // the same for bumps, which need more room or they turn into blocks
float PX;          // how many millimetres one pixel covers here
float vein(vec3 p,float s,float w){          // a winding vessel, the same width all along and with a crisp edge however close you are
  vec3 q=p/s,Q=q,g=vec3(0.);float n=0.,M=0.;          // one loop with one noise in it: 3 to bend, 1 in the middle, 3 around it for the slope, 1 for how thick. Written out, the graphics driver needs four times as long
  for(int k=0;k<8*uK;k++){vec3 e=vec3(k==4,k==5,k==6);float x=n3(k<3?q*1.7+(k==0?0.:k==1?9.:19.):k<7?Q+e*.08:Q*.6+40.);if(k<3)Q+=.35*x*vec3(k==0,k==1,k==2);else if(k==3)n=x-.5;else if(k<7)g+=e*x;else M=x;}
  g=(g-.5-n)/.08;float d=abs(n)/max(length(g),.6),W=w*.75*smoothstep(.3,.6,M),a=max(PX/s,.1*W+1e-5);return (1.-smoothstep(W-a,W+a,d))*smoothstep(0.,.008,W)*(.6+.4*(1.-min(1.,d*d/(W*W+1e-7))));}
float lobe(vec3 p){float d=vo(p).x;return 1.-min(1.,d*d*1.45);}          // round lumps, close together
float grit(vec3 p,float s){float r=0.;for(int k=0;k<3*uK;k++){float z=s*(k==0?1.:k==1?.38:.15),a=smoothstep(1.6,4.,z/PX);if(a>0.)r+=a*(k==0?1.:k==1?.75:.6)*(n3(p/z+float(k)*5.5)-.5);}return r;}          // finer and finer grain`;
// for each kind: how wet, and code that changes c (colour), h (height in millimetres) and r (roughness). p = place in millimetres, q = place in the muscle, t = tendon
// A muscle is bundles of bundles of threads, all lying along q.z. Cut across, each size is a pattern of cells, so every thread has a crisp edge and its own shade.
// Where it turns into tendon, the threads change one by one, not all together.
const TENDON = new THREE.Color('#cdb99b'), MUSCLE = mix => `vec3 k=vec3(q.xy,0.);float W=q.z*.021;vec2 u=q.xy+(vec2(n3(vec3(q.xy*.05,W)),n3(vec3(q.xy*.05+31.,W)))-.5)*5.;
  float wa=see(3.4,k),wb=see(.95,k),wd=see(.27,k),we=see(.075,k),fa=feel(3.4,k),fb=feel(.95,k),fd=feel(.27,k);
  vec3 A=vec3(.3,.3,.5),B=A,D=A,E=A;if(wa>0.)A=cel(u/3.4);if(wb>0.)B=cel(u/.95+vec2(n3(vec3(u*.5,W*4.)),0.)*.5+7.);if(wd>0.)D=cel(u/.27+n3(vec3(u,W*9.))*.8+23.);if(we>0.)E=cel(u/.075+n3(vec3(u*3.,W*20.))*1.5+51.);
  float ga=1.-smoothstep(.02,.13,A.y),gb=1.-smoothstep(.02,.16,B.y),gd=1.-smoothstep(.02,.2,D.y),l=n3(vec3(A.z*40.,B.z*9.,q.z*.03)),big=n3(p*.022);
  float e=t<=.01?0.:t>=.99?1.:smoothstep(.32,.68,t+(A.z-.5)*.42*wa+(B.z-.5)*.34*wb+(D.z-.5)*.2*wd+(l-.5)*.25);
  e*=1.-.3*(1.-smoothstep(.93,1.,t));          // a very thin sheet lets the red shine through
  vec3 m=c*(.8+.4*big);m*=1.+wa*(A.z-.5)*.5+wb*(B.z-.5)*.42+wd*(D.z-.5)*.3+we*(E.z-.5)*.22;m=mix(m,m*vec3(1.5,2.1,2.)+vec3(.05,.03,.026),wa*smoothstep(.6,.85,l)*.5);
  m=mix(m,m*vec3(1.35,1.9,1.85)+vec3(.075,.05,.042),ga*wa*.55);m*=1.-gb*wb*.34;m*=1.-gd*wd*.3;
  vec3 s=${mix ? `vec3(${TENDON.toArray().map(x => x.toFixed(4))})` : 'c'}*(.88+.22*big);s*=1.+wa*(A.z-.5)*.14+wb*(B.z-.5)*.2+wd*(D.z-.5)*.2+we*(E.z-.5)*.16;s*=1.-gb*wb*.2-gd*wd*.16;
  c=mix(m,s,e);float da=1.-min(1.,A.x*A.x*1.5),db=1.-min(1.,B.x*B.x*1.6),dd=1.-min(1.,D.x*D.x*1.6);h=fa*.5*da*(1.-.6*e)+fb*.19*db*(1.-.4*e)+fd*.05*dd;r=mix(.36,.33,e)+.1*(B.z-.5)*wb;`;
const KIND = {
  muscle: [.62, MUSCLE(true)], tendon: [.7, MUSCLE()], scalp: [.5, MUSCLE()],
  bone: [.18, `float a=n3(p*.05),b=n3(p*.3),e=n3(p*1.3),d=vo(p*.55).x,w=see(1.8,p),x=see(.42,p),y=1.,g=grit(p,.9);if(x>0.)y=vo(p*2.3).x;c*=.86+.26*a;c=mix(c,c*vec3(.78,.62,.42),.55*smoothstep(.5,.85,b)*smoothstep(.35,.75,a));c*=1.+.16*g;c*=1.-w*.45*(1.-smoothstep(.1,.16,d));c*=1.-x*.3*(1.-smoothstep(.1,.17,y));h=.22*b*see(3.3,p)+.1*e*see(.8,p)+.05*g-w*.35*(1.-smoothstep(.07,.19,d))-x*.06*(1.-smoothstep(.07,.2,y));r=.52+.14*b+.1*g;`],
  tooth: [.9, `c*=.94+.1*n3(p*.6);h=.02*n3(p*2.);r=.22;`], gum: [.9, `float g=grit(p,.7);c*=.85+.3*n3(p*.5);c*=1.+.14*g;c=mix(c,vec3(.42,.05,.05),.4*vein(p,2.6,.05)*see(.2,p));h=.12*n3(p*1.6)*see(.6,p)+.03*g;r=.3;`],
  cartilage: [.7, `float g=grit(p,.8);c*=.9+.16*n3(p*.12);c*=1.+.08*g;h=.1*n3(p*.9)*see(1.1,p)+.03*g;r=.34+.06*g;`],
  eye: [1, `vec3 d=normalize(q);float a=acos(clamp(d.z,-1.,1.)),g=atan(d.y,d.x);float vv=vein(p,5.,.06)*smoothstep(.55,1.1,a);c=mix(c,vec3(.5,.05,.03),.55*vv);float i=1.-smoothstep(.475,.5,a),st=n3(vec3(g*22.,a*9.,3.))*.7+n3(vec3(g*60.,a*14.,8.))*.4;vec3 ir=mix(vec3(.045,.12,.16),vec3(.2,.36,.4),st)*(.45+1.1*smoothstep(.5,.4,a));ir=mix(vec3(.22,.12,.04)*(.6+st),ir,smoothstep(.2,.31,a));c=mix(c,ir,i);c*=1.-i*(1.-smoothstep(.17,.19,a));r=.06;h=0.;`],
  nerve: [.6, `float g=grit(p,.8);c*=.88+.24*n3(p*.2);c*=1.+.14*g;c=mix(c,vec3(.45,.09,.06),.6*vein(p,9.,.05));c=mix(c,vec3(.5,.12,.08),.4*vein(p+9.,2.4,.05)*see(.18,p));h=.2*n3(p*.7)*see(1.4,p)+.04*g;r=.36;`],
  brain: [.8, `float g=grit(p,.8),v=vein(p,17.,.05),w=vein(p+30.,6.,.05),x=see(.16,p),y=0.;if(x>0.)y=x*vein(p+60.,2.1,.055);c*=.86+.26*n3(p*.08);c*=1.+.12*g;c=mix(c,vec3(.5,.13,.11),.45*y);c=mix(c,vec3(.45,.09,.08),.65*w*see(.4,p));c=mix(c,vec3(.33,.03,.04),.85*v);h=.55*v+.24*w+.05*y+.12*n3(p*1.1)*see(1.,p)+.03*g;r=.3+.05*g;`],
  cerebellum: [.75, `float g=grit(p,.7),l=sin(p.y*2.4+2.6*n3(p*.07)+1.2*n3(p*.3)),w=see(2.6,p);l=w*(1.-pow(1.-abs(l),2.)*2.);c*=1.+.2*l;c*=.9+.2*n3(p*.1);c*=1.+.14*g;c=mix(c,vec3(.45,.09,.08),.55*vein(p,6.,.045)*see(.4,p));h=.32*l+.04*g;r=.34;`],
  deepbrain: [.7, `float g=grit(p,.9);c*=.86+.28*n3(p*.15);c*=1.+.16*g;c=mix(c,vec3(.45,.09,.08),.5*vein(p,5.,.045)*see(.35,p));h=.2*n3(p*.6)*see(1.6,p)+.05*g;r=.36;`],
  heart: [.85, `vec3 u=vec3(p.xy*mat2(.8,-.6,.6,.8),p.z);float a=n3(u*vec3(.09,.5,.4)),b=n3(u*vec3(.3,2.1,1.7)+5.),d=n3(u*vec3(.8,7.,5.5)+9.),wb=see(.5,p),wd=see(.15,p),G=grit(p,1.2),f=n3(p*.04)+.22*n3(p*.15)-.75,g=0.,wm=see(1.1,p);c*=.75+.6*a;c*=1.+wb*.5*(b-.5)+wd*.4*(d-.5);float L=0.,M=0.;if(f>-.12){L=lobe(p*.34);g=smoothstep(0.,.07,f+.12*(L-.5));if(wm>0.)M=lobe(p*.95)*wm;}c=mix(c,vec3(.62,.38,.12)*(.7+.3*n3(p*.5)+.22*L+.16*M+.1*G),g*.9);float v=vein(p,12.,.05),w=vein(p+17.,4.,.05)*see(.25,p);c=mix(c,vec3(.3,.02,.03),.7*v);c=mix(c,vec3(.4,.04,.04),.5*w);h=(.6*a*see(2.,p)+wb*.12*b+wd*.03*d)*(1.-g)+g*(.75*L+.26*M+.03*G)+.3*v+.08*w;r=.3;`],
  artery: [.85, `float g=grit(p*vec3(1.,.35,1.),.6);c*=.85+.3*n3(p*.25);c*=1.+.2*g;c=mix(c,c*vec3(.6,.35,.4),.45*vein(p,2.8,.045)*see(.2,p));h=.05*n3(p*1.4)*see(.7,p)+.03*g;r=.28+.05*g;`],
  lung: [.8, `vec2 v=vo(p*.085+.3*vec3(n3(p*.16),n3(p*.16+5.),n3(p*.16+9.)));vec2 u=vo(p*.5);float e=1.-smoothstep(.01,.07,v.y),a=n3(p*.05),w=see(2.,p);c*=.8+.38*a;c=mix(c,c*vec3(.55,.42,.5),smoothstep(.55,.8,n3(p*.02+4.))*.45);c=mix(c,c*vec3(.4,.3,.38),e*(.35+.4*n3(p*.11)));c*=1.+w*.14*(smoothstep(0.,.3,u.y)-.6);float g=grit(p,.7);c*=1.+.16*g;h=-.12*e+feel(2.,p)*.1*smoothstep(0.,.4,u.y)+.35*n3(p*.07)+.03*g;r=.27;`],
  fat: [.7, `float g=grit(p,.7),L=lobe(p*.3),M=see(1.1,p);if(M>0.)M*=lobe(p*.95);c*=.72+.3*n3(p*.2)+.24*L+.16*M;c*=1.+.1*g;c=mix(c,vec3(.5,.08,.05),.6*vein(p,7.,.04)*see(.4,p));h=.8*L*see(3.,p)+.26*M+.03*g;r=.34;`],
  gut: [.95, `float g=grit(p,.8),v=vein(p,14.,.055),w=vein(p+20.,5.,.055)*see(.35,p),x=see(.14,p),y=0.;if(x>0.)y=x*vein(p+50.,1.8,.06);c*=.86+.28*n3(p*.09);c*=1.+.1*g;c=mix(c,vec3(.55,.13,.1),.4*y);c=mix(c,vec3(.5,.1,.08),.6*w);c=mix(c,vec3(.42,.04,.05),.8*v);h=.42*v+.16*w+.04*y+.25*n3(p*.5)*see(2.,p)+.03*g;r=.26+.05*g;`],
  liver: [.95, `float g=grit(p,.5),w=feel(1.2,p),L=.5;if(w>0.)L=lobe(p*.72);c*=.82+.36*n3(p*.035);c*=1.+see(1.2,p)*.22*(L-.5)+.16*g;h=.06*L*w+.35*n3(p*.12)+.02*g;r=.24+.06*g;`],
  gall: [.95, `c*=.75+.5*n3(p*.1);h=.2*n3(p*.5);r=.2;`], pancreas: [.8, `float g=grit(p,.7),L=lobe(p*.24),M=see(1.4,p);if(M>0.)M*=lobe(p*.75);c*=.66+.3*L+.2*M+.14*n3(p*.4);c*=1.+.12*g;c=mix(c,vec3(.5,.08,.05),.6*vein(p,8.,.04)*see(.4,p));h=1.2*L+.3*M+.03*g;r=.32;`],
  kidney: [.95, `float g=grit(p,.6);c*=.82+.34*n3(p*.06);c*=1.+.16*g;c=mix(c,vec3(.3,.02,.03),.5*vein(p,8.,.05));c=mix(c,vec3(.34,.03,.04),.4*vein(p+9.,2.6,.05)*see(.18,p));h=.2*n3(p*.4)+.03*g;r=.24+.05*g;`] };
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
KIND.stomach = KIND.colon = KIND.gut; KIND.spleen = KIND.kidney; KIND.vein = KIND.artery;
export function flesh(old, look) {
  const [wet, code] = KIND[look.as], m = new THREE.MeshPhysicalMaterial({ name: old.name, color: look.color || '#fff', vertexColors: true, metalness: 0, roughness: .4, clearcoat: wet, clearcoatRoughness: .2, specularIntensity: .8, sheen: old.map ? .5 : .22, sheenRoughness: .55, sheenColor: new THREE.Color('#d9766a'), side: THREE.DoubleSide }), mm = look.mm ?? 1000;
  if (/bone|tooth|cartilage|eye|protein|dna|lipid|leaf|stamen/.test(look.as)) m.sheen = 0;
  if (old.map) { m.map = old.map; m.vertexColors = false; m.sheenColor.set(look.as === 'leaf' ? '#a8c878' : '#ffb27a'); }
  m.onBeforeCompile = s => { s.uniforms.uMm = { value: mm }; s.uniforms.uK = { value: 1 };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 _fibre;varying vec3 vP,vQ;uniform float uMm;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=position*uMm;vQ=_fibre;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vP,vQ;\n${NOISE}\nvoid live(vec3 p,vec3 q,float t,inout vec3 c,out float h,out float r){h=0.;PX=max(1e-6,length(fwidth(p)));${code}}`)
      .replace('#include <color_fragment>', `vec3 lc=diffuseColor.rgb${old.map ? '' : '*vColor.rgb'};float lh,lr;live(vP,vQ,${old.map ? '0.' : 'vColor.a'},lc,lh,lr);diffuseColor.rgb=max(lc,0.);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(lr,.05,1.);')
      .replace('#include <normal_fragment_maps>', `{vec3 a=dFdx(vViewPosition),b=dFdy(vViewPosition);float u=length(dFdx(vP))/max(1e-9,length(a));vec3 A=cross(b,normal),B=cross(normal,a);float D=dot(a,A);vec3 g=sign(D)*(dFdx(lh)*A+dFdy(lh)*B)/max(abs(D),1e-12)/u;g*=min(1.,1.1/max(1e-6,length(g)));normal=normalize(normal+g*${(look.bump ?? 1).toFixed(2)});}`); };
  m.customProgramCacheKey = () => `flesh${look.bump ?? 1}${code}`; return m;
}
