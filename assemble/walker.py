"""Builds a walking research robot (two legs, six motors) from its public factory file: python assemble/walker.py
Every wheel, belt, bearing and screw is the real drawing. Made here: the copper wire on the motor cores and the tracks on the red main board.
The two halves of each shell are one block in the file, so they are cut apart along their screw line."""
import json, math
import xml.etree.ElementTree as ET
from PIL import ImageDraw, ImageFont
from scipy.spatial import cKDTree
from kit import *

D = DOWN / 'robot-legs'
M = Model()
for name, color, metal, rough in (('print', '#1a1b1d', 0, .52), ('ivory', '#e4dfcc', 0, .5), ('steel', '#c3c6ca', 1, .26), ('dark_steel', '#777b80', 1, .34), ('black_alu', '#1e1f22', .9, .34), ('magnet', '#b9bcc0', 1, .3), ('core', '#3a3c40', .6, .45), ('alu', '#cdd0d4', 1, .32),
                                  ('copper', '#c87a42', 1, .3), ('brass', '#cfa956', 1, .28), ('gold', '#dcb25c', 1, .28), ('tin', '#c9ccce', 1, .36), ('belt', '#18191b', 0, .72), ('encoder', '#4a3a2e', 0, .5), ('disc', '#aeb4b8', .4, .16), ('nylon', '#e9e7df', 0, .45), ('silicone', '#cfd3d4', 0, .42),
                                  ('chip', '#191a1c', 0, .5), ('white', '#e6e3d8', 0, .5), ('tantalum', '#e0a23a', 0, .42), ('ceramic', '#a5835c', 0, .5), ('orange', '#d9621e', 0, .42), ('marker', '#aeb0b2', .2, .7), ('hole', '#0d0d0e', 0, .7)):
    M.mat(name, color, metal, rough, opacity=.62 if name == 'silicone' else 1.)
S = Step(D / 'glb/all.glb')
names = json.load(open(D / 'names.json'))
who = [names.get(f[0], ['?'])[0] for f in S.faces]


def lumps(name):
    return S.solids([i for i, w in enumerate(who) if w == name])


# ---------------------------------------------------------------- the six shells, cut along their screw line
SHELL = {'swing': ('_hip_aa_structure_{}_side_bl_biped', 2, 117.2), 'hip': ('_hip_fe_structure_{}_side_bl_biped', 0, 67.), 'knee': ('_upper_leg_200mm', 0, 104.5)}


def halves():
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopoDS import TopoDS
    from OCP.TopLoc import TopLoc_Location
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.gp import gp_Pnt
    r = STEPControl_Reader()
    r.ReadFile(str(D / 'biped_6dof_v1.STEP'))
    r.TransferRoots()
    e, out = TopExp_Explorer(r.OneShape(), TopAbs_SOLID), {}
    while e.More():
        s = e.Current()
        e.Next()
        b = Bnd_Box()
        BRepBndLib.Add_s(s, b)
        lo, hi = np.array(b.Get()[:3]), np.array(b.Get()[3:])
        for joint, (name, ax, at) in SHELL.items():
            for side, sign in (('left', -1), ('right', 1)):
                q = next(q for q in lumps(name.format(side)) if (S.lo[q].min(0) + S.hi[q].max(0))[0] * sign > 0)
                if np.abs(np.r_[S.lo[q].min(0) - lo, S.hi[q].max(0) - hi]).max() > 4 or max(hi - lo) < 80:
                    continue
                cut = at if ax == 2 else at * sign
                for half in (0, 1):                               # 0 = below the cut, 1 = above
                    a, c = lo - 5, hi + 5
                    (c if half == 0 else a)[ax] = cut
                    t = BRepAlgoAPI_Common(s, BRepPrimAPI_MakeBox(gp_Pnt(*map(float, a)), gp_Pnt(*map(float, c))).Shape()).Shape()
                    BRepMesh_IncrementalMesh(t, .08, False, .3, True)
                    P, F, k, lost = [], [], 0, 0
                    f = TopExp_Explorer(t, TopAbs_FACE)
                    while f.More():
                        g, loc, turned = TopoDS.Face_s(f.Current()), TopLoc_Location(), f.Current().Orientation() == TopAbs_REVERSED
                        m = BRep_Tool.Triangulation_s(g, loc)
                        f.Next()
                        if m is None:                               # a sliver with no surface to speak of
                            lost += 1
                            continue
                        T = loc.Transformation()
                        P += [[(p := m.Node(i).Transformed(T)).X(), p.Y(), p.Z()] for i in range(1, m.NbNodes() + 1)]
                        tri = np.array([m.Triangle(i).Get() for i in range(1, m.NbTriangles() + 1)]) - 1 + k
                        F.append(tri[:, ::-1] if turned else tri)
                        k = len(P)
                    print(joint, side, half, 'faces', len(F), 'slivers left out', lost)
                    motor = half == 1 if ax == 2 else (half == 0) == (sign > 0) # the half the motor is bolted to
                    out[f"shell_{'motor' if motor else 'cover'}_{joint}_{side}_P"] = np.array(P)
                    out[f"shell_{'motor' if motor else 'cover'}_{joint}_{side}_F"] = np.vstack(F)
    np.savez(D / 'halves.npz', **out)


