"""Every part of every model: click it, click it again, does it fill the screen on its own, and does everything come back afterwards? python tests/parts.py [model ...]"""
import pathlib, sys
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 910, 'height': 700}); errors = []; pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: errors.append(m.text[:300]) if 'Shader Error' in m.text else None); pg.goto((R/'dist/index.html').as_uri()); pg.wait_for_function('window.T', timeout=30000)
    for k in sys.argv[1:] or pg.evaluate('Object.keys(LIBRARY)'):
        r = pg.evaluate("""async k => { await T.visit(k); T.v.r.setAnimationLoop(null); const out = [], size = () => { T.land(); return T.state().box.map(x => +x.toFixed(2)).join(); }; for (const x of [0, 1]) { T.set(x); const home = size(); for (const [n] of T.parts()) { T.choose(n); T.land(); const a = T.state(), off = Math.hypot(...a.target.map((t, i) => t - a.centre[i])); T.choose(n); T.land(); const s = T.state(), bad = T.looks().bad; T.back(); T.land(); T.set(x); out.push([n, x, off, Math.max(...s.box), !!s.alone, size() === home, bad]); document.dispatchEvent(new Event('x')); dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); T.land(); T.set(x); } } return out; }""", k)
        bad = [q for q in r if q[2] > .01 or not .7 < q[3] < 1 or not q[4] or not q[5] or q[6] > .5]; print('FAIL' if bad else 'PASS', k, f'{len(r)} checks', [(q[0], q[1], round(q[2], 2), round(q[3], 2), q[4], q[5], round(q[6], 2)) for q in bad[:8]], 'worst contrast alone', max((round(q[6], 2), q[0]) for q in r))
    print('FAIL' if errors else 'PASS', 'no errors', errors[:3]); b.close()
