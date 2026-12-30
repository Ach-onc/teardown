"""Is every name clear of its device, and is the whole device still in the window? Checked on real pictures: once with the device, once without. python tests/names.py [model ...]"""
import io, pathlib, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; errors = []
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 1690, 'height': 900}); pg.on('pageerror', lambda e: errors.append(str(e)[:300])); pg.on('console', lambda m: errors.append(m.text[:300]) if 'Shader Error' in m.text else None); pg.goto((R/'dist/index.html').as_uri()); pg.wait_for_function('window.T')
    for k in sys.argv[1:] or pg.evaluate('Object.keys(LIBRARY)'):
        pg.evaluate('k => { location.hash = k; }', k); pg.wait_for_function(f"document.querySelector('#wait').hidden && T.slug() == '{k}' && T.parts().length && !T.state().flying", timeout=30000); pg.wait_for_timeout(500)
        shape = np.asarray(Image.open(io.BytesIO(__import__('base64').b64decode(pg.evaluate("() => { T.cutout(true); const u = T.v.r.domElement.toDataURL('image/png').split(',')[1]; T.cutout(false); return u; }")))).convert('L').resize((1690, 900))) > 128
        bad = []; rects = pg.evaluate("['#what h1', '#sum'].map(s => { const r = document.createRange(); r.selectNodeContents(document.querySelector(s)); const b = r.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); })")
        for x0, y0, x1, y1 in rects: bad.append(round(float(shape[y0:y1, x0:x1].mean()), 3))
        edge = bool(shape[:, -3:].any() or shape[:, :3].any() or shape[:3].any()); ok = max(bad) < .005 and not edge and shape.mean() > .03; print('PASS' if ok else 'FAIL', k, 'behind the name and text:', bad, 'cut off' if edge else '', f'fills {shape.mean():.2f}', flush=True)
    print('FAIL' if errors else 'PASS', 'no errors', errors[:3]); b.close()
