"""Builds the North Star AR headset from its makers' own files: python assemble/headset.py
The whole assembly is their factory file. Their display board is only a plain lump in there, so it is swapped for the real drawing.
Made up here: the picture on the displays and the small sensor board inside the hand tracker."""
import json, math, re, sys
from PIL import ImageDraw, ImageFilter, ImageFont
from kit import *
import altium

D = DOWN / 'ar-headset'
S = Step(D / 'glb/ns.glb')
H = Model()
for name, color, metal, rough in (('print_white', '#dcdcd8', 0, .55), ('print_black', '#1d1e21', 0, .58), ('foam', '#26272b', 0, .95), ('alu', '#c3c6ca', 1, .34), ('steel', '#a9adb2', 1, .3), ('dark_steel', '#3c3e42', 1, .4), ('brass', '#cda95a', 1, .3), ('rubber', '#141416', 0, .85),
                                  ('mirror', '#7d8c98', .9, .04), ('tracker_metal', '#b4b7bc', 1, .32), ('tracker_glass', '#0a0507', 0, .05), ('tracker_black', '#17181a', 0, .5), ('film', '#c8b48a', 0, .4), ('fabric', '#9a9da2', .6, .6), ('led_window', '#7de0a0', 0, .2), ('panel_glass', '#08090c', 0, .05), ('panel_back', '#b9bcc0', 1, .35),
                                  ('chip', '#1b1c1e', 0, .5), ('tin', '#c9ccd0', 1, .35), ('ceramic', '#b08a5c', 0, .5), ('coil', '#3a3b3e', .2, .6), ('white', '#e4e4df', 0, .45), ('gold', '#d8b25a', 1, .28), ('lens', '#2a1420', 0, .04), ('button', '#c9c3b4', 0, .5), ('led', '#e8e2c4', 0, .15)):
    H.mat(name, color, metal, rough, opacity=.5 if name == 'mirror' else 1.)

groups = {}
for i, f in enumerate(S.faces):
    groups.setdefault(f[0].lstrip('#'), []).append(i)
BODY = {'110-001': ('optics_frame', 'print_white'), '111-001': ('display_tray_l', 'print_white'), '112-001': ('display_tray_r', 'print_white'), '113-001': ('slide_mount_l', 'print_black'), '114-001': ('slide_mount_r', 'print_black'), '113-002': ('slide_clamp_l', 'print_black'), '114-002': ('slide_clamp_r', 'print_black'),
        '115-002': ('brow_rest', 'print_black'), '120-001': ('halo', 'print_white'), '120-003': ('halo_lid', 'print_black'), '120-004': ('halo_lid_front', 'print_black'), '120-005': ('halo_cap_l', 'print_black'), '120-006': ('halo_cap_r', 'print_black'), '121-001': ('board_holder', 'print_black'), '121-002': ('plug_holder', 'print_black'),
        '210-001': ('forehead_shell', 'print_black'), '210-002 AESTHETIC': ('forehead_band', 'print_black'), '210-003': ('hinge_cap', 'print_black'), '210-004': ('hinge_base', 'print_black'), '220-001': ('rear_hinge_base', 'print_black'), '220-002': ('rear_hinge_cap', 'print_black'), '230-001': ('side_arm_l', 'print_black'), '240-001': ('side_arm_r', 'print_black'),
        '230-002': ('brake_housing_l', 'print_black'), '240-002': ('brake_housing_r', 'print_black'), '230-003': ('brake_button_l', 'print_black'), '240-003': ('brake_button_r', 'print_black'), '630-001': ('spring_l', 'steel'), '630-002': ('spring_r', 'steel'), '110-005': ('end_cap_l', 'print_black'), '110-006': ('end_cap_r', 'print_black'),
        '500-001': ('mirror_l', 'mirror'), '500-002': ('mirror_r', 'mirror'), '900-003': ('padding', 'foam'), '900-002': ('grip_pad', 'rubber'), '900-005': ('slide_bar', 'alu'), '670-001': ('washer', 'rubber'),
        'MAIN_HOUSING': ('tracker_case', 'tracker_metal'), 'HOUSING_FRAME': ('tracker_frame', 'tracker_black'), 'MAIN_LENS': ('tracker_window', 'tracker_glass'), 'TPU_DECO': ('tracker_seal', 'rubber'), 'TPU_ADHESIVE': ('tracker_tape', 'film'), 'CONDUCTIVE_FABRIC': ('tracker_shield', 'fabric'), 'SUPPORT_SPONGE': ('tracker_foam', 'foam'), 'USB_SPONGE': ('tracker_foam', 'foam'), 'CONDUCTIVE_SPONGE': ('tracker_foam', 'foam'), 'LED_LENS': ('tracker_lamp', 'led_window'), 'LED_LENS_ADHESIVE': ('tracker_lamp', 'film')}
