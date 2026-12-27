"""Bouclier (main droite : le manche passe à l'origine, en diagonale) et mitaine (main gauche : +x côté pouce, +y vers le bout des doigts, +z vers le tireur)."""
from outils import *
from jambiere import cuir_blanc
# ---------- bouclier : dessin relevé sur la planche ----------
M_ = np.array([.515, .857, 0]); N_ = np.array([-.857, .515, 0])  # axe du manche dans la main, et travers de la main
def planche_z(x, y): return .076 - .95 * np.clip(y - .13, 0, 1)**2 * 2.2 - .9 * x * x - 1.3 * np.clip(-.10 - y, 0, 1)**2
B_BLEU = [(0.1287, -0.2048), (0.1446, -0.1528), (-0.0923, 0.1421), (-0.0959, 0.0792), (-0.0214, -0.0168), (-0.0144, -0.0544), (0.0667, -0.1752)]
B_NOIR = [(-0.0236, -0.0054), (-0.0512, -0.1747), (-0.0395, -0.1783), (0.0, -0.0397)]
B_HAUT = [(0.119, -0.1201), (0.0973, -0.075), (0.0211, 0.0129)]
BP = (B_BLEU, B_NOIR, B_HAUT)
def doigts(X, fin):
    """Main gantée fermée sur le manche."""
    q = np.stack([X @ N_, X @ M_, X[..., 2]], -1); d = np.full(X.shape[:-1], 9.)
    for i, (m, g) in enumerate(((-.040, .95), (-.013, 1.), (.014, 1.), (.041, .95))):
        P = [(-.034, m, .030), (-.036, m, -.004), (-.020, m, -.031 * g), (.010, m, -.033 * g), (.028, m, -.012), (.022, m, .010)]; r = (.0150, .0150, .0148, .0140, .0128, .0115)
        for a, b, ra, rb in zip(P[:-1], P[1:], r[:-1], r[1:]): d = smin(d, cap(q, a, b, ra, rb), .003 if fin else .006)
    d = smin(d, smin(cap(q, (.040, -.052, .036), (.036, -.058, .0), .019, .018), cap(q, (.036, -.058, .0), (.010, -.060, -.030), .018, .014), .005), .004)  # pouce
    return smin(d, bloc(q, (.0, .0, .040), (.052, .062, .018), .014), .012)
def bouclier_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; w = np.interp(y, [-.18, -.10, .05, .16, .25], [.094, .098, .100, .097, .089]); zf = planche_z(x, y); e = .034; r = .013
    qx, qz = abs(x) - (w - r), abs(z - (zf - e / 2)) - (e / 2 - r); d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
    d = smax(smax(d, y - .232 + 1.6 * np.clip(abs(x) - .045, 0, 1)**2 * 2, .016), -.166 - y + 1.6 * np.clip(abs(x) - .055, 0, 1)**2 * 2, .016)
    aile = bloc(X, (.097, -.055, .028), (.011, .085, .036), .010); d = smin(d, aile, .008)                                                                 # retour qui protège les doigts
    d = smin(d, doigts(X, fin), .004)
    R1, R2 = np.interp(y, [.05, .10, .21], [.044, .050, .062]), np.interp(y, [.05, .10, .21], [.036, .040, .050]); t = (np.hypot((x + .012) / R1, (z + .010) / R2) - 1) * .046  # manchette
    d = smin(d, smax(smax(t, -(t + .010), .004), smax(.055 - y, y - .118 + .2 * (z + .05), .004), .005), .004)
    if fin:
        av = sm(z - zf, -.022, -.010) * (n_plan(x, y, w))
        for P in BP: q, s = contour(x, y, P); d = d + av * joint(q, .0016, .0020) - av * couture(q, s, .004, .0042) - av * .0016 * (1 - np.exp(-np.maximum(-q, 0) / .008))
        b = np.maximum(abs(x) - w + .013, np.maximum(y - .219, -.153 - y)); d = d + joint(b, .0014, .0022) * sm(z - zf, -.03, -.015)            # bordure roulée
        d = d + joint(z - zf + .034, .0014, .002) + cuir(X, 3) * av + trame(X, .0022, .00014) * (z < .025)
        d = d + creux(abs(y - .13), .0022, .0026) * (z < .02) 
    return d
