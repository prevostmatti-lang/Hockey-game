"""Jambière droite : +x vers l'extérieur, +y du pied au genou, +z devant. Section en U : âme devant, flancs épais, la jambe dans le creux (z = -.10)."""
from outils import *
_y = [0, .06, .11, .165, .24, .40, .50, .62, .72, .82]
_l = lambda T: (lambda y: (np.interp(y - .016, _y, T) + 2 * np.interp(y, _y, T) + np.interp(y + .016, _y, T)) / 4)
Wj = _l([.122, .134, .141, .143, .145, .150, .153, .151, .147, .138]); Xc = lambda y: np.interp(y, [0, .5, .82], [0, .002, .012])
Zf = _l([.104, .086, .058, .030, .030, .052, .066, .056, .032, .000])    # vue de côté : le bas part vers l'avant, le genou bombe, la cuisse recule
Fl = _l([.050, .072, .098, .108, .110, .118, .122, .100, .070, .048])    # profondeur des flancs
LP = .825; CASS = .150; ROUL = (.412, .480, .548, .613)
# grands aplats effilés, vus de face
GRAND = [(.092, .590), (.060, .540), (-.040, .370), (.036, .225), (.078, .172), (.086, .41)]
NOIRE = [(-.040, .370), (-.080, .310), (.025, .175), (.036, .225)]
POINTE = [(.090, .745), (.056, .614), (.090, .614)]
LOSANGE = [(-.010, .208), (-.088, .127), (.018, .018), (.022, .092), (.062, .135)]
PANS = ((GRAND, BLEU), (NOIRE, NOIR * 1.25), (POINTE, BLEU), (LOSANGE, BLEU))
# flanc extérieur : (recul depuis la face avant, hauteur)
FL1 = [(.058, .830), (.052, .74), (.049, .62), (.050, .475), (.116, .350), (.114, .42), (.100, .50), (.086, .62), (.074, .74), (.068, .830)]
FL2 = [(.056, .425), (.116, .270), (.116, .150), (.086, .012), (.056, .012), (.074, .150), (.072, .240)]
SANG = ((.225, .089), (.318, .099))
def mollet(x, z, y): xm = np.interp(y, [.10, .40], [.034, 0]); zc = -.098 + .02 * sm(y, .2, .42) - np.interp(y, [.10, .32], [.040, 0]); return np.hypot((x - xm) * .92, z - zc), np.arctan2(abs(x - xm), z - zc), zc     # les plaques suivent la jambe, qui part vers le patin
def f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; w, xc, zf, fl = Wj(y), Xc(y), Zf(y), Fl(y); u = x - xc; au = abs(u); am = 1 if fin else .7; k = .003 if fin else .007
    haut = LP - 1.7 * np.clip(abs(x - .020) - .025, 0, 1)**2; cass = y - CASS - .05 * au
    # âme, un peu en retrait entre les deux rouleaux
    r = .018; zs = zf - .011; ep = .052; qx, qz = au - (w - r), abs(z - (zs - ep / 2)) - (ep / 2 - r); d = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
    # rouleau extérieur : gros boudin d'un bout à l'autre ; bourrelet intérieur plus fin
    ext = bloc2(u - (w - .028), z - (zf - .026), .0290, .029, .025); inte = bloc2(u + (w - .021), z - (zf - .026), .0215, .027, .020); d = smin(smin(d, ext, k), inte, k)
    # flancs qui enveloppent la jambe
    fe = bloc2(u - (w - .017), z - (zf - fl / 2 - .012), .0155, fl / 2, .012); fi = bloc2(u + (w - .016), z - (zf - fl / 2 - .010), .0145, fl / 2, .012); fi = smax(fi, y - .60, .02); d = smin(smin(d, fe, .004), fi, .004)
    d = smax(d, y - haut, .022); d = smax(d, .004 + .9 * np.clip(au - .07, 0, 1)**2 * 2.5 - y, .012)
    devant = sm(z - zf, -.050, -.030); coeur = sm(w - .058 - np.maximum(u, 0), -.003, .008) * sm(w - .044 + np.minimum(u, 0), -.003, .008) * devant
    for a, b in zip(ROUL[:-1], ROUL[1:]): t = np.clip((y - a) / (b - a), 0, 1); d = d - am * coeur * .0165 * np.clip(4 * t * (1 - t), 0, 1)**.42 * (t > 0) * (t < 1)
    d = d + am * .0125 * bosse(cass, .0050 if fin else .010) * sm(z - zf, -.10, -.06)                       # la cassure du pied traverse tout
    # bloc de genou à l'intérieur, plaques du mollet
    d = smin(d, bloc(X, (-.100, .470, -.092), (.030, .078, .038), .018), .006); rr, a, zc = mollet(x, z, y)
    for y0, h, R_, e in ((.236, .080, .078, .0115), (.374, .060, .087, .0130)):
        q = np.stack([np.maximum(abs(rr - R_) - e + .006, 0), np.maximum(abs(y - y0 + .02 * np.cos(a)) - h + .014, 0), np.maximum((np.where(x > np.interp(y, [.10, .40], [.034, 0]), a, a + 1.7) - 3.0) * R_ + .012, 0)], -1); pl = np.linalg.norm(q, axis=-1) - np.array([.010]); d = smin(d, np.maximum(pl, (.8 - a) * R_), .003)
    for y0, R1 in SANG: d = smin(d, np.maximum(np.maximum(abs(rr - R1) - .0045, abs(y - y0 - .010 * np.cos(a)) - .0135) - .001, (1.05 - a) * R1), .0015)
    rk = np.hypot(x * .74, z + .070)
    for y0 in (.505, .560): d = smin(d, np.maximum(np.maximum(abs(rk - .101) - .0042, abs(y - y0 - .06 * (x)) - .0125) - .001, (1.72 - np.arctan2(abs(x), z + .070)) * .1), .0015)
    if fin:
        for P, _ in PANS: q, s = contour(x, y, P); d = d + devant * (joint(q, .0011, .0016) - .45 * couture(q, s, .0034, .0034))
        for v in (w - .057, -w + .043): d = d + devant * joint(u - v, .0020, .0026)
        for v in (w - .064, -w + .050): d = d - devant * .5 * couture(np.full(x.shape, .0) + abs(u - v) + .0042, y, .0042, .0034)
        for y0 in ROUL: d = d + coeur * (.0020 * bosse(y - y0, .0016)) + coeur * .00035 * bruit3(X * [1, .25, 1], .013, 70) * bosse(y - y0, .012)  # le cuir fronce près des coutures
        d = d + .0034 * bosse(y - .414 + .04 * u, .0019) * sm(u, w - .058, w - .052) * sm(z - zf, -.075, -.055)                                 # le gros rouleau se casse au genou
        d = d + devant * coeur * .0017 * (bosse(u + .052, .0016) + bosse(u - .012, .0016)) * (y > .20) * (y < ROUL[0] - .004) 
        cote = sm(au, w - .010, w - .004); tz = zf - z; d = d + cote * joint(tz - .053, .0018, .0030) + cote * joint(fl - .008 - tz, .0014, .0022)
        yr = (y % .043) - .0215; e = np.hypot(yr, tz - fl + .016); d = d - cote * (y > .04) * (y < .70) * .0017 * (1 - sm(e, .0030, .0042))    # rivets des flancs
        bas = y - .004 - .9 * np.clip(au - .07, 0, 1)**2 * 2.5; d = d + joint(bas - .013, .0013, .0022)                                       # bordure du bas, œillets et lacet
        for v in np.arange(-.105, .12, .035): e = np.hypot(x - v, bas - .024); d = d + devant * (.0030 * (1 - sm(e, .0026, .0040)) - .0009 * bosse(e - .0052, .0012))
        d = d + cuir(X, 1) + .00012 * bruit3(X * [1, .4, 1], .007, 71)
        for y0, R1 in SANG: d = d - .0032 * boucle(x - .046, y - y0) * (z < zc)
        for y0 in (.505, .560): d = d - .0032 * boucle(x - .050, y - y0 - .06 * x) * (z < -.1)
    return d
