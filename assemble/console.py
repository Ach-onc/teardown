"""Builds the handheld game console from its maker's own files: python assemble/console.py
Case parts, board and the measures of screen, battery and screws are all public. The game on the screen is made up here."""
import random, re, sys
from PIL import ImageDraw, ImageFont
from kit import *

D = DOWN / 'game-console'
C = Model()
for name, color, metal, rough in (('shell', '#2b2d32', 0, .55), ('silver', '#b9bcc2', .85, .42), ('surround', '#0c0d0f', 0, .2), ('caps', '#1b1c1f', 0, .45), ('chip', '#1b1c1e', 0, .5), ('tin', '#c9ccd0', 1, .35), ('steel', '#a9adb2', 1, .32), ('gold', '#d8b25a', 1, .3), ('black', '#141416', 0, .5), ('white', '#e6e5e0', 0, .5),
                                  ('cream', '#cfc6ac', 0, .5), ('ceramic', '#9c7a58', 0, .5), ('red', '#b3221c', 0, .45), ('green', '#3f9c5a', 0, .4), ('foil', '#aeb2b8', .8, .42), ('tape', '#c58a2a', 0, .3), ('brass', '#cda95a', 1, .3), ('screw', '#8f9296', 1, .32), ('slot', '#222326', 1, .5), ('glow', '#f4f6f8', 0, .7), ('rim', '#6b6a45', 0, .6), ('glass', '#08090b', 0, .06)):
    C.mat(name, color, metal, rough)

# the case, exactly as it comes out of the printer
for f in sorted((D / 'pill').glob('*.stl')):
    n = f.stem
    part = 'pad_keys' if n in ('Cap_UP', 'Cap_DOWN', 'Cap_LEFT', 'Cap_RIGHT') else 'action_keys' if n in ('Cap_A', 'Cap_B', 'Cap_X', 'Cap_Y') else 'menu_keys' if n.startswith('Cap') else {'Front_inlay': 'front_shell', 'Front_surround': 'front_shell', 'Front_band': 'front_shell', 'Back_band': 'back_shell', 'Back_inlay': 'back_shell'}.get(n, n.lower())
    P, F = stl(f)
    P, N, F = shade(P, F)
    if 'shell' in n or 'band' in n:                             # the file is made of small steps; the true outline is straight with elliptical ends, so shade it like that
        out = np.where(np.abs(P[:, :1]) > 77, np.c_[(P[:, 0] - 77 * np.sign(P[:, 0])) / 24 ** 2, P[:, 1] / 40 ** 2], np.c_[0 * P[:, 0], np.sign(P[:, 1])])
        out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9
        flat = np.linalg.norm(N[:, :2], axis=1)
        ok = (flat > .15) & ((out * N[:, :2]).sum(1) > .93 * flat) & (((np.maximum(np.abs(P[:, 0]) - 77, 0) / 24) ** 2 + (P[:, 1] / 40) ** 2) > .72)
        N[ok, :2] = out[ok] * flat[ok, None]
    C.add(part, 'silver' if 'band' in n or 'inlay' in n or 'trigger' in n else 'surround' if 'surround' in n else 'caps' if n.startswith(('Cap', 'Power')) else 'shell', P, N, F)

# the board: components by the name of their 3D shape; heights count from the board's top
s = Step(D / 'glb/pcba.glb')
DOWN1 = np.array([0, 0, -1.6])
PART = {'3': 'key_switches', '7': 'menu_switches', '9': 'trigger_switches', '11': 'speaker', '19': 'usb_port', '33': 'card_slot', '57': 'battery_plug', '39': 'screen_plug', '49': 'processor', '51': 'memory', '35': 'charger', '31': 'sound_chip', '29': 'light_driver', '55': 'power_chip', '37': 'power_chip', '17': 'clock', '25': 'coils', '27': 'coils',
        '50': 'coils', '52': 'coils', '5': 'lights', '53': 'battery'}
COLOR = dict(enumerate('white tin white gold black cream gold green chip tin steel chip steel chip red tin chip ceramic chip chip cream tin chip gold chip tin steel foil white red black cream white tin rim'.split()))
b = pcb.Board(D / 'board.kicad_pcb', 3600)
paint = {side: b.paint(side, mask=(38, 20, 58), copper=(74, 46, 104)) for side in 'FB'}
rest = []
for i, (n, m, P, N, F) in enumerate(s.faces):
    k = re.sub(r'\D', '', n.split(':')[-1])
    if k == '58':
        rest.append(i)
        continue
    C.add(PART.get(k, 'small_parts'), COLOR[m], P + DOWN1, N, F)
s.lo[rest] += [150, -100, 0]
s.hi[rest] += [150, -100, 0]
for i in rest:
    s.faces[i][2] = s.faces[i][2] + [150, -100, 0]
paint_board(C, b, s, rest, 'board', paint, lambda P, N: (P + [-150, 100, -1.55], N), 'board')

