"""Basalt columns of Cinderreach: basalt-a to basalt-c.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_minerals_basalt.py -- basalt-a      (or several names, or: all; add dry)

A tight honeycomb of six-sided columns, as cooling lava makes them: no two columns the same shape (they are the
cells round a jittered honeycomb of points, so they fit together with only a crack between), of very different
heights, the tops flat or a little tilted. Every column has its top edge worn off as a narrow bevel, painted lighter
than the near-black body; the top face itself stays dark. Low on one side a few of the cracks glow: thin seams of lava
(`glow`, the colour of the Cinderreach landmark), which also warm the stone next to them.
The family: a a tall organ-pipe cluster, b a broad cluster stepping up like stairs, c a low broken cluster with two
fallen drums.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_minerals_parts import *

FOOT, BODY, TOP, WORN = .38, .50, .60, 1.3      # multipliers on the material: foot of a side, upper side, top face, worn bevel

def setup():
    # A lighter basalt than the landmark's '#39353c', so that the worn edges have somewhere to go (paint cannot go
    # above the material's own colour): the bodies are tinted back down to the landmark's near-black.
    palette('basalt', '#524c56'); recipe('basalt', mottle=.08, ground=.06)
    palette('glow', '#ff8a3c', emit='#ff5a1c', strength=5.5)          # as the Cinderreach landmark

def honeycomb(d, keep, seed=0, jitter=.14, reach=2.3):
    """The cells of a jittered honeycomb of points, d apart: -> (cells of the points that keep(x, y) accepts, their
    points). Points outside are only there to give the outer cells their shape."""
    rnd = random.Random(seed); inside, outside = [], []; N = 12
    for j in range(-N, N + 1):
        for i in range(-N, N + 1):
            p = ((i + (j % 2) / 2) * d + rnd.uniform(-jitter, jitter) * d, j * d * .866 + rnd.uniform(-jitter, jitter) * d)
            (inside if keep(*p) else outside).append(p)
    far = max(math.hypot(*p) for p in inside) + reach * d; outside = [p for p in outside if math.hypot(*p) < far]
    box_ = [(-far * 2, -far * 2), (far * 2, -far * 2), (far * 2, far * 2), (-far * 2, far * 2)]
    return cells(inside + outside, box_)[:len(inside)], inside

def column(poly, h, grad=(0., 0.), bevel=.07, tone=(1., 1., 1.), z0=0.):
    """One column: the polygon `poly` (anticlockwise) from z0 up to h over its centre, its top a plane with the slope
    grad, the top edge worn off as a bevel. Closed underneath. Painted: dark foot, body, dark top, light bevel."""
    P = np.asarray(poly, float); c = P.mean(0); k = len(P); rho = float(np.linalg.norm(P - c, axis=1).mean()); Q = c + (P - c) * (1 - bevel / rho)
    zt = lambda p: h + float((p - c) @ np.asarray(grad, float))
    v = [(p[0], p[1], z0) for p in P] + [(p[0], p[1], max(zt(p) - bevel, z0 + .02)) for p in P] + [(q[0], q[1], max(zt(q), z0 + .04)) for q in Q]
    f = [tuple(reversed(range(k)))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    f += [(k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i) for i in range(k)] + [tuple(range(2 * k, 3 * k))]
    o = mesh(v, f, 'basalt', 'flat', name='column'); tone = np.asarray(tone, float); up = unit(np.array((-grad[0], -grad[1], 1.)))
    def fn(cc, n, a, pts):
        q = float(n @ up)
        if q > .97: return TOP * tone
        if q > .3: return WORN * tone
        if n[2] < -.9: return FOOT * tone
        return np.where((pts[:, 2] < z0 + .03)[:, None], FOOT, BODY) * tone
    return paint_faces(o, fn)

def cluster(d, keep, height, seed=0, tilt=.10, bevel=.07, gap=.05, jitter=.14):
    """Columns for the cells of a honeycomb. height(point, rnd, all the points) -> how tall the column over that
    point stands, or (height, slope of its top). -> list of (part, cell before the crack was cut, height, point)."""
    rnd = random.Random(seed * 17 + 3); cs, pts = honeycomb(d, keep, seed, jitter); out = []
    for cell, p in zip(cs, pts):
        poly = tidy_poly(inset_poly(cell, gap / 2), .07)
        if len(poly) < 3: continue
        h = height(p, rnd, pts); t = tilt * rnd.choice((0., .5, 1., 1.))
        if isinstance(h, tuple): h, t = h
        a = rnd.uniform(0, TAU); g = (t * math.cos(a), t * math.sin(a))
        q = rnd.uniform(.88, 1.08); tone = (q * rnd.uniform(.97, 1.03), q * rnd.uniform(.96, 1.), q * rnd.uniform(.98, 1.06))
        out.append((column(poly, h, g, bevel, tone), cell, h, p))
    return out

def seams(cols, sector, count=3, tall=(.45, .95), inset=.05, width=.085, seed=0, under=.12, least=.2, run=(.3, .5), fall=(.35, .6)):
    """Lava in a few of the cracks: for pairs of neighbouring columns whose shared crack opens on the outside within
    the sector (two azimuths in degrees), a thin wall of `glow` in the crack, low, running in from the opening.
    tall: how high it stands at the opening, but always `under` below the lower of the two columns (and left out if
    that makes it lower than `least`); run: how far in it goes; fall: its height at the inner end, as a share.
    Returns the points that glow, for warm()."""
    rnd = random.Random(seed * 5 + 1); c0 = np.mean([c[3] for c in cols], 0); found = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            A, B = cols[i][1], cols[j][1]; shared = [np.array(p) for p in A if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-6 for q in B)]
            if len(shared) != 2: continue
            a, b = sorted(shared, key=lambda p: -float(np.linalg.norm(p - c0)))          # a: the outer end
            if any(math.hypot(a[0] - q[0], a[1] - q[1]) < 1e-6 for k, c in enumerate(cols) if k not in (i, j) for q in c[1]): continue      # not an opening
            az = math.degrees(math.atan2(a[1] - c0[1], a[0] - c0[0])) % 360
            if not (sector[0] <= az <= sector[1]): continue
            found.append((az, a, b, min(cols[i][2], cols[j][2])))
    found.sort(key=lambda t: t[0]); pick = found if len(found) <= count else [found[int(round(k * (len(found) - 1) / max(count - 1, 1)))] for k in range(count)]
    lit = []
    for az, a, b, hmax in pick:
        e = b - a; L = float(np.linalg.norm(e)); e = e / L; nrm = np.array((-e[1], e[0])); hz = min(rnd.uniform(*tall), hmax - under)
        if hz < least: continue
        p0 = a + e * inset; p1 = a + e * min(L, inset + rnd.uniform(*run)); w = width / 2; h1 = hz * rnd.uniform(*fall)
        v = [(*(p0 - nrm * w), 0), (*(p0 + nrm * w), 0), (*(p1 + nrm * w), 0), (*(p1 - nrm * w), 0),
             (*(p0 - nrm * w), hz), (*(p0 + nrm * w), hz), (*(p1 + nrm * w), h1), (*(p1 - nrm * w), h1)]
        f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]              # outward: 0-1-2-3 runs clockwise seen from above
        mesh(v, f, 'glow', 'flat', name='seam'); lit.append((*((p0 + p1) / 2), hz * .5, .75))
    return lit

def warm(lit, strength=.55):
    """The warm light of the lava on the stone near it (the game's glow gives no light of its own)."""
    if not lit: return
    src = np.array(lit)
    for o in parts():
        if o.data.materials[0].name == 'glow': continue
        co = world_co(o); dist = np.linalg.norm(co[:, None, :] - src[None, :, :3], axis=2); w = np.clip(1 - dist / src[None, :, 3], 0, 1) ** 2
        w = np.clip(w.max(1) + .3 * w.sum(1), 0, 1) * strength
        set_tint(o, np.stack([1 + 1.1 * w, 1 + .28 * w, 1 - .45 * w], 1))

def basalt_a(seed=4, d=.45, peak=(.24, .30)):
    """A tall organ-pipe cluster: the tallest pipes stand together off the middle, so that one side is a cliff and the
    other falls away in big uneven steps down to short stubs; a few pipes are broken off lower (5.5 high)."""
    pk = np.array(peak)
    def height(p, rnd, pts):
        t = float(np.linalg.norm(np.array(p) - pk)); h = 5.5 * (1 - min(t / 1.45, 1.) ** 1.7) * (1. if t < .62 * d else rnd.uniform(.84, 1.))
        if t > d and rnd.random() < .2: h *= rnd.uniform(.5, .72)
        return max(h, rnd.uniform(.35, .8))
    cols = cluster(d, lambda x, y: math.hypot(x * .95, y * 1.08) < .93, height, seed, tilt=.14)
    warm(seams(cols, (150, 300), 3, seed=seed))
    fit_radius(h=5.5)

def basalt_b(seed=7, d=.58):
    """A broad cluster stepping up like stairs: terraces of a few columns each, level like paving, from the near side
    up to a ridge, with a lower row behind it (3.5 high)."""
    u = unit(np.array((.62, .78))); w = np.array((-u[1], u[0]))
    def height(p, rnd, pts):
        q = np.array(p); s = float(q @ u) + .09 * math.sin(2.3 * float(q @ w) + seed); step = math.floor((s + 1.38) / .45)
        if step >= 5: return rnd.uniform(1.5, 2.5)                         # the row behind the ridge
        if rnd.random() < .1: step += rnd.choice((1, -1))
        return max(.36 + .78 * min(step, 4) + rnd.uniform(-.05, .05), .3)
    cols = cluster(d, lambda x, y: math.hypot(x * .92, y * 1.02) < 1.16, height, seed, tilt=.05)
    warm(seams(cols, (170, 320), 3, tall=(.35, .7), seed=seed))
    fit_radius(h=3.5)

def drum(L, r, M, seed=0, bevel=.05, tone=(1., 1., 1.)):
    """A fallen length of column: a six-sided prism L long lying along its own X, both ends bevelled; what would lie
    under the ground is cut off, so that it rests in the ground on a flat underside."""
    poly = polygon(6, 1., .08, seed, phase=math.pi / 6); P = np.asarray(poly) * r; Q = P * (1 - bevel / r); k = 6
    v = [(-L / 2, p[0], p[1]) for p in Q] + [(-L / 2 + bevel, p[0], p[1]) for p in P] + [(L / 2 - bevel, p[0], p[1]) for p in P] + [(L / 2, p[0], p[1]) for p in Q]
    f = [tuple(reversed(range(k)))] + [(a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i) for a in range(3) for i in range(k)] + [tuple(range(3 * k, 4 * k))]
    o = mesh(v, f, 'basalt', 'flat', M, name='drum'); apply(o); cut(o, (0, 0, 0), (0, 0, -1))
    tone = np.asarray(tone, float); ax = np.array(M.to_3x3() @ Vector((1, 0, 0)))
    def fn(cc, n, a, pts):
        q = abs(float(n @ ax)); return (FOOT if n[2] < -.9 else TOP if q > .97 else WORN if q > .3 else BODY) * tone
    return paint_faces(o, fn)

def basalt_c(seed=3, d=.50):
    """A low broken cluster: stumps of every height round three neighbours that still stand, each lower than the
    last, their tops broken aslant; two fallen drums lie against its foot, and lava shows in the cracks between a
    few of the stumps (2.2 high)."""
    def height(p, rnd, pts):
        r = sorted(pts, key=lambda q: math.hypot(q[0] + .10, q[1] - .22)).index(p)
        if r < 3: return ((2.2, rnd.uniform(1.4, 1.6), rnd.uniform(.95, 1.15))[r], .3)
        return rnd.choice((.2, .3, .42, .6, .8)) * rnd.uniform(.9, 1.1)
    cols = cluster(d, lambda x, y: math.hypot(x, y * 1.1) < 1.0, height, seed, tilt=.16)
    drum(.95, .27, T(.66, -1.06, .2) @ R(24) @ R(7, 'Y'), seed, tone=(.95, .93, .98))
    drum(.62, .25, T(-1.16, -.40, .19) @ R(105) @ R(-5, 'Y'), seed + 1, tone=(1.04, 1., 1.06))
    warm(seams(cols, (140, 330), 3, tall=(.3, .7), seed=seed, under=.08, least=.14, run=(.3, .45), fall=(.7, .9)))
    fit_radius(h=2.2)

MODELS = {'basalt-a': model('basalt-a', basalt_a, setup), 'basalt-b': model('basalt-b', basalt_b, setup), 'basalt-c': model('basalt-c', basalt_c, setup)}
if __name__ == '__main__': run(MODELS)