n_plan = lambda x, y, w: np.ones(x.shape)
def bouclier_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; w = np.interp(y, [-.18, -.10, .05, .16, .25], [.094, .098, .100, .097, .089]); zr = z - planche_z(x, y); av = sm(zr, -.020, -.012); pl = sm(zr, -.036, -.032)
    c = peins(np.broadcast_to(NOIR * 1.35, x.shape + (3,)), (bande(y, .03, .30) * (z < .02), BLEU), (bande(y, .106, .30) * (z < .02) * (z < planche_z(x, y) - .04), BLANC)); bl = cuir_blanc(X, 2); c = np.where((pl > .5)[..., None], bl, c)
    for P, col in zip(BP, (BLEU,) * 3): q, s = contour(x, y, P); c = peins(c, (aa(-q) * av, col), (fil_m(q, s, .004, .0042) * av * .8, CREME))
    b = np.maximum(abs(x) - w + .013, np.maximum(y - .219, -.153 - y)); c = peins(c, (aa(-n[..., 2] - .3, .2) * bande(X @ M_, -.055, .055) * (z < -.005) * .85, hexa('b4b0a6')), (bande(y, .30, .31), BLANC))
    c = usure(X, c, 3, 1.15 * av + .2); return c, np.where(av > .5, .50 + .05 * bruit3(X, .02, 46), .2)
# ---------- mitaine : relevée sur planches/gardien.png, vue du tireur ; +x vers le corps, +y en haut. La main entre par l'arrière (0.045, 0.01, -0.05). ----------
CP, RP = A_(-.074, .058, .046), A_(.098, .100, .138)       # la poche, sous le filet
def poche(X):
    d = smin(ell(X, (-.004, -.012, .050), (.094, .112, .088)), ell(X, (-.066, -.082, .050), (.096, .104, .080)), .030); return smin(d, ell(X, CP, RP), .045)
