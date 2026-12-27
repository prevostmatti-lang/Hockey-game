"""Gants du joueur, sculptés fermés sur le manche (planche casque-gants, vrais gants scannés) : trois blocs de mousse par doigt, dos en deux rangées,
bande bleue sur le majeur, pouce en deux parties, manchette évasée à doublure bleue. Repère de la main : u vers la palette (côté index), y le dos, z le poignet ; le manche passe à l'origine."""
from commun import *
ROYAL, TISSU, CUIR, PAUME, RENFORT, FIL = map(hexa, ('1743a8', '141518', '17181b', 'b3aa9a', '5d5f64', '9a9ca3'))
from PIL import Image
PLANCHE = lin(np.asarray(Image.open(f'{ICI}/../joueur/planches/casque-gants.png').convert('RGB')) / 255.) if 'lin' in globals() else (np.asarray(Image.open(f'{ICI}/../joueur/planches/casque-gants.png').convert('RGB')) / 255.)
def photo(x, y): return np.stack([nd.map_coordinates(PLANCHE[..., k], [y, x], order=1, mode='nearest') for k in range(3)], -1)      # vraie matière, relevée sur la planche
COLX = [(520, 561), (444, 499), (386, 434), (346, 376)]; COLY = {(0, 0): (838, 914), (0, 1): (924, 998), (0, 2): (924, 998), (1, 0): (810, 741), (1, 1): (731, 667)}    # place des blocs du dos du gant : colonnes (index, majeur, annulaire, petit doigt) et rangées
def repere(n): R, t = B['palm' + n]; s = 1 if n == 'R' else -1; return np.stack([R[:, 0] * s, R[:, 1], R[:, 2]], 1), t
POIGNET = A_(-.020, .012, .062)
def axe_m(n): M, o = repere(n); a = (P0['fore' + n] - o) @ M - POIGNET; return a / np.linalg.norm(a)      # la manchette vise le coude, dans l'axe de la manche
def bouche(n): M, o = repere(n); return o + M @ (POIGNET + axe_m(n) * .050)                      # fond de la manchette : la manche du maillot va jusque-là
unit = lambda v: v / np.linalg.norm(v)
DOIGTS = [(.0415, 1.), (.0140, 1.05), (-.0135, 1.), (-.0405, .90)]
def chaine(g): return [A_(0, .041, .018), A_(0, .030, -.032 * g), A_(0, -.014, -.034 * g), A_(0, -.036, .009)]
POUCE = [A_(.026, -.010, .056), A_(.064, -.030, .034), A_(.080, -.038, -.014)]
def cale(q, a, b, dehors, hw, ht, haut, r, plus=(0., 0.)):
    """Bloc de mousse posé sur le segment a-b, du côté `dehors` : bombé, arêtes rondes. Renvoie la distance et ses coordonnées (long, large)."""
    t = unit(b - a); o = unit(dehors - t * (dehors @ t)); w = np.cross(t, o); L = np.linalg.norm(b - a); c = (a + b) / 2 + t * (plus[1] - plus[0]) / 2 + o * haut; hl = L / 2 + (plus[0] + plus[1]) / 2; x = q - c
    l, e, h = x @ t, x @ w, x @ o; bombe = .0022 * np.clip(1 - (e / hw)**2, 0, 1) * np.clip(1 - (l / hl)**2, 0, 1)
    k = np.stack([abs(l) - (hl - r), abs(e) - (hw - r), abs(h - bombe / 2) - (ht + bombe / 2 - r)], -1); return np.linalg.norm(np.maximum(k, 0), axis=-1) + np.minimum(k.max(-1), 0) - r, l / hl, e / hw, h
def plie(q):  # paume arrondie, et prise en biais : le poignet est plus haut sur le manche que les doigts
    u = q[..., 0] + .30 * np.maximum(q[..., 2], 0); return np.stack([u, q[..., 1] + 3.2 * u * u * sm(q[..., 2], -.035, .02), q[..., 2]], -1)
def blocs(q):
    """Tous les blocs : (distance, long, large, genre, colonne). genre 0 doigt, 1 dos, 2 pouce."""
    p = plie(q); R = []
    for i, (m, g) in enumerate(DOIGTS):
        C = [c + A_(m, 0, 0) for c in chaine(g)]; ex = p - A_(0, 0, 0)
        for j, (a, b) in enumerate(zip(C[:-1], C[1:])):
            dehors = (a + b) / 2 - A_(m, 0, 0); R.append((*cale(ex, a, b, dehors, .0141, .0086, .0108, .0046, ((.0045, .0042), (.0042, .0042), (.0042, .0060))[j])[:3], 0, i, j))
        K, W = C[0], A_(m, .034, .092); M_ = (K + W) / 2
        for j, (a, b) in enumerate(((K, M_), (M_, W))): R.append((*cale(ex, a, b, A_(0, 1, 0), .0141, .0100, .0045, .0046, (.0004 + .004 * (j == 0), .0004))[:3], 1, i, j))
    for j, (a, b) in enumerate(zip(POUCE[:-1], POUCE[1:])):
        dehors = A_(.25, -1, .1) if j == 0 else A_(.45, -1, -.15); R.append((*cale(q, a, b, dehors, .0205, .0105, .0090, .0095, ((.004, -.001), (-.001, .010))[j])[:3], 2, 0, j))
    return R
