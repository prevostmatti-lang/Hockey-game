"""Patin de gardien (origine à la cheville, glace à y = -0,17) et bas de jambe (origine au genou)."""
from outils import *
from pieces import chaussure, bas_f, profil, COU
SOL = -.1702; dy = .185 - .1702; SEM = SOL + .083; ZK = .86
def dans(X): Y = np.array(X, float); Y[..., 1] -= dy; Y[..., 2] /= ZK; return Y        # repère du patin du joueur, un peu raccourci
SUP = [(-.083, SEM + .004), (.150, SEM + .004), (.166, SEM - .012), (.184, SOL + .026), (.170, SOL + .011), (-.078, SOL + .011), (-.096, SOL + .030), (-.080, SEM - .012)]
JOURS = ((.000, .034), (.092, .040))
def patin_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); Y = dans(X); d = chaussure(Y) - .003
    tige = smax(cap(X, (0, -.060, -.046), (0, .070, -.032), .041, .036), y - .066 - .35 * (z + .034), .012); d = smin(smax(d, y - .066 - .35 * (z + .034), .010), tige, .016)     # tige montante, coupée net au-dessus de la cheville
    d = smin(d, smax(chaussure(Y) - .0075, y - SEM - .030 - .05 * sm(z, .10, .16), .004), .003)                                                                      # coque dure autour du pied
    la = .0085 + .010 * sm(y, SEM - .030, SEM); s = smax(profil(X, SUP), ax - la, .004)
    for z0, l in JOURS: s = smax(s, -bloc2(z - z0 - .25 * (y - SEM + .03), y - SEM + .036, l, .0135, .012), .003)
    d = smin(d, s, .003); lame = np.maximum(np.maximum(ax - .0027, np.maximum(SOL + 1.6e-3 * ((z - .045) / .14)**4 + .016 * np.clip((abs(z - .043) - .118) / .030, 0, 1)**2 - y, y - SOL - .016)), abs(z - .043) - .146); d = np.minimum(d, lame)
    if fin:
        for p in COU: q = p * [1, 1, ZK] + A_(0, dy, 0); d = np.minimum(d, np.minimum(cap(X, q + A_(.026, -.003, -.003), q + A_(-.026, .010, -.003), .0034), cap(X, q + A_(-.026, -.003, -.003), q + A_(.026, .010, -.003), .0034)))
        d = d + joint(y - SEM - .031 - .05 * sm(z, .10, .16), .0014, .002) + joint(y - SEM, .0012, .002) + joint(z + .02 - .4 * (y - SEM), .0014, .0016) * (y > SEM + .032) + cuir(X, 80)
        for v in np.arange(-.07, .15, .03): d = d - .0014 * (1 - sm(np.hypot(z - v, y - SEM + .006), .0022, .0032)) * (ax > .008)
    return d
def patin_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; lac = np.min([np.minimum(cap(X, p * [1, 1, ZK] + A_(.026, dy - .003, -.003), p * [1, 1, ZK] + A_(-.026, dy + .010, -.003), .0034), cap(X, p * [1, 1, ZK] + A_(-.026, dy - .003, -.003), p * [1, 1, ZK] + A_(.026, dy + .010, -.003), .0034)) for p in COU], 0)
    c = peins(NOIR * 1.35, (aa(SEM + .031 + .05 * sm(z, .10, .16) - y), NOIR * 1.0), (bande(y - SEM - .031 - .05 * sm(z, .10, .16), .002, .005) * (z < .1), GRIS), (aa(.0006 - lac), BLANC * .95), (aa(SEM + .001 - y), BLANC * .97))
    vi = np.min([np.hypot(z - v, y - SEM + .006) for v in np.arange(-.07, .15, .03)], 0) < .003; la = aa(SOL + .0135 - y); c = peins(c, (vi * (y < SEM) * 1., ACIER * .7), (la, hexa('c4cad1'))); c = usure(X, c, 80, .5); return c, np.where(la > .5, .88, np.where(y < SEM, .55, np.where(y < SEM + .03, .62, .34)))
KM = .80
def mollet_f(X, fin): return bas_f(np.asarray(X) / [KM * .80, KM * 1.12, KM * .80], fin) * KM * .80
def mollet_c(X, n, cr):
    y = X[..., 1]; c = peins(hexa('16285a'), (aa(y + .035), NOIR * 1.3)); return c * (1 + .04 * bruit3(X, .025, 8))[..., None], np.where(y > -.035, .3, .1)
PIECE = dict(patin=(patin_f, (-.075, -.180, -.115), (.075, .130, .200), .0027, 5200, patin_c, (640, 640)),
             mollet=(mollet_f, (-.085, -.370, -.090), (.085, .130, .095), .0040, 900, mollet_c, (300, 300)))
