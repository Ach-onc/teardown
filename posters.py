"""Photographs every device in the real app for the home page: python posters.py [--all] [names...]
dist/pics/<name>.webp        the whole device
dist/pics/<name>-wide.webp   the same, big and with more room at the sides: fills the window while the model loads
dist/pics/<name>.js          24 small pictures of it coming apart
dist/pics/hero.js            the opening: 48 pictures of the walking robot, once with its background and once cut out
Only what changed is photographed again. The home page shows these, so it needs no 3D and no graphics card."""
import base64, hashlib, json, pathlib, sys, time
from playwright.sync_api import sync_playwright

R = pathlib.Path(__file__).parent
OUT = R / 'dist' / 'pics'
HERO, SHOTS = 'robot-legs', 48
CHROME = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']

TOOLS = r'''
window.P = {
  size(w, h) { const s = document.querySelector('#stage'); s.style.cssText = `position:fixed;left:0;top:0;width:${w}px;height:${h}px`; T.v.resize(); },
  async open(k) {
    await T.load(k); T.now(); T.v.r.setAnimationLoop(null); T.v.cam.view = null; T.v.cam.updateProjectionMatrix(); P.dots = [];
    T.v.scene.traverse(m => { if (!m.isMesh || !m.userData.raw) return; const a = m.geometry.attributes.position, n = Math.min(a.count, 260), o = []; for (let i = 0; i < n; i++) o.push(Math.floor(i * a.count / n)); P.dots.push([m, a, o]); });
    return P.dots.length;
  },
  // the closest place to stand, looking the same way, with every part inside the box (in screen units, -1 to 1)
  fit(t, [x0, x1, y0, y1]) {
    T.set(t); const cam = T.v.cam, V = cam.position.constructor, c = new V(...T.state().target), dir = cam.position.clone().sub(c).normalize(), right = new V(0, 1, 0).cross(dir).normalize(), up = dir.clone().cross(right), ty = Math.tan(cam.fov * Math.PI / 360), tx = ty * cam.aspect, q = [];
    for (const [m, a, o] of P.dots) for (const i of o) { const p = new V().fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld); q.push([p.dot(right), p.dot(up), p.dot(dir)]); }
    let cx = c.dot(right), cy = c.dot(up), cz = c.dot(dir), d = T.state().dist;
    for (let n = 0; n < 30; n++) {
      let a0 = 9, a1 = -9, b0 = 9, b1 = -9; for (const [x, y, z] of q) { const e = d - (z - cz), u = (x - cx) / e / tx, w = (y - cy) / e / ty; a0 = Math.min(a0, u); a1 = Math.max(a1, u); b0 = Math.min(b0, w); b1 = Math.max(b1, w); }
      const k = Math.max((a1 - a0) / (x1 - x0), (b1 - b0) / (y1 - y0)); d *= 1 + (k - 1) * .8; cx += ((a0 + a1) - (x0 + x1)) / 2 * d * tx * .8; cy += ((b0 + b1) - (y0 + y1)) / 2 * d * ty * .8;
    }
    return [cx, cy, Math.log(d)];
  },
  // the same for a whole film, smoothed so the camera never twitches
  film(n, box) { const f = []; for (let i = 0; i < n; i++) f.push(P.fit(i / (n - 1), box)); const w = Math.round(n / 8); P.path = f.map((_, i) => { const s = [0, 0, 0]; let k = 0; for (let j = -w; j <= w; j++) { const g = Math.exp(-3 * j * j / w / w), a = f[Math.min(n - 1, Math.max(0, i + j))]; k += g; for (let c = 0; c < 3; c++) s[c] += a[c] * g; } return s.map(x => x / k); }); },
  stand(i, t) { T.set(t); const cam = T.v.cam, V = cam.position.constructor, c = new V(...T.state().target), dir = cam.position.clone().sub(c).normalize(), right = new V(0, 1, 0).cross(dir).normalize(), up = dir.clone().cross(right), [x, y, d] = P.path[i], q = right.multiplyScalar(x).add(up.multiplyScalar(y)).addScaledVector(dir, c.dot(dir)); T.place(q.clone().addScaledVector(dir, Math.exp(d)).toArray(), q.toArray()); },
  webp: (c, q) => new Promise(r => c.toBlob(b => { const f = new FileReader(); f.onload = () => r(f.result.split(',')[1]); f.readAsDataURL(b); }, 'image/webp', q)),
  sheet(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.imageSmoothingQuality = 'high'; return [c, x]; },
  async tile() {
    const N = 24, W = 960, H = 640, film = []; P.size(W, H); P.film(N, [-.86, .86, -.72, .84]); const [c, x] = P.sheet(W, H);
    for (let i = 0; i < N; i++) { P.stand(i, i / (N - 1)); T.photo(12); x.drawImage(T.v.r.domElement, 0, 0, W, H); film.push(await P.webp(c, .82)); }
    P.size(1620, 1080); P.stand(0, 0); T.photo(40); const [d, y] = P.sheet(1620, 1080); y.drawImage(T.v.r.domElement, 0, 0); const one = await P.webp(d, .88);
    P.size(2720, 1360); P.stand(0, 0); T.photo(40); const [e, z] = P.sheet(2720, 1360); z.drawImage(T.v.r.domElement, 0, 0); return [one, film, await P.webp(e, .86)];
  },
  async hero(from, to, n) {
    const W = 1920, H = 1080; P.size(W, H); P.film(n, [-.9, .9, -.8, .84]); const out = [], [c, x] = P.sheet(W, H), [m, z] = P.sheet(W, H);
    for (let i = from; i < to; i++) {
      P.stand(i, i / (n - 1)); T.photo(20); x.globalCompositeOperation = 'copy'; x.drawImage(T.v.r.domElement, 0, 0); const back = await P.webp(c, .84);
      P.stand(i, i / (n - 1)); T.cutout(2); z.drawImage(T.v.r.domElement, 0, 0, W, H); T.v.resize(); const a = x.getImageData(0, 0, W, H), b = z.getImageData(0, 0, W, H).data; for (let j = 3; j < b.length; j += 4) a.data[j] = b[j - 1]; x.putImageData(a, 0, 0); out.push([back, await P.webp(c, .84)]);
    } return out;
  } };'''


