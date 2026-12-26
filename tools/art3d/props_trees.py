"""Trees of the Last Lit Lands.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_trees.py -- tree-orchard-a      (or several names, or: all)

Each tree is a branching skeleton swept into tubes, with a canopy of a few big lobed clumps. The game draws hundreds of
each (and shrinks them to about 0.6), so a tree is 1,000 to 1,500 triangles and its trunk is at least 0.22 thick at
the ground. The paint does the fine work: bright warm tops, cool dark undersides, dark creases between the lobes.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

def orchard(name, seed, lean=(0., 0.), spread=1.0, crown=1.0, tall=6.1):
    """A blossom tree: a short gnarled trunk, five boughs reaching out and curling upward, a broad low cloud of blossom."""
    rnd = begin(name); r = random.Random(seed)
    palette('bark', '#5d4a40')
    sk = skeleton(seed, dict(len=2.35, r0=.33, r1=.23, n=4, bend=.12, pull=(lean[0] * .1, lean[1] * .1, 0)), [
        dict(count=(5, 5), at=(.55, 1.), len=(1.7 * spread, 2.25 * spread), ratio=.62, taper=.5, angle=(46, 68), n=4, bend=.13, pull=(0, 0, .2)),
        dict(count=(1, 2), at=(.4, .9), len=(.7, 1.05), ratio=.6, taper=.45, angle=(35, 60), n=2, bend=.15, pull=(0, 0, .1))])
    limbs_mesh(sk, 'bark', sides=(7, 5, 3), rough=.07, flare=.5, seed=seed)
    boughs = limb_tips(sk, 1); twigs = limb_tips(sk, 2); spots = []
    for k, (p, d) in enumerate(boughs):                           # a lobe over the end of every bough: one of them the largest
        q = (1.4 if k == 0 else r.uniform(1.0, 1.25)) * spread; spots.append((p + Vector((d.x * .1, d.y * .1, .25)), (q, q * r.uniform(.85, 1.), q * .52)))
    top = sum((p for p, d in boughs), Vector()) / len(boughs)     # the crown above the middle
    spots.append((Vector((top.x, top.y, top.z + .6 * crown)), (1.55 * spread, 1.45 * spread, .8 * crown)))
    for p, d in twigs[:6]:                                        # small lobes on the twigs break up the outline lower down
        q = r.uniform(.55, .8) * spread; spots.append((p + Vector((d.x * .15, d.y * .15, .12)), (q, q, q * .6)))
    for k, (c, rad) in enumerate(spots):
        t = r.choice([(1, 1, 1), (1, .95, .96), (1, .92, .95), (.98, .97, .93)])      # ivory, or a little blush
        clump(c, rad, 'blossom', seed=seed + 7 * k, sub=2, lump=.34, tufts=0, flat=.45, shade='auto', tint=t)
    fit(h=tall, r=2.55)
    return finish()

MODELS = {
    'tree-orchard-a': lambda: orchard('tree-orchard-a', 11),
    'tree-orchard-b': lambda: orchard('tree-orchard-b', 23, lean=(.5, -.2), spread=1.05, crown=.85, tall=5.7),
    'tree-orchard-c': lambda: orchard('tree-orchard-c', 37, spread=.92, crown=1.25, tall=6.7),
}
if __name__ == '__main__': run(MODELS)
