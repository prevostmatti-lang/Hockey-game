"""Contrôle : le manche de la crosse ne traverse la planche du bouclier dans aucune posture (marge en mm, négatif = traverse)."""
import os, pickle, numpy as np
from pose import pose, norm, A
P = pickle.load(open(os.environ.get('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien') + '/pieces.pkl', 'rb')); q = P['crosse']; R0, t0 = pose(0)['shaft']; v = ((q['v'] - t0) @ R0)[q['w'][:, 0] > .99]; pire = 9
for nom, k in [('debout', {}), ('main basse', dict(cover=(0, 1, 1, 1, 1))), ('entre-jambes', dict(cover=(1, 1, 1, 1, 0))), ('mi-papillon', dict(down=.5)), ('papillon', dict(down=1)), ('papillon bas', dict(down=1, cover=(0, 1, 1, 1, 1)))] + [(f'arrêt {x} {y}', dict(down=.45, droite=(x, y, .26))) for x in (.3, .5, .7) for y in (.5, .75, 1.)]:
    Q = pose(**k); R, t = Q['shaft']; B, o = Q['blocker']; w = (v @ R.T + t - o) @ B; k = (abs(w[:, 0]) < .115) & (w[:, 1] > -.18) & (w[:, 1] < .25)
    dos = .046 - .022 * np.maximum(0, (w[k, 1] - .08) / .155)**2; m = 1000 * (dos - w[k, 2]).min(); pire = min(pire, m); print(f'{nom:16} {m:6.1f} mm')
assert pire > 0, 'le manche traverse le bouclier'

# rien ne dépasse des jambières : vues du tireur, on cherche des morceaux de patin visibles ; et tout touche la glace sans s'y enfoncer
def vus(cam, B, J):  # part des points du patin qu'aucune jambière ne cache, en %
    T = np.concatenate([v[t] for v, t in J]); e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; tv = cam - T[:, 0]; q = np.cross(tv, e1); n = k = 0
    for v, t in B:
        for p in v[t].mean(1)[::3]:
            d = p - cam; h = np.cross(d, e2); a = (e1 * h).sum(1) + 1e-15; u = (tv * h).sum(1) / a; w = (q @ d) / a; l = (e2 * q).sum(1) / a; n += 1; k += not ((u >= 0) & (w >= 0) & (u + w <= 1) & (l > 0) & (l < .9999)).any()
    return round(100 * k / n, 1)
if __name__ == '__main__':
  for nom, k in [('debout', {}), ('coins ouverts', dict(cover=(1, 1, 0, 0, 1))), ('jambes ouvertes', dict(cover=(1, 1, 1, 1, 0))), ('descente', dict(down=.5)), ('papillon', dict(down=1))]:
    Q = pose(**k); J = []; B = []; bas = []
    for n, s in (('L', -1), ('R', 1)):
        for piece, os_, L in (('jambiere', 'pad', J), ('patin', 'boot', B)): R, t = Q[os_ + n]; v = P[piece]['v'] * [s, 1, 1] @ R.T + t; L.append((v, P[piece]['t'])); bas.append(round(1000 * v[:, 1].min(), 1))
    r = [vus(A(x, h, 6), B, J) for x, h in ((0, 1.6), (0, .8), (2.2, 1.6))]
    print(f'{nom:16} bas (mm) {[float(b) for b in bas]}  patin visible : face {r[:2]} %, côté {r[2]} %'); assert max(r[:2]) < .5 and min(bas) > -1
