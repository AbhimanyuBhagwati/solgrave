"""Flora of the Last Lit Lands: the dusk trees, the dead and the burnt trees, bushes and reeds.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_flora.py -- tree-dusk-a      (or several names, or: all; add dry to try)

The game plants hundreds of each and shrinks them to about half size, so every model here is a silhouette first and
a paint job second: few parts, a thick trunk, colour areas that still read at 40 pixels.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

# ---------------------------------------------------------------- shared shapes
def curve(points, t):
    """Piecewise-linear value at t through [(t, value), ...]."""
    return float(np.interp(t, [p[0] for p in points], [p[1] for p in points]))

_HALF = {}
def half_ico(sub=2):
    """The upper half of a unit icosphere -> (vertices (n,3), triangles, the rim vertices in order round the equator)."""
    if sub not in _HALF:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.)
        v = np.array([w.co[:] for w in bm.verts]); keep = v[:, 2] > -1e-4; new = np.cumsum(keep) - 1
        f = [tuple(int(new[w.index]) for w in fc.verts) for fc in bm.faces if all(keep[w.index] for w in fc.verts)]
        bm.free(); v = v[keep]; rim = np.nonzero(np.abs(v[:, 2]) < 1e-4)[0]
        _HALF[sub] = (v, f, rim[np.argsort(np.arctan2(v[rim, 1], v[rim, 0]))])
    return _HALF[sub]

# ---------------------------------------------------------------- foliage that is painted here, not by the kit
def to_srgb(c): c = np.asarray(c, float); return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def to_lin(c): c = np.asarray(c, float); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

def hemi(n=24):
    """n directions over the hemisphere round +Z, cosine-weighted (as the kit's own paint uses)."""
    i = np.arange(n) + .5; r = np.sqrt(i / n); a = i * 2.399963
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1)

# profile of a mass: (s, radius, height) from its top (s = 0) down to its hem (s = 1), as shares of its radius and height
DOME = [(0, 0, 1.), (.22, .44, .97), (.45, .78, .85), (.68, .97, .58), (.86, 1., .26), (1, .95, 0)]     # a round mound: full shoulders, a flattish top
EGG = [(0, 0, 1.), (.22, .42, .90), (.45, .74, .70), (.68, .96, .42), (.86, 1., .18), (1, .88, 0)]      # one mass of a flame: full, the shoulder rounding in
TIP = [(0, 0, 1.), (.25, .30, .80), (.50, .62, .55), (.75, .92, .28), (.90, 1., .12), (1, .86, 0)]     # the pointed top of a flame

