"""House Morrow extras for figkit: the generators the kit has not got, used by fig_morrow_blade.py and
fig_morrow_champion.py.  Same conventions as figkit (Z up, the figure faces -Y, its left is +X; lengths relative to
the body in HEAD UNITS, places and weapon sizes in world units).

  build      long_legs (a gaunt, long-legged rig)  torso_rows  without_arms / stride_hull (what robes are draped on)
  clothing   deep_hood  oval_mask (blank)  mourner_mask (ridge, brow, closed-eye slits)  yoke_mantle (lies on real
             shoulders)  mantle (older, cone-like)  slim_robe  stole  bell_sleeve  wraps
             edge_band / row_band (trim up the sides of, or round, any drape)  bell_outline (the house's sign for emblem())
             ridge_envelope (so a stole lies on a robe's folds)  trim_lining (drop linings nobody can see)
  belt gear  cord_belt (doubled rope cincture with knot and knotted tails)  hang_on / hang_bell (things hung
             against cloth)  beads  wrist_beads
  weapons    war_scythe  ribbon
  champion   candle_crown  crown_veil (veil hung from the circlet, open over the face)  band_ring (circlet, collar)
             shroud (cloth down the back that bends at the ground and runs on as a train)  bell_staff
"""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from figkit import *

# ------------------------------------------------------------------------------------------------ helpers
def hermite(ts, rows, t):
    """Smooth (cubic Hermite, Catmull-Rom tangents) interpolation of rows of numbers given at parameters ts."""
    ts = np.asarray(ts, float); ys = np.asarray(rows, float); n = len(ts)
    m = np.zeros_like(ys)
    for i in range(n):
        if i == 0: m[i] = (ys[1] - ys[0]) / (ts[1] - ts[0])
        elif i == n - 1: m[i] = (ys[-1] - ys[-2]) / (ts[-1] - ts[-2])
        else: m[i] = .5 * ((ys[i + 1] - ys[i]) / (ts[i + 1] - ts[i]) + (ys[i] - ys[i - 1]) / (ts[i] - ts[i - 1]))
    i = int(np.clip(np.searchsorted(ts, t, side='right') - 1, 0, n - 2))
    h = ts[i + 1] - ts[i]; s = min(1.0, max(0.0, (t - ts[i]) / h))
    return (2 * s ** 3 - 3 * s ** 2 + 1) * ys[i] + (s ** 3 - 2 * s ** 2 + s) * h * m[i] + (-2 * s ** 3 + 3 * s ** 2) * ys[i + 1] + (s ** 3 - s ** 2) * h * m[i + 1]

def torso_ring(rig, bone, z, a, df, db, n=20, power=2.3, keel=0.0, y0=0.0, az=None):
    """Ring of n points round the torso in a spine bone's frame at local height z (head units): half-width a, front
    depth df, back depth db. az=(a0, a1) in degrees (0 front, 90 the figure's left, 180 back) gives an open arc of
    n + 1 points. (The kit's private _torso_ring, copied so this file does not depend on it.)"""
    F = rig.F[bone]; hu = rig.hu; out = []
    ths = [TAU * k / n for k in range(n)] if az is None else [math.radians(az[0] + (az[1] - az[0]) * k / n) for k in range(n + 1)]
    for th in ths:
        s, c = math.sin(th), math.cos(th); e = 2 / power
        x = a * math.copysign(abs(s) ** e, s); d = df if c > 0 else db
        y = -d * math.copysign(abs(c) ** e, c)
        if keel and c > 0:
            t = (th + math.pi) % TAU - math.pi; y -= keel * math.exp(-t * t / (2 * .30 ** 2))
        out.append(F @ (V((x, y + y0, z)) * hu))
    return out

def bvh_of(objs):
    """One BVH tree of the given objects as they stand now (modifiers applied, world space)."""
    dg = bpy.context.evaluated_depsgraph_get(); vs = []; ps = []
    for o in flat_list(objs):
        ob = o.evaluated_get(dg); me = ob.to_mesh(); b = len(vs); mw = o.matrix_world
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(b + i for i in p.vertices) for p in me.polygons]
        ob.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps, all_triangles=False, epsilon=0.0) if ps else None

def surface(tree, axis_pt, direction, far=3.0):
    """The outermost point of the objects in `tree` seen from far away along `direction` looking back at axis_pt
    (world): where something hung against them would touch. None when nothing is hit."""
    d = V(direction).normalized(); hit = tree.ray_cast(V(axis_pt) + d * far, -d, far)
    return hit[0] if hit[0] is not None else None

def closed_tube(pts, r, mat='cloth', seg=6, up=(0, 0, 1), name='ring', **kw):
    """Tube along a closed loop of points; `up` keeps the sections from rolling."""
    n = len(pts); pts = [V(p) for p in pts]; rings = []; up = V(up)
    for i, p in enumerate(pts):
        d = (pts[(i + 1) % n] - pts[i - 1]).normalized(); x = up - d * up.dot(d)
        x = x.normalized() if x.length > 1e-6 else d.orthogonal().normalized()
        rings.append(ring(p, x, d.cross(x), r, r, seg))
    rings.append(rings[0])
    o = loft(rings, mat, False, False, name, **kw); fix_normals(o)
    return o

def edge_band(o, nrows, mat, cols=1, rows=0, closed=False):
    """Give the side edges of a sheet made by grid()/drape() (still unmodified: nrows rows of points) a band of
    another material `cols` columns wide, and optionally the last `rows` rows too. Solidify linings still work
    when the lining was added before this call."""
    me = o.data; nu = len(me.vertices) // nrows; uu = nu if closed else nu - 1
    names = [m.name for m in me.materials]
    if mat not in names:
        # keep a solidify lining (material_offset counts from slot 0) as the last slot
        me.materials.append(M(mat)); names.append(mat)
        sm = next((m for m in o.modifiers if m.type == 'SOLIDIFY'), None)
        if sm and sm.material_offset:
            lining = names[sm.material_offset]; k = names.index(lining)
            me.materials.pop(index=k); me.materials.append(M(lining)); names.pop(k); names.append(lining)
            for p in me.polygons:
                if p.material_index > k: p.material_index -= 1
            sm.material_offset = len(names) - 1
    idx = names.index(mat)
    for p in me.polygons:
        f = p.index
        if f >= (nrows - 1) * uu: continue
        v, u = divmod(f, uu)
        if (not closed and (u < cols or u >= uu - cols)) or v >= nrows - 1 - rows: p.material_index = idx
    me.update()
    return o

# ------------------------------------------------------------------------------------------------ build and torso
def long_legs(rig, d=.3):
    """Make the figure longer in the leg by d head units (a taller, gaunter build): everything from the hips up
    moves up, the knees by half as much. Call straight after Rig(...), before stance(); give Rig a height of
    (wanted standing height) * 7.5 / (7.5 + d) to keep the top of the head where it was."""
    for k_ in ('hip', 'pelvis', 'waist', 'chest', 'neck', 'head', 'top', 'shoulder_z'): rig.p[k_] += d
    rig.p['knee'] += d * .5
    return rig

CINCH_W = {1: .30, 2: .75, 3: 1.0, 4: .40}               # how much of the belt's cinch each TORSO row takes

def torso_rows(rig, top_row=8, low_row=1, pad=.10, k=.88, cinch=1.0, seg=24, az=None, keel=.05, width=None):
    """Rings of points round the torso from TORSO[top_row] down to TORSO[low_row], for a garment: the kit's torso
    sections scaled by k (they are for a broad knight), with `pad` clearance (head units), and pulled in at the
    waist by a belt: cinch < 1 narrows the waist row by that factor, easing off above and below.
    az=(a0, a1): open arcs (degrees, 0 = front, 90 = the figure's left) instead of rings; with width (head units)
    the arc is centred on (a0 + a1) / 2 and keeps that width on every row (a strip of even width)."""
    rows = []
    for i in range(top_row, low_row - 1, -1):
        b, z, a, df, db, kk = TORSO[i]; w = CINCH_W.get(i, 0.0); f = k * (1 - (1 - cinch) * w); pd = pad * (1 - .5 * w)
        arc = az
        if az is not None and width is not None:
            c = (az[0] + az[1]) / 2; h = math.degrees(width / 2 / ((a + pd) * f)); arc = (c - h, c + h)
        rows.append(torso_ring(rig, b, z, (a + pd) * f, (df + pd) * f, (db + pd) * f, seg, keel=keel * kk, az=arc))
    return rows

# ------------------------------------------------------------------------------------------------ head
def oval_mask(rig, mat='steel', w=.34, h=.50, depth=.17, z=.20, y=-.34, chin=.22, brow=.10, scale=1.0, tilt=0, name='mask', nu=16, nv=6, **kw):
    """The Mourners' blank mask: a smooth silver oval, a little narrower at the chin (chin = how much), with the
    faintest brow line (brow) so it catches the light like a face without having one. Sizes in head units."""
    hu = rig.hu * scale; F = rig.F['head'] @ T(0, y * hu, z * hu) @ R(tilt, 'X'); rows = []
    for i in range(1, nv + 1):
        th = math.radians(88) * i / nv; row = []
        for k in range(nu):
            a = TAU * k / nu; sx, cz = math.sin(a), math.cos(a)
            x = w * math.sin(th) * sx; zz = h * math.sin(th) * cz
            x *= 1 - chin * max(0.0, -zz / h) ** 1.3                       # egg: narrower toward the chin
            d = depth * math.cos(th) ** .8
            d *= 1 + brow * math.exp(-((zz / h - .30) / .16) ** 2) * math.exp(-(x / (w * .9)) ** 2 * .6)   # brow swell
            row.append(F @ (V((x, -d, zz)) * hu))
        rows.append(row)
    o = grid(rows, mat, closed_u=True, cap0=True, name=name, angle=180, **kw)
    o.data.vertices[-1].co = F @ (V((0, -depth * 1.0, 0)) * hu)
    fix_normals(o, outward_from=F @ V((0, 2 * hu, 0))); solid(o, .025 * hu, -1)
    return o