# in this file "left" is at +x, seen from the front that is the right-hand side
bodies, small = {}, {'640-001': ('screw', 'steel'), '650-001': ('screw', 'dark_steel'), '640-002': ('bolt', 'steel'), '660-001': ('nut', 'steel'), '690-001': ('insert', 'brass')}
for n, faces in groups.items():
    if n not in BODY:
        assert n in small or n.startswith(('700', 'Driver')), n
        continue
    part, mat = BODY[n]
    lumps = S.solids(faces)
    for l in lumps:
        name = part
        if len(lumps) > 1:                                      # one at each side of the head
            name = f"{part}_{'l' if (S.lo[l].min(0) + S.hi[l].max(0))[0] > 0 else 'r'}"
        P, N, F = S.join(l)
        H.add(name, mat, P, N, F)
        bodies.setdefault(name, []).append((P, F))

# fasteners: each goes with the piece its head lies on, and comes out head first
from scipy.spatial import cKDTree
cloud = {}
for n, l in bodies.items():
    q = []
    for P, F in l:
        a, b, c = (P[F[:, k]] for k in range(3))
        w = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        k = np.random.default_rng(1).choice(len(F), 14000, p=w / w.sum())
        u, v = np.random.default_rng(2).random((2, 14000))
        u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
        q.append(a[k] + (b - a)[k] * u[:, None] + (c - a)[k] * v[:, None])
    cloud[n] = cKDTree(np.vstack(q))
rides, count = {}, {}
for n, (kind, mat) in small.items():
    for l in S.solids(groups[n]):
        P, N, F = S.join(l)
        c = P.mean(0)
        axis = np.linalg.svd(P - c, full_matrices=False)[2]
        spread = [np.ptp((P - c) @ v) for v in axis]
        round_ = [np.std(np.linalg.norm((P - c) - np.outer((P - c) @ v, v), axis=1)) for v in axis]
        # the axis is where the normals of the round sides never point
        v = np.linalg.eigh((N.T @ N))[1][:, 0] if kind != 'insert' else np.linalg.eigh((N.T @ N))[1][:, 0]
        t = (P - c) @ v
        r = np.linalg.norm((P - c) - np.outer(t, v), axis=1)
        if kind in ('screw', 'bolt'):
            v = v if r[t > np.percentile(t, 80)].max() > r[t < np.percentile(t, 20)].max() else -v
        t = (P - c) @ v
        tip = c + v * t.max()
        near = {k: tree.query(tip + v * -.8)[0] for k, tree in cloud.items() if not k.startswith(('tracker', 'washer', 'mirror'))}
        host = min(near, key=near.get)
        if kind in ('insert', 'nut'):                           # comes out on the side it was put in from: away from the middle of its piece
            m = np.vstack([p for p, _ in bodies[host]])
            v = v if v @ (c - (m.min(0) + m.max(0)) / 2) > 0 else -v
        w = np.round(v * 4) / 4
        key = (kind, host, tuple(w))
        i = count.setdefault(key, len([k for k in count if k[:2] == key[:2]]) + 1)
        name = f"{kind}_{i}_on_{host}"
        rides[name] = dict(on=host, dir=[float(w[0]), float(w[2]), float(-w[1])], kind=kind)
        H.add(name, mat, P, N, F)

