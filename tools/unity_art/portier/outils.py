"""Outils communs aux pièces du gardien : contours cousus, cuir, usure. S'appuie sur la sculpture du joueur."""
import os, sys, numpy as np
os.environ.setdefault('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien3'); sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../joueur'))
from sculpte import *
hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
BLEU, NOIR, BLANC, GRIS, ACIER, CREME = map(hexa, ('142f86', '131417', 'e4e4df', '4a4d53', 'b9bdc3', 'cfc6b2'))
aa = lambda x, e=.0007: np.clip(x / e + .5, 0, 1)
bande = lambda x, a, b, e=.0007: aa(x - a, e) * aa(b - x, e)
bosse = lambda x, l: np.exp(-(x / l)**2)
def peins(base, *couches):
    c = np.array(np.broadcast_to(base, couches[0][0].shape + (3,)), float)
    for k, col in couches: c = c * (1 - k[..., None]) + np.array(col) * k[..., None]
    return c
def contour(u, v, P, ferme=True):
    """Distance à un contour (négative dedans) et longueur parcourue le long du trait."""
    P = np.array(P, float); n = len(P); d = np.full(u.shape, 9.); s = np.zeros(u.shape); dedans = np.zeros(u.shape, bool); L = 0
    for i in range(n if ferme else n - 1):
        (a, b), (c, e) = P[i], P[(i + 1) % n]; x, y = c - a, e - b; l = np.hypot(x, y); t = np.clip(((u - a) * x + (v - b) * y) / (l * l), 0, 1); q = np.hypot(u - a - t * x, v - b - t * y); k = q < d; d = np.where(k, q, d); s = np.where(k, L + t * l, s); L += l
        if ferme: m = (b > v) != (e > v); dedans ^= m & (u < x * (v - b) / np.where(e == b, 1e-9, e - b) + a)
    return np.where(dedans, -d, d), s
def couture(d, s, ecart=.0042, pas=.0046):
    """Fil piqué à `ecart` du bord : relief à retrancher de la distance (il dépasse), dans un pli léger."""
    e = abs(d) - ecart; return .0007 * bosse(e, .0008) * np.clip(1.6 * np.sin(s * 2 * np.pi / pas) + .8, 0, 1) - .0006 * bosse(e, .0022)
def fil_m(d, s, ecart=.0042, pas=.0046): return aa(.0008 - abs(abs(d) - ecart), .0006) * (np.sin(s * 2 * np.pi / pas) > -.45)
def joint(d, large=.0017, prof=.0024): return prof * bosse(d, large)  # deux cuirs qui se rejoignent
def cuir(X, g=0): return .00007 * bruit3(X, .0032, 40 + g) + .0006 * bruit3(X, .06, 41 + g) + .00018 * bruit3(X, .021, 42 + g)
def usure(X, c, g=0, force=1.):
    """Taches d'usage : traces noires de palet en traits courts, salissures, cuir terni."""
    n1, n2, n3 = bruit3(X * [1, .28, 1], .011, 50 + g), bruit3(X, .035, 51 + g), bruit3(X, .13, 52 + g)
    trace = np.clip((n1 - 1.75) * 1.6, 0, 1) * np.clip(n3 * .8 + .35, 0, 1) * .5 * force; sale = np.clip(n2 * .5 + n3 * .5, 0, 1.5) * .05 * force
    return peins(c * (1 - sale[..., None] * [.8, 1, 1.25]), (trace, NOIR * 2.2))
def bloc2(a, b, ha, hb, r): qa, qb = abs(a) - (ha - r), abs(b) - (hb - r); return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r
def tour2(x, y, cx, cy): return np.arctan2(x - cx, y - cy)
