"""Gardien -> essai Unity : Resources/Models/{gardien,tenue}.bytes (pièces dures ; habits et crosse souples) et Resources/Art/{gardien,tenue}[-relief].png.
À lancer après atelier.py, crosse.py, tenue.py [+ dessin], mains.py, tete.py. Le modèle est bleu comme la planche ; dans le jeu, le gardien joue en rouge."""
import json, struct, pickle, sys
from voir import *
from posture import B, OS
from crosse import BINDS
from entier import MOLLET
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../unity/Assets/Resources')
lit_ = lambda n: pickle.load(open(f'{OUT}/sculptes/{n}.pkl', 'rb')); tube = lambda n: pickle.load(open(f'{OUT}/{n}.pkl', 'rb'))
T = 2048; PLACES = dict(gardien=dict(jambiere=(0, 0, 1200), masque=(1200, 0, 848), mitaine=(1200, 848, 848), bouclier=(400, 1200, 800), visage=(0, 1200, 400), mollet=(1200, 1700, 340), noir=(1700, 1900, 64)),
                        tenue=dict(maillot=(0, 0, 1400), culotte=(1400, 0, 648), crosse=(1400, 648, 648), patin=(0, 1400, 648), cou=(648, 1400, 340)))
def rouge(C, sombre=False, vif=1):
    """Autre équipe : le bleu devient rouge ; cuir, peau et noirs ne bougent pas. `sombre` : culotte et bas noirs."""
    if sombre: g = C @ [.3, .59, .11]; k = np.clip((C[..., 2] - C[..., 0]) / np.maximum(C[..., 2], .02) * 2.2 - .3, 0, 1)[..., None]; return C * (1 - k) + g[..., None] * np.array([.72, .74, .82]) * k
    r, b = C[..., 0], C[..., 2]; k = np.clip((b - r) / np.maximum(b, .02) * 2.2 - .45, 0, 1)[..., None]; return C * (1 - k) + b[..., None] * np.array([1.05, .09, .15]) * vif * k
def visage_():
    q, _ = visage(); im = np.asarray(Image.open(f'{OUT}/t-visage.png').convert('RGBA')) / 255.; o = im[378:442, :62].copy(); k = np.arange(64), np.arange(62); im = im.copy()      # iris plus petit et plus clair : des yeux, pas deux trous noirs
    im[378:442, :62] = o[np.clip(((k[0] - 32) / .8 + 32), 0, 63).astype(int)][:, np.clip(((k[1] - 28) / .8 + 28), 0, 61).astype(int)]; y, x = np.mgrid[:64, :62]; e = im[378:442, :62, :3]; r = np.hypot(y - 32, x - 28); e += ((r > 5.5) & (r < 11))[..., None] * np.array([.16, .12, .08]); r = np.asarray(Image.open(f'{OUT}/r-visage.png').convert('RGB')) / 255.; return q, (im[..., :3], im[..., 3], r)
P = {n: lit_(n) for n in ('jambiere', 'masque', 'mitaine', 'bouclier', 'mollet', 'maillot', 'culotte', 'crosse', 'patin', 'cou')}; P['visage'] = visage_(); C1 = np.zeros((8, 8, 3)); P['noir'] = (None, (C1 + .02, C1[..., 0] + .34, C1 + [.5, .5, 1]))
def place(q, atlas, nom):
    x, y, c = PLACES[atlas][nom]; u = np.clip(q['uv'], 0, 1); return np.column_stack([(x + 2 + u[:, 0] * (c - 4)) / T, 1 - (y + 2 + (1 - u[:, 1]) * (c - 4)) / T])
def serre(q):  # sans les points que plus aucun triangle n'utilise
    g = np.unique(q['t']); m = np.full(len(q['v']), -1); m[g] = np.arange(len(g)); return {k: (m[v] if k == 't' else v[g]) for k, v in q.items() if k in 'v uv n t w'.split() and v is not None}
def joint_(*Q):
    n = np.cumsum([0] + [len(q['v']) for q in Q]); return {k: np.concatenate([q[k] + (n[i] if k == 't' else 0) for i, q in enumerate(Q)]) for k in Q[0]}
