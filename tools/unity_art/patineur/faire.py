"""Sculpte les pièces du joueur : python3 faire.py [noms…] -> $SORTIE/sculptes/<nom>.pkl."""
from commun import *
import importlib.util
def ici(m): s = importlib.util.spec_from_file_location('p_' + m, f'{ICI}/{m}.py'); q = importlib.util.module_from_spec(s); sys.modules['p_' + m] = q; s.loader.exec_module(q); return q
def pieces(): P = {}; [P.update(ici(m).PIECE) for m in ('tenue', 'gants', 'tete', 'jambes') if os.path.exists(f'{ICI}/{m}.py')]; return P
if __name__ == '__main__':
    import atelier; atelier.pieces = pieces      # même atelier que le gardien
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        for x in ex.map(atelier.fait, sys.argv[1:] or list(pieces())): print(x, flush=True)
