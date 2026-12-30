"""Builds the first Open Compute server from its public factory files: python assemble/server.py
Case, motherboard with all its parts, processors and power supply box are the real drawings, and so are the pads and the print on the board.
Not in the files, so made here to standard sizes: hard drives, fans, cables, the inside of the power supply, the thin copper lines and the tiny parts."""
import json, random
from PIL import ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, uniform_filter
from kit import *

D = DOWN / 'data-centre-server'
M = Model()
R = random.Random(7)
for name, color, metal, rough in (
        ('zinc', '#b4b9bd', 1, .4), ('steel', '#c2c6ca', 1, .28), ('dark_steel', '#6d7176', 1, .36), ('alu', '#ccd0d4', 1, .34), ('nickel', '#cfd0cd', 1, .24), ('gold', '#dcb25c', 1, .28), ('tin', '#c9ccce', 1, .36), ('copper', '#c4743c', 1, .32),
        ('chip', '#1a1b1d', 0, .5), ('black', '#17181a', 0, .46), ('grey', '#55585c', 0, .5), ('white', '#e6e4dc', 0, .5), ('cream', '#d9d2ba', 0, .55), ('blue', '#1f4f9e', 0, .45), ('silicon', '#5b6470', .8, .16), ('sealant', '#26272a', 0, .7),
        ('package', '#1d5a3c', 0, .4), ('stick', '#12633f', 0, .36), ('ferrite', '#3c3e42', .1, .62), ('silicone', '#8b9095', 0, .75), ('paste', '#a4a7a9', .2, .55), ('film', '#c99a3a', 0, .4), ('ceramic', '#a5835c', 0, .5),
        ('red', '#b2241d', 0, .4), ('yellow', '#d8a51f', 0, .45), ('green_glass', '#36d06a', 0, .2), ('red_glass', '#d8352a', 0, .2), ('sleeve', '#1b1c1f', 0, .55), ('sata', '#a81f1b', 0, .42), ('fan', '#1c1d20', 0, .48), ('rotor', '#25272b', 0, .42),
        ('cast', '#8d9297', 1, .5), ('lid', '#c7cbce', 1, .32), ('mylar', '#26282b', 0, .35)):
    M.mat(name, color, metal, rough)

FONT = lambda px: ImageFont.truetype(pcb.FONT, int(px))
UP = 8.2                                                        # the board rests this far above the floor, on its posts
BOARD = (('-x', 'z', 'y'), np.array([93.15, UP, -343.04]))       # the mounting holes in the board drawing meet the posts in the case
SUPPLY = (('-z', 'y', 'x'), np.array([100.2, 1.4, -21.7]))       # its plug meets the socket on the board
BAYS = (-334., -174., 0.)                                       # the drawing has one drive bay; the other two sit at their locking pins


def put(part, mat, P, N, F, frame=None, uv=None):
    if N is None:
        P, N, F = shade(P, F)
    if frame:
        P, N = move(P, N, *frame)
    M.add(part, mat, P, N, F, uv)


def files(which, glb):
    s = Step(D / f'glb/{glb}.glb')
    names = json.load(open(D / f'names_{which}.json'))
    return s, [names.get(f[0], ['?'])[0] for f in s.faces]


# ---------------------------------------------------------------- the case
S, who = files('Chassis', 'chassis')
CASE = {'chassis base': ('case', 'zinc'), 'RIVET C-Sink 1_8th inch': ('case', 'steel'), 'stiffener chassis': ('cross_bar', 'zinc'), 'wall divider': ('divider', 'zinc'), 'PARTATION RUBBER': ('cable_seals', 'silicone'), 'Bracket Chassis PCI-E': ('card_bracket', 'zinc'),
        'SNAP-TOP_STANDOFF_CUSTOM': ('board_posts', 'steel'), 'Standoff Thru Hole Threaded M3 X 8.2mm': ('board_posts', 'steel'), 'Screw M3 X 6mm Flat Head Phillips': ('case', 'dark_steel'),
        'plunger support plate': ('locking_pins', 'zinc'), 'Bracket Mounting Plunger': ('locking_pins', 'zinc'), 'plunger, PEM PTL2_04_4CN': ('locking_pins', 'steel'),
        'Bracket HDD': ('drive_bay', 'zinc'), 'Cover HDD': ('drive_bay', 'zinc'), 'POP RIVET DOME HEAD_125': ('drive_bay', 'steel'), 'Pin Bracket HDD': ('drive_bay', 'steel')}
for (name, m, P, N, F), w in zip(S.faces, who):
    part, mat = CASE[w]
    if w.startswith('plunger, PEM') and np.ptp(P[:, 0]) > 9 and np.ptp(P[:, 1]) > 9:
        mat = 'black' if len(P) > 300 else mat
    if part == 'drive_bay':
        for i, dx in enumerate(BAYS):
            put(f'drive_bay_{i + 1}', mat, P + [dx, 0, 0], N, F)
    else:
        put(part, mat, P, N, F)

# ---------------------------------------------------------------- the motherboard's own drawing
def drawing():
    raw = [x.strip() for x in open(D / 'Open_Compute_Project_Intel_Motherboard_CAD_v1.0.dxf', encoding='latin1').read().split('\n')]
    out, cur, live = [], None, False
    for a, b in zip(raw[0::2], raw[1::2]):
        if a == '2' and b in ('ENTITIES', 'BLOCKS', 'TABLES', 'HEADER'):
            live = b == 'ENTITIES'
        if a == '0':
            cur = {'kind': b, 'pts': []}
            if live and b == 'VERTEX' and out:
                out[-1]['pts'].append(cur)
            elif live and b in ('CIRCLE', 'POLYLINE', 'TEXT'):
                out.append(cur)
        elif cur is not None:
            cur.setdefault(a, b)
    return out


K, SIDE = 12, 330.2                                              # picture dots per millimetre, size of the board
A = 2                                                           # painted twice as large, then shrunk, for soft edges
INK = drawing()
xy = lambda e: (float(e['10']), float(e['20']))
W = round(SIDE * K)
MASK, LINE, PAD, HOLE, WHITE = (13, 58, 36), (27, 88, 55), (206, 168, 92), (14, 15, 14), (224, 228, 220)

