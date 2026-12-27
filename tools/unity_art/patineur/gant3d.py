"""Gants du joueur : python3 gant3d.py -> sculptes/gantL.pkl et gantR.pkl (15 s). Modèle généré à partir de la planche (modeles/gant.npz, main ouverte), refermé ici sur le manche.
Repère à plat (comme l'image gant-dos) : x vers l'index, y le dos, z vers la manchette, hauteur totale 1. Repère de la main : voir gants.py."""
import functools
from commun import *
from PIL import Image, ImageFilter
ga = ici('gants'); E = .238                                                               # taille du gant : 24 cm du bord de la manchette au bout du majeur
def lit(): d = np.load(f'{ICI}/modeles/gant.npz'); return d['V'].astype(float), d['T'], d['uv'].astype(float)
LONG, GROS = 1.22, 1.22                                                                   # doigts un peu plus longs et plus épais : la photo les montre de biais
GRISE = hexa('4c4e53')
RM = .0165                                                                                # manche et cuir de la paume
ROW = [(-.24, -.207, -.40), (-.13, -.289, -.475), (-.025, -.294, -.50), (.10, -.272, -.465)]      # petit doigt, annulaire, majeur, index : place, couture du milieu, bout
XS = np.linspace(-.40, .40, 65); ZS = np.linspace(-.56, .56, 449); DZ = ZS[1] - ZS[0]
def rot(ax, a): ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
@functools.lru_cache
def tables(n):
    """Pour chaque colonne de la main (x) et chaque hauteur (z) : repère local et place de la ligne neutre."""
    a = ga.axe_m(n); R = np.zeros((len(XS), len(ZS), 3, 3)); C = np.zeros((len(XS), len(ZS), 3)); T = dict(L=.50, R=.42)[n]          # la main s'écarte un peu du manche côté poignet
    H = rot(A_(1, 0, 0), -T); H = H @ rot(A_(0, 1, 0), -.36); ez = A_(0, 0, 1); b = H.T @ a; coude = np.arccos(np.clip(b[2], -1, 1)); ax = np.cross(ez, b); k0 = np.argmin(abs(ZS + .10))
    for i, x in enumerate(XS):
        zm = np.interp(x, [r[0] for r in ROW], [r[1] for r in ROW]); cou = lambda c, l: np.exp(-((ZS - c) / l)**2)
        tour = .30 * sm(ZS, -.02, -.10) + 1.05 * cou(-.105, .035) + 1.20 * cou(zm, .035) + .45 * cou(zm - .10, .05); tour = np.cumsum(tour[::-1])[::-1] * DZ; tour = tour / np.interp(-.45, ZS, tour) * 3.95        # tour complet des doigts autour du manche
        m = sm(ZS, .12, .31)
        for j, z in enumerate(ZS): R[i, j] = rot(A_(1, 0, 0), -tour[j]) @ H if z < .05 else H @ rot(ax, coude * m[j])
        N0 = A_(0, RM / E + .055 * GROS, 0); C[i, k0] = rot(A_(1, 0, 0), -T) @ N0
        for j in range(k0 + 1, len(ZS)): C[i, j] = C[i, j - 1] + (R[i, j, :, 2] + R[i, j - 1, :, 2]) / 2 * DZ
        for j in range(k0 - 1, -1, -1): C[i, j] = C[i, j + 1] - (R[i, j, :, 2] + R[i, j + 1, :, 2]) / 2 * DZ * LONG
    return R, C
def monde(X, Y, z, n):
    """Repère local (x, y, hauteur z le long du gant) -> repère de la main (mètres)."""
    R, C = tables(n); fi = np.clip((X - XS[0]) / (XS[1] - XS[0]), 0, len(XS) - 1.001); fj = np.clip((z - ZS[0]) / DZ, 0, len(ZS) - 1.001); i, j = fi.astype(int), fj.astype(int); u, v = fi - i, fj - j
    li = lambda A: sum(w.reshape((-1,) + (1,) * (A.ndim - 2)) * A[p, q] for p, q, w in ((i, j, (1 - u) * (1 - v)), (i + 1, j, u * (1 - v)), (i, j + 1, (1 - u) * v), (i + 1, j + 1, u * v)))
    r, c = li(R), li(C); return (c + r[:, :, 0] * (X + .022)[:, None] + r[:, :, 1] * Y[:, None]) * E
