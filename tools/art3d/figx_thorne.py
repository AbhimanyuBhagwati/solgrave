"""House Thorne extras for the figure kit: the Reavers' own gear, used by fig_thorne_blade.py and
fig_thorne_champion.py.

    from figkit import *
    from figx_thorne import *

    armour    lamellar() over any point grid, lamellar_skirt(), torso_ring() and limb_rows() to make the grids,
              thorn_pauldron(), baldric() (a strap that follows rig.girth)
    thorns    thorn(), briar() (a stem with hooked thorns), wind_limb() / wind_shaft() to wind one round an arm or a
              haft, limb_thorns(), knee_thorn(), edge_thorns() / row_thorns() along a cloth edge
    head      thorn_helm() (cap and pointed face plate), thorn_crown() (a wreath of many thorns, never horns)
    cloth     scarf(), loincloth(), torn_cloak() / tear_hem() / torn_profile() (a torn hem that works on a
              wind-swept cloth), rag() (a torn strip tied to a pole)
    weapons   forged_blade() (dark cheek, bright ground edge), reaver_axe(), briar_glaive()
    device    thorn_whorl() (the badge in the round), thorn_ring() (the same device painted on cloth)

Lengths follow the kit: head units (hu) when relative to the body, world units for weapons and places.
Everything here uses only the README material names; nothing here changes the kit."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
import figkit as _k


# ------------------------------------------------------------------------------------------------ small helpers
def read_grid(o, nu):
    """The points of a grid() / drape() object as rows of `nu` points (before its modifiers), world space."""
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    return [co[i:i + nu] for i in range(0, len(co) - len(co) % nu, nu)]

def set_mat(o, name, slot=0):
    """Replace one material slot of an object (for kit parts whose colour cannot be chosen)."""
    for q in (o if isinstance(o, (list, tuple)) else [o]): q.data.materials[slot] = M(name)
    return o

def grid_normals(P, closed=False, centre=None):
    """Unit normals of a point grid P[v][u] (numpy [nv, nu, 3]), turned to point away from `centre`
    (a point, or one point per row)."""
    P = np.asarray(P, float); nv, nu = P.shape[:2]
    if closed: du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    else: du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    c = P.mean(1, keepdims=True) if centre is None else np.asarray(centre, float).reshape(-1, 1, 3)
    if (n * (P - c)).sum() < 0: n = -n
    return n

# heights of the kit's TORSO sections above the waist joint (head units)
def _torso_heights(rig):
    p = rig.p; w = p['waist'] - p['pelvis']; c = p['chest'] - p['waist']
    return [(z - w) if b == 'pelvis' else z if b == 'spine' else z + c for b, z, *_ in _k.TORSO]

def torso_ring(rig, h, pad=.08, n=20, az=None, keel=0.0, power=2.3):
    """Ring of n points round the torso at height h (head units above the waist joint; about -.3 hips, 0 waist,
    .7 lower ribs, 1.1 chest, 1.4 armpits, 1.64 collar), `pad` head units outside the body. The kit's TORSO sections
    are blended, so the ring follows the bends of the spine. az=(a0, a1) degrees gives an open arc of n + 1 points
    (0 front, 90 the figure's left, 180 back)."""
    H = _torso_heights(rig); T_ = _k.TORSO
    i = max(0, min(len(H) - 2, next((k for k in range(len(H) - 1) if h <= H[k + 1]), len(H) - 2)))
    f = (h - H[i]) / (H[i + 1] - H[i])
    def at(k, dz):
        b, z, a, df, db, kw_ = T_[k]
        return _k._torso_ring(rig, b, z + dz, a + pad, df + pad, db + pad, n, power=power, keel=keel * kw_, az=az)
    if f < 0: return at(i, h - H[i])
    if f > 1: return at(i + 1, h - H[i + 1])
    A, B = at(i, 0), at(i + 1, 0)
    return [a.lerp(b, f) for a, b in zip(A, B)]

def limb_rows(rig, bone, ts, pad=.04, cover=360, face=0, n=12, squash=1.0):
    """Rows of points round a limb bone ('thigh_L', 'forearm_R' ...) at the fractions `ts` of its length, `pad`
    (world units; a number or one per row) outside the limb. cover < 360 gives an open arc of n + 1 points centred
    on `face` (degrees: 0 front, 90 outer side, 180 back). Also returns the points on the bone's axis."""
    sg = 1 if bone.endswith('L') else -1; F = rig.F[bone]; Lb = rig.bone_len(bone); rows = []; axis = []
    closed = cover >= 359.9
    for i, t in enumerate(ts):
        r = rig.limb_r(bone, t) + (pad[i] if hasattr(pad, '__len__') else pad); row = []
        for k in range(n if closed else n + 1):
            a = math.radians(face + (360.0 * k / n if closed else -cover / 2 + cover * k / n))
            row.append(F @ V((sg * math.sin(a) * r, -math.cos(a) * r * squash, -t * Lb)))
        rows.append(row if sg > 0 else row[::-1]); axis.append(F @ V((0, 0, -t * Lb)))
    return rows, axis


# ------------------------------------------------------------------------------------------------ lamellar
def lamellar(P, mat='steel', lace='house', closed=False, plates=18, sub=3, step=.035, bulge=.012, scallop=.22, over=.16,
             centre=None, tone=.55, alt=.12, name='lamellar', lace_at=(.14, .30), angle=24, **kw):
    """Lamellar armour laid over a surface: every pair of neighbouring rows of the point grid P[v][u] (rows from
    the top down) becomes one band of small plates that stands out `step` (world units) at its lower edge and
    overlaps the band below. plates: number of plates across the width; sub: mesh columns per plate (3 gives a flat
    plate with a crease either side); bulge: how far a plate's middle stands out; scallop: how much shorter the
    plates' corners are than their middles (fraction of the band height); lace: material of the lacing stitches
    across each band (None for none); tone / alt: paint tone of the plates and its change from band to band.
    centre: a point (or one per row) the armour faces away from. Returns one object per band."""
    P = np.asarray(P, float); nv, nu0 = P.shape[:2]
    Pc = np.concatenate([P, P[:, :1]], 1) if closed else P
    src = np.linspace(0, 1, Pc.shape[1]); nu = plates * sub + (0 if closed else 1)
    dst = np.arange(nu) / (plates * sub)
    Rs = np.stack([np.stack([np.interp(dst, src, Pc[v, :, c]) for c in range(3)], 1) for v in range(nv)])
    Nn = grid_normals(Rs, closed, centre)
    if centre is not None: C = np.broadcast_to(np.asarray(centre, float).reshape(-1, 3), (nv, 3)) if np.asarray(centre).size == 3 else np.asarray(centre, float).reshape(nv, 3)
    else: C = Rs.mean(1) - (0 if closed else 2.0) * Nn.mean(1)
    i_ = np.arange(nu) % sub; edge = (i_ == 0).astype(float)[:, None]
    b = (bulge * np.where(i_ == 0, 0.0, 1.0))[:, None]
    out = []
    for j in range(nv - 1):
        top, bot = Rs[j], Rs[j + 1]; n = Nn[j] + Nn[j + 1]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        down = bot - top; L = 1 + over - scallop * edge
        rows = [top + n * (step * .15),
                top + down * lace_at[0] + n * (step * .40 + b),
                top + down * lace_at[1] + n * (step * .55 + b),
                top + down * L + n * (step + b * .7),
                top + down * (L - .10) + n * (step * .30)]
        def fm(v, u): return 1 if (v == 1 and 0 < u % sub < sub - 1) else 0
        o = grid(rows, [mat, lace] if lace else mat, closed_u=closed, name='%s%d' % (name, j), fmat=fm if lace else None, angle=angle,
                 tone=tone * (1 + alt * (j % 2)), **kw)
        fix_normals(o, outward_from=V((C[j] + C[j + 1]) / 2)); out.append(o)
    return out


def lamellar_skirt(rig, az=(35, 325), h=-.22, pad=.16, length=1.9, bands=6, plates=22, sub=3, over=None, flare=.10, step=.036, name='lam_skirt',
                   reach=.55, relax=.30, **kw):
    """The skirt of a lamellar coat: `bands` rows of plates hanging `length` head units from the hip line (h head
    units above the waist joint), resting on the legs (pass the body as over=...) like the kit's cloth does.
    az=(a0, a1): the arc it covers in degrees round the body (0 front, 180 back; (35, 325) leaves the front
    open for a tabard), or None for a closed skirt. Other options go to lamellar()."""
    closed = az is None; n = plates * sub
    top = torso_ring(rig, h, pad, n, az=az)
    sheet = drape(top, length * rig.hu, 'dark', centre=rig.J['pelvis'], closed=closed, cols=n, nv=bands, flare=flare, folds=1, depth=0.0, over=over,
                  thick=0, ground=rig.ground, reach=reach, relax=relax, margin=.05, name='_sheet')
    P = read_grid(sheet, n + (0 if closed else 1)); bpy.data.objects.remove(sheet)
    c = rig.J['pelvis']; centre = [(c.x, c.y, sum(p.z for p in row) / len(row)) for row in P]
    return lamellar(P, closed=closed, plates=plates, sub=sub, step=step, centre=centre, name=name, **kw)


# ------------------------------------------------------------------------------------------------ thorns and briars
def thorn(base_, d, length, r=None, mat='bone', bend=.25, toward=(0, 0, 1), seg=6, name='thorn', **kw):
    """One thorn: a spike from the world point base_ along d, its tip curving toward the world direction `toward`."""
    d = V(d).normalized(); t = V(toward); t = t - d * t.dot(d)
    return cone(frame(base_, d, x=t if t.length > 1e-4 else None), r if r is not None else length * .15, length, mat, seg, name, bend=bend, **kw)

def _smooth(pts, n):
    """Catmull-Rom resampling of a polyline to n points."""
    P = [V(p) for p in pts]; m = len(P); out = []
    for k in range(n):
        s = k / (n - 1) * (m - 1); i = min(int(s), m - 2); f = s - i
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3))
    return out

