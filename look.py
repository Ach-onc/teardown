"""Finished photos of one model. python look.py <slug> [closed half open near:<part>:<zoom>:x,y,z ...]  ->  shots/look-<slug>-<n>.png"""
import pathlib, sys, time
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent
slug, views = sys.argv[1], sys.argv[2:] or ['closed', 'half', 'open']
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'])
    pg = b.new_page(viewport={'width': 1690, 'height': 900}); pg.on('pageerror', lambda e: print('PAGEERROR', e)); pg.on('console', lambda m: print('console:', m.text[:600]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
    t = time.time(); pg.goto((R/'dist/index.html').as_uri()); pg.wait_for_function('window.T', timeout=30000); pg.evaluate('s=>T.load(s)', slug); print(f'load {time.time()-t:.1f}s', pg.evaluate('T.parts().length'), 'parts; size over time', pg.evaluate('T.spread(18)'))
    for i, v in enumerate(views):
        t = time.time(); k = v.split('|')
        pg.evaluate('T.live()'); pg.evaluate('x=>T.set(x)', {'closed': 0, 'half': .5, 'open': 1}.get(k[0], float(k[1]) if k[0] == 'at' else 1 if k[0] == 'nearopen' else 0))
        if k[0].startswith('near'): pg.evaluate('a=>T.near(a[0],a[1],a[2])', [k[1], float(k[2]), [float(x) for x in k[3].split(',')]])
        if k[0] == 'view': pg.evaluate('n=>T.look(n)', k[1])
        pg.wait_for_timeout(350); pg.evaluate('T.photo(64)'); pg.wait_for_timeout(60)
        pg.locator('#stage canvas').screenshot(path=str(R/f'shots/look-{slug}-{i}.png')); print(v, f'{time.time()-t:.1f}s')
    b.close()
