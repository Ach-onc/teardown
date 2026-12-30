"""Puts real factory files together into one model: collects shapes by part and material, and writes a GLB."""
import io, json, pathlib, struct, sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pcb
import prepare

DOWN = pathlib.Path(__file__).resolve().parents[2] / 'downloads'
sys.path.append(str(DOWN / 'step-reader'))                      # mapbox_earcut, which fills outlines


def move(P, N, rows, at):
    """rows = where the new x, y and z come from, such as ('-x', 'z', 'y'); at = millimetres to add."""
    M = np.zeros((3, 3))
    for i, r in enumerate(rows):
        M[i, 'xyz'.index(r[-1])] = -1 if r[0] == '-' else 1
    assert np.linalg.det(M) > 0, f'{rows} would mirror the part'
    return P @ M.T + at, None if N is None else N @ M.T


def shade(P, F, angle=32):
    """Soft across gentle bends, sharp across real edges."""
    t = P[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    size = np.linalg.norm(n, axis=1)
    ok = size > 1e-12
    F, t, n, size = F[ok], t[ok], n[ok], size[ok]
    n = n / size[:, None]
    _, ids = np.unique(np.round(t.reshape(-1, 3) / 1e-3).astype(np.int64), axis=0, return_inverse=True)
    ids = ids.ravel()
    face = np.repeat(np.arange(len(F)), 3)
    order = np.argsort(ids, kind='stable')
    start = np.r_[0, np.where(np.diff(ids[order]))[0] + 1, len(ids)]
    count = np.diff(start)
    pairs = np.repeat(count, count)                             # every corner against every other corner at the same spot
    a = np.repeat(order, pairs)
    base = np.repeat(np.repeat(start[:-1], count), pairs)
    step = np.arange(len(a)) - np.repeat(np.r_[0, np.cumsum(pairs)[:-1]], pairs)
    b = order[base + step]
    keep = (n[face[a]] * n[face[b]]).sum(1) > np.cos(np.radians(angle))
    N = np.zeros((len(ids), 3))
    np.add.at(N, a[keep], n[face[b[keep]]] * size[face[b[keep]], None])
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    return t.reshape(-1, 3), N, np.arange(len(ids)).reshape(-1, 3)


class Step:
    """A factory file that step2glb.py has already turned into triangles; in millimetres."""
    def __init__(self, path):
        g = prepare.Glb(pathlib.Path(path))
        self.color = [tuple(m['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1])[:3]) for m in g.g.get('materials', [])]
        self.faces = []
        for name, w, m, _ in prepare.pieces(g):
            for q in g.g['meshes'][m]['primitives']:
                if q.get('mode', 4) != 4:
                    continue
                P = g.read(q['attributes']['POSITION']).astype(float) @ w[:3, :3].T + w[:3, 3]
                F = g.read(q['indices']).reshape(-1, 3).astype(int)
                if 'NORMAL' in q['attributes']:
                    N = g.read(q['attributes']['NORMAL']).astype(float) @ np.linalg.inv(w[:3, :3])
                    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
                else:
                    P, N, F = shade(P * 1000, F)
                    P = P / 1000
                self.faces.append([name, q.get('material'), P * 1000, N, F])
        self.lo = np.array([f[2].min(0) for f in self.faces])
        self.hi = np.array([f[2].max(0) for f in self.faces])

    def join(self, pick):
        """The chosen faces as one shape."""
        P, N, F, n = [], [], [], 0
        for i in pick:
            _, _, p, m, f = self.faces[i]
            P.append(p), N.append(m), F.append(f + n)
            n += len(p)
        return np.vstack(P), np.vstack(N), np.vstack(F)

    def solids(self, pick):
        """Faces that touch belong to the same solid lump. Returns lists of faces, biggest lump first."""
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        pick = list(pick)
        if not pick:
            return []
        P = np.vstack([self.faces[i][2] for i in pick])
        who = np.repeat(np.arange(len(pick)), [len(self.faces[i][2]) for i in pick])
        _, ids = np.unique(np.round(P / 2e-3).astype(np.int64), axis=0, return_inverse=True)
        k = len(pick)
        n, lab = connected_components(coo_matrix((np.ones(len(ids)), (who, ids.ravel() + k)), (k + ids.max() + 1,) * 2), directed=False)
        out = {}
        for i, l in zip(pick, lab[:k]):
            out.setdefault(l, []).append(i)
        return sorted(out.values(), key=lambda s: -np.prod(self.hi[s].max(0) - self.lo[s].min(0) + .01))


def stl(path):
    b = pathlib.Path(path).read_bytes()
    if b[:5] == b'solid' and b'facet' in b[:400]:
        P = np.array([[float(v) for v in r.split()[1:]] for r in b.decode('latin1').splitlines() if r.strip().startswith('vertex')])
    else:
        n = struct.unpack('<I', b[80:84])[0]
        P = np.frombuffer(b[84:84 + n * 50], np.dtype([('n', '<f4', 3), ('v', '<f4', 9), ('a', '<u2')]), n)['v'].reshape(-1, 3).astype(float)
    return P, np.arange(len(P)).reshape(-1, 3)


def box(lo, hi, soft=0.):
    """A plain block with slightly rounded edges."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    P, F = [], []
    s = soft
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for side in (0, 1):
            q = np.zeros((4, 3))
            q[:, ax] = (lo, hi)[side][ax]
            for i, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                q[i, u] = (lo[u] + s, hi[u] - s)[a]
                q[i, v] = (lo[v] + s, hi[v] - s)[b]
            k = len(P) * 4
            P.append(q)
            F += [[k, k + 1, k + 2], [k, k + 2, k + 3]] if side else [[k, k + 2, k + 1], [k, k + 3, k + 2]]
    P = np.vstack(P)
    if s:
        from scipy.spatial import ConvexHull
        h = ConvexHull(P)
        F = np.array([t if np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), e[:3]) > 0 else t[::-1] for t, e in zip(h.simplices, h.equations)])
    return P, np.array(F)


def ball(c, r, n=64):
    a, b = np.meshgrid(np.linspace(0, np.pi, n // 2 + 1), np.linspace(0, 2 * np.pi, n + 1), indexing='ij')
    N = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    i = (np.arange(n // 2)[:, None] * (n + 1) + np.arange(n)).ravel()
    F = np.r_[np.c_[i, i + 1, i + n + 1], np.c_[i + 1, i + n + 2, i + n + 1]]
    return N * r + c, N, F


def tube(a, b, r, n=48, inner=0.):
    """A round rod along x from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    ring = np.stack([np.zeros(n), np.cos(t), np.sin(t)], 1)
    P = np.vstack([a + ring * r, b + ring * r, [a, b]])
    j = (np.arange(n) + 1) % n
    i = np.arange(n)
    F = np.r_[np.c_[i, j, i + n], np.c_[j, j + n, i + n], np.c_[j, i, np.full(n, 2 * n)], np.c_[i + n, j + n, np.full(n, 2 * n + 1)]]
    return P, F


class Model:
    def __init__(self):
        self.mats, self.parts = {}, {}

    def mat(self, name, color='#ffffff', metal=0., rough=.5, image=None, glow=0., opacity=1.):
        self.mats[name] = dict(color=color, metal=metal, rough=rough, image=image, glow=glow, opacity=opacity)
        return name

    def add(self, part, mat, P, N, F, uv=None, extra=None):
        """extra = more numbers per point, such as COLOR_0 (red, green, blue and one more, 0 to 1) or _FIBRE."""
        assert mat in self.mats, mat
        if N is None:
            P, N, F = shade(P, F) if uv is None else (P, None, F)
        self.parts.setdefault(part, {}).setdefault(mat, []).append((P, N, F, uv, extra))

    def box(self):
        P = np.vstack([p[0] for m in self.parts.values() for s in m.values() for p in s])
        return P.min(0).round(1), P.max(0).round(1)

    def save(self, path):
        g = dict(asset={'version': '2.0'}, scene=0, scenes=[{'nodes': []}], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], images=[], textures=[], samplers=[{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}])
        out = bytearray()

        def view(data, target=None):
            out.extend(b'\0' * (-len(out) % 4))
            g['bufferViews'].append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data), **({'target': target} if target else {})})
            out.extend(data)
            return len(g['bufferViews']) - 1

        def numbers(a, kind, target):
            a = np.ascontiguousarray(a)
            g['accessors'].append({'bufferView': view(a.tobytes(), target), 'componentType': 5126 if a.dtype.kind == 'f' else 5123 if a.dtype.itemsize == 2 else 5125, **({'normalized': True} if a.dtype.itemsize == 2 else {}), 'count': len(a), 'type': kind, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if kind == 'VEC3' else {})})
            return len(g['accessors']) - 1
        ids = {}
        for name, m in self.mats.items():
            c = [(int(m['color'][i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
            x = {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*c, m['opacity']], 'metallicFactor': m['metal'], 'roughnessFactor': m['rough']}}
            if m['opacity'] < 1:
                x['alphaMode'] = 'BLEND'
            if m['image'] is not None:
                f = io.BytesIO()
                m['image'].convert('RGB').save(f, 'JPEG', quality=90, subsampling=0)
                g['images'].append({'bufferView': view(f.getvalue()), 'mimeType': 'image/jpeg', 'name': name})
                g['textures'].append({'source': len(g['images']) - 1, 'sampler': 0})
                x['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(g['textures']) - 1}
                if m['glow']:
                    x['emissiveTexture'] = {'index': len(g['textures']) - 1}
                    x['emissiveFactor'] = [m['glow']] * 3
            ids[name] = len(g['materials'])
            g['materials'].append(x)
        for part, mats in self.parts.items():
            prims = []
            for mat, shapes in mats.items():
                n = np.cumsum([0] + [len(s[0]) for s in shapes])
                A = {'POSITION': numbers(np.vstack([s[0] for s in shapes]).astype('<f4') / 1000, 'VEC3', 34962), 'NORMAL': numbers(np.vstack([s[1] for s in shapes]).astype('<f4'), 'VEC3', 34962)}
                if shapes[0][3] is not None:
                    A['TEXCOORD_0'] = numbers(np.vstack([s[3] for s in shapes]).astype('<f4'), 'VEC2', 34962)
                for k in (shapes[0][4:] or [None])[0] or {}:
                    a = np.vstack([s[4][k] for s in shapes])
                    A[k] = numbers((a * 65535).round().astype('<u2') if k == 'COLOR_0' else a.astype('<f4'), f'VEC{a.shape[1]}', 34962)
                prims.append({'attributes': A, 'indices': numbers(np.vstack([s[2] + k for s, k in zip(shapes, n)]).astype('<u4').reshape(-1, 1), 'SCALAR', 34963), 'material': ids[mat]})
            g['meshes'].append({'name': part, 'primitives': prims})
            g['nodes'].append({'name': part, 'mesh': len(g['meshes']) - 1})
            g['scenes'][0]['nodes'].append(len(g['nodes']) - 1)
        out.extend(b'\0' * (-len(out) % 4))
        g['buffers'] = [{'byteLength': len(out)}]
        for k in ('samplers', 'textures', 'images'):
            if not g.get('images') and k in g or not g[k]:
                g.pop(k)
        j = json.dumps(g, separators=(',', ':')).encode()
        j += b' ' * (-len(j) % 4)
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out)
        return len(self.parts), sum(len(s[2]) for m in self.parts.values() for v in m.values() for s in v)


def footprints(board):
    """Every component on a board: what it is called, what it is, and the ground it covers."""
    out = []
    for q in board.tree[1:]:
        if q[0] not in ('module', 'footprint'):
            continue
        t = {a[1]: a[2] for a in q if isinstance(a, list) and a[0] == 'fp_text' and a[1] in ('reference', 'value')}
        t.update({a[1].lower(): a[2] for a in q if isinstance(a, list) and a[0] == 'property' and a[1] in ('Reference', 'Value')})
        x, y, *r = pcb.num(q, 'at')
        r = r[0] if r else 0
        pts = []
        for a in q:
            if isinstance(a, list) and a[0] == 'pad':
                p, e = pcb.num(a, 'at'), max(pcb.num(a, 'size')) / 2
                pts += [(p[0] - e, p[1] - e), (p[0] + e, p[1] + e)]
            if isinstance(a, list) and a[0] == 'fp_line' and pcb.get(a, 'layer')[0].endswith(('CrtYd', 'Fab')):
                pts += [pcb.num(a, 'start')[:2], pcb.num(a, 'end')[:2]]
        if pts:
            w = np.array([pcb.turn(*u, r) for u in pts]) + [x, y]
            out.append((t.get('reference', ''), t.get('value', ''), w.min(0), w.max(0), r))
    return out


def owners(board, step):
    """For every face of a finished board: which component it belongs to (-1 = none)."""
    c = (step.lo + step.hi) / 2 * [1, -1, 1]
    best, who = np.full(len(c), 1e9), np.full(len(c), -1)
    parts = footprints(board)
    for i, (_, _, lo, hi, _) in enumerate(parts):
        a = np.prod(hi - lo)
        k = ((c[:, :2] >= lo - .3) & (c[:, :2] <= hi + .3)).all(1) & (a < best)
        best[k], who[k] = a, i
    return parts, who


def spin(axis, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def seats(part, thick=1.6):
    """Where a footprint wants its 3D models: (file name, turn, shift) for each, in board millimetres with y up."""
    x, y, *r = pcb.num(part, 'at')
    r = r[0] if r else 0
    back = pcb.get(part, 'layer')[0].startswith('B')
    for m in part:
        if not isinstance(m, list) or m[0] != 'model':
            continue
        far = pcb.get(m, 'offset')
        o = np.array([float(v) for v in (far or pcb.get(m, 'at'))[0][1:]]) * (1 if far else 25.4)
        k = np.array([float(v) for v in pcb.get(m, 'scale')[0][1:]])
        a = [float(v) for v in pcb.get(m, 'rotate')[0][1:]]
        M = spin('z', -a[2]) @ spin('y', -a[1]) @ spin('x', -a[0]) @ np.diag(k)
        if back:                                                # the other side of the board: tipped over, top edge towards you
            F = spin('z', r) @ spin('x', 180)
            yield m[1], F @ M, F @ o + [x, -y, 0]
        else:
            F = spin('z', r)
            yield m[1], F @ M, F @ o + [x, -y, thick]


def paint_board(model, board, step, faces, name, sides, move_by, part, edge='#8d8a52'):
    """The bare board itself: its two faces carry the painted pictures, the rim shows the glass fibre."""
    x0, y0, x1, y1 = board.box
    for side, image in sides.items():
        model.mat(f'{name}_{side}', rough=.36, image=image)
    model.mat('board_rim', edge, rough=.6)
    for i in faces:
        _, _, P, N, F = step.faces[i]
        flat = np.ptp(P[:, 2]) < .01
        Q, M = move_by(P, N)
        if flat and abs(N[:, 2]).mean() > .9:
            uv = np.c_[(P[:, 0] - x0) / (x1 - x0), (-P[:, 1] - y0) / (y1 - y0)]
            model.add(part, f"{name}_{'F' if P[0, 2] > .5 else 'B'}", Q, M, F, uv)
        else:
            model.add(part, 'board_rim', Q, M, F)


class Marks:
    """Laser writing on top of chips: small dark labels, all in one picture."""
    def __init__(self, cell=(320, 320), cols=8, rows=8, ground=(27, 28, 30)):
        self.im, self.ground = Image.new('RGB', (cell[0] * cols, cell[1] * rows), ground), ground
        self.cell, self.cols, self.rows, self.n = cell, cols, rows, 0

    def quad(self, lo, hi, z, words, tall=False, ink=(128, 130, 129)):
        """A label lying on the rectangle lo-hi at height z. Returns the shape in board millimetres and its place in the picture."""
        from PIL import ImageDraw, ImageFont
        cx, cy = self.n % self.cols * self.cell[0], self.n // self.cols * self.cell[1]
        self.n += 1
        lo, hi = np.array(lo[:2], float), np.array(hi[:2], float)
        size = hi - lo
        w, h = (size[1], size[0]) if tall else size
        k = min(self.cell[0] / w, self.cell[1] / h) * .98
        W, H = round(w * k), round(h * k)
        tag = Image.new('RGB', (W, H), self.ground)
        d = ImageDraw.Draw(tag)
        px = min(H * .62 / len(words) / 1.15, W * .72 / max(1, max(len(s) for s in words)) / .56)
        f = ImageFont.truetype(pcb.FONT, max(8, int(px)))
        y = (H - len(words) * px * 1.15) / 2
        for s in words:
            d.text((W * .1, y), s, font=f, fill=ink)
            y += px * 1.15
        d.ellipse([W * .05, H * .97 - H * .09, W * .05 + H * .06, H * .97 - H * .03], outline=ink)
        self.im.paste(tag, (cx, cy))
        P = np.array([[lo[0], lo[1], z], [hi[0], lo[1], z], [hi[0], hi[1], z], [lo[0], hi[1], z]])
        u = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float)     # which corner of the label each corner gets
        if tall:
            u = np.array([[0, 0], [0, 1], [1, 1], [1, 0]], float)
        uv = (u * [W - 1, H - 1] + [cx, cy] + .5) / self.im.size
        return P, np.tile([0, 0, 1.], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), uv


def fit(A, B):
    """The turn and shift that lays the points A onto the points B (the same shape somewhere else)."""
    a, b = A.mean(0), B.mean(0)
    U, _, V = np.linalg.svd((A - a).T @ (B - b))
    R = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ V))]) @ V).T
    return R, b - R @ a