def briar(pts, r=.03, mat='wood', thorn_mat='bone', every=.16, thorn_len=.11, seed=1, tone=(.72, .86, .55), away=None, name='briar',
          seg=4, taper=.55, n=None, spin=70, **kw):
    """A briar stem through the world points pts, with small hooked thorns standing off it every `every` world
    units. away: a point, or a function p -> direction, that the thorns point away from (the thing the briar is
    wound round); spin: how far (degrees) the thorns swing to either side of that. taper: radius at the far end as
    a fraction of r. Returns the objects."""
    rnd = random.Random(seed); P = _smooth(pts, n or (len(pts) if len(pts) >= 10 else len(pts) * 3)); m = len(P)
    rad = [r * (1 - (1 - taper) * k / (m - 1)) for k in range(m)]
    out = [tube(P, rad, mat, seg, name=name, angle=180, tone=tone, **kw)]
    cum = [0.0]
    for a, b in zip(P, P[1:]): cum.append(cum[-1] + (b - a).length)
    s = every * .5; k = 0
    while s < cum[-1] - every * .3:
        i = max(0, min(m - 2, next(j for j in range(m - 1) if cum[j + 1] >= s)))
        f = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i]); p = P[i].lerp(P[i + 1], f); tg = (P[i + 1] - P[i]).normalized()
        if callable(away): o_ = V(away(p))
        elif away is not None: o_ = p - V(away)
        else: o_ = tg.orthogonal()
        o_ = o_ - tg * o_.dot(tg); o_ = o_.normalized() if o_.length > 1e-6 else tg.orthogonal().normalized()
        d = Quaternion(tg, math.radians(rnd.uniform(-spin, spin))) @ o_
        L = thorn_len * rnd.uniform(.75, 1.25)
        out.append(thorn(p + d * (rad[i] * .4), (d + tg * rnd.uniform(-.35, .35)).normalized(), L, max(rad[i] * .95, L * .2), thorn_mat, bend=.3,
                         toward=tg * (1 if k % 2 else -1), seg=4, name=name + '_thorn'))
        s += every * rnd.uniform(.8, 1.2); k += 1
    return out

