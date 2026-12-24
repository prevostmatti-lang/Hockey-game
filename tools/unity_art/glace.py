"""Traces de patins et neige de la glace, 4 m x 4 m qui se répète sans raccord. python3 glace.py -> Resources/Art/glace.png
rouge et vert : pente de la surface ; bleu : blanc de la neige et des rayures. Lu par Assets/Shaders/Glace.hlsl."""
import os, numpy as np
from PIL import Image
N, M = 1024, 4.; S = N / M; g = np.random.default_rng(7); T = np.fft.fftfreq(N) * N
def pose(img, x, y, a):  # points répartis sur les 4 pixels voisins, avec retour de l'autre côté
    x = x * S; y = y * S; i = np.floor(x).astype(int); j = np.floor(y).astype(int); u, v = x - i, y - j
    for di, dj, w in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)): np.add.at(img, ((j + dj) % N, (i + di) % N), a * w)
def flou(img, r): k = np.exp(-2 * (np.pi * r / N)**2 * (T[:, None]**2 + T[None]**2)); return np.fft.ifft2(np.fft.fft2(img) * k).real
def nuage(r): q = flou(g.normal(size=(N, N)), r); return (q - q.mean()) / q.std()
def trait(img, x, y, a, l, courbe, f):
    n = int(l * S * 1.5); t = np.linspace(0, l, n); an = a + courbe * t; ds = l / n; pose(img, x + np.cumsum(np.cos(an)) * ds, y + np.cumsum(np.sin(an)) * ds, f * np.minimum(1, np.minimum(t, l - t) / (.12 * l)))
creux, neige = np.zeros((N, N)), np.zeros((N, N))
for _ in range(620): trait(creux, *g.uniform(0, M, 2), g.uniform(0, 6.28), g.uniform(.5, 5), g.normal(0, .22), g.uniform(.10, .55)**1.5)      # glisse : longues courbes
for _ in range(700): trait(creux, *g.uniform(0, M, 2), g.uniform(0, 6.28), g.uniform(.06, .5), g.normal(0, 1.5), g.uniform(.1, .5)**1.5)      # petites rayures
for _ in range(16):                                                                                                                           # freinages : traits serrés, neige poussée devant
    x, y = g.uniform(0, M, 2); a = g.uniform(0, 6.28); l = g.uniform(.12, .3); d = np.array([-np.sin(a), np.cos(a)])
    for k in range(26): o = d * g.uniform(0, .22); trait(creux, x + o[0], y + o[1], a + g.normal(0, .03), l * g.uniform(.6, 1.1), 0, g.uniform(.08, .3))
    q = g.normal(0, 1, (900, 2)) * [.10, .018]; b = d * .24; pose(neige, x + b[0] + np.cos(a) * (l / 2 + q[:, 0]) + d[0] * q[:, 1], y + b[1] + np.sin(a) * (l / 2 + q[:, 0]) + d[1] * q[:, 1], g.uniform(.1, .5, 900))
fin = flou(creux, .55); poudre = np.clip(nuage(26) * .5 + nuage(7) * .35 - .55, 0, 1) * np.clip(nuage(1.1) * .5 + .4, 0, 1)
blanc = np.clip(fin * 1.1 + flou(neige, .8) * .55 + poudre * .30, 0, 1); h = -fin * .9 + flou(neige, 1.2) * .5 + poudre * .25 + nuage(60) * .35 + nuage(18) * .06
gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
im = np.dstack([.5 - np.clip(gx, -.5, .5), .5 - np.clip(gy, -.5, .5), blanc])[::-1]  # l'image se lit de haut en bas, Unity de bas en haut
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../unity/Assets/Resources/Art/glace.png'); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(p, optimize=True); print(os.path.getsize(p) // 1024, 'Ko, blanc moyen', blanc.mean().round(3), 'pente', np.abs(gx).mean().round(4))
