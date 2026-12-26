"""The rock towers of the Vigil Spires: spire-a/b/c/d.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_spires.py -- spire-a        (add  dry  to try it; no name: all four)

The same rock as the watchtower's (lm-spires): a stack of strata, each with an undercut foot and a ledge where the
next begins, in the Vigil's purple-grey. The game stands 13 of these in the forest and 26 out in the Umbra with
their feet 5 to 10 below the mist, so the foot is plain and the character is in the upper two thirds:
a = the classic one, a neck and a head with a tree on it; b = a tower and a lesser one grown into its foot;
c = a tall needle with a cap, bare; d = a squat stack with a wide head and a little wood on top.
strata_rock() is the landmark helper's (props_lm_spires.py), copied here so that prop and landmark stay one family.
"""
import os, sys, bisect; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

RMAX = 3.9
UP = Vector((0, 0, 1))

def strata_rock(prof, zb, n=20, seed=0, lobes=(.16, .10), centre=(0, 0), step=(.07, .15), cracks=0, drift=.16, bites=(), name='rock'):
    """A tower of rock: strata between the heights zb, each three noisy rings: undercut at its foot, a sharp edge at
    its top, a ledge where the next begins. A stratum thinner than .36 is a hard shelf and stands out.
    prof: [(z, radius)]. cracks: so many vertical clefts. drift: how far a stratum may sit off the one below (a tower
    of slipped plates, not a lathe). bites: [(angle in degrees, half width in degrees, depth, z0, z1)], whole sides
    that have fallen away, so that the plan is not round. Returns (part, R, mid): R(theta, z) is the radius of the rock in that direction at
    that height, measured from mid(z), the middle of the stratum there."""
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
        for a_deg, w_deg, dep, z0, z1 in bites:
            d = abs((th - math.radians(a_deg) + math.pi) % TAU - math.pi) / math.radians(w_deg)
            if d < 1 and z0 < z < z1: q -= dep * (1 - d * d) ** 2 * min(1., (z - z0) / 1.5, (z1 - z) / 1.5)
        return q
    def R0(th, z, k, t):
        s, off, pa, pb, _ = st[k]; m = lerp(1 - .5 * s, 1 + .3 * s, t / .3) if t < .3 else lerp(1 + .3 * s, 1 + .5 * s, (t - .3) / .7)
        return float(np.interp(z, pz, pr)) * lobe(th, z) * (1 + off + .05 * math.sin(5 * th + pa) + .035 * math.sin(8 * th + pb)) * m * crack(th, z)
    def Rf(th, z):
        z = min(max(z, zb[0]), zb[-1] - 1e-6); k = min(max(0, bisect.bisect_right(zb, z) - 1), K - 1)
        return R0(th, z, k, (z - zb[k]) / (zb[k + 1] - zb[k]))
    mids = [(centre[0], centre[1])]
    for k in range(1, K):
        a = rnd.uniform(0, TAU); q = drift * rnd.uniform(.3, 1.) * min(1., k / 3)            # the foot stays put
        mids.append((.6 * (mids[-1][0] - centre[0]) + centre[0] + q * math.cos(a), .6 * (mids[-1][1] - centre[1]) + centre[1] + q * math.sin(a)))
    mid = lambda z: mids[min(max(0, bisect.bisect_right(zb, min(max(z, zb[0]), zb[-1] - 1e-6)) - 1), K - 1)]
    rings, tints = [], []; dz = [[rnd.uniform(-.07, .07) if 0 < j < K else 0. for _ in ang] for j in range(K + 1)]
    for k in range(K):
        for t in (0., .3, 1.):
            row = []
            for i, a in enumerate(ang):
                z = lerp(zb[k] + dz[k][i], zb[k + 1] + dz[k + 1][i], t); q = R0(a, lerp(zb[k], zb[k + 1], t), k, t)
                row.append((mids[k][0] + q * math.cos(a), mids[k][1] + q * math.sin(a), z))
            rings.append(row); tints += [tuple(c * (.84 if t == 0 and k else 1.) for c in st[k][4])] * n
    return loft(rings, 'rock', shade='flat', cap=(True, True), name=name, tint=np.array(tints)), Rf, mid