def chair(q):  # la main elle-même, sous les blocs : doigts, paume, pouce
    p = plie(q); d = np.full(q.shape[:-1], 9.)
    for m, g in DOIGTS: C = [c + A_(m, 0, 0) for c in chaine(g)]; d = smin(d, np.min([cap(p, a, b, r, s) for a, b, r, s in zip(C[:-1], C[1:], (.0125, .0118, .0108), (.0118, .0108, .0092))], 0), .0015)
    d = smin(d, bloc(p, (0, .012, .052), (.053, .025, .036), .016), .006)
    pouce = np.min([cap(q, a, b, r, s) for a, b, r, s in zip(POUCE[:-1], POUCE[1:], (.0225, .0165), (.0165, .0155))], 0); return smin(d, pouce, .008), pouce
def manch(q, n):
    a = axe_m(n); w = q - POIGNET; t = w @ a; e1 = unit(A_(1, 0, 0) - a * a[0]); e2 = np.cross(a, e1); e2 = e2 * np.sign(e2[1]); x, y = w @ e1, w @ e2; f = sm(t, .0, .085); hx, hy = .061 + .009 * f, .049 + .007 * f
    k = ((abs(x) / hx)**2.6 + (abs(y) / hy)**2.6 + 1e-9)**(1 / 2.6); return t, (k - 1) * .049, np.arctan2(x / hx, y / hy)
haut_m = lambda a: .070 - .018 * sm(abs(a), 1.7, 2.6)                                                     # la manchette est plus basse côté paume
def manchette(q, n, fin):
    t, r, a = manch(q, n); H = haut_m(a); dehors = r - .0045 * sm(t, .046, .070); mur = smax(smax(dehors, -(r + .0125), .004), np.maximum(-.008 - t, t - H), .005)
    lisere = smax(smax(r + .0085, -(r + .0140), .002), np.maximum(.02 - t, t - H - .012 + .010 * sm(abs(a), 1.2, 2.0)), .003)
    fond = smax(smax(r + .006, abs(t - .006) - .020, .008), -.05 - t, .002)
    if fin:
        for c in (-.95, .95, 2.45, -2.45): mur = mur + joint((a - c) * .05, .0014, .0030)                        # panneau du dessus, côtés, fente sous le poignet
        mur = mur + joint(t - .020, .0013, .0022) * (abs(a) < .95); s = a * .056
        for b in (.0045, .0072): mur = mur - .0006 * bosse(H - t - b, .0007) * (np.sin(s * 2 * np.pi / .0042) > -.3)
    return mur, lisere, fond
def gant_f(n):
    M, o = repere(n)
    def f(X, fin):
        q = (X - o) @ M; d, _ = chair(q); m, l, fo = manchette(q, n, fin); d = smin(d, fo, .010)
        for D, lo, la, g, i, j in blocs(q):
            if fin:
                D = D + .00016 * trame(X, .0021, 1.) * (g < 2 and i != 1)
                if g == 1 and i == 1 or g == 0 and i == 1: D = D - .0005 * bosse((abs(la) - .80) * .013, .0006) * (np.sin(lo * 2 * np.pi * 4) > -.4)      # piqûre de la bande bleue
                if g == 2: z = np.hypot(np.maximum(abs(lo) - .35, 0) / .65, la); D = D - .0006 * (bosse((z - .66) * .016, .0006) + bosse((z - .80) * .016, .0006)) * (np.sin((lo + la) * 26) > -.4) + joint((z - .73) * .016, .0009, .0009)
            d = np.minimum(d, D) if fin else smin(d, D, .0022)
        d = np.minimum(np.minimum(d, m), l); return d + (.00035 * bruit3(X, .016, 61) + .00012 * bruit3(X, .0045, 62) if fin else 0)
    return f
