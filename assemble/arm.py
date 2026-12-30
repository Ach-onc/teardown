"""Builds the robot arm from its makers' own factory file: python assemble/arm.py
The file shows it folded up. Here every joint is turned a little, so it looks like it is reaching for something."""
import re, sys
from kit import *

s = Step(DOWN / 'robot-arm/glb/arm.glb')
A = Model()
mid = (s.lo + s.hi) / 2

# joints from the table to the hand: a point on the axis, the axis, and how far this pose turns it
JOINTS = [((-.1, -7.4, 0), 'z', 0), ((0, -38.6, 119.8), 'x', 74), ((0, 73.8, 148.7), 'x', -66), ((0, -60.6, 152.8), 'x', 34), ((7.1, 0, 152.2), 'y', 0), ((0, -145.7, 171.9), 'x', -26)]


def chain(n, part=None):
    """Turn and shift for everything that hangs behind the first n joints. part = how far along the last joint already is (for cables)."""
    R, t = np.eye(3), np.zeros(3)
    for k in range(n - 1, -1, -1):
        c, ax, deg = JOINTS[k]
        M = spin(ax, deg * (part if part is not None and k == n - 1 else 1))
        c = np.array(c)
        R, t = M @ R, M @ (t - c) + c
    return R, t


def put(part, mat, faces, link, uv=None):
    R, t = chain(link)
    P, N, F = s.join(faces)
    A.add(part, mat, P @ R.T + t, N @ R.T, F, uv)


for name, color, metal, rough in (('printed', '#cbc7be', 0, .6), ('case_black', '#17181a', 0, .5), ('steel', '#b9bcc0', 1, .3), ('alu', '#c3c6ca', 1, .34), ('can', '#a9acb0', 1, .28), ('black', '#141416', 0, .5),
                                  ('brass', '#caa556', 1, .3), ('board', '#25304a', 0, .4), ('white', '#e6e6e2', 0, .5), ('red', '#b3221c', 0, .45), ('screw', '#8d9094', 1, .32), ('gold', '#d8b25a', 1, .28), ('tin', '#c9ccd0', 1, .35),
                                  ('wire_black', '#17171a', 0, .5), ('wire_white', '#dcdcd8', 0, .5), ('wire_red', '#b3221c', 0, .5), ('ceramic', '#b08a5c', 0, .5), ('green', '#1f7a43', 0, .5), ('grey', '#8b8f94', 0, .5)):
    A.mat(name, color, metal, rough)

# the six motors: where each one sits, which way its shaft points, and which piece of the arm carries it
MOTORS = {1: ((-.1, 5.1, 48.1), 'z', 0), 2: ((.7, -38.6, 107.3), 'x', 1), 3: ((2.4, 73.9, 136.1), 'x', 2), 4: ((4.3, -48.1, 152.7), 'x', 3), 5: ((19.6, -104.4, 152.5), 'y', 4), 6: ((8.5, -145.6, 159.4), 'x', 5)}
KINDS = {'ZK_': 'middle', 'XG-': 'bottom', 'SG-': 'top', 'MOTOR': 'motor', 'PCB-CH': 'board', 'GE_': 'gear', '金属舵盘（从动': 'idler', '金属舵盘（驱动': 'horn'}
LINKS = [('Base_SO101', 'base', 0), ('Base_08p', 'base_motor_holder', 0), ('WaveShare', 'driver_plate', 0), ('Rotation_Pitch', 'shoulder', 1), ('=>[0:1:1:16]', 'shoulder_holder', 1), ('=>[0:1:1:7]', 'upper_arm', 2), ('=>[0:1:1:10]', 'forearm', 3), ('=>[0:1:1:20]', 'forearm_holder', 3),
         ('=>[0:1:1:23]', 'wrist', 4), ('=>[0:1:1:28]', 'gripper', 5), ('Moving_Jaw', 'jaw', 6)]
motor_of = lambda c: min(MOTORS, key=lambda k: np.linalg.norm(np.array(MOTORS[k][0]) - c))
links, BOARDS = {}, {}
for i, f in enumerate(s.faces):
    n = f[0]
    kind = next((v for k, v in KINDS.items() if n.startswith(k)), None)
    link = next(((p, l) for k, p, l in LINKS if n.startswith(k)), None)
    if kind:
        continue
    if link:
        links.setdefault(link, []).append(i)
