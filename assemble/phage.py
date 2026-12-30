"""Builds the virus T4 from its measured atoms: python assemble/phage.py
Head: Protein Data Bank 7VS5. Neck, tail and baseplate: 9MKB. Ends of the long legs: 4UXE and 2XGF. All free (CC0).
Made here, because nobody has measured them atom by atom: how the DNA is wound up (its length is real) and the middle of the long legs."""
import json
from scipy.spatial import cKDTree
from kit import *
from molecule import Skin, rod, tint
from slim import slim

D = DOWN / 'bio/phage'
COLOR = {'hex': '#6d8fc4', 'soc': '#d8dfea', 'corner': '#e0a33c', 'dna': '#d9583c', 'portal': '#b04a86', 'neck': '#d77f9e', 'collar': '#8a5bb5', 'whisk': '#9fce8c', 'cap': '#e6b84d', 'sheathA': '#3f9c8d', 'sheathB': '#8cc9a8', 'tube': '#e3c25a',
         'gp6': '#a8434a', 'gp7': '#d06a4c', 'gp8': '#e79a68', 'gp10': '#7b4aa0', 'gp11': '#c9a2df', 'gp53': '#5d6db8', 'gp25': '#f0c9a0', 'gp9': '#4d86c6', 'gp12': '#e58fae', 'spike': '#dfe5ea', 'needle': '#f5d76e', 'hub': '#b9c94f', 'plug': '#6fa35c', 'leg': '#93a7c9', 'legend': '#5672ad', 'foot': '#e8c26a'}


def turn(X, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.asarray(X) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]])


def chains(z, ent):
    m = z['ent'] == ent
    u, first, ix = np.unique(z['chain'][m], return_index=True, return_inverse=True)
    X = z['X'][m].astype(float)
    return [X[ix == k] for k in np.argsort(first)]


def close(L, n):
    """Puts together the n chains that sit closest to each other."""
    C, left, out = np.array([x.mean(0) for x in L]), list(range(len(L))), []
    while left:
        i = max(left, key=lambda i: np.linalg.norm(C[i, :2]))
        d = sorted(left, key=lambda j: np.linalg.norm(C[j] - C[i]))[:n]
        out.append(d)
        left = [j for j in left if j not in d]
    return out


def spool(R0, R, total):
    """Winds the DNA up in layers, like thread on a spool, until all of it is in."""
    def wind(gap):
        out, i = [], 0
        while True:
            r = gap * .55 + gap * .866 * i
            z = np.linspace(-700, 700, 2801)
            ok = np.hypot(r, z) < R0(np.arctan2(z, r))
            if not ok.any():
                break
            lo, hi = z[ok].min(), z[ok].max()
            n = max(1, (hi - lo) / gap)
            m = int(n * 2 * np.pi / min(.42, 52 / r)) + 2
            a = np.linspace(0, n * 2 * np.pi, m)
            h = np.linspace(lo, hi, m)
            out.append(np.c_[r * np.cos(a + i), r * np.sin(a + i), h if i % 2 == 0 else h[::-1]])
            i += 1
        P = np.vstack(out[::-1])
        d = np.linalg.norm(P, axis=1)[:, None] + 1e-9
        P = P * (R(P / d) / R0(np.arctan2(P[:, 2], np.hypot(P[:, 0], P[:, 1]))))[:, None]
        for _ in range(2):
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        return P, np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    a, b = 18., 40.
    for _ in range(16):
        g = (a + b) / 2
        a, b = (g, b) if wind(g)[1] > total else (a, g)
    P, L = wind(g)
    print(f'DNA: {L / 1e4:.1f} thousandths of a millimetre, {g:.1f} ångström between the turns')
    return P


