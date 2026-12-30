"""The open laptop: 13 factory files put together. Every part sits where its own screw holes say it should.
python assemble/laptop.py   -> downloads/teardown-models/laptop/model.glb"""
import re

from PIL import ImageDraw, ImageFont
from kit import *

D = DOWN / 'open-laptop'
G = D / 'glb'
L = Model()
A = lambda *v: np.array(v, float)

for n, *k in (('case', '#4a4d53', 1, .4), ('black plastic', '#17181a', 0, .45), ('chip', '#1b1c1e', 0, .5), ('white plastic', '#dcdad2', 0, .45), ('ivory plastic', '#cdc6a6', 0, .45),
              ('tin', '#c9ccd0', 1, .26), ('gold', '#d9ab58', 1, .24), ('steel', '#b9bcc1', 1, .28), ('ferrite', '#2a2b2d', 0, .62), ('capacitor', '#a88d6e', 0, .5), ('resistor', '#131416', 0, .4),
              ('usb blue', '#174a9c', 0, .4), ('red plastic', '#a01812', 0, .4), ('lens', '#e7f0dc', 0, .2), ('black key', '#121315', 0, .5), ('stem', '#5b3a22', 0, .4), ('cell wrap', '#1c5f8c', 0, .3),
              ('cell end', '#c4c7cc', 1, .22), ('cell ring', '#e9e9e6', 0, .5), ('rubber', '#141415', 0, .85), ('ball', '#0f1012', 0, .12), ('acrylic', '#101114', 0, .1), ('mark', '#8f8b7c', 0, .5), ('heat plate', '#27282b', 1, .4),
              ('ribbon', '#b06a2c', 0, .35), ('hinge', '#5a5d63', 1, .34), ('silicon', '#33363c', .5, .16), ('ram', '#191a1c', 0, .5)):
    L.mat(n, *k)


def whole(name, part, mat, rows, at, pick=None):
    s = Step(G / f'{name}.glb')
    P, N, F = s.join(pick(s) if pick else range(len(s.faces)))
    L.add(part, mat, *move(P, N, rows, A(*at)), F)
    return s


# ---- the metal case. The main box stays where it is, everything else is measured from it.
XYZ = ('x', 'y', 'z')
whole('box', 'case', 'case', XYZ, (0, 0, 0))
whole('bottom', 'bottom_plate', 'case', XYZ, (30.9, -94, 76))
whole('bezel', 'key_frame', 'case', XYZ, (30.9, -92, 76.05))
whole('portsa', 'panel_left', 'acrylic', ('-z', 'x', '-y'), (-162, -127.05, 19.1))
whole('portsb', 'panel_right', 'acrylic', ('z', 'x', 'y'), (116, -127.05, 145.45))
for x in (-146, 100):
    for z in (22, 192):
        P, F = tube((0, 0, 0), (2.4, 0, 0), 6)
        L.add('feet', 'rubber', P @ spin('z', -90).T + A(x, -126, z), None, F)
bottom = Step(G / 'bottom.glb')
heads = {tuple(((bottom.lo[i] + bottom.hi[i]) / 2)[[0, 2]].round(1)) for i in range(len(bottom.faces)) if abs(bottom.hi[i][0] - bottom.lo[i][0] - 4) < .1 and abs(bottom.hi[i][2] - bottom.lo[i][2] - 4) < .1}
for x, z in heads:                                                   # the screws of the bottom plate
    P, F = tube((0, 0, 0), (.85, 0, 0), 1.85)
    L.add('screws', 'steel', P @ spin('z', -90).T + A(x + 30.9, -124.05, z + 76), None, F)
    for a, b in ((1.25, .28), (.28, 1.25)):
        P, F = box((-a, -.02, -b), (a, .03, b))
        L.add('screws', 'black plastic', P + A(x + 30.9, -124.93, z + 76), None, F)

