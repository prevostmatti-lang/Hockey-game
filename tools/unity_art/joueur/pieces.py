"""Équipement du joueur, pièce par pièce. Repères locaux (origine à l'articulation) : voir Skater.cs."""
import numpy as np
from sculpte import *
from pose import pose, tour, J, CHEVILLE, MAIN, TALON, U
SANS = '/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf'
hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
BLEU, MARINE, BLANC, NOIR, GRIS, JAUNE = map(hexa, ('0f3289', '131f3d', 'e8e9e6', '111215', '7d838c', 'f2b21c'))
def peins(base, *couches):  # couches : (masque 0…1, couleur)
    c = np.array(np.broadcast_to(base, couches[0][0].shape + (3,)), float)
    for k, col in couches: c = c * (1 - k[..., None]) + np.array(col) * k[..., None]
    return c
aa = lambda x, e=.0006: np.clip(x / e + .5, 0, 1)
bande = lambda x, a, b: aa(x - a) * aa(b - x)

# ---------- gant (main droite) : +x dos de la main, +y vers l'avant-bras, +z vers la palette ; le manche passe à l'origine ----------
DOIGTS = [(-.042, .93), (-.0145, 1.0), (.0135, 1.02), (.041, .97)]
def gant_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; k = .005 if fin else .014; Y = X.copy(); Y[..., 0] = x + 3.2 * z * z  # dos bombé
    d = bloc(Y, (.034, .046, 0), (.020, .05, .053), .018)
    for y0, h in ((.014, .0165), (.047, .0165), (.080, .0165)): d = smin(d, bloc(Y, (.054, y0, 0), (.0155, h, .053), .013), k)  # rouleaux du dos de la main
    for z0, g in DOIGTS:  # le doigt fait le tour du manche et revient toucher la paume
        P = [(.050, -.010, z0), (.030, -.036 * g, z0), (-.008, -.040 * g, z0 * .97), (-.031, -.020, z0 * .95), (-.029, .008, z0 * .93), (-.012, .024, z0 * .9)]; r = [.0158, .0160, .0155, .0150, .0142, .012]
        q = cap(X, P[0], P[1], r[0], r[1])
        for a, b, ra, rb, e in zip(P[1:], P[2:], r[1:], r[2:], (.010, .003, .010, .010)): q = smin(q, cap(X, a, b, ra, rb), e if fin else .012)
        d = smin(d, q, .003 if fin else .009)
    d = smin(d, ell(X, (.012, .058, 0), (.026, .044, .046)), .014)  # talon de la main
    pouce = smin(cap(X, (.020, .072, .040), (-.012, .050, .060), .022, .0205), cap(X, (-.013, .047, .061), (-.037, .012, .064), .0195, .0165), .003 if fin else .012); d = smin(d, pouce, .006)  # par-dessus le manche, contre l'index
    d = smin(d, ell(X, (.010, .080, 0), (.043, .040, .048)), .014)  # poignet : la manchette tourne autour
    if fin:
        for z0 in (-.028, .0, .0272): d = d + creux(z - z0, .0022, .0052) * sm(x, .036, .048) * bande(y, -.004, .098)  # les boudins sont coupés entre les doigts
        d = d + trame(X, .0021, .00012) + .0004 * bruit3(X, .012, 3)
    return d
def gant_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; R_ = np.hypot(x, y) + 1e-6; vers = -(x * n[..., 0] + y * n[..., 1]) / R_; paume = np.maximum(aa(vers - .25, .2) * (R_ < .032), aa(-n[..., 0] - .45, .3) * bande(y, .02, .12) * bande(z, -.052, .036) * (x < .01))
    c = peins(NOIR * 1.25, (bande(z, -.0275, -.0005) * aa(x - .030, .002), BLEU), (bande(z, -.0275, -.0005) * (y < 0), BLEU), (paume, hexa('b9b1a0'))); return c * (1 + .05 * bruit3(X, .02, 5))[..., None], np.where(paume > .5, .18, .42)
