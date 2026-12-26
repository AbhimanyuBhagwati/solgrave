"""Extra generators for the four eidolons (cinder-hound, umbral-stag, pyre-wyrm, eclipse-moth), on top of figkit.

    from figx_eidolons import *        (this also gives everything in figkit)

What is here
  splines     spline (Catmull-Rom through rows of numbers)
  bodies      Sweep (a tapering swept body with an egg / flat-bellied section; gives surface points and normals)
              blob (ellipsoid muscle mass)  fuse (several closed shapes -> one smooth sculpted body, by voxel remesh)
  surfaces    Surf (ray casts onto finished objects: put plates, scales and tufts on a body)
  plating     voronoi (cells in the plane)  slabs (faceted plates with gaps, and thin glowing seams in the gaps)
  shapes      shard (faceted spike / basalt column)  star4 (four-pointed star)  wisp (curling tapering ribbon)
              fang rows, claws, tufts: see the functions further down

Conventions are figkit's: Z up, the creature faces -Y, its left side is +X.  G is the top of the eidolon base (0.30).
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figkit import _bvh, _vnoise, _shade, _shot, _over, _save

G = .30                                   # top surface of the eidolon base

def noise(x, y=0.0, z=0.0, freq=1.0, seed=0):
    """Smooth value noise in -1..1 at one point."""
    return float(_vnoise(np.array([[x, y, z]], float), freq, seed)[0])

# ------------------------------------------------------------------------------------------------ splines
def spline(ctrl, sub=4):
    """Catmull-Rom through the control rows (each a flat row of numbers: x, y, z and then anything else, such as
    radii). `sub` steps per span; the control rows themselves are kept. Returns an array [n, width]."""
    A = np.asarray(ctrl, float); m = len(A)
    if m < 2: return A.copy()
    if sub <= 1: return A.copy()
    P = np.vstack([2 * A[0] - A[1], A, 2 * A[-1] - A[-2]]); out = []
    for k in range(m - 1):
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        for j in range(sub):
            t = j / sub
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(A[-1])
    return np.asarray(out)

def arc_resample(A, n):
    """Resample rows (x, y, z, ...) to n rows evenly spaced along the polyline's length."""
    A = np.asarray(A, float); d = np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1); s = np.concatenate([[0], np.cumsum(d)])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, A[:, k]) for k in range(A.shape[1])], 1)

# ------------------------------------------------------------------------------------------------ swept bodies
class Sweep:
    """A swept, tapering body: torso, neck, limb, tail, serpent.

        sw = Sweep([(point, radius), (point, radius, up), ...], up=(0, 0, 1), sub=4, seg=14)
        o = sw.mesh('stone')                    # a closed, smooth-shaded shell
        p, n = sw.at(.4, 90)                    # surface point and outward normal: 40% along, 90 degrees round

    radius: r, or (side, vertical), or (side, top, bottom): half-width, and how far the section reaches toward `up`
    (the back of an animal) and away from it (its belly). `up` is a direction hint for the section's top; give one
    per control point where the body turns (a serpent's back). Angles round the section are degrees from the top
    toward the creature's left for a body that runs forward (-Y).  pw: section power (2 = ellipse, more = boxier),
    a number or (top half, bottom half): (2, 4) gives a flattened belly.  round0 / round1: how far the ends bulge."""
    def __init__(self, ctrl, up=(0, 0, 1), sub=4, seg=14, pw=2.0, round0=.7, round1=.7):
        rows = []
        for c in ctrl:
            r = c[1]; u = V(c[2] if len(c) > 2 else up)
            r = (r, r, r) if not hasattr(r, '__len__') else ((r[0], r[1], r[1]) if len(r) == 2 else tuple(r))
            rows.append([*c[0], *r, *u])
        A = spline(rows, sub)
        self.n = len(A); self.P = [V(a[:3]) for a in A]; self.rad = np.maximum(A[:, 3:6], 2e-3)
        self.seg = seg; self.pw = pw if hasattr(pw, '__len__') else (pw, pw); self.round = (round0, round1)
        self.fr = []; pu = None
        for i in range(self.n):
            d = self.P[min(i + 1, self.n - 1)] - self.P[max(i - 1, 0)]
            d = d.normalized() if d.length > 1e-9 else V((0, -1, 0))
            u = V(A[i, 6:9]); u = u - d * u.dot(d)
            if u.length < 1e-4: u = (pu - d * pu.dot(d)) if pu is not None else d.orthogonal()
            u.normalize(); pu = u
            self.fr.append((d, u, u.cross(d)))
        ln = [0.0]
        for i in range(1, self.n): ln.append(ln[-1] + (self.P[i] - self.P[i - 1]).length)
        self.len = ln[-1]; self.s = ln

    def _off(self, i, a):
        sd, tp, bt = self.rad[i]; c, s = math.cos(a), math.sin(a); d, u, sv = self.fr[i]
        p = self.pw[0] if c >= 0 else self.pw[1]
        return u * ((tp if c >= 0 else bt) * math.copysign(abs(c) ** (2 / p), c)) + sv * (sd * math.copysign(abs(s) ** (2 / p), s))

    def centre(self, t):
        """Point on the centre line at t in 0..1 (by station), with (tangent, up, side) there."""
        x = max(0.0, min(1.0, t)) * (self.n - 1); i = min(int(x), self.n - 2); f = x - i
        fr = self.fr[i if f < .5 else i + 1]
        return self.P[i].lerp(self.P[i + 1], f), fr

    def t_at(self, dist):
        """The parameter t (0..1) at the given distance along the centre line."""
        i = int(np.searchsorted(self.s, dist)); i = max(1, min(self.n - 1, i))
        f = (dist - self.s[i - 1]) / max(1e-9, self.s[i] - self.s[i - 1])
        return (i - 1 + max(0.0, min(1.0, f))) / (self.n - 1)

    def pt(self, t, deg, lift=0.0):
        """Surface point at t (0..1 along) and `deg` round; lift moves it out along the section's own radius."""
        x = max(0.0, min(1.0, t)) * (self.n - 1); i = min(int(x), self.n - 2); f = x - i; a = math.radians(deg)
        o0, o1 = self._off(i, a), self._off(i + 1, a)
        p = (self.P[i] + o0).lerp(self.P[i + 1] + o1, f)
        if lift:
            o = o0.lerp(o1, f); p = p + o.normalized() * lift
        return p

    def at(self, t, deg, lift=0.0):
        """(point, outward normal) of the surface at t, deg."""
        e = .5 / (self.n - 1); t0, t1 = max(0.0, t - e), min(1.0, t + e)
        du = self.pt(t, deg + 4) - self.pt(t, deg - 4); dv = self.pt(t1, deg) - self.pt(t0, deg)
        n = du.cross(dv); p = self.pt(t, deg); c, _ = self.centre(t)
        n = n.normalized() if n.length > 1e-12 else (p - c).normalized()
        if n.dot(p - c) < 0: n = -n
        return p + n * lift, n

    def rings(self):
        seg = self.seg; rows = []
        def cap(i, sign, q):
            d = self.fr[i][0]; rm = float(self.rad[i].mean()); out = []
            for ph in ((70, 45, 22) if sign < 0 else (22, 45, 70)):
                c, s = math.cos(math.radians(ph)), math.sin(math.radians(ph))
                out.append([self.P[i] + self._off(i, TAU * k / seg) * c + d * (sign * q * rm * s) for k in range(seg)])
            return out
        if self.round[0]: rows += cap(0, -1, self.round[0])
        for i in range(self.n): rows.append([self.P[i] + self._off(i, TAU * k / seg) for k in range(seg)])
        if self.round[1]: rows += cap(self.n - 1, 1, self.round[1])
        return rows

    def mesh(self, mat='stone', name='sweep', **kw):
        kw.setdefault('angle', 180)
        return loft(self.rings(), mat, True, True, name, recalc=True, **kw)