B, bwho = files('Intel_Motherboard', 'board')
G = .25                                                         # the grid the copper lines are laid on, millimetres
taken = np.zeros((int(SIDE / G) + 1,) * 2, bool)                # where no line may run
bulk = np.zeros_like(taken)                                     # where a component stands


def block(grid, x0, y0, x1, y1, more=0.):
    i, j = (max(0, int((v - more) / G)) for v in (x0, y0))
    k, l = (max(0, int((v + more) / G) + 1) for v in (x1, y1))
    grid[i:k, j:l] = True


spots = []
for e in INK:
    if e.get('8') != 'PIN_TOP':
        continue
    if e['kind'] == 'CIRCLE':
        (x, y), r = xy(e), float(e['40'])
        spots.append((x, y, r))
        block(taken, x - r, y - r, x + r, y + r, .15)
    elif e['pts']:
        q = np.array([xy(p) for p in e['pts']])
        block(taken, *q.min(0), *q.max(0), .15)
SKIP = ('wildcat-mb2', 'ilm_skt-b-mb', 'cci-hs-0723', 'f02_al_base_2', 'f02_al_fin-a_2', 'f02_al_fin_b_3', 'f02_al_fin_c_2', 'f02_al_fin_d_2', 'prt0160_1', 'f02-back-plate', 'd80108-001', 'd80114-001', 'f02-bp-mylar')
for name in dict.fromkeys(bwho):
    if name in SKIP:
        continue
    for q in B.solids([i for i, w in enumerate(bwho) if w == name]):
        lo, hi = B.lo[q].min(0), B.hi[q].max(0)
        if hi[2] > 1.8:
            block(bulk, *lo[:2], *hi[:2], .5)
block(bulk, 105, 35, 246, 140)
block(taken, 109, 49, 242, 126)

# copper lines: bundles that keep apart, with 45 degree bends, from one group of holes to another
tracks, vias = [], []


def free(cells):
    c = np.array(cells)
    return (c >= 0).all() and (c < taken.shape[0]).all() and not taken[c[:, 0], c[:, 1]].any()


def cells(line):
    out = []
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / G * 1.5) + 2
        out += [(int(round(a / G)), int(round(b / G))) for a, b in zip(np.linspace(x0, x1, n), np.linspace(y0, y1, n))]
    return out


for attempt in range(26000):
    x, y = R.uniform(4, SIDE - 4), R.uniform(4, SIDE - 4)
    far = R.choice((6, 10, 16, 26, 45, 80, 120))
    many = R.choice((1, 1, 2, 3, 4, 6, 8, 12)) if far > 12 else R.choice((1, 1, 1, 2))
    wide = R.choice((.18, .18, .22, .3)) if many > 1 else R.choice((.2, .3, .3, .6, 1.0))
    gap = max(.5, wide + .25)
    flat = R.random() < .5
    sx, sy = R.choice((-1, 1)), R.choice((-1, 1))
    run, bend, tail = far * R.uniform(.3, .8), far * R.uniform(.05, .4), far * R.uniform(.1, .6)
    for i in range(many):
        o = i * gap
        a = np.array([x, y]) + (np.array([0, o * sy]) if flat else np.array([o * sx, 0]))
        first = run - o * .41 + R.uniform(0, 1.2)
        u, v = (np.array([sx, 0.]), np.array([0., sy])) if flat else (np.array([0., sy]), np.array([sx, 0.]))
        b = a + u * max(.6, first)
        c = b + (u + v) * bend
        e = c + (u if R.random() < .6 or many > 1 else v) * tail
        line = [tuple(a), tuple(b), tuple(c), tuple(e)]
        k = cells(line)
        if not free(k):
            if many > 1 and i:
                break
            continue
        tracks.append((line, wide))
        for q, t in ((a, line[0]), (e, line[-1])):
            vias.append((t, .3 if wide < .5 else .42))
        k = np.array(k)
        w = 1 if wide < .35 else 2
        for dx in range(-w, w + 1):
            for dy in range(-w, w + 1):
                j = np.clip(k + [dx, dy], 0, taken.shape[0] - 1)
                taken[j[:, 0], j[:, 1]] = True
print(len(tracks), 'copper lines')


# tiny parts: lined up in small groups wherever there is room for them
tiny, chips = [], []
busy = binary_dilation(bulk, iterations=2)
for x, y, r in spots:
    if r > .4:
        block(busy, x - r, y - r, x + r, y + r, .4)
for t in [e for e in INK if e['kind'] == 'TEXT' and e.get('8', '').startswith('BOARD')]:
    x, y = xy(t)
    n = len(t['1']) * 2.4
    turned = abs(float(t.get('50', 0)) - 90) < 1
    block(busy, x - (4 if turned else 0), y, x + (0 if turned else n), y + (n if turned else 4), .6)
near = uniform_filter(bulk.astype(float), 121)
SIZES = ((1.0, .5, .5), (1.6, .8, .75), (2.0, 1.25, .9), (3.2, 1.6, 1.2))


def room(x0, y0, x1, y1):
    i, j, k, l = int(x0 / G), int(y0 / G), int(x1 / G) + 1, int(y1 / G) + 1
    return i > 8 and j > 8 and k < busy.shape[0] - 8 and l < busy.shape[0] - 8 and not busy[i:k, j:l].any()


for attempt in range(1500):                                     # little chips first
    if len(chips) >= 34:
        break
    w, h, n = R.choice(((4.9, 3.9, 8), (8.6, 3.9, 14), (3, 3, 0), (5, 5, 0), (6.2, 5.2, 8), (9.9, 3.9, 16), (7, 7, 0)))
    if R.random() < .4:
        w, h = h, w
    x, y = R.uniform(8, SIDE - 20), R.uniform(8, SIDE - 20)
    if not room(x - 2, y - 2, x + w + 2, y + h + 2) or near[int(x / G), int(y / G)] < .04:
        continue
    chips.append((x, y, x + w, y + h, n))
    block(busy, x, y, x + w, y + h, 1.7)
for x, y in [(112 + 11.9 * i, 6.) for i in range(11)]:            # the power switches between the coils and the edge
    if room(x, y, x + 5, y + 6):
        chips.append((x, y, x + 5, y + 6, -1))
        block(busy, x, y, x + 5, y + 6, .8)
