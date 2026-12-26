"""All the figures side by side at ONE scale, to compare proportions and finish:
    /opt/homebrew/bin/blender -b -P tools/art3d/fig_lineup.py            -> tools/art3d/_preview/lineup-units.png, lineup-eidolons.png
    /opt/homebrew/bin/blender -b -P tools/art3d/fig_lineup.py -- tint    -> lineup-eidolons-tinted.png (house tinted to each house colour in turn)
It renders the exported .glb files as they are (nothing is rebuilt). Missing files are skipped."""
import sys, os, tempfile; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
import figkit
TINT = 'tint' in sys.argv
UNITS = ['%s-%s' % (h, k) for h in ('vael', 'morrow', 'thorne', 'ilex') for k in ('blade', 'champion')]
EIDOLONS = ['cinder-hound', 'glass-seraph', 'umbral-stag', 'pyre-wyrm', 'solar-colossus', 'eclipse-moth']
bgc = np.array([.115, .118, .135], np.float32); tmp = tempfile.mkdtemp()

def tint_house(col):
    m = bpy.data.materials.get('house')
    if not (m and m.node_tree): return
    nt = m.node_tree; b = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'); inp = b.inputs['Base Color']
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    if inp.is_linked: nt.links.new(inp.links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = inp.default_value[:]
    mx.inputs[7].default_value = (*lin(col), 1); nt.links.new(mx.outputs[2], inp)

def sheet(names, sub, span, size, out, cols, tints=None, az=-28, el=16):
    tiles = []
    for i, n in enumerate(names):
        path = os.path.join(MODELS, sub, n + '.glb')
        if not os.path.exists(path): print('LINEUP missing', n); tiles.append(np.tile(bgc, (size[1], size[0], 1))); continue
        figkit._preview_scene(path); figkit._cycles(40)
        if tints: tint_house(tints[i % len(tints)])
        tiles.append(figkit._over(figkit._shot(az, el, (0, 0, span * .44), span, size[0], size[1], os.path.join(tmp, 't.png')), bgc))
    rows = [np.concatenate(tiles[r:r + cols], 1) for r in range(0, len(tiles), cols)]
    figkit._save(os.path.join(PREVIEW, out), np.concatenate(rows[::-1], 0)); print('LINEUP', os.path.join(PREVIEW, out), len(tiles), 'figures', flush=True)

if TINT:
    sheet(EIDOLONS, 'eidolons', 10.0, (560, 640), 'lineup-eidolons-tinted.png', 3, tints=[HOUSES[h] for h in ('vael', 'morrow', 'thorne', 'ilex', 'vael', 'morrow')])
else:
    # top row: the four Blades; bottom row: the four Champions (Vael, Morrow, Thorne, Ilex)
    sheet([n for n in UNITS if n.endswith('blade')] + [n for n in UNITS if n.endswith('champion')], 'units', 8.3, (500, 640), 'lineup-units.png', 4)
    sheet(EIDOLONS, 'eidolons', 10.0, (560, 640), 'lineup-eidolons.png', 3)