def wind_limb(rig, bone, t0, t1, turns=2.0, pad=.03, a0=0.0, n=None):
    """Points of a spiral wound round a limb bone from fraction t0 to t1 (pad world units off the limb), and the
    function that gives the outward direction at a point (for briar(away=...))."""
    n = n or max(8, int(turns * 7)); pts = []
    for k in range(n + 1):
        t = t0 + (t1 - t0) * k / n
        pts.append(rig.limb_pt(bone, t, a0 + 360 * turns * k / n, rig.limb_r(bone, t) + pad))
    F = rig.F[bone]; o = F.translation.copy(); z = (F.to_3x3() @ V((0, 0, -1))).normalized()
    return pts, (lambda p: (p - o) - z * (p - o).dot(z))

def wind_shaft(M_, z0, z1, radius, turns=2.0, a0=0.0, n=None):
    """Points of a spiral round the local Z axis of the frame M_ (a weapon's haft) from z0 to z1, and the outward function."""
    n = n or max(8, int(turns * 7)); pts = []
    for k in range(n + 1):
        a = math.radians(a0) + TAU * turns * k / n
        pts.append(M_ @ V((radius * math.cos(a), radius * math.sin(a), z0 + (z1 - z0) * k / n)))
    o = M_.translation.copy(); z = (M_.to_3x3() @ V((0, 0, 1))).normalized()
    return pts, (lambda p: (p - o) - z * (p - o).dot(z))

def limb_thorns(rig, bone, specs, mat='bone', pad=.02, lean=0.0, bend=.25, name=None, **kw):
    """Thorns standing on a limb's armour. specs: (t, angle, length) each: fraction along the bone, degrees round
    it (0 front, 90 outer side, 180 back) and length in world units. lean: degrees they tip toward the joint above."""
    F = rig.F[bone]; up = (F.to_3x3() @ V((0, 0, 1))).normalized(); out = []
    for t, ang, L in specs:
        r = rig.limb_r(bone, t) + pad; p = rig.limb_pt(bone, t, ang, r); c = rig.limb_pt(bone, t)
        d = (p - c).normalized(); d = (d * math.cos(math.radians(lean)) + up * math.sin(math.radians(lean))).normalized()
        out.append(thorn(p - d * (L * .12), d, L, mat=mat, bend=bend, toward=up, name=name or ('thorn_' + bone), **kw))
    return out


# ------------------------------------------------------------------------------------------------ thorn-crown helm
def thorn_helm(rig, scale=1.08, cap='dark', band='steel', mask_mat='steel', slit='dark', seg=20, name='helm', opening=58,
               mask_tone=.95, ridge='steel', **kw):
    """The Reavers' helm: a close skull cap with a raised brow band and a neck guard, open at the face, and a
    pointed face plate set into the opening (slanted eye slits, a ridge down to a thorn-shaped chin).
    ridge: material of a low comb over the cap from brow to nape (None for none): it gives the black dome some
    form and shows from above which way the head faces. Put the crown on it with thorn_crown().
    scale: size relative to the head."""
    hu = rig.hu * scale; F = rig.F['head']; out = []
    #        z     rx    front  back
    prof = [(-.44, .52, .50, .60), (-.36, .46, .47, .525), (-.16, .455, .49, .51), (.04, .475, .52, .545), (.21, .485, .535, .555),
            (.23, .515, .565, .585), (.335, .515, .565, .585), (.355, .48, .525, .55),
            (.50, .455, .50, .52), (.64, .39, .42, .44), (.75, .27, .29, .30), (.82, .10, .11, .12)]
    op = math.radians(opening); rows = []
    for i, (z, rx, rf, rb) in enumerate(prof):
        row = []
        for k in range(seg):
            th = TAU * k / seg; s_, c_ = math.sin(th), math.cos(th); t = (th + math.pi) % TAU - math.pi
            x = rx * s_; y = -(rf if c_ > 0 else rb) * c_
            if i <= 4 and abs(t) < op - 1e-3: x *= .80; y *= .80          # the face opening: set back, in shadow
            row.append(F @ (V((x, y - .02, z)) * hu))
        rows.append(row)
    def fm(v, u):
        t = ((TAU * (u + .5) / seg) + math.pi) % TAU - math.pi
        if v in (4, 5, 6): return 1
        if v < 4 and abs(t) < op: return 2
        if v == 0: return 1
        return 0
    o = grid(rows, [cap, band, slit], closed_u=True, cap1=True, name=name, fmat=fm, **kw)
    fix_normals(o, outward_from=F @ (V((0, 0, .2)) * hu)); out.append(o)
    if ridge:                                                 # the comb: along the cap's centre line, half sunk into it
        top = [(z, rf, rb) for z, rx, rf, rb in prof if z >= .355]
        pts = [V((0, -rf - .02, z)) for z, rf, rb in top] + [V((0, -.02, .835))] + [V((0, rb - .02, z)) for z, rf, rb in reversed(top)]
        out.append(tube([F @ (q * hu) for q in _smooth(pts, 15)], .036 * hu, ridge, 4, name=name + '_ridge'))
    # the face plate
    zs = [.235, .125, .12, .035, .03, -.08, -.20, -.33, -.47]
    half = [50, 52, 52, 52, 52, 49, 42, 29, 0.6]
    rad = [.50, .52, .52, .52, .52, .525, .51, .485, .45]
    keel = [.0, .015, .015, .03, .03, .05, .07, .09, .11]
    nu = 8; P = []
    for i, (z, hw, rr, kl) in enumerate(zip(zs, half, rad, keel)):
        row = []
        for k in range(nu + 1):
            u = -1 + 2 * k / nu; a = math.radians(u * hw); r_ = rr; zz = z
            if i in (1, 2, 3, 4): zz += .075 * (abs(u) - .5)                    # the eye slits slant up to the temples
            if i in (2, 3) and abs(abs(u) - .5) < .01: r_ -= .06                # ... and are cut in
            row.append(F @ (V((.90 * r_ * math.sin(a), -r_ * math.cos(a) - kl * math.exp(-(a / .30) ** 2) - .02, zz)) * hu))
        P.append(row)
    def fmm(v, u): return 1 if (v in (1, 2, 3) and u in (1, 2, 5, 6)) else 0
    m = grid(P, [mask_mat, slit], name=name + '_mask', fmat=fmm, angle=30, tone=mask_tone, **kw)
    fix_normals(m, outward_from=F @ (V((0, 0, .0)) * hu)); solid(m, .025 * hu, -1); out.append(m)
    for sx in (-1, 1):                                        # breathing slits on the cheeks
        for k in range(3):
            a = math.radians(sx * (15 + 9 * k)); z = -.115 - .035 * k; r_ = .522 - .012 * k
            Ms = F @ T(*(V((.90 * r_ * math.sin(a), -r_ * math.cos(a) - .05 * math.exp(-(a / .30) ** 2) - .02, z)) * hu)) @ R(math.degrees(a), 'Z') @ R(sx * 24, 'Y')
            out.append(box((.022 * hu, .03 * hu, .12 * hu), slit, Ms, name + '_breath'))
    return out

