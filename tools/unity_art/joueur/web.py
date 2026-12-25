"""Joueur pour le jeu complet (three.js) : assets/models/player.bin + player-{blue,red,relief}.webp + chiffres.webp.
python3 web.py [pieces|ombre|sortie] : pièces allégées (planche.py), ombres fines (Blender), puis fichier unique à peau (os de src/world.js, loadModel).
Une seule matière pour tout le joueur ; `lo_` : version légère pour les joueurs éloignés ; `no_` : numéro du dos et des manches, posé sur le tissu."""
import os, sys, json, pickle, struct, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import planche, scipy.ndimage as nd
from planche import *; from planche import S as PIECES
from atelier import grille; import voir, atelier
from pose import DEBOUT, pose
from b import *; from sculpte import grad
from scipy.spatial import cKDTree
RACINE = os.path.join(ICI, '../../..'); SORT = f'{RACINE}/assets/models'; K = .92; T = 2048  # K : 1,78 m avec les patins, la taille des joueurs du jeu
# nom : triangles, taille et place dans l'image de 2048
W = dict(maillot=(4200, (1024, 1024), (0, 0)), casque=(1500, (640, 640), (1024, 0)), bas=(800, (384, 512), (1664, 0)), patin=(1250, (640, 640), (1024, 640)), gant=(900, (384, 288), (1664, 512)), manchette=(280, (384, 144), (1664, 800)),
         cou=(520, (256, 256), (1664, 944)), lame=(60, (128, 128), (1920, 944)), culotte=(1200, (704, 704), (0, 1024)), support=(340, (320, 256), (704, 1024)))
VISAGE = (512, 256), (704, 1300); ACIER = (1700, 1240)
planche.BLEU_ = np.array([18, 58, 156]) / 255; planche.tissu = lambda c, S_, k=.75: c * np.clip(1 + 1.5 * k * S_, .5, 1.6)[..., None]  # vu de loin, les plis doivent être plus marqués que sur la planche
def fait(n):
    if n == 'maillot': PIECES[n] = PIECES[n][:5] + ((lambda X, N_, cr: maillot_c(X, N_, cr, None)),) + PIECES[n][6:]
    t, taille, _ = W[n]; q = PIECES[n]; PIECES[n] = q[:4] + (t, q[5], taille) + q[7:]; return atelier.fait(n)
def allege(q, tris):
    """Moins de triangles, sans ouvrir les coutures de l'image : sommets soudés, coordonnées d'image gardées par coin de face."""
    v, inv = np.unique(np.round(q['v'], 6), axis=0, return_inverse=True); inv = inv.ravel(); f = inv[q['t']]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f, co = f[ok], q['uv'][q['t'][ok]]
    reset(); m = bpy.data.meshes.new('a'); m.from_pydata(v.tolist(), [], f.tolist()); l = m.uv_layers.new(name='UV'); assert len(m.polygons) == len(f); l.data.foreach_set('uv', co.reshape(-1).astype(np.float32)); o = bpy.data.objects.new('a', m); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    k = o.modifiers.new('d', 'DECIMATE'); k.ratio = min(1, tris / len(f)); k.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); m = o.data
    P = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3); li = np.zeros(len(m.loops), int); m.loops.foreach_get('vertex_index', li); u = np.zeros(len(li) * 2, np.float32); m.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 2)
    _, first, inv = np.unique(np.column_stack([li, np.round(u * 1e5).astype(int)]), axis=0, return_index=True, return_inverse=True); V, t = P[li[first]], inv.ravel().reshape(-1, 3); near = cKDTree(q['v']).query(V, k=1)[1]
    return {**{c: q[c][near] for c in q if c in ('n', 'w', 'a')}, 'v': V, 'uv': u[first].astype(float), 't': t, **({'os': q['os']} if 'os' in q else {})}
def ombre(R, V):
    """Part de lumière d'ambiance reçue par chaque sommet : (moyenne lissée, maximum brut) sur quatre postures."""
    som = {}
    for k in (None, dict(haut=.07, ecart=.07), dict(speed=6, phase=.4), dict(speed=6, phase=.9)):
        s = reset(); s.world = bpy.data.worlds.new('W'); s.cycles.samples = 32; s.world.light_settings.distance = .4; voir.joueur(tour() if k is None else pose(**k), {n: None for n in [*R, 'visage', 'grille']}, {n: (q, 0) for n, q in R.items()}, R['maillot'], V); bpy.context.view_layer.update()
        for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('grille')]:
            n = o.name.split('.')[0]; a = o.data.color_attributes.new(name='ombre', type='FLOAT_COLOR', domain='POINT'); o.data.color_attributes.active_color = a
            for q in bpy.data.objects: q.select_set(q is o)
            bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); c = np.empty(len(o.data.vertices) * 4, np.float32); a.data.foreach_get('color', c); som.setdefault(n, []).append(c.reshape(-1, 4)[:, 0])
    out = {}
    for n, L in som.items():
        q = R.get(n) or V[n]; a = np.mean(L, 0)
        for _ in range(2):
            m, k = a.copy(), np.ones(len(a))
            for i, j in ((0, 1), (1, 2), (2, 0)): np.add.at(m, q['t'][:, i], a[q['t'][:, j]]); np.add.at(k, q['t'][:, i], 1)
            a = m / k
        out[n] = a, np.max(L, 0)
    return out
