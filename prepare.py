"""Gets a downloaded model ready, once: splits it into real parts (card.cut), rounds off blocky curves (card.smooth), and writes smooth.glb next to model.glb. python prepare.py [model ...]   (the original file is never changed)"""
import base64, http.server, json, os, pathlib, re, struct, subprocess, sys, threading
import numpy as np
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent; SRC = R.parent/'downloads'/'teardown-models'; T = {5121: ('<u1', 1), 5123: ('<u2', 2), 5125: ('<u4', 4), 5126: ('<f4', 4), 5120: ('<i1', 1), 5122: ('<i2', 2)}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

class Glb:
    def __init__(s, f):
        b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; s.g = json.loads(b[20:20+n]); s.b = b[28+n:]; s.new = {}
    def read(s, i):
        a = s.g['accessors'][i]; v = s.g['bufferViews'][a['bufferView']]; t, z = T[a['componentType']]; k = K[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', z*k); raw = np.frombuffer(s.new[a['bufferView']], np.uint8) if a['bufferView'] in s.new else np.frombuffer(s.b, np.uint8, min(st*a['count'], len(s.b)-o), o)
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

def turn(q): x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def pieces(glb, path=False):
    """Every mesh in the file: its name (or the names of all the groups it sits in, when path is on), where it stands in the world, which mesh it is, and the bones that hold it if it has any."""
    g, out, at = glb.g, [], {}
    def go(i, m, names):
        n = g['nodes'][i]; l = np.eye(4)
        if 'matrix' in n: l = np.array(n['matrix'], float).reshape(4, 4).T
        else: l[:3, :3] = turn(n.get('rotation', [0, 0, 0, 1]))*np.array(n.get('scale', [1, 1, 1])); l[:3, 3] = n.get('translation', [0, 0, 0])
        w = at[i] = m@l; names = names+[n.get('name', '')]
        if 'mesh' in n: out.append(([x for x in names if x and not x.startswith('Object_')][-1:] or ['piece'], w, n['mesh'], n.get('skin'), '/'.join(x for x in names if x)))
        for c in n.get('children', []): go(c, w, names)
    for r in g['scenes'][g.get('scene', 0)]['nodes']: go(r, np.eye(4), [])
    bones = [np.array([at[j]@b.reshape(4, 4).T for j, b in zip(k['joints'], glb.read(k['inverseBindMatrices']).astype(float))]) for k in g.get('skins', [])]
    return [(n[0] if not path else p, w, m, None if k is None else bones[k]) for n, w, m, k, p in out]
def loose(P, F):
    """Which bit each triangle belongs to: triangles that share a corner are the same bit."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round((P-P.min(0))/max(1e-9, np.ptp(P, 0).max())*2e5), axis=0, return_inverse=True); e = inv.ravel()[F]; n = e.max()+1; return connected_components(coo_matrix((np.ones(len(e)*2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), (n, n)), False)[1][e[:, 0]]
def true_circle(P, N, uv, F, scale=1):
    """A disk drawn with too few corners: split its triangles, then push the points between the corners out onto the real circle."""
    for _ in range(2):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); U, ix = np.unique(E, axis=0, return_inverse=True); ix = ix.ravel(); n = len(P); a, b, c = (ix[k*len(F):(k+1)*len(F)]+n for k in range(3)); P = np.vstack([P, (P[U[:, 0]]+P[U[:, 1]])/2]); N = np.vstack([N, N[U[:, 0]]+N[U[:, 1]]]); uv = {k: np.vstack([v, (v[U[:, 0]]+v[U[:, 1]])/2]) for k, v in uv.items()}; F = np.vstack([np.c_[F[:, 0], a, c], np.c_[a, F[:, 1], b], np.c_[c, b, F[:, 2]], np.c_[a, b, c]])
    ax = int(np.argmin(np.ptp(P, 0))); o = [i for i in range(3) if i != ax]; m = (P[:, o].min(0)+P[:, o].max(0))/2; q = P[:, o]-m; r = np.hypot(*q.T); t = np.arctan2(q[:, 1], q[:, 0]); k = np.sort(np.unique(np.round(t[r > r.max()*.9985], 3))); k = k[np.r_[True, np.diff(k) > .03]]; k = np.r_[k, k[0]+2*np.pi]
    i = np.searchsorted(k, np.where(t < k[0]-1e-3, t+2*np.pi, t)+1e-4)-1; i = np.clip(i, 0, len(k)-2); h = (k[i+1]-k[i])/2; tt = np.where(t < k[0]-1e-3, t+2*np.pi, t); f = np.cos(h)/np.cos(np.clip(tt-(k[i]+h), -h, h)); P = P.copy(); P[:, o] = m+q/f[:, None]*scale
    N = N/(np.linalg.norm(N, axis=1)[:, None]+1e-30); side = np.abs(N[:, ax]) < .9; flat = np.linalg.norm(N[:, o], axis=1); u = q/(r[:, None]+1e-30); s = np.sign((N[:, o]*u).sum(1)); N = N.copy(); N[np.ix_(side, o)] = (u*(s*flat)[:, None])[side]; return P, N, uv, F, len(k)-1
def painted(glb):
    """Some models carry their colours in the points and not in the materials (card.paint). Make a material out of every colour, so the rest works as usual."""
    g = glb.g; mats = g.setdefault('materials', []); have = {}
    for m in g['meshes']:
        new = []
        for q in m['primitives']:
            if 'COLOR_0' not in q['attributes']: new.append(q); continue
            i = q['attributes'].pop('COLOR_0'); c = glb.read(i)[:, :3].astype(float)/{5126: 1, 5121: 255, 5123: 65535}[g['accessors'][i]['componentType']]
            F = glb.read(q['indices']).reshape(-1, 3) if 'indices' in q else np.arange(len(c)//3*3).reshape(-1, 3); U, ix = np.unique(np.round(c[F[:, 0]], 2), axis=0, return_inverse=True)
            for k, u in enumerate(U):
                n = 'paint_'+'_'.join(f'{round(x*100):02d}' for x in u)
                if n not in have: have[n] = len(mats); mats.append({'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*map(float, u), 1], 'metallicFactor': 0, 'roughnessFactor': .5}})
                new.append({**q, 'attributes': dict(q['attributes']), 'indices': glb.add(F[ix.ravel() == k].astype('<u4').reshape(-1, 1), 'SCALAR', 34963), 'material': have[n]})
        m['primitives'] = new
def bits_of(glb, path=False):
    """Takes every mesh to bits. geo = the points, bits = (which geo, its triangles, piece, colour, lowest corner, highest corner)."""
    g = glb.g; bits = []; geo = []
    for name, w, m, bones in pieces(glb, path):
        for q in g['meshes'][m]['primitives']:
            if q.get('mode', 4) != 4: continue
            A = q['attributes']; P = glb.read(A['POSITION']).astype(float); F = glb.read(q['indices']).reshape(-1, 3).astype(int) if 'indices' in q else np.arange(len(P)//3*3).reshape(-1, 3); N = glb.read(A['NORMAL']).astype(float)@np.linalg.inv(w[:3, :3]) if 'NORMAL' in A else np.zeros_like(P)
            if bones is not None and 'JOINTS_0' in A: W = glb.read(A['WEIGHTS_0']).astype(float); W /= W.sum(1)[:, None]; M = (bones[glb.read(A['JOINTS_0']).astype(int)]*W[:, :, None, None]).sum(1); P = np.einsum('nij,nj->ni', M[:, :3, :3], P)+M[:, :3, 3]; N = np.einsum('nij,nj->ni', M[:, :3, :3], glb.read(A['NORMAL']).astype(float))
            else: P = P@w[:3, :3].T+w[:3, 3]
            N /= np.linalg.norm(N, axis=1)[:, None]+1e-30
            if np.linalg.det(w[:3, :3]) < 0: F = F[:, ::-1]
            uv = {k: glb.read(v).astype('<f4') for k, v in A.items() if k.startswith('TEXCOORD') and g['accessors'][v]['componentType'] == 5126}; col = g['materials'][q['material']].get('name', '') if 'material' in q else ''; l = loose(P, F); geo.append((P, N, uv, F, q.get('material')))
            order = np.argsort(l, kind='stable'); st = np.r_[0, np.where(np.diff(l[order]))[0]+1, len(l)]
            for a, b in zip(st[:-1], st[1:]): f = order[a:b]; v = P[F[f].ravel()]; bits.append((len(geo)-1, f, name, col, v.min(0), v.max(0)))
    return geo, bits
def gild(glb, match):
    """Turn lemon yellow into the colour of real gold, inside the pictures of the materials that match."""
    import io; from PIL import Image
    g = glb.g; ims = {g['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source'] for m in g['materials'] if re.search(match, m.get('name', '')) and 'baseColorTexture' in m.get('pbrMetallicRoughness', {})}
    for i in ims:
        v = g['bufferViews'][g['images'][i]['bufferView']]; a = np.asarray(Image.open(io.BytesIO(glb.b[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']])).convert('RGB')).astype(float)
        r, y, b = a.T; k = np.clip((np.minimum(r, y)-b)/np.maximum(r, 40)*1.8-.45, 0, 1).T[..., None]; gold = np.array([214, 160, 78])*(.25+.75*a.max(2, keepdims=True)/255)          # how yellow is this dot
        f = io.BytesIO(); Image.fromarray((a*(1-k)+gold*k).clip(0, 255).astype('u1')).save(f, 'JPEG', quality=93); g['bufferViews'].append({'buffer': 0, 'byteLength': len(f.getvalue())}); glb.new[len(g['bufferViews'])-1] = f.getvalue(); g['images'][i] = {'bufferView': len(g['bufferViews'])-1, 'mimeType': 'image/jpeg'}
def pads(glb, out, geo, rules):
    """Chips are often painted on their board as well. Where one gets lifted off, paint the rows of solder pads you would really find under it.
    A rule: on = the board, under = the chips, rows = how many pads along the short side, color = the board's own colour there.
    Or: on = the board, bare = a colour of it, above = a height in % along axis: everything of that colour above it gets plain lacquer (color)."""
    import io; from PIL import Image, ImageDraw
    g = glb.g; todo = {}
    for r in [r for r in rules if 'bare' in r]:                        # some boards have one picture for both sides: keep it below this height, plain lacquer above
        for k in [k for k in out if re.search(r['on'], k)]:
            for gi in list(out[k]):
                P, N, uv, F, mat = geo[gi]
                if mat is None or not re.search(r['bare'], g['materials'][mat].get('name', '')): continue
                fs = np.concatenate(out[k][gi]); up = P[F[fs]][:, :, 'xyz'.index(r['axis'])].min(1) > r['above']
                if up.any(): g['materials'].append({'name': 'bare', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*[(int(r['color'][i:i+2], 16)/255)**2.2 for i in (1, 3, 5)], 1], 'metallicFactor': 0, 'roughnessFactor': .4}}); geo.append((P, N, {}, F, len(g['materials'])-1)); out[k][gi] = [fs[~up]]; out[k][len(geo)-1] = [fs[up]]
    rules = [r for r in rules if 'bare' not in r]
    for r in rules:
        on = next(k for k in out if re.search(r['on'], k)); gi = max(out[on], key=lambda k: sum(map(len, out[on][k]))); P, N, uv, F, mat = geo[gi]; F = F[np.concatenate(out[on][gi])]; ax = int(np.argmin(np.ptp(P[np.unique(F)], 0))); o = [i for i in range(3) if i != ax]
        for k in out:
            if not re.search(r['under'], k): continue
            Q = np.vstack([geo[i][0][geo[i][3][np.concatenate(f)].ravel()] for i, f in out[k].items()]); lo, hi = Q.min(0), Q.max(0); side = np.sign(((lo+hi)/2-P[np.unique(F)].mean(0))[ax]); face = F[(N[F][:, :, ax]*side > .9).all(1)]; T3 = P[face]; big = np.argmax(np.linalg.norm(np.cross(T3[:, 1]-T3[:, 0], T3[:, 2]-T3[:, 0]), axis=1)); v = face[big]; A = np.linalg.solve(np.c_[P[v][:, o], np.ones(3)], uv['TEXCOORD_0'][v].astype(float)); todo.setdefault((on, gi), []).append((A, lo[o], hi[o], r))
    for (on, gi), jobs in todo.items():                                # the board gets a picture of its own, the chips keep the old one
        P, N, uv, F, mat = geo[gi]; M = json.loads(json.dumps(g['materials'][mat])); tx = dict(g['textures'][M['pbrMetallicRoughness']['baseColorTexture']['index']]); im = tx['source']; v = g['bufferViews'][g['images'][im]['bufferView']]; I = Image.open(io.BytesIO(glb.b[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']])).convert('RGB'); big = I.resize((I.width*2, I.height*2), Image.LANCZOS); d = ImageDraw.Draw(big); sz = np.array(big.size)
        for A, lo, hi, r in jobs:
            at = lambda x, y: tuple((np.array([x, y, 1])@A)*sz); m = (lo+hi)/2; h = (hi-lo)/2*1.03; d.polygon([at(m[0]+a*h[0], m[1]+b*h[1]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], fill=r['color']); n = r.get('rows', 8); step = min(hi-lo)*.8/(n-1); c = [int(round(x)) for x in (hi-lo)*.8/step]; w = np.linalg.norm(np.array(at(m[0]+step, m[1]))-at(*m))*.27
            for i in range(c[0]+1):
                for j in range(c[1]+1):
                    if r.get('gap') and abs(i-c[0]/2) < r['gap'] and abs(j-c[1]/2) < c[1]*.5+1: continue
                    x, y = at(m[0]+(i-c[0]/2)*step, m[1]+(j-c[1]/2)*step); d.ellipse([x-w, y-w, x+w, y+w], fill=r.get('pad', '#c9b27c'))
        f = io.BytesIO(); big.save(f, 'JPEG', quality=93); g['bufferViews'].append({'buffer': 0, 'byteLength': len(f.getvalue())}); glb.new[len(g['bufferViews'])-1] = f.getvalue(); g['images'].append({'bufferView': len(g['bufferViews'])-1, 'mimeType': 'image/jpeg'}); tx['source'] = len(g['images'])-1; g['textures'].append(tx); M['pbrMetallicRoughness']['baseColorTexture']['index'] = len(g['textures'])-1; g['materials'].append(M); geo.append((P, N, uv, F, len(g['materials'])-1)); out[on][len(geo)-1] = out[on].pop(gi)
def cut(src, dst, rules, under=[], paint=False, gold=None, bare=None, path=False):
    """Many models are glued together by colour instead of by part. This takes them to bits and sorts the bits into parts.
    A rule: to = the part's name, of = what the piece or its colour is called, at = [x0, x1, y0, y1, z0, z1] where the middle of the bit is and big = [least, most] its longest side
    (both in % of the longest side of the model, measured from its middle; size = [x0, x1, y0, y1, z0, z1] when each direction matters), each = number them, so that every bit is a piece of its own, round = it should be a perfect circle (1, or a bit less to make it fit), drop = leave it out,
    turn = [axis, degrees] and put = [x, y, z]: turn the whole part and move its middle there, for models that show a piece lying next to its place."""
    glb = Glb(src); g = glb.g; painted(glb) if paint else None; geo, bits = bits_of(glb, path)
    lo = np.array([b[4] for b in bits]).min(0); hi = np.array([b[5] for b in bits]).max(0); S = (hi-lo).max(); mid = (lo+hi)/2; out = {}; tally = {}
    fits = lambda r, name, col, c, a, b: re.search(r['of'], name+' '+col) and ('at' not in r or all(r['at'][2*i] <= c[i] <= r['at'][2*i+1] for i in range(3))) and ('big' not in r or r['big'][0] <= (b-a).max()/S*100 <= r['big'][1]) and ('size' not in r or all(r['size'][2*i] <= ((b-a)/S*100)[i] <= r['size'][2*i+1] for i in range(3)))
    pick = [next((r for r in rules if fits(r, name, col, ((a+b)/2-mid)/S*100, a, b)), {}) for _, _, name, col, a, b in bits]
    for r in rules:                                                    # lay a part back where it belongs: turn = [axis, degrees], put = where its middle goes
        if 'put' not in r: continue
        mine = [i for i, q in enumerate(pick) if q is r]
        if not mine: continue
        c = (np.min([bits[i][4] for i in mine], 0)+np.max([bits[i][5] for i in mine], 0))/2; ax, deg = r.get('turn', ['x', 0]); w = np.radians(deg); i, j = [(1, 2), (2, 0), (0, 1)]['xyz'.index(ax)]; M = np.eye(3); M[i, i] = M[j, j] = np.cos(w); M[i, j] = -np.sin(w); M[j, i] = np.sin(w); new = {}
        for k in mine:
            gi, f, name, col, a, b = bits[k]
            if gi not in new: P, N, uv, F, mat = geo[gi]; geo.append(((P-c)@M.T+mid+np.array(r['put'])*S/100, N@M.T, uv, F, mat)); new[gi] = len(geo)-1
            v = geo[new[gi]][0][geo[gi][3][f].ravel()]; bits[k] = (new[gi], f, name, col, v.min(0), v.max(0))
    for (gi, f, name, col, a, b), r in zip(bits, pick):
        c = ((a+b)/2-mid)/S*100
        if r.get('drop'): continue
        to = r.get('to') or re.sub(r'\W+', '_', name+'__'+col)
        if r.get('each'):                                              # the same place counts as the same one, so a bit in two colours stays together
            seen = tally.setdefault(to, []); k = next((i for i, x in enumerate(seen) if np.abs(x-c).max() < r['each']), None)
            if k is None: seen.append(c); k = len(seen)-1
            to += f'_{k+1}'
        if r.get('round') and len(f) > 60: P, N, uv, F, mat = geo[gi]; use, ix = np.unique(F[f].ravel(), return_inverse=True); P2, N2, uv2, F2, n = true_circle(P[use], N[use], {k: v[use] for k, v in uv.items()}, ix.reshape(-1, 3), float(r['round'])); geo.append((P2, N2, uv2, F2, mat)); gi = len(geo)-1; f = np.arange(len(F2))
        out.setdefault(to, {}).setdefault(gi, []).append(f)
    if gold: gild(glb, gold)
    if bare: import bare as b2; b2.redraw(glb, out, geo, bare)
    pads(glb, out, geo, [{**r, 'above': mid['xyz'.index(r['axis'])]+r['above']*S/100} if 'bare' in r else r for r in under]); g['meshes'] = []; g['nodes'] = []; [g.pop(k, 0) for k in ('animations', 'skins', 'cameras')]
    for to, by in out.items():
        prims = []; same = {}
        for gi, fs in by.items():                                      # one mesh per colour, not one per bit: every mesh costs the graphics card time
            P, N, uv, F, mat = geo[gi]; use, ix = np.unique(F[np.concatenate(fs)].ravel(), return_inverse=True); same.setdefault((mat, tuple(sorted(uv))), []).append((P[use]-mid, N[use], {k: v[use] for k, v in uv.items()}, ix.ravel()))
        for (mat, keys), parts in same.items():
            at = np.r_[0, np.cumsum([len(p[0]) for p in parts])]; q = {'attributes': {'POSITION': glb.add(np.vstack([p[0] for p in parts]).astype('<f4'), 'VEC3', 34962), 'NORMAL': glb.add(np.vstack([p[1] for p in parts]).astype('<f4'), 'VEC3', 34962), **{k: glb.add(np.vstack([p[2][k] for p in parts]).astype('<f4'), 'VEC2', 34962) for k in keys}}, 'indices': glb.add(np.concatenate([p[3]+o for p, o in zip(parts, at)]).astype('<u4').reshape(-1, 1), 'SCALAR', 34963)}
            if mat is not None: q['material'] = mat
            prims.append(q)
        g['nodes'].append({'name': to, 'mesh': len(g['meshes'])}); g['meshes'].append({'name': to, 'primitives': prims})
    g['scenes'] = [{'nodes': list(range(len(g['nodes'])))}]; g['scene'] = 0; glb.save(dst); return {k: sum(len(f) for fs in v.values() for f in fs) for k, v in out.items()}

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
            c = json.loads((R/'library'/f'{k}.json').read_text('utf-8')); opt = c.get('smooth', {}); d = SRC/c.get('file', k); f = 'model.glb'
            if 'cut' in c: f = 'cut.glb'; got = cut(d/'model.glb', d/f, c['cut'], c.get('pads', []), c.get('paint'), c.get('gild'), c.get('bare'), c.get('path', False)); print(k, 'cut into', len(got), 'pieces:', ', '.join(f'{a} {b}' for a, b in got.items()))
            if opt is False: (d/'smooth.glb').write_bytes((d/f).read_bytes()); continue
            glb = Glb(d/f); log = []; out = pg.evaluate('([u,o])=>prepare(u,o)', [f"{url}/{c.get('file', k)}/{f}", opt]); D = lambda s, t, n: np.frombuffer(base64.b64decode(s), t).reshape(-1, n)
            for m in out:
                if m['levels']: glb.put(m['mesh'], m['prim'], D(m['p'], '<f4', 3), D(m['n'], '<f4', 3), D(m['u'], '<f4', 2) if m['u'] else None, D(m['i'], '<u4', 1).ravel())
            if 'outline' in opt:
                for x in glb.g['nodes']:
                    if 'mesh' in x and re.search(opt['outline'], x.get('name', '')):
                        for j in range(len(glb.g['meshes'][x['mesh']]['primitives'])): round_outline(glb, x['mesh'], j, log)
            glb.save(d/'smooth.glb'); print(k, f"{sum(bool(m['levels']) for m in out)} of {len(out)} pieces rounded, {sum(m['old'] for m in out)/1e3:.0f}k -> {sum(m.get('tris', m['old']) for m in out)/1e3:.0f}k triangles, {(d/'smooth.glb').stat().st_size/1e6:.0f} MB", *log); print('   most bent:', [(m['name'][:20], round(m['bend'], 3), m['levels']) for m in sorted(out, key=lambda m: -m['bend'])[:7]])
        b.close()
    srv.shutdown()
if __name__ == '__main__': main(sys.argv[1:] or sorted(p.stem for p in (R/'library').glob('*.json') if (lambda c: 'cut' in c or c.get('smooth') is not False)(json.loads(p.read_text('utf-8')))))