M = {a: {n: serre(dict(P[n][0], uv=place(P[n][0], a, n))) for n in PLACES[a] if P[n][0]} for a in PLACES}; g, h = M['gardien'], M['tenue']
def normales(q):
    if 'n' in q and q['n'] is not None: return q['n']
    v, t = q['v'], q['t']; f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); N = np.zeros_like(v); [np.add.at(N, t[:, i], f) for i in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
fil_ = tube('filet'); x, y, c = PLACES['gardien']['noir']; fil_ = serre(dict(v=fil_['v'], t=fil_['t'], n=normales(fil_), uv=np.tile([(x + c / 2) / T, 1 - (y + c / 2) / T], (len(fil_['v']), 1)))); gr = tube('grille'); gr = serre(dict(v=gr['v'], t=gr['t'], n=normales(gr), uv=np.zeros((len(gr['v']), 2)) + .5))
mo = g['mollet']; R, t = MOLLET; mo['v'], mo['n'] = mo['v'] @ R.T + t, mo['n'] @ R.T
for q in h.values(): q.pop('w', None)
from tenue import culotte_poids, cou_poids
h['maillot']['w'] = serre(dict(P['maillot'][0]))['w']; h['culotte']['w'] = culotte_poids(h['culotte']['v']); h['cou']['w'] = cou_poids(h['cou']['v']); h['crosse']['w'] = serre(dict(P['crosse'][0]))['w']
DUR = dict(jambiere=joint_(g['jambiere'], mo), bouclier=g['bouclier'], mitaine=joint_(g['mitaine'], fil_), masque=joint_(g['masque'], g['visage']), grille_acier=gr); SOUPLE = dict(habit=joint_(h['maillot'], h['culotte'], h['cou'])); PAT = dict(patin=h['patin']); CRO = dict(crosse=h['crosse'])
def ombre(noms, Q):
    """Part de lumière d'ambiance reçue par chaque sommet des pièces posées ensemble (comme gardien/web.py)."""
    s = reset(); s.world = bpy.data.worlds.new('W'); s.cycles.samples = 48; s.world.light_settings.distance = .16; L = [(n, mesh(n, Q[n]['v'], Q[n]['t'], bpy.data.materials.new(n))) for n in noms]; bpy.context.view_layer.update(); O = {}
    for n, o in L:
        a = o.data.color_attributes.new(name='ombre', type='FLOAT_COLOR', domain='POINT'); o.data.color_attributes.active_color = a
        for q in bpy.data.objects: q.select_set(q is o)
        bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); c = np.empty(len(o.data.vertices) * 4, np.float32); a.data.foreach_get('color', c); x = c.reshape(-1, 4)[:, 0]; t = Q[n]['t']; _, i = np.unique(np.round(Q[n]['v'] * 1e5).astype(int), axis=0, return_inverse=True); i = i.ravel(); x = np.bincount(i, x) / np.bincount(i); ti = i[t]
        for _ in range(2):
            m, k = x.copy(), np.ones(len(x))
            for a_, b_ in ((0, 1), (1, 2), (2, 0)): np.add.at(m, ti[:, a_], x[ti[:, b_]]); np.add.at(k, ti[:, a_], 1)
            x = m / k
        O[n] = np.clip(x[i], 0, 1)
    return O
def ecris(nom, Q, O, binds):
    parts, raw = [], b''
    for n, q in Q.items():
        assert abs(q['v']).max() < 2 and len(q['v']) < 65536 and q['t'].max() < len(q['v']) and np.isfinite(q['v']).all() and np.isfinite(q['n']).all(), n
        parts.append(dict(name=n, nv=len(q['v']), nt=len(q['t']), at=len(raw), skin='w' in q)); raw += np.round(q['v'] * 16000).astype('<i2').tobytes() + np.round(q['n'] * 127).astype('i1').tobytes() + np.round(np.clip(q['uv'], 0, 1) * 65535).astype('<u2').tobytes() + np.round(np.clip(O[n] * 1.2, 0, 1) * 255).astype('u1').tobytes()
        if 'w' in q:
            w = np.pad(q['w'], ((0, 0), (0, max(0, 4 - q['w'].shape[1])))); i = np.argsort(-w, 1)[:, :4]; w = np.take_along_axis(w, i, 1); w = np.round(w / w.sum(1, keepdims=True) * 255).astype(int); w[:, 0] += 255 - w.sum(1); i = i * (w > 0); assert i.max() < len(binds) // 16, n; raw += np.hstack([i, w]).astype('u1').tobytes()
        raw += q['t'].astype('<u2').tobytes()
    j = json.dumps(dict(parts=parts, binds=binds), separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 4); open(f'{S}/Models/{nom}.bytes', 'wb').write(struct.pack('<i', len(j)) + j + raw); print(nom, (len(raw) + len(j)) // 1024, 'Ko', {p['name']: p['nt'] for p in parts})
def attache(R, t): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = t; return [round(float(x), 6) for x in np.linalg.inv(m).T.ravel()]
def images(a):
    C, G, Z = np.full((T, T, 3), .1), np.full((T, T), .3), np.zeros((T, T, 3)); Z[...] = (.5, .5, 1)
    for n, (x, y, c) in PLACES[a].items():
        im, gl, z = P[n][1]; im = rouge(im, n in ('culotte', 'mollet'), 1.2 if a == 'gardien' else 1) if n != 'visage' else im; f = lambda k: np.asarray(Image.fromarray(k.astype(np.float32)).resize((c, c), Image.LANCZOS if k.shape[0] != c else 0)); C[y:y + c, x:x + c] = np.stack([f(im[..., i]) for i in range(3)], -1); G[y:y + c, x:x + c] = f(gl); q = np.stack([f(z[..., i]) for i in range(3)], -1) * 2 - 1; Z[y:y + c, x:x + c] = q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9) * .5 + .5
    for nom, k in ((a, np.dstack([C, G])), (f'{a}-relief', Z)): Image.fromarray((np.clip(k, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{S}/Art/{nom}.png', optimize=True); print(nom, os.path.getsize(f'{S}/Art/{nom}.png') // 1024, 'Ko')
if __name__ == '__main__':
    O = {**ombre(('masque', 'grille_acier'), DUR), **ombre(('habit',), SOUPLE)}
    n = len(g['visage']['v']); O['masque'][-n:] = .5 + .5 * O['masque'][-n:]      # la peau diffuse la lumière : moins sombre au fond du casque
    for n, Q in (('jambiere', DUR), ('bouclier', DUR), ('mitaine', DUR), ('patin', PAT), ('crosse', CRO)): O.update(ombre((n,), Q))
    ecris('gardien', {**DUR, **PAT, **CRO}, O, sum((attache(*b) for b in BINDS), [])); ecris('tenue', SOUPLE, O, sum((attache(*B[n]) for n in OS), [])); print('total', sum(len(q['t']) * (2 if n in ('jambiere', 'patin') else 1) for n, q in {**DUR, **PAT, **CRO, **SOUPLE}.items()), 'triangles')
    images('gardien'); images('tenue')
