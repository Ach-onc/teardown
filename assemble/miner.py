"""Builds the Bitaxe Gamma, a Bitcoin miner with a single chip, from its public files: python assemble/miner.py
The board, every component and the heatsink are the real drawings. The fan, its cable, the brass legs and screws are standard sizes made here."""
import re, sys
from PIL import ImageDraw, ImageFont
from kit import *

D = DOWN / 'bitcoin-miner'
M = Model()
for name, color, metal, rough in (('chip', '#1b1c1e', 0, .5), ('black', '#17181a', 0, .45), ('tin', '#c6c9cc', 1, .34), ('steel', '#a9adb2', 1, .3), ('gold', '#dcb460', 1, .28), ('ceramic', '#9c7a58', 0, .5), ('white', '#e4e3dd', 0, .5), ('cream', '#d8d0b6', 0, .5), ('die', '#7d828c', .9, .12), ('grey', '#55585c', 0, .5), ('blue', '#1a3a78', 0, .45), ('antenna', '#17181b', 0, .5),
                                  ('fins', '#d9ac5c', 1, .3), ('fan', '#1d1e21', 0, .48), ('rotor', '#26282c', 0, .42), ('brass', '#cfa956', 1, .28), ('screw', '#8f9296', 1, .3), ('slot', '#222326', 1, .5), ('paste', '#9fa3a6', .3, .5), ('panel', '#07080a', 0, .08),
                                  ('wire_black', '#191a1c', 0, .5), ('wire_red', '#b3231c', 0, .45), ('wire_yellow', '#d9a821', 0, .45), ('wire_blue', '#2456a8', 0, .45)):
    M.mat(name, color, metal, rough)

B = pcb.Board(D / 'src/bitaxeGamma.kicad_pcb', 3000)
x0, y0, x1, y1 = B.box
mid = np.array([(x0 + x1) / 2, -(y0 + y1) / 2, 0])
TURN = np.diag([-1., 1., -1.])                                  # the chip side is the drawing's underside: turn it up. 0 = its surface


def put(part, mat, P, N=None, F=None, uv=None):
    if N is None:
        P, N, F = shade(P, F)
    M.add(part, mat, (P - mid) @ TURN, N @ TURN, F, uv)


for side, (P, N, F, uv) in zip('FB', bare(B)[:2]):
    M.mat('board_' + side, rough=.36, image=B.paint(side, mask=(15, 16, 19), copper=(43, 45, 51), pad=(216, 176, 96)))
    put('board', 'board_' + side, P, N, F, uv)
M.mat('board_rim', '#5d5a3c', rough=.6)
for P, F in bare(B)[2]:
    put('board', 'board_rim', P, None, F)


def stuff(c):
    """A sensible material for a colour from the factory file."""
    r, g, b = (float(v) ** .4545 for v in c)
    if r > .8 and r - b > .2:
        return 'gold'
    if r > .97 and b > .97:
        return 'white'
    if max(r, g, b) - min(r, g, b) < .16 and min(r, g, b) > .4:
        return 'cream' if r - b > .06 and r > .87 else 'tin'
    if b - r > .15:
        return 'blue'
    if r - b > .1:
        return 'ceramic'
    return 'chip'


NAME = {'U8': 'miner_chip', 'U4': 'wifi_computer', 'U2': 'power_stage', 'L1': 'power_coil', 'J3': 'display', 'J1': 'power_plug', 'J5': 'usb_port', 'J6': 'fan_plug', 'J7': 'fan_plug_small', 'SW1': 'buttons', 'SW2': 'buttons', 'U10': 'fan_boss', 'U9': 'translator', 'U7': 'clock', 'U3': 'regulators', 'U5': 'regulators', 'U6': 'regulators'}
PLAIN = {'470531000': ('white', 'gold'), '54-00164': ('black', 'tin')}
steps, marks, spots = {}, [], {}
for q in B.tree[1:]:
    if q[0] != 'footprint':
        continue
    ref = next(a[2] for a in q if isinstance(a, list) and a[0] == 'property' and a[1] == 'Reference')
    if ref in ('J4',):                                          # empty holes on the finished one
        continue
    models = {}
    for file, R, at in seats(q):
        stem = pathlib.PurePath(file.replace('\\', '/')).stem
        if 'PinHeader' in stem or stem.startswith('BM04B'):
            continue
        models[stem] = (R, at)
    part = NAME.get(ref) or ('big_capacitors' if re.match(r'C\d', ref) and any(k in str(models) for k in ('1206', '1210')) else 'small_parts')
    for stem, (R, at) in models.items():
        s = steps.get(stem) or steps.setdefault(stem, Step(next((D / 'glb').glob(stem.replace('[', '?') + '.glb'))))
        lumps = s.solids(range(len(s.faces))) if stem in PLAIN else []
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for i, (_, m, P, N, F) in enumerate(s.faces):
            if stem in PLAIN:
                mat = PLAIN[stem][0] if len(lumps) == 1 or i in lumps[0] or i in lumps[1] else 'tin'
            else:
                mat = stuff(s.color[m])
            if ref == 'U8':
                if m > 1 and P[:, 2].max() > .4:                                   # the shape is the older BM1368's: leave out its name ...
                    continue
                mat = {0: 'chip', 1: 'die'}.get(m, 'gold')
                P = P * [7.9 / 6, 7.6 / 8, 1]                   # ... and give it the size of the BM1370 this board has pads for
            if ref == 'J3':
                mat = {0: 'white', 1: 'panel', 2: 'tin', 3: 'blue', 4: 'black', 5: 'tin', 6: 'panel', 8: 'gold'}.get(m, mat)
            Q, K = P @ R.T + at, N @ R.T
            lo, hi = np.minimum(lo, Q.min(0)), np.maximum(hi, Q.max(0))
            put(part, mat, Q, K, F)
        spots[ref] = [(np.minimum(*(np.array([lo, hi]) - mid) @ TURN)), (np.maximum(*(np.array([lo, hi]) - mid) @ TURN))]