def sketch(w, h, pads, outlines=(), holes=(), seed=1, mask=(13, 62, 44), k=36, words=()):
    """A believable circuit board picture for boards whose real drawing is not public.
    All in millimetres from the top left: pads and outlines (x0, y0, x1, y1), holes (x, y, radius)."""
    from PIL import ImageDraw, ImageFont
    import random
    r = random.Random(seed)
    W, H = round(w * k), round(h * k)
    im = Image.new('RGB', (W, H), tuple(int(c * 1.22) for c in mask))
    d = ImageDraw.Draw(im)
    g = .25                                                     # the routing grid, in millimetres
    taken = np.zeros((int(w / g) + 2, int(h / g) + 2), int)
    for i, (a, b, c, e) in enumerate(pads):
        taken[max(0, int(a / g) - 1):int(c / g) + 2, max(0, int(b / g) - 1):int(e / g) + 2] = i + 1
    for x, y, q in holes:
        taken[max(0, int((x - q) / g) - 1):int((x + q) / g) + 2, max(0, int((y - q) / g) - 1):int((y + q) / g) + 2] = -1
    C = [((a + c) / 2, (b + e) / 2) for a, b, c, e in pads]
    tracks, vias = [], []

    def lay(p, q, own):
        (x0, y0), (x1, y1) = p, q
        dx, dy = x1 - x0, y1 - y0
        m = min(abs(dx), abs(dy))
        bend = (x0 + m * np.sign(dx), y0 + m * np.sign(dy)) if r.random() < .5 else (x1 - m * np.sign(dx), y1 - m * np.sign(dy))
        cells = set()
        for (ax, ay), (bx, by) in ((p, bend), (bend, q)):
            n = int(max(abs(bx - ax), abs(by - ay)) / g * 2) + 1
            for t in np.linspace(0, 1, n + 1):
                c = int((ax + (bx - ax) * t) / g), int((ay + (by - ay) * t) / g)
                if not (0 < c[0] < taken.shape[0] - 1 and 0 < c[1] < taken.shape[1] - 1) or taken[c] not in (0, *own):
                    return False
                cells.add(c)
        for c in cells:
            taken[c[0] - 1:c[0] + 2, c[1] - 1:c[1] + 2][taken[c[0] - 1:c[0] + 2, c[1] - 1:c[1] + 2] == 0] = own[0]
        tracks.append(((p, bend, q), r.choice((.16, .16, .16, .3))))
        return True
    for i, p in enumerate(C):
        near = sorted(range(len(C)), key=lambda j: np.hypot(C[j][0] - p[0], C[j][1] - p[1]))[1:14]
        r.shuffle(near)
        if not any(lay(p, C[j], (i + 1, j + 1)) for j in near[:9]):
            for _ in range(12):
                a, l = r.randrange(8) * np.pi / 4, r.uniform(.8, 3)
                v = p[0] + l * np.cos(a), p[1] + l * np.sin(a)
                if lay(p, v, (i + 1,)):
                    vias.append(v)
                    break
    for _ in range(int(w * h / 14)):
        p = r.uniform(1, w - 1), r.uniform(1, h - 1)
        if taken[int(p[0] / g), int(p[1] / g)] == 0:
            a, l = r.randrange(8) * np.pi / 4, r.uniform(2, min(w, h) / 2)
            q = p[0] + l * np.cos(a), p[1] + l * np.sin(a)
            if lay(p, q, (999,)):
                vias += [p, q]
    t = lambda p: (p[0] * k, p[1] * k)
    for grow, color in ((.36, tuple(int(c * .72) for c in mask)), (0, tuple(int(c * 1.7 + 16) for c in mask))):
        for path, wide in tracks:
            d.line([t(p) for p in path], fill=color, width=max(1, int((wide + grow) * k)), joint='curve')
            for p in path:
                q = (wide + grow) / 2 * k
                d.ellipse([p[0] * k - q, p[1] * k - q, p[0] * k + q, p[1] * k + q], fill=color)
    gold = (206, 170, 100)
    for x, y in vias:
        d.ellipse([(x - .27) * k, (y - .27) * k, (x + .27) * k, (y + .27) * k], fill=gold)
        d.ellipse([(x - .13) * k, (y - .13) * k, (x + .13) * k, (y + .13) * k], fill=(24, 26, 22))
    for a, b, c, e in pads:
        d.rectangle([a * k, b * k, c * k, e * k], fill=gold)
    for x, y, q in holes:
        q += .45
        d.ellipse([(x - q) * k, (y - q) * k, (x + q) * k, (y + q) * k], fill=gold)
    ink = (222, 226, 222)
    for a, b, c, e in outlines:
        d.rectangle([a * k, b * k, c * k, e * k], outline=ink, width=max(2, int(.13 * k)))
    for x, y, size, s in words:
        d.text((x * k, y * k), s, font=ImageFont.truetype(pcb.FONT, int(size * k)), fill=ink)
    return im


