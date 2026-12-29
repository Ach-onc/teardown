"""Rounds off the blocky curves of a downloaded model, once: model.glb -> smooth.glb next to it. python prepare.py [model ...]   (the original file is never changed)"""
import base64, http.server, json, os, pathlib, re, struct, subprocess, sys, threading
import numpy as np
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent; SRC = R.parent/'downloads'/'teardown-models'; T = {5121: ('<u1', 1), 5123: ('<u2', 2), 5125: ('<u4', 4), 5126: ('<f4', 4), 5120: ('<i1', 1), 5122: ('<i2', 2)}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

class Glb:
    def __init__(s, f):
        b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; s.g = json.loads(b[20:20+n]); s.b = b[28+n:]; s.new = {}
    def read(s, i):
        a = s.g['accessors'][i]; v = s.g['bufferViews'][a['bufferView']]; t, z = T[a['componentType']]; k = K[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', z*k); raw = np.frombuffer(s.b, np.uint8, min(st*a['count'], len(s.b)-o), o)
        if st != z*k: raw = np.lib.stride_tricks.as_strided(raw, (a['count'], z*k), (st, 1)).copy().ravel()
        return raw[:a['count']*z*k].view(t).reshape(-1, k)
    def add(s, arr, kind, target):                                    # a new list of numbers in the file
        arr = np.ascontiguousarray(arr); s.g['bufferViews'].append({'buffer': 0, 'byteLength': arr.nbytes, 'target': target}); s.new[len(s.g['bufferViews'])-1] = arr.tobytes(); a = {'bufferView': len(s.g['bufferViews'])-1, 'componentType': 5125 if arr.dtype == np.uint32 else 5126, 'count': len(arr), 'type': kind}
        if kind == 'VEC3': a.update(min=arr.min(0).tolist(), max=arr.max(0).tolist())
        s.g['accessors'].append(a); return len(s.g['accessors'])-1
    def put(s, mesh, prim, p, n, u, i):
        q = s.g['meshes'][mesh]['primitives'][prim]; q['attributes'] = {'POSITION': s.add(p, 'VEC3', 34962), 'NORMAL': s.add(n, 'VEC3', 34962), **({'TEXCOORD_0': s.add(u, 'VEC2', 34962)} if u is not None else {})}; q['indices'] = s.add(i.reshape(-1, 1), 'SCALAR', 34963); q.pop('mode', None)
    def save(s, f):                                                    # keep only what is still used
        g = s.g; ua = sorted({v for m in g['meshes'] for q in m['primitives'] for v in [*q['attributes'].values(), *([q['indices']] if 'indices' in q else []), *(x for t in q.get('targets', []) for x in t.values())]} | {x for a in g.get('animations', []) for z in a['samplers'] for x in (z['input'], z['output'])} | {k['inverseBindMatrices'] for k in g.get('skins', []) if 'inverseBindMatrices' in k}); am = {o: i for i, o in enumerate(ua)}
        for m in g['meshes']:
            for q in m['primitives']:
                q['attributes'] = {k: am[v] for k, v in q['attributes'].items()}
                if 'indices' in q: q['indices'] = am[q['indices']]
                if 'targets' in q: q['targets'] = [{k: am[v] for k, v in t.items()} for t in q['targets']]
        for a in g.get('animations', []):
            for z in a['samplers']: z['input'], z['output'] = am[z['input']], am[z['output']]
        for k in g.get('skins', []):
            if 'inverseBindMatrices' in k: k['inverseBindMatrices'] = am[k['inverseBindMatrices']]
        g['accessors'] = [g['accessors'][i] for i in ua]; uv = sorted({a['bufferView'] for a in g['accessors'] if 'bufferView' in a} | {i['bufferView'] for i in g.get('images', []) if 'bufferView' in i}); vm = {o: i for i, o in enumerate(uv)}; out = bytearray(); views = []
        for o in uv:
            v = dict(g['bufferViews'][o]); d = s.new.get(o) or s.b[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]; out += b'\0' * (-len(out) % 4); v['byteOffset'] = len(out); out += d; views.append(v)
        for x in g['accessors'] + g.get('images', []):
            if 'bufferView' in x: x['bufferView'] = vm[x['bufferView']]
        out += b'\0' * (-len(out) % 4); g['bufferViews'] = views; g['buffers'] = [{'byteLength': len(out)}]; j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        f.write_bytes(struct.pack('<4sII', b'glTF', 2, 28+len(j)+len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out)

def curve(C, sharp=48):
    """A smooth closed curve through the corners C. Real corners stay corners, long straight sides stay straight."""
    d = np.roll(C, -1, 0) - C; L = np.linalg.norm(d, axis=1); u = d / L[:, None]; pu, pl = np.roll(u, 1, 0), np.roll(L, 1); hard = (pu*u).sum(1) < np.cos(np.radians(sharp)); w = np.where(pl > 2.5*L, 1., np.where(L > 2.5*pl, 0., L/(L+pl)))[:, None]; t = pu*w + u*(1-w); t /= np.linalg.norm(t, axis=1)[:, None]; nt, nh = np.roll(t, -1, 0), np.roll(hard, -1); mir = lambda a: 2*(a*u).sum(1)[:, None]*u - a
    A = np.where(hard[:, None], np.where(nh[:, None], u, mir(nt)), t); B = np.where(nh[:, None], np.where(hard[:, None], u, mir(t)), nt); return A * L[:, None], B * L[:, None]
def thin_out(P, tol):
    """The real corners of a closed line made of many points."""
    n = len(P); i0 = 0; i1 = int(np.argmax(np.linalg.norm(P - P[0], axis=1))); keep = {i0, i1}; st = [(i0, i1), (i1, n)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        p, q = P[a], P[b % n]; e = q - p; l = np.linalg.norm(e) or 1; r = P[a+1:b] - p; h = np.abs(r[:, 0]*e[1] - r[:, 1]*e[0]) / l; k = int(np.argmax(h))
        if h[k] > tol: keep.add(a+1+k); st += [(a, a+1+k), (a+1+k, b)]
    return np.array(sorted(keep))
def round_outline(glb, mesh, prim, log):
    """For a flat body such as a guitar's: its edge is many tiny triangles lying on a few straight facets. Bend that edge onto a smooth curve."""
    q = glb.g['meshes'][mesh]['primitives'][prim]; P = glb.read(q['attributes']['POSITION']).astype(float); F0 = glb.read(q['indices']).reshape(-1, 3).astype(int); U = glb.read(q['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in q['attributes'] else None; size = np.ptp(P, 0); S = size.max(); ax = int(np.argmin(size)); o = [i for i in range(3) if i != ax]
    _, first, inv = np.unique(np.round(P/S*1e5), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); Q = P[first]; F = inv[F0]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F0, F = F0[ok], F[ok]
    key = lambda p: tuple(np.round(p/S*5e3).astype(int)); zz = (Q[:, ax]-Q[:, ax].min())/size[ax]
    def slice_at(z):                                                   # the outer edge of the body, cut at one height
        D = zz[F] - z; seg = []; E = {}
        for f in np.where((D > 0).any(1) & (D <= 0).any(1))[0]:
            c = [Q[F[f, i]] + (Q[F[f, (i+1) % 3]] - Q[F[f, i]]) * D[f, i]/(D[f, i]-D[f, (i+1) % 3]) for i in range(3) if (D[f, i] > 0) != (D[f, (i+1) % 3] > 0)]
            if len(c) == 2: seg.append((c[0][o], c[1][o]))
        for i, (a, b) in enumerate(seg): E.setdefault(key(a), []).append(i); E.setdefault(key(b), []).append(i)
        used, best = set(), []
        for i in range(len(seg)):
            if i in used: continue
            lp, cur, k = [], i, key(seg[i][0])
            while cur is not None:
                used.add(cur); a, b = seg[cur]; a, b = (a, b) if key(a) == k else (b, a); lp.append(a); k = key(b); cur = next((j for j in E[k] if j not in used), None)
            if len(lp) > 3 and np.ptp(np.array(lp), 0).sum() > (np.ptp(np.array(best), 0).sum() if len(best) else 0): best = lp
        P2 = np.array(best); return P2[np.r_[True, np.linalg.norm(np.diff(P2, axis=0), axis=1) > S*2e-4]]
    M = 3000
    def even(h): ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([h, h[:1]]), axis=0), axis=1))]; u = np.arange(M)/M*ln[-1]; return np.stack([np.interp(u, ln, np.r_[h[:, k], h[0, k]]) for k in range(2)], 1), ln[-1]/M
    def calm(P2):                                                      # that edge as a clean curve: through its real corners, then averaged over a short stretch
        C = P2[thin_out(P2, S*.0016)]; C = C[np.linalg.norm(np.roll(C, -1, 0)-C, axis=1) > S*.006]; A, B = curve(C); nx = np.roll(C, -1, 0); t = np.linspace(0, 1, 40, endpoint=False)[:, None, None]; H, step = even(((2*t**3-3*t**2+1)*C + (t**3-2*t**2+t)*A + (3*t**2-2*t**3)*nx + (t**3-t**2)*B).transpose(1, 0, 2).reshape(-1, 2)); g = lambda X, sig: np.real(np.fft.ifft(np.fft.fft(X, axis=0)*np.exp(-2*(np.pi*np.fft.fftfreq(M)*sig/step)**2)[:, None], axis=0)); n = max(2, int(S*.008/step)); a, b = H-np.roll(H, n, 0), np.roll(H, -n, 0)-H; turn = np.degrees(np.arccos(np.clip((a*b).sum(1)/np.linalg.norm(a, axis=1)/np.linalg.norm(b, axis=1), -1, 1))); stay = np.clip(g(np.where(turn > 42, 1., 0.)[:, None], S*.012)*6, 0, 1); s1 = g(H, S*.016); s1 = s1 + (s1 - g(s1, S*.016)); return H*stay + s1*(1-stay)
    def nearest(A, B):
        i = np.empty(len(A), int); d = np.empty(len(A))
        for a in range(0, len(A), 2500): x = ((A[a:a+2500, None]-B[None])**2).sum(2); i[a:a+2500] = x.argmin(1); d[a:a+2500] = np.sqrt(x.min(1))
        return i, d
    H0 = [.012, .04, .08, .14, .22, .35, .5, .65, .78, .86, .92, .96, .988]; V = Q[:, o]; Q2 = Q.copy(); lev = np.interp(zz, H0, np.arange(len(H0))); worst = 0; C = []
    for k, z in enumerate(H0):                                         # every point moves with the slices just above and below it
        P2, _ = even(slice_at(z)); H = calm(P2); mv = H[nearest(P2, H)[0]] - P2; worst = max(worst, np.linalg.norm(mv, axis=1).max()); w = np.clip(1-np.abs(lev-k), 0, 1); use = np.where(w > 0)[0]; i, d = nearest(V[use], P2); x = np.clip((d/S-.015)/.08, 0, 1); Q2[np.ix_(use, o)] += mv[i]*(w[use]*(1-x*x*(3-2*x)))[:, None]; C.append(len(P2))
    fn = np.cross(Q2[F[:, 1]]-Q2[F[:, 0]], Q2[F[:, 2]]-Q2[F[:, 0]]); ar = np.linalg.norm(fn, axis=1); fu = fn/(ar[:, None]+1e-30)
    # soft shading: average each face with its neighbours, but never across a real edge
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); eid = e[:, 0]*len(Q)+e[:, 1]; order = np.argsort(eid, kind='stable'); s = eid[order]; pair = np.where(s[1:] == s[:-1])[0]; fa, fb = order[pair] % len(F), order[pair+1] % len(F); soft = (fu[fa]*fu[fb]).sum(1) > np.cos(np.radians(38)); fa, fb = fa[soft], fb[soft]; m = fu.copy()
    for _ in range(26):
        w = np.maximum(0, (m[fa]*m[fb]).sum(1) - .75)[:, None] * 4; add = m.copy()*1.0
        for k in range(3): add[:, k] += np.bincount(fa, m[fb, k]*w[:, 0], len(F)) + np.bincount(fb, m[fa, k]*w[:, 0], len(F))
        m = add/(np.linalg.norm(add, axis=1)[:, None]+1e-30)
    cn = np.zeros((len(F)*3, 3)); cv = F.ravel(); cf = np.repeat(np.arange(len(F)), 3); od = np.argsort(cv, kind='stable'); st = np.r_[0, np.where(np.diff(cv[od]))[0]+1, len(cv)]
    for a, b in zip(st[:-1], st[1:]): c = od[a:b]; f = cf[c]; M = m[f]; W = (M @ M.T > np.cos(np.radians(40))) * ar[f][None]; cn[c] = W @ M
    cn /= np.linalg.norm(cn, axis=1)[:, None]+1e-30; uc = U[F0.ravel()] if U is not None else np.zeros((len(cv), 2)); _, fi, ix = np.unique(np.column_stack([cv, np.round(cn*200), np.round(uc*1e4)]), axis=0, return_index=True, return_inverse=True)
    glb.put(mesh, prim, Q2[cv[fi]].astype('<f4'), cn[fi].astype('<f4'), uc[fi].astype('<f4') if U is not None else None, ix.ravel().astype('<u4')); log.append(f'rim smoothed at {len(H0)} heights, furthest move {worst/S*100:.2f}% of its length')

