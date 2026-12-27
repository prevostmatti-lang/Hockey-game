"""Plis du maillot et de la culotte : le tissu du modèle, un peu trop grand, est lâché dans Blender (simulation), puis son relief est reporté sur la planche du joueur.
plis.py [images de simulation]  -> plis.png (pente x, pente y, bosses), ajouté à joueur et joueur-relief par tools/unity_art/unity.py."""
import sys, os, json, struct, math, numpy as np
if sys.argv[1:] == ['image']:
    from PIL import Image; a = np.load(os.environ['SORTIE'] + '/plis.npy').clip(0, 1); Image.fromarray((a * 255 + .5).astype(np.uint8), 'RGBA').resize((1024, 1024), Image.LANCZOS).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plis.png'), optimize=True); sys.exit()
import bpy
O = os.environ['SORTIE']; F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../unity/Assets/Resources/Models/joueur.bytes'); T = 2048
d = open(F, 'rb').read(); n = struct.unpack('<i', d[:4])[0]; p = json.loads(d[4:4 + n])['parts'][0]; at = 4 + n + p['at']; nv = p['nv']
def lit(t, k, m=nv): global at; a = np.frombuffer(d, t, m * k, at).reshape(m, k); at += a.nbytes; return a
V = lit('<i2', 3) / 16000; lit('i1', 3); UV = lit('<u2', 2) / 65535; lit('u1', 1); lit('u1', 8); F = lit('<u2', 3, p['nt']).astype(int); V = V[:, [0, 2, 1]]  # Blender : z en haut
c = UV[F].mean(1); garde = (c[:, 0] < .5) & (c[:, 1] > .5) | (c[:, 0] < .345) & (c[:, 1] > .155) & (c[:, 1] <= .5)  # maillot, culotte
F = F[garde][:, ::-1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def objet(nom): me = bpy.data.meshes.new(nom); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV[F].ravel().astype(np.float32)); me.shade_smooth(); o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o); return o
def actif(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
bas, haut = objet('bas'), objet('haut'); actif(haut); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.object.mode_set(mode='OBJECT')
m = haut.modifiers.new('s', 'SUBSURF'); m.levels = 2; m.subdivision_type = 'CATMULL_CLARK'; bpy.ops.object.modifier_apply(modifier='s'); me = haut.data; print('sommets', len(me.vertices))
P = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); g = haut.vertex_groups.new(name='tenu')
z, x = P[:, 2], abs(P[:, 0]); w = np.full(len(P), .10); w = np.maximum(w, np.clip((z - 1.36) / .08, 0, 1) * (x < .2) * .6)  # épaules et col tenus par l'épaulière ; le reste flotte
for k in np.unique(w.round(2)): g.add(np.flatnonzero(w.round(2) == k).tolist(), float(k), 'REPLACE')
m = haut.modifiers.new('tissu', 'CLOTH'); s = m.settings; s.quality = 4; s.mass = .25; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = 20; s.vertex_group_mass = 'tenu'; s.pin_stiffness = 2; s.shrink_min = s.shrink_max = -.12; s.effector_weights.gravity = .5; s.air_damping = 3; m.collision_settings.use_collision = False
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20; m.point_cache.frame_end = N
for f in range(1, N + 1): sc.frame_set(f)
me.calc_tangents(); nl = len(me.loops); lit = lambda k, x: (a := np.zeros(nl * x), me.loops.foreach_get(k, a))[0].reshape(nl, x)
N0, T0, S = lit('normal', 3), lit('tangent', 3), lit('bitangent_sign', 1); B0 = S * np.cross(N0, T0); vi = lit('vertex_index', 1)[:, 0].astype(int)  # repère de la planche sur le tissu au repos
actif(haut); bpy.ops.object.modifier_apply(modifier='tissu'); Q = np.zeros(len(P) * 3); haut.data.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3); print('écart moyen, plus grand (mm)', np.linalg.norm(Q - P, axis=1).mean() * 1000, np.linalg.norm(Q - P, axis=1).max() * 1000)
me = haut.data; VN = np.zeros(len(P) * 3); me.vertices.foreach_get('normal', VN); VN = VN.reshape(-1, 3); V0 = np.zeros_like(VN); V0[vi] = N0; E = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
deg = np.bincount(E.ravel(), minlength=len(P))[:, None].clip(1); h = ((Q - P) * V0).sum(1, keepdims=True); l = h.copy()
for _ in range(60): u = np.zeros_like(l); np.add.at(u, E[:, 0], l[E[:, 1]]); np.add.at(u, E[:, 1], l[E[:, 0]]); l = u / deg  # hauteur du tissu, moins sa moyenne autour : positif = bosse, négatif = creux
bosse = (h - l)[:, 0]; print('bosses (mm)', np.nanpercentile(bosse * 1000, [2, 50, 98]).round(1)); bosse = np.nan_to_num(.5 + bosse / .024, nan=.5).clip(0, 1)
n = VN[vi]; C = np.stack([(n * T0).sum(1) / 2 + .5, (n * B0).sum(1) / 2 + .5, bosse[vi], np.ones(nl)], 1).clip(0, 1); at = me.color_attributes.new('plis', 'FLOAT_COLOR', 'CORNER'); at.data.foreach_set('color', C.ravel().astype(np.float32))
mat = bpy.data.materials.new('m'); mat.use_nodes = True; t = mat.node_tree; e = t.nodes.new('ShaderNodeEmission'); v = t.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'plis'; t.links.new(v.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0]); i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.new('plis', T, T, alpha=True, float_buffer=True); i.image.generated_color = (0, 0, 0, 0); t.nodes.active = i; me.materials.append(mat)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.render.bake.margin = 6; bas.hide_render = True; bpy.ops.object.bake(type='EMIT', use_clear=False); a = np.zeros(T * T * 4, np.float32); i.image.pixels.foreach_get(a); np.save(f'{O}/plis.npy', a.reshape(T, T, 4)[::-1])  # lancer ensuite : python3 plis.py image
