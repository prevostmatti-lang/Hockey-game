"""Fabrique les pièces du joueur et la planche (couleur + brillance, relief). python3 atelier.py [noms…] : ne refait que celles-là."""
import os, sys, time, pickle, numpy as np
from concurrent.futures import ProcessPoolExecutor
from planche import S, culotte_poids, maillot_poids, OUT
def fait(n):
    t = time.time(); f, lo, hi, pas, tris, col, taille, place, *rep = S[n]; from sculpte import sculpte; q, im, plein = sculpte(f, lo, hi, pas, tris, col, taille, repere=rep[0] if rep else np.eye(3))
    if n == 'culotte': q.update(w=culotte_poids(q['v']), os=['pelvis', 'thighL', 'thighR'])
    if n == 'maillot': q.update(w=maillot_poids(q['v']), os=['pelvis', 'chest', 'upL', 'foreL', 'upR', 'foreR'])
    return n, q, im, f'{n}: {len(q["v"])} points, {len(q["t"])} triangles, planche {plein} %, {time.time() - t:.0f} s'
def grille(n=1, cotes=6):
    """n : un point sur n. Grille complète (obligatoire chez les jeunes), d'après photo : grands carreaux, bombée, large jusqu'à la mâchoire ; les tiges verticales s'arrêtent sur le cadre."""
    from forme import Piece
    p = Piece(); HAUT, BAS = .142, -.066; Y = np.linspace(HAUT, BAS, 22 // n + 1); L = np.linspace(-1, 1, 20 // n + 1)
    w = lambda y: np.interp(y, [BAS, -.063, -.054, -.038, -.012, .02, .05, HAUT], [22, 32, 43, 53, 63, 71, 76, 78])  # demi-ouverture du cadre, en degrés
    def P(a, y): r = np.radians(a); return np.array([np.interp(y, [BAS, -.03, .03, .09, HAUT], [.088, .104, .113, .115, .113]) * np.sin(r), y, .036 + np.interp(y, [BAS, -.05, -.025, .01, .05, .10, HAUT], [.104, .121, .133, .141, .144, .143, .139]) * np.cos(r)])
    def tige(pts, r=.0018, ferme=False): p.tube(np.array([P(a, y) for a, y in pts]), r, (.5, .5), cotes, ferme)
    for y in (.110, .077, .044, .011, -.024): tige([(f * w(y), y) for f in L])
    for a in (0, 18, 37, 57):
        t = [(a * (1 - .8 * (HAUT - y)), y) for y in Y]; t = [q for q in t if q[0] <= w(q[1])]
        for s in ((1, -1) if a else (1,)): tige([(s * b, y) for b, y in t])
    tige([(f * w(HAUT), HAUT) for f in L] + [(w(y), y) for y in Y[1:-1]] + [(f * w(BAS), BAS) for f in np.linspace(1, -1, 9)] + [(-w(y), y) for y in Y[::-1][1:-1]], .0027, True)  # cadre
    return p.fini()
if __name__ == '__main__':
    pickle.dump(grille(), open(f'{OUT}/grille.pkl', 'wb'))
    todo = [n for n in S if len(sys.argv) < 2 or n in sys.argv[1:]]; g = f'{OUT}/sculptes.pkl'; R = pickle.load(open(g, 'rb')) if os.path.exists(g) else {}
    with ProcessPoolExecutor(4) as ex:
        for n, q, im, txt in ex.map(fait, todo): R[n] = (q, im); print(txt, flush=True)
    pickle.dump(R, open(g, 'wb'))
