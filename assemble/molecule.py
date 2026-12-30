"""Turns a cloud of atoms into a smooth body, the way molecules are drawn in textbooks. Lengths are in ångström (a tenth of a nanometre)."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes


class Skin:
    """The skin around a group of atoms. P, F = points and triangles; after thinning them, light() gives the direction of the surface and how deep in a crease each point is."""
    def __init__(self, X, step=4.5, blur=3.6, level=.021, wide=13.):
        X = np.asarray(X, float)
        self.step, self.lo = step, X.min(0) - 3.2 * wide * .5 - 2 * step
        n = np.ceil((X.max(0) + 3.2 * wide * .5 + 2 * step - self.lo) / step).astype(int) + 1
        q = (X - self.lo) / step
        i, f = np.floor(q).astype(int), q - np.floor(q)
        C = np.zeros(np.prod(n))
        for c in range(8):                                                                   # every atom is shared between the eight grid points around it
            o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
            w = np.prod(np.where(o, f, 1 - f), axis=1)
            C += np.bincount(np.ravel_multi_index((i + o).T, n), w, len(C))
        C = C.reshape(n) / step ** 3
        self.G, self.W = gaussian_filter(C, blur / step), gaussian_filter(C, wide / step)
        P, F, _, _ = marching_cubes(self.G, level)
        self.P, self.F = P * step + self.lo, F[:, ::-1].astype(int)
        v = np.einsum('ij,ij->i', self.P[self.F[:, 0]], np.cross(self.P[self.F[:, 1]], self.P[self.F[:, 2]])).sum()
        self.F = self.F if v > 0 else self.F[:, ::-1]

    def light(self, P):
        q = (P - self.lo).T / self.step
        g = -np.stack([map_coordinates(self.G, q + .5 * np.eye(3)[k][:, None], order=1) - map_coordinates(self.G, q - .5 * np.eye(3)[k][:, None], order=1) for k in range(3)], 1)
        t = np.clip((map_coordinates(self.W, q, order=1) / .05 - .3) / .5, 0, 1)
        return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9), 1 - .62 * t * t * (3 - 2 * t)


def rod(path, radius, r, density=.05, strands=3, pitch=130.):
    """Made-up atoms along a line, for parts nobody has measured atom by atom: a few strands wound around each other, thicker where the real thing is."""
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = int(s[-1] * density * np.pi * np.mean(radius(np.linspace(0, s[-1], 200)) ** 2))
    u = r.uniform(0, s[-1], n)
    c = np.stack([np.interp(u, s, path[:, k]) for k in range(3)], 1)
    k = np.clip(np.searchsorted(s, u) - 1, 0, len(path) - 2)
    t = path[k + 1] - path[k]
    t /= np.linalg.norm(t, axis=1)[:, None]
    a = np.cross(t, [.31, .22, .93])
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(t, a)
    R = radius(u)
    w = 2 * np.pi * (u / pitch + r.integers(0, strands, n) / strands)
    v = r.normal(size=(n, 3))
    v *= (r.random(n) ** (1 / 3) / np.linalg.norm(v, axis=1))[:, None]
    return c + (R * .5)[:, None] * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * b) + v * (R * .62)[:, None]


def tint(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