def manchette_f(X, fin):  # origine au poignet, +y vers le coude
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; e = np.clip((y + .01) / .125, 0, 1); rx, rz = .050 + .027 * e, .056 + .026 * e; tube = (np.hypot(x / rx, z / rz) - 1) * .052
    d = smax(smax(tube, -(tube + .011), .004), smax(-.012 - y, y - .072 - .10 * np.maximum(0, x), .004), .006)
    if fin: d = d + creux(y - .030, .003, .0045) - .003 * (.5 + .5 * np.sin(np.clip(y / .1, 0, 1) * 4 * np.pi - 1.6)) * sm(x, -.02, .03) + trame(X, .0021, .00012) + .0004 * bruit3(X, .012, 3)
    return d
def manchette_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; dedans = aa(-(x * n[..., 0] + z * n[..., 2]) / np.hypot(x, z) - .3, .1) * (y < .066 + .1 * np.maximum(0, x)); c = peins(NOIR * 1.25, (bande(y - .10 * np.maximum(0, x), -.02 + .056, .066) * aa(x + .2, .002), BLEU), (dedans, NOIR)); return c * (1 + .05 * bruit3(X, .02, 6))[..., None], .3

# ---------- casque : origine au cou, +z devant ----------
CC = A_(0, .100, .032)
def casque_f(X, fin):
    q = X - CC; q = q @ np.array([[1, 0, 0], [0, .985, -.17], [0, .17, .985]]).T; x, y, z = q[..., 0], q[..., 1], q[..., 2]; ax = abs(x); r = np.array([.103, .128, .132])
    p = q.copy(); p[..., 2] = np.where(z < 0, z * .93, z); k0 = np.linalg.norm(p / r, axis=-1); n = np.linalg.norm(p / r**2, axis=-1); d = k0 * (k0 - 1) / np.maximum(n, 1e-6)
    p2 = p * [1, .96, 1]; d = .55 * d + .45 * (((np.abs(p / r)**3.2).sum(-1) + 1e-9)**(1 / 3.2) - 1) * .118  # un peu carré, comme une vraie coque
    th = np.degrees(np.arctan2(ax, z))  # 0 devant, 180 derrière
    k = 1 if fin else .55; w = lambda v, l: np.exp(-(v / l)**2)
    haut = sm(y, .02, .06)
    d = d - k * .006 * sm(ax, .030, .036) * (1 - sm(ax, .060, .066)) * sm(y, .03, .06) * (1 - sm(z, .05, .085))          # deux nervures du dessus
    d = d - k * .005 * (1 - sm(ax, .012, .017)) * sm(y, .02, .05) * (1 - sm(z, -.01, .06))                               # nervure centrale
    d = d - k * .006 * sm(-z, .035, .05) * (1 - sm(y, .03, .042)) * sm(y, -.06, -.045)                                   # coque arrière rapportée
    bas = np.interp(th, [0, 48, 62, 78, 100, 116, 135, 180], [.016, .016, -.002, -.045, -.05, -.045, -.082, -.09])      # bord bas : deux doigts au-dessus des sourcils, oreilles couvertes, nuque
    dd = smax(d, bas - y, .006)
    if fin:
        dd = dd + creux(y - np.interp(th, [0, 70, 92, 110, 180], [.2, .2, .012, .034, .046]), .0016, .004)                 # joint entre les deux coques
        dd = dd + creux(ax - .047, .0016, .0) + creux(ax - .024, .003, .003) * sm(y, .03, .06)
        for a, y0, la, ly in ((26, .098, .017, .0055), (158, .075, .02, .006), (158, .055, .02, .005), (120, .078, .016, .006), (72, .072, .016, .0055)):  # aérations
            u = np.radians(a); e = (th - a) / 57.3 * .11; trou = np.maximum(abs(e) - la, abs(y - y0 - .25 * e) - ly); dd = dd + .0085 * np.clip(-trou / .002 + .3, 0, 1) * (ax > .008)
        for a, y0 in ((72, .035), (100, .03), (135, .008), (166, -.02)): e = np.hypot((th - a) / 57.3 * .11, y - y0); dd = dd + .0016 * w(e - .0055, .0012) - .0012 * (1 - sm(e, .003, .005))   # vis
        dd = dd + creux(y - bas - .006, .0012, .0012)
    dedans = d + .013
    if fin: dedans = dedans + creux((th % 36) - 18, 2.2, .004) + creux(y - .035, .003, .004)  # mousses
    return smax(dd, -dedans, .003)
