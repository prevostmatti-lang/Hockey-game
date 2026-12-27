"""Crosse du joueur (planche patins) : manche composite de 27 × 18 mm (taille junior) aux faces creusées, carbone verni à décor bleu et blanc, ruban blanc torsadé au pommeau, palette creusée sous un ruban noir usé par le palet. Réutilise la fabrication de la crosse du gardien.
Repère du jeu : origine dans la main du haut, talon en Heel - TopHand (Skater.cs) ; la palette suit U, creusée du côté coup droit. python3 crosse.py"""
from commun import *
ROYAL, BLANC_ = hexa('1743a8'), hexa('dfe2e6')
import importlib.util
_s = importlib.util.spec_from_file_location('bande_', f'{ICI}/../portier/crosse.py'); C = importlib.util.module_from_spec(_s); sys.modules['bande_'] = C; _s.loader.exec_module(C)
U = A_(.6, 0, .8); TALON = A_(.432, -.945, .486); HAUT, LONG, COUDE, BOUT = .075, .262, .075, .034
k = -TALON / np.linalg.norm(TALON); F = A_(-.8, 0, .6); F = F - k * (k @ F); F /= np.linalg.norm(F)                                             # k : le manche vers le haut ; F : la face coup droit
M = np.stack([np.cross(k, F), k, F], 1)                                                              # repère de fabrication : le manche est vertical
def axe():
    b = M.T @ (U * A_(1, 0, 1)); h = M.T @ A_(0, 1, 0); f = A_(0, 0, 1); K = M.T @ (TALON + A_(0, .034, 0)); K = A_(0, K[1] + 0, 0) if abs(K[0]) < 1e-3 else A_(0, (M.T @ TALON)[1] + .040, 0)
    q = np.linspace(0, 1, 60)[:, None]; P2 = K + b * COUDE; arc = (1 - q)**2 * (K + A_(0, COUDE, 0)) + 2 * q * (1 - q) * K + q * q * P2; a = np.linspace(COUDE, LONG, 80)[1:, None]; t = np.clip((a - .07) / (LONG - .07), 0, 1)
    sol = lambda X: X - h * ((X @ h) - (M.T @ TALON) @ h - .0335)[:, None]                             # le milieu de la palette reste à 3,3 cm de la glace
    pal = sol(K + b * a) + f * .024 * t**2 + h * .004 * t**2; d0 = pal[0] - (K + b * a[0]); arc = arc + d0 * (q**2 * (3 - 2 * q)); X = np.vstack([np.column_stack([np.zeros(400), np.linspace(HAUT, K[1] + COUDE, 400, endpoint=False), np.zeros(400)]), arc, pal]); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    p = np.clip((S - S[400]) / (S[459] - S[400]), 0, 1); p = p * p * (3 - 2 * p); Tn = np.gradient(X, S, axis=0); Tn = nd.gaussian_filter1d(Tn, 5, axis=0, mode='nearest'); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True); N = np.broadcast_to(f, X.shape) + p[:, None] * h * .10; N = N - Tn * (N * Tn).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); return X, S, Tn, N, np.cross(N, Tn), S[400], S[459]
