"""Patinoire : scène Blender, lumière calculée par tracé de rayons (Cycles).
python3 arene.py vue NOM [échantillons]  -> $SORTIE/vue-NOM.png (mêmes cadrages que « -quoi reference » de HockeyBuild)
python3 arene.py cuire [i n]             -> lumière reçue par chaque sommet ($SORTIE/lumiere-i.npz)
python3 arene.py sondes                  -> ce qu'on voit depuis la glace, en HDR (reflets et lumière indirecte des joueurs)"""
import sys, os, math, time, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import formes as f
O = os.environ['SORTIE']; ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../unity/Assets/Resources/Art/'); T0 = time.time()
B = lambda P: np.asarray(P, float)[..., [0, 2, 1]]  # Unity -> Blender
lin = lambda c: [((v / 255 + .055) / 1.055)**2.4 if v > 10 else v / 255 / 12.92 for v in c]
# matière : couleur sRGB, rugosité, métal, (texture, mètres par motif)
MAT = {'jaune': ((236, 178, 22), .38, 0, None), 'blanc': ((226, 229, 232), .32, 0, None), 'bleu': ((18, 58, 138), .34, 0, None), 'noir': ((22, 23, 26), .55, 0, None), 'joint': ((40, 40, 42), .8, 0, None), 'vis': ((150, 152, 155), .35, 1, None),
       'caoutchouc': ((34, 34, 36), .8, 0, None), 'beton': ((128, 128, 126), .8, 0, ('brushed_concrete_03', 2.4)), 'alu': ((176, 180, 184), .36, 1, None), 'chant': ((120, 190, 170), .1, 0, None), 'siege': ((20, 44, 104), .42, 0, None),
       'nez': ((214, 168, 24), .7, 0, None), 'mur': ((44, 47, 56), .85, 0, ('brushed_concrete_03', 3.)), 'toit': ((118, 122, 128), .5, .3, ('box_profile_metal_sheet', 2.)), 'acier': ((186, 190, 194), .45, 0, None), 'gaine': ((168, 172, 176), .38, 1, None), 'rouge': ((150, 22, 20), .4, 0, None)}
def matiere(nom):
    m = bpy.data.materials.new(nom); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    def image(p, sr=True): i = n.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(p, check_existing=True); i.image.colorspace_settings.name = 'sRGB' if sr else 'Non-Color'; return i
    if nom == 'led': b.inputs['Base Color'].default_value = (.1, .1, .1, 1); b.inputs['Emission Color'].default_value = (1, .98, .95, 1); p = n.new('ShaderNodeLightPath'); k = n.new('ShaderNodeMath'); k.name = 'eclat'; k.operation = 'MULTIPLY'; k.inputs[1].default_value = 60; l.new(p.outputs['Is Camera Ray'], k.inputs[0]); l.new(k.outputs[0], b.inputs['Emission Strength']); return m
    if nom == 'annonces': i = image(ART + 'signs.png'); l.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .3; return m
    if nom == 'verre':
        n.remove(b); g = n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .03; t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.93, .96, .95, 1); x = n.new('ShaderNodeMixShader'); k = n.new('ShaderNodeFresnel'); k.inputs[0].default_value = 1.7
        l.new(k.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], n['Material Output'].inputs[0]); return m
    c, r, me, tex = MAT[nom]; c = lin(c); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = me
    if tex:
        uv = n.new('ShaderNodeUVMap'); s = n.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; s.inputs['Scale'].default_value = 1 / tex[1]; l.new(uv.outputs[0], s.inputs[0]); p = f'{O}/tex/{tex[0]}_'
        i = image(p + 'c.jpg'); l.new(s.outputs[0], i.inputs[0]); g = n.new('ShaderNodeRGBToBW'); l.new(i.outputs[0], g.inputs[0]); mo = np.asarray(i.image.pixels[:4000 * 4]).reshape(-1, 4)[:, :3].mean(); q = n.new('ShaderNodeVectorMath'); q.operation = 'SCALE'; q.inputs[0].default_value = [v / max(mo**2.2, .02) for v in c]; l.new(g.outputs[0], q.inputs['Scale']); l.new(q.outputs[0], b.inputs['Base Color'])
        i = image(p + 'n.jpg', False); l.new(s.outputs[0], i.inputs[0]); nm = n.new('ShaderNodeNormalMap'); l.new(i.outputs[0], nm.inputs['Color']); l.new(nm.outputs[0], b.inputs['Normal'])
    return m
