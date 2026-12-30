"""Builds a whole bacterium, molecule by molecule: python assemble/bacterium.py
From the model by Maritan, Autin, Karr, Covert, Olson and Goodsell (2022, MIT licence): the shape of every kind of molecule and the place of every copy.
Made here: a skin around each kind of molecule, the colours, and the membrane as a smooth double layer (theirs has every fat molecule)."""
import csv, re, zipfile
from scipy.ndimage import map_coordinates
from kit import *
from molecule import Skin, tint
from phage import thread
from slim import slim

D = DOWN / 'bio/bacterium'
R0 = 1518.33                                                                                 # middle of the membrane, in ångström
JOB = {'metabolism': 'enzymes', 'translation': 'spares', 'RNA synthesis/maturation': 'readers', 'DNA replication/maintenance': 'readers', 'transcription': 'readers', 'cytokinesis/motility': 'readers',
       'protein folding/maturation': 'folders', 'protein transport/singaling': 'folders'}
COLOR = {'enzymes': ['#3f78b8', '#5b9bd0', '#2f5f9c', '#7ab6d8', '#4a86a8'], 'ribosomes': ['#8250a8', '#9a66bd', '#6e4296'], 'spares': ['#b992d6', '#a27bc4', '#cdaee2'], 'trna': ['#f0a3b4', '#ec8ea6'],
         'readers': ['#d9a43a', '#e8c062', '#c4872c', '#dfb14e'], 'folders': ['#d5703a', '#e58f56', '#bf5a2c'], 'unknown': ['#b9b4a8', '#a09a8e', '#cfcabd'], 'pumps': ['#3f9a6e', '#5fb585', '#2e7f5c', '#7cc79a', '#4aa58c'], 'dna': '#d9583c', 'rna': '#e56f8e', 'lipid': '#b3a263', 'tail': '#a99a5c'}


def load():
    """Reads the 250 MB text once and keeps a small version of it."""
    if (D / 'cell.npz').exists():
        return np.load(D / 'cell.npz')
    f = zipfile.ZipFile(D / 'cellpack_atom_instances_1189_curated.zip')
    b = f.read(f.namelist()[0])

    def after(tag):
        i = b.index(b'\n', b.index(tag)) + 1
        j = b.find(b'\n#', i)
        return b[i:j if j > 0 else len(b)]
    names = {int(q[1]): q[3] for q in (re.match(r"\. \. (\d+) \. (\S+) '([^']*)'", l) for l in after(b'_entity.pdbx_ec').decode().splitlines()) if q}
    A = np.array(after(b'_atom_site.pdbx_PDB_model_num').split()).reshape(-1, 21)
    asym, ix = np.unique(np.char.decode(A[:, 6]), return_inverse=True)
    o = np.argsort(ix, kind='stable')
    start = np.r_[0, np.cumsum(np.bincount(ix))]
    rows = [re.sub(r"'[^']*'", 'x', l).split() for l in after(b'_pdbx_struct_oper_list.vector[3]').decode().splitlines()]
    row = {int(r[0]): i for i, r in enumerate(rows)}
    pos, gi = {a: i for i, a in enumerate(asym)}, []
    for l in after(b'_pdbx_struct_assembly_gen.asym_id_list').decode().splitlines():
        q = re.match(r"1 '\(([^)]*)\)' (\S+)", l)
        for u in q[1].split(',') if q and q[2] in pos else []:
            a = u.split('-')
            gi += [(row[k], pos[q[2]]) for k in range(int(a[0]), int(a[-1]) + 1)]
    np.savez(D / 'cell.npz', X=A[o][:, [10, 11, 12]].astype('f4'), start=start, asym=asym, ent=A[o][start[:-1], 7].astype(int), M=np.array([[float(x) for x in r[4:16]] for r in rows]).reshape(-1, 3, 4), gi=np.array(gi), names=np.array([names.get(k, '') for k in range(700)]))
    return np.load(D / 'cell.npz')


