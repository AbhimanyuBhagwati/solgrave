import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
a = sys.argv[sys.argv.index('--') + 1:]
name, kind = a[0], a[1]; zoom = float(a[2]) if len(a) > 2 else 1.0; zc = float(a[3]) if len(a) > 3 else None
views = [('a', float(a[4]), float(a[5]))] if len(a) > 5 else [('f', 0, 8), ('q', -38, 14)]
if len(a) > 7: views.append(('b', float(a[6]), float(a[7])))
sub = 'eidolons' if kind == 'eidolon' else 'units'
render_preview(os.path.join(MODELS, sub, name + '.glb'), name, kind, small=False, size=(760, 1000), zoom=zoom,
               look_at=(0, 0, zc) if zc is not None else None, views=views, out=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'close_%s.png' % name))
