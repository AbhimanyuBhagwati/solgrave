"""Signs of life: three small houses that can stand in any province.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_life_huts.py -- hut-a      (or hut-b, hut-c, several, or: all; add dry to try)

  hut-a   a round hut: a plastered wall on a stone footing, a cone roof with wide eaves, a smoke cap at the peak
  hut-b   a cottage: plaster in a timber frame, a gable roof, a chimney, a lean-to with firewood at one end
  hut-c   a store on four posts (a granary): plank walls, a pyramid roof, a hatch and a ladder

Each is plain (plaster, wood, roof and one small warm light) so that it fits every province, has its front toward -Y
and something to look at on every side, because the game will turn it at random. The stone of footings and chimneys is
`plaster` tinted to the colour of `stone`, so that a house needs four materials and not five.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lm_common import *

STONE = np.array((.82, .84, .88))          # `plaster` times this is the colour of `stone`
UP = Vector((0, 0, 1))

# ---------------------------------------------------------------- shared parts
def skin(fn, us, vs, mat, holes=(), name='wall', **style):
    """A surface as a grid of faces: fn(u, v) -> (point, outward normal), u running to the right and v upward when
    seen from outside. us, vs: the grid lines; the edges of every hole are added to them. holes: [(u0, u1, v0, v1)],
    left open (a door, a window)."""
    us = sorted(set(list(us) + [x for h in holes for x in h[:2]])); vs = sorted(set(list(vs) + [x for h in holes for x in h[2:]])); nu = len(us)
    V = [tuple(Vector(fn(u, v)[0])) for v in vs for u in us]; F = []
    for j in range(len(vs) - 1):
        for i in range(nu - 1):
            uc, vc = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(h[0] < uc < h[1] and h[2] < vc < h[3] for h in holes): continue
            a = j * nu + i; F.append((a, a + 1, a + nu + 1, a + nu))
    return mesh(V, F, mat, 'auto', None, name, **style)

def back_fn(fn, u0, u1, v0, v1, deep):
    """The flat back of an opening sunk `deep` into the surface fn, as a surface of its own (a door's boards, a pane)."""
    P = lambda u, v: Vector(fn(u, v)[0]) - Vector(fn(u, v)[1]).normalized() * deep
    a, b, c, d = P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1); n = (b - a).cross(d - a).normalized()
    return lambda u, v: (a.lerp(b, u).lerp(d.lerp(c, u), v), n)

def bar(p0, p1, across, w, d, mat='wood', **kw):
    """A beam from p0 to p1 whose width w lies along `across` and whose depth d lies square to both."""
    p0, p1 = Vector(p0), Vector(p1); z = (p1 - p0).normalized(); x = Vector(across); x = (x - z * x.dot(z)).normalized(); y = z.cross(x)
    M = Matrix(((x.x, y.x, z.x, p0.x), (x.y, y.y, z.y, p0.y), (x.z, y.z, z.z, p0.z), (0, 0, 0, 1)))
    return box(w, d, (p1 - p0).length, mat, M=M, **kw)

def frame(fn, hole, w=.1, d=.09, proud=.04, sill=False, head=True, tint=(1, 1, 1)):
    """Timber round an opening: two jambs, a head, perhaps a sill, standing `proud` of the wall."""
    u0, u1, v0, v1 = hole; out = []
    def at(u, v): p, n = fn(u, v); return Vector(p), Vector(n).normalized()
    for u, sgn in ((u0, -1), (u1, 1)):
        (a, n), (b, _) = at(u, v0), at(u, v1); t = (at(u + 1e-3, v0)[0] - a).normalized(); off = t * (sgn * w / 2) + n * (proud - d / 2)
        out.append(bar(a + off, b + off, t, w, d, tint=tint))
    for v, on, sgn in ((v1, head, 1), (v0, sill, -1)):
        if not on: continue
        (a, n), (b, n2) = at(u0, v), at(u1, v); t = (b - a).normalized(); nm = (n + n2).normalized(); off = UP * (sgn * w / 2) + nm * (proud + .012 - d / 2)
        out.append(bar(a - t * (w + .03) + off, b + t * (w + .03) + off, UP, w, d + .024, tint=tint))
    return out