class Foliage:
    """Soft masses of foliage whose colours are worked out here and handed to the kit as fixed vertex colours.

    Why not the kit's recipe: it lights a face by how far it looks up, which does almost nothing on a tall narrow
    mass, and it keeps every vertex colour between 0.30 and 1.0, so one material can be at most 3.3 times darker in
    its shadows than in its lights. Here every vertex takes a colour from a ramp (deep -> light) by its height inside
    its own mass, by how much sky it sees, and by where its mass stands in the plant. With two materials the dark end
    of the ramp is drawn in the second, which takes the range to about ten times. The two materials meet along
    vertices whose colour both can show exactly and which share one shading normal, so no line shows there.

    ramp: [(0, '#deep'), ..., (1, '#light')], blended in sRGB. mats: [(material, '#colour')], the light one first."""
    def __init__(self, ramp, mats, rough=.8):
        self.rw = [w for w, c in ramp]; self.rc = np.array([to_srgb(lin(c)) for w, c in ramp]); self.masses = []
        self.mats = [(nm, np.array(lin(c))) for nm, c in mats]
        for nm, c in mats: palette(nm, c, rough=rough)

    def colour(self, w):
        w = np.clip(np.asarray(w, float), 0, 1); return to_lin(np.stack([np.interp(w, self.rw, self.rc[:, k]) for k in range(3)], -1))

    def mass(self, centre, r, h, prof=DOME, n=3, wave=.12, hang=.15, lump=.2, tilt=(0., 0.), lean=(0., 0.), curl=1.6, band=None, gain=1.,
             seed=0, sub=3, under=.2):
        """One mass: the upper half of an icosphere drawn over a profile and closed underneath (180 triangles at
        sub=3, 50 at sub=2). centre: the middle of its hem. r: its radius. h: its height. The hem is a gentle scallop
        of n shallow lobes of unequal width: where a lobe is, the mass reaches out by `wave` (share of r) and hangs
        down by `hang` (share of h). lump: unevenness all over. tilt: (dx, dy) lowers the hem on that side. lean:
        (dx, dy) of the top from the centre. band: the height over which the colour goes from deep (at the hem) to
        light, the whole height if not given. gain: a multiplier on the light of this mass."""
        v, f, rim = half_ico(sub); rnd = np.random.default_rng(seed + 11); N = len(v); centre = np.asarray(centre, float)
        s = np.arccos(np.clip(v[:, 2], 0, 1)) / (math.pi / 2); phi = np.arctan2(v[:, 1], v[:, 0])
        ps = [q[0] for q in prof]; rho = np.interp(s, ps, [q[1] for q in prof]); eta = np.interp(s, ps, [q[2] for q in prof])
        a = phi + .4 * np.sin(phi + rnd.uniform(0, TAU)); w = np.cos(n * a + rnd.uniform(0, TAU)); e = smooth(.3, 1., s)
        rho = rho * (1 + wave * w * e + lump * fbm3(v * 1.0 + seed * 5.1, 2, seed, gain=.3)); eta = eta - hang * (.5 + .5 * w) * e * e
        d = np.stack([np.cos(phi), np.sin(phi)], 1) * (s > 1e-6)[:, None]; xy = d * (rho * r)[:, None]; co = np.zeros((N + 1, 3))
        co[:N, :2] = centre[:2] + xy + np.asarray(lean, float) * (np.clip(eta, 0, 1) ** curl)[:, None]
        co[:N, 2] = centre[2] + eta * h - (xy @ np.asarray(tilt, float)) * e
        co[N] = (centre[0], centre[1], centre[2] + under * h)                                # the underside, tucked up
        f = [tuple(int(i) for i in t) for t in f] + [(int(rim[(k + 1) % len(rim)]), int(rim[k]), N) for k in range(len(rim))]
        q = np.clip((co[:, 2] - centre[2]) / (band or h), 0, 1); q[N] = 0
        self.masses.append(dict(v=co, f=f, q=q, gain=gain)); return co

    def build(self, occluders=(), dist=1.0, ao=.6, aopow=1., top=.15, deep=.15, light=.65, shade='auto'):
        """Paint the masses and make them kit parts. occluders: other parts that shade the foliage (the trunk).
        dist: how far a vertex looks for things that hide the sky. ao, aopow: how strongly they darken it.
        top: extra light on faces that look up. deep, light: the shares of a mass's band below which it is all deep
        and above which it is all light."""
        offs = np.cumsum([0] + [len(m['v']) for m in self.masses]); V = np.concatenate([m['v'] for m in self.masses])
        F = np.array([[i + offs[k] for i in t] for k, m in enumerate(self.masses) for t in m['f']])
        q = np.concatenate([m['q'] for m in self.masses]); gain = np.concatenate([np.full(len(m['v']), m['gain']) for m in self.masses])
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
        for c in range(3): np.add.at(N, F[:, c], fn)
        N = unit(N)
        ov = [V]; op = [tuple(int(i) for i in t) for t in F]; base = len(V)                 # everything that can hide the sky
        for o in occluders:
            Mw = np.array(o.matrix_world); co = get_co(o) @ Mw[:3, :3].T + Mw[:3, 3]
            op += [tuple(int(i) + base for i in pl.vertices) for pl in o.data.polygons]; ov.append(co); base += len(co)
        bvh = BVHTree.FromPolygons(np.concatenate(ov).tolist(), op, all_triangles=False, epsilon=0.)
        dirs = hemi(24); ref = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); t1 = unit(np.cross(ref, N)); t2 = np.cross(N, t1)
        D = dirs[None, :, 0:1] * t1[:, None, :] + dirs[None, :, 1:2] * t2[:, None, :] + dirs[None, :, 2:3] * N[:, None, :]; O = V + N * .004
        dz = D[:, :, 2]; tg = np.where(dz < -1e-6, np.maximum(O[:, None, 2], 0) / np.maximum(-dz, 1e-6), np.inf)
        hit = np.clip(1 - tg / dist, 0, 1) * .85; Ol = O.tolist(); Dl = D.tolist()        # the ground hides it too
        for i in range(len(V)):
            for k in range(24):
                r = bvh.ray_cast(Ol[i], Dl[i][k], dist)
                if r[0] is not None and 1 - r[3] / dist > hit[i, k]: hit[i, k] = 1 - r[3] / dist
        occ = hit.mean(1)
        w = np.clip(smooth(deep, light, q) * (1 - ao * occ ** aopow) * (1 + top * N[:, 2]) * gain, 0, 1); T = self.colour(w)
        seamv = np.zeros(len(V), bool); groups = [np.arange(len(F))]
        if len(self.mats) == 2:
            lo, hi = self.mats[0][1] * .30, self.mats[1][1]                                # what both materials can show lies between these
            cs = self.colour(np.linspace(0, 1, 201))
            if not np.all((cs >= lo) & (cs <= hi), 1).any(): raise ValueError('the two foliage materials share no colour of the ramp')
            dark = ~np.all(T >= lo - 1e-9, 1)[F].all(1)                                  # a face is light only if the light material can show all of it
            used = np.zeros((2, len(V)), bool); used[0][F[~dark]] = True; used[1][F[dark]] = True
            seamv = used[0] & used[1]; T[seamv] = np.clip(T[seamv], lo, hi); groups = [np.nonzero(~dark)[0], np.nonzero(dark)[0]]
        parts = []
        for (nm, M), g in zip(self.mats, groups):
            if not len(g): continue
            ids = np.unique(F[g]); new = np.zeros(len(V), int); new[ids] = np.arange(len(ids))
            kw = dict(cn=np.where(seamv[ids][:, None], N[ids], 0.)) if seamv.any() else {}
            parts.append(mesh(V[ids], new[F[g]], nm, shade, None, 'foliage', fixed=1., tint=T[ids] / M, **kw))
        return parts

# ---------------------------------------------------------------- the dusk trees
HEMS = [(0, .95), (.16, 1.), (.33, .90), (.5, .72), (.66, .52), (1, 0.)]       # hem radius up a flame: (height share, share of R)
DUSK_RAMP = [(0, '#213f44'), (.5, '#487064'), (1, '#7fa26a')]                   # deep blue-green -> lit yellow-green
DUSK_MATS = [('leaf', '#7fa26f'), ('moss', '#4f767c')]
TRUNK = [(0, 0, 0, .40), (0, 0, .45, .29), (0, 0, 1.6, .25), (0, 0, 3.2, .17), (0, 0, 4.6, 0.)]

