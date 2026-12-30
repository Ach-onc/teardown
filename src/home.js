// The home page: the opening that comes apart while you scroll, and the wall of tiles.
// Everything here is a finished photo from posters.py, so this page needs no 3D and keeps the laptop cool.
import WORD from './word.json';
const $ = s => document.querySelector(s), calm = matchMedia('(prefers-reduced-motion:reduce)').matches, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = x => x * x * (3 - 2 * x);
const KINDS = [['', 'All'], ['computers', 'Computers'], ['parts', 'Parts'], ['robots', 'Robots'], ['gadgets', 'Gadgets'], ['history', 'History'], ['life', 'Living things']];
const FRAMES = 24, W = 960, H = 640, OPENING = 48;

// Films are lists of small pictures inside a script file (posters.py makes them). They are unpacked in the background, so nothing stutters.
const waiting = {}, films = {}; window.FILM = (name, list) => waiting[name]?.(list.map(s => { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return new Blob([a], { type: 'image/webp' }); }));
const loadFilm = (file, ...names) => films[file] ??= Promise.all([...names.map(n => new Promise(ok => { waiting[n] = ok; })), new Promise((ok, no) => { const s = document.createElement('script'); s.src = `pics/${file}.js`; s.onload = () => { s.remove(); ok(); }; s.onerror = no; document.head.append(s); })]);