def plank_door(fn, hole, deep, n=4, seed=0, tint=(.82, .8, .78), battens=(.24, .76)):
    """A door of n boards with two battens at the back of an opening."""
    bf = back_fn(fn, *hole, deep - .014)
    out = masonry(bf, 1, n, 'wood', gap=.022, depth=.02, bulge=.004, stagger=0., jitter=.25, tintvar=.22, seed=seed, tint=tint)
    for v in battens:
        (a, nn), (b, _) = bf(.03, v), bf(.97, v); out.append(bar(a + nn * .012, b + nn * .012, UP, .09, .03, tint=(.62, .6, .58)))
    return out

def pane(fn, hole, deep, mullion=True):
    """The lit pane of a window at the back of its opening, with a thin timber cross in front of it."""
    bf = back_fn(fn, *hole, deep - .006); c = [bf(0, 0)[0], bf(1, 0)[0], bf(1, 1)[0], bf(0, 1)[0]]; n = bf(0, 0)[1]
    out = [mesh(c, [(0, 1, 2, 3)], 'glow', 'flat', None, 'pane', occlude=False)]
    if mullion:
        out.append(bar(bf(.5, 0)[0] + n * .03, bf(.5, 1)[0] + n * .03, c[1] - c[0], .035, .03, tint=(.6, .58, .56)))
        out.append(bar(bf(0, .5)[0] + n * .03, bf(1, .5)[0] + n * .03, UP, .035, .03, tint=(.6, .58, .56)))
    return out

def logs(spots, r=.1, L=.5, axis=(1, 0, 0), seed=0):
    """Firewood: six-sided logs lying along `axis`, one at each spot (the middle of its near end)."""
    rnd = random.Random(seed); out = []
    for p in spots:
        q = r * rnd.uniform(.82, 1.12); tv = rnd.uniform(.72, 1.); ln = L * rnd.uniform(.9, 1.05)
        out.append(lathe([(0, 0), (q, 0), (q, ln), (0, ln)], 'wood', 6, 'flat', phase=rnd.random(), M=aim(p, axis), name='log', tint=(tv, tv * .96, tv * .9)))
    return out

def slab_roof(p0, p1, up, rows, cols, thick=.09, seed=0, under=.5, **kw):
    """One flat roof slope: plates() on a closed slab, so that the eaves have an underside. p0 -> p1 is the eave
    (left to right seen from outside), `up` runs from the eave to the ridge."""
    p0, p1, up = Vector(p0), Vector(p1), Vector(up); n = (p1 - p0).cross(up).normalized()
    out = plates(slope_fn(p0, p1, up), rows, cols, 'roof', seed=seed, backing=False, thick=.04, **kw)
    t, b = -n * .012, -n * thick
    c = [p0 + b, p1 + b, p1 + up + b, p0 + up + b, p0 + t, p1 + t, p1 + up + t, p0 + up + t]
    out.append(hexa(c, 'roof', name='roofslab', tint=np.array([[under] * 3] * 4 + [[.7] * 3] * 4)))
    return out

def centre_on_footprint():
    """Move the whole model so that the middle of its footprint is the origin."""
    bpy.context.view_layer.update(); pts = np.concatenate([world_co(o) for o in scene_parts() if len(o.data.vertices)])
    c = (pts.max(0) + pts.min(0)) / 2
    for o in scene_parts(): move(o, T(-c[0], -c[1], 0))

