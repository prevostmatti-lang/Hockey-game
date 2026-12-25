"""Équipement du gardien d'après ../joueur/planches/gardien.png : dessins à plat (2048 x 2048) et volumes. Dessiné en bleu ; web.py en tire le rouge."""
import numpy as np
from PIL import Image, ImageOps, ImageDraw
from cuir import *; from forme import *
BLEU = hexa('2146b0'); BLANC = hexa('e9e9e8')
SANS = '/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf'
T = 2048; PLACE = {}  # nom -> (x, y, w, h) en points, depuis le haut
def atlas(nom, x, y, toile): PLACE[nom] = (x, y, toile.w, toile.h, toile); return lambda px, py, n=nom: place(n, toile.uv(px, py))
def place(nom, uv): x, y, w, h, _ = PLACE[nom]; uv = np.clip(uv, .002, .998); return np.stack([(x + uv[..., 0] * w) / T, 1 - (y + (1 - uv[..., 1]) * h) / T], -1)
mir = lambda i: ImageOps.mirror(i)  # vu de face, +x est à gauche : les textes se dessinent retournés
def etoile(col):
    i = Image.new('RGBA', (400, 400)); p = [(200 + (190 if k % 2 == 0 else 78) * np.sin(k * np.pi / 5), 205 - (190 if k % 2 == 0 else 78) * np.cos(k * np.pi / 5)) for k in range(10)]; ImageDraw.Draw(i).polygon(p, fill=tuple(int(255 * c) for c in col) + (255,)); return i