for (part, link), faces in links.items():
    put(part, 'printed', faces, link)
for key, kind in KINDS.items():
    for l in s.solids([i for i, f in enumerate(s.faces) if f[0].startswith(key)]):
        lo, hi = s.lo[l].min(0), s.hi[l].max(0)
        k = motor_of((lo + hi) / 2)
        _, axis, link = MOTORS[k]
        a = 'xyz'.index(axis)
        if kind in ('horn', 'idler'):
            link += 1                                       # the discs turn with the next piece of the arm
        if kind == 'motor':
            across = np.delete(s.hi[l] - s.lo[l], a, 1).max(1)
            along = (s.hi[l] - s.lo[l])[:, a]
            for i, w, h in zip(l, across, along):
                put(f'motor{k}_motor', 'can' if w > 16 else 'brass' if w < 2.1 else 'black', [i], link)
        elif kind == 'board':
            BOARDS[k] = l
        else:
            put(f'motor{k}_{kind}', {'gear': 'steel', 'horn': 'alu', 'idler': 'alu'}.get(kind, 'case_black'), l, link)

# the little computer in every motor. Its real drawing is not public: the outline and the plug are real, chips and tracks are typical ones
one = BOARDS[1]
x0, y0, z0 = s.lo[one].min(0)
x1, y1, _ = s.hi[one].max(0)
W, H, FACE = x1 - x0, y1 - y0, 41.6                                # the side with the chips looks down, away from the gears
CHIPS = [(-3.2, -2.6, 5, 5, .9, ('MCU',)), (3.6, -2.2, 3.6, 3.6, .8, ('MOTOR', 'DRIVER')), (4.2, 2.4, 3, 1.7, 1., None), (-7.6, 2, 2.9, 1.6, 1., None), (-6.6, -9.8, 3, 3, .8, ('POWER',))]
SMALL = [(x, y, *((1.6, .8) if (i + j) % 2 else (.8, 1.6))) for i, x in enumerate((-8.6, -6.4, 6.6, 8.6)) for j, y in enumerate((-7, -4.6, -.6, 5.6))][:14] + [(1.6, -12.6, 1.6, .8), (4, -12.6, 1.6, .8), (-1.6, 2.4, 1.6, .8), (.8, 2.6, .8, 1.6)]
pads = [(cx + sx * (w / 2 + .1) - .3, cy + (n - 1.5) * h / 4.4 - .15, cx + sx * (w / 2 + .1) + .3, cy + (n - 1.5) * h / 4.4 + .15) for cx, cy, w, h, *_ in CHIPS for sx in (-1, 1) for n in range(4)]
pads += [(cx + e * w * .4 - .45, cy + e * h * .4 * (h > w) - .45, cx + e * w * .4 * (w > h) + .45, cy + e * h * .4 * (h > w) + .45) if w > h else (cx - .45, cy + e * h * .4 - .45, cx + .45, cy + e * h * .4 + .45) for cx, cy, w, h in SMALL for e in (-1, 1)]
flip = lambda q: (x1 - q[2], y1 - q[3], x1 - q[0], y1 - q[1])       # seen from below, left and right swap
holes = [(x1 - 0, y1 + 7.4, 2), (x1 - 6.5, y1 - 11.2, .6), (x1 + 5.6, y1 + 13.9, 1.1)]
A.mat('motor_board_a', rough=.38, image=sketch(W, H, [flip(q) for q in pads], [flip((c[0] - c[2] / 2 - .5, c[1] - c[3] / 2 - .5, c[0] + c[2] / 2 + .5, c[1] + c[3] / 2 + .5)) for c in CHIPS], holes, 5, words=[(x1 - 9.6, y1 - 2.2, 1.1, 'M+  M-')]))
A.mat('motor_board_b', rough=.38, image=sketch(W, H, [(3 + 1.6 * i, 21.4, 3.9 + 1.6 * i, 22.3) for i in range(6)], [], [(-x0, y1 + 7.4, 2), (6.5 - x0, y1 - 11.2, .6), (-5.6 - x0, y1 + 13.9, 1.1)], 9))
M_ = Marks(cell=(300, 300), cols=2, rows=2)
labels = [(M_.quad((c[0] - c[2] / 2 + .3, c[1] - c[3] / 2 + .3), (c[0] + c[2] / 2 - .3, c[1] + c[3] / 2 - .3), 0, c[5]), c) for c in CHIPS if c[5]]
A.mat('motor_marks', rough=.5, image=M_.im)
turn_over = np.diag([-1., 1, -1])
center = lambda l: np.vstack([s.faces[i][2] for i in l])
for k, l in BOARDS.items():
    a, b = center(one), center(l)
    if len(a) != len(b):
        a, b = np.array([mid[i] for i in one]), np.array([mid[i] for i in l])
    R, t = fit(a, b)
    print('motor', k, 'fits within', np.abs(a @ R.T + t - b).max().round(2), 'mm')
    U, u = chain(MOTORS[k][2])

    def here(mat, P, N, F, uv=None):
        P, N = P @ R.T + t, None if N is None else N @ R.T
        A.add(f'motor{k}_board', mat, P @ U.T + u, None if N is None else N @ U.T, F, uv)
    for i in one:
        _, _, P, N, F = s.faces[i]
        size = s.hi[i] - s.lo[i]
        if size[2] > 5 or size[:2].min() < 5.2 and size[:2].max() > 19:
            here('white', P, N, F)
        elif size[2] < .4 and size[0] > 15:
            low = P[:, 2].mean() < 42.2
            here('motor_board_a' if low else 'motor_board_b', P, N, F, np.c_[(x1 - P[:, 0]) / W if low else (P[:, 0] - x0) / W, (y1 - P[:, 1]) / H])
        else:
            here('board', P, N, F)
    for cx, cy, w, h, d, _ in CHIPS:
        P, F = box((cx - w / 2, cy - h / 2, FACE - d), (cx + w / 2, cy + h / 2, FACE), .12)
        here('black', P, None, F)
    for cx, cy, w, h in SMALL:
        P, F = box((cx - w * .3 if w > h else cx - w / 2, cy - h / 2 if w > h else cy - h * .3, FACE - .5), (cx + w * .3 if w > h else cx + w / 2, cy + h / 2 if w > h else cy + h * .3, FACE), .04)
        here('ceramic', P, None, F)
        for e in (-1, 1):
            o = np.array([e * w * .4, 0]) if w > h else np.array([0, e * h * .4])
            q = np.array([w * .1, h / 2]) if w > h else np.array([w / 2, h * .1])
            P, F = box((cx + o[0] - q[0], cy + o[1] - q[1], FACE - .52), (cx + o[0] + q[0], cy + o[1] + q[1], FACE), .04)
            here('tin', P, None, F)
    for (P, N, F, uv), c in labels:
        here('motor_marks', np.c_[2 * c[0] - P[:, 0], P[:, 1], np.full(4, FACE - c[4] - .01)], N * [1, 1, -1], F[:, ::-1] if False else F, uv)