# laser writing on the chips (they hang from the underside, so it faces down)
marks = Marks(cell=(320, 320), cols=3, rows=2)
for k, words in (('49', ('F1C200S', '64 MB')), ('51', ('25Q128', 'JVSIQ')), ('35', ('IP5306',)), ('31', ('NS4150B',)), ('55', ('EA3059',))):
    l = [i for i, f in enumerate(s.faces) if f[0].endswith(f':{k}]')]
    dark = [i for i in l if s.color[s.faces[i][1]][0] < .1 and np.ptp(s.faces[i][2][:, 2]) < .02 and s.faces[i][3][:, 2].mean() < -.9]
    if not dark:
        continue
    f = max(dark, key=lambda i: np.prod((s.hi[i] - s.lo[i])[:2]))
    lo, hi = s.lo[f], s.hi[f]
    m = (hi - lo)[:2] * .06
    P, N, F, uv = marks.quad(lo[:2] + m, hi[:2] - m, 0, words, tall=(hi - lo)[1] > (hi - lo)[0] * 1.2)
    P = np.c_[lo[0] + hi[0] - P[:, 0], P[:, 1], np.full(4, lo[2] - .012 - 1.6)]
    C.mats.setdefault('chip_writing', dict(color='#ffffff', metal=0., rough=.5, image=marks.im, glow=0., opacity=1.))
    C.add(PART[k], 'chip_writing', P, np.tile([0, 0, -1.], (4, 1)), F, uv)

# battery label, on both sides
im = Image.new('RGB', (1500, 1000), (168, 172, 178))
d = ImageDraw.Draw(im)
f = lambda px: ImageFont.truetype(pcb.FONT, px)
d.rectangle([0, 0, 1500, 74], fill=(196, 138, 42))
for x, y, px, t in ((110, 170, 150, 'Li-Po  606090'), (110, 370, 92, '3.7 V   4000 mAh   14.8 Wh'), (110, 560, 58, 'Do not bend, pierce, heat or put in fire.'), (110, 640, 58, 'Charge to 4.2 V at most.')):
    d.text((x, y), t, font=f(px), fill=(28, 30, 34))
d.text((1240, 800), '+  -', font=f(110), fill=(150, 34, 28))
C.mat('battery_label', metal=.35, rough=.42, image=im)
lo, hi = np.array([-42.5, -26.2]), np.array([44.5, 31.2])
for z, n in ((-4.18, 1), (-10.22, -1)):
    P = np.array([[lo[0], lo[1], z], [hi[0], lo[1], z], [hi[0], hi[1], z], [lo[0], hi[1], z]])
    uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0.]]) if n > 0 else np.array([[1, 1], [0, 1], [0, 0], [1, 0.]])
    C.add('battery', 'battery_label', P, np.tile([0, 0, float(n)], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]])[:, ::n], uv)


