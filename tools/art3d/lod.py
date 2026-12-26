"""Makes a lighter copy of a figure for when it is seen from far off: the same sculpt with fewer triangles.

The round base is left exactly as it is (its coloured rim is how players tell whose piece it is from above);
only the figure standing on it is simplified. Materials and the painted vertex colours are kept.

Run:  blender -b -P tools/art3d/lod.py -- IN.glb OUT.glb [BUDGET]      (BUDGET: triangles the figure may keep, without its base; default 7500)
Usually run for every figure at once by tools/art3d/make-lods.sh. A figure that is already under the budget is copied as it is.
"""
import os
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
budget = float(argv[2]) if len(argv) > 2 else 7500
BASE_TOP = 0.34          # everything at or below this height belongs to the base (bases are 0.25 to 0.30 high)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    sys.exit('no mesh in ' + src)


def tris(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n


before = tris(meshes)
sum_body = before
out = []
for o in meshes:
    name = o.name
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    if o.data.color_attributes:
        o.data.color_attributes.active_color = o.data.color_attributes[0]
    # split the base off, so that simplifying cannot touch it
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(o.data)
    mw = o.matrix_world
    low = 0
    for f in bm.faces:
        f.select = all((mw @ v.co).z <= BASE_TOP for v in f.verts)
        low += f.select
    bmesh.update_edit_mesh(o.data)
    parts = [o]
    if 0 < low < len(bm.faces):
        bpy.ops.mesh.separate(type='SELECTED')
        bpy.ops.object.mode_set(mode='OBJECT')
        parts = [p for p in bpy.context.selected_objects]
    else:
        bpy.ops.object.mode_set(mode='OBJECT')
    body = o                                   # after the split the original object holds what was not selected: the figure
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    have = tris([body])
    share = budget * have / max(1, sum_body) if len(meshes) > 1 else budget          # several meshes share the budget by size
    if have > share:
        try:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()     # the old normals no longer fit once triangles are merged
        except Exception:
            pass
        m = body.modifiers.new('lighter', 'DECIMATE')
        m.ratio = share / have
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
        for p in body.data.polygons:
            p.use_smooth = True
    # put base and figure back together as one object
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    if len(bpy.context.selected_objects) > 1:
        bpy.ops.object.join()
    body.name = name
    if body.data.color_attributes:
        body.data.color_attributes.active_color = body.data.color_attributes[0]
    out.append(body)

after = tris(out)
bpy.ops.object.select_all(action='DESELECT')
for o in out:
    o.select_set(True)
bpy.context.view_layer.objects.active = out[0]
os.makedirs(os.path.dirname(dst), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_apply=False, export_yup=True,
    export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
    export_texcoords=False, export_normals=True, export_tangents=False, export_materials='EXPORT',
    export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False,
    export_extras=False)
print('LOD %s: %d -> %d triangles (%.0f%%), %.2f MB' % (os.path.basename(dst), before, after, 100.0 * after / max(1, before), os.path.getsize(dst) / 1048576), flush=True)
