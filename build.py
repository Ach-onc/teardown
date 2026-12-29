"""src + models/*.json -> dist/index.html"""
import subprocess, pathlib, json, os, sys
R = pathlib.Path(__file__).parent
r = subprocess.run([str(R/'vendor/esbuild.exe'), 'src/main.js', '--bundle', '--minify', '--alias:postprocessing=./src/stubs/postprocessing.js', '--format=iife', '--log-level=warning'], cwd=R, capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'NODE_PATH': str(R/'vendor/node_modules')})
if r.returncode: sys.exit(r.stderr)
M = {p.stem: json.loads(p.read_text('utf-8')) for p in sorted((R/('tests' if '--tests' in sys.argv else 'models')).glob('*.json'))}
(R/'dist').mkdir(exist_ok=True)
h = (R/'src/index.html').read_text('utf-8').replace('/*MODELS*/', json.dumps(M).replace('<', '\\u003c')).replace('/*JS*/', r.stdout.replace('</script', '<\\/script'))
(R/'dist'/('tests.html' if '--tests' in sys.argv else 'index.html')).write_text(h, 'utf-8'); print('built', list(M))
