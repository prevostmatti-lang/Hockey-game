"""Crosse de gardien relevée sur la planche (face : talon en coude rond, rayon intérieur 4 cm ; partie large de 6,4 cm ; palette de 28 cm, 7,4 cm au talon et 9 au bout, qui avance vers le tireur).
Une bande continue du pommeau au bout de la palette. Repère du manche (y vers le haut) ; deux os : manche et palette. python3 crosse.py"""
from outils import *
def base(u, f): f = f - u * (f @ u); f /= np.linalg.norm(f); u = u / np.linalg.norm(u); return np.stack([np.cross(u, f), u, f], 1)
AVANCE = 28                                                                                    # degrés : la palette avance vers le tireur (Goalie.cs, blade)
_H, O_ = A_(.39, .688, .245), A_(.184, .018, .409); _d = (_H - O_) / np.linalg.norm(_H - O_); R_ = base(_d, A_(0, 0, 1)); _c, _s = np.cos(np.radians(AVANCE)), np.sin(np.radians(AVANCE)); Rb = np.array([[_c, 0, _s], [0, 1, 0], [-_s, 0, _c]])
RP_, TP_ = R_.T @ Rb, R_.T @ (A_(O_[0], 0, O_[2]) - O_); BINDS = [(np.eye(3), np.zeros(3)), (RP_, TP_)]
HAUT, LONG, COUDE = 1.262, .243, .060
def axe():
    """Ligne du milieu : manche, coude, palette ; avec le travers (largeur) et la normale (face)."""
    k = (.039 - O_[1]) / _d[1]; K = A_(0, k, 0); b = -RP_[:, 0]; h = RP_[:, 1]; q = np.linspace(0, 1, 60)[:, None]; arc = (1 - q)**2 * (K + A_(0, COUDE, 0)) + 2 * q * (1 - q) * K + q * q * (K + b * COUDE)
    a = np.linspace(COUDE, LONG, 80)[1:, None]; t = np.clip((a - .08) / (LONG - .08), 0, 1); C = np.vstack([np.column_stack([np.zeros(400), np.linspace(HAUT, k + COUDE, 400, endpoint=False), np.zeros(400)]), arc, K + b * a + RP_[:, 2] * .030 * t**2 + h * .008 * t]); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    p = np.clip((S - S[400]) / (S[459] - S[400]), 0, 1); p = p * p * (3 - 2 * p); T = np.gradient(C, S, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = A_(0, 0, 1) * (1 - p[:, None]) + RP_[:, 2] * p[:, None]; N -= T * (N * T).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); return C, S, T, N, np.cross(N, T), S[400], S[459]
C_, S_, T_, N_, W_, S0, S1 = axe(); FIN = S_[-1]; EPAULE = HAUT - .690                               # EPAULE : longueur où commence la partie large
def largeur(s): return np.interp(s, [0, .010, .030, .034, .098, .102, EPAULE, EPAULE + .055, EPAULE + .10, S0, (S0 + S1) / 2, S1, FIN], [.0150, .0205, .0205, .0165, .0162, .0145, .0145, .0305, .0320, .0312, .0298, .0340, .0450])
def epais(s): return np.interp(s, [0, .010, .030, .034, .098, .102, EPAULE, EPAULE + .06, S0, S1, FIN], [.0120, .0175, .0175, .0128, .0126, .0108, .0108, .0125, .0125, .0110, .0078])
def section(w, e, n):
    r = np.minimum(e * .72, .0095); P = []
    for cx, cy, a0 in ((w - r, e - r, 0), (-(w - r), e - r, 90), (-(w - r), -(e - r), 180), (w - r, -(e - r), 270)): P += [(cx + r * np.cos(np.radians(a0 + d)), cy + r * np.sin(np.radians(a0 + d))) for d in np.linspace(0, 90, n)]
    return np.array(P)