def blob(c, r, mat='stone', M_=None, seg=12, rings=8, name='blob', **kw):
    """Ellipsoid muscle mass: centre c, radii r = (x, y, z), optionally turned by the rotation part of M_."""
    kw.setdefault('angle', 180)
    Mx = T(*c) @ (M_ if M_ is not None else Matrix.Identity(4))
    return ball((0, 0, 0), 1.0, mat, seg, rings, scale=r, name=name, M_=Mx, **kw)

def fuse(objs, voxel=.07, smooth=3, name='body', dec=None, factor=.5, mat=None, **kw):
    """Melt closed, overlapping shapes into ONE smooth sculpted body (voxel remesh, then smoothing).
    voxel: detail size (world units; limbs thinner than about 3 voxels get lumpy: leave those as separate parts).
    dec: optional Decimate ratio to thin the triangles afterwards. mat: material of the result (default: that of
    the first shape). The result has its modifiers applied."""
    o = join(flat_list(objs), name)
    if mat:
        o.data.materials.clear(); o.data.materials.append(M(mat))
    r = o.modifiers.new('remesh', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.adaptivity = 0; r.use_smooth_shade = True
    if smooth:
        s = o.modifiers.new('smooth', 'SMOOTH'); s.factor = factor; s.iterations = smooth
    if dec:
        d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = dec
    o['angle'] = 180.0; o['flat'] = False
    for k, v in kw.items(): o[k] = v
    apply_mods(o); _shade(o)
    return o

# ------------------------------------------------------------------------------------------------ surfaces
class Surf:
    """Ray casts onto finished objects, to seat plates, scales, tufts and stars on a body."""
    def __init__(self, objs): self.bvh = _bvh(flat_list(objs))
    def ray(self, o, d, dist=30.0):
        """First hit from o along d: (point, normal) or None."""
        h = self.bvh.ray_cast(V(o), V(d).normalized(), dist)
        return (h[0], h[1]) if h[0] is not None else None
    def toward(self, p, c):
        """First surface met going from the outside point p toward c: (point, outward normal) or None."""
        p, c = V(p), V(c); d = c - p
        h = self.bvh.ray_cast(p, d.normalized(), d.length)
        if h[0] is None: return None
        n = h[1] if h[1].dot(d) < 0 else -h[1]
        return h[0], n
    def near(self, p):
        """Nearest surface point to p: (point, normal)."""
        h = self.bvh.find_nearest(V(p)); return h[0], h[1]

def round_axis(surf, axis_pts, radius=.5, far=3.0, ref=(0, 0, 1)):
    """Projection for slabs(): (u, v) -> surface. u is the distance along the polyline axis_pts (world units); v is
    the arc round it, measured at the nominal `radius` (so plates keep their shape on a body about that thick):
    v = 0 is the `ref` side (straight up by default), v > 0 goes toward the creature's left for an axis that runs
    forward. Rays are cast from `far` away toward the axis."""
    A = np.asarray([tuple(p) for p in axis_pts], float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]); rf = V(ref)
    def proj(u, v):
        c = V([float(np.interp(u, s, A[:, k])) for k in range(3)])
        i = int(np.clip(np.searchsorted(s, u) - 1, 0, len(A) - 2)); d = V(A[i + 1] - A[i]).normalized()
        up = rf - d * rf.dot(d)
        up = up.normalized() if up.length > 1e-5 else d.orthogonal().normalized()
        sd = up.cross(d); a = v / radius
        o = up * math.cos(a) + sd * math.sin(a)
        return surf.toward(c + o * far, c)
    proj.length = float(s[-1])
    return proj

# ------------------------------------------------------------------------------------------------ plating
def voronoi(seeds, box):
    """Voronoi cells of 2D seeds clipped to box = (x0, y0, x1, y1). Returns one (polygon, neighbours) per seed:
    polygon is a counter-clockwise list of (x, y); neighbours[k] is the seed across the edge that starts at
    polygon[k] (-1 on the box edge)."""
    S = np.asarray(seeds, float); x0, y0, x1, y1 = box; out = []
    for i, s in enumerate(S):
        poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; nb = [-1, -1, -1, -1]
        d2 = ((S - s) ** 2).sum(1)
        for j in np.argsort(d2)[1:]:
            if not poly: break
            far = max((p[0] - s[0]) ** 2 + (p[1] - s[1]) ** 2 for p in poly)
            if d2[j] > 4 * far: break
            q = S[j]; mx, my = (s + q) / 2; nx, ny = q - s
            m = len(poly); dd = [(p[0] - mx) * nx + (p[1] - my) * ny for p in poly]; np_, nn = [], []
            for k in range(m):
                a, b = poly[k], poly[(k + 1) % m]; da, db = dd[k], dd[(k + 1) % m]
                if da <= 0:
                    np_.append(a); nn.append(nb[k])
                    if db > 0:
                        t = da / (da - db); np_.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); nn.append(int(j))
                elif db <= 0:
                    t = da / (da - db); np_.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); nn.append(nb[k])
            poly, nb = np_, nn
        out.append((poly, nb))
    return out