def casque_c(X, n, cr):
    q = X - CC; q = q @ np.array([[1, 0, 0], [0, .985, -.17], [0, .17, .985]]).T; dedans = (q * n).sum(-1) < 0; y, z, ax = q[..., 1], q[..., 2], abs(q[..., 0]); th = np.degrees(np.arctan2(ax, z)); trou = np.clip((cr - .0045) / .002, 0, 1); vis = sum(np.hypot((th - a) / 57.3 * .11, y - y0) < .0052 for a, y0 in ((72, .035), (100, .03), (135, .008), (166, -.02))) > 0
    c = peins(NOIR, (trou, NOIR * .4), (vis * .8, hexa('b9bfc7')), (dedans * 1., hexa('4a4e57'))); return c, np.where(dedans, .15, np.where(trou > .5, .2, .86))

# ---------- jambe : bas de laine sur le protège-tibia ; origine au genou, cheville à (0, -.42, -.02) ----------
def bas_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]
    d = cap(X, (0, .07, .005), (0, -.02, .012), .084, .083); d = smin(d, cap(X, (0, -.04, .014), (0, -.37, -.010), .078, .047), .03); d = smin(d, ell(X, (0, -.14, -.026), (.078, .13, .060)), .03)  # mollet
    d = smin(d, ell(X, (0, .0, .046), (.056, .066, .042)), .022); d = smin(d, bloc(X, (0, -.2, .052), (.036, .16, .018), .016), .025)                                                      # genouillère et tibia
    d = smax(d, -.385 - y, .01); d = smax(d, y - .115, .02)
    pli = lambda y0, h, a, l=.011: h * np.exp(-((y - y0 - a * x - .012 * np.sin(z * 34 + y0 * 50)) / l)**2)
    k = 1 if fin else .5; d = d - k * (pli(-.335, .0055, .25) + pli(-.30, .004, -.3) + pli(-.362, .005, .1) + pli(-.075, .0035, .25, .014) + pli(-.255, .0025, .35, .012)) * (.65 + .35 * np.sin(np.arctan2(x, z) * 2 + 1))
    if fin:
        a = np.arctan2(x, z) * .062; d = d - .0005 * abs(np.sin(a * np.pi / .0046)) - .00012 * np.sin(y * 2 * np.pi / .003)   # côtes du tricot
        for y0 in (-.045,): d = d + .0016 * np.exp(-((y - y0 + .02 * x) / .012)**8)      # tours de ruban
        d = d + .0009 * bruit3(X, .03, 7)
    return d
def bas_c(X, n, cr):
    x, y = X[..., 0], X[..., 1]; c = peins(BLEU, (bande(y, -.108, -.072), BLANC), (bande(y, -.176, -.140), BLANC)); r = np.max([np.exp(-((y - y0 + .02 * x) / .012)**8) for y0 in (-.045,)], 0)
    return c * (1 + .04 * bruit3(X, .025, 8))[..., None] * (1 - .1 * r)[..., None] + .05 * r[..., None], .1 + .5 * r

# ---------- patin : origine à la cheville, glace à y = -CHEVILLE ----------
SOL = -CHEVILLE; SEM = SOL + .083  # dessous de la chaussure
PENTE = np.array([[1, 0, 0], [0, .89, -.456], [0, .456, .89]])  # 27° vers l'avant
def profil(X, P):  # distance signée à un contour vu de côté, points (z, y)
    P = np.array(P, float); z, y = X[..., 2], X[..., 1]; d = np.full(z.shape, 9.); dedans = np.zeros(z.shape, bool)
    for (a, b), (c, e) in zip(P, np.roll(P, -1, 0)):
        u, v = c - a, e - b; t = np.clip(((z - a) * u + (y - b) * v) / (u * u + v * v), 0, 1); d = np.minimum(d, np.hypot(z - a - t * u, y - b - t * v)); k = (b > y) != (e > y)
        dedans ^= k & (z < (c - a) * (y - b) / np.where(e == b, 1e-9, e - b) + a)
    return np.where(dedans, -d, d)
