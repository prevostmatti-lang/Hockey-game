"""Tenue du joueur reprise des planches Canva (planches/*.png) : volumes calés sur les silhouettes mesurées, couleur et plis projetés depuis les vues de
face, de profil et de dos. Remplace dans S les pièces de pieces.py qui ne ressemblaient pas aux planches. Repère Unity, joueur debout (pose.tour)."""
import os, numpy as np
from PIL import Image
from pieces import S, sm, smin, smax, trame, bruit3, creux, peins, OUT
from pose import tour, A, norm
from scipy import ndimage as nd
ICI = os.path.dirname(os.path.abspath(__file__)); E = 520.; SOL_ = 1034; CF, CP, CD = 340, 938, 1575  # points par mètre, ligne de glace, milieu de chaque vue
def ouvre(n): return np.asarray(Image.open(f'{ICI}/planches/{n}.png')).astype(np.float32) / 255
def classes(im):
    """Matière de chaque point : 1 bleu ou marine, 2 blanc, 3 noir, 0 bord ou fond."""
    fond = np.median(im[:, 700:800], axis=1)[:, None]; m = nd.binary_opening(nd.binary_closing(abs(im - fond).max(-1) > .075, iterations=2), iterations=2); m[1000:] = False; r, v, b = nd.gaussian_filter(im, (.8, .8, 0)).transpose(2, 0, 1)
    k = np.where(np.minimum(r, v) > .60, 2, np.where(b > r * 1.35 + .02, 1, 3)); out = np.zeros(m.shape, np.int8); m = nd.binary_erosion(m, iterations=4)
    for c in (1, 2, 3): out[nd.binary_erosion(k == c, iterations=2) & m] = c
    return out
def ombres(im, large=15):
    """Plis et ombres du tissu, sans les motifs : écart de lumière à l'intérieur d'une même matière, les bords comblés par les voisins."""
    L, K = im.mean(-1), classes(im)
    for x0, y0, x1, y1 in ((1500, 250, 1656, 406), (886, 254, 958, 318), (140, 258, 190, 318), (488, 258, 532, 318), (1382, 258, 1420, 318), (1730, 258, 1772, 318)):  # les numéros ne sont pas des plis
        k = K[y0:y1, x0:x1]; k[nd.binary_dilation(im[y0:y1, x0:x1, 2] < im[y0:y1, x0:x1, 0] * 1.6, iterations=4)] = 0
    num, den = np.zeros_like(L), np.zeros_like(L)
    for c in (1, 2, 3):
        w = (K == c).astype(np.float32); moy = nd.gaussian_filter(L * w, large) / (nd.gaussian_filter(w, large) + 1e-4); num += np.where(w > 0, (L / np.maximum(moy, .04) - 1) * (.6 if c == 2 else 1), 0); den += w
    lisse = lambda s: nd.gaussian_filter(num, s) / (nd.gaussian_filter(den, s) + 1e-3); h = np.where(den > 0, .5 * num + .5 * lisse(1.2), lisse(6)); return np.where(h > 0, .40, .26) * np.tanh(h / np.where(h > 0, .40, .26))  # les creux ne deviennent jamais des taches noires
TOUR = ouvre('tour'); PLIS = nd.gaussian_filter(ombres(TOUR), .7).astype(np.float32)
def plis(px, py): return nd.map_coordinates(PLIS, [py, px], order=1, mode='nearest')
ry = lambda y: SOL_ - E * y  # ligne de l'image
def table(T, *k):  # colonnes en points d'image, première = ligne ; renvoie des mètres interpolés selon y
    T = np.array(T, float); return lambda y: [np.interp(ry(y), T[:, 0], T[:, i]) / E for i in range(1, T.shape[1])]
def tube(X, T, s=1, p=2.3):  # tranches horizontales ovales : (milieu x, milieu z, demi-largeur, demi-profondeur)
    cx, cz, rx, rz = T(X[..., 1]); q, r = X[..., 0] * s - cx, X[..., 2] - cz; return (((abs(q) / rx)**p + (abs(r) / rz)**p + 1e-9)**(1 / p) - 1) * np.minimum(rx, rz), q / rx, r / rz