def inset(poly, g):
    """A convex counter-clockwise polygon moved in by g on every side (None if nothing is left)."""
    P = [np.asarray(p, float) for p in poly]
    for _ in range(len(P)):
        m = len(P)
        if m < 3: return None
        N = []; ok = True
        for k in range(m):
            e = P[(k + 1) % m] - P[k]; l = np.linalg.norm(e)
            N.append(np.array([-e[1], e[0]]) / max(l, 1e-12))
        Q = []
        for k in range(m):
            a = P[k - 1] + N[k - 1] * g; da = P[k] - P[k - 1]; b = P[k] + N[k] * g; db = P[(k + 1) % m] - P[k]
            den = da[0] * db[1] - da[1] * db[0]
            if abs(den) < 1e-9: Q.append(b); continue
            t = ((b[0] - a[0]) * db[1] - (b[1] - a[1]) * db[0]) / den; Q.append(a + da * t)
        bad = [k for k in range(m) if np.dot(Q[(k + 1) % m] - Q[k], P[(k + 1) % m] - P[k]) <= 1e-9]
        if not bad: return [tuple(q) for q in Q]
        k = min(bad, key=lambda k: np.linalg.norm(P[(k + 1) % m] - P[k]))       # drop the shortest collapsed edge
        mid = (P[k] + P[(k + 1) % m]) / 2
        P = [p for i, p in enumerate(P) if i not in (k, (k + 1) % m)]; P.insert(min(k, len(P)), mid)
    return None

def scatter(box, size, seed=1, jitter=.42):
    """Evenly spread 2D seed points in box = (x0, y0, x1, y1), about `size` apart (a jittered hexagonal grid)."""
    rnd = random.Random(seed); x0, y0, x1, y1 = box; out = []; dy = size * .866; j = 0; y = y0 + dy * .5
    while y < y1:
        x = x0 + size * (.25 if j % 2 else .75)
        while x < x1:
            out.append((x + rnd.uniform(-jitter, jitter) * size, y + rnd.uniform(-jitter, jitter) * dy)); x += size
        y += dy; j += 1
    return out

def slabs(proj, box, size=.3, gap=.035, thick=.07, mats=('stone',), tones=(1.0,), keep=None, seed=1, sink=.04, bevel=.05, crown=.02,
          tiltdeg=5.0, glow=None, glow_frac=.4, glow_freq=1.6, glow_lift=.35, name='slab', size_fn=None, thick_fn=None, jitter=.42, flat=True, spread=.55):
    """Cracked plating: Voronoi plates seated on a surface, with gaps between them and (optionally) thin glowing
    seams lying in some of the gaps, below the plate tops.
    proj(u, v) -> (point, normal) or None maps the plane onto the body (see round_axis); box = (u0, v0, u1, v1) in
    that plane's units (world lengths); size: plate size; gap: crack width; thick: plate thickness (a number, or
    thick_fn(u, v)); keep(u, v) -> bool selects the cells to build (by their centres); mats / tones: the plates are
    dealt at random into len(mats) objects, one tone each; bevel: width of the chamfer round each plate's top;
    crown: how far the middle of a plate may rise or dip (facets). glow: material of the seams (None = no seams);
    glow_frac: about what share of the cracks glow (chosen by smooth noise, so they form veins); glow_lift: how
    high the seam lies in the crack (fraction of the plate thickness). spread: plates whose corners face more than
    acos(spread) apart are left out (they would straddle a crease). Returns the list of objects."""
    rnd = random.Random(seed)
    seeds = scatter(box, size, seed, jitter)
    if size_fn:                                            # thin the seeds where bigger plates are wanted
        seeds = [s for s in seeds if rnd.random() < min(1.0, (size / size_fn(*s)) ** 2)]
        for _ in range(2):                                 # and even them out again (two rounds of relaxation)
            cs = voronoi(seeds, box)
            seeds = [(sum(p[0] for p in c[0]) / len(c[0]), sum(p[1] for p in c[0]) / len(c[0])) if len(c[0]) > 2 else s for c, s in zip(cs, seeds)]
    cells = voronoi(seeds, box)
    ng = len(mats); V_ = [[] for _ in range(ng)]; F_ = [[] for _ in range(ng)]; built = {}
    for i, (poly, nb) in enumerate(cells):
        if len(poly) < 3: continue
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        if keep and not keep(cx, cy): continue
        q = inset(poly, gap / 2)
        if not q or len(q) < 3: continue
        hits = [proj(*p) for p in q]; hc = proj(cx, cy)
        if hc is None or any(h is None for h in hits): continue
        N = sum((h[1] for h in hits), V()) + hc[1] * 2
        if N.length < 1e-6: continue
        N.normalize()
        if tiltdeg:
            ax = Matrix.Rotation(rnd.uniform(0, TAU), 3, N) @ N.orthogonal().normalized()
            N = (Matrix.Rotation(math.radians(rnd.uniform(-tiltdeg, tiltdeg)), 3, ax) @ N).normalized()
        th = (thick_fn(cx, cy) if thick_fn else thick) * rnd.uniform(.7, 1.3)
        C = hc[0]; pts = [h[0] for h in hits]; m = len(pts)
        if max((p - C).length for p in pts) > size * 2.2: continue        # a ray slipped past the body
        if min(h[1].dot(N) for h in hits) < spread: continue              # the cell lies across a crease
        nrm = V()                                           # winding: counter-clockwise seen from outside
        for k in range(m): nrm += (pts[k] - C).cross(pts[(k + 1) % m] - C)
        if nrm.dot(N) < 0: pts.reverse()
        Ct = C + N * th
        g = int(rnd.random() * ng) % ng; b = len(V_[g]); sh = rnd.uniform(.45, .8)
        for p in pts: V_[g].append(p - N * sink)
        for p in pts: V_[g].append(p + N * (th * sh + (C - p).dot(N) * .5))
        for p in pts:
            pp = p + N * ((C - p).dot(N) + th)                              # on the flat top plane
            V_[g].append(pp.lerp(Ct, min(.45, bevel * rnd.uniform(.7, 1.3) / max(1e-6, (pp - Ct).length))))
        V_[g].append(Ct + N * rnd.uniform(-crown, crown * 2))
        for k in range(m):
            k2 = (k + 1) % m
            F_[g].append((b + k, b + k2, b + m + k2, b + m + k)); F_[g].append((b + m + k, b + m + k2, b + 2 * m + k2, b + 2 * m + k))
            F_[g].append((b + 2 * m + k, b + 2 * m + k2, b + 3 * m))
        built[i] = th
    out = []
    for g in range(ng):
        if F_[g]: out.append(obj('%s_%d' % (name, g), V_[g], F_[g], mats[g], flat=flat, angle=30, tone=tones[g % len(tones)]))
    if glow:                                               # seams along the shared edges of built neighbours
        gv, gf = [], []; w = gap / 2 + .02; done = set()
        for i, (poly, nb) in enumerate(cells):
            if i not in built: continue
            m = len(poly)
            for k in range(m):
                j = nb[k]
                if j < 0 or j not in built or (min(i, j), max(i, j)) in done: continue
                done.add((min(i, j), max(i, j)))
                a = np.asarray(poly[k]); c = np.asarray(poly[(k + 1) % m]); mid = (a + c) / 2
                nz = float(_vnoise(np.array([[mid[0], mid[1], seed * 3.1]]), glow_freq, seed)[0])
                if nz < 1 - 2 * glow_frac + rnd.uniform(-.25, .25): continue
                e = c - a; l = float(np.linalg.norm(e))
                if l < gap * 1.2: continue
                pn = np.array([-e[1], e[0]]) / l; lift = min(built[i], built[j]) * glow_lift
                steps = max(1, int(l / (size * .5))); row = []; ns = V()
                for s_ in range(steps + 1):
                    p = a + e * (s_ / steps); pair = []
                    for sg in (-1, 1):
                        h = proj(*(p + pn * (w * sg)))
                        if h is not None: ns += h[1]
                        pair.append(None if h is None else h[0] + h[1] * lift)
                    row.append(pair)
                if any(p is None for pr in row for p in pr): continue
                b = len(gv)
                for pr in row: gv += pr
                up = (gv[b + 1] - gv[b]).cross(gv[b + 3] - gv[b + 1]).dot(ns) > 0
                for s_ in range(steps):
                    f = (b + 2 * s_, b + 2 * s_ + 1, b + 2 * s_ + 3, b + 2 * s_ + 2); gf.append(f if up else f[::-1])
        if gf: out.append(obj(name + '_seam', gv, gf, glow, flat=True))
    return out