def screw(top, length, d, head, away=(0, 0, 1)):
    """A pan head screw with a cross slot and a real thread. top = where the head starts, away = where the head points."""
    n, m, pitch = 48, 14, d * .18
    turns = int(length / pitch)
    rows = [(0, 0)]
    prof = [(head / 2 * np.sin(a), head * .32 * np.cos(a)) for a in np.linspace(.0, np.pi / 2, 9)][1:] + [(head / 2, 0), (d / 2, 0)]
    a = np.linspace(0, 2 * np.pi, n + 1)
    P, F = [], []
    shape_ = [(r, z) for r, z in prof]
    for r, z in shape_:
        P.append(np.c_[r * np.cos(a), r * np.sin(a), np.full(n + 1, z)])
    for i in range(turns * 4 + 1):                               # the thread winds down in one long spiral
        z = -(i / 4 * pitch) - a / (2 * np.pi) * pitch
        r = d / 2 * np.where(i % 4 in (0, 1), 1, .8)
        r = r if z.min() > -length + d * .3 else r * .8
        P.append(np.c_[r * np.cos(a), r * np.sin(a), np.maximum(z, -length)])
    P.append(np.c_[0 * a, 0 * a, np.full(n + 1, -length)])
    k = len(P)
    top_ = np.array([[0, 0, head * .32]])
    P = np.vstack(P + [top_])
    for i in range(k - 1):
        for j in range(n):
            u = i * (n + 1) + j
            F += [[u, u + n + 1, u + 1], [u + 1, u + n + 1, u + n + 2]]
    F += [[len(P) - 1, j, j + 1] for j in range(n)]
    away = np.array(away, float)
    side = np.cross(away, [1, 0, 0] if abs(away[0]) < .9 else [0, 1, 0])
    side /= np.linalg.norm(side)
    M = np.stack([np.cross(side, away), side, away], 1)
    cross = []
    for u, v in ((.3, .075), (.075, .3)):                       # the slot: two dark bars let into the head
        q, f = box((-u * head, -v * head, head * .18), (u * head, v * head, head * .325))
        cross.append((q @ M.T + top, f))
    return P @ M.T + top, np.array(F), cross


