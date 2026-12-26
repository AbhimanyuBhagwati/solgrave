# Re-render the preview sheets of an exported model without rebuilding it:  blender -b -P _scratch/t_prev.py -- NAME KIND
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
a = sys.argv[sys.argv.index('--') + 1:]; name, kind = a[0], a[1]
render_preview(os.path.join(MODELS, 'eidolons' if kind == 'eidolon' else 'units', name + '.glb'), name, kind)