def surface_points(objs, spacing, seed=1, keep=None, size_fn=None, tries=30):
    """Evenly spread points on the surface of finished objects (dart throwing): a list of (point, normal, size).
    spacing: distance between neighbours; size_fn(point) -> spacing there (if it varies); keep(point, normal) -> bool
    chooses where points may go."""
    rng = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get(); tris = []
    for o in flat_list(objs):
        ob = o.evaluated_get(dg); me = ob.to_mesh(); me.calc_loop_triangles(); mw = o.matrix_world
        co = np.array([(mw @ v.co)[:] for v in me.vertices])
        if len(me.loop_triangles): tris.append(co[np.array([lt.vertices[:] for lt in me.loop_triangles])])
        ob.to_mesh_clear()
    tris = np.concatenate(tris); cr = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = np.linalg.norm(cr, axis=1) / 2; nrm = cr / np.maximum(2 * area[:, None], 1e-12)
    smin = spacing if not size_fn else spacing * .6
    n = int(area.sum() / smin ** 2 * tries); idx = rng.choice(len(tris), n, p=area / area.sum())
    r1 = np.sqrt(rng.random(n)); r2 = rng.random(n)
    pts = tris[idx, 0] * (1 - r1)[:, None] + tris[idx, 1] * (r1 * (1 - r2))[:, None] + tris[idx, 2] * (r1 * r2)[:, None]
    grid = {}; out = []
    for p, nr in zip(pts, nrm[idx]):
        pv, nv = V(p), V(nr)
        if keep and not keep(pv, nv): continue
        r = size_fn(pv) if size_fn else spacing
        key = tuple(int(math.floor(c / spacing)) for c in p); k = int(math.ceil(r / spacing)); ok = True
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                for dz in range(-k, k + 1):
                    for q, rq in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 < ((r + rq) * .5) ** 2: ok = False; break
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok:
            grid.setdefault(key, []).append((p, r)); out.append((pv, nv, r))
    return out

def _cell(others, bound):
    """The Voronoi cell of the origin among the 2D points `others`, inside the convex polygon `bound`.
    Returns (polygon, labels): labels[k] = index into `others` of the neighbour across the edge that starts at
    polygon[k], or -1 on the bound."""
    poly = list(bound); nb = [-1] * len(poly)
    for j, q in sorted(enumerate(others), key=lambda t: t[1][0] ** 2 + t[1][1] ** 2):
        if not poly: break
        d2 = q[0] ** 2 + q[1] ** 2
        if d2 > 4 * max(p[0] ** 2 + p[1] ** 2 for p in poly): break
        m = len(poly); dd = [(p[0] - q[0] / 2) * q[0] + (p[1] - q[1] / 2) * q[1] for p in poly]; np_, nn = [], []
        for k in range(m):
            a, b = poly[k], poly[(k + 1) % m]; da, db = dd[k], dd[(k + 1) % m]
            if da <= 0:
                np_.append(a); nn.append(nb[k])
                if db > 0:
                    t = da / (da - db); np_.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); nn.append(j)
            elif db <= 0:
                t = da / (da - db); np_.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); nn.append(nb[k])
        poly, nb = np_, nn
    return poly, nb