cote_ = lambda P: [((a - 42) * .00114 - .086, (245 - b) * .00114 + SEM) for a, b in P]  # contours relevés sur la planche des patins
BOTTE = cote_([(52, 236), (45, 222), (44, 185), (52, 150), (63, 118), (72, 84), (84, 74), (143, 72), (150, 108), (172, 142), (200, 168), (232, 184), (262, 196), (294, 202), (309, 217), (312, 238), (306, 246), (180, 246)])
TENDON = cote_([(66, 122), (70, 82), (62, 30), (68, 22), (84, 34), (84, 58), (80, 84), (92, 120)])
def chaussure(X):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; h = y - SEM
    w = np.interp(z, [-.11, -.05, .03, .11, .17, .21], [.034, .043, .046, .056, .053, .038]); haut = np.interp(h, [0, .03, .10, .16, .21], [0, 0, .002, .008, .010]) * sm(-z, -.09, -.02); w = w + haut - .006 * (1 - sm(h, .0, .02)) - .010 * sm(h, .055, .085) * sm(z, .05, .12)
    w = w * np.sqrt(np.clip(1 - .55 * np.clip((-z - .055) / .055, 0, 1)**2, .1, 1))                                       # talon arrondi
    return smax(profil(X, BOTTE) + .0, abs(x) - w, .024) - .002
def botte(X):
    t = smax(profil(X, TENDON), abs(X[..., 0]) - np.interp(X[..., 1], [.0, .06, .15], [.022, .024, .030]), .010) - .001; return smin(chaussure(X), t, .012)
COU = [A_(0, y, z) for z, y in cote_([(256, 195), (239, 188), (221, 179), (204, 169), (188, 157), (174, 143), (163, 126), (154, 107), (148, 88)])]  # ligne des lacets
def languette(X): return bloc(X, (0, .100, COU[-1][2] + .010), (.036, .062, .010), .009, PENTE)
def patin_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); d = botte(X); d = smin(d, languette(X) - (.0008 * np.sin(y * 260) if fin else 0), .006)
    if fin:
        t = fil(X, [p + A_(0, .004, .004) for p in COU], .0); oeil = bande(ax, .022, .046) * aa(.016 + .045 - t, .004); d = d - .0022 * oeil; d = d + creux(ax - .021, .0025, .003) * aa(.05 - t, .01)
        for p, r in zip(COU, np.linspace(0, 1, len(COU))):
            for s in (-1, 1): d = smin(d, cap(X, p + A_(s * .027, -.002, -.004), p + A_(-s * .027, .012, -.004), .0036), .001); d = d + .0025 * np.exp(-(np.linalg.norm(X - p - A_(s * .034, .006, -.01), axis=-1) / .0035)**2)
        bout = z - .142 + .5 * (y - SEM - .03) * (y > SEM + .03); d = d - .0018 * aa(bout, .002) + creux(bout, .0016, .003)          # bout dur
        cote = y - (SEM + .035) - .32 * (z + .06); d = d + creux(cote, .0016, .0022) * (z < .12) * (ax > .02); d = d + creux(y - SEM - .012, .0014, .0022); d = d + creux(z + .055 - .3 * y, .0016, .002) * (z < 0)
        d = d + .0002 * bruit3(X, .004, 11)
    return d
def patin_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); bout = z - .142 + .5 * (y - SEM - .03) * (y > SEM + .03); cote = y - (SEM + .035) - .32 * (z + .06); lac = np.min([cap(X, p + A_(s * .027, -.002, -.004), p + A_(-s * .027, .012, -.004), .0038) for p in COU for s in (-1, 1)], 0)
    lang = languette(X) < .003; c = peins(NOIR * 1.1, (bande(cote, -.0245, -.0225) * (z < .118), GRIS * .8), (bande(cote, .0035, .005) * (z < .118) * (ax > .02), GRIS * .8), (aa(bout), NOIR * .8), (lang * 1., NOIR * 1.4), (lang * aa(X[..., 1] - .146, .002), hexa('d8d8d2')), (aa(SEM + .011 - y), NOIR * .55), (aa(.0004 - lac), BLANC * 1.02))
    return c, np.where(lac < .0005, .2, np.where(bout > 0, .75, np.where(lang, .12, .5)))
