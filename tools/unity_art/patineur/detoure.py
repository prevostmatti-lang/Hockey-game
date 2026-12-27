"""Découpe un objet d'une planche à fond gris pour le générateur 3D : python detoure.py planche.png x0,y0,x1,y1 sortie.png"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
i = Image.open(sys.argv[1]).convert('RGB').crop([int(v) for v in sys.argv[2].split(',')]); k = 960 / max(i.size); i = i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS); w = Image.new('RGB', (1024, 1024), i.getpixel((2, 2))); w.paste(i, ((1024 - i.width) // 2, (1024 - i.height) // 2))
a = np.asarray(w).astype(float); m = abs(a - a[2, 2]).max(-1) < 14; L, _ = nd.label(m); al = L != L[2, 2]; L, n = nd.label(al); al = L == 1 + np.argmax(nd.sum(al, L, range(1, n + 1)))
al = nd.gaussian_filter(nd.binary_erosion(al, iterations=2).astype(float), 1); Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8), 'RGBA').save(sys.argv[3])
