"""Bas et patins (planches position et patins). Le bas est fait sur la jambe droite dans la posture de base, la cuisse et le tibia se le partagent ; patin et porte-lame dans le repère de la cheville."""
from commun import *
E = 520.; H_, K_, C_ = (P0[n + 'R'] for n in ('thigh', 'shin', 'foot')); GEN = A_(.162, .552, -.011)
TB = A_(*[(640, 82, -2, 47, 52), (690, 86.5, -4, 48.5, 55), (715, 90, -11, 47.5, 50), (735, 93, -18, 45, 47), (750, 98, -23, 42, 46), (790, 101, -28, 42.5, 47), (830, 107, -31, 39.5, 43.5), (850, 109, -27, 36, 36), (870, 110.5, -28, 33, 32), (890, 112, -30, 30, 28), (925, 115, -32, 27, 25)])
def tibia(X): Y = vers(X, 'shinR') + GEN; p = 1034 - E * Y[..., 1]; cx, cz, rx, rz = (np.interp(p, TB[:, 0], TB[:, i]) / E for i in (1, 2, 3, 4)); a, b = (Y[..., 0] - cx) / rx, (Y[..., 2] - cz) / rz; return ((abs(a)**2.1 + abs(b)**2.1 + 1e-9)**(1 / 2.1) - 1) * np.minimum(rx, rz), p, a, b
def bas_f(X, fin):
    d, p, a, b = tibia(X); d = smax(smax(d, (p - 918) / E, .01), (700 - p) / E, .03); g = K_ + B['shinR'][0] @ A_(.012, .010, .012); c = cap(X, H_ + (K_ - H_) * .62, K_, .088, .086); d = smin(smin(d, c, .03), ell(X, g, (.084, .092, .088)), .025)      # genou bombé sur la jambière
    if fin:
        r = np.exp(-((p - 742 - 5 * b) / 9)**4); th = np.arctan2(a, b); d = d + .0016 * r - (1 - r) * (.00045 * abs(np.sin(th * 34)) + .0022 * np.clip(bruit3(X * [1, 1.9, 1], .042, 82), -1.4, 1.4) * sm(p, 755, 800) + .0016 * bruit3(X, .05, 83))    # côtes du tricot, plis, ruban serré sous le genou
    return d
def bas_c(X, n, cr):
    _, p, a, b = tibia(X); p = p - 3 * b; r = np.clip(1.4 * np.exp(-((p - 742) / 9)**4) - .2, 0, 1); c = np.tile(BLEU, (len(X), 1)); c = peins(c, (bande(p, 757, 780, .8), BLANC), (bande(p, 796, 818, .8), BLANC), (r * .30, hexa('a9b8d8'))); return c * (1 - .10 * np.clip(-bruit3(X * [1, 1.9, 1], .042, 82), 0, 1.5))[:, None], .13 + .55 * r
def bas_poids(V): w = np.zeros((len(V), 15)); y = vers(V, 'shinR')[:, 1]; w[:, 12] = sm(y, -.03, .075); w[:, 13] = 1 - w[:, 12]; return w
def bas_gauche(q):
    """L'autre jambe : le même bas en miroir, plié selon la posture de la jambe gauche."""
    w = bas_poids(q['v']); v, n = 0, 0; m = A_(-1, 1, 1)
    for o, i in (('thigh', 12), ('shin', 13)): (R, t), (Rl, tl) = B[o + 'R'], B[o + 'L']; v = v + w[:, i:i + 1] * (((q['v'] - t) @ R * m) @ Rl.T + tl); n = n + w[:, i:i + 1] * ((q['n'] @ R * m) @ Rl.T)
    k = np.zeros_like(w); k[:, 9], k[:, 10] = w[:, 12], w[:, 13]; return dict(q, v=v, n=n / np.linalg.norm(n, axis=1, keepdims=True), t=q['t'][:, ::-1]), k