def plie(V, n):
    """Modèle à plat -> repère de la main."""
    x, y, z = V.T; ep = 1 + (GROS - 1) * sm(z, .16, .02); return monde(x, (y - .03) * ep, z, n)
# --- manchette : cachée de biais sur la photo, refaite d'une pièce d'après la planche (boudin noir évasé, doublure bleue au dos, sangle côté paume). Repère : x côté index, y dos, z vers le coude
def tour_m(q):
    x, y, t = q[..., 0], q[..., 1], q[..., 2]; f = sm(t, -.01, .07); hx, hy = .050 + .013 * f, .041 + .011 * f; k = ((abs(x) / hx)**2.5 + (abs(y) / hy)**2.5 + 1e-9)**(1 / 2.5); return (k - 1) * .046, np.arctan2(x / hx, y / hy), t
def manchette_f(q, fin=True):
    d, an, t = tour_m(q); pa = sm(abs(an), 1.75, 1.95); lo, hi = .004 + .004 * pa + .003 * np.cos(2 * an), .053 - .003 * pa + .003 * np.cos(an); m, h = (lo + hi) / 2, (hi - lo) / 2; ep = .0085 - .0012 * pa
    b = np.stack([abs(t - m) - (h - .0055), abs(d - .0035) - (ep - .0050)], -1); boud = np.linalg.norm(np.maximum(b, 0), axis=-1) + np.minimum(b.max(-1), 0) - .0053 - .0022 * np.clip(1 - ((t - m) / h)**2, 0, 1)
    if fin: boud = boud + joint(abs(an) - 1.85, .035, .0022) - .0005 * bosse(hi - t - .0075, .0007) * (np.sin(an * 85) > -.4) + .0012 * bosse(hi - t - .0075, .0025)
    b = np.stack([abs(t - .040) - .0255, abs(d + .0035) - .0020], -1); doub = np.linalg.norm(np.maximum(b, 0), axis=-1) + np.minimum(b.max(-1), 0) - .0022
    cou = np.maximum(d + .004 + .10 * np.maximum(-t, 0), abs(t + .010) - .030) + fin * (joint((abs(an) - 2.35) * .045, .0012, .0016) + joint(t + .004, .0012, .0012) * (abs(an) > 2.35) - .0004 * bosse((abs(an) - 2.35) * .045 - .0035, .0007) * (np.sin(t * 1800) > -.4))                       # poignet plein : aucun jour entre la main et la manchette
    return np.minimum(np.minimum(boud, doub), cou) + .00022 * bruit3(q, .016, 62), boud, doub, cou, an, hi
def manchette_pose(P, n): a = ga.axe_m(n); e1 = ga.unit(A_(1, 0, 0) - a * a[0]); return ga.POIGNET + P @ np.stack([e1, np.cross(a, e1), a])
def normales(V, T):
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], f)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def detend(V, T, doigts, tours=60):
    """Facettes retournées par le pli des doigts : leurs points glissent vers leurs voisins jusqu'à ce qu'elles se remettent à l'endroit."""
    V = V.copy(); E2 = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); i, j = np.r_[E2[:, 0], E2[:, 1]], np.r_[E2[:, 1], E2[:, 0]]; nb = np.bincount(i, minlength=len(V))[:, None]
    for _ in range(tours):
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); mal = (f * normales(V, T)[T].sum(1)).sum(1) < .3 * np.linalg.norm(f, axis=1)
        if not mal.any(): break
        k = np.unique(T[mal]); k = k[doigts[k]]; m = np.stack([np.bincount(i, V[j, a], len(V)) for a in range(3)], 1) / nb; V[k] += .4 * (m[k] - V[k])
    print('facettes retournées', mal.sum()); return V