def deep_hood(rig, mat='house', inner='house_dark', rim=None, scale=1.0, nu=24, nv=15, thick=.03, cheeks=.07, mouth_tilt=.07, ridge=.035,
              ctrl=None, name='hood', lining=.5, **kw):
    """Deep, soft hood: a bag over the head whose mouth frames the face as an oval and whose crown falls behind the
    neck as a soft hanging bag. Built as rings from the mouth to the tip along a centre line in the head's YZ plane;
    ctrl rows are (v, y, zc, half-width, height above the centre line, depth below it) in head-local head units,
    v = 0 at the mouth. mouth_tilt leans the mouth back at the brow (so the face shows from above), cheeks brings
    its sides forward, ridge raises a soft seam over the crown. lining: fraction of the rings, from the mouth, that
    keep their lining."""
    hu = rig.hu * scale; F = rig.F['head']
    ctrl = ctrl or [(0.0, -.50, .17, .44, .62, .52), (.16, -.34, .17, .55, .72, .58), (.36, -.06, .19, .62, .80, .62), (.54, .24, .20, .58, .74, .60),
                    (.70, .44, .08, .50, .62, .50), (.82, .55, -.10, .40, .46, .36), (.91, .59, -.30, .27, .30, .22), (.97, .59, -.48, .13, .14, .10),
                    (1.0, .57, -.60, .03, .03, .03)]
    ts = [c[0] for c in ctrl]; vals = [c[1:] for c in ctrl]; rows = []
    vs = [0.0, .03] + [(.03 + .97 * (j / (nv - 1)) ** .95) for j in range(1, nv)]
    for v in vs:
        y, zc, A, Bu, Bd = hermite(ts, vals, v)
        y1, z1 = hermite(ts, vals, min(1, v + .01))[:2]; y0, z0 = hermite(ts, vals, max(0, v - .01))[:2]
        tg = V((0, y1 - y0, z1 - z0)); tg = tg.normalized() if tg.length > 1e-9 else V((0, 1, 0))
        if v < .5: tg = V((0, 1, 0)).lerp(tg, (v / .5) ** 2).normalized()         # the front of the hood stands square to the face
        up = V((0, -tg.z, tg.y)); row = []; fade = max(0.0, 1 - v / .3)
        for k in range(nu):
            u = TAU * k / nu; su, cu = math.sin(u), math.cos(u); e = 2 / 2.35
            x = A * math.copysign(abs(su) ** e, su); h = (Bu if cu > 0 else Bd) * math.copysign(abs(cu) ** e, cu)
            h += ridge * math.exp(-(u if u < math.pi else u - TAU) ** 2 / .05) * math.sin(math.pi * min(1.0, v * 1.3)) ** .5
            p = V((x, y, zc)) + up * h
            p.y += fade * (mouth_tilt * cu - cheeks * su * su * (1.0 if cu > -.3 else .4))
            row.append(F @ (p * hu))
        rows.append(row)
    fm = (lambda v_, u_: 1 if v_ == 0 else 0) if rim else None
    o = grid(rows, [mat, rim] if rim else mat, closed_u=True, cap1=True, fmat=fm, name=name, angle=180, grad=.10, **kw)
    fix_normals(o, outward_from=F @ (V((0, .1, .25)) * hu)); solid(o, thick, 1, inner=inner, even=False)
    o['tip'] = tuple(F @ (V((0, ctrl[-1][1], ctrl[-1][2])) * hu))
    if lining < 1:                                           # the lining matters round the face only (rows count from the tip here)
        n0 = len(o.data.vertices); nr = len(rows); keep = max(2, int(round(nr * lining)))
        apply_mods(o); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        kill = [f for f in bm.faces if all(n0 <= q.index < 2 * n0 for q in f.verts) and min(min(nr - 1, (q.index - n0) // nu) for q in f.verts) >= keep]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
    return o

def mantle(rig, mat='house', hem='trim', inner='house_dark', length=.55, point=.45, back_point=.45, over=None, folds=6, depth=.03, flare=.16,
           seg=32, nv=8, name='mantle', seed=11, **kw):
    """The cowl's cape: a short mantle that follows the neck, the slope of the chest and back and the shoulder caps,
    then hangs: `length` head units over the shoulders, longer by point / back_point at the centre front and back.
    over: what it must lie on (body, robe, sleeves, stole)."""
    hu = rig.hu
    def row(zs, a, zf, df, zb, db):
        pts = []
        for k in range(seg):
            th = TAU * k / seg; s, c = math.sin(th), math.cos(th)
            z = zs + ((zf if c > 0 else zb) - zs) * abs(c) ** 1.6
            pts.append(rig.at('chest', (a * s, -(df if c > 0 else db) * c + .03, z)))
        return pts
    #            side: z, half-width   front: z, depth   back: z, depth
    rows = [row(1.43, .45, 1.37, .46, 1.40, .45), row(1.39, .62, 1.30, .49, 1.34, .49), row(1.33, .84, 1.20, .53, 1.24, .54),
            row(1.26, 1.06, 1.08, .57, 1.13, .58), row(1.17, 1.24, .96, .61, 1.01, .62)]
    Ls = []
    for k in range(seg + 1):
        c = math.cos(TAU * k / seg)
        Ls.append((length + point * max(0.0, c) ** 5 + back_point * max(0.0, -c) ** 5) * hu)
    o = drape(rows, Ls, mat, centre=rig.at('chest', (0, 0, 1.0)), closed=True, folds=folds, depth=depth, flare=flare, over=over, hem=hem,
              inner=inner, nv=nv, name=name, seed=seed, grad=.12, margin=.04, relax=.9, cols=seg, thick=.025, **kw)
    fix_normals(o, outward_from=rig.at('chest', (0, 0, .55)))      # drape() judges a closed sheet from far above: wrong for a cape
    o['nrows'] = len(rows) + nv
    return o

def yoke_mantle(rig, over, mat='house', hem='trim', inner='house_dark', rings=((.47, .47, .46), (.74, .52, .52), (1.02, .58, .59), (1.30, .65, .66), (1.56, .72, .72)),
                neck_z=1.42, max_drop=(.05, .10, .16, .26), length=.30, point=.45, back_point=.80, folds=7, depth=.025, flare=.10, seg=36, nv=6,
                margin=.035, name='mantle', seed=11, **kw):
    """The cowl's cape with real shoulders under it. Its upper part is laid on the body from above: rings round the
    neck of growing size (half-width, front depth, back depth in chest-local head units), each dropped straight
    down onto whatever is there (`over`: body, robe, sleeves, stole), so the cloth lies flat along the shoulders
    and breaks at the shoulder point instead of sloping from the neck like a cone. max_drop limits how far each
    ring may fall below the one before (where the chest and back fall away). From the last ring it hangs:
    `length` head units at the sides, longer by point / back_point at the centre front and back."""
    hu = rig.hu; F = rig.F['chest']; up = rig.dir('chest', (0, 0, 1)); tree = bvh_of(over); top = 2.6
    def ring_pts(a, df, db): return [(a * math.sin(TAU * k / seg), -(df if math.cos(TAU * k / seg) > 0 else db) * math.cos(TAU * k / seg) + .03) for k in range(seg)]
    hs = [neck_z] * seg; rows = [[F @ (V((x, y, neck_z)) * hu) for x, y in ring_pts(*rings[0])]]
    for (a, df, db), md in zip(rings[1:], max_drop):
        row = []; new = []
        for k, (x, y) in enumerate(ring_pts(a, df, db)):
            hit = tree.ray_cast(F @ (V((x, y, top)) * hu), -up, 4.0)
            h = top - hit[3] / hu + margin / hu if hit[0] is not None else -9.0
            h = max(min(h, hs[k] - .02), hs[k] - md); new.append(h)
        new = [max(new[k], (new[k - 1] + new[(k + 1) % seg]) / 2 - .01) for k in range(seg)]      # no single point dips between its neighbours
        hs = new; rows.append([F @ (V((x, y, h)) * hu) for (x, y), h in zip(ring_pts(a, df, db), hs)])
    Ls = []
    for k in range(seg + 1):
        c = math.cos(TAU * k / seg); Ls.append((length + point * max(0.0, c) ** 5 + back_point * max(0.0, -c) ** 5) * hu)
    o = drape(rows, Ls, mat, centre=rig.at('chest', (0, 0, 1.0)), closed=True, folds=folds, depth=depth, flare=flare, over=over, hem=hem,
              inner=inner, nv=nv, name=name, seed=seed, grad=.10, margin=margin, relax=.9, cols=seg, thick=.025, **kw)
    fix_normals(o, outward_from=rig.at('chest', (0, 0, .55)))      # drape() judges a closed sheet from far above: wrong for a cape
    o['nrows'] = len(rows) + nv
    return o

def stole(rig, mat='cloth', edge='trim', hem='trim', width=.62, pad=.16, k=.88, cinch=1.0, length=2.3, back=False, over=None, top_row=7,
          sweep=(0, 0, 0), folds=.8, depth=.025, flare=.02, seg=8, nv=9, name='stole', thick=.03, seed=3, **kw):
    """One strip of a stole / scapular: an even band `width` head units wide down the middle of the chest (or of the
    back), from the collar to the hips and hanging on `length` head units below them, edged at both sides with
    `edge` and at its end with `hem`. k / cinch as for the robe under it; over: what it must lie on."""
    cen = 180 if back else 0
    rows = torso_rows(rig, top_row, 1, pad, k, cinch, seg, az=(cen - 1, cen + 1), keel=0, width=width)
    if back: rows = [r[::-1] for r in rows]
    fwd = rig.dir('pelvis', (0, 1 if back else -1, 0)); fwd.z = 0
    o = drape(rows, length * rig.hu, mat, out=fwd, folds=folds, depth=depth, flare=flare, over=over, hem=hem, sweep=sweep,
              name=name + ('_back' if back else '_front'), nv=nv, thick=thick, margin=.03, seed=seed + back, **kw)
    o['nrows'] = len(rows) + nv
    if edge: edge_band(o, o['nrows'], edge)
    return o

def bell_outline(r=.2):
    """The house's sign for emblem(): the outline of a bell (crown loop, shoulders, flared lip, clapper), about
    2 r high, as [(x, z), ...] round the origin."""
    half = [(0, 1.0), (.13, .97), (.17, .86), (.30, .76), (.44, .52), (.52, .12), (.60, -.28), (.78, -.60), (1.0, -.76), (1.0, -.90), (.24, -.90),
            (.22, -1.04), (0, -1.12)]
    pts = half + [(-x, z) for x, z in half[-2:0:-1]]
    return [(x * r, z * r) for x, z in pts]

def slim_robe(rig, mat='house', k=.88, hem=None, inner=None, top_row=8, pad=.10, length=3.7, over=None, folds=7, depth=.13, flare=.08,
              sweep=(0, 0, 0), seg=24, name='robe', seed=5, nv=12, ground=True, thick=.03, skew=0.0, lift=(), cinch=1.0, **kw):
    """The kit's robe() for a gaunt figure: the torso sections are scaled by k (the kit's are for a broad knight) and
    pulled in at the waist by cinch (see torso_rows), so the robe has a waist where the belt sits.
    lift: [(azimuth degrees, amount, half-width degrees), ...] shortens the skirt where a leg pulls it up
    (amount = fraction of the length; azimuth 0 = front, 90 = the figure's left)."""
    rows = torso_rows(rig, top_row, 1, pad, k, cinch, seg)
    L = length * rig.hu
    if lift:
        Ls = []
        for i in range(73):
            az = 360.0 * i / 72; q = 1.0
            for a0, amt, wd in lift:
                d = (az - a0 + 180) % 360 - 180; q -= amt * math.exp(-(d / wd) ** 2)
            Ls.append(L * q)
        L = Ls
    o = drape(rows, L, mat, centre=rig.J['pelvis'], closed=True, folds=folds, depth=depth, flare=flare, sweep=sweep, over=over,
              hem=hem, inner=inner, name=name, seed=seed, nv=nv, ground=(rig.ground if ground is True else ground), thick=thick, skew=skew,
              cols=max(seg, int(folds * 7)), **kw)
    c = rig.J['pelvis']; fix_normals(o, outward_from=V((c.x, c.y, c.z - length * rig.hu * .35)))   # see mantle(): drape() can turn a skirt inside out
    o['nrows'] = len(rows) + nv
    return o

def ridge_envelope(o, nrows=None, win=4, name='envelope'):
    """A smooth stand-in for a folded skirt (made by drape(closed=True), modifiers not yet applied): every point is
    moved out to the furthest point of its neighbours within `win` columns, so the stand-in touches the ridges of
    the folds and bridges the valleys. Hang stiff things over it (a stole, a scapular) so that they lie on the
    folds instead of sinking into them, then delete it with drop()."""
    nrows = nrows or int(o['nrows']); vs = [o.matrix_world @ v.co for v in o.data.vertices]; nu = len(vs) // nrows; rows = []
    for j in range(nrows):
        row = vs[j * nu:(j + 1) * nu]; c = sum(row, V()) / nu
        d = [V((p.x - c.x, p.y - c.y, 0)) for p in row]; rad = np.array([q.length for q in d])
        big = rad.copy()
        for k in range(1, win + 1): big = np.maximum(big, np.maximum(np.roll(rad, k), np.roll(rad, -k)))
        big = (np.roll(big, 1) + big * 2 + np.roll(big, -1)) / 4
        big = np.maximum(big, rad)
        rows.append([V((c.x, c.y, p.z)) + (q.normalized() * float(b) if q.length > 1e-9 else V()) for p, q, b in zip(row, d, big)])
    e = grid(rows, 'house', closed_u=True, name=name, angle=180)
    fix_normals(e, outward_from=sum(rows[len(rows) // 2], V()) / nu)
    return e

def without_arms(body_obj, arm_mats=('house', 'cloth'), name='standin'):
    """A stand-in copy of the fused body with the arms cut away (the faces in arm_mats: give the arms their own
    materials in body()). Robes are draped over this: they then lie on the torso and legs only, the arms pass
    outside them in their sleeves, and a large `reach` can pull the skirt over a leg that is far out in a stride
    without also dragging it to a hand. Delete it with drop() afterwards."""
    dg = bpy.context.evaluated_depsgraph_get(); ob = body_obj.evaluated_get(dg); me = ob.to_mesh()
    names = [m.name for m in body_obj.data.materials]
    vs = [body_obj.matrix_world @ v.co for v in me.vertices]
    fs = [tuple(q.vertices) for q in me.polygons if names[q.material_index] not in arm_mats]
    ob.to_mesh_clear()
    return obj(name, vs, fs, 'dark', angle=180)

def stride_hull(rig, r=(.40, .31, .22), web=0.0, name='hull'):
    """Stand-ins for the legs under a skirt in a stride: each leg as one smooth, fattened form (the convex hull of
    its hip, knee and ankle with the given radii in head units), so the cloth lies over it as a soft ridge and the
    thin limb cannot poke out between the cloth's points. web > 0 also stretches a membrane between the two legs:
    the hull of both, shrunk toward the legs' own forms by 1 - web (1 = cloth pulled taut from the leading knee
    to the trailing calf). Returns a list of objects; delete them with drop()."""
    hu = rig.hu; legs = []
    for s_ in 'LR':
        ch = [rig.J['hip_' + s_], rig.J['knee_' + s_], rig.J['ankle_' + s_]]; pts = []
        for (a, b), (ra, rb) in zip(zip(ch[:-1], ch[1:]), zip(r[:-1], r[1:])):
            for i in range(5):
                t = i / 4; c = a.lerp(b, t); rad = (ra + (rb - ra) * t) * hu
                pts += [c + V((math.cos(TAU * k / 10) * rad, math.sin(TAU * k / 10) * rad, 0)) for k in range(10)]
        legs.append(pts)
    def hull(pts, nm):
        bm = bmesh.new()
        for q in pts: bm.verts.new(q)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        junk = list({g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
        if junk: bmesh.ops.delete(bm, geom=junk, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(M('dark'))
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
        return o
    out = [hull(pts, name + '_' + s_) for pts, s_ in zip(legs, 'LR')]
    if web > 0:                                              # the membrane: both legs' points pulled toward the line between the legs
        mid = [(a + b) / 2 for a, b in zip(*legs)]
        out.append(hull([q.lerp(m, 1 - web) for pts in legs for q, m in zip(pts, mid)] , name + '_web'))
    return out

def drop(*objs):
    """Remove helper objects from the scene."""
    for o in flat_list(*objs): bpy.data.objects.remove(o)

def trim_lining(o, nrows=None, keep=3, cap=False):
    """Apply a sheet's modifiers now and delete the part of its Solidify lining that nobody can ever see: all of the
    inner layer except the `keep` bands of faces nearest the hem (the last rows of the grid). Saves about half the
    sheet's triangles. nrows: rows of points in the sheet as it was made (default: the object's 'nrows');
    cap: the sheet's first row is closed by a fan (its centre is one more vertex after the grid)."""
    nrows = nrows or int(o['nrows']); n0 = len(o.data.vertices); nu = (n0 - (1 if cap else 0)) // nrows
    apply_mods(o); me = o.data
    if len(me.vertices) < 2 * n0: return o
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    def row(v): return min(nrows - 1, (v.index - n0) // nu) if v.index - n0 < nu * nrows else 0
    kill = [f for f in bm.faces if all(n0 <= v.index < 2 * n0 for v in f.verts) and max(row(v) for v in f.verts) <= nrows - 1 - keep]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    return o

def spline_path(pts, n):
    """n + 1 points on a smooth curve through pts (chord-length parameter)."""
    pts = [V(p) for p in pts]; cum = [0.0]
    for i in range(1, len(pts)): cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
    ts = [c / cum[-1] for c in cum]; rows = [tuple(p) for p in pts]
    return [V(hermite(ts, rows, k / n)) for k in range(n + 1)]

def bell_sleeve(rig, side, mat='house', inner='house_dark', cuff=None, r0=.36, r1=.60, hang=1.0, t_end=.9, seg=18, rings=15, thick=.025,
                flute=.05, slant=.22, cuff_w=.07, lining=.45, name='sleeve', **kw):
    """Wide hanging sleeve: close round the upper arm, opening into a bell whose lower lip hangs `hang` head units
    below the arm. r0 / r1: radius at the shoulder and at the cuff (head units); t_end: where along the forearm the
    cuff sits (a raised forearm lets it slide back toward the elbow: use a smaller value); cuff: material of a band
    at the cuff edge (cuff_w = its width as a fraction of the sleeve's length); flute: depth of the soft pleats that
    open toward the cuff; slant: how far the hanging lip trails along the arm; lining: the fraction of the sleeve,
    from the cuff, that keeps its lining (the rest can never be seen)."""
    hu = rig.hu; sh, el, wr = rig.J['shoulder_' + side], rig.J['elbow_' + side], rig.J['wrist_' + side]
    inw = (rig.at('chest', (0, 0, .78)) - sh).normalized(); end = mix(el, wr, t_end)
    a_, b_ = mix(sh, el, .86), mix(el, end, .14)
    ctrl = [sh + inw * (.34 * hu), sh + (el - sh).normalized() * (.05 * hu), mix(sh, el, .52), (a_ + b_) * .25 + el * .5, mix(el, end, .48), end]
    path = spline_path(ctrl, rings - 1); n = len(path); cum = [0.0]
    for i in range(1, n): cum.append(cum[-1] + (path[i] - path[i - 1]).length)
    fr = path_frames(path, ref=rig.dir('chest', (0, -1, 0))); rows = []; up_prev = None; c1 = cum[1]; tot = cum[-1] - c1
    for i, (p, d, r, b) in enumerate(fr):
        up = V((0, 0, 1)) - d * d.z                              # the top of this section (the cloth hangs from it)
        if up.length < .3 and up_prev is not None: up = up + up_prev * (.3 - up.length)
        up = up.normalized() if up.length > 1e-6 else r; up_prev = up
        t = max(0.0, (cum[i] - c1) / tot); rad = (r0 * (.80 if i == 0 else 1) + (r1 - r0) * t ** 1.5) * hu
        sag = hang * hu * t ** 2.3; row = []
        for k in range(seg):
            ang = TAU * k / seg; q = r * math.cos(ang) + b * math.sin(ang)
            w = (1 - q.dot(up)) / 2                               # 0 on top of the arm, 1 underneath
            fl = 1 + flute * t * math.sin(ang * 4 + (1.3 if side == 'L' else 2.9)) * (.35 + .65 * w)
            row.append(p + q * (rad * fl * (1 - .10 * w * t)) + V((0, 0, -sag * w ** 1.7)) + d * (sag * slant * w))
        rows.append(row)
    if cuff:                                                    # a narrow band at the edge: one more ring just inside it
        f = min(.9, cuff_w * (n - 1)); rows.insert(-1, [p0.lerp(p1, 1 - f) for p0, p1 in zip(rows[-2], rows[-1])])
    nr = len(rows)
    fm = (lambda v_, u_: 1 if v_ >= nr - 2 else 0) if cuff else None
    o = loft(rows, [mat, cuff] if cuff else mat, True, False, name + '_' + side, fmat=fm, angle=180, grad=.14, **kw)
    fix_normals(o, outward_from=path[n // 2]); solid(o, thick, -1, inner=inner, even=False)
    if lining < 1:
        o['nrows'] = nr; trim_lining(o, keep=max(2, int(round(nr * lining))), cap=True)
    return o

def wraps(rig, side, mat='cloth', n=4, t0=.42, t1=.98, pad=.012, tone=.82, name='wrap'):
    """Cloth bandage windings round the forearm (slanting bands), for thin wrapped arms and hands."""
    out = []; bone = 'forearm_' + side; F = rig.F[bone]; Lb = rig.bone_len(bone); sg = 1 if side == 'L' else -1
    for i in range(n):
        ta = t0 + (t1 - t0) * i / n; tb = ta + (t1 - t0) / n * .62; rows = [[], []]
        for k in range(9):
            a = TAU * k / 8; sl = .035 * math.cos(a)
            for j, t in enumerate((ta + sl, tb + sl)):
                r = rig.limb_r(bone, min(1, t)) + pad
                rows[j].append(F @ V((sg * math.sin(a) * r, -math.cos(a) * r, -t * Lb)))
        o = grid(rows, mat, name='%s_%s%d' % (name, side, i), tone=tone if i % 2 else 1.0); fix_normals(o, outward_from=F @ V((0, 0, -ta * Lb)))
        solid(o, .012, 1); out.append(o)
    return out

# ------------------------------------------------------------------------------------------------ belt gear
def cord_belt(rig, z=.56, a=.93, d=.67, bone='pelvis', r=.034, mat='cloth', seg=36, knot_az=38, tails=(1.25, .95), tail_knots=2, tilt=.05,
              name='cord', tone=.92, tree=None, fit=None, **kw):
    """A mourner's cincture: a rope wound twice round the waist, knotted at one side, its two ends hanging with
    knots and frayed tips. z / a / d as for belt() (head units); r: rope radius (head units); knot_az: where the
    knot sits (degrees, 0 = front, + toward the figure's left); tails: lengths of the two ends (head units);
    tree: a BVH of the cloth below the belt, so that the hanging ends lie on the skirt instead of inside it;
    fit: a BVH of the garments at the waist: the rope then lies on their surface (a and d only give its plan).
    Returns (objects, function (azimuth, drop) -> world point on the belt line, for hanging things)."""
    hu = rig.hu; rr = r * hu; out = []
    def at(az, dz=0.0, grow=0.0):
        th = math.radians(az); s, c = math.sin(th), math.cos(th); e = 2 / 2.2
        x = (a + grow) * math.copysign(abs(s) ** e, s); y = -((d + grow) if c > 0 else (d * .96 + grow)) * math.copysign(abs(c) ** e, c)
        q = rig.at(bone, (x, y, z + dz + tilt * math.sin(th)))
        if fit is not None:                                     # lie on the cloth itself, wherever the waist is
            ax_ = rig.at(bone, (0, 0, z + dz + tilt * math.sin(th))); o2 = q - ax_; o2.normalize()
            hit = fit.ray_cast(ax_ + o2 * 2.5, -o2, 2.5)[0]
            if hit is not None: q = hit + o2 * (rr * .75 + grow * hu)
        return q
    up = rig.dir(bone, (0, 0, 1))
    for i, dz in enumerate((r * .95, -r * .95)):
        pts = [at(360.0 * k / seg, dz + .012 * math.sin(k * 1.7 + i)) for k in range(seg)]
        out.append(closed_tube(pts, rr, mat, 6, up, name + '_%d' % i, angle=180, tone=tone if i else 1.0, **kw))
    k0 = at(knot_az, 0, r * .9); o_ = (k0 - rig.at(bone, (0, 0, z))); o_.z = 0; o_.normalize()
    out.append(ball(k0, rr * 2.3, mat, 8, 5, scale=(1, 1, .86), name=name + '_knot', angle=180))
    out.append(ball(k0 + o_ * rr * .9 + V((0, 0, -rr * 1.5)), rr * 1.6, mat, 7, 4, name=name + '_knot2', angle=180, tone=tone))
    side = V((0, 0, 1)).cross(o_)
    def lay(q):                                                 # rest on the cloth where the cloth is further out
        if tree is None: return q
        hit = tree.ray_cast(q + o_ * 2.5, -o_, 3.5)[0]
        return hit + o_ * (rr * 1.1) if hit is not None and (hit - q).dot(o_) > -rr * 1.1 else q
    for i, L in enumerate(tails):
        L *= hu; sx = (i - .5) * 2
        p0 = k0 + o_ * rr * 1.2 + V((0, 0, -rr * 2.2)) + side * (sx * rr * .9)
        def tail(t): return lay(p0 + side * (sx * rr * (1.2 + 1.6 * t)) + o_ * (rr * (1.0 + .8 * math.sin(t * 3.0 + i))) + V((0, 0, -L * t)))
        pts = [tail(t) for t in np.linspace(0, 1, 8)]
        out.append(tube(pts, rr * .92, mat, 6, name=name + '_tail%d' % i, angle=180, tone=tone if i else 1.0))
        for j in range(tail_knots):
            t = .55 + .34 * j / max(1, tail_knots - 1) if tail_knots > 1 else .8
            out.append(ball(tail(t), rr * 1.55, mat, 7, 4, scale=(1, 1, .8), name=name + '_tk', angle=180))
        tip = pts[-1]
        out.append(cone(T(tip + V((0, 0, rr * .4))) @ R(180, 'X'), rr * 1.5, rr * 5.0, mat, 6, name + '_fray', tone=.85, angle=180))
    return out, at

def hang_on(tree, origin, outward, clearance, drop=0.0):
    """World point for something hanging against cloth: start at `origin` (on the belt), go down by `drop`, and
    stand `clearance` outside whatever surface of `tree` is there along `outward`."""
    p = V(origin) + V((0, 0, -drop)); o = V(outward); o.z = 0; o.normalize()
    hit = tree.ray_cast(p + o * 2.5, -o, 2.5) if tree else (None,)
    q = hit[0] if hit[0] is not None else p
    if (q - p).dot(o) < 0: q = p
    return q + o * clearance

def hang_bell(tree, p_belt, outward, r=.19, h=.28, handle=.20, cord_len=.13, cord='cloth', swing=0.0, name='bell', **kw):
    """A hand bell hung by a loop of cord from the belt at p_belt. It hangs from its handle (handle=None: a plain
    small bell hung by its own loop) and rests against the cloth in `tree`, so it leans out as far as the cloth
    below the belt pushes it (swing: extra lean, world units)."""
    o = V(outward); o.z = 0; o.normalize(); side = V((0, 0, 1)).cross(o); hd_ = handle; handle = handle or r * .3
    top = V(p_belt) + o * .035 + V((0, 0, -cord_len)); need = .035
    for dz, rad in ((handle + h * .5, r * .66), (handle + h, r * 1.0)):            # stand clear of the cloth along the bell
        p = top + V((0, 0, -dz)); hit = tree.ray_cast(p + o * 2.5, -o, 2.5) if tree else (None,)
        if hit[0] is not None: need = max(need, ((hit[0] - top).dot(o) + rad + .015) * (handle + h) / dz)
    bot = top + o * (need + swing) + V((0, 0, -(handle + h)))
    axis = (top - bot).normalized(); Mb = frame(bot + axis * h, axis, x=side)
    out = bell(Mb, r=r, h=h, handle=handle * .9 if hd_ else None, name=name, **kw)
    ring_c = Mb @ V((0, 0, handle * 1.02))
    if hd_: out.append(torus(frame(ring_c, side), .032, .010, 'dark', 8, 4, name + '_eye'))
    for sx in (-1, 1):                                             # the cord: a loop from the belt through the eye of the handle
        out.append(tube([V(p_belt) + side * (sx * .035) + V((0, 0, .03)), V(p_belt) + side * (sx * .03) + o * .035 + V((0, 0, -.03)), ring_c + V((0, 0, .02))],
                        .011, cord, 5, name=name + '_cord', angle=180))
    return out

def beads(p0, p1, sag=.5, n=17, r=.032, mat='bone', big=3, charm='trim', tree=None, outward=(0, -1, 0), name='beads', **kw):
    """A loop of prayer beads hanging in a catenary between two points on the belt (sag in world units), every
    `big`-th bead larger, with a short pendant of beads and a small charm at its lowest point. With `tree` (a BVH of
    the cloth) every bead is laid on the cloth's surface along `outward`."""
    p0, p1 = V(p0), V(p1); out = []; o_ = V(outward); o_.z = 0; o_.normalize()
    def lay(p, rad):
        if tree is None: return p
        hit = tree.ray_cast(V((p.x, p.y, p.z)) + o_ * 2.5, -o_, 3.5)
        return hit[0] + o_ * (rad * .9) if hit[0] is not None and (hit[0] - p).dot(o_) > -rad else p
    def at(t): return p0.lerp(p1, t) + V((0, 0, -sag * math.sin(math.pi * t) ** .9))
    for k in range(n):
        t = (k + .5) / n; rad = r * (1.5 if k % big == big // 2 else 1.0)
        out.append(ball(lay(at(t), rad), rad, mat, 6, 4, name=name, angle=180, tone=(.93 if k % 2 else 1.0), **kw))
    low = at(.5); q = low
    for j in range(3):
        rad = r * (.9 if j < 2 else 1.5); q = lay(low + V((0, 0, -r * 2.1 * (j + 1))), rad); out.append(ball(q, rad, mat, 6, 4, name=name + '_drop', angle=180))
    if charm:                                                     # a tiny bell-shaped charm
        out.append(lathe([(0.0, 0), (r * 1.5, -r * 1.4), (r * 1.2, -r * 3.2), (r * 2.0, -r * 4.6), (r * 1.4, -r * 4.8), (0.0, -r * 3.8)], charm, 8,
                         name + '_charm', T(q + V((0, 0, -r * 1.4))), cap0=False, cap1=False))
    return out

def wrist_beads(rig, side, t=.90, n_ring=10, n_loop=16, r=.027, mat='bone', loop=.42, width=.10, charm='trim', pad=.006, tree=None, outward=(0, -1, 0),
                name='rosary', **kw):
    """Prayer beads wound once round the wrist (t along the forearm), with a loop hanging straight down from it that
    ends in a pendant of three beads and a small charm. loop / width: size of the hanging loop (world units).
    With `tree` (a BVH of the cloth) no bead may lie inside the cloth: it is pushed out along `outward`."""
    bone = 'forearm_' + side; F = rig.F[bone]; Lb = rig.bone_len(bone); out = []; o_ = V(outward); o_.z = 0; o_.normalize()
    rr = rig.limb_r(bone, t) + pad + r
    def lay(p, rad):
        if tree is None: return p
        hit = tree.ray_cast(p + o_ * 2.5, -o_, 3.5)
        return hit[0] + o_ * (rad * .9) if hit[0] is not None and (hit[0] - p).dot(o_) > -rad else p
    ringp = [F @ V((math.sin(TAU * k / n_ring) * rr, -math.cos(TAU * k / n_ring) * rr, -t * Lb + .012 * math.sin(TAU * k / n_ring * 2))) for k in range(n_ring)]
    for k, p in enumerate(ringp): out.append(ball(p, r, mat, 6, 4, name=name, angle=180, tone=(.93 if k % 2 else 1.0), **kw))
    low = min(ringp, key=lambda p: p.z); fw = rig.dir(bone, (0, 0, -1)); fw.z = 0
    sd = V((0, 0, 1)).cross(fw.normalized() if fw.length > 1e-6 else V((0, -1, 0)))
    def at(s):
        a = TAU * s; q = (1 - math.cos(a)) / 2
        return low + V((0, 0, -r * .6 - loop * q)) + sd * (width * math.sin(a) * (.35 + .65 * q))
    for k in range(n_loop):
        s = (k + .5) / n_loop; rad = r * (1.45 if k % 4 == 1 else 1.0)
        out.append(ball(lay(at(s), rad), rad, mat, 6, 4, name=name + '_loop', angle=180, tone=(.93 if k % 2 else 1.0), **kw))
    q = at(.5)
    for j in range(3):
        rad = r * (.9 if j < 2 else 1.5); q = lay(at(.5) + V((0, 0, -r * 2.1 * (j + 1))), rad); out.append(ball(q, rad, mat, 6, 4, name=name + '_drop', angle=180))
    if charm:
        out.append(lathe([(0.0, 0), (r * 1.5, -r * 1.4), (r * 1.2, -r * 3.2), (r * 2.0, -r * 4.6), (r * 1.4, -r * 4.8), (0.0, -r * 3.8)], charm, 8,
                         name + '_charm', T(q + V((0, 0, -r * 1.4))), cap0=False, cap1=False))
    return out

# ------------------------------------------------------------------------------------------------ the Bell-Warden
def row_band(o, nrows, mat, rows=(-3, -2), closed=True):
    """Give some rows of faces of a sheet made by grid()/drape() (still unmodified: nrows rows of points) another
    material: a band running round a skirt or a mantle. rows = (first, last) face row, counted from the top, or
    from the hem when negative (-1 is the hem's own row)."""
    me = o.data; nu = len(me.vertices) // nrows; uu = nu if closed else nu - 1; nf = nrows - 1
    a, b = ((r if r >= 0 else nf + r) for r in rows)
    names = [m.name for m in me.materials]
    if mat not in names:
        me.materials.append(M(mat)); names.append(mat)
        sm = next((m for m in o.modifiers if m.type == 'SOLIDIFY'), None)
        if sm and sm.material_offset:                         # keep the lining as the last slot
            lining = names[sm.material_offset]; k = names.index(lining)
            me.materials.pop(index=k); me.materials.append(M(lining)); names.pop(k); names.append(lining)
            for p in me.polygons:
                if p.material_index > k: p.material_index -= 1
            sm.material_offset = len(names) - 1
    idx = names.index(mat)
    for p in me.polygons:
        if p.index < nf * uu and a <= p.index // uu <= b: p.material_index = idx
    me.update()
    return o

def mourner_mask(rig, mat='steel', w=.37, h=.52, depth=.17, z=.18, y=-.36, chin=.22, scale=1.0, tilt=0, ridge=.03, brow=.022, eyes='dark',
                 eye_z=.12, eye_x=(.20, .74), eye_h=.030, droop=.07, sag=.03, nu=12, name='mask', **kw):
    """The Mourners' mask: a smooth silver oval, a little narrower at the chin, with just enough form to read as a
    mask and not as an egg: a soft ridge down the middle, a brow line with the eye band set back under it, and two
    narrow closed-eye slits (eyes = their material; None leaves the mask blank).
    w / h: half-width and half-height; depth: how far the middle stands forward; ridge / brow: how far those stand
    out; eye_z: height of the eyes (fraction of h), eye_x: their inner and outer ends (fractions of w), eye_h: their
    half-height, droop: how far the outer ends hang, sag: how far they bow down in the middle. Sizes in head units.
    Returns the list of objects."""
    hu = rig.hu * scale; F = rig.F['head'] @ T(0, y * hu, z * hu) @ R(tilt, 'X')
    def half_w(q): return w * math.sqrt(max(0.0, 1 - q * q)) * (1 - chin * max(0.0, -q) ** 1.3)
    def face(x, q):                                           # the mask's surface at x (head units) and height q (-1 .. 1)
        hw = max(half_w(q), 1e-6); u = max(-1.0, min(1.0, x / hw)); rho2 = min(1.0, u * u * (1 - q * q) + q * q)
        d = depth * (1 - rho2) ** .42; rim = (1 - rho2) ** .5                              # the forms fade out toward the rim
        d += ridge * math.exp(-(x / (w * .17)) ** 2) * float(smoothstep(-.95, -.5, q)) * (1 - float(smoothstep(.22, .5, q))) * rim
        d += brow * math.tanh((q - .27) / .06) * rim
        return V((x, -d, q * h))
    qs = [-.985, -.94, -.85, -.72, -.56, -.38, -.20, -.04, .10, .21, .30, .40, .52, .66, .80, .91, .985]
    rows = [[F @ (face(half_w(q) * math.sin(math.pi / 2 * (2 * k / nu - 1)), q) * hu) for k in range(nu + 1)] for q in qs]
    o = grid(rows, mat, name=name, angle=180, **kw)
    fix_normals(o, outward_from=F @ V((0, 2 * hu, 0))); solid(o, .03 * hu, -1)
    out = [o]
    if eyes:
        for sg in (-1, 1):
            n = 6; up = []; lo = []
            for i in range(n + 1):
                t = i / n; x = sg * w * (eye_x[0] + (eye_x[1] - eye_x[0]) * t); q = eye_z - droop * t - sag * math.sin(math.pi * t)
                hh = eye_h / h * (.22 + .78 * math.sin(math.pi * t) ** .6)
                up.append(F @ ((face(x, q + hh) + V((0, -.007, 0))) * hu)); lo.append(F @ ((face(x, q - hh) + V((0, -.007, 0))) * hu))
            e = grid([up, lo], eyes, name=name + '_eye', angle=180)
            fix_normals(e, outward_from=F @ V((0, 2 * hu, 0))); out.append(e)
    return out

def crown_veil(rig, M_, rx, ry, mat='cloth', hem='trim', edge='trim', inner=None, gap=56,
               lengths=((0, 1.9), (.14, 1.95), (.30, 1.30), (.46, 1.35), (.68, 2.3), (1, 2.6)), over=None, folds=8, depth=.035, flare=.10, seg=30,
               nv=10, drop=.06, thick=.014, reach=.35, name='veil', seed=6, **kw):
    """The veil worn under the crown: it hangs from the circlet (the ellipse rx, ry in the frame M_, as made by
    candle_crown; world units), is open over the face (`gap` degrees either side of the middle of the brow), and
    falls down both sides of the mask and over the back of the head.
    lengths: [(where, length), ...], `where` running from the edge beside the face (0) to the middle of the back (1),
    the same on both sides, lengths in head units: long lappets beside the mask, shorter over the shoulders, longest
    behind. over: what it rests on (head, mantle ...). hem / edge: bands along the hem and up both edges."""
    hu = rig.hu; a0 = math.radians(gap); rows = []
    for q, dz in ((.93, .01), (1.03, -drop * hu * .5), (1.06, -drop * hu)):
        rows.append([M_ @ V((rx * q * math.sin(a0 + (TAU - 2 * a0) * k / seg), -ry * q * math.cos(a0 + (TAU - 2 * a0) * k / seg), dz)) for k in range(seg + 1)])
    ws = [c[0] for c in lengths]; ls = [(c[1],) for c in lengths]
    Ls = [float(hermite(ws, ls, 1 - abs(1 - 2 * k / seg))[0]) * hu for k in range(seg + 1)]
    o = drape(rows, Ls, mat, centre=tuple(M_.translation), folds=folds, depth=depth, flare=flare, over=over, hem=hem, inner=inner, nv=nv, cols=seg,
              thick=thick, margin=.03, reach=reach, seed=seed, name=name, grad=.08, relax=.9, **kw)
    o['nrows'] = len(rows) + nv
    if edge: edge_band(o, o['nrows'], edge)
    return o

def band_ring(M_, rx, ry, prof, seg=28, mat='trim', name='band', **kw):
    """A hoop: the closed section prof [(radial offset, z), ...] swept round the ellipse rx, ry in the local XY
    plane of M_ (a crown's circlet, a collar)."""
    rows = [[M_ @ V(((rx + dr) * math.sin(TAU * k / seg), -(ry + dr) * math.cos(TAU * k / seg), dz)) for k in range(seg)] for dr, dz in prof]
    rows.append(rows[0])
    o = grid(rows, mat, closed_u=True, name=name, **kw); fix_normals(o)
    return o

def candle_crown(rig, rx=.42, ry=.47, z=.40, y=.02, tilt=-5, band=.11, heights=(.66, .40, .54, .34, .34, .54, .40), r=.055, mat='trim',
                 candle='bone', flame_h=.20, splay=5, scale=1.0, name='crown', seed=3):
    """The Bell-Warden's crown: a circlet round the head (ellipse rx, ry at head-local height z, tilted back by
    -tilt degrees) carrying one candle per entry of `heights`, the first at the centre front and the rest evenly
    round; every candle stands in a small cup, leans out by `splay` degrees, has a run of wax down one side and
    burns with a tiny flame. Lengths in head units (times scale). Returns (objects, the circlet's frame)."""
    hu = rig.hu * scale; M_ = rig.F['head'] @ T(0, y * hu, z * hu) @ R(tilt, 'X'); b = band * hu / 2; out = []; rnd = random.Random(seed)
    out.append(band_ring(M_, rx * hu, ry * hu, [(0, -b), (.022 * hu, -b * .7), (.012 * hu, 0), (.022 * hu, b * .7), (0, b), (-.03 * hu, b), (-.03 * hu, -b)], 28, mat, name))
    n = len(heights); rr = r * hu
    for i, h in enumerate(heights):
        a = TAU * i / n; h *= hu
        C = M_ @ T((rx * hu + .005) * math.sin(a), -(ry * hu + .005) * math.cos(a), b * .8) @ R(math.degrees(a), 'Z') @ R(splay, 'X')
        out.append(lathe([(rr * .7, -b * 1.2), (rr * 1.25, -b * .5), (rr * 1.7, .012), (rr * 1.8, .035), (rr * 1.15, .04)], mat, 8, name + '_cup', C, cap0=True, cap1=False))
        out.append(lathe([(rr, .02), (rr * .97, h * .6), (rr, h - .012), (rr * .8, h), (rr * .3, h + .006)], candle, 8, name + '_candle', C, cap0=False, tone=(1.0 if i % 2 else .93)))
        da = rnd.uniform(0, TAU); dl = rnd.uniform(.25, .5) * h                                    # a run of wax down one side
        out.append(tube([C @ V((rr * .95 * math.cos(da), rr * .95 * math.sin(da), h - .005 - dl * t)) for t in (0, .5, 1)], [rr * .42, rr * .36, rr * .5], candle, 5,
                        name=name + '_wax'))
        out.append(tube([C @ V((0, 0, h)), C @ V((0, 0, h + .03 * hu))], rr * .16, 'dark', 4, name=name + '_wick'))
        out.append(flame(C @ T(0, 0, h + .02 * hu) @ R(-splay, 'X'), h=flame_h * hu, r=flame_h * hu * .36, name=name + '_flame'))
    return out, M_

def _taut(pts):
    """The line of a cloth hung over a profile [(y, z), ...] given from the top down (y = how far back the body is
    at height z): it touches the profile only where the body stands out and runs straight between."""
    hull = [pts[0]]
    for p in pts[1:]:
        while len(hull) >= 2:
            (ya, za), (yb, zb) = hull[-2], hull[-1]
            if za - p[1] < 1e-9: break
            if yb < ya + (p[0] - ya) * (za - zb) / (za - p[1]) + 1e-9: hull.pop()
            else: break
        hull.append(p)
    return hull

def shroud(rig, over, levels, end_y, train=((0.0, 1.0, 0.0), (.45, 1.15, .06), (.80, .95, .22), (1.0, .30, .40)), mat='house', inner='house_dark', edge='trim',
           cols=18, step=.15, bend=.24, folds=4.6, depth=.075, margin=.035, reach=.6, thick=.022, x0=0.0, seed=4, name='shroud', fold_from=None,
           lining=2, border=None, curl=None, **kw):
    """The Bell-Warden's shroud, one sheet of cloth: it starts at the back of the head (under the crown), hangs down
    the back resting on whatever is there (`over`: head, body, robes, mantle), bends where it meets the ground and
    runs on as a train lying on the base.
    levels: [(world z, half-width, wrap), ...] from the top down to the ground: the cloth's half-width measured
            along the cloth, and how far its edges come forward round the body at that height (degrees: 100 wraps
            the head from temple to temple, 25 lies almost flat across the back).
    end_y: world y where the train ends; train: [(fraction of the train, half-width, bow), ...] with bow = how far
            the edges lag behind the middle (world units), which rounds the end of the train.
    folds / depth: long folds that start at height fold_from (default: the third level) and deepen to the ground,
    then run out along the train as low ridges. edge: material of a band along both sides and round the end;
    border: (material, columns) of a second, broader band inside it. curl: the train sweeps round to one side on
    the ground along an arc of this radius (world units; + toward the figure's left, +X; larger than the train's
    half-width). lining: how many columns from each edge keep their lining (the rest of the underside is never seen)."""
    tree = bvh_of(over); g = rig.ground + .014; rnd = random.Random(seed)
    lz = [l[0] for l in levels]; z_top = lz[0]; fold_from = fold_from if fold_from is not None else lz[min(2, len(lz) - 1)]
    def lev(z):
        z = max(min(z, lz[0]), lz[-1]); i = next(k for k in range(len(lz) - 1) if lz[k + 1] <= z + 1e-9)
        f = (lz[i] - z) / max(1e-9, lz[i] - lz[i + 1]); f = f * f * (3 - 2 * f)
        return levels[i][1] + (levels[i + 1][1] - levels[i][1]) * f, levels[i][2] + (levels[i + 1][2] - levels[i][2]) * f
    # 1. the line down the middle of the back: a taut string over the body's profile, then the bend and the train
    prof = []; z = z_top
    while z > g + bend:
        hit = tree.ray_cast(V((x0, 3.0, z)), V((0, -1, 0)), 6.0)[0]
        prof.append([hit.y + margin if hit is not None else None, z]); z -= step * .5
    known = [q for q in prof if q[0] is not None]
    for q in prof:
        if q[0] is None: q[0] = min(known, key=lambda k: abs(k[1] - q[1]))[0]
    line = [V((0, y, z)) for y, z in _taut([tuple(q) for q in prof])]
    yb = line[-1].y; cy = yb + bend; cz = g + bend
    line += [V((0, cy - bend * math.cos(a), cz - bend * math.sin(a))) for a in np.linspace(0, math.pi / 2, 7)[1:]]
    i_g = len(line) - 1; line.append(V((0, end_y, g)))
    dense = []
    for a, b in zip(line, line[1:]):
        m = max(1, int((b - a).length / .03)); dense += [a.lerp(b, k / m) for k in range(m)]
    dense.append(line[-1])
    for _ in range(40):                                           # round the corners of the string a little (ends and ground kept)
        dense = [dense[0]] + [(dense[k - 1] + dense[k] * 2 + dense[k + 1]) / 4 if dense[k].z > g + 1e-4 else dense[k] for k in range(1, len(dense) - 1)] + [dense[-1]]
    cum = [0.0]
    for a, b in zip(dense, dense[1:]): cum.append(cum[-1] + (b - a).length)
    s_g = cum[next(k for k, p in enumerate(dense) if p.z <= g + .02 + 1e-6)]; total = cum[-1]
    ss = [0.0]
    while ss[-1] < total - 1e-6:                                  # rows: closer together over the head and through the bend
        s = ss[-1]; d = step * (.55 if s < .8 else .62 if abs(s - s_g) < bend * 2.2 else 1.0); ss.append(min(total, s + d))
    if total - ss[-2] < step * .3: ss.pop(-2)
    def on_line(s):
        k = min(len(cum) - 2, max(0, int(np.searchsorted(cum, s, side='right')) - 1)); f = (s - cum[k]) / max(1e-9, cum[k + 1] - cum[k])
        p = dense[k].lerp(dense[k + 1], f); t = (dense[min(k + 2, len(dense) - 1)] - dense[max(k - 1, 0)]).normalized()
        return p, t
    ks = [max(1, round(folds)), max(1, round(folds * 1.8)), max(1, round(folds * .5))]; ph = [rnd.random() * TAU for _ in ks]; wt = [1.0, .4, .45]
    def fold(u): return max(-1.0, min(1.0, sum(w * math.sin(TAU * k * (u + 1) / 2 + p) for k, w, p in zip(ks, wt, ph)) / 1.25))
    S = V((1, 0, 0)); P = []; N = []; A = []; Q = []
    for s in ss:
        c, t = on_line(s); n0 = V((0, -t.z, t.y)); q = min(1.0, max(0.0, (s - (s_g - bend * 1.6)) / (bend * 1.6)))       # q: 0 hanging, 1 on the ground
        L, th = lev(c.z); bow = 0.0
        if s > s_g - bend * 1.6:
            f = min(1.0, max(0.0, (s - s_g) / max(1e-6, total - s_g))); i = next(k for k in range(len(train) - 1) if train[k + 1][0] >= f - 1e-9)
            w = (f - train[i][0]) / max(1e-9, train[i + 1][0] - train[i][0]); w = w * w * (3 - 2 * w)
            Lt = train[i][1] + (train[i + 1][1] - train[i][1]) * w; bow = train[i][2] + (train[i + 1][2] - train[i][2]) * w
            L = L + (Lt - L) * q; th = th * (1 - q)
        th = math.radians(max(th, .5)); R_ = L / th; row = []; nrm = []
        for i in range(cols + 1):
            u = -1 + 2 * i / cols; a = u * th
            row.append(c + V((x0, 0, 0)) + S * (R_ * math.sin(a)) - n0 * (R_ * (1 - math.cos(a))) - t * (bow * u * u))
            nrm.append((S * math.sin(a) + n0 * math.cos(a)).normalized())
        P.append(row); N.append(nrm); Q.append(q)
        amp = depth * min(1.0, max(0.0, (fold_from - c.z) / max(1e-6, fold_from - g) * 1.25)) ** .8
        if s > s_g: amp *= 1 - .7 * min(1.0, (s - s_g) / max(1e-6, total - s_g))
        A.append(amp)
    nr = len(P); req = np.zeros((nr, cols + 1))
    for j in range(nr):                                           # 2. what the cloth rests on
        if Q[j] >= 1.0: continue
        for i in range(cols + 1):
            hit = tree.ray_cast(P[j][i] + N[j][i] * 1.2, -N[j][i], 2.4)
            if hit[0] is not None:
                d = 1.2 - hit[3]
                if -margin < d < reach: req[j, i] = (d + margin) * (1 - Q[j])
    d = req.copy()
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            sh = np.roll(req, (dj, di), (0, 1))
            if di == 1: sh[:, 0] = req[:, 0]
            if di == -1: sh[:, -1] = req[:, -1]
            if dj == 1: sh[0] = req[0]
            if dj == -1: sh[-1] = req[-1]
            d = np.maximum(d, sh * (1.0 if (di == 0 and dj == 0) else .9))
    off = d.copy()
    for j in range(1, nr): off[j] = np.maximum(off[j], off[j - 1] - .45 * (ss[j] - ss[j - 1]))       # it hangs from what holds it out ...
    for j in range(nr - 2, -1, -1): off[j] = np.maximum(off[j], off[j + 1] - .9 * (ss[j + 1] - ss[j]))  # ... and bridges hollows above
    rows = []
    for j in range(nr):
        row = []
        for i in range(cols + 1):
            u = -1 + 2 * i / cols; f = fold(u); q = Q[j]
            p = P[j][i] + N[j][i] * (float(off[j, i]) + A[j] * (f * (1 - q) + (.55 + .45 * f) * q))
            if p.z < g: p.z = g
            row.append(p)
        rows.append(row)
    if curl:                                                      # the train turns aside on the ground: a plain bend about a vertical axis
        for row in rows:
            for p in row:
                if p.y > yb:
                    phi = (p.y - yb) / curl; l = p.x - x0
                    p.x = x0 + curl - (curl - l) * math.cos(phi); p.y = yb + (curl - l) * math.sin(phi)
    bw = border[1] if border else 0; mats = [mat] + ([edge] if edge else []) + ([border[0]] if border else [])
    def fm(v_, u_):
        if edge and (u_ == 0 or u_ == cols - 1 or v_ >= nr - 2): return 1
        if border and (u_ <= bw or u_ >= cols - 1 - bw or v_ >= nr - 2 - bw): return len(mats) - 1
        return 0
    o = grid(rows, mats if len(mats) > 1 else mat, name=name, fmat=fm if len(mats) > 1 else None, angle=180, grad=.10, **kw)
    fix_normals(o, outward_from=V((x0, rig.J['pelvis'].y - .4, rig.ground - 1.5)))
    if thick:
        n0_ = len(o.data.vertices); nu = cols + 1; solid(o, thick, -1, inner=inner, even=False); apply_mods(o); me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        def far_in(v): r_, c_ = divmod(v.index - n0_, nu); return lining <= c_ <= cols - lining and r_ < nr - 1 - lining
        kill = [f for f in bm.faces if all(n0_ <= v.index < 2 * n0_ for v in f.verts) and all(far_in(v) for v in f.verts)]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
    o['nrows'] = nr
    return o

def bell_staff(M_, above, below, r=.05, mat='bone', iron='dark', trim='trim', bell_r=.42, bell_h=.64, arch_w=.56, arch_h=1.45, bands=(), finial=.13,
               name='staff', pole_tone=.9, arch_r=1.0, **kw):
    """The Bell-Warden's staff: a tall pole (the frame's origin is where the hand grips it, +Z runs up it; above /
    below = its length either side) that ends in a lyre-shaped yoke (material `iron`, arch_r times as thick as the
    pole), lying in the local XZ plane, inside which the great bell hangs from the crown of the arch.
    arch_w = half-width of the arch, arch_h its height;
    bands: z positions of trim bands on the pole; finial: radius of the ring that tops the arch (0 = none).
    World units. Returns (objects, world position of the highest point, world position of the junction)."""
    out = [lathe([(r * .82, -below + .05), (r, -below * .55), (r, above * .5), (r * .9, above - .02)], mat, 8, name + '_pole', M_, tone=pole_tone)]
    out.append(lathe([(0.0, -below), (r * .75, -below + .03), (r * 1.25, -below + .10), (r * 1.3, -below + .24), (r * 1.0, -below + .27)], trim, 8, name + '_shoe', M_,
                     cap0=False, cap1=False))
    for zb in bands:
        out.append(lathe([(r * 1.02, zb - r * .9), (r * 1.34, zb - r * .5), (r * 1.34, zb + r * .5), (r * 1.02, zb + r * .9)], trim, 8, name + '_band', M_,
                         cap0=False, cap1=False))
    J = above
    out.append(lathe([(r * 1.05, J - .26), (r * 1.5, J - .22), (r * 1.25, J - .12), (r * 1.9, J - .05), (r * 2.1, J), (r * 1.6, J + .05), (r * .6, J + .08)], trim, 10,
                     name + '_collar', M_, cap0=False))
    prof = [(.10, .02), (.34, .07), (.72, .22), (.95, .43), (1.0, .62), (.90, .80), (.60, .93), (.26, .99), (0.0, 1.0)]
    ref = M_.to_3x3() @ V((0, 1, 0))
    for sg in (-1, 1):
        pts = [M_ @ V((sg * x * arch_w, 0, J + z * arch_h)) for x, z in prof]
        out.append(tube(pts, [(r * arch_r * (1.05 - .30 * i / (len(prof) - 1)), r * arch_r * (.80 - .2 * i / (len(prof) - 1))) for i in range(len(prof))], iron, 6,
                        ref=ref, name=name + '_arch', cap=False, tone=pole_tone))
        k = M_ @ V((sg * arch_w * 1.0, 0, J + .62 * arch_h))                                       # a gold stud where the arch is widest
        out.append(ball(k, r * 1.25, trim, 8, 5, name=name + '_stud'))
    top = J + arch_h
    out.append(lathe([(r * .5, top - .10), (r * 1.3, top - .07), (r * 1.5, top - .01), (r * 1.1, top + .04), (r * .55, top + .07), (r * .5, top + .13)], trim, 10,
                     name + '_boss', M_, cap0=True, cap1=True))
    out += bell(M_ @ T(0, 0, top - .12), r=bell_r, h=bell_h, name=name + '_bell', **kw)
    hi = top + .13
    if finial:                                                    # the eclipse: a plain ring on top
        out.append(torus(M_ @ T(0, 0, hi + finial * .92) @ R(90, 'X'), finial, finial * .22, trim, 18, 6, name + '_ring')); hi += finial * 2.14
    return out, M_ @ V((0, 0, hi)), M_ @ V((0, 0, J))

# ------------------------------------------------------------------------------------------------ weapons
def ribbon(p, down=(0, 0, -1), length=.6, width=.09, mat='house', wave=.07, out=(0, -1, 0), n=7, fork=True, thick=.012, name='ribbon', phase=0.0,
           **kw):
    """A strip of mourning cloth tied on at p and hanging / fluttering along `down`, rippling toward `out`."""
    p = V(p); dn = V(down).normalized(); o_ = V(out); o_ = (o_ - dn * o_.dot(dn)).normalized(); sd = dn.cross(o_); rows = []
    for i in range(n + 1):
        t = i / n; c = p + dn * (length * t) + o_ * (wave * math.sin(t * 5.5 + phase) * (.3 + t)); w = width / 2 * (.55 + .45 * min(1, t * 3))
        tw = .5 * math.sin(t * 3.1 + phase); s2 = (sd * math.cos(tw) + o_ * math.sin(tw))
        notch = (length * .12 if (fork and i == n) else 0)                # a swallow-tail cut in the end
        rows.append([c - s2 * w + dn * notch, c - dn * (notch * .6), c + s2 * w + dn * notch])
    o = grid(rows, mat, name=name, angle=180, grad=.2, **kw); solid(o, thick, 0, even=False)
    return o

def war_scythe(M_, above=2.3, below=1.1, blade_len=1.9, width=.30, curve=46, lean=-5, r=.043, mat='bone', blade_mat='steel', trim='trim',
               thick=.055, spur=.30, name='scythe', bands=(), pole_tone=.9, grip=None, grip_mat='leather', **kw):
    """War scythe (scythe-glaive): a scythe blade re-set in line with its pole. The frame's origin is where the rear
    hand grips, local +Z runs up the pole, and the cutting edge (the inside of the crescent) faces local +X.
    above / below: pole length either side of the origin; curve: how far the blade turns toward +X along its length
    (degrees), lean: its angle where it leaves the socket; spur: length of the thorn on the back of the heel;
    bands: z positions of trim bands on the pole; grip: (z0, z1) of a wrapped grip. World units.
    Returns (objects, world position of the tip)."""
    out = [lathe([(r * .86, -below), (r, -below * .6), (r, above * .5), (r * .92, above)], mat, 8, name + '_pole', M_, tone=pole_tone)]
    out.append(lathe([(0.0, -below - r * 5.5), (r * .8, -below - r * 2.2), (r * 1.3, -below - r * 1.2), (r * 1.35, -below + r * 2.0), (r * 1.05, -below + r * 2.4)],
                     trim, 8, name + '_butt', M_, cap0=False, cap1=False))
    for zb in bands:
        out.append(lathe([(r * 1.02, zb - r * .9), (r * 1.32, zb - r * .5), (r * 1.32, zb + r * .5), (r * 1.02, zb + r * .9)], trim, 8, name + '_band', M_,
                         cap0=False, cap1=False))
    if grip:                                                    # a wrapped grip: ribbed sleeve round the pole
        g0, g1 = grip; n = max(3, int((g1 - g0) / (r * 1.5))); prof = []
        for i in range(n + 1):
            z = g0 + (g1 - g0) * i / n; prof += [(r * 1.10, z - r * .2), (r * 1.26, z + r * .25)]
        out.append(lathe(prof, grip_mat, 8, name + '_grip', M_, cap0=False, cap1=False, tone=.8))
    z0 = above
    out.append(lathe([(r * 1.2, z0 - .34), (r * 1.34, z0 - .30), (r * 1.22, z0 - .10), (r * 1.5, z0 - .02), (r * 1.2, z0 + .05), (r * .5, z0 + .10)], 'dark', 8,
                     name + '_socket', M_, cap0=False))
    for zc in (z0 - .32, z0 - .03):
        out.append(lathe([(r * 1.3, zc - .028), (r * 1.62, zc - .012), (r * 1.62, zc + .012), (r * 1.3, zc + .028)], trim, 8, name + '_collar', M_, cap0=False, cap1=False))
    # blade: the spine is a curve turning from `lean` to `lean + curve`; the edge lies inside it
    n = 14; sx, sz = -width * .30, z0 + .03; spine = []
    for i in range(n + 1):
        t = i / n; ang = math.radians(lean + curve * t ** 1.1); spine.append((sx, sz, ang, t))
        sx += math.sin(ang) * blade_len / n; sz += math.cos(ang) * blade_len / n
    edge = []
    for x, z, ang, t in spine:
        w = width * (.60 + .40 * min(1.0, t / .14) ** .7) * (1 - t) ** .62 + .002
        edge.append((x + math.cos(ang) * w, z - math.sin(ang) * w))
    back = [(x, z) for x, z, ang, t in spine]
    # the heel: a thorn on the back of the spine, sweeping up and back
    i0 = 2; (xa, za), (xb, zb) = back[i0 - 1], back[i0]
    thorn = [(xa, za), (xb - spur * .72, zb + spur * .95), (xb + .004, zb + .03)]
    ol = [(-r * .95, z0 - .01)] + back[:i0 - 1] + thorn + back[i0 + 1:] + edge[::-1][1:] + [(r * .95, z0 - .01)]
    out.append(_edge_plate_x(ol, thick, blade_mat, M_, name + '_blade', **kw))
    # the reinforced back of the blade
    rib = [M_ @ V((x + math.cos(a) * .012, 0, z - math.sin(a) * .012)) for x, z, a, t in spine[i0 + 1:-2]]
    out.append(tube(rib, [(thick * (.62 - .3 * i / len(rib)), .016) for i in range(len(rib))], blade_mat, 6, ref=M_.to_3x3() @ V((0, 1, 0)), name=name + '_rib', tone=.78))
    return out, M_ @ V((spine[-1][0], 0, spine[-1][1]))

def _edge_plate_x(outline, thick, mat, M_, name, bev=None, **kw):
    """Flat blade from an outline [(x, z)] in the local XZ plane, with ground (bevelled) edges."""
    o = prism(outline, thick, mat, M_, name, angle=30, **kw)
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = bev if bev is not None else thick * .46; b.segments = 1; b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(60)
    return o