# displays: a thin glass tray; the lit side is the one that looks at the mirrors
def scene():
    """What a wearer sees: black stays see-through, light floats in the room."""
    im = Image.new('RGB', (1440, 1600), (2, 3, 6))
    d = ImageDraw.Draw(im)
    f = lambda px: ImageFont.truetype(pcb.FONT, px)
    c = (720, 760)
    for r, w, ink in ((430, 5, (40, 120, 190)), (400, 2, (24, 70, 120)), (300, 3, (30, 90, 150))):
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=ink, width=w)
    for i in range(72):
        a = i * math.pi / 36
        r0, r1 = (372, 398) if i % 6 else (352, 398)
        d.line([c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a), c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)], fill=(90, 190, 255), width=4 if i % 6 else 8)
    d.arc([c[0] - 430, c[1] - 430, c[0] + 430, c[1] + 430], 200, 318, fill=(255, 170, 60), width=22)
    cube = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) @ spin('y', 34).T @ spin('x', 24).T * 120
    for i in range(8):
        for j in range(i):
            if bin(i ^ j).count('1') == 1:
                d.line([c[0] + cube[i][0], c[1] - cube[i][1], c[0] + cube[j][0], c[1] - cube[j][1]], fill=(150, 240, 255), width=9)
    for x, t in ((330, 'MAIL  3'), (720, '10:42'), (1110, '21 C')):
        w = d.textlength(t, font=f(64))
        d.rounded_rectangle([x - 165, 1310, x + 165, 1430], 26, outline=(70, 160, 230), width=5)
        d.text((x - w / 2, 1332), t, font=f(64), fill=(210, 240, 255))
    w = d.textlength('NORTH  012', font=f(56))
    d.text((720 - w / 2, 190), 'NORTH  012', font=f(56), fill=(255, 190, 90))
    blur = im.filter(ImageFilter.GaussianBlur(18))
    return Image.fromarray(np.clip(np.asarray(im).astype(int) + np.asarray(blur) * 1.1, 0, 255).astype(np.uint8))


H.mat('picture', '#3a3a3a', rough=.08, image=scene(), glow=.75)
for l in S.solids(groups['700-002']):
    side = 'l' if S.lo[l].min(0)[0] > 0 else 'r'
    big = sorted(l, key=lambda i: -np.linalg.norm(np.cross(S.faces[i][2][S.faces[i][4][:, 1]] - S.faces[i][2][S.faces[i][4][:, 0]], S.faces[i][2][S.faces[i][4][:, 2]] - S.faces[i][2][S.faces[i][4][:, 0]]), axis=1).sum())[:2]
    mirror = np.vstack([p for p, _ in bodies['mirror_' + side]]).mean(0)
    for i in l:
        _, _, P, N, F = S.faces[i]
        lit = i in big and N.mean(0) @ (mirror - P.mean(0)) > 0
        H.add('display_' + side, 'panel_glass' if lit else 'panel_back', P, N, F)
        if lit:
            n = N.mean(0) / np.linalg.norm(N.mean(0))
            up = np.array([0, 0, 1.]) - n * n[2]                # short edge across, long edge up: find the true edges
            Q = P - P.mean(0)
            t = np.linspace(0, np.pi, 721)
            u0 = up / np.linalg.norm(up)
            v0 = np.cross(n, u0)
            area = [np.ptp(Q @ (u0 * np.cos(a) + v0 * np.sin(a))) * np.ptp(Q @ (v0 * np.cos(a) - u0 * np.sin(a))) for a in t]
            a = t[int(np.argmin(area))]
            e1, e2 = u0 * np.cos(a) + v0 * np.sin(a), v0 * np.cos(a) - u0 * np.sin(a)
            if np.ptp(Q @ e1) < np.ptp(Q @ e2):
                e1, e2 = e2, -e1
            if e1[2] < 0:
                e1, e2 = -e1, -e2
            right = np.cross(e1, n)
            mid = P.mean(0) + sum(e * ((Q @ e).max() + (Q @ e).min()) / 2 for e in (e1, right))
            h, w = np.ptp(Q @ e1) / 2 * .93, np.ptp(Q @ right) / 2 * .955
            print('display', side, 'normal', n.round(2), 'size', (2 * h / .93, 2 * w / .955))
            C = np.array([mid - right * w - e1 * h, mid + right * w - e1 * h, mid + right * w + e1 * h, mid - right * w + e1 * h]) + n * .05
            H.add('display_' + side, 'picture', C, np.tile(n, (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 1], [1, 1], [1, 0], [0, 0.]]))

