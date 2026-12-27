"""Patinoire calculée -> Unity : Resources/Models/arene.bytes, Resources/Art/{reflet.hdr,lignes,givre,coeur,beton,tole}*.png|jpg. Après « arene.py cuire » et « sondes ».
bytes : int32 longueur du JSON, JSON, puis par morceau `nv` sommets de 28 octets (lus tels quels par la carte graphique, voir Rink.cs) : position uint16 x4 (de `lo` à `hi`), normale int8 x4,
lumière uint16 x4 (racine, sur `max`), uv float16 x2, couleur uint8 x3 (sRGB) et rugosité (x100, +128 : métal) ; puis triangles uint32 x3.
Lumière : reçue / pi, 1 = milieu de la glace. `sieges` : x, y, z, angle, lumière rvb. `sondes` : 8 places, 9 coefficients d'Unity x rvb. `glace` : 91 x 40 mesures."""
import os, sys, json, struct, shutil, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import formes as f
from PIL import Image
O = os.environ['SORTIE']; S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../unity/Assets/Resources')
import ast, re; MAT = ast.literal_eval(re.search(r"^MAT = (\{.*?\})\n", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'arene.py')).read(), re.S | re.M).group(1)); MAT['verre'] = ((255, 255, 255), .03, 0, None); MAT['led'] = ((255, 250, 242), .5, 0, None); MAT['annonces'] = ((255, 255, 255), .3, 0, None)
G = np.load(f'{O}/lumiere-glace.npz'); un = G['c'][:20, 40:80].mean(1).mean(0).mean(); print('unité', un)  # milieu de la zone d'attaque
F, places = f.patinoire(); L = np.concatenate([np.load(f'{O}/lumiere-{i}.npz')['c'] for i in range(6)]) / un; at = 0; groupes = {}
def range_(nom, m, P, N, U, C): c, r, me, _ = MAT[m]; q = len(P); groupes.setdefault(nom, []).append((P, N, U, C, np.tile([*c, round(r * 100) + 128 * me], (q, 4, 1)).astype(np.uint8)))
debut = len(F.f['siege']) - len(places); clair = []
def leger(P, N, U, C):  # le même siège en 8 faces au lieu de 54, pour les téléphones
    r = U[:, 0, 0] > U[:, 3, 0]; D = [np.where(r.reshape(-1, *[1] * (X.ndim - 1)), X[:, ::-1], X) for X in (P, N, U, C)]; I, J = (0, 2, 4, 7, 9), (0, 3, 6)
    k = np.array([[a * 6 + c, (b - 1) * 6 + c, (b - 1) * 6 + d - 1, a * 6 + d - 1] for a, b in zip(I, I[1:]) for c, d in zip(J, J[1:])]); return [np.where(r[k[:, 0]].reshape(-1, *[1] * (X.ndim - 1)), Y[:, ::-1], Y) for X in D for Y in [X[k, np.arange(4)]]]
for m, l in F.f.items():
    for i, (P, N, U) in enumerate(l):
        k = len(P); t = MAT[m][3]
        if m == 'siege' and i >= debut:
            C = L[at:at + k]; clair.append(C[N[:, :, 1].mean(1) > .3].mean((0, 1))); range_('sieges', m, P, N, U, C); range_('sieges-legers', m, *leger(P, N, U, C)); at += k; continue
        range_({'verre': 'verre', 'led': 'led'}.get(m) or ('uni' if not t else 'beton' if 'concrete' in t[0] else 'tole'), m, P, N, U / (t[1] if t else 1), L[at:at + k]); at += k
assert at == len(L)
at = 0
for P, N, U in f.annonces().f['annonces']: k = len(P); range_('annonces', 'annonces', P, N, U, G['annonces'][at:at + k] / un); at += k
parts, raw = [], b''; T = np.concatenate([g[0].reshape(-1, 3) for l in groupes.values() for g in l]); lo, hi = T.min(0), T.max(0); haut = 4.
for nom, l in groupes.items():
    P, N, U, C, A = (np.concatenate([g[i] for g in l]).reshape(-1, g_) for i, g_ in ((0, 3), (1, 3), (2, 2), (3, 3), (4, 4))); q = len(P) // 4
    p = np.round((P - lo) / (hi - lo) * 65535).astype(np.uint16); n = np.round(N * 127).astype(np.int8); u = U.astype(np.float16)
    cle = np.concatenate([p.view(np.uint8).reshape(len(p), -1), n.view(np.uint8), u.view(np.uint8).reshape(len(p), -1), A], 1); cle = np.ascontiguousarray(cle).view([('', cle.dtype)] * cle.shape[1]).ravel(); _, i, inv = np.unique(cle, return_index=True, return_inverse=True)
    c = np.stack([np.bincount(inv, C[:, k]) for k in range(3)], 1) / np.bincount(inv)[:, None]; c = np.round(np.sqrt(np.clip(c / haut, 0, 1)) * 65535).astype(np.uint16); v = inv.reshape(-1, 4); t = np.concatenate([v[:, [0, 1, 2]], v[:, [0, 2, 3]]]); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])].astype(np.uint32)
    v = np.concatenate([a.view(np.uint8).reshape(len(i), -1) for a in (np.pad(p[i], ((0, 0), (0, 1))), np.pad(n[i], ((0, 0), (0, 1))), np.pad(c, ((0, 0), (0, 1))), u[i].copy(), A[i].copy())], 1); assert v.shape[1] == 28
    parts.append(dict(name=nom, nv=len(i), nt=len(t), at=len(raw))); raw += v.tobytes() + t.tobytes(); print(nom, len(i), 'sommets', len(t), 'triangles')
