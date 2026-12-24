"""Dessine l'équipement du gardien (jambière, bouclier, mitaine, crosse) : une planche 1024 x 1024 par équipe.
  python3 tools/unity_art/gear.py <dossier de sortie>"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
OUT = sys.argv[1]
S = 2  # suréchantillonnage
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
WHITE, OFF, DARK, FIRE = (240, 242, 245), (222, 226, 232), (26, 29, 36), (240, 122, 0)
TEAMS = {'red': ((206, 26, 36), (92, 12, 24)), 'blue': ((28, 88, 214), (12, 32, 78))}


def text(s, size, col, angle=0):
    f = ImageFont.truetype(FONT, size * S)
    b = f.getbbox(s)
    im = Image.new('RGBA', (b[2] - b[0] + 8, b[3] - b[1] + 8), col + (0,))
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), s, font=f, fill=col + (255,))
    im = im.transform((int(im.width + im.height * .2), im.height), Image.AFFINE, (1, .2, -im.height * .2, 0, 1, 0), Image.BICUBIC)
    return im.rotate(angle, expand=True, resample=Image.BICUBIC)


def shade(im, edge=.16, roll=()):
    """Bombé : bords plus sombres, plis horizontaux."""
    a = np.asarray(im.convert('RGB'), float)
    h, w = a.shape[:2]
    x = np.linspace(-1, 1, w)[None]; y = np.linspace(-1, 1, h)[:, None]
    k = 1 - edge * (np.abs(x) ** 6 + np.abs(y) ** 14)
    for r, d in roll:
        q = (np.linspace(0, 1, h)[:, None] - r) * h / (9 * S)
        k = k - d * np.exp(-q ** 2) + d * .45 * np.exp(-(q + 2.2) ** 2)
    n = np.random.default_rng(2).normal(0, 1.6, (h, w, 1))
    return Image.fromarray(np.clip(a * k[..., None] + n, 0, 255).astype('uint8'))


def panel(w, h, col=WHITE):
    im = Image.new('RGB', (w * S, h * S), col)
    d = ImageDraw.Draw(im)
    P = lambda *p: [(x * w * S, y * h * S) for x, y in p]
    return im, d, P


def stitch(d, pts, col=(150, 156, 166)):
    for a, b in zip(pts, pts[1:]):
        L = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) / (7 * S)))
        for i in range(L):
            p, q = i / L, (i + .55) / L
            d.line([(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p), (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)], fill=col, width=S)


def pad(main, trim):
    # vue de face, haut = cuisse, bas = pied, x = 0 : bord extérieur
    im, d, P = panel(320, 980)
    d.polygon(P((0, 0), (1, 0), (1, .055), (0, .15)), fill=main)
    d.polygon(P((0, .16), (1, .065), (1, .083), (0, .178)), fill=FIRE)
    d.polygon(P((0, .40), (1, .29), (1, .40), (0, .51)), fill=main)
    d.polygon(P((0, .52), (1, .41), (1, .43), (0, .54)), fill=trim)
    d.polygon(P((0, .66), (.62, .80), (1, .80), (1, .90), (.5, .90), (0, .78)), fill=main)
    d.polygon(P((0, .79), (.5, .91), (1, .91), (1, .925), (.48, .925), (0, .805)), fill=FIRE)
    d.rectangle([0, .94 * 980 * S, 320 * S, 980 * S], fill=trim)
    d.rectangle(P((0, 0), (.13, 1))[0] + P((0, 0), (.13, 1))[1], fill=None)
    for x in (.15, .9):
        d.line(P((x, 0), (x, 1)), fill=(186, 192, 202), width=2 * S)
        stitch(d, P((x + .02, 0), (x + .02, 1)))
    t = text('VISION', 50, trim, 90)
    im.paste(t, (int(.5 * 320 * S), int(.53 * 980 * S)), t)
    return shade(im, .2, [(.2, .16), (.27, .16), (.345, .16), (.62, .06), (.86, .1)])


def blocker(main, trim):
    im, d, P = panel(260, 480)
    d.polygon(P((0, 0), (1, 0), (1, .16), (0, .30)), fill=main)
    d.polygon(P((0, .315), (1, .175), (1, .205), (0, .345)), fill=FIRE)
    d.polygon(P((0, .72), (1, .58), (1, 1), (0, 1)), fill=main)
    d.polygon(P((0, .675), (1, .535), (1, .565), (0, .705)), fill=trim)
    for p in (((.07, .04), (.93, .04), (.93, .96), (.07, .96), (.07, .04)),): stitch(d, P(*p), (170, 176, 186))
    t = text('VISION', 38, trim, 16)
    im.paste(t, (int(.17 * 260 * S), int(.38 * 480 * S)), t)
    return shade(im, .22, [(.5, .05)])


def paddle(main, trim):
    im, d, P = panel(100, 660, main)
    d.rectangle([0, 0, 100 * S, .05 * 660 * S], fill=DARK)
    d.rectangle([0, .80 * 660 * S, 100 * S, .82 * 660 * S], fill=FIRE)
    d.rectangle([0, .83 * 660 * S, 100 * S, 660 * S], fill=WHITE)
    t = text('TÊTE HAUTE', 58, WHITE, -90)
    im.paste(t, ((100 * S - t.width) // 2, int(.10 * 660 * S)), t)
    return shade(im, .18)


def mitt(main, trim):
    # face de la mitaine gauche, vue du tireur : doigts en haut, pouce vers le corps, panier entre les deux
    im, d, P = panel(470, 480, WHITE)
    d.ellipse(P((.02, .02), (.98, .98))[0] + P((.02, .02), (.98, .98))[1], fill=main)
    d.ellipse(P((.10, .09), (.90, .90))[0] + P((.10, .09), (.90, .90))[1], fill=(38, 41, 50))
    for r in (.30, .23, .16):
        d.ellipse(P((.5 - r, .52 - r), (.5 + r, .52 + r))[0] + P((.5 - r, .52 - r), (.5 + r, .52 + r))[1], outline=(62, 67, 80), width=3 * S)
    # panier : lacets croisés entre pouce et index
    for i in range(7):
        a = .30 + i * .066
        d.line(P((a, .07), (a + .03, .36)), fill=(214, 218, 226), width=5 * S)
        d.line(P((.27 + i * .01, .09 + i * .044), (.74 - i * .01, .09 + i * .044)), fill=(214, 218, 226), width=4 * S)
    d.rectangle(P((.2, .86), (.8, 1))[0] + P((.2, .86), (.8, 1))[1], fill=WHITE)
    return shade(im, .1)


for team, (main, trim) in TEAMS.items():
    out = Image.new('RGB', (1024 * S, 1024 * S), WHITE)
    for f, at in ((pad, (0, 0)), (blocker, (336, 0)), (paddle, (612, 0)), (mitt, (336, 500))):
        im = f(main, trim)
        # débord d'un pixel de chaque côté : pas de liseré blanc sur les arêtes
        big = im.resize((im.width + 12 * S, im.height + 12 * S)); out.paste(big, (at[0] * S, at[1] * S)); out.paste(im, ((at[0] + 6) * S, (at[1] + 6) * S))
    out.resize((1024, 1024), Image.LANCZOS).save(f'{OUT}/gear-{team}.png')
    # écusson adverse : bouclier et étoile
    c = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    sh = lambda k: [(256 + (x - 256) * k, 250 + (y - 250) * k) for x, y in ((70, 60), (256, 30), (442, 60), (430, 290), (256, 490), (82, 290))]
    d.polygon(sh(1), fill=(255, 255, 255, 255)); d.polygon(sh(.92), fill=trim + (255,)); d.polygon(sh(.8), fill=(255, 255, 255, 255)); d.polygon(sh(.75), fill=main + (255,))
    st = [(256 + r * np.sin(i * np.pi / 5), 240 - r * np.cos(i * np.pi / 5)) for i in range(10) for r in [130 if i % 2 == 0 else 54]]
    d.polygon(st, fill=(255, 255, 255, 255)); c.save(f'{OUT}/crest-{team}.png')