# ---- the display board, from its Altium drawing
A = altium.Altium(D / 'display.PcbDoc')
lump = [i for i in groups['Driver Board Reference Optimized']]
top = max((i for i in lump if S.faces[i][3].mean(0)[2] > .9), key=lambda i: np.prod((S.hi[i] - S.lo[i])[:2]))
n = S.faces[top][3].mean(0)
n /= np.linalg.norm(n)
X = np.array([1., 0, 0])
Y = np.cross(n, X)
R = np.stack([X, Y, n], 1)
Q = S.faces[top][2]
edge = np.array(A.edge())
e = (edge.min(0) + edge.max(0)) / 2
c = X * (Q @ X).max() / 2 + X * (Q @ X).min() / 2 + Y * ((Q @ Y).max() + (Q @ Y).min()) / 2 + n * (Q @ n).mean()
thick = 1.6


def put(part, mat, P, N, F, uv=None):
    H.add(part, mat, (P - [*e, 0]) @ R.T + c, None if N is None else N @ R.T, F, uv)


text = A.kicad()
text = re.sub(r'\n\(gr_text "[A-Z]{1,3}\d+"[^\n]*', '', text)       # hidden notes in the drawing: component numbers left where they fell
text = re.sub(r'\n\(gr_poly [^\n]*SilkS[^\n]*', '', text)
(D / 'board.kicad_pcb').write_text(text, 'utf-8')
B = pcb.Board(D / 'board.kicad_pcb', 3400)
import mapbox_earcut as earcut
if ((np.roll(edge[:, 0], -1) - edge[:, 0]) * (np.roll(edge[:, 1], -1) + edge[:, 1])).sum() > 0:
    edge = edge[::-1]
rings = [edge] + [np.c_[p['at'][0] + p['hole'] / 2 * np.cos(t), p['at'][1] + p['hole'] / 2 * np.sin(t)] for p in A.pads() if p['hole'] > 1 for t in [np.linspace(0, 2 * np.pi, 41)[:-1]]]
V = np.vstack(rings)
tri = earcut.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
u_, v_ = V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]
tri = np.where((u_[:, 0] * v_[:, 1] - u_[:, 1] * v_[:, 0] > 0)[:, None], tri, tri[:, ::-1])
x0, y0, x1, y1 = B.box
uv = np.c_[(V[:, 0] - x0) / (x1 - x0), (-V[:, 1] - y0) / (y1 - y0)]
for side, z, m in (('F', 0., 1), ('B', -thick, -1)):
    H.mat('board_' + side, rough=.36, image=B.paint(side, mask=(12, 52, 34), copper=(32, 92, 58)))
    put('display_board', 'board_' + side, np.c_[V, np.full(len(V), z)], np.tile([0, 0, float(m)], (len(V), 1)), tri if m > 0 else tri[:, ::-1], uv)
H.mat('board_rim', '#8d8a52', rough=.6)
for r in rings:
    k = len(r)
    i, j = np.arange(k), (np.arange(k) + 1) % k
    put('display_board', 'board_rim', np.vstack([np.c_[r, np.zeros(k)], np.c_[r, np.full(k, -thick)]]), None, np.r_[np.c_[i, i + k, j], np.c_[j, i + k, j + k]])

PART = {'U2': 'video_chip', 'U3': 'board_brain', 'U5': 'panel_power', 'U7': 'lamp_driver', 'U8': 'lamp_driver', 'J1': 'video_plug', 'L': 'coils'}
which = lambda name: PART.get(name) or ('coils' if re.fullmatch(r'L\d', name) else 'panel_plugs' if name.startswith('CON') or name in ('J2', 'J3', 'J4') else 'board_parts')
files = A.unpack(D / 'shapes')
for b in A.bodies():
    if not b['embedded']:
        continue
    q = Step(D / f"glb/s{files[b['id']]['file'].split('.')[0]}.glb")
    name = A.parts[b['part']].get('SOURCEDESIGNATOR', 'Y3')
    W = spin('z', b['spin']) @ spin('z', b['turn'][2]) @ spin('y', b['turn'][1]) @ spin('x', b['turn'][0])
    for i, (_, m, P, N, F) in enumerate(q.faces):
        col = [float(v) ** .4545 for v in q.color[m]] if m is not None and q.color else [.8, .8, .8]
        mat = 'steel' if name == 'J1' and min(col) > .4 else 'gold' if col[0] - col[2] > .25 else 'tin' if min(col) > .55 else 'chip'
        put(which(name), mat, P @ W.T + b['at'], N @ W.T, F)
