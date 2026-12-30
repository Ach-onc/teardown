"""Cuts three small patches out of measured or modelled structures, for the last step of the zoom: python assemble/atoms.py
Protein: the shell of the virus T4 (Protein Data Bank 7VS5, CC0). Fat and DNA: the bacterium model of Maritan and others (MIT)."""
import base64, pathlib
import numpy as np
from scipy.spatial import cKDTree
from kit import DOWN
from phage import turn
from bacterium import load

OUT = pathlib.Path(__file__).resolve().parent.parent / 'src/measured.js'


def pack(X, kind):
    """Positions in nanometres and a kind per atom (0 grey, 1 white, 2 orange), as text."""
    return [base64.b64encode(np.round(X * 1000).astype('<i2').tobytes()).decode(), base64.b64encode(np.asarray(kind, 'u1').tobytes()).decode()]


def seen(X, deep=.45):
    """Only the atoms that can be seen from above, straight or at an angle."""
    keep = top_ones(X, deep)
    for a in np.arange(6) * np.pi / 3:
        d = np.array([np.cos(a) * .75, np.sin(a) * .75, .66])
        u = np.array([-np.sin(a), np.cos(a), 0])
        keep |= top_ones(X @ np.stack([u, np.cross(d, u), d], 1), .3)
    return keep


def top_ones(X, deep, cell=.22):
    i = np.floor((X[:, :2] + 12) / cell).astype(int)
    top = np.full((120, 120), -99.)
    np.maximum.at(top, (i[:, 0], i[:, 1]), X[:, 2])
    big = np.max([np.roll(top, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
    return X[:, 2] > np.minimum(top, big - .25)[i[:, 0], i[:, 1]] - deep


def protein():
    z = np.load(DOWN / 'bio/phage/7VS5.npz', allow_pickle=True)
    X, el, ch, res = z['X'].astype(float) / 10, z['el'].astype(str), z['chain'].astype(str), z['res']
    P = np.vstack([turn(X, 72 * k) for k in range(5)])
    el, tag = np.tile(el, 5), np.concatenate([np.char.add(np.char.add(ch, '_'), str(k)) for k in range(5)])
    res = np.tile(res, 5)
    best = (1e9,)
    r = np.random.default_rng(2)
    side = np.where((np.abs(P[:, 2]) < 25) & (np.hypot(P[:, 0], P[:, 1]) > 41))[0]
    tree = cKDTree(P)
    for i in r.choice(side, 260, replace=False):                                             # the flattest place, so that the picture is full
        q = P[tree.query_ball_point(P[i], 5)]
        n = P[i] * [1, 1, 0]
        n = n / np.linalg.norm(n)
        u = np.cross([0, 0, 1.], n)
        Y = (q - P[i]) @ np.stack([u, np.cross(n, u), n], 1)
        g = np.floor((Y[:, :2] + 5) / .5).astype(int)
        top = np.full((21, 21), -9.)
        np.maximum.at(top, (g[:, 0], g[:, 1]), Y[:, 2])
        a, b = np.meshgrid(np.arange(21) * .5 - 4.75, np.arange(21) * .5 - 4.75, indexing='ij')
        t = top[np.hypot(a, b) < 3.6]
        s = np.std(t) + .4 * np.ptp(t)
        if s < best[0]:
            best = (s, i, n, u, t.max())
    s, i, n, u, hi = best
    Y = (P - P[i]) @ np.stack([u, np.cross(n, u), n], 1) - [0, 0, hi]
    k = (np.hypot(Y[:, 0], Y[:, 1]) < 10) & (Y[:, 2] > -3.4) & (Y[:, 2] < 1.6)
    Y, el, tag, res = Y[k], el[k], tag[k], res[k]
    Z = Y * [-1, -1, 1] - [0, 0, 3.1]                                                       # the same again underneath, turned round, or you would look straight through the holes
    Y, el, tag, res = np.vstack([Y, Z]), np.tile(el, 2), np.r_[tag, np.char.add(tag, 'b')], np.tile(res, 2)
    k = seen(Y, .6)
    Y, el, tag, res = Y[k], el[k], tag[k], res[k]
    # one stretch of one chain in orange, near the middle
    c = np.argmin(np.hypot(Y[:, 0] - .2, Y[:, 1]) - .3 * Y[:, 2])
    same = np.where(tag == tag[c])[0]
    try:
        num = res.astype(int)
        hot = (tag == tag[c]) & (np.abs(num - num[c]) <= 7)
    except ValueError:
        hot = np.zeros(len(Y), bool)
        hot[same[np.argsort(np.linalg.norm(Y[same] - Y[c], axis=1))[:55]]] = True
    kind = np.where(np.isin(el, ['N', 'O']), 1, 0)
    kind[hot] = 2
    print('protein:', len(Y), 'atoms, height differences', round(s, 2), 'nm, orange', hot.sum(), 'elements', dict(zip(*np.unique(el, return_counts=True))))
    return pack(Y, kind)


def lipid():
    L = [l.split() for l in open(DOWN / 'bio/bacterium/lipid.cif', errors='replace') if l.startswith('ATOM')]
    X, who = np.array([[float(c) for c in l[10:13]] for l in L]) / 10, np.array([l[18] for l in L])
    k = np.hypot(X[:, 0], X[:, 1]) < 10
    X, who = X[k], who[k]
    X[:, 2] -= np.percentile(X[X[:, 2] > 0][:, 2], 99.5)
    k = X[:, 2] > -3.6
    X, who = X[k], who[k]
    c = np.argmax(np.where(np.hypot(X[:, 0] - .2, X[:, 1]) < .5, X[:, 2], -99))
    k = seen(X, .7) | (who == who[c])
    X, who = X[k], who[k]
    kind = np.where(X[:, 2] > -.42, 1, 0)                                                    # the heads, which like water
    kind[who == who[c]] = 2
    print('fat:', len(X), 'atoms, orange', (kind == 2).sum())
    return pack(X, kind)


def dna():
    z = load()
    out = []
    for k, a in enumerate(z['asym']):
        if a in ('NR0', 'NR1'):
            i = slice(z['start'][k], z['start'][k + 1])
            el = z['el'][i].astype(str)
            keep = el != 'H'
            X = z['X'][i][keep].astype(float) / 10
            out.append((X, np.where(np.char.find(z['atom'][i][keep].astype(str), "P") >= 0, 2, np.where(np.isin(el[keep], ['N', 'O']), 1, 0))))
            print(a, len(X), X.min(0).round(2), X.max(0).round(2))
    X, kind = np.vstack([o[0] for o in out]), np.concatenate([o[1] for o in out])
    X = X[:, [2, 0, 1]]                                                                      # lay it down: the thread runs along x
    X[:, 0] -= X[:, 0].mean()
    return pack(X, kind)


if __name__ == '__main__':
    P = dict(protein=protein(), lipid=lipid(), dna=dna())
    OUT.write_text('// Made by assemble/atoms.py: real atoms for the last step of the zoom, each as [positions in picometres, kinds].\n// The fat and the DNA come from the bacterium model, see mesoscope-licence.txt.\nexport const MEASURED = ' + repr(P).replace("'", '"').replace('"protein"', 'protein').replace('"lipid"', 'lipid').replace('"dna"', 'dna') + ';\n', encoding='utf-8')
    print(OUT.stat().st_size // 1024, 'KB')