# ---------- patin : planche patins, vue de côté (pointe à droite) ----------
EP, CH = 1070., None
from PIL import Image
CHEV = .17 - 0.; pz = lambda px: (px - 385) / EP; pq = lambda y: 935 - (y + CHEV) * EP; B2 = lambda P: [(pz(a), (935 - b) / EP - CHEV) for a, b in P]
def profil(X, P): return contour(X[..., 2], X[..., 1], P)[0]
PAT = A_(*[(612, 344, 398, 40), (622, 342, 440, 49), (640, 334, 470, 51), (680, 316, 478, 53), (720, 305, 505, 55), (750, 298, 540, 58), (770, 295, 572, 61), (785, 294, 612, 64), (800, 294, 636, 66), (820, 296, 645, 66), (838, 302, 645, 63), (850, 312, 638, 58), (862, 330, 625, 50)])
BOTTE = B2([(344, 618), (405, 618), (432, 622), (452, 650), (474, 690), (504, 725), (540, 755), (574, 775), (612, 784), (634, 796), (647, 822), (644, 848), (610, 856), (300, 838), (293, 800), (305, 728), (322, 668)])
TEND = B2([(306, 700), (304, 640), (290, 596), (282, 566), (292, 557), (308, 570), (320, 604), (326, 640), (345, 690)]); LANG = B2([(404, 650), (426, 606), (452, 574), (478, 566), (487, 574), (478, 622), (484, 690), (450, 690)])
RAMPE = B2([(441, 634), (458, 660), (480, 696), (506, 726), (540, 754), (580, 776)]); LR = np.r_[0, np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(RAMPE[:-1], RAMPE[1:])])][-1]
def lacets(X):
    """Lacet croisé posé sur le dessus : distance au brin le plus proche, et place le long de la rampe."""
    q, s = contour(X[..., 2], X[..., 1], RAMPE, False); w = np.interp(s, [0, LR], [.030, .023]); a = X[..., 0]; pas = LR / 8.2; k = s / pas; e = np.minimum(abs((k + .5 * a / w) % 1 - .5), abs((k - .5 * a / w) % 1 - .5)) * pas * .92; return np.where((abs(a) < w + .006) & (s > .002) & (s < LR - .004) & (abs(q) < .020), e, 1.), s, abs(a) - w, q
def boite_(X):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax, py = abs(x), pq(y); l = np.interp(py, PAT[:, 0], PAT[:, 3]) / EP; o = l * np.interp(z, [pz(294), pz(330), pz(420), pz(520), pz(600), pz(645)], [.62, .82, .90, 1., 1., .72]); return ax, py, o
def patin_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax, py, o = boite_(X); d = smax(profil(X + ax[..., None]**2 * A_(0, 6, 7.) * (z > pz(430))[..., None], BOTTE), ax - o, .030) - .003
    t = smax(profil(X, TEND), ax - np.interp(py, [557, 575, 610, 670], [.030, .036, .031, .024]), .010); Xl = X + (ax**2 * 7)[..., None] * A_(0, 0, 1); lg = smax(profil(Xl, LANG), ax - np.interp(py, [566, 620, 690], [.041, .037, .030]), .012); d = smin(smin(d, t, .008), lg, .005)
    if fin:
        e, s, b, q = lacets(X); d = d - .0034 * np.sqrt(np.clip(1 - (e / .0036)**2, 0, 1)) + creux(z - pz(585) + .25 * (y + .02), .0014, .0024) * (py > 772) + creux((py - 836 + .02 * z * EP) / EP, .0012, .0020) + .0002 * bruit3(X, .004, 11) + .0016 * bosse(b + .001, .0016) * (abs(q) < .02) * (s > .003) * (s < LR - .003)
        d = d + creux(profil(X, B2([(322, 720), (352, 706), (392, 716), (408, 760), (470, 800), (540, 826), (600, 832), (600, 900), (250, 900), (250, 780)])), .0014, .0018) * (ax > .02) + creux((py - 622 + .1 * (z * EP)) / EP, .0014, .0016) * (z < pz(430)) * (py > 600)
    return d
class Vue:                                                                                             # une vue de la planche ; le gris du fond est remplacé par la couleur du bord
    def __init__(s, b):
        x0, y0, x1, y1 = b; im = np.asarray(Image.open(f'{ICI}/../joueur/planches/patins.png')).astype(np.float32)[y0:y1, x0:x1, :3] / 255; f = np.median(np.concatenate([im[:6].reshape(-1, 3), im[:, :6].reshape(-1, 3)]), 0); m = nd.binary_fill_holes(nd.binary_closing(abs(im - f).max(-1) > .10, iterations=3)); m = nd.binary_erosion(nd.binary_opening(m, iterations=2), iterations=2); i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); s.im, s.o = im[i[0], i[1]], (x0, y0)
    def __call__(s, px, py): return np.stack([nd.map_coordinates(s.im[..., c], [py - s.o[1], px - s.o[0]], order=1, mode='nearest') for c in range(3)], -1)