def bord_z(x, y): return .044 + .050 * sm(-x - .3 * np.clip(y, -.1, .12), .055, .165) + .030 * sm(y, .06, .15) * sm(-x, -.02, .04) + .014 * sm(-y, .10, .18)     # le haut et l'extérieur avancent en visière
def boudin(X): return np.hypot(poche(X) + .008, X[..., 2] - bord_z(X[..., 0], X[..., 1]))
D3 = A_(-.02, .30, -.95) / np.linalg.norm([.02, .30, .95]); D1 = np.cross(D3, [.36, .93, 0]); D1 /= np.linalg.norm(D1); D2 = np.cross(D1, D3)
def vise(X): q = X - CP; w = q @ D3; k = np.where(w > .02, w, .02); return (q @ D1) / k, (q @ D2) / k, w    # visée depuis le centre de la poche
FU, FV = .62, .52
def fenetre(X): u, v, w = vise(X); return np.where(w > .02, bloc2(u, v, FU, FV, .22) * .125, .1)
PAN = [(.178, .092), (.150, -.050), (.142, -.054), (.076, -.066), (.098, .010), (.076, .084)]               # grand pan du poignet
A_BLEU = [(.074, .110), (.099, .006), (.134, -.080), (.158, -.080), (.166, -.044), (.130, .024)]
A_NOIR = [(.098, .002), (.133, -.082), (.060, -.092)]
def pz(x, y): return .046 - .30 * np.clip(x - .06, 0, 1) - 1.2 * np.clip(x - .06, 0, 1)**2
def plaque(X):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; q, _ = contour(x, y, PAN); q = q - .018; e = np.clip(1 + q / .020, 0, 1); h = .0135 * np.sqrt(np.clip(1 - e**3, 0, 1)) + .0008; k = z - pz(x, y); return np.where(q > 0, np.hypot(q, k), np.maximum(q, (abs(k) - h) * .85)) - .002, q
HB = A_(.045, .012)
def manche(X): x, y, z = X[..., 0], X[..., 1], X[..., 2]; g = 1 + 1.1 * np.clip(-.07 - z, 0, 1); return (np.hypot((x - HB[0]) / (.064 * g), (y - HB[1] - .10 * np.clip(-.05 - z, 0, 1)) / (.060 * g)) - 1) * .060
CAP = lambda y, z: np.hypot((y + .040) / .088, (z + .030) / .062) - 1        # grande coque ronde du côté extérieur
HEXA = [(.052, -.082), (.052, -.020), (.082, .000), (.122, -.012), (.128, -.060), (.096, -.092)]
def exterieur(x, y, z): return sm(-x - .15 * z, .040, .062)
def mitaine_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; b = poche(X); bz = bord_z(x, y); ligne = z - bz; k = .003 if fin else .006; ex = exterieur(x, y, z)
    cp = CAP(y, z) * .062; hx, _ = contour(y, z, HEXA); ep = .013 + ex * (.0085 * sm(-cp, -.002, .008) + .0085 * sm(-hx, -.002, .006)) + .010 * sm(-ligne, -.050, -.034) * sm(poche_haut(x, y), 0, .03)
    d = smax(smax(-(b + .012), b - ep, .004), ligne, .005); fe = fenetre(X); d = np.maximum(d, -fe)
    d = smin(d, np.maximum(abs(fe) - .0070, abs(b - .001) - .0125) - .001, .003); r = .0105 + .0045 * poche_haut_s(x, y); d = smin(d, boudin(X) - r, .003 if fin else .004)
    pl, q = plaque(X); d = smin(d, pl, .006); m = manche(X); d = smin(d, smax(smax(m, -(m + .011), .004), smax(z + .064, -.168 + .25 * y - z, .008), .005), k)
    d = smin(d, bloc(X, (.050, .132, .012), (.052, .020, .034), .012, R_haut), .006)                                                                      # plaquette lacée au-dessus du pouce
    if fin:
        s = np.arctan2(x + .05, y + .02) * .13; nr = 1 - poche_haut_s(x, y); d = d - .0014 * aa(.0145 - boudin(X), .002) * lacet(s, b) * nr
        ded = (b < -.007) * (b > -.02) * (fe > .008); t = (x + .055) + .34 * (y + .06) + .9 * (y + .06)**2; bas = sm(-(y + .012 + .55 * (x + .05)), -.004, .010)
        d = d + ded * bas * .0030 * (.5 + .5 * np.cos(t * 2 * np.pi / .0195))**4 + ded * .0022 * bosse(y + .012 + .55 * (x + .05), .0017)                                      # gouttières des doigts
        for r0 in (.074, .087): e = np.hypot(x + .055, y - .02) - r0; d = d + ded * (x > -.02) * (.0022 * bosse(e, .0015))
        d = d + ex * (.0030 * bosse(cp, .0020) + .0030 * bosse(hx, .0020)) * (b > 0) + .0030 * bosse(ligne + .040, .0022) * (b > 0) * (1 - (pl < .003))
        for v in (-.115, -.02, .09): d = d + .0030 * bosse(y - v + .3 * (x + .1), .0022) * (ligne > -.040) * (b > -.002) * (x < -.03)
        d = d + ex * .0024 * bosse(y + .055 + .6 * (z + .03), .0018) * (cp < 0) * (b > 0)
        av = (z > pz(x, y)) * (q < .004) * (pl < .004)
        for P in (A_BLEU, A_NOIR): e, _ = contour(x, y, P); d = d + av * joint(e, .0012, .0016)
        d = d + av * joint(q + .008, .0014, .0022); d = d + cuir(X, 6)
        th = np.arctan2(x - HB[0], y - HB[1]); d = d + (z < -.035) * (m > -.003) * (joint(z + .160 - .25 * y, .0014, .0024) + joint(z + .098 - .25 * y, .0016, .0030) + joint((abs(th) - 1.15) * .06, .0016, .003))
    return d