for x0, y0, x1, y1, n in list(chips):                             # each chip gets a few helpers
    for s in range(7):
        a, b, h = SIZES[0 if s % 3 else 1]
        x = x0 + (x1 - x0) * R.random()
        y = R.choice((y0 - 3.0, y1 + 2.3))
        if room(x, y, x + a, y + b):
            tiny.append((x, y, a, b, h, R.random() < .62))
            block(busy, x, y, x + a, y + b, .3)
for attempt in range(9000):
    if len(tiny) > 760:
        break
    x, y = R.uniform(6, SIDE - 8), R.uniform(6, SIDE - 8)
    if R.random() > near[int(x / G), int(y / G)] * 5:
        continue
    a, b, h = R.choices(SIZES, (5, 4, 1.4, .5))[0]
    side = R.random() < .5
    cap = R.random() < .62
    n = R.choice((1, 2, 3, 4, 6, 8))
    p, q = (b, a) if side else (a, b)
    for i in range(n):
        u, v = (x + i * (p + .55), y) if side else (x, y + i * (q + .55))
        if room(u, v, u + p, v + q):
            tiny.append((u, v, p, q, h, cap))
            block(busy, u, v, u + p, v + q, .3)
print(len(tiny), 'tiny parts', len(chips), 'little chips')


def foot_pads(x0, y0, x1, y1, n):
    """Where a little chip's legs land."""
    if n <= 0:
        return []
    out, half = [], n // 2
    flat = (x1 - x0) >= (y1 - y0) or n == 8 and (x1 - x0) > (y1 - y0)
    for i in range(half):
        t = (i + .5) / half
        if flat:
            x = x0 + (x1 - x0) * (.06 + .88 * t)
            out += [(x - .3, y0 - 1.5, x + .3, y0 - .2), (x - .3, y1 + .2, x + .3, y1 + 1.5)]
        else:
            y = y0 + (y1 - y0) * (.06 + .88 * t)
            out += [(x0 - 1.5, y - .3, x0 - .2, y + .3), (x1 + .2, y - .3, x1 + 1.5, y + .3)]
    return out


def picture(top):
    big = Image.new('RGB', (W * A, W * A), MASK)
    d = ImageDraw.Draw(big)
    s = K * A
    at = (lambda x, y: (x * s, (SIDE - y) * s))
    grain = random.Random(3 if top else 4)
    for _ in range(26):                                         # broad copper areas under the paint
        x, y, w, h = grain.uniform(-20, SIDE), grain.uniform(-20, SIDE), grain.uniform(20, 90), grain.uniform(12, 70)
        c = 5
        q = [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]
        d.polygon([at(*p) for p in q], fill=(17, 68, 43))
    for line, w in tracks:
        if not top:
            line = [(SIDE - y, SIDE - x) for x, y in line]
        d.line([at(*p) for p in line], fill=LINE, width=max(2, round(w * s)), joint='curve')
    for (x, y), r in vias:
        if not top:
            x, y = SIDE - y, SIDE - x
        (a, b), q = at(x, y), r * s
        d.ellipse([a - q, b - q, a + q, b + q], fill=LINE)
        d.ellipse([a - q * .45, b - q * .45, a + q * .45, b + q * .45], fill=(8, 34, 22))
    for x, y, r in spots:
        (a, b), q = at(x, y), r * s
        if not top and r < .32:
            continue
        d.ellipse([a - q, b - q, a + q, b + q], fill=PAD if r > .3 else (190, 192, 188))
        if r > .32:
            h = q * (.72 if r > 2 else .56)
            d.ellipse([a - h, b - h, a + h, b + h], fill=HOLE)
    if top:
        for e in INK:
            if e['kind'] == 'POLYLINE' and e.get('8') == 'PIN_TOP' and len(e['pts']) > 2:
                d.polygon([at(*xy(p)) for p in e['pts']], fill=(196, 198, 194))
        for x, y, w, h, _, _ in tiny:
            m = .28
            pad = [(x - m, y - .08, x + w * .3, y + h + .08), (x + w * .7, y - .08, x + w + m, y + h + .08)] if w > h else [(x - .08, y - m, x + w + .08, y + h * .3), (x - .08, y + h * .7, x + w + .08, y + h + m)]
            for q in pad:
                d.rectangle([*at(q[0], q[3]), *at(q[2], q[1])], fill=(188, 190, 186))
        for c in chips:
            for q in foot_pads(*c):
                d.rectangle([*at(q[0], q[3]), *at(q[2], q[1])], fill=(188, 190, 186))
            x0, y0, x1, y1, _ = c
            d.rectangle([*at(x0 - .5, y1 + .5), *at(x1 + .5, y0 - .5)], outline=WHITE, width=round(.15 * s))
        for e in INK:
            if 'SILKSCREEN' not in e.get('8', ''):
                continue
            if e['kind'] == 'POLYLINE' and len(e['pts']) > 1:
                q = [at(*xy(p)) for p in e['pts']]
                d.line(q + ([q[0]] if e.get('70') == '1' else []), fill=WHITE, width=max(3, round(.17 * s)))
            elif e['kind'] == 'TEXT':
                h = float(e['40']) * s
                f = FONT(h * 1.32)
                t = e['1']
                w = int(d.textlength(t, font=f)) + 8
                tag = Image.new('L', (w, int(h * 1.7)), 0)
                ImageDraw.Draw(tag).text((2, 0), t, font=f, fill=255)
                turn = float(e.get('50', 0))
                tag = tag.rotate(turn, expand=True)
                a, b = at(*xy(e))
                k = {0: (0, -tag.height), 90: (-tag.width, -tag.height), 180: (-tag.width, 0), 270: (0, 0)}.get(round(turn) % 360, (0, -tag.height))
                big.paste(WHITE, (int(a + k[0]), int(b + k[1])), tag)
        c = random.Random(9)
        for x, y, w, h, _, cap in tiny[::3]:                      # part numbers next to some of the tiny parts
            d.text(at(x + w + .5, y + h / 2 + .6), f"{'C' if cap else 'R'}{c.randint(1, 999)}", font=FONT(1.1 * s), fill=WHITE)
    return big.resize((W, W), Image.LANCZOS)