def beds(rnd, H, thick=(.62, 1.15), shelf=.2):
    """Heights of the strata from 0 to H: beds of uneven thickness, now and then a thin hard shelf."""
    zb = [0.]
    while zb[-1] < H - thick[0] * 1.4:
        zb.append(zb[-1] + (rnd.uniform(.28, .34) if (rnd.random() < shelf and len(zb) > 1 and zb[-1] - zb[-2] > .4) else rnd.uniform(*thick)))
    zb.append(H); return zb

def ledges(Rf, zb, step=15, least=.2):
    """Where a stratum sets back from the one below: (width, angle in degrees, z, outer radius, inner radius), widest first."""
    out = []
    for z in zb[1:-1]:
        for a_deg in range(0, 360, step):
            a = math.radians(a_deg); r0, r1 = Rf(a, z - .03), Rf(a, z + .03)
            if r0 - r1 > least: out.append((r0 - r1, a_deg, z, r0, r1))
    return sorted(out, reverse=True)

def spot(centre, r, a, z): return Vector((centre[0] + r * math.cos(a), centre[1] + r * math.sin(a), z))

def tree(p, outw, size, seed, wind=Vector((.8, .6, 0))):
    """A stunted tree bent by the wind: a trunk of three bends and two lobes of leaf."""
    p1 = p + (outw * .22 + UP * .55) * size; p2 = p1 + (outw * .12 + wind * .3 + UP * .5) * size; p3 = p2 + (wind * .42 + UP * .28) * size
    tube([p - UP * .1, p1, p2, p3], [.13 * size, .1 * size, .07 * size, .035 * size], 'bark', 5, rough=.08, seed=seed, name='trunk')
    clump(p3 + UP * .1 * size, (.78 * size, .66 * size, .4 * size), 'leaf', seed=seed * 3, lump=.34, flat=.5)
    clump(p2 + (outw * .3 - wind * .25 + UP * .05) * size, (.5 * size, .46 * size, .28 * size), 'leaf', seed=seed * 3 + 1, lump=.34, flat=.5, tint=(.9, .9, .9))

def bushes(rnd, Rf, zb, mid, count, zmin, zmax, sep=50):
    used = []
    for wdt, a_deg, z, r0, r1 in ledges(Rf, zb):
        if len(used) >= count: break
        if not zmin <= z <= zmax or any(abs((a_deg - b + 180) % 360 - 180) < sep and abs(z - zq) < 3 for b, zq in used): continue
        used.append((a_deg, z)); q = rnd.uniform(.36, .52)
        clump(spot(mid(z + .03), r1 + .22, math.radians(a_deg), z + q * .3), (q * 1.2, q, q * .7), 'leaf', seed=rnd.randrange(999), lump=.4, flat=.6, tint=(.92, .95, .9))

def wander(direction, zs, amounts, rmax=RMAX):
    """The towers are not lathes: push everything sideways by a little that changes with height, then keep the
    whole inside the README's radius."""
    bpy.context.view_layer.update()
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        apply(o); co = get_co(o); m = np.interp(co[:, 2], zs, amounts); co[:, 0] += direction[0] * m; co[:, 1] += direction[1] * m
        q = np.hypot(co[:, 0], co[:, 1]); co[:, :2] *= np.minimum(1., rmax / np.maximum(q, 1e-6))[:, None]; set_co(o, co)

def start(name):
    rnd = begin(name); palette('rock', '#77718c'); palette('leaf', '#3f6b5c'); palette('bark', '#4a3d3a'); recipe('rock', strata=.05, mottle=.07)
    return rnd

def spire_a():
    rnd = start('spire-a'); H = 18.
    prof = [(0, 2.9), (1, 2.6), (3, 2.2), (6, 1.8), (9, 1.4), (11.5, 1.0), (12.8, .9), (14, 1.3), (15.5, 1.65), (17, 1.6), (H, 1.25)]
    zb = beds(rnd, H); o, Rf, mid = strata_rock(prof, zb, n=14, seed=5, cracks=4, bites=[(205, 50, .42, 2.5, 12.5), (25, 40, .34, 13.2, 19)]); m = mid(H)
    tree(Vector((m[0] + .25, m[1] - .1, H - .05)), Vector((.3, -.6, 0)).normalized(), 1.25, 3); bushes(rnd, Rf, zb, mid, 4, 5, 16.5)
    wander((.7, -.5), [0, 3, 8, 12.5, 16, 30], [0, .05, .3, .5, .3, .2])
    return finish()

