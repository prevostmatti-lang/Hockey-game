"""Prépare les modèles 3D du jeu à partir de deux modèles libres (CC0) de mint.gg.

  python3 tools/build_models.py <dossier des .glb> [dossier de sortie = assets/models]
  Sources : https://mint.gg/free-3d-models/ice-hockey-player et .../ice-hockey-goalie
  Dépendances : numpy scipy pillow trimesh fast-simplification xatlas

Pour chaque modèle : retirer ce qu'on remplace (crosse et mains du joueur), alléger, refaire une texture propre
aux couleurs de chaque équipe, puis attacher la peau à un squelette (poids par os).
Sortie : <nom>.bin (en-tête JSON + tableaux) et <nom>-<équipe>.webp.
"""
import json, struct, sys
import numpy as np, trimesh, fast_simplification, xatlas
from PIL import Image, ImageFilter
from scipy.spatial import cKDTree
import scipy.sparse as sp

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else 'assets/models'
A = np.array
BLUE, NAVY, RED, WINE, WHITE, DARK, FIRE = [A(c, float) / 255 for c in ((28, 92, 225), (12, 32, 74), (214, 32, 40), (104, 14, 26), (240, 243, 246), (24, 27, 34), (240, 122, 0))]


def seg_dist(p, a, b):
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * d), axis=1)


def load(name):
    g = list(trimesh.load(f'{SRC}/ice-hockey-{name}.glb', process=False).geometry.values())[0]
    img = np.asarray(g.visual.material.baseColorTexture.convert('RGB'), float) / 255
    uv = g.visual.uv.copy()
    return g, img, uv


def sample(img, uv):
    h, w = img.shape[:2]
    return img[np.clip(((1 - uv[:, 1]) * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]


def dense(g, img, uv, n=600000):
    """Nuage dense de points de la surface d'origine : position, normale, couleur."""
    pts, fi = trimesh.sample.sample_surface(g, n, seed=1)
    bc = trimesh.triangles.points_to_barycentric(g.triangles[fi], pts)
    f = g.faces[fi]
    return pts, (g.vertex_normals[f] * bc[..., None]).sum(1), sample(img, (uv[f] * bc[..., None]).sum(1))


def weld(v, f):
    m = trimesh.Trimesh(v, f, process=False)
    m.merge_vertices(merge_tex=True, merge_norm=True)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return np.asarray(m.vertices), np.asarray(m.faces)


def biggest(v, f, keep=1, minimum=0):
    m = trimesh.Trimesh(v, f, process=False)
    cc = sorted(trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(f))), key=len, reverse=True)
    ids = np.concatenate([c for i, c in enumerate(cc) if i < keep or (minimum and len(c) > minimum)])
    m.update_faces(ids)
    m.remove_unreferenced_vertices()
    return np.asarray(m.vertices), np.asarray(m.faces)


def cap_holes(v, f):
    """Referme chaque trou (crosse, mains, lames retirées) par un éventail vers son centre."""
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    have = set(map(tuple, e))
    nxt = {}
    for a, b in have:
        if (b, a) not in have: nxt.setdefault(b, []).append(a)
    v, new = list(v), []
    while nxt:
        start = cur = next(iter(nxt)); loop = []
        while cur in nxt:
            loop.append(cur)
            to = nxt[cur].pop()
            if not nxt[cur]: del nxt[cur]
            cur = to
            if cur == start: break
        if cur != start or len(loop) < 3: continue
        v.append(np.mean([v[i] for i in loop], 0))
        new += [(loop[i], loop[(i + 1) % len(loop)], len(v) - 1) for i in range(len(loop))]
    return np.asarray(v), np.vstack([f, new]) if new else f


