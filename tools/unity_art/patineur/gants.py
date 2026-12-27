"""Gants, sculptés fermés sur le manche dans la posture de base (planches position et casque-gants) : manchette, bourrelet, dos en blocs, doigts, pouce vers la palette.
Repère de la main : u vers la palette (côté index), y le dos de la main, z le poignet ; le manche passe à l'origine."""
from commun import *
MARINE_, CUIR, PAUME = hexa('1d2f5c'), hexa('1b1c1f'), hexa('8d877b')
def repere(n): R, t = B['palm' + n]; s = 1 if n == 'R' else -1; return np.stack([R[:, 0] * s, R[:, 1], R[:, 2]], 1), t
AV = {n: (lambda M, d: d @ M / np.linalg.norm(d))(repere(n)[0], P0['fore' + n] - P0['palm' + n]) for n in 'LR'}         # vers le coude, dans la main
POIGNET = A_(-.037, .008, .062)
biais = lambda q: q + np.maximum(q[..., 2:3], 0) * A_(.60, 0, 0)                      # le manche traverse la paume en biais : le poignet est plus haut que les doigts
def axe_m(n): a = AV[n] * dict(L=.62, R=.95)[n] + A_(-.6, 0, .8) * .50; return a / np.linalg.norm(a)
def bouche(n): M, o = repere(n); return o + M @ (POIGNET + axe_m(n) * .058)                      # fond de la manchette : la manche du maillot va jusque-là
DOIGTS = [(.0415, .96), (.0140, 1.04), (-.0135, 1.), (-.0400, .92)]
def chaine(m, g): return [A_(m, .043, .010), A_(m, .040 * g, -.022), A_(m, .010, -.045 * g), A_(m, -.026 * g, -.030), A_(m, -.034 * g, .000)]
RD = (.0185, .0180, .0172, .0162, .0150)
def main(q, fin):
    q0, q = q, biais(q)
    d = np.full(q.shape[:-1], 9.)
    for m, g in DOIGTS:
        P = chaine(m, g); e = np.min([cap(q * A_(1.12, 1, 1), a * A_(1.12, 1, 1), b * A_(1.12, 1, 1), r, s) for a, b, r, s in zip(P[:-1], P[1:], RD[:-1], RD[1:])], 0); d = smin(d, e, .0016 if fin else .005)
    dos = bloc(q, (0, .036, .040), (.060, .0195, .040), .014); d = smin(d, dos, .004 if fin else .008); d = smin(d, bloc(q, (.0, .010, .056), (.050, .034, .030), .022), .012)
    q = q0; P = [A_(.012, .010, .062), A_(.044, -.018, .036), A_(.078, -.026, .020), A_(.106, -.022, .012)]; p = np.min([cap(q, a, b, r, s) for a, b, r, s in zip(P[:-1], P[1:], (.0235, .0225, .0205), (.0225, .0205, .0175))], 0); return smin(d, p, .003 if fin else .006), p, dos
def manch(q, n):
    a = axe_m(n); w = q - POIGNET; t = w @ a; e1 = A_(1, 0, 0) - a * a[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1); e2 = e2 * np.sign(e2[1]); x, y = w @ e1, w @ e2; k = ((abs(x) / .066)**2.5 + (abs(y) / .056)**2.5 + 1e-9)**(1 / 2.5); return t, (k - 1) * .060, x, y
def gant_f(n):
    M, o = repere(n)
    def f(X, fin):
        q = (X - o) @ M; d, p, dos = main(q, fin); t, r, x, y = manch(q, n); g = r - .10 * (t - .05) * (t > .02)
        tube = smax(smax(g, -(g + .016), .006), np.maximum(-.012 - t, t - .100 + .10 * y), .008); fond = smax(g, abs(t - .012) - .022, .010); roul = np.hypot(np.maximum(abs(t - .056) - .010, 0), g - .003) - .0135          # le bourrelet qui entoure le poignet
        d = smin(smin(d, fond, .016), smin(tube, roul, .003), .010)
        if fin:
            z, u, yy = q[..., 2], biais(q)[..., 0], q[..., 1]; h = (yy > .015) * (z > -.012) * (t < .040)
            for v in (.0277, .0, -.0268): d = d + h * joint(u - v, .0016, .0034)                                                      # dos : quatre colonnes de blocs, deux rangées
            for v in (.004, .040): d = d + h * joint(z - v - .10 * u * u / .06, .0016, .0032)
            c = np.arctan2(yy, -z); dg = (np.hypot(yy, z) > .030) * (z < .012) * (abs(u) < .062) * (p > .004)
            for v in (1.15, .10, -.85): d = d + dg * joint((c - v) * .042, .0015, .0030)                                               # doigts : blocs articulés
            s = (q[..., 0] - .044) / .062; d = d + (p < .003) * (joint((s - .42) * .06, .0015, .0028) + joint((s - .92) * .06, .0015, .0026)) * 1.
            d = d + joint(t - .036, .0018, .0030) * (r > -.012) + joint(t - .077, .0018, .0030) * (r > -.012); d = d + .0004 * bruit3(X, .014, 61) + trame(X, .0021, .00012) * (yy < 0)
        return d
    return f
def gant_c(n):
    M, o = repere(n)
    def c_(X, N, cr):
        q = (X - o) @ M; u, y, z = biais(q).T; d, p, dos = main(q, False); t, r, x, yy = manch(q, n); c = np.array(np.broadcast_to(CUIR, X.shape), float); g = np.full(len(X), .30); a = np.arctan2(y, -z); doigt = (z < .012) & (abs(u) < .064) & (p > .003)
        c = peins(c, (doigt * aa(.10 - a, .02), MARINE_), ((p < .003) * (t < .03) * 1., MARINE_)); g = np.where(doigt & (a < .1) | (p < .003), .42, g)
        k = ((y < .012) & (z > -.026) & (abs(u) < .058) & (p > .003) & (t < .02) & (np.hypot(y, z) < .036)) * 1.; c = peins(c, (k, PAUME)); g = np.where(k > 0, .2, g)      # paume en cuir clair
        m = bande(t, .036, .077) * (r > -.012); c = peins(c, (m, MARINE_ * 1.12), (aa(t - .077) * (r > -.016), CUIR * .95)); g = np.where(m > .5, .46, g); g = np.where((t > .077) & (r > -.02), .16, g)
        c = peins(c, ((r < -.012) * (t > .03), CUIR * .5)); return usure(X, c, 7, .35), g
    return c_
def boite(n): q = P0['palm' + n]; return tuple(q - .19), tuple(q + .19)
PIECE = {'gant' + n: (gant_f(n), *boite(n), .0040, 3000, gant_c(n), (480, 480)) for n in 'LR'}
def poids(V, n): t = manch((V - repere(n)[1]) @ repere(n)[0], n)[0]; w = np.zeros((len(V), 15)); k = OS.index('fore' + n); w[:, k] = sm(t, -.005, .05); w[:, k + 1] = 1 - w[:, k]; return w
