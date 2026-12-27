"""Casque (planche casque-gants), grille et tête du joueur, dans le repère de l'os de la tête. python3 tete.py : grille, visage et sangles -> $SORTIE/tete.pkl."""
from commun import *
EK = 1500.; kz = lambda px: .032 - (px - 957) / EK; ky = lambda y: 28 - (y - .229) * EK; sx = lambda z: 957 - (z - .032) * EK        # planche, vue de côté : colonne et ligne d'image
CAS = A_(*[(28, 975, 1012, 66), (33, 930, 1052, 74), (45, 890, 1083, 88), (60, 856, 1103, 104), (80, 826, 1120, 120), (100, 802, 1134, 133), (120, 787, 1145, 145), (140, 774, 1151, 156), (165, 763, 1157, 162), (185, 754, 1158, 163), (205, 751, 1158, 162), (240, 751, 1154, 160), (270, 751, 1150, 157), (345, 751, 1138, 146), (400, 751, 1130, 140)])
BORD = [(700, 0), (700, 196), (752, 203), (866, 210), (905, 226), (918, 262), (922, 305), (948, 332), (1012, 338), (1050, 346), (1200, 342), (1200, 0)]                                    # bas de la coque
PLI = [(700, 176), (765, 163), (840, 141), (930, 131), (1030, 134), (1056, 156), (1056, 200), (1030, 240), (1005, 262)]; FENTE = [(872, 0), (886, 44), (905, 88), (934, 131)]
EV1 = [(797, 122), (846, 84), (866, 82), (838, 108), (812, 124)]; EV2 = [(776, 183), (806, 164), (866, 153), (876, 166), (836, 178), (790, 188)]; OREILLE = [(924, 300), (944, 250), (985, 229), (1026, 244), (1030, 292), (1010, 334), (962, 330)]
def coupe_(X):
    p = ky(X[..., 1]); a, b, l = (np.interp(p, CAS[:, 0], CAS[:, i]) for i in (1, 2, 3)); z0, z1, l = kz(a), kz(b), l / EK; c, r = (z0 + z1) / 2, (z0 - z1) / 2; return ((abs(X[..., 0]) / l)**2.35 + (abs(X[..., 2] - c) / r)**2.35 + 1e-9)**(1 / 2.35), np.minimum(l, r), l
def coque(X): k, m, l = coupe_(X); return smax((k - 1) * m, X[..., 1] - .2285, .012) * .62
def casque_f(X, fin):
    x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = abs(x); u, v = sx(z), ky(y); d = coque(X); b, _ = contour(u, v, BORD); cote = sm(ax, .045, .066); q, s = contour(u, v, PLI, False); haut = sm(np.interp(u, *np.array(PLI)[:6].T) - v, -3, 5)
    pan = .048 - .10 * np.clip(-z, 0, .1); d = d - .0042 * sm(pan - ax, -.004, .004) * sm(y, .10, .15) * sm(-z, -.115, -.08) + .0030 * haut * cote * (u < 1060)                                        # panneau du dessus en relief ; coque du bas par-dessus celle du haut
    d = smax(d, b / EK, .004)
    if fin:
        e = lambda P, prof, f=.0010: prof * aa(-contour(u, v, P)[0] / EK, f) * cote
        d = d + cote * (creux(q / EK, .0016, .0032) + creux(contour(u, v, FENTE, False)[0] / EK, .0012, .0034)) + (1 - cote) * sm(y, .16, .18) * creux(z - kz(884) + .10 * ax, .0012, .0034) + creux(b / EK + .006, .0010, .0010)
        d = d + e(EV1, .0065) + e(EV2, .0060) + e([(1107, 160), (1132, 150), (1138, 250), (1112, 262)], .0030, .003)
        for k in range(4): d = d + e([(1112, 178 + 20 * k), (1130, 174 + 20 * k), (1131, 183 + 20 * k), (1113, 187 + 20 * k)], .004)
        c, _ = contour(u, v, OREILLE); d = d + cote * (creux(c / EK, .0016, .0030) - .0020 * aa(-c / EK - .002, .002) + .0016 * bosse(np.hypot((u - 978) / 1.3, v - 280) / EK - .016, .0014))
        for a, h, r in ((1010, 181, 13), (913, 190, 11), (1046, 287, 8), (1068, 320, 11), (962, 243, 5), (1006, 243, 5), (936, 300, 5), (1008, 318, 5)): t = np.hypot(u - a, v - h) - r; d = d + cote * (.0022 * bosse(t / EK, .0010) - .0014 * aa(-t / EK, .0008))
        av = sm(z, .09, .12)                                                                                  # devant : aérations en triangle, fente haute, vis de la grille
        for P in ([(.036, .172), (.055, .172), (.060, .180), (.054, .194)],): d = d + .006 * aa(-contour(ax, y, P)[0], .001) * sm(z, .05, .08)
        d = d + .004 * aa(-bloc2(x, y - .196, .017, .0085, .003), .001) * sm(z, .02, .05); t = np.hypot(ax - .025, y - .1255) - .0068; d = d + av * (.0022 * bosse(t, .0010) - .0016 * aa(-t, .0008))
        ar = sm(-z, .03, .06); d = d + ar * (.0030 * bosse(ax - pan - .003, .0022)) * sm(y, .10, .13)
    return smax(d, -(coque(X) + .011), .003)
