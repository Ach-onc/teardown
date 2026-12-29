"""One check-and-fix round: measure + photograph models/<slug>.json, let the AI correct it. Keeps the old version if the new one measures worse."""
import json, pathlib, subprocess, sys
import shot
from research import ask, MODELS, ROOT
M = ROOT/'models'
def build(): subprocess.run([sys.executable, 'build.py'], cwd=ROOT, check=True)
def score(c): return round(sum(o['percent'] * min(o['deepest_mm'], 10) for o in c['overlaps']) / 10 + 15 * len(c['floating']) + 8 * len(c['blocked']) + 20 * len(c['warnings']))
def propose(slug, c):
    m = json.loads((M/f'{slug}.json').read_text('utf-8'))
    slim = json.dumps({'size_mm': m['size_mm'], 'parts': m['parts']}, separators=(',', ':'))
    t = (ROOT/'fix_prompt.txt').read_text('utf-8')
    for k, v in {'TITLE': m['title'], 'SIZE': c['size_mm'], 'WANT': m['size_mm'], 'OVERLAPS': json.dumps(c['overlaps'][:25]), 'FLOATING': json.dumps(c['floating']), 'BLOCKED': json.dumps(c['blocked'][:20]), 'WARNINGS': c['warnings'], 'MODEL': slim}.items(): t = t.replace('{%s}' % k, str(v))
    new, used = ask(t, 'medium', MODELS, [(ROOT/f'shots/{slug}-views.jpg').read_bytes(), (ROOT/f'shots/{slug}.jpg').read_bytes()])
    old = {p['id']: p for p in m['parts']}; gone = set(new.get('remove') or [])
    for p in new['parts']:                                                # the AI may not invent new "confirmed" labels here
        was = old.get(p['id'], {}); p['source'], p['quote'] = was.get('source'), was.get('quote'); old[p['id']] = p
    m['parts'] = [p for i, p in old.items() if i not in gone]; m['size_mm'] = new.get('size_mm') or m['size_mm']; m['rounds'] = m.get('rounds', 0) + 1
    print(f"{slug}: {used} changed {len(new['parts'])}, removed {len(gone)}"); [print('   -', x) for x in new.get('problems', [])[:10]]
    return m
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    slugs = sys.argv[1:]; build(); before = shot.run(slugs)
    for s in slugs: (ROOT/f'shots/{s}.jpg').replace(ROOT/f'shots/{s}-before.jpg'); (ROOT/f'shots/{s}.jpg').write_bytes((ROOT/f'shots/{s}-before.jpg').read_bytes())
    old = {s: (M/f'{s}.json').read_text('utf-8') for s in slugs}
    with ThreadPoolExecutor(3) as ex: new = dict(zip(slugs, ex.map(lambda s: propose(s, before[s]), slugs)))
    for s in slugs: (M/f'{s}.json').write_text(json.dumps(new[s], indent=1), 'utf-8')
    build(); after = shot.run(slugs)
    for s in slugs:
        a, b = score(before[s]), score(after[s]); keep = b <= a * 1.15 + 10
        print(f"{s}: trouble score {a} -> {b} {'kept' if keep else 'WORSE, put the old one back'}")
        if not keep: (M/f'{s}.json').write_text(old[s], 'utf-8')
    build()
