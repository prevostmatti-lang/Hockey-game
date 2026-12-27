"""Un gant seul et le manche, en studio, sous quatre angles, sous la planche casque-gants. python3 voir_gant.py <L|R> <image>"""
from commun import *
from voir import matiere, mat
from PIL import Image
n, sortie = sys.argv[1:3]; G = float(os.environ.get('GROS', 1)); ga = ici('gants'); M, o = ga.repere(n); s = reset(); studio(s, False); q, k = matiere('gant' + n)
w = s.world.node_tree.nodes['Background'].inputs; w[0].default_value = (.62, .63, .65, 1); w[1].default_value = .9
P = (q['v'] - o) @ M; N = q['n'] @ M; T = q['t'] if np.linalg.det(M) > 0 else q['t'][:, ::-1]
VUES = [(A_(0, 1, 0), A_(-.55, 0, .8)), (A_(.35, -.55, -.75), A_(-1, 0, .1)), (A_(.75, -.65, .1), A_(-.3, 0, 1)), (A_(-.2, .5, -.85), A_(-.6, .3, .7))]        # d'où on regarde, ce qui est en haut
for i, (d, h) in enumerate(VUES):
    d = d / np.linalg.norm(d); h = h - d * (h @ d); h /= np.linalg.norm(h); R = np.stack([np.cross(h, d), h, d], 0); dx = A_((i - 1.5) * .27, 0, 0); cc = A_(.0, 0, .03)
    a = mesh('g', (P - cc) @ R.T + dx, T, k, q['uv']); a.data.normals_split_custom_set_from_vertices(u2b(N @ R.T).tolist())
    m = [(x, y, z) for x in (-.13, .19) for y in (-.0085, .0085) for z in (-.0135, .0135)]; F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]; mesh('m', (np.array(m) - cc) @ R.T + dx, F, mat('Manche', (.02, .02, .022), .4))
shot(s, sortie, (0, 0, 5), (0, 0, 0), 2 * np.degrees(np.arctan(.55 / 5)), (int(2000 * G), int(620 * G)), 32)
i = Image.open(sortie).convert('RGB'); r = Image.open(f'{ICI}/../joueur/planches/casque-gants.png').convert('RGB').crop((300, 500, 1620, 1060)); r = r.resize((i.width, int(r.height * i.width / r.width)), Image.LANCZOS); W = Image.new('RGB', (i.width, i.height + r.height)); W.paste(r, (0, 0)); W.paste(i, (0, r.height)); W.save(sortie)
