"""Uses the page like a person, in hidden Chrome: drag the slider, click a part, click a list name, switch model, orbit. Also measures smoothness."""
import pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; errors = []
def ok(name, good, note=''): print('PASS' if good else 'FAIL', name, note)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'])
    pg = b.new_page(viewport={'width': 1400, 'height': 900}); pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: errors.append(m.text[:300]) if 'Shader Error' in m.text else None); pg.goto((R/'dist/index.html').as_uri()); pg.wait_for_function("window.T && document.querySelector('#wait').hidden"); opened = "document.querySelector('#wait').hidden && T.slug() == '%s' && T.parts().length && !T.state().flying"
    pg.evaluate("document.querySelector('#wall').scrollIntoView()"); pg.click('.tile[data-k=data-centre-server]'); pg.wait_for_function(opened % 'data-centre-server', timeout=20000); f = pg.evaluate('T.state().box'); ok('clicking a tile opens it in full view', .55 < max(f) < .95, str([round(x, 2) for x in f]))
    pg.click('#home'); pg.wait_for_timeout(700); pg.click('.tile[data-k=iphone-12]'); pg.wait_for_function(opened % 'iphone-12', timeout=20000); ok('switch model', pg.inner_text('#what h1') == 'iPhone 12'); ok('author is credited', 'Peter_D' in pg.inner_text('#by') and 'sketchfab.com' in pg.get_attribute('#by', 'href'), pg.inner_text('#by')); pg.wait_for_timeout(600)
    pg.mouse.click(720, 430); pg.wait_for_timeout(150); ok('click a part', pg.is_visible('#card'), pg.inner_text('#card h2'))
    pg.click('#names'); pg.wait_for_timeout(600); pg.click('#list button >> nth=3'); ok('click a name', pg.inner_text('#list button >> nth=3').startswith(pg.inner_text('#card h2')), pg.inner_text('#card h2')); pg.click('#names'); pg.wait_for_timeout(600)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); s = pg.locator('#x').bounding_box(); pg.mouse.move(s['x'] + 8, s['y'] + s['height'] / 2); pg.mouse.down(); pg.mouse.move(s['x'] + s['width'] * .6, s['y'] + s['height'] / 2, steps=8); pg.mouse.up(); pg.wait_for_timeout(900); a = pg.evaluate('T.open()'); ok('the bar takes it apart', .55 < a[0] < .65, str(a))
    d = pg.evaluate('T.state().dist'); pg.mouse.move(620, 420)
    for _ in range(6): pg.mouse.wheel(0, -100); pg.wait_for_timeout(25)
    pg.wait_for_timeout(700); e = pg.evaluate('T.state().dist'); ok('scroll zooms in', e < d * .6, f'{d:.0f} -> {e:.0f}'); ok('scroll leaves the bar alone', pg.evaluate('T.open()') == a)
    for _ in range(6): pg.mouse.wheel(0, 100); pg.wait_for_timeout(25)
    pg.wait_for_timeout(700); e = pg.evaluate('T.state().dist'); ok('scroll zooms back out', abs(e - d) < d * .03, f'{e:.0f}')
    for _ in range(12): pg.mouse.wheel(0, 100); pg.wait_for_timeout(15)
    pg.wait_for_timeout(700); e = pg.evaluate('T.state().dist'); ok('cannot get lost zooming out', d < e <= 341, f'{e:.0f}')
    pg.evaluate('T.zoom(0)')
    pg.wait_for_timeout(900); c = pg.evaluate('T.v.cam.position.toArray()'); pg.mouse.move(700, 450); pg.mouse.down(); pg.mouse.move(900, 470, steps=6); pg.mouse.up(); pg.wait_for_timeout(200); ok('turn it round', pg.evaluate('T.v.cam.position.toArray()') != c)
    # click a part twice, look at it alone, leave with Esc
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); q = pg.evaluate("(() => { const c = T.v.r.domElement.getBoundingClientRect(); T.choose('Battery'); T.land(); const s = T.state(); T.v.cam.updateMatrixWorld(); return [c.left + c.width / 2, c.top + c.height / 2, s.sel[0]]; })()"); pg.wait_for_timeout(300)
    pg.evaluate('T.zoom(.8)'); pg.wait_for_timeout(500); z = pg.evaluate('T.state()'); ok('zoom stays on the part', sum((a - b) ** 2 for a, b in zip(z['target'], z['centre'])) < .01 and abs(z['focus'] - z['dist']) < z['dist'] * .2, f"distance {z['dist']:.0f}, focus {z['focus']:.0f}")
    pg.click('#names'); pg.wait_for_timeout(600); pg.click('#list button.on'); pg.click('#names'); pg.wait_for_timeout(1100); z = pg.evaluate('T.state()'); ok('second click shows it alone', z['alone'] and max(z['box']) > .8 and pg.is_visible('#back') and not pg.is_visible('#bar'), str(z['box'])); pg.mouse.move(620, 420); pg.mouse.wheel(0, -300); pg.wait_for_timeout(600); ok('scroll zooms a part on its own', pg.evaluate('T.state().dist') < z['dist'] * .85); pg.keyboard.press('Escape'); pg.wait_for_timeout(900); ok('Esc goes back', not pg.evaluate('T.state().alone') and not pg.is_visible('#back'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); pg.mouse.dblclick(q[0] + 170, q[1] - 40); pg.wait_for_timeout(1100); z = pg.evaluate('T.state()'); ok('double click a part in the picture', z['alone'], str(z['sel'])); pg.is_visible('#back') and pg.click('#back'); pg.wait_for_timeout(900)
    f = pg.evaluate('''() => new Promise(r => { const t = []; let l = performance.now(), i = 0; const go = () => { const n = performance.now(); t.push(n - l); l = n; T.v.cam.position.x += .01; document.querySelector('#x').value = .5 + .4 * Math.sin(i / 20); document.querySelector('#x').dispatchEvent(new Event('input')); i++ < 150 ? requestAnimationFrame(go) : r(t.slice(10).sort((a, b) => a - b)); }; requestAnimationFrame(go); })''')
    ok('smooth while moving', f[len(f)//2] < 25, f'typical {f[len(f)//2]:.0f} ms, worst 5% {f[int(len(f)*.95)]:.0f} ms')
    for k in pg.evaluate('Object.keys(LIBRARY)'):
        pg.evaluate('k=>T.visit(k)', k); pg.wait_for_timeout(300); f = pg.evaluate('T.state().box'); ok(f'{k} opens in full view', .55 < max(f) < .95, str([round(x, 2) for x in f])); q = pg.evaluate('T.parts()'); r = pg.evaluate('T.spread(10)'); ok(f'{k} comes apart', len(q) >= 5 and max(r) > r[0] * 1.04, f'{len(q)} kinds of part, {sum(x[2] for x in q)} explained, not named: {[x[0] for x in q if not x[2]][:6]}')
    ok('no errors', not errors, str(errors[:3])); b.close()