# ---------------------------------------------------------------- hut-a: the round hut
def hut_a():
    begin('hut-a'); r = random.Random(1)
    RW, RT, Z0, ZW = 1.5, 1.45, .28, 1.72                    # the wall: radius at its foot and its top, where it starts, its top
    half = math.degrees(math.asin(.4 / RW)); A0 = -90 + half  # the door is .8 wide; u = 0 at its right edge, so the seam of the wall hides above it
    fn = round_fn(RW, RT, ZW - Z0, z0=Z0, a0=A0, a1=A0 + 360); span = 2 * half / 360
    au = lambda az: ((az - A0) % 360) / 360                    # the wall's u at an azimuth (degrees from +X)
    vz = lambda z: (z - Z0) / (ZW - Z0)
    door = (1 - span, 1., 0., vz(1.4)); win = (au(-22) - .02, au(-22) + .02, vz(.78), vz(1.14)); shut = (au(118) - .024, au(118) + .024, vz(.86), vz(1.3))
    # the footing: a ring of stones
    sweep_blocks([(RW + .11, 0), (RW + .11, .24), (RW + .01, .31)], ring_frames(9, useg=2, seed=1), 'plaster', seed=2, tintvar=.14,
                 ptint=[tuple(STONE * .8), tuple(STONE), tuple(STONE * .96)], jtint=.6, name='footing')
    # the wall with its openings
    skin(fn, [i / 20 for i in range(21)], [0, .22, .5, .78, 1.], 'plaster', holes=[door, win, shut])
    recess(fn, *door, deep=.17, mat='plaster', dark=.3, lip=0.); plank_door(fn, door, .17, 4, seed=3); frame(fn, door, w=.1, proud=.045)
    recess(fn, *win, deep=.12, mat='plaster', dark=.5, lip=0.); pane(fn, win, .12); frame(fn, win, w=.07, d=.07, proud=.035, sill=True)
    recess(fn, *shut, deep=.08, mat='plaster', dark=.4, lip=0.); plank_door(fn, shut, .08, 3, seed=5, tint=(.7, .68, .66), battens=(.5,)); frame(fn, shut, w=.07, d=.07, proud=.035, sill=True)
    # the roof: plates on a cone that sags a little, its underside closed, a smoke cap over the hole at the peak
    RE, ZE, HR = 2.08, 1.56, 2.45
    plates(cone_fn(RE, HR, z0=ZE, r_top=.1, sag=.035), 6, [19, 17, 14, 11, 8, 6], 'roof', overlap=.3, lift=.06, thick=.045, wrap=True, seed=4)
    lathe([(RT - .03, ZW), (RE, ZE - .03), (RE, ZE)], 'roof', 20, cap=(False, False), name='soffit', tint=(.5, .5, .5))
    zc = ZE + HR
    lathe([(.3, zc - .3), (.22, zc - .03), (0, zc - .03)], 'wood', 8, cap=(False, False), name='collar', tint=(.6, .58, .56))
    for k in range(4):
        p = polar(.15, 45 + 90 * k); box(.05, .05, .14, 'wood', M=T(p.x, p.y, zc - .04), name='stud', tint=(.6, .58, .56))
    lathe([(0, zc + .08), (.36, zc + .08), (.36, zc + .12), (0, zc + .32)], 'roof', 8, cap=(False, False), name='smokecap', tint=(.85, .85, .85))
    # by the door: a water jar; behind: firewood against the wall
    lathe([(0, 0), (.15, 0), (.22, .17), (.2, .3), (.11, .4), (.14, .45), (.1, .45), (.08, .4), (0, .4)], 'plaster', 8, cap=(False, False),
          M=T(.86, -1.72, 0), name='jar', tint=(1., .66, .48))
    a = math.radians(205); d = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-d.y, d.x, 0)); spots = []
    for row, cnt in ((0, 3), (1, 2), (2, 1)):
        for i in range(cnt): spots.append(d * (RW + .12) + t * ((i - (cnt - 1) / 2) * .23) + UP * (.11 + row * .19))
    logs(spots, r=.105, L=.52, axis=d, seed=6)
    report()
    return finish()

# ---------------------------------------------------------------- timber on a straight wall
def rail(fn, u0, u1, z, hgt=.12, proud=.025, d=.1, tint=(1, 1, 1)):
    """A horizontal timber on the wall fn between u0 and u1, its underside at the height z."""
    (a, n), (b, _) = fn(u0, 0), fn(u1, 0); a, b, n = Vector(a), Vector(b), Vector(n).normalized(); off = n * (proud - d / 2) + UP * (z - a.z + hgt / 2)
    return bar(a + off, b + off, UP, hgt, d, tint=tint)

def stud(fn, u, z0, z1, w=.12, proud=.025, d=.1, tint=(1, 1, 1)):
    """An upright timber on the wall fn at u, from the height z0 to z1."""
    (a, n), (b, _) = fn(u, 0), fn(min(u + .01, 1.), 0); a, n = Vector(a), Vector(n).normalized(); t = (Vector(b) - a).normalized() if u < .99 else (a - Vector(fn(u - .01, 0)[0])).normalized()
    off = n * (proud - d / 2); return bar(a + off + UP * (z0 - a.z), a + off + UP * (z1 - a.z), t, w, d, tint=tint)

