# Zoom into the iPhone's materials with a real scroll wheel, down to atoms and back out.
#   python tests/deep.py [in | use]
import sys, pathlib, io, time
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; what = sys.argv[1] if len(sys.argv) > 1 else 'all'; bad = []
def ok(n, c, d=''): print('PASS' if c else 'FAIL', n, d); c or bad.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 1600, 'height': 900}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text[:300]))
    pg.goto((R / 'dist/index.html').as_uri(), timeout=60000); ready = "window.T&&document.querySelector('#wait').hidden"; pg.wait_for_function(ready); pg.evaluate("T.load('iphone-12')"); pg.wait_for_function(ready + "&&document.querySelector('#pick').value=='iphone-12'", timeout=60000); pg.wait_for_timeout(500)
    deep = lambda: pg.evaluate('T.deep()'); state = lambda: pg.evaluate('T.state()'); shot = lambda: Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=85))).convert('RGB').crop((0, 0, 1310, 900))
    def scroll(dy, n=1, gap=40):
        for _ in range(n): pg.mouse.wheel(0, dy); pg.wait_for_timeout(gap)
    def calm(): pg.wait_for_function("T.deep()?Math.abs(T.deep().s-T.deep().to)<.001:T.calm()", timeout=9000)
    def enter(x, y, most=60):
        pg.mouse.move(x, y); pg.mouse.move(x + 3, y); pg.mouse.move(x, y)
        for i in range(most):
            scroll(-120, 1, 60)
            if deep(): return i
        return None
    def home(): pg.keyboard.press('Escape'); pg.wait_for_function('!T.deep()', timeout=15000); pg.evaluate("T.set(0)"); pg.wait_for_timeout(200)
    if what in ('all', 'in'):
        whole = pg.evaluate("T.look('left')") or state(); pg.wait_for_timeout(300); X, Y = 700, 380; film = []; pg.mouse.move(X, Y); pg.mouse.move(X + 3, Y); pg.mouse.move(X, Y); under = pg.evaluate(f'T.under({X},{Y})'); n = 0; seam = None
        while not deep() and n < 60: scroll(-120, 1, 90); n += 1; film.append((shot(), 'phone'))
        d = deep(); ok('scrolling on takes you into the surface', d is not None, f'after {n} clicks of the wheel, {d and d["kind"]}')
        for i in range(60):
            d = deep(); film.append((shot(), f'{d["nm"]:.3g} nm')); n += 1; scroll(-120, 1, 90)
            if d['s'] > d['end'] - .02: break
        calm(); film.append((shot(), 'end')); d = deep(); ok('it ends at atoms', d['nm'] < 1.9, f'{d["nm"]:.2f} nm across, {n} clicks in total'); ok('the picture shows what the caption says', pg.inner_text('#say h2') in ('Atoms', 'Molecules', 'Chains', 'One sheet', 'A net'), pg.inner_text('#say h2') + ' / ' + pg.inner_text('#size span'))
        S = Image.new('RGB', (437 * 6, 300 * -(-len(film) // 6)))
        for i, (im, t) in enumerate(film): S.paste(im.resize((437, 300)), (437 * (i % 6), 300 * (i // 6)))
        S.save(R / 'shots/deep-in.jpg', quality=85)
        t = pg.evaluate("""async()=>{const o=[];for(const u of [6,5,4,3,2,1,.3]){T.go(u);let a=performance.now();const end=a+900;await new Promise(r=>{const f=t=>{o.push(t-a);a=t;t<end?requestAnimationFrame(f):r()};requestAnimationFrame(f)})}o.sort((x,y)=>x-y);return [o[o.length>>1],o[o.length*.99|0]]}"""); ok('smooth on the way out', t[1] < 40, f'usual gap {t[0]:.0f} ms, worst 1% {t[1]:.0f} ms')
        scroll(120, 40, 25); pg.wait_for_function('!T.deep()', timeout=9000); scroll(120, 30, 30); calm(); w = state(); ok('scrolling out ends on the whole phone', w['dist'] > whole['dist'] * .9 and max(w['box']) < 1.05, f"{w['dist']:.0f} vs {whole['dist']:.0f}")
        ok('the phone is back to normal', pg.evaluate("Math.abs(T.v.floor.scale.x-1)<1e-6&&T.v.cam.far===1200&&T.v.ao.configuration.aoRadius===2.2&&!T.v.film.enabled&&!document.body.classList.contains('micro')"))
    if what in ('all', 'use'):
        pg.evaluate("T.set(0)"); pg.evaluate("T.look('left')"); pg.wait_for_timeout(200); ok('gets in', enter(630, 520) is not None); pg.evaluate('T.go(2.4)'); calm(); a = deep()
        p0 = pg.evaluate('T.grain.P.toArray()'); q = pg.evaluate('T.screen(T.grain.P.toArray())'); ok('the spot glides to the middle', abs(q[0] - 655) < 30 and abs(q[1] - 450) < 30, [round(x) for x in q])
        pg.mouse.move(900, 300); pg.mouse.move(905, 300); before = shot(); scroll(-60); pg.wait_for_timeout(60); q = pg.evaluate('T.screen(T.grain.P.toArray())'); ok('moving the mouse aims at a new spot', abs(q[0] - 905) < 60 and abs(q[1] - 300) < 60, [round(x) for x in q]); calm()
        for dx, dy in ((-500, 0), (900, 0), (0, 380), (0, -700)):
            pg.mouse.move(655, 450); pg.mouse.down(); pg.mouse.move(655 + dx, 450 + dy, steps=12); pg.mouse.up(); pg.wait_for_timeout(500)
        tilt = pg.evaluate('T.v.cam.position.clone().sub(T.grain.P).normalize().dot(T.grain.n)'); ok('turning never goes under the surface', tilt > .5, f'{tilt:.2f}'); q = pg.evaluate('T.screen(T.grain.P.toArray())'); ok('and the spot stays in the picture', 0 < q[0] < 1310 and 0 < q[1] < 900, [round(x) for x in q])
        pg.set_viewport_size({'width': 1300, 'height': 800}); pg.wait_for_timeout(500); ok('resizing the window keeps the zoom', deep() is not None); pg.set_viewport_size({'width': 1600, 'height': 900}); pg.wait_for_timeout(300); pg.mouse.click(655, 450); pg.wait_for_timeout(200); ok('a click does not pick a part in there', state()['sel'] is None)
        home(); n = pg.evaluate('T.parts().length'); ok('Escape goes back to the phone', n > 10 and deep() is None)
        # a part on its own
        pg.evaluate("T.choose('Battery')"); pg.wait_for_timeout(900); pg.evaluate("T.choose('Battery')"); pg.wait_for_timeout(1300); i = enter(655, 450); d = deep(); ok('works on a part on its own', d is not None, d and d['kind'])
        if d: pg.evaluate('T.go(4)'); calm(); home() if deep() else None; ok('and comes back to that part', state()['alone'] is not None)
        pg.evaluate("T.back()"); pg.wait_for_timeout(900); pg.evaluate("T.set(1)"); pg.evaluate("T.look('left')"); pg.wait_for_timeout(300)
        # another model while zoomed in
        enter(300, 320); ok('gets in when taken apart', deep() is not None); pg.evaluate("T.load('swiss-army-knife')"); pg.wait_for_function(ready + "&&document.querySelector('#pick').value=='swiss-army-knife'", timeout=60000); pg.wait_for_timeout(400); ok('changing the model gets out cleanly', deep() is None and max(state()['box']) < 1.05)
        pg.evaluate("T.load('iphone-12')"); pg.wait_for_function(ready + "&&document.querySelector('#pick').value=='iphone-12'", timeout=60000); pg.evaluate('T.set(1)'); pg.wait_for_timeout(300)
        # scrolling into the processor leads to the dive
        pg.evaluate("T.look('left')"); pg.wait_for_timeout(200); pg.evaluate("()=>{const v=T.v,c=[11.92,24.498,37.39]}"); s = pg.evaluate("(()=>{T.look([1,.05,.01]);return 0})()"); found = None
        for view in ('right', 'left', 'front', 'back'):
            pg.evaluate(f"T.look('{view}')"); pg.wait_for_timeout(150); q = pg.evaluate('T.screen([11.92,24.498,37.39])'); u = pg.evaluate(f'T.under({q[0]},{q[1]})')
            if u and 'oard' in u[1] and sum((a - c) ** 2 for a, c in zip(u[0], (11.92, 24.498, 37.39))) < 4: found = (view, q); break
        if found:
            pg.mouse.move(*found[1]); pg.mouse.move(found[1][0] + 3, found[1][1]); pg.mouse.move(*found[1])
            for i in range(50):
                scroll(-120, 1, 60)
                if pg.evaluate('T.dive.on') or not pg.evaluate("document.querySelector('#wait').hidden"): break
            pg.wait_for_function('T.dive.on', timeout=30000); ok('scrolling into the processor starts the chip dive', True, found[0]); pg.wait_for_timeout(3500); ok('and waits for you to scroll', .5 < pg.evaluate('T.dive.u') < 1.6, round(pg.evaluate('T.dive.u'), 2)); pg.keyboard.press('Escape')
        else: print('NOTE the processor is not visible from any straight view')
    ok('no errors on the page', not errs, errs[:3]); b.close()
print('ALL PASS' if not bad else f'FAILED: {bad}'); sys.exit(bool(bad))
