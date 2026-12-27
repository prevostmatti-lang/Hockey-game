"""Crosse du joueur (planche patins) : une bande continue du pommeau au bout de la palette, noire, ruban au pommeau et sur la palette. Réutilise la fabrication de la crosse du gardien.
Repère du jeu : origine dans la main du haut, talon en 0,57 U - 0,90 y ; la palette suit U, creusée du côté coup droit. python3 crosse.py"""
from commun import *
import importlib.util
_s = importlib.util.spec_from_file_location('bande_', f'{ICI}/../portier/crosse.py'); C = importlib.util.module_from_spec(_s); sys.modules['bande_'] = C; _s.loader.exec_module(C)
U = A_(.6, 0, .8); TALON = U * .57 - A_(0, .90, 0); HAUT, LONG, COUDE, BOUT = .075, .262, .075, .034
k = -TALON / np.linalg.norm(TALON); F = A_(-.8, 0, .6)                                             # k : le manche vers le haut ; F : la face coup droit
M = np.stack([np.cross(k, F), k, F], 1)                                                              # repère de fabrication : le manche est vertical
def axe():
    b = M.T @ (U * A_(1, 0, 1)); h = M.T @ A_(0, 1, 0); f = A_(0, 0, 1); K = M.T @ (TALON + A_(0, .034, 0)); K = A_(0, K[1] + 0, 0) if abs(K[0]) < 1e-3 else A_(0, (M.T @ TALON)[1] + .040, 0)
    q = np.linspace(0, 1, 60)[:, None]; P2 = K + b * COUDE; arc = (1 - q)**2 * (K + A_(0, COUDE, 0)) + 2 * q * (1 - q) * K + q * q * P2; a = np.linspace(COUDE, LONG, 80)[1:, None]; t = np.clip((a - .07) / (LONG - .07), 0, 1)
    sol = lambda X: X - h * ((X @ h) - (M.T @ TALON) @ h - .0335)[:, None]                             # le milieu de la palette reste à 3,3 cm de la glace
    pal = sol(K + b * a) + f * .024 * t**2 + h * .004 * t**2; d0 = pal[0] - (K + b * a[0]); arc = arc + d0 * (q**2 * (3 - 2 * q)); X = np.vstack([np.column_stack([np.zeros(400), np.linspace(HAUT, K[1] + COUDE, 400, endpoint=False), np.zeros(400)]), arc, pal]); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    p = np.clip((S - S[400]) / (S[459] - S[400]), 0, 1); p = p * p * (3 - 2 * p); Tn = np.gradient(X, S, axis=0); Tn = nd.gaussian_filter1d(Tn, 5, axis=0, mode='nearest'); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True); N = np.broadcast_to(f, X.shape) + p[:, None] * h * .10; N = N - Tn * (N * Tn).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); return X, S, Tn, N, np.cross(N, Tn), S[400], S[459]
C.HAUT = HAUT; C.C_, C.S_, C.T_, C.N_, C.W_, C.S0, C.S1 = axe(); S0, S1, FIN = C.S0, C.S1, C.S_[-1]; C.FIN = FIN; C.EPAULE = .60
C.largeur = lambda s: np.interp(s, [0, .006, .020, .024, .15, .154, S0, (S0 + S1) / 2, S1, S1 + .05, FIN], [.0130, .0175, .0175, .0160, .0160, .0148, .0145, .0190, .0285, .0325, .0345])
C.epais = lambda s: np.interp(s, [0, .006, .020, .024, .15, .154, S0, S1, FIN], [.0105, .0150, .0150, .0122, .0120, .0106, .0100, .0070, .0052])
def dessin(s, u, f):
    c = np.array(np.broadcast_to(NOIR * .95, s.shape + (3,)), float); r = np.zeros(s.shape); w = C.largeur(s); pomme = aa(.150 - s); d = S1 - .030 - .30 * u; pal = bande(s, d, FIN + 1, .0009); man = (1 - pomme) * (1 - pal)
    r += -.0007 * np.clip(2 * abs(((s + .35 * u) / .021) % 1 - .5), .1, .9) * pomme - .0008 * np.clip(2.4 * abs(((s - S1 + .22 * u) / .0165) % 1 - .5), .1, 1) * pal + man * f * .0006 * bosse(abs(u) - w + .0055, .0016)
    tis = .5 + .5 * np.sign(np.sin(s * 2 * np.pi / .010) * np.sin(u * 2 * np.pi / .010)); c = c * (1 + .22 * tis * man)[..., None]                                                        # carbone tressé
    c = peins(c, (man * f * .55 * bande(abs(u), w - .0075, w - .0040, .001), hexa('4c4f55')), (man * f * bande(s, S0 - .10, S0 - .096), hexa('7d8086')), (man * f * bande(s, .30, .304), hexa('7d8086')), (pal, NOIR * 1.35), (pomme, NOIR * 1.5))
    raie = pal * bosse(((s - S1 + .22 * u) / .0165) % 1 - .5, .09) + pomme * bosse(((s + .35 * u) / .021) % 1 - .5, .08); c = c * (1 - .40 * raie)[..., None]; n = bruit3(np.stack([u, s * .35, f * .1], -1), .016, 97); c = peins(c, (np.clip(n - 1.3, 0, .45) * (.8 * pal + .25 * man), hexa('6d6e70')))
    return c, np.where(pal + pomme > .5, .16, .60), r
C.dessin = dessin; C.bosse = bosse
if __name__ == '__main__':
    import pickle; q, im = C.crosse((560, 1000)); q = dict(v=q['v'] @ M.T, n=q['n'] @ M.T, uv=q['uv'], t=q['t']); 
    if np.linalg.det(M) < 0: q['t'] = q['t'][:, ::-1]
    print('crosse', len(q['v']), 'points', len(q['t']), 'triangles', q['v'].min(0).round(3), q['v'].max(0).round(3), 'talon', TALON.round(3), 'coupes', np.round([S0, S1, FIN], 3)); pickle.dump((q, im), open(f'{OUT}/sculptes/crosse.pkl', 'wb'))
