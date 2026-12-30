// The little two-line displays found on kits: letters made of 5 x 7 dots. look.lcd = ['first line', 'second line'], look.paper / look.ink = the two colours
import * as THREE from 'three';
const F = '0:3E5149453E 1:00427F4000 2:4261514946 3:2141454B31 4:1814127F10 5:2745454539 6:3C4A494930 7:0171090503 8:3649494936 9:064949291E A:7E1111117E B:7F49494936 C:3E41414122 D:7F4141221C E:7F49494941 F:7F09090901 G:3E4149497A H:7F0808087F I:00417F4100 J:2040413F01 K:7F08142241 L:7F40404040 M:7F020C027F N:7F0408107F O:3E4141413E P:7F09090906 Q:3E4151215E R:7F09192946 S:4649494931 T:01017F0101 U:3F4040403F V:1F2040201F W:3F4038403F X:6314081463 Y:0708700807 Z:6151494543 .:0060600000 -:0808080808 /:2010080402'.split(' ').reduce((o, s) => (o[s[0]] = s.slice(2).match(/../g).map(h => parseInt(h, 16)), o), {});
export function lcd(rows, paper = '#0b3fae', ink = '#eaf4ff') {
  const n = Math.max(...rows.map(r => r.length)), d = 10, W = n * 6 + 7, H = rows.length * 9 + 7, c = document.createElement('canvas'), x = c.getContext('2d'); c.width = W * d; c.height = H * d;
  x.fillStyle = paper; x.fillRect(0, 0, c.width, c.height);
  rows.forEach((r, j) => { for (let i = 0; i < n; i++) { const f = F[r[i]] || [0, 0, 0, 0, 0]; for (let a = 0; a < 5; a++) for (let b = 0; b < 8; b++) { x.fillStyle = f[a] >> b & 1 ? ink : 'rgba(255,255,255,.07)'; x.fillRect((4 + i * 6 + a) * d + 1, (4 + j * 9 + b) * d + 1, d - 1.5, d - 1.5); } } });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; return t;
}
