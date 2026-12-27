"""Studio : python3 voir.py <pièces séparées par des virgules> <image> [angle…] — chaque angle (degrés autour de la verticale) donne une vue."""
import sys, pickle
from outils import *
from PIL import Image
def image(nom, C, G, Z):  # écrite d'un coup : plusieurs rendus tournent en même temps
    for p, a in (('t', np.dstack([C, G])), ('r', Z)): f = f'{OUT}/{p}-{nom}.png'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{f}.{os.getpid()}.png'); os.replace(f'{f}.{os.getpid()}.png', f)
def matiere(nom, cache={}):
    if nom not in cache:
        q, im = pickle.load(open(f'{OUT}/sculptes/{nom}.pkl', 'rb')); image(nom, *im); cache[nom] = q
    return cache[nom], mat(nom, tex=f'{OUT}/t-{nom}.png', normal=f'{OUT}/r-{nom}.png', rough_a=True)
def acier(): return mat('Acier', (.72, .74, .77), .24, 1)
def visage():
    """Visage MakeHuman (libre) déjà peint, sans ce qui passerait à travers le masque ; teint ramené à une peau claire naturelle."""
    a = os.path.dirname(OUT) + '/gardien2'; q = dict(pickle.load(open(f'{a}/pieces.pkl', 'rb'))['visage']); V = q['v']; bon = (abs(V[:, 0]) < .068) & (V[:, 1] > -.012); q['t'] = q['t'][bon[q['t']].all(1)]
    im = np.asarray(Image.open(f'{a}/planche.png').convert('RGBA')) / 255.; x0, x1, y0, y1 = q['uv'][:, 0].min(), q['uv'][:, 0].max(), q['uv'][:, 1].min(), q['uv'][:, 1].max(); H, W = im.shape[:2]; c = im[int((1 - y1) * H):int((1 - y0) * H), int(x0 * W):int(x1 * W)].copy(); g = c[..., :3] @ [.3, .59, .11]
    c[..., :3] = np.clip((c[..., :3] * .74 + g[..., None] * .26) * [1.05, 1.09, 1.12], 0, 1); q['uv'] = (q['uv'] - [x0, y0]) / [x1 - x0, y1 - y0]; Image.fromarray((c * 255).astype(np.uint8)).save(f'{OUT}/t-visage.png'); r = Image.open(f'{a}/relief.png').convert('RGB'); r.crop((int(x0 * r.width), int((1 - y1) * r.height), int(x1 * r.width), int((1 - y0) * r.height))).save(f'{OUT}/r-visage.png')
    return q, mat('visage', tex=f'{OUT}/t-visage.png', normal=f'{OUT}/r-visage.png', rough_a=True)
def ajoute(noms):
    Q = [(n, *matiere(n)) for n in noms]
    if 'masque' in noms:  # la grille et le visage vont avec
        q = pickle.load(open(f'{OUT}/grille.pkl', 'rb')); Q.append(('grille', q, acier())); Q.append(('visage', *visage()))
    if 'mitaine' in noms: Q.append(('filet', pickle.load(open(f'{OUT}/filet.pkl', 'rb')), mat('Lacet', (.012, .012, .014), .7)))
    return Q
def tourne(a, x=0, z=0):
    a, x, z = np.radians([a, x, z]); return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]) @ np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]]) @ np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
if __name__ == '__main__':
    noms, sortie, angles = sys.argv[1].split(','), sys.argv[2], [float(a) for a in sys.argv[3:]] or [0, 90, 180]
    s = reset(); studio(s, False); Q = ajoute(noms); V = np.concatenate([q['v'] for _, q, _ in Q]); c = (V.max(0) + V.min(0)) / 2; t = (V.max(0) - V.min(0)); L = max(np.hypot(t[0], t[2]), .1) * 1.12
    for i, a in enumerate(angles):
        for n, q, m in Q: mesh(n, q['v'] - c, q['t'], m, q['uv'], T=(tourne(a), np.array([-(i - (len(angles) - 1) / 2) * L, 0, 0])))
    W, H = L * len(angles), t[1] * 1.12 + .02; d = 3.2; e = 900 / H if W / H < 1.9 else 1700 / W
    shot(s, sortie, (0, .35, d), (0, 0, 0), np.degrees(2 * np.arctan(max(W, H) / 2 / d)), (int(W * e), int(H * e)), 20)