TRONC = table([(172, 0, -18, 44, 38), (178, 0, -18, 58, 42), (186, 0, -18, 82, 45), (196, 0, -17, 106, 52), (210, 0, -16, 128, 62), (230, 0, -12, 138, 72), (250, 0, -8, 134, 80), (275, 0, -4, 122, 85), (300, 0, -2, 112, 87), (340, 0, 0, 107, 90), (370, 0, 0, 108, 91), (430, 0, 0, 116, 94), (480, 0, 0, 123, 95), (530, 0, 0, 128, 95), (560, 0, 0, 130, 95)])
MANCHE = table([(205, 112, -17, 24, 30), (225, 120, -18, 36, 42), (250, 126, -19, 41, 46), (290, 138, -24, 46, 47), (330, 154, -29, 49, 47), (370, 171.5, -31, 50.5, 47), (405, 187, -28, 50, 46), (425, 195, -24, 47, 44), (445, 203, -17, 40, 39), (460, 209, -11, 32, 33), (480, 216, -4, 27, 29)])
JAMBE = table([(480, 50, 0, 58, 68), (516, 57, 0, 61, 72), (532, 62, 0, 65, 73), (552, 66, 0, 67, 73), (570, 69, 0, 68.5, 73), (610, 77, -1, 65, 69), (650, 84, -3, 62.5, 66), (690, 86.5, -4, 61, 63)])
BAS_ = table([(640, 82, -2, 47, 52), (690, 86.5, -4, 48.5, 55), (715, 90, -11, 47.5, 50), (735, 93, -18, 45, 47), (750, 98, -23, 42, 46), (790, 101, -28, 42.5, 47), (830, 107, -31, 39.5, 43.5), (850, 109, -32, 36, 41), (870, 110.5, -34, 33, 38), (890, 112, -36, 29, 30), (925, 115, -38, 26, 26)])
cotes = lambda X: np.where(X[..., 0] < 0, -1., 1.)
def poids(d, k=3.):  # part de chaque vue selon la direction (vers l'extérieur, vers l'avant)
    l = np.hypot(*d) + 1e-9; o, f = d[0] / l, d[1] / l; w = np.stack([np.maximum(f, 0)**k, np.maximum(-f, 0)**k, np.maximum(o, 0)**k], -1); return w
def vues(X, d, x, cote=True, ligne=lambda py: py, zc=0):
    """Plis mélangés face / dos / profil. x : place en largeur, un peu rentrée pour ne pas prendre le bord ; zc : milieu de la pièce, l'autre côté est pris en miroir."""
    s = cotes(X); py = ry(X[..., 1]); w = poids(d) * [1, 1, cote] + [1e-6, 1e-6, 0]; w = w / w.sum(-1, keepdims=True); x = x * E; z = X[..., 2] * E
    return w[..., 0] * plis(CF + x, py) + w[..., 1] * plis(CD + x, py) + (w[..., 2] * plis(np.where(s > 0, CP + z, CP + 2 * zc * E - z), ligne(py)) if cote else 0)
tissu = lambda c, S_, k=.75: c * np.clip(1 + k * S_, .55, 1.5)[..., None]
BLEU_, NOIR_, BLANC_, MARINE_ = (np.array(c) / 255 for c in ((13, 42, 116), (32, 32, 31), (226, 226, 229), (33, 46, 74)))
entre = lambda v, a, b, e=.8: np.clip((v - a) / e + .5, 0, 1) * np.clip((b - v) / e + .5, 0, 1)
def numero(t, haut=300, plein=7, bord=9):  # chiffres carrés de maillot, blancs à liseré noir ; renvoie (blanc, liseré)
    from PIL import ImageFont, ImageDraw, ImageFilter
    t = t.replace('0', 'O'); f = ImageFont.truetype(f'{ICI}/Graduate-Regular.ttf', haut); o = []  # le zéro de cette police est barré
    for e in (plein, plein + bord): I = Image.new('L', (haut * 2, haut * 2)); ImageDraw.Draw(I).text((haut, haut), t, 255, font=f, anchor='mm'); o.append(np.asarray(I.filter(ImageFilter.MaxFilter(2 * e + 1)), np.float32) / 255)  # épaissis au carré : les coins restent vifs
    y, x = np.where(o[1] > .5); return [a[y.min() - 2:y.max() + 3, x.min() - 2:x.max() + 3] for a in o]
def pose_numero(c, N_, u, v, ou):  # u, v dans 0…1 sur la boîte du numéro
    k = (u > 0) & (u < 1) & (v > 0) & (v < 1) & ou; h, l = N_[0].shape; q = [v[k] * (h - 1), u[k] * (l - 1)]; c = c.copy()
    for a, col in ((N_[1], NOIR_), (N_[0], BLANC_)): m = nd.map_coordinates(a, q, order=1)[:, None]; c[k] = c[k] * (1 - m) + col * m
    return c
def ourlet(X):  # bas du maillot (ligne d'image) : arrondi, plus long derrière
    x = np.minimum(1, abs(X[..., 0]) * E / 128); av = sm(X[..., 2], -.10, .10); return av * (528 - 9 * x**2) + (1 - av) * (549 - 24 * x**2)

