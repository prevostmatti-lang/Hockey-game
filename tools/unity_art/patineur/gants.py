"""Ce que les gants (gant3d.py) partagent avec le maillot et l'export : repère de la main, axe de la manchette, poids, couleurs.
Repère de la main : u vers la palette (côté index), y le dos, z le poignet ; le manche passe à l'origine."""
from commun import *
ROYAL, TISSU, CUIR, PAUME, RENFORT, FIL = map(hexa, ('1743a8', '141518', '17181b', 'b3aa9a', '5d5f64', '9a9ca3'))
from PIL import Image
PLANCHE = np.asarray(Image.open(f'{ICI}/../joueur/planches/casque-gants.png').convert('RGB')) / 255.
def photo(x, y): return np.stack([nd.map_coordinates(PLANCHE[..., k], [y, x], order=1, mode='nearest') for k in range(3)], -1)      # vraie matière, relevée sur la planche
def repere(n): R, t = B['palm' + n]; s = 1 if n == 'R' else -1; return np.stack([R[:, 0] * s, R[:, 1], R[:, 2]], 1), t
POIGNET = A_(-.018, .018, .054)
def axe_m(n): M, o = repere(n); a = (P0['fore' + n] - o) @ M - POIGNET; return a / np.linalg.norm(a)      # la manchette vise le coude, dans l'axe de la manche
def bouche(n): M, o = repere(n); return o + M @ (POIGNET + axe_m(n) * .050)                      # fond de la manchette : la manche du maillot va jusque-là
unit = lambda v: v / np.linalg.norm(v)
def cale(q, a, b, dehors, hw, ht, haut, r, plus=(0., 0.)):
    """Bloc de mousse posé sur le segment a-b, du côté `dehors` : bombé, arêtes rondes. Renvoie la distance et ses coordonnées (long, large)."""
    t = unit(b - a); o = unit(dehors - t * (dehors @ t)); w = np.cross(t, o); L = np.linalg.norm(b - a); c = (a + b) / 2 + t * (plus[1] - plus[0]) / 2 + o * haut; hl = L / 2 + (plus[0] + plus[1]) / 2; x = q - c
    l, e, h = x @ t, x @ w, x @ o; bombe = .0022 * np.clip(1 - (e / hw)**2, 0, 1) * np.clip(1 - (l / hl)**2, 0, 1)
    k = np.stack([abs(l) - (hl - r), abs(e) - (hw - r), abs(h - bombe / 2) - (ht + bombe / 2 - r)], -1); return np.linalg.norm(np.maximum(k, 0), axis=-1) + np.minimum(k.max(-1), 0) - r, l / hl, e / hw, h
def manch(q, n):
    a = axe_m(n); w = q - POIGNET; t = w @ a; e1 = unit(A_(1, 0, 0) - a * a[0]); e2 = np.cross(a, e1); e2 = e2 * np.sign(e2[1]); x, y = w @ e1, w @ e2; f = sm(t, .0, .085); hx, hy = .050 + .013 * f, .041 + .011 * f
    k = ((abs(x) / hx)**2.6 + (abs(y) / hy)**2.6 + 1e-9)**(1 / 2.6); return t, (k - 1) * .046, np.arctan2(x / hx, y / hy)
def poids(V, n): t = manch((V - repere(n)[1]) @ repere(n)[0], n)[0]; w = np.zeros((len(V), 15)); k = OS.index('fore' + n); w[:, k] = sm(t, -.005, .035); w[:, k + 1] = 1 - w[:, k]; return w