# screws go with whatever they are nearest to
where = {**{(p, l): np.array([[*s.lo[f].min(0), *s.hi[f].max(0)]]) for (p, l), f in links.items()}}
for l in s.solids([i for i, f in enumerate(s.faces) if re.match('Pan Head|Type I|Hexagon', f[0])]):
    c = (s.lo[l].min(0) + s.hi[l].max(0)) / 2
    best = min((np.linalg.norm(s.faces[i][2] - c, axis=1).min(), link) for (p, link), faces in links.items() for i in faces if (s.lo[i] - 8 < c).all() and (s.hi[i] + 8 > c).all())
    put(f'screws{best[1]}', 'screw', l, best[1])

# cables: each bends smoothly around the joint it crosses
CABLES = {7: (0, 0), 1: (0, 1), 2: (1, 2), 3: (2, 3), 4: (3, 4), 6: (4, 5)}
for k, (a, b) in CABLES.items():
    for i, f in enumerate(s.faces):
        if not f[0].startswith(f'Component{k}:'):
            continue
        P, N, F = f[2:]
        ax = {1: 2, 2: 1, 3: 1, 4: 1, 6: 1, 7: 1}[k]
        lo, hi = {1: (45, 100), 2: (-48, 0), 3: (75, 20), 4: (-50, -80), 6: (-90, -135), 7: (0, 1)}[k]
        w = np.clip((P[:, ax] - lo) / (hi - lo), 0, 1)
        w = w * w * (3 - 2 * w)
        Q, M = P.copy(), N.copy()
        step = np.round(w * 60) / 60
        for v in np.unique(w.round(4)):
            j = w.round(4) == v
            R, t = chain(b, v) if b > a else chain(b)
            Q[j], M[j] = P[j] @ R.T + t, N[j] @ R.T
        A.add('cables', {31: 'wire_red', 29: 'wire_black', 32: 'wire_black', 0: 'wire_white', 1: 'tin'}[f[1]], Q, M, F)

