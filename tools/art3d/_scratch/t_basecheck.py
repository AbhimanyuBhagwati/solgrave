# For every figure: does the base sit on the ground, and how far does the head/top reach?  blender -b -P _scratch/t_basecheck.py
import bpy, os, sys, glob
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
for path in sorted(glob.glob(os.path.join(ROOT, 'assets', 'models', 'units', '*.glb')) + glob.glob(os.path.join(ROOT, 'assets', 'models', 'eidolons', '*.glb'))):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    zs = {}; rr = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        me = o.data; mw = o.matrix_world
        co = [mw @ v.co for v in me.vertices]
        for p in me.polygons:
            m = me.materials[p.material_index].name.split('.')[0] if me.materials else '?'
            for i in p.vertices:
                c = co[i]; a = zs.setdefault(m, [1e9, -1e9]); a[0] = min(a[0], c.z); a[1] = max(a[1], c.z)
                rr[m] = max(rr.get(m, 0), (c.x * c.x + c.y * c.y) ** .5)
    allmin = min(a[0] for a in zs.values()); st = zs.get('stone', [9, 9]); hs = zs.get('house', [9, 9])
    print('BASE %-18s lowest %.3f  stone %.3f..%.3f (r %.2f)  house lowest %.3f  %s' % (os.path.basename(path), allmin, st[0], st[1], rr.get('stone', 0), hs[0],
          'OK' if abs(st[0]) < .02 and abs(allmin) < .02 else '<-- base is not on the ground'))
