# How an eidolon looks once the game tints its `house` material to a summoner's colour.
#   blender -b -P _scratch/t_tinted.py -- NAME [#hex ...]      -> _scratch/tinted_NAME.png  (one tile per colour)
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
import figkit, tempfile
a = sys.argv[sys.argv.index('--') + 1:]; name = a[0]; cols = a[1:] or ['#f0b23c', '#9a7bff', '#e5484d', '#2fc6a4']
path = os.path.join(MODELS, 'eidolons', name + '.glb')
tiles = []; tmp = tempfile.mkdtemp(); bgc = np.array([.115, .118, .135], np.float32)
for c in cols:
    lo, hi = figkit._preview_scene(path); figkit._cycles(40)
    m = bpy.data.materials.get('house')
    if m and m.node_tree:
        nt = m.node_tree; b = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'); inp = b.inputs['Base Color']
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        col = (*lin(c), 1)
        if inp.is_linked:
            src = inp.links[0].from_socket; nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = inp.default_value[:]
        mx.inputs[7].default_value = col; nt.links.new(mx.outputs[2], inp)
    top = float(hi[2]); span = max(top + 1.0, float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.05)
    tiles.append(figkit._over(figkit._shot(-25, 22, (0, 0, top / 2), span, 560, 640, os.path.join(tmp, 't.png')), bgc))
figkit._save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tinted_%s.png' % name), np.concatenate(tiles, 1))
print('TINTED', name)
