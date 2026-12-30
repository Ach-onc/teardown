"""Makes a model smaller without changing how it looks: the same point is stored once, picture coordinates go when there is no picture, and the lot is zipped."""
import gzip, sys, numpy as np
from prepare import Glb, T, SRC

def pack(src):
    glb = Glb(src); g = glb.g; mats = g.get('materials', [])
    def pictures(x): return 'index' in x or any(pictures(v) for v in x.values() if isinstance(v, dict))
    for mesh in g.get('meshes', []):
        for q in mesh['primitives']:
            at = q['attributes']
            if q.get('targets') or q.get('mode', 4) != 4 or 'indices' not in q or any('bufferView' not in g['accessors'][i] or 'sparse' in g['accessors'][i] for i in [*at.values(), q['indices']]): continue
            if 'material' in q and not pictures(mats[q['material']]): at = {k: v for k, v in at.items() if not k.startswith(('TEXCOORD', 'TANGENT'))}
            data = {k: np.ascontiguousarray(glb.read(i)) for k, i in at.items()}; idx = glb.read(q['indices']).ravel().astype(np.int64); raw = np.hstack([v.view(np.uint8).reshape(len(v), -1) for v in data.values()])[idx]
            _, first, ix = np.unique(raw.view(np.dtype((np.void, raw.shape[1]))).ravel(), return_index=True, return_inverse=True); order = np.argsort(first); rank = np.empty(len(order), np.int64); rank[order] = np.arange(len(order))   # in the order they are drawn, which is kinder to the graphics card
            pick = idx[first[order]]; ix = rank[ix.ravel()].reshape(-1, 3); ix = ix[(ix[:, 0] != ix[:, 1]) & (ix[:, 1] != ix[:, 2]) & (ix[:, 0] != ix[:, 2])]
            if not len(ix): continue
            def put(arr, a, target): g['bufferViews'].append({'buffer': 0, 'byteLength': arr.nbytes, 'target': target}); glb.new[len(g['bufferViews'])-1] = arr.tobytes(); g['accessors'].append({**{k: v for k, v in a.items() if k in ('componentType', 'type', 'normalized', 'min', 'max')}, 'count': len(arr), 'bufferView': len(g['bufferViews'])-1}); return len(g['accessors'])-1
            q['attributes'] = {}
            for k, v in data.items():
                w = v[pick]; pad = -w.dtype.itemsize*w.shape[1] % 4                      # every point has to start on a multiple of four
                if pad: q['attributes'][k] = at[k]
                else: q['attributes'][k] = put(w, g['accessors'][at[k]], 34962)
            if any(q['attributes'][k] == at[k] for k in data): q['attributes'] = at; continue
            small = len(pick) < 65535; q['indices'] = put(ix.reshape(-1, 1).astype('<u2' if small else '<u4'), {'componentType': 5123 if small else 5125, 'type': 'SCALAR'}, 34963)
    class Out:
        def write_bytes(s, b): s.b = b
    o = Out(); glb.save(o); return o.b, gzip.compress(o.b, 7, mtime=0)

if __name__ == '__main__':
    for k in sys.argv[1:]: f = SRC/k/'smooth.glb'; f = f if f.exists() else SRC/k/'model.glb'; a, b = pack(f); print(k, f'{f.stat().st_size/1e6:.1f} MB -> {len(a)/1e6:.1f} -> {len(b)/1e6:.1f} zipped')