def gant_c(n):
    M, o = repere(n)
    def c_(X, N, cr):
        q = (X - o) @ M; p = plie(q); ch, pouce = chair(q); m, l, fo = manchette(q, n, False); t, r, a = manch(q, n); H = haut_m(a); BL = blocs(q); D = np.stack([b[0] for b in BL], -1); k = D.argmin(-1); d = D.min(-1); K = lambda f: np.isin(k, [i for i, b in enumerate(BL) if f(b)])
        lo, la = (np.take_along_axis(np.stack([b[s] for b in BL], -1), k[..., None], -1)[..., 0] for s in (1, 2)); sur = d < np.minimum(ch, np.minimum(m, l)) + .0004
        c = np.array(np.broadcast_to(CUIR * .75, X.shape), float); g = np.full(len(X), .16)                       # entre les blocs : tissu sombre
        ray = np.hypot(q[..., 1], q[..., 2] - .006); paume = (~sur) * (ch <= np.minimum(m, l)) * np.where(q[..., 2] < -.012, aa(.0300 - ray, .002), aa(.004 - q[..., 1], .002)) * aa(.068 - q[..., 2], .002) * np.where(pouce < ch + .0025, aa(q[..., 1] + .021, .002), 1.)      # cuir clair : sous la main et face au manche
        z_ = np.hypot((q[..., 0] - .040) / .034, (q[..., 2] - .040) / .026); c = peins(c, (paume, PAUME), (paume * aa(1 - z_, .04), RENFORT), (paume * bande(z_, .86, .91, .02) * (np.sin(np.arctan2(q[..., 2] - .040, q[..., 0] - .040) * 34) > -.3) * .8, FIL)); g = np.where(paume > .5, .22, g)
        c = np.where(sur[:, None], TISSU, c); g = np.where(sur, .20, g)
        for i_, b in enumerate(BL):
            if b[3] == 2: continue
            m_ = sur & (k == i_); (x0, x1), (y0, y1) = COLX[b[4]], COLY[b[3], b[5]]; (x0, x1), (y0, y1) = ((338, 371), ((808, 870), (884, 938), (884, 938))[b[5]]) if b[4] == 3 and b[3] == 0 else ((x0, x1), (y0, y1)); c[m_] = photo((x0 + x1) / 2 + la[m_] * (x1 - x0) / 2 * .97, (y0 + y1) / 2 + lo[m_] * (y1 - y0) / 2 * .97) * 1.25
        raie = sur & K(lambda b: b[3] < 2 and b[4] == 1); g = np.where(raie, .36, g)
        z = np.hypot(np.maximum(abs(lo) - .35, 0) / .65, la); po = sur & K(lambda b: b[3] == 2 and b[5] == 1); c = peins(c, (po * aa(.73 - z, .04), ROYAL)); g = np.where(sur & K(lambda b: b[3] == 2), .38, g)
        pq = (sur & K(lambda b: b[3] == 2)) * np.maximum(bande(z, .635, .685, .02), bande(z, .775, .825, .02)) * (np.sin((lo + la) * 26) > -.4) ; c = peins(c, (np.clip(pq, 0, 1) * .75, FIL))
        mm = (m < np.minimum(d, ch) + .0004) & (m <= l); v_ = np.clip(t / H, 0, 1); a_ = np.where(abs(a) > 1.5, np.sign(a) * (3. - abs(a)), a) / 1.5; c = np.where(mm[:, None], photo(480 + a_ * 105, 652 - v_ * (652 - 572 - 14 * a_**2)) * 1.25, c); g = np.where(mm, .34, g); c = peins(c, (mm * bande(abs(a), 1.02, 1.45, .02) * bande(H - t, .010, .040, .001), ROYAL), (mm * np.maximum(bande(H - t, .0037, .0053), bande(H - t, .0064, .0080)) * (np.sin(a * .056 * 2 * np.pi / .0042) > -.3) * .7, FIL))
        ll = (l < np.minimum(np.minimum(m, d), ch) + .0003); c = np.where(ll[:, None], ROYAL * .9, c); g = np.where(ll, .15, g); c = peins(c, ((r < -.013) * (t > .02) * 1., CUIR * .5))
        c = c * (1 + .10 * np.clip(bruit3(X, .02, 63), -1.5, 1.5) + .12 * (np.sin(X[:, 0] * 2100) * np.sin(X[:, 1] * 2100) * np.sin(X[:, 2] * 2100 + 1)) * sur)[:, None]; bord = sur * np.clip((np.maximum(abs(lo), abs(la)) - .86) / .14, 0, 1); c = peins(c, (bord * .10, hexa('8a8c92')))   # arêtes frottées
        return usure(X, c, 7, .5), g
    return c_
def boite(n):
    M, o = repere(n); P = np.array([[x, y, z] for x in (-.070, .100) for y in (-.060, .066) for z in (-.066, .088)]); a = axe_m(n); Q = POIGNET + a * .098 + np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * .055; W = o + np.vstack([P, Q]) @ M.T; return tuple(W.min(0)), tuple(W.max(0))
PIECE = {'gant' + n: (gant_f(n), *boite(n), .0024, 7000, gant_c(n), (int(900 * float(os.environ.get("NETTETE", 1))),) * 2) for n in 'LR'}
def poids(V, n): t = manch((V - repere(n)[1]) @ repere(n)[0], n)[0]; w = np.zeros((len(V), 15)); k = OS.index('fore' + n); w[:, k] = sm(t, -.005, .035); w[:, k + 1] = 1 - w[:, k]; return w
