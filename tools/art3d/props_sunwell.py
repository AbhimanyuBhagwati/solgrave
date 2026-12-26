"""The great ring around the Sunwell (`sunwell-ring`).

  /opt/homebrew/bin/blender -b -P tools/art3d/props_sunwell.py -- sunwell-ring        (add  dry  to try it)

A paved ring of dark stone round the pool that the game draws, and seven pylons on the rim behind it. The ring has
partly fallen (the coordinator's correction of 25 Dec): seen from the camera in the south, the three pylons at the back
stand whole and carry light, the two at the sides are broken off at mid height, the two at the front are stumps no
higher than 2.2 with their blocks lying beside them, so nothing hides the pieces.

From the pool outward:
  radius 7.00 to 7.96   a coping, 0.56 high, with a channel in its top (lit along the back, dead elsewhere)
  radius 7.96 to 12.15  the band where pieces stand: exactly flat at Z = 0.40, flagstones with painted joints, two thin
                        gold lines, and under each of the seven seats (radius 10) a sun dais like the `site` model,
                        0.03 proud of the flagstones (so the game's ray finds Z = 0.43 at every seat)
  radius 12.15 to 13.08 two steps up (0.70 and 1.00)
  radius 13.5           the pylons, each on a plinth that the rim of the caldera half buries

Angles in this file are ordinary ones: anticlockwise from +X, so 90 is the back (+Y) and 270 the front (-Y, the camera).
The README's "angle from +X toward -Y" is the negative of that. Pylons stand at 90 + k * 360/7, seats halfway between.

The game puts the model's origin at height 1.39 in the caldera (js/world/props.js) and its ground rises round the
pylons (js/world/land.js: wellProfile and the level pads round the seats). land() below repeats that ground so the
picture shows what the game buries, and so the fallen blocks can be laid on it.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

D = 360 / 7
PHI = [90 + k * D for k in range(7)]                       # the pylons
STATE = ['tall', 'tall', 'mid', 'stump', 'stump', 'mid', 'tall']
SEAT = [90 + (k + .5) * D for k in range(7)]               # the seats, at radius 10
NF = 14                                                    # fine steps per sector: seven flagstones of two steps
HW = .04                                                   # half the width of a channel in the floor
ZB = .40                                                   # the band
R_PYL, LEAN, Z_PL = 13.5, 7.0, 1.95
WS, DS = (2.0, 1.38), (1.42, .98)                          # a shaft's width and depth, foot and top                        # pylon radius, lean toward the pool (degrees), top of the plinth
JOINT = .5                                                 # tint of a joint between flagstones
DEAD = (.40, .40, .45)                                     # tint of a channel that carries no light

# the floor's profile from the pool outward: (radius, height)
PR = [(7.00, 0.), (7.00, .50), (7.06, .56), (7.40, .56), (7.48, .56), (7.90, .56), (7.96, .50), (7.96, ZB),
      (8.10, ZB), (8.16, ZB), (9.05, ZB), (10.00, ZB), (10.95, ZB), (11.84, ZB), (11.90, ZB), (12.15, ZB),
      (12.15, .66), (12.19, .70), (12.60, .70), (12.60, .96), (12.64, 1.00), (13.02, 1.00), (13.08, .94), (13.08, 0.)]

def land(x, y):
    """Height of the game's ground at (x, y), relative to the model's origin (js/world/land.js as of 25 Dec)."""
    sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(max(0., min(1., (v - a) / (b - a))))
    r = math.hypot(x, y)
    if r < 6.5: h = .55 - 1.7 * (1 - (r / 6.5) ** 2)
    elif r < 8: h = .55 + .85 * sm(6.5, 8, r)
    elif r < 12.3: h = 1.4
    elif r < 13.9: h = 1.4 + 1.7 * sm(12.3, 13.9, r)
    else: h = 3.1 - 1.1 * sm(13.9, 17.5, r)
    for lo, hi in ((6.2, 3.5), (4.2, 3.4)):
        for a in SEAT:
            d = math.hypot(x - 10 * math.cos(math.radians(a)), y - 10 * math.sin(math.radians(a)))
            h += (1.4 - h) * sm(lo, hi, d)
    return h - 1.39

class Acc:
    """Collects faces of one material; every face has its own vertices unless you share them yourself."""
    def __init__(self, mat): self.mat = mat; self.v = []; self.f = []; self.t = []
    def face(self, pts, tint):
        i = len(self.v); self.v += pts
        self.t += [tint] * len(pts) if isinstance(tint, (int, float)) or len(tint) == 3 and not isinstance(tint[0], (tuple, list)) else list(tint)
        self.f.append(tuple(range(i, i + len(pts))))
    def emit(self, name, **kw):
        if not self.f: return None
        t = np.array([(q, q, q) if isinstance(q, (int, float)) else q for q in self.t], float)
        return mesh(self.v, self.f, self.mat, 'auto', name=name, tint=t, **kw)

def ang(s, c, r):
    d = math.asin(HW / r); return math.radians(PHI[s % 7]) + d + c / NF * (math.radians(D) - 2 * d)
def P(s, c, j):
    r, z = PR[j]; a = ang(s, c, r); return (r * math.cos(a), r * math.sin(a), z)
def cell(acc, s, c, j, tint):
    """The quad of profile strip j -> j+1 between fine lines c and c+1 of sector s (c = -1: the channel before it)."""
    a = (s - 1, NF) if c < 0 else (s, c); b = (s, 0) if c < 0 else (s, c + 1)
    acc.face([P(*a, j), P(*a, j + 1), P(*b, j + 1), P(*b, j)], tint)

def floor(rnd):
    ST, TR, GL = Acc('stone_dark'), Acc('trim'), Acc('glow')
    lit_ring = lambda s, c: abs((math.degrees(ang(s, c + .5, 7.44)) - 90 + 180) % 360 - 180) < 64
    for s in range(7):
        lit = STATE[s] == 'tall'
        # the channel that runs from this pylon to the coping
        for j in range(23):
            if j == 3: (GL if lit else ST).face(*_chan(s, j, lit))
            elif 4 <= j <= 20: (GL if lit else ST).face(*_chan(s, j, lit))
            else: cell(ST, s, -1, j, 1.0 if j < 3 else .95)
        # the coping: stones two steps long
        for c0 in range(0, NF, 2):
            tone = rnd.uniform(.98, 1.14)
            for c in (c0, c0 + 1):
                e = [tone * (.8 if q in (c0, c0 + 2) else 1.) for q in (c, c, c + 1, c + 1)]      # darker toward the joints
                for j in (0, 1, 2, 4, 5, 6): cell(ST, s, c, j, e)
                (GL if lit_ring(s, c) else ST).face(*_cellpts(s, c, 3, 1.0 if lit_ring(s, c) else DEAD))
        # the band: margins, two gold lines, four rows of flagstones
        for c in range(NF):
            cell(ST, s, c, 7, .84); cell(ST, s, c, 14, .84); cell(TR, s, c, 8, 1.); cell(TR, s, c, 13, 1.)
        for row, j in enumerate((9, 10, 11, 12)):
            edges = list(range(0, NF + 1, 2)) if row % 2 == 0 else [0] + list(range(1, NF, 2)) + [NF]
            for c0, c1 in zip(edges, edges[1:]): slab(ST, s, c0, c1, j, rnd.uniform(1.04, 1.22))
        # the two steps: blocks two steps long, the upper course half a block along
        for c0 in range(0, NF, 2):
            tone = rnd.uniform(.9, 1.06)
            for c in (c0, c0 + 1):
                e = [tone * (.8 if q in (c0, c0 + 2) else 1.) for q in (c, c, c + 1, c + 1)]
                for j in (15, 16, 17): cell(ST, s, c, j, e)
        edges = [0] + list(range(1, NF, 2)) + [NF]
        for c0, c1 in zip(edges, edges[1:]):
            tone = rnd.uniform(.88, 1.04)
            for c in range(c0, c1):
                e = [tone * (.8 if q in (c0, c1) else 1.) for q in (c, c, c + 1, c + 1)]
                for j in (18, 19, 20, 21, 22): cell(ST, s, c, j, e)
    ST.emit('floor'); TR.emit('floor-gold'); GL.emit('floor-light')

def _cellpts(s, c, j, tint):
    a = (s - 1, NF) if c < 0 else (s, c); b = (s, 0) if c < 0 else (s, c + 1)
    return [P(*a, j), P(*a, j + 1), P(*b, j + 1), P(*b, j)], tint
def _chan(s, j, lit): return _cellpts(s, -1, j, 1.0 if lit else DEAD)

def slab(acc, s, c0, c1, j, tone, g=.035):
    """A flagstone of the band between profile rings j and j+1, fine lines c0..c1: flat, its joints only painted."""
    (r0, z), (r1, _) = PR[j], PR[j + 1]; n = c1 - c0; i0 = len(acc.v)
    def pt(c, r, da=0.): a = ang(s, c, r) + da; return (r * math.cos(a), r * math.sin(a), z)
    inn = [pt(c0 + i, r0) for i in range(n + 1)]; out = [pt(c0 + i, r1) for i in range(n + 1)]
    sh = lambda i, r: (g / r if i == 0 else -g / r if i == n else 0.)
    iin = [pt(c0 + i, r0 + g, sh(i, r0)) for i in range(n + 1)]; iout = [pt(c0 + i, r1 - g, sh(i, r1)) for i in range(n + 1)]
    acc.v += inn + out + iin + iout; m = n + 1
    acc.t += [JOINT] * (2 * m) + [tone] * (2 * m)
    I, O, II, IO = (lambda i: i0 + i), (lambda i: i0 + m + i), (lambda i: i0 + 2 * m + i), (lambda i: i0 + 3 * m + i)
    for i in range(n):
        acc.f += [(II(i), IO(i), IO(i + 1), II(i + 1)), (O(i), O(i + 1), IO(i + 1), IO(i)), (I(i + 1), I(i), II(i), II(i + 1))]
    acc.f += [(I(0), O(0), IO(0), II(0)), (O(n), I(n), II(n), IO(n))]

def zipper(A, B):
    """Triangles between two closed rings of (index, angle) seen from above: A inside, B outside, both anticlockwise."""
    f = []; na, nb = len(A), len(B); i = j = 0
    an = lambda L, k: L[k % len(L)][1] + (TAU if k >= len(L) else 0)
    while i < na or j < nb:
        if j >= nb or (i < na and an(A, i + 1) <= an(B, j + 1)):
            f.append((A[i % na][0], B[j % nb][0], A[(i + 1) % na][0])); i += 1
        else:
            f.append((A[i % na][0], B[j % nb][0], B[(j + 1) % nb][0])); j += 1
    return f

def sun_dais(M, radius, top, foot, tone):
    """The `site` model's sun (ten-pointed star, ring, twenty rays) as a low disc: flat top at `top`, edge down to `foot`."""
    sc = radius / 2.30; H = top; RAYS = 10; A0 = math.radians(18); step = TAU / RAYS; W = math.radians(3.3)
    R_STAR_IN, R_STAR, R_RING0, R_RING1, R_SHORT, R_LONG, R_TOP = (q * sc for q in (.25, .56, 1.50, 1.585, 1.88, 2.06, 2.19))
    sv, sf, tv, tf = [], [], [], []
    def Pt(r, a, z=H): return (r * math.cos(a), r * math.sin(a), z)
    def S_(r, a, z=H): sv.append(Pt(r, a, z)); return len(sv) - 1
    def T_(r, a, z=H): tv.append(Pt(r, a, z)); return len(tv) - 1
    c = T_(0, 0); star = [T_(R_STAR if k % 2 == 0 else R_STAR_IN, A0 + k * step / 2) for k in range(2 * RAYS)]
    tf += [(c, star[k], star[(k + 1) % len(star)]) for k in range(len(star))]
    feet = sorted(A0 + k * step / 2 + q * W for k in range(2 * RAYS) for q in (-1, 1))
    A = [(S_(R_STAR if k % 2 == 0 else R_STAR_IN, A0 + k * step / 2), A0 + k * step / 2) for k in range(2 * RAYS)]
    B = [(S_(R_RING0, a), a) for a in feet]; sf += zipper(A, B)
    r0 = [T_(R_RING0, a) for a in feet]; r1 = [T_(R_RING1, a) for a in feet]; n = len(r0)
    tf += [(r0[k], r1[k], r1[(k + 1) % n], r0[(k + 1) % n]) for k in range(n)]
    N = 4 * RAYS; outer = [S_(R_LONG, A0 + k * step / 4) for k in range(N)]
    for k in range(2 * RAYS):
        a = A0 + k * step / 2; long = k % 2 == 0; ra = R_LONG if long else R_SHORT
        tf.append((T_(R_RING1, a - W), T_(ra, a), T_(R_RING1, a + W)))
        an = a + step / 2; rn = R_SHORT if long else R_LONG
        poly = [S_(R_RING1, a + W), S_(R_RING1, an - W)]
        if not long: poly += [outer[(2 * k + 2) % N], outer[(2 * k + 1) % N], outer[(2 * k) % N], S_(ra, a)]
        else: poly += [S_(rn, an), outer[(2 * k + 2) % N], outer[(2 * k + 1) % N], outer[(2 * k) % N]]
        sf.append(tuple(reversed(poly)))
    rows = [outer, [S_(R_TOP, A0 + k * step / 4) for k in range(N)], [S_(radius, A0 + k * step / 4, foot) for k in range(N)]]
    for a_, b_ in zip(rows, rows[1:]): sf += [(a_[k], b_[k], b_[(k + 1) % N], a_[(k + 1) % N]) for k in range(N)]
    tint = np.full((len(sv), 3), tone); tint[rows[1]] = tone * 1.15; tint[rows[2]] = tone * .8
    mesh(sv, sf, 'stone_dark', 'auto', M, 'seat', tint=tint); mesh(tv, tf, 'trim', 'auto', M, 'seat-gold')

