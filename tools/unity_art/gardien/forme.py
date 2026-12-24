"""Maillages des pièces, en repère Unity local (mêmes origines et axes que dans Goalie.cs)."""
import numpy as np
def keys(x, *k):
    x = np.asarray(x, float); out = np.full_like(x, k[-1])
    for i in range(len(k) - 4, -1, -2):
        t = np.clip((x - k[i]) / (k[i + 2] - k[i]), 0, 1); out = np.where(x <= k[i + 2], k[i + 1] + (k[i + 3] - k[i + 1]) * t * t * (3 - 2 * t), out)
    return out
def rond(u, a, b, n):
    c, s = np.cos(u * 2 * np.pi), np.sin(u * 2 * np.pi); return a * np.sign(c) * abs(c)**(2 / n), b * np.sign(s) * abs(s)**(2 / n)
fin = lambda v, n=8: np.maximum(0, 1 - abs(2 * v - 1)**n)**(1 / n)
serre = lambda v: .5 - .5 * np.cos(v * np.pi)

class Piece:
    def __init__(s): s.V, s.UV, s.F, s.n = [], [], [], 0
    def add(s, v, uv, f, dehors=None):
        """dehors : point intérieur ; oriente les faces pour qu'elles regardent vers l'extérieur."""
        v, uv, f = np.asarray(v, float), np.asarray(uv, float), np.asarray(f, int)
        if dehors is not None:
            c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            if ((c - np.asarray(dehors)) * n).sum() < 0: f = f[:, ::-1]
        s.V.append(v); s.UV.append(uv); s.F.append(f + s.n); s.n += len(v); return s
    def nappe(s, f, nu, nv, uv, dehors=None, garde=None):
        """Surface f(u, v) (u fait le tour). uv(u, v, points) -> coordonnées de texture."""
        u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); p = np.stack(f(u, v), -1).reshape(-1, 3); i = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
        q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        if garde is not None: um, vm = (u[:-1, :-1] + u[1:, 1:]) / 2, (v[:-1, :-1] + v[1:, 1:]) / 2; q = q[garde(um, vm).ravel()]
        return s.add(p, uv(u.ravel(), v.ravel(), p), q, p.mean(0) if dehors is None else dehors)
    def tube(s, pts, r, uv, seg=6, ferme=False):
        P = np.asarray(pts, float).reshape(-1, 3); r = np.broadcast_to(r, len(P)); T = np.gradient(P, axis=0) if not ferme else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        n = np.cross(T[0], [0, 0, 1] if abs(T[0][2]) < .9 else [0, 1, 0]); n /= np.linalg.norm(n); V = []
        for p, t, q in zip(P, T, r):
            n = n - t * (n @ t); n /= np.linalg.norm(n); b = np.cross(t, n); a = np.arange(seg) * 2 * np.pi / seg; V.append(p + q * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * b))
        m = len(P); i = np.arange(m * seg).reshape(m, seg); j = np.roll(i, -1, 1); a, b = (i, j) if not ferme else (np.vstack([i, i[:1]]), np.vstack([j, j[:1]]))
        V = np.vstack(V); F = np.stack([a[:-1], b[:-1], b[1:], a[1:]], -1).reshape(-1, 4)
        if not ferme: F = np.vstack([F] + [[[k[0], k[x], k[x + 1], k[x + 1]] for x in range(1, seg - 1)] for k in (i[0][::-1], i[-1])])
        c = P[len(P) // 2]; n0 = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]])
        if n0 @ (V[F[0]].mean(0) - P[:2].mean(0)) < 0: F = F[:, ::-1]
        return s.add(V, np.broadcast_to(uv, (len(V), 2)), F)
    def boule(s, c, r, uv, seg=14, R=np.eye(3)):
        f = lambda u, v: tuple((np.stack([np.sin(v * np.pi) * np.cos(2 * np.pi * u) * r[0], np.cos(v * np.pi) * r[1], np.sin(v * np.pi) * np.sin(2 * np.pi * u) * r[2]], -1) @ R.T + c)[..., i] for i in range(3))
        return s.nappe(f, seg, seg // 2, uv if callable(uv) else lambda u, v, p: np.broadcast_to(uv, (len(p), 2)), c)
    def coussin(s, P, F, ring, zf, zb, uv, bord=.012, epais=None, dos=None):
        """Pièce rembourrée : face avant z = zf(x, y), tranche arrondie, dos z = zb(x, y). `ring` : contour ordonné."""
        P = np.asarray(P, float); front = np.column_stack([P, zf(P[:, 0], P[:, 1])]); s.add(front, uv(P[:, 0], P[:, 1]), F, front.mean(0) - [0, 0, 1])
        R = P[ring]; t = np.roll(R, -1, 0) - np.roll(R, 1, 0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
        if ((R - R.mean(0)) * n).sum() < 0: n = -n
        a, b = front[ring][:, 2], zb(R[:, 0], R[:, 1]); prof = [(0, 0, 0)] + [(bord * np.sin(q), bord * (1 - np.cos(q)), 0) for q in np.radians([22, 45, 67, 90])] + [(bord, bord, 1)] + [(bord * np.cos(q), bord * (1 - np.sin(q)), 1) for q in np.radians([30, 60, 90])]
        L, U, arc, prev = [], [], 0, None
        for o, dz, cote in prof:
            z = a - dz if not cote else b + dz; v = np.column_stack([R + n * o, z]); arc = arc + (0 if prev is None else np.linalg.norm(v - prev, axis=1).mean()); prev = v
            e = R + n * arc; L.append(np.vstack([v, v[:1]])); u = uv(e[:, 0], e[:, 1]); U.append(np.vstack([u, u[:1]]))
        m = len(ring) + 1; i = np.arange(len(L) * m).reshape(len(L), m); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); s.add(np.vstack(L), np.vstack(U), q, front.mean(0) - [0, 0, .03])
        d = np.column_stack([P, zb(P[:, 0], P[:, 1])]); s.add(d, (dos or uv)(P[:, 0], P[:, 1]), F, d.mean(0) + [0, 0, 1]); return s
    def fini(s, miroir=False):
        V, UV, F = np.vstack(s.V), np.vstack(s.UV), np.vstack(s.F)
        if miroir: V = V * [-1, 1, 1]; F = F[:, ::-1]
        T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ok = np.linalg.norm(n, axis=1) > 1e-12; T, n = T[ok], n[ok]
        _, w = np.unique(np.round(V * 1e5).astype(int), axis=0, return_inverse=True); w = w.ravel(); N = np.zeros((w.max() + 1, 3))
        for k in range(3): np.add.at(N, w[T[:, k]], n)
        N = N[w]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; q = dict(v=V, uv=UV, t=T, n=N)
        if hasattr(s, 'poids'): q.update(w=s.poids, os=s.os)
        return q

def grille(larg, y0, y1, r0, r1, nx, ny):
    """Rectangle aux coins ronds, de demi-largeur larg(y) : points, faces, contour."""
    y = y0 + (y1 - y0) * np.r_[0, np.sort(np.r_[serre(np.linspace(0, 1, ny - 1)[1:-1]) * .35 + np.linspace(0, 1, ny - 1)[1:-1] * .65, .012, .988]), 1]; ny = len(y) - 1
    w = larg(y); a, b = np.clip(1 - (y - y0) / r0, 0, 1), np.clip(1 - (y1 - y) / r1, 0, 1); w = w - r0 * (1 - np.sqrt(1 - a * a)) - r1 * (1 - np.sqrt(1 - b * b))
    g = np.linspace(-1, 1, nx + 1); g = np.sign(g) * abs(g)**.85; P = np.stack([(w[:, None] * g), np.repeat(y[:, None], nx + 1, 1)], -1).reshape(-1, 2); i = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1)
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return P, F, np.r_[i[0, :], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]

def disque(bord, centre, nr, nu):  # contour fermé -> anneaux autour du centre
    s = np.linspace(0, 1, nr + 1)[1:]; P = [np.array(centre)[None]] + [centre + (bord - centre) * q for q in s]; i = 1 + np.arange(nr * nu).reshape(nr, nu); j = np.roll(i, -1, 1)
    F = [[0, a, b, b] for a, b in zip(i[0], j[0])] + np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4).tolist(); return np.vstack(P), np.array(F), i[-1]
