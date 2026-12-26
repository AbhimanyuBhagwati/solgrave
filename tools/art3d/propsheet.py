"""Contact sheet of existing previews, for reviewing many models at once.

  /opt/homebrew/bin/blender -b -P tools/art3d/propsheet.py -- OUTNAME name name ...     -> tools/art3d/_preview/_sheet-OUTNAME.png
  options anywhere in the list:  panels=1,3 (0 front, 1 three-quarter, 2 back, 3 game)   cols=4   scale=.5
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *
a = sys.argv[sys.argv.index('--') + 1:]; opt = dict(x.split('=') for x in a if '=' in x); a = [x for x in a if '=' not in x]
sheet(a[1:], os.path.join(PREVIEW, '_sheet-%s.png' % a[0]), tuple(int(k) for k in opt.get('panels', '1,3').split(',')), int(opt.get('cols', 4)), float(opt.get('scale', .5)))
