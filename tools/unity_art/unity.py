"""Joueur et gardien du jeu complet (assets/models, faits par joueur/web.py et gardien/web.py) -> essai Unity :
Resources/Models/{joueur,gardien}.bytes et Resources/Art/{joueur,maillot,gardien}[-relief].png. Relancer après chaque web.py.
bytes : int32 longueur du JSON, JSON {parts: [{name, nv, nt, at, skin}], joints}, puis par pièce : position int16 x3 (1/16000 m), normale int8 x3,
uv uint16 x2, ombre uint8, [os uint8 x4, poids uint8 x4, le plus fort d'abord], triangles uint16 x3. `joints` : dans le repère du jeu complet (+x à gauche). Repère du reste : +x à sa droite, +z devant."""
import io, json, os, struct, subprocess, numpy as np
from PIL import Image, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'); M, S = f'{R}/assets/models', f'{R}/unity/Assets/Resources'; T = 2048
MIR = np.array([-1, 1, 1.])
def entete(d): n = struct.unpack('<i', d[:4])[0]; return json.loads(d[4:4 + n]), 4 + n
def ecris(nom, P, **extra):
    parts, raw = [], b''
    for n, q in P.items():
        assert abs(q['v']).max() < 2 and len(q['v']) < 65536 and q['t'].max() < len(q['v']), n
        parts.append(dict(name=n, nv=len(q['v']), nt=len(q['t']), at=len(raw), skin='w' in q))
        raw += np.round(q['v'] * 16000).astype('<i2').tobytes() + np.round(q['n'] * 127).astype('i1').tobytes() + np.round(np.clip(q['uv'], 0, 1) * 65535).astype('<u2').tobytes() + np.round(np.clip(q['a'], 0, 1) * 255).astype('u1').tobytes()
        if 'w' in q: raw += np.concatenate([q['o'], q['w']], 1).astype('u1').tobytes()
        raw += q['t'].astype('<u2').tobytes()
    j = json.dumps(dict(parts=parts, **extra), separators=(',', ':')).encode(); open(f'{S}/Models/{nom}.bytes', 'wb').write(struct.pack('<i', len(j)) + j + raw); print(f'{nom}.bytes', len(raw) // 1024, 'Ko', {p['name']: p['nt'] for p in parts})
def pieces(d, poids):
    """Pièces d'un fichier à morceaux ; `poids` : nombre d'octets de poids par sommet des pièces souples."""
    h, z = entete(d); P = {}
    for p in h['parts']:
        at, n = z + p['at'], p['nv']
        def lit(t, k, m=n):
            nonlocal at
            a = np.frombuffer(d, t, m * k, at).reshape(m, k); at += a.nbytes
            return a
        q = P[p['name']] = dict(v=lit('<i2', 3) / 16000, n=lit('i1', 3) / 127, uv=lit('<u2', 2) / 65535, a=lit('u1', 1)[:, 0] / 255)
        if p['skin']: w = lit('u1', poids); q['o'] = np.argsort(-w.astype(int), 1, kind='stable')[:, :4]; q['w'] = np.take_along_axis(w, q['o'], 1); q['o'] = q['o'] * (q['w'] > 0)
        q['t'] = lit('<u2', 3, p['nt'])
    return P, h
def img(f, mode='RGB', t=None): i = Image.open(f'{M}/{f}').convert(mode); return np.asarray(i.resize((t, t), Image.LANCZOS) if t else i) / 255.
def sauve(C, nom): Image.fromarray((np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{S}/Art/{nom}.png', optimize=True); print(nom, os.path.getsize(f'{S}/Art/{nom}.png') // 1024, 'Ko')
def relief(f, k, sens=1):  # force du relief (normalScale du jeu complet), calculée ici une fois pour toutes
    N = img(f) * 2 - 1; N[..., 0] *= k; N[..., 1] *= k * sens; return N / np.linalg.norm(N, axis=2, keepdims=True) / 2 + .5

# ---------- joueur : une seule peau ----------
d = open(f'{M}/player.bin', 'rb').read(); h, z = entete(d)
def lit(k, t, n): at, c = h['parts'][k]; return np.frombuffer(d, t, c, z + at).reshape(-1, n)
uv0 = lit('uv', '<f4', 2)
corps = dict(v=lit('position', '<f4', 3) * MIR, n=lit('normal', 'i1', 4)[:, :3] / 127 * MIR, uv=np.stack([uv0[:, 0], 1 - uv0[:, 1]], 1), a=(lit('color', 'u1', 4)[:, 0] / 255 - .35) / .65,
             o=lit('skinIndex', 'u1', 4), w=lit('skinWeight', 'u1', 4), t=lit('index', '<u2', 3)[:, ::-1])
# ce que le gardien porte aussi (WORN dans src/goalie.js) : maillot, culotte, cou, botte, support, lame
place = np.full(len(uv0), -1); u, v = uv0.T * T
for k, (x, y, w, l) in reversed(list(enumerate([(0, 0, 1024, 1024), (0, 1024, 704, 704), (1664, 944, 256, 256), (1024, 640, 640, 640), (704, 1024, 320, 256), (1920, 944, 128, 128)]))): place[(u >= x) & (u <= x + w) & (v >= y) & (v <= y + l)] = k
t = corps['t']; t = t[(place[t] >= 0).all(1) & (place[t] == place[t[:, :1]]).all(1)]; vus, t = np.unique(t, return_inverse=True)
habits = {k: a[vus] for k, a in corps.items() if k != 't'}; habits['t'] = t.reshape(-1, 3)

# crosse : celle de l'ancien joueur Unity, redressée pour la prise du jeu complet (STICK_HANDS, STICK_U et lie dans src/world.js)
vieux = lambda f: subprocess.check_output(['git', '-C', R, 'show', f'3e09cc5:unity/Assets/Resources/{f}'])
crosse = pieces(vieux('Models/joueur.bytes'), 6)[0]['crosse']; U0 = np.array([.722, 0, .692]) / np.hypot(.722, .692); U1 = np.array([.6, 0, .8]); cote = lambda q: np.array([q[2], 0, -q[0]])
r, w, y = crosse['v'] @ U0, crosse['v'] @ cote(U0), crosse['v'][:, 1]
s = np.clip((-y - .80) / .06, 0, 1); r = r - .1155 * np.minimum(-y, .80) / .80; r = .6215 + (r - .6215) * (1 + .071 * s * (r > .6215)); y = y * .9 / .92  # manche dans l'axe des mains (HAND_LOW), palette jusqu'à 90 cm devant la main du haut
crosse['v'] = r[:, None] * U1 + w[:, None] * cote(U1) + y[:, None] * [0, 1, 0]; n = crosse['n']; crosse['n'] = (n @ U0)[:, None] * U1 + (n @ cote(U0))[:, None] * cote(U1) + n[:, 1:2] * [0, 1, 0]
X, Y, L = 1300, 1310, 640; crosse['uv'] = np.stack([(X + crosse['uv'][:, 0] * T) / T, (T - Y - L + crosse['uv'][:, 1] * T) / T], 1)  # coin libre de l'image
ecris('joueur', dict(corps=corps, habits=habits, crosse=crosse), joints=h['joints'])

# ---------- plis du tissu, simulés sous Blender (joueur/plis.py) : pente, bosses, et zone couverte ----------
PLIS = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'joueur/plis.png')).convert('RGBA').resize((T, T), Image.BICUBIC)) / 255.; tissu = (PLIS[..., 3] > .98)
def deplie(C):
    """Enlève les ombres peintes dans le tissu (chaque teinte retrouve presque sa clarté d'origine), puis assombrit le creux des vrais plis."""
    C = C.copy(); L = C.max(2); vif = (L - C.min(2)) / (L + 1e-6) > .4; haut = np.arange(T)[:, None] < 1024
    for m in (vif & haut, vif & ~haut, ~vif & (L > .6), ~vif & (L < .3)): m = m & tissu; f = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))) / 255.; k = (f * 2 - 1).clip(0, 1)[..., None] * .85; C = C * (1 - k) + np.median(C[m], 0) * k  # teinte vive du maillot, de la culotte ; blanc ; noir
    return C * np.where(tissu, .80 + .40 * PLIS[..., 2], 1).clip(0, 1.08)[..., None]

