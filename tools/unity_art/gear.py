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


# contour de la mitaine gauche en mètres (x vers le pouce, y vers les doigts) : le même que Goalie.MittEdge
MITT = [(.080, -.105), (.128, -.045), (.152, .035), (.150, .105), (.128, .150), (.118, .205), (.060, .248), (-.030, .240), (-.110, .200), (-.158, .125), (-.170, .035), (-.145, -.050), (-.085, -.105)]


def spline(pts, n=14):
    out = []
    for i in range(len(pts)):
        a, b, c, d = (np.array(pts[(i + k) % len(pts)], float) for k in (-1, 0, 1, 2))
        for q in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q ** 3))
    return np.array(out)


def mitt(main, trim):
    """Paume de la mitaine, vue du tireur : cuir clair, doigts et pouce rembourrés, panier lacé entre pouce et index."""
    W, H = 470, 480
    im = Image.new('RGB', (W * S, H * S), main)
    d = ImageDraw.Draw(im)
    Q = lambda pts: [((.5 - x / .40) * W * S, (.27 - y) / .40 * H * S) for x, y in pts]
    edge, mid = spline(MITT), np.array([.0, .06])
    inset = lambda k: mid + (edge - mid) * k
    d.polygon(Q(inset(.93)), fill=trim)
    d.polygon(Q(inset(.90)), fill=OFF)
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).polygon(Q(inset(.90)), fill=255)
    art = im.copy(); a = ImageDraw.Draw(art)
    # doigts (côté extérieur) et pouce : panneaux de couleur, coutures entre les doigts
    a.polygon(Q([(-.045, .26), (-.03, .12), (-.055, .02), (-.075, -.12), (-.3, -.12), (-.3, .26)]), fill=main)
    a.line(Q([(-.045, .26), (-.03, .12), (-.055, .02), (-.075, -.12)]), fill=WHITE, width=7 * S)
    for q in ([(-.052, .055), (-.17, .165)], [(-.06, .005), (-.19, .075)], [(-.04, .105), (-.1, .235)]):
        a.line(Q(q), fill=trim, width=4 * S); stitch(a, [(x + 5 * S, y + 4 * S) for x, y in Q(q)], (236, 190, 190))
    a.polygon(Q([(.092, .125), (.2, .125), (.2, -.12), (.105, -.12), (.085, .0)]), fill=main)
    a.line(Q([(.2, .125), (.092, .125), (.085, .0), (.105, -.12)]), fill=WHITE, width=7 * S)
    # pli de la paume, là où la mitaine se ferme
    a.line(Q([(.035, .115), (.02, .03), (.012, -.12)]), fill=(178, 184, 194), width=5 * S)
    for dx in (-.007, .007): stitch(a, Q([(.035 + dx, .115), (.02 + dx, .03), (.012 + dx, -.12)]), (196, 201, 210))
    # panier : filet de lacets blancs sur fond sombre, bordé de cuir
    web = [(.03, .118), (.092, .135), (.112, .20), (.055, .24), (-.03, .235), (-.02, .16)]
    a.polygon(Q(web), fill=(34, 37, 46))
    wm = Image.new('L', im.size, 0); ImageDraw.Draw(wm).polygon(Q(web), fill=255)
    lace = art.copy(); l = ImageDraw.Draw(lace)
    for k in range(-14, 16):
        for sg in (-1, 1):
            c = np.array([.045 + k * .017, .18]); v = np.array([.6 * sg, 1.0]) * .12
            l.line(Q([c - v, c + v]), fill=(120, 126, 138), width=6 * S); l.line(Q([c - v, c + v]), fill=(236, 239, 244), width=4 * S)
    art.paste(lace, (0, 0), wm)
    a.line(Q(web + web[:2]), fill=WHITE, width=9 * S, joint='curve')
    for q in zip(web, web[1:] + web[:1]): stitch(a, Q(q), (150, 156, 166))
    im.paste(art, (0, 0), mask)
    stitch(d, Q(list(inset(.965)) + [inset(.965)[0]]), (240, 200, 200))
    return shade(im, .0)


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
