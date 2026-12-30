"""Paints a circuit board from its KiCad drawing: every copper track, pad, hole and label where it really is."""
import math, pathlib, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = 'C:/Windows/Fonts/bahnschrift.ttf'


def read(path):
    """The drawing is one big list of lists in brackets."""
    text = pathlib.Path(path).read_text(encoding='utf-8', errors='replace')
    out = stack = None
    for word in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', text):
        word = word.group()
        if word == '(':
            new = []
            if stack is None:
                out, stack = new, [new]
            else:
                stack[-1].append(new)
                stack.append(new)
        elif word == ')':
            stack.pop()
        else:
            stack[-1].append(word[1:-1] if word[0] == '"' else word)
    return out


def get(item, key, default=None):
    return next((x[1:] for x in item if isinstance(x, list) and x and x[0] == key), default)


def num(item, key, default=0.):
    got = get(item, key)
    return [float(x) for x in got if re.fullmatch(r'-?[\d.]+(e-?\d+)?', x)] if got else default


def turn(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def outline(tree):
    """Left, top, right, bottom of the board in millimetres."""
    p = []
    for item in tree[1:]:
        if item[0] in ('gr_line', 'gr_arc', 'gr_rect', 'gr_circle', 'gr_curve') and get(item, 'layer', [''])[0] == 'Edge.Cuts':
            for key in ('start', 'end', 'mid', 'center'):
                if get(item, key):
                    p.append(num(item, key)[:2])
    p = np.array(p)
    return [*p.min(0), *p.max(0)]


class Board:
    def __init__(self, path, wide=4096, skip='badge|logo'):
        self.tree = read(path)
        self.box = outline(self.tree)
        self.skip = re.compile(skip, re.I)
        self.k = wide * 2 / (self.box[2] - self.box[0])
        self.size = wide * 2, round((self.box[3] - self.box[1]) * self.k)

    def at(self, x, y):
        return (x - self.box[0]) * self.k, (y - self.box[1]) * self.k

    def line(self, draw, a, b, w, ink):
        a, b, w = self.at(*a), self.at(*b), max(1, w * self.k)
        draw.line([a, b], fill=ink, width=round(w))
        if w > 2.5:
            for p in (a, b):
                draw.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=ink)

    def text(self, image, item, x, y, deg, ink, flip):
        said = next((s for s in item[1:3][::-1] if isinstance(s, str) and s not in ('reference', 'value', 'user')), '')
        fx = get(item, 'effects', [])
        font = get(fx, 'font', [])
        h = num(font, 'size', [1, 1])[0]
        if not said or said.startswith(('%', '${')) or 'hide' in item or 'hide' in fx or self.skip.search(said):
            return
        px = max(4, round(h * self.k * 1.25))
        try:
            face = ImageFont.truetype(FONT, px)
        except OSError:
            face = ImageFont.load_default()
        for n, row in enumerate(said.replace('\\n', '\n').split('\n')):
            box = face.getbbox(row)
            tag = Image.new('L', (box[2] + 4, round(px * 1.3)))
            ImageDraw.Draw(tag).text((2, 0), row, font=face, fill=255)
            if flip:
                tag = tag.transpose(Image.FLIP_LEFT_RIGHT)
            tag = tag.rotate(deg, expand=True, resample=Image.BICUBIC)
            dx, dy = turn(0, n * h * 1.6, deg)
            px0, py0 = self.at(x + dx, y + dy)
            image.paste(Image.new('RGB', tag.size, ink), (round(px0 - tag.width / 2), round(py0 - tag.height / 2)), tag)

    def shape(self, draw, item, ink, layer, spot=(0, 0, 0)):
        """A drawn line, circle, arc or filled shape, on its own or inside a footprint."""
        if layer not in (get(item, 'layer') or get(item, 'layers') or []):
            return
        kind = item[0][3:]
        w = (num(item, 'width') or num(get(item, 'stroke', []), 'width') or [.15])[0]

        def place(p):
            q = turn(p[0], p[1], spot[2])
            return q[0] + spot[0], q[1] + spot[1]
        if kind == 'line':
            self.line(draw, place(num(item, 'start')), place(num(item, 'end')), w, ink)
        elif kind == 'rect':
            a, b = num(item, 'start'), num(item, 'end')
            c = [place(p) for p in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
            for p, q in zip(c, c[1:] + c[:1]):
                self.line(draw, p, q, w, ink)
        elif kind == 'circle':
            c, e = num(item, 'center'), num(item, 'end')
            r = math.dist(c, e)
            c = self.at(*place(c))
            for s, t in ((r + w / 2, ink),):
                s *= self.k
                draw.ellipse([c[0] - s, c[1] - s, c[0] + s, c[1] + s], outline=t, width=max(1, round(w * self.k)))
        elif kind == 'arc':
            if get(item, 'angle'):
                c, e, sweep = num(item, 'start'), num(item, 'end'), num(item, 'angle')[0]
                r, a0 = math.dist(c, e), math.atan2(e[1] - c[1], e[0] - c[0])
            else:
                a, m, e = num(item, 'start'), num(item, 'mid'), num(item, 'end')
                d = 2 * (a[0] * (m[1] - e[1]) + m[0] * (e[1] - a[1]) + e[0] * (a[1] - m[1])) or 1e-9
                s = [p[0] ** 2 + p[1] ** 2 for p in (a, m, e)]
                c = [(s[0] * (m[1] - e[1]) + s[1] * (e[1] - a[1]) + s[2] * (a[1] - m[1])) / d,
                     (s[0] * (e[0] - m[0]) + s[1] * (a[0] - e[0]) + s[2] * (m[0] - a[0])) / d]
                r, a0 = math.dist(c, a), math.atan2(a[1] - c[1], a[0] - c[0])
                a1, a2 = (math.atan2(p[1] - c[1], p[0] - c[0]) for p in (m, e))
                sweep = (a2 - a0) % (2 * math.pi)
                sweep = math.degrees(sweep if (a1 - a0) % (2 * math.pi) < sweep else sweep - 2 * math.pi)
            n = max(4, int(abs(sweep) / 6))
            p = [place((c[0] + r * math.cos(a0 + math.radians(sweep) * i / n), c[1] + r * math.sin(a0 + math.radians(sweep) * i / n))) for i in range(n + 1)]
            for a, b in zip(p, p[1:]):
                self.line(draw, a, b, w, ink)
        elif kind == 'poly':
            p = [self.at(*place([float(v) for v in q[1:3]])) for q in get(item, 'pts') if q[0] == 'xy']
            if len(p) > 2:
                draw.polygon(p, fill=ink)

    def pads(self, side):
        """Every pad on this side: corners in millimetres, whether it is round, and its hole."""
        for part in self.tree[1:]:
            if part[0] not in ('module', 'footprint'):
                continue
            x, y, *r = num(part, 'at')
            r = r[0] if r else 0
            for pad in part:
                if not isinstance(pad, list) or pad[0] != 'pad':
                    continue
                on = get(pad, 'layers', [])
                px, py, *pr = num(pad, 'at')
                pr = pr[0] if pr else 0
                dx, dy = turn(px, py, r)
                drill = get(pad, 'drill')
                hole = [float(v) for v in drill if isinstance(v, str) and re.fullmatch(r'[\d.]+', v)] if drill else []
                yield {'x': x + dx, 'y': y + dy, 'deg': pr, 'size': num(pad, 'size'), 'shape': pad[3], 'hole': hole,
                       'bare': pad[2] == 'np_thru_hole', 'here': any(l in (side + '.Cu', '*.Cu', 'F&B.Cu') for l in on),
                       'open': any(l in (side + '.Mask', '*.Mask') for l in on), 'round': (num(pad, 'roundrect_rratio') or [.25])[0]}

    def pad(self, draw, p, ink, grow=0.):
        w, h = p['size'][0] + grow, p['size'][1] + grow
        if p['shape'] == 'circle':
            r = w / 2 * self.k
            x, y = self.at(p['x'], p['y'])
            draw.ellipse([x - r, y - r, x + r, y + r], fill=ink)
            return
        r = {'oval': min(w, h) / 2, 'roundrect': min(w, h) * p['round']}.get(p['shape'], 0)
        c = []
        for sx, sy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
            for i in range(5 if r else 1):
                t = math.radians(a + i * 22.5)
                q = (sx * (w / 2 - r) + r * math.cos(t), sy * (h / 2 - r) + r * math.sin(t)) if r else (sx * w / 2, sy * h / 2)
                dx, dy = turn(*q, p['deg'])
                c.append(self.at(p['x'] + dx, p['y'] + dy))
        draw.polygon(c, fill=ink)

    def paint(self, side='F', mask=(14, 60, 38), copper=(34, 98, 62), pad=(214, 172, 92), ink=(232, 234, 228), hole=(12, 12, 12), fab=False):
        image = Image.new('RGB', self.size, mask)
        draw = ImageDraw.Draw(image)
        cu, silk = side + '.Cu', side + '.SilkS'
        silks = (silk, side + '.Silkscreen')
        pour = tuple(round(a + (b - a) * .45) for a, b in zip(mask, copper))
        for item in self.tree[1:]:
            if item[0] == 'zone' and cu in (get(item, 'layer') or get(item, 'layers') or []):
                w = max(1, round((num(item, 'min_thickness') or [.2])[0] * self.k))
                for f in item:
                    if isinstance(f, list) and f[0] == 'filled_polygon' and cu in get(f, 'layer', [cu]):
                        p = [self.at(float(q[1]), float(q[2])) for q in get(f, 'pts') if q[0] == 'xy']
                        if len(p) > 2:
                            draw.polygon(p, fill=pour)
                            draw.line(p + p[:1], fill=pour, width=w)
        pads = [p for p in self.pads(side)]
        for p in pads:   # the clear ring round a pad that is not joined to the copper around it
            if p['here'] and p['open']:
                self.pad(draw, p, mask, .3)
        for item in self.tree[1:]:
            if item[0] == 'segment' and get(item, 'layer')[0] == cu:
                self.line(draw, num(item, 'start'), num(item, 'end'), num(item, 'width')[0], copper)
            if item[0] == 'arc' and get(item, 'layer', [''])[0] == cu:
                self.shape(draw, ['gr_arc'] + item[1:], copper, cu)
        for item in self.tree[1:]:
            if item[0] == 'via':
                x, y = self.at(*num(item, 'at')[:2])
                for r, c in ((num(item, 'size')[0] / 2, copper), ((num(item, 'drill') or [.3])[0] / 2, tuple(v // 2 for v in mask))):
                    r *= self.k
                    draw.ellipse([x - r, y - r, x + r, y + r], fill=c)
        for part in self.tree[1:]:
            if part[0] in ('module', 'footprint') and not self.skip.search(part[1]):
                x, y, *r = num(part, 'at')
                r = r[0] if r else 0
                for item in part:
                    if not isinstance(item, list):
                        continue
                    if item[0] in ('fp_line', 'fp_circle', 'fp_arc', 'fp_poly', 'fp_rect'):
                        for s in silks:
                            self.shape(draw, item, ink, s, (x, y, r))
                    elif item[0] == 'fp_text' and get(item, 'layer')[0] in silks:
                        tx, ty, *tr = num(item, 'at')
                        dx, dy = turn(tx, ty, r)
                        self.text(image, item, x + dx, y + dy, tr[0] if tr else 0, ink, side == 'B')
            elif part[0].startswith('gr_'):
                for s in silks:
                    if part[0] == 'gr_text' and get(part, 'layer')[0] == s:
                        tx, ty, *tr = num(part, 'at')
                        self.text(image, part, tx, ty, tr[0] if tr else 0, ink, side == 'B')
                    elif part[0] != 'gr_text':
                        self.shape(draw, part, ink, s)
        for p in pads:
            if p['here'] and not p['bare'] and p['open']:
                self.pad(draw, p, pad)
        for p in pads:
            if p['hole']:
                h = p['hole'] if len(p['hole']) > 1 and p['shape'] == 'oval' else p['hole'][:1] * 2
                self.pad(draw, {**p, 'size': h, 'shape': 'oval' if h[0] != h[1] else 'circle'}, hole)
        return image.resize((self.size[0] // 2, self.size[1] // 2), Image.LANCZOS)


if __name__ == '__main__':
    import sys
    b = Board(sys.argv[1], int(sys.argv[3]) if len(sys.argv) > 3 else 4096)
    print([round(v, 2) for v in b.box], b.size)
    b.paint('F').save(sys.argv[2] + '_f.png')
    b.paint('B').save(sys.argv[2] + '_b.png')