# ---------- maillot ----------
def pres_manche(X):
    s = cotes(X); a, qa, ra = tube(X, MANCHE, s); t, qt, rt = tube(X, TRONC); return a, qa, ra, t, qt, rt
def plein(X): a, _, _, t, _, _ = pres_manche(X); a = np.maximum(a, ry(X[..., 1]) / E - 474 / E); a = np.maximum(a, 205 / E - ry(X[..., 1]) / E); return smin(t, a, .016)
def maillot_f(X, fin):
    d = plein(X); y = X[..., 1]; py = ry(y); d = smax(d, (174 + 14 * sm(X[..., 2], -.03, .05) - py) / E, .004); vide = np.maximum(d + .011, np.minimum(np.maximum((495 - py) / E, abs(X[..., 0]) - .30), np.minimum((py - 200) / E, 9)))
    k = (py - ourlet(X)) / E * (abs(X[..., 0]) * E < 150) - 1 * (abs(X[..., 0]) * E >= 150); d = smax(d, k, .005)
    creuse = np.minimum(np.maximum(d + .011, (480 - py) / E), np.minimum(np.maximum(d + .011, np.maximum((440 - py) / E, .3 - abs(X[..., 0]))), np.maximum(np.hypot(X[..., 0] / .078, (X[..., 2] + .034 - .02) / .066) * .07 - .07, (py - 215) / E))); d = smax(d, -creuse, .004)  # ouvert en bas, aux poignets et au col
    if fin:
        a, qa, ra, t, qt, rt = pres_manche(X); d = d - .013 * plis_maillot(X, a, qa, ra, t, qt, rt) + trame(X, .0030, .00016) + creux(t - a, .0022, .0016) * (abs(X[..., 0]) > .16) + creux((py - ourlet(X) + 9) / E, .0012, .0012) * (abs(X[..., 0]) * E < 140)
    return d
def plis_maillot(X, a, qa, ra, t, qt, rt):
    s = cotes(X); cx, cz, rx, _ = MANCHE(X[..., 1]); tx = TRONC(X[..., 1])[2]; f = sm(t - a, -.006, .006); return f * vues(X, (qa, ra), s * (cx + np.clip(qa, -.86, .86) * rx), True, zc=cz) + (1 - f) * vues(X, (qt * s, rt), np.clip(qt, -.90, .90) * tx, False) * (1 - .85 * sm(abs(qt), .62, .88))  # sous le bras, l'ombre de la planche n'est pas un pli
EMP_F, EMP_D = ([12, 21, 37, 97, 119, 144, 158], [207, 224, 216, 221, 232, 247, 245]), ([0, 75, 91, 107, 122, 132, 144, 158], [204, 204, 210, 220, 230, 240, 247, 245])  # bas de l'empiècement noir, devant et derrière
def maillot_c(X, n, cr, num='17'):
    a, qa, ra, t, qt, rt = pres_manche(X); y = X[:, 1]; py = ry(y); s = cotes(X); ax = abs(X[:, 0]) * E; av = sm(X[:, 2], -.06, -.01); man = sm(t - a, -.002, .002)
    d_axe = ax * .395 + py * .919; bm = np.maximum(entre(d_axe, 411.5, 437.5), entre(d_axe, 445.5, 472)) * man; bt = entre(py + 6 * (1 - av), 476.5, 500.5) * (1 - man) * (ax < 142)
    h = av * np.interp(ax, *EMP_F) + (1 - av) * np.interp(ax, *EMP_D); emp = np.clip((h - py) / .8 + .5, 0, 1) * np.where(ax < 12, 1 - av, 1); col = (np.hypot(X[:, 0] / .078, (X[:, 2] + .014) / .066) - 1) * .07 * E
    anneau = np.clip((13 - col) / .8 + .5, 0, 1) * (py < 206) * (ax < 80); bord = np.clip((3.2 - col) / .8 + .5, 0, 1) * (py < 214) * (ax < 80)
    c = peins(BLEU_, (bm, BLANC_), (bt, BLANC_), (emp, NOIR_), (anneau, BLEU_), (bord, NOIR_)); N_ = num and numero(num)
    if num: c = pose_numero(c, N_, X[:, 0] * E / 141 + .5 - .02, (py - 259) / 139, (X[:, 2] < 0) & (man < .5))
    if num: c = pose_numero(c, N_, s * (X[:, 2] * E + 16) / 54 + .5, (py - 261) / 50, (qa > .15) & (man > .5))
    dedans = np.maximum(((X[:, [0, 2]] * n[:, [0, 2]]).sum(1) < -.02) * (py > 480) * (abs(X[:, 0]) < .30), (n[:, 1] < -.7) * 1.); return tissu(c, plis_maillot(X, a, qa, ra, t, qt, rt), .85 - .5 * np.maximum(np.maximum(emp, bm), bt)) * (1 - .6 * dedans)[:, None], .14
