"""Tenue du gardien, faite directement dans la posture de base : culotte sculptée, maillot = vrai tissu lâché par-dessus le plastron (simulation Blender).
python3 tenue.py : sculptes/maillot.pkl ; culotte et cou passent par atelier.py."""
from outils import *
from posture import B, OS, vers
from bpy.app import handlers
P0 = {n: B[n][1] for n in B}; T_ = {n: B['thigh' + n][1] for n in 'LR'}; G_ = {n: B['shin' + n][1] for n in 'LR'}
# ---------- plastron et bras rembourrés, sous le maillot ----------
def plastron(X):
    c = vers(X, 'chest'); q = c - A_(0, .270, .004); r = A_(.196, .268, .146); k = ((np.abs(q / r)**2.7).sum(-1) + 1e-9)**(1 / 2.7); d = (k - 1) * .155
    d = smin(d, bloc(c, (0, .425, -.035), (.190, .056, .084), .054), .05)
    for n in 'LR':
        s, e, h = P0['up' + n], P0['fore' + n], P0['palm' + n]; d = smin(d, ell(X, s, (.066, .066, .078)), .04); d = smin(d, cap(X, s, e, .064, .060), .03); d = smin(d, cap(X, e, e + (h - e) * .85, .060, .050), .02)
    return d
def hanches(X): p = vers(X, 'pelvis'); return ell(p, (0, -.030, -.012), (.205, .165, .165))
# ---------- culotte ----------
LC, AMPLE = .300, 1.; MARINE = hexa('1a2c5e')
def jambe(X, n):
    a, b = T_[n], G_[n]; u = (b - a) / np.linalg.norm(b - a); f = A_(0, 0, 1); f = f - u * (f @ u); f /= np.linalg.norm(f); s = np.cross(u, f) * (1 if n == 'R' else -1); q = X - a; return q @ s * (-1 if (s[0] * (1 if n == 'R' else -1)) < 0 else 1), q @ u, q @ f   # vers l'extérieur, le long, devant
def culotte_f(X, fin):
    p = vers(X, 'pelvis'); d = smax(ell(p, (0, -.045, -.020), (.198, .170, .172)), p[..., 1] - .085, .02); k = .010 if fin else .018
    for n in 'LR':
        e, l, f = jambe(X, n); re, rf = np.interp(l, [-.05, .08, .20, .30], [.112, .122, .119, .110]), np.interp(l, [-.05, .08, .20, .28], [.122, .128, .117, .104]); q = ((np.abs((e - .012) / re / AMPLE)**2.5 + np.abs((f + .012) / rf / AMPLE)**2.5) + 1e-9)**(1 / 2.5); c = smax((q - 1) * .112, np.maximum(l - LC, -.10 - l), .018); d = smin(d, c, .022)
        if fin:
            m = (l > .02) & (l < LC + .02); w = np.where(l > 0, 1, 0)
            for v in (.052, -.062): d = d + w * .0034 * bosse(f - v - .06 * (l - .1), .0030) * (e > .02)                                            # panneaux de protection cousus
            for v in (.095, .185): d = d + w * .0030 * bosse(l - v - .10 * f, .0030) * (f > .0) * (e > -.06)
            d = d + w * .0030 * bosse(l - LC + .022, .0022)
            pl = .55 * np.sin(l * 95 + e * 34 + 2.2 * bruit3(X, .06, 90)) + .45 * np.sin(l * 61 - e * 48 + 2 * bruit3(X, .08, 91)); d = d - .0022 * pl * (sm(-e, -.02, .06) + .45 * sm(-f, .02, .08)) * sm(l, -.03, .04)   # plis à l'aine et derrière
    if fin:
        x = p[..., 0]; d = d + .0034 * bosse(x, .0026) * (p[..., 1] < .06) + .0008 * bruit3(X * [1, .55, 1], .040, 92) * sm(-p[..., 1], -.02, .06) + .0012 * bruit3(X, .018, 93) + trame(X, .0018, .00005) - .0030
    return d
