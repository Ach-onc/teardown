"""Builds the computer mouse from its makers' own files: python assemble/mouse.py
The shell comes from their factory file, the board from their Altium drawing (altium.py), seated by its two screw posts."""
import re, sys
from kit import *
import altium

D = DOWN / 'open-mouse'
s = Step(D / 'glb/mouse.glb')
a = altium.Altium(D / 'QMKMouse.PcbDoc')
M = Model()
for name, color, metal, rough in (('shell', '#46546b', 0, .6), ('lever', '#1c1d20', 0, .6), ('wheel', '#d2562a', 0, .55), ('chip', '#1b1c1e', 0, .5), ('tin', '#c9ccd0', 1, .35), ('steel', '#a4a8ac', 1, .3), ('ceramic', '#b08a5c', 0, .5), ('black', '#151517', 0, .5), ('white', '#e4e4df', 0, .45),
                                  ('lens', '#dfe8ea', 0, .05), ('can', '#c4c7ca', 1, .28), ('gold', '#d8b25a', 1, .28), ('button', '#c9c3b4', 0, .5), ('led', '#cdbd74', 0, .12), ('ptfe', '#ecebe6', 0, .4), ('slot', '#26272a', 1, .5), ('infra', '#3b4450', 0, .15)):
    M.mat(name, color, metal, rough, opacity=.35 if name == 'lens' else 1.)

# the shell: seven printed pieces
for faces, (part, mat) in zip(s.solids(range(len(s.faces))), (('palm', 'shell'), ('top', 'shell'), ('bottom', 'shell'), ('thumb_buttons', 'lever'), ('wheel_guard', 'lever'), ('wheel', 'wheel'), ('wheel_arm', 'lever'))):
    M.add(part, mat, *s.join(faces))

# where the board sits: turned like the sensor's opening, its two holes on the two posts, resting on the ledge at 1.95 mm
T = np.radians(90 - 8.887)
R = np.array([[np.cos(T), -np.sin(T), 0], [np.sin(T), np.cos(T), 0], [0, 0, 1]])
posts, holes = np.array([[18.7, -3.7], [-18.8, -39.2]]), np.array([p['at'] for p in a.pads() if 3.4 < p['hole'] < 3.6])
shift = np.r_[(posts - holes @ R[:2, :2].T).mean(0), 1.95 + 1.6]
print('screw holes miss the posts by', np.abs(holes @ R[:2, :2].T + shift[:2] - posts).max().round(3), 'mm')


def put(part, mat, P, N, F, uv=None):
    M.add(part, mat, P @ R.T + shift, None if N is None else N @ R.T, F, uv)


# the bare board, painted from its drawing; heights: 0 = its top, -1.6 = its underside
(D / 'board').mkdir(exist_ok=True)
(D / 'board/board.kicad_pcb').write_text(a.kicad(), 'utf-8')
B = pcb.Board(D / 'board/board.kicad_pcb', 3400)
edge = np.array(a.edge())
if ((np.roll(edge[:, 0], -1) - edge[:, 0]) * (np.roll(edge[:, 1], -1) + edge[:, 1])).sum() > 0:
    edge = edge[::-1]
import mapbox_earcut as earcut
cut = [(np.array(p['at']), p['hole'] / 2) for p in a.pads() if p['hole'] > 1]
rings = [edge] + [np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)] for c, r in cut for t in [np.linspace(0, 2 * np.pi, 41)[:-1]]]
V = np.vstack(rings)
tri = earcut.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
u_, v_ = V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]
flat = u_[:, 0] * v_[:, 1] - u_[:, 1] * v_[:, 0]
tri = np.where((flat > 0)[:, None], tri, tri[:, ::-1])
x0, y0, x1, y1 = B.box
uv = np.c_[(V[:, 0] - x0) / (x1 - x0), (-V[:, 1] - y0) / (y1 - y0)]
for side, z, n in (('F', 0., 1), ('B', -1.6, -1)):
    M.mat('board_' + side, rough=.36, image=B.paint(side, mask=(16, 17, 20), copper=(44, 46, 52)))
    put('board', 'board_' + side, np.c_[V, np.full(len(V), z)], np.tile([0, 0, float(n)], (len(V), 1)), tri if n > 0 else tri[:, ::-1], uv)