def maillot_poids(V):  # os : pelvis chest upL foreL upR foreR
    a, _, _, t, _, _ = pres_manche(V); B = tour(); w = np.zeros((len(V), 6)); s = V[:, 0] > 0
    for i, n in enumerate('LR'):
        S_, E_ = B['up' + n][1], B['fore' + n][1]; W_ = B['palm' + n][1]; u = (E_ - S_) / np.linalg.norm(E_ - S_); br = sm((V - S_) @ u, -.05, .09) * sm(t - a, -.035, .030) * (s if n == 'R' else ~s); bi = norm(norm(E_ - S_) + norm(W_ - E_)); fo = sm((V - E_) @ bi, -.10, .10)
        w[:, 2 + 2 * i], w[:, 3 + 2 * i] = br * (1 - fo), br * fo
    r = 1 - w.sum(1); c = sm(V[:, 1], .98, 1.24); w[:, 0], w[:, 1] = r * (1 - c), r * c; return w

# ---------- culotte ----------
def culotte_f(X, fin):
    s = cotes(X); j, q, r = tube(X, JAMBE, s, 2.7); y = X[..., 1]; py = ry(y); t = tube(X, table([(440, 0, 0, 108, 78), (516, 0, 0, 116, 82), (535, 0, 0, 125, 82), (560, 0, 0, 128, 80), (600, 0, 0, 126, 74)]))[0]; t = smax(t, (py - 588) / E, .02); j = smax(j, .002 - X[..., 0] * s, .006); d = smin(t, j, .02)
    d = smax(smax(d, (py - 688) / E, .006), (470 - py) / E, .01); d = smax(d, -np.maximum(j + .014, (640 - py) / E), .004)
    if fin:
        th = np.arctan2(r, q); d = d - .010 * plis_culotte(X, q, r) + creux((py - 676) / E, .0012, .0014) + creux(abs(th - .07) * .13 - .034, .0014, .0014) + creux((py - 566 - 62 * np.clip(np.cos(th), 0, 1)**1.5) / E, .0015, .0016) * (r > 0) + trame(X, .0026, .00008)
    return d
def plis_culotte(X, q, r):
    cx, _, rx, _ = JAMBE(X[..., 1]); Y = np.minimum(X[..., 1], (SOL_ - np.where(X[..., 2] > 0, 545, 566)) / E); Y = np.stack([X[..., 0], Y, X[..., 2]], -1); return vues(Y, (q, r), cotes(X) * np.clip(abs(X[..., 0]), 0, cx + .88 * rx), True, lambda p: np.maximum(p, 600), 0)
def culotte_c(X, n, cr):
    py = ry(X[:, 1]); ax = abs(X[:, 0]) * E; _, q, r = tube(X, JAMBE, cotes(X), 2.7); av = X[:, 2] > 0; th = np.arctan2(r, q); cote = np.clip((.034 - abs(th - .07) * .13) * E / .8 + .5, 0, 1) * (py > 520)
    fourche = np.where(av, np.interp(py, [530, 548, 575, 592, 620, 690], [50, 38, 24, 17, 15, 17]), np.interp(py, [545, 560, 585, 606, 640, 690], [40, 34, 26, 20, 17, 17])); f = np.clip((fourche - ax) / .8 + .5, 0, 1)
    c = peins(MARINE_, (np.maximum(cote, f), NOIR_ * .9), ((py < 485) * 1., NOIR_)); return tissu(c, plis_culotte(X, q, r), .9), .34 - .16 * np.maximum(cote, f)
def culotte_poids(V):
    B = tour(); w = np.zeros((len(V), 3)); lr = sm(V[:, 0], -.03, .03)
    for i, n in enumerate('LR'): a, b = B['thigh' + n][1], B['shin' + n][1]; w[:, 1 + i] = sm((V - a) @ norm(b - a), -.02, .14) * (lr if n == 'R' else 1 - lr)
    w[:, 0] = 1 - w[:, 1:].sum(1); return w