# the driver board at the back
DRIVER, ON = [], []
for i, f in enumerate(s.faces):
    n = f[0]
    if s.lo[i][1] < 58 or re.match('Pan Head|Type I|Hexagon|Base|Wave|Component|ZK|XG|SG|=>|GE|MOTOR|PCB|Rotation|Moving|金', n):
        continue
    if n.startswith('Board'):
        DRIVER.append(i)
        continue
    elif n.startswith('hexagonal'):
        part, m = 'standoffs', 'brass'
    elif n.startswith('dc-005'):
        part, m = 'power_plug', 'black'
    elif n.startswith('User_Library-DG350'):
        part, m = 'power_clamp', {10: 'green', 12: 'green', 11: 'tin', 8: 'tin'}[f[1]]
    elif n.startswith(('X2564', '0503')):
        part, m = 'motor_plugs', 'white' if f[1] == 0 or n.startswith('X2564') else 'tin'
    elif n.startswith('SOLID'):
        part, m = 'usb_port', 'tin'
    else:
        part, m = 'driver_chips', {4: 'tin', 5: 'tin', 6: 'gold', 13: 'tin', 14: 'black', 15: 'tin', 16: 'black', 17: 'tin', 18: 'black', 20: 'black', 21: 'black', 22: 'black', 23: 'black', 24: 'gold', 25: 'green', 26: 'white', 27: 'gold', 8: 'tin', 9: 'black', 7: 'tin', 3: 'white', 19: 'tin'}.get(f[1], 'black')
    if part != 'standoffs':
        ON.append(i)
    put(part, m, [i], 0)
bx0, _, bz0 = s.lo[DRIVER].min(0)
bx1, _, bz1 = s.hi[DRIVER].max(0)
holes = {}
for i in DRIVER:
    d = s.hi[i] - s.lo[i]
    if abs(d[0] - d[2]) < .1 and d[1] > 1 and .4 < d[0] < 4:
        holes[tuple(mid[i][[0, 2]].round(1))] = d[0] / 2
for side in 'ab':
    see = (lambda x: bx1 - x) if side == 'a' else (lambda x: x - bx0)      # the parts are on the back, so from there left and right swap
    pads, rims = [], []
    if side == 'a':
        for l in s.solids(ON):
            a, b = s.lo[l].min(0), s.hi[l].max(0)
            if a[1] < 66.6 and max((b - a)[[0, 2]]) < 4:
                pads.append((see(b[0]) - .1, bz1 - b[2] - .1, see(a[0]) + .1, bz1 - a[2] + .1))
            elif a[1] < 66.6:
                rims.append((see(b[0]) - .3, bz1 - b[2] - .3, see(a[0]) + .3, bz1 - a[2] + .3))
    im = sketch(bx1 - bx0, bz1 - bz0, pads, rims, [(see(x), bz1 - z, q) for (x, z), q in holes.items()], 3 if side == 'a' else 4, mask=(16, 30, 58))
    A.mat('driver_board_' + side, rough=.36, image=im)
for i in DRIVER:
    _, _, P, N, F = s.faces[i]
    flat = np.ptp(P[:, 1]) < .01 and np.ptp(P[:, 0]) > 20
    if flat:
        back = P[0, 1] > 65
        A.add('driver_board', 'driver_board_' + ('a' if back else 'b'), P, N, F, np.c_[((bx1 - P[:, 0]) if back else (P[:, 0] - bx0)) / (bx1 - bx0), (bz1 - P[:, 2]) / (bz1 - bz0)])
    else:
        A.add('driver_board', 'board', P, N, F)

print('box', A.box())
print('parts, triangles', A.save(DOWN / 'teardown-models/robot-arm/model.glb'))
