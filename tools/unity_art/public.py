"""Public des tribunes : personnes libres de droits (CC0) de https://mint.gg/free-3d-models, rendues sous Blender dans crowd.png.
python3 public.py <dossier des .glb>   Les .glb manquants sont téléchargés : https://mint.gg/free-3d-models/download/<nom>.glb
Planche 2048 x 1024, cases de 128 x 170 : 3 rangées au repos (42 personnes), puis à y = 512 les mêmes qui fêtent un but."""
import sys, os, colorsys, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gardien'))
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../unity/Assets/Resources/Art/crowd.png')
BLEU, MARINE, ROUGE, BLANC, JAUNE, NOIR, VERT = (.61, .8, .75), (.62, .65, .4), (.98, .8, .8), (.6, .04, 1.25), (.12, .8, 1), (.6, .1, .22), (.38, .6, .5)
M, F, MF, FF, MC, FC, MR = 'man-in-casual-clothes', 'woman-in-casual-clothes', 'man-celebrating-victory', 'woman-celebrating-victory', 'man-clapping-hands', 'woman-clapping-hands', 'man-raising-hand'
# (au repos, sur un but, couleur du haut, taille en m) ; même modèle deux fois : la personne se lève et sautille
GENS = [(M, MF, BLEU, 1.78), (F, FF, BLEU, 1.66), (M, MF, ROUGE, 1.82), (F, FF, ROUGE, 1.68), (M, MF, BLANC, 1.76), (F, FF, BLANC, 1.64), (M, MF, MARINE, 1.8), (F, FF, JAUNE, 1.65), (M, MC, VERT, 1.75), (M, MC, MARINE, 1.79),
        ('woman-in-sweater', FC, ROUGE, 1.67), ('woman-in-sweater', FC, BLEU, 1.65), (M, MR, BLANC, 1.8), (M, MR, NOIR, 1.77)] + [(n, n, c, h) for n, c, h in (
    ('man-in-beanie-hat', None, 1.8), ('man-in-bomber-jacket', None, 1.78), ('man-in-denim-jacket', None, 1.8), ('man-in-flannel-shirt', None, 1.76), ('man-in-flat-cap', None, 1.74), ('man-in-sweater', None, 1.8), ('man-in-varsity-jacket', None, 1.77),
    ('man-in-varsity-jacket', BLEU, 1.79), ('man-in-winter-coat', None, 1.82), ('man-in-winter-jacket', None, 1.78), ('man-in-winter-jacket', BLEU, 1.76), ('man-in-baseball-cap', None, 1.79), ('elderly-man-character', None, 1.72), ('elderly-black-man', None, 1.73),
    ('elderly-woman-character', None, 1.58), ('elderly-asian-woman', None, 1.55), ('woman-in-puffer-jacket', None, 1.66), ('woman-in-winter-coat', None, 1.67), ('woman-holding-phone', None, 1.64), ('woman-with-arms-crossed', None, 1.68),
    ('teenage-boy-character', None, 1.62), ('teenage-boy-character', BLEU, 1.6), ('teenage-girl-character', None, 1.6), ('young-boy-character', BLEU, 1.3), ('young-girl-character', None, 1.27), ('asian-boy', None, 1.28), ('black-boy-character', BLEU, 1.3), ('black-girl-character', None, 1.27))]
GENS[-5:] = [(a, b, c, t - .03) for a, b, c, t in GENS[19:24]]  # les modèles d'enfants ont une tête de dessin animé : des adultes à la place
L, H, K = 128, 170, 2  # case, et rendu deux fois plus grand

