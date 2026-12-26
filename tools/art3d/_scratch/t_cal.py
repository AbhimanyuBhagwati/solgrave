import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
begin('vael')
for lv in (1, 2):
    me = bpy.data.meshes.new('s'); me.from_pydata([(0,0,0),(0,0,1),(0,0,2),(0,0,3),(0,0,4)], [(0,1),(1,2),(2,3),(3,4)], []); me.update()
    o = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(o)
    o.modifiers.new('skin', 'SKIN')
    for d in me.skin_vertices[0].data: d.radius = (1, 1)
    me.skin_vertices[0].data[0].use_root = True
    subsurf(o, lv)
    dg = bpy.context.evaluated_depsgraph_get(); m2 = o.evaluated_get(dg).to_mesh()
    r = [math.hypot(v.co.x, v.co.y) for v in m2.vertices if 1.5 < v.co.z < 2.5]
    print('LEVEL', lv, 'radius min %.3f max %.3f mean %.3f' % (min(r), max(r), sum(r)/len(r)), len(m2.polygons))
