"""The dive into the chip, used like a person would: python tests/dive.py [play | use]"""
import sys, pathlib, math
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; what = sys.argv[1:] or ['play', 'use']; bad = 0
def check(name, ok, info=''):
    global bad; bad += not ok; print('PASS' if ok else 'FAIL', name, info)
PLACE = "()=>{const o=[];T.v.scene.updateMatrixWorld(true);T.v.scene.traverse(m=>{if(m.isMesh&&m.userData.raw)o.push(m.visible?1:0,...m.matrixWorld.elements.slice(12,15))});return o}"
# is there nothing solid right in front of the camera? Every block is tested; layers we are falling through do not count.
CLEAR = '''()=>{const c=T.v.cam.position,t=T.dive.P,V=c.constructor;let ok=true;T.v.scene.updateMatrixWorld(true);T.v.scene.traverse(m=>{if(!ok||!m.isInstancedMesh||!m.geometry.attributes.corner||(m.userData.fade&&m.userData.fade.value<.6))return;for(let o=m;o;o=o.parent)if(!o.visible)return;const I=m.matrixWorld.clone().invert(),a=c.clone().applyMatrix4(I),b=t.clone().applyMatrix4(I),A=m.instanceMatrix.array;for(let i=0;i<m.count;i++){let lo=0,hi=.25;for(let k=0;k<3;k++){const h=A[i*16+k*5]/2,q=A[i*16+12+k],p=a.getComponent(k),d=b.getComponent(k)-p;let x=(q-h-p)/d,y=(q+h-p)/d;if(x>y)[x,y]=[y,x];lo=Math.max(lo,x);hi=Math.min(hi,y)}if(lo<hi){ok=false;return}}});return ok}'''
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']); pg = b.new_page(viewport={'width': 1700, 'height': 960}); err = []
    pg.on('pageerror', lambda e: err.append(str(e)[:200])); pg.on('console', lambda m: err.append(m.text[:200]) if m.type == 'error' else None)
    pg.goto((R/'dist/index.html').as_uri(), timeout=60000); pg.wait_for_function("window.T&&document.querySelector('#wait').hidden"); pg.evaluate("location.hash='keyboard'"); pg.wait_for_function("document.querySelector('h1').textContent=='Keyboard'"); check('button hidden on other models', pg.evaluate("document.querySelector('#go').hidden"))
    pg.evaluate("location.hash='iphone-12'"); pg.wait_for_function("document.querySelector('h1').textContent.includes('iPhone')&&!document.querySelector('#go').hidden"); pg.wait_for_timeout(1200)
    def start(): pg.click('#go'); pg.wait_for_function('T.dive.on', timeout=60000)
    def settle(u): pg.wait_for_function(f'Math.abs(T.dive.u-{u})<.002', timeout=9000)
    look = "()=>{const d=T.v.cam.position.clone().sub(T.dive.P);return [Math.atan2(d.x,d.z),Math.acos(d.y/d.length()),d.length()]}"
    if 'play' in what:
        start(); pg.evaluate("()=>{window.F=[];let a=performance.now(),u=-1,z=0;const r=T.v.render;T.v.render=()=>{r();const n=performance.now();F.push([T.dive.u,n-a,T.dive.s]);a=n}}"); pg.wait_for_function('T.dive.u>=12', timeout=70000); f = pg.evaluate('F'); ms = sorted(x[1] for x in f[20:]); s = [x[2] for x in f]
        check('plays from phone to atoms by itself', True, f'{sum(ms)/1000:.0f} s'); check('smooth', ms[len(ms)//2] < 19 and ms[int(len(ms)*.99)] < 40, f'typical {ms[len(ms)//2]:.0f} ms, worst 1% {ms[int(len(ms)*.99)]:.0f} ms')
        check('zoom never jumps or goes back', all(0 <= y - x < .06 for x, y in zip(s, s[1:])), f'biggest step {max(y-x for x, y in zip(s, s[1:])):.3f}'); check('ends 2 nm across', 1.5 < pg.evaluate('T.dive.nm') < 2.5); check('offers to play again', pg.inner_text('#play') == 'Play again')
        pg.click('#play'); pg.wait_for_timeout(700); check('plays again from the phone', 0 < pg.evaluate('T.dive.u') < 1); pg.click('#out')
    if 'use' in what:
        pg.evaluate('T.set(1)'); pg.wait_for_timeout(300); home = pg.evaluate(PLACE); pg.evaluate("T.choose('Battery')"); pg.wait_for_timeout(900); pg.evaluate("T.choose('Battery')"); pg.wait_for_timeout(900); start(); check('starts with a part open on its own', pg.evaluate("T.dive.on&&!T.state().alone")); pg.wait_for_timeout(3200)
        pg.mouse.move(700, 480); pg.mouse.wheel(0, -200); pg.wait_for_timeout(500); check('scrolling takes over from playing', pg.inner_text('#play') == 'Play'); a = pg.evaluate('T.dive.u')
        for _ in range(4): pg.mouse.wheel(0, -200)
        pg.wait_for_timeout(900); c = pg.evaluate('T.dive.u'); pg.mouse.wheel(0, 200); pg.wait_for_timeout(900); check('scroll goes in, and back out', c > a + .5 and pg.evaluate('T.dive.u') < c - .2)
        n = pg.locator('#rail button').count()
        for i in range(n):
            pg.locator('#rail button').nth(i).click(); pg.wait_for_timeout(1500); t = pg.locator('#rail button').nth(i).inner_text(); check(f'jump to {t}', pg.inner_text('#say h2') == t, pg.inner_text('#size span'))
        pg.evaluate('T.at(3.5)'); pg.wait_for_timeout(300); q = pg.evaluate("()=>{const c=T.v.cam;c.updateMatrixWorld();const f=(x,y)=>{const q=T.dive.spot(x,y).project(c);return [q.x*T.v.w/2,q.y*T.v.h/2]},a=f(0,5350),b=f(8200,5350);const s=document.querySelector('#size');return [Math.hypot(a[0]-b[0],a[1]-b[1]),parseFloat(s.querySelector('i').style.width),s.innerText]}"); got = q[0]/q[1]*float(q[2].split()[0]); check('scale bar agrees with the chip (8.2 mm wide)', 7.2 < got < 8.6, f'{got:.1f} mm, seen at a slant')
        for u in (3.5, 6.4, 7.6, 9.4, 10.5, 11.2, 12):
            pg.evaluate(f'T.at({u})'); pg.wait_for_timeout(300); a = pg.evaluate(look); far = []
            for dx, dy in ((900, 0), (-1500, 0), (0, 700), (0, -900)): pg.mouse.move(850, 480); pg.mouse.down(); pg.mouse.move(850 + dx, 480 + dy, steps=6); pg.mouse.up(); pg.wait_for_timeout(250); far.append(math.dist(a[:2], pg.evaluate(look)[:2]))
            c = pg.evaluate(look)
            free = [pg.evaluate(CLEAR)]
            for dx, dy in ((1500, -900), (0, 1500), (-1500, 0), (0, -1500)): pg.mouse.move(850, 480); pg.mouse.down(); pg.mouse.move(850 + dx, 480 + dy, steps=6); pg.mouse.up(); pg.wait_for_timeout(250); free.append(pg.evaluate(CLEAR))
            check(f'the camera is never inside something in any corner at {u}', all(free), free); check(f'turning stays above the layers at {u}', abs(c[0] - math.pi/2) < .87 and abs(c[1] - math.pi/2) < .82 and abs(c[2] - 118) < .5 and max(far) > .1, f'turned {max(far):.2f}')
        pg.set_viewport_size({'width': 900, 'height': 700}); pg.wait_for_timeout(500); check('window can change size', pg.evaluate('T.dive.on&&Math.abs(T.v.cam.aspect-900/700)<.01')); pg.set_viewport_size({'width': 1700, 'height': 960})
        pg.keyboard.press('Escape'); pg.wait_for_timeout(700); now = pg.evaluate(PLACE); check('Escape leaves, every part back in its place', not pg.evaluate('T.dive.on') and len(now) == len(home) and max(abs(x - y) for x, y in zip(home, now)) < .01, f'{len(now)//4} pieces')
        check('the phone fits the picture again', pg.evaluate('T.edge()') < .95); check('lamp and colours back to normal', pg.evaluate('T.v.key.intensity===6&&!T.v.film.enabled&&T.v.haze.even.value===0'))
        pg.evaluate("location.hash='keyboard'"); pg.wait_for_function("document.querySelector('h1').textContent.includes('Keyboard')", timeout=30000); pg.wait_for_timeout(500); pg.evaluate("location.hash='iphone-12'"); pg.wait_for_function("document.querySelector('h1').textContent.includes('iPhone')", timeout=30000); pg.wait_for_timeout(500); start(); pg.wait_for_timeout(3500); check('works again after switching models', pg.evaluate('T.dive.u') > .05); pg.click('#out')
    check('no errors', not err, err[:3]); b.close()
sys.exit(bad > 0)
