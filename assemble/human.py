"""Builds the human from the open atlas BodyParts3D: python assemble/human.py
The atlas has bare shapes without colours. Made here: which piece belongs to which layer, the colours, where a muscle turns into tendon,
and which way its fibres run. Left out: the skin, hair and genitals."""
import pickle, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from kit import *
from slim import slim

D = DOWN / 'bio/human'
ZIP = D / 'BodyParts3D_3.0_obj_99.zip'
NO = r'^skin|hair|eyebrow|penis|testis|epididymis|deferent|labial part|seminal|pubic|^interventricular foramen|fossa$|aqueduct|^central canal|third ventricle|fourth ventricle|lateral ventricle|ventricular for|urethra'

# id, what belongs to it, layer, material. The first line that fits wins. F1 F2 F3 leave to the front, B1 B2 to the back, O are the organs, S stays, C and U go up.
PARTS = [
    ('teeth', r'tooth$', 'S', 'tooth'), ('gums', r'^gingiva', 'S', 'gum'), ('ears', r'^ear$|nasal cartilages', 'F1', 'cartilage'),
    ('eyes', r'^eyeball', 'F3', 'eye'), ('optic', r'^optic', 'U', 'nerve'),
    ('skullcap', r'^(frontal|parietal) bone', 'C', 'bone'), ('jaw', r'^mandible', 'S', 'bone'),
    ('skull', r'occipital bone|temporal bone|sphenoid|ethmoid|maxilla|zygomatic bone|nasal bone|lacrimal|palatine|vomer|concha', 'S', 'bone'),
    ('cerebellum', r'^cerebellum', 'U', 'cerebellum'), ('brainstem', r'^pons|midbrain|medulla|colliculus|peduncle|geniculate', 'U', 'nerve'),
    ('cortex', r'gyrus|gyri|occipital lobe|parietal lobule|insula', 'U', 'brain'), ('white', r'white matter|corpus callosum|septum pellucidum|fornix|commissure|internal capsule', 'U', 'nerve'),
    ('deepbrain', r'thalam|putamen|pallidus|caudate|hippocamp|amygdala|pineal|pituitary|mammillary|habenula|cinereum|terminalis|plexus', 'U', 'deepbrain'),
    ('heart', r'^wall of heart|papillary|valve', 'O', 'heart'), ('coronary', r'coronary|cardiac vein|interventricular septal|veins of ventricle|coronary sinus', 'O', 'artery'),
    ('lungs', r'lobe of lung', 'O', 'lung'), ('lungtree', r'^pulmonary artery|^pulmonary vein', 'O', 'vein'), ('windpipe', r'trachea|^bronchus|thyroid cartilage', 'O', 'cartilage'),
    ('thymus', r'thymus', 'O', 'fat'), ('gullet', r'esophagus', 'O', 'gut'), ('stomach', r'^stomach', 'O', 'stomach'), ('liver', r'^liver', 'O', 'liver'), ('gallbladder', r'gallbladder', 'O', 'gall'),
    ('pancreas', r'pancrea', 'O', 'pancreas'), ('spleen', r'spleen', 'O', 'spleen'), ('smallgut', r'duodenum|jejunum|ileum', 'O', 'gut'), ('largegut', r'^colon|taenia|appendix|rectum', 'O', 'colon'),
    ('kidneys', r'kidney', 'O', 'kidney'), ('adrenals', r'adrenal', 'O', 'fat'), ('bladder', r'ureter|bladder|prostate', 'O', 'gut'),
    ('arteries', r'arter|aort', 'S', 'artery'), ('veins', r'vein|vena', 'S', 'vein'),
    ('breastbone', r'sternum|manubrium|xiphoid', 'F3', 'bone'), ('ribcartilage', r'costal cartilage', 'F3', 'cartilage'), ('ribs', r' rib$', 'F3', 'bone'),
    ('neckbones', r'atlas|^axis$|cervical vertebra$', 'S', 'bone'), ('chestspine', r'thoracic vertebra$', 'S', 'bone'), ('lowerspine', r'lumbar vertebra$', 'S', 'bone'), ('discs', r'intervertebral disk', 'S', 'cartilage'),
    ('sacrum', r'sacrum|coccyx', 'S', 'bone'), ('collarbone', r'clavicle', 'S', 'bone'), ('shoulderblade', r'scapula$', 'S', 'bone'), ('upperarm', r'humerus$', 'S', 'bone'),
    ('forearmbones', r'^(radius|ulna)$', 'S', 'bone'), ('wristbones', r'scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid$|capitate|hamate', 'S', 'bone'),
    ('handbones', r'metacarpal bone|phalanx of (.*finger|thumb)', 'S', 'bone'), ('hipbones', r'hip bone', 'S', 'bone'), ('thighbone', r'femur$', 'S', 'bone'), ('kneecap', r'patella', 'S', 'bone'),
    ('shinbones', r'^(tibia|fibula)$', 'S', 'bone'), ('footbones', r'calcaneus|talus|cuboid|cuneiform|navicular|metatarsal bone|toe$|sesamoid', 'S', 'bone'), ('hyoid', r'hyoid bone', 'S', 'bone'),
    ('membranes', r'interosseous membrane|long plantar ligament|inguinal ligament|flexor retinaculum', 'S', 'tendon'),
    ('scalp', r'epicranius|occipitalis|temporoparietalis', 'B1', 'scalp'), ('platysma', r'platysma', 'F1', 'muscle'),
    ('chewing', r'masseter|temporalis|pterygoid', 'F2', 'muscle'),
    ('face', r'frontalis|orbicularis|zygomaticus|risorius|levator (anguli|labii)|depressor|nasalis|mentalis|corrugator|procerus|buccinator', 'F1', 'muscle'),
    ('neckfront', r'sternocleidomastoid', 'F2', 'muscle'), ('throat', r'digastric|hyoid$|sternothyroid|intermediate tendon', 'F3', 'muscle'),
    ('neckdeep', r'scalenus|longus colli|longus capitis|rectus capitis (anterior|lateralis)|cervical intertransversarii', 'F3', 'muscle'),
    ('chest', r'pectoralis major', 'F1', 'muscle'), ('chestdeep', r'pectoralis minor|subclavius', 'F2', 'muscle'), ('shoulder', r'deltoid', 'F1', 'muscle'),
    ('biceps', r'biceps brachii', 'F1', 'muscle'), ('armdeep', r'brachialis|coracobrachialis', 'F2', 'muscle'), ('triceps', r'triceps', 'B1', 'muscle'),
    ('grip', r'flexor carpi|pronator teres|palmaris longus|radial head of .*superficialis|brachioradialis', 'F1', 'muscle'), ('gripdeep', r'digitorum (superficialis|profundus)|flexor pollicis longus|pronator quadratus', 'F2', 'muscle'),
    ('openers', r'extensor (carpi|digitorum$|digiti minimi)|anconeus', 'B1', 'muscle'), ('openersdeep', r'supinator|extensor (indicis|pollicis)|abductor pollicis longus', 'B2', 'muscle'),
    ('foot', r'of foot|hallucis (brevis|$)|adductor hallucis|abductor hallucis|digitorum brevis|flexor accessorius', 'F2', 'muscle'),
    ('hand', r'of hand|pollicis', 'F1', 'muscle'),
    ('oblique', r'external oblique|linea alba', 'F1', 'muscle'), ('abs', r'rectus abdominis|pyramidalis', 'F2', 'muscle'), ('obliquedeep', r'internal oblique', 'F2', 'muscle'), ('corset', r'transversus abdominis', 'F3', 'muscle'),
    ('serratus', r'serratus anterior', 'F2', 'muscle'), ('intercostals', r'intercostal|transversus thoracis', 'F3', 'muscle'), ('diaphragm', r'diaphragm', 'F3', 'muscle'),
    ('hipflexor', r'psoas|iliacus', 'F3', 'muscle'), ('sartorius', r'sartorius', 'F1', 'muscle'), ('thigh', r'rectus femoris|vastus (lateralis|medialis)', 'F1', 'muscle'), ('thighdeep', r'vastus intermedius', 'F2', 'muscle'),
    ('innerthigh', r'adductor longus|gracilis|pectineus', 'F1', 'muscle'), ('innerthighdeep', r'adductor (magnus|brevis|minimus)', 'F2', 'muscle'), ('sideband', r'iliotibial|tensor fasciae', 'F1', 'muscle'),
    ('shin', r'tibialis anterior|extensor digitorum longus|extensor hallucis longus|fibularis', 'F1', 'muscle'), ('calf', r'gastrocnemius|calcaneal tendon', 'B1', 'muscle'), ('calfdeep', r'soleus|plantaris', 'B2', 'muscle'),
    ('toes', r'tibialis posterior|flexor digitorum longus|flexor hallucis longus|popliteus', 'B2', 'muscle'), ('hamstrings', r'biceps femoris|semitendinosus|semimembranosus', 'B1', 'muscle'),
    ('glutes', r'gluteus maximus', 'B1', 'muscle'), ('glutesdeep', r'gluteus', 'B2', 'muscle'), ('hipturners', r'piriformis|gemellus|obturator|quadratus femoris', 'B2', 'muscle'),
    ('pelvicfloor', r'coccygeus|puborectalis|levator ani|sphincter', 'S', 'muscle'),
    ('trapezius', r'trapezius', 'B1', 'muscle'), ('lats', r'latissimus|teres major', 'B1', 'muscle'), ('rhomboids', r'rhomboid|levator scapulae', 'B2', 'muscle'), ('cuff', r'supraspinatus|infraspinatus|teres minor|subscapularis', 'B2', 'muscle'),
    ('spinemuscles', r'iliocostalis|longissimus|spinalis|multifidus|rotator|levatores|interspinales|intertransvers|splenius|quadratus lumborum|serratus posterior|capitis', 'B2', 'muscle')]