def main(names):
    r = subprocess.run([str(R/'vendor/esbuild.exe'), 'src/prepare.js', '--bundle', '--minify', '--format=iife'], cwd=R, capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'NODE_PATH': str(R/'vendor/node_modules')})
    if r.returncode: sys.exit(r.stderr)
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a): super().__init__(*a, directory=str(SRC))
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f'http://127.0.0.1:{srv.server_port}'
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', headless=True); pg = b.new_page(); pg.goto(url + '/'); pg.add_script_tag(content=r.stdout)
        for k in names:
            c = json.loads((R/'library'/f'{k}.json').read_text('utf-8')); opt = c.get('smooth', {}); d = SRC/c.get('file', k); glb = Glb(d/'model.glb'); log = []; out = pg.evaluate('([u,o])=>prepare(u,o)', [f"{url}/{c.get('file', k)}/model.glb", opt]); D = lambda s, t, n: np.frombuffer(base64.b64decode(s), t).reshape(-1, n)
            for m in out:
                if m['levels']: glb.put(m['mesh'], m['prim'], D(m['p'], '<f4', 3), D(m['n'], '<f4', 3), D(m['u'], '<f4', 2) if m['u'] else None, D(m['i'], '<u4', 1).ravel())
            if 'outline' in opt:
                for x in glb.g['nodes']:
                    if 'mesh' in x and re.search(opt['outline'], x.get('name', '')):
                        for j in range(len(glb.g['meshes'][x['mesh']]['primitives'])): round_outline(glb, x['mesh'], j, log)
            glb.save(d/'smooth.glb'); print(k, f"{sum(bool(m['levels']) for m in out)} of {len(out)} pieces rounded, {sum(m['old'] for m in out)/1e3:.0f}k -> {sum(m.get('tris', m['old']) for m in out)/1e3:.0f}k triangles, {(d/'smooth.glb').stat().st_size/1e6:.0f} MB", *log); print('   most bent:', [(m['name'][:20], round(m['bend'], 3), m['levels']) for m in sorted(out, key=lambda m: -m['bend'])[:7]])
        b.close()
    srv.shutdown()
if __name__ == '__main__': main(sys.argv[1:] or sorted(p.stem for p in (R/'library').glob('*.json') if json.loads(p.read_text('utf-8')).get('smooth') is not False))
