"""Landmark of the Vigil Spires: a watchtower built on a rock spire, its beacon fire on top.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_lm_spires.py -- lm-spires        (add  dry  to try it)

The rock is a stack of strata, each a few noisy rings with a ledge where it meets the next and an undercut below it:
broad at the foot, a neck at two thirds of its height, a head with a flat top. A stair winds round it once: stone
steps let into the rock on timber brackets, then a timber gallery on struts round the overhanging head. On the top
stands a round watchtower with a corbelled, crenellated parapet; the beacon burns in an iron basket above it, with
nothing over it, so that it shows from every side.
"""
import os, sys, bisect; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lm_common import *

ZR = 14.0                                  # the top of the rock
PROF = [(0, 4.35), (.8, 3.9), (2.2, 3.3), (4.2, 2.7), (6.3, 2.15), (8.2, 1.55), (9.4, .92), (10.2, .9), (11.2, 1.38), (12.2, 1.8), (13.0, 1.95), (13.6, 1.95), (ZR, 1.9)]
STRATA = [0, .55, 1.3, 1.6, 2.4, 3.2, 4.0, 4.3, 5.2, 6.0, 6.9, 7.2, 8.0, 8.8, 9.5, 10.2, 10.5, 11.3, 12.1, 12.9, 13.5, ZR]
TH0, SLOPE, RISE = math.radians(290), .9, .30         # the stair: where it starts, how steep it is, the height of a step
TIMBER = 10.4                              # above this height the stair is a timber gallery
TR, TH = 1.1, 2.85                         # watchtower: radius of its wall, height of the wall above its footing
LEAN_Z, LEAN = [0, 2.5, 6.5, 9.8, 12.2, 13.4, 30], [0, .05, .3, .55, .3, .15, .15]      # the spire is not a lathe: how far its axis wanders
LEAN_DIR = (-.8, .6)

def strata_rock(prof, zb, n=20, seed=0, lobes=(.10, .07), centre=(0, 0), carve=None, step=(.07, .15), cracks=0, name='rock'):
    """A tower of rock: strata between the heights zb, each three noisy rings: undercut at its foot, a sharp edge at
    its top, a ledge where the next begins. A stratum thinner than .36 is a hard shelf and stands out.
    prof: [(z, radius)]. cracks: so many vertical clefts. carve(theta, z, r) -> r cuts something into it (the stair).
    Returns (part, R, lobe): R(theta, z) is the radius of the rock in that direction at that height, lobe(theta, z)
    the share of it that comes from its plan shape."""
    rnd = random.Random(seed); K = len(zb) - 1; pz, pr = [p[0] for p in prof], [p[1] for p in prof]; H = zb[-1] - zb[0]
    ang = [TAU * (i + rnd.uniform(-.28, .28)) / n for i in range(n)]; ph2, ph3 = rnd.uniform(0, TAU), rnd.uniform(0, TAU)
    st = []
    for k in range(K):
        thin = zb[k + 1] - zb[k] < .36; tv = rnd.uniform(.84, 1.08) * (1.06 if thin else 1.); w = rnd.uniform(-.035, .035)
        st.append((rnd.uniform(*step), rnd.uniform(.08, .13) if thin else rnd.uniform(-.06, .05), rnd.uniform(0, TAU), rnd.uniform(0, TAU), (tv * (1 + w), tv, tv * (1 - w))))
    cl = []
    for i in rnd.sample(range(n), cracks):
        z0 = zb[0] + rnd.uniform(-.1, .45) * H; cl.append((ang[i], rnd.uniform(.11, .17), z0, z0 + rnd.uniform(.3, .6) * H))
    wd = TAU / n * .7
    lobe = lambda th, z: 1 + lobes[0] * math.cos(2 * th + ph2 + .07 * z) + lobes[1] * math.cos(3 * th + ph3 - .05 * z)
    def crack(th, z):
        q = 1.
        for a0, dep, z0, z1 in cl:
            d = abs((th - a0 + math.pi) % TAU - math.pi)
            if d < wd and z0 < z < z1: q -= dep * (1 - d / wd) * min(1., (z - z0) / .8, (z1 - z) / .8)
        return q
    def R0(th, z, k, t):
        s, off, pa, pb, _ = st[k]; m = lerp(1 - .5 * s, 1 + .3 * s, t / .3) if t < .3 else lerp(1 + .3 * s, 1 + .5 * s, (t - .3) / .7)
        q = float(np.interp(z, pz, pr)) * lobe(th, z) * (1 + off + .05 * math.sin(5 * th + pa) + .035 * math.sin(8 * th + pb)) * m * crack(th, z)
        return carve(th, z, q) if carve else q
    def R(th, z):
        z = min(max(z, zb[0]), zb[-1] - 1e-6); k = min(max(0, bisect.bisect_right(zb, z) - 1), K - 1)
        return R0(th, z, k, (z - zb[k]) / (zb[k + 1] - zb[k]))
    rings, tints = [], []; dz = [[rnd.uniform(-.07, .07) if 0 < j < K else 0. for _ in ang] for j in range(K + 1)]
    for k in range(K):
        for t in (0., .3, 1.):
            row = []
            for i, a in enumerate(ang):
                z = lerp(zb[k] + dz[k][i], zb[k + 1] + dz[k + 1][i], t); q = R0(a, lerp(zb[k], zb[k + 1], t), k, t)
                row.append((centre[0] + q * math.cos(a), centre[1] + q * math.sin(a), z))
            rings.append(row); tints += [tuple(c * (.84 if t == 0 and k else 1.) for c in st[k][4])] * n
    return loft(rings, 'rock', shade='flat', cap=(False, True), name=name, tint=np.array(tints)), R, lobe

