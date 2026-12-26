"""Salt pillars of Saltgrave: salt-a to salt-c.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_minerals_salt.py -- salt-a      (or several names, or: all; add dry)

Wind-eroded pillars of bedded salt, six-sided and rough like the pillars round the Saltgrave landmark, in the same
cool white with blue shadows (the palette and recipe of props_lm_saltgrave.py). A pillar is one skin of uneven rings:
a flaring crusted foot, a shelf or a small overhang where a harder bed lies, a waist the wind has eaten into from one
side, and a cap wider than the neck, pushed downwind and undercut. Each row of faces between two rings is a bed with
its own shade (white, grey, or a thin dark seam), so the strata have crisp borders; the kit's fine strata run over
that. Tops are dusted white, the undersides of overhangs are cool and dark. salt-a carries a rust stain low down.
The family: a one tall capped pillar, b three pillars of different heights on one crusted mound, c a low cracked crust
of polygonal plates with one short broken stub.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_minerals_parts import *

SHADES = dict(a=np.array((1., 1., 1.)), b=np.array((.58, .62, .71)), c=np.array((.36, .40, .50)))      # white bed, grey bed, dark seam
TOP, UNDER = np.array((1.16, 1.16, 1.16)), np.array((.78, .82, .92))      # dusted tops, undersides of overhangs
RUST = np.array((1., .55, .32))

def setup():
    palette('salt', '#f0f2f5'); recipe('salt', strata=.07, top=.12, shadow=(.78, .86, 1.), light=(1., 1., 1.))      # as the Saltgrave landmark

def salt_colour(shade, n, pts, rust=None):
    """The colours of one face: its bed's shade on a side, white on an upward face, cool on an underside;
    rust=(z0, z1) stains from z1 (nothing) down to z0 (full), unevenly."""
    side = SHADES[shade] if isinstance(shade, str) else np.asarray(shade, float)
    col = np.tile(TOP if n[2] > .6 else UNDER * side if n[2] < -.35 else side, (len(pts), 1))
    if rust:
        w = smooth(rust[1], rust[0], pts[:, 2]) * (.62 + .38 * noise3(pts * 1.3 + 4.2, 3)); col = col * (1 + (RUST - 1) * np.clip(w, 0, 1)[:, None])
    return col

def paint_salt(o, shade='a', rust=None):
    """One shade for the whole part."""
    return paint_faces(o, lambda c, n, a, pts: salt_colour(shade, n, pts, rust))

def pillar(prof, at=(0., 0., 0.), n=6, seed=0, lean=(0., 0.), wobble=.04, tilt=.06, dip=(.05, -.02), twist=12., eat=(), rough=.18, uneven=.36, rust=None, drift=None,
           chips=0, chip=(.86, .96), rise=(-.1, 1.1), planes=(), ao=.6):
    """A weathered pillar as one skin of uneven rings, each row of faces between two rings a bed with its own shade.
    prof, bottom first: (z, r) or (z, r, shade of the bed above: 'a' white, 'b' grey, 'c' dark seam; left out, white
    and grey take turns). Two entries at one height are a shelf (the upper smaller) or an overhang (the upper larger).
    at: where the foot stands; lean, drift: how the centre wanders with height; dip: how the beds slope; wobble, tilt,
    twist, rough, uneven: how uneven they lie; eat: hollows, see stack(); chips: corners taken off by flat cuts
    afterwards; planes: (point, normal) cuts, for a broken top."""
    rnd = random.Random(seed * 7 + 1); lie = {}; z00 = prof[0][0]
    def level(z, r, *_):
        if z not in lie: lie[z] = (0., 0., 0., 0., 0.) if z == z00 else (dip[0] + rnd.uniform(-tilt, tilt), dip[1] + rnd.uniform(-tilt, tilt), rnd.uniform(-wobble, wobble), rnd.uniform(-wobble, wobble), rnd.uniform(-twist, twist))
        tx, ty, wx, wy, tw = lie[z]
        return (z + at[2], r, (at[0] + lean[0] * (z - z00) + wx, at[1] + lean[1] * (z - z00) + wy), tw, (tx, ty))
    levels = [level(*q) for q in prof]; dr = (lambda z: drift(z - at[2])) if drift else None
    o = stack(levels, n=n, seed=seed, rough=rough, uneven=uneven, eat=[(a, d, z + at[2], rz, w) for a, d, z, rz, w in eat], drift=dr, mat='salt', name='pillar', ao=ao)
    shades = ['a']; k = 0                                   # shades[0]: a face that is not part of a bed (an end, a fresh break)
    for q in prof[:-1]:
        if len(q) > 2 and q[2]: shades.append(q[2])
        else: shades.append('ab'[k % 2]); k += 1
    tag = o.data.attributes.new('bed', 'INT', 'FACE')      # every face remembers its bed through the cuts that follow
    tag.data.foreach_set('value', [0] + [i + 1 for i in range(len(prof) - 1) for _ in range(n)] + [0])
    for i in range(chips):
        a = rnd.uniform(0, TAU); nrm = unit(np.array((math.cos(a), math.sin(a), rnd.uniform(*rise)))); co = get_co(o); c = co.mean(0)
        cut(o, c + nrm * float(((co - c) @ nrm).max()) * rnd.uniform(*chip), nrm)
    for q, nrm in planes: cut(o, (q[0] + at[0], q[1] + at[1], q[2] + at[2]), nrm)
    unweld(o); bed = np.zeros(len(o.data.polygons), np.int32); o.data.attributes['bed'].data.foreach_get('value', bed)
    co = get_co(o); t = np.ones((len(co), 3))
    for j, (ids, c, nrm, area) in enumerate(faces_of(o)): t[ids] = salt_colour(shades[int(bed[j])], nrm, co[ids], rust)
    o.data.attributes.remove(o.data.attributes['bed']); set_tint(o, t); return o

def salt_a(seed=2):
    """One tall pillar, as the wind leaves chalk and salt: a flaring crusted foot, a bulky lower half under one hard
    bed that stands out, a waist eaten from the windward side, and above it a tapering top that leans downwind and
    ends broken off aslant; widest at the foot, no cap (4.5 high)."""
    lee = np.array((.94, .34)); drift = lambda z: tuple(lee * (.09 * math.sin(z * 1.2) + .26 * float(smooth(2.8, 3.9, z))))
    pillar([(0, .98, 'b'), (.22, .84, 'a'), (.40, .79, 'b'), (.56, .74, 'c'), (.63, .73, 'a'), (.82, .69, 'b'), (.98, .66, 'a'), (1.16, .63, 'b'), (1.30, .60, 'a'),
            (1.30, .70, 'a'), (1.48, .66, 'b'), (1.66, .62, 'c'), (1.73, .60, 'a'), (1.94, .53, 'b'), (2.15, .47, 'a'), (2.38, .42, 'b'), (2.60, .39, 'a'),
            (2.82, .39, 'b'), (3.02, .40, 'c'), (3.09, .40, 'a'), (3.30, .38, 'b'), (3.52, .35, 'a'), (3.74, .32, 'b'), (3.96, .29, 'a'), (4.18, .26, 'b'),
            (4.40, .23, 'a'), (4.85, .19)], seed=seed, drift=drift,
           eat=[(205, .42, 2.6, .8, 70), (30, .18, 1.2, .5, 60), (200, .22, 3.9, .5, 70)], rust=(.1, 1.6), chips=7, planes=[((0, 0, 4.55), (.5, .2, 1.))])
    fit_radius(h=4.5)

def salt_b(seed=5):
    """Three pillars of different heights standing on one crusted mound: a tall one and a leaning one, both tapering
    and broken off aslant, and a stump (3.2 high). No caps: each is widest at its foot."""
    m = stone((1.5, 1.3, .62), seed=seed, cuts=5, chips=10, up=.5, spread=.5, depth=(.66, .88), chip=(.86, .96), amp=.16, foot=.42, tris=70, mat='salt')
    paint_salt(m, 'b')
    pillar([(0, .56, 'a'), (.42, .48, 'b'), (.85, .44, 'a'), (.85, .52, 'a'), (1.30, .43, 'c'), (1.37, .42, 'a'), (1.64, .36, 'b'),
            (1.90, .31, 'a'), (2.20, .28, 'b'), (2.48, .24, 'a'), (2.76, .20, 'b'), (3.25, .16)], at=(-.12, .30, .16), seed=seed,
           drift=lambda z: (-.02 * z + .10 * float(smooth(1.8, 2.6, z)), .03 * z + .05 * float(smooth(1.8, 2.6, z))), eat=[(215, .34, 1.8, .5, 60)], chips=3,
           planes=[((0, 0, 3.0), (-.45, .3, 1.))])
    pillar([(0, .47, 'b'), (.32, .40, 'a'), (.62, .35, 'b'), (.82, .33, 'c'), (.88, .33, 'a'), (1.25, .27, 'b'), (1.50, .23, 'a'),
            (1.75, .19, 'b'), (2.2, .15)], at=(.70, -.26, .10), seed=seed + 1,
           drift=lambda z: (.08 * z + .06 * float(smooth(1.1, 1.7, z)), -.03 * z), eat=[(240, .30, 1.1, .4, 60)], chips=2, planes=[((0, 0, 2.0), (.5, -.2, 1.))])
    pillar([(0, .46, 'a'), (.30, .39, 'b'), (.55, .36, 'a'), (.55, .29, 'b'), (.85, .27, 'a'), (1.6, .25)], at=(-.66, -.50, .08), seed=seed + 2,
           lean=(-.05, -.04), planes=[((0, 0, 1.02), (.42, -.3, 1.))], chips=1)
    fit_radius(h=3.2)

def plate(poly, z, grad, rim=.07, dip=.035, tint=1.):
    """One plate of crust: the polygon `poly` (anticlockwise), standing on the ground, its top a tilted plane at height
    z over its centre with the slope grad, the rim standing a little above the inside."""
    P = np.asarray(poly, float); c = P.mean(0); k = len(P); rho = float(np.linalg.norm(P - c, axis=1).mean()); Q = c + (P - c) * (1 - rim / rho)
    top = lambda p, d: max(z + float((p - c) @ np.asarray(grad, float)) - d, .03)
    v = [(p[0], p[1], 0.) for p in P] + [(p[0], p[1], top(p, 0.)) for p in P] + [(q[0], q[1], top(q, dip)) for q in Q]
    f = [tuple(reversed(range(k)))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    f += [(k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i) for i in range(k)] + [tuple(range(2 * k, 3 * k))]
    return mesh(v, f, 'salt', 'flat', name='plate', tint=(tint, tint, tint))

def salt_c(seed=3):
    """A low cracked crust: a mound of polygonal plates with raised rims, and one short stub of a pillar, broken off
    aslant (1.7 high)."""
    rnd = random.Random(seed); Rm, Hm, gap = 1.36, .40, .085
    edge = [(Rm * (1 + rnd.uniform(-.08, .08)) * math.cos(a), Rm * (1 + rnd.uniform(-.08, .08)) * math.sin(a)) for a in (TAU * (k + rnd.uniform(-.2, .2)) / 11 for k in range(11))]
    sites = [(rnd.uniform(-.1, .1), rnd.uniform(-.1, .1))]
    sites += [((.62 + rnd.uniform(-.07, .07)) * math.cos(a), (.62 + rnd.uniform(-.07, .07)) * math.sin(a)) for a in (TAU * (k + rnd.uniform(-.22, .22)) / 5 + .4 for k in range(5))]
    sites += [((1.08 + rnd.uniform(-.06, .06)) * math.cos(a), (1.08 + rnd.uniform(-.06, .06)) * math.sin(a)) for a in (TAU * (k + rnd.uniform(-.2, .2)) / 5 + 1.0 for k in range(5))]
    dome = lambda p: Hm * (1 - (math.hypot(p[0], p[1]) / (Rm * 1.04)) ** 2)
    for cell in cells(sites, edge):
        poly = tidy_poly(inset_poly(cell, gap / 2), .09)
        if len(poly) < 3: continue
        c = np.mean(np.asarray(poly), 0); d = math.hypot(c[0], c[1]); g = -2 * Hm * d / (Rm * 1.04) ** 2
        grad = (g * c[0] / max(d, 1e-6) + rnd.uniform(-.07, .07), g * c[1] / max(d, 1e-6) + rnd.uniform(-.07, .07))
        plate(poly, dome(c) + rnd.uniform(.05, .13) * (1 - .75 * min(d / Rm, 1.)), grad, tint=rnd.uniform(.93, 1.03))      # thinner toward the edge
    stack([(0, Rm * .93), (Hm * .7, Rm * .45)], n=9, seed=seed, rough=.05, mat='salt', name='floor', tint=(.55, .58, .66))      # what shows in the cracks
    pillar([(0, .52, 'b'), (.30, .44, 'a'), (.56, .40, 'c'), (.62, .40, 'b'), (.62, .32, 'b'), (1.0, .28, 'a'), (1.34, .26, 'b'), (1.9, .25)],
           at=(-.42, .30, .2), seed=seed, lean=(-.04, .03), eat=[(215, .22, .9, .35, 60)], planes=[((0, 0, 1.36), (-.42, -.3, 1.))], chips=2)
    fit_radius(h=1.72)

MODELS = {'salt-a': model('salt-a', salt_a, setup), 'salt-b': model('salt-b', salt_b, setup), 'salt-c': model('salt-c', salt_c, setup)}
if __name__ == '__main__': run(MODELS)
