"""Masque d'une pièce, relevé sur planches/gardien.png (face, profil, dos). Origine au cou, +z devant.
Dôme étroit posé sur des joues larges (ressaut au front), menton long en étrave, mâchoire qui remonte vers l'oreille ; grille homologuée détachée de la coque."""
from outils import *
def lis(T, V, e=.006): return lambda y: (np.interp(y - e, T, V) + 2 * np.interp(y, T, V) + np.interp(y + e, T, V)) / 4
_y = [-.112, -.100, -.085, -.060, -.033, -.004, .030, .060, .100, .134]
WJ = lis(_y, [.041, .049, .0560, .0620, .0690, .0815, .1000, .1110, .1150, .1135])          # demi-largeur, de la pointe du menton aux tempes
ZA = lis(_y, [.158, .160, .1625, .168, .1735, .172, .176, .181, .185, .186])          # avancée du bas du masque
BAS = lis([-.06, -.0275, .034, .0744, .118, .145, .165], [.020, .013, -.0100, -.0490, -.086, -.103, -.108], .005)   # bord bas selon z : la mâchoire remonte vers l'oreille
FRONT = .137; ZC = .028
def dome(X):
    q = X - A_(0, .110, .048); r = A_(.0985, .114, .1355); k = ((np.abs(q / r)**2.25).sum(-1) + 1e-9)**(1 / 2.25); return (k - 1) * .108
def bas_(X):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; w, a = WJ(y), ZA(y) - ZC; n = np.interp(y, [-.10, -.03, .05], [2.5, 2.4, 2.7]); b = np.where(z > ZC, a, .115)
    k = ((np.abs(x / w))**n + (np.abs((z - ZC) / b))**n + 1e-9)**(1 / n); return (k - 1) * np.minimum(w, a) * .95
def crane(X, ouvert=False):  # ouvert : sans le bord du bas, pour creuser l'intérieur
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; haut = smax(dome(X), .10 - y, .004); d = smax(bas_(X), y - FRONT + .10 * np.clip(.08 - z, 0, 1) * .4, .004)
    t = smin(haut, d, .0035); return t if ouvert else smax(t, BAS(z) - y, .0055)
def arr(y): return lis([.010, .125, .140, .23], [-.031, -.031, -.011, -.011], .006)(y)                            # bord arrière de la coque
OUV = [(-48, .070), (-40, .040), (-26, .019), (0, .011), (26, .019), (40, .040), (48, .070), (51, .090), (50, .106), (44, .1125), (0, .1140), (-44, .1125), (-50, .106), (-51, .090)]
def angle(X): return np.degrees(np.arctan2(X[..., 0], X[..., 2] - .020))
def ouverture(X): a = angle(X) / .83 * .115 / 57.3; q, _ = contour(a, X[..., 1], [(u * .115 / 57.3, v) for u, v in OUV]); return np.where(X[..., 2] > .03, q, .05)
TROUS = ((.036, .198, .0075), (.0835, .158, .0078), (.040, .0994, .0075), (.0325, .050, .0072), (.112, -.040, .0072))   # aérations, vues de côté (z, y)
CLIPS = ((.041, .156, -.10), (.055, .012, .22))                                                                       # attaches crème des élastiques
def clip_(X, z0, y0, r):
    ax = abs(X[..., 0]); q = np.stack([ax, X[..., 1], X[..., 2]], -1); w = np.interp(y0, [.012, .156], [.084, .0885]); c, s = np.cos(r), np.sin(r); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); R2 = np.array([[np.cos(.22 * (y0 > .1)), np.sin(.22 * (y0 > .1)), 0], [-np.sin(.22 * (y0 > .1)), np.cos(.22 * (y0 > .1)), 0], [0, 0, 1]])
    return q - A_(w, y0, z0), R2 @ R
def attaches(X):
    d = np.full(X.shape[:-1], 9.)
    for z0, y0, r in CLIPS: q, R = clip_(X, z0, y0, r); d = np.minimum(d, bloc(q, (0, 0, 0), (.0115, .0125, .0165), .004, R))
    return np.minimum(d, bloc(X, (0, .2235, .040), (.0150, .0095, .0165), .0035))
def nuque(X): return ell(X, (0, .122, .030), (.0925, .099, .0965))
def bas_n(x): return .074 - .9 * np.clip(abs(x) - .02, 0, 1)**2 * 6                                                   # bas de la plaque arrière
def sangles(X):
    x, y = X[..., 0], X[..., 1]; ax = abs(x); v = ax - .0125; h = abs(y - .158 + 2.6 * ax * ax) - .0100; b = abs(y - .080 + 1.6 * ax * ax) - .0125; return np.minimum(np.minimum(v, h), b), b
