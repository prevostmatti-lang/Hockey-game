"""Maillot, culotte et cou du joueur, faits dans la posture de base (planches position, tour, dos) avec la couture simulée du gardien.
python3 tenue.py : lâche le tissu ; python3 tenue.py dessin [gaucher] : maillot peint ; culotte et cou passent par atelier.py."""
from commun import *
import importlib.util
_s = importlib.util.spec_from_file_location('couture_', f'{ICI}/../portier/tenue.py'); T = importlib.util.module_from_spec(_s); sys.modules['couture_'] = T; _s.loader.exec_module(T)
for n in 'LR': P0['palm' + n] = T.P0['palm' + n] = ici('gants').bouche(n)                          # les manches entrent dans les gants
bras = T.bras; la0, lb0 = T.bras(np.zeros((1, 3)), 'L')[2:]
T.BASM, T.COL, T.MANCHE, T.PRES, T.la_, T.lb_ = -.062, A_(0, .585, -.006), 1., .062, la0, lb0; T.LC, T.AMPLE = .292, .97
# ---------- épaulières et coudières, sous le maillot ----------
PLAT = A_(.46, 1, 1); DOS = ((A_(0, .32, -.052) @ B['chest'][0].T + B['chest'][1]), (A_(0, -.02, -.080) @ B['pelvis'][0].T + B['pelvis'][1]))
def tronc(X):
    c = vers(X, 'chest'); q = c - A_(0, .255, .000); k = ((np.abs(q / A_(.178, .270, .126))**2.6).sum(-1) + 1e-9)**(1 / 2.6); d = (k - 1) * .135; k = ((np.abs(c[..., 0] / .186)**2.5 + np.abs((c[..., 2] + .012) / .142)**2.5) + 1e-9)**(1 / 2.5); d = smin(d, smax((k - 1) * .15, np.maximum(c[..., 1] - .30, -.10 - c[..., 1]), .06), .06)          # le ventre et le bas du dos : une seule pente de la nuque aux fesses
    d = smin(d, bloc(c, (0, .425, -.030), (.190, .058, .082), .054), .06); d = smin(d, ell(c, (0, .475, -.030), (.205, .108, .080)), .05)          # trapèzes : la pente des épaules
    return smin(d, cap(X * PLAT, *DOS, .088, .094), .05)
def epaules(X):
    d = tronc(X)
    for n in 'LR':
        s, e, h = P0['up' + n], P0['fore' + n], P0['palm' + n]; d = smin(d, ell(X, s, (.064, .062, .072)), .04); d = smin(d, cap(X, s, e, .058, .044), .03); d = smin(d, cap(X, e, e + (h - e) * .95, .042, .034), .02)
    return d
def patron(X):
    c, p = vers(X, 'chest'), vers(X, 'pelvis'); d = epaules(X) - .016; k = ((np.abs(p[..., 0] / .222))**2.4 + (np.abs((p[..., 2] + .016) / .160))**2.4 + 1e-9)**(1 / 2.4); d = smin(d, smax((k - 1) * .18, np.maximum(p[..., 1] - .10, -.17 - p[..., 1]), .03), .09)
    for n in 'LR': d = smin(d, manche(X, n), .025)
    return d
