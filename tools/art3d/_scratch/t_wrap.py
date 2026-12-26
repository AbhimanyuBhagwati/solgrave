import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
begin('vael'); base('blade'); rig = Rig('blade')
body(rig); cuirass(rig); fauld(rig, lames=2)
for s in 'LR': vambrace(rig, s, guard=True); greave(rig, s, front=True); cuisse(rig, s); tasset(rig, s); pauldron(rig, s, cap=.5)
boots(rig, 'steel'); helm(rig)
print('TRIS', tri_count())
quicklook(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wrap.png'), views=((0, 8), (-50, 14)))
