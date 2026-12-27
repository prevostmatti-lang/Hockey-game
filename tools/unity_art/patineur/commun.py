"""Joueur : mêmes outils que le gardien (../portier), sa posture (os-joueur.txt) et son dossier de sortie."""
import os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); os.environ['POSTURE'] = '../patineur/os-joueur'
os.environ.setdefault('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/patineur'); sys.path[:0] = [f'{ICI}/../portier']
from outils import *
from posture import B, OS, vers
hexa_ = hexa; MARINE, BLEU, NOIR, BLANC, GRIS = map(hexa, ('1c2b52', '0e2f8a', '17181a', 'e6e6e4', '55585e'))
P0 = {n: B[n][1] for n in B}
import importlib.util
def ici(m):  # un module d'ici, même si le gardien en a un du même nom
    if 'p_' + m in sys.modules: return sys.modules['p_' + m]
    s = importlib.util.spec_from_file_location('p_' + m, f'{ICI}/{m}.py'); q = importlib.util.module_from_spec(s); sys.modules['p_' + m] = q; s.loader.exec_module(q); return q