def hoop(R_, r_, mat, n=24, m=6, a0=0., a1=360., M=None, **kw):
    """A ring (or an arc of one, its ends closed) in the XY plane: radius R_, thickness r_, m flat sides."""
    full = abs(a1 - a0) >= 360 - 1e-6; k = n if full else n + 1; v = []; f = []
    for i in range(k):
        a = math.radians(a0 + (a1 - a0) * i / n)
        for j in range(m):
            b = TAU * (j + .5) / m; q = R_ + r_ * math.cos(b); v.append((q * math.cos(a), q * math.sin(a), r_ * math.sin(b)))
    for i in range(n):
        i2 = (i + 1) % k
        f += [(i * m + j, i2 * m + j, i2 * m + (j + 1) % m, i * m + (j + 1) % m) for j in range(m)]
    if not full: f += [tuple(range(m)), tuple((k - 1) * m + j for j in reversed(range(m)))]
    return mesh(v, f, mat, 'auto', M, 'hoop', **kw)

def frame(k, r=R_PYL):
    """A pylon's own axes: x along the ring (anticlockwise), y outward, z up; its origin on the ring at radius r."""
    return R(PHI[k] - 90) @ T(0, r, 0)

def block(sx, sy, sz, M, tone, bev=.045, mat='stone_dark'):
    return box(sx, sy, sz, mat, bevel=bev, M=M, tint=(tone, tone, tone))