def peau(C, x0, y0, x1, y1):
    """Visage moins « poupée » : fard et lèvres atténués, teint irrégulier, creux des yeux, du nez et du menton (la boîte est celle du visage dans l'image)."""
    q = C[y0:y1, x0:x1, :3]; h, w = q.shape[:2]; r = np.random.default_rng(4); v, u = np.mgrid[0:h, 0:w]; u, v = (u + .5) / w, (v + .5) / h; L = q.mean(2, keepdims=True); base = np.median(q, (0, 1)); clair = (L > .45)
    b = sum(k * np.asarray(Image.fromarray(r.normal(size=(n, n)).astype(np.float32)).resize((w, h), Image.BICUBIC)) for n, k in ((6, .5), (24, .35), (96, .5), (h // 2, .4)))[..., None]
    g = lambda a, c, l, k: np.exp(-((u - a) / l)**2 - ((v - c) / k)**2)[..., None]; creux = .20 * (g(.33, .37, .13, .05) + g(.67, .37, .13, .05)) + .16 * (g(.43, .55, .03, .05) + g(.57, .55, .03, .05)) + .16 * g(.5, .60, .09, .015) + .16 * g(.5, .76, .1, .025) + .25 * np.clip((v - .88) / .12, 0, 1)[..., None]
    q = np.where(clair, base * (L / base.mean()) + (q - base * (L / base.mean())) * .55, q); C[y0:y1, x0:x1, :3] = (q * [.93, .87, .84] * (1 + .035 * b * [.6, 1, 1.1]) * (1 - creux * [.7, 1, 1.05])).clip(0, 1); return C

# ---------- images du joueur : brillance dans l'alpha, numéros et logo peints sur le tissu ----------
def points(q, x1, y1):
    """Position et normale du modèle en chaque point de l'image, dans le coin (0, 0)-(x1, y1)."""
    P, N, n = np.zeros((y1, x1, 3)), np.zeros((y1, x1, 3)), np.zeros((y1, x1), int); e = q['uv'] * T; e[:, 1] = T - e[:, 1]
    for f in q['t'][(e[q['t']] <= [x1, y1]).all((1, 2))]:
        a, b, c = e[f]; k = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(k) < 1e-6: continue
        lo, hi = np.floor(e[f].min(0)).astype(int), np.minimum(np.ceil(e[f].max(0)).astype(int) + 1, [x1, y1]); gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        s_ = ((gx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (gy - a[1])) / k; t_ = ((b[0] - a[0]) * (gy - a[1]) - (gx - a[0]) * (b[1] - a[1])) / k; g = np.stack([1 - s_ - t_, s_, t_], -1); m = (g > -.12).all(-1)  # déborde un peu : pas de liseré aux coutures
        j, i = np.nonzero(m); j, i = j + lo[1], i + lo[0]; P[j, i], N[j, i] = g[m] @ q['v'][f], g[m] @ q['n'][f]; n[j, i] += (g[m] > .02).all(-1)
    print('image du maillot : points partagés', round((n > 1).mean() * 100, 2), '%'); return P, N
P, N = points(corps, 1024, 1024); chiffres, logo = Image.open(f'{M}/chiffres.webp').convert('RGBA'), Image.open(f'{S}/logo.png').convert('RGBA')
D = lit('no_position', '<f4', 3) * MIR; Du = lit('no_uv', '<f4', 2)
def dessin(num, blason):
    """Dos, manche gauche, manche droite, logo : (points du modèle couverts, image, axe horizontal, sens)."""
    n = Image.new('RGBA', (256, 256)); w = 256 // max(2, len(num))
    for i, c in enumerate(num): n.paste(chiffres.crop((int(c) * 64, 0, int(c) * 64 + 64, 128)).resize((w, 256), Image.LANCZOS), (int(128 + (i - len(num) / 2) * w), 0))
    dos, man, dev = D[:, 2] < -.1, abs(D[:, 0]) > .15, D[:, 2] > .05; assert dos.sum() + dev.sum() == 126
    return [(dos, n, 0), (man & ~dos & ~dev & (D[:, 0] < 0), n, 2), (man & ~dos & ~dev & (D[:, 0] > 0), n, 2)] + ([(dev, logo, 0)] if blason else [])
def peint(C, num, blason):
    for q, im, axe in dessin(num, blason):
        E, e = D[q], Du[q]; de = E - E.mean(0); haut = E[:, 1].max(), E[:, 1].min(); g, dr = E[e[:, 0] == e[:, 0].min(), axe].mean(), E[e[:, 0] == e[:, 0].max(), axe].mean(); dehors = np.sign(E.mean(0)[2 - axe])
        a, b = (P[..., axe] - g) / (dr - g), (P[..., 1] - haut[0]) / (haut[1] - haut[0]); m = (a > 0) & (a < 1) & (b > 0) & (b < 1) & (N[..., 2 - axe] * dehors > .25)
        A = np.asarray(im.resize((256, 256), Image.LANCZOS)) / 255.; A = np.pad(A, ((0, 1), (0, 1), (0, 0)), 'edge'); x, y_ = a[m] * 255, b[m] * 255; i, j = x.astype(int), y_.astype(int); fx, fy = (x - i)[:, None], (y_ - j)[:, None]
        k = (A[j, i] * (1 - fx) + A[j, i + 1] * fx) * (1 - fy) + (A[j + 1, i] * (1 - fx) + A[j + 1, i + 1] * fx) * fy; assert m.sum() > 2000, m.sum()
        C[:1024, :1024][m] = C[:1024, :1024][m] * (1 - k[:, 3:]) + k[:, :3] * k[:, 3:]
    return C
brille = 1 - img('player-mat.webp', t=T)[..., 1]; vieille = np.asarray(Image.open(io.BytesIO(vieux('Art/joueur.png'))).convert('RGBA')) / 255.
C = peau(np.dstack([peint(deplie(img('player-blue.webp')), '17', True), brille]), 962, 1302, 1214, 1556); C[Y:Y + L, X:X + L] = vieille[-L:, :L]; sauve(C, 'joueur')
sauve(np.dstack([peint(deplie(img('player-red.webp')), '30', False), brille]), 'maillot')
Z = relief('player-relief.webp', 1.6, -1); Z[Y // 2:(Y + L) // 2, X // 2:(X + L) // 2] = np.asarray(Image.open(io.BytesIO(vieux('Art/joueur-relief.png'))).convert('RGB'))[-L // 2:, :L // 2] / 255.
t = Z.shape[0]; p = np.asarray(Image.fromarray((PLIS * 255).astype(np.uint8), 'RGBA').resize((t, t), Image.LANCZOS)) / 255.; m = p[..., 3:] * 1.25; V = Z * 2 - 1; V[..., :2] = V[..., :2] * (1 - .6 * p[..., 3:]) + (p[..., :2] * 2 - 1) * m
V[..., 2] = np.maximum(V[..., 2], .35); sauve(V / np.linalg.norm(V, axis=2, keepdims=True) / 2 + .5, 'joueur-relief')

# ---------- gardien ----------
P_, h = pieces(open(f'{M}/gardien.bin', 'rb').read(), 6); ecris('gardien', P_, binds=sum(h['binds'], []))  # binds : attaches de la crosse (manche, palette), 2 x 16 nombres
sauve(peau(np.dstack([img('gardien-red.webp'), 1 - img('gardien-mat.webp', t=T)[..., 1]]), 1656, 1130, 2040, 1650), 'gardien'); sauve(relief('gardien-relief.webp', 1.4), 'gardien-relief')