# ---- the motherboard hangs upside down from the case
B = pcb.Board(D / 'reform2-motherboard-pcb__reform2-motherboard.kicad_pcb', 4096, 'badge|logo|mntreform')
S = Step(G / 'motherboard.glb')
hang = lambda P, N=None: move(P, N, ('-x', '-z', '-y'), A(154.4, -111.9, -13.5))
DARK = dict(mask=(9, 34, 27), copper=(24, 72, 52), pad=(214, 172, 92), ink=(226, 230, 224))
green = [i for i in range(len(S.faces)) if S.faces[i][1] == 27]
paint_board(L, B, S, green, 'mainboard', {s: B.paint(s, **DARK) for s in 'FB'}, hang, 'main_board')
PARTS, WHO = owners(B, S)
HOME = {'U9': 'usb_hub', 'U10': 'screen_chip', 'U2': 'charger_chip', 'U4': 'battery_watch', 'U6': 'battery_watch', 'U3': 'sound_chip', 'U18': 'boss_chip', 'BT1': 'clock', 'U5': 'clock', 'Y4': 'clock',
        'U7': 'regulators', 'U12': 'regulators', 'L1': 'regulators', 'L3': 'regulators', 'L4': 'regulators', 'J5': 'usb_ports', 'J6': 'usb_ports', 'J17': 'usb_ports', 'J4': 'hdmi_port', 'P1': 'net_port', 'J3': 'card_slot',
        'J7': 'audio_port', 'J1': 'power_port', 'U1': 'module_slot', 'U11': 'wifi_slot', 'J11': 'wifi_slot', 'J10': 'ssd_slot'}
ROLE = {0: 'black plastic', 1: 'gold', 2: 'tin', 3: 'ivory plastic', 4: 'red plastic', 5: 'steel', 6: 'steel', 7: 'chip', 8: 'tin', 9: 'resistor', 10: 'mark', 11: 'capacitor', 12: 'chip', 13: 'ferrite', 14: 'steel',
        15: 'tin', 16: 'black plastic', 17: 'lens', 18: 'lens', 19: 'ivory plastic', 20: 'mark', 21: 'ferrite', 22: 'ferrite', 23: 'ferrite', 24: 'mark', 25: 'black plastic', 26: 'black plastic'}
# parts that came without colours: the biggest lump, the second one, and all the small pins
PLAIN = {'U1': ('black plastic', 'black plastic', 'gold'), 'J10': ('black plastic', 'steel', 'gold'), 'U11': ('black plastic', 'steel', 'gold'), 'J11': ('steel', 'steel', 'tin'), 'J15': ('ivory plastic', 'black plastic', 'tin'),
         'J13': ('black plastic', 'black plastic', 'tin'), 'J2': ('black plastic', 'black plastic', 'tin'), 'J5': ('steel', 'usb blue', 'gold'), 'J6': ('steel', 'usb blue', 'gold'), 'J17': ('steel', 'usb blue', 'gold'),
         'J3': ('steel', 'black plastic', 'gold'), 'J7': ('black plastic', 'steel', 'tin'), 'J8': ('steel', 'black plastic', 'tin'), 'L1': ('ferrite', 'tin', 'tin'), 'L3': ('ferrite', 'tin', 'tin'), 'L4': ('ferrite', 'tin', 'tin')}
marks = Marks()
chips = []
for w in range(-1, len(PARTS)):
    mine = [i for i in np.where(WHO == w)[0] if S.faces[i][1] != 27]
    if not mine:
        continue
    ref, value, lo, hi, turn = PARTS[w] if w >= 0 else ('?', '', None, None, 0)
    kind = ref.rstrip('0123456789')
    big = kind == 'C' and S.hi[mine].max(0)[2] > 5
    part = HOME.get(ref) or ('regulators' if big or ref in ('Q1', 'Q2', 'Q15', 'Q17') else 'plugs' if kind == 'J' else 'buttons' if kind == 'SW' else 'small_parts')
    for c in {S.faces[i][1] for i in mine} - {None}:
        role = ROLE[c]
        if ref == 'J1' or big and role == 'mark':
            role = 'black plastic'
        P, N, F = S.join([i for i in mine if S.faces[i][1] == c])
        L.add(part, role, *hang(P, N), F)
    lumps = S.solids([i for i in mine if S.faces[i][1] is None])
    size = [np.prod(S.hi[s].max(0) - S.lo[s].min(0) + .01) for s in lumps]
    for j, s in enumerate(lumps):
        names = PLAIN.get(ref, ('tin', 'tin', 'tin'))
        P, N, F = S.join(s)
        L.add(part, names[0] if j == 0 else names[1] if size[j] > size[0] * .12 else names[2], *hang(P, N), F)
    if kind == 'U' and ref not in ('U1', 'U11'):
        dark = [i for i in mine if S.faces[i][1] in (0, 7, 12, 16) or S.faces[i][1] is None]
        if not dark:
            continue
        top = max(S.hi[i][2] for i in dark)
        lid = [i for i in dark if S.hi[i][2] > top - .02 and S.lo[i][2] > top - .02]
        a, b = S.lo[lid].min(0), S.hi[lid].max(0)
        if min((b - a)[:2]) > .9:
            m = (b - a) * .06
            P, N, F, uv = marks.quad(a + m, b - m, top + .015, [w.strip('-') for w in re.match(r'([A-Z]+\d+)(.*)', value).groups() if w.strip('-')] + ['20A2'], tall=(b - a)[1] > (b - a)[0] * 1.25)
            chips.append((part, *hang(P, N), F, uv))