for k in ('U8', 'U4', 'U2', 'J3', 'J1', 'J5', 'J6', 'J7', 'L1', 'U9', 'SW1'):
    print(k, *(v.round(2) for v in spots[k]))

# writing on the chips: up = on this side of the board, down = on the other
W = Marks(cell=(420, 300), cols=3, rows=3)
for ref, words, k in (('U2', ('TPS546', 'D24A'), .62), ('U9', ('AVC4T774',), .62), ('U10', ('EMC2101',), .62)):
    lo, hi = spots[ref]                                         # these three hang under the board
    c, h = (lo + hi)[:2] / 2, (hi - lo)[:2] / 2 * k
    P, N, F, uv = W.quad(c - h, c + h, lo[2] - .015, words, tall=h[1] > h[0] * 1.2)
    P[:, 0] = 2 * c[0] - P[:, 0]
    M.mats.setdefault('writing', dict(color='#ffffff', metal=0., rough=.5, image=W.im, glow=0., opacity=1.))
    M.add(NAME[ref], 'writing', P, -N, F, uv)
die = next(P for P, N, F, _ in M.parts['miner_chip']['die'])
lo, hi = spots['U8'][0], spots['U8'][1]
ends = [(lo[1], die[:, 1].min()), (die[:, 1].max(), hi[1])]
a, b = max(ends, key=lambda e: e[1] - e[0])
P, N, F, uv = W.quad([lo[0] + .5, a + .12], [hi[0] - .5, b - .12], hi[2] + .012, ('BM1370',))
M.add('miner_chip', 'writing', P, N, F, uv)
can = max((P for P, N, F, _ in M.parts['wifi_computer']['tin'] if np.ptp(P[:, 2]) < .02 and N[:, 2].mean() > .9), key=lambda P: np.prod(np.ptp(P[:, :2], axis=0)))
lo, hi = can.min(0), can.max(0)
print('metal can', lo.round(2), hi.round(2))
C = Marks(cell=(1200, 1200), cols=1, rows=1, ground=(198, 201, 204))
P, N, F, uv = C.quad(lo[:2] + .9, hi[:2] - .9, hi[2] + .012, ('ESP32-S3', 'WROOM-1', 'Wi-Fi  Bluetooth'), ink=(74, 77, 82))
M.mat('can_print', metal=1., rough=.34, image=C.im)
M.add('wifi_computer', 'can_print', P, N, F, uv)

# what the little display says, in its own 128 x 32 dots
im = Image.new('L', (128, 32), 0)
d = ImageDraw.Draw(im)
f = ImageFont.truetype(pcb.FONT, 10)
d.fontmode = '1'
for y, t in ((0, 'Hash  1.21 TH/s'), (10, 'Heat  56 C   15 W'), (20, 'Best  4.29 G')):
    d.text((2, y - 1), t, font=f, fill=255)
for i, h in enumerate((3, 5, 4, 7, 6, 9, 8, 11, 9, 12)):
    d.rectangle([106 + i * 2, 30 - h, 106 + i * 2, 30], fill=255)
big = np.array(im.resize((128 * 12, 32 * 12), Image.NEAREST)).astype(float) / 255
yy, xx = np.mgrid[:big.shape[0], :big.shape[1]]
big *= ((yy % 12 > 0) & (xx % 12 > 0))                          # dark lines between the dots
M.mat('dots', '#1c1c1c', rough=.1, image=Image.fromarray((np.stack([4 + 150 * big, 5 + 222 * big, 8 + 247 * big], -1)).astype(np.uint8)), glow=.9)

# heatsink on the chip, a film of paste between, the fan on the heatsink
hs = Step(D / 'glb/Bitaxe_Heatsink.glb')
P, N, F = hs.join(range(len(hs.faces)))
holes = (np.array([[84.71, -94.91], [126.06, -136.36], [84.71, -136.36], [126.06, -94.91]]).mean(0) - mid[:2]) * [-1, 1]
chip_top = spots['U8'][1][2]
base = chip_top + .06
print('chip top', chip_top, 'heatsink over', holes, 'chip centre', (spots['U8'][0] + spots['U8'][1])[:2] / 2)
lohi = (P.min(0) + P.max(0)) / 2
M.add('heatsink', 'fins', P - [lohi[0], lohi[1], P[:, 2].min()] + [*holes, base], N, F)
q, f_ = box((spots['U8'][0][0] + .8, spots['U8'][0][1] + .8, chip_top), (spots['U8'][1][0] - .8, spots['U8'][1][1] - .8, base), 0)
M.add('thermal_paste', 'paste', q, None, f_)
top = base + 14.1
for piece, l in fan(40, 10, 32).items():
    for P, N, F in l:
        M.add('fan_frame' if piece == 'frame' else 'fan_blades', 'fan' if piece == 'frame' else 'rotor', P + [*holes, top], N, F)