def plating(surf, pts, gap=.04, thick=.08, mats=('stone',), tones=(1.0,), seed=1, sink=.04, bevel=.04, crown=.02, tiltdeg=5.0,
            glow=None, glow_frac=.35, glow_freq=1.3, glow_lift=.25, glow_w=.006, name='plate', thick_fn=None, spread=.45, reach=.9, pick=None):
    """Cracked plating over any body: every point of `pts` (from surface_points) becomes a faceted plate, its
    outline the Voronoi cell among its neighbours, seated on the surface `surf` with a gap all round. Optionally
    thin glowing seams lie in some of the gaps, below the plate tops (they read as glowing cracks).
    gap: crack width; thick: plate thickness (or thick_fn(point)); mats / tones: plates are dealt at random into
    len(mats) objects, one tone each (or by pick(point, normal, rnd) -> index); bevel: chamfer round the top; crown: how much a plate's middle may rise or dip;
    tiltdeg: random tilt; spread: a plate whose corners face more than acos(spread) apart is left out (it would
    straddle a crease); reach: a lone plate's radius as a fraction of its size. glow: seam material or None;
    glow_frac: share of cracks that glow (smooth noise, so they form veins); glow_lift: height of the seam in the
    crack (fraction of plate thickness); glow_w: how far the seam reaches under each plate. Returns the objects."""
    rnd = random.Random(seed); P = np.array([p[0][:] for p in pts]); ng = len(mats)
    V_ = [[] for _ in range(ng)]; F_ = [[] for _ in range(ng)]; cells = {}
    for i, (p, n, r) in enumerate(pts):
        e1 = n.orthogonal().normalized(); e2 = n.cross(e1)
        d = P - np.array(p[:]); d2 = (d * d).sum(1)
        nb = [int(j) for j in np.argsort(d2)[1:26] if d2[j] < (3.2 * r) ** 2 and pts[j][1].dot(n) > -.1]
        oth = [(float(d[j].dot(e1)), float(d[j].dot(e2))) for j in nb]
        bound = [(reach * r * math.cos(TAU * k / 10), reach * r * math.sin(TAU * k / 10)) for k in range(10)]
        poly, lab = _cell(oth, bound)
        if len(poly) < 3: continue
        q = inset(poly, gap / 2)
        if not q or len(q) < 3: continue
        h0 = .5 * r + .12
        def down(x, y):
            o = p + e1 * x + e2 * y
            h = surf.ray(o + n * h0, -n, 2 * h0)
            if h is None or h[1].dot(n) < .15: return o - n * (.12 * r), n, False
            return h[0], h[1], True
        hits = [down(*c) for c in q]
        if sum(1 for h in hits if not h[2]) > len(hits) // 3: continue
        N = sum((h[1] for h in hits), V()) + n * 2; N.normalize()
        if min(h[1].dot(N) for h in hits) < spread: continue
        if tiltdeg:
            ax = Matrix.Rotation(rnd.uniform(0, TAU), 3, N) @ N.orthogonal().normalized()
            N = (Matrix.Rotation(math.radians(rnd.uniform(-tiltdeg, tiltdeg)), 3, ax) @ N).normalized()
        th = (thick_fn(p) if thick_fn else thick) * rnd.uniform(.72, 1.3)
        C = p; ps = [h[0] for h in hits]; m = len(ps)
        nrm = V()
        for k in range(m): nrm += (ps[k] - C).cross(ps[(k + 1) % m] - C)
        if nrm.dot(N) < 0: ps.reverse()
        Ct = C + N * th; g = (pick(p, n, rnd) if pick else int(rnd.random() * ng)) % ng; b = len(V_[g]); sh = rnd.uniform(.45, .8)
        for a in ps: V_[g].append(a - N * sink)
        for a in ps: V_[g].append(a + N * (th * sh + (C - a).dot(N) * .5))
        for a in ps:
            pp = a + N * ((C - a).dot(N) + th)
            V_[g].append(pp.lerp(Ct, min(.45, bevel * rnd.uniform(.7, 1.3) / max(1e-6, (pp - Ct).length))))
        V_[g].append(Ct + N * rnd.uniform(-crown, crown * 2))
        for k in range(m):
            k2 = (k + 1) % m
            F_[g].append((b + k, b + k2, b + m + k2, b + m + k)); F_[g].append((b + m + k, b + m + k2, b + 2 * m + k2, b + 2 * m + k))
            F_[g].append((b + 2 * m + k, b + 2 * m + k2, b + 3 * m))
        cells[i] = (poly, [nb[l] if l >= 0 else -1 for l in lab], e1, e2, th, down)
    out = []
    for g in range(ng):
        if F_[g]: out.append(obj('%s_%d' % (name, g), V_[g], F_[g], mats[g], flat=True, tone=tones[g % len(tones)]))
    if glow:
        gv, gf = [], []; w = gap / 2 + glow_w
        for i, (poly, nbs, e1, e2, th, down) in cells.items():
            m = len(poly); p, n, r = pts[i]
            for k in range(m):
                j = nbs[k]
                if j < 0 or j < i or j not in cells: continue
                a = np.array(poly[k]); c = np.array(poly[(k + 1) % m]); e = c - a; l = float(np.linalg.norm(e))
                if l < gap * 1.5: continue
                mid = p + e1 * float((a[0] + c[0]) / 2) + e2 * float((a[1] + c[1]) / 2)
                if noise(mid.x, mid.y, mid.z, glow_freq, seed) < 1 - 2 * glow_frac + rnd.uniform(-.2, .2): continue
                pn = np.array([-e[1], e[0]]) / l; lift = min(th, cells[j][4]) * glow_lift
                steps = max(1, int(l / (r * .45))); b = len(gv); ok = True
                for s_ in range(steps + 1):
                    c2 = a + e * (s_ / steps)
                    for sg in (-1, 1):
                        h = down(*(c2 + pn * (w * sg)))
                        if not h[2]: ok = False
                        gv.append(h[0] + h[1] * lift)
                if not ok:
                    del gv[b:]; continue
                up = (gv[b + 1] - gv[b]).cross(gv[b + 3] - gv[b + 1]).dot(n) > 0
                for s_ in range(steps):
                    f = (b + 2 * s_, b + 2 * s_ + 1, b + 2 * s_ + 3, b + 2 * s_ + 2); gf.append(f if up else f[::-1])
        if gf: out.append(obj(name + '_seam', gv, gf, glow, flat=True))
    return out

def planar(surf, M_, far=3.0, min_dot=.25):
    """Projection for slabs(): (u, v) -> the surface under the point (u, v) of the local XY plane of M_, looking
    along its local -Z from `far` above. Hits on faces steeper than min_dot (cosine to the ray) are refused."""
    x, y, z = (M_.to_3x3() @ V(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))); o = M_.translation
    x.normalize(); y.normalize(); z.normalize()
    def proj(u, v):
        h = surf.ray(o + x * u + y * v + z * far, -z, far * 2.5)
        if h is None: return None
        n = h[1] if h[1].dot(z) > 0 else -h[1]
        return (h[0], n) if n.dot(z) >= min_dot else None
    return proj