# --- pouce et talon de la main : absents de la photo de dos, sculptés d'après les planches (pouce en deux blocs couché le long du manche, bout bleu piqué)
PQ = [A_(-.004, -.006, .062), A_(.046, -.026, .046), A_(.094, -.031, .010)]
def pouce_f(q, fin=True):
    a, b, c = PQ; o1, o2 = A_(.15, -1, .75), A_(.25, -1, .55); d = np.minimum(cap(q, a, b, .0230, .0205), cap(q, b, c, .0190, .0165))
    p1 = ga.cale(q, a, b, o1, .0225, .0125, .0125, .0085, (.000, -.0030)); p2 = ga.cale(q, b, c, o2, .0200, .0115, .0085, .0100, (-.0015, .0130))
    z = np.hypot(np.maximum(abs(p2[1] - .05) - .30, 0) / .62, p2[2]); D1, D2 = p1[0], p2[0]
    if fin: D2 = D2 + joint((z - .74) * .016, .0010, .0011) * (p2[3] > .004) - .0005 * (p2[3] > .004) * bosse((z - .63) * .016, .0006) * (np.sin((p2[1] + p2[2]) * 26) > -.4)
    if fin: D1 = D1 + (p1[3] > .003) * (joint((abs(p1[1]) - .62) * .028, .0008, .0008) * (abs(p1[2]) < .72) + joint((abs(p1[2]) - .72) * .0225, .0008, .0008) * (abs(p1[1]) < .62))
    t = q - A_(-.012, .004, .052); w = np.linalg.norm(t / A_(.046, .024, .028), axis=-1); talon = (w - 1) * .026; D = np.minimum(smin(np.minimum(d, D1), talon, .004), D2)
    return D + .00025 * bruit3(q, .016, 61), np.minimum(D1, d), D2, z, p2, talon