def stamp(k):
    """Changes whenever the device, its card or the studio changes."""
    m = R / 'dist' / 'models' / f'{k}.js'
    h = hashlib.sha1((R / 'library' / f'{k}.json').read_bytes() + str(m.stat().st_mtime_ns).encode())
    for f in ('posters.py', 'src/view.js', 'src/apart.js', 'src/finish.js', 'src/flesh.js', 'src/real.js'):
        h.update((R / f).read_bytes())
    return h.hexdigest()


def main():
    def film(o, **lists):                                                  # pictures in a script file, so the page also works straight from disk
        o.write_text(''.join(f'FILM({json.dumps(k)},{json.dumps(v)});' for k, v in lists.items()), 'ascii')
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or [p.stem for p in sorted((R / 'library').glob('*.json'))] + ['hero']
    OUT.mkdir(parents=True, exist_ok=True)
    marks = OUT / 'made'
    marks.mkdir(exist_ok=True)
    todo = [k for k in names if '--all' in sys.argv or not (marks / k).exists() or (marks / k).read_text() != stamp(HERO if k == 'hero' else k)]
    if not todo:
        return print('all pictures are up to date')
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', headless=True, args=CHROME)
        pg = b.new_page(viewport={'width': 1920, 'height': 1080})
        pg.on('pageerror', lambda e: print('ERROR', str(e)[:300]))
        pg.goto((R / 'dist' / 'index.html').as_uri())
        pg.wait_for_function('window.T')
        pg.evaluate(TOOLS)
        for k in todo:
            t = time.time()
            if k == 'hero':
                back, front = [], []
                pg.evaluate('k => P.open(k)', HERO)
                for s in range(0, SHOTS, 6):
                    for b0, f0 in pg.evaluate('([a, b, n]) => P.hero(a, b, n)', [s, min(SHOTS, s + 6), SHOTS]):
                        back.append(b0)
                        front.append(f0)
                film(OUT / 'hero.js', back=back, front=front)
                for tag, x in (('back', back[0]), ('front', front[0])):      # the first one on its own, to have something at once
                    (OUT / f'{tag}.webp').write_bytes(base64.b64decode(x))
            else:
                pg.evaluate('k => P.open(k)', k)
                whole, apart, wide = pg.evaluate('P.tile()')
                (OUT / f'{k}-wide.webp').write_bytes(base64.b64decode(wide))
                (OUT / f'{k}.webp').write_bytes(base64.b64decode(whole))
                film(OUT / f'{k}.js', **{k: apart})
            (marks / k).write_text(stamp(HERO if k == 'hero' else k))
            print(k, f'{time.time() - t:.1f} s', flush=True)
        b.close()


if __name__ == '__main__':
    main()