def spire_b():
    rnd = start('spire-b'); H = 15.5; c = (-.55, .1)
    prof = [(0, 2.35), (2, 2.0), (5, 1.6), (8, 1.25), (10.4, .9), (12, 1.15), (13.6, 1.45), (14.8, 1.3), (H, .9)]
    zb = beds(rnd, H); o, Rf, mid = strata_rock(prof, zb, n=12, seed=9, centre=c, cracks=3, bites=[(170, 50, .36, 3.5, 11.5), (300, 40, .3, 11.5, 16.5)])
    c2 = (1.75, .55); zb2 = beds(rnd, 9.2, (.6, 1.0)); o2, Rf2, mid2 = strata_rock([(0, 1.5), (2, 1.25), (4.5, .95), (6.5, .7), (8.2, .6), (9.2, .32)], zb2, n=9, seed=14, centre=c2, lobes=(.12, .08), cracks=2, drift=.1, name='pinnacle')
    bushes(rnd, Rf, zb, mid, 3, 4, 14); bushes(rnd, Rf2, zb2, mid2, 1, 3, 8)
    rock(.8, 'rock', seed=3, sub=2, M=T(-2.3, -1.9, 0) @ R(40)); rock(.55, 'rock', seed=4, sub=2, M=T(.6, -2.4, 0))
    wander((-.6, .7), [0, 4, 10, 13.5, 30], [0, .1, .4, .25, .2])
    return finish()

def spire_c():
    rnd = start('spire-c'); H = 21.5
    prof = [(0, 2.25), (2, 1.8), (5, 1.45), (9, 1.2), (13, 1.0), (16.5, .85), (18.4, .7), (19.3, .98), (20.3, .92), (H, .45)]
    zb = beds(rnd, H, (.7, 1.3), .25); o, Rf, mid = strata_rock(prof, zb, n=12, seed=21, cracks=4, lobes=(.2, .08), drift=.2, bites=[(100, 55, .4, 6, 17.5), (285, 45, .34, 1, 8.5)])
    rock(.7, 'rock', seed=8, sub=2, M=T(1.9, 1.3, 0) @ R(70))
    wander((.5, .8), [0, 5, 12, 18, 21, 30], [0, .1, .45, .7, .55, .5])
    return finish()

def spire_d():
    rnd = start('spire-d'); H = 12.6
    prof = [(0, 3.05), (1.2, 2.75), (3, 2.4), (5.5, 2.1), (7.5, 1.8), (8.6, 1.65), (9.4, 2.15), (10.6, 2.45), (11.8, 2.35), (H, 1.95)]
    zb = beds(rnd, H, (.6, 1.05), .28); o, Rf, mid = strata_rock(prof, zb, n=16, seed=33, cracks=5, drift=.22, bites=[(300, 42, .42, 8.2, 13.5), (120, 55, .34, 0, 7.5), (200, 30, .3, 5, 9.5)]); m = mid(H)
    tree(Vector((m[0] - .6, m[1] + .2, H - .05)), Vector((-.5, .4, 0)).normalized(), 1.2, 5); tree(Vector((m[0] + .75, m[1] - .45, H - .05)), Vector((.6, -.3, 0)).normalized(), .9, 6)
    clump((m[0] + .1, m[1] + .8, H + .25), (.7, .6, .42), 'leaf', seed=77, lump=.4, flat=.6); bushes(rnd, Rf, zb, mid, 3, 3, 11)
    wander((-.7, -.4), [0, 4, 8.6, 11, 30], [0, .08, .3, .2, .15])
    return finish()

MODELS = {'spire-a': spire_a, 'spire-b': spire_b, 'spire-c': spire_c, 'spire-d': spire_d}
if __name__ == '__main__': run(MODELS)