def maillage(nom, F, mats=None):
    P, N, U, M = [], [], [], []; noms = list(F.f)
    for k, m in enumerate(noms):
        for p, n, u in F.f[m]: P.append(p); N.append(n); U.append(u); M += [k] * len(p)
    P, N, U = (np.concatenate(x)[:, ::-1] for x in (P, N, U)); q = len(P); me = bpy.data.meshes.new(nom); me.vertices.add(q * 4); me.vertices.foreach_set('co', B(P).ravel()); me.loops.add(q * 4); me.loops.foreach_set('vertex_index', np.arange(q * 4)); me.polygons.add(q); me.polygons.foreach_set('loop_start', np.arange(q) * 4)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.ravel().astype(np.float32)); me.polygons.foreach_set('material_index', np.array(M, np.int32)); me.update(); me.validate(); me.normals_split_custom_set(B(N).reshape(-1, 3))
    for m in noms: me.materials.append(bpy.data.materials.get(m) or matiere(m))
    return me, P, N, M, noms
def objet(nom, me, e=(1, 1, 1)): o = bpy.data.objects.new(nom, me); o.scale = e; bpy.context.scene.collection.objects.link(o); return o
def glace():
    m = bpy.data.materials.new('glace'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; geo = n.new('ShaderNodeNewGeometry')
    def im(p, sr, ech, mir=False):
        i = n.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(p, check_existing=True); i.image.colorspace_settings.name = 'sRGB' if sr else 'Non-Color'; i.image.alpha_mode = 'CHANNEL_PACKED'; i.extension = 'MIRROR' if mir else 'REPEAT'; v = n.new('ShaderNodeMapping'); v.inputs['Scale'].default_value = ech; l.new(geo.outputs['Position'], v.inputs[0]); l.new(v.outputs[0], i.inputs[0]); return i
    L = im(f'{O}/lignes.png', True, (1 / 13, 1 / 30, 1), True); G = im(f'{O}/givre.png', False, (.25, .25, 1)); s = n.new('ShaderNodeSeparateColor'); l.new(G.outputs[0], s.inputs[0]); x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = .6; l.new(G.outputs[1], k.inputs[0]); l.new(k.outputs[0], x.inputs['Factor'])
    l.new(L.outputs[0], x.inputs[6]); x.inputs[7].default_value = (.86, .9, .94, 1); l.new(x.outputs[2], b.inputs['Base Color']); l.new(s.outputs['Blue'], b.inputs['Roughness']); b.inputs['IOR'].default_value = 1.31
    c = n.new('ShaderNodeCombineXYZ'); 
    for ch, i in (('Red', 0), ('Green', 1)): a = n.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .5; a.inputs[2].default_value = -.25; l.new(s.outputs[ch], a.inputs[0]); l.new(a.outputs[0], c.inputs[i])
    c.inputs[2].default_value = 1; v = n.new('ShaderNodeVectorMath'); v.operation = 'NORMALIZE'; l.new(c.outputs[0], v.inputs[0]); l.new(v.outputs[0], b.inputs['Normal'])
    q = f.bord(f.pas(0, f.LONG, .4))[0]; tour = np.concatenate([q, q[::-1] * [-1, 1, 1], q * [-1, 1, -1], q[::-1] * [1, 1, -1]]); me = bpy.data.meshes.new('glace'); me.from_pydata([tuple(p) for p in B(tour)], [], [list(range(len(tour)))]); me.update(); me.materials.append(m); return objet('glace', me)
E = 1000.  # puissance d'un projecteur (W) : règle l'exposition de tout le reste
def scene(quart=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.max_bounces = 8; c.diffuse_bounces = 5; c.glossy_bounces = 4; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 8; c.caustics_reflective = False; c.use_light_tree = True; sc.render.threads_mode = 'AUTO'
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    F, places = f.patinoire(); me, *q = maillage('quart', F); obs = [objet(f'quart{i}', me, e) for i, e in enumerate(((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1)))]; A = maillage('annonces', f.annonces()); an = objet('annonces', A[0]); gl = glace()
    for x in f.LAMPES_X:
        for z in f.LAMPES_Z:
            for a in (-1, 1):
                for b in (-1, 1): d = bpy.data.lights.new('proj', 'AREA'); d.shape = 'RECTANGLE'; d.size = 1.42; d.size_y = .56; d.energy = E; d.color = (1, .975, .94); d.spread = math.radians(128); o = bpy.data.objects.new('proj', d); o.location = (a * x, b * z, 13.54); sc.collection.objects.link(o); o.visible_camera = o.visible_glossy = False
    return sc, obs, an, gl, (me, *q), A, places
VUES = {'generale': ((-10, 5.2, 6), (1, .4, 22), 46), 'glace': ((-3.4, .16, 15.2), (.7, .75, 24), 44), 'bande': ((6.6, 1.5, 22.6), (11.4, .95, 27.4), 52), 'large': ((-2, 1.7, -16), (0, 4.2, 20), 62), 'plafond': ((3, 1.7, -4), (6, 11, 14), 70)}
def cadre(sc, de, vers, zoom, w, h):
    from mathutils import Vector
    d = bpy.data.cameras.new('c'); d.sensor_fit = 'VERTICAL'; d.angle = math.radians(zoom); d.clip_start = .05; o = bpy.data.objects.new('c', d); sc.collection.objects.link(o); p = Vector(B(de)); o.location = p; o.rotation_euler = (Vector(B(vers)) - p).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = w, h
def image(nom): i = bpy.data.images.load(f'{O}/{nom}.exr'); a = np.zeros(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); np.save(f'{O}/{nom}.npy', a.reshape(i.size[1], i.size[0], 4)[::-1, :, :3])  # haut de l'image en premier
if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'vue':
        sc, *_ = scene(); nom = sys.argv[2]; cadre(sc, *VUES[nom], 960, 540); sc.cycles.samples = int(sys.argv[3]) if len(sys.argv) > 3 else 32; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0)); sc.render.filepath = f'{O}/vue-{nom}.png'; print('scène', round(time.time() - T0), 's'); bpy.ops.render.render(write_still=True); print(nom, round(time.time() - T0), 's')
    if q == 'cuire':
        # chaque coin de face est mesuré un peu en retrait des arêtes et 2 mm devant la surface : sinon les angles seraient noirs
        sc, obs, an, gl, Q, A, _ = scene(); i, n, S = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32
        def recu(P, N):
            C = P.mean(1, keepdims=True); L = np.linalg.norm(P - C, axis=2, keepdims=True); X = P + (C - P) * np.minimum(.12, .03 / (L + 1e-6)) + N.mean(1, keepdims=True) * .002; k = len(P); me = bpy.data.meshes.new('mesure'); me.vertices.add(k * 4); me.vertices.foreach_set('co', B(X).ravel()); me.loops.add(k * 4); me.loops.foreach_set('vertex_index', np.arange(k * 4)); me.polygons.add(k); me.polygons.foreach_set('loop_start', np.arange(k) * 4); me.update()
            me.normals_split_custom_set(B(N).reshape(-1, 3)); m = bpy.data.materials.new('blanc pur'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 1, 1, 1); me.materials.append(m); me.color_attributes.new('lumiere', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color_index = 0; o = objet('mesure', me)
            for v in ('camera', 'diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter'): setattr(o, 'visible_' + v, False)
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.cycles.samples = S; b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False; b.target = 'VERTEX_COLORS'
            bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS'); c = np.zeros(k * 16, np.float32); me.color_attributes['lumiere'].data.foreach_get('color', c); bpy.data.objects.remove(o); return c.reshape(k, 4, 4)[..., :3]
        if i < 0:
            import numpy as np; x, z = np.meshgrid(np.linspace(.05, 12.95, 40), np.linspace(.05, 29.95, 91), indexing='ij'); G = np.stack([x, 0 * x + .004, z], 2); k = lambda M: np.stack([M[:-1, :-1], M[:-1, 1:], M[1:, 1:], M[1:, :-1]], 2).reshape(-1, 4, 3); P = k(G); c = recu(P[:, ::-1], np.tile([0, 1., 0], (len(P), 4, 1)))
            T, w = np.zeros((40, 91, 3)), np.zeros((40, 91, 1)); I = np.stack(np.meshgrid(np.arange(39), np.arange(90), indexing='ij'), 2).reshape(-1, 2); c = c[:, ::-1]
            for j, (a, b) in enumerate(((0, 0), (0, 1), (1, 1), (1, 0))): np.add.at(T, (I[:, 0] + a, I[:, 1] + b), c[:, j]); np.add.at(w, (I[:, 0] + a, I[:, 1] + b), 1)
            np.savez(f'{O}/lumiere-glace.npz', c=T / w, annonces=recu(A[1], A[2])[:, ::-1])
        else: _, P, N, *_ = Q; e = np.array_split(np.arange(len(P)), n)[i]; np.savez(f'{O}/lumiere-{i}.npz', c=recu(P[e], N[e])[:, ::-1])
        print('cuit', i, round(time.time() - T0), 's')
    if q == 'sondes':
        sc, *_ = scene(); bpy.data.materials['led'].node_tree.nodes['eclat'].inputs[1].default_value = E / (1.42 * .56 * math.pi)
        d = bpy.data.cameras.new('p'); d.type = 'PANO'; d.panorama_type = 'EQUIRECTANGULAR'; d.clip_start = .02; o = bpy.data.objects.new('p', d); sc.collection.objects.link(o); sc.camera = o; o.rotation_euler = (math.pi / 2, 0, 0); r = sc.render; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        for nom, p, w, s in [('reflet', (0, 1.1, 17), 1024, 48)] if sys.argv[2] == 'reflet' else [(f'sonde{x}-{z}', (x, 1.1, z), 128, 64) for x in (0, 9) for z in (0, 10, 18, 25)]: o.location = B(p); r.resolution_x, r.resolution_y = w, w // 2; sc.cycles.samples = s; r.filepath = f'{O}/{nom}.exr'; bpy.ops.render.render(write_still=True); image(nom); print(nom, round(time.time() - T0), 's')