def strip(M, h, lit, w=.10):
    """A channel on a pylon's inner face: light where the pylon stands whole, a dark groove where it is dead."""
    if lit: return box(w, .03, h, 'glow', M=M)
    return box(w, .03, h, 'stone_dark', M=M, tint=DEAD, edge=0)

def lay(F, k, lx, ly, size, yaw, tilt, sink, tone, on=None):
    """A fallen block lying on the game's ground at (lx, ly) in the pylon's own axes (or on a step whose top is `on`)."""
    p = F @ Vector((lx, ly, 0)); z = (land(p.x, p.y) if on is None else on) - sink
    o = block(*size, T(p.x, p.y, z) @ R(PHI[k] - 90 + yaw) @ R(tilt, 'X') @ R(tilt * .5, 'Y'), tone)
    low = float((get_co(o) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3])[:, 2].min())
    if low < 0: o.matrix_world = T(0, 0, -low) @ o.matrix_world            # nothing below the model's own ground
    return o

def pylon(k, rnd):
    st = STATE[k]; F = frame(k); lit = st == 'tall'; tone = lambda: rnd.uniform(.9, 1.07); parts = []
    # the plinth: two courses of two blocks, a gold line, a cap
    for z0, z1, sp in ((0., .80, -.25), (.80, 1.55, .30)):
        for x0, x1 in ((-1.5, sp), (sp, 1.5)): parts.append(block(x1 - x0 - .012, 1.62, z1 - z0 - .012, F @ T((x0 + x1) / 2, -.05, z0), tone() * .9))
    parts.append(box(2.60, 1.47, .075, 'trim', bevel=.015, M=F @ T(0, -.035, 1.55)))
    parts.append(block(2.52, 1.39, .40, F @ T(0, -.035, 1.55), tone()))
    parts.append(strip(F @ T(0, -.857, .98), .57, lit)); parts.append(strip(F @ T(0, -.727, 1.63), .32, lit))
    # the shaft: courses that narrow upward, leaning toward the pool
    FS = F @ T(0, 0, Z_PL) @ R(LEAN, 'X')
    hs, bands = {'tall': ([1.34, 1.24, 1.14, 1.04, .94, .84] if k == 0 else [1.23, 1.13, 1.03, .93, .83, .78], (1, 3, 5)),
                 'mid': ([1.40, 1.30, .95], (1,)), 'stump': ([.24], ())}[st]
    z = 0.
    for i, h in enumerate(hs):
        t = (z + h / 2) / 7.5; w = lerp(WS[0], WS[1], t); d = lerp(DS[0], DS[1], t); last = i == len(hs) - 1
        if st != 'tall' and last:                                          # the broken course
            o = block(w, d, h, FS @ T(0, 0, z), tone())
            if st == 'mid':                                                  # three cuts leave a tooth standing at one corner
                q = 1 if k == 2 else -1
                cut(o, (0, 0, h * .50), (q * .5, .25, 1)); cut(o, (q * .3, 0, h * .78), (-q * .9, -.2, 1)); cut(o, (0, -.1, h * .7), (q * .1, -.8, 1))
            else:
                cut(o, (0, 0, h * .55), (.3 if k == 3 else -.3, .45, 1)); cut(o, (-.3 if k == 3 else .3, 0, h * .8), (-.55 if k == 3 else .55, -.2, 1))
            parts.append(o); z += h; break
        if i % 2 == 1:
            sp = rnd.uniform(-.16, .16) * w
            for x0, x1 in ((-w / 2, sp), (sp, w / 2)): parts.append(block(x1 - x0 - .01, d, h - .012, FS @ T((x0 + x1) / 2, 0, z), tone()))
        else: parts.append(block(w, d, h - .012, FS @ T(rnd.uniform(-.015, .015), 0, z) @ R(rnd.uniform(-1.2, 1.2)), tone()))
        parts.append(strip(FS @ T(0, -d / 2 + .003, z), h - .012, lit)); z += h
        if i in bands:
            parts.append(box(w + .07, d + .07, .09, 'trim', bevel=.015, M=FS @ T(0, 0, z))); z += .09
    if st == 'tall':                                                         # the eclipse: a gold ring round a dark disc, a last spark below it
        wt, dt = lerp(WS[0], WS[1], z / 7.5), lerp(DS[0], DS[1], z / 7.5)
        for q in (-1, 1): parts.append(block(.34, dt * .92, .72, FS @ T(q * (wt / 2 - .17), 0, z), tone()))
        C = FS @ T(0, 0, z + 1.12)
        parts.append(hoop(.92, .10, 'trim', 28, 6, M=C @ R(90, 'X')))
        parts.append(lathe([(0, -.07), (.62, -.07), (.67, -.02), (.67, .02), (.62, .07), (0, .07)], 'stone_dark', 20, M=C @ T(0, 0, .14) @ R(90, 'X'), tint=(.62, .62, .66)))
        parts.append(ico(.09, 'glow', sub=1, scale=(1, 1, 1.5), shade='flat', M=C @ T(0, 0, -.68)))
    # what fell
    if st == 'stump':
        q = 1 if k == 3 else -1
        parts.append(lay(F, k, q * 2.3, -.35, (1.45, 1.05, .85), q * 22, q * 13, .30, tone()))
        parts.append(lay(F, k, -q * 2.25, -.3, (1.25, .95, .78), -q * 35, -q * 10, .24, tone()))
        parts.append(lay(F, k, q * 3.6, -1.18, (.85, .68, .55), q * 50, q * 7, .03, tone(), on=1.0))      # this one came to rest on the upper step
        for i, (lx, ly, rr) in enumerate(((q * 1.95, .4, .22), (q * 3.5, .1, .22)) + (() if k == 4 else ((-q * 3.4, -.5, .24),))):
            p = F @ Vector((lx, ly, 0)); parts.append(rock(rr, 'stone_dark', seed=k * 7 + i, sub=1, amp=.25, cuts=2, sink=.2, M=T(p.x, p.y, max(land(p.x, p.y) - .04, 0.)), tint=(.9, .9, .9)))
        if k == 4:                                                           # a piece of its gold ring lies where it fell
            p = F @ Vector((3.3, -.45, 0)); parts.append(hoop(.70, .085, 'trim', 12, 6, 0, 150, M=T(p.x, p.y, land(p.x, p.y) + .05) @ R(PHI[k] + 140) @ R(7, 'X')))
    if st == 'mid':
        q = 1 if k == 2 else -1
        parts.append(lay(F, k, q * 2.35, -.3, (1.35, 1.0, .85), q * 30, q * 11, .27, tone()))
        parts.append(lay(F, k, -q * 3.5, -1.15, (.80, .64, .52), -q * 40, q * 6, .03, tone(), on=1.0))
    return parts