P, F = tube((0, 0, 0), (2, 0, 0), 6.1)                                # the button cell of the clock
L.add('clock', 'steel', hang(P @ spin('y', -90).T + A(104, -127.2, 3.1))[0], None, F)

# ---- the processor module clicks into its slot, its holes meet the standoffs of the motherboard
M = Step(G / 'som.glb')


def seat(P, N=None):
    P, N = move(P, N, ('y', '-x', 'z'), A(160.67, -43.19, 5.3))
    return hang(P, N)


SOM = {1: 'steel', 2: 'chip', 3: 'resistor', 4: 'tin', 5: 'capacitor', 6: 'chip', 7: 'gold', 8: 'resistor', 9: 'steel', 10: 'chip', 11: 'chip', 12: 'chip', 13: 'tin', 14: 'silicon', 15: 'tin', 16: 'ivory plastic', 17: 'steel', 18: 'mark', 19: 'red plastic', 20: 'steel'}
k = 2048 / 67.6                                                       # its drawing is not public, so the board gets its gold fingers and a pad under every pin
sheets = {}
for side in 'FB':
    im = Image.new('RGB', (2048, 2121), (12, 22, 46))
    d = ImageDraw.Draw(im)
    for i in range(100):
        x = 1.75 + i * .6 + (3 if i > 19 else 0)
        if x < 66:
            d.rectangle([x * k, 2121 - 2.5 * k, (x + .42) * k, 2121], fill=(214, 172, 92))
    for a, b, face in zip(M.lo, M.hi, M.faces):
        near = a[2] > -.02 and a[2] < .3 if side == 'F' else b[2] < -1.05 and b[2] > -1.4
        if face[1] in (1, 4, 9, 13, 15) and near and (b - a)[:2].max() < 3 and a[1] > 2.6:
            g = .06
            d.rectangle([(a[0] - g) * k, 2121 - (b[1] + g) * k, (b[0] + g) * k, 2121 - (a[1] - g) * k], fill=(214, 172, 92))
    sheets[side] = im
f = ImageFont.truetype(pcb.FONT, 40)
ImageDraw.Draw(sheets['F']).text((760, 1800), 'PROCESSOR MODULE  rev 02', font=f, fill=(222, 226, 230))
for side, im in sheets.items():
    L.mat('module_' + side, rough=.34, image=im)
tall = {}
for i, (name, c, P, N, F) in enumerate(M.faces):
    a, b = M.lo[i], M.hi[i]
    Q, W = seat(P, N)
    if c == 0:
        flat = np.ptp(P[:, 2]) < .01
        L.add('module_board', ('module_F' if P[0, 2] > -.5 else 'module_B') if flat else 'board_rim', Q, W, F, np.c_[P[:, 0] / 67.6, 1 - P[:, 1] / 70.] if flat else None)
        continue
    if b[1] < 2.6 and b[0] - a[0] > 60:                                  # the plain strip where the gold fingers go
        continue
    role = SOM.get(c) or 'chip'
    mid = (a + b) / 2
    part = 'module_chips'
    if c == 14 and (b - a)[:2].max() > 15 or 32 < mid[0] < 50 and 25.5 < mid[1] < 43.3 and b[2] > .2 and a[2] > .15:
        part, role = 'processor', 'chip'
    elif a[1] > 51.5 and 21 < mid[0] < 61 and a[2] >= 0 and mid[1] < 65.5 and (b - a).max() > 6 and c in (2, 6):
        part, role = 'memory', 'chip'
    L.add(part, role, Q, W, F)