if not (D / 'halves.npz').exists():
    halves()
cut = np.load(D / 'halves.npz')
tree = {}
for k in sorted(cut.files):
    if k.endswith('_P'):
        P, F = cut[k], cut[k[:-1] + 'F']
        part, joint, side = k[:-2], *k[:-2].split('_')[2:]
        M.add(part, 'print', *shade(P, F))
        t = P[F]
        tree.setdefault((joint, side), []).append(np.vstack([t.mean(1), (t[:, 0] + t[:, 1]) / 2, P]))
        print(part, P.min(0).round(1), P.max(0).round(1))
tree = {k: cKDTree(np.vstack(v)) for k, v in tree.items()}


def joint_of(q):
    """Which of the six joints a piece belongs to: the shell it sits closest to."""
    P = S.join(q)[0]
    P = P[::max(1, len(P) // 60)]
    side = 'left' if P[:, 0].mean() < 0 else 'right'
    return min((tree[j, side].query(P)[0].mean(), j) for j in SHELL)[1] + '_' + side


KIND = {'transmission_pulley_at3_t10_motor': ('small_wheel', 'alu'), 'encoder_codewheel_5000cpr_pwb_7mm': ('code_disc', 'disc'), 'encoder_codewheel_pwb_mount': ('code_disc', 'alu'), 'fastener_fhs_m3_16_plastic': ('reader', 'nylon'),
        'transmission_pulley_at3_t10_center': ('middle_wheel', 'alu'), 'transmission_pulley_at3_t30_center': ('middle_wheel', 'ivory'), 'bearing_8_4_2_sbn_MR84VA': ('middle_wheel', 'steel'), 'transmission_pulley_at3_t30_output': ('last_wheel', 'ivory'), 'bearing_32_25_4_sbn_61705RS': ('last_wheel', 'steel'),
        'transmission_timing_belt_at3_150_4': ('first_belt', 'belt'), 'transmission_timing_belt_at3_201_6': ('second_belt', 'belt'), 'transmission_belt_tensioner_roller': ('rollers', 'nylon'), 'bearing_7_3_3_sbn_683_2ZVA': ('rollers', 'steel'), 'fastener_fhs_m3_10': ('rollers', 'dark_steel'),
        'fastener_shcs_m2.5_6': ('screws', 'steel'), 'fastener_shcs_m2.5_10': ('screws', 'steel'), 'fastener_fhs_m3_5': ('motor_screws', 'dark_steel'), 'fastener_shcs_m3_16': ('screws', 'steel'), 'fastener_shcs_m3_22': ('screws', 'steel'), 'fasteners_m3_washer': ('screws', 'steel')}
BODY = {'body_structure_biped_back_rev_a': ('panel_back', 'print'), 'body_structure_biped_front': ('panel_front', 'print'), 'body_structure_biped_bottom': ('panel_bottom', 'print'), 'body_structure_biped_left_side': ('panel_left', 'print'), 'body_structure_biped_right_side': ('panel_right', 'print'),
        'body_structure_biped_top': ('panel_top', 'print'), 'vicon_marker_10mm': ('markers', 'marker'), 'bearing_25_20_4_sbn_ET25202ZVA': ('body_bearings', 'steel'), 'body_structure_master_board_protection': ('main_board', 'print'), 'fastener_shcs_m2_20': ('main_board', 'steel'), 'fastener_shcs_m2_5': ('main_board', 'steel'),
        'spacer_micro_driver_stack': ('driver_posts', 'nylon'), 'fastener_shcs_m2.5_25': ('driver_posts', 'steel'), 'fastener_shs_m2.5_12': ('motion_sensor', 'steel'), 'imu_3dm_cx5_25': ('motion_sensor', 'alu')}
LEG = {'lower_leg_structure': ('lower_leg', 'print'), 'pin_5mm_28mm': ('lower_leg', 'steel'), 'fastener_shcs_m3_12': ('lower_leg', 'steel'), 'foot': ('foot', 'alu'), 'foot_silicone_tube_elements': ('foot', 'silicone'), 'fastener_shcs_m2.5_20': ('foot', 'steel'), 'fastener_locknut_m2.5': ('foot', 'steel')}
motors = {}
for name in dict.fromkeys(who):
    if name in ('micro_driver_90_deg_hirose', 'master_board') or '_structure_' in name and 'aa' in name or 'hip_fe' in name or name == '_upper_leg_200mm':
        continue
    for q in lumps(name):
        lo, hi = S.lo[q].min(0), S.hi[q].max(0)
        c = (lo + hi) / 2
        side = 'left' if c[0] < 0 else 'right'
        if name in KIND:
            part, mat = KIND[name][0] + '_' + joint_of(q), KIND[name][1]
        elif name in BODY:
            part, mat = BODY[name]
        elif name in LEG:
            part, mat = LEG[name][0] + '_' + side, LEG[name][1]
        elif name == 'fastener_shcs_m3_8':
            part, mat = ('body_screws' if 0 < c[2] < 104 else 'screws_' + joint_of(q)), 'steel'
        elif name == 'fastener_washer_m2.5':
            part, mat = ('foot_' + side if c[1] < -250 else 'rollers_' + joint_of(q)), 'steel'
        elif name.startswith('motor_antigravity') or name == 'encoder_avago_aedt_9810':
            j = joint_of(q)
            part, mat = {'motor_antigravity_4004_rotor': 'bell_', 'motor_antigravity_4004_stator': 'core_', 'encoder_avago_aedt_9810': 'reader_'}.get(name, 'core_') + j, None
            if name.endswith('stator'):
                motors.setdefault(j, []).append((lo, hi))
        else:
            print('left out:', name)
            break
        for i in q:
            _, m, P, N, F = S.faces[i]
            own = mat or {'motor_antigravity_4004_rotor': {3: 'black_alu', 11: 'magnet', 18: 'steel'}, 'motor_antigravity_4004_stator': {15: 'core', 17: 'alu', 14: 'steel', 16: 'alu'}, 'encoder_avago_aedt_9810': {19: 'gold', 1: 'encoder'}}.get(name, {}).get(m, 'brass' if 'brass' in name else 'steel')
            if name == 'imu_3dm_cx5_25':
                own = 'alu' if m == 12 else 'black_alu'
            if name == 'motor_antigravity_4004_rotor':
                own = 'magnet' if m == 11 and np.ptp(P, axis=0).max() < 9 and len(P) < 40 else 'black_alu'
            M.add(part, own, P, N, F)

# ---------------------------------------------------------------- copper wire on the motor cores
for j, l in motors.items():
    lo, hi = np.min([a for a, b in l], 0), np.max([b for a, b in l], 0)
    ax = 2 if j.startswith('swing') else 0
    ids = [i for name in ('motor_antigravity_4004_stator',) for q in lumps(name) for i in q if (S.lo[i] >= lo - .1).all() and (S.hi[i] <= hi + .1).all() and S.faces[i][1] == 15]
    P = S.join(ids)[0]
    u, v = [k for k in range(3) if k != ax]
    c = np.array([(P[:, k].min() + P[:, k].max()) / 2 for k in range(3)])
    a, r = np.arctan2(P[:, v] - c[v], P[:, u] - c[u]), np.hypot(P[:, u] - c[u], P[:, v] - c[v])
    tip = np.exp(1j * np.outer(np.arange(9, 40), a[r > r.max() - .3])).sum(1)
    n = 9 + int(np.abs(tip).argmax())                           # how many teeth
    a0 = np.angle(tip[n - 9]) / n
    near = (r > 11) & (r < 16)
    w = np.abs(((a[near] - a0 + np.pi / n) % (2 * np.pi / n) - np.pi / n)) * r[near]
    half = float(np.median(w)) if near.any() else .8
    tall = (P[:, ax].max() - P[:, ax].min()) / 2
    if j == 'knee_left':
        print('teeth', n, 'half width', round(half, 2), 'half height', round(tall, 2), 'radius', r.min().round(1), r.max().round(1))
    half = min(max(half, .5), 1.1)
    for k in range(n):
        t = a0 + 2 * math.pi * k / n
        e, f = np.zeros(3), np.zeros(3)
        e[u], e[v] = math.cos(t), math.sin(t)
        f[u], f[v] = -math.sin(t), math.cos(t)
        g = np.zeros(3)
        g[ax] = 1
        path = []
        turns = 9
        for i in range(turns * 4):
            s, h = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i % 4]
            path.append(c + e * (r.max() - 1.6 - i / 4 * .66) + f * s * (half + .3) + g * h * (tall + .3))
        Q, N, F = wire(path, .31, 7, 1)
        M.add('core_' + j, 'copper', Q, N, F)

# ---------------------------------------------------------------- the motor drivers, painted from their Eagle drawing
def eagle(path):
    """The same drawing in KiCad's words, and where every component stands."""
    root = ET.parse(path).getroot().find('.//board')
    f = lambda e, k, d=0.: float(e.get(k, d) or d)
    out, stand = ['(kicad_pcb (version 20171130)'], []
    P = lambda x, y: f'{x:.4f} {-y:.4f}'
    LAY = {'1': 'F.Cu', '16': 'B.Cu', '21': 'F.SilkS', '22': 'B.SilkS', '25': 'F.SilkS'}

    def turned(rot):
        rot = rot or 'R0'
        return float(rot.lstrip('SMR')), 'M' in rot

    def line(e, lay, go=lambda x, y: (x, y), kind='gr_line'):
        a, b = go(f(e, 'x1'), f(e, 'y1')), go(f(e, 'x2'), f(e, 'y2'))
        out.append(f'({kind} (start {P(*a)}) (end {P(*b)}) (width {max(f(e, "width"), .1):.4f}) (layer {lay}))')
    for e in root.find('plain').iter('wire'):
        if e.get('layer') == '20':
            line(e, 'Edge.Cuts')
        elif e.get('layer') in ('21', '22'):
            line(e, LAY[e.get('layer')])
    pk = {(lib.get('name'), p.get('name')): p for lib in root.find('libraries') for p in lib.find('packages')}
    for sig in root.find('signals'):
        for e in sig:
            if e.tag == 'wire' and e.get('layer') in ('1', '16'):
                line(e, LAY[e.get('layer')], kind='segment')
            if e.tag == 'via':
                out.append(f'(via (at {P(f(e, "x"), f(e, "y"))}) (size {max(f(e, "diameter"), f(e, "drill") + .25):.3f}) (drill {f(e, "drill"):.3f}) (layers F.Cu B.Cu))')
    for e in root.find('elements'):
        p, (deg, back) = pk[e.get('library'), e.get('package')], turned(e.get('rot'))
        ex, ey, co, si = f(e, 'x'), f(e, 'y'), math.cos(math.radians(deg)), math.sin(math.radians(deg))

        def go(x, y):
            x = -x if back else x
            return ex + x * co - y * si, ey + x * si + y * co
        pads, pts = [], []
        for q in p:
            if q.tag in ('smd', 'pad'):
                x, y = go(f(q, 'x'), f(q, 'y'))
                r, _ = turned(q.get('rot'))
                if q.tag == 'smd':
                    w, h, drill, on = f(q, 'dx'), f(q, 'dy'), '', 'B.Cu B.Mask' if back != (q.get('layer') == '16') else 'F.Cu F.Mask'
                else:
                    w = h = max(f(q, 'diameter'), f(q, 'drill') * 1.6)
                    drill, on = f' (drill {f(q, "drill"):.3f})', '*.Cu *.Mask'
                pads.append(f'(pad "{q.get("name")}" {"thru_hole circle" if drill else "smd rect"} (at {x - ex:.4f} {-(y - ey):.4f} {(deg + r) % 360:.1f}) (size {w:.4f} {h:.4f}){drill} (layers {on}))')
                pts += [go(f(q, 'x') + sx * w / 2, f(q, 'y') + sy * h / 2) for sx in (-1, 1) for sy in (-1, 1)] if not r % 180 else [go(f(q, 'x') + sx * h / 2, f(q, 'y') + sy * w / 2) for sx in (-1, 1) for sy in (-1, 1)]
            elif q.tag == 'wire' and q.get('layer') in ('21', '22'):
                line(q, 'B.SilkS' if back != (q.get('layer') == '22') else 'F.SilkS', go)
        out.append(f'(module "{e.get("package")}" (layer {"B.Cu" if back else "F.Cu"}) (at {P(ex, ey)} 0) (fp_text reference "{e.get("name")}" (at 0 0) (layer F.Fab)) (fp_text value "" (at 0 0) (layer F.Fab)) ' + ' '.join(pads) + ')')
        if pts:
            stand.append((e.get('name'), e.get('package'), np.min(pts, 0), np.max(pts, 0), back))
    return '\n'.join(out + [')']), stand


text, stand = eagle(D / 'microDriver_v2.brd')
(D / 'driver.kicad_pcb').write_text(text, 'utf-8')
B = pcb.Board(D / 'driver.kicad_pcb', 2048)
print('driver', np.round(B.box, 1), [(n, p, ((a + b) / 2).round(1).tolist(), (b - a).round(1).tolist()) for n, p, a, b, k in stand if (b - a).max() > 6 and not k][:16])
for side in 'FB':
    M.mat('driver_' + side, rough=.36, image=B.paint(side, mask=(12, 50, 36), copper=(26, 84, 58), pad=(200, 202, 198)))
M.mat('rim', '#6f7a4c', rough=.6)
x0, y0, x1, y1 = B.box
SX, SZ = -1, 1                                                  # board x runs to the left, board y to the front
marks = Marks(cell=(420, 420), cols=3, rows=2)
for k, y in enumerate((38., 47.7, 57.4)):                       # three of them, one above the other
    part = f'driver_{k + 1}'
    ids = [i for i, w in enumerate(who) if w == 'micro_driver_90_deg_hirose' and S.lo[i][1] > y - 3.7 and S.hi[i][1] < y + 6.8]
    for i in ids:
        _, m, P, N, F = S.faces[i]
        if m == 6 and np.ptp(P[:, 1]) < .01 and np.ptp(P[:, 0]) > 40:
            bx, by = P[:, 0] * SX + 25, (P[:, 2] - 53.1) * SZ + 25
            uv = np.c_[(bx - x0) / (x1 - x0), (-by - y0) / (y1 - y0)]
            M.add(part, 'driver_F' if N[0, 1] > 0 else 'driver_B', P, N, F, uv)
        else:
            M.add(part, {6: 'rim', 3: 'chip', 8: 'white', 7: 'tantalum'}.get(m, 'chip'), P, N, F)
    top = y + 1.7
    for n, p, a, b, back in stand:
        w, h = b - a
        if max(w, h) > 4.2 or min(w, h) < .25 or back:
            continue
        c = (a + b) / 2
        flat = w > h
        L, W = max(w, h) * .82, min(w, h) * .9
        kind = 'ceramic' if n[0] == 'C' else 'chip'
        for m, u0, u1, ww, t_ in ((kind, -.34 * L, .34 * L, W * .96, .5 if n[0] in 'RL' else .8), ('tin', -.5 * L, -.3 * L, W, .52 if n[0] in 'RL' else .82), ('tin', .3 * L, .5 * L, W, .52 if n[0] in 'RL' else .82)):
            q = np.array([[u0, -ww / 2], [u1, ww / 2]])
            q = q if flat else q[:, ::-1]
            q = (q + c - 25) * [SX, SZ]
            P, F = box((min(q[:, 0]), top, min(q[:, 1]) + 53.1), (max(q[:, 0]), top + t_, max(q[:, 1]) + 53.1), .04)
            M.add(part, m, P, None, F)
    for (cx, cz), s, words in (((0, 64.6), 6.2, ('TMS320', 'F28069M')), ((-6, 47.6), 3.1, ('DRV8305',)), ((6, 47.6), 3.1, ('DRV8305',))):
        P, N, F, uv = marks.quad((cx - s, -cz - s), (cx + s, -cz + s), y + 3.7 + .012, words) if k == 0 else marked[(cx, cz)]
        if k == 0:
            globals().setdefault('marked', {})[(cx, cz)] = (P, N, F, uv)
        Q = np.c_[P[:, 0], np.full(4, y + 3.712), -P[:, 1]]
        M.mats.setdefault('writing', dict(color='#ffffff', metal=0., rough=.5, image=marks.im, glow=0., opacity=1.))
        M.add(part, 'writing', Q, np.tile([0, 1., 0], (4, 1)), F, uv)

# ---------------------------------------------------------------- the red main board with its Wi-Fi computer
ids = [i for i, w in enumerate(who) if w == 'master_board']
flat = [i for i in ids if S.faces[i][1] == 9 and np.ptp(S.faces[i][2][:, 1]) < .01]
blocks = [(S.lo[i], S.hi[i]) for i in ids if S.faces[i][1] != 9]
for i in ids:
    _, m, P, N, F = S.faces[i]
    if i in flat:
        up = P[0, 1] > 27
        pads = []
        for lo, hi in blocks:                                   # solder pads around whatever stands on this side
            if (lo[1] > 27.5) == up and np.ptp([lo[1], hi[1]]) < .01 and min(hi[0] - lo[0], hi[2] - lo[2]) > 2:
                n = max(2, int((hi[2] - lo[2]) / 1.4))
                for t in range(n):
                    zz = hi[2] - (t + .5) * (hi[2] - lo[2]) / n
                    pads += [(lo[0] - .9 + 17.5, 82.1 - zz - .4, lo[0] + .3 + 17.5, 82.1 - zz + .4), (hi[0] - .3 + 17.5, 82.1 - zz - .4, hi[0] + .9 + 17.5, 82.1 - zz + .4)]
        rr = np.random.default_rng(3 + up)
        for _ in range(60):
            x, y = rr.uniform(2, 32), rr.uniform(3, 62)
            pads += [(x, y, x + .6, y + .7), (x + 1.2, y, x + 1.8, y + .7)]
        pads = [p for p in pads if p[0] > .6 and p[2] < 34.4 and p[1] > .6 and p[3] < 64.4]
        im = sketch(35, 65, pads, seed=4 + up, mask=(150, 22, 20), k=36)
        d = ImageDraw.Draw(im)
        if up:
            tag = Image.new('L', (900, 150), 0)
            ImageDraw.Draw(tag).text((4, 0), 'MASTER BOARD  V01', font=ImageFont.truetype(pcb.FONT, 96), fill=255)
            im.paste((240, 236, 230), (170, 60), tag)
        name = 'main_' + ('top' if up else 'under')
        M.mat(name, rough=.36, image=im)
        uv = np.c_[(P[:, 0] + 17.5) / 35, (82.1 - P[:, 2]) / 65]
        M.add('main_board', name, P, N, F, uv)
        continue
    own = {9: 'rim', 3: 'chip', 10: 'tin', 11: 'white'}.get(m, 'chip')
    if m == 11 and S.lo[i][2] > 61 and S.hi[i][0] < 5.2 and S.lo[i][0] > -11.2:
        own = 'tin'                                             # the network socket is a metal box
    M.add('main_board', own, P, N, F)
C = Marks(cell=(1200, 1200), cols=1, rows=1, ground=(198, 201, 204))
P, N, F, uv = C.quad((-7, -34), (7, -18.2), 31.012, ('ESP32', 'Wi-Fi  Bluetooth'), ink=(84, 87, 92))
M.mat('can_print', metal=1., rough=.34, image=C.im)
M.add('main_board', 'can_print', np.c_[P[:, 0], np.full(4, 31.012), -P[:, 1]], np.tile([0, 1., 0], (4, 1)), F, uv)

print(M.box())
for k in sorted(M.parts):
    print(k, {m: sum(len(s[2]) for s in v) for m, v in M.parts[k].items()}, end='; ')
out = DOWN / 'teardown-models/robot-legs/model.glb'
print('\n', *M.save(out), 'triangles', round(out.stat().st_size / 1e6, 1), 'MB')
(out.parent / 'source.json').write_text(json.dumps({'name': 'Bolt, a six motor walking robot, factory file', 'lic': 'BSD-3-Clause', 'user': 'Open Dynamic Robot Initiative', 'url': 'https://github.com/open-dynamic-robot-initiative/open_robot_actuator_hardware'}))
