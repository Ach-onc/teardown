"""Ask a small fast model which letters and symbols are printed on the parts. python label.py <slug>"""
import json, sys
from research import ask, FAST, ROOT
f = ROOT/'models'/f'{sys.argv[1]}.json'; m = json.loads(f.read_text('utf-8'))
parts = [{'id': p['id'], 'name': p['name'], 'shapes': [{k: s.get(k) for k in ('type', 'pos', 'size', 'r', 'h', 'color') if s.get(k) is not None} for s in p['shapes']]} for p in m['parts'] if p['material'] != 'pcb']
out, used = ask((ROOT/'label_prompt.txt').read_text('utf-8').replace('{TITLE}', m['title']).replace('{PARTS}', json.dumps(parts, separators=(',', ':'))), 'low', FAST[::-1])
out = [l for o in (out if isinstance(out, list) else [out]) for l in (o['labels'] if 'labels' in o else [o])]   # it wraps the list differently each time
by = {p['id']: p for p in m['parts']}
for p in m['parts']: p.pop('labels', None)
for l in out:
    p = by.get(l.get('part'))
    if p and isinstance(l.get('shape'), int) and 0 <= l['shape'] < len(p['shapes']): p.setdefault('labels', []).append({k: l.get(k) for k in ('shape', 'face', 'text', 'size', 'color')}); print(' ', l['part'], l['shape'], l['face'], repr(l['text']), l['size'], l['color'])
f.write_text(json.dumps(m, indent=1), 'utf-8')