def manche(X, n): s, e, h = P0['up' + n], P0['fore' + n], P0['palm' + n]; return smin(cap(X, s, e, .080, .061), cap(X, e, e + (h - e) * 1.15, .060, .040), .03)
def buste(X): p = vers(X, 'pelvis'); return np.minimum(tronc(X) - .016, np.hypot(p[..., 0] / .222, (p[..., 2] + .016) / .160) * .18 - .18)
T.plastron, T.patron = epaules, patron
T.rcol = lambda c: np.hypot(c[:, 0] / 1.12, c[:, 2] - T.COL[2]) - (c[:, 2] > T.COL[2]) * np.clip((c[:, 2] - T.COL[2]) / .05, 0, 1) * (.020 * np.clip(1 - abs(c[:, 0]) / .055, 0, 1) - .012) + .016     # col rond, petit V devant
T.nuque = lambda X0: (np.exp(-np.clip(T.rcol(vers(X0, 'chest')) - .088, 0, 1) / .040) * (vers(X0, 'chest')[:, 1] > .38) * sm(T.COL[2] - vers(X0, 'chest')[:, 2], -.05, .06))[:, None] * A_(0, .010, .004)
# ---------- dessin ----------
def police(t, haut=400):
    """Numéro de maillot : distance au bord du chiffre, en hauteurs de chiffre (négative dedans)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(f'{ICI}/../joueur/Graduate-Regular.ttf', haut); i = Image.new('L', (3 * haut, 2 * haut)); ImageDraw.Draw(i).text((1.5 * haut, haut), t, 255, font=f, anchor='mm'); a = np.asarray(i) > 127; y, x = np.where(a); h = y.max() - y.min(); D = (nd.distance_transform_edt(~a) - nd.distance_transform_edt(a)) / h - .022   # épaissi, comme sur la planche
    return lambda u, v: nd.map_coordinates(D, [(y.max() + y.min()) / 2 - v * h, (x.max() + x.min()) / 2 + u * h], order=1, mode='nearest')
def logo(u, v):  # écusson du club, u et v de -.5 à .5
    from PIL import Image
    a = np.asarray(Image.open(f'{ICI}/../../../assets/logo-club-ecusson.png').convert('RGBA').resize((512, 512), Image.LANCZOS), float) / 255; q = [(.5 - v) * 511, (u + .5) * 511]; k = (abs(u) < .5) & (abs(v) < .5); return np.stack([nd.map_coordinates(a[..., i] * (a[..., 3] if i < 3 else 1), q, order=1) for i in range(4)], -1) * k[..., None]
ENVERS = -1 if 'gaucher' in sys.argv else 1                                                          # joueur gaucher : le modèle est retourné dans le jeu, le numéro et l'écusson sont dessinés à l'envers pour rester lisibles
def maillot_c(X0):
    c, p = vers(X0, 'chest'), vers(X0, 'pelvis'); x, ax = c[:, 0], abs(c[:, 0]); C = np.tile(BLEU, (len(X0), 1)); G = np.full(len(X0), .16); man, L = np.zeros(len(X0)), np.zeros(len(X0)); av = c[:, 2] > -.022 + .10 * (c[:, 1] - .47)
    for n, s in (('L', -1), ('R', 1)): l, d, la, lb = bras(X0, n); m = (manche(X0, n) < buste(X0)) & ((x * s > .185) | (l > .11)); L = np.where(m, l, L); man = np.maximum(man, m)
    # empiècement noir : pan devant, du col vers l'épaule ; bande haute derrière
    dev = np.interp(ax, [.030, .052, .085, .145, .20, .26], [.525, .480, .500, .485, .452, .436]); der = np.interp(ax, [0, .10, .16, .20, .26], [.528, .520, .490, .455, .436]); h = c[:, 1] - np.where(av, dev, der); emp = aa(h, .001) * np.where(av, aa(ax - .030 - .10 * np.maximum(.52 - c[:, 1], 0), .001), 1)
    y = p[:, 1] - T.BASM; C = peins(C, (emp * (1 - man * sm(L, .125, .135)), NOIR * 1.15), (man * bande(L, .146, .192, .001), BLANC), (man * bande(L, .204, .250, .001), BLANC), ((1 - man) * bande(y, .036, .082, .001), BLANC))
    q_ = police('17'); q = lambda u, v: q_(ENVERS * u, v); H = .250; e = q(x / H / .66, (c[:, 1] - .285) / H); do = (c[:, 2] < -.03) * (1 - man); C = peins(C, (do * aa(.032 - e, .004), NOIR), (do * aa(-e, .004), BLANC))
    for n, s in (('L', -1), ('R', 1)):                                                                # numéro sur le côté de chaque manche
        a = P0['fore' + n] - P0['up' + n]; a /= np.linalg.norm(a); o = B['chest'][0][:, 0] * s; o = o - a * (o @ a); o /= np.linalg.norm(o); t = np.cross(o, -a); r = X0 - P0['up' + n]; e = q((r @ t) / .084 / .72, (.082 - r @ a) / .084); k = man * (x * s > 0) * (r @ o > .015); C = peins(C, (k * aa(.050 - e, .008), NOIR), (k * aa(-e, .008), BLANC))
    lg = logo(ENVERS * x / .215, (c[:, 1] - .275) / .215); k = av * (1 - man) * lg[:, 3]; C = C * (1 - k)[:, None] + lg[:, :3] * (av * (1 - man))[:, None]
    cd = T.cKDTree(T.COU_).query(X0)[0]; C = peins(C, (aa(.020 - cd, .001), BLEU * .82)); C = C * (1 - .45 * np.exp(-((cd - .020) / .0014)**2))[:, None]            # bord-côte bleu du col
    ou = np.minimum(y, np.where(man > 0, la0 + T.MANCHE * lb0 - L, 9)); return C * (1 - .30 * np.exp(-((ou - .020) / .0016)**2))[:, None] * (1 - .16 * np.exp(-(h / .0015)**2))[:, None], G
def maillot_poids(X0):
    c = vers(X0, 'chest'); w = np.zeros((len(X0), 15)); w[:, 0] = 1 - sm(c[:, 1], -.06, .18); w[:, 1] = 1 - w[:, 0]
    for n, s, k in (('L', -1, 3), ('R', 1, 6)): l, d, la, lb = bras(X0, n); e = buste(X0) - manche(X0, n); a = sm(c[:, 0] * s, .150, .262) * (d < .16) * (e > -.05); a = np.maximum(a * sm(c[:, 1], -.02, .06), sm(l, .15, .22) * sm(e, -.012, .012)); b = sm(l - la, -.07, .08); w *= (1 - a)[:, None]; w[:, k] += a * (1 - b); w[:, k + 1] += a * b
    return w / w.sum(1, keepdims=True)
T.maillot_c, T.maillot_poids, T.NOM = maillot_c, maillot_poids, 'maillot-gaucher' if ENVERS < 0 else 'maillot'
# ---------- culotte : panneau noir matelassé sur le côté ----------
def culotte_c(X, n, cr):
    p = vers(X, 'pelvis'); c = np.array(np.broadcast_to(MARINE, X.shape[:-1] + (3,)), float); g = np.full(X.shape[:-1], .27)
    for m in 'LR': e, l, f = T.jambe(X, m); k = aa(.024 - abs(f + .002 + .05 * (l - .1)), .001) * (e > .035) * aa(l + .03, .02) * aa(T.LC - .012 - l); c = peins(c, (k, NOIR * (1. + .5 * (np.sin((l + .5 * f) * 2 * np.pi / .011) > .3))[..., None])); g = np.where(k > .5, .16, g)
    return c * (1 + .07 * bruit3(X, .03, 94))[..., None] * (1 - .10 * np.clip(cr / .004, 0, 1))[..., None], g
def cou_f(X, fin): q = X - P0['head']; c = vers(X, 'chest'); return smin(cap(q, (0, .055, -.002), (0, -.105, -.085), .054, .064), ell(c, (0, .500, -.02), (.105, .060, .080)), .035)
def cou_c(X, n, cr): return A_(.84, .70, .62) * (1 + .04 * bruit3(X, .02, 96))[..., None], np.full(X.shape[:-1], .40)
PIECE = dict(culotte=(T.culotte_f, (-.36, .34, -.44), (.36, .98, .24), .0070, 4200, culotte_c, (720, 720)), cou=(cou_f, (-.16, 1.10, -.06), (.16, 1.44, .34), .0060, 700, cou_c, (200, 200)))
culotte_poids, cou_poids = T.culotte_poids, T.cou_poids
if __name__ == '__main__':
    import pickle, time; os.makedirs(f'{OUT}/sculptes', exist_ok=True)
    if sys.argv[1:2] == ['dessin']: T.maillot((1100, 1100), 6400)
    else:
        t = time.time(); r = T.tissu(); pickle.dump(r, open(f'{OUT}/tissu.pkl', 'wb')); print(round(time.time() - t), 's'); X0, V, F = r; s = reset(); studio(s, False); mesh('m', V, F, mat('t', BLEU, .8)); mesh('c', *(lambda a: (a['v'], a['t']))(dict(v=V[:3], t=[[0, 1, 2]])))
        for i, a in enumerate(((.9, 1.2, 3.2), (3.2, 1.2, .6), (-1.2, 1.3, -3.1))): shot(s, f'{OUT}/v{i}.png', a, (0, 1.05, 0), 16, (640, 640), 16)
        from PIL import Image; w = Image.new('RGB', (1920, 640)); [w.paste(Image.open(f'{OUT}/v{i}.png').convert('RGB'), (640 * i, 0)) for i in range(3)]; w.save(f'{OUT}/tissu.png')
