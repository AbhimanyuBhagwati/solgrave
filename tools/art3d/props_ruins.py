"""The old ruins: ruin-arch-a/b, ruin-column-a/b/c, ruin-wall-a/b, standing-stone-a/b/c.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_ruins.py -- ruin-arch-a        (add  dry  to try it; no name: all ten)

What the people of the Sunwell left behind: pale stone in big blocks, a little of their gold still in it, and older
than those, standing stones with the sun cut into them. The arches open toward -Y (the front). The -a models carry
a little moss; the others are bare, for the dry provinces.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *
from props_lm_saltgrave import carve

def tone(rnd, v=.14):
    t = 1 - v * rnd.random(); w = rnd.uniform(-.02, .02); return (t * (1 + w), t, t * (1 - w))

def block(rnd, sx, sy, sz, M, bevel=.045, mat='stone', taper=1., **kw):
    return box(sx, sy, sz, mat, bevel=bevel, taper=taper, M=M, tint=tone(rnd), **kw)

def broken(o, rnd, k=1, deep=.4):
    """Break the top of a block or a shaft (in its own space) with k slanted cuts."""
    co = get_co(o); lo, hi = co.min(0), co.max(0); c = (lo + hi) / 2
    for i in range(k):
        a = rnd.uniform(0, TAU); n = Vector((math.cos(a) * rnd.uniform(.45, .9), math.sin(a) * rnd.uniform(.45, .9), 1.)).normalized()
        cut(o, (c[0] + math.cos(a) * (hi[0] - lo[0]) * .22, c[1] + math.sin(a) * (hi[1] - lo[1]) * .22, hi[2] - deep * (hi[2] - lo[2]) * rnd.uniform(.35, 1.)), n)
    return o

def seat(o, sink=.05):
    """Bake the part's place, sink it `sink` into the ground and close it at ground level."""
    apply(o); co = get_co(o); co[:, 2] -= co[:, 2].min() + sink; set_co(o, co)
    if sink > 0: cut(o, (0, 0, 0), (0, 0, -1), fill=True)
    return o

def seat_group(parts, sink=.05):
    """The same for several parts that belong together: they keep their places relative to each other."""
    for o in parts: apply(o)
    low = min(get_co(o)[:, 2].min() for o in parts)
    for o in parts:
        co = get_co(o); co[:, 2] -= low + sink; set_co(o, co)
        if sink > 0 and co[:, 2].min() < 0: cut(o, (0, 0, 0), (0, 0, -1), fill=True)
    return parts

def rubble(rnd, spots, mat='stone'):
    for x, y, r in spots:
        rock(r, mat, seed=rnd.randrange(999), sub=2, amp=.3, cuts=3, sink=.22, M=T(x, y, 0) @ R(rnd.uniform(0, 360)), tint=tone(rnd, .2))

def moss(rnd, spots):
    for x, y, z, r in spots:
        clump((x, y, z), (r, r * .85, r * .42), 'moss', seed=rnd.randrange(999), sub=2, lump=.3, flat=.75, shade='auto')