def dessin(s, u, f):
    """Couleur, brillance et relief à la longueur s (depuis le pommeau), au travers u (m) et sur la face f (0 : tranche, 1 : grande face)."""
    y = HAUT - s; c = np.array(np.broadcast_to(NOIR * 1.05, s.shape + (3,)), float); r = np.zeros(s.shape); n1 = bruit3(np.stack([u * 1, s * .35, f * .1], -1), .016, 97)
    ruban = aa(.098 - s); man = bande(s, .098, EPAULE + .004); pal = bande(s, S1 - .016 - .33 * u, FIN - .010 + .1 * u, .0009); coude = bande(s, S0 + .006 + .41 * u, S1 - .018 - .33 * u, .0009); part = bande(s, EPAULE + .06, S0 + .005 + .41 * u, .001)
    e = bosse(abs(u) - largeur(s) + .0085, .0022) * part * f; r += .0010 * e - .0006 * np.clip(2 * abs(((s + .35 * u) / .021) % 1 - .5), .1, .9) * ruban - .0006 * np.clip(2.4 * abs(((s - S1 + .10 * u) / .0125) % 1 - .5), .1, 1) * pal
    c = peins(c, (part * f * .85 * np.clip((largeur(s) - .008 - abs(u + .003)) / .012, 0, 1), hexa('3b3a38')), (part * f * .7 * bande(abs(u), largeur(s) - .0110, largeur(s) - .0060, .0015), hexa('0e0e0e')), (coude, hexa('2b2c2f')), (pal, NOIR * 1.45), (man, BLANC), (man * bande(s - .9 * u, .150, .200) * f * aa(.0045 - abs(u)), BLEU), (man * bande(s - 1.1 * u, .225, .262), NOIR * 1.1), (man * bande(s - 1.1 * u, .267, .277), BLEU), (man * bande(s - 1.1 * u, .282, .42), NOIR * 1.1), (bande(s + .55 * u, EPAULE + .085, EPAULE + .0875), hexa('8a8b8e')), (ruban, NOIR * 1.6))
    raie = pal * bosse(((s - S1 + .10 * u) / .0125) % 1 - .5, .10); c = c * (1 - .35 * raie)[..., None]; traces = np.clip(n1 - 1.2, 0, 1) * (.8 * pal + .35 * part + .4 * man * .6); c = peins(c, (np.clip(traces, 0, .5), hexa('6d6e70')))
    return c, np.where(ruban + pal > .5, .15, np.where(man > .5, .66, np.where(coude > .5, .42, .62))), r
