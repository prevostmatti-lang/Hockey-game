"""Ombres fines : pour chaque sommet, la part de lumière d'ambiance qui arrive jusqu'à lui (occlusion), calculée par Blender sur le gardien
assemblé, moyenne debout + papillon. python3 ombre.py -> ombre.pkl {pièce: 0…1}, lu par export.py."""
import sys, pickle, numpy as np
from b import *; import voir
from voir import P, OUT, gardien, cuir
H = pickle.load(open(f'{OUT}/habit.pkl', 'rb')); somme = {}
for d in (0, 1):
    s = reset(); studio(s, ice=False); gardien(cuir(), d)  # sans la glace : elle renvoie la lumière
    s.cycles.samples = 48; s.world.light_settings.distance = .45; bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        n = {'Crosse': 'crosse', 'Maillot': 'maillot'}.get(o.name.split('.')[0], o.name.split('.')[0])
        if n not in P and n != 'maillot': continue
        a = o.data.color_attributes.new(name='ombre', type='FLOAT_COLOR', domain='POINT'); o.data.color_attributes.active_color = a
        for q in bpy.data.objects: q.select_set(q is o)
        bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        c = np.empty(len(o.data.vertices) * 4, np.float32); a.data.foreach_get('color', c); somme.setdefault(n, []).append(c.reshape(-1, 4)[:, 0])
R = {}
for n, L in somme.items():
    q = H if n == 'maillot' else P[n]; assert all(len(x) == len(q['v']) for x in L), n; a = np.mean(L, 0)
    for _ in range(2):  # lisse le grain du calcul d'un sommet à ses voisins
        m = a.copy(); k = np.ones(len(a))
        for i, j in ((0, 1), (1, 2), (2, 0)): np.add.at(m, q['t'][:, i], a[q['t'][:, j]]); np.add.at(k, q['t'][:, i], 1)
        a = m / k
    R[n] = np.clip(a, 0, 1); print(f'{n:13} moyenne {a.mean():.2f}  min {a.min():.2f}')
pickle.dump(R, open(f'{OUT}/ombre.pkl', 'wb'))
