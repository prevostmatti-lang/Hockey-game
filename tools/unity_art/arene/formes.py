"""Géométrie de la patinoire, un quart seulement (x et z positifs) : Unity le retourne pour les trois autres.
Repère d'Unity (x à droite, y en haut, z vers la cage), en mètres. Mêmes tailles que Rink.cs. Lu par arene.py."""
import numpy as np
HX, HZ, R = 13., 30., 8.5; CX, CZ = HX - R, HZ - R
ARC = R * np.pi / 2; LONG = CZ + ARC + CX  # un quart de tour de bande

def bord(t, g=0.):
    """t : place le long de la bande (0 au milieu du grand côté, LONG derrière la cage) ; g : recul vers les tribunes. -> points, direction vers les tribunes"""
    t = np.atleast_1d(np.asarray(t, float)); a = np.clip((t - CZ) / R, 0, np.pi / 2); n = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    p = np.stack([CX + 0 * t, 0 * t, np.minimum(t, CZ)], 1); p[:, 0] = np.where(t > CZ + ARC, CX - (t - CZ - ARC), CX)
    return p + n * (R + g), n

class Forme:
    """Faces à quatre côtés rangées par matière. uv en mètres."""
    def __init__(s): s.f = {}
    def pose(s, m, P, N, U):
        """P (k,4,3) sommets, N (k,4,3) normales, U (k,4,2)"""
        P, N, U = np.asarray(P, float), np.asarray(N, float), np.asarray(U, float)
        c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); d = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]); v = ((c + d) * N.mean(1)).sum(1) < 0
        for X in (P, N, U): X[v] = X[v][:, ::-1]  # face visible du côté de la normale (sens d'Unity)
        s.f.setdefault(m, []).append((P, N, U))
    def nappe(s, m, G, U, vers=None, doux=True, boucle=False):
        """Surface en quadrillage G (i,j,3), uv U (i,j,2) ; `vers` : côté visible (vecteur, ou point central à fuir)."""
        G = np.asarray(G, float); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1)
        if boucle: q = np.concatenate([G[:, -2:-1], G, G[:, 1:2]], 1); dv = (q[:, 2:] - q[:, :-2]) / 2
        n = np.cross(du, dv); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
        q = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, A.shape[2])
        P = q(G); N = q(n)
        if not doux: c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) + np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]); N = np.repeat((c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-12))[:, None], 4, 1)
        if vers is not None:
            w = np.broadcast_to(np.asarray(vers, float), G.shape); w = q(w)
            if (N * w).sum() < 0: N = -N
        s.pose(m, P, N, q(np.asarray(U, float)))
    def boite(s, m, c, d, axes=None, pas=1.):
        """Boîte de centre c, tailles d, axes (3,3) en lignes ; découpée tous les `pas` mètres pour la lumière."""
        c = np.asarray(c, float); d = np.asarray(d, float); A = np.eye(3) if axes is None else np.asarray(axes, float)
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3; ni, nj = max(1, int(np.ceil(d[i] / pas))), max(1, int(np.ceil(d[j] / pas)))
            a, b = np.meshgrid(np.linspace(-.5, .5, ni + 1) * d[i], np.linspace(-.5, .5, nj + 1) * d[j], indexing='ij')
            for g in (-1, 1): s.nappe(m, c + g * d[k] / 2 * A[k] + a[..., None] * A[i] + b[..., None] * A[j], np.stack([a, b], 2), g * A[k], doux=False)
    def tube(s, m, a, b, r, n=8, pas=1.5):
        a, b = np.asarray(a, float), np.asarray(b, float); l = np.linalg.norm(b - a); w = (b - a) / l; u = np.cross(w, [0, 1, 0] if abs(w[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(w, u)
        t = np.linspace(0, l, max(2, int(np.ceil(l / pas)) + 1)); q = np.linspace(0, 2 * np.pi, n + 1); o = np.cos(q)[:, None] * u + np.sin(q)[:, None] * v
        P = a + t[:, None, None] * w + r * o[None]; N = np.repeat(o[None], len(t), 0); U = np.stack(np.meshgrid(t, q * r, indexing='ij'), 2)
        k = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, A.shape[2]); s.pose(m, k(P), k(N), k(U))
    def profil(s, m, pts, t, doux=False, uv0=0., vers=None):
        """Profil (recul, hauteur) tiré le long de la bande."""
        pts = np.asarray(pts, float); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        G = np.stack([bord(t, g)[0] + [0, y, 0] for g, y in pts], 1); _, n = bord(t); L = t
        U = np.stack([np.repeat(L[:, None], len(pts), 1), np.repeat(l[None] + uv0, len(t), 0)], 2)
        if doux: return s.nappe(m, G, U, vers(n) if vers else None)
        for j in range(len(pts) - 1):
            e = pts[j + 1] - pts[j]; k = np.array([-e[1], e[0]]) / (np.hypot(*e) + 1e-9)  # à gauche du profil parcouru
            s.nappe(m, G[:, j:j + 2], U[:, j:j + 2], (n * k[0] + np.array([0, k[1], 0]))[:, None], doux=False)

def pas(a, b, d): return np.linspace(a, b, max(2, int(round((b - a) / d)) + 1))
def escalier(p, off):
    """Rink.Aisle : allées entre les blocs de sièges."""
    x, z = abs(p[0]), abs(p[2])
    if x > CX and z > CZ: a = np.arctan2(z - CZ, x - CX); return any(abs(a - k) * (R + off) < .62 for k in (.3, 1.27))
    return z <= CZ and (abs(z - 5) < .62 or abs(z - 14) < .62)
RANGS = [(1.9 + r * .85, .75 + r * .46) if r < 10 else (11.2 + (r - 10) * .85, 7.3 + (r - 10) * .6) for r in range(17)]

def siege():
    """Coque de siège en plastique moulé, vue de profil (recul, hauteur) puis tirée en largeur, bords arrondis et creux du dos."""
    prof = np.array([[-.02, .40], [.02, .425], [.10, .415], [.24, .40], [.33, .43], [.375, .52], [.40, .66], [.42, .78], [.425, .82], [.445, .815]]); w = np.array([-.225, -.205, -.11, 0, .11, .205, .225]); G = np.zeros((len(prof), len(w), 3))
    for i, (g, y) in enumerate(prof):
        coin = .82 if i in (0, len(prof) - 1) else .94 if i in (1, len(prof) - 2) else 1
        for j, x in enumerate(w): e = (abs(x) / .225)**3; G[i, j] = [x * coin, y - (e * .02 if i > 5 else -e * .025), g - (e * .035 if i > 4 else 0)]
    return G

def patinoire():
    F = Forme(); t = pas(0, LONG, .22)
    # ---- bandes : panneaux de plastique blanc, plinthe jaune en saillie, lisse bleue arrondie
    F.profil('jaune', [(-.012, 0), (-.012, .1), (-.012, .19), (-.004, .2), (0, .2)], t)
    F.profil('blanc', [(0, .2), (0, .38), (0, .6), (0, .82), (0, 1.0), (0, 1.03)], t)
    a = np.linspace(-.5, 1, 9) * np.pi; F.profil('bleu', [(0, 1.03), (-.012, 1.035)] + [(-.012 - .004 * np.sin(k), 1.035 + (i + 1) * .005) for i, k in enumerate(np.linspace(0, np.pi, 5))] + [(-.006, 1.078), (.004, 1.088), (.02, 1.092), (.1, 1.092), (.135, 1.09), (.145, 1.08), (.145, .95)], t, doux=False)
    F.profil('noir', [(.145, .95), (.145, .02)], t); F.profil('caoutchouc', [(.145, .02), (.8, .02), (1.9, .02)], t); F.profil('beton', [(1.9, .02), (1.9, .3), (1.9, .75)], t)
    ax = lambda p, n: np.stack([np.cross([0, 1, 0], n), [0, 1, 0], n])
    for s in np.arange(1.2, LONG, 2.4):  # joints entre panneaux, vis
        p, n = bord(s); p, n = p[0], n[0]; A = ax(p, n)
        F.boite('joint', p + [0, .515, 0] - n * .0125, (.006, 1.03, .003), A, .3)
        for o in (-1.12, -.56, .56, 1.12):
            q, m = bord(s + 1.2 + o, -.0005) if s + 1.2 + o < LONG else (None, None)
            if q is None: continue
            for y in (.055, .15, 1.012): F.boite('vis', q[0] + [0, y, 0] - m[0] * (.012 if y < .2 else 0), (.016, .016, .004), ax(q[0], m[0]), 1)
    # ---- vitres : panneaux de 12 mm, chants verts, montants en aluminium derrière, pinces
    vit = [0.] + list(np.arange(1.6, CZ - .5, 1.6)); vit = np.array(vit + list(np.linspace(CZ, CZ + ARC, 10)) + list(np.linspace(CZ + ARC, LONG, 4)[1:])); H0, H1 = 1.092, 2.9
    for a, b in zip(vit[:-1], vit[1:]):
        u = pas(a + .004, b - .004, .35 if b > CZ else 1.6); P, n = bord(u, .055); Q, _ = bord(u, .067)
        G = np.stack([P + [0, y, 0] for y in (H0, H1)], 1); U = np.stack([np.repeat(u[:, None], 2, 1), np.repeat([[0, H1 - H0]], len(u), 0)], 2); F.nappe('verre', G, U, -n[:, None])
        F.nappe('chant', np.stack([P + [0, H1, 0], Q + [0, H1, 0]], 1), U, np.array([0, 1., 0]))
        for k in (0, -1): F.nappe('chant', np.stack([np.stack([P[k] + [0, y, 0], Q[k] + [0, y, 0]]) for y in (H0, 1.7, 2.3, H1)]), np.zeros((4, 2, 2)), (P[k] - P[(k + 1) if k == 0 else -2]))
    for s in vit[1:-1]:
        p, n = bord(s, .1); p, n = p[0], n[0]; A = ax(p, n); F.boite('alu', p + [0, (H0 + H1 - .06) / 2, 0], (.045, H1 - H0 - .06, .05), A, .45)
        for y in (H0 + .03, 1.75, H1 - .12): F.boite('noir', p + [0, y, 0] - n * .045, (.055, .06, .012), A)
    # banc des joueurs et porte derrière la bande
    for z0, z1 in ((1.5, 9.5),): F.boite('siege', (HX + 1.25, .5, (z0 + z1) / 2), (.34, .05, z1 - z0), pas=.5); [F.boite('alu', (HX + 1.25, .25, z), (.3, .46, .05)) for z in np.arange(z0 + .3, z1, 1.5)]
    # ---- tribunes : gradins en béton, allées, nez de marche, sièges un par un
    G = siege(); places = []
    for r, (off, y) in enumerate(RANGS):
        L = bord(np.array([0, LONG]), off)[0]; bas = y - (.46 if r < 10 else .6) if r else .3; tt = pas(0, LONG, .5)
        F.profil('beton', [(off, max(.02, bas - .02)), (off, (y + bas) / 2), (off, y)], tt); F.profil('beton', [(off, y), (off + .4, y), (off + .85, y)], tt, uv0=.5)
        Ra = R + off; long = CZ + Ra * np.pi / 2 + CX; n = int(round(long / .56))
        for k in range(n):
            s = (k + .5) * long / n; tb = s if s < CZ else CZ + (s - CZ) * R / Ra if s < CZ + Ra * np.pi / 2 else LONG - (long - s); p, m = bord(tb, off + .3); p, m = p[0], m[0]; side = np.cross([0, 1, 0], m)
            if escalier(p, off): continue
            P = p + [0, y, 0] + G[..., :1] * side + G[..., 1:2] * np.array([0, 1., 0]) + G[..., 2:] * m; F.nappe('siege', P, np.stack([G[..., 0] + .3 * (k % 7), G[..., 1] + G[..., 2] + .2 * (r % 5)], 2), -m); places.append((*(p + [0, y, 0] + m * .2), np.arctan2(m[0], m[2]), r))
            if r < 12: F.boite('noir', p + [0, y + .2, 0] + m * .22, (.05, .4, .06), np.stack([side, [0, 1, 0], m]))
        # allées : demi-marche et nez jaune
        for s0 in [5., 14.] + [CZ + R * k for k in (.3, 1.27)]:
            p, m = bord(s0, off - .22); p, m = p[0], m[0]; A = ax(p, m)
            if r and r != 10: F.boite('beton', p + [0, bas + .115, 0], (1.16, .23, .44), A, .4); F.boite('nez', p + [0, bas + .232, 0] - m * .19, (1.16, .008, .05), A, .4)
            F.boite('nez', p + [0, y + .004, 0] + m * .25, (1.16, .008, .05), A, .4)
        if r in (0, 10):  # garde-corps
            q = pas(0, LONG, 1.6); P, m = bord(q, off - .04)
            for h in (.55, .95): [F.tube('alu', P[i] + [0, y + h, 0], P[i + 1] + [0, y + h, 0], .021, 7) for i in range(len(q) - 1)]
            [F.tube('alu', P[i] + [0, y, 0], P[i] + [0, y + .95, 0], .021, 7, .5) for i in range(len(q))]
    tt = pas(0, LONG, .7)
    F.profil('mur', [(10.3, 4.8), (10.3, 6.35)], tt); F.profil('noir', [(11.2, 6.35), (10.3, 6.35)], tt); F.profil('noir', [(11.13, 6.3), (11.13, 7.3)], tt); F.profil('mur', [(17.15, 10.8), (17.15, 12.5), (17.15, 14.3), (17.15, 16)], tt)
    # ---- plafond : tôle nervurée, pannes, fermes en tube, goussets, gaines, câbles
    g = np.stack(np.meshgrid(pas(0, 31, 1), pas(0, 48, 1), indexing='ij'), 2); F.nappe('toit', np.stack([g[..., 0], 16 - g[..., 0] * .02, g[..., 1]], 2), g, np.array([0, -1., 0]))
    for x in np.arange(1.5, 30, 3): F.boite('acier', (x, 15.75, 24), (.09, .2, 48), pas=2.)
    for z in (0, 8, 16, 24, 32, 40):
        for y in (15.45, 13.95): F.tube('acier', (0, y, z), (30, y, z), .085 if y > 15 else .075, 8, 1.)
        for i, x in enumerate(np.arange(0, 30, 1.5)):
            y0, y1 = (13.95, 15.45) if i % 2 else (15.45, 13.95); F.tube('acier', (x, y0, z), (x + 1.5, y1, z), .036, 6, 1.); F.boite('acier', (x, y0, z), (.34, .24, .014))
        for x in (0, 9, 18): F.tube('acier', (x, 13.95, z), (x + 3, 13.95, z + 8), .03, 6, 2.)
    c = np.array([12.4, 13.1]); q = np.linspace(0, 2 * np.pi, 17); zz = np.concatenate([[k, k + .02, k + .04, k + .06] for k in np.arange(0, 47, 1.2)]); rr = np.tile([.46, .475, .475, .46], len(zz) // 4)
    P = np.stack([c[0] + rr[:, None] * np.cos(q), c[1] + rr[:, None] * np.sin(q), np.repeat(zz[:, None], 17, 1)], 2); F.nappe('gaine', P, np.stack([np.repeat(zz[:, None], 17, 1), np.repeat(q[None] * .46, len(zz), 0)], 2), np.stack([np.cos(q), np.sin(q), 0 * q], 1)[None], boucle=True)
    for z in np.arange(2, 46, 3.6): F.boite('noir', (12.1, 12.72, z), (.5, .12, .28), np.array([[.8, .6, 0], [-.6, .8, 0], [0, 0, 1]])); [F.tube('acier', (12.4 + e, 13.1, z + 1), (12.4 + e, 15.6, z + 1), .008, 5, 3) for e in (-.47, .47)]
    F.boite('acier', (6, 14.35, 24), (.3, .06, 48), pas=2.)  # chemin de câbles
    for o in (-.08, 0, .07): F.tube('noir', (6 + o, 14.41, 0), (6 + o, 14.41, 48), .02, 5, 2.)
    F.tube('rouge', (1.2, 14.6, 0), (1.2, 14.6, 48), .04, 7, 2.); [F.tube('rouge', (1.2, 14.6, z), (1.2, 14.35, z), .015, 5) for z in np.arange(1.5, 47, 3)]
    # ---- projecteurs : boîtier à ailettes, façade de lentilles, câble et suspentes
    for z in LAMPES_Z:
        for x in LAMPES_X:
            F.boite('noir', (x, 13.6, z), (1.5, .07, .62), pas=.5); [F.boite('noir', (x + o, 13.68, z), (.02, .1, .56), pas=1) for o in np.arange(-.68, .7, .17)]
            for o in (-.37, .37): F.nappe('led', np.array([[[x + o + a * .34, 13.547, z + b * .27] for b in (-1, 1)] for a in (-1, 1)]), np.array([[[a, b] for b in (0, 1)] for a in (0, 1)]), np.array([0, -1., 0])); F.boite('acier', (x + o, 13.56, z), (.71, .02, .57), pas=1)
            for o in (-.6, .6): F.tube('acier', (x + o, 13.6, z), (x + o * 1.05, 15.6, z), .007, 5, 3)
            F.tube('noir', (x, 13.7, z), (x + .3, 14.4, z), .012, 5)
    return F, np.array(places)
LAMPES_X, LAMPES_Z = (3., 9.), (4., 12., 20., 28.)

def annonces():
    """Tour complet des panneaux de bande (texte à l'endroit partout) : même suite que Rink.cs."""
    F = Forme(); T = 4 * LONG; N = 380; k = np.arange(N); e = np.linspace(0, 1, 3)[None] ; s = (k[:, None] + e) / N * T
    def tour(s):  # départ (4.5, 30), dans le sens des aiguilles d'une montre
        s = np.mod(s, T); q = (s // (2 * LONG)).astype(int); u = np.mod(s, 2 * LONG); t = np.where(u < ARC + CZ, LONG - CX - u, 0); A = u - ARC - CZ
        p1, n1 = bord(np.clip(LONG - CX - u, 0, None)); p2, n2 = bord(np.clip(A, 0, None)); m = np.array([1, 1, -1]); w = (u > ARC + CZ)[:, None]; p = np.where(w, p2 * m, p1); n = np.where(w, n2 * m, n1); r = np.where(q % 2, -1, 1)[:, None] * np.array([1, 0, 1]); return p * r, n * r
    p, n = tour(s.ravel()); p = p.reshape(N, 3, 3); n = n.reshape(N, 3, 3); q = k % 36; x = np.where(q < 20, q / 20, (400 + (q - 20) * 102.5) / 2048); w = np.where(q < 20, .05, 102.5 / 2048); low = np.where(q < 20, 191, 921); Y = np.linspace(.225, .995, 5)
    for i in range(N):
        G = np.stack([p[i] - n[i] * .006 + [0, y, 0] for y in Y], 1); v = 1 - (low[i] - 190 * (Y - .225) / .77) / 1024; F.nappe('annonces', G, np.stack([np.repeat((x[i] + w[i] * e[0])[:, None], 5, 1), np.repeat(v[None], 3, 0)], 2), -n[i][:, None])
    return F