def flame(F, axis, z0, z1, R, n, seed, tall=1.8, top=.68, lay=.24, gain=(.80, 1.05), curl=(0., 0.), hang=.11, wave=.12, sub=3):
    """One flame of foliage: n masses up the stem, each hanging over the one below, the last one pointed.
    axis(z) -> (x, y) of the stem. z0: the lowest hem. z1: the tip. R: the widest hem radius. top: the share of the
    height where the pointed mass begins. tall: how far a mass reaches up, in hem spacings. lay: how far a mass
    stands off the stem (share of its radius). gain: light of the lowest and of the highest mass. curl: (dx, dy) of the tip."""
    r = random.Random(seed); phi = r.uniform(0, 360); span = z1 - z0; d = top * span / (n - 1)
    for k in range(n):
        last = k == n - 1; u = top * k / (n - 1); z = z0 + u * span; rr = R * curve(HEMS, u) * r.uniform(.96, 1.04)
        phi += 137.5 + r.uniform(-20, 20); a = math.radians(phi); out = np.array([math.cos(a), math.sin(a)])
        h = z1 - z if last else tall * d * r.uniform(.95, 1.08); c = np.array([*(axis(z) + out * (0 if last else lay * rr)), z])
        ap = axis(z + h) + (np.asarray(curl, float) if last else 0.)
        F.mass(c, rr, h, TIP if last else EGG, n=r.choice((3, 3, 4)), wave=wave, hang=hang * (.5 if last else 1.), lump=.18, tilt=tuple(out * .08),
               lean=tuple(ap - c[:2]), band=h * .6 if last else d, gain=lerp(gain[0], gain[1], (z + .5 * d - z0) / span), seed=seed + 7 * k, sub=sub)

def dusk(name, seed, H, flames):
    """A dusk tree: dark flames of soft hanging masses on a dark trunk. flames: each dict(z0, z1, R, n, ...) as
    flame() takes them, plus at=(x, y) where it stands, off=(x, y) and fork=z for one that leaves the upright at
    height `fork` and ends `off` away, and stem=[(x, y, z, radius)] for its trunk."""
    rnd = begin(name); palette('bark', '#3b302d'); F = Foliage(DUSK_RAMP, DUSK_MATS); stems = []
    for k, m in enumerate(flames):
        m = dict(m); at = np.array(m.pop('at', (0., 0.))); off = np.array(m.pop('off', (0., 0.))); fork = m.pop('fork', 0.); stem = m.pop('stem', None); z1 = m['z1']
        flame(F, lambda z: at + off * float(np.clip((z - fork) / (z1 - fork), 0, 1)) ** 1.2, seed=seed + 31 * k, **m)
        if stem: stems.append(tube([q[:3] for q in stem], [q[3] for q in stem], 'bark', seg=7, rough=.06, seed=seed + k))
    F.build(occluders=stems)
    fit(h=H)
    return finish()

# ---------------------------------------------------------------- bare wood: the dead and the burnt trees
def spline(points, n):
    """n + 1 points along a smooth curve through the given points (Catmull-Rom)."""
    P = [Vector(q) for q in points]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; m = len(P) - 3; out = []
    for i in range(n + 1):
        x = i / n * m; k = min(int(x), m - 1); t = x - k; p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
    return out

def limb(points, rad, n, **kw):
    """A limb through hand-placed points, in n steps. rad: [(share of the length, radius), ...] -> dict(pts, rad, ...kw)."""
    return dict(pts=spline(points, n), rad=[curve(rad, i / n) for i in range(n + 1)], **kw)

def grow(rnd, p, d, length, n, r0, r1, bend=.12, pull=(0, 0, 0), power=.85, **kw):
    """A limb that finds its own way: n steps from p in direction d, wandering by `bend` and drifting by `pull`."""
    pts, rad = [Vector(p)], [r0]; d = Vector(d).normalized()
    for i in range(1, n + 1):
        d = (d + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * bend + Vector(pull)).normalized()
        pts.append(pts[-1] + d * (length / n)); rad.append(r0 + (r1 - r0) * (i / n) ** power)
    return dict(pts=pts, rad=rad, **kw)

def at(L, t):
    """Point, direction and radius at share t along a limb."""
    x = t * (len(L['pts']) - 1); i = min(int(x), len(L['pts']) - 2); f = x - i
    return L['pts'][i].lerp(L['pts'][i + 1], f), (L['pts'][i + 1] - L['pts'][i]).normalized(), lerp(L['rad'][i], L['rad'][i + 1], f)

def branch(rnd, par, t, az, angle, length, n, ratio=.6, taper=.3, **kw):
    """A limb leaving `par` at share t of its length, `angle` degrees away from it toward the compass direction az
    (degrees from +X, seen from above). ratio: its radius over the parent's there; taper: end radius over start."""
    p, d, r = at(par, t); h = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0)); h = h - d * h.dot(d)
    h = h.normalized() if h.length > 1e-3 else d.orthogonal().normalized(); a = math.radians(angle)
    return grow(rnd, p, d * math.cos(a) + h * math.sin(a), length, n, r * ratio, r * ratio * taper, **kw)