def thorn_crown(rig, scale=1.08, n=13, long=.52, short=.24, lean=36, z=.285, mat='bone', vine='wood', seed=5, vine_r=.05, back=1.0,
                front=1.0, bend=.28, pattern=(1.0, .46, .74, .40), spread=1.0, name='crown', vine_tone=(.72, .86, .55), tiers=1, vines=2,
                inset=0.0, jitter=1.0, thick=.13, **kw):
    """A crown of thorns round the helm's brow band: a wreath of twisted briar stems and n thorns of unequal
    length leaning outward (lean degrees from upright), their tips curving up. long / short: the longest and
    shortest thorn in head units; back / front: extra length for the thorns behind / over the face; tiers=2 adds
    a lower ring of short thorns pointing further out; vines: number of stems in the wreath (0 to add only thorns
    to a wreath that is already there); inset: start the thorns that far inside the wreath (head units);
    jitter: how unruly the thorns are (0 = a regular crown, 1 = a wild one); thick: a thorn's base radius as a
    fraction of its length. Many thorns all the way round: never a pair of horns."""
    hu = rig.hu * scale; F = rig.F['head']; Fr = F.to_3x3(); rnd = random.Random(seed); out = []
    def ringp(az, w=0.0, dz=0.0, grow=0.0):
        s_, c_ = math.sin(az), math.cos(az)
        return F @ (V(((.535 + grow) * (1 + w) * s_, -((.585 if c_ > 0 else .605) + grow) * (1 + w) * c_ - .02, z + dz)) * hu)
    m = 22
    for j in range(vines):
        ph = j * TAU / max(vines, 1)
        pts = [ringp(TAU * k / m, .035 * math.sin(5 * TAU * k / m + ph), .05 * math.cos(5 * TAU * k / m + ph)) for k in range(m)]
        out.append(_k._closed_tube(pts, vine_r * hu, vine, 4, Fr @ V((0, 0, 1)), name + '_vine%d' % j, angle=180, tone=vine_tone))
    up = Fr @ V((0, 0, 1)); J = jitter
    for tier in range(tiers):
        nn = n if tier == 0 else n + 3
        for i in range(nn):
            az = TAU * (i + .5 * tier + rnd.uniform(-.18, .18) * J) / nn + (TAU / nn / 2 if tier == 0 else 0)
            c_ = math.cos(az); radial = (Fr @ V((math.sin(az), -c_, 0))).normalized(); tang = (Fr @ V((c_, math.sin(az), 0))).normalized()
            q = pattern[i % len(pattern)] * (1 + rnd.uniform(-.12, .12) * J)
            L = (short + (long - short) * q) * hu * (1 + (back - 1) * max(0, -c_) ** 1.5) * (1 + (front - 1) * max(0, c_) ** 2)
            ln = math.radians(lean * spread * (1 + rnd.uniform(-.25, .25) * J))
            if tier == 1: L *= .5; ln = math.radians(rnd.uniform(62, 80))
            d = (radial * math.sin(ln) + up * math.cos(ln) + tang * rnd.uniform(-.16, .16) * J).normalized()
            b0 = ringp(az, 0, -.03 * tier, -.02 - inset)
            out.append(thorn(b0, d, L, max(L * thick, .06 * hu), mat, bend=bend * (1 + rnd.uniform(-.4, .3) * J), toward=up if tier == 0 else radial,
                             name=name + '_thorn', **kw))
    return out


