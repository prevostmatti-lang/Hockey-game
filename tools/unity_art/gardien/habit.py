"""Maillot : dépliage, dessin (bandes, écusson, numéro), poids des os. Entrée maillot.npz (tenue.py), sortie habit.pkl + maillot.png/relief-maillot.png."""
import sys, pickle, numpy as np
from b import *; from corps import *; import corps; from cuir import *
DESSIN = getattr(corps, 'dessine', None)  # le joueur a le sien (../joueur/corps.py)
if not DESSIN: from pieces import etoile, SANS
from scipy import sparse
W_ = 2048; N_OS = ['pelvis', 'chest', 'upL', 'foreL', 'upR', 'foreR']
z = np.load(f'{OUT}/maillot.npz'); v, v0, f = z['v'], z['v0'], z['f']; nv = len(v)
tri = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); src = np.r_[np.arange(len(f)), np.arange(len(f))]; ok = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2]); tri, src = tri[ok], src[ok]
e = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0); M = sparse.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (nv, nv)).tocsr(); M = sparse.diags(1 / np.maximum(1, np.asarray(M.sum(1)).ravel())) @ M
liss = lambda q, n: q if n == 0 else liss(.5 * q + .5 * (M @ q), n - 1)
# ---------- poids des os ----------
dt = torso(v0); d = {n: bras(v0, n) for n in 'LR'}; w = np.zeros((nv, 6)); yb = (v0 - P['chest'][1]) @ C
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for i, n in enumerate('LR'):
    arm = 1 / (1 + np.exp(-(dt - d[n]) / .018)); ax = E[n] - S[n]; t = (v0 - S[n]) @ ax / (ax @ ax); arm = arm * sm(t, -.25, .45); fo = W[n] - E[n]; bis = norm(norm(ax) + norm(fo)); fore = sm((v0 - E[n]) @ bis, -.05, .05)
    w[:, 2 + 2 * i] = arm * (1 - fore); w[:, 3 + 2 * i] = arm * fore
rest = 1 - w.sum(1); ch = sm(yb[:, 1], -.06, .2); w[:, 0] = rest * (1 - ch); w[:, 1] = rest * ch; w = np.clip(liss(w, 10), 0, 1); w /= w.sum(1, keepdims=True)
# ---------- dépliage : devant, dos, manches en deux moitiés ----------
arm = np.where((d['L'] < dt) & (v0[:, 0] < 0), 1, np.where((d['R'] < dt) & (v0[:, 0] > 0), 2, 0)); lab = np.zeros(len(f), int)
c = v0[f].mean(1); nf = np.cross(v0[f[:, 1]] - v0[f[:, 0]], v0[f[:, 2]] - v0[f[:, 0]]); av = np.array([np.bincount(arm[q], minlength=3).argmax() for q in f]); cc = (c - P['chest'][1]) @ C
lab[av == 0] = np.where(cc[av == 0, 2] > .02, 0, 1)
for i, n in enumerate('LR'):
    k = av == i + 1; t = c[k]; up = norm(E[n] - S[n]); fo = norm(W[n] - E[n]); el = (t - E[n]) @ norm(up + fo) > 0; a = np.where(el[:, None], E[n] + ((t - E[n]) @ fo)[:, None] * fo, S[n] + ((t - S[n]) @ up)[:, None] * up); side = np.cross(up, fo); side = side if side[0] * (1 if n == 'R' else -1) > 0 else -side; lab[k] = 2 + 2 * i + (((t - a) @ side) > 0)
adj = {}
for q, t in enumerate(f):
    for i in range(4): adj.setdefault(tuple(sorted((t[i], t[(i + 1) % 4]))), []).append(q)
for _ in range(8):  # frontières régulières
    vote = np.zeros((len(f), 6))
    for q in adj.values():
        if len(q) == 2: vote[q[0], lab[q[1]]] += 1; vote[q[1], lab[q[0]]] += 1
    vote[np.arange(len(f)), lab] += 1.1; lab = vote.argmax(1)
