"""Visage : corps libre MakeHuman (données CC0, dépôt makehumancommunity/mpfb2), tête seule."""
import gzip, os, numpy as np
from PIL import Image
D = os.environ.get('MPFB', '/tmp/claude-0/s/383232972230/scratchpad/mpfb/src/mpfb/data')
def charge():
    v, vt, faces, g = [], [], {}, ''
    for l in open(f'{D}/3dobjs/base.obj'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f': faces.setdefault(g, []).append([[int(x) - 1 for x in q.split('/')[:2]] for q in p[1:]])
    v = np.array(v)
    def cible(n, k):
        for l in gzip.open(f'{D}/targets/macrodetails/{n}.target.gz', 'rt'):
            p = l.split()
            if len(p) == 4 and p[0][0] != '#': v[int(p[0])] += k * np.array([float(x) for x in p[1:]])
    for a, ka in (('child', .45), ('young', .55)):
        for s in ('male', 'female'):
            for r in ('caucasian', 'african', 'asian'): cible(f'{r}-{s}-{a}', ka / 6)
            cible(f'universal-{s}-{a}-averagemuscle-averageweight', ka / 2)
    return v, np.array(vt), faces
def tete():
    """Renvoie la peau et les yeux : (points, faces, masque des lèvres), (points, faces, centre) en mètres, repère Unity de la tête."""
    v, vt, F = charge(); eye = [np.unique([i for q in F[f'helper-{s}-eye'] for i, _ in q]) for s in 'lr']; ce = [v[i].mean(0) for i in eye]; mid = (ce[0] + ce[1]) / 2; rg = np.linalg.norm(v[eye[0]] - ce[0], axis=1).max()
    k = .098; place = lambda q: (q - mid) * [-k, k, k] + [0, .083, .122]   # yeux au milieu de la fente de la grille
    body = [q for q in F['body'] if all(v[i, 1] > mid[1] - 1.75 for i, _ in q)]
    lip = np.asarray(Image.open(f'{D}/textures/mpfb_lips.jpg').convert('L')) / 255.; idx = np.unique([i for q in body for i, _ in q]); new = {i: j for j, i in enumerate(idx)}; m = np.zeros(len(idx))
    for q in body:
        for i, t in q: x, y = vt[t]; m[new[i]] = lip[min(int((1 - y) * lip.shape[0]), lip.shape[0] - 1), min(int(x * lip.shape[1]), lip.shape[1] - 1)]
    out = [(place(v[idx]), np.array([[new[i] for i, _ in q] for q in body]), m)]
    for s, i in zip('lr', eye): n = {a: b for b, a in enumerate(i)}; out.append((place(v[i]), np.array([[n[a] for a, _ in q] for q in F[f'helper-{s}-eye']]), place(v[i].mean(0))))
    return out, rg * k
if __name__ == '__main__':
    (p, l, r), rg = tete(); print('peau', len(p[0]), len(p[1]), 'min', p[0].min(0).round(3), 'max', p[0].max(0).round(3), 'lèvres', (p[2] > .5).sum(), 'yeux', l[2].round(3), r[2].round(3), rg.round(4), 'bouche', p[0][p[2] > .5].mean(0).round(3))
