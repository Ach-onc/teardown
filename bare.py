"""A board's picture is often a photo with everything still on it. Lift a part off and it stays behind, flat. This draws what is really under there: dark board, copper lines, holes and pads."""
import io, re, numpy as np
from PIL import Image, ImageDraw, ImageFilter

def hull(p):
    p = sorted(set(map(tuple, np.round(p, 2)))); L = []; U = []
    turn = lambda o, a, b: (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    for H, q in ((L, p), (U, p[::-1])):
        for v in q:
            while len(H) > 1 and turn(H[-2], H[-1], v) <= 0: H.pop()
            H.append(v)
    return L[:-1]+U[:-1]

def place(A, U):
    """Where a spot on the board is in its picture. A few points along the edges are off, so the worst ones do not get a say."""
    T = np.linalg.lstsq(A, U, rcond=None)[0]
    for _ in range(10): e = np.abs(A@T-U).max(1); k = e <= max(np.percentile(e, 70), 1e-4); T = np.linalg.lstsq(A[k], U[k], rcond=None)[0]
    return T

def lines(d, W, H, k, rng, tint, many):
    """Bundles of copper lines that run side by side and turn at 45 degrees, like the ones a designer draws."""
    D = np.array([[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]])/np.array([1, 2**.5]*4)[:, None]
    for _ in range(int(many*W*H/k**2/60)):
        at = rng.random(2)*[W, H]; a = rng.integers(8); n = rng.integers(3, 11); gap = k*rng.choice([.24, .3, .42]); P = [at]; way = []
        for _ in range(rng.integers(3, 6)): way.append(a); P.append(P[-1]+D[a]*k*rng.uniform(2.5, 14)); a = (a+rng.choice([-1, 1]))%8
        for j in range(n):
            q = []
            for i, p in enumerate(P):                                  # keep the same distance to the line next to it, also around the corners
                u = D[way[max(i-1, 0)]]; v = D[way[min(i, len(way)-1)]]; m = np.array([-(u+v)[1], (u+v)[0]]); m = m/np.linalg.norm(m); q.append(tuple(p+m*(j-n/2)*gap/max(.4, m@np.array([-u[1], u[0]]))))
            d.line(q, fill=tint, width=max(1, round(gap*.42)), joint='curve')
            for e in (q[0], q[-1]): via(d, *e, gap*.42, tint)

def via(d, x, y, r, tint): d.ellipse([x-r, y-r, x+r, y+r], fill=tuple(int(c*1.9+24) for c in tint)); r *= .5; d.ellipse([x-r, y-r, x+r, y+r], fill=(9, 9, 10))

def redraw(glb, out, geo, rules):
    g = glb.g
    for r in rules:
        a = 'xyz'.index(r.get('axis', 'z')); u, v = [i for i in range(3) if i != a]; rng = np.random.default_rng(7); T = None
        for to, by in out.items():
            if not re.search(r['board'], to): continue
            for gi, fs in by.items():
                P, N, uv, F, m = geo[gi]; q = g['materials'][m].get('pbrMetallicRoughness', {}) if m is not None else {}
                if 'baseColorTexture' not in q or 'TEXCOORD_0' not in uv or not re.search(r.get('material', '.'), g['materials'][m].get('name', '')): continue
                f = F[np.concatenate(fs)]; n = np.cross(P[f[:, 1]]-P[f[:, 0]], P[f[:, 2]]-P[f[:, 0]]); f = f[n[:, a]*r.get('side', 1) > .9*np.linalg.norm(n, axis=1)]
                if len(f): i = np.unique(f); T = place(np.c_[P[i][:, [u, v]], np.ones(len(i))], uv['TEXCOORD_0'][i]); src = g['textures'][q['baseColorTexture']['index']]['source']; box = P[i][:, [u, v]]
        if T is None: print('   nothing to draw on for', r['board']); continue
        w = g['images'][src]; b = g['bufferViews'][w['bufferView']]; im = Image.open(io.BytesIO(glb.b[b.get('byteOffset', 0):b.get('byteOffset', 0)+b['byteLength']])).convert('RGB'); z = r.get('scale', 1); im = im.resize((im.width*z, im.height*z), Image.LANCZOS)
        lo, hi = box.min(0), box.max(0); L = (hi-lo).max(); k = max(im.size)*1.25/100; W, H = [int(round(s/L*100*k)) for s in hi-lo]; flat = lambda p: (p[:, [u, v]]-lo)/L*100*k      # k = dots per percent of the board, the same in both directions
        ink = tuple(r.get('color', [24, 25, 27])); tint = tuple(r.get('tint', [40, 42, 46])); pic = Image.new('RGB', (W, H), ink); d = ImageDraw.Draw(pic); mask = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(mask); lines(d, W, H, k, rng, tint, r.get('lines', 1))
        for x in r['under']:
            for to, by in out.items():
                if not re.search(x['of'], to): continue
                for gi, fs in by.items():
                    P, _, _, F, _ = geo[gi]
                    for f in fs:
                        p = flat(P[np.unique(F[f])]); s = np.ptp(p, 0)
                        if s.max() < k*.8 or s.max() < s.min()*x.get('long', 1): continue
                        h = hull(p); grow = x.get('grow', .25)*k
                        if len(h) < 3: continue
                        c = np.mean(h, 0); h = [tuple(c+(np.array(e)-c)*(1+grow/max(1, np.linalg.norm(np.array(e)-c)))) for e in h]; dm.polygon(h, fill=255)
                        if x.get('draw') == 'holes':                   # rows of soldered pins
                            g0 = x.get('step', 1)*k; nx, ny = [max(1, int((e-g0*x.get('edge', .6))//g0)+1) for e in s]; c0 = (p.min(0)+p.max(0))/2
                            d.polygon(h, fill=ink)
                            for i in range(nx):
                                for j in range(ny):
                                    if x.get('hollow') and abs(i-(nx-1)/2) < nx*.17 and abs(j-(ny-1)/2) < ny*.17: continue
                                    X, Y = c0[0]+(i-(nx-1)/2)*g0, c0[1]+(j-(ny-1)/2)*g0; q = g0*x.get('dot', .3); d.ellipse([X-q, Y-q, X+q, Y+q], fill=tuple(x.get('metal', [188, 186, 180]))); q *= .45; d.ellipse([X-q, Y-q, X+q, Y+q], fill=(70, 70, 70))
                        elif x.get('draw') == 'two':                   # two pads, for coils and capacitors
                            lo2, hi2 = p.min(0), p.max(0); i = int(s[1] > s[0]*.98); t = s[i]*.27; d.polygon(h, fill=ink)
                            for e in (0, 1): A2, B2 = lo2+s*.12, hi2-s*.12; (B2 if e == 0 else A2)[i] = (A2[i]+t) if e == 0 else (B2[i]-t); d.rounded_rectangle([*A2, *B2], radius=k*.12, fill=(178, 176, 170))
        mask = mask.filter(ImageFilter.GaussianBlur(k*.06)); X, Y = np.meshgrid((np.arange(im.width)+.5)/im.width, (np.arange(im.height)+.5)/im.height); Q = (np.stack([X, Y], -1)-T[2])@np.linalg.inv(T[:2]); Q = (Q-lo)/L*100*k
        i = np.clip(Q[..., 0].astype(int), 0, W-1); j = np.clip(Q[..., 1].astype(int), 0, H-1); soft = lambda m: np.asarray(m.filter(ImageFilter.BoxBlur(max(.5, k*L/100/np.abs(T[:2]).max()/max(im.size)*.35))) if m.mode == 'RGB' else m).astype(float)
        new = soft(pic)[j, i]; new += rng.normal(0, 2.2, new.shape[:2])[..., None]; e = (soft(mask)[j, i]/255)[..., None]; f = io.BytesIO(); Image.fromarray((np.asarray(im)*(1-e)+new*e).clip(0, 255).astype('u1')).save(f, 'JPEG', quality=93)
        g['bufferViews'].append({'buffer': 0, 'byteLength': len(f.getvalue())}); glb.new[len(g['bufferViews'])-1] = f.getvalue(); g['images'][src] = {'bufferView': len(g['bufferViews'])-1, 'mimeType': 'image/jpeg'}
