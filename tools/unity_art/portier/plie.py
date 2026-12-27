"""Les habits pliés comme au papillon, avec les poids du jeu : python3 plie.py <sortie> <angle,x,y,largeur>"""
from voir import *
from posture import B, OS, lit as os_
from tenue import culotte_poids, cou_poids
A = os_('os-papillon'); s = reset(); studio(s, False); w = s.world.node_tree.nodes['Background'].inputs; w[0].default_value = (.62, .63, .65, 1); w[1].default_value = .7; a, x, y, l = [float(v) for v in sys.argv[2].split(',')]; R = tourne(a)
for n in ('maillot', 'culotte', 'cou'):
    q, m = matiere(n); W = q['w'] if 'w' in q else dict(culotte=culotte_poids, cou=cou_poids)[n](q['v']); W = np.where(W >= np.sort(W, 1)[:, -4:-3], W, 0); W /= W.sum(1, keepdims=True)
    v = sum(W[:, k:k + 1] * ((q['v'] - B[o][1]) @ B[o][0] @ A[o][0].T + A[o][1]) for k, o in enumerate(OS)); mesh(n, v, q['t'], m, q['uv'], T=(R, -A_(0, .72, 0)))
shot(s, sys.argv[1], (x, y - .72 + .15, 5.), (x, y - .72, 0), np.degrees(2 * np.arctan(l / 2 / 5)), (800, 1000), 24)