# ---------------------------------------------------------------- the parts on the board
for side in ('top', 'bottom'):
    M.mat(f'board_{side}', rough=.38, image=picture(side == 'top'))
M.mat('board_rim', '#8d8a52', rough=.6)
KIND = {'intel-ich10-chipset': ('disk_chip', 'package'), 'lan_int_82580': ('network_chip', 'chip'), 'tyb_volume': ('hub_chip', 'package'),
        'cci-hs-0723': ('heatsink', 'alu'), 'f02-hs-05-0715': ('thermal_paste', 'paste'), 'tmd_ihs_bloomfield': ('heat_spreader', 'nickel'), 'tmd_sealant_bloomfield': ('glue_ring', 'sealant'), 'tmd_die_bloomfield': ('processor_die', 'silicon'), 'tmd_substrate_bloomfield': ('processor_base', 'package'),
        'd79054': ('processor_socket', 'black'), 'd79901-002': ('socket_frame', 'steel'), 'd79904-002': ('socket_latch', 'steel'), 'd79905-002': ('socket_lever', 'steel'), 'ilm_sktb_nut_torx': ('socket_screws', 'dark_steel'), 'ilm_sktb_fstner_collar': ('socket_screws', 'steel'),
        'f02-back-plate': ('back_plate', 'dark_steel'), 'f02-nut-bp': ('back_plate', 'steel'), 'f02-nut-bp-1': ('back_plate', 'steel'), 'f02-bp-mylar': ('back_plate', 'mylar'),
        'f02-bx924_heatsink': ('small_heatsink', 'alu'), 'f02-t725_12x12': ('small_heatsink', 'paste'), 'f02-manifold_solid_brep': ('small_heatsink', 'steel'), 'f02-2pin_hs_clip_20kink': ('heatsink_hooks', 'steel'), 'avc-clip-50209044': ('heatsink_hooks', 'steel'), 'f02-ioh-assy': ('hub_heatsink', 'alu'),
        'ddr-dimm-1-2inch': ('memory', 'stick'), 'd92964-001': ('memory_slots', 'black'), 'f02-cap': ('capacitors', 'alu'), 'f02-inductor': ('coils', 'ferrite'), 'c74770-001-6012b0031801b': ('fan_sockets', 'white'),
        '51733-009lfc': ('power_socket', 'black'), 'f02-mb-mylar': ('power_socket', 'mylar'), 's2f-board-smd-nut': ('power_socket', 'tin'), 's2f-screw-m3-l10-p': ('power_socket', 'steel'),
        'c92545-003_bluff_creek': ('disk_sockets', 'blue'), 'dfwf04ms133-4pin-for-sata-used': ('disk_power', 'white'), 'foxconn-sata-ld1807v-s52t': ('disk_sockets', 'blue'),
        'a91854-009-power_8p_non_ear': ('spare_power', 'black'), 'c86304-001_bluff_creek_non-ear': ('spare_power', 'black'), 'jfm38u1a': ('network_ports', 'tin'), 'suyin-101112fhadpm408za': ('usb_ports', 'tin'), 'ub01123-v1': ('usb_ports', 'tin'),
        '745400501': ('expansion_port', 'tin'), '755860104': ('expansion_port', 'black'), '702461404': ('debug_socket', 'black'), '2eg38227-d2dl-4f': ('card_slot', 'black'), 'e-switch-tl1105ja': ('buttons', 'black'),
        's29r-led': ('lights', 'green_glass'), 'f01-led-begr0175d00': ('lights', 'yellow'), 'led-rtangl-3mm-200cntr': ('lights', 'red_glass'), 'fo1-mb-6-7-rubber': ('rubber_feet', 'silicone'), 'screw-hole-pad': ('board', 'tin'),
        'f01-debug-board': ('debug_card', 'package'), 'phfz-14r-b-032-1-f': ('debug_card', 'black'), 'f01-debug-header-cpnnect': ('debug_card', 'black'), '7-led-hdsp-a103': ('debug_card', 'grey'), 'samtec-ssw-107-02-f-d-ra': ('debug_card', 'black'), 'dt00111-h4a3-4f': ('debug_card', 'tin')}
PAIRS = ('heatsink', 'thermal_paste', 'heat_spreader', 'glue_ring', 'processor_die', 'processor_base', 'processor_socket', 'socket_frame', 'socket_latch', 'socket_lever', 'back_plate')
where = {}
for name in dict.fromkeys(bwho):
    if name == 'wildcat-mb2':
        for i in [i for i, w in enumerate(bwho) if w == name]:
            _, _, P, N, F = B.faces[i]
            if np.ptp(P[:, 2]) < .01 and np.prod(np.ptp(P[:, :2], axis=0)) > 9e4:
                put('board', 'board_top' if P[0, 2] > .8 else 'board_bottom', P, N, F, BOARD, np.c_[P[:, 0] / SIDE, 1 - P[:, 1] / SIDE])
            else:
                put('board', 'board_rim', P, N, F, BOARD)
        continue
    if name not in KIND:
        print('left out:', name)
        continue
    part, mat = KIND[name]
    all_ = B.solids([i for i, w in enumerate(bwho) if w == name])
    for q in all_:
        lo, hi = B.lo[q].min(0), B.hi[q].max(0)
        c = (lo + hi) / 2
        own = part
        if part in PAIRS:
            own = f'{part}_{1 if c[0] < 175 else 2}'
        elif part == 'small_heatsink':
            own = f'{part}_{1 if c[0] < 175 else 2}'
        elif part == 'memory':
            own = f'memory_{1 + sorted(round(B.lo[k].min(0)[0]) for k in all_).index(round(lo[0])):02d}'
        elif name == 'c74770-001-6012b0031801b' and lo[1] > 100:
            own = 'fan_sockets'
        where.setdefault(own, []).append((lo, hi))
        where.setdefault(name, []).append((lo, hi))
        for i in q:
            _, _, P, N, F = B.faces[i]
            m, o = mat, own
            a, b = B.lo[i], B.hi[i]
            if part == 'heatsink' and any(np.hypot(*((a + b)[:2] / 2 - [c[0] + sx, c[1] + sy])) < 5.6 and (b - a)[:2].max() < 9.5 for sx in (5.5, -5.5) for sy in (-46, 46, -44.5, 44.5, -47.5, 47.5)):
                o, m = 'heatsink_screws', 'steel'
            elif part == 'memory':
                off = np.abs(np.r_[a[0], b[0]] - c[0]).max()
                m = 'chip' if off > .7 else 'stick'
            elif part == 'capacitors':
                m = 'black' if b[2] < 3.2 else 'alu'
            elif part == 'memory_slots':
                k = sorted({round(B.lo[k].min(0)[0]) for k in all_}).index(round(lo[0]))
                m = 'blue' if k % 3 == (0 if k < 9 else 2) else 'black'
            elif part == 'usb_ports' and (b - a).max() < 9:
                m = 'tin'
            put(o, m, P, N, F, BOARD)
