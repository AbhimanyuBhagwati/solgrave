"""Landmark of the Pale Orchards: a pale stone rotunda shrine with a great blossom tree growing through it.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_lm_orchards.py -- lm-orchards        (add  dry  to try it)

Three round steps, eight fluted columns, a round entablature with a thin gold line, and the ribs of a dome that is
open to the sky: two ribs are gone and one is broken, so the oculus ring is only an arc. The tree stands in the middle;
its boughs leave between the ribs and its blossom spreads above the ring. Columns and ribs stand at 22.5 + 45 k
degrees, so the front (-Y) is an opening between two columns; the altar stands in it.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lm_common import *

A0 = 22.5                                  # the first column
GONE = (4, 5)                              # ribs that fell (202.5 and 247.5 degrees: the front left)
HALF = (1,)                                # a rib broken half way up (67.5: the back)
SH = .30                                   # height of a step
STEPS = [(4.46, 24), (4.06, 22), (3.66, 20)]          # radius and number of blocks of the three steps
ZF = 3 * SH                                # the floor
RC, CR, CH = 3.08, .32, 3.6                 # columns: ring radius, shaft radius, height
Z2 = ZF + CH                               # underside of the entablature
ZD = Z2 + .92                              # its top: the dome springs from here
RF = RC - .56                              # where the floor paving begins, inside the top step
RD = RC                                    # radius of the dome (rib centre line)

def surf(r):
    """Height of the plinth at radius r."""
    for k, (rs, n) in reversed(list(enumerate(STEPS))):
        if r <= rs: return (k + 1) * SH
    return 0.

def orchards():
    rnd = begin('lm-orchards')
    palette('stone', '#dad2c0'); palette('bark', '#5d4a40'); palette('leaf', '#9ab585'); palette('moss', '#86995c')
    palette('glow', '#ffd28a', emit='#ffb050', strength=4.5)

    # ---- the plinth: three round steps, each a ring of blocks; moss in the joints of the lowest
    for k, (r, n) in enumerate(STEPS):
        z0, z1 = k * SH, (k + 1) * SH
        foot = ((.66, .82, .58), (.84, .92, .80), .93)[k]; jt = ((.40, .56, .32), (.52, .60, .46), .62)[k]
        if k < 2: prof = [(r, z0), (r, z1 - .045), (r - .045, z1), (STEPS[k + 1][0] - .12, z1)]; pt = [foot, 1.02, 1.10, .86]
        else: prof = [(r, z0), (r, z1 - .045), (r - .045, z1), (RF + .04, z1), (RF, z1 - .045)]; pt = [foot, 1.02, 1.10, .95, .62]
        sweep_blocks(prof, ring_frames(n, seed=10 + k, jitter=.3), 'stone', ptint=pt, jtint=jt, seed=20 + k, name='step')
    floor = lambda u, v: ((lerp(RF, .5, v) * math.cos(TAU * u), lerp(RF, .5, v) * math.sin(TAU * u), ZF), (0, 0, 1))
    masonry(floor, [0, .40, .74, 1.], [14, 10, 6], 'stone', wrap=True, useg=2, seed=31, gap=.03, depth=.04, tintvar=.12, name='floor')

    # ---- eight columns
    for k in range(8):
        a = A0 + 45 * k; column_lite(CR, CH, 'stone', M=T(*polar(RC, a, ZF)) @ R(a))

    # ---- the entablature: architrave blocks from column to column, a gold line, frieze and cornice
    sweep_blocks([(RC - .34, Z2 + .34), (RC - .34, Z2), (RC + .32, Z2), (RC + .32, Z2 + .34)], ring_frames(8, A0, A0 + 360, useg=3, jitter=0), 'stone', seed=40, name='architrave')
    lathe([(RC + .32, Z2 + .335), (RC + .36, Z2 + .345), (RC + .36, Z2 + .395), (RC + .30, Z2 + .405)], 'trim', 48, cap=(False, False), name='goldline')
    sweep_blocks([(RC + .30, Z2 + .40), (RC + .30, Z2 + .66), (RC + .48, Z2 + .78), (RC + .48, Z2 + .92), (RC - .36, Z2 + .92), (RC - .36, Z2 + .34)],
                 ring_frames(12, A0 + 11.25, A0 + 371.25, useg=2, jitter=.2, seed=41), 'stone', ptint=[.94, .98, 1.04, 1.08, 1.0, .9], seed=42, name='cornice')

    # ---- the dome: ribs over the columns, and what is left of the oculus ring
    PH = 61.
    for k in range(8):
        a = math.radians(A0 + 45 * k); path = arc_path((0, 0, ZD), RD, 0., PH, (math.cos(a), math.sin(a), 0), (0, 0, 1))
        keep, broken = ([0], [0]) if k in GONE else (([0, 1, 2], [2]) if k in HALF else (None, ()))
        chain_blocks(path, 7, .36, .42, 'stone', keep=keep, broken=broken, seed=50 + k, name='rib')
    sweep_blocks([(1.44, ZD + 2.62), (1.40, ZD + 3.04), (1.00, ZD + 3.06), (1.04, ZD + 2.72)], ring_frames(11, 278.5, 531.5, useg=2, jitter=.25, seed=60),
                 'stone', closed=True, chip=.14, seed=61, name='oculus')

    # ---- the tree: a thick old trunk, six boughs rising steeply through the gaps between the ribs, a leader through the oculus
    r = random.Random(7); limbs = []
    trunk = limb((0, 0, ZF - .04), (0, 0, 1), 4.5, .95, .60, 6, bend=.045, pull=(-.02, -.015, 0), rnd=r, level=0, straight=1); limbs.append(trunk)
    tp, td, _ = on_limb(trunk, 1.)
    leader = limb(tp, (.03, .02, 1), 5.3, .46, .24, 6, bend=.05, pull=(.01, .01, .1), rnd=r, level=1); limbs.append(leader)
    boughs, twigs = [], []
    for az, el, t, ln, r0 in ((240, 55, .90, 5.8, .46), (182, 59, .97, 5.4, .36), (135, 58, .94, 5.5, .38), (90, 60, 1., 5.3, .34), (0, 58, .96, 5.5, .38), (315, 57, .92, 5.6, .40)):
        p, d, pr = on_limb(trunk, t)
        b = limb(p, sph(az, el), ln, r0, r0 * .4, 6, bend=.045, pull=(0, 0, -.02), rnd=r, level=1, straight=2); limbs.append(b); boughs.append(b)
        for j, t2 in enumerate((.62, .84)):
            p2, d2, r2 = on_limb(b, t2); side = d2.cross(Vector((0, 0, 1))).normalized() * (1 if (j + len(boughs)) % 2 else -1)
            tw = limb(p2, d2 * .5 + side * .8 + Vector((0, 0, .45)), r.uniform(1.2, 1.6), r2 * .6, r2 * .25, 3, bend=.1, pull=(0, 0, .1), rnd=r, level=2); limbs.append(tw); twigs.append(tw)
    lp, ld, lr = on_limb(leader, 1.); crown = []
    for j in range(3):
        c = limb(lp, sph(60 + 120 * j + r.uniform(-20, 20), 42), r.uniform(1.5, 1.8), lr * .7, lr * .3, 3, bend=.1, pull=(0, 0, .1), rnd=r, level=2); limbs.append(c); crown.append(c)
    limbs_mesh(limbs, 'bark', sides=(10, 7, 5), rough=.06, flare=.42, seed=3, tint=(1.2, 1.14, 1.08), ao=.85)

    # ---- roots spilling over the steps, between the columns: some reach the ground, some stop on a step
    items = []; R1, R2, R3 = (q for q, n in STEPS)
    for az, ph, reach in ((2, 0., 3), (47, 1.3, 2), (92, 2.1, 3), (137, 3.3, 1), (181, 4.2, 3), (226, 5.0, 2), (314, 6.1, 3)):
        ctrl = [(.5, ZF + 1.0, .30), (1.0, ZF + .36, .27), (1.6, ZF + .13, .21), (2.3, ZF + .10, .17), (3.0, ZF + .09, .15), (R3 - .12, ZF + .08, .135)]
        if reach >= 2: ctrl += [(R3 + .17, 2 * SH + .08, .125), (R2 - .08, 2 * SH + .07, .12)]
        if reach >= 3: ctrl += [(R2 + .17, SH + .07, .11), (R1 - .08, SH + .06, .10), (R1 + .13, .09, .075), (R1 + .32, .02, 0.)]
        else: q, z, w = ctrl[-1]; ctrl.append((q + .22, z - .07, 0.))
        ctrl = [tuple(polar(q, az + 6. * math.sin(q * 1.3 + ph), z)) + (w,) for q, z, w in ctrl]
        sp = spline(ctrl, len(ctrl) + 1); items.append(([c[:3] for c in sp], [max(float(c[3]), 0.) for c in sp[:-1]] + [0.], 5))
    tubes(items, 'bark', rough=.05, seed=4, name='roots', tint=(1.2, 1.14, 1.08), ao=.85)

    # ---- blossom: a broad cloud above the dome: a lobe over the end of every bough and twig, the crown above the leader
    spots = []
    for k, b in enumerate(boughs):
        p, d, _ = on_limb(b, 1.); q = 1.8 if k == 0 else r.uniform(1.4, 1.6); c = p + Vector((0, 0, .45)); c.x *= .93; c.y *= .93
        spots.append((c, (q, q * r.uniform(.88, 1.), q * .64)))
    for tw in twigs:
        p, d, _ = on_limb(tw, 1.); q = r.uniform(.95, 1.25); spots.append((p + Vector((0, 0, .25)), (q, q, q * .6)))
    spots.append((lp + Vector((0, 0, 1.4)), (2.3, 2.2, 1.3)))
    for az, q in ((20, 1.35), (95, 1.25), (165, 1.4), (245, 1.45), (320, 1.3)):      # round the leader, under the crown
        spots.append((lp + polar(1.55, az + r.uniform(-12, 12), .25 + r.uniform(-.2, .2)), (q, q * .95, q * .66)))
    for c in crown:
        p, d, _ = on_limb(c, 1.); q = r.uniform(1.35, 1.6); spots.append((p + Vector((0, 0, .3)), (q, q * .95, q * .58)))
    for k, (c, rad) in enumerate(spots):
        t = r.choice([(1, 1, 1), (1, .95, .96), (1, .92, .95), (.98, .97, .93)])
        clump(c, rad, 'blossom', seed=100 + 7 * k, sub=2, lump=.34, flat=.45, tint=t)
    for k, b in enumerate(boughs):                                 # a little green under the blossom
        p, d, _ = on_limb(b, .74); clump(p + Vector((d.x * .1, d.y * .1, .1)), (.8, .75, .42), 'leaf', seed=200 + k, sub=2, lump=.3, flat=.3)
    far = max(math.hypot(c.x, c.y) + rad[0] * 1.17 for c, rad in spots); print('NOTE   canopy reaches about %.2f from the axis' % far, flush=True)

    # ---- the altar in the front opening, a gold sun on it
    lathe([(.52, ZF), (.52, ZF + .09), (.45, ZF + .14), (.42, ZF + .52), (.53, ZF + .60), (.53, ZF + .70), (0, ZF + .70)], 'stone', 12, cap=(False, False), M=T(0, -2.15, 0), name='altar')
    sun_disc(.24, rays=8, ray=.75, M=T(0, -2.15, ZF + .70))

    # ---- four lamps under the entablature
    for a in (45, 135, 225, 315): lamp(polar(RC, a, Z2), drop=.38, size=.22)

    # ---- fallen stones of the dome, moss at the foot, drifts of petals
    for (q, a, turn, tilt, seed) in ((R2 - .2, 214, 30, 14, 1), (R1 - .2, 251, 80, -22, 2), (R1 - .2, 78, 10, 18, 3)):
        box(.36, .5, .42, 'stone', bevel=.02, M=T(*polar(q, a, surf(q) - .05)) @ R(turn) @ R(tilt, 'X'), tint=(.9, .9, .88))
    lumps([polar(R1 + .04, a, 0) for a in (14, 99, 163, 206, 300, 338)] + [polar(R2 + .03, a, SH) for a in (33, 120, 244)], .24, 'moss', seed=5, vary=.3)
    pet = [polar(q, a, surf(q)) for q, a in ((R1 + .2, 228), (R1 - .1, 262), (R2 - .1, 196), (R1 - .1, 150), (R1 + .2, 60), (R2 - .1, 20), (R1 - .1, 330), (3.3, 250), (2.3, 300), (2.1, 205), (3.2, 70), (R1 + .2, 305))]
    lumps(pet, .2, 'blossom', seed=6, flat=.1, vary=.3, top=.3)
    report()
    return finish()

run({'lm-orchards': orchards})