# ------------------------------------------------------------------------------------------------ shapes
def shard(M_, length, r, mat='stone', seg=5, tip=.35, seed=0, name='shard', flat_tip=0.0, taper=.75, **kw):
    """Faceted spike along the local +Z of M_ (flat shaded): an irregular prism that narrows a little (taper) and
    ends in an off-centre point. flat_tip > 0 cuts the point off at a slant instead (a basalt column).
    Its root goes .25 r below the origin so it can be sunk into a body."""
    rnd = random.Random(seed * 7 + 3); v = []; f = []
    ang = [TAU * (k + rnd.uniform(-.28, .28)) / seg for k in range(seg)]
    rr = [r * rnd.uniform(.8, 1.15) for _ in range(seg)]
    z1 = length * (1 - tip)
    for k in range(seg): v.append((rr[k] * math.cos(ang[k]), rr[k] * math.sin(ang[k]), -r * .25))
    for k in range(seg):
        q = taper * rnd.uniform(.9, 1.1)
        v.append((rr[k] * q * math.cos(ang[k]), rr[k] * q * math.sin(ang[k]), z1 * rnd.uniform(.86, 1.1)))
    for k in range(seg):
        k2 = (k + 1) % seg; f.append((k, k2, seg + k2, seg + k))
    if flat_tip:
        sl = rnd.uniform(0, TAU); b = len(v)
        for k in range(seg):
            x, y = rr[k] * taper * flat_tip * math.cos(ang[k]), rr[k] * taper * flat_tip * math.sin(ang[k])
            v.append((x, y, length * (1 + .25 * tip * math.cos(ang[k] - sl))))
        for k in range(seg):
            k2 = (k + 1) % seg; f.append((seg + k, seg + k2, b + k2, b + k))
        f.append(tuple(b + k for k in range(seg)))
    else:
        v.append((rnd.uniform(-.3, .3) * r, rnd.uniform(-.3, .3) * r, length))
        for k in range(seg): f.append((seg + k, seg + (k + 1) % seg, 2 * seg))
    f.append(tuple(range(seg - 1, -1, -1)))
    return obj(name, v, f, mat, flat=True, M_=M_, **kw)

def fang(p, d, length, r, mat='bone', bend=.25, seg=6, name='fang', toward=None, **kw):
    """A curved tooth, claw or thorn: root at p (sunk a little), pointing along d, curving toward `toward` (a world
    direction). Smooth, with a true point."""
    d = V(d).normalized(); x = V(toward) if toward is not None else d.orthogonal()
    x = x - d * x.dot(d); x = x.normalized() if x.length > 1e-6 else d.orthogonal().normalized()
    M_ = frame(V(p) - d * (length * .12), d, x=x); L = length * 1.12; v = []; f = []
    prof = ((0, 1.0), (.3, .82), (.6, .52), (.85, .22))
    for t, q in prof:
        for k in range(seg):
            a = TAU * k / seg; v.append(M_ @ V((r * q * math.cos(a) + bend * L * t * t, r * q * math.sin(a), L * t)))
    v.append(M_ @ V((bend * L, 0, L))); n = len(prof)
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg; f.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    for k in range(seg): f.append(((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg))
    kw.setdefault('angle', 70)
    return obj(name, v, f, mat, **kw)

def ear(M_, w=.30, h=.42, t=.06, mat='stone', name='ear', **kw):
    """A pointed, cupped ear (faceted): base centred on the origin of M_ across local X, tip along +Z, hollow toward -Y."""
    v = [(-w / 2, 0, 0), (w / 2, 0, 0), (0, t * 2.2, -.02), (w * .08, t * .6, h), (0, -t * .1, h * .30)]
    f = [(0, 1, 4), (0, 4, 3), (4, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)]
    return obj(name, v, f, mat, flat=True, recalc=True, M_=M_, **kw)

def tuft(p, d, length, w, mat='stone', bend=.3, toward=None, thick=.4, name='tuft', **kw):
    """A lock of fur or a feather tuft: a flattened, pointed blade from p along d, curving toward `toward`
    (a world direction; the flat faces look that way). w: greatest width; thick: thickness as a share of w."""
    d = V(d).normalized(); y = V(toward) if toward is not None else d.orthogonal()
    y = y - d * y.dot(d); y = y.normalized() if y.length > 1e-6 else d.orthogonal().normalized(); x = y.cross(d)
    p = V(p); v = []; f = []; prof = ((-.08, .55), (.25, 1.0), (.6, .72), (.86, .34))
    for t, q in prof:
        c = p + d * (length * t) + y * (bend * length * max(t, 0) ** 2); hw = w * q / 2
        v += [c - x * hw, c - y * (hw * thick), c + x * hw, c + y * (hw * thick)]
    v.append(p + d * length + y * (bend * length)); n = len(prof)
    for i in range(n - 1):
        for k in range(4): f.append((i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k))
    for k in range(4): f.append(((n - 1) * 4 + k, (n - 1) * 4 + (k + 1) % 4, n * 4))
    f.append((3, 2, 1, 0))
    kw.setdefault('angle', 50)
    return obj(name, v, f, mat, recalc=True, **kw)

def tufts(items, mat='stone', name='tufts', **kw):
    """Many tufts in ONE object: items = [(p, d, length, w, bend, toward), ...] (see tuft)."""
    objs = [tuft(p, d, L, w, mat, bend, toward, name=name, **kw) for p, d, L, w, bend, toward in items]
    return join(objs, name) if objs else None

def wisp(pts, r, mat='stone', flat=.45, up=(0, 1, 0), seg=6, sub=4, name='wisp', **kw):
    """A tendril of smoke or shadow: a ribbon through pts that swells from its root and tapers to a point.
    r: greatest half-width; flat: thickness as a share of the width; up: which way the thin side faces."""
    n = len(pts); ctrl = []
    for i, p in enumerate(pts):
        t = i / (n - 1)
        q = r * (.6 + .4 * math.sin(math.pi * t / .7)) if t < .35 else r * max(0.0, 1 - (t - .35) / .65) ** .85
        ctrl.append((p, (max(q, .006), max(q * flat, .005))))
    return Sweep(ctrl, up=up, sub=sub, seg=seg, round0=.3, round1=1.0).mesh(mat, name, **kw)

def star4(M_, r, mat='house', thick=None, inner=.30, points=4, name='star', **kw):
    """A sharp star lying in the local XY plane of M_ (its face toward local +Z): `points` long rays."""
    thick = r * .24 if thick is None else thick; n = points * 2; v = []
    for k in range(n):
        a = TAU * k / n; q = r if k % 2 == 0 else r * inner
        v.append((q * math.cos(a), q * math.sin(a), 0))
    v += [(0, 0, thick), (0, 0, -thick)]
    f = [(k, (k + 1) % n, n) for k in range(n)] + [((k + 1) % n, k, n + 1) for k in range(n)]
    return obj(name, v, f, mat, flat=True, M_=M_, **kw)

def cloven_hoof(M_, k=1.0, mat='bone', name='hoof', **kw):
    """A cloven hoof standing on the local XY plane of M_ (toes toward local -Y): two halves and two dewclaws."""
    out = []
    bot = [(.010, .075), (.078, .065), (.090, -.02), (.066, -.115), (.024, -.15), (.008, -.06)]
    for sx in (-1, 1):
        rings = []
        for z, sc, dy in ((0, 1.0, 0), (.02, 1.04, 0), (.10, .90, .02), (.17, .74, .045)):
            rings.append([M_ @ V((sx * (x * sc) * k, (y * sc + dy) * k, z * k)) for x, y in bot])
        out.append(loft(rings, mat, True, True, name, recalc=True, angle=40, **kw))
        out.append(fang(M_ @ V((sx * .045 * k, .075 * k, .27 * k)), M_.to_3x3() @ V((sx * .25, .55, -1)), .10 * k, .028 * k, mat, bend=.1, name='dewclaw', **kw))
    return out

# ------------------------------------------------------------------------------------------------ serpent skin
def belly_bands(sw, t0=0.0, t1=1.0, step=.2, half=60, lift=.035, mat='bone', nu=8, overlap=.3, name='belly', **kw):
    """Overlapping belly plates along a Sweep (which runs tail -> head): one band every `step` world units between
    t0 and t1, reaching `half` degrees to each side of the belly line. Each band's rear edge stands `lift` proud and
    overlaps the band behind it."""
    v = []; f = []; L = sw.len; n = max(1, int((t1 - t0) * L / step))
    for i in range(n):
        sa = t0 * L + i * step; ta = max(0.0, (sa - overlap * step) / L); tb = min(1.0, (sa + step) / L); b = len(v)
        for row, (t, lf) in enumerate(((ta, 0.0), (ta, lift), ((ta + tb) / 2, lift * .55), (tb, .004))):
            for k in range(nu + 1):
                q = -1 + 2 * k / nu; a = 180 + half * q; e = 1 - abs(q) ** 4
                v.append(sw.pt(t, a, lf * e + (.0 if row else -.01)))
        m = nu + 1
        for row in range(3):
            for k in range(nu): f.append((b + row * m + k, b + row * m + k + 1, b + (row + 1) * m + k + 1, b + (row + 1) * m + k))
    return obj(name, v, f, mat, angle=40, **kw)

def scale_rows(sw, t0=0.0, t1=1.0, step=.19, width=.2, arc=124, lift=.03, mats=('stone',), tones=(1.0,), name='scale', gap_top=0.0, seed=1, group=None):
    """Rows of overlapping keeled scales over the back and sides of a Sweep (which runs tail -> head): from -arc
    to +arc degrees round from the spine line. step: row spacing along the body; width: scale width; each scale's
    tail-ward tip stands `lift` proud of the next row. Scales are dealt into len(mats) objects: row by row, or by
    group(j, k, a, rnd) -> index (j: row, k: place in the row, a: degrees from the spine).
    gap_top: degrees left bare each side of the spine line (for a crest)."""
    ng = len(mats); V_ = [[] for _ in range(ng)]; F_ = [[] for _ in range(ng)]; L = sw.len; rnd = random.Random(seed)
    n = max(1, int((t1 - t0) * L / step))
    for j in range(n):
        t = t0 + (j + .5) * step / L
        if t > t1: break
        i = min(sw.n - 1, int(round(t * (sw.n - 1)))); sd, tp, bt = sw.rad[i]
        wa = math.radians(2 * arc) * (sd + tp) / 2; nk = max(3, int(round(wa / width))); da = 2 * arc / nk
        c0, _ = sw.centre(t); dt = step / L
        for k in range(nk + (j % 2)):
            a = -arc + (k + (0 if j % 2 else .5)) * da
            if abs(a) > arc + 1 or abs(a) < gap_top: continue
            g = group(j, k, a, rnd) % ng if group else (j + (k % 2) * (rnd.random() < .3)) % ng
            b = len(V_[g]); lf = lift * rnd.uniform(.8, 1.25)
            F = sw.pt(min(1.0, t + dt * .66), a, 0.0); B = sw.pt(max(0.0, t - dt * .80), a, lf * 1.25)
            Lp = sw.pt(t, a - da * .53, .006); Rp = sw.pt(t, a + da * .53, .006); C = sw.pt(t, a, lf * .85)
            V_[g] += [F, Lp, B, Rp, C]
            fl = (Lp - F).cross(C - F).dot(C - c0) < 0
            for q in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)):
                F_[g].append(tuple(b + x for x in (q[::-1] if fl else q)))
    return [obj('%s_%d' % (name, g), V_[g], F_[g], mats[g], flat=True, tone=tones[g % len(tones)]) for g in range(ng) if F_[g]]