def courses(rnd, p0, p1, thick, heights, stands, z0=0., lens=(.95, 1.5), bevel=.045, gap=.025, chip=.6):
    """Real blocks laid course by course from p0 to p1 (x, y on the ground). stands(u) -> the height the wall still
    reaches at u (0..1 along it): blocks above that are gone, and the ones at the break are often broken."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0)); d = p1 - p0; L = d.length; d.normalize(); yaw = math.degrees(math.atan2(d.y, d.x)); z = z0
    for j, h in enumerate(heights):
        s = -rnd.uniform(.3, .6) * lens[0] if j % 2 else 0.
        while s < L - 1e-6:
            ln = rnd.uniform(*lens); a, b = max(s, 0.), min(s + ln, L); s += ln
            if L - b < .34: b = L; s = L
            if b - a < .3: continue
            u = (a + b) / 2 / L
            if stands(u) < z + h * .5: continue
            c = p0 + d * ((a + b) / 2)
            o = block(rnd, b - a - gap, thick * rnd.uniform(.95, 1.03), h - gap, T(c.x + rnd.uniform(-.02, .02), c.y + rnd.uniform(-.02, .02), z) @ R(yaw + rnd.uniform(-1.2, 1.2)), bevel)
            if stands(u) < z + h * 1.5 and rnd.random() < chip: broken(o, rnd)
        z += h
    return z

def fallen(rnd, x, y, sx, sy, sz, yaw, tilt, roll=0., sink=.07, **kw):
    return seat(block(rnd, sx, sy, sz, T(x, y, .5) @ R(yaw) @ R(tilt, 'X') @ R(roll, 'Y'), **kw), sink)

def sun_disc(M, r=.17):
    """A small gold sun with a dark heart, lying in the local XY plane and facing local +Z."""
    lathe([(0, 0), (r, 0), (r, .035), (0, .035)], 'trim', 12, M=M); lathe([(0, .03), (r * .55, .03), (r * .55, .06), (0, .06)], 'stone_dark', 10, M=M)

# ---------------------------------------------------------------- arches
def pier(rnd, x, hs, w=1.3, d=.92, impost=True):
    box(w + .24, d + .24, .2, 'stone', M=T(x, 0, 0), tint=tone(rnd)); z = .2
    for h in hs:
        block(rnd, w * rnd.uniform(.97, 1.02), d * rnd.uniform(.97, 1.02), h - .02, T(x + rnd.uniform(-.02, .02), rnd.uniform(-.02, .02), z) @ R(rnd.uniform(-1.5, 1.5))); z += h
    if impost: block(rnd, w + .2, d + .14, .24, T(x, 0, z), bevel=.04); z += .26
    return z

def arch_a():
    rnd = begin('ruin-arch-a')
    z = pier(rnd, -1.75, [.78, .7, .72]); pier(rnd, 1.75, [.74, .76, .7])
    arch(1.1, .56, .86, n=9, bevel=.04, key=1.2, seed=3, M=T(0, 0, z))
    sun_disc(T(0, -.44, z + 1.1 + .33) @ R(90, 'X'))
    block(rnd, .68, .84, .62, T(-2.06, 0, z)); broken(block(rnd, .7, .82, .6, T(-2.0, 0, z + .62)), rnd); block(rnd, .66, .84, .58, T(2.07, 0, z))
    fallen(rnd, 1.2, -1.5, .8, .6, .5, 25, 16, 8); rubble(rnd, [(-.7, 1.3, .3), (2.3, -1.2, .22)])
    moss(rnd, [(-2.0, .1, z + 1.2, .34), (1.9, -.45, .22, .4)])
    return finish()

def arch_b():
    rnd = begin('ruin-arch-b')
    z = pier(rnd, 1.75, [.78, .7, .72])
    arch(1.1, .56, .86, n=9, bevel=.04, key=1.2, keep=(0, 1, 2, 3, 4), seed=5, M=T(0, 0, z))
    block(rnd, .68, .84, .62, T(2.07, 0, z)); block(rnd, .66, .8, .56, T(2.05, 0, z + .62)); broken(block(rnd, .9, .82, .5, T(1.75, 0, z + 1.18)), rnd)
    pier(rnd, -1.75, [.78], impost=False); broken(block(rnd, 1.26, .9, .68, T(-1.75, 0, .98)), rnd, 2, .7)
    for x, y, yaw, tilt in ((-.5, -.9, 20, 12), (-.2, .95, -50, -18), (-2.2, -1.4, 75, 8)): fallen(rnd, x, y, .62, .86, .56, yaw, tilt, taper=.8)
    rubble(rnd, [(.3, -.2, .26), (-2.6, .9, .3), (-1.0, .3, .18)])
    return finish()

# ---------------------------------------------------------------- columns
def band(r, z, M=None, h=.09):
    return lathe([(r * .9, z), (r * 1.0, z), (r * 1.0, z + h), (r * .9, z + h)], 'trim', 20, cap=(False, False), M=M)

def column_a():
    rnd = begin('ruin-column-a'); r, h = .5, 5.2
    box(1.9, 1.9, .16, 'stone', M=R(7), tint=(.82, .82, .82)); U = T(0, 0, .16)
    column(r, h, flutes=10, M=U); band(r * .92, h - r * .7 - .16, U)
    broken(block(rnd, 1.75, 1.2, .5, U @ T(.14, 0, h) @ R(4)), rnd, 1, .6)
    fallen(rnd, 1.25, -.85, .9, .62, .46, 35, 14); rubble(rnd, [(-1.1, .8, .26)]); moss(rnd, [(-.5, -.55, .26, .36), (.5, .2, h + .66, .3)])
    return finish()

def drum(rnd, r, L, x, y, yaw, sink=.1, tilt=0.):
    o = lathe([(0, 0), (r, 0), (r, L), (0, L)], 'stone', 20, flute=(10, .13), M=T(x, y, r) @ R(yaw) @ R(90 + tilt, 'Y'), tint=tone(rnd))
    return seat(o, sink)

def column_b():
    rnd = begin('ruin-column-b'); r = .55
    box(2.1, 2.1, .16, 'stone', M=R(-5), tint=(.82, .82, .82))
    parts = column(r, 2.7, flutes=10, capital=False, M=T(0, 0, .16)); broken(parts[-1], rnd, 2, .22)
    drum(rnd, r * .93, 1.3, .9, -1.35, 12); drum(rnd, r * .9, 1.0, -1.9, .5, 100, tilt=6)
    q = r * .9; M = T(1.75, .95, .7) @ R(35) @ R(124, 'X')                     # the capital, thrown down (closed underneath)
    seat_group([lathe([(0, 0), (q * .84, 0), (q * .98, .08), (q * .9, .13), (q * 1.25, .28), (q * 1.25, .3), (0, .3)], 'stone', 20, M=M, tint=tone(rnd)),
                box(q * 2.7, q * 2.7, .16, 'stone', bevel=.03, M=M @ T(0, 0, .3), tint=tone(rnd))], .06)
    rubble(rnd, [(-.9, -1.0, .24), (.2, 1.5, .2)])
    return finish()

def column_c():
    rnd = begin('ruin-column-c'); r = .46
    block(rnd, 3.9, 1.55, .24, T(0, 0, 0) @ R(2), bevel=.04)
    parts = column(r, 4.2, flutes=10, capital=False, M=T(-1.05, 0, .24) @ R(2.5, 'Y')); broken(parts[-1], rnd, 2, .12); band(r * .9, 3.3, T(-1.05, 0, .24) @ R(2.5, 'Y'))
    parts = column(r, 1.25, flutes=10, capital=False, M=T(1.05, 0, .24)); broken(parts[-1], rnd, 2, .5)
    drum(rnd, r * .9, 1.5, 1.5, -1.5, -8); fallen(rnd, -.4, 1.35, .8, .6, .4, 60, 10)
    rubble(rnd, [(2.1, .9, .22), (-2.2, -1.0, .2)])
    return finish()

# ---------------------------------------------------------------- walls
def wall_a():
    rnd = begin('ruin-wall-a'); hs = [.62, .58, .6, .56, .58, .5]
    stands = lambda u: 3.5 - 2.75 * float(smooth(.3, .95, u)) + .25 * math.sin(u * 17)
    courses(rnd, (-2.6, 0), (2.6, 0), .78, hs, stands)
    fallen(rnd, 2.2, -1.1, .95, .7, .52, 20, 12); fallen(rnd, 1.2, 1.15, .8, .62, .5, -35, -15, 6); rubble(rnd, [(2.9, .5, .26), (.4, -1.0, .2)])
    moss(rnd, [(-2.2, 0, 3.42, .4), (.2, -.4, .12, .42)])
    return finish()

def wall_b():
    rnd = begin('ruin-wall-b'); hs = [.62, .58, .6, .56, .56]
    courses(rnd, (-2.38, 1.3), (-1.55, 1.3), .74, hs[:3], lambda u: 9., lens=(.9, .95), chip=0)   # the doorway's free jamb
    courses(rnd, (-.35, 1.3), (1.77, 1.3), .74, hs[:3], lambda u: 9., chip=0)                    # the wall to the corner, up to the lintel
    courses(rnd, (.12, 1.3), (1.77, 1.3), .74, hs[3:], lambda u: 2.2 + 1.0 * float(smooth(.2, .7, u)), z0=1.8)
    courses(rnd, (1.4, 1.3 - .37), (1.4, -2.2), .74, hs, lambda u: 3.0 - 2.4 * float(smooth(.15, .95, u)))
    block(rnd, 2.0, .8, .5, T(-.93, 1.3, 1.8), bevel=.05)                      # the lintel over the doorway
    fallen(rnd, -.9, .1, .9, .66, .5, 30, 14); rubble(rnd, [(.3, -1.5, .26), (-2.4, .3, .2), (.6, .5, .18)])
    return finish()

# ---------------------------------------------------------------- standing stones
def menhir(h, w, d, seed, sub=3, amp=.2, cuts=5, taper=.55, mat='rock', **kw):
    """A hewn standing stone on Z=0: h tall, w wide (X) and d thick (Y) at the foot."""
    o = rock(1., mat, seed=seed, sub=sub, squash=(1, 1, 1), amp=amp, cuts=cuts, sink=.08, **kw)
    co = get_co(o); co[:, 2] -= co[:, 2].min(); zz = co[:, 2] / co[:, 2].max(); k = 1 - (1 - taper) * zz ** 1.7
    co[:, 0] *= w / 2 / np.abs(co[:, 0]).max() * k; co[:, 1] *= d / 2 / np.abs(co[:, 1]).max() * k; co[:, 2] = zz * h
    set_co(o, co); return o

def glyph(o, cx, cz, r0, r1, side=-1, seg=22, rays=8, lift=.024):
    """The sun cut into a stone and filled with gold: a ring (r0..r1) and rays, laid on the face that looks toward
    -Y (side=-1) or +Y (side=1), following the surface. The part must already be in place (apply())."""
    co = get_co(o); tree = BVHTree.FromPolygons(co.tolist(), [list(p.vertices) for p in o.data.polygons]); V, F = [], []
    def hit(r, a):
        h = tree.ray_cast((cx + r * math.cos(a), 30 * side, cz + r * math.sin(a)), (0, -side, 0), 60)
        return None if h[0] is None else h[0] + h[1] * lift
    def quad(q):
        if any(p is None for p in q): return
        b = len(V); V.extend(tuple(p) for p in q); F.append((b, b + 1, b + 2, b + 3) if side < 0 else (b + 3, b + 2, b + 1, b))
    for i in range(seg):
        a0, a1 = TAU * i / seg, TAU * (i + 1) / seg; quad([hit(r0, a0), hit(r1, a0), hit(r1, a1), hit(r0, a1)])
    for i in range(rays):
        a = TAU * (i + .5) / rays; ra, rb = r1 * 1.3, r1 * (1.95 if i % 2 else 1.65)
        quad([hit(ra, a - .13), hit(rb, a - .035), hit(rb, a + .035), hit(ra, a + .13)])
    return mesh(V, F, 'trim', 'flat', name='glyph', occlude=False, ao=.3) if F else None

def stone_a():
    rnd = begin('standing-stone-a'); recipe('rock', strata=.12, sthick=.5)
    o = menhir(5.3, 1.9, .95, 7, taper=.5); o.matrix_world = R(4, 'Y') @ R(-3, 'X'); seat(o, .1)
    for side in (-1, 1): glyph(o, .1, 3.3, .3, .4, side)
    seat(menhir(1.1, 1.0, .7, 12, sub=2, cuts=3, taper=.7, M=T(1.5, -.5, 0) @ R(30)), .05)
    moss(rnd, [(-.75, -.35, .1, .42), (.9, .5, .08, .34)])
    return finish()

def stone_b():
    rnd = begin('standing-stone-b'); recipe('rock', strata=.12, sthick=.5)
    o = menhir(3.9, 2.5, .7, 3, taper=.78, cuts=5, amp=.16)
    carve(o, lathe([(0, -2), (.46, -2), (.46, 2), (0, 2)], None, 14, M=T(.05, 0, 2.5) @ R(90, 'X')))
    o.matrix_world = R(-3, 'Y'); seat(o, .1)
    for side in (-1, 1): glyph(o, -.08, 2.5, .6, .7, side, rays=10)
    rubble(rnd, [(1.6, -.5, .3), (-1.5, .6, .24)], 'rock')
    return finish()

def stone_c():
    rnd = begin('standing-stone-c'); recipe('rock', strata=.12, sthick=.5)
    o = menhir(3.1, 1.25, .8, 21, taper=.55); o.matrix_world = T(-1.3, .5, 0) @ R(20) @ R(-5, 'Y'); seat(o, .08); glyph(o, -1.18, 1.75, .15, .21, -1, seg=16, rays=6)
    o = menhir(2.35, 1.1, .7, 22, sub=2, taper=.6, cuts=4); o.matrix_world = T(.5, 1.0, 0) @ R(-15) @ R(6, 'Y'); seat(o, .08)
    o = menhir(2.7, 1.1, .7, 23, sub=2, taper=.6, cuts=4); o.matrix_world = T(1.3, -.9, .5) @ R(65) @ R(84, 'Y'); seat(o, .12)      # one has fallen
    rubble(rnd, [(-.3, -.9, .26)], 'rock'); moss(rnd, [(-.2, .5, .08, .4)])
    return finish()

MODELS = {'ruin-arch-a': arch_a, 'ruin-arch-b': arch_b, 'ruin-column-a': column_a, 'ruin-column-b': column_b, 'ruin-column-c': column_c,
          'ruin-wall-a': wall_a, 'ruin-wall-b': wall_b, 'standing-stone-a': stone_a, 'standing-stone-b': stone_b, 'standing-stone-c': stone_c}
if __name__ == '__main__': run(MODELS)