def support_f(X, fin):  # support blanc de la lame
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; h = SOL + .03; Z = [-.095, .185]
    d = bloc(X, (0, h + .008, .057), (.0085, .011, .148), .006); la = .010 + .012 * sm(y, h + .015, SEM)
    for z0, l, i in ((-.036, .036, .42), (.146, .046, -.45)): zz = z - z0 - i * (y - h) ; e = sm(y, h, SEM) ; d = smin(d, np.maximum(np.maximum(abs(x) - la, abs(zz) - l * (.75 + .5 * e)), np.maximum(h - y, y - SEM - .003)) - .002, .014)
    if fin: d = d + creux(y - SEM + .006, .001, .0012)
    return d
def support_c(X, n, cr): return np.tile(NOIR * 1.6, (len(X), 1)) * (1 - .12 * np.clip(bruit3(X, .02, 13), 0, 1))[..., None], .6

# ---------- culotte : modelée dans la posture de base, repère du joueur ----------
B = tour(); RP, TP = B['pelvis']
HA = {n: B['thigh' + n][1] for n in 'LR'}; GE = {n: B['shin' + n][1] for n in 'LR'}; LC = .355  # longueur de la jambe de culotte
def cuisse(X, n):  # le long de la cuisse, vers l'extérieur, vers l'avant
    s = -1 if n == 'L' else 1; a = HA[n]; u = GE[n] - a; u = u / np.linalg.norm(u); o = np.array([s, 0, 0.]); o = o - u * (o @ u); o /= np.linalg.norm(o); f = np.array([0, 0, 1.]); f = f - u * (f @ u) - o * (f @ o); f /= np.linalg.norm(f); q = X - a; return q @ u, q @ o - .006, q @ f
def culotte_f(X, fin):
    q = X - TP; y = q[..., 1]; tail = lambda e: np.maximum((np.hypot(q[..., 0] / (np.interp(y, [-.2, -.02, .08], [.205, .205, .175]) + e), (q[..., 2] + .008) / (np.interp(y, [-.2, -.02, .08], [.130, .138, .12]) + e)) - 1) * .14, np.maximum(y - .085, -.13 - y)); d = tail(0) - .01; J_ = []
    for n in 'LR':
        t, o, f = cuisse(X, n); th = np.arctan2(f, o); rx, rz = np.interp(t, [0, .15, LC], [.108, .112, .116]), np.interp(t, [0, .15, LC], [.140, .134, .124]); j = (((abs(o) / rx)**2.6 + (abs(f) / rz)**2.6 + 1e-9)**(1 / 2.6) - 1) * .115
        k = 1 if fin else .8; pl = bruit3(np.stack([th * .10, t * 1.1 + .035 * np.sin(th * 2), th * 0 + ord(n)], -1), .085, 24); j = j + .014 * (1 - sm(t, .02, .12)) - k * .0030 * pl - k * .0022 * np.sin(th * 9 + 14 * t + 2 * pl) * sm(t, .12, LC)
        if fin: j = j + creux(t - LC + .022, .0018, .0026) + creux(abs(abs(th) - .0) * .115 - .036, .0018, .003) + creux(t - .10 - .06 * np.cos(th * 2), .002, .003) * (f > 0)
        e = smax(smax(j, t - LC, .008), -t - .04, .03); J_.append(smax(e, -smax((np.hypot(o / rx, f / rz) - .88) * .115, .24 - t, .01), .005))
    d = smin(d, smin(J_[0], J_[1], .010), .03)
    if fin: d = d + trame(X, .0024, .00005) + .0010 * bruit3(X, .03, 21)
    return d
def culotte_c(X, n, cr):
    q = X - TP; noir = aa(q[:, 1] - .02) * 1.
    for m in 'LR':
        t, o, f = cuisse(X, m); c = q[:, 0] * (-1 if m == 'L' else 1) > 0; th = np.arctan2(f, o)
        noir = np.maximum(noir, c * aa(.036 - abs(th) * .115) * (t > -.05))                                                  # bande du côté
        noir = np.maximum(noir, c * aa(-o - .070 + .35 * np.maximum(0, .06 - t), .002))                                        # entrejambe
    noir = np.maximum(noir, (q[:, 2] < 0) * aa(q[:, 1] + .13 - .55 * np.maximum(0, abs(q[:, 0]) - .03)) * (abs(q[:, 0]) < .19))   # fond arrière, en triangle
    return peins(MARINE, (noir, NOIR * 1.2)) * (1 + .05 * bruit3(X, .03, 23))[..., None], .36 - .16 * noir