names = {}
for i, (name, c, P, N, F) in enumerate(M.faces):                       # write on every big flat chip top
    a, b = M.lo[i], M.hi[i]
    if c in (2, 6, 11, 12, 14) and b[2] - a[2] < .01 and a[2] > .4 and min((b - a)[:2]) > 2.2:
        k = tuple(((a + b) / 2)[:2].round(1))
        if k not in names or names[k][1][2] < b[2]:
            names[k] = (a, b)
for (x, y), (a, b) in names.items():
    cpu = (b - a)[:2].min() > 15
    ram = 51 < y < 66 and 21 < x < 61
    m = (b - a) * (.2 if cpu else .07)
    text = ['LS1028A', '2 x 1.3 GHz', 'ARM A72'] if cpu else ['DDR4', '2 GB'] if ram else ['eMMC', '8 GB'] if x < 14 and y > 46 else ['A21', '0423']
    P, N, F, uv = marks.quad(a + m, b - m, b[2] + .015, text, tall=(b - a)[1] > (b - a)[0] * 1.25)
    chips.append(('processor' if cpu else 'memory' if ram else 'module_chips', *seat(P, N), F, uv))
L.mat('chip writing', rough=.5, image=marks.im)
for part, P, N, F, uv in chips:
    L.add(part, 'chip writing', P, N, F, uv)
s = Step(G / 'heatsink.glb')
P, N, F = s.join(range(len(s.faces)))
L.add('heat_plate', 'heat plate', *hang(P + A(155.5, -121, 7.95), N), F)

# ---- eight round cells on two boards, left and right of the trackball
B2 = pcb.Board(D / 'reform2-batterypack-pcb__reform2-batterypack.kicad_pcb', 2048, 'badge|logo|mntreform')
clip, cell, plug = (Step(G / f'{n}.glb') for n in ('clip2', 'cell', 'plug'))
both = {s: B2.paint(s, **DARK) for s in 'FB'}
for side, put in (('right', lambda P, N=None: move(P, N, ('x', '-z', 'y'), A(-72.2, -103, 284.8))), ('left', lambda P, N=None: move(P, N, ('-x', '-z', '-y'), A(26.2, -103, 43.8)))):
    x0, y0, x1, y1 = B2.box
    P, F = box((x0, -y1, 0), (x1, -y0, 1.6))
    for i, (fs, mat) in enumerate(((F[8:10], 'packboard_B'), (F[10:12], 'packboard_F'), (F[:8], 'board_rim'))):
        if side == 'right' and i < 2:
            L.mat(mat, rough=.36, image=both[mat[-1]])
        q = P[fs].reshape(-1, 3)
        n = np.repeat(np.cross(q[1::3] - q[::3], q[2::3] - q[::3]), 3, 0)
        n = n / np.linalg.norm(n, axis=1)[:, None]
        L.add('battery_boards', mat, *put(q, n), np.arange(len(q)).reshape(-1, 3), None if i == 2 else np.c_[(q[:, 0] - x0) / (x1 - x0), (-q[:, 1] - y0) / (y1 - y0)])
    for q in B2.tree[1:]:
        if q[0] != 'module':
            continue
        for file, R, at in seats(q):
            s = cell if 'Bateria' in file else clip if 'keystone' in file else plug if '504050' in file and file.endswith('stp') else None
            if s is None:
                continue
            for j, l in enumerate(s.solids(range(len(s.faces)))):
                for c in {s.faces[i][1] for i in l}:
                    P, N, F = s.join([i for i in l if s.faces[i][1] == c])
                    role = {0: 'cell wrap', 1: 'cell end', 2: 'black plastic', 3: 'cell ring'}[c] if s is cell else 'steel' if s is clip else 'black plastic' if j == 0 else 'tin'
                    L.add('cells' if s is cell else 'clips' if s is clip else 'battery_boards', role, *put(P @ R.T + at, N @ R.T), F)

# ---- the keyboard: 82 switches, 82 caps and the letters the makers really print on them
K = dict(np.load(G / 'kb.npz', allow_pickle=True))
B3 = pcb.Board(D / 'reform2-keyboard-pcb__reform2-keyboard.kicad_pcb', 4096, 'badge|logo|mntreform')
under = lambda P, N=None: move(P, N, ('-x', 'y', '-z'), A(-166, -107.9, -7.3))
x0, y0, x1, y1 = B3.box
keys = Image.open(D / 'glb' / 'keys.png').convert('RGB')
L.mat('key letters', rough=.52, image=keys)
for s in 'FB':
    L.mat('keyboard_' + s, rough=.36, image=B3.paint(s, **DARK))
