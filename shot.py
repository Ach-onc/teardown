"""Screenshots and measurements of models in hidden Chrome. python shot.py [slug ...]  ->  shots/<slug>.jpg (closed, half, open) and shots/<slug>-views.jpg"""
import io, json, pathlib, sys
from PIL import Image
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent; (R/'shots').mkdir(exist_ok=True)

def sheet(ims, cols, name):
    w, h = ims[0].size; s = Image.new('RGB', (w * cols, h * -(-len(ims) // cols)))
    for i, im in enumerate(ims): s.paste(im, (i % cols * w, i // cols * h))
    s.save(R/'shots'/name, quality=88)

def run(slugs, page='dist/index.html'):
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'])
        pg = b.new_page(viewport={'width': 1090, 'height': 620})
        pg.on('pageerror', lambda e: print('PAGEERROR', e)); pg.on('console', lambda m: print('console:', m.text[:300]) if m.type == 'error' else None)
        pg.goto((R/page).as_uri()); pg.wait_for_function('window.T', timeout=20000)
        def snap(): pg.wait_for_timeout(120); return Image.open(io.BytesIO(pg.locator('#stage canvas').screenshot(type='png'))).convert('RGB').crop((0, 0, 800, 560))
        for s in slugs:
            pg.evaluate('s=>T.load(s)', s); out[s] = {**pg.evaluate('T.check()'), 'warnings': pg.evaluate('T.warnings')}
            views = []
            for n in ('front', 'corner', 'right', 'back', 'left', 'top'): pg.evaluate('n=>T.look(n)', n); views.append(snap())
            sheet(views, 3, s + '-views.jpg'); states = [views[1]]
            for v in (.5, 1): pg.evaluate('v=>T.set(v)', v); states.append(snap())
            sheet(states, 3, s + '.jpg')
        b.close()
    return out

if __name__ == '__main__':
    slugs = sys.argv[1:] or [f.stem for f in sorted((R/'models').glob('*.json'))]
    for s, c in run(slugs).items():
        print(f"{s}: size {c['size_mm']}, {len(c['overlaps'])} overlaps, {len(c['floating'])} floating, {len(c['blocked'])} blocked, warnings {c['warnings']}")
        for o in c['overlaps'][:6]: print('   ', o)
