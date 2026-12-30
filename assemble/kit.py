"""Puts real factory files together into one model: collects shapes by part and material, and writes a GLB."""
import io, json, pathlib, struct, sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pcb
import prepare

DOWN = pathlib.Path(__file__).parent.parent.parent / 'downloads'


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

    def add(self, part, mat, P, N, F, uv=None):
        assert mat in self.mats, mat
        if N is None:
            P, N, F = shade(P, F) if uv is None else (P, None, F)
        self.parts.setdefault(part, {}).setdefault(mat, []).append((P, N, F, uv))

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
            g['accessors'].append({'bufferView': view(a.tobytes(), target), 'componentType': 5126 if a.dtype.kind == 'f' else 5125, 'count': len(a), 'type': kind, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if kind == 'VEC3' else {})})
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
                prims.append({'attributes': A, 'indices': numbers(np.vstack([s[2] + k for s, k in zip(shapes, n)]).astype('<u4').reshape(-1, 1), 'SCALAR', 34963), 'material': ids[mat]})
            g['meshes'].append({'name': part, 'primitives': prims})
            g['nodes'].append({'name': part, 'mesh': len(g['meshes']) - 1})
            g['scenes'][0]['nodes'].append(len(g['nodes']) - 1)
        out.extend(b'\0' * (-len(out) % 4))
        g['buffers'] = [{'byteLength': len(out)}]
        for k in ('images', 'textures', 'samplers'):
            if not g[k] or not g['images']:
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
        if back:                                                # the other side of the board: turned over left to right
            F = spin('z', r) @ spin('y', 180) if False else spin('y', 180) @ spin('z', -r)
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
    def __init__(self, cell=(320, 320), cols=8, rows=8):
        self.im = Image.new('RGB', (cell[0] * cols, cell[1] * rows), (27, 28, 30))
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
        tag = Image.new('RGB', (W, H), (27, 28, 30))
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
