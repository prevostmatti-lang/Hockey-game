"""Usure des bandes et des vitres -> Resources/Art/usure.png (se répète). Rouge : marques noires de palets et de crosses ; vert : rayures ; bleu : poussière, traces de mains, buée."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = np.random.default_rng(5); W, H = 2048, 1024; S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../unity/Assets/Resources/Art/usure.png')
def tour(f): f(0); f(-W); f(W)  # déborde d'un bord sur l'autre
noir, raies = (Image.new('L', (W, H)) for _ in 'ab'); dn, dr = ImageDraw.Draw(noir), ImageDraw.Draw(raies)
for _ in range(70):  # palets : un trait gras court, plus noir au début, souvent presque horizontal, surtout en bas
    x, y, l, a, v = R.uniform(0, W), H * (1 - R.beta(1.3, 3.2)), R.gamma(2, 28), R.normal(0, .35), R.uniform(50, 230); w = R.uniform(3, 12)
    for k in np.linspace(0, 1, 14): tour(lambda o: dn.ellipse([o + x + l * k * np.cos(a) - w * (1 - .6 * k), y + l * k * np.sin(a) - w * .45, o + x + l * k * np.cos(a) + w * (1 - .6 * k), y + l * k * np.sin(a) + w * .45], fill=int(v * (1 - .7 * k))))
for _ in range(520):  # crosses, casques, patins
    x, y, l, a = R.uniform(0, W), H * (1 - R.beta(1.1, 2.2)), R.gamma(1.6, 60), R.normal(0, .5) + (np.pi / 2 if R.random() < .2 else 0); c = R.normal(0, .12); p = [(x + l * k * np.cos(a + c * k), y + l * k * np.sin(a + c * k)) for k in np.linspace(0, 1, 9)]
    v = int(R.uniform(30, 170)); d = dr if R.random() < .82 else dn; tour(lambda o: d.line([(o + q[0], q[1]) for q in p], fill=v if d is dr else v // 2, width=int(R.integers(1, 3))))
n = np.zeros((H, W)); f = np.fft.fftfreq(W)[None] ** 2 + np.fft.fftfreq(H)[:, None] ** 2
for e, k in ((1.5, .7), (1.0, .3)): g = np.fft.ifft2(np.fft.fft2(R.normal(size=(H, W))) / (f + 1e-5) ** (e / 2)).real; n += k * (g - g.mean()) / g.std()
bas = np.linspace(0, 1, H)[:, None] ** 2; sale = (.32 + .16 * n + .35 * bas).clip(0, 1)
flou = lambda i, r: np.asarray(i.filter(ImageFilter.GaussianBlur(r))) / 255.
grain = (.75 + .25 * R.random((H, W))); Image.fromarray((np.dstack([flou(noir, 1.2) * grain, flou(raies, .7), sale]).clip(0, 1) * 255).astype(np.uint8)).save(S)
