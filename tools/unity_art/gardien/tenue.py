"""Maillot : tissu simulé (Blender) sur le corps équipé, en posture debout. Sortie : maillot.npz (repère Unity).
Sert aussi au joueur : `corps` est alors ../joueur/corps.py (voir son README), qui donne en plus l'obstacle, le col et la longueur."""
import sys, numpy as np
VOX, PLI, AMPLE, NOM = [float(x) for x in (sys.argv[1:4] or ('.016', '2', '.05'))] + [sys.argv[4] if len(sys.argv) > 4 else 'maillot']
from b import *; from corps import *; import corps
OBST, COU_Y, COU_Z, COU_R, BAS = (getattr(corps, k, v) for k, v in (('obstacle', None), ('COU_Y', .44), ('COU_Z', .055), ('COU_R', .098), ('BAS', .075))); EVASE = getattr(corps, 'EVASE', (.1, .16))  # valeurs du gardien par défaut
from skimage.measure import marching_cubes
h = .008; lo, hi = A(-.75, .25, -.55), A(.75, 1.4, .7)
g = np.stack(np.meshgrid(*[np.arange(lo[i], hi[i], h) for i in range(3)], indexing='ij'), -1).astype(np.float32); D = np.concatenate([volume(q) for q in np.array_split(g, 12)])
def surf(level, D=D):
    v, f, _, _ = marching_cubes(D, level, spacing=(h,) * 3); v = v + lo
    a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); vol = (a * v[f[:, 0]]).sum()
    return v, f if vol > 0 else f[:, ::-1]
s = reset(); s.gravity = (0, 0, -9.81)
body = mesh('Corps', *(surf(0) if OBST is None else surf(0, np.concatenate([OBST(q) for q in np.array_split(g, 12)])))); body.modifiers.new('c', 'COLLISION'); body.collision.thickness_outer = .006; body.collision.cloth_friction = 12
v, f = surf(.022); shirt = mesh('Maillot', v, f)
r = shirt.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = VOX
bpy.context.view_layer.objects.active = shirt; shirt.select_set(True); bpy.ops.object.modifier_apply(modifier='r')
v, f = back(shirt); bpy.data.objects.remove(shirt)
# ouvertures : col, poignets, bas du maillot (plus long derrière)
q = (v - P['chest'][1]) @ C; keep = ~((q[:, 1] > COU_Y) & (np.hypot(q[:, 0] / 1.12, q[:, 2] - COU_Z - .35 * (q[:, 1] - COU_Y - .03)) < COU_R))
for n in 'LR':
    d = norm(W[n] - E[n]); keep &= ~(((v - E[n]) @ d > np.linalg.norm(W[n] - E[n]) * .93) & (np.linalg.norm(v - W[n], axis=1) < .16))
z = (v - P['pelvis'][1]) @ H; keep &= z[:, 1] > -BAS - .03 * (z[:, 2] < 0)
if OBST is not None: keep &= OBST(v) > .012  # devant, il s'arrête sur les cuisses
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
e = np.array([(t[i], t[i - 1]) for t in f if keep[list(t)].all() for i in range(len(t))]); lab = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(v),) * 2))[1]; keep &= lab == np.bincount(lab[keep]).argmax()  # pas de miettes de tissu
new = np.cumsum(keep) - 1; f = [tuple(new[list(t)]) for t in f if keep[list(t)].all()]; v = v[keep]
# un peu plus large en bas : le maillot tombe par-dessus la culotte
z = (v - P['pelvis'][1]) @ H; arm = np.minimum(bras(v, 'L'), bras(v, 'R')) < torso(v)
k = np.clip((.25 - z[:, 1]) / .3, 0, 1) * ~arm; v[:, 0] *= 1 + EVASE[0] * k; v[:, 2] = P['pelvis'][1][2] + (v[:, 2] - P['pelvis'][1][2]) * (1 + EVASE[1] * k)
def ourlet(v, f, n=12):
    # bords nets : on lisse les ouvertures le long de leur contour
    from collections import Counter
    e = Counter(tuple(sorted((t[i], t[(i + 1) % len(t)]))) for t in f for i in range(len(t))); rim = {}
    for (a, b), c in e.items():
        if c == 1: rim.setdefault(a, []).append(b); rim.setdefault(b, []).append(a)
    k = np.array([i for i in rim if len(rim[i]) == 2]); nb = np.array([rim[i] for i in k])
    for _ in range(n): v[k] = .5 * v[k] + .25 * (v[nb[:, 0]] + v[nb[:, 1]])
    return v
v = ourlet(v, f); shirt = mesh('Maillot', v, f); print('maillot', len(v), 'points')
q = (v - P['chest'][1]) @ C; pin = shirt.vertex_groups.new(name='tenu'); pin.add([int(i) for i in np.where((q[:, 1] > COU_Y - .01) & (np.hypot(q[:, 0], q[:, 2] - COU_Z) < COU_R + .032))[0]], 1, 'REPLACE')
for n in 'LR':
    d = norm(W[n] - E[n]); a = (v - E[n]) @ d / np.linalg.norm(W[n] - E[n]); pin.add([int(i) for i in np.where((a > .86) & (np.linalg.norm(v - W[n], axis=1) < .16))[0]], 1, 'REPLACE')
c = shirt.modifiers.new('t', 'CLOTH'); t = c.settings; t.quality = 5; t.mass = .25; t.tension_stiffness = t.compression_stiffness = 14; t.shear_stiffness = 5; t.bending_stiffness = PLI
t.tension_damping = t.compression_damping = 6; t.air_damping = 2; t.vertex_group_mass = 'tenu'; t.shrink_min = -AMPLE
if OBST is not None: t.vertex_group_shrink = 'tenu'; t.shrink_max = 0  # l'ampleur s'arrête au bord des manches et au col, sinon l'ourlet frise
c.collision_settings.collision_quality = 2; c.collision_settings.distance_min = .006; c.collision_settings.use_self_collision = False
N = 36; c.point_cache.frame_end = N; s.frame_end = N
import time; t0 = time.time()
for i in range(1, N + 1): s.frame_set(i)
dg = bpy.context.evaluated_depsgraph_get(); e = shirt.evaluated_get(dg); w = np.zeros(len(e.data.vertices) * 3); e.data.vertices.foreach_get('co', w); w = b2u(w.reshape(-1, 3)); w = ourlet(w, f, 4)
print('simulation', round(time.time() - t0), 's, déplacement moyen', np.abs(w - v).mean().round(4), 'max', np.abs(w - v).max().round(3))
F = np.array([q if len(q) == 4 else (*q, q[-1]) for q in f]); np.savez(f'{OUT}/{NOM}.npz', v=w, v0=v, f=F)
if __name__ == '__main__':
    for o in (body, shirt): bpy.data.objects.remove(o)
    studio(s); o = mesh('Maillot', w, f, mat('Rouge', (.55, .02, .03), .75)); o.modifiers.new('s', 'SUBSURF').render_levels = 1
    for i, at in enumerate([(0, 1.1, 3), (-2.2, 1.3, 2)]): shot(s, f'{OUT}/{NOM}-{i}.png', at, (0, .8, 0), 26, (420, 420), 10)