exr = lambda nom: np.load(f'{O}/{nom}.npy')
def hdr(nom, a):  # format Radiance, sans compression
    m = a.max(2); e = np.floor(np.log2(np.maximum(m, 1e-9))).astype(int) + 1; k = (256. / 2.**e)[..., None]; d = np.dstack([(a * k).clip(0, 255), (e + 128)[..., None] * (m[..., None] > 1e-9)]).astype(np.uint8); open(nom, 'wb').write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {a.shape[0]} +X {a.shape[1]}\n'.encode() + d.tobytes())
la = (np.arange(32) + .5) / 32 * 2 * np.pi - np.pi; ph = np.pi / 2 - (np.arange(16) + .5) / 16 * np.pi; D = np.stack([np.cos(ph)[:, None] * np.sin(la), np.repeat(np.sin(ph)[:, None], 32, 1), np.cos(ph)[:, None] * np.cos(la)], 2).reshape(-1, 3); W = np.repeat(np.cos(ph), 32) * (np.pi / 16)**2
base = lambda d: np.stack([1 + 0 * d[:, 0], d[:, 1], d[:, 2], d[:, 0], d[:, 0] * d[:, 1], d[:, 1] * d[:, 2], 3 * d[:, 2]**2 - 1, d[:, 0] * d[:, 2], d[:, 0]**2 - d[:, 1]**2], 1)  # SphericalHarmonicsL2 : ce que lit SampleSH
sondes = []
for x in (0, 9):
    for z in (0, 10, 18, 25): e = exr(f'sonde{x}-{z}') / un; s = np.where(e.max(2, keepdims=True) > 6, .15, e).reshape(16, 4, 32, 4, 3).mean((1, 3)).reshape(-1, 3); E = (D @ D.T).clip(0) @ (s * W[:, None]) / np.pi; k = np.linalg.lstsq(base(D), E, rcond=None)[0]; sondes += k.round(4).ravel().tolist(); print('sonde', x, z, 'vers le haut', (base(np.array([[0, 1., 0]])) @ k).round(2)[0], 'côté', (base(np.array([[1., 0, 0]])) @ k).round(2)[0], 'bas', (base(np.array([[0, -1., 0]])) @ k).round(2)[0])  # sans les projecteurs : eux sont de vraies lumières dans le jeu
e = exr('reflet') / un; hdr(f'{S}/Art/reflet.hdr', np.minimum(e, 300)); print('reflet : glace', e[400:].mean((0, 1)), 'plafond', e[:200].mean((0, 1)), 'max', e.max())
j = json.dumps(dict(parts=parts, lo=lo.tolist(), hi=hi.tolist(), max=haut, sieges=np.round(np.concatenate([places[:, :4], clair], 1), 3).ravel().tolist(), sondes=sondes, glace=np.round(G['c'].transpose(1, 0, 2) / un, 4).ravel().tolist()), separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(f'{S}/Models/arene.bytes', 'wb').write(struct.pack('<i', len(j)) + j + raw); print('arene.bytes', (len(raw) + len(j)) // 1024, 'Ko')
for n in ('lignes', 'givre', 'coeur'): shutil.copy(f'{O}/{n}.png', f'{S}/Art/{n}.png')
for n, k in (('beton', 'brushed_concrete_03'), ('tole', 'box_profile_metal_sheet')):  # couleur ramenée à une moyenne de 1/2 (la teinte vient des sommets), rugosité dans l'alpha
    c = np.asarray(Image.open(f'{O}/tex/{k}_c.jpg').convert('L').resize((1024, 1024), 1)) / 255.; r = np.asarray(Image.open(f'{O}/tex/{k}_r.jpg').convert('L').resize((1024, 1024), 1)) / 255.; c = c / c.mean() * .5; Image.fromarray((np.dstack([c, c, c, r]).clip(0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{S}/Art/{n}.png'); Image.open(f'{O}/tex/{k}_n.jpg').resize((1024, 1024), 1).save(f'{S}/Art/{n}-relief.png')
