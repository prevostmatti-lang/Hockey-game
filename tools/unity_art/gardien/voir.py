"""Images de contrôle : python3 voir.py <vue> …  (pièces isolées ou gardien complet)"""
import sys, pickle, numpy as np
from b import *; from pose import pose, A, euler
P = pickle.load(open(f'{OUT}/pieces.pkl', 'rb'))
ACIER = {}
def pose_piece(n, m, T=None, miroir=False):
    q = P[n]
    if n == 'grille_acier': m = mat('Acier', (.75, .77, .8), .22, 1)
    v, t = q['v'], q['t']
    if miroir: v, t = v * [-1, 1, 1], t[:, ::-1]
    return mesh(n, v, t, m, q['uv'], T=T)
def cuir(): return mat('Cuir', tex=f'{OUT}/planche.png', normal=f'{OUT}/relief.png', rough_a=True)
def peau(q, Q):  # os posés par rapport à la posture debout
    B = pose(0); v = 0
    for i, n in enumerate(q['os']): (R0, t0), (R, t) = B[n][:2], Q[n][:2]; v = v + q['w'][:, i:i + 1] * ((q['v'] - t0) @ R0 @ R.T + t)
    return v
def gardien(m, d=0., **k):
    """Assemble toutes les pièces dans la posture d (0 debout, 1 papillon)."""
    Q = pose(d, **k); I = np.eye(3)
    for s, mi in (('L', True), ('R', False)):
        pose_piece('jambiere', m, Q['pad' + s], mi); pose_piece('patin', m, Q['boot' + s], mi); R, t, l = Q['thigh' + s]; pose_piece('cuisse', m, (R * [1, l, 1], t), mi)
    for n, b in (('bouclier', 'blocker'), ('mitaine', 'mitt'), ('masque', 'head'), ('grille_acier', 'head'), ('visage', 'head'), ('cou', 'head'), ('culotte', 'pelvis')): pose_piece(n, m, Q[b])
    q = P['crosse']; mesh('Crosse', peau(q, Q), q['t'], m, q['uv']); q = pickle.load(open(f'{OUT}/habit.pkl', 'rb'))
    mesh('Maillot', peau(q, Q), q['t'], mat('Tissu', tex=f'{OUT}/maillot.png', normal=f'{OUT}/relief-maillot.png', rough_a=True), q['uv']); return Q
def pieces(): return {**P, 'maillot': pickle.load(open(f'{OUT}/habit.pkl', 'rb'))}
def scenes(): return [lambda d=d: gardien(cuir(), d) for d in (0, 1)]
if __name__ == '__main__':
    for vue in sys.argv[1:]:
        s = reset(); studio(s); m = cuir(); I = np.eye(3); f = f'{OUT}/{vue}.png'
        if vue in ('trio', 'dos'):
            for n, x, y in (('jambiere', .3, .05), ('bouclier', -.1, .45), ('mitaine', -.42, .4)): pose_piece(n, m, (I, np.array([x, y, 0])))
            shot(s, f, (-.5, .9, 3) if vue == 'trio' else (.8, 1, -3), (-.05, .46, 0), 22, (900, 800), 16)
        if vue == 'details':
            Q = pose(0)
            for n, T in (('masque', (I, A(.25, .3, 0))), ('grille_acier', (I, A(.25, .3, 0))), ('visage', (I, A(.25, .3, 0))), ('cou', (I, A(.25, .3, 0))), ('patin', (euler(0, 50, 0), A(-.3, .12, .1))), ('cuisse', (np.eye(3) * [1, .42, 1], A(-.62, .05, -.1)))): pose_piece(n, m, T)
            shot(s, f, (.35, .75, 2.4), (-.05, .3, 0), 26, (1100, 800), 20)
        if vue == 'masque':
            for x, r in ((-.3, 0), (.0, -42), (.3, -88), (.6, 180)):
                for n in ('visage', 'masque', 'grille_acier', 'cou'): pose_piece(n, m, (euler(0, r, 0), A(-x + .15, .3, 0)))
            shot(s, f, (.0, .45, 2.6), (0, .36, 0), 27, (1400, 560), 20)
        if vue == 'mitaine':
            for x, r in ((-.4, (0, 0, 0)), (.02, (0, 180, 0)), (.44, (0, 215, 0))): pose_piece('mitaine', m, (euler(*r), A(-x + .17, .3, 0)))
            shot(s, f, (.15, .4, 2.6), (.15, .32, 0), 27, (1200, 600), 20)
        if vue == 'crosse':
            for x, d in ((.45, 0), (-.45, 1)): q = P['crosse']; v = peau(q, pose(d)); mesh('Crosse', v + A(x, 0, 0) - pose(d)['blade'][1] * [1, 0, 1], q['t'], m, q['uv'])
            shot(s, f, (.0, .5, 2.8), (0, .5, 0), 30, (1000, 700), 20)
        if vue in ('debout', 'papillon', 'cote', 'arriere'):
            gardien(m, 1 if vue == 'papillon' else 0)
            shot(s, f, {'cote': (2.6, 1.3, 2.4), 'arriere': (-1.8, 1.5, -3)}.get(vue, (.2, 1.0, 3.7)), (0, .6, 0), 27, (800, 700), 14)