def wood(limbs, mat='bark', seed=0, shade='auto', name='wood', contrast=.2, **style):
    """Tubes for limbs, in one part, with what old wood needs. Each limb is dict(pts, rad) plus, all optional:
      seg     sides (default 6)
      ridge   how uneven the cross-section is (0 round .. .3 deeply furrowed); the ridges are mesh edges
      twist   degrees the cross-section turns from one end to the other, so the ridges wind round the limb
      flare   widens the foot (the first rings), most where the ridges are: roots
      collar  widens the first ring only: where a branch leaves its parent
      foot    True: the first ring lies flat on the ground
      end     'point' (the default when the last radius is 0), 'flat', or 'broken': a jagged stump, hollow in the middle
      tint    a multiplier for the whole limb
    The paint gets a lighter tint on the ridges and a darker one in the furrows (contrast: by how much) and in the
    hollow of a break. Afterwards every limb carries 'rings' (its vertices, ring by ring) and 'prof' (-1 furrow .. 1
    ridge for each side), for things that sit on its surface."""
    rnd = random.Random(seed); V, F, TINT = [], [], []
    for L in limbs:
        pts = [Vector(q) for q in L['pts']]; n = len(pts); rad = list(L['rad']); seg = L.get('seg', 6); ridge = L.get('ridge', 0.)
        twist = math.radians(L.get('twist', 0.)); flare = L.get('flare', 0.); collar = L.get('collar', 0.); end = L.get('end', 'point' if rad[-1] <= 1e-6 else 'flat')
        lt = np.asarray(L.get('tint', (1, 1, 1)), float) * np.ones(3)
        ph = rnd.uniform(0, TAU); K = max(2, seg // 3)
        prof = [math.sin(K * TAU * k / seg + ph) * .75 + rnd.uniform(-.25, .25) for k in range(seg)]        # -1 furrow .. 1 ridge
        rings = []; ref = None
        for i, q in enumerate(pts):
            d = Vector((0, 0, 1)) if (i == 0 and L.get('foot')) else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            if ref is None: ref = d.orthogonal().normalized()
            ref = (ref - d * ref.dot(d)).normalized(); b = d.cross(ref)
            if rad[i] <= 1e-6: rings.append([len(V)]); V.append(tuple(q)); TINT.append(lt * 1.05); continue
            ids = []; tw = twist * (i / (n - 1)) ** 1.6; fl = flare * max(0., 1 - i / max(1., .3 * (n - 1))) ** 2 if flare else 0.
            for k in range(seg):
                a = TAU * k / seg + tw; r = rad[i] * (1 + ridge * prof[k]) * (1 + fl * (.5 + 1.0 * max(prof[k], 0.))) * (1 + collar * (i == 0))
                w = q + (ref * math.cos(a) + b * math.sin(a)) * r
                if end == 'broken' and i == n - 1: w = w + d * rad[i] * (rnd.uniform(-.5, .5) + (1.6 if k == 0 else 0))    # splinters
                ids.append(len(V)); V.append(tuple(w)); TINT.append(lt * (1 + contrast * prof[k] * min(1., ridge / .15)))
            rings.append(ids)
        for A, B in zip(rings, rings[1:]):
            for k in range(seg):
                k2 = (k + 1) % seg
                if len(B) == 1: F.append((A[k], A[k2], B[0])); continue
                d1 = (Vector(V[A[k]]) - Vector(V[B[k2]])).length; d2 = (Vector(V[A[k2]]) - Vector(V[B[k]])).length
                F += [(A[k], A[k2], B[k2]), (A[k], B[k2], B[k])] if d1 <= d2 else [(A[k], A[k2], B[k]), (A[k2], B[k2], B[k])]
        F.append(tuple(reversed(rings[0]))); L['rings'] = [[Vector(V[q]) for q in ids] for ids in rings]; L['prof'] = prof
        if end == 'flat': F.append(tuple(rings[-1]))
        elif end == 'broken':
            d = (pts[-1] - pts[-2]).normalized(); c = len(V); V.append(tuple(pts[-1] - d * rad[-1] * .45)); TINT.append(lt * .55)
            F += [(rings[-1][k], rings[-1][(k + 1) % seg], c) for k in range(seg)]
    return mesh(V, F, mat, shade, None, name, tint=np.array(TINT), **style)

def patch(L, t0, t1, n=4, mat='moss', thick=.03, clear=1.12, spread=70., seed=0, **style):
    """A low patch of moss lying on the upper side of a limb, from share t0 to t1 of its length: fullest in the middle,
    running out to nothing at both ends, its edges tucked into the wood. A closed shell; where the limb's ridges
    stand higher than the moss they come through it."""
    rnd = random.Random(seed); V, F = [], []; up = Vector((0, 0, 1))
    for j in range(n + 1):
        f = math.sin(math.pi * j / n) ** .6; c, d, r = at(L, lerp(t0, t1, j / n)); u = (up - d * up.dot(d)).normalized(); sd = u.cross(d)
        wide = math.radians(spread) * (.45 + .55 * f) * (1 + rnd.uniform(-.1, .1)); ro = r * lerp(.9, clear, f) + thick * f * rnd.uniform(.8, 1.3)
        for a, q in ((-wide * 1.1, r * .8), (-wide, ro), (-wide / 2, ro * 1.02), (0, ro * 1.03), (wide / 2, ro * 1.02), (wide, ro), (wide * 1.1, r * .8)):
            V.append(tuple(c + (u * math.cos(a) + sd * math.sin(a)) * q))
    for j in range(n):
        for m in range(6):
            a = j * 7 + m; F.append((a, a + 7, a + 8, a + 1))
    return mesh(V, F, mat, 'smooth', None, 'moss', **style)

def bleached():
    """The paint of sun-bleached wood: pale warm tops, cool grey undersides."""
    palette('bark', '#96989a')
    recipe('bark', top=.34, edge=.32, crease=.2, shadow=(.78, .82, 1.), light=(1., .98, .93), ground=.22)

def fingers(r, limbs, spots, ratio=.5, n=3, seg=4, pull=.28, bend=.16):
    """Thin branches reaching up: spots is [(parent limb, share along it, compass direction, angle away, length), ...]."""
    for par, t, az, ang, ln in spots:
        limbs.append(branch(r, par, t, az + r.uniform(-12, 12), ang, ln, n, ratio=ratio, taper=0., bend=bend, pull=(0, 0, pull), seg=seg))

def dead_a():
    """Upright, the crown split in two: one bough runs on into fingers, the other is snapped off."""
    rnd = begin('tree-dead-a'); r = random.Random(4); bleached()
    main = limb([(0, 0, 0), (0, 0, .7), (.12, .04, 1.6), (-.06, .10, 2.5), (-.10, .08, 3.0), (-.52, .0, 3.7), (-.80, -.10, 4.5), (-.70, -.06, 5.2), (-.52, .02, 5.7)],
                [(0, .36), (.2, .29), (.5, .25), (.62, .19), (.88, .10), (1, .06)], 12, seg=9, ridge=.22, twist=300, flare=.55, foot=True)
    bough = limb([(-.08, .09, 2.70), (.32, .16, 3.45), (.80, .22, 4.1), (.98, .12, 4.9)], [(0, .22), (.5, .17), (1, .13)], 5, seg=6, ridge=.16, twist=110, end='broken', collar=.12)
    low = limb([(.05, .06, 1.85), (.36, -.34, 2.4), (.52, -.62, 3.0), (.50, -.70, 3.5)], [(0, .16), (.6, .11), (1, .075)], 4, seg=5, ridge=.12, twist=60, end='broken', collar=.15)
    limbs = [main, bough, low]
    fingers(r, limbs, [(main, .62, 200, 50, 1.2), (main, .76, 80, 46, 1.1), (main, .90, 300, 38, .9), (main, 1., 150, 14, 1.0), (main, .97, 30, 40, .8),
                       (bough, .45, -50, 52, 1.2), (bough, .80, 70, 42, 1.1), (bough, .92, -20, 30, 1.0), (low, .7, -60, 45, .7)], ratio=.62)
    wood(limbs, seed=4)
    fit(h=6.2)
    return finish()

def dead_b():
    """Leaning and more gnarled: a great limb broken off on the side away from the lean."""
    rnd = begin('tree-dead-b'); r = random.Random(9); bleached()
    main = limb([(0, 0, 0), (0, 0, .6), (.24, .03, 1.4), (.66, -.02, 2.15), (.84, -.12, 2.95), (.72, -.06, 3.65), (.90, .10, 4.3), (1.20, .22, 4.75)],
                [(0, .40), (.2, .33), (.5, .26), (.78, .17), (1, .08)], 12, seg=9, ridge=.28, twist=400, flare=.6, foot=True)
    arm = limb([(.42, .0, 1.80), (-.02, .10, 2.45), (-.52, .18, 2.85), (-.95, .20, 3.0)], [(0, .25), (.5, .22), (1, .19)], 5, seg=7, ridge=.2, twist=120, end='broken')
    side = limb([(.80, -.10, 3.0), (1.25, -.42, 3.45), (1.50, -.62, 4.1)], [(0, .14), (1, .07)], 3, seg=5, ridge=.1, twist=50)
    limbs = [main, arm, side]
    fingers(r, limbs, [(main, .80, 120, 50, 1.0), (main, .93, 300, 42, .9), (main, 1., 20, 16, .8), (main, .98, 200, 44, .7),
                       (side, 1., -30, 15, .8), (side, .9, 60, 50, .7), (arm, .55, 170, 60, .8)], ratio=.62)
    wood(limbs, seed=9)
    ico(.24, 'bark', sub=2, scale=(1.1, .95, .72), jitter=.2, seed=3, shade='auto', M=T(-.10, -.10, 1.15))    # a burl
    palette('moss', '#74896a'); recipe('moss', base=.88, ao=.6, top=.3, mottle=.12)
    for L, t0, t1, cl, sp, sd in ((main, .30, .47, 1.24, 62, 2), (arm, .24, .50, 1.14, 75, 8), (arm, .62, .86, 1.14, 60, 5)):  # low patches of moss on the upper sides
        patch(L, t0, t1, 4, clear=cl, spread=sp, seed=sd)
    fit(h=5.4)
    return finish()

# ---------------------------------------------------------------- the burnt trees
def coal(L, size=.75, mat='glow'):
    """An ember in the broken end of a limb: a faceted bead sitting in the hollow, a little proud of the rim."""
    c, d, r = L['pts'][-1], (L['pts'][-1] - L['pts'][-2]).normalized(), L['rad'][-1]
    return lathe([(0, -.40 * r), (size * r, .12 * r), (.5 * size * r, .62 * r), (0, .85 * r)], mat, 5, shade='flat', M=aim(c, d), name='coal')

def sliver(L, r=.05, length=.26, mat='glow'):
    """An ember at the point of a thin branch: a small spindle carrying the branch on."""
    c, d = L['pts'][-1], (L['pts'][-1] - L['pts'][-2]).normalized()
    return lathe([(0, -.3 * length), (r, .05 * length), (0, .7 * length)], mat, 4, shade='flat', M=aim(c, d), name='sliver')

def crack(L, k, i0, i1, width=.07, lift=.012, zig=.3, seed=0, mat='glow'):
    """A glowing seam in the furrow of a limb made by wood(): it follows side k of the cross-section from ring i0 to
    ring i1, pointed at both ends, widest in the middle, never straight. A closed sliver: its back is inside the wood."""
    rnd = random.Random(seed); pts = [Vector(q) for q in L['pts']]; line = []
    for i in range(i0, i1 + 1):
        line.append((L['rings'][i][k], pts[i], (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()))
        if i < i1: line.append(((L['rings'][i][k] + L['rings'][i + 1][k]) / 2, (pts[i] + pts[i + 1]) / 2, (pts[i + 1] - pts[i]).normalized()))
    bm = bmesh.new(); secs = []; m = len(line)
    for j, (c, ax, d) in enumerate(line):
        n = (c - ax); n = (n - d * n.dot(d)).normalized(); t = d.cross(n); w = width * math.sin(math.pi * j / (m - 1)) ** .7
        c = c + t * (zig * width * (1 if j % 2 else -1) * rnd.uniform(.5, 1.)) * (0 < j < m - 1)
        if j in (0, m - 1): secs.append([bm.verts.new(c + n * lift)])
        else: secs.append([bm.verts.new(c + t * w / 2 + n * lift), bm.verts.new(c - t * w / 2 + n * lift), bm.verts.new(c - n * (w * .8 + .02))])
    for A, B in zip(secs, secs[1:]):
        for q in range(3):
            q2 = (q + 1) % 3
            if len(A) == 1: bm.faces.new((A[0], B[q], B[q2]))
            elif len(B) == 1: bm.faces.new((A[q], A[q2], B[0]))
            else: bm.faces.new((A[q], A[q2], B[q2], B[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return from_bm(bm, mat, 'flat', None, 'crack')

def furrows(L):
    """The sides of a limb's cross-section that are the bottoms of its furrows."""
    pr = L['prof']; n = len(pr)
    return [k for k in range(n) if pr[k] <= pr[k - 1] and pr[k] < pr[(k + 1) % n] and pr[k] < 0]

def charred():
    """The paint of burnt wood: black in the furrows and underneath, grey ash on the ridges, the edges and the tops."""
    palette('bark', '#585b60', rough=.95)
    recipe('bark', base=.74, top=.55, edge=.75, crease=.3, mottle=.16, mscale=3., shadow=(.92, .90, 1.), light=(1., .98, .95), ground=.25)

CHAR = (.46, .45, .45)        # the tint of charcoal under the ash

def burnt(r, limbs, twigs, cracks, seed, h):
    """Mesh a burnt tree: the limbs end in coals (a limb's own 'coal' sets the radius), the twigs in slivers.
    twigs: [(parent, share, compass direction, angle away, length)]. cracks: [(limb, which furrow, first ring, last
    ring, width)]. No leaves: clumps of ember-coloured leaves at the tips were tried and hid both the embers and the
    bare outline (they read as orange caps), so the burnt trees stay bare."""
    tw = [branch(r, par, t, az, ang, ln, 2, ratio=.55, taper=.42, bend=.12, pull=(0, 0, .25), seg=4, tint=CHAR) for par, t, az, ang, ln in twigs]
    wood(limbs + tw, seed=seed, contrast=.75)
    for L in limbs: coal(L, size=min(.75, L.get('coal', .105) / L['rad'][-1]))
    for L in tw: sliver(L, r=max(.045, L['rad'][-1] * 1.25))
    for j, (L, q, i0, i1, w) in enumerate(cracks):
        fk = furrows(L); crack(L, fk[q % len(fk)], i0, i1, width=w, seed=seed + j)
    fit(h=h)
    return finish()

def ember_a():
    """Upright: a thick twisted trunk, burnt back to stubs that still glow at the ends."""
    rnd = begin('tree-ember-a'); r = random.Random(3); charred()
    main = limb([(0, 0, 0), (0, 0, .6), (-.08, .05, 1.5), (.07, -.04, 2.5), (.0, .06, 3.4), (.16, .10, 4.3), (.10, .16, 5.25)],
                [(0, .42), (.2, .34), (.55, .27), (.8, .19), (1, .10)], 12, seg=9, ridge=.24, twist=240, flare=.5, foot=True, end='broken', tint=CHAR)
    l1 = limb([(-.03, .02, 1.75), (.48, -.16, 2.25), (.92, -.30, 2.9)], [(0, .21), (1, .145)], 3, seg=6, ridge=.16, twist=60, end='broken', tint=CHAR)
    l2 = limb([(.04, -.02, 2.6), (-.50, .22, 3.05), (-.98, .40, 3.45), (-1.12, .46, 4.15)], [(0, .19), (.6, .14), (1, .10)], 4, seg=6, ridge=.16, twist=80, end='broken', tint=CHAR)
    l3 = limb([(.02, .04, 3.45), (.14, -.46, 3.9), (.20, -.74, 4.45)], [(0, .14), (1, .085)], 3, seg=5, ridge=.12, end='broken', tint=CHAR)
    l4 = limb([(.14, .10, 4.2), (.50, .40, 4.55), (.66, .56, 5.0)], [(0, .11), (1, .07)], 2, seg=5, ridge=.1, end='broken', tint=CHAR)
    return burnt(r, [main, l1, l2, l3, l4], [(l1, .62, 40, 55, .7), (l2, .55, 200, 50, .8), (main, .86, 250, 50, .7)],
                 [(main, 0, 1, 4, .07), (main, 1, 2, 5, .06), (main, 2, 0, 2, .055)], 3, 5.6)

def ember_b():
    """Squat and forked low: one trunk snapped short with a great coal in it, the other burnt to a crooked spar."""
    rnd = begin('tree-ember-b'); r = random.Random(7); charred()
    main = limb([(0, 0, 0), (0, 0, .5), (.05, .0, 1.1), (-.18, .06, 1.9), (-.52, .10, 2.8), (-.58, .02, 3.6), (-.38, -.06, 4.35), (-.30, -.02, 4.8)],
                [(0, .47), (.18, .40), (.3, .33), (.6, .22), (.85, .15), (1, .10)], 12, seg=9, ridge=.26, twist=260, flare=.5, foot=True, end='broken', tint=CHAR)
    snap = limb([(.03, 0, 1.15), (.40, -.08, 1.9), (.80, -.12, 2.6), (.94, -.06, 3.2)], [(0, .31), (.5, .26), (1, .22)], 5, seg=7, ridge=.2, twist=120, end='broken', coal=.14, tint=CHAR)
    s1 = limb([(-.50, .10, 2.75), (-.86, .42, 3.05), (-1.08, .60, 3.55)], [(0, .15), (1, .095)], 3, seg=5, ridge=.12, end='broken', tint=CHAR)
    s2 = limb([(-.56, .02, 3.55), (-.20, -.34, 3.9), (-.02, -.56, 4.35)], [(0, .12), (1, .075)], 2, seg=5, ridge=.1, end='broken', tint=CHAR)
    s3 = limb([(.62, -.10, 2.3), (.82, .34, 2.6), (.92, .62, 3.0)], [(0, .13), (1, .085)], 2, seg=5, ridge=.1, end='broken', tint=CHAR)
    return burnt(r, [main, snap, s1, s2, s3], [(s1, .6, 160, 55, .55), (main, .9, 60, 50, .6), (snap, .7, -60, 60, .7)],
                 [(main, 0, 0, 3, .075), (main, 1, 1, 4, .06), (snap, 0, 1, 3, .055)], 7, 5.1)

# ---------------------------------------------------------------- bushes
BUSH_RAMP = [(0, '#3e5142'), (.55, '#5f7a4e'), (1, '#8fa762')]            # deep cool sage -> sunny sage

def bush(name, seed, h, lobes, twigs, flowers=None):
    """A low mound of overlapping lobes with a bare twig or two standing out of it.
    lobes: [(x, y, z, radius, height, sub, gain)]; z = 0 stands on the ground (flat and closed underneath), higher
    ones ride on the others. twigs: [(points, radius at the foot)]. flowers: dict(at=(x, y, z), n, reach): n blossoms
    (low five-pointed stars lying on the green) within `reach` of that point, where the lobes are in the open."""
    rnd = begin(name); r = random.Random(seed); palette('bark', '#5a4b40'); palette('blossom', '#f3e7d8')
    G = Foliage(BUSH_RAMP, [('leaf', '#8fa778')])
    for k, (x, y, z, rr, hh, sub, g) in enumerate(lobes):
        up = z > .01; G.mass((x, y, z), rr, hh, DOME, n=r.choice((2, 3)), wave=.13, hang=.12 if up else 0., lump=.3, gain=g, seed=seed + 7 * k, sub=sub, under=.2 if up else 0.)
    tw = wood([limb(pts, [(0, q), (1, 0.)], len(pts), seg=4) for pts, q in twigs], seed=seed, contrast=0.)
    G.build(occluders=[tw], dist=.7, ao=.8, top=.25, deep=.12, light=1.)
    if flowers:
        inside = lambda q, items: any(((q[0] - x) / rr) ** 2 + ((q[1] - y) / rr) ** 2 + ((q[2] - z) / hh) ** 2 < 1.02 for x, y, z, rr, hh, sub, g in items)
        spots = []                                                              # places on the green, looking up and in the open
        for k, (x, y, z, rr, hh, sub, g) in enumerate(lobes):
            v = G.masses[k]['v']; f = np.array(G.masses[k]['f']); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); vn = np.zeros_like(v)
            for c in range(3): np.add.at(vn, f[:, c], fn)
            for q, n in zip(v[:-1], unit(vn)[:-1]):
                if n[2] > .4 and q[2] > .3 * hh and math.dist(q, flowers['at']) < flowers['reach'] and not inside(q, lobes[:k] + lobes[k + 1:]): spots.append((q, n))
        r.shuffle(spots); done = []
        for q, n in spots:
            if len(done) == flowers['n'] or any(math.dist(q, o) < .24 for o in done): continue
            done.append(q); sz = r.uniform(.10, .13)
            lathe([(sz, 0.), (0., sz * .3)], 'blossom', 10, shade='flat', flute=(5, .55), phase=r.random(), cap=(False, False), M=aim(Vector(q) - Vector(n) * .012, Vector(n)), name='blossom', ao=.5)
    fit(h=h)
    return finish()

# ---------------------------------------------------------------- reeds
SEAM = .42                                                                          # the share of a blade's length where its two materials meet
REED_RAMP = [(0, '#46562f'), (SEAM, '#79804c'), (.72, '#aca766'), (1, '#cbbd82')]   # green foot -> pale straw tip, along a blade
REED_MATS = [('reed', '#cbbd82'), ('leaf', '#7e9759')]                              # a blade above the seam, and below it

def reeds(name, seed, h, blades, stalks, wind=None):
    """A clump of reeds. Every blade is a creased strip (two-sided), wide at the foot, pointed at the tip, green at
    the foot and straw at the tip. One material cannot show both ends of that (the kit keeps a vertex colour between
    0.30 and 1.0), so a blade is `leaf` below the seam and `reed` above it; the seam ring has a colour both show exactly.
    blades: how many. stalks: [(compass direction, length, head length)] for stems that carry a dark seed head.
    wind: None, or the compass direction all of it is bent toward."""
    rnd = begin(name); r = random.Random(seed); palette('bark', '#49352a')
    for nm, c in REED_MATS: palette(nm, c, rough=.8)
    rw = [w for w, c in REED_RAMP]; rc = np.array([to_srgb(lin(c)) for w, c in REED_RAMP])
    ramp = lambda t: to_lin(np.array([np.interp(t, rw, rc[:, k]) for k in range(3)]))
    M = {nm: np.array(lin(c)) for nm, c in REED_MATS}; cs = ramp(SEAM)
    assert np.all(cs >= M['reed'] * .30) and np.all(cs <= M['leaf']), 'the seam colour must be one both materials can show'
    part = {nm: dict(v=[], f=[], c=[]) for nm in M}; Z = np.array([0, 0, 1.]); tops = []

    def strip(base, az, tilt, bend, length, w0, twist=0., green=0., ts=(0, .2, SEAM, .70, 1.), toward=None, depth=.32, taper=1.):
        """One blade or stem: it leaves the ground `tilt` degrees off upright toward az and has turned `bend` degrees
        further (toward `toward`, else az) by its end. -> its end point and direction."""
        o = np.array([math.cos(math.radians(az)), math.sin(math.radians(az)), 0.]); ob = o if toward is None else np.array([math.cos(math.radians(toward)), math.sin(math.radians(toward)), 0.])
        d0 = Z * math.cos(math.radians(tilt)) + o * math.sin(math.radians(tilt))
        def direction(t): b = math.radians(bend) * t ** 1.4; return unit(d0 * math.cos(b) + ob * math.sin(b))
        pts, n = [np.array(base, float)], 40
        for i in range(n): pts.append(pts[-1] + direction((i + .5) / n) * length / n)
        rings = []
        for t in ts:
            q = pts[round(t * n)]; T = direction(t); S = unit(np.cross(Z, ob)); S = S * math.cos(math.radians(twist)) + np.cross(T, S) * math.sin(math.radians(twist))
            S = unit(S - T * (S @ T)); N = np.cross(S, T); w = w0 * (1 - taper * t ** 1.7); col = ramp(t if t <= SEAM else SEAM + (t - SEAM) * (1 - .4 * green))
            rings.append(([q] if w < 1e-4 else [q - S * w / 2, q + N * depth * w / 2, q + S * w / 2], col, t))
        for (A, ca, ta), (B, cb, tb) in zip(rings, rings[1:]):
            P = part['leaf' if tb <= SEAM + 1e-6 else 'reed']; i = len(P['v']); P['v'] += A + B; P['c'] += [ca] * len(A) + [cb] * len(B)
            if len(B) == 1: P['f'] += [(i, i + 1, i + 3), (i + 1, i + 2, i + 3)]
            else: P['f'] += [(i, i + 1, i + 4, i + 3), (i + 1, i + 2, i + 5, i + 4)]
        return pts[-1], direction(1.)

    for k in range(blades):
        az = 360. * k / blades + r.uniform(-14, 14); rad = r.uniform(.02, .13)
        base = (rad * math.cos(math.radians(az)), rad * math.sin(math.radians(az)), 0.)
        if wind is None: strip(base, az, r.uniform(3, 10), r.uniform(8, 25), r.uniform(1.75, 2.4), r.uniform(.10, .135), r.uniform(-35, 35), r.random())
        else: strip(base, az, r.uniform(5, 16), r.uniform(32, 60), r.uniform(1.35, 1.9), r.uniform(.10, .135), r.uniform(-30, 30), r.random(), ts=(0, .2, SEAM, .62, .82, 1.), toward=wind + r.uniform(-32, 32))
    for az, length, head in stalks:
        base = (.05 * math.cos(math.radians(az)), .05 * math.sin(math.radians(az)), 0.)
        q, d = strip(base, az, r.uniform(3, 7), r.uniform(3, 8) if wind is None else 16, length, .05, r.uniform(-40, 40), .3, ts=(0, SEAM, 1.), toward=wind, taper=.35)
        lathe([(0, -.04), (.05, .08 * head), (.045, .62 * head), (0, 1.25 * head)], 'bark', 5, shade='auto', phase=r.random(), M=aim(Vector(q), Vector(d)), name='head')
    for nm, P in part.items():
        mesh(P['v'], P['f'], nm, 'auto', None, 'blades', fixed=1., tint=np.array(P['c']) / M[nm])
    fit(h=h)
    return finish()

MODELS = {
    # a: one tall slender flame
    'tree-dusk-a': lambda: dusk('tree-dusk-a', 5, 8.4, [dict(z0=1.05, z1=8.4, R=1.05, n=5, curl=(.12, .05), stem=TRUNK)]),
    # b: shorter and fuller, its top forked: the leader leans one way, a second top leaves the shoulder the other way
    'tree-dusk-b': lambda: dusk('tree-dusk-b', 8, 6.9, [
        dict(z0=.95, z1=6.9, R=1.32, n=5, lay=.15, off=(-.50, .10), fork=3.2, curl=(-.10, .0), stem=TRUNK),
        dict(z0=3.3, z1=6.2, R=.90, n=2, top=.42, lay=.15, off=(.95, -.2), fork=2.2, gain=(.9, 1.0), curl=(.12, 0.))]),
    # c: tall, with a small twin standing at its foot
    'tree-dusk-c': lambda: dusk('tree-dusk-c', 12, 8.6, [
        dict(z0=1.1, z1=8.6, R=1.0, n=5, curl=(-.1, .08), stem=TRUNK),
        dict(at=(1.2, -.35), z0=.75, z1=4.8, R=.66, n=3, top=.5, gain=(.78, .95), curl=(.08, -.05),
             stem=[(.34, -.10, 0, .22), (.80, -.24, .5, .17), (1.2, -.35, 1.3, .12), (1.2, -.35, 2.4, 0.)])]),
    'tree-dead-a': dead_a, 'tree-dead-b': dead_b,
    'tree-ember-a': ember_a, 'tree-ember-b': ember_b,
    # a: round and full
    'bush-a': lambda: bush('bush-a', 3, 1.45, [
        (-.12, .05, 0, .64, 1.26, 3, 1.), (.40, -.10, 0, .54, .96, 2, .86), (-.56, .34, 0, .42, .64, 2, 1.06), (-.20, -.52, 0, .44, .60, 2, .8),
        (.46, .42, 0, .40, .54, 2, 1.), (.66, -.44, 0, .34, .46, 2, .92)],
        [([(-.18, .10, .9), (-.30, .16, 1.26), (-.36, .26, 1.56)], .04), ([(-.30, .16, 1.26), (-.16, .22, 1.48)], .025),
         ([(.50, .30, .4), (.74, .50, .70), (.86, .58, .98)], .035)]),
    # b: lower and wider, in flower
    'bush-b': lambda: bush('bush-b', 11, 1.1, [
        (0, .05, 0, .80, .86, 3, 1.), (.66, -.14, 0, .56, .60, 2, 1.04), (-.64, .22, 0, .54, .56, 2, .86), (.10, -.62, 0, .50, .50, 2, .8)],
        [([(.30, .34, .5), (.52, .56, .88), (.58, .72, 1.12)], .04), ([(.52, .56, .88), (.72, .58, 1.04)], .025)],
        flowers=dict(at=(-.35, -.45, .6), n=10, reach=1.0)),
    # a: tall and tight, three seed heads
    'reed-a': lambda: reeds('reed-a', 4, 2.5, 12, [(40, 2.0, .40), (165, 1.76, .36), (285, 1.52, .33)]),
    # b: shorter and wider, bent over by the wind
    'reed-b': lambda: reeds('reed-b', 9, 2.05, 13, [(150, 1.66, .36)], wind=15.),
}
if __name__ == '__main__': run(MODELS)