export function makeHome(models) {
  const names = Object.keys(models), wall = $('#wall'), kinds = $('#kinds'), tiles = {}; let kind = '', drawn = 0;

  // ---- the opening ----
  const c = $('#opening'), x = c.getContext('2d', { alpha: false }), first = ['back', 'front'].map(s => Object.assign(new Image(), { src: `pics/${s}.webp`, onload() { this.ok = true; seen = -1; turn(); } })), ready = new Map(); let film, last = 0, at = 0, seen = -1, busy = false, size = 1;
  // keep the pictures around the one on show unpacked, a few behind and more ahead
  function unpack(i) {
    const way = i >= last ? 1 : -1; last = i; if (!film) return; const want = []; for (let j = 0; j <= 7; j++) { want.push(i + j * way); if (j && j < 4) want.push(i - j * way); }
    for (const [j, p] of ready) if (!want.includes(j)) { ready.delete(j); p.pics?.forEach(b => b.close()); p.gone = true; }
    for (const j of want) if (j >= 0 && j < OPENING && !ready.has(j)) { const p = {}; ready.set(j, p); Promise.all(film.slice(0, 2).map(f => createImageBitmap(f[j]))).then(b => { if (p.gone) return b.forEach(x => x.close()); p.pics = b; if (Math.abs(j - at * (OPENING - 1)) < 4) { seen = -1; turn(); } }); }
  }
  // the word, blended between narrow (0) and wide (1)
  function word(w) {
    const n = WORD.x.length - 1, i = Math.min(n - 1, Math.floor(w * n)), f = w * n - i, mix = q => q[i].map((a, j) => a + (q[i + 1][j] - a) * f), at = mix(WORD.x), p = new Path2D(), tall = c.width < c.height; if (tall) size = c.width * .92 / at.at(-1); const X = (c.width - at.at(-1) * size) / 2, Y = tall ? c.height * .045 + size * .73 : c.height * .5 + size * .38;          // on a phone it stands above the robot and always fills the width
    WORD.letters.forEach((l, k) => { const v = mix(l.at), o = X + at[k] * size, u = j => o + v[j] * size, d = j => Y - v[j + 1] * size; let j = 0; for (const s of l.ops) { if (s === 'Z') p.closePath(); else if (s === 'Q') { p.quadraticCurveTo(u(j), d(j), u(j + 2), d(j + 2)); j += 4; } else { p[s === 'M' ? 'moveTo' : 'lineTo'](u(j), d(j)); j += 2; } } });
    x.fillStyle = '#fbeedd'; x.fill(p); c.dataset.word = [X, X + at.at(-1) * size].map(q => Math.round(q / c.width * c.clientWidth)).join(' ');
  }
  function fitWord() {          // as wide as the window once it is fully stretched
    const r = c.parentElement.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2, 2560 / r.width); if (!r.width) return; c.width = r.width * k; c.height = r.height * k; size = Math.min(c.width * .965 / WORD.x.at(-1).at(-1), c.height * .5); seen = -1; turn();
  }
  function draw() {
    const i = Math.round(at * (OPENING - 1)); unpack(i); if (at !== seen) {
      const j = [...ready.keys()].filter(j => ready.get(j).pics).sort((a, b) => Math.abs(a - i) - Math.abs(b - i))[0], pics = j == null ? first.every(p => p.ok) && !film && first : ready.get(j).pics;          // not unpacked yet: the nearest one that is
      if (pics) { const k = Math.max(c.width / 1920, c.height / 1080), put = p => x.drawImage(p, (c.width - 1920 * k) / 2, (c.height - 1080 * k) / 2, 1920 * k, 1080 * k); put(pics[0]); word(ease(at)); put(pics[1]); if (j === i) seen = at; } }
    const a = 1 - clamp(at * 5), b = clamp(at * 6 - 5); $('#lead').style.opacity = $('#hint').style.opacity = a; $('#end').style.opacity = b; $('#end').style.visibility = b > .02 ? 'visible' : 'hidden';
  }
  const goal = () => calm ? 0 : clamp(scrollY / ($('#hero').offsetHeight - innerHeight) * 1.16 - .02);
  function turn() { if (busy) return; busy = true; const go = () => { const g = goal(); at += (g - at) * .16; if (Math.abs(g - at) < .0008) at = g; draw(); if (at !== g && !document.body.classList.contains('device')) requestAnimationFrame(go); else busy = false; }; requestAnimationFrame(go); }
  addEventListener('scroll', () => { if (scrollY < $('#hero').offsetHeight || at < 1) turn(); }, { passive: true });
  if (!calm) loadFilm('hero', 'back', 'front').then(f => { film = f; seen = -1; turn(); }, () => {});

  // ---- the wall ----
  // Every tile is 3:2. These rows always fill the window exactly, however many devices there are.
  const ROWS = { a: [[0, 0, 2], [2, 0, 1], [2, 1, 1]], b: [[0, 0, 1], [1, 0, 1], [2, 0, 1]], c: [0, 1, 2, 3].map(i => [i * .75, 0, .75]), d: [[1, 0, 2], [0, 0, 1], [0, 1, 1]], e: [[0, 0, 1.5], [1.5, 0, 1.5]], one: [[0, 0, 3]], two: [[0, 0, 1.5], [1.5, 0, 1.5]] };
  function plan(n, w) {
    if (w < 620) return Array(n).fill('one'); if (w < 1000) { const r = []; while (n > 0) { if (n === 1 || (r.length % 3 === 0 && n !== 2)) { r.push('one'); n--; } else { r.push('two'); n -= 2; } } return r; }
    const r = [], beat = ['a', 'c', 'd', 'b']; while (n > 0) { let k = beat[r.length % 4], s = ROWS[k].length; if (n - s === 1 || n < s) k = n === 5 ? 'b' : { 1: 'one', 2: 'e', 3: r.length ? 'b' : 'a', 4: 'c' }[n] || (s === 4 ? 'b' : 'c'); r.push(k); n -= ROWS[k].length; } return r;
  }
  const lab = models => Object.fromEntries(names.map(k => { const c = models[k].back[0], [r, g, b] = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255); return [k, [r - g, (r + g) / 2 - b, (r + g + b) / 3]]; })), hue = lab(models), apart = (a, b) => Math.hypot(hue[a][0] - hue[b][0], hue[a][1] - hue[b][1], (hue[a][2] - hue[b][2]) * .5);
  function layout(w) {
    let left = names.filter(k => !kind || models[k].group === kind), y = 0; const out = [], u = w / 3;
    for (const row of plan(left.length, w)) { const s = ROWS[row]; for (const [x, dy, k] of s) {
      const X = Math.round(x * u), Y = Math.round(y + dy * u / 1.5), b = { x: X, y: Y, w: Math.round((x + k) * u) - X, h: Math.round(y + (dy + k) * u / 1.5) - Y }, near = out.filter(o => o.x < b.x + b.w + 3 && o.x + o.w > b.x - 3 && o.y < b.y + b.h + 3 && o.y + o.h > b.y - 3);
      // the best devices first, but never two of the same colour side by side
      const stars = left.filter(q => models[q].star), pool = k === 2 && stars.length ? stars.slice(0, 2) : (stars.length < left.length ? left.filter(q => !models[q].star) : left).slice(0, 8), pick = pool.map((q, i) => [q, Math.min(.55, ...near.map(o => apart(q, o.k))) - i * .035]).sort((a, b) => b[1] - a[1])[0][0]; left = left.filter(q => q !== pick); out.push({ ...b, k: pick, big: k });
    } y += Math.max(...s.map(([, dy, k]) => dy + k)) * u / 1.5; } wall.style.height = Math.round(y) + 'px'; return out;
  }
  function tile(k) {
    const a = document.createElement('a'), m = models[k]; a.className = 'tile'; a.href = '#' + k; a.dataset.k = k; a.style.setProperty('--b', m.back[1]); a.innerHTML = '<img loading="lazy" decoding="async" alt=""><b></b><i></i>'; a.querySelector('img').src = `pics/${k}.webp`; a.querySelector('b').textContent = m.title; a.title = m.summary; scrub(a, k); return a;
  }
  // moving the mouse across a tile takes the device apart: left is whole, right is in pieces
  function scrub(a, k) {
    let want = 0, now = 0, on = false, pics, c, last = -1, round = 0;
    const load = async () => { const mine = ++round, list = pics = []; let film; try { [film] = await loadFilm(k, k); } catch { return; } for (let i = 0; i < FRAMES; i += 4) { const b = await Promise.all(film.slice(i, i + 4).map(f => createImageBitmap(f))); if (mine !== round) return b.forEach(x => x.close()); b.forEach((x, j) => { list[i + j] = x; }); } };
    const run = () => {
      now += (want - now) * .17; if (Math.abs(want - now) < .002) now = want; const i = Math.min(Math.round(now * (FRAMES - 1)), pics.length - 1);
      if (i > 0 && i !== last) { if (!c) { c = document.createElement('canvas'); c.width = W; c.height = H; a.querySelector('img').after(c); } last = i; c.getContext('2d').drawImage(pics[i], 0, 0, W, H); } if (c) c.style.visibility = i > 0 ? 'visible' : 'hidden';
      a.style.setProperty('--open', now.toFixed(3)); if (now !== want || (want && pics.length < FRAMES)) return requestAnimationFrame(run); on = false; if (!want) { round++; pics.forEach(b => b.close()); pics = c = c?.remove(); last = -1; }          // back together: hand the memory back
    };
    const go = x => { want = x; if (x && !pics) load(); if (pics && !on) { on = true; requestAnimationFrame(run); } };
    a.addEventListener('pointermove', e => { if (e.pointerType === 'touch' || (!e.movementX && !e.movementY)) return; const r = a.getBoundingClientRect(); go(clamp((e.clientX - r.left) / r.width * 1.16 - .1)); }); a.addEventListener('pointerleave', () => go(0)); a.addEventListener('focus', () => { if (a.matches(':focus-visible')) go(.7); }); a.addEventListener('blur', () => go(0));
  }
  function paint(move) {
    const w = wall.clientWidth; if (!w) return; const was = new Map([...wall.children].map(a => [a.dataset.k, a.getBoundingClientRect()])), top = wall.getBoundingClientRect(), now = layout(w); drawn = w;
    wall.replaceChildren(...now.map(o => { const a = tiles[o.k] ??= tile(o.k); Object.assign(a.style, { left: o.x + 'px', top: o.y + 'px', width: o.w + 'px', height: o.h + 'px' }); a.style.setProperty('--pad', Math.round(Math.max(16, o.w * .034)) + 'px'); a.style.setProperty('--name', Math.round(Math.max(21, Math.min(58, o.w * .052))) + 'px'); return a; }));
    if (move && !calm) for (const o of now) { const a = tiles[o.k], r = was.get(o.k), t = { duration: 620, easing: 'cubic-bezier(.22,.8,.2,1)' }; if (r) a.animate([{ transformOrigin: '0 0', transform: `translate(${r.left - top.left - o.x}px,${r.top - top.top - o.y}px) scale(${r.width / o.w})` }, { transformOrigin: '0 0', transform: 'none' }], t); else a.animate([{ opacity: 0, transform: 'scale(.94)' }, { opacity: 1, transform: 'none' }], { ...t, duration: 420, delay: 140, fill: 'backwards' }); }
  }
  for (const [k, n] of KINDS) { const b = document.createElement('button'); b.textContent = n; b.ariaPressed = String(k === kind); b.onclick = () => { if (k === kind) return; kind = k; for (const q of kinds.children) q.ariaPressed = String(q === b); const y = wall.offsetTop - kinds.offsetHeight; if (scrollY > y) scrollTo(0, y); paint(true); }; kinds.append(b); }
  new ResizeObserver(() => { if (wall.clientWidth && wall.clientWidth !== drawn) paint(); }).observe(wall); addEventListener('resize', fitWord); paint(); fitWord();
  return { tile: k => tiles[k]?.isConnected ? tiles[k] : null, show() { fitWord(); turn(); } };
}