# ---------- échantillons unis ----------
ECH = {}
def echantillons():
    noms = {'nylon': (NOIR, .28), 'cuirnoir': (NOIR * 1.15, .45), 'cuirbleu': (BLEU, .45), 'cuirblanc': (BLANC, .45), 'plastique': (BLANC * .97, .72), 'noirbrillant': (NOIR * .7, .8), 'acier': (hexa('d5dade'), .85), 'lacet': (BLANC * .92, .25), 'mousse': (GRIS * .35, .2), 'sangle': (NOIR, .15)}
    for i, (n, (c, g)) in enumerate(noms.items()):
        t = Toile(0, 0, .064, .078, fond=c, brillance=g); t.fil[0] = None
        if n in ('nylon', 'sangle'): t.relief(lambda x, y: .00016 * (np.sin(x * 2 * np.pi / .0016) * np.sin(y * 2 * np.pi / .0016)))
        ECH[n] = atlas(n, *((808 + (i % 4) * 128, 1736 + (i // 4) * 156) if i < 8 else ((1912, 700 + (i - 8) * 160) if i < 10 else (1400, 1510))), t)
def uni(n, fx=1, fy=1):  # remplit l'échantillon une fois
    f = ECH[n]; return lambda u, v, p=None: f(.004 + .056 * (u * fx % 1.0001), .004 + .07 * (v * fy % 1.0001))
pt = lambda n: ECH[n](.032, .039)

# ---------- jambière (côté extérieur : +x) ----------
LP = .82; R0, R1 = .413, .6125  # boudins du genou
lj = lambda y: keys(y / LP, 0, .137, .1, .15, .4, .153, .62, .155, .8, .152, 1, .138)
cj = lambda y: .055 * np.maximum(0, 1 - y / .17)**2 + .045 * np.maximum(0, (y - .52) / .34)**2
roul = lambda y: .016 * np.abs(np.sin(np.clip((y - R0) / (R1 - R0), 0, 1) * 3 * np.pi))**.6
def jambiere():
    t = Toile(-.2, -.045, .2, .905, ppm=1700, brillance=.5); h = .3; P_ = lambda *q: [((x / 440 - .5) * .304, (1 - y / 1480) * LP) for x, y in q]  # relevé sur la planche redressée (440 x 1480)
    t.panneau([(-h, .125), (h, .125), (h, h * 4), (-h, h * 4)], BLANC, .002)
    for q, c in ((P_((330, 150), (333, 370), (295, 370)), BLEU), (P_((338, 405), (333, 1170), (270, 1060), (165, 810)), BLEU), (P_((165, 810), (122, 918), (262, 1160), (282, 1078)), NOIR), (P_((215, 1105), (305, 1255), (268, 1330), (265, 1470), (125, 1260)), BLEU)): t.panneau(q, c, .0025)
    y = np.linspace(-.04, .9, 90); w = lj(np.clip(y, 0, LP))  # tranche extérieure : bande bleue entre deux bords blancs
    for s in (-1, 1): t.panneau([(s * (a + .012), b) for a, b in zip(w, y)] + [(s * (a + .044), b) for a, b in zip(w[::-1], y[::-1])], BLEU if s > 0 else BLANC * .97, .001)
    for b in np.linspace(.3, .8, 9): t.trait([(lj(b) + .026, b), (lj(b) + .0285, b)], .005, GRIS * 1.3, .001)
    lig = lambda x0, y0, x1, y1: [(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k) for k in np.linspace(0, 1, 30)]
    for k in range(4): t.couture(lig(-.135, R0 + (R1 - R0) * k / 3, .085, R0 + (R1 - R0) * k / 3), GRIS)
    t.couture(lig(.089, .0, .089, LP - .01), GRIS, True); t.couture(lig(-.14, .125, .14, .125), GRIS); t.couture(lig(-.09, .0, -.075, LP - .02), GRIS)
    t.couture([((x / 440 - .5) * .304, (1 - y_ / 1480) * LP) for x, y_ in ((338, 405), (165, 810), (122, 918), (215, 1105))], GRIS)
    def peint(C, G, x, y):  # ombre dans les creux, cuir un peu marbré
        k = np.clip((y - R0) / (R1 - R0), 0, 1) * 3; o = np.where((k > 0) & (k < 3), .3 * (1 - np.abs(np.sin(k * np.pi))**.45) + .1 * (1 - k % 1), 0) * keys(x, .075, 1, .087, 0)
        o = o + .3 * np.exp(-((x - .089) / .006)**2) + .3 * np.exp(-((y - .125) / .007)**2) + .12 * np.exp(-((x + .082) / .005)**2); bord = keys(abs(x), .15, 1, .165, 0); C *= (1 - np.clip(o, 0, .5) * bord)[..., None]
        v = bruit(C.shape[:2], 60, 11, 4); C *= (1 - .16 * bord * np.exp(-(v / .07)**2) * (bruit(C.shape[:2], 260, 12) > .1))[..., None]
    t.peint = peint; f = atlas('jambiere', 0, 0, t); p = Piece()
    P, F, ring = grille(lj, 0, LP, .03, .035, 18, 56)
    zf = lambda x, y: .046 + cj(y) - .012 * (x / .157)**4 + roul(y) * keys(x, .07, 1, .087, 0) + .006 * np.exp(-((x - .122) / .022)**2) - .005 * np.exp(-((x - .089) / .005)**2) - .006 * np.exp(-((y - .125) / .006)**2)
    zb = lambda x, y: -.034 + cj(y) * .8
    p.coussin(P, F, ring, zf, zb, f, .012, dos=lambda x, y: uni('cuirblanc')((x + .15) / .3, y / LP))
    # derrière : mollet et genou rembourrés blancs, sangles noires et boucles
    q = lambda n, **k: (lambda u, v, P: uni(n, **k)(u, v))
    p.nappe(lambda u, v: (lambda r: (r[0], .15 + serre(v) * .2, r[1] - .094))(rond(u, (.082 + .014 * v) * fin(serre(v), 7), (.066 + .012 * v) * fin(serre(v), 7), 2.8)), 24, 12, q('cuirblanc'))
    p.nappe(lambda u, v: (lambda r: (r[0], .06 + serre(v) * .1, r[1] - .085))(rond(u, .07 * fin(serre(v), 7), .055 * fin(serre(v), 7), 2.6)), 20, 8, q('nylon'))
    p.nappe(lambda u, v: (lambda r: (-.045 + r[0], .37 + serre(v) * .15, r[1] - .085))(rond(u, .07 * fin(serre(v), 6), .05 * fin(serre(v), 6), 4)), 18, 8, q('cuirblanc'))
    for y0 in (.12, .25, .36, .44):
        p.nappe(lambda u, v: (lambda r: (r[0], y0 + (v - .5) * .026, r[1] - .082))(rond(u, .098, .087 + .004 * np.sin(np.pi * v), 2.8)), 26, 3, q('nylon')); p.boule((.062, y0, -.164), (.017, .016, .006), pt('acier'), 10)
    p.tube([(-.05, .02, -.02), (-.03, .0, -.06), (.0, -.012, -.09), (.03, .0, -.06), (.05, .02, -.02)], .0035, pt('lacet'), 6)
    return p

# ---------- bouclier ----------
def bouclier():
    t = Toile(-.128, -.215, .128, .225 + .06, ppm=1760, fond=BLANC, brillance=.5); P_ = lambda *q: [(-(x / 420 - .5) * .205, -.168 + (1 - y / 620) * .408) for x, y in q]
    for q in (P_((-60, 610), (390, 160), (410, 180), (440, 230), (408, 262), (60, 640), (-60, 700)), P_((10, 480), (165, 345), (110, 415), (8, 505)), P_((225, 435), (280, 385), (322, 592), (302, 588))): t.panneau(q, BLEU, .003)
    P, F, ring = grille(lambda y: keys(y, -.17, .098, -.08, .104, .24, .1), -.168, .24, .022, .03, 16, 34); R = np.vstack([P[ring], P[ring][:1]])
    t.couture([(a * .88, .035 + (b - .035) * .93) for a, b in R], GRIS)
    f = atlas('bouclier', 808, 848, t); p = Piece()
    zf = lambda x, y: .078 - .028 * np.maximum(0, (y - .08) / .155)**2 - .01 * (x / .1)**4 - .006 * np.maximum(0, (-.1 - y) / .07)**2; zb = lambda x, y: .046 - .022 * np.maximum(0, (y - .08) / .155)**2  # le manche passe derrière, à z = 0
    p.coussin(P, F, ring, zf, zb, f, .007, dos=lambda x, y: uni('nylon')((x + .1) / .2, (y + .17) / .41))
    q = lambda n: (lambda u, v, P: uni(n)(u, v))
    # protège-pouce, doigts, dos de la main, manchette
    p.nappe(lambda u, v: (lambda r: (-.088 + r[0] - .02 * np.sin(v * np.pi) * 0, -.075 + serre(v) * .15, .012 + r[1]))(rond(u, .02 * fin(serre(v), 5), .05 * fin(serre(v), 5), 4)), 18, 10, q('cuirnoir'))
    for i in range(4):
        x = -.048 + i * .029
        for j, (y, z, r) in enumerate(((-.028, .028, .0165), (-.052, .008, .0158), (-.045, -.018, .015))): p.boule((x, y, z), (.0145, r + .004, r), pt('cuirbleu' if j < 2 else 'cuirnoir'), 12)
    p.boule((0, .02, .012), (.058, .058, .034), lambda u, v, P: uni('cuirbleu')(u, v), 18); p.boule((-.058, -.018, -.012), (.016, .034, .017), pt('cuirnoir'), 12)
    p.nappe(lambda u, v: (lambda r: (r[0], .05 + v * .16, r[1] - .05 - .02 * v))(rond(u, .06 + .017 * v, .036 + .012 * v, 2.6)), 24, 8, q('cuirbleu')); p.nappe(lambda u, v: (lambda r: (r[0], .115 + v * .03, r[1] - .06))(rond(u, .0715, .0455, 2.6)), 24, 2, q('nylon'))
    return p

# ---------- mitaine (+x : pouce, +y : doigts), d'après les photos : manchette et paume d'un seul tenant, panier ajouré, laçage ----------
GANT = [(.116, -.225), (.124, -.12), (.130, -.03), (.158, .05), (.170, .14), (.156, .215), (.110, .262), (.040, .272), (-.040, .254), (-.112, .208), (-.160, .138), (-.178, .05), (-.168, -.03), (-.142, -.10), (-.134, -.17), (-.128, -.248)]
PANIER = [(.030, .108), (.082, .080), (.126, .110), (.138, .172), (.112, .224), (.062, .240), (.012, .224), (-.004, .168)]
MITAINE = .77  # dessinée en grand, puis ramenée à la longueur du bouclier (≈ 40 cm) ; Goalie.cs : PocketAt suit
RABAT = [(-.158, -.035), (-.06, .02), (.002, .072), (.022, .066), (.036, .012), (.075, -.012), (.130, -.03), (.136, -.118), (.07, -.112), (.0, -.138), (-.06, -.155), (-.128, -.140)]
DOIGTS = [((-.055, .0), (-.185, .045)), ((-.04, .02), (-.165, .15)), ((-.02, .04), (-.10, .235)), ((.0, .06), (-.02, .28))]
def lisse(P, n):  # contour fermé passant par les points
    P = np.array(P); m = len(P); x = np.arange(n) / n * m; i = x.astype(int); q = (x - i)[:, None]; a, b, c, d = (P[(i + k) % m] for k in (-1, 0, 1, 2)); return .5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q**3)
def mitaine():
    from scipy.spatial import Delaunay, cKDTree
    from matplotlib.path import Path
    t = Toile(-.2, -.265, .2, .285, ppm=1520, fond=BLANC, brillance=.5); h = .4; pan = lisse(PANIER, 160); tour = lisse(GANT, 400)
    M_ = lambda *q: [(.13 - (y - 150) / 305 * .26, -.225 + (x - 930) / 210 * .195) for x, y in q]  # manchette relevée sur la planche
    t.panneau(M_((1115, 175), (1050, 270), (980, 400), (985, 435), (1000, 446), (1030, 446), (1075, 320)), BLEU, .003); t.panneau(M_((1032, 446), (1075, 322), (1130, 460)), NOIR, .003)
    t.couture([(-.175, -.01), (-.05, .005), (.022, .1)], GRIS, True); t.couture([(.128, -.028), (.085, .03), (.032, .1)], GRIS, True); t.couture([(-.135, -.05), (0, -.03), (.13, -.045)], GRIS)
    for a, b in (((-.0, .08), (-.03, .27)), ((-.02, .07), (-.08, .24)), ((-.035, .055), (-.12, .2)), ((-.045, .04), (-.15, .14)), ((-.06, .02), (-.17, .06))): t.couture([(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for k in np.linspace(0, 1, 16)], GRIS, True)
    t.panneau([(-.02, -.005), (.03, .03), (.022, .042), (-.028, .007)], GRIS * .5, .002)
    # dos (vu de derrière, +x à droite), dessiné couché : (x, y) -> (y, -x)
    co = lambda P: [(q[1], -q[0]) for q in P]; e = Toile(-.265, -.2, .285, .2, ppm=1080, fond=BLANC, brillance=.5)
    e.panneau(co([(-h, -h), (h, -h), (h, -.13), (-h, -.10)]), BLEU, .003)
    for q in ([(-.005, .0), (.035, .0), (.125, .16), (.12, .26), (.03, .29), (.012, .12)], [(.06, .0), (.08, .0), (.15, .13), (.135, .14)], [(-.1, .05), (-.075, .18), (-.16, .16)]): e.panneau(co(q), BLEU, .003)
    for a, b in DOIGTS: e.couture(co([(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for k in np.linspace(0, 1, 20)]), GRIS, True)
    e.panneau(co(RABAT), BLANC, .005); e.couture(co([(q[0] * .82, -.065 + (q[1] + .065) * .8) for q in RABAT + RABAT[:1]]), GRIS)
    fd = atlas('dos', 0, 1616, e)
    f = atlas('mitaine', 808, 0, t); p = Piece(); doigts = tour[(tour[:, 1] > -.035)]; arbre = cKDTree(lisse(GANT, 1600)[lisse(GANT, 1600)[:, 1] > -.05]); CP = np.array([.062, .165])
    lev = lambda y: keys(y, -.08, 0, .06, 1)
    def zf(x, y):
        d = arbre.query(np.stack([x, y], -1))[0]; cuvette = .078 * np.clip(1 - d / .085, 0, 1)**2 * lev(y); man = (.028 - 1.1 * x * x) * (1 - lev(y))  # bords relevés, manchette bombée
        return cuvette + man - .012 * lev(y) - .04 * np.exp(-((x - CP[0])**2 + (y - CP[1])**2) / .0042) * lev(y)
    def zb(x, y):
        q = np.clip((x / .178)**2 + ((y - .05) / .235)**2, 0, 1); w = np.stack([x, y], -1); a = np.degrees(np.arctan2(y - .0, -(x - .01))); dehors = np.clip(cKDTree(lisse(PANIER, 300)).query(w)[0] / .02, 0, 1)
        boudin = .011 * np.abs(np.sin(np.clip((a - 14) / 25, 0, 4) * np.pi)) * keys(np.hypot(x - .01, y), .05, 0, .1, 1) * dehors * lev(y)  # doigts rembourrés
        ins = Path(RABAT).contains_points(w); rabat = .008 * np.clip(cKDTree(egal(np.array(RABAT), .004)).query(w)[0] / .012, 0, 1) * ins
        return np.minimum(-.02 - .05 * np.sqrt(1 - q) * lev(y) - .034 * (1 - lev(y)) * np.sqrt(np.clip(1 - (x / .14)**2, 0, 1)), zf(x, y) - .024) - boudin - rabat
    pas = .0095; rings = [egal(tour, pas), egal(pan, pas * .8)]; g = np.arange(-.3, .3, pas); gx, gy = np.meshgrid(g, g * .87); gx[1::2] += pas / 2; I = np.stack([gx.ravel(), gy.ravel()], -1); B = np.vstack(rings)
    ok = Path(rings[0]).contains_points(I) & ~Path(rings[1]).contains_points(I) & (cKDTree(B).query(I)[0] > pas * .5); Pt = np.vstack([B, I[ok]]); T = Delaunay(Pt).simplices; c = Pt[T].mean(1); T = T[Path(rings[0]).contains_points(c) & ~Path(rings[1]).contains_points(c)]; F = np.column_stack([T, T[:, 2]])
    x, y = Pt.T; av = np.column_stack([Pt, zf(x, y)]); ar = np.column_stack([Pt, zb(x, y)]); p.add(av, f(x, y), F, [0, 0, -9]); p.add(ar, fd(y, -x), F, [0, 0, 9]); st = 0
    for n, r in enumerate(rings):  # tranche
        i = np.arange(st, st + len(r)); st += len(r); m = len(r); w = np.vstack([av[i], ar[i]]); e = np.arange(m); G = np.stack([e, (e + 1) % m, (e + 1) % m + m, e + m], -1); nn = np.cross(w[G[:, 1]] - w[G[:, 0]], w[G[:, 2]] - w[G[:, 0]]); s_ = ((w[G].mean(1) - w.mean(0)) * nn).sum() * (1 if n == 0 else -1); p.add(w, np.broadcast_to(pt('cuirnoir'), (len(w), 2)), G if s_ > 0 else G[:, ::-1])
    # bourrelet noir du bord, puis laçage qui l'enroule
    bord = lisse(GANT, 1200); k0 = np.roll(np.arange(1200), -200); k0 = k0[bord[k0, 1] > -.045]; bd = bord[k0]; nrm = np.gradient(bd, axis=0); nrm = np.stack([nrm[:, 1], -nrm[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); nrm *= np.sign((nrm * (bd - [0, .08])).sum(1).mean()); a_, b_ = zf(*bd.T), zb(*bd.T); mil = np.column_stack([bd + nrm * .001, (a_ + np.maximum(b_, a_ - .05)) / 2 + .006]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mil, axis=0), axis=1))]; at = lambda q, l: np.stack([np.interp(l, L, q[:, i]) for i in range(q.shape[1])], -1)
    p.tube(at(mil, np.linspace(0, L[-1], 64)), .0145, pt('cuirblanc'), 8); s2 = np.arange(.012, L[-1] - .02, .021)
    for l in s2: c0 = at(mil, l); n0 = at(nrm, l); d = np.radians(np.linspace(-50, 235, 9)); q = np.array([at(mil, l + .009 * k / 8) + np.append(n0 * np.cos(x_), 0) * .0172 + np.array([0, 0, 1]) * np.sin(x_) * .0172 for k, x_ in enumerate(np.radians(np.linspace(-60, 200, 9)))]); p.tube(q, .0036, pt('cuirnoir'), 5)
    # filet du panier : lacets croisés, creusés vers l'arrière ; cordon autour de l'ouverture
    cp = np.array(PANIER).mean(0); r0 = pan - cp; an = np.arctan2(r0[:, 1], r0[:, 0]); o = np.argsort(an); rr = np.linalg.norm(r0, axis=1); R = lambda q: np.interp(q, an[o], rr[o], period=2 * np.pi)
    def mail(u, v): q = np.hypot(u, v); l = R(np.arctan2(v, u)) * q * 1.03; w = cp + np.stack([np.cos(np.arctan2(v, u)), np.sin(np.arctan2(v, u))], -1) * l[..., None]; return np.column_stack([w, zf(*w.T) - .012 - .034 * (1 - q**2)])
    for d in (-.68, -.34, 0, .34, .68):
        k = np.linspace(-1, 1, 13) * np.sqrt(1 - d * d); z_ = .05 * np.sin(np.arange(13) * np.pi / 2)
        p.tube(mail(k * .8 - d * .6, k * .6 + d * .8), .0034, pt('cuirnoir'), 6); p.tube(mail(k * -.6 + d * .8, k * .8 + d * .6), .0034, pt('cuirnoir'), 6)
    k = np.linspace(-1.02, 1.02, 15); c = mail(-k * .707, k * .707); tg = np.gradient(c, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); co_ = np.cross(tg, [0, 0, 1.]); co_ /= np.linalg.norm(co_, axis=1, keepdims=True); no_ = np.cross(co_, tg)
    p.nappe(lambda u, v: (lambda r, i: tuple((c[i] + co_[i] * r[0][..., None] + no_[i] * r[1][..., None])[..., j] for j in range(3)))(rond(u, .0135, .0042, 5), np.round(v * 14).astype(int)), 12, 14, lambda u, v, P: uni('cuirnoir')(u, v))  # bande de cuir au milieu du filet
    e = egal(pan, .012); p.tube(np.column_stack([e, zf(*e.T) - .006]), .0065, pt('cuirnoir'), 7, True)
    p.V = [v * MITAINE for v in p.V]; return p
h2 = .3

# ---------- masque (origine : la tête, décalage Low compris) ----------
LOW = np.array([0, -.045, .012]); CTR = np.array([0, .13, .035])
def coque(a, y, k=1., relief=True):
    """Coque de masque : a = angle autour de la tête (0 devant), y = -1 (pointe du menton) à 1 (sommet). Menton long, front sculpté."""
    a, y = np.broadcast_arrays(np.asarray(a, float), np.asarray(y, float)); s = np.sqrt(np.maximum(0, 1 - y * y)); d = abs(np.degrees(a)); g = lambda x, l: np.exp(-(x / l)**2)
    lx = np.where(y > 0, .114 * s**.92, keys(-y, 0, .114, .25, .107, .46, .083, .7, .062, 1, .05)); av = np.where(y > 0, .15 * s, keys(-y, 0, .15, .4, .149, .7, .142, 1, .152)); ar = np.where(y > 0, .135 * s, keys(-y, 0, .135, .5, .1, 1, .05))
    c = np.cos(a); r = 1.
    if relief:
        haut = keys(y, .38, 0, .56, 1, .8, .8, 1, 0); r = 1 + .045 * g(d, 11) * haut - .035 * g(d - 27 - 18 * (y - .5), 10) * haut + .02 * g(d - 58 - 30 * (y - .5), 14) * haut  # arête et creux du front
        r = r + .03 * keys(y, .24, 1, .36, 1, .41, 0, 1, 0) * keys(d, 0, 1, 62, 1, 80, 0, 180, 0)                                       # visière au-dessus de la grille
        r = r + .035 * keys(d, 0, 0, 78, 0, 92, 1, 180, 1) * keys(y, -1, 0, -.4, 0, -.3, 1, .14, 1, .24, 0, 1, 0)                          # protège-oreille
        r = r + (.03 * g(d, 16) - .03 * g(d - 38, 15)) * keys(y, -1, 1, -.62, 1, -.45, 0, 1, 0)                                          # menton nervuré
    return np.stack([np.sin(a) * lx * k * r, np.where(y > 0, .136, .205) * y * k, c * np.where(c > 0, av, ar) * k * r], -1) + CTR + LOW
def plan(a, y): s = np.sqrt(np.maximum(0, 1 - np.square(y))); d = np.stack(np.broadcast_arrays(np.sin(a) * s, y, np.cos(a) * s), -1); t = np.arccos(np.clip(d[..., 2], -1, 1)); q = np.hypot(d[..., 0], d[..., 1]) + 1e-9; return d[..., :2] / q[..., None] * t[..., None]
def deplan(p): t = np.linalg.norm(p, axis=-1); d = p / (t[..., None] + 1e-9) * np.sin(t)[..., None]; return np.arctan2(d[..., 0], np.cos(t)), np.clip(d[..., 1], -1, 1)
def arrondi(P, n=3):  # coins coupés plusieurs fois
    P = np.array(P, float)
    for _ in range(n): Q = np.roll(P, -1, 0); P = np.stack([.75 * P + .25 * Q, .25 * P + .75 * Q], 1).reshape(-1, 2)
    return P
def egal(P, pas):  # points à distance égale le long d'un contour fermé
    Q = np.vstack([P, P[:1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = max(8, round(L[-1] / pas)); x = np.arange(n) / n * L[-1]; return np.stack([np.interp(x, L, Q[:, k]) for k in (0, 1)], -1)
OUVERT = [(-60, .305), (60, .305), (66, .1), (60, -.14), (40, -.37), (17, -.46), (-17, -.46), (-40, -.37), (-60, -.14), (-66, .1)]
def trou(a, y, la, ly, biais=0): return [(a - la + biais, y - ly), (a + la - biais * .4, y - ly * .8), (a + la + biais * .2, y + ly), (a - la - biais * .2, y + ly * .8)]
AERE = [trou(s * a, y, s * la, ly, s * b) for s in (-1, 1) for a, y, la, ly, b in ((40, .73, 7, .045, 2), (68, .58, 6, .05, 0), (88, .40, 5, .06, 0), (97, .04, 5, .075, -2), (97, -.2, 5, .05, -2), (46, -.70, 7, .05, 3))]
def masque():
    from scipy.spatial import Delaunay
    from matplotlib.path import Path
    t = Toile(0, -.15, .3, .15, ppm=1280, fond=BLANC, brillance=.86); t.fil[0] = None; t.grain = 0; X = lambda a, y: (abs(a) / 180 * .3, y * .15)
    f = atlas('masque', 1264, 1120, t); uvp = lambda a, y: f(np.clip(abs(np.degrees(a)) / 180, 0, .995) * .3, y * .149); p = Piece(); pas = .066
    # bord extérieur : on avance depuis l'avant jusqu'à l'arrière de la coque ou au bas du menton
    phi = np.linspace(0, 2 * np.pi, 720, endpoint=False); th = np.linspace(.3, np.pi * .98, 700); q = np.stack([np.cos(phi), np.sin(phi)], -1)[:, None] * th[None, :, None]; a, y = deplan(q); z = (coque(a, y, 1, False) - CTR - LOW)[..., 2]
    dehors = (z < keys(y, -.95, .08, -.6, .035, -.36, -.075, -.28, -.09, .16, -.088, .27, -.058, 1, -.055)) | (y < -.965 + .1 * (abs(np.sin(a)) / .9)**4); k = dehors.argmax(1); bord = q[np.arange(720), np.maximum(0, k - 1)]
    from scipy.ndimage import uniform_filter1d; bord = egal(uniform_filter1d(bord, 9, axis=0, mode='wrap'), pas)
    trous = [egal(arrondi(plan(np.radians([c[0] for c in P]), np.array([c[1] for c in P]))) if n else arrondi(plan(np.radians(np.interp(np.arange(80) / 8, range(11), [c[0] for c in P + P[:1]])), np.interp(np.arange(80) / 8, range(11), [c[1] for c in P + P[:1]])), 2), pas * (.45 if n else .8)) for n, P in enumerate([OUVERT] + AERE)]
    rings = [bord] + trous; g = np.arange(-3.2, 3.2, pas); gx, gy = np.meshgrid(g, g * .87); gx[1::2] += pas / 2; I = np.stack([gx.ravel(), gy.ravel()], -1); B = np.vstack(rings)
    ok = Path(bord).contains_points(I); ok &= ~np.any([Path(r).contains_points(I) for r in trous], 0); ok &= np.min(np.linalg.norm(I[:, None] - B[None], axis=-1), 1) > pas * .5; Pt = np.vstack([B, I[ok]]); T = Delaunay(Pt).simplices
    c = Pt[T].mean(1); T = T[Path(bord).contains_points(c) & ~np.any([Path(r).contains_points(c) for r in trous], 0)]; F = np.column_stack([T, T[:, 2]]); a, y = deplan(Pt); O = coque(a, y); In = coque(a, y, .955); U = uvp(a, y)
    p.add(O, U, F, CTR + LOW); n = np.cross(In[F[:, 1]] - In[F[:, 0]], In[F[:, 2]] - In[F[:, 0]]); flip = ((In[F].mean(1) - CTR - LOW) * n).sum() > 0; p.add(In, np.broadcast_to(pt('mousse'), (len(In), 2)), F[:, ::-1] if flip else F); st = 0
    for r in rings:  # épaisseur de la coque
        i = np.arange(st, st + len(r)); st += len(r); w = np.vstack([O[i], In[i]]); m = len(r); e = np.arange(m); G = np.stack([e, (e + 1) % m, (e + 1) % m + m, e + m], -1); n = np.cross(w[G[:, 1]] - w[G[:, 0]], w[G[:, 2]] - w[G[:, 0]]); mil = O[i].mean(0); s_ = ((w[G].mean(1) - mil) * n).sum() * (1 if r is bord else -1); p.add(w, np.vstack([U[i], U[i]]), G if s_ > 0 else G[:, ::-1])
    # plaque arrière, sangles beiges et boucles
    p.boule(CTR + LOW + [0, .02, -.032], (.094, .1, .08), pt('mousse'), 16)  # tête dans l'ombre : on ne voit pas à travers les trous
    A = lambda u, v: coque(np.pi + (u - .5) * 1.9, -.34 + .95 * v, .98, False); p.nappe(lambda u, v: tuple(A(u, v)[..., i] for i in range(3)), 18, 12, lambda u, v, P: uni('cuirblanc')(u, v), CTR + LOW)
    def sangle(a0, y0, a1, y1, large=.021):
        s_ = np.linspace(0, 1, 13); L = coque(np.radians(a0 + (a1 - a0) * s_), y0 + (y1 - y0) * s_, 1.0) ; o = L - CTR - LOW; o /= np.linalg.norm(o, axis=1, keepdims=True); L = L + o * .004; tg = np.gradient(L, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); b = np.cross(tg, o); b /= np.linalg.norm(b, axis=1, keepdims=True)
        sec = [(-1, 0), (-1, .003), (1, .003), (1, 0)]; V = np.stack([L + b * x * large / 2 + o * h for x, h in sec], 1); i = np.arange(13 * 4).reshape(13, 4); G = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); p.add(V.reshape(-1, 3), ECH['sangle'](np.repeat(s_, 4) * .06 + .002, np.tile([.01, .02, .06, .07], 13)), G, CTR + LOW)
        c0, t0, b0, o0 = L[3], tg[3], b[3], o[3]; R = [c0 + o0 * .004 + b0 * x * large * .68 + t0 * y_ * .013 for x, y_ in arrondi([(-1, -1), (1, -1), (1, 1), (-1, 1)], 2)]; p.tube(R, .0024, pt('plastique'), 6, True)
    for s in (-1, 1): sangle(s * 90, .53, s * 158, .42); sangle(s * 84, -.36, s * 152, -.24); sangle(s * 150, .42, s * 181, .42, .03); sangle(s * 140, -.24, s * 181, -.24, .04)
    sangle(180, .985, 180, -.24, .03); p.boule(coque(0, .999) + [0, .004, -.004], (.013, .006, .013), pt('plastique'), 12)
    return p
def grille_acier():
    """Grille posée devant la coque : cadre, barreaux, vis."""
    p = Piece(); T = lambda a, y: coque(np.radians(a), y, 1.0, False) + (coque(np.radians(a), y, 1., False) - CTR - LOW) * [.085, 0, .085] + [0, 0, .010]
    def fil(pts, r=.0023, ferme=False, n=9):
        P = np.array(pts, float); Q = np.vstack([P, P[:1]]) if ferme else P; k = np.linspace(0, len(Q) - 1, (len(Q) - 1) * n + 1); C_ = np.stack([np.interp(k, range(len(Q)), Q[:, i]) for i in (0, 1)], -1); C_ = C_[:-1] if ferme else C_
        for _ in range(3): L = .25 * np.roll(C_, 1, 0) + .5 * C_ + .25 * np.roll(C_, -1, 0); C_ = L if ferme else np.vstack([C_[:1], L[1:-1], C_[-1:]])
        p.tube(np.array([T(a, y) for a, y in C_]), r, pt('acier'), 7, ferme)
    cote = lambda y: keys(-y, -.4, 70, .14, 70, .34, 50, .5, 24)  # demi-largeur du cadre à chaque hauteur
    fil([(-69, .37), (-35, .37), (0, .37), (35, .37), (69, .37), (71, .1), (69, -.14), (48, -.36), (22, -.49), (0, -.5), (-22, -.49), (-48, -.36), (-69, -.14), (-71, .1)], .0027, True)
    for y in (.255, -.105, -.29): b = cote(y); fil([(-b, y), (-b / 2, y), (0, y), (b / 2, y), (b, y)])
    for s in (-1, 1): fil([(s * 7, .37), (s * 7, .0), (s * 6, -.25), (s * 5, -.5)]); fil([(s * 25, .37), (s * 25, .0), (s * 21, -.25), (s * 17, -.49)]); fil([(s * 46, .37), (s * 46, .0), (s * 40, -.2), (s * 31, -.45)])
    for s in (-1, 1):
        for a, y in ((74, .27), (73, -.1)): c = coque(np.radians(s * a), y, 1.02); p.boule(c, (.0065, .0065, .0065), pt('acier'), 10); p.tube([c, T(s * 69, y)], .003, pt('acier'), 6)
    return p

# ---------- crosse ----------
def crosse():
    t = Toile(-.055, 0, .055, .7, ppm=1600, fond=NOIR, brillance=.72); t.fil[0] = None; t.grain = 0; h = .2
    t.panneau([(-.012, .1), (.012, .1), (.012, .66), (-.012, .66)], NOIR * 1.35, 0, .6, None)
    f = atlas('crosse', 1656, 0, t); p = Piece()
    t = Toile(-.40, -.052, .10, .052, ppm=1430, fond=NOIR, brillance=.72); t.fil[0] = None
    t.panneau([(-.1, -.1), (-.09, .1), (-.5, .1), (-.5, -.1)], NOIR * 1.1, .0, .22, None); t.relief(lambda x, y: np.where(x < -.095, .0007 * ((x + y * .12) / .017 % 1), 0))  # ruban, spires qui se chevauchent
    g = atlas('palette', 1328, 1736, t)
    # une seule pièce, construite dans la posture debout : la partie large descend, tourne en arrondi au talon et devient la palette.
    # Poids : os 0 = crosse, os 1 = palette ; le talon se plie un peu quand la main bouge et la palette reste à plat.
    from pose import frame, euler, norm
    H, o = np.array([.44, .75, .3]), np.array([.13, .018, .58]); R, Rb = frame(H - o, np.array([0, 0, 1.])), euler(0, 6, 0); p.binds = [(R, o), (Rb, np.array([o[0], 0, o[2]]))]  # main et talon de la position de base (goalie.js, S.pose)
    d = R[:, 1]; b = -Rb[:, 0]; K = o + d * (.047 - o[1]) / d[1]; k0 = (K - o) @ d; L = .355; a_, c_ = .115, .125
    q = np.linspace(0, 1, 60)[:, None]; A_, C_ = K + d * a_, K + b * c_; arc = (1 - q)**2 * A_ + 2 * q * (1 - q) * K + q * q * C_
    haut = K + d * np.linspace(.72 - k0, a_, 80, endpoint=False)[:, None]; bas = K + b * np.linspace(c_, L, 60)[1:, None]; c = np.vstack([haut, arc, bas]); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; mil = S[80 + 30]; fin_ = S[-1]
    s_ = np.r_[np.linspace(0, S[80], 26, endpoint=False), np.linspace(S[80], S[139], 24, endpoint=False), np.linspace(S[139], fin_ - .05, 10, endpoint=False), fin_ - .05 * (1 - np.sin(np.linspace(0, np.pi / 2, 12)))]; s_ = np.sort(np.r_[s_, mil]); at = lambda M, x: np.stack([np.interp(x, S, M[:, i]) for i in range(3)], -1)
    pt_ = at(c, s_); tg = np.gradient(c, S, axis=0); tg = at(tg, s_); tg /= np.linalg.norm(tg, axis=1, keepdims=True); pb = np.clip((s_ - S[80]) / (S[139] - S[80]), 0, 1); pb = pb * pb * (3 - 2 * pb)
    N = R[:, 2] * (1 - pb[:, None]) + Rb[:, 2] * pb[:, None]; N -= tg * (N * tg).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); W = np.cross(N, tg)
    y = .72 - s_; bl = np.clip((s_ - S[139]) / (fin_ - S[139]), 0, 1); w = np.where(s_ < mil, keys(y, .2, .0465, .5, .0465, .62, .046, .705, .0155), .0465 + .001 * bl); bout = np.clip((s_ - fin_ + .05) / .05, 0, 1); w = w * np.sqrt(np.maximum(0, 1 - bout**2.4)) ; pt_ = pt_ + Rb[:, 2] * (.028 * bl**2)[:, None] + [0, 1, 0] * (.007 * bl**2)[:, None]
    e = np.where(s_ < mil, keys(y, 0, .0125, .62, .0125, .705, .0115), .0125) * (1 - .45 * bout**3)
    u = np.linspace(0, 1, 29); poids = []
    for k in (np.where(s_ <= mil)[0], np.where(s_ >= mil)[0]):  # deux dessins, une coupe au milieu du talon
        r = np.array([np.stack(rond(u, 1, 1, 7), -1) for _ in k]); V = pt_[k][:, None] + W[k][:, None] * (r[..., :1] * w[k][:, None, None]) + N[k][:, None] * (r[..., 1:] * e[k][:, None, None]); la = r[..., 0] * w[k][:, None]
        sens = 1 if W[0] @ R[:, 0] > 0 else -1; U = f(sens * la, np.clip(np.broadcast_to(y[k][:, None], la.shape), .004, .696)) if k[0] == 0 else g(np.broadcast_to(np.clip(.02 + mil - s_[k], -.395, .09)[:, None], la.shape), np.clip(-sens * la, -.05, .05))
        i = np.arange(len(k) * 29).reshape(len(k), 29); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); V = V.reshape(-1, 3); fc = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ax = np.repeat(pt_[k][:-1], 28, 0)
        p.add(V, U.reshape(-1, 2), F if ((fc - ax) * n).sum() > 0 else F[:, ::-1]); poids.append(np.repeat(pb[k], 29))
    # manche, ruban enroulé en haut, embout : en repère de la crosse
    n0 = len(p.V); p.nappe(lambda u, v: (lambda y, r: (r[0], y, r[1]))(.715 + v * .42, rond(u, .0155 + 0 * v, .0115 + 0 * v, 6)), 20, 4, lambda u, v, P: np.where((v > .55)[:, None], pt('noirbrillant'), np.where((v < .3)[:, None], pt('cuirbleu'), pt('plastique'))))
    p.nappe(lambda u, v: (lambda r: (r[0], 1.115 + v * .14, r[1]))(rond(u, .0175 + .0012 * np.abs(np.sin(v * 38 + u * 3.14)), .0137 + .0012 * np.abs(np.sin(v * 38 + u * 3.14)), 5)), 16, 34, lambda u, v, P: np.broadcast_to(pt('nylon'), (len(P), 2)))
    p.boule((0, 1.262, 0), (.0225, .017, .0185), pt('nylon'), 14)
    for k in range(n0, len(p.V)): p.V[k] = p.V[k] @ R.T + o; poids.append(np.zeros(len(p.V[k])))
    b1 = np.concatenate(poids); p.poids = np.column_stack([1 - b1, b1] + [0 * b1] * 4); p.os = ['shaft', 'blade']; return p

# ---------- visage ----------
PEAU = hexa('d8a284')
def visage():
    import tete; (peau, gl, gr), rg = tete.tete(); v, F, lev = peau; v = v.copy(); garde = [q for q in F if v[q, 2].mean() > .035 and abs(v[q, 0]).max() < .1 and v[q, 1].min() > -.045]; p = Piece()
    t = Toile(-.08, -.07, .08, .165, ppm=2400, fond=PEAU, brillance=.42); t.fil[0] = None; t.grain = 0; f = atlas('visage', 1656, 1130, t); L = v[lev > .5]; y0 = L[:, 1].mean(); Yx, Yy = gr[2][0], gr[2][1]
    def peint(C, G, gx, gy):
        def mel(k, col): C[:] = C * (1 - k[..., None]) + np.array(col) * k[..., None]
        ax = abs(gx); mel(.3 * np.exp(-((ax - .042) / .017)**2 - ((gy - Yy + .034) / .016)**2), hexa('c8554a')); mel(.22 * np.exp(-(gx / .013)**2 - ((gy - Yy + .036) / .012)**2), hexa('c65f50'))  # joues, nez
        mel(.4 * np.exp(-((ax - Yx) / .02)**4 - ((gy - Yy) / .011)**4), hexa('8c5140'))                                             # ombre des paupières
        mel(.85 * np.exp(-((ax - Yx) / .0205)**6 - ((gy - Yy - .0115 + 16 * (ax - Yx)**2) / .0018)**2), hexa('2a1a14'))                 # cils
        s = Yy + .0255 + .1 * (ax - Yx) * (ax < Yx) - 9 * (ax - Yx - .003)**2; mel(.8 * np.exp(-((ax - Yx - .002) / .02)**6 - ((gy - s) / (.0042 - .05 * np.clip(ax - Yx, 0, .02)))**4) * (.8 + .2 * np.sin(gx * 5200 + gy * 2500)), hexa('3b271b'))  # sourcils
        larg = .024; h = .0075; mel(.6 * np.exp(-(gx / larg)**6 - ((gy - y0) / h)**4), hexa('b4524c')); mel(.6 * np.exp(-(gx / (larg * .95))**8 - ((gy - y0) / .0012)**2), hexa('5a2420'))
        mel(.06 * np.clip(bruit(C.shape[:2], 9, 4), -1, 1)**2, hexa('b4634f')); G[:] = .4 + .1 * np.exp(-((gy - y0) / h)**4 - (gx / larg)**6)
    t.peint = peint; F3 = np.array(garde); n = np.unique(F3); m = {a: b for b, a in enumerate(n)}; F3 = np.array([[m[a] for a in q] for q in F3]); p.add(v[n], f(np.clip(v[n, 0], -.079, .079), np.clip(v[n, 1], -.069, .163)), F3, v[n].mean(0) - [0, 0, .05])
    o = Toile(-.017, -.017, .017, .017, ppm=2000, fond=hexa('efeae4'), brillance=.92); o.fil[0] = None; fo = atlas('oeil', 1264, 1510, o); r = lambda q: [(q * np.cos(a), q * np.sin(a)) for a in np.linspace(0, 6.283, 40)]
    for q, c in ((.0074, NOIR), (.0066, hexa('4f3420')), (.0034, NOIR * .3)): o.panneau(r(q), c, 0, .92, None)
    for vv, ff, c in (gl, gr): d = vv - c; p.add(vv, fo(np.clip(d[:, 0], -.0165, .0165), np.clip(d[:, 1], -.0165, .0165)), ff, c)
    return p
PIECES = ['visage', 'jambiere', 'bouclier', 'mitaine', 'masque', 'grille_acier', 'crosse']
