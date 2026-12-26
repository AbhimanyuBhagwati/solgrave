"""Shared parts for the mineral props (rocks, crystals, salt, basalt).

Not a model script: props_minerals.py and the props_minerals_*.py family scripts import it. Everything here is built
on propkit and changes nothing in it.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

# ---------------------------------------------------------------- the model as a whole
def model(name, build, setup=None):
    """-> a function for run(): begin(name), setup() (palette and recipe changes), build() (the parts), finish()."""
    def make():
        begin(name)
        if setup: setup()
        build(); return finish()
    return make

def parts():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']

def world_co(o):
    """The part's vertices where they stand in the model (n,3)."""
    Mw = np.array(o.matrix_world); return get_co(o) @ Mw[:3, :3].T + Mw[:3, 3]

def all_points(objs=None):
    bpy.context.view_layer.update(); return np.concatenate([world_co(o) for o in (objs or parts())])

def footprint(objs=None):
    """-> (centre x, centre y, radius) of the smallest circle around the model seen from above (to about 1 in 1000)."""
    p = all_points(objs)[:, :2]; c = (p.min(0) + p.max(0)) / 2
    for i in range(400):
        d = p - c; k = int(np.argmax((d * d).sum(1))); c = c + d[k] * (.5 / (i + 2))
    return float(c[0]), float(c[1]), float(np.hypot(*(p - c).T).max())

def centre(objs=None):
    """Move the model so that the middle of its footprint is the origin and its lowest point is on the ground."""
    x, y, r = footprint(objs); z = float(all_points(objs)[:, 2].min()); move(objs or parts(), T(-x, -y, -z)); bpy.context.view_layer.update(); return r

def fit_radius(r=None, h=None):
    """Centre the model, then scale it evenly so that its footprint radius is r (or its height is h)."""
    r0 = centre(); s = r / r0 if r else h / float(all_points()[:, 2].max()); move(parts(), S(s)); bpy.context.view_layer.update(); return s

def dup(o):
    """A copy of a part (same shape, same paint controls)."""
    b = o.copy(); b.data = o.data.copy(); bpy.context.scene.collection.objects.link(b); return b