def rounded(lo, hi, r, z0, z1, n=10, r2=None):
    """A flat plate with round corners between two heights."""
    pts = []
    for cx, cy, a in ((hi[0] - r, hi[1] - r, 0), (lo[0] + r, hi[1] - r, 90), (lo[0] + r, lo[1] + r, 180), (hi[0] - r, lo[1] + r, 270)):
        t = np.radians(np.linspace(a, a + 90, n))
        pts.append(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)])
    p = np.vstack(pts)
    return prism(p, z0, z1)


def prism(p, z0, z1):
    """A flat outline pulled up from z0 to z1 (the outline must bulge outwards everywhere)."""
    p = np.asarray(p, float)
    if ((np.roll(p[:, 0], -1) - p[:, 0]) * (np.roll(p[:, 1], -1) + p[:, 1])).sum() > 0:
        p = p[::-1]
    n = len(p)
    P = np.vstack([np.c_[p, np.full(n, z0)], np.c_[p, np.full(n, z1)]])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    k = np.arange(1, n - 1)
    return P, np.r_[np.c_[i, j, i + n], np.c_[j, j + n, i + n], np.c_[0 * k, k + 1, k], np.c_[0 * k + n, k + n, k + 1 + n]]


def legs(lo, hi, z, pads, thick=.18):
    """Bent metal legs from the side of a chip (lo-hi, at height z) down to its pads (x0, y0, x1, y1) at height 0."""
    out = []
    lo, hi = np.array(lo, float), np.array(hi, float)
    for a, b, c, d in pads:
        c0 = np.array([(a + c) / 2, (b + d) / 2])
        over = np.maximum(np.maximum(lo - c0, c0 - hi), 0)
        ax = int(over[1] > over[0])
        s = 1 if c0[ax] > (lo[ax] + hi[ax]) / 2 else -1
        w = min((c - a, d - b)[1 - ax] * .62, 1.2) / 2
        edge = hi[ax] if s > 0 else lo[ax]
        foot0, foot1 = sorted(((a, b)[ax], (c, d)[ax]), key=lambda v: abs(v - edge))
        knee = edge + s * max(.12, abs(foot0 - edge) + .1)
        toe = knee + s * min(.9, abs(foot1 - knee) - .1)
        path = [(edge - s * .1, z), (knee, z), (knee + s * .12, thick / 2 + .02), (toe, thick / 2 + .02)]
        pts = []
        for q0, q1 in zip(path, path[1:]):
            u = np.array(q1) - q0
            u /= np.linalg.norm(u)
            nrm = np.array([-u[1], u[0]]) * thick / 2
            pts.append((np.array(q0) - u * thick * .3, np.array(q1) + u * thick * .3, nrm))
        for q0, q1, nrm in pts:
            ring = np.array([q0 - nrm, q1 - nrm, q1 + nrm, q0 + nrm])
            P = np.zeros((8, 3))
            for k, e in enumerate((-w, w)):
                P[k * 4:k * 4 + 4, ax] = ring[:, 0]
                P[k * 4:k * 4 + 4, 2] = ring[:, 1]
                P[k * 4:k * 4 + 4, 1 - ax] = c0[1 - ax] + e
            F = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6], *[t for i in range(4) for t in ([i, i + 4, (i + 1) % 4], [(i + 1) % 4, i + 4, (i + 1) % 4 + 4])]])
            out.append((P, F))
    return out


