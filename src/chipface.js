// The face of the chip as seen in a microscope: blocks, memory banks and rows of logic, drawn in micrometres.
// It is drawn several times, each time a smaller patch around the spot we dive into, so it stays sharp all the way in.
export const DIE = [8200, 10700], SPOT = [1500, 1700];          // chip size, and the spot (from the top left corner)
export const rng = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const BLOCKS = [
  [0, 0, 8200, 380, 'io'], [0, 10320, 8200, 380, 'io'], [0, 380, 520, 9940, 'phy', 'To the memory'], [7680, 380, 520, 9940, 'phy'],
  [520, 380, 3300, 2700, 'big', 'Two fast cores'], [3820, 380, 1700, 2000, 'small', 'Four small cores'], [5520, 380, 2160, 2000, 'logic', 'Screen and video'],
  [3820, 2380, 2300, 2700, 'cache', 'Shared memory'], [6120, 2380, 1560, 2700, 'logic', 'Camera'], [520, 3080, 3300, 3520, 'logic', 'Everything else'],
  [3820, 5080, 3860, 1520, 'logic'], [4820, 6600, 2860, 700, 'logic'], [520, 6600, 4300, 3720, 'gpu', 'Graphics'], [4820, 7300, 2860, 3020, 'npu', 'Neural Engine'],
];
const TONE = { io: [38, 26, 42], phy: [214, 20, 27], big: [25, 40, 37], small: [16, 36, 35], cache: [198, 27, 31], logic: [258, 13, 30], gpu: [334, 20, 32], npu: [170, 19, 29], sram: [203, 22, 33] };
export function patch(size, cx, cy, px = 2048) {
  const c = new OffscreenCanvas(px, px), g = c.getContext('2d'), u = size / px, X = cx - size / 2, Y = cy - size / 2;
  const box = (x, y, w, h, col) => { const a = Math.max(-1, (x - X) / u), b = Math.max(-1, (y - Y) / u), e = Math.min(px + 1, (x + w - X) / u), f = Math.min(px + 1, (y + h - Y) / u); if (e <= a || f <= b) return; g.fillStyle = col; g.fillRect(a, b, e - a, f - b); };
  const out = (x, y, w, h) => x > X + size || y > Y + size || x + w < X || y + h < Y, hsl = (t, r, k = 1, a = 1) => `hsla(${t[0] + (r() - .5) * 16 * k},${t[1] + (r() - .5) * 12 * k}%,${t[2] + (r() - .5) * 10 * k}%,${a})`;
  // memory: tidy banks, each with a dark spine, then rows, then the lines the bits hang on
  function sram(x, y, w, h, seed, t = TONE.sram) {
    if (out(x, y, w, h)) return; const r = rng(seed); box(x, y, w, h, hsl([t[0], t[1] * .6, 15], r, .3)); if (Math.min(w, h) / u < 5) return box(x, y, w, h, hsl(t, r, .4));
    const nx = Math.max(1, Math.round(w / 74)), ny = Math.max(1, Math.round(h / 120)), bw = w / nx, bh = h / ny;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const a = x + i * bw + bw * .04, b = y + j * bh + bh * .03, W = bw * .92, H = bh * .94, q = rng(seed + i * 131 + j * 7919 + 1); const col = hsl(t, q, .35); if (out(a, b, W, H)) continue; box(a, b, W, H, col); if (bw / u < 7) continue;
      box(a + W * .46, b, W * .08, H, hsl([36, 30, 45], q, .4)); box(a, b + H * .48, W, H * .045, hsl([t[0] + 30, 30, 24], q, .3)); const n = 8;
      for (let k = 0; k < n; k++) for (const s of [0, 1]) { const ax = a + s * W * .54 + W * .02, ay = b + (k + .1) * H / n, aw = W * .42, ah = H / n * .8; if (H / n / u < 4) continue; box(ax, ay, aw, ah, hsl([t[0], t[1], t[2] + 5], q, .25)); if (out(ax, ay, aw, ah)) continue;
        const p = 1.1; if (p / u > 1.6) for (let z = 0; z * p < aw; z++) box(ax + z * p, ay, p * .45, ah, `hsla(${t[0] + 14},26%,${24 + (z % 4 ? 0 : 12)}%,.7)`); const v = .52; if (v / u > 1.8) for (let z = 0; z * v < ah; z++) box(ax, ay + z * v, aw, v * .35, 'hsla(40,50%,62%,.22)'); }
    }
  }
  // logic: no visible order, just patches of slightly different density, then rows of cells
  function logic(x, y, w, h, seed, t, lvl = 0) {
    if (out(x, y, w, h)) return; const r = rng(seed); if (lvl === 0) box(x, y, w, h, hsl([t[0], t[1], t[2] * .55], r, .2)); const m = Math.min(w, h);
    if (m > 150 || (m > 26 && r() < .8)) { if (Math.max(w, h) / u < 5) return box(x, y, w, h, hsl(t, r, .7)); if (lvl > 1 && m > 90 && m < 420 && r() < .2) return sram(x + m * .03, y + m * .03, w - m * .06, h - m * .06, seed + 5); const k = .3 + r() * .4, s = seed * 2 + 1; if (w > h) { logic(x, y, w * k, h, s, t, lvl + 1); logic(x + w * k, y, w * (1 - k), h, s + 77, t, lvl + 1); } else { logic(x, y, w, h * k, s, t, lvl + 1); logic(x, y + h * k, w, h * (1 - k), s + 77, t, lvl + 1); } return; }
    box(x, y, w, h, hsl(t, r, .8)); if (1.6 / u < 1.1) { if (3.2 / u > .5) for (let i = 0; i < m * .7; i++) box(x + r() * w * .9, y + r() * h * .95, w * .1 + r() * 5, 1.6, hsl(t, r, 1.6, .5)); return; }
    for (let b = y; b < y + h; b += 1.6) { let a = x; while (a < x + w) { const l = 1.5 + r() * r() * 12; box(a, b, l * .92, 1.3, hsl(t, r, 1.5, .8)); if (.21 / u > 1.2 && !out(a, b, l, 1.3)) for (let z = 0; z < 6; z++) box(a, b + z * .21, l * .92, .07, 'hsla(40,60%,70%,.25)'); a += l; } }
  }
  const grid = (x, y, w, h, nx, ny, f) => { for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) f(x + i * w / nx, y + j * h / ny, w / nx, h / ny, i, j); };
  const gap = (x, y, w, h, m, f) => f(x + m, y + m, w - 2 * m, h - 2 * m);
  g.fillStyle = '#0c0d12'; g.fillRect(0, 0, px, px);
  BLOCKS.forEach(([x, y, w, h, k], i) => gap(x, y, w, h, 14, (x, y, w, h) => { const t = TONE[k], s = 1000 + i * 97;
    if (k === 'cache') { grid(x, y, w, h, 2, 4, (a, b, W, H, p, q) => gap(a, b, W, H, 16, (a, b, W, H) => sram(a, b, W, H, s + p * 7 + q * 31, t))); }
    else if (k === 'big') { for (const p of [0, 1]) { const cx = x + p * (w * .62); logic(cx, y, w * .38, h * .74, s + p, t); sram(cx + w * .02, y + h * .05, w * .15, h * .16, s + 9 + p); sram(cx + w * .21, y + h * .55, w * .14, h * .15, s + 11 + p); sram(cx + w * .03, y + h * .58, w * .1, h * .12, s + 13 + p); } sram(x + w * .39, y, w * .22, h, s + 3, TONE.cache); logic(x, y + h * .75, w * .38, h * .25, s + 5, TONE.logic); logic(x + w * .62, y + h * .75, w * .38, h * .25, s + 6, TONE.logic); }
    else if (k === 'small') { grid(x, y, w, h * .7, 2, 2, (a, b, W, H, p, q) => gap(a, b, W, H, 10, (a, b, W, H) => { logic(a, b, W, H, s + p * 3 + q * 5, t); sram(a + W * .1, b + H * .62, W * .5, H * .26, s + 40 + p + q * 2); })); sram(x, y + h * .72, w, h * .28, s + 8, TONE.cache); }
    else if (k === 'gpu') { grid(x, y, w, h, 2, 2, (a, b, W, H, p, q) => gap(a, b, W, H, 26, (a, b, W, H) => { logic(a, b, W, H, s + p + q * 2, t); grid(a + W * .06, b + H * .06, W * .88, H * .88, 4, 4, (a, b, W, H, m, n) => { if (m === 1 || m === 2 ? n % 3 : 1) sram(a + W * .1, b + H * .12, W * .62, H * .5, s + 60 + m + n * 4, [292, 13, 36]); }); })); }
    else if (k === 'npu') grid(x, y, w, h, 4, 4, (a, b, W, H, p, q) => gap(a, b, W, H, 13, (a, b, W, H) => { logic(a, b, W, H, s + p + q * 4, t); sram(a + W * .07, b + H * .08, W * .86, H * .36, s + 80 + p + q * 4, [186, 20, 35]); }));
    else if (k === 'phy') grid(x, y, w, h, 1, 16, (a, b, W, H, p, q) => gap(a, b, W, H, 9, (a, b, W, H) => { logic(a, b, W, H, s + q, t); grid(a + W * .08, b + H * .1, W * .3, H * .8, 2, 10, (a, b, W, H) => box(a, b, W * .8, H * .7, 'hsl(38,34%,50%)')); }));
    else if (k === 'io') grid(x, y, w, h, 34, 1, (a, b, W, H, p) => gap(a, b, W, H, 8, (a, b, W, H) => { logic(a, b, W, H, s + p, t); box(a + W * .2, b + H * .15, W * .6, H * .22, 'hsl(38,38%,52%)'); }));
    else logic(x, y, w, h, s, t); }));
  // the widest wires sit on top of everything; near the spot they line up with the real ones in dive.js
  if (u < 1.4) for (let i = Math.floor((X - SPOT[0]) / 2.8), e = (X + size - SPOT[0]) / 2.8; i < e; i++) box(SPOT[0] + (i + .5) * 2.8 - .7, Y, 1.4, size, `hsla(22,46%,${i % 4 ? 46 : 55}%,${Math.min(.62, .12 / u + .02)})`);
  return c;
}