color = {str(n): c for n, c in zip(K['mats'], K['cols'])}
uv = lambda P: np.c_[(-P[:, 0] - x0) / (x1 - x0), (-P[:, 2] - y0) / (y1 - y0)]
loose = {}
for i, name in enumerate(K['name']):
    P, F = K['P'][K['ps'][i]:K['ps'][i + 1]].astype(float), K['F'][K['fs'][i]:K['fs'][i + 1]]
    if not len(F):
        continue
    shape = int(str(name).split('_')[1])
    if shape in (2, 3):
        P, N, F = shade(P, F, 40)
        L.add('keycaps', 'key letters', *under(P, N), F, uv(P))
    elif shape in (1, 4):
        lab = prepare.loose(P, F)
        for j in range(lab.max() + 1):
            f = F[lab == j]
            top = P[f].reshape(-1, 3)[:, 1]
            L.add('switches', 'stem' if top.min() > 5 else 'black plastic' if len(f) > 100 else 'tin', under(P)[0], None, f)
    elif shape in (1429, 1430):
        t = P[F]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        flat = (np.ptp(t[:, :, 1], axis=1) < .01)
        for up, mat in ((True, 'keyboard_F'), (False, 'keyboard_B')):
            f = F[flat & ((t[:, 0, 1] > 0) == up)]
            if len(f):
                q = P[f].reshape(-1, 3)
                L.add('key_board', mat, *under(q, np.tile([0, 1. if up else -1., 0], (len(q), 1))), np.arange(len(q)).reshape(-1, 3), uv(q))
        if (~flat).any():
            L.add('key_board', 'board_rim', under(P)[0], None, F[~flat])
    else:
        c = color[str(K['mat'][i])]
        role = 'tin' if min(c) > .6 and max(c) - min(c) < .1 else 'gold' if c[0] > .8 and c[2] < .6 else 'capacitor' if .3 < c[0] < .45 and c[2] < .25 else 'steel' if c[2] > .9 and c[0] < .9 else 'ivory plastic' if c[0] > .85 else 'mark' if c[0] > .6 else 'black plastic'
        loose.setdefault(role, []).append((P, F))
for role, v in loose.items():
    n = np.cumsum([0] + [len(p) for p, _ in v])
    L.add('key_electronics', role, under(np.vstack([p for p, _ in v]))[0], None, np.vstack([f + k for (_, f), k in zip(v, n)]))

# ---- the trackball
B4 = pcb.Board(D / 'reform2-trackball-pcb__reform2-trackball.kicad_pcb', 3072, 'badge|logo|mntreform')
T = Step(G / 'trackball.glb')
hold = lambda P, N=None: move(P, N, ('-x', '-z', '-y'), A(127.7, -106.4, 86.45))
green = [i for i in range(len(T.faces)) if T.faces[i][1] == 22]
paint_board(L, B4, T, green, 'ballboard', {s: B4.paint(s, **DARK) for s in 'FB'}, hold, 'ball_board')
P4, W4 = owners(B4, T)
ROLE4 = {0: 'black plastic', 1: 'tin', 2: 'steel', 3: 'chip', 4: 'tin', 5: 'tin', 6: 'gold', 7: 'black plastic', 8: 'ferrite', 9: 'board_rim', 10: 'mark', 11: 'tin', 12: 'mark', 13: 'gold', 14: 'mark', 15: 'ivory plastic', 16: 'ivory plastic', 17: 'ivory plastic', 18: 'resistor', 19: 'capacitor', 20: 'black plastic', 21: 'lens'}
for w in range(-1, len(P4)):
    mine = [i for i in np.where(W4 == w)[0] if T.faces[i][1] != 22]
    for c in {T.faces[i][1] for i in mine} - {None}:
        P, N, F = T.join([i for i in mine if T.faces[i][1] == c])
        L.add('ball_board', ROLE4[c], *hold(P, N), F)
    for j, l in enumerate(T.solids([i for i in mine if T.faces[i][1] is None])):
        P, N, F = T.join(l)
        top = -T.lo[l].min(0)[2]
        L.add('ball_board', 'stem' if top > 5.5 and T.hi[l].max(0)[2] < 0 else 'black plastic' if len(F) > 80 else 'tin', *hold(P, N), F)