def collar(c, inner, outer, z0, z1, teeth=0, n=96):
    """A ring standing on the xy plane, with a knurled outside if teeth is given."""
    t = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    r = outer * (1 - .05 * (np.sin(t * teeth) > 0)) if teeth else np.full(n, outer)
    a, b = np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)], np.c_[c[0] + inner * np.cos(t), c[1] + inner * np.sin(t)]
    P = np.vstack([np.c_[q, np.full(n, z)] for q in (a, b) for z in (z0, z1)])   # 0 outside low, 1 outside high, 2 inside low, 3 inside high
    i, j = np.arange(n), (np.arange(n) + 1) % n
    quad = lambda p, q, r_, s_: np.r_[np.c_[p, q, r_], np.c_[p, r_, s_]]
    return P, np.r_[quad(i, j, j + n, i + n), quad(j + 2 * n, i + 2 * n, i + 3 * n, j + 3 * n), quad(i + n, j + n, j + 3 * n, i + 3 * n), quad(j, i, i + 2 * n, j + 2 * n)]


def ribbon(path, x0, x1, thick=.12, soft=8):
    """A flat cable running along a path in the yz plane, between x0 and x1. Returns shape and picture place (across, along)."""
    p = np.array(path, float)
    for _ in range(3):                                          # round the bends
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [a * .75 + b * .25, a * .25 + b * .75]
        p = np.array(q + [p[-1]])
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nrm = np.c_[-d[:, 1], d[:, 0]] * thick / 2
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    P, N, F, uv = [], [], [], []
    for s in (1, -1):
        k = len(P) * len(p) * 2 if P else 0
        q = p + nrm * s
        for x, u in ((x0, 0), (x1, 1)):
            P.append(np.c_[np.full(len(p), x), q])
            N.append(np.c_[np.zeros(len(p)), nrm * s / (thick / 2)])
            uv.append(np.c_[np.full(len(p), u), far / far[-1]])
        k = (0 if s > 0 else 2) * len(p)
        i = np.arange(len(p) - 1) + k
        m = len(p)
        f = np.r_[np.c_[i, i + m, i + 1], np.c_[i + 1, i + m, i + m + 1]]
        F.append(f if s < 0 else f[:, ::-1])
    P, N, F = np.vstack(P), np.vstack(N), np.vstack(F)
    t = P[F[0]]
    if np.dot(np.cross(t[1] - t[0], t[2] - t[0]), N[F[0][0]]) < 0:
        F = F[:, ::-1]
    return P, N, F, np.vstack(uv)


