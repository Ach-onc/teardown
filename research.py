"""name of a thing -> researched parts list (models/<slug>.json)"""
import base64, json, re, sys, threading, time, html, urllib.request, urllib.parse, urllib.error, pathlib
from queue import Queue, Empty
ROOT = pathlib.Path(__file__).parent
KEY = re.search(r'^GEMINI_API_KEY=\s*"?([^"\s]+)', (ROOT/'.env').read_text('utf-8-sig'), re.M).group(1)
FAST = ['gemini-3.5-flash-lite', 'gemini-3-flash-preview']
MODELS = ['gemini-4-hydrogen', 'gemini-3.8-flash', 'gemini-3.6-flash', 'gemini-3-flash-preview']   # best first; the free tier is often busy

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'teardown-prototype/0.1'})
    return json.load(urllib.request.urlopen(req, timeout=20))

def call(model, body, limit=170):
    t = time.time()
    try:
        req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
            json.dumps(body).encode(), {'content-type': 'application/json', 'x-goog-api-key': KEY})
        r = json.load(urllib.request.urlopen(req, timeout=limit)); u = r['usageMetadata']
        out = json.loads(''.join(p.get('text', '') for p in r['candidates'][0]['content']['parts'] if not p.get('thought')))
        print(f"  {model} {time.time()-t:.0f}s in={u.get('promptTokenCount')} out={u.get('candidatesTokenCount')} think={u.get('thoughtsTokenCount')}", flush=True)
        return out
    except urllib.error.HTTPError as e: why = f"{e.code} {json.loads(e.read() or b'{}').get('error', {}).get('message', '')[:90]!r}"
    except Exception as e: why = f'{type(e).__name__} {str(e)[:90]}'
    print(f'  {model} {time.time()-t:.0f}s failed: {why}', flush=True); raise RuntimeError(why)

def ask(prompt, level, models, images=(), patience=30):
    """Race the models: start the best, start the next when one fails or is slow, take the first good answer. Two laps, because 'busy' passes."""
    body = {'contents': [{'parts': [{'inlineData': {'mimeType': 'image/jpeg', 'data': base64.b64encode(i).decode()}} for i in images] + [{'text': prompt}]}],
            'generationConfig': {'responseMimeType': 'application/json', 'thinkingConfig': {'thinkingLevel': level}}}
    results, queue, running = Queue(), list(models) * 2, 0
    def go(m):
        try: results.put((m, call(m, body)))
        except Exception: results.put((m, None))
    while queue or running:
        if queue and running < 3: threading.Thread(target=go, args=(queue.pop(0),), daemon=True).start(); running += 1
        try: m, out = results.get(timeout=patience if queue and running < 3 else 175)
        except Empty: continue
        running -= 1
        if out is not None: return out, m
        time.sleep(1)
    raise RuntimeError('no Gemini model answered, try again in a few minutes')

def ask_patiently(prompt, level, model, tries=6):
    """Only the best model, however busy it is. For building the saved library, where waiting is fine."""
    body = {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'responseMimeType': 'application/json', 'thinkingConfig': {'thinkingLevel': level}}}
    for i in range(tries):
        try: return call(model, body, 290), model
        except RuntimeError as e:
            if str(e).startswith('429'): raise
            time.sleep(20 + 15 * i)
    raise RuntimeError(f'{model} stayed busy')

def clean(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()

CHOOSE = """We are building an accurate model of: %s
Which of these repair guides are about that product, or a sibling so close that the insides match? Same brand and product line only. Prefer full teardowns and disassemblies over single repairs.
%s
Return JSON {"ids": [up to 4 guide ids, best first, or empty]}"""

def sources(plan):
    out, hits = [], {}
    for q in plan['ifixit']:
        try:
            for h in get('https://www.ifixit.com/api/2.0/search/' + urllib.parse.quote(q) + '?filter=guide&limit=8').get('results', []): hits[h['guideid']] = h['title']
        except Exception as e: print('  ifixit', q, e)
    ids = ask(CHOOSE % (plan['title'], '\n'.join(f'{i}: {t}' for i, t in hits.items())), 'low', FAST)[0]['ids'] if hits else []
    for i in ids:
        if i not in hits: continue
        try: g = get(f'https://www.ifixit.com/api/2.0/guides/{i}')
        except Exception: continue
        text = ' '.join([clean(g.get('introduction_rendered'))] + [clean(l.get('text_raw') or l.get('text_rendered')) for s in g['steps'] for l in s['lines']])
        if len(text) > 200: out.append({'title': 'iFixit: ' + g['title'], 'url': g['url'], 'exact': True, 'text': text[:9000]})
    for t in plan['wikipedia']:
        try: pages = get('https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&redirects=1&format=json&titles=' + urllib.parse.quote(t))['query']['pages']
        except Exception as e: print('  wiki', t, e); continue
        for p in pages.values():
            if p.get('extract') and not any(o['title'] == 'Wikipedia: ' + p['title'] for o in out): out.append({'title': 'Wikipedia: ' + p['title'], 'url': 'https://en.wikipedia.org/wiki/' + urllib.parse.quote(p['title'].replace(' ', '_')), 'exact': t == plan.get('product_article'), 'text': p['extract'][:9000]})
    return out

def squash(t): return re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()
def check_quotes(model, src):
    """A part only counts as confirmed if the words the AI quotes are really in that source."""
    texts, claimed, real = [squash(s['text']) for s in src], 0, 0
    for p in model['parts']:
        q, i = squash(str(p.get('quote') or '')), p.get('source'); claimed += i is not None
        ok = isinstance(i, int) and 0 <= i < len(texts) and len(q) >= 4 and q in texts[i]
        if not ok: p['source'] = p['quote'] = None
        real += ok
    print(f'  confirmed parts: AI claimed {claimed}, quote found for {real}', flush=True)

PLAN = """The user wants an interactive 3D take-apart model of: "%s". Pick one specific, well documented real product or type.
Return JSON {"title": str, "ifixit": [3 short search queries: the exact product, its product family, then just the plain kind of thing plus the word teardown], "wikipedia": [up to 3 exact article titles], "product_article": the one title above that is about this very product, not its brand or its kind, or null}"""

BUILD = (ROOT/'build_prompt.txt').read_text('utf-8') if (ROOT/'build_prompt.txt').exists() else ''

if __name__ == '__main__':
    name = sys.argv[1]; pick = sys.argv[2] if len(sys.argv) > 2 else None
    slug = re.sub(r'\W+', '-', name.lower()).strip('-') + ('@' + pick if pick else '')
    plan, _ = ask(PLAN % name, 'low', FAST); print(name, '->', plan, flush=True)
    src = sources(plan)
    for i, s in enumerate(src): print(f"  [{i}] {s['title']} ({len(s['text'])} chars)", flush=True)
    ref = '\n\n'.join(f"[{i}] {s['title']}\n{s['text']}" for i, s in enumerate(src))
    prompt = BUILD.replace('{TITLE}', plan['title']).replace('{SOURCES}', ref or '(none found)')
    model, used = ask_patiently(prompt, 'medium', pick) if pick else ask(prompt, 'medium', MODELS)
    check_quotes(model, src)
    model['sources'] = [{k: s[k] for k in ('title', 'url', 'exact')} for s in src]; model['ai'] = used
    (ROOT/'models'/f'{slug}.json').write_text(json.dumps(model, indent=1), 'utf-8')
    P = model['parts']; print(f"  {slug}: {len(P)} parts, {sum(p.get('source') is not None for p in P)} sourced, shapes {sorted({s['type'] for p in P for s in p['shapes']})}", flush=True)