def clamp_r(o, rmax):
    co = get_co(o); q = np.hypot(co[:, 0], co[:, 1]); co[:, :2] *= np.minimum(1., rmax / np.maximum(q, 1e-6))[:, None]; set_co(o, co)

def spires():
    begin('lm-spires'); r = random.Random(5); up = Vector((0, 0, 1))
    palette('rock', '#77718c'); palette('leaf', '#3f6b5c'); palette('moss', '#72894f'); palette('stone', '#c2baad'); palette('wood', '#6e5540')
    palette('cloth', '#b9653a'); palette('glow', '#ffb468', emit='#ff8c32', strength=6.)
    recipe('rock', strata=.05, mottle=.07)
    P = lambda q, ang, zq: (q * math.cos(ang), q * math.sin(ang), zq)

    # ---- the stair's line: its direction as a function of height, for a constant slope
    pz, pr = [p[0] for p in PROF], [p[1] for p in PROF]
    zz = np.arange(0, ZR + .001, .02); rs = np.interp(zz, pz, pr) + .4
    th = TH0 + np.concatenate([[0.], np.cumsum(.02 / (SLOPE * (rs[:-1] + rs[1:]) / 2))])
    th_s = lambda z: float(np.interp(z, zz, th))
    def passes(theta):                                       # the heights at which the stair crosses the direction theta
        out = []
        for j in range(-1, 4):
            t = theta + TAU * j
            if th[0] <= t <= th[-1]: out.append(float(np.interp(t, th, zz)))
        return out
    lobe_ = [None]
    r_in = lambda theta, z: min(float(np.interp(z, pz, pr)) * lobe_[0](theta, z), 4.02) - .05       # where the steps meet the rock
    def carve(theta, z, q):
        for zc in passes(theta):
            d = z - zc; ri = r_in(theta, zc)
            if 0 <= d < 1.3: q = min(q, ri + .04 + max(0., d - .85) * 1.2)                   # headroom above the steps
            elif -.5 < d < 0 and zc < TIMBER: q = max(q, ri - .08 + d * .4)                 # rock under the stone steps
        return q

    # ---- the rock
    crag, RR, lobe = strata_rock(PROF, STRATA, n=22, seed=3, cracks=5)
    bpy.data.objects.remove(crag, do_unlink=True)            # built once to learn its plan shape, again with the stair cut in
    lobe_[0] = lobe
    crag, RR, lobe = strata_rock(PROF, STRATA, n=22, seed=3, cracks=5, carve=carve); clamp_r(crag, 4.78)
    # two lesser pinnacles grown into its foot, and a few fallen blocks
    for (az, dist, prof, zb, seed) in ((215, 2.95, [(0, 1.75), (1.5, 1.45), (3.5, 1.15), (5.5, .8), (6.9, .5), (7.5, .28)], [0, .7, 1.6, 1.9, 2.9, 3.8, 4.7, 5.0, 5.8, 6.5, 7.1, 7.5], 11),
                                       (88, 3.25, [(0, 1.4), (1.2, 1.1), (2.6, .8), (3.8, .5), (4.4, .25)], [0, .6, 1.4, 1.7, 2.5, 3.2, 3.9, 4.4], 12)):
        c = polar(dist, az); o, _, _ = strata_rock(prof, zb, n=11, seed=seed, lobes=(.12, .08), centre=(c.x, c.y), cracks=2, name='pinnacle'); clamp_r(o, 4.8)
    for (az, dist, size, seed) in ((335, 3.95, .7, 1), (25, 4.0, .55, 2), (150, 3.9, .75, 3), (258, 4.1, .5, 4)):
        c = polar(dist, az); rock(size, 'rock', seed=seed, sub=2, M=T(c.x, c.y, 0) @ R(r.uniform(0, 360)))

    # ---- the stair: stone steps let into the rock on timber brackets, then a timber gallery on struts round the head
    posts = []
    for i in range(int((ZR - .3) / RISE) + 2):
        z = min(.3 + i * RISE, ZR); a = th_s(z); ri = r_in(a, z); timber = z >= TIMBER
        ro = ri + (.72 if timber else .76); da = .52 / (ri + ro); zb_ = 0. if z < 1.3 else z - (.09 if timber else .17); rin = ri - (.05 if timber else .24)
        c = [P(rin, a - da, zb_), P(ro, a - da, zb_), P(ro, a + da, zb_), P(rin, a + da, zb_), P(rin, a - da, z), P(ro, a - da, z), P(ro, a + da, z), P(rin, a + da, z)]
        tv = r.uniform(.86, 1.02); hexa(c, 'wood' if timber else 'stone', name='tread' if timber else 'step', tint=(tv, tv, tv))
        if z >= 1.3 and (timber or i % 2 == 0):              # a strut from the rock below to the outer part of the step
            zf = z - (1.2 if timber else 1.0); rf = RR(a, zf) - .08
            if rf < ro - .15: beam(P(rf, a, zf), P(ro - .14, a, zb_ - .02), .1, .12, 'wood', name='strut', tint=(.8, .8, .8))
        if timber and i % 3 == 0: posts.append(Vector(P(ro - .06, a, z)))
        if z >= ZR: break
    for p in posts: beam(p, p + up * .68, .08, .08, 'wood', name='railpost')
    for p, q in zip(posts, posts[1:]): beam(p + up * .62, q + up * .62, .06, .07, 'wood', name='rail', tint=(.9, .9, .9))

    # ---- the watchtower: a footing, the wall with its slits, a gold line, the corbelled parapet
    z0 = ZR + .24; zt = z0 + TH; top = TR - .07
    sweep_blocks([(TR + .17, ZR - .1), (TR + .17, ZR + .2), (TR + .03, ZR + .3)], ring_frames(9, useg=2, seed=19), 'stone', seed=19, ptint=[.78, .95, 1.], name='footing')
    door_az = math.degrees(th_s(ZR)) - 34
    fn = round_fn(TR, top, TH, z0=z0); vs = [j / 7 for j in range(8)]
    slits = [(row, ((door_az + off) % 360) / 360 - .0125, ((door_az + off) % 360) / 360 + .0125) for row, off in ((5, 0), (5, 120), (5, 240), (2, 180))]
    assert all(0 < u0 and u1 < 1 for _, u0, u1 in slits), slits
    wall_slits(fn, vs, 8, slits, 'stone', deep=.26, seed=20, wrap=True, useg=2, tintvar=.13)
    for row, u0, u1 in slits[:3]:                             # the watch room is lit
        Q = lambda u, v: Vector(fn(u, v)[0]) - Vector(fn(u, v)[1]).normalized() * .2
        v0, v1 = lerp(vs[row], vs[row + 1], .12), lerp(vs[row], vs[row + 1], .88)
        mesh([Q(u0, v0), Q(u1, v0), Q(u1, v1), Q(u0, v1)], [(0, 1, 2, 3)], 'glow', 'flat', None, 'window', occlude=False)
    lathe([(top, zt - .18), (top + .05, zt - .17), (top + .05, zt - .09), (top, zt - .08)], 'trim', 24, cap=(False, False), name='goldline')
    sweep_blocks([(top - .04, zt - .06), (TR + .24, zt + .2), (TR + .24, zt + .38), (TR - .14, zt + .38)], ring_frames(10, useg=2, seed=21), 'stone', seed=22, ptint=[.8, 1., 1.08, .9], name='corbel')
    sweep_blocks([(TR + .24, zt + .36), (TR + .24, zt + .64), (TR, zt + .64), (TR, zt + .38)], ring_frames(10, 18, 378, useg=2, seed=23), 'stone', seed=24, ptint=[1., 1.06, 1., .85], name='parapet')
    sweep_blocks([(TR + .24, zt + .64), (TR + .24, zt + 1.02), (TR, zt + 1.02), (TR, zt + .64)], ring_frames(12, 0, 360, useg=1, seed=25, keep=lambda k: k % 2 == 0), 'stone', closed=True, seed=26, name='merlon')
    lathe([(TR + .02, zt + .40), (0, zt + .40)], 'stone', 16, cap=(False, False), name='platform', tint=(.82, .82, .82))
    # the door, toward the top of the stair: its frame stands proud of the wall, a small sun over it
    Dm = R(door_az - 270) @ T(0, -TR + .03, ZR + .22)
    box(.5, .1, .98, 'wood', M=Dm @ T(0, -.02, 0), name='door', tint=(.8, .8, .8))
    for x in (-.33, .33): box(.16, .2, 1.02, 'stone', M=Dm @ T(x, -.04, 0), name='jamb')
    box(.9, .22, .18, 'stone', M=Dm @ T(0, -.04, 1.02), name='lintel', tint=(1.05, 1.05, 1.05))
    box(.7, .34, .2, 'stone', M=Dm @ T(0, -.2, -.2), name='doorstep', tint=(.9, .9, .9))
    sun_disc(.12, rays=8, ray=.65, thick=.03, M=Dm @ T(0, -.02, 1.5) @ R(90, 'X'))

    # ---- the beacon: a stone foot, an iron fire basket, the fire
    zp = zt + .40
    lathe([(.44, zp), (.44, zp + .08), (.34, zp + .14), (.34, zp + .5), (.46, zp + .58), (.46, zp + .66), (0, zp + .66)], 'stone', 10, cap=(False, False), name='pedestal')
    zk = zp + .66
    lathe([(0, zk), (.26, zk), (.5, zk + .2), (.57, zk + .42), (.48, zk + .42), (.42, zk + .27), (0, zk + .2)], 'dark', 12, cap=(False, False), name='basket')
    for k in range(8):
        a = TAU * (k + .5) / 8; beam(P(.52, a, zk + .38), P(.67, a, zk + .76), .06, .06, 'dark', name='bar')
    lathe([(.63, zk + .72), (.71, zk + .72), (.71, zk + .8), (.63, zk + .8), (.63, zk + .72)], 'dark', 12, cap=(False, False), name='hoop')
    lathe([(.45, zk + .3), (.22, zk + .42), (0, zk + .46)], 'glow', 8, cap=(False, False), name='embers', occlude=False)
    move(flame(.44, 1.28, seed=4, n=4), T(0, 0, zk + .34))

    # ---- a banner beside the door, a timber lean-to behind the tower
    Bm = R(door_az + 74 - 270) @ T(0, -TR, ZR + 2.55)
    beam(Bm @ Vector((0, .1, 0)), Bm @ Vector((0, -.66, .05)), .07, .07, 'dark', name='pole')
    h, t = 1.25, .025; out = [(-.66, -.03), (-.66, -h), (-.41, -h + .27), (-.16, -h), (-.16, -.03)]; k = len(out)
    V = [(t, y, z) for y, z in out] + [(-t, y, z) for y, z in out]
    F = [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(j, k + j, k + (j + 1) % k, (j + 1) % k) for j in range(k)]
    mesh(V, F, 'cloth', 'flat', Bm, 'banner', tint=np.array([[1., 1, 1], [.8, .8, .8], [.86, .86, .86], [.8, .8, .8], [1, 1, 1]] * 2))
    for sgn in (1, -1): sun_disc(.11, rays=8, ray=.7, thick=.02, M=Bm @ T(sgn * t, -.41, -.5) @ R(sgn * 90, 'Y'))
    Lm = R(door_az + 204 - 270) @ T(0, -TR, ZR)
    for x in (-.5, .5): beam(Lm @ Vector((x, -.56, 0)), Lm @ Vector((x, -.56, 1.0)), .1, .1, 'wood', name='shedpost')
    beam(Lm @ Vector((-.62, -.56, 1.0)), Lm @ Vector((.62, -.56, 1.0)), .1, .1, 'wood', name='shedbeam')
    for i in range(5):
        tv = r.uniform(.8, 1.); x = -.56 + i * .28
        beam(Lm @ Vector((x, .12, 1.46)), Lm @ Vector((x, -.74, 1.02)), .26, .05, 'wood', name='shedroof', tint=(tv, tv, tv))
    for (x, y, sz) in ((-.3, -.3, .34), (.08, -.32, .3), (-.1, -.3, .3)):            # firewood for the beacon, stacked under it
        box(.34, .3, sz, 'wood', M=Lm @ T(x, y, 0 if sz > .3 or x > 0 else .34), name='firewood', tint=(.7, .64, .6))

    # ---- life on the ledges: stunted trees bent by the wind, bushes, moss
    ledges = []
    for k in range(1, len(STRATA) - 2):
        for a_deg in range(0, 360, 12):
            a = math.radians(a_deg); z = STRATA[k]; r0, r1 = RR(a, z - .03), RR(a, z + .03)
            if r0 - r1 > .22 and all(abs(z - zc) > 1.5 or z < zc - .6 for zc in passes(a)): ledges.append((r0 - r1, a_deg, z, r0, r1))
    ledges.sort(reverse=True); used = []
    def pick(ok, min_sep=55):
        for wdt, a_deg, z, r0, r1 in ledges:
            if ok(a_deg, z, r0, r1) and all(abs((a_deg - b + 180) % 360 - 180) > min_sep or abs(z - zq) > 2.5 for b, zq in used):
                used.append((a_deg, z)); return math.radians(a_deg), z, r0, r1
        return None
    wind = Vector((.8, .6, 0))
    def tree_pts(a, z, r0, r1, size):
        base = Vector(P((r0 + r1) / 2, a, z - .05)); outw = Vector((math.cos(a), math.sin(a), 0))
        p1 = base + (outw * .22 + up * .55) * size; p2 = p1 + (outw * .12 + wind * .3 + up * .5) * size; p3 = p2 + (wind * .42 + up * .28) * size
        return base, p1, p2, p3, outw
    for n_, (zmin, zmax, size) in enumerate(((1.5, 5., 1.15), (4., 8., 1.0), (6., 9.5, .8), (11., 13.2, .7), (.5, 3.3, 1.0), (2.5, 7., .85))):
        fits = lambda a_deg, z, r0, r1: zmin <= z <= zmax and Vector(tree_pts(math.radians(a_deg), z, r0, r1, size)[3][:2]).length + 1.05 * size < 4.5
        got = pick(fits)
        if not got: print('NOTE   no ledge for tree', n_); continue
        base, p1, p2, p3, outw = tree_pts(*got, size)
        tube([base - up * .1, p1, p2, p3], [.13 * size, .1 * size, .07 * size, .035 * size], 'bark', 5, rough=.08, seed=n_, name='trunk')
        clump(p3 + up * .1 * size, (.78 * size, .66 * size, .4 * size), 'leaf', seed=n_ * 3, lump=.34, flat=.5)
        clump(p2 + (outw * .3 - wind * .25 + up * .05) * size, (.5 * size, .46 * size, .28 * size), 'leaf', seed=n_ * 3 + 1, lump=.34, flat=.5, tint=(.9, .9, .9))
    for i in range(7):
        got = pick(lambda a_deg, z, r0, r1: .5 <= z <= 13.2 and r1 < 4., min_sep=38)
        if not got: continue
        a, z, r0, r1 = got; q = r.uniform(.34, .5)
        clump(Vector(P(r1 + .25, a, z + q * .3)), (q * 1.2, q, q * .7), 'leaf', seed=40 + i, lump=.4, flat=.6, tint=(.92, .95, .9))
    mpts = []
    for wdt, a_deg, z, r0, r1 in ledges[:90]:
        if r.random() < .5 and r0 < 4.3: a = math.radians(a_deg + r.uniform(-5, 5)); mpts.append(P(lerp(r1, r0, r.uniform(.35, .75)), a, z - .04))
    lumps(mpts[:30], .32, 'moss', seed=8, flat=.28, vary=.45)

    # ---- the spire's axis wanders a little; the tower stands plumb on its head
    for o in scene_parts():
        apply(o); co = get_co(o); m = np.interp(co[:, 2], LEAN_Z, LEAN); co[:, 0] += LEAN_DIR[0] * m; co[:, 1] += LEAN_DIR[1] * m; set_co(o, co)
    report()
    return finish()

run({'lm-spires': spires})
