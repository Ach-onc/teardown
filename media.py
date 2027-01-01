"""Makes the pictures and animations in the README: python media.py [opening] [wall] [apart [names...]] [dive]
Run it after posters.py. It photographs the real app in a hidden browser."""
import base64, io, json, pathlib, sys
from PIL import Image
from playwright.sync_api import sync_playwright
from posters import CHROME, TOOLS

R = pathlib.Path(__file__).parent
PICS, OUT = R / 'dist' / 'pics', R / 'media'
APART = ['iphone-12', 'graphics-card', 'human', 'game-console', 'phage', 'hard-drive']
WALL = ['ar-headset', 'bacterium', 'data-centre-server', 'gaming-pc', 'lily', 'apollo-computer', 'robot-arm', 'keyboard',
        'drone', 'laptop', 'core-memory', 'mouse', 'radio', 'rover', 'humanoid-robot', 'music-player']
FILM = '''async n => { const W = 1080, H = 720, out = []; P.size(W, H); P.film(n, [-.86, .86, -.8, .84]); const [c, x] = P.sheet(W, H);
  for (let i = 0; i < n; i++) { P.stand(i, i / (n - 1)); T.photo(12); x.drawImage(T.v.r.domElement, 0, 0, W, H); out.push(await P.webp(c, .95)); } return out; }'''


def film(name, frames, width, ms, hold=(600, 1200), back=True, quality=70):
    """frames: pictures as bytes. Waits at both ends and plays back to the start, so it loops without a jump.
    WebP and not GIF: a fraction of the size, and GitHub shows a GIF only once all of it has arrived."""
    pics = [Image.open(io.BytesIO(f)).convert('RGB') for f in frames]
    pics = [p.resize((width, round(p.height * width / p.width)), Image.LANCZOS) for p in pics]
    times = [hold[0]] + [ms] * (len(pics) - 2) + [hold[1]]
    if back:
        pics, times = pics + pics[-2:0:-1], times + [ms] * (len(pics) - 2)
    pics[0].save(OUT / f'{name}.webp', save_all=True, append_images=pics[1:], duration=times, loop=0, quality=quality, method=4)
    print(name, f'{(OUT / f"{name}.webp").stat().st_size / 1e6:.1f} MB', flush=True)


def opening():
    text = (PICS / 'hero.js').read_text('ascii')
    frames = json.loads(text[len('FILM("back",'):text.index(');FILM(')])
    film('opening', [base64.b64decode(f) for f in frames], 1200, 50)


def wall(cols=4, w=480, h=320, gap=8):
    rows = -(-len(WALL) // cols)
    s = Image.new('RGB', (cols * (w + gap) - gap, rows * (h + gap) - gap), '#0d1117')
    for i, k in enumerate(WALL):
        s.paste(Image.open(PICS / f'{k}.webp').convert('RGB').resize((w, h), Image.LANCZOS), (i % cols * (w + gap), i // cols * (h + gap)))
    s.save(OUT / 'wall.jpg', quality=88, optimize=True, progressive=True)
    print('wall', s.size)


def apart(pg):
    pg.evaluate(TOOLS)
    for k in [k for k in APART if k in sys.argv] or APART:
        pg.evaluate('k => P.open(k)', k)
        film(k, [base64.b64decode(f) for f in pg.evaluate(FILM, 40)], 720, 55)


def dive(pg, n=120):
    """The real page with its captions, from the whole phone to the atoms in its chip."""
    pg.set_viewport_size({'width': 960, 'height': 540})
    pg.evaluate("T.visit('iphone-12')")
    pg.wait_for_function("document.querySelector('#wait').hidden && T.slug() == 'iphone-12' && !document.querySelector('#go').hidden", timeout=60000)
    pg.wait_for_timeout(1500)
    pg.click('#go')
    pg.wait_for_function('T.dive.on', timeout=60000)
    pg.wait_for_timeout(3500)
    frames = []
    for i in range(n):
        pg.evaluate('u => T.at(u)', .5 + 11.5 * i / (n - 1))
        pg.wait_for_timeout(160)
        frames.append(pg.screenshot(type='png'))
    film('dive', frames, 960, 90, hold=(600, 2500), back=False, quality=62)


if __name__ == '__main__':
    what = sys.argv[1:] or ['opening', 'wall', 'apart', 'dive']
    OUT.mkdir(exist_ok=True)
    if 'opening' in what: opening()
    if 'wall' in what: wall()
    if {'apart', 'dive'} & set(what):
        with sync_playwright() as p:
            b = p.chromium.launch(channel='chrome', headless=True, args=CHROME)
            for job in (dive, apart):
                if job.__name__ in what:
                    pg = b.new_page(viewport={'width': 1280, 'height': 720})
                    pg.on('pageerror', lambda e: print('ERROR', str(e)[:300]))
                    pg.goto((R / 'dist' / 'index.html').as_uri())
                    pg.wait_for_function('window.T')
                    job(pg)
                    pg.close()
            b.close()