# ---------- bas (jambe droite, repère de l'os du tibia) ----------
RS, TS = tour()['shinR']
RUBAN = lambda Y, py: entre(py + 6 * np.clip(Y[..., 2] * E / 50, -1, 1) * -1, 738, 752, 1.5)
def plis_bas(Y, q, r): cx, _, rx, _ = BAS_(Y[..., 1]); y = (SOL_ - np.clip(ry(Y[..., 1]), 697, np.where(Y[..., 2] > -.06, 874, 846))) / E; return vues(np.stack([Y[..., 0], y, Y[..., 2]], -1), (q, r), cx + np.clip(q, -.86, .86) * rx, True, lambda p: np.minimum(p, 850), -.03)
def bas_f(X, fin):
    Y = X @ RS.T + TS; d, q, r = tube(Y, BAS_, 1, 2.1); py = ry(Y[..., 1]); d = smax(smax(d, (py - 915) / E, .01), (655 - py) / E, .02)
    if fin: d = d - .012 * plis_bas(Y, q, r) - .0005 * abs(np.sin(np.arctan2(q, r) * 30)) * (1 - RUBAN(Y, py)) + .0016 * RUBAN(Y, py)  # côtes du tricot, ruban qui serre
    return d
def bas_c(X, n, cr):
    Y = X @ RS.T + TS; _, q, r = tube(Y, BAS_, 1, 2.1); py = ry(Y[:, 1]) - 2.5 * np.clip(r, -1, 1); ru = RUBAN(Y, ry(Y[:, 1])); c = peins(BLEU_, (entre(py, 754.5, 777), BLANC_), (entre(py, 794, 815), BLANC_), (ru * .45, np.array([.50, .60, .78]))); return tissu(c, plis_bas(Y, q, r)), .10 + .55 * ru

# ---------- casque et patin : silhouettes et couleurs des gros plans ----------
from pieces import profil, casque_f, cou_f, cou_c, hexa, bande, aa, CHEVILLE, SOL, creux as creux_
from sculpte import bloc, cap, A_
class Vue:
    """Une vue d'un gros plan : centre et échelle, fond gris remplacé par la couleur du bord."""
    def __init__(s, nom, boite, ronge=3):
        x0, y0, x1, y1 = boite; im = ouvre(nom)[y0:y1, x0:x1]; fond = np.median(np.concatenate([im[:6].reshape(-1, 3), im[:, :6].reshape(-1, 3)]), 0); m = nd.binary_fill_holes(nd.binary_closing(abs(im - fond).max(-1) > .10, iterations=3)); m = nd.binary_erosion(nd.binary_opening(m, iterations=2), iterations=ronge)
        i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); s.im, s.o = im[i[0], i[1]], (x0, y0)
    def __call__(s, px, py): return np.stack([nd.map_coordinates(s.im[..., c], [py - s.o[1], px - s.o[0]], order=1, mode='nearest') for c in range(3)], -1)
def melange(vs, k=4.):  # [(poids brut, couleur)]
    w = np.stack([np.maximum(a, 0)**k for a, _ in vs], -1) + 1e-6; w /= w.sum(-1, keepdims=True); return sum(w[..., i:i + 1] * c for i, (_, c) in enumerate(vs))
def tranche(X, T, y, p, zc=None):  # T(y) -> (z devant, z derrière, demi-largeur)
    a, b, l = T(y); c, r = (a + b) / 2, np.maximum((a - b) / 2, .004); l = np.maximum(l, .004); return (((abs(X[..., 0]) / l)**p + (abs(X[..., 2] - c) / r)**p + 1e-9)**(1 / p) - 1) * np.minimum(l, r)
