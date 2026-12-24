"""Contrôle : le manche de la crosse ne traverse la planche du bouclier dans aucune posture (marge en mm, négatif = traverse)."""
import os, pickle, numpy as np
from pose import pose
P = pickle.load(open(os.environ.get('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien') + '/pieces.pkl', 'rb')); q = P['crosse']; R0, t0 = pose(0)['shaft']; v = ((q['v'] - t0) @ R0)[q['w'][:, 0] > .99]; pire = 9
for nom, k in [('debout', {}), ('main basse', dict(cover=(0, 1, 1, 1, 1))), ('entre-jambes', dict(cover=(1, 1, 1, 1, 0))), ('mi-papillon', dict(down=.5)), ('papillon', dict(down=1)), ('papillon bas', dict(down=1, cover=(0, 1, 1, 1, 1)))] + [(f'arrêt {x} {y}', dict(down=.45, droite=(x, y, .26))) for x in (.3, .5, .7) for y in (.5, .75, 1.)]:
    Q = pose(**k); R, t = Q['shaft']; B, o = Q['blocker']; w = (v @ R.T + t - o) @ B; k = (abs(w[:, 0]) < .115) & (w[:, 1] > -.18) & (w[:, 1] < .25)
    dos = .046 - .022 * np.maximum(0, (w[k, 1] - .08) / .155)**2; m = 1000 * (dos - w[k, 2]).min(); pire = min(pire, m); print(f'{nom:16} {m:6.1f} mm')
assert pire > 0, 'le manche traverse le bouclier'