def rendu(a):
    nom, taille, tourne, c, D = a; p = f'{D}/_{nom}-{taille}-{tourne}-{c and c[0]}.png'; lu = lambda: np.asarray(Image.open(p).convert('RGBA')).astype(float) / 255
    if os.path.exists(p): return lu()  # déjà rendu
    from b import reset, studio, shot, bpy
    from mathutils import Vector
    f = f'{D}/{nom}.glb'
    if not os.path.exists(f): subprocess.run(['curl', '-sfL', '-o', f, f'https://mint.gg/free-3d-models/download/{nom}.glb'], check=True)
    s = reset(); studio(s, ice=False); s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; av = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); N = [o for o in bpy.data.objects if o not in av]; bpy.context.view_layer.update()
    if c:
        for o in N:
            if o.type != 'MESH': continue
            t = o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node
            while t.type != 'TEX_IMAGE': t = next(k for e in t.inputs for k in e.links).from_node
            w, h = t.image.size; px = np.empty(w * h * 4, np.float32); t.image.pixels.foreach_get(px); px = px.reshape(h, w, 4); px[..., :3] = teinte(px[..., :3], c, nom); t.image.pixels.foreach_set(px.ravel()); t.image.update()
    P = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in N if o.type == 'MESH']); bas = P[:, 2].min(); cx = (np.percentile(P[:, 0], 5) + np.percentile(P[:, 0], 95)) / 2
    tete = P[(abs(P[:, 0] - cx) < .05 * (P[:, 2].max() - bas))][:, 2].max(); k = taille / (tete - bas); R = bpy.data.objects.new('R', None); bpy.context.collection.objects.link(R)
    for o in N:
        if o.parent is None: o.parent = R
    R.scale = (k,) * 3; R.location = (-k * cx, 0, -k * bas - taille * (.5 if taille > 1.4 else .42)); R.rotation_euler = (0, 0, np.radians(tourne))  # hanches à la hauteur du siège
    d = 14; cy = -.06 + .555; shot(s, p, (0, cy, d), (0, cy, 0), 2 * np.degrees(np.arctan(1.11 / 2 / d)), (L * K, H * K), 8); return lu()

REF = {MF: (.05, .65), FF: (.0, .6), F: (.115, .5), FC: (.95, .3), MR: None, 'man-in-winter-jacket': (.0, .6), 'man-in-varsity-jacket': (.97, .45), 'teenage-boy-character': (.58, .06), 'young-boy-character': (.99, .5), 'black-boy-character': (.47, .2)}
def teinte(im, c, nom):  # change la couleur du haut dans l'image du modèle, avant l'éclairage ; peau et cheveux ne sont pas touchés
    from PIL import ImageFilter
    hsv = np.asarray(Image.fromarray((im * 255).astype(np.uint8)).convert('HSV')).astype(float) / 255; h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if nom == MR: k = (s < .13) & (v > .45)
    elif nom in REF: k = (abs((h - REF[nom][0] + .5) % 1 - .5) < .06) & (s > REF[nom][1])
    else: k = (h > .25) & (h < .5) & (s > .3)
    m = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.GaussianBlur(1))) / 255.
    neuf = np.stack(colorsys.hsv_to_rgb(c[0], c[1], 1)) * np.clip(v / np.median(v[k]) * c[2] * .8, 0, 1)[..., None]; return im * (1 - m[..., None]) + neuf * m[..., None]

if __name__ == '__main__':
    D = os.path.abspath(sys.argv[1]); taches = []
    for i, (a, b, c, t) in enumerate(GENS): r = (i * 37) % 25 - 12; taches += [(a, t, r, c, D), (b, t, r if b != a else -r, c, D)]
    un = list(dict.fromkeys(taches))
    with ProcessPoolExecutor(4) as ex: R = dict(zip(un, ex.map(rendu, un, chunksize=2)))
    o = Image.new('RGBA', (2048, 1024))
    for i in range(42):
        for j in (0, 1):
            a = R[taches[2 * i + j]]; g = a[..., :3].mean(2, keepdims=True); a = np.dstack([g + (a[..., :3] - g) * .72, a[..., 3:]])  # vrais vêtements : moins vifs
            o.paste(Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8), 'RGBA').resize((L, H), Image.LANCZOS), (i % 16 * L, i // 16 * H + 512 * j))
    o.save(sys.argv[2] if len(sys.argv) > 2 else ART, optimize=True); print(len(un), 'rendus')
