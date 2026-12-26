"""A camp: tent-a (a round pavilion) and tent-b (a ridge tent with an awning).

  /opt/homebrew/bin/blender -b -P tools/art3d/props_tents.py -- tent-a        (add  dry  to try it; no name: both)

Undyed canvas with one dyed band each, wooden poles, pegs and ropes, a small lantern at the door. The front is -Y.
Footprint radius about 2.2, as the game expects. The game shows cloth from the outside only, so every cloth part is
closed or has two faces.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *
from props_ruins import tone

RED, SLATE, ROPE = (.74, .42, .36), (.52, .6, .74), (.62, .58, .52)

def lantern(x, y, z):
    box(.13, .13, .035, 'dark', M=T(x, y, z - .02)); box(.095, .095, .14, 'glow', M=T(x, y, z)); box(.15, .15, .05, 'dark', taper=.4, M=T(x, y, z + .14))

def pegs(rnd, pairs, r=.02):
    """Ropes from a high point to a peg in the ground."""
    tubes([([Vector(a), Vector(b)], [r, r], 4) for a, b in pairs], 'cloth', shade='flat', name='ropes', tint=ROPE)
    for a, b in pairs:
        d = (Vector(b) - Vector(a)); d.z = 0; yaw = math.degrees(math.atan2(d.y, d.x))
        box(.07, .07, .26, 'wood', taper=.6, M=T(b[0], b[1], .02) @ R(yaw) @ R(-22, 'Y'), tint=tone(rnd, .2))

def tent_a():
    rnd = begin('tent-a'); palette('cloth', '#d6c8ac'); RW, HW, HP = 1.72, 1.08, 3.0; turn = R(22.5); kw = dict(seg=16, flute=(8, .07), cap=(False, False), M=turn)
    lathe([(RW, 0), (RW * .97, HW - .1)], 'cloth', name='wall', **kw)
    lathe([(RW * .97, HW - .1), (RW * 1.09, HW + .02), (RW * 1.07, HW + .1)], 'cloth', name='eave', tint=RED, **kw)
    lathe([(RW * 1.07, HW + .1), (.98, 2.12), (.3, HP - .32)], 'cloth', name='roof', **kw)
    lathe([(.3, HP - .32), (.13, HP - .1), (0, HP - .07)], 'cloth', 16, flute=(8, .07), cap=(False, True), M=turn, name='crown', tint=RED)
    beam((0, 0, HP - .2), (0, 0, HP + .3), .07, .07, 'wood'); ico(.085, 'trim', sub=1, M=T(0, 0, HP + .33))
    box(.2, .025, .5, 'cloth', taper=.12, M=T(.03, 0, HP + .13) @ R(20) @ R(90, 'Y'), tint=RED, name='pennant')
    yd = -RW * .93                                                                           # the wall where the door is
    box(.74, .16, 1.0, 'dark', M=T(0, yd - .01, 0), fixed=.6, name='door')
    for sx in (-1, 1): box(.34, .05, 1.02, 'cloth', taper=.45, M=T(sx * .55, yd - .12, .03) @ R(sx * 14) @ R(sx * 7, 'Y'), tint=(.9, .88, .86), name='flap')
    beam((.62, yd + .02, 1.04), (.62, yd - .2, 1.04), .035, .035, 'dark'); lantern(.62, yd - .17, .84)
    ropes = []
    for k in (0, 2, 3, 5, 6):                                                                # the ropes run out from the poles (not across the door)
        a = math.radians(22.5 + 45 * k); ropes.append(((RW * 1.08 * math.cos(a), RW * 1.08 * math.sin(a), HW + .05), (2.2 * math.cos(a), 2.2 * math.sin(a), .1)))
    pegs(rnd, ropes)
    box(.5, .4, .34, 'wood', bevel=.02, M=T(-1.3, -1.52, 0) @ R(28), tint=tone(rnd, .2)); box(.3, .3, .24, 'wood', bevel=.02, M=T(-1.27, -1.5, .34) @ R(50), tint=tone(rnd, .2))
    lathe([(0, 0), (.2, 0), (.24, .2), (.14, .36), (0, .4)], 'cloth', 7, M=T(1.45, -1.42, 0), tint=(.8, .74, .62), name='sack')
    return finish()

def tent_b():
    rnd = begin('tent-b'); palette('cloth', '#cdc3b0'); Y0, Y1, WD, HR = -.95, 1.7, 1.42, 2.3; N = 5
    rings, tints = [], []
    for i in range(N + 1):
        t = i / N; y = lerp(Y0, Y1, t); sag = math.sin(math.pi * t); hr = HR - .1 * sag; row, tn = [], []
        side = [(0., hr), (WD * .36 - .05 * sag, hr * .64), (WD * .72 - .06 * sag, hr * .28), (WD * .86, hr * .14), (WD, 0.)]       # from the ridge down one slope
        pts = side + [(-x, z) for x, z in reversed(side[1:])]
        for x, z in pts: row.append((x, y, z)); tn.append(SLATE if z < hr * .2 else (1., 1., 1.))
        rings.append(row); tints += tn
    loft(rings, 'cloth', cap=(True, True), name='tent', tint=np.array(tints))
    for y in (Y0 - .03, Y1 + .03): beam((0, y, 0), (0, y, HR + .42), .085, .085, 'wood', tint=tone(rnd, .15))
    beam((0, Y0 - .2, HR + .06), (0, Y1 + .2, HR + .06), .07, .07, 'wood', tint=(.85, .85, .85))
    mesh([(-.6, Y0 - .012, 0), (.6, Y0 - .012, 0), (0, Y0 - .012, 1.7)], [(0, 1, 2)], 'dark', 'flat', name='door', fixed=.6)
    for sx in (-1, 1): box(.3, .045, 1.5, 'cloth', taper=.25, M=T(sx * .7, Y0 - .06, .035) @ R(sx * 10, 'Y'), tint=(.9, .88, .86), name='flap')
    box(.2, .025, .46, 'cloth', taper=.12, M=T(.03, Y0 - .03, HR + .28) @ R(-25) @ R(90, 'Y'), tint=SLATE, name='pennant')
    # the awning: a sheet from the gable out to two poles, sagging between them
    ya, za, wa = -2.0, 1.5, 1.0; rings, tints = [], []                                      # one closed sheet, swept from its front edge back to the gable
    for j in range(4):
        t = 1 - j / 3; y = lerp(Y0 - .02, ya, t); w = lerp(.86, wa, t); z = lerp(1.86, za, t); top = []
        for k in range(5):
            u = k / 4; top.append((lerp(-w, w, u), y, z - .1 * math.sin(math.pi * u) * math.sin(math.pi * min(1., t * 1.4)) - .05 * math.sin(math.pi * t)))
        rings.append(top + [(x, y_, z_ - .035) for x, y_, z_ in reversed(top)]); tints += [SLATE if j == 0 else (.96, .95, .93)] * 10
    loft(rings, 'cloth', cap=(True, True), name='awning', tint=np.array(tints))
    for sx in (-1, 1): beam((sx * (wa - .04), ya + .04, 0), (sx * (wa - .04), ya + .04, za - .01), .06, .06, 'wood', tint=tone(rnd, .15))
    pegs(rnd, [((0, Y1 + .03, HR + .3), (.85, 2.02, .1)), ((0, Y1 + .03, HR + .3), (-.85, 2.02, .1)), ((wa - .04, ya + .04, za - .06), (1.42, -1.66, .1)), ((-wa + .04, ya + .04, za - .06), (-1.42, -1.66, .1)),
                ((WD * .72, Y0 + .9, HR * .3), (2.12, Y0 + .9, .1)), ((-WD * .72, Y0 + .9, HR * .3), (-2.12, Y0 + .9, .1))])
    box(.52, .42, .36, 'wood', bevel=.02, M=T(-.55, -1.55, 0) @ R(-12), tint=tone(rnd, .2)); lantern(-.55, -1.55, .38)
    lathe([(0, -.42), (.15, -.42), (.15, .42), (0, .42)], 'cloth', 8, M=T(.55, -1.5, .15) @ R(25) @ R(90, 'Y'), tint=SLATE, name='bedroll')
    return finish()

MODELS = {'tent-a': tent_a, 'tent-b': tent_b}
if __name__ == '__main__': run(MODELS)
