"""Images de contrôle. python3 voir.py piece <nom> [azimuts…]"""
import os, sys, pickle, numpy as np
from b import *; from pose import pose, tour, euler, A
from PIL import Image
def tex(n, im):
    C, G, Z = im
    for k, I in (('t', Image.fromarray((np.dstack([C, G]) * 255 + .5).astype(np.uint8), 'RGBA')), ('r', Image.fromarray((Z * 255 + .5).astype(np.uint8)))): t = f'{OUT}/{os.getpid()}.png'; I.save(t); os.replace(t, f'{OUT}/{k}-{n}.png')  # d'un coup : plusieurs vues tournent en même temps
    return mat(n, tex=f'{OUT}/t-{n}.png', normal=f'{OUT}/r-{n}.png', rough_a=True)
def peau(q, Q):  # os posés par rapport à la posture de base
    B = tour(); v = 0
    for i, n in enumerate(q['os']): (R0, t0), (R, t) = B[n][:2], Q[n][:2]; v = v + q['w'][:, i:i + 1] * ((q['v'] - t0) @ R0 @ R.T + t)
    return v
PAIRES = {'gant': 'palm', 'manchette': 'cuff', 'bas': 'shin', 'patin': 'foot', 'support': 'foot', 'lame': 'foot'}
def materiaux(R):
    M = {n: tex(n, im) for n, (q, im) in R.items()}
    G = os.environ.get('GARDIEN', '/tmp/claude-0/s/383232972230/scratchpad/gardien'); M['visage'] = mat('Cuir', tex=f'{G}/planche.png', rough_a=True); M['grille'] = mat('Acier', (.20, .20, .21), .3, 1); return M
def joueur(Q, M, R, H, V, dx=0):
    """Assemble le joueur dans la posture Q ; renvoie rien, tout est dans la scène."""
    o = A(dx, 0, 0); at = lambda n: (Q[n][0], Q[n][1] + o)
    for n, os_ in PAIRES.items():
        q = R[n][0]
        for c in 'LR': m = c == 'L'; mesh(n, q['v'] * ([-1, 1, 1] if m else 1), q['t'][:, ::-1] if m else q['t'], M[n], q['uv'], T=at(os_ + c))
    for n, b in (('casque', 'head'), ('cou', 'head'), ('crosse', 'stick')):
        if n not in R: continue
        q = R[n][0]; mesh(n, q['v'], q['t'], M[n], q['uv'], T=at(b))
    for n in ('visage', 'grille'):
        if n in V: q = V[n]; mesh(n, q['v'], q['t'], M[n], q['uv'], T=at('head'))
    q = R['culotte'][0]; mesh('culotte', peau(q, Q) + o, q['t'], M['culotte'], q['uv']); mesh('maillot', peau(H, Q) + o, H['t'], M['maillot'], H['uv'])
def charge():
    G = os.environ.get('GARDIEN', '/tmp/claude-0/s/383232972230/scratchpad/gardien'); V = pickle.load(open(f'{G}/pieces.pkl', 'rb')); f = f'{OUT}/grille.pkl'
    V = {'visage': V['visage'], **({'grille': pickle.load(open(f, 'rb'))} if os.path.exists(f) else {})}; R = pickle.load(open(f'{OUT}/sculptes.pkl', 'rb')); return R, R['maillot'][0], V
