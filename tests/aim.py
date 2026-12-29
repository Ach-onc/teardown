"""The quick way of finding what is under the cursor must give exactly the same answer as checking every triangle. python tests/aim.py [model ...]"""
import pathlib, sys
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 1300, 'height': 760}); pg.goto((R/'dist/index.html').as_uri(), timeout=60000); pg.wait_for_function("window.T&&document.querySelector('#wait').hidden", timeout=60000)
    for k in sys.argv[1:] or pg.eval_on_selector_all('#pick option', 'o=>o.map(x=>x.value)'):
        pg.evaluate('k=>T.load(k)', k)
        for t in (0, 1):
            pg.evaluate('t=>T.set(t)', t); pg.wait_for_timeout(500)
            r = pg.evaluate('''() => { const all = [], big = []; T.v.scene.traverse(m => { if (m.isMesh && Object.hasOwn(m, 'raycast')) big.push([m, m.raycast]); });
                const look = () => { const o = []; let t = performance.now(); for (let y = 90; y < 700; y += 61) for (let x = 60; x < 960; x += 67) { const h = T.under(x, y); o.push(h ? h[0].map(v => +v.toFixed(3)).join() + h[1] : '-'); } return [o, (performance.now() - t) / o.length]; };
                look(); const [a, ta] = look(); big.forEach(([m]) => delete m.raycast); const [b, tb] = look(); big.forEach(([m, f]) => m.raycast = f); return [a.length, a.filter(x => x !== '-').length, a.filter((x, i) => x !== b[i]).length, +ta.toFixed(1), +tb.toFixed(1)]; }''')
            good = r[2] == 0; bad += not good; print('PASS' if good else 'FAIL', k, 'open  ' if t else 'closed', f'{r[0]} spots, {r[1]} on the model, {r[2]} different, {r[3]} ms each instead of {r[4]}', flush=True)
    b.close()
sys.exit(bad > 0)
