"""Landmark of Hollowmere: a drowned, leaning bell tower with a great bronze bell.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_lm_hollowmere.py -- lm-hollowmere        (add  dry  to try it)

The tower stands on the lake bed; the game's water cuts it 1.7 to 2.6 above the origin, so the lowest three units are
a plain stepped foot. It is built upright and then leant as a whole (LEAN degrees toward the front right); the bell and
the lantern are hung afterwards, so they hang plumb in a leaning belfry. A quarter of the slates is gone at the
front left corner of the roof: the rafters show, and the bell's crown through them.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lm_common import *

LEAN, LEAN_AZ, SHIFT = 7.5, -35., .5       # degrees of lean, the direction it leans to, how far the foot is moved back
ZB = -.6                                   # the foot starts under the lake bed (the lean lifts one side of it)
Z1, Z2 = 1.75, 6.9                         # the shaft
A1, A2 = 1.62, 1.52                        # its half width at the bottom and the top
ZF = Z2 + .36                                 # belfry floor
ZS = ZF + .90                                 # springing of the arches
RA, BH, WT = 1.12, 1.72, .42               # arch radius, half width of the belfry, its wall thickness
ZT = ZS + 1.30                             # top of the arch frames
E, ZE, ZA = 1.97, ZT + .23, 12.6             # roof: half width at the eaves, eaves height, apex
NR = 8                                     # rows of slates

def hollowmere():
    rnd = begin('lm-hollowmere'); r = random.Random(11)
    palette('stone_dark', '#5f7177'); palette('roof', '#43535a'); palette('wood', '#5a493b'); palette('moss', '#6f8c4c')
    palette('bronze', '#b98a48'); palette('glow', '#ffcf80', emit='#ffac48', strength=5.)
    recipe('stone_dark', edge=.24, mottle=.07, ground=0.)
    ST = 'stone_dark'

    # ---- the foot: four stepped courses of big blocks, a sloping water table on top
    for k in range(4):
        z0 = ZB + .5 * k; h0 = 2.22 - .075 * k
        sweep_blocks([(h0, z0), (h0 - .02, z0 + .45), (h0 - .075, z0 + .5)], square_frames(4 if k % 2 == 0 else 5, seed=k), ST, seed=10 + k, gap=.045, depth=.06, name='foot')
    sweep_blocks([(1.92, 1.4), (1.90, 1.48), (A1 + .04, Z1 + .03), (A1 - .04, Z1 + .03)], square_frames(4, seed=5), ST, seed=15, ptint=[.9, 1.05, 1.0, .8], name='watertable')

    # ---- the shaft: four coursed faces with slits, slightly battered
    NC = 12; vs = [j / NC for j in range(NC + 1)]; H = Z2 - Z1; batter = (A1 - A2) / H
    corners = [(-A1, -A1), (A1, -A1), (A1, A1), (-A1, A1)]
    slits = {0: [(7, .5), (10, .5)], 1: [(8, .5)], 2: [(8, .5), (10, .5)], 3: [(7, .5)]}
    faces = []
    for s in range(4):
        p0, p1 = corners[s], corners[(s + 1) % 4]; fn = wall_fn((p0[0], p0[1], Z1), (p1[0], p1[1], Z1), H, lean=batter); faces.append(fn)
        wall_slits(fn, vs, 4, [(row, u - .028, u + .028) for row, u in slits[s]], ST, deep=.3, seed=30 + 7 * s, gap=.035, depth=.05, tintvar=.13)

    # ---- the corners: clasping buttresses in two stages with sloped set-offs, quoins above
    def stack(cx, cy, z0, z1, n, size, proud, quoin=False, seed=0, bev=0):
        rr = random.Random(seed); h = (z1 - z0) / n; sx, sy = (1 if cx > 0 else -1), (1 if cy > 0 else -1)
        for i in range(n):
            a, b = (size, size) if not quoin else ((size * 1.25, size * .8) if i % 2 else (size * .8, size * 1.25))
            a += rr.uniform(-.015, .015); b += rr.uniform(-.015, .015); tv = 1 - .12 * rr.random()
            box(a, b, h - .03, ST, bevel=bev, M=T(sx * (abs(cx) + proud - a / 2), sy * (abs(cy) + proud - b / 2), z0 + h * i), tint=(tv, tv, tv), name='buttress')
    for cx, cy in corners:
        sx, sy = (1 if cx > 0 else -1), (1 if cy > 0 else -1)
        stack(cx, cy, 1.42, 4.0, 6, .88, .27, seed=hash((cx, cy)) % 97)
        box(.88, .88, .26, ST, taper=.84, M=T(sx * (A1 + .27 - .44), sy * (A1 + .27 - .44), 4.0), tint=(1.05, 1.05, 1.05), name='setoff')
        stack(cx, cy, 4.2, 5.45, 3, .72, .17, seed=hash((cx, cy)) % 89 + 3)
        box(.72, .72, .3, ST, taper=.78, M=T(sx * (A1 + .17 - .36), sy * (A1 + .17 - .36), 5.45), tint=(1.05, 1.05, 1.05), name='setoff')
        stack(cx * (A2 + .02) / A1, cy * (A2 + .02) / A1, 5.75, Z2 - .02, 3, .52, .05, quoin=True, seed=hash((cx, cy)) % 83 + 5)

    # ---- a string course at the first set-off, the corbel course that carries the wider belfry, its floor
    az = A1 - batter * (4.02 - Z1)
    sweep_blocks([(az - .02, 4.0), (az + .09, 4.05), (az + .09, 4.15), (az - .02, 4.22)], square_frames(3, seed=7), ST, seed=17, ptint=[.85, 1.05, 1.08, .9], name='string')
    sweep_blocks([(A2 - .03, Z2 - .04), (BH + .06, ZF - .17), (BH + .06, ZF), (BH - .3, ZF)], square_frames(4, seed=8), ST, seed=18, ptint=[.8, 1.0, 1.08, .9], gap=.04, name='corbel')
    mesh([(-BH, -BH, ZF - .01), (BH, -BH, ZF - .01), (BH, BH, ZF - .01), (-BH, BH, ZF - .01)], [(0, 1, 2, 3)], ST, name='floor', tint=(.6, .6, .6))

    # ---- the belfry: four corner piers, four arches whose stones run out to the corners like rays, corner posts between
    for cx, cy in corners:
        sx, sy = (1 if cx > 0 else -1), (1 if cy > 0 else -1)
        for i in range(2):
            tv = 1 - .12 * r.random(); box(.62, .62, (ZS - ZF) / 2 - .03, ST, M=T(sx * (BH - .3), sy * (BH - .3), ZF + (ZS - ZF) / 2 * i), tint=(tv, tv, tv), name='pier')
        for i in range(3):
            tv = 1 - .12 * r.random(); h = (ZT - ZS) / 3; box(WT + .02, WT + .02, h - .03, ST, M=T(sx * (BH - WT / 2), sy * (BH - WT / 2), ZS + h * i), tint=(tv, tv, tv), name='post')
    for s in range(4):
        wedge_arch(RA, BH - WT, ZT - ZS, WT, n=7, mat=ST, seed=40 + s, M=R(90 * s) @ T(0, -(BH - WT / 2), ZS), tintvar=.14)
    sweep_blocks([(BH, ZT - .04), (BH + .02, ZT + .02), (E - .1, ZT + .14), (E - .1, ZT + .25), (BH - .5, ZT + .25), (BH - .5, ZT + .1)], square_frames(3, seed=9), ST, seed=19,
                 ptint=[.85, .95, 1.05, 1.08, .95, .8], name='cornice')
    beam((-BH + .25, 0, ZT - .08), (BH - .25, 0, ZT - .08), .36, .34, 'wood', bevel=.02, name='headstock')

    # ---- the roof: four steep slopes of slate on a deck of boards; the front left corner has lost its slates
    A = Vector((0, 0, ZA)); C = [Vector((-E, -E, ZE)), Vector((E, -E, ZE)), Vector((E, E, ZE)), Vector((-E, E, ZE))]
    def lost(u, v):                                          # how far from the damaged hip (u = 0) the slates are gone
        return v < .8 and u * (1 - v) * 2 * E < 1.8 - 1.2 * v
    def gone(s, u, v): return lost(u, v) if s == 0 else (lost(1 - u, v) if s == 3 else False)
    for s in range(4):
        p0, p1 = C[s], C[(s + 1) % 4]; n = (p1 - p0).cross(A - (p0 + p1) / 2).normalized()
        fn = lambda u, v, p0=p0, p1=p1, n=n: ((p0.lerp(p1, u)).lerp(A, v * .97), n)
        for j in range(NR):                                  # the deck: one board to a row, cut short where the roof is open
            v0, v1 = j / NR, (j + 1) / NR; ua, ub = 0., 1.
            if s in (0, 3):
                us = [k / 40 for k in range(41) if not gone(s, k / 40, (v0 + v1) / 2)]
                if not us: continue
                ua, ub = min(us), max(us)
                if ua > 0: ua = min(ua + r.uniform(-.02, .05), ub)
                if ub < 1: ub = max(ub - r.uniform(-.02, .05), ua)
            if ub - ua < .02: continue
            P = lambda u, v, d: Vector(fn(u, v)[0]) - n * d
            hexa([P(ua, v0, .09), P(ub, v0, .09), P(ub, v1, .09), P(ua, v1, .09), P(ua, v0, .02), P(ub, v0, .02), P(ub, v1, .02), P(ua, v1, .02)], 'wood', name='deck', tint=(.62, .62, .62))
        plates_keep(fn, NR, [8, 7, 6, 5, 4, 3, 2, 1], 'roof', keep=lambda j, u, v, s=s: not gone(s, u, v), seed=50 + s, thick=.035, lift=.06, tintvar=.2, name='slates')
    hip = lambda k, v, d=0.: C[k].lerp(A, v * .97) + Vector((0, 0, d))
    for k in (1, 2, 3): beam(hip(k, -.02, .05), hip(k, .98, .05), .16, .09, 'roof', tint=(.8, .8, .8), name='hipcap')
    beam(hip(0, .8, .05), hip(0, .98, .05), .16, .09, 'roof', tint=(.8, .8, .8), name='hipcap')
    box(.42, .42, .34, 'dark', taper=.25, M=T(0, 0, ZA - .3), name='apex')
    # the timbers that show: the hip rafter, jack rafters and battens of the open corner, wall plates under the eaves
    W = 'wood'; inset = Vector((0, 0, -.13))
    beam(hip(0, 0.) + inset, hip(0, .86) + inset, .13, .16, W, name='rafter')
    for u in (.2, .42):
        for s in (0, 3):
            p0, p1 = C[s], C[(s + 1) % 4]; uu = u if s == 0 else 1 - u
            beam(p0.lerp(p1, uu) + inset, hip(0, min(2 * u, .86)) + inset, .1, .13, W, name='rafter')
    for v in (.22, .45, .66):
        for s in (0, 3):
            p0, p1 = C[s], C[(s + 1) % 4]; reach = (1.8 - 1.2 * v) / (2 * E * (1 - v)) + .06; uu = reach if s == 0 else 1 - reach
            beam(hip(0, v) + inset * .5, (p0.lerp(p1, uu)).lerp(A, v * .97) + inset * .5, .07, .06, W, name='batten')
    for k in (0, 3): beam(C[k] + Vector((.12 if C[k].x < 0 else -.12, .12 if C[k].y < 0 else -.12, .07)), C[(k + 1) % 4] + Vector((.12 if C[(k + 1) % 4].x < 0 else -.12, .12 if C[(k + 1) % 4].y < 0 else -.12, .07)), .14, .12, W, name='plate')
    # a bent finial with a small gold sun
    tube([(0, 0, ZA - .05), (0, 0, ZA + .2), (.05, -.03, ZA + .36), (.14, -.07, ZA + .48)], [.05, .045, .04, .03], 'dark', 5, name='finial')
    for turn in (0, 180): sun_disc(.16, rays=8, ray=.62, thick=.03, M=T(.16, -.08, ZA + .64) @ R(-18, 'Y') @ R(turn) @ R(90, 'X'))

    # ---- lean the whole tower, bury its foot, paint the wet band and the tide line
    tower = scene_parts(); d = sph(LEAN_AZ, 0)
    M = T(*(-d * SHIFT)) @ Matrix.Rotation(math.radians(LEAN), 4, Vector((-d.y, d.x, 0)))
    move(tower, M); bpy.context.view_layer.update()
    for o in tower:
        if world_co(o)[:, 2].min() < 0: apply(o); cut(o, (0, 0, 0), (0, 0, -1), fill=False)
    def wet(co):
        z = co[:, 2] + .12 * np.sin(co[:, 0] * 2.1 + co[:, 1] * 1.7); dark = 1 - .36 * (1 - smooth(2.3, 3.5, z))
        g = smooth(2.0, 2.7, z) * (1 - smooth(2.9, 4.1, z)); return dark[:, None] * mix3((1, 1, 1), (.78, 1.10, .66), g)
    tint_fn([o for o in tower if o.data.materials and o.data.materials[0].name == ST], wet)

    # ---- the great bell, hung plumb from the headstock
    hang = M @ Vector((0, 0, ZT - .27))
    bp = bell(1.02, 1.42, 'bronze', seg=18, M=T(*hang))
    tint_fn(bp[0], lambda co: mix3((1, 1, 1), (.72, 1.0, .86), smooth(hang.z - .5, hang.z - 1.5, co[:, 2]) * .55))

    # ---- the lantern at the upper front slit
    arm = M @ Vector((-.42, -A2 - .5, 6.58)); beam(M @ Vector((-.42, -A2 + .1, 6.58)), arm + Vector((0, -.06, 0)), .06, .06, 'dark', name='bracket')
    lamp(arm, drop=.22, size=.25)

    # ---- what is left of the landing stage: a stump of walkway running out to the left, its end fallen in, lone posts beyond
    wood = []
    def post(x, y, top, lean_az, lean, rad=.15):
        p = Vector((x, y, rad * math.sin(math.radians(lean)) + .004)); q = p + sph(lean_az, 90 - lean) * top
        wood.append(tube([p, p.lerp(q, .5), q], [rad * 1.08, rad, rad * .92], 'wood', 6, shade='auto', rough=.06, seed=int(abs(x * 31 + y * 17)) % 97, name='post'))
        return q
    DZ = 2.86                                                # the deck: above the highest water
    for x in (-2.42, -3.34):
        post(x, -1.62, 3.3 + r.uniform(-.1, .15), r.uniform(0, 360), 3); post(x - .05, -.78, 3.25 + r.uniform(-.1, .15), r.uniform(0, 360), 3)
        wood.append(beam((x, -1.75, DZ - .2), (x, -.65, DZ - .2), .14, .16, 'wood', name='joist'))
    for y in (-1.45, -.95): wood.append(beam((-2.2, y, DZ - .06), (-3.72, y, DZ - .06), .1, .12, 'wood', name='stringer'))
    for i, x in enumerate((-2.3, -2.57, -2.84, -3.38, -3.65)):
        tv = r.uniform(.8, 1.); wood.append(box(.23, .95 + r.uniform(-.08, .08), .06, 'wood', M=T(x, -1.2 + r.uniform(-.04, .04), DZ + .03) @ R(r.uniform(-4, 4)), tint=(tv, tv, tv), name='plank', base=False))
    wood.append(box(.23, .9, .06, 'wood', M=T(-3.93, -1.22, DZ - .12) @ R(6) @ R(-38, 'Y'), tint=(.85, .85, .85), name='plank', base=False))
    post(-4.2, -1.66, 2.75, 290, 9, .14); post(-4.3, -.74, 2.4, 60, 7, .13); post(-4.66, -1.2, 1.95, 20, 14, .12)
    tint_fn(wood, lambda co: mix3((.62, .66, .64), (1, 1, 1), smooth(2.2, 3.0, co[:, 2])))

    # ---- moss: on the set-offs, the corbel course and the roof
    spots = [M @ Vector((sx * (A1 + .1), sy * (A1 + .1), 4.27)) for sx, sy in ((1, -1), (-1, 1), (-1, -1))] + [M @ Vector((sx * (A1 + .02), sy * (A1 + .02), 5.76)) for sx, sy in ((1, 1), (-1, -1))]
    spots += [M @ Vector((x, y, ZF - .1)) for x, y in ((BH + .02, .6), (-.8, BH + .02), (-BH - .02, -.9))]
    lumps(spots, .2, 'moss', seed=3, flat=.5)
    report()
    return finish(water=2.15)

run({'lm-hollowmere': hollowmere})