SKIN = {'muscle': '#6a201c', 'tendon': '#cdb99b', 'scalp': '#bda587', 'bone': '#dccfb2', 'tooth': '#ece4d0', 'gum': '#b5605a', 'cartilage': '#d3cab6', 'eye': '#ddd3c5', 'nerve': '#dfcfae', 'brain': '#c9998a', 'cerebellum': '#b98776', 'deepbrain': '#b58d80',
        'heart': '#751f1c', 'artery': '#a8201c', 'vein': '#3d4a78', 'lung': '#c98a86', 'fat': '#d8b36a', 'gut': '#c98476', 'stomach': '#c0736a', 'liver': '#5c221b', 'gall': '#5c7a3a', 'pancreas': '#d0a070', 'spleen': '#5e2430', 'colon': '#b98273', 'kidney': '#7a2d24'}
FINE = {'face': 2.2, 'chewing': 1.4, 'teeth': 1.6, 'ears': 2.4, 'skull': 1.9, 'jaw': 1.4, 'hand': 1.5, 'handbones': 1.3, 'wristbones': 1.2, 'cortex': 1.5, 'heart': 1.4, 'coronary': 3, 'eyes': 1.2, 'intercostals': .55, 'diaphragm': .6, 'obliquedeep': .7, 'corset': .6, 'white': .4, 'deepbrain': .6, 'scalp': .5, 'smallgut': 1.6, 'largegut': 1.5, 'liver': 1.5, 'stomach': 1.5}
BUDGET = 1.75e6