def patin_c(X, n, cr):
    x, y, z = X.T; ax, py, o = boite_(X); px = 385 + z * EP; w = np.stack([abs(n[:, 0]) + .15, np.maximum(-n[:, 2], 0)], -1)**4; w /= w.sum(1, keepdims=True); c = w[:, :1] * V_[0](np.clip(px, 298, 640), np.clip(py, 562, 842)) + w[:, 1:] * V_[1](967 + np.clip(x * EP, -52, 52), np.clip(py, 565, 842)); g = c.mean(1)
    e, s, b, q = lacets(X); dessus = (abs(q) < .024) & (s > 0) & (s < LR) & (ax < .034); c = np.where((dessus | (n[:, 2] > .55) | (n[:, 1] > .6) | ((py > 600) & (px > 425) & (g > .30) & (ax < .05)))[:, None], np.minimum(c, .075 + .02 * bruit3(X, .01, 85)[:, None]), c)
    lang = profil(X + (ax**2 * 7)[:, None] * A_(0, 0, 1), LANG) < .004; lang &= py < 640; feutre = lang & ((py < 580) | (px + (ax**2 * 7) * EP < 440)); c = np.where(lang[:, None], .06, c); c = np.where(feutre[:, None], .86, c); col = (py < 634) & (px < 440) & (px > 340) & (n[:, 1] > .3); c = np.where(col[:, None], .10, c)
    lac = e < .0034; c = np.where(lac[:, None], .90, c); return np.clip(c, .035, 1), np.where(lac, .15, np.where(feutre, .10, .52))
V_ = [Vue(b) for b in ((280, 550, 655, 850), (895, 550, 1040, 850))]
SUP = B2([(303, 832), (642, 846), (634, 868), (650, 902), (560, 909), (380, 907), (278, 900), (292, 868)]); TROU = B2([(376, 886), (400, 846), (430, 838), (470, 850), (508, 862), (528, 886), (520, 893), (380, 891)]); LAM = B2([(279, 896), (649, 898), (646, 922), (625, 932), (560, 935), (380, 935), (310, 932), (283, 922)])
def porte_f(X, fin):
    ax, py = abs(X[..., 0]), pq(X[..., 1]); d = smax(smax(profil(X, SUP), ax - np.interp(py, [835, 850, 880, 908], [.036, .020, .0105, .0070]), .004), -profil(X, TROU), .004); d = np.minimum(d, np.maximum(ax - .0034, profil(X, LAM)))
    if fin:
        for a in (386, 428, 468, 503): d = d + .003 * aa(-bloc2((X[..., 2] - pz(a)), (py - 900) / EP, .014, .0042, .002)) * (ax > .004)
        d = d + creux((py - 850) / EP, .0012, .0012) + creux((py - 884) / EP, .0012, .0012) * ((X[..., 2] < pz(366)) | (X[..., 2] > pz(545)))
    return d
def porte_c(X, n, cr):
    py = pq(X[:, 1]); ax = abs(X[:, 0]); lame = (py > 909) | ((ax < .0045) & (py > 902)); c = np.where(lame[:, None], hexa('a9adb3') * (1 - .35 * (py > 931))[:, None], np.tile(hexa('dcdee0'), (len(X), 1))); f = np.zeros(len(X))
    for a in (386, 428, 468, 503): f = np.maximum(f, aa(-bloc2(X[:, 2] - pz(a), (py - 900) / EP, .014, .0042, .002)))
    return peins(c, (f * ~lame, hexa('26282b'))) * (1 - .3 * np.clip(-n[:, 1], 0, 1) * ~lame)[:, None], np.where(lame, .88, .62)
PIECE = dict(bas=(bas_f, (.0, .16, -.16), (.42, .84, .26), .0060, 1900, bas_c, (440, 440)), patin=(patin_f, (-.075, -.125, -.11), (.075, .20, .265), .0032, 3800, patin_c, (640, 640)), porte=(porte_f, (-.045, -.175, -.115), (.045, -.080, .265), .0022, 1300, porte_c, (260, 260)))
