"""Sculpte les pièces du gardien. python3 atelier.py [noms…] ; résultat dans $SORTIE/sculptes/<nom>.pkl."""
import os, sys, time, pickle, importlib
from outils import *
MODULES = ('jambiere', 'mains', 'tete', 'jambes', 'tenue')
def pieces():
    P = {}
    for m in MODULES:
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + '.py')): P.update(importlib.import_module(m).PIECE)
    return P
def fait(n):
    t = time.time(); f, lo, hi, pas, tris, col, taille, *angle = pieces()[n]; taille = tuple(int(a * float(os.environ.get('NETTETE', 1))) for a in taille); q, im, plein = sculpte(f, lo, hi, pas, tris, col, taille, *angle); os.makedirs(f'{OUT}/sculptes', exist_ok=True); pickle.dump((q, im), open(f'{OUT}/sculptes/{n}.pkl', 'wb'))
    return f'{n}: {len(q["v"])} points, {len(q["t"])} triangles, planche {plein} %, {time.time() - t:.0f} s'
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        for x in ex.map(fait, sys.argv[1:] or list(pieces())): print(x, flush=True)