VUES = {'dos': ((0, 2.3, -3.6), 26), 'trois': ((-2.4, 1.7, -2.4), 28), 'face': ((.9, 1.2, 3.4), 28), 'cote': ((3.2, 1.2, .8), 28)}
VUES.update(teteF=((.12, 1.36, 1.7), 17), teteC=((1.35, 1.38, .9), 17), mainsF=((-.3, 1.0, 2.0), 24), mainsH=((.2, 2.4, .9), 24), mainsD=((1.6, 1.0, 1.2), 24), mainsG=((-1.7, 1.1, .7), 24), tete=((.55, .1 + 1.45, 1.6), 22), gants=((-.2, 1.1, 1.9), 22), pieds=((-1.3, .6, .9), 22), jeu=((0, 2.7, -4.6), 20)); CIBLE = dict(teteF=(0, 1.31, .3), teteC=(0, 1.31, .3), mainsF=(-.05, .8, .4), mainsH=(-.05, .8, .4), mainsD=(-.05, .8, .4), mainsG=(-.05, .8, .4), tete=(.0, 1.28, .3), gants=(-.05, .8, .4), pieds=(0, .2, .05), jeu=(.05, .75, 0))
def photo(s, clair=0):  # studio gris des planches : peu de lumière d'ambiance, une grande source devant, deux bords clairs
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' or o.name.startswith('Glace')]: bpy.data.objects.remove(o)
    w = s.world.node_tree.nodes['Background']; w.inputs[0].default_value = (.6, .62, .66, 1); w.inputs[1].default_value = .32 + .28 * clair; from mathutils import Vector
    for at, size, power in (((-2.4, -3.2, 3.6), 1.4, 170), ((2.8, -1.6, 2.6), 1.6, 50), ((-2.2, 2.6, 3.2), 1.2, 170), ((2.4, 2.8, 3.4), 1.2, 170)):
        d = bpy.data.lights.new('L', 'AREA'); d.size = size; d.energy = power; o = bpy.data.objects.new('L', d); bpy.context.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector((0, 0, .7)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    mesh('Sol', [(-30, 0, -30), (-30, 0, 30), (30, 0, 30), (30, 0, -30)], [(0, 1, 2, 3)], mat('Sol', (.16, .16, .16) if clair else (.16, .17, .185), .6))
if __name__ == '__main__' and sys.argv[1] not in ('piece', 'gestes', 'tour'):
    R, H, V = charge(); s = reset(); studio(s); s.cycles.max_bounces = 3; M = materiaux(R); joueur(pose(haut=.07, ecart=.07), M, R, H, V)
    photo(s)
    for v in sys.argv[1:]: at, fov = VUES[v]; shot(s, f'{OUT}/j-{v}.png', at, CIBLE.get(v, (.08, .72, .05)), fov, *(((900, 980), 40) if os.environ.get('BEAU') else ((560, 610), 14)))
if __name__ == '__main__' and sys.argv[1] == 'tour':  # face, profil et dos sur une image, comme la planche ; tour <zoom> pour un détail
    R, H, V = charge(); s = reset(); studio(s); s.cycles.max_bounces = 3; photo(s, 1); M = materiaux(R); R.pop('crosse')
    for dx, a in ((1.192, 0), (.042, -90), (-1.183, 180)): G = euler(0, a, 0); joueur({n: (G @ r, G @ t) for n, (r, t) in tour().items()}, M, R, H, V, dx)
    z = sys.argv[2] if len(sys.argv) > 2 else 'tout'; at, vers, fov, px = {'tout': ((0, .95, 14), (0, .95, 0), 15.02, (1500, 844)), 'haut': ((0, 1.45, 14), (0, 1.45, 0), 15, (2000, 640)), 'bas': ((0, .5, 14), (0, .42, 0), 15.8, (1500, 500)), 'pied': ((0, .2, 14), (0, .20, 0), 4, (1000, 460))}[z]
    shot(s, f'{OUT}/j-tour-{z}.png', at, vers, fov, px, 40 if os.environ.get('BEAU') else 16)
def pieces(): R, H, V = charge(); return {**{n: q for n, (q, _) in R.items()}, 'maillot': H, **{n: V[n] for n in V if n != 'visage'}}
def scenes(): R, H, V = charge(); return [lambda k=k: joueur(pose(**k), materiaux(R), R, H, V) for k in ({}, dict(speed=6, phase=.4), dict(speed=6, phase=.9))]
if __name__ == '__main__' and sys.argv[1] == 'gestes':
    R, H, V = charge(); s = reset(); studio(s); M = materiaux(R)
    for i, k in enumerate((dict(speed=6, phase=.4), dict(speed=6, phase=.9), dict(load=1, twist=.5, swing=.4), dict(speed=4, swing=-1.1, lift=.6, twist=-.6))): joueur(pose(**k), M, R, H, V, i * 1.45 - 2.1)
    v = sys.argv[2]; shot(s, f'{OUT}/g-{v}.png', {'dos': (0, 2.6, -7), 'face': (0, 1.6, 7)}[v], (.05, .68, 0), 42, (1500, 520), 10)
if __name__ == '__main__' and sys.argv[1] == 'piece':
    R = pickle.load(open(f'{OUT}/sculptes.pkl', 'rb')); n = sys.argv[2]; az = [float(a) for a in sys.argv[3:]] or [0, 90, 180, 270]; s = reset(); studio(s, ice=False); q, im = R[n]; m = tex(n, im); c = (q['v'].max(0) + q['v'].min(0)) / 2; e = np.linalg.norm(q['v'].max(0) - q['v'].min(0))
    for i, a in enumerate(az): mesh(n, q['v'], q['t'], m, q['uv'], T=(euler(0, a, 0), A(-(i - (len(az) - 1) / 2) * e * .85, .6, 0) - euler(0, a, 0) @ c))
    shot(s, f'{OUT}/v-{n}.png', (0, .6 + e * .8, e * 4.4), (0, .6, 0), 42, (1300, 460), 10)
