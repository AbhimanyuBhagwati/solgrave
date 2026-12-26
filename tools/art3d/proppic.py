"""Render the preview pictures again from the delivered files, without rebuilding the models.

  /opt/homebrew/bin/blender -b -P tools/art3d/proppic.py -- site tree-orchard-a ...      (or: all)
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *
names = sys.argv[sys.argv.index('--') + 1:]
if names == ['all']: names = sorted(f[:-4] for f in os.listdir(OUT) if f.endswith('.glb'))
for nm in names:
    if os.path.exists(os.path.join(OUT, nm + '.glb')): preview(nm)
    else: print('no such model: ' + nm, flush=True)