reset(); o = mesh('M', v0, [tuple(dict.fromkeys(q)) for q in f]); me = o.data; me.uv_layers.new(name='UV'); poly = [tuple(p.vertices) for p in me.polygons]
seam = {k for k, q in adj.items() if len(q) == 2 and lab[q[0]] != lab[q[1]]}
for ed in me.edges: ed.use_seam = tuple(sorted(ed.vertices)) in seam
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.006); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.008); bpy.ops.object.mode_set(mode='OBJECT')
L = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', L); L = L.reshape(-1, 2); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
fl = np.repeat(np.arange(len(poly)), [len(p) for p in poly]); key = np.column_stack([li, np.round(L * 1e5).astype(int)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
VV, UVV = li[first], L[first]; T3 = []; st = np.r_[0, np.cumsum([len(p) for p in poly])]
for i in range(len(poly)):
    q = inv[st[i]:st[i + 1]][::-1]; T3 += [(q[0], q[k], q[k + 1]) for k in range(1, len(q) - 1)]
T3 = np.array(T3)
n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]); N = np.zeros_like(v)
for k in range(3): np.add.at(N, tri[:, k], n)
N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
creux = ((liss(v, 6) - v) * N).sum(1); creux -= liss(creux, 20)  # > 0 : fond d'un pli
print('maillot', len(VV), 'points', len(T3), 'triangles ; îlots', len(np.unique(lab)), 'remplissage', round(np.linalg.norm(np.cross(*(np.pad(UVV[T3[:, k]] - UVV[T3[:, 0]], ((0, 0), (0, 1))) for k in (1, 2))), axis=1).sum() / 2, 2))
pickle.dump(dict(v=v[VV], uv=UVV, t=T3, n=N[VV], w=w[VV], os=N_OS), open(f'{OUT}/habit.pkl', 'wb'))
# ---------- dessin : on calcule la couleur de chaque point de la planche d'après sa place sur le corps ----------
info = np.column_stack([v0, creux, np.column_stack([d['L'], d['R'], dt])]); R = np.full((W_, W_, info.shape[1]), np.nan, np.float32); LB = np.full((W_, W_), -1, np.int8)
xy = np.column_stack([UVV[:, 0], 1 - UVV[:, 1]]) * W_; fo_ = np.concatenate([[i] * (len(poly[i]) - 2) for i in range(len(poly))])
for q, i in zip(T3, fo_):
    a, b_, c_ = xy[q]; x0, y0 = np.floor(xy[q].min(0) - 2).astype(int).clip(0); x1, y1 = np.ceil(xy[q].max(0) + 3).astype(int).clip(0, W_); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); D = (b_[1] - c_[1]) * (a[0] - c_[0]) + (c_[0] - b_[0]) * (a[1] - c_[1])
    if abs(D) < 1e-9: continue
    s = ((b_[1] - c_[1]) * (X - c_[0]) + (c_[0] - b_[0]) * (Y - c_[1])) / D; t = ((c_[1] - a[1]) * (X - c_[0]) + (a[0] - c_[0]) * (Y - c_[1])) / D; u = 1 - s - t; into = (s >= -1e-4) & (t >= -1e-4) & (u >= -1e-4); near = (s > -.6) & (t > -.6) & (u > -.6) & (LB[y0:y1, x0:x1] == -1); k = into | near
    val = s[..., None] * info[VV[q[0]]] + t[..., None] * info[VV[q[1]]] + u[..., None] * info[VV[q[2]]]; R[y0:y1, x0:x1][k] = val[k]; LB[y0:y1, x0:x1][k] = np.where(into, lab[i], -2)[k]
m = LB != -1; p3 = R[m][:, :3].astype(float); cr = R[m][:, 3]; A = np.tile(ROUGE, (len(p3), 1)); hz = np.zeros(len(p3)); aa = lambda x, e=.0007: np.clip(x / e + .5, 0, 1)
def pose_(k, col): A[:] = A * (1 - k[:, None]) + np.array(col) * k[:, None]
yp = (p3 - P['pelvis'][1]) @ H; yc = (p3 - P['chest'][1]) @ C; la = np.where(LB[m] == -2, 0, 1); isarm = [(R[m][:, 4 + i] < R[m][:, 6]) & ((p3[:, 0] < 0) if i == 0 else (p3[:, 0] > 0)) for i in (0, 1)]
band = lambda x, a, b: aa(x - a) * aa(b - x)
corps_ = ~(isarm[0] | isarm[1])
def colle(im, cx, cy, large, av):  # image projetée à plat, sur la poitrine ou le dos
    im = np.asarray(im).astype(float) / 255; h_, w_ = im.shape[:2]; x = (yc[:, 0] - cx) / large * (-1 if av else 1) + .5; y = .5 - (yc[:, 1] - cy) / (large * h_ / w_); k = (x > 0) & (x < 1) & (y > 0) & (y < 1) & ((yc[:, 2] > .02) == av) & corps_
    from scipy.ndimage import map_coordinates; g = lambda c: map_coordinates(im[..., c], [y[k] * (h_ - 1), x[k] * (w_ - 1)], order=1); a = g(3)[:, None]; A[k] = A[k] * (1 - a) + np.stack([g(0), g(1), g(2)], -1) * a; hz[k] += a[:, 0]
