"""Sculpture par distances signées : une forme générale f(X, False) donne le maillage léger, la forme détaillée f(X, True) (rouleaux, plis,
coutures, grain) donne l'image de relief et les creux sales. Repère Unity."""
import sys, os, numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../gardien'))
from b import *
from skimage.measure import marching_cubes
from scipy import ndimage as nd
A_ = lambda *v: np.array(v, float)
# ---------- formes ----------
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def cap(X, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float); rb = ra if rb is None else rb; ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def ell(X, c, r, R=None):
    q = X - np.asarray(c, float); q = q if R is None else q @ R; r = np.array(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def bloc(X, c, h, r, R=None):  # pavé aux arêtes rondes, demi-côtés h
    q = X - np.asarray(c, float); q = q if R is None else q @ R; q = np.abs(q) - (np.array(h, float) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def fil(X, P, r):  # tube le long de points
    return np.min([cap(X, a, b, r) for a, b in zip(P[:-1], P[1:])], axis=0)
def creux(x, large, prof): return prof * np.exp(-(x / large)**2)  # sillon autour de x = 0
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
trame = lambda X, p, h: h * np.sin(X[..., 0] * 2 * np.pi / p) * np.sin(X[..., 1] * 2 * np.pi / p) * np.sin(X[..., 2] * 2 * np.pi / p + 1)
_G = {}
def bruit3(X, taille, graine=0):  # taches douces dans l'espace, moyenne 0
    if graine not in _G: _G[graine] = nd.gaussian_filter(np.random.default_rng(graine).normal(size=(32,) * 3), .7, mode='wrap'); _G[graine] /= _G[graine].std()
    return nd.map_coordinates(_G[graine], np.moveaxis(X / taille, -1, 0), order=1, mode='grid-wrap')
def grad(f, X, e=.0005):
    return np.stack([f(X + d) - f(X - d) for d in np.eye(3) * e], -1) / (2 * e)
def parts(f, X, n=200000): return np.concatenate([f(q) for q in np.array_split(X, max(1, len(X) // n + 1))])

# ---------- images : valeurs des sommets étalées sur la planche ----------
def etale(xy, T, val, W, H):
    """xy : place des sommets en points (depuis le haut) ; renvoie (valeurs, masque : 0 vide, 1 bordure, 2 dedans)."""
    R = np.zeros((H, W, val.shape[1]), np.float32); M = np.zeros((H, W), np.int8)
    for q in T:
        a, b, c = xy[q]; D = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(D) < 1e-9: continue
        x0, y0 = np.floor(xy[q].min(0) - 2).astype(int).clip(0); x1, y1 = np.ceil(xy[q].max(0) + 3).astype(int); x1, y1 = min(x1, W), min(y1, H); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        s = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / D; t = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / D; u = 1 - s - t; dans = (s >= -1e-4) & (t >= -1e-4) & (u >= -1e-4); m = M[y0:y1, x0:x1]
        long = max(1e-6, np.linalg.norm([b - a, c - a, c - b], axis=1).max()); e = 2 * long / abs(D); pres = (s > -1.6 * e) & (t > -1.6 * e) & (u > -1.6 * e) & (m == 0); k = (dans & (m < 2)) | pres
        w = np.stack([s, t, u], -1)[k]; R[y0:y1, x0:x1][k] = w @ val[q]; m[k] = np.where(dans[k], 2, 1)
    return R, M

def sculpte(f, lo, hi, pas, tris, couleur, taille, angle=62, lisse=2, repere=np.eye(3)):
    """f(X, fin) -> distance ; couleur(X, N, creux) -> (rgb, brillance). Renvoie pièce {v, uv, t, n} et images (couleur, brillance, relief) de `taille` (w, h)."""
    lo, hi = np.array(lo, float), np.array(hi, float); ax = [np.arange(lo[i], hi[i] + pas, pas) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); base = lambda X: f(X, False); fin = lambda X: f(X, True)
    D = parts(base, g.reshape(-1, 3)).reshape(g.shape[:3]); v, t, _, _ = marching_cubes(D, 0, spacing=(pas,) * 3); v = v + lo; a = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); m_ = v[t].mean(1)
    if (a[:4000] * grad(base, m_[:4000])).sum() < 0: t = t[:, ::-1]
    reset(); o = mesh('S', v, t); bpy.context.view_layer.objects.active = o; o.select_set(True)
    if lisse: k = o.modifiers.new('s', 'SMOOTH'); k.iterations = lisse; k.factor = .5; bpy.ops.object.modifier_apply(modifier='s')
    k = o.modifiers.new('d', 'DECIMATE'); k.ratio = min(1, tris / len(t)); k.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.delete_loose(); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(angle), island_margin=.006, area_weight=.3, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.006, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; n = len(me.loops); L = np.zeros(n * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', L); L = L.reshape(-1, 2); li = np.zeros(n, int); me.loops.foreach_get('vertex_index', li); v, faces = back(o); assert all(len(q) == 3 for q in faces)
    for _ in range(4):  # chaque sommet revient sur la forme générale
        g_ = grad(base, v); v = v - np.clip(base(v), -pas, pas)[:, None] * g_ / np.maximum(.25, (g_**2).sum(1))[:, None]
    N = grad(base, v, pas * .6); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    key = np.column_stack([li, np.round(L * 1e5).astype(int)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); T = inv.ravel().reshape(-1, 3)[:, ::-1]; idx = li[first]; V, UV, N = v[idx], L[first].astype(float), N[idx]
    # une face à l'envers après la décimation (arête vive) : normale de la face
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T[np.linalg.norm(fn, axis=1) > 1e-10]
    return cuit(V, UV, T, N, base, fin, couleur, taille, repere)

def cuit(V, UV, T, N, base, fin, couleur, taille, repere=np.eye(3)):
    """Images d'un maillage déjà déplié ; mêmes base, fin et couleur que `sculpte`."""
    # tangentes, comme Mesh.RecalculateTangents
    e1, e2, d1, d2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]], UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(abs(r) < 1e-12, 1e-12, r); st, sb = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / r[:, None], (e2 * d1[:, :1] - e1 * d2[:, :1]) / r[:, None]; tt, bb = np.zeros_like(V), np.zeros_like(V)
    for k in range(3): np.add.at(tt, T[:, k], st); np.add.at(bb, T[:, k], sb)
    tt -= N * (N * tt).sum(1, keepdims=True); tt /= np.linalg.norm(tt, axis=1, keepdims=True) + 1e-12; w = np.where((np.cross(N, tt) * bb).sum(1) < 0, -1., 1.)
    W, H = taille; R, M = etale(np.column_stack([UV[:, 0] * W, (1 - UV[:, 1]) * H]), T, np.column_stack([V, N, tt, w]), W, H); m = M > 0; P, Nn, Tt, ww = R[m][:, :3].astype(float), R[m][:, 3:6].astype(float), R[m][:, 6:9].astype(float), np.sign(R[m][:, 9])
    P0 = P - base(P)[:, None] * Nn; cr = parts(fin, P0) - parts(base, P0); Q = P0.copy()
    for _ in range(3): g_ = parts(lambda x: grad(fin, x), Q); Q = Q - np.clip(parts(fin, Q), -.004, .004)[:, None] * g_ / np.maximum(.3, (g_**2).sum(1))[:, None]
    no = parts(lambda x: grad(fin, x, .0004), Q); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; Bt = np.cross(Nn, Tt) * ww[:, None]; nt = np.stack([(no * Tt).sum(1), (no * Bt).sum(1), np.maximum(.15, (no * Nn).sum(1))], -1); nt /= np.linalg.norm(nt, axis=1, keepdims=True)
    rgb, gl = couleur(Q, no, cr); rgb = np.broadcast_to(rgb, (len(Q), 3)) * (1 - .55 * np.clip((cr - .0012) / .003, 0, 1))[:, None]  # le fond des creux est plus sombre
    C, G, Z = np.full((H, W, 3), .5), np.full((H, W), .3), np.zeros((H, W, 3)); Z[..., 2] = 1; C[m] = rgb; G[m] = gl; Z[m] = nt; ix = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); C, G, Z = C[ix[0], ix[1]], G[ix[0], ix[1]], Z[ix[0], ix[1]]
    return dict(v=V @ repere.T, uv=UV, t=T, n=N @ repere.T), (np.clip(C, 0, 1), np.clip(G, .03, .95), Z * .5 + .5), round(100 * (M == 2).mean())