# ---------------------------------------------------------------- mesh tools
def triangulate(o):
    """Turn every face of the part into triangles (so that a triangle count is exact)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def decimate(o, tris):
    """Collapse the part to about `tris` triangles (Blender's Decimate modifier, applied at once). Flat areas lose
    their inner vertices first, so planes stay planes and the round parts become a few irregular facets."""
    triangulate(o); n = tris_of(o)
    if not tris or n <= tris: return o
    m = o.modifiers.new('decimate', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = tris / n; m.use_collapse_triangulate = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old); return o

def weld(o, dist=1e-4):
    """Merge vertices closer than dist."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def slice_at(o, planes):
    """Add an edge loop where each plane (point, normal) crosses the part, removing nothing: paint can only change at
    vertices, so this is where a band of colour gets its border."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=Vector(co), plane_no=Vector(no).normalized(), clear_outer=False, clear_inner=False)
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def sit(o, sink=0.):
    """Move the part down so that its lowest point is `sink` below Z=0 (nothing is cut off)."""
    co = get_co(o); co[:, 2] -= co[:, 2].min() + sink; set_co(o, co); return o

def split(o, co, no):
    """Cut the part in two along a plane -> (what lies behind the plane, what lies on the side `no` points to),
    both closed. The first is the part itself, the second a new part."""
    b = dup(o); cut(o, co, no); cut(b, co, [-x for x in no]); return o, b

def own_face(o, co, no, tol=.02):
    """Give the flat face that lies in the plane (point co, outward normal no) its own vertices, so that it can be
    tinted apart from its neighbours (paint is per vertex) -> the indices of those vertices."""
    bm = bmesh.new(); bm.from_mesh(o.data); n = Vector(no).normalized(); c = Vector(co)
    fs = [f for f in bm.faces if f.normal.dot(n) > .995 and all(abs((v.co - c).dot(n)) < tol for v in f.verts)]; fset = set(fs)
    es = [e for e in {e for f in fs for e in f.edges} if any(g not in fset for g in e.link_faces)]
    if es: bmesh.ops.split_edges(bm, edges=es)
    bm.verts.index_update(); idx = sorted({v.index for f in fs if f.is_valid for v in f.verts})
    bm.to_mesh(o.data); bm.free(); o.data.update(); return idx

def tint_face(o, co, no, rgb, tol=.05):
    """Tint the one flat face that lies in the plane (point co, outward normal no), with a hard border."""
    idx = own_face(o, co, no, tol); t = np.ones((len(o.data.vertices), 3)); t[idx] = rgb; set_tint(o, t); return o

# ---------------------------------------------------------------- stone
def stone(size=(1., 1., .8), seed=0, cuts=8, chips=14, depth=(.62, .84), chip=(.88, .96), up=.25, spread=.6, amp=.22, freq=.8, foot=.16,
          tris=240, sub=4, planes=(), mat='rock', shade='flat', M=None, **style):
    """A boulder with crisp planes: a lumpy ball (half sizes `size`), sliced by `cuts` big random planes and then by
    `chips` shallow ones, which take off the corners the big ones left; also by the given `planes` ((point, normal) in
    the stone's own space, before the foot is cut). Flat underneath, then collapsed to about `tris` triangles.
    depth / chip: how far out a plane lies, as a share of the stone's reach that way (smaller = a bigger flat).
    up, spread: how much the planes favour the upper side, and how far they tilt from upright (spread near 0: walls).
    foot: the share of the height cut off underneath, which is what gives it a broad foot (None: left round, and
    tris=None: not collapsed, for a stone that is cut up further; finish it with stone_foot()).
    It stands on Z=0 around its own middle."""
    rnd = random.Random(seed); o = ico(1., mat, sub, shade=shade, name='stone', **style); sz = np.array(size, float)
    co = get_co(o); co *= (1 + amp * fbm3(co * freq + seed * 3.7, 3, seed))[:, None]; co *= sz; set_co(o, co)
    for i in range(cuts + chips):
        n = unit(np.array([rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(up, spread)])); n = unit(n / sz)
        reach = float((get_co(o) @ n).max()); cut(o, n * reach * rnd.uniform(*(depth if i < cuts else chip)), n)
    for p, n in planes: cut(o, p, n)
    if foot is not None: stone_foot(o, foot, tris)
    if M is not None: o.matrix_world = M
    return o

def stone_foot(o, foot=.16, tris=240, mid=True):
    """Cut a stone flat underneath (the share `foot` of its height), collapse it to about `tris` triangles and stand
    it on Z=0, its middle over the origin."""
    co = get_co(o); z0, z1 = co[:, 2].min(), co[:, 2].max()
    if foot: cut(o, (0, 0, z0 + foot * (z1 - z0)), (0, 0, -1), fill=True)
    decimate(o, tris); sit(o)
    if mid:
        co = get_co(o); c = (co.min(0) + co.max(0)) / 2; co[:, 0] -= c[0]; co[:, 1] -= c[1]; set_co(o, co)
    return o

def beds(o, zs, seed=0, tilt=(.05, .03), scale=None, shift=.05, turn=3., tris=None, bites=None, off=None):
    """Split a stone into beds along parallel planes through the heights zs (tilt: the slope of the planes along X and
    Y), then set each bed a little in or out (scale, bottom first; a pair (bottom, top) tapers the bed), sideways
    (shift at random, and off: {bed: (dx, dy)}) and turned (turn, degrees), so that the bedding shows as real ledges
    and overhangs. bites: {bed: [(point, normal), ...]} cuts pieces off a bed before that.
    Each bed is a closed stone of about tris[bed] triangles. The stone itself is used up -> the beds, bottom first."""
    rnd = random.Random(seed); n = Vector((-tilt[0], -tilt[1], 1.)).normalized(); out = []; k = len(zs) + 1
    for i in range(k):
        b = dup(o)
        if i > 0: cut(b, (0, 0, zs[i - 1]), -n)
        if i < k - 1: cut(b, (0, 0, zs[i]), n)
        for p, q in (bites or {}).get(i, []): cut(b, p, q)
        s = scale[i] if scale else 1.; a = math.radians(rnd.uniform(-turn, turn)); dx, dy = rnd.uniform(-shift, shift), rnd.uniform(-shift, shift)
        ex, ey = (off or {}).get(i, (0., 0.)); co = get_co(b)
        if isinstance(s, (tuple, list)):
            z = co[:, 2]; za, zb = z.min(), z.max(); s = s[0] + (s[1] - s[0]) * np.clip((z - za) / max(zb - za, 1e-9), 0, 1)
        x, y = co[:, 0] * s, co[:, 1] * s
        co[:, 0] = x * math.cos(a) - y * math.sin(a) + dx + ex; co[:, 1] = x * math.sin(a) + y * math.cos(a) + dy + ey; set_co(b, co)
        decimate(b, tris[i] if tris else None); out.append(b)
    bpy.data.objects.remove(o, do_unlink=True); return out

# ---------------------------------------------------------------- paint by face
def unweld(o):
    """Give every face its own vertices. Paint is per vertex, so after this each face can carry its own colours with a
    hard border to its neighbours (the faces still meet exactly, so the shape stays closed to the eye)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.split_edges(bm, edges=bm.edges[:]); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def faces_of(o):
    """-> list of (vertex indices, centre (3,), normal (3,), area) for every face of the part, in the part's own space."""
    co = get_co(o); out = []
    for p in o.data.polygons:
        ids = list(p.vertices); out.append((ids, co[ids].mean(0), np.array(p.normal, float), float(p.area)))
    return out

def paint_faces(o, fn):
    """Unweld the part, then tint it face by face: fn(centre, normal, area, points (k,3)) -> one colour for the face
    or one per corner (k,3). Multiplies with the automatic paint like any tint (values above 1 brighten)."""
    unweld(o); co = get_co(o); t = np.ones((len(co), 3))
    for ids, c, n, a in faces_of(o): t[ids] = np.asarray(fn(c, n, a, co[ids]), float).reshape(-1, 3)
    set_tint(o, t); return o

# ---------------------------------------------------------------- prisms
def polygon(sides=6, flat=1., jitter=.1, seed=0, phase=None):
    """Corners (x, y) of an uneven polygon of radius about 1, anticlockwise; flat squeezes it along Y."""
    rnd = random.Random(seed); a0 = rnd.uniform(0, TAU) if phase is None else phase
    return [(math.cos(a) * q, flat * math.sin(a) * q) for a, q in ((a0 + TAU * (k + rnd.uniform(-jitter, jitter)) / sides, 1 + rnd.uniform(-jitter, jitter) * .6) for k in range(sides))]

def chamfer(poly, w):
    """Cut the corners off a polygon: each corner becomes two points, w apart along its two edges (w in the polygon's
    own units) -> twice as many corners; the short edges are the chamfers (edges 0-1, 2-3, ...)."""
    n = len(poly); out = []
    for k in range(n):
        p = np.array(poly[k]); a = np.array(poly[k - 1]) - p; b = np.array(poly[(k + 1) % n]) - p
        out += [tuple(p + a / np.linalg.norm(a) * min(w, .3 * np.linalg.norm(a))), tuple(p + b / np.linalg.norm(b) * min(w, .3 * np.linalg.norm(b)))]
    return out

def prism(poly, levels, mat, shade='flat', M=None, name='prism', **style):
    """A closed prism: the polygon `poly` (corners (x, y), anticlockwise) set at each of `levels`, bottom first:
    (z, scale) or (z, scale, (dx, dy)). Closed at both ends."""
    v = []; n = len(poly)
    for L in levels:
        z, s = L[0], L[1]; dx, dy = L[2] if len(L) > 2 else (0., 0.)
        v += [(x * s + dx, y * s + dy, z) for x, y in poly]
    f = []; ids = [list(range(i * n, (i + 1) * n)) for i in range(len(levels))]; f.append(tuple(reversed(ids[0])))
    for A, B in zip(ids, ids[1:]): f += [(A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]) for k in range(n)]
    f.append(tuple(ids[-1]))
    return mesh(v, f, mat, shade, M, name, **style)

# ---------------------------------------------------------------- towers of rings
def stack(levels, n=8, seed=0, rough=.12, freq=.8, uneven=.25, eat=(), drift=None, mat='rock', shade='flat', name='stack', **style):
    """A closed tower of uneven n-sided rings, bottom first. A level is (z, r) and then, optionally, its centre
    (dx, dy), its turn in degrees and its tilt (tx, ty: rise per unit of x and of y). Two levels at one height make a
    ledge (the upper one smaller) or an overhang (the upper one larger).
    rough, freq: every corner's radius is varied by noise that changes slowly with height, so that the facets run on
    from ring to ring. uneven: how far the corners stray from even spacing (a share of the spacing).
    eat: hollows worn into the side, each (azimuth in degrees, depth as a share of the radius, z, reach in z, width
    in degrees). drift: a function z -> (dx, dy) added to every centre."""
    rnd = random.Random(seed); da = [rnd.uniform(-uneven, uneven) * TAU / n for _ in range(n)]; v = []
    for L in levels:
        z, r = float(L[0]), float(L[1]); dx, dy = L[2] if len(L) > 2 and L[2] is not None else (0., 0.)
        ph = math.radians(L[3]) if len(L) > 3 and L[3] is not None else 0.; tx, ty = L[4] if len(L) > 4 and L[4] is not None else (0., 0.)
        if drift is not None: ex, ey = drift(z); dx += ex; dy += ey
        for k in range(n):
            a = TAU * k / n + da[k]; q = 1 + rough * float(fbm3(np.array([[1.6 * math.cos(a) + seed * 1.37, 1.6 * math.sin(a) - seed * .71, z * freq]]), 2, seed)[0])
            for az, depth, ez, reach, width in eat:
                d = (math.degrees(a + ph) - az + 180) % 360 - 180; q *= 1 - depth * math.exp(-(d / width) ** 2) * math.exp(-((z - ez) / reach) ** 2)
            x, y = r * q * math.cos(a + ph), r * q * math.sin(a + ph); v.append((dx + x, dy + y, z + tx * x + ty * y))
    ids = [list(range(i * n, (i + 1) * n)) for i in range(len(levels))]; f = [tuple(reversed(ids[0]))]
    for A, B in zip(ids, ids[1:]): f += [(A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]) for k in range(n)]
    f.append(tuple(ids[-1]))
    return mesh(v, f, mat, shade, None, name, **style)