_c, _s = np.cos(.25), np.sin(.25); R_haut = np.array([[_c, _s, 0], [-_s, _c, 0], [0, 0, 1]])
def poche_haut(x, y): return y + .02 - .55 * (x + .16)                     # > 0 : bord haut et extérieur, gros bourrelet blanc ; < 0 : lobe des doigts, bord lacé noir
def poche_haut_s(x, y): return np.maximum(sm(poche_haut(x, y), -.03, .0), sm(x, .030, .046) * sm(y, -.075, -.055))
def lacet(s, b): return np.clip(2.4 * np.cos((s + .3 * b) * 2 * np.pi / .0120) - .9, 0, 1)
def mitaine_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; b = poche(X); bz = bord_z(x, y); ligne = z - bz; c = cuir_blanc(X, 6); ex = exterieur(x, y, z); fe = fenetre(X); nr = 1 - poche_haut_s(x, y); r = .0105 + .0045 * (1 - nr); bd = aa(r + .0012 - boudin(X)); pl, q = plaque(X)
    ded = (b < -.006) * (b > -.03) * (1 - bd); prof = np.clip((bz - z) / .13, 0, 1); c = peins(c, (ded * (.06 + .34 * prof**1.3), hexa('6a665f'))); av = (z > pz(x, y) - .004) * (q < .004) * (pl < .004) * 1.
    dh = (b > -.002) * (1 - av) * (1 - bd); cp = CAP(y, z) * .062; e = y + .040 + .55 * (z + .03); c = peins(c, (dh * ex * (cp < -.001) * bande(e, -.004, .034), BLEU), (dh * ex * (cp > .003) * bande(y - .058 + .3 * z, -.012, -.004), BLEU))
    for P, col in ((A_BLEU, BLEU), (A_NOIR, NOIR * 1.2)): e, _ = contour(x, y, P); c = peins(c, (av * aa(-e) * aa(-q - .008), col))
    m = manche(X); th = np.arctan2(x - HB[0], y - HB[1]); pg = (z < -.060) * (m > -.004) * (m < .004) * (b > .010); f_ = z + .160 - .25 * y; c = peins(c, (pg * aa(f_) * aa(abs(abs(th) - 1.15) * .06 - .004) * aa(abs(z + .098 - .25 * y) - .0045), BLEU), ((m < -.004) * (m > -.02) * (z < -.03) * (b > .0), NOIR * 1.5))
    fr = (abs(fe) < .0088) * (abs(b - .001) < .0165) * (1 - bd); lc = lacet(np.arctan2(x + .05, y + .02) * .13, b); c = peins(c, (fr * 1., NOIR * 1.2), (bd * nr, NOIR * 1.2), (bd * nr * aa(lc - .5, .3) * .35, hexa('8a8880')))
    ln = (b > .002) * aa(.0035 - abs(ligne + .012 + .003 * np.sin(np.arctan2(x + .05, y + .02) * 60))) * (1 - nr) * (1 - av) * (x < .0); c = peins(c, (ln * (1 - bd), NOIR))                                    # lacet noir au dos du bourrelet
    tp = X @ R_haut - A_(.050, .132, .012) @ R_haut; pt = (abs(tp[..., 1]) < .024) * (abs(tp[..., 0]) < .05) * (tp[..., 1] < -.004) * (tp[..., 2] > .025); c = peins(c, (pt * aa(np.sin(tp[..., 0] * 700 + tp[..., 1] * 250) + .1, .3) * .9, NOIR))
    om = ded * bosse(np.hypot(x + .055, y - .02) - .080, .012) * (x > -.02) * .10; c = c * (1 - om)[..., None]; c = usure(X, c, 6, .6); return c, np.where(fr + bd * nr > .5, .28, .46 - .16 * ded)
def filet():
    """Filet de la poche : vrais lacets noirs tendus dans la fenêtre du fond, on voit à travers."""
    from forme import Piece
    p = Piece()
    def P(u, v, dh=0):
        d = D3 + np.multiply.outer(u, D1) + np.multiply.outer(v, D2); a, b = np.zeros(len(d)), np.full(len(d), .25)
        for _ in range(28): m = (a + b) / 2; k = poche(CP + d * m[:, None]) < .0 + dh; a, b = np.where(k, m, a), np.where(k, b, m)
        return CP + d * a[:, None]
    t = np.linspace(-1, 1, 11); onde = np.sin(np.arange(11) * np.pi / 2) * .0020; U, V = FU + .03, FV + .03
    def brin(a, b, r, s=0): p.tube(P(a[0] + (b[0] - a[0]) * (t + 1) / 2, a[1] + (b[1] - a[1]) * (t + 1) / 2, s * onde), r, (.5, .5), 5, False)
    for u in (-.46, -.28, -.09, .09, .28, .46): brin((u, -V), (u * .92, V), .0030)
    for v in np.linspace(-.44, .44, 8): brin((-U, v - .05), (U, v + .05), .0025, 1); brin((-U, v + .05), (U, v - .05), .0025, -1)
    return p.fini()
PIECE = dict(bouclier=(bouclier_f, (-.125, -.19, -.075), (.125, .262, .095), .0030, 6000, bouclier_c, (800, 800)),
             mitaine=(mitaine_f, (-.200, -.215, -.215), (.215, .185, .130), .0033, 12000, mitaine_c, (1000, 1000)))
if __name__ == '__main__':
    import pickle; q = filet(); pickle.dump(q, open(f'{OUT}/filet.pkl', 'wb')); print(len(q['v']), len(q['t']), q['v'].min(0), q['v'].max(0))