pads = {}
for p in A.pads():
    w, h = p['top']
    if round(p['deg']) % 180 == 90:
        w, h = h, w
    pads.setdefault(p['part'], []).append((p, (p['at'][0] - w / 2, p['at'][1] - h / 2, p['at'][0] + w / 2, p['at'][1] + h / 2)))
marks = Marks(cell=(300, 300), cols=4, rows=2)
SAY = {'U2': ('ANX7350',), 'U3': ('SAMD21', 'G18A'), 'U7': ('TPS61194',), 'U8': ('TPS61194',)}
done, SIZE = set(), {'0201': (.6, .3), '0402': (1., .5), '0603': (1.6, .8), '0805': (2., 1.25), '1206': (3.2, 1.6), '1608': (1.6, .8), '2520': (2.5, 2.)}
for _, (q,) in A.items('ComponentBodies6'):
    q.i += 7
    k = q.get('H')
    q.i += 9
    p = altium.fields(q.block().d)
    if k not in A.parts and not (isinstance(k, int) and k < len(A.parts)):
        continue
    cc = A.parts[k]
    name = cc.get('SOURCEDESIGNATOR', 'Y3')
    O = np.array([q.get('2d') for _ in range(q.get('I'))]) * altium.MM
    if p.get('MODEL.EMBED') == 'TRUE' or k in done or len(O) < 3 or k not in pads:
        continue
    done.add(k)
    up = -1 if cc.get('LAYER') == 'BOTTOM' else 1
    zz = lambda v: v * up - (thick if up < 0 else 0)
    pat = cc.get('PATTERN', '')
    size = next((v for s_, v in SIZE.items() if s_ in pat), None)
    tall = max(altium.mil(p.get('MODEL.EXTRUDED.MAXZ') or p['OVERALLHEIGHT']), .3)
    if len(pads[k]) == 2 and (size or name[0] in 'DYL'):
        ends = [np.array(e_[0]['at']) for e_ in pads[k]]
        ax = ends[1] - ends[0]
        ax /= np.linalg.norm(ax)
        c0 = sum(ends) / 2
        side = np.array([-ax[1], ax[0]])
        if not size:
            size = np.ptp(O @ ax), np.ptp(O @ side)
        L, W = size
        def block(mat, u0, u1, w, z0, z1, soft):
            P, F = box((u0, -w / 2, z0), (u1, w / 2, z1), soft)
            Q = np.outer(P[:, 0], ax) + np.outer(P[:, 1], side) + c0
            put(which(name), mat, np.c_[Q, zz(1) * 0 + P[:, 2] * up - (thick if up < 0 else 0)], None, F if up > 0 else F[:, ::-1])
        m = {'R': 'chip', 'C': 'ceramic', 'F': 'chip', 'L': 'coil', 'D': 'led' if 'Dialight' in pat else 'chip', 'Y': 'tin'}[name[0]]
        t_ = .22 * L if name[0] in 'RCF' else .1 * L
        block(m, -L / 2 + t_ * .9, L / 2 - t_ * .9, W * .96, .02, tall - .02, .03 * min(1, W))
        for s0 in (-L / 2, L / 2 - t_):
            block('tin', s0, s0 + t_, W, 0, tall if name[0] in 'RCF' else tall * .3, .03 * min(1, W))
        continue
    ring = O if ((np.roll(O[:, 0], -1) - O[:, 0]) * (np.roll(O[:, 1], -1) + O[:, 1])).sum() < 0 else O[::-1]
    lo, hi = O.min(0), O.max(0)
    legged = any(s_ in pat for s_ in ('TPS61194', 'SOT23', 'SOT-563'))
    conn = name.startswith(('CON', 'J'))
    if legged:
        ps = [e_[1] for e_ in pads[k] if min(e_[1][2] - e_[1][0], e_[1][3] - e_[1][1]) < 1.2]
        inner = [(lo[0], hi[0]), (lo[1], hi[1])]
        for P, F in legs(lo, hi, tall, ps):
            put(which(name), 'tin', P, None, F)
    P, F = prism(ring, *sorted((zz(.03), zz(tall))))
    put(which(name), 'white' if conn and False else 'chip', P, None, F)
    if name in SAY and up > 0:
        m = (hi - lo) * .1
        P, N, F, w_ = marks.quad(lo + m, hi - m, tall + .012, SAY[name], tall=(hi - lo)[1] > (hi - lo)[0] * 1.2)
        H.mats.setdefault('writing', dict(color='#ffffff', metal=0., rough=.5, image=marks.im, glow=0., opacity=1.))
        put(which(name), 'writing', P, N, F, w_)