# ---------------------------------------------------------------- flat polygons
def clip_poly(poly, m, nrm):
    """The part of a polygon (corners (x, y)) on the side of the line through m that nrm points away from."""
    out = []; m = np.asarray(m, float); nrm = np.asarray(nrm, float)
    for a, b in zip(poly, poly[1:] + poly[:1]):
        a = np.asarray(a, float); b = np.asarray(b, float); da = float((a - m) @ nrm); db = float((b - m) @ nrm)
        if da <= 0: out.append(tuple(a))
        if (da < 0 < db) or (db < 0 < da): out.append(tuple(a + (b - a) * (da / (da - db))))
    return out

def cells(sites, boundary):
    """The cell around every site (x, y): the part of the boundary polygon (anticlockwise) nearer to it than to any
    other site."""
    out = []
    for i, s in enumerate(sites):
        poly = list(boundary); s = np.asarray(s, float)
        for j, q in enumerate(sites):
            if i != j and len(poly) >= 3: q = np.asarray(q, float); poly = clip_poly(poly, (s + q) / 2, q - s)
        out.append(poly)
    return out

def inset_poly(poly, d):
    """Move every edge of a convex polygon inward by d (corners that would cross are dropped)."""
    c = np.mean(np.asarray(poly, float), 0); out = [tuple(p) for p in poly]
    for a, b in zip(poly, poly[1:] + poly[:1]):
        a = np.asarray(a, float); b = np.asarray(b, float); e = b - a; L = float(np.linalg.norm(e))
        if L < 1e-9: continue
        nrm = np.array((e[1], -e[0])) / L                    # outward, for an anticlockwise polygon
        out = clip_poly(out, a - nrm * d, nrm)
        if len(out) < 3: return []
    return out