def culotte_c(X, n, cr):  # nylon marine, un peu brillant
    p = vers(X, 'pelvis'); c = np.array(np.broadcast_to(MARINE, X.shape[:-1] + (3,)), float); c = peins(c, (aa(.017 - abs(p[..., 0]), .001) * aa(p[..., 1] + .15) * (p[..., 2] > 0), NOIR * 1.2)); g = np.full(X.shape[:-1], .20)
    for m in 'LR': e, l, f = jambe(X, m); q, _ = contour(f, l, [(.030, .012), (.050, .012), (.006, .235)]); c = peins(c, (aa(-q) * (e > .06), BLANC))
    return c * (1 + .07 * bruit3(X, .03, 94))[..., None] * (1 - .10 * np.clip(cr / .004, 0, 1))[..., None], g
def culotte_poids(V):
    w = np.zeros((len(V), 15)); lr = sm(V[:, 0], -.035, .035)
    for n, k in (('L', 9), ('R', 12)): e, l, f = jambe(V, n); w[:, k] = sm(l, -.03, .13) * (lr if n == 'R' else 1 - lr)
    w[:, 0] = 1 - w.sum(1); return w
# ---------- cou, bavette ----------
NEZ = P0['head']
def cou_f(X, fin):
    q = X - NEZ; c = vers(X, 'chest'); d = cap(q, (0, .055, -.005), (0, -.110, -.062), .056, .068); d = smin(d, ell(c, (0, .480, .012), (.098, .058, .076)), .035)
    return d + (0.0005 * np.sin(q[..., 1] * 2 * np.pi / .012 + 1.5 * bruit3(X, .06, 95)) * aa(GARDE - c[..., 1], .002) if fin else 0) - .0015 * aa(GARDE - c[..., 1], .002)
GARDE, PEAU = .545, A_(.80, .60, .50)                                                        # protège-cou bas, juste au-dessus du col ; au-dessus, la peau
def cou_c(X, n, cr): k = aa(GARDE - vers(X, 'chest')[..., 1], .002); g = (1 + .04 * bruit3(X, .02, 96))[..., None]; return peins(PEAU * g, (k, NOIR * 1.35 * g)), .34 - .20 * k
def cou_poids(V): w = np.zeros((len(V), 15)); w[:, 2] = sm((V - NEZ)[:, 1], -.10, .02); w[:, 1] = 1 - w[:, 2]; return w
PIECE = dict(culotte=(culotte_f, (-.36, .36, -.44), (.36, .92, .20), .0070, 5200, culotte_c, (900, 900)), cou=(cou_f, (-.15, 1.02, -.12), (.15, 1.34, .28), .0060, 900, cou_c, (260, 260)))
# ---------- maillot ----------
def bras(X, n):
    """Longueur le long de la manche depuis l'épaule, et distance à l'axe."""
    s, e, h = P0['up' + n], P0['fore' + n], P0['palm' + n]; a, b = e - s, h - e; la, lb = np.linalg.norm(a), np.linalg.norm(b); t1 = (X - s) @ a / la; t2 = (X - e) @ b / lb; d1 = np.linalg.norm(X - s - np.clip(t1, -.05, la)[..., None] * a / la, axis=-1); d2 = np.linalg.norm(X - e - np.clip(t2, 0, lb + .05)[..., None] * b / lb, axis=-1); return np.where(d1 < d2, np.minimum(t1, la), la + np.maximum(t2, 0)), np.minimum(d1, d2), la, lb
def patron(X):
    """Forme cousue du maillot de gardien : ample, manches larges, bas droit sur la culotte."""
    c = vers(X, 'chest'); d = plastron(X) - .024; p = vers(X, 'pelvis'); k = ((np.abs(p[..., 0] / .236))**2.4 + (np.abs((p[..., 2] - .004) / .206))**2.4 + 1e-9)**(1 / 2.4); d = smin(d, smax((k - 1) * .21, np.maximum(p[..., 1] - .06, -.26 - p[..., 1]), .03), .08)
    for n in 'LR': s, e, h = P0['up' + n], P0['fore' + n], P0['palm' + n]; d = smin(d, cap(X, s, e, .090, .088), .04); d = smin(d, cap(X, e, e + (h - e) * 1.25, .088, .084), .03)
    return d