# ------------------------------------------------------------------------------------------------ shoulders and straps
def thorn_pauldron(rig, side, size=1.0, mat='leather', rim='steel', lames=2, pad=.05, thorns=((16, 0, .36), (44, 62, .26), (44, -62, .26)),
                   thorn_mat='bone', bend=.3, name=None, tilt=0.0, lame_mat=None, studs=0, stud_mat='steel', tiers=1, top_mat=None, flat=1.0,
                   step=.78, **kw):
    """Spiked shoulder piece: the kit's layered pauldron (cap + lames, here in leather with a metal edge) carrying
    thorns. tiers: number of caps stacked one on another, each `step` times the size of the one below (top_mat:
    material of the upper caps); flat < 1 lowers the caps. thorns: (polar, azimuth, length[, tier]) each: degrees
    from the cap's pole, degrees round it (0 front, 90 down the outside of the arm, -90 toward the neck, 180 back),
    length in head units, and which cap it stands on (0 = the lowest; default the top one). Returns the parts."""
    sg = 1 if side == 'L' else -1; hu = rig.hu; J = rig.J['shoulder_' + side]; Fc = rig.F['chest'].to_3x3(); Fa = rig.F['uparm_' + side]
    arm = -(Fa.to_3x3() @ V((0, 0, 1)))
    up = Fc @ V((0, 0, 1)); out_ = Fc @ V((sg, 0, 0)); fwd = Fc @ V((0, -1, 0))
    pole = (up * .80 + out_ * .62 - arm * .30 + out_ * tilt).normalized()
    x = fwd - pole * fwd.dot(pole); x.normalize()
    Mc = Matrix((pole.cross(x), -x, pole)).transposed().to_4x4()
    r = sum(rig.radii['shoulder_' + side]) / 2 + pad
    c = J + up * (.02 * hu) - out_ * (.06 * hu); Mc.translation = c
    rr = (r * 1.22 * size, r * 1.42 * size, r * 1.16 * size * flat); nm = name or ('pauldron_' + side)
    caps = [(Mc, rr)]
    parts = [dome(Mc, rr, (0, 84), nu=16, nv=6, mat=mat, name=nm, ridge=.05, rim=rim, thick=.02, **kw)]
    for k in range(1, tiers):                                 # heavy, layered shoulders: smaller caps stacked on the first
        Mk = caps[-1][0] @ T(0, 0, caps[-1][1][2] * .34); rk = tuple(q * step for q in caps[-1][1]); caps.append((Mk, rk))
        parts.append(dome(Mk, rk, (0, 86), nu=14, nv=5, mat=top_mat or mat, name='%s_cap%d' % (nm, k), ridge=.06, rim=rim, thick=.02, **kw))
    for k in range(lames):
        t0 = .10 + .17 * k; t1 = t0 + .25
        parts.append(limb_plate(rig, 'uparm_' + side, t0, t1, pad=(pad + .075 * size - .012 * k, pad + .115 * size - .012 * k), mat=lame_mat or mat, seg=10,
                                rows=2, cover=215, face=95, rim=rim, rim_w=.28, thick=.02, name='pauldron_lame_%s%d' % (side, k), **kw))
    R3 = Mc.to_3x3()
    for sp in thorns:
        pol, azm, L = sp[:3]; Mk, rk = caps[sp[3] if len(sp) > 3 else -1]
        p_, a_ = math.radians(pol), math.radians(azm * sg)
        dl = V((math.sin(p_) * math.sin(a_), -math.sin(p_) * math.cos(a_), math.cos(p_)))
        spt = V((rk[0] * dl.x, rk[1] * dl.y, rk[2] * dl.z)); nl = V((dl.x / rk[0], dl.y / rk[1], dl.z / rk[2])).normalized()
        d = (R3 @ nl).normalized(); L_ = L * hu
        parts.append(thorn(Mk @ (spt * .93), d, L_, max(L_ * .15, .05 * hu), thorn_mat, bend=bend, toward=pole + up * .5, name='pauldron_thorn_' + side))
    if studs:                                                 # a row of studs just above the rim of the lowest cap
        pp = []; nn = []
        for k in range(studs):
            p_, a_ = math.radians(70), TAU * (k + .5) / studs
            dl = V((math.sin(p_) * math.sin(a_), -math.sin(p_) * math.cos(a_), math.cos(p_)))
            pp.append(Mc @ V((rr[0] * dl.x, rr[1] * dl.y, rr[2] * dl.z))); nn.append(R3 @ V((dl.x / rr[0], dl.y / rr[1], dl.z / rr[2])).normalized())
        parts.append(rivets(pp, nn, r=.028 * size, mat=stud_mat, name='pauldron_studs_' + side))
    return parts