for x in (-16, 16):
    for y in (-16, 16):
        P, F, cross = screw(np.array([holes[0] + x, holes[1] + y, top + 10]), 15, 2.9, 5.4)
        M.add('fan_screws', 'screw', P, None, F)
        for q, f_ in cross:
            M.add('fan_screws', 'slot', q, None, f_)

# round sticker on the fan's hub
im = Image.new('RGB', (512, 512), (30, 31, 34))
d = ImageDraw.Draw(im)
d.ellipse([6, 6, 506, 506], outline=(150, 152, 156), width=5)
for y, px, t in ((150, 74, 'DC 5V'), (238, 50, '40 x 40 x 10'), (308, 42, '0.35 A  PWM')):
    w = d.textlength(t, font=ImageFont.truetype(pcb.FONT, px))
    d.text((256 - w / 2, y), t, font=ImageFont.truetype(pcb.FONT, px), fill=(214, 216, 220))
M.mat('sticker', rough=.38, image=im)
t = np.linspace(0, 2 * np.pi, 65)
P = np.vstack([[[0, 0, 0]], np.c_[np.cos(t), np.sin(t), 0 * t] * 5.3])
M.add('fan_blades', 'sticker', P + [*holes, top + 10 - .47], np.tile([0, 0, 1.], (66, 1)), np.array([[0, i, i + 1] for i in range(1, 65)]), P[:, :2] * [1, -1] / 10.6 + .5)

# four wires to the plug
lo, hi = spots['J6']
c = (lo + hi) / 2
q, f_ = box((c[0] - 5.0, c[1] - 1.7, 3.6), (c[0] + 5.0, c[1] + 3.0, 14.2), .3)
M.add('fan_cable', 'black', q, None, f_)
for i, m in enumerate(('wire_black', 'wire_yellow', 'wire_red', 'wire_blue')):
    x = c[0] - 3.81 + i * 2.54
    out = np.array([holes[0] + 6 + i * 1.25, holes[1] - 20 + .3, top + 2.2])
    P, N, F = wire([[x, c[1] + .6, 13.6], [x, c[1] + .6, 19], [x * .6 + out[0] * .4, c[1] - .2 - i * .15, 24 + i * .25], [out[0], out[1] - 5.5, top + 6], [out[0], out[1] - 2, top + 2.4], out + [0, 1.6, 0]], .62)
    M.add('fan_cable', m, P, N, F)

# brass legs under the four corners
for x, y in ((130.235, 51.121), (130.302, 143.728), (80.705, 143.831), (80.808, 51.054)):
    c = (np.array([x, -y, 0]) - mid) @ TURN
    a = np.radians(30 + 60 * np.arange(6))
    hexa = np.c_[np.cos(a), np.sin(a)] * 5.5 / np.sqrt(3) + c[:2]
    P, F = prism(hexa, -1.6 - 14, -1.6)
    M.add('legs', 'brass', P, None, F)
    P, F, cross = screw(np.array([c[0], c[1], 0.]), 7.5, 2.9, 5.6)
    M.add('leg_screws', 'screw', P, None, F)
    for q, f_ in cross:
        M.add('leg_screws', 'slot', q, None, f_)

lo, hi = spots['J3']
print('display', lo, hi)
(D / 'spots.txt').write_text(str(spots))
# the lit picture lies on the glass; which way up follows the module's own pins (at the left when the text reads right)
g = steps['OLED_0.91_128x32']
glass = max((i for i in range(len(g.faces)) if g.faces[i][1] == 6 and np.ptp(g.faces[i][2][:, 2]) < .02), key=lambda i: g.hi[i][2] * 100 + np.ptp(g.faces[i][2][:, 0]))
R, at = next((R, a) for q in B.tree[1:] if q[0] == 'footprint' for file, R, a in seats(q) if 'OLED' in file)
a, b = g.lo[glass], g.hi[glass]
z = b[2] + .03
P = np.array([[a[0] + 1.6, a[1] + 2.9, z], [b[0] - 1.6, a[1] + 2.9, z], [b[0] - 1.6, b[1] - 2.7, z], [a[0] + 1.6, b[1] - 2.7, z]])
put('display', 'dots', P @ R.T + at, np.tile([0, 0, 1.], (4, 1)) @ R.T, np.array([[0, 1, 2], [0, 2, 3]]), np.array([[1, 0], [0, 0], [0, 1], [1, 1.]]))

print('box', M.box())
print('parts, triangles', M.save(DOWN / 'teardown-models/bitcoin-miner/model.glb'))