for k in ('suyin-101112fhadpm408za', 'ub01123-v1', 'e-switch-tl1105ja', 'tyb_volume', 'f02-ioh-assy', 'intel-ich10-chipset', '7-led-hdsp-a103', 'heat_spreader_1', 'processor_die_1'):
    print(k, [(a.round(1).tolist(), b.round(1).tolist()) for a, b in where[k]])

# little chips and tiny parts
small = 1.6
for x0, y0, x1, y1, n in chips:
    P, F = box((x0, y0, small + .12), (x1, y1, small + (1.6 if n > 0 else .95)), .12)
    put('little_chips', 'chip', P, None, F, BOARD)
    for P, F in legs((x0, y0), (x1, y1), .85, foot_pads(x0, y0, x1, y1, n)) if n > 0 else ():
        put('little_chips', 'tin', P + [0, 0, small], None, F, BOARD)
for x, y, w, h, t, cap in tiny:
    flat = w > h
    e = (w if flat else h) * .2
    ends = [((x, y), (x + e, y + h)), ((x + w - e, y), (x + w, y + h))] if flat else [((x, y), (x + w, y + e)), ((x, y + h - e), (x + w, y + h))]
    for a, b in ends:
        P, F = box((*a, small), (*b, small + (t if cap else t * .6)), .04)
        put('tiny_parts', 'tin', P, None, F, BOARD)
    i = .03
    a, b = ((x + e, y + i), (x + w - e, y + h - i)) if flat else ((x + i, y + e), (x + w - i, y + h - e))
    P, F = box((*a, small + .01), (*b, small + (t if cap else t * .6) - .03))
    put('tiny_parts', 'ceramic' if cap else 'chip', P, None, F, BOARD)

# writing: on the heat spreaders, the chips and the memory
def label(w, h, px, words, ground, ink, mark=True):
    im = Image.new('RGB', (round(w * px), round(h * px)), ground)
    d = ImageDraw.Draw(im)
    size = min(h * px * .8 / len(words) / 1.2, w * px * .8 / max(d.textlength(t, font=FONT(100)) for t in words) * 100)
    y = (h * px - size * 1.2 * len(words)) / 2
    for t in words:
        d.text((w * px * .1, y), t, font=FONT(size), fill=ink)
        y += size * 1.2
    if mark:
        r = min(w, h) * px * .025
        d.ellipse([w * px * .05 - r, h * px * .93 - r, w * px * .05 + r, h * px * .93 + r], fill=ink)
    return im


def tag(part, mat, corner, u, v, frame=BOARD):
    """A flat picture: its top left corner, the step to the right and the step down."""
    c, u, v = (np.array(t, float) for t in (corner, u, v))
    P = np.array([c, c + u, c + u + v, c + v])
    n = np.cross(v, u)
    put(part, mat, P, np.tile(n / np.linalg.norm(n), (4, 1)), np.array([[0, 2, 1], [0, 3, 2]]), frame, np.array([[0, 0], [1, 0], [1, 1], [0, 1.]]))


M.mat('spreader_print', metal=1., rough=.27, image=label(26, 18, 40, ('XEON  X5650', '2.66 GHz  12 MB', '6 CORES', 'SLBV3'), (208, 209, 206), (118, 119, 118), False))
for i in (1, 2):
    lo, hi = where[f'heat_spreader_{i}'][0]
    c = (lo + hi) / 2
    tag(f'heat_spreader_{i}', 'spreader_print', (c[0] + 13, c[1] - 9, hi[2] + .012), (-26, 0, 0), (0, 18, 0))
for name, words, ground, ink in (('intel-ich10-chipset', ('ICH10R', 'AF82801JIR'), (29, 90, 60), (206, 212, 204)), ('lan_int_82580', ('82580DB', '4 x 1 Gb'), (26, 27, 29), (134, 136, 135)), ('tyb_volume', ('5500 IOH', 'AC5500'), (29, 90, 60), (206, 212, 204))):
    lo, hi = where[name][0]
    c, w = (lo + hi) / 2, (hi - lo)[0] * .8
    M.mat(name.split('-')[0] + '_print', rough=.45, image=label(w, w * .5, 24, words, ground, ink))
    tag(KIND[name][0], name.split('-')[0] + '_print', (c[0] + w / 2, c[1] - w / 4, hi[2] + .012), (-w, 0, 0), (0, w / 2, 0))
paper = Image.new('RGB', (1000, 300), (236, 236, 230))
d = ImageDraw.Draw(paper)
d.text((30, 20), '4 GB  2Rx4  PC3-10600R', font=FONT(62), fill=(20, 20, 22))
d.text((30, 100), 'DDR3 ECC REGISTERED   1.5 V', font=FONT(42), fill=(40, 40, 42))
x = 30
while x < 940:
    w = R.choice((3, 3, 5, 8))
    d.rectangle([x, 175, x + w, 270], fill=(18, 18, 20))
    x += w + R.choice((3, 4, 6, 9))
M.mat('memory_label', rough=.42, image=paper)
gold = Image.new('RGB', (1400, 28), (18, 99, 63))
d = ImageDraw.Draw(gold)
for i in range(120):
    x = 1400 * (i + (.5 if i < 63 else 1.4)) / 121.6
    d.rectangle([x - 4, 2, x + 4, 28], fill=(224, 186, 104))
