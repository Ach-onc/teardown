"""Reads a circuit board drawn in Altium (.PcbDoc) and rewrites it the way KiCad does, so pcb.py can paint it.
Also unpacks the 3D shape of every component:  python altium.py board.PcbDoc out-folder
Needs: pip install --target ../downloads/step-reader olefile"""
import json, math, pathlib, re, struct, sys, zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'downloads' / 'step-reader'))
import olefile

MM = 2.54e-6                                                    # Altium counts in ten-thousandths of a thousandth of an inch
SIDE = {1: 'F.Cu', 32: 'B.Cu', 33: 'F.SilkS', 34: 'B.SilkS'}


class Bytes:
    def __init__(self, data):
        self.d, self.i = data, 0

    def get(self, kind):
        v = struct.unpack_from('<' + kind, self.d, self.i)
        self.i += struct.calcsize('<' + kind)
        return v[0] if len(v) == 1 else v

    def block(self):
        n = self.get('I')
        b = Bytes(self.d[self.i:self.i + n])
        self.i += n
        return b

    def left(self):
        return len(self.d) - self.i


def fields(raw):
    """|KEY=value|KEY=value| ..."""
    t = raw.rstrip(b'\0').decode('latin1')
    return dict(p.split('=', 1) for p in t.split('|') if '=' in p)


def mil(v):
    return float(re.sub('mil$', '', v)) * .0254