def gardien():
    bas = yp[:, 1]
    for a, b_, col in ((-.2, -.035, NOIR), (-.035, -.02, BLANC), (.012, .075, BLANC), (.026, .061, NOIR)): pose_(band(bas, a, b_) * corps_, col)
    for i, n in enumerate('LR'):
        x = (p3 - E[n]) @ norm(W[n] - E[n]) / np.linalg.norm(W[n] - E[n])
        for a, b_, col in ((.2, .52, BLANC), (.27, .45, NOIR), (.84, 2, NOIR), (.8, .84, BLANC)): pose_(band(x, a, b_) * isarm[i], col)
    # empiècement d'épaules noir, passepoil blanc
    yk = np.minimum(yc[:, 1] - .418 + .04 * np.exp(-(yc[:, 0] / .07)**2) * (yc[:, 2] > 0), (.262 - abs(p3[:, 0])) * .9); pose_(aa(yk + .007), BLANC); pose_(aa(yk), NOIR)
    col_ = np.hypot(yc[:, 0] / 1.12, yc[:, 2] - .055 - .35 * (yc[:, 1] - .47)); pose_(aa(.118 - col_) * (yc[:, 1] > .43), BLANC); pose_(aa(.111 - col_) * (yc[:, 1] > .43), ROUGE)
    def ecusson():
        i = Image.new('RGBA', (900, 1000)); dr = ImageDraw.Draw(i); s = np.array([(450, 20), (640, 95), (860, 110), (850, 520), (740, 760), (450, 980), (160, 760), (50, 520), (40, 110), (260, 95)], float); g = lambda c: tuple(int(255 * q) for q in c) + (255,)
        for k, c_ in ((1, NOIR), (.94, BLANC), (.84, NOIR), (.78, ROUGE * .9)): dr.polygon([tuple(q) for q in (s - [450, 480]) * k + [450, 480]], fill=g(c_))
        e = etoile(BLANC).resize((500, 500)); i.alpha_composite(e, (200, 215)); return i
    colle(ecusson(), 0, .235, .17, True); colle(texte('30', SANS, 500, BLANC, NOIR, 22), 0, .23, .24, False); colle(texte('VISION', SANS, 200, BLANC), 0, .375, .2, False)
DESSIN(globals()) if DESSIN else gardien()
A *= np.clip(1 - 28 * cr, .72, 1.08)[:, None]
img = np.zeros((W_, W_, 3)); img[m] = A; hh = np.zeros((W_, W_)); hh[m] = hz * .0004; aire = lambda q: np.linalg.norm(np.cross(q[T3[:, 1]] - q[T3[:, 0]], q[T3[:, 2]] - q[T3[:, 0]]), axis=1); mm = np.sqrt(np.median(aire(np.pad(xy, ((0, 0), (0, 1))))) / np.median(aire(v0[VV])))
print('points par mètre', round(mm))
gx, gy = np.meshgrid(np.arange(W_) / mm, np.arange(W_) / mm); b1 = bruit((W_, W_), .035 * mm, 5) + .6 * bruit((W_, W_), .014 * mm, 9)
Z = hh + .00022 * np.maximum(0, np.sin(gx * 2 * np.pi / .0042) * np.sin(gy * 2 * np.pi / .0042)) + .0005 * nd.gaussian_filter(b1, .005 * mm)
idx = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); img = img[idx[0], idx[1]]
Nn = normale(Z, mm); Image.fromarray((np.clip(np.dstack([img, np.full((W_, W_), .2)]), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f'{OUT}/maillot.png'); Image.fromarray((Nn * 255 + .5).astype(np.uint8)).save(f'{OUT}/relief-maillot.png')