def tidy_poly(poly, tol=.04):
    """Drop corners that sit closer than tol to the one before."""
    out = []
    for p in poly:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol: out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol: out.pop()
    return out

# ---------------------------------------------------------------- beds laid one on another
def slab(z0, z1, r0, r1=None, at=(0., 0.), n=7, seed=0, flat=1., jitter=.22, chips=1, chip=(.86, .95), rise=(-.1, .9), tilt=2., lap=.02,
         turn=None, bites=(), mat='rock', name='slab', **style):
    """One bed of stone: an uneven n-sided block from height z0 to z1, r0 wide at the bottom and r1 at the top, centred
    over `at`. chips: corners knocked off by flat cuts (chip: how deep, as a share of the reach; rise: how far the
    cuts look up or down). tilt: degrees it lies askew. lap: how far it reaches into the beds above and below, so that
    askew beds leave no gap. bites: (azimuth in degrees, share of the reach left) flat faces cut into its side.
    Closed all round."""
    rnd = random.Random(seed); r1 = r0 if r1 is None else r1; poly = polygon(n, flat, jitter, seed, phase=None if turn is None else math.radians(turn))
    zc = (z0 + z1) / 2; h = (z1 - z0) / 2 + lap; o = prism(poly, [(-h, r0), (h, r1)], mat, 'flat', name=name, **style)
    def reach(nrm): return float((get_co(o) @ nrm).max())
    for az, keep in bites:
        nrm = np.array((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.)); cut(o, nrm * reach(nrm) * keep, nrm)
    for i in range(chips):
        a = rnd.uniform(0, TAU); nrm = unit(np.array((math.cos(a), math.sin(a), rnd.uniform(*rise)))); cut(o, nrm * reach(nrm) * rnd.uniform(*chip), nrm)
    o.matrix_world = T(at[0], at[1], zc) @ R(rnd.uniform(-tilt, tilt), 'X') @ R(rnd.uniform(-tilt, tilt), 'Y'); apply(o)
    return o

