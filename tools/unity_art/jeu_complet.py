"""Gardien du jeu complet (three.js) à partir de celui de l'essai Unity : pièces, images allégées, version bleue.
python3 tools/unity_art/jeu_complet.py   (depuis la racine du dépôt ; demande numpy et Pillow)"""
import json, struct
import numpy as np
from PIL import Image

R, OUT = 'unity/Assets/Resources/', 'assets/models/'


def load(f):
    b = open(f'{R}Models/{f}.bytes', 'rb').read()
    n = struct.unpack('<i', b[:4])[0]
    return json.loads(b[4:4 + n]), b[4 + n:]


head, data = load('gardien')
head['joints'] = load('goalie')[0]['joints']
h = json.dumps(head, separators=(',', ':')).encode()
h += b' ' * (-(4 + len(h)) % 4)  # données alignées
open(OUT + 'gardien.bin', 'wb').write(struct.pack('<i', len(h)) + h + data)


def blue(rgb):
    """Le rouge de l'équipe devient bleu ; la peau, le cuir et les gris ne bougent pas."""
    hsv = np.asarray(Image.fromarray(rgb).convert('HSV')).astype(int)
    H, S = hsv[..., 0], hsv[..., 1]
    k = np.clip((S - 120) / 50, 0, 1) * ((H < 9) | (H > 235))  # rouge franc seulement
    out = hsv.copy()
    out[..., 0] = 156
    b = np.asarray(Image.fromarray(out.astype('uint8'), 'HSV').convert('RGB'))
    return (rgb * (1 - k[..., None]) + b * k[..., None]).astype('uint8')


for name, size in (('gardien', 2048), ('maillot', 1024)):
    im = np.asarray(Image.open(f'{R}Art/{name}.png'))
    for team, rgb in (('red', im[..., :3]), ('blue', blue(im[..., :3]))):
        Image.fromarray(rgb).resize((size, size), Image.LANCZOS).save(f'{OUT}{name}-{team}.webp', quality=82, method=6)
    Image.fromarray(255 - im[..., 3]).convert('RGB').resize((512, 512), Image.LANCZOS).save(f'{OUT}{name}-mat.webp', quality=80, method=6)  # aspect mat (vert), lu par three.js
    Image.open(f'{R}Art/{name}-relief.png').resize((1024, 1024), Image.LANCZOS).save(f'{OUT}{name}-relief.webp', quality=82, method=6)