M.mat('board_rim', '#5d5a3c', rough=.6)
for r in rings:
    n = len(r)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    put('board', 'board_rim', np.vstack([np.c_[r, np.zeros(n)], np.c_[r, np.full(n, -1.6)]]), None, np.r_[np.c_[i, i + n, j], np.c_[j, i + n, j + n]])

# parts whose 3D shape is packed inside the drawing
files = a.unpack(D / 'board/shapes')
KIND = {'SW': 'switches', 'J3': 'usb_port', 'J1': 'service_pins', 'U2': 'sensor', 'Qt': 'wheel_eyes', 'D1': 'wheel_lights'}
for b in a.bodies():
    if not b['embedded']:
        continue
    q = Step(D / f"glb/s{files[b['id']]['file'].split('.')[0]}.glb")
    name = a.parts[b['part']]['SOURCEDESIGNATOR']
    part = KIND[name[:2]]
    W = spin('z', b['spin']) @ spin('z', b['turn'][2]) @ spin('y', b['turn'][1]) @ spin('x', b['turn'][0])
    for i, (n, m, P, N, F) in enumerate(q.faces):
        c = q.color[m] if m is not None and q.color else (.5, .5, .5)
        size = q.hi[i] - q.lo[i]
        if part == 'switches':
            mat = 'button' if n.endswith('1') else 'tin' if q.hi[i][1] < .02 or max(abs(q.lo[i][0]), abs(q.hi[i][0])) > 0 and (q.hi[i][0] > 6.6 or q.lo[i][0] < -2.6) and q.hi[i][1] < 1.2 else 'black'
        elif part == 'sensor':
            mat = 'lens' if n.startswith('LM19') else 'gold' if m == 1 and False else 'chip' if m == 2 else 'tin' if m == 1 and size[1] < 6 and max(size[0], size[2]) < 3 else 'chip'
        elif part == 'service_pins':
            mat = 'gold' if size[0] < .8 and size[2] < .8 else 'black'
        elif part == 'usb_port':
            mat = 'steel' if sum(c) > .5 or m is None else 'black'
        else:
            mat = 'infra' if part == 'wheel_eyes' else 'lens' if c[2] > .6 and False else 'led' if sum(c) > 1.4 else 'tin' if sum(c) > .9 else 'white'
        put(part, mat, P @ W.T + b['at'], N @ W.T, F)

# the rest has an outline and a height in the drawing: chips get their legs, small parts their metal ends
pads = {}
for p in a.pads():
    w, h = p['top']
    if round(p['deg']) % 180 == 90:
        w, h = h, w
    pads.setdefault(p['part'], []).append((p, (p['at'][0] - w / 2, p['at'][1] - h / 2, p['at'][0] + w / 2, p['at'][1] + h / 2)))