def pinces(X):  # quatre petites vis de grille, au front et au menton
    ax = abs(X[..., 0]); q = np.stack([ax, X[..., 1], X[..., 2]], -1); return np.minimum(cap(q, (.0185, .1330, .180), (.0185, .1440, .184), .0042), cap(q, (.0185, .0040, .176), (.0185, -.0090, .1755), .0042))
def masque_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); c = crane(X); o = ouverture(X); k = 1 if fin else .85
    # reliefs moulés : arête centrale qui s'élargit vers le front, pli de tempe qui file vers l'arrière, nervure de joue et de menton
    hd = (y > FRONT + .002) * 1.; ar_ = ax - .012 - .75 * np.clip(.205 - y, 0, 1)**1.15; pl = y - np.interp(z, [-.02, .05, .10, .150, .175], [.196, .197, .188, .168, .150])
    c2 = c - k * hd * (.0032 * (1 - sm(ar_, -.006, .006)) * sm(z, .05, .09) + .0042 * sm(pl, -.007, .007)) - k * .0014 * sm(y, -.034, -.022) * (1 - sm(y, -.008, .004)) * sm(z, .10, .14)
    c2 = c2 - k * .0026 * (1 - sm(abs(o - .012), .0055, .0085)) * (y < FRONT)                                         # rebord épais autour de l'ouverture
    cq = smax(c2, -(crane(X, True) + .0080), .002); cq = smax(cq, arr(y) - z, .0025); cq = smax(cq, -o, .0025); d = cq
    d = np.minimum(d, attaches(X)); d = np.minimum(d, pinces(X))
    n = nuque(X); s, b = sangles(X); mou = smax(smax(ell(X, (0, .118, .030), (.090, .098, .092)), z - .055, .006), .040 - y, .01); d = np.minimum(d, mou)                                  # cagoule noire
    pq = smax(smax(n, z + .012, .003), bas_n(x) - .012 - y, .004); pq = smax(pq, -(n + .006), .002); d = np.minimum(d, pq)                                                                # plaque arrière
    d = np.minimum(d, smax(smax(n - .0035, s, .0015), z - .006, .002)); d = np.minimum(d, smax(smax(n - .0055, b, .002), z - .035, .003))                                                 # sangles en croix et harnais de nuque
    d = np.minimum(d, bloc(X, (0, .080, -.0635), (.0165, .0095, .0060), .003))                                                                                                            # boucle
    if fin:
        co = (abs(c) < .012) * (z > arr(y) - .001)
        for z0, y0, r in TROUS: d = d + .0078 * aa(r - np.hypot(z - z0, y - y0), .0012) * co * (ax > .025) - .0006 * bosse(np.hypot(z - z0, y - y0) - r - .0010, .0012) * co
        for a, b0 in ((.040, .2035),): d = d + .0078 * aa(.0070 - np.hypot(ax - a, (y - b0) * 1.2), .0012) * co * (z > .06)
        for z0, y0, r in CLIPS: q, R = clip_(X, z0, y0, r); q = q @ R; m = (np.abs(q) < [.014, .015, .019]).all(-1); d = d + m * (.0014 * bosse(q[..., 2], .0011) + .0011 * bosse(abs(q[..., 2]) - .0085, .0009) - .0012 * (1 - sm(np.hypot(q[..., 1], abs(q[..., 2]) - .0045), .0016, .0024)))
        d = d + .0012 * bosse(z - arr(y) - .005, .0014) * (abs(c) < .01); pqm = (abs(n) < .004) * (z < -.01)
        for a, b0 in ((.050, .180), (.052, .118)): d = d + .0050 * aa(.0052 - np.hypot(ax - a, y - b0), .001) * pqm
        d = d + (abs(n + .0045) < .006) * (s < 0) * (z < .03) * (.00030 * np.sin((x + y) * 2 * np.pi / .0022)) + .00012 * bruit3(X, .02, 60)
    return d