def casque_c(X, n, cr):
    x, y, z = X.T; ax = abs(x); u, v = sx(z), ky(y); cote = sm(ax, .045, .066); dedans = np.clip((-coque(X) - .0065) / .002, 0, 1); c = np.tile(hexa('111214'), (len(X), 1)); g = np.full(len(X), .88)
    o = aa(-contour(u, v, OREILLE)[0] / EK - .001) * cote; c = peins(c, (o * .9, hexa('4d5156'))); g = np.where(o > .5, .80, g); f = o * aa(.012 - np.hypot((u - 978) / 1.5, v - 280) / EK, .001); c = peins(c, (f, hexa('26282b')))
    for a, h, r in ((1010, 181, 11), (1046, 287, 7), (1068, 320, 10), (962, 243, 4), (1006, 243, 4), (936, 300, 4), (1008, 318, 4)): c = peins(c, (cote * aa((r - np.hypot(u - a, v - h)) / EK), hexa('b4b8bd')))
    c = peins(c, (sm(z, .09, .12) * aa(.0062 - np.hypot(ax - .025, y - .1255)), hexa('b4b8bd')), (np.clip((cr - .0030) / .001, 0, 1), hexa('060607')), (dedans, hexa('1c1d1f'))); g = np.where(cr > .0035, .15, g); return c * (1 + .05 * bruit3(X, .03, 71))[:, None], np.where(dedans > .5, .10, g)
PIECE = dict(casque=(casque_f, (-.125, -.01, -.13), (.125, .245, .20), .0036, 5200, casque_c, (640, 640)))
# ---------- grille : bombée, deux tiges au milieu, cadre plus gros ; sangle et mentonnière ----------
def tubes(L):
    V, F, k = [], [], 0
    for P, r, ferme, m in L:
        P = np.array(P, float); n = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if ferme else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); h = np.where(abs(T[:, 1:2]) > .8, A_(1, 0, 0), A_(0, 1, 0)); a = np.cross(T, h); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(T, a); rr = r if isinstance(r, tuple) else (r, r)
        for i in range(m): t = 2 * np.pi * i / m; V.append(P + a * np.cos(t) * rr[0] + b * np.sin(t) * rr[1])
        for i in range(m):
            for j in range(n if ferme else n - 1): p, q, i2, j2 = i, (i + 1) % m, j, (j + 1) % n; F += [(k + p * n + i2, k + q * n + i2, k + q * n + j2), (k + p * n + i2, k + q * n + j2, k + p * n + j2)]
        k += m * n
    V, F = np.vstack(V), np.array(F); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, i], f) for i in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; return V, F, N
HT, BA = .121, -.070
def large(y): return np.interp(y, [BA, -.062, -.048, -.028, .0, .035, .07, HT], [23, 33, 44, 54, 64, 72, 77, 79])
def sur(a, y): r = np.radians(a); return A_(np.interp(y, [BA, -.035, .02, .08, HT], [.084, .099, .110, .114, .113]) * np.sin(r), y, .034 + np.interp(y, [BA, -.05, -.025, .01, .05, .09, HT], [.108, .127, .139, .146, .147, .144, .138]) * np.cos(r))
def grille():
    L = []; Y = np.linspace(HT, BA, 14); f = np.linspace(-1, 1, 15)
    for y in (.094, .060, .026, -.008, -.042): L.append(([sur(k * large(y), y) for k in f], .00165, False, 5))
    for a in (10, 28, 46, 63):
        t = [(a * (1 - .55 * (HT - y)), y) for y in Y]; t = [q for q in t if q[0] <= large(q[1])]
        for s in (1, -1): L.append(([sur(s * b, y) for b, y in t], .00165, False, 5))
    L.append(([sur(k * large(HT), HT) for k in f] + [sur(large(y), y) for y in Y[1:-1]] + [sur(k * large(BA), BA) for k in np.linspace(1, -1, 7)] + [sur(-large(y), y) for y in Y[::-1][1:-1]], .0025, True, 6)); return tubes(L)
def sangles():
    L = []
    for s in (1, -1):
        L.append((((s * .099, .020, -.012), (s * .088, -.012, .022), (s * .066, -.040, .058), (s * .034, -.056, .084), (0, -.060, .092)), (.0060, .0014), False, 4))        # jugulaire, sous le menton
        L.append(((sur(s * 70, .10), sur(s * 73, .02) + A_(s * .002, 0, -.004), sur(s * 60, -.012)), (.0075, .0030), False, 6))              # attache noire de la grille
    return tubes(L)
def tete_f(X, fin): return smin(ell(X, (0, .080, .030), (.071, .100, .078)), ell(X, (0, .020, .050), (.058, .050, .062)), .03)
if __name__ == '__main__':
    import pickle; from voir import visage
    q, _ = visage(); v, t = q['v'], pickle.load(open(os.path.dirname(OUT) + '/gardien2/pieces.pkl', 'rb'))['visage']['t'];      # le visage entier : sous la grille du joueur, rien ne le coupe
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v); _, i = np.unique(np.round(v * 1e5).astype(int), axis=0, return_inverse=True); i = i.ravel(); a = np.zeros((i.max() + 1, 3)); [np.add.at(a, i[t[:, k]], f) for k in range(3)]; n = a[i]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    D = dict(visage=dict(v=v, t=t, n=n, uv=q['uv']))
    for nom, m in (('grille', grille()), ('sangle', sangles())): D[nom] = dict(v=m[0], t=m[1], n=m[2], uv=np.zeros((len(m[0]), 2)) + .5)
    pickle.dump(D, open(f'{OUT}/tete.pkl', 'wb')); print({k: len(q['t']) for k, q in D.items()}, 'visage', v.min(0).round(3), v.max(0).round(3))
