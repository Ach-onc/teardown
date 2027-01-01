"""Makes the pictures and GIFs in the README: python media.py [opening] [wall] [apart] [dive]
Run it after posters.py. It photographs the real app in a hidden browser and needs ffmpeg."""
import base64, io, json, pathlib, subprocess, sys, tempfile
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


def gif(name, frames, width, fps, colours=160, hold=(.6, 1.2), back=True):
    """frames: pictures as bytes. Waits at both ends and plays back to the start, so it loops without a jump."""
    order = [0] * round(hold[0] * fps) + list(range(len(frames))) + [len(frames) - 1] * round(hold[1] * fps)
    order += list(range(len(frames) - 2, 0, -1)) if back else []
    with tempfile.TemporaryDirectory() as d:
        pics = [Image.open(io.BytesIO(f)).convert('RGB') for f in frames]
        for i, j in enumerate(order):
            pics[j].save(f'{d}/{i:04}.png', compress_level=1)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(fps), '-i', f'{d}/%04d.png', '-vf',
                        f'scale={width}:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors={colours}:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle',
                        str(OUT / f'{name}.gif')], check=True)
    print(name, f'{(OUT / f"{name}.gif").stat().st_size / 1e6:.1f} MB', flush=True)


def opening():
    film = (PICS / 'hero.js').read_text('ascii')
    frames = json.loads(film[len('FILM("back",'):film.index(');FILM(')])
    gif('opening', [base64.b64decode(f) for f in frames], 800, 20, colours=128)


def wall(cols=4, w=480, h=320, gap=8):
    rows = -(-len(WALL) // cols)
    s = Image.new('RGB', (cols * (w + gap) - gap, rows * (h + gap) - gap), '#0d1117')
    for i, k in enumerate(WALL):
        s.paste(Image.open(PICS / f'{k}.webp').convert('RGB').resize((w, h), Image.LANCZOS), (i % cols * (w + gap), i // cols * (h + gap)))
    s.save(OUT / 'wall.jpg', quality=88, optimize=True, progressive=True)
    print('wall', s.size)


def apart(pg):
    pg.evaluate(TOOLS)
    for k in APART:
        pg.evaluate('k => P.open(k)', k)
        gif(k, [base64.b64decode(f) for f in pg.evaluate(FILM, 40)], 540, 18)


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
    pics = [Image.open(io.BytesIO(f)).convert('RGB') for f in frames]         # too many colours and details for a GIF, which would be four times as big
    pics[0].save(OUT / 'dive.webp', save_all=True, append_images=pics[1:], duration=[600] + [90] * (n - 2) + [2500], loop=0, quality=62, method=4)
    print('dive', f'{(OUT / "dive.webp").stat().st_size / 1e6:.1f} MB', flush=True)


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