Z = dict(np.load(G / 'tb.npz', allow_pickle=True))
obj = {str(n): (Z['P'][a:b].astype(float), Z['F'][c:d]) for n, a, b, c, d in zip(Z['name'], Z['ps'], Z['ps'][1:], Z['fs'], Z['fs'][1:])}
b0 = obj['pcb'][0].min(0)
s = 50.
left, back, floor = 127.7 - 194.3, 86.45 + 50.1, -108.                 # the same corner of the same board in both files
put = lambda P: np.c_[(P[:, 0] - b0[0]) * s + left, (P[:, 2] - b0[2]) * s + floor, -(P[:, 1] - obj['pcb'][0].max(0)[1]) * s + back]
for n, part, top in (('node0', 'ball_buttons', -95.6), ('node6', 'ball_buttons', -95.6), ('node1', 'ball_buttons', -95.6), ('node4', 'ball_buttons', -95.6), ('node5', 'ball_buttons', -95.6), ('node2', 'ball_ring', -96.2), ('node3', 'ball_cup', None)):
    P, F = obj[n]
    P = put(P)
    if top is not None:
        P[:, 1] += top - P[:, 1].max()
    L.add(part, 'black key', P, None, F)
    if n == 'node2':
        ring = P
c = (ring.min(0) + ring.max(0)) / 2
L.add('ball', 'ball', *ball(A(c[0], -96.2 - 12.5 + 6.2, c[2]), 12.5, 96))

# ---- the little status display above the keys
O = Step(G / 'oled.glb')
for c, role in ((0, 'acrylic'), (1, 'tin'), (2, 'ribbon')):
    pick = [i for i in range(len(O.faces)) if O.faces[i][1] == c]
    if pick:
        P, N, F = O.join(pick)
        L.add('status_display', role, *move(P - A(15, 1.45, 5.75), N, ('x', 'y', 'z'), A(-23, -99.1, 11.3)), F)
im = Image.new('RGB', (1024, 256), (1, 2, 3))
d = ImageDraw.Draw(im)
f = ImageFont.truetype(pcb.FONT, 104)
d.text((16, 6), 'BATTERY 93%', font=f, fill=(190, 226, 255))
d.text((16, 128), '26.1V  0.4A  38C', font=f, fill=(190, 226, 255))
L.mat('status screen', rough=.15, image=im, glow=1.)
flat = lambda x0, x1, z0, z1, y: (np.array([[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]], float), np.tile([0, 1., 0], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float))
L.add('status_display', 'status screen', *flat(-34.2, -11.8, 8.5, 14.1, -99.05))

# ---- the lid, tilted back
TILT = 17.
tilt = spin('x', -TILT)
low = tilt @ A(0, -93.7, -1.1)
base = A(-25, -96.6 - low[1], 12.6 - (tilt @ A(0, -93.7, 9.5))[2])


def lid(P, N=None):
    return P @ tilt.T + base, None if N is None else N @ tilt.T


for n, part, off in (('screenback', 'lid_back', (0, 0, 0)), ('screenfront', 'lid_frame', (2, 0, -2.9))):
    s = Step(G / f'{n}.glb')
    P, N, F = s.join(range(len(s.faces)))
    L.add(part, 'case', *lid(P + A(*off), N), F)
SHOW = Image.new('RGB', (1920, 1080), (12, 14, 18))                     # on the screen: the laptop's own motherboard, open in a drawing program
d = ImageDraw.Draw(SHOW)
for x in range(64, 1644, 20):
    for y in range(76, 1036, 20):
        d.point((x, y), (58, 66, 84))
for i, k in enumerate((dict(mask=(13, 17, 27), copper=(190, 48, 44), pad=(210, 164, 74), ink=(200, 204, 194)), dict(mask=(13, 17, 27), copper=(52, 104, 206), pad=(210, 164, 74), ink=(196, 160, 210)))):
    pic = B.paint('FB'[i], hole=(4, 6, 10), **k)
    SHOW.paste(pic.resize((1280, round(1280 * pic.height / pic.width)), Image.LANCZOS), (214, 106 + i * 464))
f, g = ImageFont.truetype(pcb.FONT, 24), ImageFont.truetype(pcb.FONT, 20)
d.rectangle([0, 0, 1920, 38], fill=(32, 35, 41))
d.text((18, 6), 'mainboard.kicad_pcb  -  board editor', font=f, fill=(214, 218, 224))
for i, c in enumerate(((214, 92, 82), (222, 180, 84), (108, 186, 110))):
    d.ellipse([1886 - i * 32, 11, 1902 - i * 32, 27], fill=c)