def read(names):
    z, out = zipfile.ZipFile(ZIP), []
    for n in names:
        L = z.read(n).decode('utf-8', 'replace').split('\n')
        P = np.array([l[2:].split()[:3] for l in L if l.startswith('v ')], float).reshape(-1, 3)
        F = np.array([[a.split('/')[0] for a in l[2:].split()[:3]] for l in L if l.startswith('f ')], int).reshape(-1, 3) - 1
        out.append((n.split('/')[-1][:-4], P, F))
    return out


def soft(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12), np.linalg.norm(n, axis=1).sum() / 2


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def srgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


# Which way the fibres run in the flat muscles that wrap around the trunk, as if it was rolled out like paper: away from the middle line, up
RUNS = (('external oblique|external intercostal', (.62, .78)), ('internal oblique|internal intercostal|innermost intercostal', (.7, -.71)), ('transversus abdominis', (1, 0)), ('rectus abdominis', (0, 1)))
TRUNK = [0., 125.]                                                                         # where its middle is, front to back, and how wide it is


def fibres(P, name):
    """Straightens a muscle out: how far along it a point sits, and where across it. Also how much of it is tendon there: a muscle gets thin where it turns into tendon."""
    c = P.mean(0)
    w, V = np.linalg.eigh(np.cov((P - c).T))
    s = (P - c) @ V[:, 2]
    q = np.c_[(P - c) @ V[:, 1], (P - c) @ V[:, 0]]
    lo, hi = s.min(), s.max()
    n = 26
    b = np.clip(((s - lo) / (hi - lo + 1e-9) * n).astype(int), 0, n - 1)
    cnt = np.bincount(b, minlength=n) + 1e-6
    mid = np.stack([np.bincount(b, q[:, k], n) / cnt for k in (0, 1)], 1)
    var = np.stack([np.sqrt(np.bincount(b, (q[:, k] - mid[b, k]) ** 2, n) / cnt) for k in (0, 1)], 1)
    at = (np.arange(n) + .5) / n * (hi - lo) + lo
    ok = cnt > 3
    mid = np.stack([np.interp(at, at[ok], mid[ok, k]) for k in (0, 1)], 1)
    var = np.stack([np.interp(at, at[ok], var[ok, k]) for k in (0, 1)], 1)
    for a in (mid, var):
        for _ in range(3):
            a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
    M = np.stack([np.interp(s, at, mid[:, k]) for k in (0, 1)], 1)
    W = np.stack([np.interp(s, at, var[:, k]) for k in (0, 1)], 1)
    big = var.max(0) + 1e-9
    flat = np.sqrt(w[0] / w[1]) < .16 and np.sqrt(w[1] / w[2]) > .3                       # a sheet, not a bundle
    thick = np.sqrt(np.prod(np.interp(s, at, np.sqrt(np.prod(var / big, axis=1)))[:, None], axis=1))
    end = np.abs((s - lo) / (hi - lo + 1e-9) - .5) * 2
    t = (1 - ss(.42, .66, thick)) * ss(.35, .6, end) if not flat else ss(.93, 1., end) * .7
    t = np.maximum(t, .75 * ss(.95, 1., end))
    if name == 'diaphragm':                                                                # its fibres run out from the middle like spokes
        d = P - c
        return np.c_[np.arctan2(d[:, 1], d[:, 0]) * 95, d[:, 2] * .15, np.hypot(d[:, 0], d[:, 1])], t
    for what, (x, y) in RUNS:
        if re.search(what, name):
            d = np.c_[np.abs(P[:, 0]), TRUNK[0] - P[:, 1]]                                  # the right side is the mirror image
            u = np.arctan2(d[:, 0], d[:, 1]) * TRUNK[1]
            return np.c_[u * y - P[:, 2] * x, .5 * np.hypot(*d.T), u * x + P[:, 2] * y], t
    return np.c_[(q - M) / (W + .12 * big) * big * 1.12, s], t                             # real millimetres at the thickest place, closer together where the muscle gets thin