EK = 1500.; kz = lambda px: .032 - (px - 957) / EK; ky = lambda y: 28 - (y - .229) * EK; CAS = np.array([(28, 975, 1012, 66), (33, 930, 1052, 74), (45, 890, 1083, 88), (60, 856, 1103, 104), (80, 826, 1120, 120), (100, 802, 1134, 133), (120, 787, 1145, 145), (140, 774, 1151, 156), (165, 763, 1157, 162), (185, 754, 1158, 163), (205, 751, 1158, 162), (240, 751, 1154, 160), (270, 751, 1150, 157), (345, 751, 1138, 146), (400, 751, 1130, 140)], float)
def CT(y): p = ky(y); return kz(np.interp(p, CAS[:, 0], CAS[:, 1])), kz(np.interp(p, CAS[:, 0], CAS[:, 2])), np.interp(p, CAS[:, 0], CAS[:, 3]) / EK
COQUE = [(kz(a), .229 - (b - 28) / EK) for a, b in ((700, 0), (700, 200), (752, 206), (866, 212), (905, 226), (918, 262), (922, 305), (948, 332), (1012, 338), (1050, 346), (1200, 342), (1200, 0))]
trait = lambda X, P: np.min([np.hypot(*(lambda d: (d[..., 0], d[..., 1]))((lambda q, a, b: q - a - np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[..., None] * (b - a))(np.stack([957 - (X[..., 2] - .032) * EK, ky(X[..., 1])], -1), np.array(a, float), np.array(b, float)))) for a, b in zip(P[:-1], P[1:])], 0) / EK
JOINT = [(884, 44), (904, 86), (930, 133), (1030, 136), (1056, 156), (1050, 205), (1030, 235)]; NERV = [(770, 165), (840, 142), (930, 133)]; ARR = [(1112, 150), (1108, 262)]
def casque2_f(X, fin):
    d = tranche(X, CT, X[..., 1], 2.35); d = smax(d, X[..., 1] - .2295, .008); ax = abs(X[..., 0]); c = .55 * d
    d = c + .0035 * sm(.040 - ax, 0, .006) * sm(X[..., 1], .13, .17) * (X[..., 2] < .06) - .003 * sm(ky(X[..., 1]), 134, 142) * sm(-X[..., 2], -.13, -.10) * sm(X[..., 2], -.055, -.03) * sm(ax, .05, .07)  # creux du dessus, coque avant rapportée
    v = smax(d, profil(X, COQUE), .004)
    if fin:
        ext = sm(ax, .05, .07); v = v + ext * (creux(trait(X, JOINT), .0014, .0035) + creux(trait(X, NERV), .0014, .0022) + creux(trait(X, ARR), .006, .003)) + creux(profil(X, COQUE) + .006, .0011, .0012)
        v = v + .004 * (abs(ax - .055 - .3 * (ky(X[..., 1]) - 100) / EK) < .008) * (abs(ky(X[..., 1]) - 104) < 14) * (X[..., 2] > .05)  # aérations du front
    return smax(v, -(c + .012), .003)
VC = [Vue('casque-gants', b) for b in ((740, 15, 1190, 350), (300, 15, 660, 212), (1240, 15, 1625, 345))]
def casque2_c(X, n, cr):
    z = X[:, 2] - .02; ax = abs(X[:, 0]); py = ky(X[:, 1]); d = tranche(X, CT, X[:, 1], 2.35) * .55; dedans = np.clip((-d - .006) / .002, 0, 1); a, b, l = CT(X[:, 1]); o = np.clip(ax / l, 0, 1); f = np.clip((X[:, 2] - (a + b) / 2) / ((a - b) / 2), -1, 1)
    cote = VC[0](np.clip(957 - (X[:, 2] - .032) * EK, 772, 1150), np.maximum(py, 40)); av = VC[1](480 + np.clip(X[:, 0] * EK, -150, 150), np.clip(py, 34, 200)); ar = VC[2](1433 - np.clip(X[:, 0] * EK, -150, 150) * -1, np.clip(py, 36, 370)); haut = sm(n[:, 1], .55, .85)
    c = melange([(o**1.5, cote), (f, av), (-f, ar)]); g = c.mean(-1); c = np.where((g > .12)[:, None], .06 + (c - .06) * .75, c); c = c * (1 - haut)[:, None] + .055 * haut[:, None]; return c * (1 - dedans)[:, None] + .11 * dedans[:, None], np.where(dedans > .5, .1, .86)
# patin : gros plan de côté (pointe à droite), de face et de dos
EP = 1070.; pz = lambda px: (px - 385) / EP; pq = lambda y: 935 - (y + CHEVILLE) * EP; pz_ = lambda X: 385 + X[..., 2] * EP
PAT = np.array([(612, 344, 398, 40), (622, 342, 440, 49), (640, 334, 470, 51), (680, 316, 478, 53), (720, 305, 505, 55), (750, 298, 540, 58), (770, 295, 572, 61), (785, 294, 612, 64), (800, 294, 636, 66), (820, 296, 645, 66), (838, 302, 645, 63), (850, 312, 638, 58), (862, 330, 625, 50)], float)
def PT(y): p = pq(y); return pz(np.interp(p, PAT[:, 0], PAT[:, 2])), pz(np.interp(p, PAT[:, 0], PAT[:, 1])), np.interp(p, PAT[:, 0], PAT[:, 3]) / EP
B2 = lambda P: [(pz(a), (935 - b) / EP - CHEVILLE) for a, b in P]
BOTTE2 = B2([(344, 618), (405, 618), (432, 622), (452, 650), (474, 690), (504, 725), (540, 755), (574, 775), (612, 784), (634, 796), (647, 822), (644, 848), (610, 856), (300, 838), (293, 800), (305, 728), (322, 668)])
TEND = B2([(306, 700), (304, 640), (290, 596), (282, 566), (292, 557), (308, 570), (320, 604), (326, 640), (345, 690)]); LANG = B2([(418, 640), (440, 622), (474, 606), (488, 612), (482, 636), (474, 680), (440, 680)])
LAC = [A_(0, y, z) for z, y in B2([(444 + 0, 640), (452, 657), (461, 675), (473, 693), (487, 710), (503, 726), (521, 741), (540, 754), (560, 766)])]
def patin2_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); py = pq(y); a, b, l = PT(y); ouv = l * np.interp(z, [pz(294), pz(330), pz(420), pz(520), pz(600), pz(645)], [.62, .82, .90, 1.0, 1.0, .72]); prof = profil(X, BOTTE2); d = smax(prof, ax - ouv, .030) - .003
    t = smax(profil(X, TEND), ax - np.interp(py, [557, 575, 610, 670], [.030, .036, .031, .024]), .008); lg = smax(profil(X, LANG), ax - np.interp(py, [566, 620, 680], [.040, .036, .032]), .010); d = smin(smin(d, t, .008), lg, .004)
    if fin:
        tl = fil_(X, LAC); oeil = (tl < .016) & (ax > .020) & (ax < .05); d = d - .0016 * oeil
        for p, q in zip(LAC[:-1], LAC[1:]):
            for s in (-1, 1): d = smin(d, cap(X, p + A_(s * .036, -.004, -.004), q + A_(-s * .036, -.004, -.004), .0034), .001); d = smin(d, cap(X, p + A_(s * .036, -.004, -.004), p + A_(0, .005, .004), .0034), .001)
        d = d + creux(z - pz(577) + .25 * (y - LAC[-1][1]), .0014, .0022) * (py > 772) + creux((py - 836 + .02 * (z * EP)) / EP, .0012, .0018) + .0002 * bruit3(X, .004, 11)
    return d
