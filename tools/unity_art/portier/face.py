"""Une pièce à côté de la planche : python3 face.py <pièce> <sortie> <x0,y0,x1,y1 dans la planche> <angle> <penché> <roulis>"""
import sys
from voir import *
n, sortie, z = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')]; a, pen, roul = map(float, sys.argv[4:7])
P = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../joueur/planches/gardien.png')).convert('RGB').crop(z); H = 1000; P = P.resize((int(P.width * H / P.height), H), Image.LANCZOS)
s = reset(); studio(s, False); s.world.node_tree.nodes['Background'].inputs[0].default_value = (.62, .63, .65, 1); s.world.node_tree.nodes['Background'].inputs[1].default_value = .7; Q = ajoute([n]); V = np.concatenate([q['v'] for _, q, _ in Q]) @ tourne(a, pen, roul).T; c = (V.max(0) + V.min(0)) / 2; t = V.max(0) - V.min(0)
for m, q, k in Q: mesh(m, q['v'], q['t'], k, q['uv'], T=(tourne(a, pen, roul), -c))
W = int(H * max(.5, t[0] / t[1])); shot(s, sortie + '.f.png', (0, .1, 3), (0, 0, 0), np.degrees(2 * np.arctan(max(t[1], t[0] / max(.5, t[0] / t[1]) if t[0] > t[1] else t[1]) * .54 * max(1, W / H) / 3)), (W, H), 32)
i = Image.open(sortie + '.f.png').convert('RGB'); w = Image.new('RGB', (P.width + W + 10, H)); w.paste(P, (0, 0)); w.paste(i, (P.width + 10, 0)); w.save(sortie)