MORC = 4; PER = .200                                                                             # la bande est coupée en quatre morceaux rangés côte à côte
def crosse(taille=(900, 900)):
    k = float(os.environ.get('NETTETE', 1)); W, H = (int(a * k) for a in taille); n = 5; bout = .030
    pas = [0, .004, .010, .022, .030, .034, .096, .102, .25, .40, EPAULE] + list(EPAULE + np.array([.018, .036, .055, .075, .10])) + list(np.linspace(EPAULE + .10, S0, 6)[1:]) + list(np.linspace(S0, S1, 15)[1:]) + list(np.linspace(S1, FIN - bout, 9)[1:]) + list(FIN - bout + bout * np.sin(np.linspace(0, np.pi / 2, 9))[1:])
    V, UV, F, B1, sommets = [], [], [], [], 0; coupes = np.round([0, .40, EPAULE + .10, S0, FIN], 5); pas = np.unique(np.round(np.r_[pas, coupes], 5)); LM = max(np.diff(coupes)) + .01; at = lambda M, s: np.array([np.interp(s, S_, M[:, i]) for i in range(3)])
    for m in range(MORC):
        L = pas[(pas >= coupes[m] - 1e-7) & (pas <= coupes[m + 1] + 1e-7)]
        for i, s in enumerate(L):
            d = np.clip((s - FIN + bout) / bout, 0, 1); w0 = largeur(s); w = max(w0 - bout + bout * np.sqrt(max(0, 1 - d * d)), .001); e = epais(s) * (1 - .55 * d**3) * (1 if s > 1e-6 else .6); w *= 1 if s > 1e-6 else .6; q = section(w, e, n); q = np.vstack([q, q[:1]]); c, Nn, Wn, Tn = at(C_, s), at(N_, s), at(W_, s), at(T_, s); p = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
            V.append(c + q[:, :1] * Wn + q[:, 1:] * Nn + Tn * (-.22 * q[:, :1] * np.clip((s - S1) / (FIN - S1), 0, 1))); UV.append(np.column_stack([(m + .03 + .94 * (.5 + (p - p[-1] / 2) / PER)) / MORC, np.full(len(p), 1 - (.006 + (s - coupes[m])) / LM)])); g = np.clip((s - S0 + .04) / (S1 - S0 + .08), 0, 1); B1.append(np.full(len(p), g * g * (3 - 2 * g)))
            if i: a = sommets; b = sommets - len(p); F += [t for j in range(len(p) - 1) for t in ((b + j, b + j + 1, a + j + 1), (b + j, a + j + 1, a + j))]
            sommets += len(p)
    lp = 4 * n + 1; F += [(0, j, j + 1) for j in range(1, lp - 2)] + [(sommets - lp, sommets - lp + j + 1, sommets - lp + j) for j in range(1, lp - 2)]; V, UV, F, B1 = np.vstack(V), np.vstack(UV), np.array(F), np.concatenate(B1); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F, fn = F[np.linalg.norm(fn, axis=1) > 1e-12], fn[np.linalg.norm(fn, axis=1) > 1e-12]
    _, inv = np.unique(np.round(V * 1e5).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); G = np.zeros((inv.max() + 1, 3))
    for i in range(3): np.add.at(G, inv[F[:, i]], fn)
    N = G[inv]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; mil = np.stack([np.interp(HAUT - V[:, 1], S_, C_[:, i]) for i in range(3)], -1)
    if ((V - mil) * N)[HAUT - V[:, 1] < S0 - .05].sum() < 0: F, N = F[:, ::-1], -N
    # image : chaque point connaît sa longueur, son travers et sa face
    X, Y = np.meshgrid((np.arange(W) + .5) / W * MORC, 1 - (np.arange(H) + .5) / H); m = np.clip(X.astype(int), 0, MORC - 1); s = np.array(coupes)[m] + (1 - Y) * LM - .006; pr = ((X - m - .03) / .94 - .5) * PER; w, e = largeur(s), epais(s); r = np.minimum(e * .72, .0095); demi = 2 * (w - r) + 2 * (e - r) + np.pi * r; z = (pr + demi) % (2 * demi)
    pa, q1, pb = 2 * (w - r), np.pi / 2 * r, 2 * (e - r); z = z - q1; f1 = (z > -q1 * .5) & (z < pa + q1 * .5); z2 = z - (pa + 2 * q1 + pb); f2 = (z2 > -q1 * .5) & (z2 < pa + q1 * .5); u = np.where(f1, w - r - z, np.where(f2, -(w - r) + z2, np.where((z >= pa) & (z2 < 0), -w, w))); C, Gl, rel = dessin(s, u, (f1 | f2) * 1.)
    px, py = PER / .94 * MORC / W, LM / H; gx, gy = np.gradient(rel, axis=1) / px, -np.gradient(rel, axis=0) / py; Z = np.stack([gx, gy, np.ones_like(gx)], -1); Z /= np.linalg.norm(Z, axis=-1, keepdims=True)
    return dict(v=V, uv=UV, t=F, n=N, w=np.column_stack([1 - B1, B1])), (np.clip(C, 0, 1), Gl, Z * .5 + .5)
if __name__ == '__main__':
    import pickle; q, im = crosse(); os.makedirs(f'{OUT}/sculptes', exist_ok=True); pickle.dump((q, im), open(f'{OUT}/sculptes/crosse.pkl', 'wb')); print('crosse', len(q['v']), 'points', len(q['t']), 'triangles', q['v'].min(0).round(3), q['v'].max(0).round(3))
