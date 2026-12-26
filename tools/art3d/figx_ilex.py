"""House Ilex extras for the figure kit (figkit.py): the Wayfarers' own gear and the generators the kit has not got.
Used by fig_ilex_blade.py and fig_ilex_champion.py.

  fitting     bvh_of  push_out (move a point outside everything it must rest on)  spline
  motif       holly (spined holly leaf plate)  holly_sprig  scallops (hem lengths for a holly-leaf dagged hem)
  cloth       wayfarer_cloak (cloak that covers the shoulders, front edges from the throat out to the arms)
              wrap_ring (a thick wrap of cloth: scarf, rolled cuff)  ribbon (free flying strip: scarf end, jesses)
              fit_strap (strap laid on whatever is under it: body, coat and cloak)  mantle (dagged shoulder cape)
  gear        rucksack  trail_lantern  leaf_spear  knife  horn  flask  bracer
  champion    falcon_glove  hawk  leaf_mask  astrolabe  map_case
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import figkit
from figkit import *

V = Vector
TAU = math.tau


# ------------------------------------------------------------------------------------------------ fitting
def bvh_of(*objs):
    """BVH tree of the objects as they stand (modifiers applied)."""
    return figkit._bvh(flat_list(*objs))


def push_out(p, d, bvh, margin=.03, reach=.6, far=4.0, snap=False):
    """The point p moved along the direction d until it lies `margin` outside the outermost surface it would
    otherwise be under. Surfaces further than `reach` out (an arm held away, a weapon) are ignored, as in drape().
    snap=True also pulls the point in when it is outside, so it always ends up lying on the surface."""
    p = V(p); d = V(d).normalized()
    if bvh is None: return p
    hit = bvh.ray_cast(p + d * far, -d, far + 1.5)
    if hit[0] is None: return p
    s = far - hit[3]
    if s > reach:
        s = -9.0; q = p + d * reach; left = reach + 1.5
        for _ in range(8):
            h2 = bvh.ray_cast(q, -d, left)
            if h2[0] is None: break
            if h2[1].dot(d) > 0: s = (h2[0] - p).dot(d); break
            left -= h2[3] + 1e-3; q = h2[0] - d * 1e-3
    if s < -8: return p
    return p + d * (s + margin) if (snap or s > -margin) else p


def lay_on(p, d, bvh, margin=.012, far=4.0, up=(0, 0, 1)):
    """Frame for a flat thing (a brooch, a badge) pinned on the outermost surface met along the direction d through
    the point p: its origin lies `margin` off the surface, its local -Y points out along the surface normal there and
    its local +Z follows `up` as nearly as it can. Returns None when nothing is hit."""
    p = V(p); d = V(d).normalized(); hit = bvh.ray_cast(p + d * far, -d, far + 2.0)
    if hit[0] is None: return None
    n = V(hit[1]).normalized()
    if n.dot(d) < 0: n = -n
    return look(hit[0] + n * margin, n, up=V(up))


def split_off(o, mats, name, to=None, **props):
    """Move the faces of object o that use the materials `mats` into a new object with the same modifiers and
    settings (so it can have its own paint options: tone=..., grad=...). to: material name the new part gets instead."""
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.name = name
    for ob, keep in ((o, False), (c, True)):
        me = ob.data; bm = bmesh.new(); bm.from_mesh(me); names = [m.name for m in me.materials]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (names[f.material_index] in mats) != keep], context='FACES')
        bm.to_mesh(me); bm.free(); me.update()
    if to:
        for i, m in enumerate(c.data.materials):
            if m.name in mats: c.data.materials[i] = M(to)
    for k, v in props.items(): c[k] = v
    return c


def spline(pts, n):
    """n + 1 points along a smooth (Catmull-Rom) curve through pts."""
    P = [V(p) for p in pts]
    if len(P) == 2: return [P[0].lerp(P[1], i / n) for i in range(n + 1)]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; segs = len(P) - 3; out = []
    for i in range(n + 1):
        u = segs * i / n; k = min(int(u), segs - 1); t = u - k
        p0, p1, p2, p3 = P[k:k + 4]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


# ------------------------------------------------------------------------------------------------ the holly motif
def _holly_w(t, lobes=4, valley=.5, sharp=1.5):
    """Half-width (0..1) of a holly leaf at t = 0 (stem) .. 1 (tip): a leaf outline whose edge is drawn out to
    spines with hollow curves between them."""
    env = math.sin(math.pi * min(1.0, max(0.0, t)) ** .82) ** .72
    g = (1 - abs(math.sin(math.pi * lobes * t))) ** sharp
    return env * (valley + (1 - valley) * g)


def holly(M_, length=.4, width=.2, mat='house', lobes=4, curl=.12, cup=.30, thick=.014, valley=.5, name='holly', **kw):
    """A holly leaf: plate in the local XZ plane of M_, stem at the origin, tip along +Z, face toward local -Y.
    lobes - 1 spines on each side and one at the tip; curl bends the tip toward -Y; cup raises the edges."""
    nr = lobes * 4; rows = []
    for i in range(nr + 1):
        t = i / nr; w = width / 2 * _holly_w(t, lobes, valley) + .002; y = -curl * length * t * t
        rows.append([(-w, y - cup * w, t * length), (0, y, t * length), (w, y - cup * w, t * length)])
    o = grid(rows, mat, name=name, M_=M_, angle=40, **kw)
    if thick: solid(o, thick, 0)
    return o


def holly_sprig(M_, size=.3, mat='house', berry='trim', n=3, spread=46, name='sprig', berries=3, **kw):
    """A sprig: n holly leaves fanned from the origin (the middle one along local +Z) and a cluster of berries."""
    out = []
    for k in range(n):
        a = (k - (n - 1) / 2) * spread; s = 1.0 - .12 * abs(k - (n - 1) / 2)
        out.append(holly(M_ @ R(a, 'Y') @ R(-10 - 6 * (k % 2), 'X'), size * s, size * .52 * s, mat, name=name + '_leaf', **kw))
    for k in range(berries):
        a = TAU * k / max(1, berries) + .5; r = size * .085
        out.append(ball((r * .9 * math.cos(a), -r * 1.1, r * .9 * math.sin(a) + r * .6), r, berry, 6, 4, name=name + '_berry', M_=M_))
    return out


def scallops(length, dags, amp=.10, sharp=1.6, per=6, closed=False, phase=0.0):
    """Hem lengths for drape(length=...): `dags` holly spines (long points with hollow curves between them).
    Use with cols=dags * per so every point gets its own column. amp: point length as a fraction of `length`.
    closed=True for a closed ring of cloth (a skirt, a mantle). phase=.5 starts on a point instead of a notch."""
    n = dags * per; out = []
    for i in range(n if closed else n + 1):
        f = (i / per + phase) % 1.0; s = 1 - abs(2 * f - 1)        # 0 at the notch between two dags, 1 at the point
        out.append(length * (1 - amp + 2 * amp * s ** sharp))
    return out


# ------------------------------------------------------------------------------------------------ cloth
def wayfarer_cloak(rig, over, length=4.8, mat='house', inner='house_dark', rows=None, n=18, fit=None, pad=.10, name='cloak',
                   dags=0, amp=.07, per=6, snap=False, **kw):
    """Travelling cloak that sits on the shoulders: a collar round the neck, the shoulders covered, and the front
    edges running from the throat out to the arms, so the chest shows between them. It then hangs `length` head units.
    rows: (z, half-width, back depth, front depth, wrap degrees from the centre of the back, tilt) in chest head units
    (wrap may be a pair (left, right) for a cloak thrown back off one shoulder),
    where tilt (0..1) says how much that row is fitted upward rather than outward. fit: objects the shoulder part must
    lie on (default: `over`). dags: holly points along the hem. snap=True lays the shoulder part down onto the body
    (rows drawn generously large then hug the shoulders). Other keywords go to drape()."""
    hu = rig.hu
    rows = rows or [(1.34, .50, .50, .44, 172, 1.0), (1.30, .94, .62, .52, 152, .9), (1.22, 1.38, .70, .52, 130, .65),
                    (1.00, 1.66, .76, .50, 114, .25), (.70, 1.74, .80, .46, 106, .0)]
    bv = bvh_of(fit if fit is not None else over); upper = []
    for z, a, db, df, wrap, tilt in rows:
        row = []; wl, wr = wrap if hasattr(wrap, '__len__') else (wrap, wrap)
        for k in range(n + 1):
            az = math.radians(180 - wl + (wl + wr) * k / n); s_, c_ = math.sin(az), math.cos(az)
            p = rig.at('chest', ((a + pad) * s_, -((df if c_ > 0 else db) + pad) * c_ + .03, z))
            d = rig.dir('chest', (s_, -c_, 0)) * (1 - tilt) + rig.dir('chest', (0, 0, 1)) * tilt
            row.append(push_out(p, d, bv, margin=.035, reach=.5, snap=snap))
        upper.append(row[::-1])
    L = length * hu
    if dags: kw.setdefault('cols', dags * per)
    o = drape(upper, scallops(L, dags, amp, per=per) if dags else L, mat, centre=rig.at('chest', (0, 0, .5)), over=over, inner=inner,
              name=name, **kw)
    return o


def mantle(rig, over, length=.75, mat='house', inner='house_dark', dags=10, amp=.20, per=6, rows=None, pad=.07, n=28, fit=None, name='mantle',
           sharp=1.6, phase=0.0, snap=False, **kw):
    """Shoulder cape (a pelerine): a ring of cloth from the collar out over the shoulders, hanging `length` head units
    below the shoulder line with a holly-dagged hem. rows: (z, half-width, back depth, front depth, tilt) in chest head
    units (tilt 0..1 = fitted upward rather than outward). The front centre is a notch between two points; phase=.5
    puts a point there. snap=True lays the shoulder part down onto what is under it (rows drawn generously large
    then hug the shoulders) instead of leaving it where the rows put it. Other keywords go to drape()."""
    hu = rig.hu
    rows = rows or [(1.36, .50, .50, .46, 1.0), (1.33, .92, .62, .56, .9), (1.25, 1.34, .72, .62, .65), (1.06, 1.58, .78, .66, .3)]
    bv = bvh_of(fit if fit is not None else over); upper = []
    for z, a, db, df, tilt in rows:
        row = []
        for k in range(n):
            az = TAU * (k + .5) / n; s_, c_ = math.sin(az), math.cos(az)
            p = rig.at('chest', ((a + pad) * s_, -((df if c_ > 0 else db) + pad) * c_ + .03, z))
            d = rig.dir('chest', (s_, -c_, 0)) * (1 - tilt) + rig.dir('chest', (0, 0, 1)) * tilt
            row.append(push_out(p, d, bv, margin=.035, reach=.5, snap=snap))
        upper.append(row)
    kw.setdefault('folds', dags / 2); kw.setdefault('depth', .05); kw.setdefault('flare', .12); kw.setdefault('nv', 6)
    c = rig.at('chest', (0, 0, .6)); c.z = -.3 * hu          # (drape() adds the top row's height to the centre's z to find a point inside)
    return drape(upper, scallops(length * hu, dags, amp, sharp, per, closed=True, phase=phase), mat, centre=c, closed=True, over=over,
                 inner=inner, cols=dags * per, name=name, **kw)


def wrap_ring(M_, rx, ry, a, b, mat='cloth', n=24, seg=8, back=None, lump=.12, seed=1, name='wrap', rise=0.0, twist=3, ridge=.14, **kw):
    """A thick wrap of cloth lying in a closed loop (a scarf round the neck, a rolled cuff): loop in the local XY plane
    of M_ with half-widths rx (local X) and ry (toward local -Y, the front; `back` = the half-depth behind if it
    differs). a / b: half-height and half-thickness of the roll; lump: unevenness of the roll; rise: how much higher
    the front of the loop sits than the back; twist / ridge: the roll is wrung: a fold line winds round it."""
    rnd = random.Random(seed); ph = [rnd.random() * TAU for _ in range(4)]; rings = []
    back = ry if back is None else back
    for i in range(n):
        th = TAU * i / n; s_, c_ = math.sin(th), math.cos(th)
        q = 1 + lump * (.6 * math.sin(3 * th + ph[0]) + .4 * math.sin(5 * th + ph[1]))
        q2 = 1 + lump * (.6 * math.sin(2 * th + ph[2]) + .4 * math.sin(7 * th + ph[3]))
        c = V((rx * s_, -(ry if c_ > 0 else back) * c_, rise * c_ + lump * a * .5 * math.sin(4 * th + ph[1])))
        out_ = V((s_ / max(rx, 1e-6), -c_ / max(ry if c_ > 0 else back, 1e-6), 0)).normalized()
        up = V((0, 0, 1)); row = []
        for k in range(seg):
            ang = TAU * k / seg; f = 1 + ridge * math.cos(2 * (ang - twist * th) + ph[3])
            row.append(M_ @ (c + out_ * (math.cos(ang) * b * q2 * f) + up * (math.sin(ang) * a * q * f)))
        rings.append(row)
    rings.append(rings[0])
    o = loft(rings, mat, False, False, name, angle=180, **kw); fix_normals(o)
    return o


def face_wrap(rig, mat='cloth', top=.25, bottom=-.40, half=118, pad=.06, side_pad=.11, thick=.03, nose=.085, name='face_wrap', n=16, scale=1.0,
              edge=None, slope=0.0, lip=0.0, roll=True, fr=(.10, .28, .50, .72, .90, 1.0), **kw):
    """Cloth pulled up over the nose: covers the lower face from `top` (head units above the head joint; the eyes are
    at about .30) down to `bottom` (under the chin at -.40), and round the cheeks to `half` degrees each side. Its top
    edge is rolled (roll=False: plain, for a wind that lies under another). side_pad: clearance at the sides, where it
    lies over a coif or hood. edge: material of the rolled top edge. slope: the lower edge runs down across the face
    (head units lower at the figure's left ear, higher at the right); lip: how far the lower edge stands off, so that
    it reads as lying over the wind below. fr: where the rows are, as fractions of the way down."""
    hu = rig.hu * scale; F = rig.F['head']
    prof = [(-.45, .30, .34), (-.26, .30, .36), (-.19, .31, .42), (-.06, .34, .45), (.09, .37, .46), (.24, .39, .47), (.39, .40, .47)]   # z, rx, front
    def rad(z):
        for (z0, x0, f0), (z1, x1, f1) in zip(prof, prof[1:]):
            if z <= z1: t = min(1, max(0, (z - z0) / (z1 - z0))); return x0 + (x1 - x0) * t, f0 + (f1 - f0) * t
        return prof[-1][1:]
    spec = ([(top + .02, 0.0, 0.0), (top + .035, 0.0, .045)] if roll else []) + [(top, 0.0, .03 if roll else 0.0)] \
        + [(top + (bottom - top) * f, f, 0.0) for f in fr]                                  # z, fraction down, roll
    rows = []
    for z0, f, rl in spec:
        row = []
        for k in range(n + 1):
            az = math.radians(-half + 2 * half * k / n); s_, c_ = math.sin(az), math.cos(az)
            z = z0 - slope * s_ * f; rx, rf = rad(z)
            p_ = pad + (side_pad - pad) * min(1.0, abs(az) / math.radians(70)) ** 2 + rl + lip * f * f
            nb = nose * math.exp(-((z - .13) / .12) ** 2) * math.exp(-(az / math.radians(24)) ** 2)
            dn = .05 * max(0, c_) * min(1, f * 3) * min(1, max(0, top - z) / .3)            # it hangs a little off the chin
            row.append(F @ (V(((rx + p_) * s_, -(rf + p_ + nb + dn) * max(c_, -.35) - .02, z)) * hu))
        rows.append(row)
    ne = 2 if roll else 0
    o = grid(rows, [mat, edge] if edge else mat, name=name, angle=180, fmat=(lambda v, u: 1 if v < ne else 0) if edge else None, **kw)
    fix_normals(o, outward_from=F @ (V((0, 0, 0)) * hu)); solid(o, thick, -1, even=False)
    return o


def ribbon(pts, width, mat='cloth', thick=.02, n=14, up=(0, 0, 1), wave=0.0, waves=2.0, cupped=.18, twist=0.0, inner=None, name='ribbon',
           phase=0.0, **kw):
    """A free strip of cloth through the points pts (smoothed): a flying scarf end, a pennon, a jess.
    width: one number or a list along the strip; up: which way the strip's width runs (it stays square to the path);
    wave / waves: amplitude and count of ripples toward the end; twist: degrees of turn along its length."""
    P = spline(pts, n); out = []
    ws = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(width)), width) if hasattr(width, '__len__') else [width] * (n + 1)
    fr = path_frames(P, ref=V(up))
    for i, (p, d, r, b) in enumerate(fr):
        t = i / n; a = math.radians(twist * t)
        r2 = r * math.cos(a) + b * math.sin(a); b2 = d.cross(r2)
        c = p + b2 * (wave * t ** 1.3 * math.sin(TAU * waves * t + phase))
        w = ws[i] / 2
        out.append([c - r2 * w + b2 * (cupped * w), c, c + r2 * w + b2 * (cupped * w)])
    o = grid(out, mat, name=name, angle=180, **kw)
    if thick: solid(o, thick, 0, inner=inner, even=False)
    return o


def fit_strap(rig, pts, bvh, mat='leather', width=.14, margin=.022, n=18, bone='chest', centre=(0, 0, .45), thick=.028, reach=.30,
              name='strap', smooth=2, **kw):
    """A strap laid on whatever is under it. pts: control points in the bone's head units, near the surface; each
    sample is moved along the line from `centre` (bone head units) through it until it rests on the things in bvh.
    Returns the object (and the world path as .path)."""
    hu = rig.hu; C = rig.at(bone, centre); P = spline([rig.at(bone, p) for p in pts], n); S = []; D = []
    for p in P:
        d = (p - C).normalized(); D.append(d); S.append(push_out(p - d * .12 * hu, d, bvh, margin=margin, reach=reach + .12 * hu, snap=True))
    for _ in range(smooth):                                   # ease out sudden steps (a fold, the edge of the cloak)
        r = [(S[i] - C).dot(D[i]) for i in range(len(S))]
        r2 = [max(r[i], .5 * r[i] + .25 * (r[max(i - 1, 0)] + r[min(i + 1, len(r) - 1)])) for i in range(len(r))]
        S = [S[i] + D[i] * (r2[i] - r[i]) for i in range(len(S))]
    rows = [[], []]
    for i, p in enumerate(S):
        t = (S[min(i + 1, n)] - S[max(i - 1, 0)]).normalized(); s_ = t.cross(D[i]).normalized()
        rows[0].append(p + s_ * (width * hu / 2)); rows[1].append(p - s_ * (width * hu / 2))
    o = grid(rows, mat, name=name, **kw); fix_normals(o, outward_from=C); solid(o, thick, 1)
    o['path'] = [tuple(p) for p in S]
    return o


def wayfarer_hat(rig, mat='leather', band='house', brim=1.2, crown=.50, height=.62, droop=.10, slouch=.07, tilt=(0, -4), z=.60, lean=.20, tip=.14,
                 seg=28, name='hat', scale=1.0, band_h=.17, **kw):
    """Wide slouch hat with a soft pointed crown. brim / crown radii and height in head units; droop: how far the brim
    hangs at its edge; slouch: the brim dips front and back and lifts at the sides; lean: the crown's tip leans back;
    tilt: (forward, sideways) degrees. Returns (objects, the hat's frame)."""
    hu = rig.hu * scale; Mh = rig.F['head'] @ T(0, -.02 * hu, z * hu) @ R(tilt[0], 'X') @ R(tilt[1], 'Y')
    def bz(q, a):
        f = max(0.0, (q - crown) / (brim - crown))
        return -droop * f ** 1.5 - slouch * f ** 2 * math.cos(2 * a) + .03 * f ** 2 * math.sin(3 * a + 1.0)
    def pt(q, a, zz, off=0.0): return Mh @ (V((q * math.sin(a), -q * math.cos(a) * 1.06 + off, zz)) * hu)
    rows = []; kinds = []
    for q, lift in ((brim, 0.0), (brim * .985, .03), (brim * .86, .032), (brim * .70, .032), (crown * 1.20, .034)):
        rows.append([pt(q, TAU * k / seg, bz(q, TAU * k / seg) + lift) for k in range(seg)]); kinds.append(0)
    #        radius  height                 band?
    prof = [(1.07, .035, 0), (1.075, .05, 1), (1.05, .05 + band_h, 1), (.985, .06 + band_h, 0), (.93, height * .58, 0), (.80, height * .80, 0),
            (.60, height * .95, 0), (.34, height + tip * .6, 0), (.10, height + tip * .95, 0)]
    for q, zz, kd in prof:
        off = lean * max(0.0, (zz - band_h) / height) ** 2
        rows.append([pt(crown * q * (1 - .05 * math.cos(TAU * k / seg) * min(1, zz / height)), TAU * k / seg, zz, off) for k in range(seg)]); kinds.append(kd)
    fm = lambda v, u: 1 if (kinds[v] == 1 and kinds[v + 1] == 1) else 0
    o = grid(rows, [mat, band], closed_u=True, cap1=True, name=name, fmat=fm, angle=50, **kw)
    under = [[pt(q, TAU * k / seg, bz(q, TAU * k / seg) - .028) for k in range(seg)] for q in (brim, brim * .86, brim * .70, crown * .92)]
    u = grid(under, mat, closed_u=True, name=name + '_under', tone=.62, **kw)
    fix_normals(o, outward_from=Mh @ V((0, 0, .1 * hu))); fix_normals(u, outward_from=Mh @ V((0, 0, .6 * hu)))
    edge = [pt(brim, TAU * k / seg, bz(brim, TAU * k / seg) + .004) for k in range(seg)]
    e = figkit._closed_tube(edge, .026 * hu, mat, 5, Mh.to_3x3() @ V((0, 0, 1)), name + '_edge', tone=.72)
    return [o, u, e], Mh


# ------------------------------------------------------------------------------------------------ gear
def rucksack(M_, w=.52, d=.27, h=.58, mat='leather', roll='cloth', buckle='trim', name='pack', pot=True, rope=True, **kw):
    """Traveller's pack. M_: origin at the middle of the face that lies against the back, local +Y away from the
    wearer, +Z up. A soft sack with a flap and two buckled straps, side pockets, a bedroll strapped on top, a tin
    cup and a coil of rope at the sides. Sizes in world units."""
    out = []; rings = []
    #        z      half-w  depth  power
    prof = [(-.50, .30, .40, 2.4), (-.46, .44, .78, 2.8), (-.30, .50, .98, 3.0), (-.02, .50, 1.0, 3.0), (.24, .47, .92, 2.8), (.40, .40, .74, 2.6),
            (.47, .26, .46, 2.3)]
    for z, hw, dd, pw in prof:
        row = []
        for k in range(14):
            a = TAU * k / 14; ca, sa = math.cos(a), math.sin(a); e = 2 / pw
            x = hw * w * math.copysign(abs(sa) ** e, sa)
            y = dd * d * .5 * (1 - math.copysign(abs(ca) ** e, ca))
            row.append(M_ @ V((x, y, z * h)))
        rings.append(row)
    o = loft(rings, mat, True, True, name, angle=60, **kw); fix_normals(o); out.append(o)
    # flap over the top, coming down the outer face
    fl = []
    for z, yy, hw in ((.30, -.02, .44), (.49, .10, .44), (.53, .50, .45), (.47, .88, .46), (.28, 1.035, .47), (.06, 1.05, .46), (-.02, 1.045, .40)):
        fl.append([M_ @ V((hw * w * 2 * x, yy * d, z * h)) for x in (-.5, -.25, 0, .25, .5)])
    f = grid(fl, mat, name=name + '_flap', angle=50, tone=.82, **kw); fix_normals(f, outward_from=M_ @ V((0, d * .5, 0))); solid(f, .022, 1); out.append(f)
    for sx in (-.24, .24):                                     # two straps with buckles down the outer face
        sp = [M_ @ V((sx * w, yy * d + .012, z * h)) for z, yy in ((.26, 1.06), (.04, 1.075), (-.20, 1.06), (-.36, 1.0))]
        out.append(ribbon(sp, .058, mat, .014, 6, up=M_.to_3x3() @ V((1, 0, 0)), cupped=0, name=name + '_fstrap', tone=.62))
        out.append(box((.085, .03, .07), buckle, M_ @ T(sx * w, d * 1.085, -.06 * h), name + '_buckle', bev=.008))
    for sx in (-1, 1):                                         # side pockets
        out.append(box((.09, d * .62, h * .36), mat, M_ @ T(sx * (w * .5 + .02), d * .52, -.20 * h), name + '_pocket', bev=.03, angle=50, tone=.9, **kw))
    if roll:                                                   # bedroll across the top
        Mr = M_ @ T(0, d * .50, .50 * h + .105) @ R(90, 'Y'); rr = .115; L = w * .66
        prof = [(.02, -L), (rr * .93, -L + .004), (rr, -L + .05), (rr * 1.03, 0), (rr, L - .05), (rr * .93, L - .004), (.02, L)]
        out.append(lathe(prof, roll, 12, name + '_roll', Mr, angle=50, tone=.95, **kw))
        for sg in (-1, 1):                                     # the rolled end shows as a spiral: two inner steps
            out.append(lathe([(rr * .62, sg * (L + .010)), (rr * .30, sg * (L + .022)), (0.0, sg * (L + .022))][::sg], roll, 10, name + '_rollend', Mr, cap0=False, cap1=False, tone=.78))
        for x in (-.50, .50):
            out.append(lathe([(rr * 1.06, x * L - .022), (rr * 1.09, x * L), (rr * 1.06, x * L + .022)], 'leather', 12, name + '_rollstrap', Mr, cap0=False, cap1=False, tone=.7))
            out.append(box((.05, .028, .045), buckle, M_ @ T(x * L, d * .50 + rr * 1.04, .50 * h + .105), name + '_rollbuckle', bev=.006))
    if pot:                                                    # tin cup hung at the left side
        Mc = M_ @ T(w * .5 + .085, d * .78, -.30 * h) @ R(12, 'Y')
        out.append(lathe([(.058, -.075), (.066, -.07), (.072, .055), (.078, .06), (.066, .058), (.058, -.05)], 'steel', 10, name + '_cup', Mc, cap0=True, cap1=False, tone=.8))
        out.append(torus(Mc @ T(0, .078, 0) @ R(90, 'Y'), .034, .010, 'steel', 8, 4, name + '_cuphandle', tone=.8))
        out.append(tube([M_ @ V((w * .5 + .02, d * .70, -.06 * h)), M_ @ V((w * .5 + .085, d * .78, -.30 * h + .06))], .009, 'leather', 4, name=name + '_cupcord'))
    if rope:                                                   # coil of rope at the right side
        Mc = M_ @ T(-w * .5 - .045, d * .56, -.02 * h) @ R(90, 'Y') @ R(8, 'X')
        for k in range(3):
            out.append(torus(Mc @ T(0, 0, (k - 1) * .034), .105 - .006 * abs(k - 1), .020, 'cloth', 12, 5, name + '_rope', tone=(.78, .68, .50)))
        out.append(lathe([(.026, -.06), (.03, 0), (.026, .06)], 'leather', 6, name + '_ropetie', Mc @ T(.105, 0, 0) @ R(90, 'X'), tone=.7))
    return out


def trail_lantern(M_, size=.34, mat='dark', cap='trim', glow='glow', chain_len=.10, name='lantern', swing=0.0, **kw):
    """Traveller's lantern hanging below the origin of M_ (where the fist holds its ring): a short chain, a bail,
    a six-sided cage with a peaked cap, and a small flame inside. size = width of the cage (world units)."""
    s = size; out = []; Mh = M_ @ R(swing, 'X')
    out.append(torus(M_ @ T(0, 0, -s * .13) @ R(90, 'X'), s * .13, s * .034, cap, 10, 5, name + '_ring'))
    top = -s * .26 - chain_len                                 # top of the bail
    if chain_len > .03:
        out.append(chain([Mh @ V((0, 0, -s * .25)), Mh @ V((0, 0, top + .01))], s * .045, mat, name + '_chain'))
    hgt = s * 1.18; z1 = top - s * .34                         # z1: the shoulder of the cap, the cage hangs below it
    bail = [Mh @ V((s * .40 * math.cos(a), 0, z1 + s * .02 + (top - z1) * math.sin(a))) for a in np.linspace(0, math.pi, 9)]
    out.append(tube(bail, s * .028, mat, 5, name=name + '_bail'))
    Mc = Mh @ R(30, 'Z')
    out.append(lathe([(s * .05, z1 + s * .30), (s * .10, z1 + s * .24), (s * .17, z1 + s * .12), (s * .52, z1 - s * .02), (s * .58, z1 - s * .07), (s * .46, z1 - s * .09)],
                     cap, 6, name + '_cap', Mc, cap0=True, cap1=False, **kw))
    out.append(ball((0, 0, z1 + s * .33), s * .06, cap, 6, 4, name=name + '_knob', M_=Mc))
    zb = z1 - hgt
    out.append(lathe([(s * .44, zb + s * .10), (s * .56, zb + s * .06), (s * .56, zb - s * .02), (s * .40, zb - s * .08), (s * .16, zb - s * .10)],
                     cap, 6, name + '_foot', Mc, cap0=False, cap1=True, **kw))
    for k in range(6):                                         # cage bars at the corners, and a hoop round the middle
        a = TAU * k / 6; x, y = s * .47 * math.cos(a), s * .47 * math.sin(a)
        out.append(tube([Mc @ V((x, y, z1 - s * .06)), Mc @ V((x, y, zb + s * .08))], s * .034, mat, 4, name=name + '_bar'))
    out.append(lathe([(s * .485, z1 - hgt * .50 - s * .025), (s * .50, z1 - hgt * .50), (s * .485, z1 - hgt * .50 + s * .025)], mat, 6, name + '_hoop', Mc, cap0=False, cap1=False))
    # the light: a small flame on a stub of candle (keep it small: it blooms in the game)
    out.append(lathe([(s * .13, zb + s * .08), (s * .13, zb + s * .30), (s * .03, zb + s * .32)], 'bone', 6, name + '_candle', Mc, cap0=False, tone=.9))
    out.append(flame(Mc @ T(0, 0, zb + s * .30), s * .62, s * .20, glow, 6, name + '_flame'))
    return out


def leaf_spear(M_, above=2.2, below=2.4, head=.66, width=.26, mat='wood', blade_mat='steel', trim='trim', r=.042, name='spear', grip=.36,
               lugs=True, lobes=3, pennon=None, **kw):
    """Wayfarer's spear in the frame M_ (origin at the grip, +Z toward the head, the blade's edges toward +-X): a
    holly-leaf blade (spined edges), a collar with lugs, and a leather binding where the hand holds it."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft'); z0 = above; w = width / 2
    prof = [(z0 - .03, -r * .8, r * .8)]
    nr = lobes * 4
    for i in range(1, nr + 1):
        t = i / nr; x = w * _holly_w(.04 + .96 * t, lobes, .62, 1.3) + (.004 if i == nr else 0)
        prof.append((z0 + head * t, -x, x))
    out.append(blade(prof, width * .26, blade_mat, M_, name + '_head', **kw))
    out.append(lathe([(r * 1.2, z0 - .22), (r * 1.5, z0 - .17), (r * 1.25, z0 - .10), (r * 1.45, z0 - .05), (r * 1.1, z0 + .03)], trim, 8, name + '_collar', M_, cap0=False, cap1=False))
    if lugs:
        out.append(prism([(-w * 1.25, z0 - .13), (-w * 1.05, z0 - .17), (w * 1.05, z0 - .17), (w * 1.25, z0 - .13), (w * 1.05, z0 - .09), (-w * 1.05, z0 - .09)], width * .16, trim, M_, name + '_lugs'))
    if pennon:                                                # a strip of the house colour tied under the head
        A = M_ @ V((0, 0, z0 - .26)); d = V(pennon).normalized(); L = V(pennon).length; up = M_.to_3x3() @ V((0, 0, 1))
        pts = [A, A + d * (L * .28) + up * (.02), A + d * (L * .62) - up * (L * .10), A + d * L - up * (L * .30)]
        out.append(ribbon(pts, [.05, .15, .14, .12, .03], 'house', .016, 10, up=up, wave=.035, waves=1.5, name=name + '_pennon', inner='house_dark', tone=1.0))
        out.append(lathe([(r * 1.25, z0 - .30), (r * 1.5, z0 - .26), (r * 1.25, z0 - .22)], 'house', 8, name + '_pennon_tie', M_, cap0=False, cap1=False))
    if grip:
        g = grip / 2
        out.append(lathe([(r * 1.12, -g), (r * 1.28, -g + .02), (r * 1.28, g - .02), (r * 1.12, g)], 'leather', 8, name + '_grip', M_, cap0=False, cap1=False, tone=.8))
        for z in (-g, g): out.append(lathe([(r * 1.3, z - .014), (r * 1.42, z), (r * 1.3, z + .014)], 'leather', 8, name + '_gripband', M_, cap0=False, cap1=False, tone=.6))
    return out


def knife(M_, length=.44, width=.075, mat='leather', handle='bone', trim='trim', name='knife', **kw):
    """Sheathed knife: origin at the mouth of the sheath, the sheath runs along local -Z, the hilt along +Z;
    flat toward local Y."""
    w = width / 2; ref = M_.to_3x3() @ V((1, 0, 0))
    pts = [M_ @ V((0, 0, -length * t)) for t in (0, .1, .6, .9, 1.0)]
    out = [tube(pts, [(w, w * .5), (w * .95, w * .46), (w * .8, w * .40), (w * .5, w * .3), (w * .12, w * .1)], mat, 8, ref=ref, name=name + '_sheath', **kw)]
    out.append(tube([M_ @ V((0, 0, .008)), M_ @ V((0, 0, -length * .12))], [(w * 1.14, w * .62), (w * 1.12, w * .6)], trim, 8, ref=ref, name=name + '_locket'))
    out.append(tube([M_ @ V((0, 0, -length * .86)), M_ @ V((0, 0, -length * 1.03))], [(w * .62, w * .36), (w * .12, w * .1)], trim, 8, ref=ref, name=name + '_chape'))
    out.append(box((width * 1.5, width * .5, .022), trim, M_ @ T(0, 0, .02), name + '_guard', bev=.004))
    hl = length * .42
    out.append(lathe([(w * .50, .03), (w * .62, .03 + hl * .3), (w * .56, .03 + hl * .75), (w * .70, .03 + hl)], handle, 8, name + '_hilt', M_, sy=.7, **kw))
    out.append(ball((0, 0, .03 + hl + w * .35), w * .62, trim, 6, 4, name=name + '_pommel', M_=M_))
    return out


def horn(M_, length=.55, r=.085, mat='bone', trim='trim', bend=.9, name='horn', **kw):
    """Hunting horn: a curved cone in the local XZ plane, mouth at the origin facing -Z, curling up toward +X."""
    n = 9; pts = []; rad = []
    for i in range(n):
        t = i / (n - 1); a = bend * t
        pts.append(M_ @ V((length / bend * (1 - math.cos(a)), 0, length / bend * math.sin(a))))
        rad.append(r * (1 - t) ** 1.25 + .012)
    out = [tube(pts, rad, mat, 8, name=name, angle=180, **kw)]
    fr = path_frames(pts)
    for i, wd in ((0, 1.16), (3, 1.12), (7, 1.5)):
        p, d, _, _ = fr[i]
        out.append(lathe([(rad[i] * wd, -.018), (rad[i] * wd * 1.06, 0), (rad[i] * wd, .018)], trim, 8, name + '_band', frame(p, d), cap0=False, cap1=False))
    return out


def flask(M_, r=.10, mat='leather', trim='trim', name='flask', **kw):
    """Round water flask hanging below the origin of M_ (flat toward local Y)."""
    out = [ball((0, 0, -r * 1.25), r, mat, 10, 6, scale=(1, .55, 1.08), name=name, M_=M_, **kw)]
    out.append(lathe([(r * .26, -r * .30), (r * .22, -r * .05), (r * .30, 0), (r * .2, .02)], trim, 6, name + '_neck', M_))
    out.append(lathe([(r * 1.0, -r * 1.25 - .012), (r * 1.03, -r * 1.25), (r * 1.0, -r * 1.25 + .012)], 'leather', 10, name + '_band', M_ @ R(90, 'X') @ T(0, r * 1.25, 0) @ T(0, 0, 0), cap0=False, cap1=False, tone=.6))
    return out


def garter(rig, side, t=.10, mat='leather', buckle='trim', pad=.012, name='garter', w=.035, **kw):
    """Strap buckled round the leg below the knee."""
    out = [limb_plate(rig, 'shin_' + side, t - w, t + w, pad=pad + .012, mat=mat, seg=10, rows=2, name=name + '_' + side, **kw)]
    p = rig.limb_pt('shin_' + side, t, 60, rig.limb_r('shin_' + side, t) + pad + .02)
    n = (p - rig.limb_pt('shin_' + side, t)).normalized()
    out.append(box((.06, .022, .075), buckle, look(p, n, up=rig.F['shin_' + side].to_3x3() @ V((0, 0, 1))), name + '_buckle', bev=.005))
    return out


def bracer(rig, side, t0=.42, t1=.97, mat='leather', rim='trim', pad=.035, name='bracer', **kw):
    """Leather bracer on the forearm with edging bands and two straps."""
    out = [limb_plate(rig, 'forearm_' + side, t0, t1, pad=(pad + .012, pad), mat=mat, rim=rim, rim_w=.10, seg=10, rows=4, flare0=.018, name=name + '_' + side, **kw)]
    for t in (t0 + (t1 - t0) * .36, t0 + (t1 - t0) * .68):
        out.append(limb_plate(rig, 'forearm_' + side, t - .028, t + .028, pad=pad + .012, mat=mat, seg=10, rows=2, name=name + '_strap_' + side, tone=.6))
    return out


# ------------------------------------------------------------------------------------------------ the Pathwarden's own
def mirror_in(o, M_):
    """A copy of object o (or of each in a list) mirrored left to right in the frame M_ (its local YZ plane)."""
    if isinstance(o, (list, tuple)): return [mirror_in(q, M_) for q in flat_list(o)]
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    c.matrix_world = M_ @ Matrix.Diagonal((-1, 1, 1, 1)) @ M_.inverted() @ o.matrix_world
    c.name = o.name + '_m'
    return c


def feather(M_, length=.3, width=.1, mat='leather', curl=0.0, thick=.010, seg=5, name='feather', band=None, **kw):
    """A flight feather: blade in the local XZ plane of M_, quill at the origin, tip along +Z, upper side toward
    local -Y, with a raised shaft down the middle. band=(t0, t1, tone): a darker bar across it (e.g. near the tip)."""
    rows = []
    for i in range(seg + 1):
        t = i / seg; w = width / 2 * (math.sin(math.pi * min(1.0, t * .96 + .02) ** .62) ** .55) + .002; y = -curl * length * t * t
        rows.append([(-w, y + .22 * w, t * length), (0, y, t * length), (w, y + .22 * w, t * length)])
    o = grid(rows, mat, name=name, M_=M_, angle=60, **kw)
    if band:
        t0, t1, q = band; tint(o, lambda co: q if t0 <= co.z / length <= t1 else 1.0)
    if thick: solid(o, thick, 0)
    return o


def hawk(M_, size=1.0, back='wood', breast='bone', beak='trim', feet='trim', eye='trim', warm=('cloth', (.90, .62, .40)), name='hawk',
         turn=0.0, pitch=6.0, bells=True):
    """A hawk perched upright, wings folded. M_: origin where its feet grip (the top of the falconer's fist), local -Y
    the way its breast faces, +Z up. size: height from the feet to the top of the head (world units); turn / pitch:
    the head turned to its left and tipped down (degrees). back / breast: materials of the upper side and the under
    side; warm: (material, tone) of the russet tail and shoulder feathers. Returns the parts."""
    s = size; out = []; wm, wt = warm
    def wtone(q): return tuple(c * q for c in wt)
    def W(x, y, z): return M_ @ V((x * s, y * s, z * s))
    # ---- body: a loft along the spine, pale breast in front and brown back
    #        y      z     half-width  half-depth
    spine = [(.150, .060, .030, .030), (.128, .130, .108, .096), (.075, .245, .172, .160), (.010, .400, .206, .196), (-.028, .540, .198, .178),
             (-.045, .650, .160, .142), (-.055, .740, .120, .112), (-.062, .820, .092, .088)]
    n = 14; rings = []
    for i, (y, z, rx, rd) in enumerate(spine):
        a_, b_ = spine[max(i - 1, 0)], spine[min(i + 1, len(spine) - 1)]
        t = V((0, b_[0] - a_[0], b_[1] - a_[1])).normalized(); d = V((1, 0, 0)).cross(t)        # d: toward the breast
        rings.append([W(*(V((0, y, z)) + V((1, 0, 0)) * (rx * math.cos(TAU * (k + .5) / n)) + d * (rd * math.sin(TAU * (k + .5) / n)))) for k in range(n)])
    fm = lambda v, u: 1 if math.sin(TAU * (u + 1.0) / n) > .30 else 0
    bd = loft(rings, [back, breast], True, True, name + '_body', fmat=fm, angle=180); fix_normals(bd); out.append(bd)
    Mi = M_.inverted()
    tint(bd, lambda co: .78 + .22 * min(1.0, max(0.0, ((Mi @ co).z / s - .16) / .30)))          # a darker belly
    # ---- head
    bv = figkit._bvh([bd])
    for k, (x, z) in enumerate(((-.06, .56), (.06, .56), (0, .50), (-.10, .46), (.10, .46), (-.045, .41), (.045, .41), (-.11, .35), (0, .34), (.11, .35),
                                (-.055, .28), (.055, .28), (0, .22))):                          # dark streaks down the breast
        d = (M_.to_3x3() @ V((x * 1.6, -1, .12))).normalized(); p = push_out(W(x, .02, z), d, bv, margin=.004 * s, reach=.5, snap=True)
        out.append(feather(look(p, d, up=M_.to_3x3() @ V((0, 0, -1))), .062 * s, .040 * s, back, thick=0, seg=3, name=name + '_streak', tone=1.15))
    Hm = M_ @ T(0, -.078 * s, .876 * s) @ R(turn, 'Z') @ R(pitch, 'X')
    def H(x, y, z): return Hm @ V((x * s, y * s, z * s))
    out.append(ball((0, 0, 0), .116 * s, back, 12, 8, scale=(.93, 1.10, .92), name=name + '_head', M_=Hm, angle=180, tone=1.08))
    out.append(ball((0, -.040 * s, -.052 * s), .088 * s, breast, 10, 6, scale=(1.0, 1.0, .85), name=name + '_throat', M_=Hm, angle=180))
    bk = [H(0, -.100, .002), H(0, -.150, -.002), H(0, -.190, -.024), H(0, -.207, -.058), H(0, -.199, -.088)]
    ob = tube(bk, [(.038 * s, .050 * s), (.032 * s, .043 * s), (.022 * s, .030 * s), (.011 * s, .014 * s), (.003 * s, .003 * s)], beak, 8,
              ref=Hm.to_3x3() @ V((1, 0, 0)), name=name + '_beak', angle=180)
    Hi = Hm.inverted(); tint(ob, lambda co: .50 if (Hi @ co).y / s < -.172 else 1.0); out.append(ob)   # the hook is dark horn
    out.append(tube([H(0, -.095, -.040), H(0, -.150, -.046), H(0, -.186, -.052)], [.030 * s, .022 * s, .008 * s], beak, 6, name=name + '_jaw', angle=180, tone=.8))
    left = []
    left.append(ball((.079 * s, -.060 * s, .012 * s), .0205 * s, eye, 8, 5, name=name + '_eye', M_=Hm))
    left.append(ball((.093 * s, -.066 * s, .013 * s), .0120 * s, 'dark', 6, 4, name=name + '_pupil', M_=Hm))
    left.append(box((.046 * s, .125 * s, .020 * s), back, Hm @ T(.068 * s, -.072 * s, .038 * s) @ R(-20, 'Y') @ R(-14, 'X') @ R(-16, 'Z'), name + '_brow', bev=.004 * s, tone=.72))
    out += left + mirror_in(left, Hm)
    # ---- the left wing (the right one is its mirror image)
    S_ = V((.186, -.040, .632)); Tp = V((.052, .262, .030)); w = (Tp - S_).normalized(); L = (Tp - S_).length
    nn = V((.90, .34, .05)); nn = (nn - w * nn.dot(w)).normalized(); lead = w.cross(nn)
    Fw = M_ @ frame(S_ * s, w, x=lead)                          # wing frame: +Z to the wing tip, +X the leading edge, -Y outward
    wing = []
    prof = [(-.05, .060, .036), (.06, .118, .056), (.24, .146, .052), (.50, .126, .040), (.76, .080, .024), (1.0, .014, .006)]   # t, half-width, half-thick
    wr = [[Fw @ V((hw * s * math.cos(TAU * k / 8) - .020 * s, th * s * math.sin(TAU * k / 8), t * L * s)) for k in range(8)] for t, hw, th in prof]
    wb = loft(wr, back, True, True, name + '_wing', angle=180, tone=.80); fix_normals(wb); wing.append(wb)
    wing.append(ball((.0, -.012 * s, .035 * s), .078 * s, back, 8, 6, scale=(.95, .7, 1.25), name=name + '_wrist', M_=Fw, angle=180, tone=.95))
    #        t along   across  length  width  fan   tone  solid
    rows = [(.04, (-.085, -.035, .015, .06), .16, .092, 5, 1.14, 0), (.15, (-.115, -.062, -.012, .036, .08), .18, .094, 4, 1.05, 0),
            (.27, (-.125, -.07, -.018, .032, .078), .20, .096, 4, .97, 0), (.39, (-.105, -.05, .005, .058), .25, .098, 3.5, .89, 0),
            (.51, (-.075, -.02, .035), .31, .098, 3, .80, .010), (.61, (-.045, .005, .05), .40, .094, 2, .70, .010)]
    for r, (t, xs, fl, fw, fan, tn, th) in enumerate(rows):
        for j, x in enumerate(xs):
            off = -(.050 - .030 * t) * s - .006 * s * (len(rows) - r)                       # nearer rows lie over the further ones
            Mf = Fw @ T((x - .020) * s, off, t * L * s) @ R(-fan * (x / .05), 'Y') @ R(-4, 'X')
            fm_, ft_ = (wm, wtone((.92, .80, .98)[r] * (1.0 - .08 * (j % 2)))) if r < 3 else (back, tn * 1.1 * (1.0 - .05 * (j % 2)))
            wing.append(feather(Mf, min(fl, (1.03 - t) * L) * s, fw * s, fm_, curl=-.04, thick=th * s, seg=4, name=name + '_feather', tone=ft_))
    out += wing + mirror_in(wing, M_)
    # ---- tail: a fan of long feathers with a dark bar near the tips
    td = V((0, .50, -.87)).normalized(); Ft = M_ @ frame(V((0, .135, .105)) * s, td, x=(1, 0, 0))
    for k, a in enumerate((-19, 19, -11.5, 11.5, -4, 4)):
        out.append(feather(Ft @ T(0, -.004 * s * (k // 2), 0) @ R(a, 'Y'), (.44 + .03 * (k // 2)) * s, .112 * s, wm, curl=.03, thick=.010 * s, seg=6, name=name + '_tail',
                           tone=wtone(1.0), band=(.68, .90, .40)))
    # ---- legs and feet (left, then mirrored)
    leg = []
    leg.append(tube([W(.072, .040, .250), W(.070, .012, .150), W(.064, -.004, .085)], [.078 * s, .066 * s, .040 * s], breast, 8, name=name + '_thigh', angle=180, tone=.9))
    leg.append(tube([W(.064, -.004, .095), W(.060, -.010, .020)], [.024 * s, .021 * s], feet, 6, name=name + '_shank'))
    for dx, ln in ((-.034, .95), (.0, 1.08), (.034, .95)):                                   # three toes forward, hooked over the fist
        pts = [W(.060, -.010, .016), W(.060 + dx * .6, -.060 * ln, .014), W(.060 + dx, -.100 * ln, -.016), W(.060 + dx, -.112 * ln, -.058)]
        leg.append(tube(pts, [.018 * s, .016 * s, .013 * s, .005 * s], feet, 5, name=name + '_toe', angle=180))
        leg.append(cone(frame(pts[-1], (pts[-1] - pts[-2]).normalized()), .008 * s, .034 * s, 'dark', 5, name + '_claw'))
    pts = [W(.060, -.004, .016), W(.060, .046, .010), W(.060, .072, -.026)]
    leg.append(tube(pts, [.017 * s, .014 * s, .006 * s], feet, 5, name=name + '_toe', angle=180))
    if bells: leg.append(ball(W(.088, -.002, .050), .020 * s, feet, 6, 4, name=name + '_bell'))
    out += leg + mirror_in(leg, M_)
    return out


def falcon_glove(rig, side='L', mat='leather', t0=.30, pad=.035, tassel='house', name='glove', tone=1.12, trim='trim'):
    """Thick falconer's gauntlet over the forearm of that side: snug at the wrist, widening to a stiff flared cuff
    below the elbow, with a welted edge, a wrist strap and a tassel hanging from the cuff. (The hand itself comes
    from body(); give it hand_mat=mat.)"""
    b = 'forearm_' + side
    out = [limb_plate(rig, b, t0, 1.0, pad=(pad + .030, pad), mat=mat, seg=12, rows=6, flare0=.022, name=name, tone=tone)]
    out.append(limb_plate(rig, b, t0 - .03, t0 + .04, pad=pad + .062, mat=mat, seg=12, rows=2, name=name + '_welt', tone=tone * .70))
    out.append(limb_plate(rig, b, .84, .92, pad=pad + .018, mat=mat, seg=12, rows=2, name=name + '_wriststrap', tone=tone * .62))
    p = rig.limb_pt(b, .88, 90, rig.limb_r(b, .88) + pad + .03); n_ = (p - rig.limb_pt(b, .88)).normalized()
    out.append(box((.05, .02, .06), trim, look(p, n_, up=rig.F[b].to_3x3() @ V((0, 0, 1))), name + '_buckle', bev=.004))
    if tassel:
        p = rig.limb_pt(b, t0 + .03, 180, rig.limb_r(b, t0) + pad + .065)
        out.append(tube([p + V((0, 0, .02)), p + V((0, 0, -.10))], .010, mat, 4, name=name + '_cord'))
        out.append(lathe([(.012, 0), (.030, -.02), (.036, -.07), (.046, -.17), (.0, -.175)], tassel, 7, name + '_tassel', T(*(p + V((0, 0, -.09))))))
        out.append(lathe([(.034, -.005), (.041, -.02), (.034, -.035)], trim, 7, name + '_tasselband', T(*(p + V((0, 0, -.10)))), cap0=False, cap1=False))
    return out


def leaf_mask(rig, mat='trim', eyes='dark', z0=.04, length=.64, width=.80, keel=.40, y=-.53, tilt=5, name='mask', scale=1.0, **kw):
    """Half-mask in the shape of one holly leaf standing on the face: stem at the tip of the nose, point on the
    forehead, folded along its midrib (the keel runs down the nose) with the two halves swept back over the cheeks,
    and an eye slit in each half. Sizes in head units; keel = how sharply it is folded."""
    hu = rig.hu * scale; F = rig.F['head']
    Ml = F @ T(0, y * hu, z0 * hu) @ R(-tilt, 'X')
    out = [holly(Ml, length * hu, width * hu, mat, lobes=3, curl=-.10, cup=-keel, thick=.022 * hu, valley=.60, name=name, **kw)]
    if eyes:
        th = math.degrees(math.atan(keel))
        for sx in (-1, 1):
            out.append(box((.15 * hu, .05 * hu, .042 * hu), eyes, Ml @ T(sx * .155 * hu, (keel * .155 - .012) * hu, .27 * hu) @ R(sx * th, 'Z') @ R(sx * -10, 'Y'),
                           name + '_eye'))
    return out


def leaf_hood(rig, mat='house', inner='house_dark', edge='house_dark', vein='house_dark', pad=.10, brim=.15, open_=46, tip=1.0, seg=20,
              thick=.03, name='hood', scale=1.0, **kw):
    """Hood shaped like a holly leaf: the crown is drawn out into a long tip that curls back, a midrib runs from the
    brow over the crown to the tip with veins branching down the sides, and the face opening is a pointed arch with
    a rolled edge. pad: clearance over the head (head units); brim: overhang at the brow and cheeks; open_: half-width
    of the face opening (degrees); tip: length of the tip (1 = about one head). edge / vein: materials of the rolled
    edge and of the veins (None to leave them out)."""
    hu = rig.hu * scale; F = rig.F['head']; out = []
    #        z     rx    front  back   opening half-angle
    prof = [(-.42, .41, .46, .43, 0), (-.30, .41, .45, .43, 24), (-.12, .44, .48, .47, 41), (.08, .46, .52, .52, 47), (.28, .46, .53, .54, 46),
            (.46, .44, .50, .53, 38), (.61, .38, .42, .48, 22), (.72, .30, .31, .40, 0)]
    #        y     z    tilt  radius      (the crown and the tip: rings along a path that leaves the top of the head)
    tail = [(.07, .84, 22, .215), (.20, .95, 46, .160), (.39, 1.035, 68, .120), (.61, 1.075, 86, .086), (.83, 1.065, 104, .054), (1.01, 1.00, 120, .018)]
    nlow = len(prof); nrow = nlow + len(tail)
    def row_c(i):
        if i < nlow: z = prof[i][0]; return V((0, -.02, z + pad * smoothstep(.30, .70, z)))
        y, z, ph, r = tail[i - nlow]
        return V((0, y * tip - .02, .72 + (z - .72) * (.6 + .4 * tip) + pad))
    def row_pt(i, az):
        """Point of row i at azimuth az (degrees from the front; on the tip: from its upper side), head units."""
        a = math.radians(az); s_, c_ = math.sin(a), math.cos(a)
        if i < nlow:
            z, rx, rf, rb, op = prof[i]; rx += pad; rf += pad; rb += pad
            p = row_c(i) + V((rx * s_, -(rf if c_ > 0 else rb) * c_, 0))
            if c_ > .2 and op > 0: p.y -= brim * math.sin(math.pi * min(1, max(0, (z + .1) / .75))) * c_
            return p
        y, z, ph, r = tail[i - nlow]; r += pad * .6 * (1 - .85 * (i - nlow) / (len(tail) - 1)); ph = math.radians(ph)
        return row_c(i) + V((1, 0, 0)) * (r * s_) + V((0, -math.cos(ph), math.sin(ph))) * (r * c_)
    def surf(v, az, lift=0.0):
        i = max(0, min(nrow - 2, int(math.floor(v)))); f = v - i
        p = row_pt(i, az).lerp(row_pt(i + 1, az), f); c = row_c(i).lerp(row_c(i + 1), f)
        return F @ ((p + (p - c).normalized() * lift) * hu)
    ops = [prof[i][4] * open_ / 46.0 if i < nlow else 0.0 for i in range(nrow)]
    rows = [[F @ (row_pt(i, ops[i] + (360 - 2 * ops[i]) * k / seg) * hu) for k in range(seg + 1)] for i in range(nrow)]
    o = grid(rows, mat, name=name, angle=180, grad=.12, cap1=True, **kw)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for k_ in ('grid_nv', 'grid_nu', 'grid_closed'):
        if k_ in o: del o[k_]
    fix_normals(o, outward_from=F @ (V((0, 0, .25)) * hu)); solid(o, thick, 1, inner=inner, even=False); out.append(o)
    if edge:                                                  # the rolled edge of the face opening
        loop = [row_pt(0, 0)] + [row_pt(i, ops[i]) for i in range(1, nlow - 1)] + [row_pt(nlow - 1, 0)] + [row_pt(i, 360 - ops[i]) for i in range(nlow - 2, 0, -1)]
        n = len(loop); fine = []
        for i in range(n):                                    # a closed Catmull-Rom curve through the edge points
            p0, p1, p2, p3 = loop[(i - 1) % n], loop[i], loop[(i + 1) % n], loop[(i + 2) % n]
            for t in (0, .5):
                fine.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        pts = [F @ ((q + V((0, -.012, 0))) * hu) for q in fine]
        out.append(figkit._closed_tube(pts, .040 * hu, edge, 6, F.to_3x3() @ V((0, -1, 0)), name + '_edge', angle=180))
    if vein:
        up_ = thick / hu + .006                                # (the cloth's own thickness is added outward by Solidify)
        rib = [surf(nlow - 1 + .0, 0, up_)] + [surf(i, 0, up_) for i in range(nlow, nrow)]
        rib = spline(rib, 12)
        out.append(tube(rib, list(np.linspace(.034 * hu, .012 * hu, len(rib))), vein, 5, name=name + '_midrib', angle=180))
        veins = [[(7.3, 10), (6.6, 40), (5.8, 58), (5.0, 66), (4.2, 70)],
                 [(8.6, 12), (7.8, 60), (7.0, 90), (6.2, 98), (5.2, 98), (4.2, 93), (3.2, 87)],
                 [(10.2, 14), (9.4, 70), (8.6, 112), (7.8, 132), (7.0, 140), (6.0, 135), (4.8, 125), (3.6, 117)]]
        back = [surf(v_, 180, up_ - .004) for v_ in np.linspace(8.25, .7, 12)]             # and one down the back of the head
        out.append(tube(back, list(np.linspace(.030 * hu, .012 * hu, len(back))), vein, 4, name=name + '_backvein', angle=180))
        for j, vn in enumerate(veins):
            path = spline([V((v_, a_, 0)) for v_, a_ in vn], 10)
            for sg in (1, -1):
                pts = [surf(q.x, q.y if sg > 0 else 360 - q.y, up_ - .004) for q in path]
                out.append(tube(pts, list(np.linspace(.024 * hu, .008 * hu, len(pts))), vein, 4, name=name + '_vein', angle=180))
    return out


def long_coat(rig, over, mat='house_dark', edge='trim', length=2.3, pad=.12, top_row=8, gap=(2.5, 7.0), spread=34, folds=6, depth=.11, flare=.15,
              seg=28, name='coat', **kw):
    """Long coat, open down the front: fitted on the torso from the collar to the hips, then hanging `length` head
    units with its two front edges swinging apart (spread, degrees) so that the legs show between them.
    gap: half-width of the opening at the collar and at the hips (degrees). edge: material of the band that runs
    down both front edges and round the hem. Other keywords go to drape()."""
    hu = rig.hu; rows_ = figkit.TORSO[top_row:0:-1]; n = len(rows_); top = []
    for i, (b, z, a, df, db, k) in enumerate(rows_):
        g = gap[0] + (gap[1] - gap[0]) * i / max(1, n - 1)
        top.append(figkit._torso_ring(rig, b, z, a + pad, df + pad, db + pad, seg, keel=.05 * k, az=(g, 360 - g)))
    last = top[-1]; m = len(last); c = rig.J['pelvis']; outs = []
    for i, p in enumerate(last):
        a_, b_ = last[max(i - 1, 0)], last[min(i + 1, m - 1)]; t = b_ - a_; nrm = V((t.y, -t.x, 0)).normalized()
        if nrm.dot(V((p.x - c.x, p.y - c.y, 0))) < 0: nrm = -nrm
        e = min(i, m - 1 - i); w = max(0.0, 1 - e / 5.0) ** 1.5; sg = 1 if i < m / 2 else -1     # the first columns are on the figure's left
        outs.append(Matrix.Rotation(math.radians(sg * spread * w), 3, 'Z') @ nrm)
    kw.setdefault('nv', 12); cols = kw.pop('cols', max(seg, int(folds * 7)))
    o = drape(top, length * hu, mat, out=outs, centre=c, closed=False, folds=folds, depth=depth, flare=flare, over=over, hem=edge, name=name, cols=cols, **kw)
    if edge:                                                  # the band down both front edges
        nu = cols + 1
        for pl in o.data.polygons:
            cs = [i % nu for i in pl.vertices]
            if min(cs) == 0 or max(cs) == nu - 1: pl.material_index = 1
    return o


def sash_ends(rig, over, az=34, z=.40, a=1.0, d=.76, lengths=(1.7, 1.25), width=.34, mat='house', hem='trim', name='sash_end', **kw):
    """The two hanging ends of a waist sash: strips of cloth cut to a leaf point, hanging from the hip at azimuth az
    (degrees from the front toward the figure's left). a / d: half-width and depth of the waist there, z its height
    (pelvis head units); lengths and width in head units. The first end lies under the second."""
    hu = rig.hu; out = []
    for k, L in enumerate(lengths):
        a_ = math.radians(az + 10 * k)
        o_ = rig.dir('pelvis', (math.sin(a_), -math.cos(a_), 0)); t_ = rig.dir('pelvis', (math.cos(a_), math.sin(a_), 0))
        P0 = rig.at('pelvis', (a * math.sin(a_), -d * math.cos(a_), z))
        w = width * hu * (1 - .12 * k); row = [P0 + t_ * (w * (i / 4 - .5)) for i in range(5)]
        lens = [L * hu * q for q in (.84, .93, 1.0, .93, .84)]               # cut to a leaf point
        out.append(drape(row, lens, mat, out=o_, folds=1.2, depth=.03, flare=.05, over=flat_list(over, out), margin=.03 + .03 * k, thick=.02, hem=hem,
                         nv=12, cols=4, name='%s%d' % (name, k), seed=3 + k, tone=1.0 - .08 * (1 - k), **kw))
    return out


def holly_outline(length=1.0, width=.5, lobes=4, valley=.5, n=None):
    """Outline [(x, z), ...] of a holly leaf centred on the origin, tip up: for emblem(shape=...)."""
    n = n or lobes * 6; pts = []
    for i in range(n + 1):
        t = i / n; pts.append((width / 2 * _holly_w(t, lobes, valley) + .004, (t - .5) * length))
    return pts + [(-x, z) for x, z in pts[::-1]]


def astrolabe_staff(M_, above=2.3, below=3.8, r=.058, ring_r=.42, mat='wood', metal='trim', glow='glow', name='staff', grip=.44, leaves='trim',
                    face=(0, -1, 0), ribbons=None):
    """The Pathwarden's staff in the frame M_ (origin at the grip, +Z up the shaft): a banded shaft, a leaf cradle,
    and an astrolabe: a graduated outer ring with its sighting bar, two inner rings set askew, a small light at the
    heart. face: world direction the ring's flat side faces. ribbons: world direction a pair of ribbons is blown in."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft', cap=metal)
    for z in (-below * .62, above * .52):
        out.append(lathe([(r * 1.05, z - .07), (r * 1.38, z - .04), (r * 1.38, z + .04), (r * 1.05, z + .07)], metal, 8, name + '_band', M_, cap0=False, cap1=False))
    if grip:
        g = grip / 2
        out.append(lathe([(r * 1.1, -g), (r * 1.25, -g + .02), (r * 1.25, g - .02), (r * 1.1, g)], 'leather', 8, name + '_grip', M_, cap0=False, cap1=False, tone=.8))
        for z in (-g, 0, g): out.append(lathe([(r * 1.27, z - .014), (r * 1.4, z), (r * 1.27, z + .014)], 'leather', 8, name + '_gripband', M_, cap0=False, cap1=False, tone=.6))
    z0 = above; up = M_.to_3x3() @ V((0, 0, 1)); f = V(face); f = (f - up * f.dot(up)).normalized()
    Mr = frame(M_ @ V((0, 0, z0 + .16 + ring_r)), up, x=up.cross(f))                 # ring frame: local Z up the staff, local -Y... the ring lies in XZ
    out.append(lathe([(r * 1.25, z0 - .16), (r * 1.75, z0 - .08), (r * 1.3, z0 + .0), (r * 1.55, z0 + .06), (r * .9, z0 + .17)], metal, 8, name + '_socket', M_, cap0=False))
    R_ = ring_r
    out.append(torus(Mr @ R(90, 'X'), R_, R_ * .095, metal, 28, 6, name + '_ring'))
    out.append(lathe([(R_ * .86, -R_ * .028), (R_ * 1.0, -R_ * .028), (R_ * 1.0, R_ * .028), (R_ * .86, R_ * .028)], metal, 28, name + '_limb', Mr @ R(90, 'X'), cap0=False, cap1=False, tone=.85))
    for k in range(12):                                                              # the graduations: studs round the limb
        a = TAU * k / 12
        out.append(ball((R_ * 1.0 * math.sin(a), -R_ * .10, R_ * 1.0 * math.cos(a)), R_ * (.055 if k % 3 == 0 else .036), metal, 6, 4, name=name + '_stud', M_=Mr))
    out.append(torus(Mr @ R(58, 'Z') @ R(90, 'X'), R_ * .76, R_ * .060, metal, 22, 5, name + '_ring2'))
    out.append(torus(Mr @ R(24, 'Y') @ R(14, 'X'), R_ * .56, R_ * .055, metal, 18, 5, name + '_ring3'))
    out.append(box((R_ * 1.9, R_ * .07, R_ * .10), metal, Mr @ T(0, -R_ * .12, 0) @ R(-32, 'Y'), name + '_alidade', bev=R_ * .01))
    out.append(ball((0, 0, 0), R_ * .17, glow, 8, 5, name=name + '_star', M_=Mr))
    out.append(cone(Mr @ T(0, 0, R_ * 1.06), R_ * .10, R_ * .30, metal, 6, name + '_finial'))
    out.append(ball((0, 0, R_ * 1.10), R_ * .095, metal, 6, 4, name=name + '_finial_knob', M_=Mr))
    if leaves:                                                                       # two holly leaves cradle the ring
        for sx in (-1, 1):
            out.append(holly(Mr @ T(sx * R_ * .16, 0, -R_ * 1.20) @ R(sx * 38, 'Y') @ R(-8, 'X'), R_ * .92, R_ * .46, leaves, lobes=3, curl=.10, thick=.018, name=name + '_leaf'))
    if ribbons is not None:
        A = M_ @ V((0, 0, z0 - .22)); d = V(ribbons).normalized(); Lr = V(ribbons).length
        for k, (q, dz) in enumerate(((1.0, -.34), (.72, -.52))):
            pts = [A, A + d * (Lr * q * .30) - up * .03, A + d * (Lr * q * .66) + up * (dz * .45), A + d * (Lr * q) + up * dz]
            out.append(ribbon(pts, [.07, .13, .12, .10, .05], 'house', .016, 10, up=up, wave=.04, waves=1.4 + .3 * k, phase=k * 2.0, name=name + '_ribbon', inner='house_dark'))
        out.append(lathe([(r * 1.3, z0 - .27), (r * 1.55, z0 - .22), (r * 1.3, z0 - .17)], 'house', 8, name + '_tie', M_, cap0=False, cap1=False))
    return out


def map_case(M_, length=.78, r=.085, mat='leather', metal='trim', name='mapcase', **kw):
    """Map case: a capped leather tube along local Z, centred on the origin of M_, with a carrying loop."""
    h = length / 2
    out = [lathe([(r * .9, -h), (r, -h + .03), (r, h - .03), (r * .9, h)], mat, 10, name, M_, **kw)]
    for sg in (-1, 1):
        out.append(lathe([(r * 1.10, sg * h - .07), (r * 1.14, sg * h - .05), (r * 1.14, sg * h + .012), (r * .8, sg * h + .03), (0.0, sg * h + .034)][::sg], metal, 10, name + '_cap', M_, cap0=False, cap1=False))
    for z in (-h * .35, h * .35):
        out.append(lathe([(r * 1.04, z - .02), (r * 1.09, z), (r * 1.04, z + .02)], mat, 10, name + '_band', M_, cap0=False, cap1=False, tone=.65))
    out.append(ball((0, 0, h + .05), r * .32, metal, 6, 4, name=name + '_knob', M_=M_))
    return out


def star_outline(r=.3, points=4, inner=.26, minor=.55, tall=1.0):
    """Outline [(x, z), ...] of a compass star: `points` long rays of length r (the first one up) with shorter rays
    (minor * r) between them (minor=0: none, a plain star whose valleys are at inner * r), for emblem(shape=...).
    tall: stretch along the up-down axis, so that the needle points north and south."""
    out = []
    if minor:
        n = points * 4
        for k in range(n):
            a = TAU * k / n; q = r if k % 4 == 0 else (r * minor if k % 4 == 2 else r * inner * .62)
            out.append((math.sin(a) * q, math.cos(a) * q * tall))
    else:
        n = points * 2
        for k in range(n):
            a = TAU * k / n; q = r if k % 2 == 0 else r * inner
            out.append((math.sin(a) * q, math.cos(a) * q * tall))
    return out


def puttees(rig, side, t0=.14, t1=.80, turns=5, mat='cloth', pad=.014, lap=.016, seg=10, name='puttee', tie='leather', **kw):
    """Leg wrappings: a strip of cloth wound round the shin from t0 down to t1 (fractions of the shin, 0 = knee),
    each turn overlapping the one below it, with a tie under the knee."""
    b = 'shin_' + side; n = turns * seg; w = (t1 - t0) / turns * 1.45; up = []; lo = []
    for i in range(n + 1):
        s = i / n; tc = t0 + w / 2 + (t1 - t0 - w) * s; ang = 360.0 * turns * s + 40
        ta, tb = tc - w / 2, tc + w / 2
        up.append(rig.limb_pt(b, ta, ang, rig.limb_r(b, ta) + pad)); lo.append(rig.limb_pt(b, tb, ang, rig.limb_r(b, tb) + pad + lap))
    o = grid([up, lo], mat, name=name + '_' + side, angle=180, **kw); fix_normals(o, outward_from=rig.limb_pt(b, (t0 + t1) / 2)); solid(o, .014, 1, even=False)
    out = [o]
    if tie:
        out.append(limb_plate(rig, b, t0 - .012, t0 + .030, pad=pad + .022, mat=tie, seg=10, rows=2, name=name + '_tie_' + side, tone=.8))
        p = rig.limb_pt(b, t0 + .01, 75, rig.limb_r(b, t0) + pad + .03); d = (p - rig.limb_pt(b, t0 + .01)).normalized()
        out.append(ball(p, .028, tie, 6, 4, name=name + '_knot_' + side, tone=.8))
        for k in (-1, 1):
            out.append(tube([p, p + d * .02 + V((k * .025, 0, -.05)), p + d * .015 + V((k * .04, 0, -.11))], [.011, .010, .006], tie, 4, name=name + '_end_' + side, tone=.8))
    return out


def bandana_point(rig, over, mat='house', hem='house_dark', z=-.30, half=62, r=(.36, .43), length=.62, name='bandana', n=8, **kw):
    """The hanging corner of a face scarf: a triangle of cloth that falls from the jaw line (z, head units above the
    head joint; half = how far round the jaw it starts, degrees) down over the throat and whatever is in `over`
    (the neck scarf), longest at the centre. r: half-width and front depth of the jaw there (head units)."""
    hu = rig.hu; F = rig.F['head']; row = []; lens = []
    for k in range(n + 1):
        a = math.radians(-half + 2 * half * k / n); row.append(F @ (V((r[0] * math.sin(a), -r[1] * math.cos(a) - .02, z)) * hu))
        lens.append(length * hu * (.12 + .88 * (1 - abs(2 * k / n - 1)) ** 1.15))
    return drape(row, lens, mat, centre=F @ V((0, 0, z * hu)), folds=1.5, depth=.02, flare=.30, over=over, margin=.022, thick=.02, hem=hem, nv=6, cols=n,
                 name=name, **kw)