def bare(B, thick=1.6, least=1.0):
    """A board that only exists as a drawing: its outline, cut out, with real holes. Returns top, bottom (shape, picture place) and rim."""
    import mapbox_earcut as earcut
    runs = []
    for q in B.tree[1:]:
        if q[0] in ('gr_line', 'gr_arc') and pcb.get(q, 'layer', [''])[0] == 'Edge.Cuts':
            a, b = (np.array(pcb.num(q, k)[:2]) for k in ('start', 'end'))
            line = [a, b]
            if q[0] == 'gr_arc':
                m = np.array(pcb.num(q, 'mid')[:2])
                M = 2 * np.array([m - a, b - a])
                c = np.linalg.solve(M, [m @ m - a @ a, b @ b - a @ a])
                r = np.linalg.norm(a - c)
                u, v, w = (np.arctan2(*(p - c)[::-1]) for p in (a, m, b))
                v, w = u + (v - u + np.pi) % (2 * np.pi) - np.pi, w
                w = v + (w - v + np.pi) % (2 * np.pi) - np.pi
                line = [c + r * np.array([np.cos(t), np.sin(t)]) for t in np.linspace(u, w, 17)]
            runs.append(line)
    edge = runs.pop(0)
    while runs:                                                 # one stretch after the other
        end = edge[-1]
        i, back = min(((i, k) for i in range(len(runs)) for k in (0, 1)), key=lambda t: np.linalg.norm(runs[t[0]][-t[1]] - end))
        line = runs.pop(i)
        edge += (line[::-1] if back else line)[1:]
    edge = np.array(edge[:-1]) * [1, -1]
    if ((np.roll(edge[:, 0], -1) - edge[:, 0]) * (np.roll(edge[:, 1], -1) + edge[:, 1])).sum() > 0:
        edge = edge[::-1]
    rings, seen = [edge], []
    for p in B.pads('F'):
        if not p['hole'] or min(p['hole']) < least or any(np.hypot(p['x'] - x, p['y'] - y) < .3 for x, y in seen):
            continue
        seen.append((p['x'], p['y']))
        w, h = (p['hole'] * 2)[:2]
        r, t = min(w, h) / 2, np.linspace(0, 2 * np.pi, 41)[:-1]
        q = np.c_[r * np.cos(t), r * np.sin(t)] + np.sign(np.c_[np.cos(t), np.sin(t)]) * [(w / 2 - r), (h / 2 - r)]
        q = np.array([pcb.turn(*v, p['deg']) for v in q])
        rings.append((q + [p['x'], p['y']]) * [1, -1])
    V = np.vstack(rings)
    tri = earcut.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
    u, v = V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]
    tri = np.where((u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0] > 0)[:, None], tri, tri[:, ::-1])
    x0, y0, x1, y1 = B.box
    uv = np.c_[(V[:, 0] - x0) / (x1 - x0), (-V[:, 1] - y0) / (y1 - y0)]
    up = np.tile([0, 0, 1.], (len(V), 1))
    rim = []
    for r in rings:
        n = len(r)
        i, j = np.arange(n), (np.arange(n) + 1) % n
        rim.append((np.vstack([np.c_[r, np.full(n, thick)], np.c_[r, np.zeros(n)]]), np.r_[np.c_[i, i + n, j], np.c_[j, i + n, j + n]]))
    return (np.c_[V, np.full(len(V), thick)], up, tri, uv), (np.c_[V, np.zeros(len(V))], -up, tri[:, ::-1], uv), rim


