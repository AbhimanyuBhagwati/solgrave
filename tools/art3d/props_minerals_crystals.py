"""Glass shard clusters of the Glasswaste: crystal-a to crystal-d.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_minerals_crystals.py -- crystal-a      (or several names, or: all; add dry)

A cluster is a handful of six-sided prisms leaning apart from one root under the ground, one of them clearly the
master, with chisel-cut heads and a few splinters at the foot. The paint goes by height along each shard: deep blue at
the root, ice blue in the body, almost white at the head and along the worn edges (the long edges are cut off as thin
strips so that the paint has somewhere to put them). Two of the four carry one thin warm sliver of `glow` at the root.
The family: a one tall master with three small, b a fan of five, c a low burst of many, d two tall twins crossing.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_minerals_parts import *

# the paint: the colour a face should end up with, as a multiplier on the material, at stops along a shard's length
# (0 at the ground, 1 at its tip). The kit keeps every colour between 0.30 and 1, which is as deep as the root can go.
STOPS = (0., .30, .62, 1.)
RAMP = np.array(((.30, .42, 1.20), (.36, .58, 1.02), (.47, .73, .98), (.74, .90, 1.)))      # root, low, body, pale
WORN, HEAD = np.array((1., 1., 1.)), np.array((.98, .99, 1.))
OPEN = .80                                           # what the automatic paint gives an open face, divided out below

def setup():
    palette('glass', '#dcf0f9')                       # a little whiter than the kit's glass, so that the heads can be near white
    palette('glow', '#fff1d6', emit='#ffd08a', strength=4.)

def shard(L, r, lean=0., az=0., seed=0, sides=6, flat=.8, taper=.74, strip=.2, tip='chisel', focus=.45, loops=(), head=.26, off=(0., 0.), mat='glass'):
    """One shard, L long above the ground and about r thick at the ground, narrowing to `taper` of that at the head.
    Its axis leans `lean` degrees from upright toward the azimuth `az` (degrees from +X) and passes through the point
    `focus` under the origin (above it when negative), moved sideways by `off`, so that the shards of a cluster spread
    from one root. strip: the width of the worn strips along its edges, as a share of r (0: none). tip: 'chisel' (two
    faces meeting in a slanting ridge) or 'slant' (one oblique cut with its high edge taken off); both lose their
    sharpest corner. head: the share of the length taken by the cut head. loops: edge loops for the paint, as shares of
    the length. Closed underneath."""
    rnd = random.Random(seed); poly = polygon(sides, flat, .10, seed)
    if strip: poly = chamfer(poly, strip)
    th = math.radians(lean); tg = focus / math.cos(th); z0 = tg - r * math.tan(th) - .08; Lt = tg + L        # along the axis: ground, foot, head
    wide = lambda q: r * (1 - (1 - taper) * (q - tg) / L)
    lv = [(z0, wide(z0))] + [(tg + q * L, wide(tg + q * L)) for q in loops] + [(Lt + .25 * L, wide(Lt + .25 * L))]
    o = prism(poly, lv, mat, 'flat', name='shard', ao=.4)
    psi = rnd.uniform(-.4, .4) + (math.pi if rnd.random() < .5 else 0); eh = np.array((math.cos(psi), math.sin(psi), 0.)); s = np.array((-eh[1], eh[0], 0.)); z = np.array((0, 0, 1.))
    P = np.array((rnd.uniform(-.12, .12) * r, rnd.uniform(-.12, .12) * r * flat, Lt)); rt = r * taper; Hd = min(max(head * L, 1.3 * rt), 5. * rt)
    if tip == 'chisel':
        tau = math.radians(rnd.uniform(18, 30)); e = math.cos(tau) * eh + math.sin(tau) * z; u = -math.sin(tau) * eh + math.cos(tau) * z
        aA = math.pi / 2 - math.atan(rt * flat / (Hd * rnd.uniform(.55, .7))); aB = math.pi / 2 - math.atan(rt * flat / (Hd * rnd.uniform(.9, 1.)))
        cut(o, P, math.cos(aA) * u + math.sin(aA) * s); cut(o, P, math.cos(aB) * u - math.sin(aB) * s)
    else:
        g = math.pi / 2 - math.atan(2 * rt / Hd); cut(o, P, math.cos(g) * z + math.sin(g) * eh)
        cut(o, P - eh * (.45 * rt) + z * (.45 * rt * math.tan(g)), unit(math.cos(math.radians(40)) * z - math.sin(math.radians(40)) * eh + .3 * s))
    co = get_co(o); apex = co[int(np.argmax(co[:, 2]))]; out = np.array((apex[0], apex[1], 0.)); out = out / max(np.linalg.norm(out), 1e-6)
    nC = unit(.5 * out + .86 * z); cut(o, apex - nC * (.16 * rt), nC)                         # the sharpest corner taken off
    M = T(off[0], off[1], -focus) @ R(az, 'Z') @ R(lean, 'Y') @ R(rnd.uniform(0, 360), 'Z'); o.matrix_world = M; apply(o)
    cut(o, (0, 0, 0), (0, 0, -1))
    d = np.array(M.to_3x3() @ Vector((0, 0, 1))); p0 = np.array((off[0], off[1], -focus)) + d * (focus / d[2])
    en = [M.to_3x3() @ Vector((b[1] - a[1], a[0] - b[0], 0.)).normalized() for a, b in zip(poly, poly[1:] + poly[:1])]      # outward normals of the long sides
    o['axis'] = [float(x) for x in d]; o['p0'] = [float(x) for x in p0]; o['sides'] = [float(x) for v in en for x in v]; o['strips'] = bool(strip)
    return o

def glaze(o, lo=0.):
    """Paint a shard by height along its own axis: deep blue root, ice-blue body, near-white head, white worn strips.
    lo lifts the root colour (0..1) for small splinters, which never get deep."""
    d = np.array(o['axis']); p0 = np.array(o['p0']); en = np.array(o['sides']).reshape(-1, 3); strips = o['strips']
    co = world_co(o); tmax = float(((co - p0) @ d).max())
    def ramp(t):
        t = np.clip(lo + (1 - lo) * t, 0, 1); return np.stack([np.interp(t, STOPS, RAMP[:, i]) for i in range(3)], 1)
    def fn(c, n, a, pts):
        t = ((pts - p0) @ d) / tmax; base = ramp(t)
        if abs(float(n @ d)) < .3:                                   # a long side: which one?
            k = int(np.argmax(en @ n))
            if strips and k % 2 == 0: return (base + (WORN - base) * (.5 + .5 * smooth(.0, .45, t))[:, None]) / OPEN    # a worn strip
            return base * (1.035 if (k // 2 if strips else k) % 2 else .965) / OPEN
        if n[2] < -.9: return base / OPEN
        return HEAD * (.95 + .05 * max(float(n[2]), 0.)) / OPEN       # a face of the head
    paint_faces(o, fn); return o

KINDS = dict(M=(dict(strip=.2, tip='chisel', loops=(.30, .62)), 0.),            # a master: worn strips, chisel head, two loops
             m=(dict(strip=.2, tip='chisel', loops=(.45,)), .04),               # a middle one
             n=(dict(strip=.2, tip='chisel'), .10),                             # a lesser one, without a loop
             s=(dict(strip=0, tip='slant', head=.34), .12),                     # a small one: plain six sides, one slanting cut
             x=(dict(strip=0, tip='slant', sides=5, flat=.7, head=.4), .28))    # a splinter: five sides, thin

def cluster(spec, seed=0, focus=.45):
    """Shards from rows (L, r, lean, az, kind) or (L, r, lean, az, kind, (dx, dy)); kind: a key of KINDS."""
    out = []
    for i, row in enumerate(spec):
        L, r, lean, az, kind = row[:5]; kw, lo = KINDS[kind]
        o = shard(L, r, lean, az, seed=seed * 31 + i, focus=focus, off=row[5] if len(row) > 5 else (0., 0.), **kw)
        glaze(o, lo); out.append(o)
    return out

def sliver(p0, p1, w, turn=0.):
    """A thin four-sided splinter of light from p0 to p1, w wide at its middle (a long double point)."""
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0); L = d.length; m = .38
    v = [(0, 0, 0)] + [(w * math.cos(a), w * .55 * math.sin(a), L * m) for a in (0, TAU / 4, TAU / 2, 3 * TAU / 4)] + [(0, 0, L)]
    f = [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 1, 5)]
    return mesh(v, f, 'glow', 'flat', aim(p0, d, turn), 'sliver')

def crystal_a(seed=1):
    """One tall master shard with three small ones, two splinters and one small shard of light (5.5 high)."""
    cluster([(5.6, .56, 5, 200, 'M'), (2.6, .36, 22, 20, 'm'), (1.8, .29, 28, 135, 's'), (1.3, .25, 32, 262, 's'),
             (.8, .13, 44, 320, 'x'), (.65, .12, 48, 80, 'x')], seed)
    sliver((-.20, -.30, 0), (-.46, -.66, 1.1), .13)                  # one small shard of light at the master's foot
    fit_radius(h=5.5)

def crystal_b(seed=2):
    """A fan of five, the middle one the master, and two splinters (3.5 high). The fan is bent a little, like a
    shell, so that it does not vanish when seen edge on."""
    cluster([(3.6, .48, 4, 96, 'M'), (3.05, .39, 17, 28, 'm'), (2.7, .36, 20, 155, 'm'), (2.2, .32, 32, 335, 'n'), (1.75, .30, 35, 208, 'n'),
             (.8, .13, 44, 270, 'x'), (.7, .12, 46, 110, 'x')], seed, focus=.6)
    fit_radius(h=3.5)

def crystal_c(seed=3):
    """A low burst of many short shards (1.8 high)."""
    rnd = random.Random(seed); spec = [(1.95, .34, 8, 40, 'm')]
    for k in range(4): spec.append((rnd.uniform(1.3, 1.7), rnd.uniform(.24, .29), rnd.uniform(24, 34), 20 + k * 90 + rnd.uniform(-18, 18), 's'))
    for k in range(5): spec.append((rnd.uniform(.9, 1.3), rnd.uniform(.17, .22), rnd.uniform(44, 54), 50 + k * 72 + rnd.uniform(-16, 16), 's' if k % 2 else 'x'))
    cluster(spec, seed, focus=.38)
    fit_radius(h=1.8)

def crystal_d(seed=4):
    """Two tall twins crossing low down, a sliver of light caught in the notch between them, three small shards
    (4.5 high)."""
    cluster([(4.7, .44, 14, 172, 'M', (0, -.2)), (4.1, .41, 16, 352, 'M', (0, .2))], seed, focus=-1.5)
    cluster([(1.5, .25, 30, 80, 's'), (1.2, .22, 36, 255, 's'), (.7, .12, 46, 300, 'x')], seed + 5)
    sliver((-.02, 0, 1.7), (-.05, 0, 3.3), .15)
    fit_radius(h=4.5)

MODELS = {'crystal-a': model('crystal-a', crystal_a, setup), 'crystal-b': model('crystal-b', crystal_b, setup),
          'crystal-c': model('crystal-c', crystal_c, setup), 'crystal-d': model('crystal-d', crystal_d, setup)}
if __name__ == '__main__': run(MODELS)