def shell(side):
    """Half of the membrane, cut open so that both layers of fat show at the edge."""
    out = []
    for r, na, nb, way in ((R0 + 25, 84, 230, 1), (R0 - 25, 60, 170, -1)):
        a, b = np.linspace(0, np.pi / 2, na), np.arange(nb) / nb * 2 * np.pi
        A, B = [x.ravel() for x in np.meshgrid(a, b, indexing='ij')]
        N = np.c_[np.cos(A) * side, np.sin(A) * np.cos(B), np.sin(A) * np.sin(B)]
        i, j = [x.ravel() for x in np.meshgrid(np.arange(na - 1), np.arange(nb), indexing='ij')]
        q = lambda i, j: i * nb + j % nb
        out.append((N * r, N * way, np.vstack([np.c_[q(i, j), q(i + 1, j), q(i + 1, j + 1)], np.c_[q(i, j), q(i + 1, j + 1), q(i, j + 1)]])[:, ::side * way], np.ones(len(N)), np.zeros((len(N), 3))))
    b = np.arange(231) / 230 * 2 * np.pi
    ring = [np.c_[np.zeros(231), r * np.cos(b), r * np.sin(b)] for r in (R0 - 25, R0 + 25)]
    i = np.arange(230)
    out.append((np.vstack(ring), np.tile([-side, 0., 0.], (462, 1)), np.vstack([np.c_[i, i + 1, i + 232], np.c_[i, i + 232, i + 231]])[:, ::-side], np.zeros(462), np.c_[np.r_[b, b] * R0, np.repeat([-25., 25.], 231), np.zeros(462)]))
    return out


def pebble():
    """An even ball of 60 triangles."""
    g = (1 + 5 ** .5) / 2
    P = np.array([(a, b * g, 0) for a in (-1, 1) for b in (-1, 1)] + [(0, a, b * g) for a in (-1, 1) for b in (-1, 1)] + [(b * g, 0, a) for a in (-1, 1) for b in (-1, 1)], float)
    F = [(i, j, k) for i in range(12) for j in range(i) for k in range(j) if max(np.linalg.norm(P[i] - P[j]), np.linalg.norm(P[j] - P[k]), np.linalg.norm(P[i] - P[k])) < 2.1]
    F = np.array([f if np.linalg.det(P[list(f)]) > 0 else f[::-1] for f in F])
    Q = np.vstack([P, P[F].mean(1)])
    return Q / np.linalg.norm(Q, axis=1)[:, None], np.vstack([np.c_[F[:, k], F[:, (k + 1) % 3], 12 + np.arange(20)] for k in range(3)])