def rcol(c): return np.hypot(c[:, 0] / 1.12, c[:, 2] - COL[2]) - .034 * np.clip(1 - abs(c[:, 0]) / .070, 0, 1) * (c[:, 2] > COL[2])     # ouverture du col, en V devant
BASM, COL, MANCHE, PRES, la_, lb_ = -.150, A_(0, .520, .006), .74, .16, .268, .25
def coupe(V):
    V = V.copy(); c, p = vers(V, 'chest'), vers(V, 'pelvis'); col = (c[:, 1] > .40) & (rcol(c) < .115); r = np.hypot(c[:, 0] / 1.12, c[:, 2] - COL[2])
    k = (.088 + r - rcol(c)) / np.maximum(r, 1e-6); c2 = np.column_stack([c[:, 0] * k, c[:, 1], COL[2] + (c[:, 2] - COL[2]) * k]) @ B['chest'][0].T + B['chest'][1]; fait_ = col.copy(); V[col] = c2[col]
    for n in 'LR':
        l, d, la, lb = bras(V, n); e, h = P0['fore' + n], P0['palm' + n]; m = ~fait_ & (d < PRES) & (l > la + .6 * lb); u = (h - e) / lb; V[m] += np.outer(la + MANCHE * lb - (V[m] - e) @ u - la, u); fait_ |= m
    m = ~fait_; p[:, 1] = BASM; V[m] = (p @ B['pelvis'][0].T + B['pelvis'][1])[m]; return V
def tissu():
    import bmesh
    from scipy.spatial import cKDTree
    def grille_(f, lo, hi, pas):
        ax = [np.arange(lo[i], hi[i] + pas, pas) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = parts(f, g.reshape(-1, 3)).reshape(g.shape[:3]); v, t, _, _ = marching_cubes(D, 0, spacing=(pas,) * 3); v = v + lo; a = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); return v, t if (a[::50] * grad(f, v[t[::50]].mean(1))).sum() > 0 else t[:, ::-1]
    reset(); bpy.context.scene.render.fps = 24
    v, t = grille_(patron, A_(-.62, .45, -.50), A_(.62, 1.36, .42), .0115); c, p = vers(v, 'chest'), vers(v, 'pelvis')
    ok = (p[:, 1] > BASM) & ~((rcol(c) < .088) & (c[:, 1] > .44))
    for n in 'LR': l, d, la, lb = bras(v, n); ok &= ~((l > la + MANCHE * lb) & (d < PRES))
    t = t[ok[t].all(1)]
    ar = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); u_, nb = np.unique(ar, axis=0, return_counts=True); bord = np.unique(u_[nb == 1])     # le bord est ramené pile sur la coupe : bas, manches et col bien nets
    v[bord] = coupe(v[bord]); o = mesh('Maillot', v, t); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.delete_loose(); bpy.ops.object.mode_set(mode='OBJECT')
    m = o.modifiers.new('l', 'SMOOTH'); m.iterations = 6; m.factor = .5; bpy.ops.object.modifier_apply(modifier='l'); X0, F = back(o); F = np.array(F); 
    corps = lambda X: np.minimum(np.minimum(plastron(X), culotte_f(X, False)), hanches(X)); vc, tc = grille_(corps, A_(-.60, .34, -.50), A_(.60, 1.34, .40), .016); q = mesh('Corps', vc, tc); k = q.modifiers.new('c', 'COLLISION'); q.collision.thickness_outer = .006; q.collision.cloth_friction = 18; q.collision.damping = .8
    c = vers(X0, 'chest'); g = o.vertex_groups.new(name='tenu'); w = np.exp(-np.clip(rcol(c) - .088, 0, 1) / .010) * (c[:, 1] > .40)
    for i in np.flatnonzero(w > .02): g.add([int(i)], float(w[i]), 'REPLACE')
    m = o.modifiers.new('tissu', 'CLOTH'); s = m.settings; s.quality = 7; s.mass = .22; s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness = 4; s.bending_stiffness = 2.2; s.tension_damping = s.compression_damping = 6; s.vertex_group_mass = 'tenu'; s.pin_stiffness = 1; s.shrink_min = s.shrink_max = -.008; s.air_damping = 2.5; s.effector_weights.gravity = .45; m.collision_settings.distance_min = .004; m.collision_settings.collision_quality = 3; m.collision_settings.use_self_collision = False
    N = int(os.environ.get('IMAGES', 34)); m.point_cache.frame_end = N
    for f in range(1, N + 1): bpy.context.scene.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = np.zeros(len(e.data.vertices) * 3); e.data.vertices.foreach_get('co', V); V = b2u(V.reshape(-1, 3)); print('tissu', len(V), 'points ; déplacement moyen, plus grand (cm)', np.linalg.norm(V - X0, axis=1).mean().round(4) * 100, np.linalg.norm(V - X0, axis=1).max().round(4) * 100, flush=True)
    return X0, V, F
