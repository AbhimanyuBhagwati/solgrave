"""Signs of life, the lead's five: well, shrine-small, brazier, lantern-post, fence.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_life.py -- well        (add  dry  to try it; no name: all five)

Plain things that can stand in any province: stone, wood, a little bronze and iron, one small warm light each
(the well has none). The front is -Y; each reads from every side, because the game will turn them.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *
from props_ruins import tone, block, glyph, rubble
from props_sunwell import hoop

def disc_up(r, z, mat, seg=14, M=None, **kw):
    """A flat disc facing up."""
    return lathe([(r, z), (0, z)], mat, seg, cap=(False, False), M=M, **kw)

def well():
    rnd = begin('well'); palette('wood', '#7a5a40'); R0, H0 = .98, .78
    # the well head: a ring of blocks, a rim of slabs, the shaft going down to dark water
    masonry(round_fn(R0, R0, H0), 3, 8, 'stone', wrap=True, useg=2, gap=.035, depth=.05, bulge=.025, tintvar=.16, seed=4)
    lathe([(R0 + .07, H0 - .02), (R0 + .07, H0 + .1), (.68, H0 + .1), (.68, .42)], 'stone', 16, cap=(False, False), tint=(.93, .93, .93))
    disc_up(.68, .42, 'dark', 12, fixed=.55)
    for a in (20, 110, 205, 290): box(rnd.uniform(.7, .95), rnd.uniform(.55, .7), .1, 'stone', bevel=.025, M=T(1.5 * math.cos(math.radians(a)), 1.5 * math.sin(math.radians(a)), 0) @ R(a + rnd.uniform(-20, 20)), tint=tone(rnd))
    # the frame: two posts, the windlass with its crank, a ridge beam, a small shingled roof
    for sx in (-1, 1): beam((sx * 1.22, 0, 0), (sx * 1.22, 0, 2.62), .18, .18, 'wood', bevel=.02, tint=tone(rnd))
    lathe([(0, -1.3), (.1, -1.3), (.1, 1.3), (0, 1.3)], 'wood', 8, M=T(0, 0, 1.72) @ R(90, 'Y'), tint=(.85, .85, .85))
    lathe([(0, -.42), (.15, -.42), (.15, .42), (0, .42)], 'cloth', 8, M=T(.05, 0, 1.72) @ R(90, 'Y'), tint=(.82, .76, .66), name='rope-coil')
    tube([(.05, .06, 1.6), (.05, .04, 1.1), (.05, .02, .5)], .03, 'cloth', 4, tint=(.8, .74, .64), name='rope')
    beam((1.33, 0, 1.72), (1.52, 0, 1.72), .05, .05, 'dark'); beam((1.5, 0, 1.72), (1.5, .3, 1.72), .05, .05, 'dark'); beam((1.5, .3, 1.72), (1.72, .3, 1.72), .06, .06, 'wood')
    beam((-1.5, 0, 3.0), (1.5, 0, 3.0), .14, .14, 'wood', tint=(.8, .8, .8))
    for sy in (-1, 1):
        e0, e1 = ((-1.5, sy * .95, 2.45), (1.5, sy * .95, 2.45)) if sy < 0 else ((1.5, sy * .95, 2.45), (-1.5, sy * .95, 2.45))      # left to right, seen from outside
        plates(slope_fn(e0, e1, (0, -sy * .97, .62)), 3, 6, 'wood', seed=7 + sy, thick=.03, lift=.045, tintvar=.22, tint=(.62, .58, .56))
        a, b, c, d = Vector(e0), Vector(e1), Vector(e1) + Vector((0, -sy * .97, .62)), Vector(e0) + Vector((0, -sy * .97, .62))
        mesh([a - Vector((0, 0, .03)), b - Vector((0, 0, .03)), c - Vector((0, 0, .03)), d - Vector((0, 0, .03))], [(3, 2, 1, 0)], 'wood', 'flat', tint=(.5, .5, .5), name='soffit')
        for sx in (-1, 1): beam((sx * 1.22, 0, 2.5), (sx * 1.22, sy * .86, 2.5), .1, .1, 'wood', tint=(.8, .8, .8))
    for sx in (-1, 1):                                                       # the gables, closed
        v = [(sx * 1.46, -.93, 2.44), (sx * 1.46, .93, 2.44), (sx * 1.46, 0, 3.04)]
        mesh(v, [(0, 1, 2) if sx > 0 else (2, 1, 0)], 'wood', 'flat', tint=(.7, .7, .7), name='gable')
    # a bucket on the rim
    lathe([(0, 0), (.15, 0), (.19, .3), (.165, .3), (.14, .05), (0, .05)], 'wood', 9, M=T(-.55, -.72, H0 + .1) @ R(15), tint=(.9, .9, .9))
    hoop(.18, .014, 'dark', 9, 4, 0, 180, M=T(-.55, -.72, H0 + .4) @ R(15) @ R(90, 'X'))
    return finish()

def shrine():
    rnd = begin('shrine-small')
    block(rnd, 2.3, 2.0, .2, T(0, 0, 0), bevel=.04); block(rnd, 1.75, 1.5, .2, T(0, .08, .2), bevel=.04)
    st = block(rnd, 1.0, .58, 1.5, T(0, .28, .4), bevel=.045, taper=.9); block(rnd, 1.3, .86, .16, T(0, .28, 1.9), bevel=.03)
    block(rnd, 1.1, .7, .3, T(0, .28, 2.06), bevel=.04, taper=.55)
    apply(st)
    for side in (-1, 1): glyph(st, 0, 1.3, .24, .31, side, seg=18, rays=8, lift=.014)
    # the sun on top: a gold disc on edge with a dark heart, rays round it; it shows from the front and the back
    C = T(0, .28, 2.36 + .5)
    box(.16, .16, .22, 'trim', bevel=.02, M=T(0, .28, 2.34))
    lathe([(0, -.045), (.36, -.045), (.40, 0), (.36, .045), (0, .045)], 'trim', 16, M=C @ R(90, 'X'))
    lathe([(0, -.065), (.2, -.065), (.2, .065), (0, .065)], 'dark', 12, M=C @ R(90, 'X'))
    for i in range(10):
        if i in (7, 8): continue                                              # where it stands on its foot
        box(.085, .06, .2 if i % 2 else .13, 'trim', taper=.25, M=C @ R(i * 36 + 18 - 90, 'Y') @ T(0, 0, .43))
    # the offering: a bronze bowl with a small flame, a little heap of blossom, a few stones
    lathe([(0, 0), (.1, 0), (.12, .1), (.3, .26), (.32, .3), (.27, .3), (.1, .14), (0, .14)], 'bronze', 12, M=T(0, -.42, .4))
    move(flame(.1, .3, seed=4, n=2), T(0, -.42, .52))
    clump((-.55, -.5, .46), (.2, .16, .1), 'blossom', seed=3, sub=1, lump=.2, flat=.6, shade='flat')
    rubble(rnd, [(1.35, -.7, .2), (-1.3, .9, .24)])
    return finish()

def brazier():
    rnd = begin('brazier'); palette('dark', '#34303a')
    lathe([(0, 0), (.78, 0), (.74, .12), (0, .12)], 'stone', 10, shade='flat', rough=.04, seed=2, tint=(.9, .9, .9))
    for k in range(3):
        a = math.radians(90 + 120 * k); p0 = Vector((.56 * math.cos(a), .56 * math.sin(a), .12)); p1 = Vector((.26 * math.cos(a), .26 * math.sin(a), 1.12))
        beam(p0, p1, .075, .075, 'dark', roll=math.degrees(a)); box(.16, .16, .05, 'dark', M=T(p0.x, p0.y, .12) @ R(math.degrees(a)))
    hoop(.43, .028, 'dark', 12, 4, M=T(0, 0, .58)); hoop(.3, .028, 'dark', 12, 4, M=T(0, 0, 1.06))
    lathe([(0, 1.0), (.2, 1.0), (.46, 1.14), (.6, 1.36), (.63, 1.42), (.57, 1.42), (.42, 1.24), (0, 1.2)], 'bronze', 14)
    hoop(.61, .035, 'trim', 14, 4, M=T(0, 0, 1.4))
    for i in range(5):
        a = rnd.uniform(0, TAU); q = rnd.uniform(0, .3); rock(rnd.uniform(.1, .15), 'dark', seed=30 + i, sub=1, amp=.3, cuts=1, sink=.2, M=T(q * math.cos(a), q * math.sin(a), 1.22), tint=(.8, .7, .7))
    move(flame(.2, .56, seed=5, n=3), T(0, 0, 1.3))
    for i in range(4): ico(.045, 'glow', sub=1, shade='flat', M=T(.3 * math.cos(1.6 * i + .4), .3 * math.sin(1.6 * i + .4), 1.34))     # embers
    return finish()

def lantern_post():
    rnd = begin('lantern-post'); palette('wood', '#7a5a40'); palette('dark', '#34303a')
    block(rnd, .62, .62, .22, R(8), bevel=.04); rubble(rnd, [(.45, -.35, .17), (-.4, .3, .13)])
    box(.2, .2, 3.05, 'wood', bevel=.02, taper=.78, M=T(0, 0, .2) @ R(8) @ R(1.5, 'Y'), tint=(.92, .92, .92))
    box(.3, .3, .07, 'dark', M=T(.02, 0, 3.22) @ R(8)); lathe([(0, 0), (.09, 0), (.05, .12), (0, .14)], 'dark', 6, M=T(.02, 0, 3.29))
    beam((-.14, 0, 2.86), (.95, 0, 2.98), .1, .12, 'wood', bevel=.012, tint=(.85, .85, .85)); beam((.1, 0, 2.3), (.62, 0, 2.9), .07, .08, 'wood', tint=(.8, .8, .8))
    x = .8                                                                    # the lantern hangs here
    for k in range(3): box(.03, .07, .1, 'dark', M=T(x, 0, 2.62 + .1 * k) @ R(90 * (k % 2)))
    box(.36, .36, .13, 'dark', taper=.3, M=T(x, 0, 2.5)); box(.3, .3, .045, 'dark', M=T(x, 0, 2.06))
    for sx in (-1, 1):
        for sy in (-1, 1): box(.035, .035, .42, 'dark', M=T(x + sx * .125, sy * .125, 2.09))
    box(.19, .19, .36, 'glow', M=T(x, 0, 2.12))
    return finish()

def fence():
    """One straight run, 4 long along X, its middle at the origin: three stakes and three split rails, a brace, a
    little growth at the feet. Runs set end to end meet stake beside stake, as hurdles do."""
    rnd = begin('fence'); palette('wood', '#7a5a40')
    for i, x in enumerate((-1.88, .04, 1.88)):
        h = (1.46, 1.3, 1.52)[i]; r = (.125, .11, .13)[i]                # stout, so that it still shows at playing size
        lathe([(0, 0), (r * 1.1, 0), (r, h - .16), (r * .55, h - .04), (0, h)], 'wood', 6, shade='flat', phase=rnd.random(), rough=.012, seed=i,
              M=T(x, .03 * (i - 1), .012) @ R((3, -2, 2.5)[i], 'Y') @ R((-2, 1.5, 2)[i], 'X'), tint=tone(rnd, .2))
    for k, (z0, z1) in enumerate(((1.06, 1.13), (.7, .64), (.3, .34))):                # the rails, on the front of the stakes
        beam((-2., -.15, z0), (2., -.15, z1), .17, .08, 'wood', bevel=.02, roll=(4, -5, 3)[k], tint=tone(rnd, .22))
    beam((-1.8, .15, .2), (-.05, .15, 1.04), .14, .06, 'wood', roll=6, tint=(.78, .76, .74))                  # a brace on the back
    for x, y, q in ((-1.72, -.24, .18), (.18, .2, .15), (1.72, -.2, .2)):
        clump((x, y, q * .45), (q * 1.25, q, q * .6), 'moss', seed=int(x * 9) + 20, sub=1, lump=.3, flat=.55, shade='flat')
    return finish()

MODELS = {'well': well, 'shrine-small': shrine, 'brazier': brazier, 'lantern-post': lantern_post, 'fence': fence}
if __name__ == '__main__': run(MODELS)