def fil_(X, P): return np.min([cap(X, a, b, 0.) for a, b in zip(P[:-1], P[1:])], 0)
VP = [Vue('patins', b, 2) for b in ((280, 550, 655, 850), (688, 550, 835, 850), (895, 550, 1040, 850))]
def patin2_c(X, n, cr):
    x, py = X[:, 0], pq(X[:, 1]); ax = abs(x); px = pz_(X); lac = np.min([cap(X, p + A_(s * .036, -.004, -.004), q + A_(-s * .036 * k, -.004 + .009 * (1 - k), -.004 + .008 * (1 - k)), .0036) for p, q in zip(LAC[:-1], LAC[1:]) for s in (-1, 1) for k in (1,)] + [cap(X, p + A_(s * .036, -.004, -.004), p + A_(0, .005, .004), .0036) for p in LAC[:-1] for s in (-1, 1)], 0)
    c = melange([(abs(n[:, 0]) + .15, VP[0](np.clip(px, 298, 640), np.clip(py, 562, 842))), (n[:, 2], VP[1](762 + np.clip(x * EP, -58, 58), np.clip(py, 575, 842))), (-n[:, 2], VP[2](967 + np.clip(x * EP, -52, 52), np.clip(py, 565, 842)))])
    zone = fil_(X, LAC) < .05; g = c.mean(-1); c = np.where(((g > .30) & zone & (py > 630))[:, None], .07, c); lang = (profil(X, LANG) < .004) & (py < 640); blanc = lang & ((py < 619) | (px < 434)); c = np.where(blanc[:, None], .88, np.where((lang & (g > .3))[:, None], .08, c)); c = np.where((lac < .0006)[:, None], .92, c)
    return np.clip(c, .035, 1) * 1.0, np.where(lac < .0006, .15, np.where(blanc, .1, .55))
SUP = B2([(303, 832), (642, 846), (634, 868), (650, 904), (560, 911), (380, 909), (278, 902), (292, 868)]); TROU = B2([(376, 886), (400, 846), (430, 838), (470, 850), (508, 862), (528, 886), (520, 893), (380, 891)]); FENTES = [B2([(368, 893), (404, 893), (409, 906), (374, 905)]), B2([(414, 896), (444, 897), (447, 907), (417, 906)]), B2([(454, 898), (482, 898), (484, 907), (456, 907)]), B2([(492, 897), (518, 894), (512, 906), (494, 907)])]
def support2_f(X, fin):
    x, y = abs(X[..., 0]), X[..., 1]; py = pq(y); l = np.interp(py, [835, 850, 880, 908], [.036, .019, .0095, .0062]); d = smax(smax(profil(X, SUP), x - l, .004), -profil(X, TROU), .004)
    for F in FENTES: d = smax(d, -(profil(X, F) - .0008), .002)
    if fin: d = d + creux((py - 886) / EP, .0012, .0012) * (pz_(X) < 366) + creux((py - 850) / EP, .0012, .0010)
    return d