def game():
    """A little platform game, 240 x 136 fat pixels."""
    r = random.Random(4)
    g = Image.new('RGB', (240, 136))
    d = ImageDraw.Draw(g)
    for y in range(136):                                        # evening sky in flat bands
        t = min(1, y // 7 * 7 / 100)
        d.line([(0, y), (240, y)], fill=tuple(int(a + (c - a) * t) for a, c in zip((46, 44, 104), (246, 158, 112))))
    for _ in range(46):
        x, y = r.randrange(240), r.randrange(46)
        g.putpixel((x, y), (255, 240, 214) if r.random() < .5 else (170, 160, 214))
    d.ellipse([150, 34, 190, 74], fill=(255, 226, 150))
    d.ellipse([154, 38, 186, 70], fill=(255, 242, 190))
    for base, amp, step, color, edge in ((86, 24, 27, (104, 74, 134), (126, 92, 152)), (100, 18, 19, (72, 54, 112), (90, 70, 130)), (112, 10, 13, (48, 44, 88), (62, 58, 104))):
        h = [base - r.randrange(amp) for _ in range(240 // step + 3)]
        for x in range(240):
            i, u = divmod(x, step)
            y = int(h[i] + (h[i + 1] - h[i]) * u / step)
            d.line([(x, y), (x, 136)], fill=color)
            g.putpixel((x, y), edge)

    def tile(x, y, top):
        d.rectangle([x, y, x + 7, y + 7], fill=(122, 74, 58))
        for a, c in ((1, 2), (5, 4), (2, 6), (6, 1)):
            g.putpixel((x + a, y + c), (158, 100, 74) if (x + a) % 3 else (92, 54, 46))
        if top:
            d.rectangle([x, y, x + 7, y + 2], fill=(92, 178, 92))
            d.line([(x, y), (x + 7, y)], fill=(164, 226, 124))
            for a in (1, 4, 6):
                g.putpixel((x + a, y + 3), (66, 138, 78))
    for i in range(30):
        if 11 <= i <= 13:
            continue
        for j in range(3):
            tile(i * 8, 112 + j * 8, j == 0)
    for x0, y0, n in ((56, 88, 4), (112, 72, 5), (184, 84, 4)):
        for i in range(n):
            tile(x0 + i * 8, y0, True)

    def art(x, y, rows, ink):
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c in ink:
                    g.putpixel((x + i, y + j), ink[c])
    coin = ['.yyy.', 'ywyyo', 'ywyyo', 'ywyyo', 'yyyyo', '.ooo.']
    for x, y in ((62, 77), (74, 77), (120, 58), (130, 54), (140, 58), (192, 72), (204, 72), (88, 98)):
        art(x, y, coin, {'y': (255, 208, 72), 'w': (255, 246, 190), 'o': (198, 132, 40)})
    robot = ['....r.....', '....s.....', '.ssssssss.', 'sbbbbbbbbs', 'sbcbbbbcbs', 'sbcbbbbcbs', 'sbbbbbbbbs', '.ssssssss.', '..tttttt..', 's.ttwwtt.s', 's.ttwwtt.s', '..tttttt..', '..ss..ss..', '..ss...ss.', '.sss...sss']
    art(100, 57, robot, {'r': (255, 92, 84), 's': (214, 222, 236), 'b': (32, 38, 66), 'c': (110, 240, 232), 't': (238, 126, 70), 'w': (255, 224, 176)})
    slime = ['...gggg...', '.gGGgggg..', 'gGgggggggg', 'ggwkggwkgg', 'ggwkggwkgg', 'gggggggggg', 'dggggggggd', 'dddddddddd']
    for x in (152, 206):
        art(x, 104, slime, {'g': (126, 214, 120), 'G': (208, 255, 184), 'w': (255, 255, 255), 'k': (30, 32, 50), 'd': (62, 140, 92)})
    art(226, 88, ['ww.......', 'wrrrr....', 'wrrrrrr..', 'wrrrr....', 'w........'] + ['w........'] * 19, {'w': (236, 236, 244), 'r': (255, 92, 84)})
    heart = ['.rr.rr.', 'rwrrrrr', 'rrrrrrr', '.rrrrr.', '..rrr..', '...r...']
    for i in range(3):
        art(8 + i * 10, 8, heart, {'r': (255, 86, 92) if i < 2 else (92, 70, 110), 'w': (255, 226, 226) if i < 2 else (120, 96, 138)})
    big = g.resize((1440, 816), Image.NEAREST)
    d = ImageDraw.Draw(big)
    d.text((1180, 34), '002450', font=ImageFont.truetype(pcb.FONT, 58), fill=(255, 246, 224))
    d.text((660, 34), 'LEVEL 3', font=ImageFont.truetype(pcb.FONT, 58), fill=(255, 246, 224))
    return big


# the screen: a metal tray, a sheet that spreads the light, the glass with its 390,000 colour dots
cy = -1.75
for part, mat, w, h, z0, z1 in (('screen_tray', 'steel', 105.6, 66.6, 1.0, 1.9), ('screen_light', 'glow', 102, 62, 1.95, 2.9), ('screen', 'glass', 104, 65, 2.95, 4.0)):
    C.add(part, mat, *(lambda q: (q[0], None, q[1]))(box((-w / 2, cy - h / 2, z0), (w / 2, cy + h / 2, z1), .15)))
C.mat('game', '#2a2a2a', rough=.16, image=game(), glow=.62)
w, h = 95.04 / 2, 53.86 / 2
C.add('screen', 'game', np.array([[-w, cy - h, 4.02], [w, cy - h, 4.02], [w, cy + h, 4.02], [-w, cy + h, 4.02]]), np.tile([0, 0, 1.], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 1], [1, 1], [1, 0], [0, 0.]]))
# its flat cable goes round the edge, behind the screen, through the slot in the board and into the plug on the back
im = Image.new('RGB', (820, 1024), (176, 104, 38))
d = ImageDraw.Draw(im)
for i in range(40):
    x = 20 + i * 20
    d.rectangle([x, 0, x + 9, 1024], fill=(208, 142, 66))
    d.rectangle([x, 1000, x + 9, 1024], fill=(226, 200, 140))
C.mat('flat_cable', rough=.32, image=im)
P, N, F, uv = ribbon([(30.5, 2.4), (32.4, 2.3), (32.6, .9), (30.5, .6), (6, .55), (3.2, .3), (2.2, -.8), (1.6, -2.2), (.2, -2.6), (-1.6, -2.35)], 10.4, 30.6)
C.add('screen_cable', 'flat_cable', P, N, F, uv)

# four screws from the back into brass nuts in the front
for x, y in ((-57, 30), (57, 30), (-57, -30), (57, -30)):
    P, F, cross = screw(np.array([x, y, -10.6]), 13.2, 1.95, 3.8, (0, 0, -1))
    C.add('screws', 'screw', P, None, F)
    for q, f in cross:
        C.add('screws', 'slot', q, None, f)
    P, F = collar((x, y), 1.0, 1.65, .1, 3.1, teeth=26)
    C.add('nuts', 'brass', P, None, F)

print('box', C.box())
print('parts, triangles', C.save(DOWN / 'teardown-models/game-console/model.glb'))