OS = ['pelvis', 'chest', 'head', 'upL', 'foreL', 'palmL', 'upR', 'foreR', 'palmR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
def pose_tout(R, V, O):
    """Toutes les pièces dans la posture d'attache, repère du jeu (x vers sa gauche), un seul maillage."""
    B = tour(); L = []
    def met(q, v, n, os_, retourne=False): t = q['t']; L.append(dict(v=v, n=n, uv=q['uv'], a=q['a'], t=t[:, ::-1] if retourne else t, w=os_))
    un = lambda b, k: np.eye(len(OS))[[OS.index(b)] * k]; F = np.array([-1, 1, 1.])
    for n, b in voir.PAIRES.items():
        q = R[n]
        for c in 'LR':
            g = c == 'L'
            if n == 'gant':  # os de la main (gripPalm) : x le long du manche, y vers l'avant-bras, dos de la main vers -z
                s = 1 if g else -1; M = np.array([[0, 0, s], [0, 1, 0], [-1, 0, 0.]]); met(q, q['v'] @ M.T * .97 / K + B['palm' + c][1] * F, q['n'] @ M.T, un('palm' + c, len(q['v'])), not g); continue
            m = F if g else 1; Q, t = B[b + c][:2]; o = 'fore' if n == 'manchette' else b; met(q, ((q['v'] * m) @ Q.T + t) * F, ((q['n'] * m) @ Q.T) * F, un(o + c, len(q['v'])), not g)
    for n in ('casque', 'cou', 'visage', 'grille'): q = R[n] if n in R else V[n]; met(q, (q['v'] + B['head'][1]) * F, q['n'] * F, un('head', len(q['v'])), True)
    for n in ('culotte', 'maillot'):
        q = R[n]; w = np.zeros((len(q['v']), len(OS)))
        for i, o in enumerate(q['os']): w[:, OS.index(o)] += q['w'][:, i]
        if n == 'maillot':  # le bas du maillot, devant, est poussé par les cuisses quand il se plie
            py, z = ry(q['v'][:, 1]), q['v'][:, 2]; k = .5 * sm(py, 425, 520) * sm(z, -.05, .05) * (abs(q['v'][:, 0]) < .30)
            for c, s in (('L', -1), ('R', 1)): e = k * sm(s * q['v'][:, 0], -.05, .05); w[:, OS.index('thigh' + c)] += e * w[:, 0]
            w[:, 0] *= 1 - k * (sm(q['v'][:, 0], -.05, .05) + sm(-q['v'][:, 0], -.05, .05))
        v = q['v'] if n == 'maillot' else q['v'] - q['n'] * (.028 if len(q['t']) > 600 else .045) * (1 - sm(ry(q['v'][:, 1]), 500, 550))[:, None]  # la ceinture reste sous le maillot, même plié
        met(q, v * F, q['n'] * F, w, True)
    k = np.cumsum([0] + [len(p['v']) for p in L]); D = {c: np.concatenate([p[c] for p in L]) for c in ('v', 'n', 'uv', 'a', 'w')}; D['t'] = np.concatenate([p['t'] + d for p, d in zip(L, k)]); D['v'] = D['v'] * K; return D
def numeros():
    """Morceaux de tissu un peu décollés qui portent le numéro : dos et deux manches."""
    L, base = [], 0
    def surface(f, a, b):  # premier point de la surface en allant de a vers b
        t = np.linspace(0, 1, 400)[:, None, None]; X = a + (b - a) * t; d = f(X); i = np.argmax(d < 0, 0); return X[i, np.arange(X.shape[1])]
    for quoi in ('dos', 'L', 'R', 'logo'):  # image : numéro à gauche, logo du club à droite
        nu, nv = (9, 7) if quoi in ('dos', 'logo') else (6, 6); u, v = [g.ravel() for g in np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))]
        if quoi == 'dos': x, y = (u - .5) * 150 / E + .005, (SOL_ - 256 - v * 145) / E; a, b = np.stack([x, y, 0 * x - .35], -1), np.stack([x, y, 0 * x], -1)
        elif quoi == 'logo': x, y = (.5 - u) * 118 / E, (SOL_ - 285 - v * 118) / E; a, b = np.stack([x, y, 0 * x + .35], -1), np.stack([x, y, 0 * x], -1)
        else: s = 1 if quoi == 'R' else -1; z, y = s * (u - .5) * 58 / E - .031, (SOL_ - 258 - v * 56) / E; a, b = np.stack([0 * z + s * .5, y, z], -1), np.stack([0 * z + s * .12, y, z], -1)
        P = surface(plein, a, b); n = grad(plein, P); n /= np.linalg.norm(n, axis=1, keepdims=True); f = np.array([(j * nu + i, j * nu + i + 1, (j + 1) * nu + i, (j + 1) * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1) for j in range(nv - 1) for i in range(nu - 1)]).reshape(-1, 3)
        w = np.zeros((len(P), len(OS))); p = maillot_poids(P)
        for i, o in enumerate(('pelvis', 'chest', 'upL', 'foreL', 'upR', 'foreR')): w[:, OS.index(o)] = p[:, i]
        F = np.array([-1, 1, 1.]); q = (P + n * .004) * F; e = np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]); f = f if (e * (n * F)[f[:, 0]]).sum() > 0 else f[:, ::-1]
        L.append(dict(v=q * K, n=n * F, uv=np.stack([u / 2 + .5 * (quoi == 'logo'), 1 - v], 1), w=w, t=f + base, a=np.ones(len(q)))); base += len(q)
    return {c: np.concatenate([p[c] for p in L]) for c in L[0]}
