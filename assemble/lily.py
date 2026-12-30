"""Cuts one scanned lily into petals, stamens, pistil, leaves and stem: python assemble/lily.py
The scan is by ffish.asia and free (CC0). It is one closed skin, so the cuts are made here, along the creases where the parts touch."""
import io, json, struct
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from kit import *

SRC = DOWN / 'bio/lily/model.glb'


def scan():
    """The first flower of the file: corner points, picture coordinates, triangles, and which picture each triangle uses."""
    b = SRC.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    g, B = json.loads(b[20:20 + n]), b[28 + n:]
    parent = {c: i for i, x in enumerate(g['nodes']) for c in x.get('children', [])}

    def read(i):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        w = k * int(t[2])
        return np.lib.stride_tricks.as_strided(np.frombuffer(B, np.uint8, offset=v.get('byteOffset', 0) + a.get('byteOffset', 0)), (a['count'], w), (v.get('byteStride') or w, 1)).copy().view(t).reshape(-1, k)
    P, U, F, T, at, pics = [], [], [], [], 0, {}
    for m in range(1, 9):
        q = g['meshes'][m]['primitives'][0]
        W, k = np.eye(4), next(i for i, x in enumerate(g['nodes']) if x.get('mesh') == m)
        while k is not None:
            W, k = np.array(g['nodes'][k].get('matrix', np.eye(4).ravel())).reshape(4, 4).T @ W, parent.get(k)
        p, f = read(q['attributes']['POSITION']), read(q['indices']).reshape(-1, 3).astype(int)
        tex = g['textures'][g['materials'][q['material']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
        if tex not in pics:
            v = g['bufferViews'][g['images'][tex]['bufferView']]
            pics[tex] = Image.open(io.BytesIO(B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')
        P.append(p @ W[:3, :3].T + W[:3, 3])
        U.append(read(q['attributes']['TEXCOORD_0']))
        F.append(f + at)
        T.append(np.full(len(f), tex))
        at += len(p)
    return np.vstack(P), np.vstack(U), np.vstack(F), np.concatenate(T), pics


def main():
    P0, U, F0, T, pics = scan()
    _, first, ix = np.unique(np.round(P0 / 1e-4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    U = U - np.floor(U)                                                                      # the picture repeats: use the first copy
    P, F = P0[first], ix.ravel()[F0]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F0, F, T = F0[ok], F[ok], T[ok]
    n = len(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, k], 3), n) for k in range(3)], 1)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.unique(np.sort(E, 1), axis=0)
    d = P[E[:, 1]] - P[E[:, 0]]
    L = np.linalg.norm(d, axis=1) + 1e-9
    dent = np.maximum(0, -np.einsum('ij,ij->i', N[E[:, 1]] - N[E[:, 0]], d) / L)              # how much the skin folds inward along an edge
    G = coo_matrix((L * (1 + 40 * dent ** 1.5), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr()
    near = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr()

    def bits(keep, least):
        """The separate pieces left when only these points are kept, biggest first."""
        i = np.where(keep)[0]
        _, l = connected_components(near[i][:, i], directed=False)
        s = np.bincount(l)
        return [i[l == k] for k in np.argsort(-s) if s[k] >= least]
    # the stem: slice by slice, the round thing closest to a line from the cut end to the flower
    line, c = [], None
    grid = np.stack(np.meshgrid(np.arange(-.5, .51, .025), np.arange(-.5, .51, .025), indexing='ij'), -1).reshape(-1, 2)
    for y in np.arange(-7.6, -.44, .08):
        k = (y + 7.65) / 7.15
        guide = np.array([-5.12 - 1.08 * k, -.2 * k])
        q = P[np.abs(P[:, 1] - y) < .05][:, [0, 2]]
        best = -1e9
        for g in grid + guide:
            r = np.linalg.norm(q - g, axis=1)
            a = np.arctan2(q[:, 1] - g[1], q[:, 0] - g[0])[(r > .07) & (r < .16)]
            full = len(np.unique((a * 16 / 2 / np.pi).astype(int)))
            v = full - .35 * np.abs(r[(r > .07) & (r < .16)] - .115).sum() / max(1, len(a)) * 60 - 6 * np.linalg.norm(g - guide) - (25 * np.linalg.norm(g - c) if c is not None else 0)
            if v > best:
                best, pick = v, g
        c = pick
        line.append(np.array([c[0], y, c[1]]))
    line = np.array(line)
    for _ in range(4):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    rs = np.min([np.linalg.norm(P - p, axis=1) for p in line[::2]], axis=0)
    top = line[-1]
    ax = np.array([-6.426, 2.405, .041]) - top                         # from there through the middle of the stamens
    ax /= np.linalg.norm(ax)
    h = (P - top) @ ax
    ra = np.linalg.norm(P - top - h[:, None] * ax, axis=1)
    label, names = np.full(n, -1), []

    def seed(name, i):
        label[i] = len(names)
        names.append(name)
    b2 = np.cross(ax, [0, 0, 1.])
    b2 /= np.linalg.norm(b2)
    b3 = np.cross(b2, ax)
    turn = lambda i: np.degrees(np.arctan2(((P[i] - top) @ b3).mean(), ((P[i] - top) @ b2).mean())) % 360
    for low in np.arange(1.3, 2.4, .04):                                                      # high enough that the six stamens and the pistil stand apart
        inner = [i for i in bits((h > low) & (ra < .16 + .33 * h), 250) if h[i].max() > 1.9 and np.median(ra[i]) < 1.05]
        if len(inner) >= 7:
            break
    print('top of the stem', top.round(2), 'axis', ax.round(2), [(len(i), h[i].min().round(2), h[i].max().round(2)) for i in inner])
    inner = [i for i in inner if h[i].max() > 1.9]
    pistil = max(range(len(inner)), key=lambda k: len(inner[k][(h[inner[k]] > low) & (h[inner[k]] < low + .5)]))
    print('inside the flower:', [(len(i), round(turn(i))) for i in inner], 'pistil', pistil)
    for k, i in enumerate(sorted((x for j, x in enumerate(inner) if j != pistil), key=turn)):
        seed(f'stamen_{k}', i)
    seed('pistil', inner[pistil])
    stamp = np.zeros(n, bool)
    stamp[np.concatenate(inner)] = True
    for r1 in np.arange(1., 2.6, .05):                                                         # far enough out, the six petals no longer touch
        lobes = bits((ra > r1) & (h > .9) & ~stamp, 2500)
        lobes = [i for i in lobes if h[i].mean() > 1.2 and (P[i][:, 1] > .4).all()]
        if len(lobes) >= 6:
            break
    print('petals apart from', round(r1, 2), [(len(i), round(turn(i))) for i in lobes])
    for k, i in enumerate(sorted(lobes[:6], key=turn)):
        seed(f'petal_{k}', i)
    leaves = [i for i in bits((rs > .27) & (h < 1.5) & (label < 0) & ~((h > -.12) & (ra < .5 + .9 * np.maximum(h, 0))), 900)]
    single = []
    for i in leaves:                                                                         # two leaves may touch near the stem: look further out
        for r1 in np.arange(.3, 1.3, .05):
            k = np.zeros(n, bool)
            k[i] = True
            two = bits(k & (rs > r1), 1200)
            if len(two) > 1:
                break
        single += two if len(two) > 1 else [i]
    leaves = single
    for k, i in enumerate(sorted(leaves, key=lambda i: P[i][:, 1].min())):
        seed(f'leaf_{k}', i)
    print('leaves', [(len(i), P[i][:, 1].min().round(1), P[i][:, 1].max().round(1)) for i in leaves])
    seed('stem', np.where((rs < .13) & (h < -.25))[0])
    # everything in the middle hangs together and stands clear of the petals
    room = np.where((h > .52) & (ra < .3 + .5 * np.maximum(0, h - .7)) & ~np.isin(label, [k for k, s in enumerate(names) if s[:4] == 'peta']))[0]
    _, l = connected_components(near[room][:, room], directed=False)
    room = room[np.isin(l, l[np.isin(room, inner[pistil])])]
    middle = np.zeros(n, bool)
    middle[room] = True
    kind = np.array([s[:4] for s in names])
    stalk = (rs < .185) & (h < -.02)
    label[stalk] = names.index('stem')
    foot = middle & (h < 1.02)                                                               # below this the stamens have grown together with the pistil
    label[foot] = names.index('pistil')
    # everything else goes to the part it is closest to, walking over the skin. Zone by zone, so that nothing crosses over.
    for zone, may in ((middle, ('stam', 'pist')), (~middle & (h > -.02), ('peta', 'leaf')), (~middle & (h <= -.02), ('leaf', 'stem'))):
        i = np.where(zone)[0]
        s = np.where((label[i] >= 0) & np.isin(kind[np.maximum(label[i], 0)], may))[0]
        _, _, who = dijkstra(G[i][:, i], directed=False, indices=s, return_predecessors=True, min_only=True)
        label[i] = np.where(who >= 0, label[i[np.maximum(who, 0)]], -1)
    both = (near + near.T).tocsr()
    for _ in range(14):                                                                      # smooths the zigzag of the cuts: every point follows most of its neighbours
        votes = both @ coo_matrix((np.ones(n), (np.arange(n), label + 1)), shape=(n, len(names) + 1)).tocsr()
        votes = votes + coo_matrix((np.full(n, 1.1), (np.arange(n), label + 1)), shape=votes.shape).tocsr()
        label = np.asarray(votes.argmax(1)).ravel() - 1
    f = np.sort(label[F], 1)[:, 1]
    M = Model()
    mats = {t: M.mat(f'scan_{t}', '#ffffff', 0., .5, image=pics[t]) for t in pics}
    say = lambda X: (X - [line[0][0], line[0][1], line[0][2]]) * 100
    for k, name in enumerate(names):
        m = f == k
        if not m.any():
            continue
        # keep the biggest piece and drop crumbs
        i = np.unique(F[m])
        pos = np.full(n, -1)
        pos[i] = np.arange(len(i))
        e = pos[np.vstack([F[m][:, [0, 1]], F[m][:, [1, 2]]])]
        _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(i),) * 2), directed=False)
        big = np.argmax(np.bincount(l))
        m[m] = l[pos[F[m][:, 0]]] == big
        for t in pics:
            q = m & (T == t)
            if q.any():
                u, j = np.unique(F0[q], return_inverse=True)
                M.add(name, mats[t], say(P0[u]), N[ix.ravel()[u]], j.reshape(-1, 3), uv=U[u])
        # close the cut with a lid in the colour of its edge
        d_ = np.vstack([np.c_[F[m][:, a], F[m][:, b], F0[m][:, a], T[m]] for a, b in ((0, 1), (1, 2), (2, 0))])
        code = d_[:, 0] * n + d_[:, 1]
        edge = d_[~np.isin(code, d_[:, 1] * n + d_[:, 0])]
        if len(edge) > 2:
            idx = np.unique(edge[:, :2])
            p2 = np.full(n, -1)
            p2[idx] = np.arange(len(idx))
            _, l = connected_components(coo_matrix((np.ones(len(edge)), (p2[edge[:, 0]], p2[edge[:, 1]])), shape=(len(idx),) * 2), directed=False)
            for c_ in range(l.max() + 1):
                e = edge[l[p2[edge[:, 0]]] == c_]
                if len(e) < 3 or np.ptp(P[e[:, 0]], axis=0).max() > .4:                       # long open edges stay open, a lid would show
                    continue
                mid = P[e[:, 0]].mean(0)
                A, B_, C_ = P[e[:, 1]], P[e[:, 0]], np.repeat(mid[None], len(e), 0)
                V = np.stack([A, B_, C_], 1).reshape(-1, 3)
                nn = np.cross(B_ - A, C_ - A).sum(0)
                one = e[len(e) // 2]                                                         # one colour for the whole lid
                M.add(name, mats[one[3]], say(V), np.tile(nn / (np.linalg.norm(nn) + 1e-12), (len(V), 1)), np.arange(len(V)).reshape(-1, 3), uv=np.repeat(U[one[2]][None], len(V), 0))
        ang = np.degrees(np.arctan2((P[F[m]].mean((0, 1)) - top)[2], (P[F[m]].mean((0, 1)) - top)[0]))
        print(f'{name}: {m.sum()} triangles, direction {ang:.0f}')
    out = DOWN / 'teardown-models/lily'
    out.mkdir(exist_ok=True)
    print(M.save(out / 'model.glb'), M.box())


if __name__ == '__main__':
    main()
