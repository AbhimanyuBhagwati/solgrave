"""Parts shared by the four landmark scripts props_lm_orchards / hollowmere / spires / glasswaste.

Everything here is built on propkit and follows its rules: closed solids with outward faces, stone made of blocks,
colour variation through tint. Nothing here writes a file; a landmark script calls begin(), these, then finish().

  sweep_blocks   a course of blocks with a moulded cross-section (steps, plinths, entablatures, cornices, rings)
  ring_frames, poly_frames, square_frames     where the blocks of such a course go: round, or with sharp corners
  chain_blocks   separate blocks strung along a curve (dome ribs, arches, lintels), dark open joints between them
  wedge_arch     an arch whose wedge stones run out to a square frame, like rays
  column_lite    the kit's column() at a third of the triangles
  limb, on_limb  one tree limb as a wandering path, for limbs_mesh()
  sun_disc       a small gold sun: a boss and a ring of rays, standing proud of a surface
  lamp           a hanging lantern: chain, dark cage, a small glowing body
  tint_fn        tint a part by a function of where its vertices are in the world
  panel_fn, wall_slits, recess     masonry with narrow openings sunk into it
  plates_keep    the kit's plates() with plates left out (a broken roof)
  lumps          small flattened lumps (moss, petals, rubble) on given points
  spline         a smooth curve through control points (roots, ropes)
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *


# ---------------------------------------------------------------- paint helpers
def world_co(o):
    Mw = np.array(o.matrix_world); return get_co(o) @ Mw[:3, :3].T + Mw[:3, 3]

def tint_fn(o, fn):
    """Multiply the tint of a part (or each of a list of parts) by fn(points (n,3) in the world) -> (n,3) or (n,)."""
    for x in (o if isinstance(o, (list, tuple)) else [o]):
        if x is None: continue
        t = np.asarray(fn(world_co(x)), float)
        if t.ndim == 1: t = np.repeat(t[:, None], 3, 1)
        set_tint(x, t)
    return o

def mix3(a, b, t):
    """Blend two colours (3,) by t (n,) -> (n,3)."""
    t = np.asarray(t, float)[:, None]; return np.asarray(a, float)[None, :] * (1 - t) + np.asarray(b, float)[None, :] * t

def scene_parts():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']

def report(limit_r=4.95, top=6):
    """Print which parts reach farthest from the axis, which lie lowest and the triangles per material: call it
    just before finish() while shaping a model."""
    bpy.context.view_layer.update(); rows = []; tri = {}
    for o in scene_parts():
        if not len(o.data.vertices): continue
        co = world_co(o); m = o.data.materials[0].name if o.data.materials else '-'
        rows.append((float(np.hypot(co[:, 0], co[:, 1]).max()), float(co[:, 2].min()), float(co[:, 2].max()), o.name, m)); tri[m] = tri.get(m, 0) + tris_of(o)
    for rr, z0, z1, nm, m in sorted(rows, reverse=True)[:top]: print('NOTE   reach %.2f  z %.2f..%.2f  %s (%s)%s' % (rr, z0, z1, nm, m, '  TOO FAR' if rr > limit_r else ''), flush=True)
    for rr, z0, z1, nm, m in sorted(rows, key=lambda x: x[1])[:3]:
        if z0 < -1e-4: print('NOTE   below the ground: %.3f  %s (%s)' % (z0, nm, m), flush=True)
    print('NOTE   triangles (before modifiers): ' + '  '.join('%s %d' % kv for kv in sorted(tri.items(), key=lambda kv: -kv[1])), flush=True)


# ---------------------------------------------------------------- courses of moulded blocks
def _prof_normals(prof, closed):
    """Outward normal at every profile point (mitred), for a profile that runs up the outside and inward over the top."""
    m = len(prof); cnt = m if closed else m - 1; segn = []
    for i in range(cnt):
        (r0, z0), (r1, z1) = prof[i], prof[(i + 1) % m]; dr, dz = r1 - r0, z1 - z0; l = math.hypot(dr, dz) or 1.
        segn.append((dz / l, -dr / l))
    out = []
    for i in range(m):
        a = segn[(i - 1) % cnt] if (closed or i > 0) else None
        b = segn[i] if (closed or i < m - 1) else None
        if a is None: n = b
        elif b is None: n = a
        else:
            sx, sz = a[0] + b[0], a[1] + b[1]; l = math.hypot(sx, sz)
            if l < 1e-6: n = a
            else:
                sx, sz = sx / l, sz / l; c = max(sx * a[0] + sz * a[1], .5); n = (sx / c, sz / c)
        out.append(n)
    return out

def sweep_blocks(prof, blocks, mat='stone', closed=False, gap=.035, depth=.05, bulge=.012, tintvar=.10, ptint=None, jtint=.62,
                 chip=0., seed=0, name='course', **style):
    """A course of blocks, each with the cross-section prof = [(r, z), ...], laid end to end.
    prof runs like a lathe profile: up the outside, then inward over the top (closed=True: on down the inside and
    back along the bottom to the first point). Leave out what can never be seen (the bed a course lies on).
    blocks: [(frames, end0, end1), ...] from ring_frames() or poly_frames(). A frame (ox, oy, ex, ey) puts the profile
    point (r, z) at (ox + r * ex, oy + r * ey, z); a block runs through its frames in order (anticlockwise seen from
    above, so that the profile's outside faces outward). The ends: 'joint' = a sloping joint side down to a line the
    neighbour shares (the joints of masonry()), 'hard' = the face stops on the frame (a sharp corner shared with the
    next block), 'cap' = a flat end face (closed profiles only; chip > 0 breaks it roughly).
    ptint: a tint per profile point (a number or rgb) for weathering; jtint: the tint of the joint lines.
    Triangles per block: 2 * segments * (frames - 1) + 4 * segments for two joints."""
    rnd = random.Random(seed); m = len(prof); nrm = _prof_normals(prof, closed); q = m if closed else m - 1
    pt = [(1., 1., 1.)] * m if ptint is None else [((t, t, t) if not hasattr(t, '__len__') else tuple(t)) for t in ptint]
    jt = (jtint,) * 3 if not hasattr(jtint, '__len__') else tuple(jtint)
    V, F, TINT = [], [], []
    at = lambda fr, r, z: Vector((fr[0] + r * fr[2], fr[1] + r * fr[3], z))
    joint = [(prof[i][0] - nrm[i][0] * depth, prof[i][1] - nrm[i][1] * depth) for i in range(m)]
    for frames, e0, e1 in blocks:
        b = 0. if 'hard' in (e0, e1) else rnd.uniform(-bulge, bulge); k = len(frames) - 1
        tv = 1 - tintvar * rnd.random(); w = rnd.uniform(-.025, .025); tc = (tv * (1 + w), tv, tv * (1 - w))
        face = [(prof[i][0] + nrm[i][0] * b, prof[i][1] + nrm[i][1] * b) for i in range(m)]
        raw = [[at(frames[s], *face[i]) for i in range(m)] for s in range(k + 1)]; rows = [list(r) for r in raw]
        for s, e, t in ((0, e0, 1), (k, e1, k - 1)):
            if e == 'joint': rows[s] = [p + (n_ - p) * min(.45, gap / 2 / max((n_ - p).length, 1e-6)) for p, n_ in zip(raw[s], raw[t])]
            elif e == 'cap' and chip: rows[s] = [p + (n_ - p).normalized() * rnd.uniform(0, chip) for p, n_ in zip(raw[s], raw[t])]
        base = len(V); idx = lambda s, i: base + s * m + (i % m)
        for row in rows:
            V += row; TINT += [tuple(c * p for c, p in zip(tc, pt[i])) for i in range(m)]
        for s in range(k):
            for i in range(q): F.append((idx(s, i), idx(s + 1, i), idx(s + 1, i + 1), idx(s, i + 1)))
        for s, e, fr in ((0, e0, frames[0]), (k, e1, frames[-1])):
            if e == 'joint':
                jb = len(V); V += [at(fr, *joint[i]) for i in range(m)]; TINT += [tuple(c * j for c, j in zip(tc, jt))] * m
                J = lambda i: jb + (i % m)
                for i in range(q):
                    F.append((J(i), idx(0, i), idx(0, i + 1), J(i + 1)) if s == 0 else (idx(k, i), J(i), J(i + 1), idx(k, i + 1)))
            elif e == 'cap' and closed:
                F.append(tuple(idx(0, i) for i in range(m)) if s == 0 else tuple(idx(k, i) for i in reversed(range(m))))
    o = mesh(V, F, mat, 'auto', None, name, **style); set_tint(o, np.array(TINT)); return o

def ring_frames(n, a0=0., a1=360., useg=1, jitter=.15, seed=0, centre=(0, 0), keep=None, ends='cap'):
    """Frames for sweep_blocks(): n blocks round a circle (profile r = the radius), or along the arc a0..a1 degrees.
    useg: straight pieces per block. keep(k) -> False leaves block k out; its neighbours then end in `ends`."""
    rnd = random.Random(seed); wrap = abs((a1 - a0) - 360) < 1e-6
    b = [a0 + (a1 - a0) * (k + (rnd.uniform(-.5, .5) * jitter if (0 < k < n or wrap) else 0)) / n for k in range(n + 1)]
    if wrap: b[n] = b[0] + 360
    fr = lambda a: (centre[0], centre[1], math.cos(math.radians(a)), math.sin(math.radians(a))); out = []
    for k in range(n):
        if keep and not keep(k): continue
        h0 = (wrap or k > 0) and (not keep or keep((k - 1) % n)); h1 = (wrap or k < n - 1) and (not keep or keep((k + 1) % n))
        out.append(([fr(lerp(b[k], b[k + 1], s / useg)) for s in range(useg + 1)], 'joint' if h0 else ends, 'joint' if h1 else ends))
    return out

def poly_frames(corners, per_side, jitter=.15, seed=0, closed=True, ends='cap'):
    """Frames for sweep_blocks() along straight sides with sharp corners. corners: one frame (ox, oy, ex, ey) per
    corner, anticlockwise seen from above; per_side: blocks on each side (a number or a list)."""
    rnd = random.Random(seed); out = []; nc = len(corners); sides = nc if closed else nc - 1
    for c in range(sides):
        A, B = corners[c], corners[(c + 1) % nc]; n = per_side if isinstance(per_side, int) else per_side[c]
        ts = [(k + (rnd.uniform(-.5, .5) * jitter if 0 < k < n else 0)) / n for k in range(n + 1)]
        f = lambda t: tuple(lerp(A[i], B[i], t) for i in range(4))
        for k in range(n):
            e0 = 'joint' if k > 0 else ('hard' if (closed or c > 0) else ends); e1 = 'joint' if k < n - 1 else ('hard' if (closed or c < sides - 1) else ends)
            out.append(([f(ts[k]), f(ts[k + 1])], e0, e1))
    return out

def square_frames(per_side, jitter=.15, seed=0, centre=(0, 0), turn=0.):
    """Frames for a square course: the profile's r is the half width. turn: degrees."""
    c = [polar(math.sqrt(2), a + turn) for a in (225, 315, 45, 135)]
    return poly_frames([(centre[0], centre[1], p.x, p.y) for p in c], per_side, jitter, seed)


# ---------------------------------------------------------------- separate blocks along a curve
def chain_blocks(path, n, w, h, mat='stone', gap=.03, keep=None, broken=(), tintvar=.10, seed=0, t0=0., t1=1., taper=None, name='chain', **style):
    """n separate blocks strung along path(t) -> (point, tangent, normal), t from t0 to t1: each w wide (across) and h
    deep (along the normal), with open joints `gap` wide that the paint darkens. keep: the indices to make.
    broken: indices whose far end is a rough diagonal break. taper(t) -> a factor on w and h. One part."""
    rnd = random.Random(seed); V, F, TINT = [], [], []
    def corners(t, shift):
        p, tan, nor = path(t); p, tan, nor = Vector(p), Vector(tan).normalized(), Vector(nor).normalized()
        nor = (nor - tan * nor.dot(tan)).normalized(); b = nor.cross(tan); s = taper(t) if taper else 1.
        p = p + tan * shift; x, y = b * (w * s / 2), nor * (h * s / 2)
        return [p - x - y, p + x - y, p + x + y, p - x + y], tan
    for i in range(n):
        if keep is not None and i not in keep: continue
        ta, tb = lerp(t0, t1, i / n), lerp(t0, t1, (i + 1) / n)
        c0, _ = corners(ta, gap / 2); c1, tan = corners(tb, -gap / 2)
        if i in broken:
            ln = (c1[0] - c0[0]).length; c1 = [p - tan * rnd.uniform(.05, .55) * ln for p in c1]
        tv = 1 - tintvar * rnd.random(); wv = rnd.uniform(-.025, .025); base = len(V); V += c0 + c1
        TINT += [(tv * (1 + wv), tv, tv * (1 - wv))] * 8
        F += [tuple(base + j for j in q) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    if not V: return None
    o = mesh(V, F, mat, 'flat', None, name, **style); set_tint(o, np.array(TINT)); return o

def arc_path(centre, r, a0, a1, axis_u, axis_v):
    """A circular arc for chain_blocks(): the point at angle a (degrees) is centre + r * (cos a * axis_u + sin a * axis_v).
    The normal points away from the centre."""
    c, u, v = Vector(centre), Vector(axis_u).normalized(), Vector(axis_v).normalized()
    def path(t):
        a = math.radians(lerp(a0, a1, t)); out = u * math.cos(a) + v * math.sin(a); tan = (-u * math.sin(a) + v * math.cos(a)) * (1 if a1 >= a0 else -1)
        return c + out * r, tan, out
    return path

def wedge_arch(r, half, top, depth, n=7, mat='stone', gap=.03, key=.05, tintvar=.10, seed=0, M=None, name='arch', **style):
    """A round arch in the local XZ plane, springing from Z = 0 at X = -r and +r, whose n wedge stones run out to the
    square frame X = -half..half, Z = 0..top, like rays. depth: the wall's thickness along Y (centred). key: how far
    the keystone stands proud. One part, every stone a closed solid."""
    rnd = random.Random(seed); V, F, TINT = [], [], []
    def out(a):                                              # where the ray at angle a leaves the frame
        c, s = math.cos(a), math.sin(a); t = min(half / max(abs(c), 1e-9), top / max(s, 1e-9)); return (c * t, s * t)
    corner = math.atan2(top, half)
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n; g = gap / 2
        # the outline, anticlockwise seen from the front (-Y): along the inside of the arch from a1 back to a0, then round the outside
        pts = [(r * math.cos(a1 - g / r), r * math.sin(a1 - g / r)), (r * math.cos(a0 + g / r), r * math.sin(a0 + g / r))]
        o0, o1 = out(a0), out(a1); l0, l1 = math.hypot(*o0), math.hypot(*o1)
        pts.append(out(a0 + g / l0))
        for ca in (corner, math.pi - corner):
            if a0 + 1e-6 < ca < a1 - 1e-6: pts.append((half if ca < math.pi / 2 else -half, top))
        pts.append(out(a1 - g / l1))
        if i == 0: pts[1] = (r, 0.); pts[2] = (half, 0.)
        if i == n - 1: pts[0] = (-r, 0.); pts[-1] = (-half, 0.)
        d = depth / 2 + (key if (n % 2 and i == n // 2) else 0) + rnd.uniform(-.008, .008); k = len(pts); base = len(V)
        V += [(x, -d, z) for x, z in pts] + [(x, d, z) for x, z in pts]
        tv = 1 - tintvar * rnd.random(); TINT += [(tv, tv, tv)] * (2 * k)
        F.append(tuple(base + j for j in range(k))); F.append(tuple(base + k + j for j in reversed(range(k))))
        for j in range(k):
            j2 = (j + 1) % k; F.append((base + j2, base + j, base + k + j, base + k + j2))
    o = mesh(V, F, mat, 'flat', M, name, **style); set_tint(o, np.array(TINT)); return o


# ---------------------------------------------------------------- building parts
def column_lite(r, h, mat='stone', flutes=8, entasis=.12, M=None, **kw):
    """The kit's column() with fewer triangles (about 240): square plinth, torus, fluted shaft, capital, abacus."""
    I = M if M is not None else Matrix.Identity(4); out = []; seg = flutes * 2 if flutes else 12; bh = r * .58; ch = r * .7; z1 = h - ch
    out.append(box(r * 2.5, r * 2.5, r * .28, mat, M=I, **kw))
    out.append(lathe([(r * 1.2, r * .28), (r * 1.25, r * .42), (r * 1.0, bh)], mat, 12, cap=(False, False), M=I, **kw))
    n = 3; prof = [(r * (1 - entasis * (i / n) ** 1.6), lerp(bh, z1, i / n)) for i in range(n + 1)]
    out.append(lathe(prof, mat, seg, flute=(flutes, .13) if flutes else None, cap=(False, False), M=I, name='shaft', **kw))
    out.append(lathe([(r * .86, z1), (r * 1.0, z1 + ch * .22), (r * .92, z1 + ch * .34), (r * 1.27, z1 + ch * .72)], mat, 12, cap=(False, False), M=I, **kw))
    out.append(box(r * 2.7, r * 2.7, ch * .28, mat, M=I @ T(0, 0, z1 + ch * .72), **kw))
    return out

def sun_disc(r, mat='trim', rays=8, ray=.55, thick=.035, seg=None, dome=.5, M=None, name='sun', **style):
    """A small sun lying in the local XY plane and facing +Z: a round boss (radius r, `thick` proud of the surface, a
    little domed) and `rays` short pointed rays round it, reaching r * (1 + ray). The back is left open: set it
    against a surface. rays=0: the boss alone."""
    seg = seg or max(8, rays * 2); V = [(0, 0, thick * (1 + dome))]; F = []
    for k in range(seg):
        a = TAU * k / seg; V += [(r * .8 * math.cos(a), r * .8 * math.sin(a), thick), (r * math.cos(a), r * math.sin(a), thick * .55), (r * math.cos(a), r * math.sin(a), 0)]
    for k in range(seg):
        a = 1 + 3 * k; b = 1 + 3 * ((k + 1) % seg); F += [(0, a, b), (a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
    for k in range(rays):
        a = TAU * (k + .5) / rays; w = TAU / rays * .22; r0 = r * 1.16; r1 = r * (1 + ray); b = len(V); t = thick * .6
        V += [(r0 * math.cos(a - w), r0 * math.sin(a - w), 0), (r0 * math.cos(a + w), r0 * math.sin(a + w), 0), (r1 * math.cos(a), r1 * math.sin(a), 0),
              ((r0 + .15 * (r1 - r0)) * math.cos(a), (r0 + .15 * (r1 - r0)) * math.sin(a), t)]
        F += [(b + 1, b, b + 3), (b + 2, b + 1, b + 3), (b, b + 2, b + 3)]
    return mesh(V, F, mat, 'auto', M, name, **style)

def lamp(p, drop=.45, size=.2, M=None, glow_mat='glow'):
    """A lantern hanging from the point p on a chain `drop` long: a dark cap and foot, a small glowing body
    (1.7 * size tall in all)."""
    I = (M if M is not None else Matrix.Identity(4)) @ T(*p); s = size; zb = -drop - 1.71 * s; z1 = zb + .32 * s; z2 = z1 + 1.03 * s; out = []
    out.append(lathe([(0, zb), (s * .3, zb + .22 * s), (s * .36, zb + .34 * s)], 'dark', 6, cap=(False, False), M=I, name='lamp-foot'))
    out.append(lathe([(s * .3, z1), (s * .5, z1 + .55 * s), (s * .36, z1 + 1.05 * s)], glow_mat, 6, cap=(True, True), M=I, name='lamp-light', occlude=False))
    out.append(lathe([(s * .62, z2), (s * .62, z2 + .08 * s), (s * .16, z2 + .36 * s)], 'dark', 6, cap=(True, True), M=I, name='lamp-cap'))
    out.append(box(.035, .035, drop, 'dark', M=I @ T(0, 0, -drop)))
    return out

def panel_fn(fn, u0, u1, v0=0., v1=1.):
    """A rectangle of a masonry surface as a surface of its own: for walls built round openings."""
    return lambda u, v: fn(lerp(u0, u1, u), lerp(v0, v1, v))

def recess(fn, u0, u1, v0, v1, deep=.28, mat='stone', dark=.38, lip=.045, name='slit'):
    """An opening sunk into the surface fn between u0..u1 and v0..v1: jambs, sill, head and a dark back, all facing out."""
    P = lambda u, v, d: Vector(fn(u, v)[0]) - Vector(fn(u, v)[1]).normalized() * d
    V = [P(u0, v0, lip), P(u1, v0, lip), P(u1, v1, lip), P(u0, v1, lip), P(u0, v0, deep), P(u1, v0, deep), P(u1, v1, deep), P(u0, v1, deep)]
    F = [(4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
    return mesh(V, F, mat, 'flat', None, name, tint=np.array([[.72] * 3] * 4 + [[dark] * 3] * 4), edge=0.)

def wall_slits(fn, vs, cols, slits=(), mat='stone', deep=.28, seed=0, dark=.38, wrap=False, **kw):
    """masonry() on the surface fn(u, v) with narrow openings. vs: the v boundaries of the courses; cols: blocks per
    course; slits: [(course, u0, u1), ...], each one course high and sunk `deep` into the wall. wrap=True for a round tower. Returns the parts."""
    out = []; by = {}; n = len(vs) - 1; j = 0; k = 0
    for row, u0, u1 in slits: by.setdefault(row, []).append((u0, u1))
    while j < n:
        if j in by:
            cuts = sorted(by[j]); edges = [0.] + [x for c in cuts for x in c] + [1.]
            for a, b in zip(edges[0::2], edges[1::2]):
                out += masonry(panel_fn(fn, a, b, vs[j], vs[j + 1]), 1, max(1, round(cols * (b - a))), mat, seed=seed + 17 * k, **kw); k += 1
            for u0, u1 in cuts: out.append(recess(fn, u0, u1, vs[j], vs[j + 1], deep, mat, dark))
            j += 1
        else:
            j2 = j
            while j2 < n and j2 not in by: j2 += 1
            sub = [(v - vs[j]) / (vs[j2] - vs[j]) for v in vs[j:j2 + 1]]
            out += masonry(panel_fn(fn, 0., 1., vs[j], vs[j2]), sub, cols, mat, seed=seed + 17 * k, wrap=wrap, **kw); k += 1; j = j2
    return out

def plates_keep(fn, rows, cols, mat='roof', keep=None, overlap=.35, lift=.05, jitter=.18, tintvar=.16, seed=0, thick=0., name='plates', **style):
    """The kit's plates() for a roof with holes: keep(row, u, v) -> False leaves a plate out (u, v: its middle).
    No backing: lay the plates on a deck of your own (closed boards), which also gives the roof its underside."""
    rnd = random.Random(seed); V, F, TINT = [], [], []
    for j in range(rows):
        n = cols if isinstance(cols, int) else cols[j]; v0 = j / rows; v1 = min(1., (j + 1 + overlap) / rows); off = rnd.random()
        for i in range(-1, n):
            u0 = (i + off + rnd.uniform(-jitter, jitter) * .5) / n; u1 = u0 + 1 / n * rnd.uniform(.94, 1.04); u0, u1 = max(u0, 0.), min(u1, 1.)
            lf = lift * rnd.uniform(.7, 1.3); tv = 1 - tintvar * rnd.random(); w = rnd.uniform(-.03, .03)
            if u1 - u0 < .2 / n or (keep and not keep(j, (u0 + u1) / 2, (j + .5) / rows)): continue
            def P(u, v, d):
                p, nn = fn(u, v); return Vector(p) + Vector(nn).normalized() * d
            b = len(V); V += [P(u0, v0, lf), P(u1, v0, lf), P(u1, v1, .004), P(u0, v1, .004)]; F.append((b, b + 1, b + 2, b + 3))
            tc = (tv * (1 + w), tv, tv * (1 - w)); TINT += [tuple(c * .92 for c in tc)] * 2 + [tc] * 2
            if thick:
                V += [P(u0, v0, lf - thick), P(u1, v0, lf - thick)]; F.append((b + 4, b + 5, b + 1, b)); TINT += [tuple(c * .6 for c in tc)] * 2
    if not V: return None
    o = mesh(V, F, mat, 'flat', None, name, **style); set_tint(o, np.array(TINT)); return o

def lumps(points, r, mat='moss', seed=0, flat=.4, sub=1, vary=.4, sink=0., **style):
    """A small flattened lump at each point (20 triangles at sub=1), its underside flat on the point's height (or
    `sink` below it): moss cushions, drifts of petals, rubble. Returns the parts."""
    rnd = random.Random(seed); out = []
    for p in points:
        q = r * rnd.uniform(1 - vary, 1 + vary)
        o = ico(q, mat, sub, scale=(rnd.uniform(.85, 1.25), rnd.uniform(.85, 1.25), flat), jitter=.18, seed=rnd.randrange(9999), shade='auto', name='lump', **style)
        co = get_co(o); co[:, 2] = np.where(co[:, 2] < 0, co[:, 2] * .15, co[:, 2]); co[:, 2] -= co[:, 2].min() + sink; set_co(o, co)
        o.matrix_world = T(p[0], p[1], p[2]) @ R(rnd.uniform(0, 360)); out.append(o)
    return out

def spline(ctrl, n):
    """n + 1 points on a smooth curve (Catmull-Rom) through the control points; each control point may carry extra
    numbers after x, y, z (a radius), which are carried along."""
    P = [np.asarray(c, float) for c in ctrl]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; m = len(ctrl) - 1; out = []
    for k in range(n + 1):
        x = k / n * m; i = min(int(x), m - 1); t = x - i; p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


# ---------------------------------------------------------------- trees
def limb(p, d, length, r0, r1, n, bend=.1, pull=(0, 0, 0), rnd=None, level=1, straight=0):
    """One limb for limbs_mesh(): from p in direction d, `length` long in n pieces, radius r0 to r1. bend: how much it
    wanders; pull: a steady drift, e.g. (0, 0, .15) curls it upward; straight: pieces that keep the first direction."""
    rnd = rnd or random.Random(0); pts, rad = [Vector(p)], [r0]; d = Vector(d).normalized()
    for i in range(1, n + 1):
        if i > straight: d = (d + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * bend + Vector(pull)).normalized()
        pts.append(pts[-1] + d * (length / n)); rad.append(r0 + (r1 - r0) * (i / n) ** .85)
    return dict(pts=pts, rad=rad, level=level, tip=True)

def on_limb(L, t):
    """Point, direction and radius at the share t (0..1) of a limb."""
    x = t * (len(L['pts']) - 1); i = min(int(x), len(L['pts']) - 2); f = x - i
    return L['pts'][i].lerp(L['pts'][i + 1], f), (L['pts'][i + 1] - L['pts'][i]).normalized(), lerp(L['rad'][i], L['rad'][i + 1], f)

def sph(az, el):
    """Unit vector at azimuth az (degrees from +X toward +Y) and elevation el (degrees above the ground)."""
    a, e = math.radians(az), math.radians(el); return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


# ---------------------------------------------------------------- the sun of the Last Lit Lands: a ring with short rays
def sun_ring(r, M=None, mat='trim', heart='stone_dark', rays=8, seg=20, thick=.03, inner=.72, name='sun'):
    """The sun as the ruins and the standing stones carry it: a gold ring (inner * r .. r) with short rays, every other
    one longer, lying in the local XY plane and facing +Z, `thick` proud of the surface it is set against (the back is
    open). heart: the material of the disc inside the ring (None: the surface behind shows). Reaches 1.95 * r."""
    V, F = [], []; r0 = r * inner; t = thick; pol = lambda q, a, z: (q * math.cos(a), q * math.sin(a), z)
    def slab(top):                                            # a flat piece: its top face and the walls down to the surface
        b = len(V); k = len(top); V.extend([pol(q, a, t) for q, a in top] + [pol(q, a, 0.) for q, a in top])
        F.append(tuple(range(b, b + k))); F.extend((b + i, b + k + i, b + k + (i + 1) % k, b + (i + 1) % k) for i in range(k))
    for i in range(seg):
        a0, a1 = TAU * i / seg, TAU * (i + 1) / seg; b = len(V)
        V.extend([pol(r0, a0, t), pol(r, a0, t), pol(r, a1, t), pol(r0, a1, t), pol(r0, a0, 0.), pol(r, a0, 0.), pol(r, a1, 0.), pol(r0, a1, 0.)])
        F.extend([(b, b + 1, b + 2, b + 3), (b + 1, b + 5, b + 6, b + 2), (b, b + 3, b + 7, b + 4)])
    for i in range(rays):
        a = TAU * (i + .5) / rays; ra, rb = r * 1.3, r * (1.95 if i % 2 else 1.65)
        slab([(ra, a - .13), (rb, a - .035), (rb, a + .035), (ra, a + .13)])
    out = [mesh(V, F, mat, 'flat', M, name, ao=.4)]
    if heart:
        hv = [(0, 0, t * .7)] + [pol(r0 * 1.02, TAU * i / seg, t * .55) for i in range(seg)]
        out.append(mesh(hv, [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)], heart, 'auto', M, name + '-heart', ao=.4))
    return out


# ---------------------------------------------------------------- convex solids: broken glass, split stone
# A solid is a list of faces [(polygon, tag), ...]; a polygon is a list of points (numpy, anticlockwise seen from
# outside). Cutting with a plane keeps it convex and closed, so every piece of a shattered thing is a closed solid.
_EPS = 1e-7

def _pclip(poly, p, n):
    """The part of a convex polygon on the side of the plane (p, n) that n points away from, and the points on the plane."""
    d = [float(np.dot(q - p, n)) for q in poly]; out, on = [], []; k = len(poly)
    for i in range(k):
        a, b, da, db = poly[i], poly[(i + 1) % k], d[i], d[(i + 1) % k]
        if da <= _EPS:
            out.append(a)
            if da >= -_EPS: on.append(a)
        if (da < -_EPS and db > _EPS) or (da > _EPS and db < -_EPS):
            x = a + (b - a) * (da / (da - db)); out.append(x); on.append(x)
    return out, on

def poly_normal(poly):
    """Normal of a polygon, its length twice the area."""
    n = np.zeros(3)
    for i in range(len(poly)): n += np.cross(poly[i], poly[(i + 1) % len(poly)])
    return n

def solid_box(lo, hi, tag='box'):
    x0, y0, z0 = lo; x1, y1, z1 = hi; P = lambda *c: np.array(c, float)
    c = [P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0), P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]
    return [([c[i] for i in q], tag) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]

def solid_clip(solid, p, n, tag='break'):
    """Cut a convex solid with the plane through p: what lies on the side n points to is removed and the cut is closed
    with a face tagged `tag`. -> the solid, or None if nothing is left of it."""
    p = np.asarray(p, float); n = unit(np.asarray(n, float)); out, on = [], []; flush = False
    for poly, tg in solid:
        q, c = _pclip(poly, p, n)
        if len(q) < 3 or np.linalg.norm(poly_normal(q)) < 1e-9: on += c; continue
        if len(c) == len(q):                                  # this face lies in the plane
            if float(np.dot(poly_normal(q), n)) > 0: out.append((q, tg)); flush = True
            continue
        out.append((q, tg)); on += c
    if not out or (flush and len(out) == 1): return None
    if not flush and len(on) >= 3:
        c0 = np.mean(on, 0); u = unit(np.cross(n, (1., 0, 0) if abs(n[0]) < .9 else (0, 1., 0))); v = np.cross(n, u); cap = []
        for i in np.argsort([math.atan2(float(np.dot(q - c0, v)), float(np.dot(q - c0, u))) for q in on]):
            if not cap or np.linalg.norm(on[i] - cap[-1]) > 1e-5: cap.append(on[i])
        if len(cap) > 1 and np.linalg.norm(cap[0] - cap[-1]) < 1e-5: cap.pop()
        if len(cap) >= 3: out.append((cap, tag))
    return out

def solid_split(solid, p, n, tag='break'):
    """-> (the part n points away from, the part n points to); either may be None."""
    return solid_clip(solid, p, n, tag), solid_clip(solid, p, -np.asarray(n, float), tag)

def solid_points(solid):
    return np.array([q for poly, _ in solid for q in poly])

def solid_volume(solid, centroid=False):
    """Volume (positive when every face looks outward); with centroid=True -> (volume, centre of mass)."""
    o = solid_points(solid).mean(0); V = 0.; C = np.zeros(3)
    for poly, _ in solid:
        a = poly[0] - o
        for i in range(1, len(poly) - 1):
            b, c = poly[i] - o, poly[i + 1] - o; v = float(np.dot(a, np.cross(b, c))) / 6; V += v; C += v * (a + b + c) / 4
    return (V, (o + C / V) if abs(V) > 1e-12 else o) if centroid else V

def solid_move(solid, M):
    A = np.array(M); return [([A[:3, :3] @ q + A[:3, 3] for q in poly], tg) for poly, tg in solid]

def shatter(solid, n, seed=0, share=.16, steep=(15, 70), spread=.2):
    """Break a convex solid into n convex pieces: the largest piece is split again and again by a plane through a
    point near its middle. steep: how far the plane's normal stands from the horizontal (degrees): low values give
    upright slivers, high values slabs. share: the smallest part of a piece a split may take off."""
    rnd = random.Random(seed); parts = [solid]
    while len(parts) < n:
        parts.sort(key=solid_volume); big = parts.pop(); V, c = solid_volume(big, True); pts = solid_points(big); ext = pts.max(0) - pts.min(0)
        for _ in range(60):
            p = c + np.array([rnd.uniform(-spread, spread) * e for e in ext]); el = math.radians(rnd.uniform(*steep)) * rnd.choice((-1, 1)); az = rnd.uniform(0, TAU)
            a, b = solid_split(big, p, (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
            if a and b and min(solid_volume(a), solid_volume(b)) > share * V: parts += [a, b]; break
        else: parts.append(big); break
    return parts

def poly_cut(poly, planes):
    """Cut a convex polygon along each plane (p, n) in turn -> the pieces. For paint: it changes only at vertices, so
    cut a large face wherever its colour should change."""
    pieces = [poly]
    for p, n in planes:
        p = np.asarray(p, float); n = np.asarray(n, float); nxt = []
        for q in pieces:
            for sgn in (1., -1.):
                x, _ = _pclip(q, p, n * sgn)
                if len(x) >= 3 and np.linalg.norm(poly_normal(x)) > 1e-7: nxt.append(x)
        pieces = nxt
    return pieces

def fan(poly, edge, heart):
    """A polygon as triangles round its middle, for faces_mesh(): the corners tinted `edge` (one rgb, or one per
    corner), the middle `heart`."""
    c = np.mean(poly, 0); k = len(poly); e = np.asarray(edge, float); e = np.broadcast_to(e, (k, 3)) if e.ndim == 1 else e
    return [([c, poly[i], poly[(i + 1) % k]], np.array([heart, e[i], e[(i + 1) % k]])) for i in range(k)]

def faces_mesh(items, mat, name='faces', M=None, **style):
    """One flat-shaded part from loose faces [(points, tints), ...]: no vertex is shared between two faces, so every
    face keeps its own colours (tints: one rgb for the face, or one per point). M moves the points."""
    V, F, TINT = [], [], []; A = None if M is None else np.array(M)
    for pts, tn in items:
        b = len(V); V += [tuple(q if A is None else A[:3, :3] @ q + A[:3, 3]) for q in pts]; F.append(tuple(range(b, b + len(pts))))
        tn = np.asarray(tn, float); TINT += [tuple(tn)] * len(pts) if tn.ndim == 1 else [tuple(x) for x in tn]
    o = mesh(V, F, mat, 'flat', None, name, **style); set_tint(o, np.array(TINT)); return o
