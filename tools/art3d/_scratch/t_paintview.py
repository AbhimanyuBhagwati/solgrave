import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
name = sys.argv[sys.argv.index('--') + 1]; kind = sys.argv[sys.argv.index('--') + 2]
sub = 'eidolons' if kind == 'eidolon' else 'units'
render_paint(os.path.join(MODELS, sub, name + '.glb'), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'paint_%s.png' % name), kind)
