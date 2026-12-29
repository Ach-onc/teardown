"""Uses the page like a person, in hidden Chrome: drag the slider, click a part, click a list name, switch model, orbit. Also measures smoothness."""
import pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; errors = []
def ok(name, good, note=''): print('PASS' if good else 'FAIL', name, note)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'])
    pg = b.new_page(viewport={'width': 1690, 'height': 900}); pg.on('pageerror', lambda e: errors.append(str(e))); pg.goto((R/'dist/index.html').as_uri()); pg.wait_for_function('window.T')
    pg.select_option('#pick', 'iphone-12'); pg.wait_for_function("document.querySelector('h1').textContent == 'iPhone 12'", timeout=20000); ok('switch model', True); ok('author is credited', 'Peter_D' in pg.inner_text('#by') and 'sketchfab.com' in pg.get_attribute('#by', 'href'), pg.inner_text('#by')); pg.wait_for_timeout(600)
    pg.mouse.click(720, 430); pg.wait_for_timeout(150); ok('click a part', pg.is_visible('#card'), pg.inner_text('#card h2'))
    pg.click('#list button >> nth=3'); ok('click a name', pg.inner_text('#list button >> nth=3').startswith(pg.inner_text('#card h2')), pg.inner_text('#card h2'))
    s = pg.locator('#x').bounding_box(); pg.mouse.move(s['x'] + 6, s['y'] + s['height'] / 2); pg.mouse.down(); pg.mouse.move(s['x'] + s['width'] * .8, s['y'] + s['height'] / 2, steps=8); pg.mouse.up(); ok('drag the slider', float(pg.input_value('#x')) > .7, pg.input_value('#x'))
    pg.wait_for_timeout(900); c = pg.evaluate('T.v.cam.position.toArray()'); pg.mouse.move(700, 450); pg.mouse.down(); pg.mouse.move(900, 470, steps=6); pg.mouse.up(); pg.wait_for_timeout(200); ok('turn it round', pg.evaluate('T.v.cam.position.toArray()') != c)
    # click a part twice, look at it alone, leave with Esc
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); q = pg.evaluate("(() => { const c = T.v.r.domElement.getBoundingClientRect(); T.choose('Battery'); T.land(); const s = T.state(); T.v.cam.updateMatrixWorld(); return [c.left + c.width / 2, c.top + c.height / 2, s.sel[0]]; })()"); pg.wait_for_timeout(300)
    pg.mouse.move(q[0], q[1]); pg.mouse.wheel(0, -600); pg.wait_for_timeout(500); z = pg.evaluate('T.state()'); ok('zoom stays on the part', sum((a - b) ** 2 for a, b in zip(z['target'], z['centre'])) < .01 and abs(z['focus'] - z['dist']) < z['dist'] * .2, f"distance {z['dist']:.0f}, focus {z['focus']:.0f}")
    pg.click('#list button.on'); pg.wait_for_timeout(1100); z = pg.evaluate('T.state()'); ok('second click shows it alone', z['alone'] and max(z['box']) > .8 and pg.is_visible('#back') and not pg.is_visible('#bar'), str(z['box'])); pg.keyboard.press('Escape'); pg.wait_for_timeout(900); ok('Esc goes back', not pg.evaluate('T.state().alone') and pg.is_visible('#bar'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); pg.mouse.dblclick(q[0] + 170, q[1] - 40); pg.wait_for_timeout(1100); z = pg.evaluate('T.state()'); ok('double click a part in the picture', z['alone'], str(z['sel'])); pg.is_visible('#back') and pg.click('#back'); pg.wait_for_timeout(900)
    f = pg.evaluate('''() => new Promise(r => { const t = []; let l = performance.now(), i = 0; const go = () => { const n = performance.now(); t.push(n - l); l = n; T.v.cam.position.x += .01; document.querySelector('#x').value = .5 + .4 * Math.sin(i / 20); document.querySelector('#x').dispatchEvent(new Event('input')); i++ < 150 ? requestAnimationFrame(go) : r(t.slice(10).sort((a, b) => a - b)); }; requestAnimationFrame(go); })''')
    ok('smooth while moving', f[len(f)//2] < 25, f'typical {f[len(f)//2]:.0f} ms, worst 5% {f[int(len(f)*.95)]:.0f} ms')
    for k in pg.eval_on_selector_all('#pick option', 'o=>o.map(x=>x.value)'):
        pg.evaluate('k=>T.load(k)', k); pg.wait_for_timeout(300); q = pg.evaluate('T.parts()'); r = pg.evaluate('T.spread(10)'); ok(f'{k} comes apart', len(q) > 5 and max(r) > r[0] * 1.04, f'{len(q)} kinds of part, {sum(x[2] for x in q)} explained, not named: {[x[0] for x in q if not x[2]][:6]}')
    ok('no errors', not errors, str(errors[:3])); b.close()
