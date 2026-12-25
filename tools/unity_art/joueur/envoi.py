"""Écrit le joueur pour Unity : Models/joueur.bytes (pièces, format dans ../gardien/export.py), Models/player.bytes (articulations),
Art/joueur*.png (planche + relief) et Art/maillot-joueur*.png."""
import json, pickle, struct, numpy as np
from PIL import Image
from export import ecris, image, OUT, RES
from planche import S; from pose import J; import voir
P = voir.pieces(); R = pickle.load(open(f'{OUT}/sculptes.pkl', 'rb')); C = np.full((2048, 2048, 4), .5); Z = np.full((2048, 2048, 3), .5); Z[..., 2] = 1; pris = np.zeros((2048, 2048), bool)
for n, (q, (c, g, z)) in R.items():
    (w, h), (x, y) = S[n][6:8]; assert not pris[y:y + h, x:x + w].any() and x + w <= 2048 and y + h <= 2048, n; pris[y:y + h, x:x + w] = True
    C[y:y + h, x:x + w] = np.dstack([c, g]); Z[y:y + h, x:x + w] = z; uv = q['uv']; P[n] = {**q, 'uv': np.stack([(x + uv[:, 0] * w) / 2048, 1 - (y + (1 - uv[:, 1]) * h) / 2048], 1)}
Image.fromarray((C * 255 + .5).astype(np.uint8), 'RGBA').save(f'{OUT}/planche.png'); Image.fromarray((Z * 255 + .5).astype(np.uint8)).save(f'{OUT}/relief.png')
# sous le maillot, la culotte rentre un peu : elle ne perce pas le tissu quand les hanches bougent
from pieces import RP, TP, sm
q = P['culotte']; y = (q['v'] - TP) @ RP; q['v'] = q['v'] - q['n'] * (.016 * sm(y[:, 1], -.05, .0) * sm(-y[:, 2], -.06, .02))[:, None]
parts = ecris('joueur', P, pickle.load(open(f'{OUT}/ombre.pkl', 'rb')))
for a in (('planche', 'joueur', 2048), ('relief', 'joueur-relief', 1024), ('maillot', 'maillot-joueur', 2048), ('relief-maillot', 'maillot-joueur-relief', 1024)): image(*a)
j = json.dumps(dict(joints={k: [round(-float(v[0]), 4), round(float(v[1]), 4), round(float(v[2]), 4)] for k, v in J.items()})).encode(); open(f'{RES}/Models/player.bytes', 'wb').write(struct.pack('<i', len(j)) + j)
print(sum(p['nt'] * (2 if p['name'] in voir.PAIRES else 1) for p in parts), 'triangles à l’écran, sans le visage')
