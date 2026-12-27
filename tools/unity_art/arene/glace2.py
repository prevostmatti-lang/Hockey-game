"""Images de la glace. python3 glace2.py -> $SORTIE/lignes.png (peinture sous la glace, un quart), givre.png (relief xy, rugosité, neige ; 4 m x 4 m sans raccord), coeur.png (nuances dans l'épaisseur, 11 m)."""
import os, sys, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
O = os.environ['SORTIE']; g = np.random.default_rng(11)
def flou(img, r, N=None):
    N = img.shape[0]; T = np.fft.fftfreq(N) * N; k = np.exp(-2 * (np.pi * r / N)**2 * (T[:, None]**2 + T[None]**2)); return np.fft.ifft2(np.fft.fft2(img) * k).real
def nuage(N, r, g=g): q = flou(g.normal(size=(N, N)), r); return (q - q.mean()) / q.std()
def lignes():
    S = 4096 / 30; W, H = int(13 * S), 4096; x, z = np.meshgrid((np.arange(W) + .5) / S, (np.arange(H) + .5) / S); im = np.full((H, W, 3), [236, 240, 244], float)
    r2 = np.random.default_rng(3); tr = np.kron(r2.normal(size=(H // 8 + 1, W // 8 + 1)), np.ones((8, 8)))[:H, :W] * .0011  # bord de peinture au pinceau : tremble d'un millimètre
    def pose(f, c, voile=.93): k = np.clip(.5 - (f + tr) * S, 0, 1)[..., None] * voile; im[:] = im * (1 - k) + np.array(c, float) * k
    rect = lambda a, b, c, d: np.maximum(np.maximum(a - x, x - b), np.maximum(c - z, z - d))
    def rond(cx, cz, a, b, demi=0): d = np.hypot(x - cx, z - cz); f = d - b; f = np.maximum(f, a - d) if a > 0 else f; return np.maximum(f, (z - cz) * demi) if demi else f
    rouge, bleu, zone = (196, 28, 40), (22, 62, 160), (112, 176, 222)
    pose(rond(0, 26, 0, 1.8, 1), zone, .9); pose(rond(0, 26, 1.75, 1.8, 1), rouge); pose(rect(-1, 13, 25.975, 26.025), rouge); pose(rect(-1, 14, 7.35, 7.65), bleu)
    pose(rond(7, 20, 4.45, 4.5), rouge); pose(rond(7, 20, 0, .3), rouge); pose(rond(7, 6, 0, .3), rouge)
    for a in (-1, 1):
        for b in (-1, 1):
            X, Z = 7 + a * .6, 20 + b * .35; pose(rect(min(X, X + a * .9), max(X, X + a * .9), Z - .025, Z + .025), rouge); pose(rect(X - .025, X + .025, min(Z, Z + b * 1.2), max(Z, Z + b * 1.2)), rouge)
            e = 7 + a * 4.5; pose(rect(e - .6 * (a < 0), e + .6 * (a > 0), 20 + b * .85 - .025, 20 + b * .85 + .025), rouge)
    pose(rect(-1, 14, -1, .15), rouge); pose(rond(0, 0, 4.45, 4.5), bleu)
    Image.fromarray(im[::-1].round().astype(np.uint8)).save(f'{O}/lignes.png')
def givre(N=2048, M=4.):
    S = N / M
    def pose(img, x, y, a):
        x, y = x * S, y * S; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j
        for di, dj, w in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)): np.add.at(img, ((j + dj) % N, (i + di) % N), a * w)
    def trait(imgs, x, y, a, l, courbe, f, d=0.):
        n = int(l * S * 1.6); t = np.linspace(0, l, n); an = a + courbe * t; ds = l / n; X, Y = x + np.cumsum(np.cos(an)) * ds, y + np.cumsum(np.sin(an)) * ds; k = f * np.minimum(1, np.minimum(t, l - t) / (.2 * l)) * (.75 + .25 * np.sin(t * g.uniform(3, 14) + g.uniform(0, 6)))
        if d: pose(imgs[0], X - np.sin(an) * d, Y + np.cos(an) * d, k); pose(imgs[0], X + np.sin(an) * d, Y - np.cos(an) * d, k)  # les deux carres d'une lame
        else: pose(imgs[0], X, Y, k)
        if f > .35: q = g.random(n) < .5; pose(imgs[1], X[q] + g.normal(0, .004, q.sum()), Y[q] + g.normal(0, .004, q.sum()), k[q] * .5)
    cr, ne = np.zeros((N, N)), np.zeros((N, N)); P = (cr, ne); U = g.uniform
    for _ in range(420): trait(P, *U(0, M, 2), U(0, 6.28), U(.8, 6), g.normal(0, .18), U(.05, .5)**1.6)            # glisse, à peine marquée
    for _ in range(90): trait(P, *U(0, M, 2), U(0, 6.28), U(.8, 3.5), g.normal(0, .35), U(.35, .9)**1.3, .0016)       # carres appuyées : double trait
    for _ in range(900): trait(P, *U(0, M, 2), U(0, 6.28), U(.03, .35), g.normal(0, 2.), U(.06, .4)**1.6)           # petites rayures
    for _ in range(7):                                                                                               # freinages
        x, y = U(0, M, 2); a = U(0, 6.28); l = U(.2, .42); d = np.array([-np.sin(a), np.cos(a)])
        for k in range(46): o = d * U(0, .16); trait(P, x + o[0], y + o[1], a + g.normal(0, .02), l * U(.5, 1.05), g.normal(0, .25), U(.05, .25))
        q = g.normal(0, 1, (2600, 2)) * [.12, .014]; b = d * .18; pose(ne, x + b[0] + np.cos(a) * (l / 2 + q[:, 0]) + d[0] * q[:, 1], y + b[1] + np.sin(a) * (l / 2 + q[:, 0]) + d[1] * q[:, 1], U(.05, .35, 2600))
    fin = flou(cr, .7); large = flou(cr, 2.2); grain = nuage(N, .8); amas = np.clip(nuage(N, 70) * .5 + nuage(N, 22) * .35 - .35, 0, 1.2); poudre = amas * np.clip(grain * .45 + .35, 0, 1.3)
    neige = np.clip(flou(ne, .9) * .7 + poudre * .5 + large * .35 + fin * .5, 0, 1)
    h = -fin * 1.0 + flou(ne, 1.3) * .8 + poudre * .35 + nuage(N, 130) * 1.6 + nuage(N, 38) * .22 + nuage(N, 9) * .02  # creux, neige, et légères ondulations de la surfaceuse
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    rug = np.clip(.10 + .05 * nuage(N, 90) + .025 * nuage(N, 14) + .55 * large + .5 * poudre + .6 * flou(ne, 1.5), .03, 1)
    im = np.dstack([.5 - np.clip(gx, -.5, .5), .5 - np.clip(gy, -.5, .5), rug, neige])[::-1]; Image.fromarray((im * 255 + .5).astype(np.uint8), 'RGBA').save(f'{O}/givre.png')
    print('pente', np.abs(gx).mean().round(4), 'rugosité', rug.mean().round(3), 'neige', neige.mean().round(3))
def coeur(N=1024):
    r = np.random.default_rng(5); a = nuage(N, 60, r) * .5 + nuage(N, 20, r) * .3 + nuage(N, 6, r) * .2; b = np.clip(nuage(N, 1.2, r) - 2.1, 0, 1) * 1.3; f = 1 - np.abs(nuage(N, 26, r)); f = np.clip((f - .93) * 9, 0, 1) * np.clip(nuage(N, 50, r), 0, 1)
    im = np.dstack([np.clip(.5 + a * .16, 0, 1), np.clip(flou(b, .8), 0, 1), np.clip(flou(f, .8), 0, 1)]); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(f'{O}/coeur.png')  # nuance, bulles, fêlures
if __name__ == '__main__':
    os.makedirs(O, exist_ok=True); lignes(); givre(); coeur()