def thread(P, r, sides=6):
    """A thin tube along a line. Also gives, for every point, where around the thread it is and how far along, for drawing the two strands."""
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    a = np.cross(t, P / (np.linalg.norm(P, axis=1)[:, None] + 1e-9))
    a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9
    b = np.cross(t, a)
    w = np.arange(sides) / sides * 2 * np.pi
    N = np.cos(w)[None, :, None] * a[:, None] + np.sin(w)[None, :, None] * b[:, None]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    Q = np.stack([np.broadcast_to(np.cos(w), N.shape[:2]), np.broadcast_to(np.sin(w), N.shape[:2]), np.broadcast_to(s[:, None], N.shape[:2])], 2)
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing='ij')
    A, B, C, E = i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + j, (i + 1) * sides + (j + 1) % sides
    F = np.vstack([np.stack([A, B, C], -1).reshape(-1, 3), np.stack([B, E, C], -1).reshape(-1, 3)])
    V = (P[:, None] + r * N).reshape(-1, 3)
    n = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]) @ N.reshape(-1, 3)[F[0, 0]]
    return V, N.reshape(-1, 3), F if n > 0 else F[:, ::-1], Q.reshape(-1, 3)


def main():
    head, tail, r = np.load(D / '7VS5.npz', allow_pickle=True), np.load(D / '9MKB.npz', allow_pickle=True), np.random.default_rng(7)
    axis = np.array([323.03, 323.2, 0])
    T = {e: [x - axis for x in chains(tail, e)] for e in range(1, 32)}
    H = {e: chains(head, e) for e in (1, 2, 3)}
    hexes = [H[1][i:i + 6] for i in range(0, 186, 6)]
    # the tail's file holds a few tiles of the head as well: use them to put the head in place
    own = np.array([x.mean(0) for x in T[6]])
    near = np.array([turn(x.mean(0), 72 * k) for h in hexes for x in h for k in range(5)])
    near = near[near[:, 2] > 300]
    best = min(((np.minimum(cKDTree(turn(near, a) + [0, 0, d]).query(own)[0], 60).mean(), a, d) for a in np.arange(0, 72, 2) for d in np.arange(-900, -650, 6)))
    for w in (1, .3, .1):
        best = min(((np.minimum(cKDTree(turn(near, best[1] + a * w) + [0, 0, best[2] + d * w]).query(own)[0], 60).mean(), best[1] + a * w, best[2] + d * w) for a in np.arange(-3, 3.1, .5) for d in np.arange(-8, 8.1, 1)))
    print('head on tail: off by %.1f ångström, turned %.1f degrees, moved %.1f' % best)
    place = lambda X, k=0: turn(X, best[1] + 72 * k) + [0, 0, best[2]]
    jobs = []                                                                                # piece, atoms, triangles, colours of the chains, how often around, step

    def add(name, L, want, colors, times=1, **k):
        jobs.append((name, L, want, colors, times, k))
    socs = np.array([x.mean(0) for x in H[3]])
    allc = np.array([turn(np.vstack(h).mean(0), 72 * k) for h in hexes for k in range(5)])
    mine = {}
    for x, c in zip(H[3], socs):                                                             # every clamp goes with the tile it sits on
        j = np.argmin(np.linalg.norm(allc - c, axis=1))
        mine.setdefault(j // 5, []).append(turn(x, -72 * (j % 5)))
    for i, h in enumerate(hexes):
        add(f'tile_{i}', [place(x) for x in h], 2900, ['hex'] * 6, 5)
        add(f'tile_{i}', [place(x) for x in mine.get(i, [])], 230 * len(mine.get(i, [])), ['soc'] * 9, 5)
    add('corner_0', [place(x) for x in H[2][:5]], 2600, ['corner'] * 5, 5)
    add('corner_1', [place(x) for x in H[2][5:10]], 2600, ['corner'] * 5, 5)
    add('corner_2', [place(turn(H[2][10], 72 * k)) for k in range(5)], 2600, ['corner'] * 5)
    add('portal', T[5], 11000, ['portal'] * 12)
    add('neck', T[7], 6500, ['neck'] * 12)
    add('collar', T[1], 4200, ['collar'] * 6)
    add('whiskers', T[4], 9000, ['whisk'] * 36, blur=3.)
    add('cap', T[8] + T[9], 6500, ['cap'] * 12)
    ang = lambda X: np.degrees(np.arctan2(X[:, 1].mean(), X[:, 0].mean()))
    C = np.array([x.mean(0) for x in T[2]])
    ring = np.unique(np.round((C[:, 2] - C[:, 2].min()) / 12), return_inverse=True)[1]
    a0 = np.degrees(np.angle(np.exp(6j * np.radians([ang(x) for x, k in zip(T[2], ring) if k == ring.max()])).mean())) / 6
    # each strand of the sleeve winds around the tube once: colour them in turn. The sleeve itself opens in six slices.
    twist = 17.2
    for x, k in zip(T[2], ring):
        strand = int(np.round((ang(x) - a0 + twist * (ring.max() - k)) / 60)) % 6 if ring.max() else 0
        back = int(np.round((ang(x) - a0 - twist * (ring.max() - k)) / 60)) % 6
        add(f'sheath_{int(np.floor((ang(x) + 30) / 60)) % 6}', [x], 1750, ['sheathB' if back % 2 else 'sheathA'])
    for x in T[3]:
        add('tube', [x], 560, ['tube'])
    slice_ = lambda L: int(np.floor((ang(np.vstack(L)) + 30) / 60)) % 6
    for e, n, c, want in ((18, 2, 'gp6', 3600), (16, 1, 'gp7', 5200), (17, 2, 'gp8', 3000), (15, 3, 'gp10', 4600), (23, 1, 'gp53', 1200), (24, 1, 'gp25', 900)):
        for g in close(T[e], n):
            L = [T[e][j] for j in g]
            add(f'wedge_{slice_(L)}', L, want, [c] * n)
    for g in close(T[14], 3):
        add(f'cover_{slice_([T[14][j] for j in g])}', [T[14][j] for j in g], 2600, ['gp11'] * 3)
    for g in close(T[13], 3):
        add(f'hip_{slice_([T[13][j] for j in g])}', [T[13][j] for j in g], 3200, ['gp9'] * 3)
    for g in close(T[12], 3):
        add(f'claw_{slice_([T[12][j] for j in g])}', [T[12][j] for j in g], 4200, ['gp12'] * 3, blur=3.)
    add('spike', T[19], 7000, ['spike'] * 3, blur=3., step=3.6)
    add('spike', T[20], 900, ['needle'], blur=2.6, step=3)
    add('hub', T[21], 3600, ['hub'] * 3)
    add('hub', T[25] + T[26], 6500, ['plug'] * 12)
    # the long legs: hip, up to the knee, down to the foot
    hip = max(close(T[13], 3), key=lambda g: np.vstack([T[13][j] for j in g])[:, 0].mean())
    A = np.vstack([T[13][j] for j in hip]).mean(0)
    u = np.array([A[0], A[1], 0]) / np.hypot(*A[:2])
    A = A + u * 26 - [0, 0, 14]
    knee = A + 700 * (np.cos(np.radians(31)) * u - np.sin(np.radians(31)) * np.array([0, 0, 1]))
    drop = 1150 - knee[2]
    foot = knee + drop * np.array([0, 0, 1]) + np.sqrt(720 ** 2 - drop ** 2) * u

    def along(name, a, b, flip):                                                             # lays a measured end piece along the leg
        z = np.load(D / f'{name}.npz', allow_pickle=True)
        X = np.vstack(chains(z, 1)).astype(float)
        c = X.mean(0)
        w = np.linalg.eigh(np.cov((X - c).T))[1][:, ::-1]
        w[:, 2] = np.cross(w[:, 0], w[:, 1])
        last = np.array([x[-30:].mean(0) for x in chains(z, 1)]).mean(0)
        if (last - c) @ w[:, 0] < 0:
            w[:, 0], w[:, 1] = -w[:, 0], -w[:, 1]
        d = (b - a) / np.linalg.norm(b - a)
        e = np.cross(d, [.3, .5, .8])
        e /= np.linalg.norm(e)
        Y = (X - c) @ w
        return Y @ np.stack([d, e, np.cross(d, e)]), np.ptp(Y[:, 0]), d

    bead = lambda at, big, w=16.: lambda s: 15.5 + sum((b - 15.5) * np.exp(-((s - p) / w) ** 2) for p, b in zip(at, big))
    X, L1, d = along('4UXE', A, knee, False)
    end1 = X + knee - d * (L1 * .5 + 4)
    Y, L2, d2 = along('2XGF', knee, foot, False)
    end2 = Y + foot - d2 * L2 * .5
    top = np.linspace(A, knee - d * (L1 - 12), 40) + np.outer(np.sin(np.linspace(0, 6, 40)) * 5, np.cross(d, u))
    low = np.linspace(knee - d2 * 14, foot - d2 * (L2 - 12), 40) + np.outer(np.sin(np.linspace(1, 8, 40)) * 5, np.cross(d2, u))
    for k in range(6):
        t = [turn(x, 60 * k) for x in (rod(top, bead([6, 150, 290, 330, 470], [27, 21, 23, 24, 22]), r), end1, rod(low, bead([14, 75, 128, 180, 235, 290, 345, 400, 455], [31, 26, 27, 25, 26, 25, 26, 27, 25]), r), end2)]
        n = slice_([t[0]])
        add(f'leg_{n}', [t[0]], 2600, ['leg'])
        add(f'leg_{n}', [t[1]], 1500, ['legend'])
        add(f'leg_{n}', [t[2]], 3000, ['leg'])
        add(f'leg_{n}', [t[3]], 1500, ['foot'], blur=2.8, step=3.6)
    jobs = [j for j in jobs if j[1]]
    skins = [Skin(np.vstack(L), **k) for _, L, _, _, _, k in jobs]
    thin = slim([(s.P, s.F) for s in skins], [j[2] for j in jobs])
    M = Model()
    M.mat('protein', '#ffffff', 0., .5)
    M.mat('dna', '#ffffff', 0., .45)
    say = lambda P: np.c_[P[:, 0], -P[:, 2], P[:, 1]]
    seen = {}
    for (name, L, _, colors, times, _), s, (P, F) in zip(jobs, skins, thin):
        N, deep = s.light(P)
        who = cKDTree(np.vstack([x[::4] for x in L])).query(P)[1]
        who = np.repeat(np.arange(len(L)), [len(x[::4]) for x in L])[who]
        seen[name] = seen.get(name, 0) + 1
        c = np.array([tint(COLOR[colors[k]]) * (1 + .07 * ((k + seen[name]) % 3 - 1)) for k in range(len(L))])[who] * deep[:, None]
        for k in range(times):
            M.add(name if times == 1 else f'{name}_{k}', 'protein', say(turn(P, 72 * k)), say(turn(N, 72 * k)), F, extra={'COLOR_0': np.clip(np.c_[c ** 2.2, np.ones(len(c))], 0, 1), '_FIBRE': say(P)})
    # the room inside the head, seen from its middle: how far it is to the wall in every direction
    W = np.vstack([turn(x[::3], 72 * k) for h in hexes for x in h for k in range(5)])
    d = np.linalg.norm(W, axis=1)
    U = W / d[:, None]
    g = np.random.default_rng(1).normal(size=(2500, 3))
    g /= np.linalg.norm(g, axis=1)[:, None]
    tree = cKDTree(U)
    wall = np.array([np.percentile(d[i], 2) if len(i) else 450 for i in tree.query_ball_point(g, .11)]) - 15
    gt = cKDTree(g)
    R = lambda v: (lambda e, i: (wall[i] / (e + .04)).sum(1) / (1 / (e + .04)).sum(1))(*gt.query(v, k=10))
    lat = np.linspace(-np.pi / 2, np.pi / 2, 61)
    prof = np.array([np.mean(R(np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a) * np.ones(24)])) for a in lat for b in [np.arange(24) / 24 * 2 * np.pi]])
    P = spool(lambda a: np.interp(a, lat, prof), R, 168903 * 3.4)
    V, N, F, Q = thread(P, 10.5)
    V, N = place(V), turn(N, best[1])
    shade_ = np.clip(1.02 - .3 * (np.repeat(np.linalg.norm(P, axis=1), 6) < 0), 0, 1)
    M.add('dna', 'dna', say(V), say(N), F, extra={'COLOR_0': np.c_[np.tile(tint(COLOR['dna']) ** 2.2, (len(V), 1)) * shade_[:, None], np.ones(len(V))], '_FIBRE': Q})
    out = DOWN / 'teardown-models/phage'
    out.mkdir(exist_ok=True)
    print(M.save(out / 'model.glb'), M.box())


if __name__ == '__main__':
    main()
