"""library/*.json + the downloaded models -> dist/ (open dist/index.html)"""
import base64, json, os, pathlib, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
R = pathlib.Path(__file__).parent; D = R/'dist'; SRC = R.parent/'downloads'/'teardown-models'; (D/'models').mkdir(parents=True, exist_ok=True)
def bundle(f):
    r = subprocess.run([str(R/'vendor/esbuild.exe'), f, '--bundle', '--minify', '--alias:postprocessing=./src/stubs/postprocessing.js', '--format=iife', '--log-level=warning'], cwd=R, capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'NODE_PATH': str(R/'vendor/node_modules')})
    if r.returncode: sys.exit(r.stderr)
    return r.stdout.replace('</script', '<\\/script')
L = {p.stem: json.loads(p.read_text('utf-8')) for p in sorted((R/'library').glob('*.json'))}; L = dict(sorted(L.items(), key=lambda x: (x[1].get('order', 99), x[1]['title'])))
def write(job):
    from pack import pack
    o, k, g = job; o.write_text(f'window.GLB[{json.dumps(k)}]="{base64.b64encode(pack(g)[1]).decode()}";', 'ascii')
def main():
    jobs = []
    for k, c in L.items():
        d, o = SRC/c.get('file', k), D/'models'/f'{k}.js'; g = d/'smooth.glb' if (c.get('smooth') is not False or 'cut' in c) and (d/'smooth.glb').exists() else d/'model.glb'        # smooth.glb comes from prepare.py
        if not o.exists() or o.stat().st_mtime < max(g.stat().st_mtime, (R/'pack.py').stat().st_mtime): jobs.append((o, k, g))
    if len(jobs) > 1:
        with ProcessPoolExecutor(3) as ex: list(ex.map(write, jobs))
    elif jobs: write(jobs[0])
    css = (R/'src/site.css').read_text('utf-8').replace('/*FONT*/', base64.b64encode((R/'src/font.woff2').read_bytes()).decode())
    h = (R/'src/index.html').read_text('utf-8').replace('/*CSS*/', css).replace('/*COUNT*/', str(len(L))).replace('/*MODELS*/', json.dumps(L, ensure_ascii=False).replace('<', '\\u003c')).replace('/*WORKER*/', json.dumps(bundle('src/faceworker.js'))).replace('/*JS*/', bundle('src/main.js'))
    (D/'index.html').write_text(h, 'utf-8'); print('built', {k: f"{(D/'models'/f'{k}.js').stat().st_size/1e6:.0f} MB" for k in L}, f"all {sum((D/'models'/f'{k}.js').stat().st_size for k in L)/1e6:.0f} MB")
if __name__ == '__main__': main()
