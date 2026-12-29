"""Uses the page like a person, in hidden Chrome: drag the slider, click a part, click a list name, switch model, orbit. Also measures smoothness."""
import pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; errors = []
def ok(name, good, note=''): print('PASS' if good else 'FAIL', name, note)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'])
    pg = b.new_page(viewport={'width': 1690, 'height': 900}); pg.on('pageerror', lambda e: errors.append(str(e))); pg.goto((R/'dist/index.html').as_uri()); pg.wait_for_function('window.T')
    pg.select_option('#pick', 'xbox-controller'); ok('switch model', 'Xbox' in pg.inner_text('h1')); pg.wait_for_timeout(600)
    pg.mouse.click(720, 430); pg.wait_for_timeout(150); ok('click a part', pg.is_visible('#card'), pg.inner_text('#card h2') + ' | ' + pg.inner_text('#card a'))
    pg.click('#list button >> nth=3'); ok('click a name', pg.inner_text('#card h2') == pg.inner_text('#list button >> nth=3'), pg.inner_text('#card h2'))
    s = pg.locator('#x').bounding_box(); pg.mouse.move(s['x'] + 6, s['y'] + s['height'] / 2); pg.mouse.down(); pg.mouse.move(s['x'] + s['width'] * .8, s['y'] + s['height'] / 2, steps=8); pg.mouse.up(); ok('drag the slider', float(pg.input_value('#x')) > .7, pg.input_value('#x'))
    pg.wait_for_timeout(900); c = pg.evaluate('T.v.cam.position.toArray()'); pg.mouse.move(700, 450); pg.mouse.down(); pg.mouse.move(900, 470, steps=6); pg.mouse.up(); pg.wait_for_timeout(200); ok('turn it round', pg.evaluate('T.v.cam.position.toArray()') != c)
    f = pg.evaluate('''() => new Promise(r => { const t = []; let l = performance.now(), i = 0; const go = () => { const n = performance.now(); t.push(n - l); l = n; T.v.cam.position.x += .01; document.querySelector('#x').value = .5 + .4 * Math.sin(i / 20); document.querySelector('#x').dispatchEvent(new Event('input')); i++ < 150 ? requestAnimationFrame(go) : r(t.slice(10).sort((a, b) => a - b)); }; requestAnimationFrame(go); })''')
    ok('smooth while moving', f[len(f)//2] < 25, f'typical {f[len(f)//2]:.0f} ms, worst 5% {f[int(len(f)*.95)]:.0f} ms')
    ok('no errors', not errors, str(errors[:3])); b.close()