def culotte_poids(V):
    q = (V - TP) @ RP; w = np.zeros((len(V), 3)); lr = sm(q[:, 0], -.045, .045)
    for i, n in enumerate('LR'): a, b = HA[n], GE[n]; u = (b - a) / np.linalg.norm(b - a); w[:, 1 + i] = sm((V - a) @ u, -.03, .13) * (lr if n == 'R' else 1 - lr)
    w[:, 0] = 1 - w[:, 1:].sum(1); return w

# ---------- crosse : origine à la main du haut, y le long du manche (vers le haut), x dans le plan de la palette, z vers le coup droit ----------
AX = (MAIN - TALON) / np.linalg.norm(MAIN - TALON); EX = U - AX * (U @ AX); EX /= np.linalg.norm(EX); EZ = np.cross(EX, AX); RC = np.stack([EX, AX, EZ], 1); LM = np.linalg.norm(TALON - MAIN); UL = RC.T @ U  # sens de la glace, dans ce repère
VL = np.array([-UL[1], UL[0], 0])  # hauteur de la palette
def palette_(X): q = X - [0, -LM, 0]; a = q @ UL; return a, q @ VL, q[..., 2] + .30 * np.maximum(0, a - .03)**2 * 1.0
def crosse_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; a, h, c = palette_(X); bas = -LM + .10; e = 1 - sm(y, bas - .02, bas + .10)
    q = np.maximum(np.abs(np.stack([x, z], -1)) - np.stack([.0095 + .003 * e, .0045 - .001 * e], -1), 0); d = np.linalg.norm(q, axis=-1) - .0055; d = np.maximum(d, np.maximum(y - .075, -LM + .03 - y))
    pal = np.maximum(np.maximum(abs(h - .033 - .012 * np.maximum(0, a / .3)**2) - .031, abs(c) - .0045 + .0012 * np.clip(a / .3, 0, 1)), np.maximum(a - .30, -.012 - a)); coin = np.hypot(np.maximum(0, a - .27), np.maximum(0, abs(h - .042) - .004)) - .032; pal = np.maximum(pal, np.where(a > .27, coin, -1)) - .0012
    d = smin(d, pal, .02)
    if fin:
        d = d - .0011 * np.clip(np.abs(((a - .25 * h) / .021) % 1 - .5) * 2, 0, 1) * bande(a, .05, .292)                 # ruban enroulé sur la palette
        d = d - .0016 * bande(y, -.10, .066) * np.clip(np.abs(((y + .3 * x) / .02) % 1 - .5) * 2, 0, 1) - .003 * bande(y, .052, .08)  # ruban du haut
    return d
def marque(X, t, police, y0, haut, col, c):  # texte le long du manche, sur la face large
    from cuir import texte
    im = np.asarray(texte(t, police, 160, col)).astype(float) / 255; l = haut * im.shape[1] / im.shape[0]
    for s in (-1, 1):
        u = (y0 - X[..., 1]) / l + .5; v = .5 + s * X[..., 0] / haut
        k = (u > 0) & (u < 1) & (v > 0) & (v < 1) & (X[..., 2] * s > .004); a = nd.map_coordinates(im[..., 3], [v[k] * (im.shape[0] - 1), u[k] * (im.shape[1] - 1)], order=1)[:, None]; c[k] = c[k] * (1 - a) + np.array(col) * a
    return c
def crosse_c(X, n, cr):
    a, h, _ = palette_(X); y = X[..., 1]; tape = bande(a, .05, .292); haut = bande(y, -.10, .08)
    c = peins(NOIR, (bande(y + .2 * X[..., 0], -.62, -.30), NOIR * 1.8), (bande(y + .2 * X[..., 0], -.635, -.62), BLEU), (bande(y + .2 * X[..., 0], -.30, -.285), BLEU), (tape, NOIR * 1.7), (haut, NOIR * 2))
    c = marque(X, 'TÊTE HAUTE', SANS, -.46, .017, BLANC, c); c = marque(X, 'VISION', SANS, -.80, .017, BLANC, c); usure = np.clip(bruit3(X, .02, 31) - .6, 0, 1) * tape; return c * (1 + .25 * usure)[..., None] * (1 - .12 * haut * np.clip(bruit3(X, .015, 32), 0, 1))[..., None], np.where(tape + haut > .5, .14, .72)

