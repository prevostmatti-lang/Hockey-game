"""Fabrique la planche (couleur + brillance, relief) et les pièces. python3 atelier.py [noms…] ; SORTIE = dossier."""
import os, sys, time, pickle, numpy as np
from concurrent.futures import ProcessPoolExecutor
import pieces as p
from cuir import normale
OUT = os.environ.get('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien')
MARQUES = {'jambiere': 9, 'bouclier': 4, 'mitaine': 2, 'dos': 2}
def dessine(n):
    x, y, w, h, t = p.PLACE[n]; c, z, g = t.rendu(usure=.2 if n in ('visage', 'oeil') else 1, graine=hash_(n), marques=MARQUES.get(n, 0)); return n, x, y, c, normale(z, t.ppm), g
hash_ = lambda n: sum(map(ord, n))
def tout():
    p.echantillons(); P = {}
    for n in p.PIECES: P[n] = getattr(p, n)()
    return P
if __name__ == '__main__':
    from PIL import Image
    t0 = time.time(); P = tout(); pickle.dump({n: {**q.fini(), **({'binds': q.binds} if hasattr(q, 'binds') else {})} for n, q in P.items()}, open(f'{OUT}/pieces.pkl', 'wb')); print({n: (len(q.fini()['v']), len(q.fini()['t'])) for n, q in P.items()})
    f = f'{OUT}/planche.npz'; A = np.full((p.T, p.T, 3), .5); N = np.zeros_like(A) + [.5, .5, 1]; G = np.full((p.T, p.T), .3)
    if len(sys.argv) > 1 and os.path.exists(f): z = np.load(f); A, N, G = z['A'].astype(float), z['N'].astype(float), z['G'].astype(float)
    todo = [n for n in p.PLACE if len(sys.argv) < 2 or n in sys.argv[1:]]
    with ProcessPoolExecutor(4) as ex:
        for n, x, y, c, nn, g in ex.map(dessine, todo): h, w = g.shape; A[y:y + h, x:x + w] = c; N[y:y + h, x:x + w] = nn; G[y:y + h, x:x + w] = g
    np.savez(f, A=A.astype(np.float16), N=N.astype(np.float16), G=G.astype(np.float16))
    Image.fromarray((np.dstack([A, G]) * 255 + .5).astype(np.uint8), 'RGBA').save(f'{OUT}/planche.png'); Image.fromarray((N * 255 + .5).astype(np.uint8)).save(f'{OUT}/relief.png'); print('planche', round(time.time() - t0), 's')