C.HAUT = HAUT; C.C_, C.S_, C.T_, C.N_, C.W_, C.S0, C.S1 = axe(); S0, S1, FIN = C.S0, C.S1, C.S_[-1]; C.FIN = FIN; C.EPAULE = .60
C.PER = .150
C.largeur = lambda s: np.interp(s, [0, .004, .014, .020, .026, .150, .153, .60, S0 - .06, S0, (S0 + S1) / 2, S1, S1 + .05, FIN], [.0125, .0172, .0182, .0170, .0150, .0148, .0137, .0137, .0130, .0135, .0190, .0285, .0325, .0345])
C.epais = lambda s: np.interp(s, [0, .004, .014, .020, .026, .150, .153, .60, S0 - .06, S0, S1, FIN], [.0100, .0138, .0146, .0132, .0107, .0105, .0093, .0093, .0080, .0084, .0066, .0050])
def dessin(s, u, f):
    w = C.largeur(s); r = np.zeros(s.shape); pomme = aa(.150 - s); d = S1 - .034 - .30 * u; pal = bande(s, d, FIN + 1, .0009); man = (1 - pomme) * (1 - pal); n = bruit3(np.stack([u, s * .35, f * .1], -1), .016, 97); fin_ = bruit3(np.stack([u, s, f * .1], -1), .0035, 98)
    a1, a2 = (s + .60 * u) / .019, (s - S1 + .22 * u) / .0170; m1, m2 = a1 % 1, a2 % 1                       # ruban : chaque tour passe sur le précédent, bord franc puis pente
    r += .0008 * (1 - m1) * pomme + .0009 * (1 - m2) * pal + .00012 * fin_ * (pal + pomme) - man * f * .0009 * np.clip(1 - (u / (w * .62))**2, 0, 1)**.5
    tis = np.sign(np.sin(s * np.pi / .0045 + u * np.pi / .0045) * np.sin(s * np.pi / .0045 - u * np.pi / .0045)); c = hexa('0d0e10') * (1 + .45 * (tis > 0))[..., None]                    # carbone tressé sous le vernis
    bis = s + .9 * u; bl = lambda a, b: man * bande(bis, a, b, .0009)                                          # décor en biais : bloc bleu près de la main du bas, filets blancs, bas du manche bleu qui se fond dans le carbone
    fondu = man * np.clip((s - (S0 - .34)) / .26, 0, 1) * (np.clip((s - (S0 - .34)) / .26, 0, 1) > (.5 + .5 * np.sin(bis * 2 * np.pi / .020)) * .92)
    c = peins(c, (fondu, ROYAL), (bl(.44, .60), ROYAL), (np.maximum(bl(.425, .433), bl(.607, .615)), BLANC_), (bl(.622, .626), BLANC_), (man * f * bande(s, S0 - .055, S0 - .049), BLANC_), (man * f * bande(s, .64, S0 - .36, .002) * bande(abs(u), 0, .0011, .0004), hexa('8b9098')))
    c = peins(c, (pal, hexa('17181a')), (pomme, hexa('d6d4cd'))); raie = pal * aa(m2 - .93, .03) * .6 + pomme * aa(m1 - .93, .03) * .45; c = c * (1 - raie)[..., None]
    sale = np.clip(n * .5 + .35, 0, 1); c = peins(c, (pomme * sale * .30, hexa('6a665e')), (pal * np.clip(fin_ * .5 + .3, 0, 1) * .12, hexa('8a8d92')))                                       # ruban frotté
    x = (s - (S1 + .07)) / .055; pk = pal * f * np.exp(-x * x - (u / .017)**2); c = peins(c, (pk * np.clip(n * .5 + .5, 0, 1) * .35, hexa('8f9296')), (pal * aa(abs(u) - w + .006, .003) * .20, hexa('b8bcc2')), (man * np.clip(n - 1.4, 0, .5) * .8, hexa('808489')))   # marques du palet, glace sur la tranche, éraflures
    return c, np.where(pal > .5, .14, np.where(pomme > .5, .12, .72)), r
C.dessin = dessin; C.bosse = bosse
if __name__ == '__main__':
    import pickle; q, im = C.crosse((1120, 2000)); q = dict(v=q['v'] @ M.T, n=q['n'] @ M.T, uv=q['uv'], t=q['t']); 
    if np.linalg.det(M) < 0: q['t'] = q['t'][:, ::-1]
    print('crosse', len(q['v']), 'points', len(q['t']), 'triangles', q['v'].min(0).round(3), q['v'].max(0).round(3), 'talon', TALON.round(3), 'coupes', np.round([S0, S1, FIN], 3)); pickle.dump((q, im), open(f'{OUT}/sculptes/crosse.pkl', 'wb'))