# ---------------------------------------------------------------- pillars carved by weather
def carved(prof, n=36, step=.09, seed=0, rough=.12, freq=.6, fine=.03, eat=(), drift=None, chips=6, chip=(.90, .97), rise=(-.2, 1.), planes=(), tris=240,
           mat='rock', name='carved', **style):
    """A weathered pillar as one closed skin: the profile `prof` ((z, r) points, bottom first; the radius runs straight
    between them) turned round its axis at fine steps, made uneven (rough, freq: big lumps; fine: small ones; eat and
    drift as in stack()), a few corners taken off by flat cuts (chips, chip, rise; and the given planes), and then
    collapsed to about `tris` triangles, which leaves irregular facets instead of rings. Flat underneath."""
    zp = [float(p[0]) for p in prof]; rp = [float(p[1]) for p in prof]; zs = sorted(set(list(np.arange(zp[0], zp[-1], step)) + zp))
    zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i - 1] > 1e-6]
    o = stack([(z, float(np.interp(z, zp, rp))) for z in zs], n=n, seed=seed, rough=rough, freq=freq, uneven=0., eat=eat, drift=drift, mat=mat, name=name, **style)
    co = get_co(o); axis = np.zeros_like(co)
    if drift is not None: axis[:, :2] = np.array([drift(z) for z in co[:, 2]])
    q = 1 + fine * fbm3(co * 2.6 + seed * 5.1, 2, seed + 3); co[:, :2] = axis[:, :2] + (co[:, :2] - axis[:, :2]) * q[:, None]; co[:, 2] = np.maximum(co[:, 2], zp[0]); set_co(o, co)
    rnd = random.Random(seed * 3 + 11)
    for i in range(chips):
        a = rnd.uniform(0, TAU); nrm = unit(np.array((math.cos(a), math.sin(a), rnd.uniform(*rise)))); reach = float((get_co(o) @ nrm).max()); cut(o, nrm * reach * rnd.uniform(*chip), nrm)
    for p, nrm in planes: cut(o, p, nrm)
    decimate(o, tris); return o
