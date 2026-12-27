"""Le joueur entier à côté de la planche (retournée : son joueur tire de l'autre côté). python3 entier.py <sortie> <face|profil|dos|trois | angle,x,y,hauteur> [pièces à retirer…]"""
from commun import *
from voir import matiere, mat, tourne, acier
from PIL import Image
VUES = dict(face=((40, 40, 600, 1020), 0), profil=((690, 40, 1340, 1020), 90), dos=((1330, 40, 1850, 1020), 180), trois=(None, 35), haut=(None, 200))
def miroir(q): return dict(q, v=q['v'] * [-1, 1, 1], n=q['n'] * [-1, 1, 1], t=q['t'][:, ::-1])
def pose(q, b): R, t = B[b]; return dict(q, v=q['v'] @ R.T + t, n=q['n'] @ R.T)
def scene(sans=()):
    Q = []
    for n, b, m in (('maillot', None, 0), ('culotte', None, 0), ('cou', None, 0), ('gantL', None, 0), ('gantR', None, 0), ('bas', None, 0), ('patin', 'foot', 1), ('porte', 'foot', 1), ('casque', 'head', 0), ('crosse', 'stick', 0)):
        if n in sans or not os.path.exists(f'{OUT}/sculptes/{n}.pkl'): continue
        q, k = matiere(n)
        if n == 'bas': Q += [(n, q, k), (n, ici('jambes').bas_gauche(q)[0], k)]
        elif m: Q += [(n, pose(q, b + 'R'), k), (n, pose(miroir(q), b + 'L'), k)]
        else: Q.append((n, pose(q, b) if b else q, k))
    if 'casque' not in sans and os.path.exists(f'{OUT}/tete.pkl'):
        import pickle; t = pickle.load(open(f'{OUT}/tete.pkl', 'rb'))
        for n, q in t.items(): Q.append((n, pose(q, 'head'), mat('Acier', (.30, .31, .33), .28, 1) if n == 'grille' else mat('Sangle', (.012, .012, .014), .7) if n == 'sangle' else mat(n, tex=f'{OUT}/t-{n}.png', normal=f'{OUT}/r-{n}.png', rough_a=True)))
    return Q
if __name__ == '__main__':
    sortie, vue = sys.argv[1:3]; gros = [float(v) for v in vue.split(',')] if ',' in vue else None; z, a = (None, gros[0]) if gros else VUES[vue]; s = reset(); studio(s, False); w = s.world.node_tree.nodes['Background'].inputs; w[0].default_value = (.62, .63, .65, 1); w[1].default_value = .7
    H = 900; R = tourne(a); W = int(H * ((z[2] - z[0]) / (z[3] - z[1]) if z else 1)); E = 1.72     # la planche fait 980 points pour 1,66 m
    for n, q, m in scene(sys.argv[3:]):
        o = mesh(n, q['v'], q['t'], m, q['uv'], T=(R, -A_(0, .72, 0))); o.data.normals_split_custom_set_from_vertices(u2b(q['n'] @ R.T).tolist())
    h = gros[3] if gros else E; c = A_(gros[1], gros[2] - .72, 0) if gros else (A_({'face': .03, 'profil': .16, 'dos': 0}.get(vue, 0), .05, 0)); shot(s, sortie + '.f.png', c + A_(0, .14, 12), c, np.degrees(2 * np.arctan(h * max(1, W / H) / 2 / 12)), (W, H), 24); i = Image.open(sortie + '.f.png').convert('RGB'); os.remove(sortie + '.f.png')
    if z: P = Image.open(f'{ICI}/../joueur/planches/position.png').convert('RGB').crop(z).resize((W, H), Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT); w = Image.new('RGB', (2 * W + 8, H)); w.paste(P, (0, 0)); w.paste(i, (W + 8, 0)); i = w
    i.save(sortie)