def masque_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); c = crane(X); o = ouverture(X); nn = nuque(X); s, b = sangles(X); at = attaches(X) < .0012; pi_ = pinces(X) < .0008; co = (c > -.0040) * (z > arr(y) - .0008) * (o > -.0015)
    col = np.array(np.broadcast_to(BLANC * 1.04, x.shape + (3,)), float); col = col * (1 - .025 * np.clip(bruit3(X, .06, 61), -1, 1.5))[..., None]
    ray = np.clip((bruit3(X * [.5, 1.2, 1], .006, 63) - 2.4) * .8, 0, .15); col = peins(col, (ray * 0, NOIR * 2))
    om = np.maximum(.5 * bosse(o - .001, .004), .6 * bosse(y - FRONT, .0045) * (z > .02)) * (c > -.006); col = col * (1 - .28 * om)[..., None]
    rest = 1 - co; pq = (nn > -.0050) * (nn < .0020) * (s > 0) * (y > bas_n(x) - .012) * (z < -.011); col = peins(col, (rest * 1., NOIR * 1.35), (rest * pq * 1., BLANC * 1.02))
    bord = rest * pq * np.maximum(aa(.0055 - (y - bas_n(x) + .012)), aa(z + .0165)); col = peins(col, (bord, NOIR * 1.3))
    tr = np.zeros(x.shape)
    for z0, y0, r in TROUS: tr = np.maximum(tr, aa(r - .0002 - np.hypot(z - z0, y - y0)) * co * (ax > .025))
    tr = np.maximum(tr, aa(.0068 - np.hypot(ax - .040, (y - .2035) * 1.2)) * co * (z > .06))
    for a, b0 in ((.050, .180), (.052, .118)): tr = np.maximum(tr, aa(.0050 - np.hypot(ax - a, y - b0)) * rest * pq)
    bo = bloc(X, (0, .080, -.0635), (.0165, .0095, .0060), .003) < .0008; cad = bo * (np.maximum(ax / .0165, abs(y - .080) / .0095) > .72)
    col = peins(col, (tr, NOIR * .45), (at * 1., hexa('dcd6c6')), (pi_ * 1., hexa('5a5d62')), (bo * 1., NOIR), (cad * 1., ACIER))
    for z0, y0, r in CLIPS: q, R = clip_(X, z0, y0, r); q = q @ R; col = peins(col, (at * aa(.0018 - np.hypot(q[..., 1], abs(q[..., 2]) - .0045)) * (np.abs(q) < [.014, .015, .019]).all(-1), hexa('8b8880')))
    gl = np.where(pi_ + cad > .5, .75, np.where(at, .45, np.where(tr > .5, .1, np.where(co, .80 - .3 * ray, np.where(pq * (1 - bord) > .5, .72, .16))))); return col, gl
def surface(a, y, ecart):
    """Point à `ecart` de la coque, à l'angle `a` (degrés, 0 devant) et à la hauteur y : la grille en épouse la forme, le ressaut du front en moins."""
    a, y = np.radians(np.asarray(a, float)), np.asarray(y, float); d = np.stack([np.sin(a), 0 * a, np.cos(a)], -1); o = np.stack([0 * a, np.minimum(y, .128), 0 * a + .020], -1); l, h = np.zeros(a.shape), np.full(a.shape, .3)
    for _ in range(30): m = (l + h) / 2; k = bas_(o + d * m[..., None]) < ecart; l, h = np.where(k, m, l), np.where(k, h, m)
    p = o + d * l[..., None]; p[..., 1] = y; return p
def grille():
    """Grille homologuée d'après photos : cadre qui enveloppe les joues, six montants, trois traverses, double barre au menton."""
    from forme import Piece
    p = Piece()
    E = lambda a: .0125 - .0055 * np.clip((np.abs(np.asarray(a, float)) - 20) / 23, 0, 1)
    def tige(a, y, r, ferme=False, e=0, n=7): p.tube(surface(a, y, E(a) + e), r, (.5, .5), n, ferme)
    haut = lambda a: .1335 - .0035 * (np.abs(a) / 50)**2; bas = lambda a: np.interp(np.abs(a), [0, 10, 20, 31, 42], [-.0075, -.0050, .0045, .0170, .0300]); A = 43.5
    # cadre : haut, côté qui descend vers l'avant, bas en berceau
    f = np.linspace(-1, 1, 21); L = [(A * q, haut(A * q)) for q in f] + [(A - 4 * t, haut(A) + (bas(A - 4) - haut(A)) * t) for t in np.linspace(.12, .90, 7)] + [((A - 4) * q, bas((A - 4) * q)) for q in np.linspace(1, -1, 21)] + [(-A + 4 * t, haut(A) + (bas(A - 4) - haut(A)) * t) for t in np.linspace(.90, .12, 7)]
    tige([q[0] for q in L], [q[1] for q in L], .0029, True)
    cote = lambda y: A - 4 * np.clip((haut(A) - y) / (haut(A) - bas(A - 4)), 0, 1)
    for y0, dy in ((.1000, .0), (.0670, -.0025), (.0330, -.0060)):
        a = np.linspace(-1, 1, 19); y = y0 + dy * (1 - a * a); m = cote(y0) if y0 > .035 else 37.; tige(a * m, y, .0022)
    for a0 in (6., 19.5, 32.5):
        for s in (1, -1): y = np.linspace(haut(a0), bas(a0), 11); tige(np.full(11, s * a0), y, .0022, e=.0022)
    tige(np.linspace(-21, 21, 11), bas(np.linspace(-21, 21, 11)) + .0085, .0020)
    return p.fini()
PIECE = dict(masque=(masque_f, (-.135, -.125, -.085), (.135, .245, .205), .0026, 11000, masque_c, (1000, 1000)))
if __name__ == '__main__':
    import pickle; q = grille(); pickle.dump(q, open(f'{OUT}/grille.pkl', 'wb')); print(len(q['v']), len(q['t']), q['v'].min(0), q['v'].max(0))
