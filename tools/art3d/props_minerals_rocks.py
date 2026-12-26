"""Boulders: rock-a to rock-e.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_minerals_rocks.py -- rock-a      (or several names, or: all; add dry)

One material (`rock`, the kit's neutral grey: the game tints rocks by province) and no moss. Every stone is a lumpy
ball sliced by planes into crisp flats with chipped corners (stone() in props_minerals_parts.py), flat underneath.
The family: a small round boulder, b a boulder split in two, c a low slab in stepped beds, d an upright shard,
e a big boulder with two small ones against it.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_minerals_parts import *

def rock_a(seed=4):
    """A small round boulder (radius 0.7)."""
    stone((1., .94, .74), seed=seed, cuts=6, chips=20, depth=(.60, .86), chip=(.86, .97), amp=.18, foot=.17, tris=230)
    fit_radius(.7)

def rock_b(seed=4, turn=200., open_=60.):
    """A boulder cleft in two: the larger part stands with a clean, nearly upright face; the smaller has fallen away
    from it and lies on its back, fresh face to the sky. The fresh faces are a little paler than the weathered skin."""
    o = stone((1.08, .95, 1.0), seed=seed, cuts=7, chips=14, amp=.2, foot=None, tris=None)
    co = Vector((.22, 0, 0)); no = Vector(unit((1., .14, .12))); pale = (1.12, 1.11, 1.09)
    z = get_co(o)[:, 2]; zf = z.min() + .16 * (z.max() - z.min())
    main, off = split(o, co, no)
    cut(main, (0, 0, zf), (0, 0, -1)); decimate(main, 215); tint_face(main, co, no, pale)
    hinge = Vector((co.x + (co.z - zf) * no.z / no.x, 0, zf))                      # where the cleft meets the ground
    M = T(.07, 0, 0) @ T(*hinge) @ R(4, 'Z') @ R(open_, 'Y') @ T(*(-hinge)); off.matrix_world = M; apply(off)
    cut(off, (0, 0, zf), (0, 0, -1)); decimate(off, 150); tint_face(off, M @ co, M.to_3x3() @ (-no), pale)
    move(parts(), R(turn)); fit_radius(1.05)

def rock_c(seed=3):
    """A low slab weathered along its beds into steps; corners are broken off the upper plates at the rim only, so that
    no plate has a straight cut through its middle."""
    o = stone((1.4, 1.12, .62), seed=seed, cuts=9, chips=8, up=0., spread=.12, depth=(.7, .9), amp=.2, foot=None, tris=None,
              planes=[((0, 0, .40), (.06, -.03, 1)), ((0, 0, -.30), (0, 0, -1))])
    beds(o, [-.11, .02, .21], seed=seed, scale=[1., .90, .98, .86], tris=[95, 75, 95, 80], bites={3: [((.66, .30, 0), (1, .55, 0)), ((-.52, -.50, 0), (-.6, -1, 0)), ((-.60, .52, 0), (-.8, 1, 0))], 2: [((0, -.55, 0), (.45, -1, 0))], 1: [((.9, -.5, 0), (1, -.5, 0))]})
    fit_radius(1.3)

def rock_d(seed=6, lean=-.2):
    """An upright shard like a fin, leaning: a slab of bedded rock standing on edge, with a long slanting back and a
    chisel-cut head. Its outer bed has broken away above the middle, which leaves a step across the face; a stump of
    the same slab stands close behind it and a chip lies at its foot (2.2 high)."""
    def fin(size, seed, lean, planes, chips, tris, peel=None):
        o = stone(size, seed=seed, cuts=0, chips=chips, chip=(.80, .94), up=.15, spread=.4, amp=.2, foot=None, tris=None, planes=planes)
        z = get_co(o)[:, 2]; zf = z.min() + .27 * (z.max() - z.min()); cut(o, (0, 0, zf), (0, 0, -1)); out = [o]
        if peel:                                              # the outer bed: split off along the face, its upper part gone
            o, skin = split(o, *peel[0]); cut(skin, *peel[1]); out = [o, skin]
        for p, t in zip(out, tris):
            decimate(p, t); co = get_co(p); co[:, 2] -= zf; co[:, 0] += lean * co[:, 2]; set_co(p, co)
        return out
    fin((.82, .58, 1.6), seed, lean, [((0, -.31, 0), (.06, -1, .10)), ((0, .28, 0), (-.10, 1, .14)), ((.10, 0, 1.12), (.74, .05, .60)),
                                      ((-.52, 0, 0), (-1, .12, .18)), ((.56, 0, 0), (1, -.2, .08)), ((-.36, 0, 1.44), (-.55, .1, .8))], 30, (150, 70),
        peel=(((0, -.17, 0), (.06, -1, .10)), ((0, 0, .30), (-.85, 0, 1))))
    b = fin((.60, .50, .86), seed + 3, lean * 1.4, [((0, -.24, 0), (-.05, -1, .12)), ((0, .25, 0), (.12, 1, .10)), ((-.05, 0, .52), (-.62, .1, .70)),
                                                     ((.40, 0, 0), (1, .15, .2)), ((-.40, 0, 0), (-1, -.1, .1)), ((.2, 0, .62), (.5, -.2, .8))], 12, (95,))
    move(b, T(.50, .42, 0) @ R(-16))
    stone((.44, .30, .20), seed=seed + 1, cuts=7, chips=5, depth=(.55, .8), tris=60, M=T(.46, -.70, 0) @ R(35))
    move(parts(), R(-20)); fit_radius(h=2.2)

def rock_e(seed=3):
    """A big boulder, cracked along one bed and slipped a little, with two small ones against it (radius 2)."""
    o = stone((1.45, 1.22, 1.04), seed=seed, cuts=8, chips=16, amp=.22, foot=None, tris=None)
    z = get_co(o)[:, 2]; zf = z.min() + .16 * (z.max() - z.min()); cut(o, (0, 0, zf), (0, 0, -1))
    lo, hi = beds(o, [.10], seed=seed, tilt=(.18, -.10), scale=[1., .985], shift=0., turn=0., tris=[118, 122])
    co = get_co(hi); a = math.radians(3.5); x, y = co[:, 0] + .07, co[:, 1] - .04
    co[:, 0], co[:, 1] = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a); set_co(hi, co)
    move([lo, hi], T(0, 0, -zf))
    stone((.76, .62, .50), seed=seed + 1, cuts=8, chips=7, depth=(.58, .82), amp=.2, tris=88, M=T(-1.12, -.92, 0) @ R(25))
    stone((.46, .40, .32), seed=seed + 2, cuts=7, chips=5, depth=(.58, .82), amp=.2, tris=66, M=T(.98, -1.02, 0) @ R(-30))
    fit_radius(2.0)

MODELS = {'rock-a': model('rock-a', rock_a), 'rock-b': model('rock-b', rock_b), 'rock-c': model('rock-c', rock_c),
          'rock-d': model('rock-d', rock_d), 'rock-e': model('rock-e', rock_e)}
if __name__ == '__main__': run(MODELS)
