"""Atelier « cuir » : on dessine des panneaux à plat (en mètres) ; on obtient couleur, relief (coutures, rembourrage, grain) et brillance."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from skimage.measure import find_contours
SS = 2
hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
ROUGE, BLANC, NOIR, BORDEAUX, GRIS = map(hexa, ('b3121d', 'e6e6e2', '17181c', '4a0a12', '8b9097'))

def bruit(shape, taille, graine, octaves=3):  # taches douces, moyenne 0
    r = np.random.default_rng(graine); out = np.zeros(shape); a = 1
    for _ in range(octaves):
        n = [max(2, int(round(s / taille)) + 2) for s in shape]; q = nd.zoom(r.normal(size=n), [s / (m - 1) for s, m in zip(shape, n)], order=3)[:shape[0], :shape[1]]
        out[:q.shape[0], :q.shape[1]] += a * q; a *= .5; taille = max(2, taille / 2)
    return out / 1.4

class Toile:
    """x vers la droite, y vers le haut, origine au point (x0, y0)."""
    def __init__(s, x0, y0, x1, y1, ppm=2000, fond=BLANC, brillance=.42):
        s.x0, s.y1, s.ppm = x0, y1, ppm; s.k = ppm * SS; s.w, s.h = round((x1 - x0) * ppm), round((y1 - y0) * ppm); s.W, s.H = s.w * SS, s.h * SS
        s.lab = np.zeros((s.H, s.W), np.int16); s.col = [fond]; s.puff = [.0]; s.glo = [brillance]; s.fil = [None]; s.traits = []; s.images = []; s.reliefs = []; s.coutures = []; s.grain = 1
    def px(s, p): return [((x - s.x0) * s.k, (s.y1 - y) * s.k) for x, y in p]
    def masque(s, poly):
        i = Image.new('L', (s.W, s.H)); ImageDraw.Draw(i).polygon(s.px(poly), fill=255); return np.asarray(i) > 0
    def panneau(s, poly, col, puff=.0022, brillance=.42, fil='auto', dans=None):
        m = poly if isinstance(poly, np.ndarray) and poly.dtype == bool else s.masque(poly)
        if dans is not None: m = m & dans
        s.lab[m] = len(s.col); s.col.append(np.array(col)); s.puff.append(puff); s.glo.append(brillance); s.fil.append(fil); return m
    def trait(s, pts, large, col, haut=.0012, brillance=.4, dans=None): s.traits.append((pts, large, col, haut, brillance, dans))
    def couture(s, pts, col=GRIS, double=False): s.coutures.append((pts, col, double))
    def relief(s, f): s.reliefs.append(f)  # f(x, y) -> hauteur en mètres
    def image(s, rgba, cx, cy, large, tourne=0, haut=.0006): s.images.append((rgba, cx, cy, large, tourne, haut))
    def rendu(s, usure=1, graine=1, marques=0):
        k = s.k; C = np.array(s.col)[s.lab]; G = np.array(s.glo)[s.lab]; Z = np.zeros((s.H, s.W)); D = np.full((s.H, s.W), 1.0)
        pts = []
        for i in range(len(s.col)):
            m = s.lab == i
            if not m.any(): continue
            d = nd.distance_transform_edt(np.pad(m, 1, mode='edge'))[1:-1, 1:-1] / k; D[m] = d[m]
            Z[m] += (s.puff[i] * (1 - np.exp(-d / .007)))[m]
            if s.fil[i] is not None:
                f = s.fil[i]; c = s.col[i]; f = (c * .55 if c.mean() > .5 else np.clip(c * 1.5 + .22, 0, 1)) if isinstance(f, str) else f
                for q in find_contours(np.where(m, d, 0), .0038): pts.append((q, f))
        Z -= .0016 * np.exp(-(D / .0011)**2); C = C * (1 - .55 * np.exp(-(D / .0009)**2))[..., None]  # couture en creux
        for p, col, double in s.coutures:
            i = Image.new('L', (s.W, s.H)); ImageDraw.Draw(i).line(s.px(p), fill=255, width=2); d = nd.distance_transform_edt(np.asarray(i) == 0) / k; Z -= .0022 * np.exp(-(d / .0022)**2); C = C * (1 - .3 * np.exp(-(d / .0016)**2))[..., None]
            q = np.array(s.px(p))[:, ::-1]; n = np.gradient(q, axis=0); n = np.stack([-n[:, 1], n[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            for o in ((-.004, .004) if double else (.004,)): pts.append((q + n * o * k, col))
        # points de couture
        il = Image.new('L', (s.W, s.H)); dr = ImageDraw.Draw(il); fc = Image.new('RGB', (s.W, s.H)); df = ImageDraw.Draw(fc)
        for q, f in pts:
            L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
            for a in np.arange(0, L[-1] - .0032 * k, .0046 * k):
                p = [(np.interp(t, L, q[:, 1]), np.interp(t, L, q[:, 0])) for t in (a, a + .0016 * k, a + .0032 * k)]
                dr.line(p, fill=255, width=max(2, round(.0011 * k))); df.line(p, fill=tuple(int(255 * v) for v in f), width=max(3, round(.0016 * k)))
        st = nd.gaussian_filter(np.asarray(il) / 255., .8); Z += .0007 * st - .0005 * nd.gaussian_filter(st, .0016 * k); C = C * (1 - st[..., None]) + np.asarray(fc) / 255. * st[..., None]
        for p, large, col, haut, bri, dans in s.traits:
            i = Image.new('L', (s.W, s.H)); ImageDraw.Draw(i).line(s.px(p), fill=255, width=max(1, round(large * k)), joint='curve'); m = np.asarray(i) > 0
            if dans is not None: m = m & dans
            d = nd.distance_transform_edt(m) / k / (large / 2); m = d > 0; Z[m] += haut * np.sqrt(np.clip(1 - (1 - d[m])**2, 0, 1)); C[m] = np.array(col) * (.72 + .28 * np.clip(d[m] * 2, 0, 1))[:, None]; G[m] = bri
        for im, cx, cy, large, tour, haut in s.images:
            w = round(large * k); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).rotate(tour, expand=True, resample=Image.BICUBIC); a = np.asarray(im).astype(float) / 255
            x, y = s.px([(cx, cy)])[0]; x, y = round(x - im.width / 2), round(y - im.height / 2); x0, y0, x1, y1 = max(0, x), max(0, y), min(s.W, x + im.width), min(s.H, y + im.height); a = a[y0 - y:y1 - y, x0 - x:x1 - x]
            al = a[..., 3:]; C[y0:y1, x0:x1] = C[y0:y1, x0:x1] * (1 - al) + a[..., :3] * al; Z[y0:y1, x0:x1] += haut * nd.gaussian_filter(al[..., 0], 1.2)
        gx, gy = np.meshgrid(s.x0 + (np.arange(s.W) + .5) / k, s.y1 - (np.arange(s.H) + .5) / k)
        for f in s.reliefs: Z += f(gx, gy)
        # grain du cuir, nuances, salissures dans les coutures, traces noires de palets
        r = np.random.default_rng(graine); Z += s.grain * .00006 * nd.gaussian_filter(r.normal(size=Z.shape), 1.1) * 3
        n = bruit(Z.shape, .09 * k, graine + 1); C = C * (1 + .03 * usure * n)[..., None]; sale = np.clip(.5 + .5 * bruit(Z.shape, .05 * k, graine + 2), 0, 1) * np.exp(-D / .006)
        C = C * (1 - .16 * usure * sale[..., None]); G = G - .04 * usure * np.clip(bruit(Z.shape, .03 * k, graine + 3), 0, 1)
        if getattr(s, 'peint', None): s.peint(C, G, gx, gy)
        for _ in range(marques):
            x, y = r.uniform(.12, .88) * s.W, r.uniform(.06, .94) * s.H; a = r.uniform(-.5, .5) + (np.pi / 2 if r.random() < .3 else 0); l, e = r.uniform(.012, .05) * k, r.uniform(.002, .006) * k
            X = np.arange(max(0, int(x - 3 * l)), min(s.W, int(x + 3 * l))); Y = np.arange(max(0, int(y - 3 * l)), min(s.H, int(y + 3 * l))); X, Y = np.meshgrid(X, Y)
            u, v = (X - x) * np.cos(a) + (Y - y) * np.sin(a), -(X - x) * np.sin(a) + (Y - y) * np.cos(a); t = r.uniform(.18, .5) * np.exp(-(u / l)**4 - (v / e)**2) * (.55 + .45 * np.sin(v / e * 7 + r.uniform(0, 6)))
            C[Y, X] = C[Y, X] * (1 - t[..., None]) + .1 * t[..., None]
        B = lambda q: q.reshape(s.h, SS, s.w, SS, -1).mean((1, 3)); return np.clip(B(C), 0, 1), B(Z)[..., 0], np.clip(B(G), .05, .95)[..., 0]
    def uv(s, x, y): return np.stack([(np.asarray(x) - s.x0) * s.ppm / s.w, 1 - (s.y1 - np.asarray(y)) * s.ppm / s.h], -1)

def normale(Z, ppm, force=1):
    gy, gx = np.gradient(Z * ppm * force); n = np.stack([-gx, gy, np.ones_like(Z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5

def texte(t, police, taille, col, contour=None, e=0):
    from PIL import ImageFont
    f = ImageFont.truetype(police, taille); b = f.getbbox(t, stroke_width=e); i = Image.new('RGBA', (b[2] - b[0] + 8, b[3] - b[1] + 8)); c = lambda q: tuple(int(255 * v) for v in q) + (255,)
    ImageDraw.Draw(i).text((4 - b[0], 4 - b[1]), t, font=f, fill=c(col), stroke_width=e, stroke_fill=c(contour) if contour is not None else None); return i