def flame_blade(p, up, back, h, w, mat='house', thick=.3, lean=.25, wave=.10, phase=0.0, name='flame', seg=4, **kw):
    """A tongue of flame standing on p: it rises along `up`, leans and licks toward `back`, and is flattened (its
    faces look sideways). h: height; w: greatest width; thick: thickness as a share of the width.
    seg 4: a blade (cheap, for small flames); seg 6 or 8: a soft lens with more steps along its length."""
    up = V(up).normalized(); back = V(back); back = back - up * back.dot(up)
    back = back.normalized() if back.length > 1e-6 else up.orthogonal().normalized(); side = up.cross(back); p = V(p)
    v = []; f = []
    prof = ((-.06, .5), (.10, .88), (.26, 1.0), (.46, .80), (.66, .52), (.85, .25)) if seg == 4 else \
           ((-.06, .46), (.05, .80), (.15, .98), (.27, 1.0), (.41, .82), (.55, .58), (.69, .37), (.82, .21), (.92, .10))
    def mid(t): return p + up * (h * t) + back * (h * (lean * t * t + wave * math.sin(TAU * (t * .9 + phase)) * max(t, 0)))
    for t, q in prof:
        c = mid(t); hw = w / 2 * q
        for k in range(seg):
            a = TAU * k / seg; v.append(c - back * (hw * math.cos(a)) - side * (hw * thick * math.sin(a)))
    v.append(mid(1.0)); n = len(prof)
    for i in range(n - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    for k in range(seg): f.append(((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg))
    f.append(tuple(range(seg - 1, -1, -1)))
    kw.setdefault('angle', 40 if seg == 4 else 55)
    return obj(name, v, f, mat, recalc=True, **kw)

# ------------------------------------------------------------------------------------------------ wings and markings
def fan_wing(root, ths, ts, R_fn, sx=1, curve=0.0, depth=None, mats=('bone',), fmat=None, col=None, thick=.03, name='wing', **kw):
    """A wing as a fan-shaped sheet in the local XZ plane (x = sx * a outward, z = b up, y = depth):
    rays leave root = (a0, b0) at the angles `ths` (degrees, counter-clockwise from the outward axis), each
    R_fn(theta) long; rows of points lie at the fractions `ts` along every ray. curve: degrees a ray has turned
    by the time it reaches its tip. depth(a, b, theta, t) -> y. fmat(t, theta) -> index into mats for the quad
    whose middle is there; col(theta, t) -> tint (number or rgb) per point.
    The sheet gets a Solidify of `thick` (both ways). It is made by grid(), rows = ts, columns = ths."""
    a0, b0 = root; P = []; cols = []
    for t in ts:
        row = []
        for th in ths:
            r = R_fn(th) * t; tt = math.radians(th + curve * t * t)
            a = a0 + r * math.cos(tt); b = b0 + r * math.sin(tt)
            row.append((sx * a, depth(a, b, th, t) if depth else 0.0, b))
            if col: cols.append(col(th, t))
        P.append(row)
    fm = (lambda v, u: fmat((ts[v] + ts[v + 1]) / 2, (ths[u] + ths[u + 1]) / 2)) if fmat else None
    kw.setdefault('angle', 30)
    o = grid(P, list(mats) if len(mats) > 1 else mats[0], name=name, fmat=fm, flip=sx < 0, **kw)
    if col:
        it = iter(cols); tint(o, lambda p: next(it))
    if thick: solid(o, thick, 0, even=False)
    return o

def disc_polys(r, n=24, rings=2, c=(0, 0)):
    out = []
    for j in range(rings):
        r0, r1 = r * j / rings, r * (j + 1) / rings
        for k in range(n):
            a, b = TAU * k / n, TAU * (k + 1) / n
            q = [(c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)), (c[0] + r1 * math.cos(b), c[1] + r1 * math.sin(b))]
            out.append(([(c[0], c[1])] if j == 0 else [(c[0] + r0 * math.cos(b), c[1] + r0 * math.sin(b)), (c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a))]) + q)
    return out