M.mat('contacts', '#ffffff', .75, .3, gold)
memory = sorted({k for k in where if k.startswith('memory_') and k != 'memory_slots'})
for k in memory:
    lo, hi = where[k][0]
    c = (lo + hi) / 2
    for s in (-1, 1):
        x = c[0] + s * .672                                      # gold contacts along the bottom edge, both sides
        tag(k, 'contacts', (x, c[1] + s * 65.5, lo[2] + 2.9), (0, -131 * s, 0), (0, 0, -2.7))
    tag(k, 'memory_label', (c[0] - 1.692, c[1] + 30.6 - 63, c[2] + 9.6), (0, 41, 0), (0, 0, -11.5))

# the debug card's two digits
def digits(text):
    im = Image.new('RGB', (380, 635), (30, 31, 33))
    d = ImageDraw.Draw(im)
    on = {'A': 'abcefg', '0': 'abcdef'}[text]
    seg = {'a': (90, 100, 290, 130), 'b': (262, 120, 292, 310), 'c': (262, 325, 292, 515), 'd': (90, 505, 290, 535), 'e': (88, 325, 118, 515), 'f': (88, 120, 118, 310), 'g': (100, 302, 280, 332)}
    for k, q in seg.items():
        d.rounded_rectangle(q, 12, fill=(255, 62, 40) if k in on else (72, 70, 70))
    d.ellipse([318, 505, 348, 535], fill=(72, 70, 70))
    return im


for (lo, hi), t in zip(sorted(where['7-led-hdsp-a103'], key=lambda q: -q[0][0]), 'A0'):
    M.mat('digit_' + t, rough=.2, image=digits(t), glow=.8)
    front = max((lo[1], hi[1]), key=lambda v: abs(v - 322))
    s = 1 if front > 322 else -1
    tag('debug_card', 'digit_' + t, (hi[0] if s > 0 else lo[0], front + s * .02, hi[2]), ((lo[0] - hi[0]) * s, 0, 0), (0, 0, lo[2] - hi[2]))

# ---------------------------------------------------------------- the power supply
S, who = files('Power_Supply', 'psu')
BOX = {'Freedom Power Supply': ('power_box', 'zinc'), 'Pin Bracket HDD': ('power_box', 'steel'), 'LED power supply green': ('power_box', 'green_glass'), 'LED power supply red': ('power_box', 'red_glass'), 'FACE_PSU_MB_BOARD': ('power_board', 'package'), 'INSULATOR_FOR_5881200279': ('power_board', 'mylar'),
       '51773-005LFC_MID_PLANE': ('power_plug', 'black'), 'C-0643226-01-B-3D': ('mains_sockets', 'white'), 'C-0643228-01-D-3D': ('mains_sockets', 'cream')}
r = random.Random(5)
pads = []
for _ in range(70):
    x, y, n = r.uniform(6, 190), r.uniform(6, 100), r.choice((1, 2, 3, 4))
    pads += [(x + i * 2.5, y, x + i * 2.5 + 1.5, y + 1.7) for i in range(n)]
M.mat('power_print', rough=.4, image=sketch(204, 113.2, pads, seed=5, mask=(16, 74, 44), k=13))
for (name, m, P, N, F), w in zip(S.faces, who):
    part, mat = BOX[w]
    if w == 'FACE_PSU_MB_BOARD' and np.ptp(P[:, 1]) < .01 and P[0, 1] > 9:
        put(part, 'power_print', P, N, F, SUPPLY, np.c_[(P[:, 0] + 206) / 204, (P[:, 2] + 116.6) / 113.2])
        continue
    put(part, mat, P, N, F, SUPPLY)
floor = 9.4
stand = (('x', 'z', '-y'), np.array([0, 0, 0.]))                  # local drawing with z up -> the supply's own directions


def inside(part, mat, P, N, F):
    P, N = move(P, N, *stand) if N is not None else (move(P, None, *stand)[0], None)
    put(part, mat, P, N, F, SUPPLY)


def can(part, x, y, r, h, sleeve, top='alu'):
    t = np.linspace(0, 2 * np.pi, 49)[:-1]
    ring = np.c_[np.cos(t), np.sin(t)]
    prof = [(r, 0), (r, h * .05), (r * .97, h * .065), (r, h * .08), (r, h - r * .12), (r * .93, h)]
    P = np.vstack([np.c_[ring * q + [x, y], np.full(48, floor + z)] for q, z in prof])
    i, j = np.arange(48), (np.arange(48) + 1) % 48
    F = np.vstack([np.r_[np.c_[i, j, i + 48], np.c_[j, j + 48, i + 48]] + 48 * k for k in range(len(prof) - 1)])
    inside(part, sleeve, *shade(P, F))
    P, F = prism(np.c_[ring * r * .86 + [x, y]], floor + h - .2, floor + h + .02)
    inside(part, top, P, None, F)


for x, y in ((-60, 86), (-60, 50)):
    can('storage_cans', x, y, 15.5, 45, 'sleeve')