def rouge(C):
    """Autre équipe : le bleu devient rouge, le marine devient noir ; peau, blanc et gris ne bougent pas."""
    r, v, b = C.transpose(2, 0, 1); k = np.clip((b - r) / np.maximum(b, .02) * 2.2 - .45, 0, 1); mar = np.clip((r / np.maximum(b, .02) - .22) / .08, 0, 1); L = b[..., None]
    R_ = L * np.array([1.38, .10, .20]); N = L * np.array([.50, .50, .54]); n = N * mar[..., None] + R_ * (1 - mar[..., None]); return C * (1 - k[..., None]) + n * k[..., None]
def ecrit(F, extra):
    head, blob = {'bones': OS, 'parts': {}, **extra}, b''
    for pre, D in F.items():
        i = np.argsort(-D['w'], 1)[:, :4]; w = np.take_along_axis(D['w'], i, 1); w = np.round(w / w.sum(1, keepdims=True) * 255).astype(int); w[:, 0] += 255 - w.sum(1); nz = np.c_[np.round(D['n'] / np.linalg.norm(D['n'], axis=1, keepdims=True) * 127), np.zeros(len(i))]
        for k, a in dict(position=D['v'].astype('<f4'), uv=np.stack([D['uv'][:, 0], 1 - D['uv'][:, 1]], 1).astype('<f4'), normal=nz.astype('i1'), skinIndex=i.astype('u1'), skinWeight=w.astype('u1'), color=np.repeat(np.round((.35 + .65 * np.clip(D['a'] * 1.2, 0, 1)) * 255)[:, None], 4, 1).astype('u1'), index=D['t'].astype('<u2')).items():
            blob += b'\0' * (-len(blob) % 4); head['parts'][pre + k] = [len(blob), int(a.size)]; blob += a.tobytes()
        print(pre or 'hi_', len(D['v']), 'sommets', len(D['t']), 'triangles')
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-(len(h) + 4) % 4); open(f'{SORT}/player.bin', 'wb').write(struct.pack('<I', len(h)) + h + blob); print('player.bin', os.path.getsize(f'{SORT}/player.bin') // 1024, 'Ko')
if __name__ == '__main__':
    quoi = sys.argv[1:] or ['pieces', 'ombre', 'sortie']; G = f'{OUT}/web.pkl'
    if quoi[0] == 'pieces':
        noms = quoi[1:] or list(W); D = pickle.load(open(G, 'rb')) if os.path.exists(G) else {}
        with ProcessPoolExecutor(4) as ex:
            for n, q, im, txt in ex.map(fait, noms): D[n] = (q, im); print(txt, flush=True)
        pickle.dump(D, open(G, 'wb'))
    D = pickle.load(open(G, 'rb')); R = {n: dict(D[n][0]) for n in W}; Gd = os.environ.get('GARDIEN', '/tmp/claude-0/s/383232972230/scratchpad/gardien')
    V = {'visage': pickle.load(open(f'{Gd}/pieces.pkl', 'rb'))['visage'], 'grille': grille(3, 3)}
    if 'ombre' in quoi or len(sys.argv) < 2: V['visage'] = allege(V['visage'], 1100); pickle.dump((V['visage'], ombre(R, V)), open(f'{OUT}/web-ombre.pkl', 'wb'))
    if 'sortie' in quoi or len(sys.argv) < 2:
        V['visage'], O = pickle.load(open(f'{OUT}/web-ombre.pkl', 'rb'))
        C, Z, pris = np.full((T, T, 3), .5), np.full((T, T, 3), .5), np.zeros((T, T), bool); G_ = np.full((T, T), .3); Z[..., 2] = 1
        for n, (_, (w, h), (x, y)) in W.items(): assert not pris[y:y + h, x:x + w].any(), n; pris[y:y + h, x:x + w] = True; c, g, z = D[n][1]; z = nd.gaussian_filter(z, (1.6, 1.6, 0)) if n in ('maillot', 'culotte', 'bas') else z; c = c * (.45 if n == 'support' else .7 if n == 'lame' else 1); c = c * (1 - .5 * np.clip((.28 - c.max(-1, keepdims=True)) / .12, 0, 1)) if n in ('casque', 'patin', 'gant') else c; C[y:y + h, x:x + w] = c; G_[y:y + h, x:x + w] = g; Z[y:y + h, x:x + w] = z * [1, -1, 1] + [0, 1, 0]; uv = R[n]['uv']; R[n]['uv'] = np.stack([(x + uv[:, 0] * w) / T, 1 - (y + (1 - uv[:, 1]) * h) / T], 1)  # vert inversé : l'image est lue depuis le haut
        (w, h), (x, y) = VISAGE; assert not pris[y:y + h, x:x + w].any(); im = Image.open(f'{Gd}/planche.png').convert('RGB'); u0, v0, u1, v1 = .616, .200, .998, .450; C[y:y + h, x:x + w] = np.asarray(im.crop((int(u0 * im.width), int((1 - v1) * im.height), int(u1 * im.width), int((1 - v0) * im.height))).resize((w, h), Image.LANCZOS)) / 255.
        uv = V['visage']['uv']; V['visage']['uv'] = np.stack([(x + (uv[:, 0] - u0) / (u1 - u0) * w) / T, 1 - (y + (v1 - uv[:, 1]) / (v1 - v0) * h) / T], 1); a, b = ACIER; C[b - 16:b + 16, a - 16:a + 16] = [.42, .43, .45]; V['grille']['uv'] = np.tile([a / T, 1 - b / T], (len(V['grille']['v']), 1))
        for n, q in {**R, **V}.items():
            q['a'] = O[n][0] if n in O else np.ones(len(q['v']))
            if n in O and n not in ('maillot', 'lame', 'support'): q['t'] = q['t'][(O[n][1][q['t']] > .02).any(1)]  # jamais visible, dans aucune posture
        TL = dict(maillot=1700, casque=420, bas=150, patin=300, gant=230, manchette=80, cou=130, culotte=380, support=90, lame=30, visage=260); lo = lambda Q: {n: allege({**q, 'a': q['a']}, TL[n]) for n, q in Q.items() if n in TL}; hi = pose_tout(R, V, O); bas_ = pose_tout(lo(R), {**lo(V), 'grille': (lambda g: {**g, 'uv': np.tile(V['grille']['uv'][:1], (len(g['v']), 1)), 'a': np.ones(len(g['v']))})(grille(6, 3))}, O)
        J = {k: v for k, v in dict(waist=DEBOUT['waist'], neck=DEBOUT['neck']).items()}
        for c, s in (('L', 1), ('R', -1)): J.update({k + c: DEBOUT[k] * [s, 1, 1] for k in ('sh', 'el', 'ha', 'hip', 'kn', 'an')})
        ecrit({'': hi, 'lo_': bas_, 'no_': numeros()}, dict(joints={k: [round(float(a) * K, 4) for a in v] for k, v in J.items()}))
        for eq, c in (('blue', C), ('red', rouge(C))): Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS).save(f'{SORT}/player-{eq}.webp', quality=88, method=6)
        Image.fromarray((Z * 255 + .5).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(f'{SORT}/player-relief.webp', quality=84, method=6)
        m = np.zeros((T, T, 3)); m[..., 1] = 1 - .8 * np.clip(G_, 0, 1); Image.fromarray((m * 255 + .5).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(f'{SORT}/player-mat.webp', quality=84, method=6)
        cas = Image.new('RGBA', (10 * 64, 128))
        for d in range(10): a, b = [Image.fromarray((np.pad(m, 6) * 255).astype(np.uint8)).resize((64, 128), Image.LANCZOS) for m in numero(str(d))]; i = Image.composite(Image.new('RGB', (64, 128), (235, 235, 238)), Image.new('RGB', (64, 128), (24, 24, 26)), a); i.putalpha(b); cas.paste(i, (d * 64, 0))
        cas.save(f'{SORT}/chiffres.webp', lossless=True); print({f: os.path.getsize(f'{SORT}/{f}') // 1024 for f in ('player-blue.webp', 'player-red.webp', 'player-relief.webp', 'player-mat.webp', 'chiffres.webp')})