marks = Marks(cell=(300, 300), cols=4, rows=2)
SAY = {'U5': ('RP2-B2', '20/21'), 'U1': ('25Q16JV', 'SIQ'), 'U3': ('2202K',), 'U4': ('2204K',)}
PART = {'U5': 'brain', 'U1': 'memory', 'U3': 'regulators', 'U4': 'regulators', 'Y1': 'clock', 'Z1': 'spark_guard'}
done = set()
for _, (q,) in a.items('ComponentBodies6'):
    q.i += 7
    k = q.get('H')
    q.i += 9
    p = altium.fields(q.block().d)
    c = a.parts[k]
    name = c['SOURCEDESIGNATOR']
    if p.get('MODEL.EMBED') == 'TRUE' or name.startswith(('LOGO', 'FID', 'SP')) or (k in done and name[0] == 'C'):
        continue
    done.add(k)
    O = np.array([q.get('2d') for _ in range(q.get('I'))]) * altium.MM
    if name[0] in 'CR' and name != 'Ra1' or name[:2] == 'FB':
        ends = [np.array(e[0]['at']) for e in pads[k]]
        ax = ends[1] - ends[0]
        ax /= np.linalg.norm(ax)
        c0, (L, W, H) = sum(ends) / 2, ((1.6, .8, .75) if '0603' in c['PATTERN'] else (2., 1.25, .55 if name[0] == 'R' else 1.))
        side = np.array([-ax[1], ax[0]])
        up = -1 if c['LAYER'] == 'BOTTOM' else 1
        def block(mat, u0, u1, w, z0, z1, soft):
            P, F = box((u0, -w / 2, z0), (u1, w / 2, z1), soft)
            Q = np.outer(P[:, 0], ax) + np.outer(P[:, 1], side) + c0
            Q = np.c_[Q, P[:, 2] * up - (1.6 if up < 0 else 0)]
            put('small_parts', mat, Q, None, F if up > 0 else F[:, ::-1])
        block('black' if name[0] in 'RF' else 'ceramic', -L / 2 + .2, L / 2 - .2, W - .04, .02, H - .02, .03)
        block('tin', -L / 2, -L / 2 + .36, W, 0, H, .05)
        block('tin', L / 2 - .36, L / 2, W, 0, H, .05)
        continue
    H = altium.mil(p['OVERALLHEIGHT'])
    if name[0] == 'D':                                          # colour lights: a white box with a clear round window
        up = -1 if c['LAYER'] == 'BOTTOM' else 1
        c0 = (O.min(0) + O.max(0)) / 2
        z = lambda v: v * up - (1.6 if up < 0 else 0)
        for mat, (P, F) in (('white', rounded(c0 - 2.5, c0 + 2.5, .25, *sorted((z(.05), z(H))))), ('led', prism(np.c_[c0[0] + 1.95 * np.cos(np.linspace(0, 6.2832, 49)[:-1]), c0[1] + 1.95 * np.sin(np.linspace(0, 6.2832, 49)[:-1])], *sorted((z(H - .1), z(H + .02)))))):
            put('lights', mat, P, None, F)
        continue
    lo, hi = O.min(0), O.max(0)
    if name == 'Z1':
        ps = np.array([e[1] for e in pads[k]])
        lo, hi = [min(lo[0], hi[0]), lo[1]], [hi[0], hi[1]]
    part = PART.get(name, 'small_parts')
    ps = [e[1] for e in pads[k]]
    if name == 'U1':                                            # the drawing's outline includes the legs' slope; the body is 5.28 mm wide
        c0 = (lo + hi) / 2
        lo, hi = c0 - 2.64, c0 + 2.64
    P, F = box((*lo, .08), (*hi, H), .08)
    put(part, 'can' if name == 'Y1' else 'chip', P, None, F)
    if name == 'U5':
        for x0_, y0_, x1_, y1_ in ps:
            if max(x1_ - x0_, y1_ - y0_) < 2:
                c0 = np.array([(x0_ + x1_) / 2, (y0_ + y1_) / 2])
                e = np.clip(c0, lo - .01, hi + .01)
                P, F = box((*(e - .1), .02), (*(e + .1), .22))
                put(part, 'tin', P, None, F)
    elif name != 'Y1':
        for P, F in legs(lo, hi, H * .5, ps):
            put(part, 'tin', P, None, F)
    if name in SAY:
        Q, N, F, uv = marks.quad(lo + .25 if name != 'U3' and name != 'U4' else lo + .1, hi - .25 if name != 'U3' and name != 'U4' else hi - .1, H + .006, SAY[name], tall=(hi - lo)[1] > (hi - lo)[0] * 1.2)
        put(part, 'chip_writing', Q, N, F, uv) if 'chip_writing' in M.mats else M.mats.setdefault('chip_writing', dict(color='#ffffff', metal=0., rough=.5, image=marks.im, glow=0., opacity=1.)) and put(part, 'chip_writing', Q, N, F, uv)

# screws: two through the levers and the board into the posts, one through the top
for x, y, z, l in ((18.7, -3.7, 6.35, 9.4), (-18.8, -39.2, 8.54, 11.6)):
    P, F, cross = screw(np.array([x, y, z]), l, 2.3, 4.2)
    M.add('screws', 'steel', P, None, F)
    for q, f in cross:
        M.add('screws', 'slot', q, None, f)

# slippery feet, stuck on as with the real kit (their exact place is a guess)
for x, y, w, h in ((2, 29, 22, 6), (-6, -83, 24, 6)):
    P, F = rounded((x - w / 2, y - h / 2), (x + w / 2, y + h / 2), h / 2 - .01, -5.4, -4.6)
    M.add('feet', 'ptfe', P, None, F)

print('box', M.box())
print('parts, triangles', M.save(DOWN / 'teardown-models/mouse/model.glb'))