class Altium:
    def __init__(self, path):
        self.ole = olefile.OleFileIO(str(path))
        self.board = self.table('Board6')[0]
        self.parts = self.table('Components6')
        self.nets = [n.get('NAME', '') for n in self.table('Nets6')]

    def raw(self, name):
        return self.ole.openstream(f'{name}/Data').read() if self.ole.exists(f'{name}/Data') else b''

    def table(self, name):
        b, out = Bytes(self.raw(name)), []
        while b.left() > 4:
            n = b.get('I') & 0xffffff
            out.append(fields(b.d[b.i:b.i + n]))
            b.i += n
        return out

    def items(self, name, blocks=1):
        """Every record: its type and its blocks."""
        b = Bytes(self.raw(name))
        while b.left() > 4:
            kind = b.get('B')
            yield kind, [b.block() for _ in range(blocks)]

    def head(self, q, skip=4):
        """What every copper or ink item starts with: layer, flags, net and the component it belongs to."""
        layer, f1, f2, net, poly, part = q.get('BBBHHH')
        q.i += skip
        return layer, net, poly, part if part != 0xffff else None

    def tracks(self):
        for _, (q,) in self.items('Tracks6'):
            layer, net, poly, part = self.head(q)
            x0, y0, x1, y1, w = q.get('5i')
            yield dict(layer=layer, part=part, poly=poly, a=(x0 * MM, y0 * MM), b=(x1 * MM, y1 * MM), w=w * MM)

    def arcs(self):
        for _, (q,) in self.items('Arcs6'):
            layer, net, poly, part = self.head(q)
            x, y, r = q.get('3i')
            a0, a1 = q.get('2d')
            yield dict(layer=layer, part=part, poly=poly, c=(x * MM, y * MM), r=r * MM, a0=a0, a1=a1, w=q.get('i') * MM)

    def vias(self):
        for _, (q,) in self.items('Vias6'):
            q.i += 13
            x, y, d, h = q.get('4i')
            yield dict(at=(x * MM, y * MM), d=d * MM, h=h * MM)

    def pads(self):
        for _, (name, _, _, _, q, _) in self.items('Pads6', 6):
            layer, f1, f2, net, _, part = q.get('BBBHHH')
            q.i += 4
            x, y, tw, th, mw, mh, bw, bh, hole = q.get('9i')
            shapes = q.get('3B')
            deg, plated = q.get('d'), q.get('B')
            yield dict(layer=layer, part=part if part != 0xffff else None, name=name.d[1:].decode('latin1'), at=(x * MM, y * MM), top=(tw * MM, th * MM), bottom=(bw * MM, bh * MM), hole=hole * MM, shapes=shapes, deg=deg, plated=plated)

    def fills(self):
        for _, (q,) in self.items('Fills6'):
            layer, net, poly, part = self.head(q)
            yield dict(layer=layer, part=part, box=[v * MM for v in q.get('4i')], deg=q.get('d'))

    def regions(self):
        """Filled copper shapes, holes left out (the thin webs around pads are inside the outline already)."""
        name = 'ShapeBasedRegions6' if self.ole.exists('ShapeBasedRegions6/Data') else 'Regions6'
        for _, (q,) in self.items(name):
            layer, f1, f2, net, poly, part = q.get('BBBHHH')
            q.i += 5
            holes = q.get('H')
            q.i += 2
            p = fields(q.block().d)

            def ring(n, long):
                out = []
                for _ in range(n):
                    if long:
                        turned, x, y, cx, cy, r, a0, a1 = q.get('B5i2d')
                        if turned:
                            a1 += 360 * (a1 < a0)
                            m = max(2, int((a1 - a0) / 12))
                            arc = [(cx * MM + r * MM * math.cos(math.radians(a0 + (a1 - a0) * i / m)), cy * MM + r * MM * math.sin(math.radians(a0 + (a1 - a0) * i / m))) for i in range(m + 1)]
                            out += arc if math.dist(arc[0], (x * MM, y * MM)) < math.dist(arc[-1], (x * MM, y * MM)) else arc[::-1]
                        else:
                            out.append((x * MM, y * MM))
                    else:
                        x, y = q.get('2d')
                        out.append((x * MM, y * MM))
                return out
            long = name.startswith('Shape')
            n = q.get('I')
            outer = ring(n + long, long)
            inner = [ring(q.get('I'), False) for _ in range(holes)] if q.left() > 4 else []
            yield dict(layer=layer, part=part if part != 0xffff else None, poly=poly, kind=p.get('KIND', '0'), cut=p.get('ISBOARDCUTOUT') == 'TRUE' or p.get('KIND') == '1', outer=outer, inner=inner)

    def texts(self):
        b = Bytes(self.raw('Texts6'))
        while b.left() > 4:
            b.get('B')
            q, s = b.block(), b.block()
            layer, f1, f2, net, poly, part = q.get('BBBHHH')
            q.i += 4
            x, y, h = q.get('3i')
            font, deg, mirror, wide = q.get('hdBi')
            comment, name = q.get('2B') if q.left() > 1 else (0, 0)
            yield dict(layer=layer, part=part if part != 0xffff else None, at=(x * MM, y * MM), h=h * MM, deg=deg, mirror=mirror, w=wide * MM, comment=comment, name=name, said=s.d[1:].decode('latin1'))

    def bodies(self):
        for _, (q,) in self.items('ComponentBodies6'):
            q.i += 7
            part = q.get('H')
            q.i += 9
            p = fields(q.block().d)
            yield dict(part=part, id=p.get('MODELID', ''), name=p.get('MODEL.NAME', ''), embedded=p.get('MODEL.EMBED') == 'TRUE', at=(mil(p.get('MODEL.2D.X', '0')), mil(p.get('MODEL.2D.Y', '0')), mil(p.get('MODEL.3D.DZ', '0'))),
                       turn=[float(p.get(f'MODEL.3D.ROT{a}', 0)) for a in 'XYZ'], spin=float(p.get('MODEL.2D.ROTATION', 0)), layer=p.get('V7_LAYER', ''), raw=p)

    def edge(self):
        """The rim of the board as straight steps."""
        b, out, i = self.board, [], 0
        while f'VX{i}' in b:
            x, y = mil(b[f'VX{i}']), mil(b[f'VY{i}'])
            if b.get(f'KIND{i}') == '1':
                cx, cy, r, a0, a1 = mil(b[f'CX{i}']), mil(b[f'CY{i}']), mil(b[f'R{i}']), float(b[f'SA{i}']), float(b[f'EA{i}'])
                a1 += 360 * (a1 < a0)
                n = max(3, int((a1 - a0) / 6))
                arc = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
                out += arc if math.dist(arc[0], (x, y)) < math.dist(arc[-1], (x, y)) else arc[::-1]
            else:
                out.append((x, y))
            i += 1
        return out

    def unpack(self, folder):
        """Writes out the 3D files packed inside the drawing. Returns id -> file name."""
        folder.mkdir(parents=True, exist_ok=True)
        out = {}
        for i, m in enumerate(self.table('Models')):
            if self.ole.exists(f'Models/{i}'):
                f = folder / f'{i}.step'
                f.write_bytes(zlib.decompress(self.ole.openstream(f'Models/{i}').read()))
                out[m['ID']] = dict(file=f.name, name=m.get('NAME', ''), **{k: m.get(k) for k in ('ROTX', 'ROTY', 'ROTZ', 'DZ')})
        return out

    def kicad(self):
        """The same drawing in KiCad's words; y points down there."""
        P = lambda p: f'{p[0]:.4f} {-p[1]:.4f}'
        out = ['(kicad_pcb (version 20171130)']
        e = self.edge()
        out += [f'(gr_line (start {P(a)}) (end {P(b)}) (layer Edge.Cuts) (width 0.1))' for a, b in zip(e, e[1:] + e[:1]) if a != b]
        loose = {i: [] for i in range(len(self.parts))}
        for r in self.regions():
            if r['layer'] in SIDE and not r['cut']:
                pts = ' '.join(f'(xy {P(p)})' for p in r['outer'])
                if r['layer'] < 33:
                    out.append(f'(zone (layer {SIDE[r["layer"]]}) (min_thickness 0.02) (filled_polygon (pts {pts})))')
                else:
                    out.append(f'(gr_poly (pts {pts}) (layer {SIDE[r["layer"]]}) (width 0.01))')
        for f in self.fills():
            if f['layer'] in SIDE:
                x0, y0, x1, y1 = f['box']
                pts = ' '.join(f'(xy {P(p)})' for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
                out.append(f'(zone (layer {SIDE[f["layer"]]}) (min_thickness 0.02) (filled_polygon (pts {pts})))' if f['layer'] < 33 else f'(gr_poly (pts {pts}) (layer {SIDE[f["layer"]]}) (width 0.01))')
        for t in self.tracks():
            if t['layer'] in SIDE:
                what = ('segment', ) if t['layer'] < 33 else ('gr_line', )
                out.append(f'({what[0]} (start {P(t["a"])}) (end {P(t["b"])}) (width {t["w"]:.4f}) (layer {SIDE[t["layer"]]}))')
        for a in self.arcs():
            if a['layer'] in SIDE:
                a1 = a['a1'] + 360 * (a['a1'] <= a['a0'])
                n = max(2, int((a1 - a['a0']) / 10))
                q = [(a['c'][0] + a['r'] * math.cos(math.radians(a['a0'] + (a1 - a['a0']) * k / n)), a['c'][1] + a['r'] * math.sin(math.radians(a['a0'] + (a1 - a['a0']) * k / n))) for k in range(n + 1)]
                out += [f'({"segment" if a["layer"] < 33 else "gr_line"} (start {P(u)}) (end {P(v)}) (width {a["w"]:.4f}) (layer {SIDE[a["layer"]]}))' for u, v in zip(q, q[1:])]
        out += [f'(via (at {P(v["at"])}) (size {v["d"]:.4f}) (drill {v["h"]:.4f}) (layers F.Cu B.Cu))' for v in self.vias()]
        pads = {}
        for p in self.pads():
            pads.setdefault(p['part'], []).append(p)
        for i, c in [*enumerate(self.parts), (None, {})]:
            if i is None and None not in pads:
                continue
            x, y = (mil(c['X']), mil(c['Y'])) if c else (0, 0)
            deg = float(c.get('ROTATION', 0)) if c else 0
            out.append(f'(module "{c.get("PATTERN", "loose")}" (layer {"B.Cu" if c.get("LAYER") == "BOTTOM" else "F.Cu"}) (at {x:.4f} {-y:.4f} 0) (fp_text reference "{c.get("SOURCEDESIGNATOR", "")}" (at 0 0) (layer F.Fab)) (fp_text value "{c.get("SOURCELIBREFERENCE", "")}" (at 0 0) (layer F.Fab))')
            for p in pads.get(i, []):
                kind = 'np_thru_hole' if p['hole'] and not p['plated'] else 'thru_hole' if p['hole'] else 'smd'
                on = '*.Cu *.Mask' if p['layer'] == 74 or p['hole'] else 'B.Cu B.Mask' if p['layer'] == 32 else 'F.Cu F.Mask'
                w, h = p['top'] if p['layer'] != 32 else p['bottom']
                shape = {1: 'circle' if abs(w - h) < .01 else 'oval', 2: 'rect', 3: 'roundrect'}.get(p['shapes'][0 if p['layer'] != 32 else 2], 'rect')
                drill = f' (drill {p["hole"]:.4f})' if p['hole'] else ''
                out.append(f'(pad "{p["name"]}" {kind} {shape} (at {p["at"][0] - x:.4f} {-(p["at"][1] - y):.4f} {p["deg"]:.2f}) (size {w:.4f} {h:.4f}){drill} (layers {on}))')
            out.append(')')
        for t in self.texts():
            if t['layer'] in (33, 34):
                s = t['said'].replace('"', "'")
                c = self.parts[t['part']] if t['part'] is not None and t['part'] < len(self.parts) else {}
                s = c.get('SOURCEDESIGNATOR', s) if t['name'] or s.startswith('.Des') else s
                if t['comment'] or s.startswith('.'):
                    continue
                w = len(s) * t['h'] * .62
                a = math.radians(t['deg'])
                sx = -1 if t['mirror'] else 1
                cx, cy = t['at'][0] + sx * w / 2 * math.cos(a) - t['h'] / 2 * math.sin(a), t['at'][1] + sx * w / 2 * math.sin(a) + t['h'] / 2 * math.cos(a)
                out.append(f'(gr_text "{s}" (at {cx:.4f} {-cy:.4f} {t["deg"]:.1f}) (layer {SIDE[t["layer"]]}) (effects (font (size {t["h"]:.3f} {t["h"]:.3f}))))')
        return '\n'.join(out + [')'])


if __name__ == '__main__':
    a, to = Altium(sys.argv[1]), pathlib.Path(sys.argv[2])
    to.mkdir(parents=True, exist_ok=True)
    (to / 'board.kicad_pcb').write_text(a.kicad(), 'utf-8')
    files = a.unpack(to / 'shapes')
    json.dump(dict(files=files, bodies=[{k: v for k, v in b.items() if k != 'raw'} for b in a.bodies()], parts=a.parts), open(to / 'board.json', 'w'), indent=1)
    print(len(a.parts), 'components', len(files), '3D files', sum(1 for _ in a.tracks()), 'tracks', sum(1 for _ in a.regions()), 'regions')