for i in range(8):
    can('storage_cans', -188 + i % 4 * 12.4, 92 + i // 4 * 12.4 - 6, 5.6, 24, 'sleeve')


def ring_coil(part, x, y, r0, r1, h, wire_r, turns):
    P, F = collar((x, y), r0, r1, floor + 1.5 + wire_r, floor + 1.5 + wire_r + h)
    inside(part, 'ferrite', P, None, F)
    path = []
    for i in range(turns):
        a = 2 * np.pi * (i / turns)
        for rr, z, da in ((r1 + wire_r, 0, 0), (r1 + wire_r, h, .1), (r0 - wire_r, h, .5), (r0 - wire_r, 0, .6)):
            b = a + da * 2 * np.pi / turns
            path.append([x + rr * np.cos(b), y + rr * np.sin(b), floor + 1.5 + wire_r + (-wire_r if z == 0 else h + wire_r)])
    P, N, F = wire(path, wire_r, 8, 1)
    inside(part, 'copper', P, N, F)


ring_coil('power_coils', -25, 40, 7.5, 14, 11, .8, 30)
ring_coil('power_coils', -152, 98, 5.5, 10.5, 8, .9, 18)
for y0, l in ((62, 74), (28, 62)):                                # two cooling plates with fins
    P, F = box((-150, y0, floor + 2), (-150 + l, y0 + 3, floor + 46), .3)
    inside('cooling_plates', 'alu', P, None, F)
    for i in range(7):
        P, F = box((-150, y0 + 3, floor + 10 + i * 5.6), (-150 + l, y0 + 9, floor + 11.2 + i * 5.6), .2)
        inside('cooling_plates', 'alu', P, None, F)
    for i in range(4):
        x = -142 + i * 16
        P, F = box((x, y0 - 4.6, floor + 14), (x + 10.4, y0 - .05, floor + 29), .3)
        inside('power_switches', 'chip', P, None, F)
        for k in range(3):
            P, F = box((x + 2.2 + k * 2.54, y0 - 2.8, floor), (x + 3.0 + k * 2.54, y0 - 2.2, floor + 14), .05)
            inside('power_switches', 'tin', P, None, F)
x, y = -122, 88                                                   # the transformer: a ferrite frame around a taped winding
for a, b in (((x - 21, y - 19, floor + 1), (x - 13, y + 19, floor + 40)), ((x + 13, y - 19, floor + 1), (x + 21, y + 19, floor + 40)), ((x - 21, y - 9, floor + 1), (x + 21, y + 9, floor + 8)), ((x - 21, y - 9, floor + 33), (x + 21, y + 9, floor + 40))):
    P, F = box(a, b, .5)
    inside('transformer', 'ferrite', P, None, F)
P, F = rounded((x - 12.6, y - 18), (x + 12.6, y + 18), 6, floor + 8.2, floor + 32.8)
inside('transformer', 'film', P, None, F)
for a, b, m in (((-34, 74, floor), (-8, 86, floor + 24), 'film'), ((-34, 90, floor), (-8, 102, floor + 24), 'film'), ((-30, 14, floor), (-10, 20, floor + 14), 'blue')):
    P, F = box(a, b, .6)
    inside('noise_filter', m, P, None, F)
for piece, l in fan(60, 25, 50).items():
    for P, N, F in l:
        P, N = np.c_[P[:, 2], P[:, 0], P[:, 1]], np.c_[N[:, 2], N[:, 0], N[:, 1]]
        put('supply_fan', 'fan' if piece == 'frame' else 'rotor', P + [-218.6, 32, -60], N, F, SUPPLY)

# ---------------------------------------------------------------- six hard drives, two in each bay
paper = Image.new('RGB', (1000, 1100), (238, 238, 234))
d = ImageDraw.Draw(paper)
d.rectangle([0, 0, 1000, 190], fill=(34, 62, 104))
d.text((50, 45), 'HARD DISK DRIVE', font=FONT(84), fill=(240, 240, 238))
for i, (t, px) in enumerate((('3 TB', 170), ('SATA  3 Gb/s', 62), ('7200 rpm   64 MB cache', 54), ('+5 V 0.7 A    +12 V 0.6 A', 46))):
    d.text((50, (225, 430, 525, 610)[i]), t, font=FONT(px), fill=(24, 25, 28))
x = 50
while x < 930:
    w = R.choice((4, 4, 7, 11))
    d.rectangle([x, 740, x + w, 880], fill=(18, 18, 20))
    x += w + R.choice((4, 5, 8, 12))
d.text((50, 905), 'S/N  OCP0 1100 4412', font=FONT(44), fill=(24, 25, 28))
d.text((50, 975), 'Do not cover the breather hole', font=FONT(36), fill=(90, 92, 96))
M.mat('drive_label', rough=.45, image=paper)


def drive(part, at):
    """A 3.5 inch drive: 101.6 wide, 147 long, 26 high. Its plug looks to the front of the server."""
    frame = (('x', 'z', '-y'), np.array(at, float))
    w, l, h = 101.6, 146., 25.4
    P, F = rounded((-w / 2, 0), (w / 2, l), 2, 1.2, h - 6)
    put(part, 'cast', P, None, F, frame)
    P, F = rounded((-w / 2 + .8, .8), (w / 2 - .8, l - 14), 6, h - 6, h - 1.6)
    put(part, 'cast', P, None, F, frame)
    P, F = rounded((-w / 2 + 1.6, 1.6), (w / 2 - 1.6, l - 14.8), 6, h - 1.6, h - .8)
    put(part, 'lid', P, None, F, frame)
    P, F = rounded((-w / 2 + 8, 26), (w / 2 - 8, l - 30), 9, h - .8, h - .2)
    put(part, 'lid', P, None, F, frame)
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    for x, y in ((-46, 6), (46, 6), (-46, l / 2 - 8), (46, l / 2 - 8), (-46, l - 20), (46, l - 20)):
        for r_, z, m in ((2.6, .5, 'steel'), (1.2, .52, 'chip')):
            P, F = prism(np.c_[np.cos(t), np.sin(t)] * r_ + [x, y], h - .9, h - .8 + z)
            put(part, m, P, None, F, frame)
    P, F = rounded((-w / 2 + 3, 4), (w / 2 - 3, l - 3), 2, .2, 1.3)
    put(part, 'stick', P, None, F, frame)
    P, F = box((-w / 2 + 6, l - 9, 1.3), (-w / 2 + 50, l + .4, 7.6), .3)
    put(part, 'black', P, None, F, frame)
    tag(part, 'drive_label', (-38, 122 - 14, h - .18), (76, 0, 0), (0, -80, 0), frame)


# tags are drawn with the plug end away from you: turn the drive so that its plug faces the front
_drive = drive
PORTS = []
for b, dx in enumerate(BAYS):
    for k, y in enumerate((3.6, 30.4)):
        at = np.array([163.4 + dx, y, -545.6 + 0])
        name = f'hard_drive_{2 * b + k + 1}'
        before = {m: len(v) for m, v in M.parts.get(name, {}).items()}
        _drive(name, (0, 0, 0))
        for m, shapes in M.parts[name].items():                   # end for end, so the plug points to +z
            for i, (P, N, F, uv) in enumerate(shapes):
                T = np.diag([-1., 1., -1.])
                shapes[i] = (P @ T + at, N @ T if N is not None else None, F, uv)
        PORTS.append(at + [30, 4.6, 146.4])

# ---------------------------------------------------------------- fans in the back wall, and the cables
sticker = Image.new('RGB', (512, 512), (28, 29, 32))
d = ImageDraw.Draw(sticker)
d.ellipse([6, 6, 506, 506], outline=(150, 152, 156), width=5)
for y, px, t in ((150, 74, 'DC 12V'), (238, 50, '60 x 60 x 25'), (308, 42, '7600 RPM')):
    d.text((256 - d.textlength(t, font=FONT(px)) / 2, y), t, font=FONT(px), fill=(214, 216, 220))
M.mat('sticker', rough=.38, image=sticker)
t = np.linspace(0, 2 * np.pi, 65)
disc = np.vstack([[[0, 0, 0]], np.c_[np.cos(t), np.sin(t), 0 * t] * 8.2])
sockets = sorted([(lo + hi) / 2 * [1, 1, 0] + [0, 0, hi[2]] for lo, hi in where['c74770-001-6012b0031801b'] if hi[1] < 20], key=lambda c: c[0])
sockets = [move(c[None], None, *BOARD)[0][0] for c in sockets]    # from the right of the server to the left
for i, cx in enumerate((-189., -109., -29., 51.)):
    for piece, l in fan(60, 25, 50).items():
        for P, N, F in l:
            M.add(f'fan_{i + 1}', 'fan' if piece == 'frame' else 'rotor', P + [cx, 33.2, -590.0], N, F)
    M.add(f'fan_{i + 1}', 'sticker', disc + [cx, 33.2, -590 + 25 - .26], np.tile([0, 0, 1.], (66, 1)), np.array([[0, k, k + 1] for k in range(1, 65)]), disc[:, :2] * [1, -1] / 16.8 + .5)
for i, (cx, s) in enumerate(zip((-189., -109., -29., 51.), sockets[::-1])):
    lane = (-226., -86., -78., 88.)[i]                            # beside the drive bays
    P, F = box((s[0] - 5, s[1] - 1, s[2] - 3), (s[0] + 5, s[1] + 5.5, s[2] + 3), .3)
    put('fan_cables', 'white', P, None, F)
    for k, m in enumerate(('sleeve', 'yellow', 'red', 'blue')):
        o = (k - 1.5) * 1.9
        path = [[cx + 22 + o * .4, 6 + k * .2, -566], [cx + 20 + o * .5, 4.4, -556], [lane + o, 4.4, -540], [lane + o, 4.4, -400], [lane + o, 9, -385], [lane * .7 + s[0] * .3 + o, 30, -366], [s[0] + o, 31 + k * .3, s[2] - 14], [s[0] + o, 27, s[2]], [s[0] + o, s[1] + 5, s[2]]]
        P, N, F = wire(path, .85, 10, 3)
        M.add('fan_cables', m, P, N, F)
data = sorted([(lo + hi) / 2 * [1, 1, 0] + [0, 0, hi[2]] for lo, hi in where['c92545-003_bluff_creek']], key=lambda c: -c[1])
power = sorted([(lo + hi) / 2 * [1, 1, 0] + [0, 0, hi[2]] for lo, hi in where['dfwf04ms133-4pin-for-sata-used']], key=lambda c: -c[1])
for i, (a, b, port) in enumerate(zip(data, power, [PORTS[k] for k in (1, 0, 3, 2, 5, 4)])):
    a, b = (move(c[None], None, *BOARD)[0][0] for c in (a, b))
    lane, deck = 73.5 + i * 3.9, 32 + (i % 2) * 0
    if i > 3:                                                     # the last two go through the rubber slot in the divider
        turn = [[lane, 42 + (i - 4) * 4, -270], [92, 42 + (i - 4) * 4, -296 - (i - 4) * 9], [112, 42 + (i - 4) * 4, -300 - (i - 4) * 9], [port[0], 36, -330], [port[0], port[1] + 10, -372]]
    else:
        turn = [[lane, 34, -300], [lane, 31 + i, -345], [lane - 14, 30 + i * 1.6, -374], [port[0] + 16, port[1] + 12 - (i % 2) * 6, -384 + i]]
    q, f = box((a[0] - 7, a[1] - 1, a[2] - 2.6), (a[0] + 7, a[1] + 13, a[2] + 2.6), .4)
    put('disk_cables', 'sleeve', q, None, f)
    end = [port + [0, 0, 16], port + [0, 0, 8]]
    P, N, F = wire([a + [0, 11, 0], a + [0, 24, 0], [lane - 3, 42, a[2] - 6], [lane, 40, a[2] - 26], [lane, 35, -200]] + turn + end, 1.7, 14, 3)
    M.add('disk_cables', 'sata', P, N, F)
    q, f = box(port + [-7, -2.6, -.6], port + [7, 2.6, 13], .4)
    put('disk_cables', 'sleeve', q, None, f)
    q, f = box((b[0] - 5, b[1] - 1, b[2] - 2.6), (b[0] + 5, b[1] + 8, b[2] + 2.6), .4)
    put('disk_cables', 'white', q, None, f)
    side = np.array([-20., 0, 0])
    for k, m in enumerate(('yellow', 'sleeve', 'sleeve', 'red')):
        o = (k - 1.5) * 1.7
        lane2 = lane + o * .35
        t2 = [np.array(v) + [o * .35, 5.5 + k * .3, 2] for v in turn]
        P, N, F = wire([b + [o, 7, 0], b + [o, 17, 0], [lane2, 47 + k * .3, b[2] - 8], [lane2, 46 + k * .3, b[2] - 24], [lane2, 41 + k * .3, -200]] + t2 + [port + side + [o, 0, 16], port + side + [o, 0, 9]], .8, 9, 3)
        M.add('disk_cables', m, P, N, F)
    q, f = box(port + side + [-11, -2.8, -.6], port + side + [11, 2.8, 11], .4)
    put('disk_cables', 'black', q, None, f)

print(M.box())
out = DOWN / 'teardown-models/data-centre-server/model.glb'
print(*M.save(out), 'triangles', round(out.stat().st_size / 1e6, 1), 'MB')
(out.parent / 'source.json').write_text(json.dumps({'name': 'Open Compute Project server v1', 'lic': 'CC Attribution 3', 'user': 'Open Compute Project', 'url': 'https://github.com/facebookarchive/opencompute'}))