BOARDS = dict(gap=.025, depth=.022, bulge=.006, stagger=0., jitter=.3, tintvar=.2)

# ---------------------------------------------------------------- hut-b: the cottage
def hut_b():
    begin('hut-b'); r = random.Random(2)
    HX, HY, Z0, ZW, SL, OV, GO = 1.6, 1.2, .24, 1.8, 1.3, .26, .28     # half length and width, top of the footing, wall top, roof slope, overhang at eave and gable
    ZR = ZW + HY * SL; ZE = ZW - OV * SL; YE = HY + OV; XG = HX + GO; H = ZW - Z0
    rect = [(sx * (HX - HY), 0., sx, sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    sweep_blocks([(HY + .09, 0), (HY + .09, .19), (HY, Z0 + .02)], poly_frames(rect, [4, 3, 4, 3], seed=1), 'plaster', seed=2, tintvar=.14,
                 ptint=[tuple(STONE * .8), tuple(STONE), tuple(STONE * .96)], jtint=.6, name='footing')
    F = wall_fn((-HX, -HY, Z0), (HX, -HY, Z0), H); E = wall_fn((HX, -HY, Z0), (HX, HY, Z0), H)      # front, the right end,
    B = wall_fn((HX, HY, Z0), (-HX, HY, Z0), H); W = wall_fn((-HX, HY, Z0), (-HX, -HY, Z0), H)       # back, the left end
    ux = lambda x: (x + HX) / (2 * HX); vz = lambda z: (z - Z0) / H
    door = (ux(-1.05), ux(-.35), 0., vz(1.36)); win = (ux(.44), ux(.92), vz(.86), vz(1.28)); grid = [0, .25, .5, .75, 1.]
    skin(F, grid, [0, .3, .65, 1.], 'plaster', holes=[door, win]); skin(B, grid, [0, .3, .65, 1.], 'plaster')
    recess(F, *door, deep=.12, mat='plaster', dark=.3, lip=0.); plank_door(F, door, .12, 4, seed=3); frame(F, door, w=.1, proud=.05)
    recess(F, *win, deep=.1, mat='plaster', dark=.5, lip=0.); pane(F, win, .1); frame(F, win, w=.08, d=.08, proud=.045, sill=True)
    for fn, x in ((E, HX), (W, -HX)):                         # the gable ends: the wall and the closed gable above it
        skin(fn, [0, .5, 1.], [0, .3, .65, 1.], 'plaster'); s = 1 if x > 0 else -1
        mesh([(x, -s * HY, ZW), (x, s * HY, ZW), (x, s * HY * .5, ZW + HY * SL * .5), (x, 0, ZR - .04), (x, -s * HY * .5, ZW + HY * SL * .5)], [(0, 1, 2, 3, 4)], 'plaster', 'flat', name='gable')
    # the timber frame: corner posts, sills, a waist rail and studs, tie beams and king posts in the gables
    for sx in (-1, 1):
        for sy in (-1, 1): box(.2, .2, H + .02, 'wood', M=T(sx * (HX - .065), sy * (HY - .065), Z0), name='post')
    for fn, cuts in ((F, [(0, door[0] - .034), (door[1] + .034, 1)]), (B, [(0, 1)]), (E, [(0, 1)]), (W, [(0, 1)])):
        for u0, u1 in cuts: rail(fn, u0, u1, Z0, .13)
    stud(F, ux(.05), Z0 + .13, ZW); rail(B, 0, 1, 1.0, .11); stud(B, .34, Z0 + .13, 1.0); stud(B, .66, Z0 + .13, 1.0); stud(B, .5, 1.11, ZW)
    for fn, x in ((E, HX), (W, -HX)):
        rail(fn, 0, 1, 1.0, .11); rail(fn, 0, 1, ZW - .07, .14, proud=.035); stud(fn, .5, ZW + .07, ZR - .12, w=.13, proud=.03); stud(fn, .5, Z0 + .13, 1.0)
    # the roof: two slopes of plates on slabs, a ridge, barge boards on the gables
    slab_roof((-XG, -YE, ZE), (XG, -YE, ZE), (0, YE, ZR - ZE), 5, 9, seed=4); slab_roof((XG, YE, ZE), (-XG, YE, ZE), (0, -YE, ZR - ZE), 5, 9, seed=5)
    beam((-XG - .03, 0, ZR + .03), (XG + .03, 0, ZR + .03), .17, .17, 'roof', roll=45, name='ridge', tint=(.8, .8, .8))
    for x in (-XG + .035, XG - .035):
        for sy in (-1, 1): bar((x, sy * (YE - .02), ZE - .09), (x, 0, ZR - .09), UP, .15, .05, name='barge', tint=(.86, .84, .82))
    # the chimney, of stone, on the back slope
    for i, (wd, tv) in enumerate(((.46, .9), (.43, 1.), (.46, .94))): box(wd, wd, .43, 'plaster', M=T(-.85, .42, 2.52 + i * .42), name='chimney', tint=tuple(STONE * tv))
    box(.58, .58, .09, 'plaster', M=T(-.85, .42, 3.78), name='chimneycap', tint=tuple(STONE * .84))
    box(.9, .32, .1, 'plaster', M=T(-.7, -HY - .24, 0), name='doorstep', tint=tuple(STONE * .92))
    # the lean-to at the right end: firewood under a small roof, a chopping block
    XL = HX + 1.0
    slab_roof((XL, -.88, 1.1), (XL, .88, 1.1), (-1.0, 0, .48), 2, 4, seed=6, thick=.07)
    for sy in (-1, 1): box(.12, .12, 1.1, 'wood', M=T(XL - .12, sy * .76, 0), name='shedpost')
    bar((XL - .12, -.86, 1.06), (XL - .12, .86, 1.06), UP, .1, .1, name='shedbeam')
    spots = [Vector((HX + .05, (i - (cnt - 1) / 2) * .235 - .12, .115 + row * .2)) for row, cnt in ((0, 4), (1, 3), (2, 2)) for i in range(cnt)]
    logs(spots, r=.108, L=.56, axis=(1, 0, 0), seed=7)
    lathe([(0, 0), (.2, 0), (.19, .3), (0, .3)], 'wood', 8, 'flat', M=T(XL - .45, .56, 0), name='block', tint=(.8, .76, .7))
    centre_on_footprint()
    report()
    return finish()

# ---------------------------------------------------------------- hut-c: the store on posts
def hut_c():
    begin('hut-c'); r = random.Random(3)
    PX, PY = .78, .72                                         # where the four posts stand
    ZP, ZS, ZB, ZF = 1.25, 1.35, 1.53, 1.61                   # the top of the posts, of the stones on them, of the sleepers, the floor
    HW, HB = .95, 1.4; ZT = ZF + HB                           # half width of the store, the height of its walls
    SL, OV = 1.25, .35; RE = HW + OV; ZE = ZT - OV * SL; ZA = ZE + RE * SL          # roof slope, overhang -> the eave and the apex
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * PX, sy * PY; tv = r.uniform(.86, 1.)
            box(.42, .42, .12, 'stone', M=T(x, y, 0), name='pad', tint=(tv, tv, tv)); box(.2, .2, ZP - .1, 'wood', M=T(x, y, .1), name='leg')
            lathe([(0, ZP - .02), (.3, ZP - .02), (.33, ZP + .03), (.26, ZS), (0, ZS)], 'stone', 8, cap=(False, False), M=T(x, y, 0), name='staddle', tint=(tv, tv, tv))
    for sy in (-1, 1): box(2 * PX + .7, .18, ZB - ZS, 'wood', M=T(0, sy * PY, ZS), name='sleeper', tint=(.85, .83, .8))
    box(2.3, 2.5, ZF - ZB, 'wood', M=T(0, -.1, ZB), name='floor', tint=(.92, .9, .88))
    for (a, b) in (((-PX, -PY - .1), (PX, -PY - .1)), ((PX + .1, -PY), (PX + .1, PY)), ((PX, PY + .1), (-PX, PY + .1)), ((-PX - .1, PY), (-PX - .1, -PY))):
        bar((a[0], a[1], .22), (b[0], b[1], ZP - .12), UP, .09, .06, name='brace', tint=(.8, .78, .76))
    # the plank walls, the hatch
    fns = [wall_fn((-HW, -HW, ZF), (HW, -HW, ZF), HB), wall_fn((HW, -HW, ZF), (HW, HW, ZF), HB), wall_fn((HW, HW, ZF), (-HW, HW, ZF), HB), wall_fn((-HW, HW, ZF), (-HW, -HW, ZF), HB)]
    Fw = fns[0]; hatch = (.33, .67, .07, .64)
    for (u0, u1, v0, v1, n, sd) in ((0, .33, 0, 1, 2, 1), (.67, 1, 0, 1, 2, 2), (.33, .67, .64, 1, 2, 3), (.33, .67, 0, .07, 2, 4)):
        masonry(panel_fn(Fw, u0, u1, v0, v1), 1, n, 'wood', seed=sd, **BOARDS)
    recess(Fw, *hatch, deep=.06, mat='wood', dark=.35, lip=0.); plank_door(Fw, hatch, .06, 3, seed=5, tint=(.72, .7, .68)); frame(Fw, hatch, w=.08, d=.08, proud=.04, sill=True, tint=(.8, .78, .76))
    for k in (1, 2, 3): masonry(fns[k], 1, 6, 'wood', seed=10 + k, **BOARDS); rail(fns[k], 0, 1, ZF + .68, .1, proud=.03, tint=(.8, .78, .76))
    for fn in fns: rail(fn, 0, 1, ZF - .02, .12, proud=.035, tint=(.8, .78, .76))
    for sx in (-1, 1):
        for sy in (-1, 1): box(.15, .15, HB, 'wood', M=T(sx * (HW - .035), sy * (HW - .035), ZF), name='corner', tint=(.8, .78, .76))
    # the roof: four slopes of plates on a closed pyramid, hips, a knob
    C = [Vector((sx * RE, sy * RE, ZE)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A = Vector((0, 0, ZA)); dz = Vector((0, 0, .014))
    mesh([c - dz for c in C] + [A - dz] + [c - dz * 2 for c in C], [(k, (k + 1) % 4, 4) for k in range(4)] + [(8, 7, 6, 5)], 'roof', 'flat', name='deck',
         tint=np.array([[.7] * 3] * 5 + [[.5] * 3] * 4))
    for k in range(4):
        p0, p1 = C[k], C[(k + 1) % 4]; n = (p1 - p0).cross(A - p0).normalized()
        plates_keep(lambda u, v, p0=p0, p1=p1, n=n: (p0.lerp(p1, u).lerp(A, v * .96), n), 5, [5, 4, 3, 2, 1], 'roof', thick=.04, seed=20 + k)
        beam(C[k] + UP * .03, A + UP * .03, .1, .1, 'roof', name='hip', tint=(.78, .78, .78))
    lathe([(0, ZA - .08), (.12, ZA - .08), (.08, ZA + .06), (.12, ZA + .16), (0, ZA + .3)], 'wood', 8, cap=(False, False), name='knob', tint=(.7, .68, .66))
    # the ladder to the hatch, a lantern under the eave, a barrel
    top = Vector((0, -1.22, ZF + .2)); foot = Vector((0, -1.95, .02))
    for sx in (-1, 1): bar(foot + Vector((sx * .21, 0, 0)), top + Vector((sx * .21, 0, 0)), (1, 0, 0), .07, .07, name='ladder', tint=(.9, .88, .84))
    for i in range(5):
        p = foot.lerp(top, .13 + i * .17); bar(p - Vector((.21, 0, 0)), p + Vector((.21, 0, 0)), UP, .05, .05, name='rung', tint=(.9, .88, .84))
    zl = ZF + 1.0; yl = -HW - .34
    bar((.62, -HW + .02, zl), (.62, yl - .06, zl), UP, .06, .06, name='bracket', tint=(.7, .68, .66))
    box(.025, .025, .09, 'wood', M=T(.62, yl, zl - .11), name='hanger', tint=(.5, .5, .5)); box(.18, .18, .04, 'wood', M=T(.62, yl, zl - .15), name='lampcap', tint=(.5, .5, .5))
    box(.13, .13, .17, 'glow', M=T(.62, yl, zl - .32), name='lamp', occlude=False); box(.16, .16, .03, 'wood', M=T(.62, yl, zl - .35), name='lampfoot', tint=(.5, .5, .5))
    lathe([(0, 0), (.2, 0), (.25, .28), (.2, .56), (0, .56)], 'wood', 8, M=T(.92, -1.5, 0), name='barrel', tint=(.86, .8, .74))
    centre_on_footprint()
    report()
    return finish()

run({'hut-a': hut_a, 'hut-b': hut_b, 'hut-c': hut_c})