if __name__ == '__main__':
    # allège et cuit ; même image pour les deux mains, la gauche est le miroir
    import pickle, bpy; from mathutils.bvhtree import BVHTree; from skimage.measure import marching_cubes
    V, T, uv = lit(); _, i, k = np.unique(V.round(6), axis=0, return_index=True, return_inverse=True); V, T = V[i], k.ravel()[T]; bon = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, uv = T[bon], uv[bon]
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); vol = (V[T[:, 0]] * c).sum()                               # sens des faces
    if vol < 0: T, uv = T[:, ::-1], uv[:, ::-1]
    brut = BVHTree.FromPolygons(V.tolist(), T.tolist()); V0, T0 = V, T
    def objet(P, F): reset(); o = mesh('a', P, F); bpy.context.view_layer.objects.active = o; o.select_set(True); return o
    def applique(o, type_, **k): m = o.modifiers.new('m', type_); [setattr(m, a, b) for a, b in k.items()]; bpy.ops.object.modifier_apply(modifier='m')
    def allege(P, F, tris, long=None):  # `long` : arêtes plus longues que ça recoupées, là où le gant se plie
        o = objet(P, F); applique(o, 'DECIMATE', ratio=tris / len(F), use_collapse_triangulate=True); q, f = back(o); f = [tuple(t) for t in f]
        for _ in range(2 if long else 0):                                       # chaque triangle est recoupé selon ses arêtes longues : aucune facette plate ou retournée
            mi, q = {}, list(q); lg = lambda i, j: abs(q[i][2] - q[j][2]) > long and not -.03 <= (q[i][2] + q[j][2]) / 2 <= .10; g = []
            def milieu(i, j):
                k = (min(i, j), max(i, j))
                if k not in mi: mi[k] = len(q); q.append((q[i] + q[j]) / 2)
                return mi[k]
            for t in f:
                k = [lg(t[i], t[(i + 1) % 3]) for i in range(3)]; n_ = sum(k)
                if n_ == 0: g.append(t); continue
                i = k.index(True) if n_ == 1 else (k.index(False) + 1) % 3 if n_ == 2 else 0; a, b, c = (t[(i + j) % 3] for j in range(3)); ab = milieu(a, b)
                if n_ == 1: g += [(a, ab, c), (ab, b, c)]; continue
                bc = milieu(b, c)
                if n_ == 2: g += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
                else: ca = milieu(c, a); g += [(ab, b, bc), (bc, c, ca), (ca, a, ab), (ab, bc, ca)]
            f = g
        return np.array(q), np.array(f)
    # peau extérieure seule, fermée : le modèle brut a des parois doubles. L'amorce du pouce, à plat dans le modèle, est coupée : le vrai pouce la remplace
    from scipy.spatial import cKDTree; h_, ep = .0036, .0055; bas = V.min(0) - .02; ax = [np.arange(bas[i], V[:, i].max() + .02, h_) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    D = cKDTree(np.vstack([V, V[T].mean(1)])).query(g.reshape(-1, 3), distance_upper_bound=.03, workers=4)[0].reshape(g.shape[:3]); D = np.minimum(D, .03); L_, _ = nd.label(D > ep); dehors = nd.binary_dilation(L_ == L_[0, 0, 0], iterations=1); D = np.where(dehors, D - ep, -ep)
    D = nd.gaussian_filter(np.maximum(D, np.minimum(g[..., 0] - .186, -.075 - g[..., 2])) , .6); D = np.maximum(D, g[..., 2] - .225); VR, FR, _, _ = marching_cubes(D, 0, spacing=(h_,) * 3); VR = VR + bas
    if (VR[FR[:, 0]] * np.cross(VR[FR[:, 1]] - VR[FR[:, 0]], VR[FR[:, 2]] - VR[FR[:, 0]])).sum() < 0: FR = FR[:, ::-1]
    A, FA = allege(VR, FR, 4600, .045); FA = FA if (A[FA[:, 0]] * np.cross(A[FA[:, 1]] - A[FA[:, 0]], A[FA[:, 2]] - A[FA[:, 0]])).sum() > 0 else FA[:, ::-1]
    def sculpte_(f, lo, hi, p):
        ax = [np.arange(lo[i], hi[i], p) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = parts(lambda q: f(q)[0], g.reshape(-1, 3)).reshape(g.shape[:3]); v, t, _, _ = marching_cubes(D, 0, spacing=(p,) * 3); v = v + lo
        return v, t if (v[t[:, 0]] * np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])).sum() > 0 else t[:, ::-1]
    VP, TP = sculpte_(pouce_f, A_(-.07, -.075, -.045), A_(.130, .045, .105), .0012); VC, TC = sculpte_(manchette_f, A_(-.085, -.075, -.045), A_(.085, .075, .075), .0012)
    A = A - normales(A, FA) * ep * .8
    sens = lambda v, t: t if (v[t[:, 0]] * np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])).sum() > 0 else t[:, ::-1]; PS, FS = allege(VC, TC, 1700); FS = sens(PS, FS); B_, FB = allege(VP, TP, 1300); FB = FB if (B_[FB[:, 0]] * np.cross(B_[FB[:, 1]] - B_[FB[:, 0]], B_[FB[:, 2]] - B_[FB[:, 0]])).sum() > 0 else FB[:, ::-1]; print('allégé', len(FA), len(FB), 'depuis', len(FR), len(TP))
    # dépliage : le corps à plat et le pouce côte à côte (même échelle)
    S = np.vstack([A * E, B_ + A_(.3, 0, 0), PS - A_(.6, 0, 0)]); F = np.vstack([FA, FB + len(A), FS + len(A) + len(B_)]); piece = np.repeat([0, 1, 2], [len(A), len(B_), len(PS)]); reset(); me = bpy.data.meshes.new('b'); me.from_pydata(S.tolist(), [], F.tolist()); o = bpy.data.objects.new('b', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=.004, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.004, rotate=True); bpy.ops.object.mode_set(mode='OBJECT'); me = o.data
    n = len(me.loops); L = np.zeros(n * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', L); L = L.reshape(-1, 2); li = np.zeros(n, int); me.loops.foreach_get('vertex_index', li); NS = normales(S, F)
    key = np.column_stack([li, np.round(L * 1e5).astype(int)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); F = inv.ravel().reshape(-1, 3); idx = li[first]; UV = L[first].astype(float); S, NS = S[idx], NS[idx]; piece = piece[idx]
    # cuisson : chaque point de l'image va chercher la vraie surface, à plat
    e1, e2, d1, d2 = S[F[:, 1]] - S[F[:, 0]], S[F[:, 2]] - S[F[:, 0]], UV[F[:, 1]] - UV[F[:, 0]], UV[F[:, 2]] - UV[F[:, 0]]; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(abs(r) < 1e-12, 1e-12, r); st, sb = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / r[:, None], (e2 * d1[:, :1] - e1 * d2[:, :1]) / r[:, None]; tt, bb = np.zeros_like(S), np.zeros_like(S)
    for k in range(3): np.add.at(tt, F[:, k], st); np.add.at(bb, F[:, k], sb)
    tt -= NS * (NS * tt).sum(1, keepdims=True); tt /= np.linalg.norm(tt, axis=1, keepdims=True) + 1e-12; w = np.where((np.cross(NS, tt) * bb).sum(1) < 0, -1., 1.)
    W = 900; R, M = etale(np.column_stack([UV[:, 0] * W, (1 - UV[:, 1]) * W]), F, np.column_stack([S, NS, tt, w]), W, W); m = M > 0; R = R[m].astype(float); P, Nn, Tt, ww = R[:, :3], R[:, 3:6], R[:, 6:9], np.sign(R[:, 9])
    NH = normales(V, T); H = np.vstack([V * E, VP + A_(.3, 0, 0), VC - A_(.6, 0, 0)]); FH = np.vstack([T, TP + len(V), TC + len(V) + len(VP)]); NHH = np.vstack([NH, normales(VP, TP), normales(VC, TC)]); bvh = BVHTree.FromPolygons(H.tolist(), FH.tolist()); face = np.zeros(len(P), int); Q = np.zeros_like(P)
    for i, (a, b) in enumerate(zip(P, Nn)):
        h = bvh.ray_cast(a + b * .004, -b, .009); h = h if h[0] is not None and abs(h[1].dot(b)) > .2 else bvh.find_nearest(a); Q[i] = h[0]; face[i] = h[2]
    a, b, c = (H[FH[face, k]] for k in range(3)); n0 = np.cross(b - a, c - a); aire = (n0**2).sum(1) + 1e-20; w1 = (np.cross(Q - a, c - a) * n0).sum(1) / aire; w2 = (np.cross(b - a, Q - a) * n0).sum(1) / aire; bc = np.stack([1 - w1 - w2, w1, w2], 1)
    no = sum(NHH[FH[face, k]] * bc[:, k:k + 1] for k in range(3)); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; no *= np.where((no * Nn).sum(1, keepdims=True) < 0, -1, 1)
    main = face < len(T); pou = (face >= len(T)) & (face < len(T) + len(TP)); san = face >= len(T) + len(TP); fl = Q / E; X, Y, Z = fl.T; col = np.zeros((len(P), 3)); gl = np.full(len(P), .20)
    # couleur du corps : celles du modèle, nettoyées ; tissage, piqûres et cuir de la paume ajoutés
    im = np.asarray(Image.open(f'{ICI}/modeles/gant-couleur.png').convert('RGB').filter(ImageFilter.MedianFilter(5)), float) / 255; fo = np.array([brut.find_nearest(x)[2] if m_ else 0 for x, m_ in zip(fl, main)]); pr = np.array([brut.find_nearest(x)[0] if m_ else V0[T0[0, 0]] for x, m_ in zip(fl, main)]); a, b, c = (V0[T0[fo, k]] for k in range(3)); n0 = np.cross(b - a, c - a); aire = (n0**2).sum(1) + 1e-20; w1 = (np.cross(pr - a, c - a) * n0).sum(1) / aire; w2 = (np.cross(b - a, pr - a) * n0).sum(1) / aire; t_ = np.einsum('ij,ijk->ik', np.stack([1 - w1 - w2, w1, w2], 1), uv[fo]); prend = lambda I, x, y: np.stack([nd.map_coordinates(I[..., k], [y, x], order=1, mode='nearest') for k in range(3)], -1)
    base = prend(im, t_[:, 0] * im.shape[1] - .5, (1 - t_[:, 1]) * im.shape[0] - .5); ourlet = .42 - 1.7 * (X - .03)**2; pan = (Z > .23) * (Z < ourlet + .012) * (X > -.205) * (X < np.where(Z > ourlet - .035, .235, .205)) * (Y > -.02)      # panneau de la manchette, sous son ourlet
    lum = base.mean(1); bleu = aa(base[:, 2] - base[:, 0] - .18, .10) * (1 - pan); base = bleu[:, None] * ga.ROYAL * 1.12 + (1 - bleu[:, None]) * ga.TISSU * 1.5; base = base * np.clip(np.where(bleu > .5, lum / .26, lum / .085), .55, 1.1)[:, None]
    dos = (no[:, 1] > .3) * (Y > 0); tiret = np.sin(Z * 2 * np.pi / .017) > -.3; k = np.zeros(len(X))
    for x0 in (-.061, .077): k = np.maximum(k, dos * (Z > -.085) * (Z < .195) * bande(abs(X - x0 - .02 * (Z - .05) * (x0 > 0)), .0045, .0085, .001) * tiret)      # deux rangs de fil sur les liserés bleus
    for e in (.018, .032): k = np.maximum(k, dos * pan * bande(ourlet - Z, e - .0022, e + .0022, .001) * (np.sin(X * 2 * np.pi / .017) > -.3))
    c_ = peins(base, (k * .75, ga.FIL))
    pa = sm(-no[:, 1], .25, .55) * (Y < .004) * (Z < .335) * (X < .150 + .25 * np.maximum(Z, 0)) * (X > -.262); pl = ga.photo(np.interp(X, [-.27, .16], [1046, 838]), np.interp(Z, [-.10, .30], [745, 905])) * .82; ins = (Z > -.10) & (Z < .30); clair = pl.mean(1) > .27; pl = np.where((ins & clair)[:, None], pl, ga.PAUME * .9) * .28; c_ = c_ * (1 - pa[:, None]) + pl * pa[:, None]
    grain = (1 + .10 * np.clip(bruit3(Q, .02, 63), -1.5, 1.5))[:, None]; col[main] = (c_ * grain)[main]; gl = np.where(main, .20 + .14 * bleu + .04 * pa, gl)
    q = Q[pou] - A_(.3, 0, 0); _, d1_, d2_, z, p2, ta = pouce_f(q); bout = (d2_ < d1_ + .001) & (d2_ < .0022) & (p2[3] > .002); cp = np.broadcast_to(ga.TISSU * 1.35, q.shape).copy(); cp = peins(cp, (bout * aa(.74 - z, .05), ga.ROYAL * 1.05)); cp = peins(cp, (bout * np.maximum(bande(z, .60, .655, .02), bande(z, .82, .875, .02)) * (np.sin((p2[1] + p2[2]) * 26) > -.4) * .7, ga.FIL)); cuir_ = (ta < d1_ - .0008) & ~bout; cp = peins(cp, (cuir_ * 1., GRISE)); col[pou] = cp * grain[pou]; gl[pou] = np.where(bout & (z < .74), .34, .20)
    q = Q[san] + A_(.6, 0, 0); _, bo, do_, co, an, hi = manchette_f(q); dos_ = abs(an) < 1.80; cs = np.broadcast_to(ga.TISSU * 1.35, q.shape).copy(); do_ = (do_ < bo) & (do_ < co)
    cs = peins(cs, ((co < bo) * (co < do_) * aa(abs(an) - 2.35, .02), GRISE * .85), ((co < bo) * bande(abs((abs(an) - 2.35) * .045 - .0035), 0, .0007, .0005) * (np.sin(q[:, 2] * 1800) > -.4) * .7, ga.FIL), (do_ * (abs(an) < 1.75) * 1., ga.ROYAL * 1.05), ((bo < co) * ~do_ * bande(abs(hi - q[:, 2] - .0075), 0, .0008, .0006) * (np.sin(an * 85) > -.4) * .8, ga.FIL), (~do_ * bande(an, 1.45, 1.72, .02) * (q[:, 2] > .022) * 1., ga.ROYAL * 1.05)); col[san] = cs * grain[san]; gl[san] = .2      # boudin, piqûre, doublure et languette bleues, sangle
    tr = trame(Q, .0024, 1.); col *= (1 + np.where(main, .16, .42) * tr * (pa < .5))[:, None]
    Bt = np.cross(Nn, Tt) * ww[:, None]; nt = np.stack([(no * Tt).sum(1), (no * Bt).sum(1), np.maximum(.15, (no * Nn).sum(1))], -1); nt /= np.linalg.norm(nt, axis=1, keepdims=True)
    C, Gl, Zz = np.full((W, W, 3), .1), np.full((W, W), .2), np.zeros((W, W, 3)); Zz[..., 2] = 1; C[m] = np.clip(col, 0, 1); Gl[m] = gl; Zz[m] = nt; far = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); C, Gl, Zz = C[tuple(far)], Gl[tuple(far)], Zz[tuple(far)]
    for n in 'LR':
        Mn, on = ga.repere(n); v = np.vstack([detend(plie(A, n), FA, A[:, 2] < -.05), B_, manchette_pose(PS, n)]); N = normales(v, np.vstack([FA, FB + len(A), FS + len(A) + len(B_)]))[idx]; v = v[idx]; f = F if np.linalg.det(Mn) > 0 else F[:, ::-1]
        os.makedirs(f'{OUT}/sculptes', exist_ok=True); pickle.dump((dict(v=v @ Mn.T + on, uv=UV, t=f, n=N @ Mn.T), (C, Gl, Zz * .5 + .5)), open(f'{OUT}/sculptes/gant{n}.pkl', 'wb')); print('gant' + n, len(v), 'points', len(f), 'triangles')
