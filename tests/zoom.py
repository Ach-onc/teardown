"""Zooming at the cursor, and fitting everything while it comes apart, with a real mouse in hidden Chrome. python tests/zoom.py [model ...]"""
import math, pathlib, sys, time
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; errors = []
def ok(name, good, note=''): print('PASS' if good else 'FAIL', name, note, flush=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 1690, 'height': 900}); pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: errors.append(m.text[:300]) if 'Shader Error' in m.text else None); pg.on('crash', lambda _: print('FAIL the page crashed', flush=True)); c = b.new_browser_cdp_session(); c.send('Target.setDiscoverTargets', {'discover': True}); c.on('Target.targetCrashed', lambda e: print('crash code', e, flush=True)); pg.set_default_timeout(8000); pg.goto((R/'dist/index.html').as_uri(), timeout=40000); pg.wait_for_function("window.T && document.querySelector('#wait').hidden")
    calm = lambda: (pg.wait_for_timeout(60), pg.wait_for_function('T.calm()', timeout=8000), pg.wait_for_timeout(40))
    def wheel(n):
        for _ in range(abs(n)): pg.mouse.wheel(0, 100 if n > 0 else -100); pg.wait_for_timeout(18)
        calm()
    def turn(dx, dy): pg.mouse.move(700, 60); pg.mouse.down(); pg.mouse.move(700 + dx, 60 + dy, steps=8); pg.mouse.up(); calm()
    def bar(x): s = pg.locator('#x').bounding_box(); at = float(pg.input_value('#x')); y = s['y'] + s['height'] / 2; pg.mouse.move(s['x'] + 8 + at * (s['width'] - 16), y); pg.mouse.down(); pg.mouse.move(s['x'] + 8 + x * (s['width'] - 16), y, steps=10); pg.mouse.up(); calm()
    # places on the screen where a part is, as far from the middle as possible
    spots = lambda: pg.evaluate('''() => { const r = T.v.r.domElement.getBoundingClientRect(), a = []; for (const n of [1, 3]) { if (a.length > 1) break; for (let i = 1; i < 15 * n; i++) for (let j = 1; j < 10 * n; j++) { const x = Math.round(r.left + r.width * i / 15 / n), y = Math.round(r.top + r.height * j / 11.5 / n), h = T.under(x, y); if (h) a.push([x, y, h[0], h[1], Math.hypot(x - r.left - r.width / 2, y - r.top - r.height / 2)]); } } a.sort((p, q) => q[4] - p[4]); return [a[0], a[a.length >> 1]].filter(Boolean); }''')
    for k in sys.argv[1:] or pg.evaluate('Object.keys(LIBRARY)'):
        t0 = time.time(); pg.evaluate('k=>T.visit(k)', k); calm(); off = []; back = []; fit = []; turned = []; zoomed = []
        for x, dx, dy in ((0, 0, 0), (.5, 260, 60), (1, -420, -40)):
            pg.evaluate('x=>T.set(x)', x); turn(dx, dy) if dx else None
            for n in (0, -1):
                q = spots()[n]; d = pg.evaluate('T.state().dist'); w = pg.evaluate('q=>T.under(q[0], q[1])', q); pg.mouse.move(q[0], q[1]); wheel(-6); s = pg.evaluate('p=>T.screen(p)', w[0]) if w else [9999, 0]; off.append(round(math.hypot(s[0] - q[0], s[1] - q[1]), 1)); zoomed.append(round(d / pg.evaluate('T.state().dist'), 1)); wheel(9); back.append(round(pg.evaluate('T.edge()'), 2)); wheel(-1); wheel(1)
        ok(f'{k}: the spot under the cursor stays there', max(off) < 3 and min(zoomed) > 2, f'moved {off} px while zooming {zoomed} times'); ok(f'{k}: zooming out brings everything back', max(back) < 1, str(back))
        pg.mouse.move(700, 60); pg.mouse.down(); pg.mouse.move(820, 80, steps=4); pg.mouse.up(); q = pg.evaluate('''() => { const r = T.v.r.domElement.getBoundingClientRect(); for (const n of [1, 3]) for (let j = 3 * n; j < 9 * n; j++) for (let i = 15 * n - 1; i > 0; i--) { const x = Math.round(r.left + r.width * i / 15 / n), y = Math.round(r.top + r.height * j / 11.5 / n), h = T.under(x, y); if (h) { T.v.r.domElement.dispatchEvent(new WheelEvent('wheel', { deltaY: -100, clientX: x, clientY: y, cancelable: true })); return [x, y, h[0]]; } } }'''); w = [q[2]]; pg.mouse.move(q[0], q[1]); wheel(-5); s = pg.evaluate('p=>T.screen(p)', w[0]) if w else [9999, 0]; e = math.hypot(s[0] - q[0], s[1] - q[1]); ok(f'{k}: scrolling stops a spinning model', e < 3, f'{e:.1f} px'); wheel(8)
        # the bar, starting zoomed in, from different angles
        for i, (x, dx, dy) in enumerate(((.3, 0, 0), (.75, 330, 120), (.35, 300, -90), (.1, 420, 30), (1, 250, 60))):
            turn(dx, dy) if dx else None; q = spots()[0]; pg.mouse.move(q[0], q[1]); wheel(-5); bar(x); fit.append(round(pg.evaluate('T.edge()'), 2))
        ok(f'{k}: taking apart always fits everything', max(fit) < 1 and min(fit) > .5, str(fit))
        for dx, dy in ((300, 0), (300, 150), (300, -260), (300, 0), (300, 160)): turn(dx, dy); turned.append(round(pg.evaluate('T.edge()'), 2))
        ok(f'{k}: turning it keeps everything in the picture', max(turned) < 1, str(turned))
        # click a part, do not move the mouse, zoom: goes for that part. Then the bar: everything fits and the part stays chosen
        pg.evaluate('T.set(1)'); calm(); q = spots()[0]; pg.mouse.click(q[0], q[1]); calm(); z = pg.evaluate('T.state()'); wheel(-3); y = pg.evaluate('T.state()'); ok(f'{k}: after a click, zoom goes for that part', y['sel'] and math.dist(y['target'], y['centre']) < .05 and y['dist'] < z['dist'], str(y['sel']))
        bar(.4); y = pg.evaluate('T.state()'); e = pg.evaluate('T.edge()'); ok(f'{k}: the bar with a part chosen fits everything too', e < 1 and y['sel'] is not None, f'{e:.2f} {y["sel"]}')
        pg.click('#names'); pg.wait_for_timeout(500); pg.click('#list button.on'); pg.click('#names'); pg.wait_for_timeout(500); calm(); q = spots()[0]; pg.mouse.move(q[0], q[1]); wheel(-4); s = pg.evaluate('p=>T.screen(p)', q[2]); e = math.hypot(s[0] - q[0], s[1] - q[1]); wheel(8); ok(f'{k}: cursor zoom on a part on its own', e < 3 and pg.evaluate('T.edge()') < 1, f'{e:.1f} px'); pg.keyboard.press('Escape'); calm(); pg.keyboard.press('Escape'); calm()
        # nothing may jump: the biggest change of distance between two frames while the bar moves with the view zoomed in
        q = spots()[0]; pg.mouse.move(q[0], q[1]); wheel(-6); pg.evaluate("() => { window.J = []; let l = T.state().dist; const f = () => { const d = T.state().dist; J.push(Math.max(d / l, l / d)); l = d; window.J.length < 400 && requestAnimationFrame(f); }; f(); }"); bar(.9); j = pg.evaluate('Math.max(...J)'); ok(f'{k}: the camera glides, no jumps', j < 1.25, f'biggest step {(j - 1) * 100:.0f}%, {time.time() - t0:.0f} s')
        # from the whole view, quickly all the way open and shut again: parts may not leave the picture on the way
        pg.evaluate('T.set(0)'); calm(); pg.evaluate("() => { window.E = []; const f = () => { E.push(T.edge()); window.E.length < 900 && requestAnimationFrame(f); }; f(); }"); bar(1); bar(0); e = pg.evaluate('Math.max(...E)'); ok(f'{k}: everything stays in the picture while it moves', e < 1, f'{e:.2f}')
        t = pg.evaluate("() => new Promise(r => { const x = document.querySelector('#x'), t = performance.now(); x.value = 1; x.dispatchEvent(new Event('input')); const f = () => T.open()[0] > .97 ? r(performance.now() - t) : requestAnimationFrame(f); f(); })"); ok(f'{k}: comes apart quickly', t < 1800, f'{t / 1000:.1f} s'); calm()
    ok('no errors', not errors, str(errors[:3])); b.close()
