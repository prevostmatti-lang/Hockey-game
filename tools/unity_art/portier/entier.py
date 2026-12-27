"""Le gardien entier en posture de base, à côté de la planche. python3 entier.py <sortie> <face|profil|dos|trois> [pièces à retirer…]"""
from voir import *
from posture import B
VUES = dict(face=((14, 70, 660, 975), 0), profil=((690, 70, 1140, 975), 90), dos=((1210, 70, 1890, 975), 180), trois=(None, 35))
from crosse import base
def rot(x, y, z):  # comme Quaternion.Euler (z, puis x, puis y)
    x, y, z = np.radians([x, y, z]); c, s = np.cos, np.sin
    return np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]) @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]]) @ np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]])
TILT, MAIN = rot(-8, -16, 10), A_(.045, .012, -.045)
MOLLET = base(A_(0, .435, -.085) - A_(.044, .10, -.170), A_(0, 0, 1)), A_(0, .435, -.085)      # le bas de jambe est tenu par la jambière
def pose(q, R, t, miroir=False):
    q = dict(q); v = q['v'] * ([-1, 1, 1] if miroir else 1); q['v'] = v @ R.T + t; q['n'] = (q['n'] * ([-1, 1, 1] if miroir else 1)) @ R.T if 'n' in q else None
    if miroir: q['t'] = q['t'][:, ::-1]
    return q
def scene(sans=()):
    Q = []; a = os.path.dirname(OUT) + '/gardien2'
    def met(nom, R, t, m=False, avec=()):
        if nom in sans or not os.path.exists(f'{OUT}/sculptes/{nom}.pkl'): return
        for n, q, k in ajoute([nom]): Q.append((n, pose(q, R, t, m), k))
    I = (np.eye(3), np.zeros(3))
    for n in ('maillot', 'culotte', 'cou'): met(n, *I)
    met('jambiere', *B['jambiere_d']); met('jambiere', *B['jambiere'], True); met('patin', *B['footR']); met('patin', *B['footL'], True); 
    for j, m in (('jambiere_d', False), ('jambiere', True)): R, t = B[j]; met('mollet', R @ (np.diag([-1., 1, 1]) @ MOLLET[0] @ np.diag([-1., 1, 1]) if m else MOLLET[0]), t + R @ MOLLET[1], m)
    met('masque', *B['head']); met('bouclier', *B['bouclier']); met('mitaine', TILT, B['palmL'][1] - TILT @ MAIN)
    from crosse import BINDS; c, k = matiere('crosse'); w = c['w']; V = sum(w[:, b:b + 1] * ((c['v'] - t) @ r @ B[o][0].T + B[o][1]) for b, (o, (r, t)) in enumerate(zip(('Manche', 'Palette'), BINDS)))
    Q.append(('crosse', dict(c, v=V), k)); return Q
if __name__ == '__main__':
    sortie, vue = sys.argv[1:3]; gros = [float(v) for v in vue.split(',')] if ',' in vue else None; z, a = (None, gros[0]) if gros else VUES[vue]; s = reset(); studio(s, False); w = s.world.node_tree.nodes['Background'].inputs; w[0].default_value = (.62, .63, .65, 1); w[1].default_value = .7
    H = 1000; R = tourne(a); c = A_(0, .775, 0); c = R.T @ c if vue == 'face' else c
    for n, q, m in scene(sys.argv[3:]): 
        o = mesh(n, q['v'], q['t'], m, q['uv'], T=(R, -A_(0, .72, 0)))
        if q.get('n') is not None: o.data.normals_split_custom_set_from_vertices(u2b(q['n'] @ R.T).tolist())      # les normales du jeu, sans facettes aux raccords d'image
    W = int(H * ((z[2] - z[0]) / (z[3] - z[1]) if z else .8)); shot(s, sortie + '.f.png', (gros[1], gros[2] - .72 + .15, 5.) if gros else (0, .10, 5.), (gros[1], gros[2] - .72, 0) if gros else (0, 0, 0), np.degrees(2 * np.arctan((gros[3] / 2 if gros else .82 * max(1, W / H)) / 5)), (W, H), 28); i = Image.open(sortie + '.f.png').convert('RGB')
    if z: P = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../joueur/planches/gardien.png')).convert('RGB').crop(z).resize((W, H), Image.LANCZOS); w = Image.new('RGB', (2 * W + 10, H)); w.paste(P, (0, 0)); w.paste(i, (W + 10, 0)); i = w
    i.save(sortie)
