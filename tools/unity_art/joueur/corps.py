"""Volume du joueur équipé (épaulières, coudières) sous le maillot, en posture de base, par distances signées. Lu par ../gardien/tenue.py et habit.py."""
import numpy as np
from pose import pose, A, norm, J
P = pose()
def loc(bone, p): R, t = P[bone][:2]; return R @ np.array(p, float) + t
def cap(X, a, b, ra, rb):  # capsule effilée
    ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def ell(X, c, R, r):  # ellipsoïde tourné
    q = (X - c) @ R; r = np.array(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
C = P['chest'][0]; H = P['pelvis'][0]
S = {n: P['up' + n][1] for n in 'LR'}; E = {n: P['fore' + n][1] for n in 'LR'}; G = {n: P['cuff' + n][0][:, 1] for n in 'LR'}; W = {n: P['cuff' + n][1] + G[n] * .04 for n in 'LR'}  # poignet, sur la manchette du gant
def torso(X):
    d = ell(X, loc('chest', (0, .34, .0)), C, (.19, .2, .135)); d = smin(d, ell(X, loc('chest', (0, .14, .01)), C, (.17, .19, .125)), .08)
    d = smin(d, ell(X, loc('pelvis', (0, -.05, -.015)), H, (.19, .19, .172)), .08); d = smin(d, cap(X, loc('chest', (0, .42, .0)), loc('chest', (0, .53, .015)), .085, .062), .05)
    for s in (-1, 1): d = smin(d, cap(X, loc('chest', (s * .09, .445, -.01)), loc('chest', (s * .215, .45, -.02)), .085, .08), .06)  # épaulières
    return d
def bras(X, n):
    s = -1 if n == 'L' else 1; sh = S[n] + C @ A(s * .02, .0, 0)
    d = cap(X, sh, S[n] * .45 + E[n] * .55, .078, .066); d = smin(d, cap(X, S[n] * .45 + E[n] * .55, E[n], .064, .06), .04)
    d = smin(d, ell(X, E[n], P['fore' + n][0], (.064, .066, .066)), .03); d = smin(d, cap(X, E[n], W[n], .057, .046), .03)
    c = P['cuff' + n][1]; return smin(d, cap(X, c + G[n] * .112, c, .071, .056), .02)  # manchette du gant : la manche tombe par-dessus
def volume(X, k=.045): d = torso(X); return smin(smin(d, bras(X, 'L'), k), bras(X, 'R'), k)

# ---------- ce que ../gardien/tenue.py et habit.py lisent en plus ----------
COU_Y, COU_Z, COU_R, BAS, EVASE = .46, .008, .082, .045, (0, 0)
def cuisses(X):
    d = np.full(X.shape[:-1], 9.)
    for n in 'LR': a, b = P['thigh' + n][1], P['shin' + n][1]; d = np.minimum(d, cap(X, a, a * .1 + b * .9, .116, .114))
    return smin(d, ell(X, loc('pelvis', (0, -.02, -.015)), H, (.186, .155, .158)), .04)
def obstacle(X): return np.minimum(volume(X), cuisses(X))
def dessine(e):
    """Dessin du maillot : e = variables de habit.py (points en repère bassin yp, buste yc ; colle, pose_, band…)."""
    import os
    from PIL import Image
    from cuir import texte
    ICI = os.path.dirname(os.path.abspath(__file__)); hexa = e['hexa']; BLEU, MARINE, BLANC, JAUNE = map(hexa, ('1a48b8', '0c1c40', 'e8e9e6', 'f2b21c')); yp, yc, p3, A, pose_, band, aa, colle, isarm, corps_ = (e[k] for k in ('yp', 'yc', 'p3', 'A', 'pose_', 'band', 'aa', 'colle', 'isarm', 'corps_')); A[:] = BLEU
    y = yp[:, 1] - .10 * np.maximum(0, yp[:, 2])  # bandes du bas, relevées devant
    for a, b, col in ((-.4, -.052, MARINE), (-.040, -.026, BLANC), (-.026, .022, MARINE), (.022, .036, BLANC)): pose_(band(y, a, b) * corps_, col)
    for i, n in enumerate('LR'):
        x = (p3 - E[n]) @ norm(W[n] - E[n]) / np.linalg.norm(W[n] - E[n])
        for a, b, col in ((.12, .20, BLANC), (.20, .48, MARINE), (.48, .56, BLANC)): pose_(band(x, a, b) * isarm[i], col)
    k = np.minimum(yc[:, 1] - .43 - .10 * abs(yc[:, 0]), (.275 - abs(yc[:, 0])) * .9)
    for i, n in enumerate('LR'): k = np.where(isarm[i] > .5, np.minimum(k, .25 * np.linalg.norm(E[n] - S[n]) - (p3 - S[n]) @ norm(E[n] - S[n])), k)  # pas sur la manche
    pose_(aa(k + .012), BLANC); pose_(aa(k), MARINE)  # empiècement
    col_ = np.hypot(yc[:, 0] / 1.12, yc[:, 2] - COU_Z - .35 * (yc[:, 1] - COU_Y - .03)); pose_(aa(.104 - col_) * (yc[:, 1] > .43), BLANC); pose_(aa(.097 - col_) * (yc[:, 1] > .43), BLEU)
    F = f'{ICI}/Anton-Regular.ttf'; colle(texte('9', F, 900, BLANC, MARINE, 34), 0, .175, .17, False); colle(texte('TÊTE HAUTE', F, 300, BLANC), 0, .362, .27, False)
    colle(Image.open(f'{ICI}/../../../assets/logo-club-ecusson.png').convert('RGBA'), 0, .235, .235, True)
