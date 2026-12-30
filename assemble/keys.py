"""The letters on the laptop's keys, drawn from the makers' own print file (their logo key becomes a plain diamond)."""
import pathlib, re
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
D = pathlib.Path(__file__).parent.parent.parent / 'downloads' / 'open-laptop'
s = (D / 'reform2-keyboard-pcb__lettering__reform2-keyboard-v6-lettering-qwerty-medium-paths.svg').read_text(encoding='utf-8')
s = s[s.index('<svg'):]
u, box, W = 393.7008, (5.0, 16.25, 280.9, 134.0), 6144
H = round(W * (box[3] - box[1]) / (box[2] - box[0]))
s = re.sub(r'(<svg[^>]*?)width="[^"]*"', rf'\1width="{W}"', s, count=1)
s = re.sub(r'(<svg[^>]*?)height="[^"]*"', rf'\1height="{H}"', s, count=1)
s = re.sub(r'viewBox="[^"]*"', f'viewBox="{box[0] * u} {box[1] * u} {(box[2] - box[0]) * u} {(box[3] - box[1]) * u}" preserveAspectRatio="none"', s, count=1)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True)
    q = b.new_page(viewport={'width': W, 'height': H})
    q.route('**/*', lambda r: r.abort())
    q.set_content('<body style="margin:0;background:#fff">' + s)
    q.screenshot(path=str(D / 'glb' / 'letters.png'))
    b.close()
a = 1 - np.asarray(Image.open(D / 'glb' / 'letters.png').convert('L')).astype(float) / 255
k = W / 1800
a[round(700 * k):round(738 * k), round(262 * k):round(326 * k)] = 0
im = Image.fromarray((np.array([17, 18, 20]) + a[..., None] * np.array([205, 206, 202])).clip(0, 255).astype('u1'))
c = (294 * k, 718 * k)
ImageDraw.Draw(im).polygon([(c[0], c[1] - 13 * k), (c[0] + 13 * k, c[1]), (c[0], c[1] + 13 * k), (c[0] - 13 * k, c[1])], outline=(222, 224, 222), width=round(1.6 * k))
im.save(D / 'glb' / 'keys.png')
print(im.size)
