"""Outils Blender communs. Unity (x, y, z) -> Blender (-x, -z, y) : le gardien fait face à la caméra (-y)."""
import os, sys
sys.path.insert(0, os.environ.get('BPY', '/tmp/claude-0/s/383232972230/scratchpad/bl'))
import bpy, numpy as np
from mathutils import Matrix
OUT = os.environ.get('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien'); os.makedirs(OUT, exist_ok=True)
u2b = lambda v: np.stack([-v[:, 0], -v[:, 2], v[:, 1]], 1)
b2u = lambda v: np.stack([-v[:, 0], v[:, 2], -v[:, 1]], 1)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    return s

def mesh(name, v, f, mat=None, uv=None, smooth=True, T=None):
    """Maillage en repère Unity (faces orientées comme Unity). T = (R, t) pose la pièce."""
    v = np.asarray(v, float)
    if T is not None: v = v @ T[0].T + T[1]
    m = bpy.data.meshes.new(name); m.from_pydata(u2b(v).tolist(), [], [list(q)[::-1] for q in f]); m.update()
    if uv is not None:
        l = m.uv_layers.new(name='UV'); idx = np.zeros(len(m.loops), int); m.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o

def back(o):  # sommets et faces, retour en repère Unity
    m = o.data; v = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get('co', v)
    return b2u(v.reshape(-1, 3)), [tuple(p.vertices)[::-1] for p in m.polygons]

def mat(name, col=(.8, .8, .8), rough=.6, metal=0, tex=None, normal=None, rough_a=False, strength=1):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; p = n['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if tex:
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex); l.new(t.outputs[0], p.inputs['Base Color'])
        if rough_a:  # l'alpha porte la brillance, comme dans Unity
            t.image.alpha_mode = 'CHANNEL_PACKED'; inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; l.new(t.outputs[1], inv.inputs[1]); l.new(inv.outputs[0], p.inputs['Roughness'])
    if normal:
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(normal); t.image.colorspace_settings.name = 'Non-Color'
        k = n.new('ShaderNodeNormalMap'); k.inputs[0].default_value = strength; l.new(t.outputs[0], k.inputs[1]); l.new(k.outputs[0], p.inputs['Normal'])
    return m

def studio(s, ice=True):
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .62, .75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .45
    def area(at, to, size, power, col):
        d = bpy.data.lights.new('L', 'AREA'); d.size = size; d.energy = power; d.color = col; o = bpy.data.objects.new('L', d); bpy.context.collection.objects.link(o)
        from mathutils import Vector
        o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    area((-2.2, -3, 4.2), (0, 0, .6), 1.6, 260, (1, .97, .92)); area((3, -1.5, 3.4), (0, 0, .6), 2, 110, (.85, .92, 1)); area((0, 3, 3.6), (0, 0, .8), 2, 150, (.9, .95, 1))
    if ice:
        mesh('Glace', [(-6, 0, -6), (-6, 0, 6), (6, 0, 6), (6, 0, -6)], [(0, 1, 2, 3)], mat('Glace', (.72, .8, .86), .18))

def shot(s, path, at, to, fov=30, size=(600, 760), spp=24):
    from mathutils import Vector
    at, to = u2b(np.array([at, to], float)); c = bpy.data.cameras.new('C'); c.angle = np.radians(fov); o = bpy.data.objects.new('C', c); bpy.context.collection.objects.link(o)
    o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); s.camera = o
    s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = spp; s.cycles.use_denoising = True; s.render.filepath = path; bpy.ops.render.render(write_still=True)