def sunwell_ring():
    rnd = begin('sunwell-ring')
    floor(rnd)
    for a in SEAT:
        x, y = 10 * math.cos(math.radians(a)), 10 * math.sin(math.radians(a))
        sun_dais(T(x, y, 0) @ R(a - 90), 2.0, ZB + .03, ZB - .005, .86)
    tops = {}
    for k in range(7):
        ps = pylon(k, rnd); bpy.context.view_layer.update(); zmax = rmax = 0.
        for o in ps:
            co = get_co(o) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
            zmax = max(zmax, float(co[:, 2].max())); rmax = max(rmax, float(np.hypot(co[:, 0], co[:, 1]).max()))
        tops[k] = (zmax, rmax)
        print('PYLON %d at %5.1f deg  %-5s  top %.2f  reach %.2f' % (k, PHI[k] % 360, STATE[k], zmax, rmax), flush=True)
    assert all(tops[k][0] <= 2.2 for k in (3, 4)), 'a front stump is higher than 2.2'
    assert all(5. <= tops[k][0] <= 6. for k in (2, 5)), 'a side pylon is not between 5 and 6'
    assert all(9. <= tops[k][0] <= 11. for k in (0, 1, 6)), 'a back pylon is not between 9 and 11'
    assert max(t[1] for t in tops.values()) <= 14.5, 'something reaches past radius 14.5'
    return finish(land=land)

if __name__ == '__main__': run({'sunwell-ring': sunwell_ring})
