"""Zoom into every kind of material on every model, all the way to atoms and back out. python tests/atoms.py [model ...]"""
import io, pathlib, re, sys, time
from PIL import Image, ImageChops, ImageFilter, ImageStat
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; bad = 0; errors = []
KINDS = set(re.findall(r"^(?:  |KINDS\.|ALIVE\.)(\w+)(?:: \{ word:| = \{)", (R/'src/grain.js').read_text('utf-8') + (R/'src/alive.js').read_text('utf-8'), re.M))
BEST = "g=>{const o={};for(let y=70;y<700;y+=g)for(let x=40;x<960;x+=g){const q=T.dip(x,y);if(q&&(!o[q[0]]||q[4]>o[q[0]][1]))o[q[0]]=[q[0],q[4],x,y]}return o}"          # the best spot of every material in the picture
def ok(name, good, note=''):
    global bad; bad += not good; print('PASS' if good else 'FAIL', name, note, flush=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 1010, 'height': 760}); pg.on('pageerror', lambda e: errors.append(str(e)[:300])); pg.on('console', lambda m: errors.append(m.text[:300]) if 'Shader Error' in m.text else None); pg.on('console', lambda m: m.type == 'error' and errors.append(m.text[:300]))
    pg.goto((R/'dist/index.html').as_uri(), timeout=60000); pg.wait_for_function("window.T&&document.querySelector('#wait').hidden", timeout=60000)
    def look():                                                        # how much real detail there is. A soft gradient does not count, so the picture minus its blurred self
        im = Image.open(io.BytesIO(pg.screenshot(clip={'x': 330, 'y': 60, 'width': 600, 'height': 420}))).convert('L'); return ImageStat.Stat(ImageChops.difference(im, im.filter(ImageFilter.GaussianBlur(12)))).mean[0]
    def still():                                                       # wait until the camera has stopped, or we aim at one spot and hit another
        old = None
        for _ in range(60):
            pg.wait_for_timeout(60); now = pg.evaluate('()=>T.v.cam.position.toArray().map(x=>+x.toFixed(4)).join()')
            if now == old: return
            old = now
    for k in sys.argv[1:] or pg.evaluate('Object.keys(LIBRARY)'):
        t0 = time.time(); pg.evaluate('k=>T.visit(k)', k); pg.wait_for_timeout(300); used = {k for k in re.findall(r'"kind": "(\w+)"', (R/f'library/{k}.json').read_text('utf-8'))}; ok(f'{k}: every material on its card exists', used <= KINDS, sorted(used - KINDS)); seen = {}
        for x, view in ((0, None), (1, None), (1, [-.6, -.4, .8]), (1, [.7, .3, -.7])):          # which materials can be reached from here, and where is the best spot of each?
            pg.evaluate('x=>T.set(x)', x); view and pg.evaluate('v=>T.look(v,1)', view); still()
            for q in pg.evaluate(BEST, 35).values():
                if q[0] not in seen or q[1] > seen[q[0]][0] * 1.5: seen[q[0]] = (q[1], x, view, q[2], q[3])
        flat = []; stuck = []; wrong = []; end = 0
        for kind, (rho, x, view, sx, sy) in seen.items():
            view or pg.evaluate('k=>T.visit(k)', k); pg.evaluate('x=>T.set(x)', x); view and pg.evaluate('v=>T.look(v,1)', view); still()
            near = pg.evaluate(BEST, 35).get(kind) or pg.evaluate(BEST, 11).get(kind)                         # the camera never stands in exactly the same place twice, so point at it again
            if not near: wrong.append((kind, 'gone', x, view, list(pg.evaluate(BEST, 35)), [round(c) for c in pg.evaluate('T.v.cam.position.toArray()')])); continue
            sx, sy = near[2:]
            if not pg.evaluate('p=>T.sink(...p)', [sx, sy]): wrong.append(kind); continue
            pg.wait_for_function('T.deep()&&T.deep().ready', timeout=30000); d = pg.evaluate('T.deep()'); d['kind'] == kind or wrong.append((kind, d['kind']))
            for nm in (3e4, 1500, 200, 1.8) if pg.evaluate('k=>LIBRARY[k].mm', k) > .01 else (50, 20, 7, 1.8):          # a virus is smaller than the first steps
                pg.evaluate(f'T.fall({nm})'); pg.wait_for_timeout(260); s = look(); s > .5 or (kind, nm) in (('glass', 3e4), ('glass', 1500), ('disk', 3e4)) or (flat.append((kind, nm, round(s, 1))), pg.screenshot(path=str(R/f'shots/flat-{k}-{kind}-{nm:.0f}.jpg'), type='jpeg'))          # an empty picture is .1 to .3. Glass and a disk really are that smooth, and their captions say so
            end = max(end, pg.evaluate('T.deep().nm')); pg.evaluate('T.rise()'); pg.wait_for_timeout(80); pg.evaluate('!T.deep()&&!T.v.film.enabled') or stuck.append(kind)
        ok(f'{k}: down to atoms and back on {len(seen)} materials', not wrong and not stuck and end < 2, f'{sorted(seen)} {wrong} {stuck} {time.time()-t0:.0f} s'); ok(f'{k}: there is something to see at every depth', not flat, flat)
    ok('no errors', not errors, errors[:3]); b.close()
sys.exit(bad > 0)