def near_first(P, cell=110):
    """An order in which neighbours come together. The page looks for what is under the cursor block by block, and this keeps the blocks small."""
    q = np.clip((P - P.min(0)) // cell, 0, 63).astype(int)
    code = sum(((q[:, a] >> b) & 1) << (3 * b + a) for a in range(3) for b in range(6))
    return np.argsort(code, kind='stable')


def wrap(s, X, ball):
    """Pulls an even ball tight around a molecule. Rounder than thinning a finished skin down to so few triangles."""
    c = X.mean(0)
    w, V = np.linalg.eigh(np.cov((X - c).T))
    d = ball[0] * np.sqrt(w)[None] @ V.T
    d = d / np.linalg.norm(d, axis=1)[:, None]
    far = np.linspace(0, np.ptp(X, axis=0).max(), 90)
    g = map_coordinates(s.G, ((c + d[:, None] * far[None, :, None] - s.lo) / s.step).reshape(-1, 3).T, order=1).reshape(len(d), -1) > .014
    r = far[np.where(g.any(1), g.shape[1] - 1 - np.argmax(g[:, ::-1], axis=1), 0)]
    e = np.vstack([ball[1][:, [0, 1]], ball[1][:, [1, 2]], ball[1][:, [2, 0]]])
    r = .55 * r + .45 * np.bincount(e[:, 0], r[e[:, 1]], len(d)) / np.bincount(e[:, 0], minlength=len(d))      # and evens it out
    return c + d * np.maximum(r, 5)[:, None], ball[1] if np.linalg.det(V) > 0 else ball[1][:, ::-1]


def main():
    z, r = load(), np.random.default_rng(3)
    X, start, M_, gi = z['X'].astype(float), z['start'], z['M'], z['gi']
    name = [n for n in z['names'][z['ent']]]
    short = [n.split('.')[-1] for n in name]
    job = {q['name']: q['cluster_function'] for q in csv.DictReader(open(D / 'function.csv', encoding='utf-8-sig'))}
    n = np.bincount(gi[:, 1], minlength=len(name))
    where = []
    for k, s in enumerate(short):
        g = 'pumps' if '.surface.' in name[k] else 'ribosomes' if s.startswith('RIBOSOME') else 'trna' if s.startswith('tRNA') else 'rna' if s == 'RNA' else JOB.get(job.get(s), 'unknown')
        where.append(g)
    atoms = [X[start[k]:start[k + 1]] for k in range(len(name))]
    size = np.array([np.sqrt(((a - a.mean(0)) ** 2).sum(1).mean()) for a in atoms])
    use = [k for k in range(len(name)) if where[k] != 'rna' and n[k]]
    w = (size / 20) ** 1.45
    want = np.clip(w * 23, 20, 900) * np.array([5 if g == 'ribosomes' else 1 for g in where])
    print(sum(n[k] for k in use), 'proteins and machines,', int(sum(n[k] * want[k] for k in use)), 'triangles for them')
    skins = [Skin(atoms[k], step=np.clip(size[k] / 3.2, 5, 11), blur=np.clip(size[k] / 4, 4.5, 9), level=.014, wide=max(13, size[k] * .6)) for k in use]
    thin = slim([(s.P, s.F) for s in skins], want[use].astype(int))
    ball = pebble()
    M = Model()
    for m in ('protein', 'dna', 'lipid'):
        M.mat(m, '#ffffff', 0., .5)
    for c, (k, s, (P, F)) in enumerate(zip(use, skins, thin)):
        T = M_[gi[gi[:, 1] == k, 0]]
        g = where[k]
        base = tint(COLOR[g][c % len(COLOR[g])])
        fine = wrap(s, atoms[k], ball) if size[k] < 34 else (P, F)
        away = np.linalg.norm(T[:, :, 3], axis=1) > 1100                                      # the ones deep inside are hidden behind others: they stay rough
        for side, near in ((-1, 1), (1, 1)) if g == 'pumps' else ((0, 0), (0, 1)):
            P, F = fine if near else thin[c]
            N, deep = s.light(P)
            t = T[np.sign(T[:, 0, 3] + 1e-9) == side] if side else T[away == bool(near)]
            if not len(t):
                continue
            Q = np.einsum('nij,vj->nvi', t[:, :, :3], P) + t[:, None, :, 3]
            V = np.einsum('nij,vj->nvi', t[:, :, :3], N)
            col = base * (1 + r.normal(0, .07, (len(t), 1, 1))) * (.35 + .65 * deep[None, :, None])
            f = (F[None] + np.arange(len(t))[:, None, None] * len(P)).reshape(-1, 3)
            M.add(g + {0: '', -1: '_left', 1: '_right'}[side], 'protein', Q.reshape(-1, 3), V.reshape(-1, 3), f, extra={'COLOR_0': np.clip(np.c_[(np.broadcast_to(col, Q.shape) ** 2.2).reshape(-1, 3), np.ones(Q.shape[0] * Q.shape[1])], 0, 1)})
    # the threads: the file has them as short straight pieces, in order
    at = M_[:, :, 3]
    dna = at[28244:86244]
    cut = int(np.argmax(np.linalg.norm(np.diff(dna, axis=0), axis=1))) + 1
    rna = at[np.sort(gi[gi[:, 1] == short.index('RNA'), 0])]
    brk = np.r_[0, np.where(np.linalg.norm(np.diff(rna, axis=0), axis=1) > 60)[0] + 1, len(rna)]
    for what, lines, rad, sides in (('dna', [dna[:cut:2], dna[cut::2]], 11., 3), ('rna', [rna[a:b] for a, b in zip(brk, brk[1:])], 8., 3)):
        for L in lines:
            if len(L) < 4:
                continue
            P, N, F, Q = thread(L, rad, sides)
            deep = np.clip(1.15 - .5 * (1 - np.linalg.norm(P, axis=1) / 1500), .4, 1)
            M.add(what, 'dna', P, N, F, extra={'COLOR_0': np.clip(np.c_[tint(COLOR[what]) ** 2.2 * (1 + r.normal(0, .05)) * deep[:, None], np.ones(len(P))], 0, 1), '_FIBRE': Q})
    print('DNA:', len(dna) * 10, 'letters;', len(brk) - 1, 'messages of RNA')
    for side, s in ((-1, 'left'), (1, 'right')):
        for P, N, F, a, q in shell(side):
            M.add(f'membrane_{s}', 'lipid', P, N, F, extra={'COLOR_0': np.c_[np.tile(tint(COLOR['lipid']) ** 2.2, (len(P), 1)), a], '_FIBRE': q})
    for m in M.parts.values():
        for k, shapes in m.items():                                                           # one shape for each piece, with neighbours together
            at = np.cumsum([0] + [len(s[0]) for s in shapes])
            P, N = np.vstack([s[0] for s in shapes]), np.vstack([s[1] for s in shapes])
            F = np.vstack([s[2] + a for s, a in zip(shapes, at)])
            extra = {n: np.vstack([s[4].get(n, np.zeros((len(s[0]), 3))) for s in shapes]) for n in {n for s in shapes for n in s[4]}}
            m[k] = [(P, N, F[near_first(P[F].mean(1))], None, extra)]
    out = DOWN / 'teardown-models/bacterium'
    out.mkdir(exist_ok=True)
    print(M.save(out / 'model.glb'), M.box())
    for p, m in M.parts.items():
        print('  ', p, sum(len(x[2]) for v in m.values() for x in v))


if __name__ == '__main__':
    main()
