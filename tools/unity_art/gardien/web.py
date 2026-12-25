"""Équipement du gardien pour le jeu complet (three.js) : assets/models/gardien.bin + gardien-{blue,red,relief,mat}.webp.
python3 atelier.py [noms…] puis python3 web.py. Le maillot, la culotte et le cou viennent du joueur (src/goalie.js, wear)."""
import pickle, numpy as np
from PIL import Image
from b import *; from export import ecris
SORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../assets/models')
P = pickle.load(open(f'{OUT}/pieces.pkl', 'rb')); O = {}

def ombre(noms):
    """Part de lumière d'ambiance reçue par chaque sommet des pièces posées ensemble."""
    s = reset(); s.world = bpy.data.worlds.new('W'); s.cycles.samples = 48; s.world.light_settings.distance = .16; L = [(n, mesh(n, P[n]['v'], P[n]['t'], bpy.data.materials.new(n))) for n in noms]; bpy.context.view_layer.update()
    for n, o in L:
        a = o.data.color_attributes.new(name='ombre', type='FLOAT_COLOR', domain='POINT'); o.data.color_attributes.active_color = a
        for q in bpy.data.objects: q.select_set(q is o)
        bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); c = np.empty(len(o.data.vertices) * 4, np.float32); a.data.foreach_get('color', c); x = c.reshape(-1, 4)[:, 0]; t = P[n]['t']
        for _ in range(2):  # lisse le grain du calcul
            m, k = x.copy(), np.ones(len(x))
            for i, j in ((0, 1), (1, 2), (2, 0)): np.add.at(m, t[:, i], x[t[:, j]]); np.add.at(k, t[:, i], 1)
            x = m / k
        O[n] = np.clip(x, 0, 1)

def rouge(C):
    """Autre équipe : le bleu devient rouge ; le cuir, la peau et les noirs ne bougent pas."""
    r, v, b = C.transpose(2, 0, 1); k = np.clip((b - r) / np.maximum(b, .02) * 2.2 - .45, 0, 1)[..., None]; return C * (1 - k) + b[..., None] * np.array([1.05, .09, .15]) * k

for g in (('visage', 'masque', 'grille_acier'), *((n,) for n in P if n not in ('visage', 'masque', 'grille_acier'))): ombre(g)
def attache(R, t): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return [round(float(x), 6) for x in np.linalg.inv(M).T.ravel()]  # colonnes d'abord, comme three.js
ecris('gardien', P, O, f'{SORT}/gardien.bin', binds=[attache(*b) for b in P['crosse']['binds']])
im = np.asarray(Image.open(f'{OUT}/planche.png')) / 255.; C = im[..., :3]
for eq, c in (('blue', C), ('red', rouge(C))): Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{SORT}/gardien-{eq}.webp', quality=84, method=6)
Image.fromarray(((1 - im[..., 3]) * 255).astype(np.uint8)).convert('RGB').resize((512, 512), Image.LANCZOS).save(f'{SORT}/gardien-mat.webp', quality=80, method=6)
Image.open(f'{OUT}/relief.png').resize((1024, 1024), Image.LANCZOS).save(f'{SORT}/gardien-relief.webp', quality=84, method=6)
print({f: os.path.getsize(f'{SORT}/{f}') // 1024 for f in ('gardien.bin', 'gardien-blue.webp', 'gardien-red.webp', 'gardien-relief.webp')}, sum(len(q['t']) * (2 if n == 'jambiere' else 1) for n, q in P.items()), 'triangles')
