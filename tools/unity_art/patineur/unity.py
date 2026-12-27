"""Joueur -> essai Unity : Resources/Models/joueur.bytes (une seule peau « corps » et la crosse) et Resources/Art/joueur[-gaucher|-relief].png.
À lancer après tenue.py [+ dessin], crosse.py, tete.py, faire.py. Les articulations (`joints`) du fichier, lues aussi par le gardien, sont gardées."""
import json, struct, pickle
from commun import *
from PIL import Image
S = f'{ICI}/../../../unity/Assets/Resources'; T = 2048
sys.argv = sys.argv[:1]; _s = importlib.util.spec_from_file_location('ecrit_', f'{ICI}/../portier/unity.py')
src = open(f'{ICI}/../portier/unity.py').read(); G = dict(__name__='commun_', T=T, S=S); exec('import json, struct, pickle\nfrom commun import *\n' + ''.join(src[src.index(a):src.index(b)] for a, b in (('def serre', 'M = {a:'), ('def ombre', 'def images'))), G)       # serre, joint_, ombre, ecris, attache : ceux du gardien
serre, joint_, ombre, ecris, attache = (G[k] for k in ('serre', 'joint_', 'ombre', 'ecris', 'attache'))
PLACES = dict(maillot=(0, 0, 1100, 1100), casque=(1100, 0, 560, 560), visage=(1660, 0, 388, 388), cou=(1660, 388, 172, 172), sangle=(1832, 388, 60, 60), grille=(1892, 388, 60, 60), patin=(1100, 560, 560, 560), crosse=(1660, 560, 388, 900), gantL=(0, 1100, 474, 474), gantR=(0, 1574, 474, 474), culotte=(474, 1120, 626, 626), bas=(1100, 1120, 440, 440), porte=(1100, 1560, 260, 260))
lit_ = lambda n: pickle.load(open(f'{OUT}/sculptes/{n}.pkl', 'rb')); P = {n: lit_(n) for n in PLACES if os.path.exists(f'{OUT}/sculptes/{n}.pkl')}; tete = pickle.load(open(f'{OUT}/tete.pkl', 'rb'))
im = lambda f: np.asarray(Image.open(f'{OUT}/{f}').convert('RGBA'), float) / 255
uni = lambda c, g: (np.zeros((8, 8, 3)) + c, np.zeros((8, 8)) + g, np.zeros((8, 8, 3)) + A_(.5, .5, 1))
P['visage'] = (tete['visage'], (im('t-visage.png')[..., :3], im('t-visage.png')[..., 3], im('r-visage.png')[..., :3])); P['grille'] = (tete['grille'], uni(hexa('6f7379'), .82)); P['sangle'] = (tete['sangle'], uni(hexa('0c0c0d'), .14))
def place(q, nom): x, y, w, h = PLACES[nom]; u = np.clip(q['uv'], 0, 1); return np.column_stack([(x + np.clip(u[:, 0] * w, 1, w - 1)) / T, 1 - (y + np.clip((1 - u[:, 1]) * h, 1, h - 1)) / T])
def range_(images, nom, relief=None):
    C, Gl, Z = np.full((T, T, 3), .1), np.full((T, T), .3), np.zeros((T, T, 3)) + A_(.5, .5, 1); f = lambda k, w, h: np.asarray(Image.fromarray(k.astype(np.float32)).resize((w, h), Image.LANCZOS if k.shape != (h, w) else 0))
    for n, (x, y, w, h) in PLACES.items():
        c, g, z = images[n]; C[y:y + h, x:x + w] = np.stack([f(c[..., i], w, h) for i in range(3)], -1); Gl[y:y + h, x:x + w] = f(g, w, h); q = np.stack([f(z[..., i], w, h) for i in range(3)], -1) * 2 - 1; Z[y:y + h, x:x + w] = q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9) * .5 + .5
    for f_, k in ((nom, np.dstack([C, Gl])),) + (((relief, Z),) if relief else ()): Image.fromarray((np.clip(k, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{S}/Art/{f_}.png', optimize=True); print(f_, os.path.getsize(f'{S}/Art/{f_}.png') // 1024, 'Ko')
def os_(q, n): w = np.zeros((len(q['v']), 15)); w[:, OS.index(n)] = 1; return dict(q, w=w)
def pose(q, b, m=False): R, t = B[b]; s = A_(-1, 1, 1) if m else 1; return dict(q, v=(q['v'] * s) @ R.T + t, n=(q['n'] * s) @ R.T, t=q['t'][:, ::-1] if m else q['t'])
if __name__ == '__main__':
    te, ga, ja = ici('tenue'), ici('gants'), ici('jambes'); Q = {n: serre(dict({k: v for k, v in P[n][0].items() if k in 'v uv t n w'.split()}, uv=place(P[n][0], n))) for n in PLACES}
    L = [Q['maillot'], dict(Q['culotte'], w=te.culotte_poids(Q['culotte']['v'])), dict(Q['cou'], w=te.cou_poids(Q['cou']['v']))] + [dict(Q['gant' + c], w=ga.poids(Q['gant' + c]['v'], c)) for c in 'LR']
    q, w = ja.bas_gauche(Q['bas']); L += [dict(Q['bas'], w=ja.bas_poids(Q['bas']['v'])), dict(q, w=w)]; L += [os_(pose(Q[n], 'head'), 'head') for n in ('casque', 'visage', 'grille', 'sangle')] + [os_(pose(Q[n], 'foot' + c, c == 'L'), 'foot' + c) for n in ('patin', 'porte') for c in 'RL']
    corps = joint_(*[{k: x[k] for k in ('v', 'uv', 't', 'n', 'w')} for x in L]); cr = {k: Q['crosse'][k] for k in ('v', 'uv', 't', 'n')}; O = {**ombre(('corps',), dict(corps=corps)), **ombre(('crosse',), dict(crosse=cr))}
    n = np.cumsum([0] + [len(x['v']) for x in L])
    for i in (2, 8): O['corps'][n[i]:n[i + 1]] = .5 + .5 * O['corps'][n[i]:n[i + 1]]                       # la peau diffuse la lumière : moins sombre au fond du casque
    f = f'{S}/Models/joueur.bytes'; d = open(f, 'rb').read(); J = json.loads(d[4:4 + struct.unpack('<i', d[:4])[0]])['joints']; ecris('joueur', dict(corps=corps, crosse=cr), O, sum((attache(*B[n]) for n in OS), []))
    d = open(f, 'rb').read(); k = struct.unpack('<i', d[:4])[0]; h = json.loads(d[4:4 + k]); h['joints'] = J; j = json.dumps(h, separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 4); open(f, 'wb').write(struct.pack('<i', len(j)) + j + d[4 + k:]); print('triangles', len(corps['t']) + len(cr['t']))
    I = {n: P[n][1] for n in PLACES}; range_(I, 'joueur', 'joueur-relief')
    g = f'{OUT}/sculptes/maillot-gaucher.pkl'
    if os.path.exists(g): assert np.allclose(pickle.load(open(g, 'rb'))[0]['uv'], P['maillot'][0]['uv']), 'relancer tenue.py dessin et tenue.py dessin gaucher'; range_(dict(I, maillot=pickle.load(open(g, 'rb'))[1]), 'joueur-gaucher')