def main():
    names = dict(l.rstrip('\n').split('\t')[:2] for l in open(D / 'parts30.txt', encoding='utf-8'))
    files = [i.filename for i in zipfile.ZipFile(ZIP).infolist() if i.filename.endswith('.obj')]
    with ProcessPoolExecutor(4) as ex:
        R = [(names.get(i, '?'), P, F) for r in ex.map(read, [files[i::24] for i in range(24)]) for i, P, F in r]
    jobs, lost = [], []
    for n, P, F in R:
        if re.search(NO, n) or len(F) < 4:
            continue
        hit = next((p for p in PARTS if re.search(p[1], re.sub(r'\b(left|right) ', '', n))), None)
        if not hit:
            lost.append(n)
            continue
        both = ['left', 'right'] if hit[0] == 'eyes' else [None]                         # both eyes are one shape in the atlas
        for side in both:
            f = F if side is None else F[(P[F].mean(1)[:, 0] > 0) == (side == 'left')]
            u, ix = np.unique(f, return_inverse=True)
            jobs.append([(side + ' ' if side else '') + n, hit, P[u], ix.reshape(-1, 3)])
    print(len(jobs), 'pieces; no place for', sorted(set(lost)))
    area = np.array([soft(j[2], j[3])[1] for j in jobs])
    w = (area + 60) ** .66 * np.array([FINE.get(j[1][0], 1) for j in jobs])
    own = np.array([len(j[3]) for j in jobs])
    lo, hi = 0, 1e4
    for _ in range(50):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if np.minimum(own, np.maximum(60, k * w)).sum() < BUDGET else (lo, k)
    ribs = np.vstack([j[2] for j in jobs if 'external intercostal' in j[0]])
    TRUNK[0] = (ribs[:, 1].min() + ribs[:, 1].max()) / 2
    print('trunk', ribs.min(0).round(), ribs.max(0).round())
    thin = slim([(j[2], j[3]) for j in jobs], np.minimum(own, np.maximum(60, k * w)).astype(int))
    M, r = Model(), np.random.default_rng(4)
    for m in sorted({p[3] for p in PARTS}):
        M.mat(m, '#ffffff', 0., .45)
    for (n, (part, _, layer, mat), P0, F0), (P, F) in zip(jobs, thin):
        N0, _ = soft(P0, F0)
        d, i = cKDTree(P0).query(P, k=8)                                                     # the light still falls as on the fine shape
        N1 = soft(P, F)[0]
        same = np.maximum(0, (N0[i] * N1[:, None]).sum(2)) ** 2                               # but never mix the two sides of a thin sheet
        N = (N0[i] * (same / (d + .15))[:, :, None]).sum(1) + N1 * 1e-3
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        side = 'L' if re.search(r'\bleft\b', n) else 'R' if re.search(r'\bright\b', n) else 'M'
        c = np.tile(srgb(SKIN[mat]), (len(P), 1)) * (1 + r.normal(0, .035)) * (1 + r.normal(0, .006 if mat in ('bone', 'tooth', 'cartilage') else .02, 3))
        a = np.zeros(len(P))
        fib = P.copy()
        if mat in ('muscle', 'tendon', 'scalp'):
            fib, t = fibres(P, n)
            x, y, z = P.T
            if re.search('external oblique', n):
                t = np.maximum(t, (.9 + .03 * np.sin(z / 17)) * (1 - ss(52, 88, np.abs(x) + .05 * np.abs(z - 1000))))       # so thin that the abs shine through
            if re.search('latissimus', n):
                t = np.maximum(t, 1 - ss(18, 105, np.abs(x) + .55 * np.maximum(0, z - 960)))
            if re.search('transverse part of trapezius|descending part of trapezius', n):
                t = np.maximum(t, 1 - ss(8, 42, np.abs(x) + .55 * np.abs(z - 1385)))
            if re.search('iliotibial|calcaneal tendon|linea alba|epicranius|intermediate tendon|ligament|membrane|retinaculum', n):
                t[:] = 1
            if re.search('rectus abdominis', n):                                             # the white bands between the abs
                t = np.maximum(t, .85 * np.max([1 - ss(3, 8, np.abs(z - h - 5 * np.sin(x / 14))) for h in (1003, 1062, 1122)], axis=0))
            if mat != 'muscle':
                t[:] = 1
            a = t
        elif mat == 'eye':                                                                  # where the eye looks: straight ahead
            o = (P.min(0) + P.max(0)) / 2
            fib = P - o
        M.add(f'{part}__{layer}_{side}', mat, np.c_[P[:, 0], P[:, 2], -P[:, 1]], np.c_[N[:, 0], N[:, 2], -N[:, 1]], F, extra={'COLOR_0': np.clip(np.c_[c ** 2.2, a], 0, 1), '_FIBRE': fib if mat in ('muscle', 'tendon', 'scalp') else np.c_[fib[:, 0], fib[:, 2], -fib[:, 1]]})
    out = DOWN / 'teardown-models/human'
    out.mkdir(exist_ok=True)
    M.save(out / 'model.glb')
    print(len(M.parts), 'pieces in the model,', sum(len(f) for _, f in thin), 'triangles', M.box())


if __name__ == '__main__':
    main()