def boucle(a, b): e = np.maximum(abs(a) - .012, abs(b) - .013); return np.maximum(aa(.0032 - abs(e + .003)), aa(.0016 - abs(a)) * (abs(b) < .012))
def cuir_blanc(X, g):
    """Cuir blanc qui a servi : voile gris, marbrures fines, traces noires de palet."""
    n = bruit3(X, .060, 72 + g); v = abs(bruit3(X * [1, .45, 1] + .02 * n[..., None] * .3, .020, 73 + g)); veine = np.clip(1 - v / .16, 0, 1)**2 * np.clip(.35 + .5 * n, 0, 1)
    c = np.array(np.broadcast_to(BLANC, n.shape + (3,)), float) * (1 - .035 * np.clip(n, -1, 1.6))[..., None]; return peins(c, (veine * .30, hexa('8f8d88')))
def couleur(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; w, zf, fl = Wj(y), Zf(y), Fl(y); u = x - Xc(y); au = abs(u); devant = sm(z - zf, -.047, -.041); c = cuir_blanc(X, 0); coeur = (au < w - .046) * devant
    for P, col in PANS: q, s = contour(x, y, P); c = peins(c, (aa(-q) * devant, col))
    q, _ = contour(x + .020, y - .004, GRAND); c = peins(c, (aa(.0008 - abs(q)) * coeur * (x < .06) * (y > .20) * .30, GRIS))                                       # couture qui double le grand aplat
    cote = (au > w - .012) * (1 - devant) * (n[..., 2] < .6); tz = zf - z; ext = cote * (u > 0)
    for P in (FL1, FL2): q, s = contour(tz, y, P); c = peins(c, (ext * aa(-q), BLEU))
    yr = (y % .043) - .0215; c = peins(c, (cote * (y > .04) * (y < .70) * aa(.0036 - np.hypot(yr, tz - fl + .016)), ACIER))
    bas_ = y - .004 - .9 * np.clip(au - .07, 0, 1)**2 * 2.5; oe = np.min([np.hypot(x - v, bas_ - .024) for v in np.arange(-.105, .12, .035)], 0); c = peins(c, (devant * aa(.0042 - oe), NOIR), (devant * aa(.0016 - oe), ACIER))
    # ombre douce qui s'installe dans les coutures
    om = np.zeros(x.shape)
    for v in (w - .057, -w + .043): om = np.maximum(om, bosse(u - v, .0065) * devant)
    for y0 in ROUL: om = np.maximum(om, bosse(y - y0, .0065) * coeur)
    om = np.maximum(om, bosse(y - CASS - .05 * au, .009)); om = np.maximum(om, .7 * cote * bosse(tz - .053, .005)); c = c * (1 - .30 * om)[..., None]
    creu = (au < w - .034) * sm(-(z - zf), .056, .066); rr, a, zc = mollet(x, z, y); mol = (rr < .135) * (a > .8) * (y < .46) * (y > .13) * creu; dedans = mol * aa(-(x * n[..., 0] + (z - zc) * n[..., 2]) / np.maximum(rr, .01) - .1, .2)
    c = peins(c, (creu * (1 - mol), hexa('202227')), (dedans, hexa('2d3036')))
    s = np.zeros(x.shape); b = np.zeros(x.shape); sb = np.zeros(x.shape)
    for y0, R1 in SANG: q = aa(rr - R1 + .0030) * (rr < R1 + .012) * (au < w - .034) * bande(y - y0 - .010 * np.cos(a), -.0155, .0155) * (a > 1.) * (z < zc + .05); s = np.maximum(s, q); sb = np.maximum(sb, q * (x > -.030)); b = np.maximum(b, q * boucle(x - .046, y - y0) * (z < zc))
    rk = np.hypot(x * .74, z + .070)
    for y0 in (.505, .560): q = aa(rk - .0965) * (rk < .114) * bande(y - y0 - .06 * x, -.0145, .0145) * (z < -.055); s = np.maximum(s, q); b = np.maximum(b, q * boucle(x - .050, y - y0 - .06 * x) * (z < -.1))
    c = peins(c, (s, NOIR), (sb, BLANC * .97), (b, ACIER)); c = usure(X, c, 0, .7 * (1 - np.maximum(creu, s))); bas = np.clip(1 - y / .12, 0, 1); inte = sm(-u, w - .035, w - .01) * .08
    c = peins(c, (np.clip((bas * .16 + inte) * (1 + .7 * bruit3(X, .012, 44)), 0, .45) * (1 - creu), hexa('77746f'))); gl = np.where(b > .5, .8, np.where(s > .5, .34, np.where(creu * (1 - mol) > .5, .12, .46 + .05 * bruit3(X, .02, 45) - .15 * bas))); return c, gl
PIECE = dict(jambiere=(f, (-.175, -.01, -.215), (.180, .845, .122), .0036, 9500, couleur, (1200, 1200)))