from scipy.spatial import cKDTree
NOM = 'maillot'; CHIFFRES, COU_, ROI = None, None, hexa('16339a')
def chiffre(u, v, haut=1.):
    """Numéro 30 : 1 dans le chiffre, 0 dehors (u, v centrés, en hauteurs de chiffre), et son liseré."""
    global CHIFFRES
    if CHIFFRES is None:
        from PIL import Image, ImageDraw
        im = Image.new('L', (1200, 800)); d = ImageDraw.Draw(im); g = 118; c = 62        # chiffres « maillot » à pans coupés, comme sur la planche
        def bloc_(x, y, w, h): d.polygon([(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)], fill=255)
        bloc_(130, 60, 440, 680); d.rectangle((130 + g, 60 + g, 570 - g, 740 - g), fill=0); d.rectangle((100, 60 + g + 90, 130 + g + 60, 740 - g - 90), fill=0); d.rectangle((300, 400 - g // 2, 570 - g + 10, 400 + g // 2), fill=255); d.polygon([(545, 400), (575, 368), (575, 432)], fill=0)
        bloc_(630, 60, 440, 680); d.rectangle((630 + g, 60 + g, 1070 - g, 740 - g), fill=0); a = np.asarray(im) > 127; CHIFFRES = (nd.distance_transform_edt(~a) - nd.distance_transform_edt(a)) / 680.
    x, y = u * 680 + 600, 400 - v * 680; return nd.map_coordinates(CHIFFRES, [y, x], order=1, mode='nearest')
def maillot_c(X0):
    """Dessin du maillot, lu sur le patron avant la chute du tissu : il suit les plis."""
    c, p = vers(X0, 'chest'), vers(X0, 'pelvis'); ax = abs(c[:, 0]); C = np.tile(ROI, (len(X0), 1)); G = np.full(len(X0), .30); man = np.zeros(len(X0)); L = np.zeros(len(X0))
    for n, s in (('L', -1), ('R', 1)): l, d, la, lb = bras(X0, n); m = (d < .15) * (c[:, 0] * s > .20); L = np.where(m, l, L); man = np.maximum(man, m)
    lig = np.interp(X0[:, 2], [-.15, 0, .15], [1.178, 1.132, 1.108]) - .30 * np.maximum(ax - .19, 0); h = X0[:, 1] - lig; C = peins(C, (aa(h, .001), NOIR * 1.25), (bande(h, -.016, .000, .001), BLANC))        # épaules noires, liseré blanc
    C = peins(C, (man * bande(L, .315, .342, .001), BLANC), (man * bande(L, .364, .391, .001), BLANC)); y = p[:, 1] - BASM; t = (1 - man); C = peins(C, (t * bande(y, .046, .066, .001), BLANC), (t * bande(y, .088, .108, .001), BLANC))
    cd = cKDTree(COU_).query(X0)[0]; C = peins(C, (aa(.034 - cd, .001), NOIR * 1.1), (aa(.0075 - cd, .001), GRIS * 1.9))                                     # col en V
    q = chiffre(c[:, 0] / .235, (c[:, 1] - .205) / .235); dos_ = (c[:, 2] < -.03) * (1 - man); C = peins(C, (dos_ * aa(.030 - q, .004), NOIR * 1.3), (dos_ * aa(-q, .004), BLANC)); G = np.where(dos_ * (q < .03) > 0, .42, G)
    ou = np.minimum(y, np.where(man > 0, la_ + MANCHE * lb_ - L, 9)); C = C * (1 - .30 * np.exp(-((ou - .020) / .0016)**2))[:, None]                                                          # ourlets piqués
    co = np.minimum(abs(h + .0005), 9) ; C = C * (1 - .15 * np.exp(-(co / .0015)**2))[:, None]; return C, G
def maillot_poids(X0):
    c = vers(X0, 'chest'); w = np.zeros((len(X0), 15)); w[:, 0] = 1 - sm(c[:, 1], -.10, .16); w[:, 1] = 1 - w[:, 0]
    for n, s, k in (('L', -1, 3), ('R', 1, 6)):
        l, d, la, lb = bras(X0, n); a = sm(c[:, 0] * s, .165, .285) * sm(c[:, 1], -.02, .06) * (d < .20); b = sm(l - la, -.07, .08); w *= (1 - a)[:, None]; w[:, k] += a * (1 - b); w[:, k + 1] += a * b
    return w / w.sum(1, keepdims=True)
def lisse_(V, F, val, n):
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); deg = np.bincount(E.ravel(), minlength=len(V))[:, None]
    for _ in range(n): u = np.zeros_like(val); np.add.at(u, E[:, 0], val[E[:, 1]]); np.add.at(u, E[:, 1], val[E[:, 0]]); val = .5 * val + .5 * u / np.maximum(deg, 1)
    return val
def bords(F):
    """Arêtes du bord, dans le sens des triangles, et sommet d'en face."""
    E = np.concatenate([F[:, [0, 1, 2]], F[:, [1, 2, 0]], F[:, [2, 0, 1]]]); k = np.sort(E[:, :2], 1) @ [1 << 24, 1]; u, i, n = np.unique(k, return_inverse=True, return_counts=True); return np.flatnonzero(n[i.ravel()] == 1), E
def lisse_bord(F, V, n):
    """Bord régulier (col, manches, bas) ; le tissu voisin suit, pour ne pas se replier dessus."""
    i, E = bords(F); e = E[i, :2]; V0, V = V, V.copy(); b = np.unique(e); deg = np.bincount(e.ravel(), minlength=len(V))[b, None]
    for k in range(6 + 2 * n):
        u = np.zeros_like(V); np.add.at(u, e[:, 0], V[e[:, 1]]); np.add.at(u, e[:, 1], V[e[:, 0]]); V[b] += (.5 if k < 6 or k % 2 == 0 else -.52) * (u[b] / deg - V[b])     # aller-retour (Taubin) : adoucit sans resserrer
    D = V - V0; d = D[b]
    for _ in range(14): D = lisse_(V, F, D, 1); D[b] = d
    return V0 + D
def seul(X0, V, F):
    """Le plus grand morceau d'un seul tenant : sans les chutes de tissu de la découpe."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    c = connected_components(coo_matrix((np.ones(2 * len(F)), (F[:, [0, 1]].T.ravel(), F[:, [1, 2]].T.ravel())), (len(V),) * 2))[1]; g = c == np.bincount(c[F[:, 0]]).argmax(); n = np.cumsum(g) - 1; return X0[g], V[g], n[F[g[F[:, 0]]]]
def ebarbe(X0, V, F):
    """Sans les dents du bord : un point où le bord fait demi-tour ferait un nœud une fois adouci."""
    for _ in range(6):
        i, E = bords(F); e = E[i, :2]; av, ap = np.zeros_like(X0), np.zeros_like(X0); u = X0[e[:, 1]] - X0[e[:, 0]]; u /= np.linalg.norm(u, axis=1, keepdims=True); ap[e[:, 0]] = u; av[e[:, 1]] = u; dent = (av * ap).sum(1) < -.1
        if not dent.any(): break
        X0, V, F = seul(X0, V, F[~dent[F].any(1)])
    return X0, V, F
def nuque(X0):
    """Le col monte dans la nuque (planche, profil) : 5 cm entre lui et le casque."""
    c = vers(X0, 'chest'); return (np.exp(-np.clip(rcol(c) - .088, 0, 1) / .040) * (c[:, 1] > .38) * sm(COL[2] - c[:, 2], -.05, .06))[:, None] * A_(0, .032, .010)
def maillot(taille=(1400, 1400), tris=6900):
    global COU_
    import pickle; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    X0, V, F = ebarbe(*seul(*pickle.load(open(f'{OUT}/tissu.pkl', 'rb')))); V = V + nuque(X0); X0 = lisse_bord(F, X0, 25); Vf = lisse_bord(F, lisse_(V, F, V, 1), 25); p_ = vers(X0, 'pelvis'); Vf += (sm(p_[:, 2], -.06, .06) * (1 - sm(p_[:, 1], .02, .12)))[:, None] * (X0 + lisse_(X0, F, Vf - X0, 60) - Vf); V = lisse_bord(F, lisse_(Vf, F, Vf, 5), 25); c = vers(X0, 'chest'); e = np.unique(bords(F)[1][bords(F)[0], :2]); g = X0[bords(F)[1][bords(F)[0], :2]]; g = (g[:, None, 0] + np.linspace(0, 1, 9)[None, :, None] * (g[:, 1] - g[:, 0])[:, None]).reshape(-1, 3); gc = vers(g, 'chest'); COU_ = g[(gc[:, 1] > .38) & (abs(gc[:, 0]) < .13)]; taille = tuple(int(a * float(os.environ.get('NETTETE', 1))) for a in taille)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for i in range(3): np.add.at(N, F[:, i], fn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    if ((V - V.mean(0)) * N).sum() < 0: N, F = -N, F[:, ::-1]
    ff = np.cross(Vf[F[:, 1]] - Vf[F[:, 0]], Vf[F[:, 2]] - Vf[F[:, 0]]); Nf = np.zeros_like(V)                                         # petits plis : gardés dans l'image de relief seulement
    for i in range(3): np.add.at(Nf, F[:, i], ff)
    Nf /= np.linalg.norm(Nf, axis=1, keepdims=True) + 1e-12
    moy = lisse_(Vf, F, Vf, 14); crx = np.clip(-((Vf - moy) * N).sum(1) / .006, -1, 1)[:, None]                                     # creux des plis, un peu plus sombres
    reset(); o = mesh('M', V, F); bpy.context.view_layer.objects.active = o; o.select_set(True); k = o.modifiers.new('d', 'DECIMATE'); k.use_symmetry = False; k.ratio = tris / len(F); bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(78), island_margin=.004, area_weight=.5); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.004, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; n = len(me.loops); L = np.zeros(n * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', L); L = L.reshape(-1, 2); li = np.zeros(n, int); me.loops.foreach_get('vertex_index', li); v, faces = back(o)
    key = np.column_stack([li, np.round(L * 1e5).astype(int)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); T = inv.ravel().reshape(-1, 3)[:, ::-1]; idx = li[first]; UV = L[first].astype(float); Vb = v[idx]
    arbre = BVHTree.FromPolygons(V.tolist(), F.tolist())
    def proche(Q):
        r = [arbre.find_nearest(Vector(q)) for q in Q]; f = np.array([a[2] for a in r]); p = np.array([a[0] for a in r]); A, B_, C_ = V[F[f, 0]], V[F[f, 1]], V[F[f, 2]]; a, b, c = B_ - A, C_ - A, p - A; d00, d01, d11, d20, d21 = [(x * y).sum(1) for x, y in ((a, a), (a, b), (b, b), (c, a), (c, b))]; de = np.maximum(d00 * d11 - d01 * d01, 1e-16); u = (d11 * d20 - d01 * d21) / de; w = (d00 * d21 - d01 * d20) / de; k = np.clip(np.column_stack([1 - u - w, u, w]), 0, 1); k /= k.sum(1, keepdims=True); return F[f], k
    prend = lambda val, f, k: (val[f] * k[..., None]).sum(1)
    f, k = proche(Vb); Nb = prend(N, f, k); Nb /= np.linalg.norm(Nb, axis=1, keepdims=True); X0b = prend(X0, f, k)
    ng = np.zeros_like(v); q_ = idx[T]; fc = np.cross(v[q_[:, 1]] - v[q_[:, 0]], v[q_[:, 2]] - v[q_[:, 0]]); [np.add.at(ng, q_[:, i], fc) for i in range(3)]; ng = (ng / (np.linalg.norm(ng, axis=1, keepdims=True) + 1e-12))[idx]; Nb = np.where((Nb * ng).sum(1, keepdims=True) < .6, ng, Nb)     # au bord replié, le tissu voisin donnerait une normale à l'envers (tache noire)
    e1, e2, d1, d2 = Vb[T[:, 1]] - Vb[T[:, 0]], Vb[T[:, 2]] - Vb[T[:, 0]], UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(abs(r) < 1e-12, 1e-12, r); st, sb = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / r[:, None], (e2 * d1[:, :1] - e1 * d2[:, :1]) / r[:, None]; tt, bb = np.zeros_like(Vb), np.zeros_like(Vb)
    for i in range(3): np.add.at(tt, T[:, i], st); np.add.at(bb, T[:, i], sb)
    tt -= Nb * (Nb * tt).sum(1, keepdims=True); tt /= np.linalg.norm(tt, axis=1, keepdims=True) + 1e-12; w = np.where((np.cross(Nb, tt) * bb).sum(1) < 0, -1., 1.)
    W, H = taille; R, M = etale(np.column_stack([UV[:, 0] * W, (1 - UV[:, 1]) * H]), T, np.column_stack([Vb, Nb, tt, w, X0b]), W, H); m = M > 0; Q = R[m].astype(float); pas = 2 if W > 900 else 1
    f, k = proche(Q[:, :3]); no = prend(Nf, f, k); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; Bt = np.cross(Q[:, 3:6], Q[:, 6:9]) * np.sign(Q[:, 9:10]); nt = np.stack([(no * Q[:, 6:9]).sum(1), (no * Bt).sum(1), np.maximum(.2, (no * Q[:, 3:6]).sum(1))], -1); nt /= np.linalg.norm(nt, axis=1, keepdims=True)
    rgb, gl = maillot_c(Q[:, 10:13]); cx = prend(crx, f, k)[:, 0]; rgb = rgb * (1 - .26 * np.clip(cx, 0, 1) + .05 * np.clip(-cx, 0, 1))[:, None]
    C, G, Z = np.full((H, W, 3), .5), np.full((H, W), .3), np.zeros((H, W, 3)); Z[..., 2] = 1; C[m] = rgb; G[m] = gl; Z[m] = nt; ix = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); C, G, Z = C[ix[0], ix[1]], G[ix[0], ix[1]], Z[ix[0], ix[1]]
    # ourlet : le tissu se replie de 3 cm à l'intérieur, pour que manches, col et bas aient une épaisseur
    Fp = idx[T]; i, _ = bords(Fp); C3 = np.concatenate([T[:, [0, 1, 2]], T[:, [1, 2, 0]], T[:, [2, 0, 1]]])[i]; n0 = len(Vb); W_ = lisse_(v, Fp, np.stack([np.bincount(idx, k, len(v)) for k in maillot_poids(X0b).T], 1) / np.bincount(idx, minlength=len(v))[:, None], 30)[idx];     # au creux du coude, les deux os se partagent le tissu sans à-coup
    dedans = np.zeros((len(v), 3)); 
    for j in (0, 1): np.add.at(dedans, idx[C3[:, j]], (Vb[C3[:, 2]] - (Vb[C3[:, 0]] + Vb[C3[:, 1]]) / 2) / np.linalg.norm(Vb[C3[:, 2]] - (Vb[C3[:, 0]] + Vb[C3[:, 1]]) / 2, axis=1, keepdims=True))
    ia, ib = idx[C3[:, 0]], idx[C3[:, 1]]; tg = np.zeros((len(v), 3)); np.add.at(tg, ia, v[ib] - v[ia]); np.add.at(tg, ib, v[ib] - v[ia]); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9; bd = np.unique(np.r_[ia, ib]); nm = np.zeros((len(v), 3)); nm[idx] = Nb
    dedans -= tg * (dedans * tg).sum(1, keepdims=True); dedans -= nm * (dedans * nm).sum(1, keepdims=True)                      # droit vers l'intérieur, puis régulier d'un point à l'autre
    for _ in range(12): d_ = dedans / (np.linalg.norm(dedans, axis=1, keepdims=True) + 1e-9); u_ = d_.copy(); np.add.at(u_, ia, d_[ib]); np.add.at(u_, ib, d_[ia]); dedans[bd] = u_[bd]
    nv, ns = {}, []
    for a, b, o_ in C3:
        for z in (a, b):
            if z not in nv: nv[z] = n0 + 2 * len(nv); ns.append((z, o_))
    z, o_ = np.array(ns).T; du = dedans[idx[z]]; du /= np.linalg.norm(du, axis=1, keepdims=True) + 1e-9; nz = Nb[z]; ici = BVHTree.FromPolygons(V.tolist(), F.tolist()); sous = lambda P, e: np.array([(lambda r: np.array(r[0]) - np.array(r[1]) * e)(ici.find_nearest(Vector(p))) for p in P]); V1, V2 = sous(Vb[z] + du * .006, .005), sous(Vb[z] + du * .022, .006); mel = lambda a, b: np.stack([a, b], 1).reshape(-1, a.shape[1])
    q = dict(v=np.concatenate([Vb, mel(V1, V2)]), uv=np.concatenate([UV, mel(UV[z] + .1 * (UV[o_] - UV[z]), UV[z] + .7 * (UV[o_] - UV[z]))]), n=np.concatenate([Nb, mel(-du, -nz)]), w=np.concatenate([W_, mel(W_[z], W_[z])]), t=np.concatenate([T] + [[[b, a, nv[a]], [b, nv[a], nv[b]], [nv[b], nv[a], nv[a] + 1], [nv[b], nv[a] + 1, nv[b] + 1]] for a, b, _ in C3])); pickle.dump((q, (np.clip(C, 0, 1), G, Z * .5 + .5)), open(f'{OUT}/sculptes/{NOM}.pkl', 'wb')); print('maillot', len(q['v']), 'points', len(q['t']), 'triangles, planche', round(100 * (M == 2).mean()), '%')
if __name__ == '__main__' and sys.argv[1:] == ['dessin']: maillot()
elif __name__ == '__main__':
    import pickle, time; t = time.time(); r = tissu(); os.makedirs(f'{OUT}/sculptes', exist_ok=True); pickle.dump(r, open(f'{OUT}/tissu.pkl', 'wb')); print(round(time.time() - t), 's')
    X0, V, F = r; s = reset(); studio(s, False); mesh('m', V, F, mat('t', BLEU, .8)); shot(s, f'{OUT}/v-tissu.png', (.9, 1.2, 3.2), (0, .92, 0), 24, (800, 800), 24); shot(s, f'{OUT}/v-tissu2.png', (-1.2, 1.3, -3.1), (0, .92, 0), 24, (800, 800), 24)
