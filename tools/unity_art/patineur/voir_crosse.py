"""La crosse seule : en entier, puis palette et pommeau de près. python3 voir_crosse.py <image>"""
from commun import *
from voir import matiere
from PIL import Image
s = reset(); studio(s, False); q, k = matiere('crosse'); w = s.world.node_tree.nodes['Background'].inputs; w[0].default_value = (.62, .63, .65, 1); w[1].default_value = .9
c = ici('crosse'); a = mesh('c', q['v'], q['t'], k, q['uv']); a.data.normals_split_custom_set_from_vertices(u2b(q['n']).tolist()); T = c.TALON; f = c.F; o = sys.argv[1]
for i, (vers, dist, cote) in enumerate(((T * .5 + c.U * .05, 5, 1), (T + c.U * .10 + A_(0, .06, 0), 1.5, 1), (T + c.U * .10 + A_(0, .06, 0), 1.5, -1), (A_(0, -.02, 0), 1.2, 1), (T * .5, 1.5, 1))): shot(s, f'{o}{i}.png', tuple(vers + (f * cote + A_(0, .25, 0)) / np.linalg.norm(f * cote + A_(0, .25, 0)) * dist), tuple(vers), 16, (640, 800), 24)
W = Image.new('RGB', (3200, 800)); [W.paste(Image.open(f'{o}{i}.png').convert('RGB'), (i * 640, 0)) for i in range(5)]; W.resize((2000, 500)).save(o)