def smooth_weights(v, f, label, n, rounds, rigid=None):
    """Poids par os : étiquette franche, puis diffusion le long de la surface pour des articulations souples."""
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    if rigid is not None:
        e = e[~(rigid[e[:, 0]] ^ rigid[e[:, 1]])]
    k = 1 / (1e-3 + np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1))
    W = sp.coo_matrix((np.r_[k, k], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(v),) * 2).tocsr()
    W = sp.diags(1 / np.maximum(1e-9, A(W.sum(1)).ravel())) @ W
    w = np.eye(n)[label]
    hard = w.copy()
    for _ in range(rounds):
        w = 0.5 * w + 0.5 * (W @ w)
    if rigid is not None:
        w[rigid] = hard[rigid]
    top = np.argsort(-w, 1)[:, :4]
    tw = np.take_along_axis(w, top, 1)
    return top, tw / tw.sum(1, keepdims=True)


def bake(v, f, cloud, paint, teams, size=1024):
    """Déplie la surface allégée, puis peint chaque pixel d'après le modèle d'origine."""
    n0 = trimesh.Trimesh(v, f, process=False).vertex_normals
    vm, idx, uv = xatlas.parametrize(v.astype(np.float32), f.astype(np.uint32), n0.astype(np.float32))
    pts, nor, col = cloud
    tree = cKDTree(pts)
    P = np.zeros((size, size, 3)); N = np.zeros((size, size, 3)); M = np.zeros((size, size), bool)
    px = uv * size
    for t in idx:
        a, b, c = px[t]
        lo = np.maximum(0, np.floor(np.min([a, b, c], 0) - 1)).astype(int); hi = np.minimum(size - 1, np.ceil(np.max([a, b, c], 0) + 1)).astype(int)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1) + .5, np.arange(lo[1], hi[1] + 1) + .5)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9: continue
        l0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d; l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d; l2 = 1 - l0 - l1
        eps = -0.75 / max(1.0, np.sqrt(abs(d)))
        q = (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
        yy, xx = Y[q].astype(int), X[q].astype(int)
        L = np.stack([l0[q], l1[q], l2[q]], 1)
        P[yy, xx] = L @ v[vm[t]]; N[yy, xx] = L @ n0[vm[t]]; M[yy, xx] = True
    p, nn = P[M], N[M] / np.maximum(1e-9, np.linalg.norm(N[M], axis=1, keepdims=True))
    dist, near = tree.query(p, k=6)
    ok = np.einsum('ijk,ik->ij', nor[near], nn) > 0.2
    w = ok / (dist + 2e-3) + 1e-6
    c = (col[near] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    out = {}
    for name, (main, trim) in teams.items():
        img = np.zeros((size, size, 3)); img[M] = np.clip(paint(p, nn, c, main, trim), 0, 1)
        im = Image.fromarray((img * 255).astype(np.uint8)); mask = Image.fromarray((M * 255).astype(np.uint8))
        for _ in range(4):  # déborde sur les joints, pour éviter les liserés
            g = im.filter(ImageFilter.MaxFilter(3)); im = Image.composite(im, g, mask); mask = mask.filter(ImageFilter.MaxFilter(3))
        out[name] = im
    # normales lissées, prises sur le modèle détaillé
    d2, k2 = tree.query(v[vm], k=12)
    s = np.einsum('ijk,ik->ij', nor[k2], n0[vm]) > 0
    ns = (nor[k2] * s[..., None]).sum(1) + n0[vm] * 0.5
    return vm, idx, uv, ns / np.linalg.norm(ns, axis=1, keepdims=True), out


def bytes_weights(tw):
    """Poids sur un octet dont la somme fait exactement 255 (sinon la peau gonfle ou rétrécit)."""
    w = np.round(tw * 255).astype(int)
    w[:, 0] += 255 - w.sum(1)
    return w.astype('u1')


def save(name, bones, v, nor, uv, idx, top, tw, images, meta):
    parts = {'position': v.astype('<f4'), 'uv': uv.astype('<f4'), 'normal': np.c_[np.round(nor * 127), np.zeros(len(nor))].astype('i1'), 'skinIndex': top.astype('u1'), 'skinWeight': bytes_weights(tw), 'index': idx.astype('<u2')}
    head = {'bones': bones, 'parts': {}, **meta}
    blob = b''
    for k, a in parts.items():
        blob += b'\0' * (-len(blob) % 4)
        head['parts'][k] = [len(blob), int(a.size)]
        blob += a.tobytes()
    h = json.dumps(head).encode(); h += b' ' * (-(len(h) + 4) % 4)
    open(f'{OUT}/{name}.bin', 'wb').write(struct.pack('<I', len(h)) + h + blob)
    for t, im in images.items(): im.save(f'{OUT}/{name}-{t}.webp', quality=88, method=6)
    print(name, len(v), 'sommets', len(idx), 'triangles')


def lum(c): return c @ A([0.3, 0.59, 0.11])


LOGO = np.asarray(Image.open('assets/logo-club-ecusson.png').convert('RGBA'), float) / 255
CREST = None
def crest(c, x, y, n, size, logo=None):
    """Imprime le logo du club sur la poitrine."""
    LOGO_ = LOGO if logo is None else logo
    h = len(LOGO_)
    u, v = (x / size + .5) * h, (.5 - y / size) * h
    k = (n[:, 2] > .15) & (u > 0) & (u < h - 1) & (v > 0) & (v < h - 1)
    out = c.copy()
    px = LOGO_[v[k].astype(int), u[k].astype(int)]
    out[k] = out[k] * (1 - px[:, 3:]) + px[:, :3] * px[:, 3:]
    return out


def surface_z(cloud, y, sign):
    """Profondeur du torse au milieu, à la hauteur y (devant : +1, dos : -1)."""
    p = cloud[0]
    k = (np.abs(p[:, 0]) < .04) & (np.abs(p[:, 1] - y) < .04)
    return float((p[k, 2] * sign).max() * sign)


def player():
    g, img, uv = load('player')
    cx, s = -0.113, 0.95
    # repère du jeu : pieds à 0, centré
    T = lambda p: (np.asarray(p, float) - [cx, -0.942, -0.06]) * s
    g.vertices = T(g.vertices)
    cloud = dense(g, img, uv)
    v, f = weld(g.vertices, g.faces)
    J = {k: T(p) for k, p in dict(shR=(-.32, .545, -.09), elR=(-.39, .285, -.09), haR=(-.425, .005, -.02), shL=(.095, .545, -.09), elL=(.17, .285, -.09), haL=(.215, .005, -.02),
         hipR=(-.225, 0, -.075), knR=(-.215, -.42, -.075), anR=(-.215, -.735, -.095), hipL=(0, 0, -.075), knL=(-.01, -.42, -.075), anL=(-.005, -.735, -.095), waist=(cx, .04, -.07), neck=(cx, .625, -.075)).items()}
    # la crosse d'origine (cassée, tenue d'une main) : on la retire, le jeu a la sienne
    def on_stick(v, r):
        q = v / s + [cx, -0.942, -0.06]
        a, b = A([-.402, -.067]), A([.313, -.889])
        t = np.clip(((q[:, :2] - a) @ (b - a)) / ((b - a) @ (b - a)), -.1, 1.1)
        return (np.linalg.norm(q[:, :2] - (a + t[:, None] * (b - a)), axis=1) < r) & (q[:, 2] > np.interp(t, [0, .35, .5, 1], [.055, .062, .035, .1]) - (r - .045))
    stick = on_stick(v, .045)
    clean = ~on_stick(cloud[0], .055)
    cloud = tuple(c[clean] for c in cloud)
    f = f[~stick[f].any(1)]
    # on coupe les mains (remplacées par des gants fermés sur la crosse), la crosse se détache toute seule
    hand = ((np.abs(v[:, 0]) > .236) & (v[:, 1] < T([0, .035, 0])[1]) & (v[:, 1] > T([0, -.2, 0])[1]))
    f = f[~hand[f].any(1)]
    f = f[~(v[:, 1] < .05)[f].all(1)]  # lames : remplacées par de vraies lames de patin
    v, f = biggest(v, f)
    p2, f2 = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_count=5200, agg=4)
    v, f = cap_holes(*biggest(*weld(p2, f2)))
    B = ['pelvis', 'chest', 'head', 'upL', 'foreL', 'upR', 'foreR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
    x, y = v[:, 0], v[:, 1]
    lab = np.full(len(v), 1)
    lab[y < J['waist'][1] + .05] = 0
    leg = y < J['hipL'][1] - .06
    for side, sg in (('L', 1), ('R', -1)):
        q = leg & (x * sg >= 0)
        lab[q] = B.index('thigh' + side); lab[q & (y < J['kn' + side][1])] = B.index('shin' + side); lab[q & (y < J['an' + side][1] + .03)] = B.index('foot' + side)
        arm = (np.minimum(seg_dist(v, J['sh' + side], J['el' + side]), seg_dist(v, J['el' + side], J['ha' + side])) < .105) & (x * sg > .2 + .02 * (y < T([0, .4, 0])[1]))
        lab[arm] = B.index('up' + side); lab[arm & (y < J['el' + side][1])] = B.index('fore' + side)
    lab[(y > J['neck'][1] + .02) & (np.abs(x) < .17)] = 2
    top, tw = smooth_weights(v, f, lab, len(B), 14)

    def paint(p, n, c, main, trim):
        q = p / s + [cx, -0.942, -0.06]
        X, Y = q[:, 0] - cx, q[:, 1]
        c = c.copy(); r, gg, b = c.T
        front = (n[:, 2] > .1) & (Y > .17) & (Y < .55) & (np.abs(X) < .185) & ~((np.abs(X) < .07 - (.6 - Y) * .7) & (Y > .53))
        sleeve = (Y > .35) & (Y < .5) & (np.abs(X) > .2)
        c[front | (sleeve & (lum(c) > .2))] = [.74, .05, .09]
        yoke = (Y > .595) & (Y < .66) & (np.abs(X) > .13) & (lum(c) > .13)
        c[yoke] = [.09, .09, .1]
        c[(n[:, 2] < -.1) & (Y > .575) & (Y < .655)] = [.09, .09, .1]
        r, gg, b = c.T
        redness = np.clip((r - np.maximum(gg, b)) * 3.2 - .15, 0, 1)[:, None]
        skin = (Y > .6) & (gg > r * .45)
        redness[skin] = 0
        base = np.where(((Y < -.02) & (Y > -.365))[:, None], trim * 1.35, main)
        shade = np.clip(r / .74, .55, 1.15)[:, None]
        shade = np.where(((Y < -.02) & (Y > -.365))[:, None], np.clip(r / .42, .6, 1.25)[:, None], shade)
        out = c * (1 - redness) + base * shade * redness
        # le noir du maillot, du casque et des gants prend une pointe de la couleur foncée du club
        dk = np.clip(1 - lum(c) * 4.5, 0, 1)[:, None] * (~skin)[:, None] * (Y > -.36)[:, None]
        out = out * (1 - dk * .75) + trim * (.55 + lum(c)[:, None] * 3) * dk * .75
        # visage : le modèle d'origine n'a pas d'yeux
        face = (n[:, 2] > .2) & (q[:, 2] > -.06) & (np.abs(X) < .07) & skin
        for sx in (-1, 1):
            ex, ey = (X - .031 * sx) / .0115, (Y - .772) / .0055
            out[face & (ex ** 2 + ey ** 2 < 1)] = [.86, .84, .82]
            out[face & (((X - .031 * sx) / .0066) ** 2 + ((Y - .773) / .0062) ** 2 < 1)] = [.2, .13, .1]
            out[face & (np.abs(X - .032 * sx) < .016) & (np.abs(Y - .789) < .0032)] = [.25, .16, .1]
        return crest(out, X, Y - .33, n, .3) if main is BLUE else out

    vm, idx, uvn, nor, imgs = bake(v, f, cloud, paint, {'blue': (BLUE, NAVY), 'red': (RED, WINE * .8)})
    save('player', B, v[vm], nor, uvn, idx, top[vm], tw[vm], imgs, {'joints': {k: p.round(4).tolist() for k, p in J.items()}, 'back': [1.27, round(surface_z(cloud, 1.27, -1), 3)]})


def goalie(bust=False):
    g, img, uv = load('goalie')
    cx, s = 0.1, 0.8
    T = lambda p: (np.asarray(p, float) - [cx, -0.951, -0.25]) * s
    g.vertices = T(g.vertices)
    cloud = dense(g, img, uv)
    v, f = weld(g.vertices, g.faces)
    J = {k: T(p) for k, p in dict(shR=(-.27, .5, -.27), elR=(-.42, .25, -.16), haR=(-.45, .06, .16), shL=(.47, .5, -.27), elL=(.585, .235, -.18), haL=(.68, .15, .14),
         hipR=(-.03, -.2, -.33), knR=(-.33, -.48, -.17), anR=(-.62, -.78, -.17), hipL=(.23, -.2, -.33), knL=(.49, -.46, -.17), anL=(.8, -.78, -.17), waist=(cx, -.12, -.36), neck=(cx, .62, -.12)).items()}
    line = [T(p) for p in ((-.94, .46, -.08), (-.59, .067, .115), (-.367, -.067, .24), (.17, -.86, .585), (.68, -.82, .63))]
    def stick_of(v):
        d = np.min([seg_dist(v, line[i], line[i + 1]) for i in range(4)], 0)
        return (d < np.where(v[:, 1] < line[2][1], .078, .05)) | ((np.min([seg_dist(v, line[3], line[4])], 0) < .13) & (v[:, 2] > line[3][2] - .1))
    p2, f2 = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_count=7000, agg=4)
    v, f = weld(p2, f2)
    B = ['pelvis', 'chest', 'head', 'upL', 'foreL', 'palmL', 'upR', 'foreR', 'palmR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
    segs = {'pelvis': (J['waist'], (J['hipL'] + J['hipR']) / 2, .2), 'chest': (J['waist'] + [0, .1, 0], J['neck'] - [0, .16, .12], .24), 'head': (J['neck'] + [0, -.03, .05], J['neck'] + [0, .22, .03], .14)}
    for sd in 'LR':
        segs |= {'up' + sd: (J['sh' + sd], J['el' + sd], .1), 'fore' + sd: (J['el' + sd], J['ha' + sd] * .6 + J['el' + sd] * .4, .08), 'palm' + sd: (J['ha' + sd], J['ha' + sd] + [0, .06 if sd == 'L' else -.05, .03], .1),
                 'thigh' + sd: (J['hip' + sd], J['kn' + sd], .11), 'shin' + sd: (J['kn' + sd], J['an' + sd], .11), 'foot' + sd: (J['an' + sd] - [0, .06, 0], J['an' + sd] - [0, .1, -.08], .07)}
    nearest = lambda q: np.argmin([seg_dist(q, *segs[b][:2]) / segs[b][2] for b in B], 0)
    lab = nearest(v)
    rigid = stick_of(v) & (lab != B.index('head'))
    lab[rigid] = B.index('palmR')
    # la crosse ne doit tenir qu'à la main : on coupe toute soudure avec les jambes
    bad = ~np.isin(lab, [B.index('palmR'), B.index('foreR')])
    f = f[~((rigid[f].any(1)) & (bad[f].any(1)))]
    f = f[~(lab == B.index('palmL'))[f].any(1)]  # la mitaine du jeu, plus lisible, la remplace
    if bust:  # version Unity : maillot et bras seulement ; masque, jambières, gants et crosse sont construits par le jeu
        gone = np.isin(lab, [B.index(b) for b in ('head', 'palmL', 'palmR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR')])
        f = f[~(rigid | gone)[f].any(1)]
    cc = trimesh.graph.connected_components(trimesh.Trimesh(v, f, process=False).face_adjacency, nodes=np.arange(len(f)))
    print('morceaux du gardien', sorted(map(len, cc)))
    f = f[np.concatenate([c for c in cc if len(c) > 150])]  # retire les débris de découpe
    n0 = len(v); v, f = cap_holes(v, f)
    lab = np.r_[lab, nearest(v[n0:])]; rigid = np.r_[rigid, np.zeros(len(v) - n0, bool)]
    top, tw = smooth_weights(v, f, lab, len(B), 12, rigid)

    def paint(p, n, c, main, trim):
        nm = A(B)[nearest(p)]
        on = lambda *k: np.isin(nm, k)
        st = stick_of(p) & ~on('head') & ~((np.linalg.norm(p - J['haR'] - [0, .0, .02], axis=1) < .13) & (np.abs(n[:, 2]) > .3) & (np.min([seg_dist(p, line[1], line[2])], 0) > .035))
        l = lum(c); white = np.clip((l - .55) * 4, 0, 1)[:, None] * (np.ptp(c, 1) < .16)[:, None]
        sh = np.clip(l / .92, .6, 1.08)[:, None]
        base = np.tile(WHITE, (len(p), 1))
        q = p / s + [cx, -.951, -.25]; X, Y, Z = q[:, 0] - cx, q[:, 1], q[:, 2]
        jersey = on('chest', 'upL', 'upR', 'foreL', 'foreR') | (on('head') & (Y < .47))
        base[jersey] = main
        for sd in 'LR':
            a, b = J['sh' + sd], J['el' + sd]; d = b - a; t = ((p - a) @ d) / (d @ d); k = on('up' + sd)
            base[k & (t > .55) & (t < .85)] = WHITE; base[k & (t > .63) & (t < .77)] = trim * 1.3
        base[on('pelvis') | (on('thighL', 'thighR') & (Z < -.24))] = trim * 1.4
        hem = on('chest', 'pelvis') & (np.abs(Y + .1) < .06); base[hem] = WHITE; base[hem & (np.abs(Y + .1) < .03)] = trim * 1.3
        for sd in 'LR':  # jambières : bandes aux couleurs de l'équipe en travers et sur le bord extérieur
            a, b = J['hip' + sd], J['an' + sd]; d = b - a; t = ((p - a) @ d) / (d @ d); fr = on('thigh' + sd, 'shin' + sd) & (Z > -.22)
            base[fr & (t > .28) & (t < .36)] = main; base[fr & (t > .37) & (t < .40)] = FIRE; base[fr & (t > .8) & (t < .88)] = main; base[fr & (t > .89) & (t < .92)] = FIRE
        hl, hr = J['haL'], J['haR']
        k = on('palmR') & ~st & (n[:, 2] > .3); base[k & (np.abs(p[:, 1] - hr[1] - .045) < .018)] = main; base[k & (np.abs(p[:, 1] - hr[1] + .06) < .018)] = main
        m = on('head'); base[m & (Y > .84)] = main; base[m & (np.abs(X) < .022) & (Y > .8)] = FIRE
        base[st] = WHITE; low = st & (p[:, 1] < line[3][1] + .085); base[low] = DARK
        t = p[:, 1]; base[st & ~low & (t > .3) & (t < .37)] = main; base[st & (t > .4) & (t < .42)] = FIRE; base[st & (t > line[0][1] - .1)] = DARK
        if bust:
            base[on('head')] = main; base[on('palmL', 'palmR', 'footL', 'footR', 'shinL', 'shinR', 'thighL', 'thighR') | (on('pelvis') & (Y < -.17))] = trim * 1.2; white[:] = 1; sh = np.ones_like(sh) * .97
        out = c * (1 - white) + base * sh * white
        if bust and main is RED: return crest(out, X, Y - .2, n * jersey[:, None], .34, CREST)
        return crest(out, X, Y - .2, n * jersey[:, None], .36) if main is BLUE else out

    vm, idx, uvn, nor, imgs = bake(v, f, cloud, paint, {'blue': (BLUE, NAVY), 'red': (RED, WINE)})
    save('goalie', B, v[vm], nor, uvn, idx, top[vm], tw[vm], imgs, {'joints': {k: p.round(4).tolist() for k, p in J.items()}, 'back': [.98, round(surface_z(cloud, .98, -1), 3)]})


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    if '--unity' in sys.argv:  # python3 tools/build_models.py <glb> <sortie> --unity <écusson adverse.png>
        CREST = np.asarray(Image.open(sys.argv[-1]).convert('RGBA'), float) / 255
        goalie(True)
    else:
        player(); goalie()