def support2_c(X, n, cr): py = pq(X[:, 1]); c = np.array([.86, .87, .88]) * (1 - .25 * sm(py, 838, 846) * (1 - sm(py, 846, 862)))[:, None]; return c * (1 - .10 * np.clip(-n[:, 1], 0, 1))[:, None], .6
# gant : dessus noir en blocs, colonne bleue du côté du petit doigt, gros boudin bleu à la manchette, doublure noire
from pieces import gant_f, gant_c, manchette_f
def gant2_c(X, n, cr):
    c, g = gant_c(X, n, cr); c = np.where((c.min(-1) > .5)[:, None], NOIR_ * .9, c); sombre = c.max(-1) < .5; bleu = c[:, 2] > c[:, 0] * 2; c = np.where((bleu | sombre)[:, None], np.array([.11, .17, .34]), c); col = np.clip((-.0275 - X[:, 2]) / .001 + .5, 0, 1) * (sombre | bleu); pouce = (X[:, 2] > .045) * (X[:, 1] < .066) * sombre; return np.where((np.maximum(col, pouce) > .5)[:, None], NOIR_ * 1.05, c), g
def manchette2_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; h = y - .10 * np.maximum(0, x); e = np.clip((y + .01) / .09, 0, 1); rx, rz = .052 + .030 * e, .058 + .030 * e; t = (np.hypot(x / rx, z / rz) - 1) * .058
    r = t - .009 * np.sqrt(np.clip(1 - ((h - .034) / .026)**2, 0, 1)) - .005 * np.sqrt(np.clip(1 - ((h - .071) / .012)**2, 0, 1)); d = smax(smax(r, -(t + .010), .004), smax(-.012 - y, h - .083, .004), .006)
    if fin: d = d + creux(h - .0605, .0016, .003) + creux(h - .007, .0016, .003) + creux(z - .028, .0016, .003) * (h > .060) * (x > 0) + trame(X, .0021, .00010) + .0005 * bruit3(X, .012, 3)
    return d
def manchette2_c(X, n, cr):
    x, y, z = X[:, 0], X[:, 1], X[:, 2]; h = y - .10 * np.maximum(0, x); dedans = (x * n[:, 0] + z * n[:, 2]) / np.hypot(x, z) < -.3; b = entre(h, .008, .0605, .0008) * (~dedans); c = peins(NOIR_ * 1.05, (b, np.array([.10, .17, .36]))); return c * (1 + .05 * bruit3(X, .02, 6))[:, None], .30
PEAU = np.array([.80, .60, .50])
def cou2_c(X, n, cr): c, g = cou_c(X, n, cr); p = (X[:, 2] < .066) & (np.hypot(X[:, 0], X[:, 2] + .012) < .078) & (X[:, 1] < .075); return np.where(p[:, None], PEAU, c), np.where(p, .2, g)

S.update(maillot=(maillot_f, (-.52, .92, -.22), (.52, 1.68, .22), .0065, 7000, maillot_c, (2048, 2048), (0, 0)),
         culotte=(culotte_f, (-.29, .64, -.18), (.29, 1.12, .18), .006, 3000, culotte_c, (1024, 1024), (1024, 1024)),
         bas=(bas_f, (-.13, -.42, -.13), (.13, .16, .13), .005, 1500, bas_c, (640, 768), (0, 640)),
         casque=(casque2_f, (-.125, -.01, -.13), (.125, .245, .20), .0036, 4200, casque2_c, (1024, 1024), (640, 0)),
         patin=(patin2_f, (-.075, -.125, -.11), (.075, .19, .265), .0032, 3800, patin2_c, (1024, 1024), (1344, 0)),
         support=(support2_f, (-.045, -.175, -.115), (.045, -.085, .265), .0024, 1200, support2_c, (384, 320), (640, 1728)),
         gant=S['gant'][:5] + (gant2_c,) + S['gant'][6:], manchette=(manchette2_f, (-.105, -.03, -.105), (.11, .12, .105), .004, 1200, manchette2_c, (640, 224), (0, 416)), cou=S['cou'][:5] + (cou2_c,) + S['cou'][6:])
LAM = B2([(279, 902), (649, 904), (646, 922), (625, 932), (560, 935), (380, 935), (310, 932), (283, 922)])
S.update(lame=(lambda X, fin: np.maximum(abs(X[..., 0]) - .0032, profil(X, LAM)), (-.006, -.19, -.115), (.006, -.145, .265), .0011, 260, lambda X, n, cr: (np.array([.62, .64, .67]) * np.ones((len(X), 1)), .9), (192, 192), (832, 704)))
if os.environ.get('VITE'): S.update({n: v[:3] + (v[3] * 1.35, v[4], v[5], tuple(k // 2 for k in v[6])) + v[7:] for n, v in S.items() if n in ('maillot', 'culotte')})  # essais rapides