def wire(path, r, n=14, bends=4):
    """A round wire that follows a path, with soft bends."""
    p = np.array(path, float)
    for _ in range(bends):
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [a * .75 + b * .25, a * .25 + b * .75]
        p = np.array(q + [p[-1]])
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12
    side = np.cross(d[0], [0, 0, 1] if abs(d[0][2]) < .9 else [1, 0, 0])
    P, N, t = [], [], np.linspace(0, 2 * np.pi, n + 1)
    for q, e in zip(p, d):
        side = side - e * (side @ e)
        side /= np.linalg.norm(side)
        m = np.cos(t)[:, None] * side + np.sin(t)[:, None] * np.cross(e, side)
        P.append(q + m * r), N.append(m)
    k = np.arange((len(p) - 1) * (n + 1)).reshape(len(p) - 1, n + 1)[:, :-1].ravel()
    F = np.r_[np.c_[k, k + n + 1, k + 1], np.c_[k + 1, k + n + 1, k + n + 2]]
    P, N = np.vstack(P), np.vstack(N)
    a, b, c = P[F[0]]
    return P, N, F if np.cross(b - a, c - a) @ N[F[0][0]] > 0 else F[:, ::-1]


def fan(size=40., deep=10., holes=32., blades=7, hub=.36):
    """A square computer fan around the middle of the xy plane, standing on z = 0, blowing down. Returns {piece: [(P, N, F)]}."""
    import mapbox_earcut as earcut
    s, r, R = size / 2, size * .05, size * .475
    t = np.linspace(0, 2 * np.pi, 145)[:-1]
    c = np.c_[np.cos(t), np.sin(t)]
    out = {'frame': [], 'rotor': [], 'label': []}

    def slab(rings, z0, z1, lids=(1, 1)):
        V = np.vstack(rings)
        tri = earcut.triangulate_float64(V, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)
        a, b = V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]
        tri = np.where((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] > 0)[:, None], tri, tri[:, ::-1])
        P, F, k = [], [], 0
        for on, z, f in ((lids[1], z1, tri), (lids[0], z0, tri[:, ::-1])):
            if on:
                P.append(np.c_[V, np.full(len(V), z)]), F.append(f + k)
                k += len(V)
        for q in rings:
            n = len(q)
            i, j = np.arange(n) + k, (np.arange(n) + 1) % n + k
            P.append(np.vstack([np.c_[q, np.full(n, z1)], np.c_[q, np.full(n, z0)]]))
            F.append(np.r_[np.c_[i, i + n, j], np.c_[j, i + n, j + n]])
            k += 2 * n
        return shade(np.vstack(P), np.vstack(F))

    corner = np.sign(c) * (s - r) + c * r
    near = [np.array([x, y]) * holes / 2 + c[::-4] * size * .045 for x in (-1, 1) for y in (-1, 1)]
    flange = size * .075
    for z0, z1 in ((0, flange), (deep - flange, deep)):         # two square plates ...
        out['frame'].append(slab([corner, c[::-1] * R] + near, z0, z1))
    neck = c * np.minimum(s * .985, R * 1.045)                    # ... and the round duct between them
    out['frame'].append(slab([neck, c[::-1] * R], flange, deep - flange, (0, 0)))
    h = size * hub / 2
    out['frame'].append(slab([c * h * 1.02], 0, size * .045))
    for i in range(3):                                          # three arms carry the motor
        a = np.radians(100 + i * 120)
        e, w = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]) * size * .022
        out['frame'].append(slab([np.array([e * h * .9 - w, e * R * 1.01 - w + w * 2, e * R * 1.01 + w * 3, e * h * .9 + w])], .02, size * .04))
    prof = [(h, size * .07), (h, deep - size * .045), (h - size * .012, deep - size * .02), (h - size * .035, deep - size * .012)]
    P = np.vstack([np.c_[c * q, np.full(len(c), z)] for q, z in prof] + [[[0, 0, prof[-1][1]]]])
    n, F = len(c), []
    for k in range(len(prof) - 1):
        i, j = np.arange(n) + k * n, (np.arange(n) + 1) % n + k * n
        F += [np.c_[i, j, i + n], np.c_[j, j + n, i + n]]
    i = np.arange(n) + (len(prof) - 1) * n
    out['rotor'].append(shade(P, np.vstack(F + [np.c_[i, np.roll(i, -1), np.full(n, len(P) - 1)]])))
    U, W = 15, 11
    for b in range(blades):
        a0 = 2 * np.pi * b / blades
        top = []
        for u in np.linspace(0, 1, U):                          # from the hub outwards the blade gets flatter and sweeps forward
            q = h * .97 + (R * .975 - h * .97) * u
            chord = 2 * np.pi / blades * (.86 + .12 * u)
            pitch = np.radians(47 - 17 * u)
            for v in np.linspace(-.5, .5, W):
                ang = a0 + .42 * u ** 1.6 + v * chord
                z = deep * .54 + np.clip(v * chord * q * np.tan(pitch) * .82, -deep * .36, deep * .36) + deep * .05 * (1 - 4 * v * v)
                top.append([q * np.cos(ang), q * np.sin(ang), z])
        top = np.array(top)
        k = (np.arange(U - 1)[:, None] * W + np.arange(W - 1)).ravel()
        F = np.r_[np.c_[k, k + W, k + 1], np.c_[k + 1, k + W, k + W + 1]]
        a_, b_, c_ = top[F[0]]
        if np.cross(b_ - a_, c_ - a_)[2] < 0:
            F = F[:, ::-1]
        m = np.zeros_like(top)
        fn = np.cross(top[F[:, 1]] - top[F[:, 0]], top[F[:, 2]] - top[F[:, 0]])
        for j in range(3):
            np.add.at(m, F[:, j], fn)
        m /= np.linalg.norm(m, axis=1)[:, None]
        th = size * .011
        rim = np.r_[np.arange(W), np.arange(1, U) * W + W - 1, (U - 1) * W + np.arange(W - 2, -1, -1), np.arange(U - 2, 0, -1) * W]
        A, B_ = top + m * th, top - m * th
        out['rotor'] += [(A, m, F), (B_, -m, F[:, ::-1])]
        e = np.vstack([A[rim], B_[rim]])
        n = len(rim)
        i, j = np.arange(n), (np.arange(n) + 1) % n
        f = np.r_[np.c_[i, j, i + n], np.c_[j, j + n, i + n]]
        mid = e.mean(0)
        x = e[f[0]]
        if np.cross(x[1] - x[0], x[2] - x[0]) @ (x[0] - mid) < 0:
            f = f[:, ::-1]
        out['rotor'].append(shade(e, f))
    return out
