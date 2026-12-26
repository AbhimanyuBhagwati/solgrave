# Rough example of a creature built with skin_graph (NOT a finished design): a four-legged beast on an eidolon base.
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
begin(eidolon=True)                       # eidolons: the `house` material is white (the game tints it)
base('eidolon'); g = .30                  # top of the base
N = []                                    # (position, radius, parent index)
def add(p, r, parent): N.append((V(p), r, parent)); return len(N) - 1
hip = add((0, 1.0, 1.75 + g), (.42, .50), None)                # root: the hips   (the creature faces -Y)
belly = add((0, .25, 1.70 + g), (.40, .48), hip)
chest = add((0, -.55, 1.80 + g), (.50, .62), belly)
neck = add((0, -1.15, 2.05 + g), (.30, .36), chest)
skull = add((0, -1.65, 1.95 + g), (.27, .28), neck)
snout = add((0, -2.10, 1.75 + g), (.15, .14), skull)
t1 = add((0, 1.55, 1.9 + g), .14, hip); t2 = add((.1, 2.0, 2.3 + g), .09, t1); add((.2, 2.2, 2.8 + g), .04, t2)
for sx in (-1, 1):
    a = add((sx * .38, -.62, 1.25 + g), (.20, .26), chest); b = add((sx * .40, -.50, .62 + g), .13, a); c = add((sx * .40, -.62, .10 + g), .11, b); add((sx * .40, -.86, .07 + g), .10, c)
    a = add((sx * .36, 1.10, 1.25 + g), (.22, .30), hip); b = add((sx * .40, 1.38, .70 + g), .13, a); c = add((sx * .40, 1.22, .10 + g), .11, b); add((sx * .40, .98, .07 + g), .10, c)
    add((sx * .22, -1.60, 2.42 + g), .05, skull)                   # ears
beast = skin_graph(N, 'stone', smooth=1, name='beast', wear=.7)
for k in range(5):                                                 # a ridge of accent plates down the spine
    y = -.9 + k * .42
    crystal(T(0, y, 2.32 + g - .05 * abs(k - 1.5)) @ R(-20, 'X'), .42, .12, 'house', seed=k)
for sx in (-1, 1): ball((sx * .13, -1.86, 2.03 + g), .05, 'glow', 6, 4, name='eye')
print('TRIS', tri_count())
quicklook(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'creature.png'), views=((0, 8), (-50, 14), (148, 14)))
if 'full' in sys.argv: finish('_kit-test', 'eidolon')