def ring_polys(r0, r1, n=28, c=(0, 0), a0=0.0, a1=TAU):
    out = []
    for k in range(n):
        a, b = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        out.append([(c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)), (c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)),
                    (c[0] + r1 * math.cos(b), c[1] + r1 * math.sin(b)), (c[0] + r0 * math.cos(b), c[1] + r0 * math.sin(b))])
    return out

def crescent_polys(r, d, ang, n=14, c=(0, 0)):
    """A crescent: the part of the circle of radius r that a second circle of the same size, moved d away
    from the direction `ang` (radians), leaves uncovered. Its greatest width is d."""
    ux, uy = math.cos(ang), math.sin(ang); po = math.acos(max(-1.0, min(1.0, -d / (2 * r)))); pi_ = math.acos(max(-1.0, min(1.0, d / (2 * r))))
    O = []; I = []
    for k in range(n + 1):
        f = -1 + 2 * k / n
        O.append((c[0] + r * math.cos(ang + f * po), c[1] + r * math.sin(ang + f * po)))
        I.append((c[0] - d * ux + r * math.cos(ang + f * pi_), c[1] - d * uy + r * math.sin(ang + f * pi_)))
    return [[I[k], O[k], O[k + 1], I[k + 1]] for k in range(n)]

def decal(surf, c, ex, ez, polys, into, mat='dark', lift=.008, far=1.5, name='decal', **kw):
    """Flat markings laid on a surface: polys = [[(x, z), ...], ...] (small convex polygons in the plane through
    c spanned by ex and ez) are dropped along `into` (the direction from the viewer into the surface) onto
    `surf` (a Surf) and kept `lift` off it; their faces look back along `into`."""
    c = V(c); ex = V(ex); ez = V(ez); into = V(into).normalized(); v = []; f = []; idx = {}
    def vert(q):
        k = (round(q[0], 5), round(q[1], 5))
        if k not in idx:
            o = c + ex * q[0] + ez * q[1]; h = surf.ray(o - into * far, into, 2 * far)
            if h is None: idx[k] = None
            else: idx[k] = len(v); v.append(h[0] - into * lift)
        return idx[k]
    for poly in polys:
        ids = [vert(q) for q in poly]
        if None in ids: continue
        ids = [i for n_, i in enumerate(ids) if i != ids[n_ - 1]]
        if len(ids) >= 3: f.append(ids)
    if not f: return None
    kw.setdefault('angle', 30)
    o = obj(name, v, f, mat, **kw); fix_normals(o, outward_from=c + into * 50)
    return o

# ------------------------------------------------------------------------------------------------ looking
def qlook(tag='', views=((-90, 4), (0, 8), (-38, 14)), size=(640, 480), clay=False, span=None, target=None):
    """Like figkit.quicklook, but with landscape tiles, a name tag, and clay=True for one pale colour (to judge
    the forms of dark creatures). Writes tools/art3d/_preview/_quick_SCRIPTNAME[_tag].png."""
    s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'
    sh = s.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.color_type = 'SINGLE' if clay else 'MATERIAL'; sh.single_color = (.72, .70, .66)
    sh.show_shadows = False; sh.show_object_outline = False
    s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    dg = bpy.context.evaluated_depsgraph_get(); lo = np.full(3, 1e9); hi = -lo
    for o in s.objects:
        if o.type != 'MESH': continue
        for c in o.evaluated_get(dg).bound_box:
            p = o.matrix_world @ V(c); lo = np.minimum(lo, p); hi = np.maximum(hi, p)
    w, h = size
    span = span or max(float(hi[2] - lo[2]) * 1.12, float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.06 * h / w)
    target = target or (float(hi[0] + lo[0]) / 2, float(hi[1] + lo[1]) / 2, float(hi[2] + lo[2]) / 2)
    tmp = tempfile.mkdtemp()
    shots = [_over(_shot(az, el, target, span, w, h, os.path.join(tmp, 'q.png')), (.30, .31, .34)) for az, el in views]
    scr = next((a for a in sys.argv if a.endswith('.py')), 'scene')
    out = os.path.join(PREVIEW, '_quick_%s%s.png' % (os.path.splitext(os.path.basename(scr))[0], ('_' + tag) if tag else ''))
    _save(out, np.concatenate(shots, 1)); print('QUICK', out, flush=True)