def baldric(rig, a, b, mat='leather', width=.16, pad=.12, n=12, thick=.03, name='baldric', **kw):
    """A strap lying over the torso between two points given as (azimuth degrees, height): 0 front, 90 the figure's
    left, 180 back; height in head units above the waist joint (see torso_ring). Like the kit's strap(), but it
    follows the body's real girth (rig.girth) and the bends of the spine."""
    hu = rig.hu; pts = []; nrm = []
    for i in range(n + 1):
        t = i / n; az = a[0] + (b[0] - a[0]) * t; h = a[1] + (b[1] - a[1]) * t
        p = torso_ring(rig, h, pad, 1, az=(az, az))[0]; q = torso_ring(rig, h, pad + .3, 1, az=(az, az))[0]
        pts.append(p); nrm.append((q - p).normalized())
    rows = [[], []]
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized(); s_ = t.cross(nrm[i]).normalized()
        rows[0].append(p + s_ * (width * hu / 2)); rows[1].append(p - s_ * (width * hu / 2))
    o = grid(rows, mat, name=name, **kw); fix_normals(o, outward_from=pts[n // 2] - nrm[n // 2]); solid(o, thick, 1)
    return o


# ------------------------------------------------------------------------------------------------ cloth extras
def scarf(rig, mat='house', z=1.02, a=.66, d=.50, r=.17, coils=2, seg=18, name='scarf', tone=(1.0, .93, .93), seed=2, **kw):
    """A rolled scarf or cowl wound round the neck and lying on the shoulders: `coils` fat uneven rolls.
    z: height above the chest joint; a / d: half-width and depth of the ring; r: roll thickness (head units)."""
    hu = rig.hu; rnd = random.Random(seed); out = []; Fr = rig.F['chest'].to_3x3(); up = Fr @ V((0, 0, 1))
    for j in range(coils):
        q = 1 + .16 * j; zz = z - .13 * j; ph = rnd.random() * TAU; rings = []
        ctr = rig.at('chest', (0, .05, zz))
        pts = _k._torso_ring(rig, 'chest', zz, a * q, d * q * .92, d * q, seg, power=2.0, y0=.05)
        for k, p in enumerate(pts):
            o_ = (p - ctr); o_ = (o_ - up * o_.dot(up)).normalized()
            rr = r * hu * (1 - .10 * j) * (1 + .16 * math.sin(3 * TAU * k / seg + ph) + .08 * math.sin(7 * TAU * k / seg + ph * 2))
            p2 = p + up * (.05 * hu * math.sin(2 * TAU * k / seg + ph))
            rings.append(ring(p2, o_, up, rr * .92, rr * 1.12, 7))
        rings.append(rings[0])
        o = loft(rings, mat, False, False, '%s%d' % (name, j), angle=180, tone=tone if j == 0 else 1.0, grad=.12, **kw); fix_normals(o); out.append(o)
    return out

def edge_thorns(pts, out_dirs, length=.16, every=2, mat='bone', seed=3, droop=.5, name='edge_thorn', bend=.3, jitter=.25, **kw):
    """A row of thorns along a cloth edge. pts: the edge's world points in order; out_dirs: the outward direction
    at each (or one for all); every: one thorn per this many points; droop: 0 = straight out, 1 = straight down."""
    rnd = random.Random(seed); out = []
    for i in range(every // 2, len(pts), every):
        d0 = V(out_dirs[i] if hasattr(out_dirs[0], '__len__') else out_dirs).normalized()
        d = (d0 * (1 - droop) + V((0, 0, -1)) * droop + V((rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter), 0)) * .5).normalized()
        L = length * rnd.uniform(.7, 1.3)
        out.append(thorn(V(pts[i]) - d * (L * .1), d, L, max(L * .16, .02), mat, bend=bend, toward=d0, seg=5, name=name, **kw))
    return out

def row_thorns(pts, centre, length=.2, every=2, lift=.3, **kw):
    """Thorns along a row of cloth points, pointing away from the vertical line through `centre` and `lift`
    upward (lift < 0 droops them): for the hem or the shoulder line of a cloak. Options as edge_thorns()."""
    c = V(centre); dirs = []
    for p in pts:
        d = V((p[0] - c.x, p[1] - c.y, 0)); d = d.normalized() if d.length > 1e-6 else V((0, 1, 0))
        dirs.append((d + V((0, 0, lift))).normalized())
    return edge_thorns(pts, dirs, length=length, every=every, droop=0.0, **kw)

def loincloth(rig, cen=0.0, half=30, length=2.0, mat='house', hem='house_dark', pad=.20, over=None, hs=(.02, -.12), seg=10, name='loincloth', **kw):
    """A hanging cloth panel from the waist (a loincloth or a sash end): centred `cen` degrees round the body
    (0 front, 90 the figure's left, 180 back), `half` degrees wide to each side, `length` head units long.
    pad: clearance over the body at the waist (head units); other options go to the kit's drape()."""
    rows = [torso_ring(rig, h, pad, seg, az=(cen - half, cen + half)) for h in hs]
    c = math.radians(cen); out = rig.dir('pelvis', (math.sin(c), -math.cos(c), 0)); out.z = 0
    return drape(rows, length * rig.hu, mat, out=out, over=over, hem=hem, name=name, **kw)


def thorn_whorl(M_, r=.12, n=6, mat='bone', ring_mat='steel', length=1.5, hook=38, name='whorl', boss=True, dish=0.0, ring=True, **kw):
    """The Thorne badge: a ring with n hooked thorns all sweeping the same way round, like a briar rose seen from
    above. In the local XZ plane of M_, facing local -Y. r: ring radius; length: thorn length as a multiple of r;
    dish: how much the thorns lean back toward local +Y (to lie on a domed shield)."""
    out = [torus(M_ @ R(90, 'X'), r, r * .20, ring_mat, 14, 5, name + '_ring')] if ring else []
    R3 = M_.to_3x3()
    for k in range(n):
        a = TAU * k / n; rad = R3 @ V((math.sin(a), 0, math.cos(a))); tan = R3 @ V((math.cos(a), 0, -math.sin(a)))
        d = (rad * math.cos(math.radians(hook)) + tan * math.sin(math.radians(hook)) + R3 @ V((0, dish, 0))).normalized()
        out.append(thorn(M_ @ V((r * .9 * math.sin(a), -r * .08, r * .9 * math.cos(a))), d, r * length, r * .26, mat, bend=.45, toward=tan, seg=5,
                         name=name + '_thorn', **kw))
    if boss: out.append(lathe([(r * .62, 0), (r * .5, r * .22), (r * .22, r * .36), (0, r * .40)], ring_mat, 8, name + '_boss', M_ @ R(90, 'X'), cap0=False, cap1=False))
    return out

def knee_thorn(rig, side, length=.26, mat='bone', pad=.07, lift=35, **kw):
    """A thorn standing on the point of the knee (wear it on a knee cop)."""
    Fa, Fb = rig.F['thigh_' + side].to_3x3(), rig.F['shin_' + side].to_3x3(); J = rig.J['knee_' + side]
    z = (Fa @ V((0, 0, 1)) + Fb @ V((0, 0, 1))).normalized(); fr = Fa @ V((0, -1, 0)) + Fb @ V((0, -1, 0)); fr = (fr - z * fr.dot(z)).normalized()
    r = sum(rig.radii['knee_' + side]) / 2 + pad
    d = (fr * math.cos(math.radians(lift)) + z * math.sin(math.radians(lift))).normalized()
    return [thorn(J + fr * (r * 1.30) + z * (r * .25) - d * (length * .15), d, length, max(length * .17, .035), mat, bend=.3, toward=z, name='knee_thorn_' + side, **kw)]


# ------------------------------------------------------------------------------------------------ torn cloth
def torn_profile(m, seed=1, tongues=7, notch=.06, vary=.10, tears=2, tear=.30, slant=.07, jitter=.012, ends=0.0):
    """How much each of the m columns of a cloth is cut short at a torn hem (fractions of its length, 0 = whole):
    `tongues` uneven tatters, each longest near its middle (notch: how much shorter its corners are), cut on the
    slant (slant) and of different lengths (vary); `tears` of the gaps between them are ripped `tear` deep.
    ends: extra cut toward the two side edges. Use with tear_hem()."""
    rnd = random.Random(seed)
    w = [rnd.uniform(.6, 1.5) for _ in range(tongues)]; tot = sum(w); bc = [0]
    for x in w: bc.append(bc[-1] + x / tot)
    bc = [int(round(x * (m - 1))) for x in bc]; bc[-1] = m - 1
    base_ = [rnd.uniform(0, vary) for _ in range(tongues)]; sl = [rnd.uniform(-slant, slant) for _ in range(tongues)]
    cut = [None] * m
    for k in range(tongues):
        a, b = bc[k], max(bc[k + 1], bc[k] + 1)
        for i in range(a, min(b, m - 1) + 1):
            s_ = (i - a) / (b - a); c = base_[k] + notch * abs(2 * s_ - 1) ** 1.6 + sl[k] * (s_ - .5)
            cut[i] = c if cut[i] is None else max(cut[i], c)
    for j in rnd.sample(range(1, tongues), min(tears, tongues - 1)):
        cut[bc[j]] = max(cut[bc[j]], tear * rnd.uniform(.75, 1.0))
    out = []
    for i, c in enumerate(cut):
        u = 2 * i / (m - 1) - 1
        out.append(min(.8, max(0.0, (c or 0.0) + ends * u ** 4 + rnd.uniform(0, jitter))))
    return out

def tear_hem(o, cut, keep=1, thick=.03, inner=None):
    """Tear the lower edge of a drape() / cloak() sheet that was made with thick=0: column i is cut short by the
    fraction cut[i] of its length, and its points move up ALONG THE CLOTH (the kit's ragged= pulls the hem rows up
    in a line but leaves them blown back by sweep=, which throws shards out of a wind-swept cloak).
    keep: number of top rows that stay where they are. Then the sheet gets its thickness and lining."""
    m = len(cut); vs = o.data.vertices; nrows = len(vs) // m
    for i in range(m):
        col = [vs[r * m + i].co.copy() for r in range(nrows)]; cum = [0.0]
        for r in range(keep - 1, nrows - 1): cum.append(cum[-1] + (col[r + 1] - col[r]).length)
        total = cum[-1] * (1 - cut[i]); n = nrows - keep
        for k in range(1, n + 1):
            s_ = total * k / n
            j = max(0, min(len(cum) - 2, next((q for q in range(len(cum) - 1) if cum[q + 1] >= s_ - 1e-9), len(cum) - 2)))
            f = (s_ - cum[j]) / max(1e-9, cum[j + 1] - cum[j])
            vs[(keep - 1 + k) * m + i].co = col[keep - 1 + j].lerp(col[keep + j], f)
    o.data.update()
    if thick: solid(o, thick, -1, inner=inner, even=False)
    return o

def torn_cloak(rig, mat='house', inner='house_dark', cols=44, torn=None, thick=.03, name='cloak', **kw):
    """The kit's cloak() with a torn lower edge: torn = options for torn_profile() (or a ready list of cuts, one per
    column, cols + 1 of them). Other options go to cloak(). Returns (the cloak object, its rows of points)."""
    o = cloak(rig, mat, inner=None, cols=cols, thick=0, ragged=0, name=name, **kw)[0]
    cut = torn if isinstance(torn, (list, tuple)) else torn_profile(cols + 1, **(torn or {}))
    tear_hem(o, cut, keep=3, thick=thick, inner=inner)
    return o, read_grid(o, cols + 1)


# ------------------------------------------------------------------------------------------------ forged blades
def forged_blade(M_, pt, vs, cheek='steel', edge='steel', cheek_tone=.40, bevel=.76, name='blade', angle=28, **kw):
    """A blade with a forged look: a wedge that is thick at its back and thins to the edge, in two parts, a dark
    cheek and a bright ground bevel. pt(u, v, side) gives the local point at u (0 back .. 1 edge) and v (along the
    blade), on the front (side -1) or back (+1) face; vs: the v values of the rows; bevel: u where the grinding
    starts. (The `dark` material is so black that a blade made of it disappears against a dark table: the cheek is
    `steel` painted dark instead.) Returns the two objects."""
    out = []
    for nm, us, mt, tn in ((name, (0, bevel * .37, bevel * .71, bevel), cheek, cheek_tone), (name + '_edge', (bevel, (1 + bevel) / 2, 1.0), edge, 1.0)):
        rows = []
        for v in vs:
            back = us[-2::-1] if us[-1] >= 1 else us[::-1]
            rows.append([M_ @ pt(u, v, -1) for u in us] + [M_ @ pt(u, v, 1) for u in back])
        o = grid(rows, mt, closed_u=True, cap0=True, cap1=True, name=nm, angle=angle, tone=tn, **kw); fix_normals(o); out.append(o)
    return out


# ------------------------------------------------------------------------------------------------ the Briar King's glaive
def briar_glaive(M_, above=1.3, below=3.4, head=2.0, width=.8, r=.065, mat='wood', blade_mat='steel', collar='steel', barbs=3, name='glaive',
                 barb=.42, **kw):
    """Great glaive on a pole (the kit's shaft): a long forged blade with a swelling edge toward local +X and a
    beak hooked back at the tip, thick along its back, where `barbs` hooked spikes stand off it like the thorns
    of a briar stem. above / below: pole length either side of the grip; barb: length of the longest barb."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft', cap=collar); z0 = above; w = width; h = head; R3 = M_.to_3x3()
    ev = [-.03, .05, .17, .36, .56, .73, .88, .97, 1.0]; ex = [r * 1.3, w * .26, w * .58, w * .84, w * .97, w * .93, w * .70, w * .34, -w * .20]
    sv = [-.03, .10, .50, .86, .95, 1.0]; sx = [-r * 1.15, -w * .12, -w * .08, -w * .04, -w * .10, -w * .20]
    Ts = r * 1.9
    def pt(u, v, side):
        xs = float(np.interp(v, sv, sx)); xe = float(np.interp(v, ev, ex)); bv = .74
        t = Ts * (1 - .66 * u / bv) if u < bv else Ts * .34 * (1 - (u - bv) / (1 - bv))
        return V((xs + (xe - xs) * u, side * t * (1 - .55 * max(0.0, v)) / 2, z0 + h * v))
    out += forged_blade(M_, pt, ev[:-1] + [.995], blade_mat, blade_mat, bevel=.74, name=name + '_blade', **kw)
    for i in range(barbs):                                                   # barbs on the back, hooked toward the tip
        v = .74 - .50 * i / max(1, barbs - 1) if barbs > 1 else .5; L = barb * (1 - .13 * i)
        b = M_ @ V((float(np.interp(v, sv, sx)) + .02, 0, z0 + h * v))
        out.append(thorn(b, R3 @ V((-1, 0, .25)), L, L * .20, blade_mat, bend=.34, toward=R3 @ V((0, 0, 1)), seg=5, name=name + '_barb'))
    out.append(lathe([(r * 1.3, z0 - .30), (r * 1.6, z0 - .20), (r * 1.3, z0 - .12), (r * 1.55, z0 - .06), (r * 1.2, z0 + .02)], collar, 8, name + '_collar', M_,
                     cap0=False, cap1=False))
    return out

def rag(M_, length=.8, width=.22, mat='house', sweep=(0, .3, 0), seed=2, name='rag', folds=1.4, depth=.05, cut=None, r=.08, shift=0.0, **kw):
    """A torn strip of cloth tied round a pole and hanging from it: M_ is a frame on the pole's axis (local Z along
    the pole) at the knot; the strip hangs from the side local -Y of the pole and is `width` wide across local X
    (shift: moved that far along local X, to show beside the pole). sweep: world offset of its end (wind)."""
    R3 = M_.to_3x3(); side = (R3 @ V((1, 0, 0))).normalized(); outd = (R3 @ V((0, -1, 0))).normalized(); n = 5
    top = [M_ @ V((r * math.sin(a), -r * math.cos(a), 0)) for a in np.linspace(-1.1, 1.1, n)]          # gathered at the knot
    c = M_ @ V((0, -r, 0)) + outd * (r * .7) - V((0, 0, width * .5)) + side * shift
    wide = [c + side * (width * (k / (n - 1) - .5)) for k in range(n)]                                   # then spreading out
    o = drape([top, wide], length, mat, out=outd, cols=6, nv=6, flare=.10, folds=folds, depth=depth, sweep=sweep, thick=0, seed=seed, name=name, **kw)
    tear_hem(o, cut or torn_profile(7, seed=seed, tongues=2, notch=.10, vary=.15, tears=1, tear=.35), keep=2, thick=.02)
    knot = torus(M_, r * 1.05, r * .38, mat, 10, 5, name + '_knot', tone=.85)
    return [o, knot]


# ------------------------------------------------------------------------------------------------ the Reavers' axe
def reaver_axe(M_, above=1.15, below=.5, head=.72, width=.60, r=.045, mat='wood', cheek='steel', edge='steel', metal='steel', beard=.55, spike=.32,
               barbs=2, barb=.15, name='axe', cheek_tone=.40, **kw):
    """A forged bearded axe, edge toward local +X: a thick blackened cheek that thins from the eye to a bright
    ground edge, teeth (barbs) under the beard, and a hooked spike on the back. head: height of the edge; width:
    how far the head stands out from the haft; beard: how far the lower corner sweeps down. cheek_tone: how dark
    the cheek is painted (see forged_blade)."""
    out = shaft(M_, above, below, r, mat, name=name + '_haft', cap=metal); z0 = above - head * .34; W = width; h = head
    T0 = r * 2.5; R3 = M_.to_3x3()
    def pt(u, v, side):
        ze = z0 + h * (.17 - .34 * v)                                        # on the eye
        zg = z0 + h * (.54 - (.54 + .42 + beard * .5) * v)                   # on the edge: upper horn -> beard tip
        xg = W * (.92 + .16 * math.sin(math.pi * v) ** .8 - .08 * v)         # the edge bulges; the beard tip sits a little back
        x = r * .7 + (xg - r * .7) * u; z = ze + (zg - ze) * u ** 1.7        # narrow at the eye, flaring to the edge
        t = T0 * (1 - .66 * u / .76) if u < .76 else T0 * .34 * (1 - (u - .76) / .24)   # cheek, then the ground bevel
        return V((x, side * t * (.72 + .28 * math.sin(math.pi * v)) / 2, z))
    out += forged_blade(M_, pt, [j / 8 for j in range(9)], cheek, edge, cheek_tone, bevel=.76, name=name + '_head', **kw)
    for i in range(barbs):                                                   # teeth under the beard
        u = .40 + .30 * i / max(1, barbs - 1) if barbs > 1 else .55
        b = M_ @ ((pt(u, 1, -1) + pt(u, 1, 1)) / 2 + V((0, 0, .02)))
        out.append(thorn(b, R3 @ V((-.30, 0, -1)), barb * (1 - .15 * i), barb * .26, edge, bend=.25, toward=R3 @ V((-1, 0, 0)), seg=5, name=name + '_barb'))
    if spike:                                                                # the back spike, hooked like a thorn
        out.append(thorn(M_ @ V((-r * .5, 0, z0)), R3 @ V((-1, 0, .12)), spike, r * 1.25, edge, bend=.30, toward=R3 @ V((0, 0, -1)), seg=6, name=name + '_spike'))
    out.append(lathe([(r * 1.35, z0 - h * .27), (r * 1.7, z0 - h * .20), (r * 1.7, z0 + h * .20), (r * 1.35, z0 + h * .27), (r * .25, above + .06)], metal, 8,
                     name + '_eye', M_, cap0=False))
    return out


# ------------------------------------------------------------------------------------------------ the house device
def thorn_ring(cloth, at=(.5, .45), r=.4, n=6, mat='house_dark', long=1.8, hole=.62, offset=.016, name='device', sweep=.84, base=.60, **kw):
    """The Thorne device painted on a cloth (a cloak, a tabard: one object made by the kit's cloth functions): a
    briar ring with n hooked thorns, all swept the same way round (not the straight rays of a sun).
    at: where on the sheet (across, down) as fractions; r: radius of the ring (world units); long: reach of the
    thorns as a multiple of r; base / sweep: how wide each thorn is where it leaves the ring and how far round
    its tip is carried (fractions of the spacing). Uses the kit's emblem(), so it follows the folds."""
    out = [emblem(None, 'ring', r, mat, onto=cloth, at=at, hole=hole, offset=offset, name=name + '_ring', **kw)]
    w = TAU / n
    def pol(a, q): return (math.sin(a) * q * r, math.cos(a) * q * r)
    for k in range(n):
        a = w * k
        out.append(emblem(None, [pol(a, .95), pol(a + w * sweep, long), pol(a + w * base, .95)], r, mat, onto=cloth, at=at, offset=offset,
                          name=name + '_thorn', **kw))
    return [o for o in out if o is not None]