d.rectangle([0, 38, 1920, 76], fill=(23, 25, 30))
for i, s in enumerate(('File', 'Edit', 'View', 'Place', 'Route', 'Inspect', 'Tools')):
    d.text((18 + i * 84, 46), s, font=g, fill=(160, 166, 176))
d.rectangle([0, 76, 64, 1080], fill=(23, 25, 30))
for i in range(11):
    d.rounded_rectangle([14, 92 + i * 56, 50, 128 + i * 56], 7, fill=(44, 48, 57) if i != 3 else (52, 104, 196))
d.rectangle([1644, 76, 1920, 1080], fill=(23, 25, 30))
d.text((1664, 92), 'Layers', font=f, fill=(214, 218, 224))
for i, (s, c) in enumerate((('Front copper', (176, 44, 40)), ('Ground', (70, 150, 90)), ('Power', (186, 140, 50)), ('Back copper', (52, 92, 190)), ('Front labels', (196, 200, 190)), ('Back labels', (150, 90, 170)), ('Solder mask', (120, 60, 130)), ('Board edge', (206, 200, 90)))):
    d.rounded_rectangle([1664, 140 + i * 44, 1690, 166 + i * 44], 4, fill=c)
    d.text((1704, 140 + i * 44), s, font=g, fill=(178, 184, 194))
d.text((1664, 540), 'Parts        515', font=g, fill=(140, 146, 156))
d.text((1664, 574), 'Tracks    11667', font=g, fill=(140, 146, 156))
d.text((1664, 608), 'Layers            6', font=g, fill=(140, 146, 156))
d.rectangle([64, 1036, 1644, 1080], fill=(23, 25, 30))
d.text((84, 1046), 'X 142.40   Y 88.75      grid 0.25 mm', font=g, fill=(160, 166, 176))
L.mat('screen picture', rough=.22, image=SHOW, glow=1.)
P, F = box((-140, -57.5, 2.0), (144.2, 104, 4.9), .4)
L.add('screen', 'steel', lid(P)[0], None, F)
P, F = box((-138.6, -56.2, 4.9), (142.8, 102.8, 5.15))
L.add('screen', 'acrylic', lid(P)[0], None, F)
q = np.array([[-136.6, -54.4, 5.2], [140.6, -54.4, 5.2], [140.6, 100.9, 5.2], [-136.6, 100.9, 5.2]])
L.add('screen', 'screen picture', *lid(q, np.tile([0, 0, 1.], (4, 1))), np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float))
v = obj['screenback'][0].min(0)
for n in ('node1.001', 'node2.001'):
    P, F = obj[n]
    P = (P - v) * 50
    L.add('speakers', 'black key', lid(np.c_[P[:, 0] - 143, P[:, 1] - 93.7, P[:, 2] - P[:, 2].min() + 1.2])[0], None, F)

# ---- two friction hinges: a barrel, a leaf into the lid and a leaf into the case
axle = A(0, -93.6, 9.6)
for x in (-23 - 103.5, -23 + 103.5):
    for a, b, r in ((-12.6, -4.4, 3.1), (-4.1, 4.1, 3.1), (4.4, 12.6, 3.1), (-13.2, 13.2, 1.4)):
        P, F = tube((x + a, 0, 0), (x + b, 0, 0), r)
        L.add('hinges', 'hinge', P + axle, None, F)
    P, F = box((x - 12.6, -.9, 0), (x + 12.6, .9, 14), .2)
    L.add('hinges', 'hinge', P + axle + A(0, -2.6, 0), None, F)
    P, F = box((x - 12.6, 0, -.9), (x + 12.6, 20, .9), .2)
    L.add('hinges', 'hinge', P @ tilt.T + axle + A(0, 0, -1.9), None, F)

out = DOWN / 'teardown-models' / 'laptop' / 'model.glb'
print('parts, triangles', L.save(out), 'box', L.box(), round(out.stat().st_size / 1e6, 1), 'MB')
for n, m in L.parts.items():
    v = np.vstack([p[0] for s in m.values() for p in s])
    print(f'{n:16}', v.min(0).round(1), v.max(0).round(1), sum(len(p[2]) for s in m.values() for p in s))