# ---------- cou et lame ----------
def cou_f(X, fin):
    d = cap(X, (0, -.10, -.03), (0, .06, .0), .068, .058); x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); q = X * [0, 1, 1] + np.stack([ax, y * 0, z * 0], -1)
    m = smax(smax(ell(X, (0, -.022, .094), (.056, .040, .058)), y + .002 + .06 * ax, .005), .068 - z, .004)                          # mentonnière : gros coussin noir juste derrière la grille
    if fin: m = m + creux(y + .020, .0022, .002) * (ax < .036) + creux(ax - .038, .002, .002)
    s = np.minimum(cap(q, (.044, -.018, .096), (.092, .050, .046), .0055), cap(q, (.060, -.040, .070), (.088, .040, .010), .0055))      # sangles
    t = bloc(q, (.033, .1455, .1715), (.0085, .008, .0075), .002); t = np.minimum(t, cap(q, (.033, .160, .158), (.033, .160, .1685), .0055, .0055))  # deux attaches vissées sur le front
    t = np.minimum(t, bloc(q, (.1125, .100, .058), (.0045, .036, .009), .003))                                                     # clips des tempes
    return np.minimum(np.minimum(d + (.0004 * bruit3(X, .01, 41) if fin else 0), t), np.minimum(m, s))
def cou_c(X, n, cr):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; vis = (np.hypot(abs(x) - .033, y - .160) < .0042) * (z > .166); return peins(NOIR * 1.3, (vis * 1., hexa('b9bfc7'))), np.where(vis, .7, np.where(z > .05, .4, .15))
def lame_f(X, fin):
    y, z = X[..., 1], X[..., 2]; bas = SOL + 2.2e-3 * ((z - .057) / .15)**2 * 3; return np.maximum(np.maximum(abs(X[..., 0]) - .0022, np.maximum(bas - y, y - SOL - .024)), np.maximum(z - .216 + 1.2 * (y - SOL - .022)**2 * 20, -.104 - z))
def lame_c(X, n, cr): return np.tile(hexa('c9cfd6'), (len(X), 1)), .9

# nom : (forme, bas, haut, pas, triangles, couleur, taille de l'image, place sur la planche, repère)
S = {'gant': (gant_f, (-.075, -.085, -.1), (.1, .14, .11), .0032, 2600, gant_c, (640, 416), (0, 0)),
     'manchette': (manchette_f, (-.08, -.03, -.09), (.085, .14, .09), .004, 900, manchette_c, (640, 224), (0, 416)),
     'casque': (casque_f, (-.125, -.02, -.165), (.125, .3, .17), .0035, 4200, casque_c, (704, 704), (640, 0)),
     'patin': (patin_f, (-.08, -.12, -.125), (.08, .19, .235), .0032, 3800, patin_c, (704, 704), (1344, 0)),
     'bas': (bas_f, (-.1, -.4, -.11), (.1, .13, .11), .006, 1700, bas_c, (640, 768), (0, 640)),
     'support': (support_f, (-.03, -.18, -.13), (.03, -.09, .24), .0028, 900, support_c, (384, 320), (640, 1728)),
     'culotte': (culotte_f, (-.33, .58, -.22), (.33, 1.17, .22), .007, 3600, culotte_c, (1024, 1024), (1024, 1024)),
     'crosse': (crosse_f, (-.07, -1.30, -.06), (.31, .10, .035), .003, 1700, crosse_c, (640, 640), (0, 1408), RC),
     'cou': (cou_f, (-.125, -.18, -.12), (.125, .18, .185), .0035, 1900, cou_c, (192, 192), (640, 704)),
     'lame': (lame_f, (-.006, -.19, -.125), (.006, -.15, .235), .0011, 260, lame_c, (192, 192), (832, 704))}