# ---- inside the hand tracker: two cameras 40 mm apart and three infrared lamps on a small board (a likeness, their inside is not public)
W = [f for f in groups['MAIN_LENS']]
g = max(W, key=lambda i: np.linalg.norm(np.ptp(S.faces[i][2], axis=0)))
Q, m = S.faces[g][2], S.faces[g][3].mean(0)
m /= np.linalg.norm(m)
if m @ (Q.mean(0) - np.vstack([S.faces[i][2] for i in groups['MAIN_HOUSING']]).mean(0)) < 0:
    m = -m
u = np.array([1., 0, 0])
v = np.cross(m, u)
hull = np.vstack([S.faces[i][2] for i in groups['HOUSING_FRAME']])
at = u * 0 + v * ((hull @ v).max() + (hull @ v).min()) / 2 + m * ((Q @ m).max() - 7.2)
T = np.stack([u, v, m], 1)
print('tracker looks to', m.round(2), 'depth of case', np.ptp(np.vstack([S.faces[i][2] for i in groups['MAIN_HOUSING']]) @ m).round(1))
place = lambda P: P @ T.T + at
H.mat('sensor_board', rough=.4, image=sketch(68, 13, [(14 + i * .8 + s_ * 40 - .21, y - .4, 14 + i * .8 + s_ * 40 + .21, y + .4) for s_ in (0, 1) for i in range(-3, 4) for y in (1.1, 11.9)], seed=5, mask=(16, 44, 34)))
P, F = box((-34, -6.5, -1), (34, 6.5, 0), 0)
H.add('tracker_board', 'board_rim', place(P), None, F)
P = np.array([[-34, -6.5, .02], [34, -6.5, .02], [34, 6.5, .02], [-34, 6.5, .02]])
H.add('tracker_board', 'sensor_board', place(P), np.tile(m, (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 1], [1, 1], [1, 0], [0, 0.]]))
for x in (-20, 20):
    P, F = box((x - 4.2, -4.2, 0), (x + 4.2, 4.2, 1.6), .25)
    H.add('tracker_eyes', 'chip', place(P), None, F)
    P, F = collar((x, 0), 1.7, 3.4, 1.5, 4.2, teeth=0)
    H.add('tracker_eyes', 'chip', place(P), None, F)
    P, N, F = ball(np.zeros(3), 1.0, 40)
    P = P[:, [0, 2, 1]] * [1.9, 1.9, 1.1] + [x, 0, 3.3]
    H.add('tracker_eyes', 'lens', place(P), None, F[:, ::-1])
for x in (-31, 0, 31):
    P, F = box((x - 1.75, -1.75, 0), (x + 1.75, 1.75, .9), .15)
    H.add('tracker_lamps', 'white', place(P), None, F)
    P, F = prism(np.c_[x + 1.3 * np.cos(np.linspace(0, 6.2832, 41)[:-1]), 1.3 * np.sin(np.linspace(0, 6.2832, 41)[:-1])], .85, 1.0)
    H.add('tracker_lamps', 'lens', place(P), None, F)

(D / 'rides.json').write_text(json.dumps(dict(rides=rides, look=[float(x) for x in m])))
print(len(rides), 'groups of fasteners', {k: len([r for r in rides.values() if r['on'] == k]) for k in {r['on'] for r in rides.values()}})
print('box', H.box())
print('parts, triangles', H.save(DOWN / 'teardown-models/ar-headset/model.glb'))
