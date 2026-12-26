"""Landmark of the Glasswaste: a glass obelisk that shattered and never fell.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_lm_glasswaste.py -- lm-glasswaste        (add  dry  to try it)

A stepped square plinth of pale stone, a sun on each face of its die and a thin gold line round its cornice. On it the
obelisk: whole for three fifths of its height, then a jagged break that slopes to one side. What was above still
hangs in the air where it stood, in a dozen and more shards that have drifted a little up and outward, the pointed
tip on top, tilted. A thin core of light runs up through the break into the shards. Splinters hang round the break;
fallen shards and small crystals stand about the plinth.

Every piece of glass is a closed solid cut from the one obelisk by planes (the convex solids of props_lm_common), and
is painted in the colours of the province's crystal clusters (props_minerals_crystals.py): deep blue at the root, ice
blue in the body, almost white at the tip, along the long edges and on fresh breaks.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lm_common import *

ZP = 2.56                                  # the top of the plinth
ZB, ZS, ZT = ZP - .06, 11.4, 12.5         # the obelisk as it stood: its foot (let into the plinth), shoulder and apex
W0, W1, CH = .85, .58, .095                # half width at the foot and at the shoulder; how much is cut off each long edge
ZK = 8.6                                   # the middle of the break
LOW_AZ = 160.                              # the break slopes down toward this side
LEVELS = [ZB + .85 * i for i in range(1, 12)]
STOPS = (0., .30, .62, 1.)
RAMP = np.array(((.30, .42, 1.20), (.36, .58, 1.02), (.47, .73, .98), (.74, .90, 1.)))      # root, low, body, pale: a loose shard or crystal along its length
OB_STOPS = (0., .34, .60, .80, 1.)
OB_RAMP = np.array(((.42, .30, 1.20), (.34, .33, 1.15), (.42, .56, 1.05), (.62, .80, 1.), (.84, .94, 1.)))    # the obelisk by height: deep blue up to a third, ice at the break, pale tip
WHITE = np.array((1., 1., 1.)); OPEN = .80; ZAX = np.array((0, 0, 1.))

def ramp_t(t):
    t = np.clip(np.asarray(t, float), 0, 1); return np.stack([np.interp(t, STOPS, RAMP[:, i]) for i in range(3)], -1)
def ramp(z):
    t = np.clip((np.asarray(z, float) - ZB) / (ZT - ZB), 0, 1); return np.stack([np.interp(t, OB_STOPS, OB_RAMP[:, i]) for i in range(3)], -1)
def half(z): return lerp(W0, W1, (z - ZB) / (ZS - ZB))
def hdir(az): return np.array((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.))
def tilted(az, tilt): return ZAX * math.cos(math.radians(tilt)) + hdir(az) * math.sin(math.radians(tilt))    # a plane's normal: it slopes down toward az

def obelisk():
    """The whole obelisk as one convex solid: four sides, the long edges cut off as thin strips, the pyramid on top."""
    s = solid_box((-9, -9, ZB), (9, 9, 40), 'foot'); ta = math.atan2(W0 - W1, ZS - ZB); tc = math.atan2((W0 - W1) * math.sqrt(2), ZS - ZB)
    for k in range(4):
        d = hdir(90 * k); e = hdir(90 * k + 45)
        s = solid_clip(s, d * W0 + ZAX * ZB, d * math.cos(ta) + ZAX * math.sin(ta), 'side%d' % k)
        s = solid_clip(s, ZAX * ZT, d * (ZT - ZS) + ZAX * W1, 'cap%d' % k)
        s = solid_clip(s, e * (W0 * math.sqrt(2) - CH) + ZAX * ZB, e * math.cos(tc) + ZAX * math.sin(tc), 'strip%d' % k)
    return s

def glaze(solid, rnd):
    """The faces of a piece of the obelisk (still where it stood) with their paint, for faces_mesh()."""
    items = []; levels = [(ZAX * z, ZAX) for z in LEVELS]
    for poly, tag in solid:
        if tag.startswith('side'):                           # a long side: ice in the middle, white toward the long edges
            k = int(tag[4:]); d = hdir(90 * k); sd = hdir(90 * k + 90); e0, e1 = W0 - CH * math.sqrt(2), W1 - CH * math.sqrt(2)
            inset = [(sd * f * e0 + ZAX * ZB, unit(ZAX * f * (e1 - e0) - sd * (ZS - ZB))) for f in (-.5, 0., .5)]
            for piece in poly_cut(poly, levels + inset):
                tn = []
                for q in piece:
                    e = min(1., abs(float(q @ sd)) / max(half(q[2]) - CH * math.sqrt(2), 1e-6)); base = ramp(q[2])
                    tn.append(base * (.86 + .28 * e) if e <= .5 + 1e-6 else base + (WHITE - base) * (.6 * (e - .5) / .5))
                items.append((piece, np.array(tn) / OPEN))
        elif tag.startswith('strip'):                        # a cut-off long edge: the worn white line
            for piece in poly_cut(poly, levels):
                tn = [ramp(q[2]) + (WHITE - ramp(q[2])) * (.5 + .5 * smooth(0., .45, (q[2] - ZB) / (ZT - ZB))) for q in piece]
                items.append((piece, np.array(tn) / OPEN))
        elif tag.startswith('cap'):                          # the pyramid: near white
            c = np.mean(poly, 0); items += fan(poly, WHITE / OPEN, (ramp(c[2]) + (WHITE - ramp(c[2])) * .45) / OPEN)
        elif tag == 'foot': items.append((poly, ramp(ZB) / OPEN))
        else:                                                # a break: one looks into the glass: a deep heart, bright edges
            c = np.mean(poly, 0); v = rnd.uniform(.92, 1.05); deep = OB_RAMP[1] + (ramp(c[2]) - OB_RAMP[1]) * .35
            items += fan(poly, np.array([ramp(q[2]) + (WHITE - ramp(q[2])) * .6 for q in poly]) * v / OPEN, deep * v / OPEN)
    return items

def frost(solid, tfun, rnd):
    """The faces of a loose shard or a crystal with their paint: tfun(point) -> 0 at its root .. 1 at its tip."""
    items = []
    for poly, tag in solid:
        c = np.mean(poly, 0); v = rnd.uniform(.95, 1.04); hb = ramp_t(tfun(c))
        items += fan(poly, np.array([ramp_t(tfun(q)) + (WHITE - ramp_t(tfun(q))) * .7 for q in poly]) * v / OPEN, hb * v / OPEN)
    return items

def blade(L, w, t, seed=0):
    """A fallen shard standing on Z=0 along +Z: a long plate, its long edges ground to knife edges, a slanting point,
    a rough root."""
    rnd = random.Random(seed); s = solid_box((-w, -t, -.2 * L), (w, t, L * 1.2), 'skin')
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = math.radians(rnd.uniform(58, 74)); s = solid_clip(s, (sx * w, 0, 0), (sx * math.cos(b), sy * math.sin(b), 0), 'skin')
    xt = rnd.uniform(-.4, .4) * w
    s = solid_clip(s, (xt, 0, L), tilted(180, rnd.uniform(52, 70)), 'break'); s = solid_clip(s, (xt, 0, L), tilted(0, rnd.uniform(60, 76)), 'break')
    return solid_clip(s, (0, 0, 0), (rnd.uniform(-.4, .4), rnd.uniform(-.25, .25), -1), 'break')

def prism(L, r, sides=6, seed=0, flat=.8):
    """A crystal standing on Z=0: a prism of uneven sides with a chisel head."""
    rnd = random.Random(seed); s = solid_box((-9, -9, -.5 * L), (9, 9, 3 * L), 'skin'); a0 = rnd.uniform(0, 360)
    for k in range(sides):
        a = a0 + 360 * (k + rnd.uniform(-.12, .12)) / sides; d = hdir(a); q = r * rnd.uniform(.88, 1.1) * (flat if abs(d[1]) > .7 else 1.)
        s = solid_clip(s, d * q, d * math.cos(math.radians(2.5)) + ZAX * math.sin(math.radians(2.5)), 'skin')
    az = rnd.uniform(0, 360); p = (rnd.uniform(-.2, .2) * r, rnd.uniform(-.2, .2) * r, L)
    s = solid_clip(s, p, tilted(az, rnd.uniform(48, 62)), 'head'); return solid_clip(s, p, tilted(az + 180 + rnd.uniform(-30, 30), rnd.uniform(28, 44)), 'head')

def bit(size, seed=0):
    """A splinter: a small angular flake about `size` long."""
    rnd = random.Random(seed); s = solid_box((-size, -size * .55, -size * .3), (size, size * .55, size * .3), 'break')
    for _ in range(4):
        n = unit(np.array((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, .6)))); c = solid_clip(s, n * size * rnd.uniform(.12, .4), n)
        if c and solid_volume(c) > .1 * size ** 3: s = c
    return s

def on_ground(s, M):
    """The solid moved by M and cut off at the ground."""
    return solid_clip(solid_move(s, M), (0, 0, 0), (0, 0, -1), 'foot')

def glasswaste():
    begin('lm-glasswaste'); r = random.Random(11)
    palette('glass', '#aecbff'); palette('stone', '#d5cec0'); palette('glow', '#ffc070', emit='#ffa040', strength=6.)   # glass deeper than the province's crystals; the Sunwell's amber light
    low = hdir(LOW_AZ)

    # ---- the plinth: three steps, the die with a sun on each face, a cornice with a gold line, the obelisk's seat
    hw = [2.9, 2.48, 2.06]; SH = .28
    for i, w in enumerate(hw):
        sweep_blocks([(w, i * SH), (w, (i + 1) * SH), ((hw[i + 1] if i < 2 else 1.56) - .06, (i + 1) * SH)], square_frames(6 - i, seed=30 + i), 'stone', seed=40 + i, ptint=[.84, 1., .93], name='step')
    z = 3 * SH
    sweep_blocks([(1.58, z), (1.58, z + .15), (1.5, z + .2)], square_frames(4, seed=33), 'stone', seed=43, ptint=[.86, 1., 1.], name='base')
    sweep_blocks([(1.5, z + .2), (1.5, z + 1.2)], square_frames(3, jitter=0., seed=34), 'stone', seed=44, bulge=0., ptint=[.92, 1.], name='die')
    sweep_blocks([(1.5, z + 1.2), (1.7, z + 1.32), (1.7, z + 1.5), (1.2, z + 1.5)], square_frames(4, seed=35), 'stone', seed=45, ptint=[.8, 1., 1.06, .95], name='cornice')
    sweep_blocks([(1.7, z + 1.375), (1.735, z + 1.385), (1.735, z + 1.435), (1.7, z + 1.445)], square_frames(1, seed=36), 'trim', seed=46, bulge=0., tintvar=0., name='goldline')
    sweep_blocks([(1.12, z + 1.5), (1.12, z + 1.68), (1.02, ZP), (.8, ZP)], square_frames(2, seed=37), 'stone', seed=47, ptint=[.86, 1., 1., .9], name='seat')
    for k in range(4):
        d = hdir(90 * k); sun_ring(.23, T(d[0] * 1.497, d[1] * 1.497, z + .7) @ R(90 * k + 90) @ R(90, 'X'), seg=18, thick=.035)

    # ---- the stump: five prongs of the one obelisk, each broken off at its own height and slant
    OB = obelisk(); assert solid_volume(OB) > 0
    c0 = np.array((.06, -.04, 0.)); bounds = [20, 100, 165, 235, 305]
    PRONG = [(-.1, 50, -40), (.3, 36, 30), (-.25, 58, 10), (.35, 40, -25), (.3, 54, 50)]     # extra height, slant of its top, where that slopes to (from LOW_AZ)
    items = []; tops = []; stump = []
    for k in range(5):
        a0 = math.radians(bounds[k]); a1 = math.radians(bounds[(k + 1) % 5] + (360 if k == 4 else 0)); am = (a0 + a1) / 2
        s = solid_clip(OB, c0, (math.sin(a0), -math.cos(a0), 0), 'inner'); s = solid_clip(s, c0, (-math.sin(a1), math.cos(a1), 0), 'inner')
        mid = c0 + .42 * np.array((math.cos(am), math.sin(am), 0.)); dz, slant, turn = PRONG[k]
        tops.append((mid + ZAX * (ZK - 1.15 * float(mid @ low) + dz), tilted(LOW_AZ + turn, slant)))
        s = solid_clip(s, *tops[-1], 'break'); items += glaze(s, r); stump.append(s)
    faces_mesh(items, 'glass', 'stump')

    # ---- what makes it a made thing: gold bands round the shaft, a slot of light down the middle of each face
    zlow = min(float(q[2]) for s in stump for poly, tag in s if tag == 'break' for q in poly)
    print('NOTE   lowest edge of the break: %.2f' % zlow, flush=True)
    for zb, hb in ((ZP + .5, .16), (ZP + 1.75, .12), (ZP + 2.55, .12), (min(zlow - .5, ZP + 4.2), .16)):
        a, b = half(zb), half(zb + hb)
        sweep_blocks([(a - .08, zb), (a + .03, zb), (a + .05, zb + .02), (b + .05, zb + hb - .02), (b + .03, zb + hb), (b - .08, zb + hb)],
                     square_frames(1, jitter=0., seed=50), 'trim', seed=51, gap=.01, bulge=0., tintvar=0., name='band')
    for k in range(4):
        d = hdir(90 * k); sd = hdir(90 * k + 90); best = []
        for t0 in (-.12, 0., .12):                             # where the break crosses this face
            zs = []
            for st in stump:
                for poly, tag in st:
                    if tag != 'side%d' % k: continue
                    for i in range(len(poly)):
                        qa, qb = poly[i], poly[(i + 1) % len(poly)]; ta, tb = float(qa @ sd) - t0, float(qb @ sd) - t0
                        if ta * tb < 0: zs.append(float(qa[2] + (qb[2] - qa[2]) * ta / (ta - tb)))
            if zs: best.append(max(zs))
        z0 = ZP + .02; z1 = min(best) - .05; zm = z0 + .62 * (z1 - z0)
        ring = lambda zz, w: [tuple(d * (half(zz) + o) + sd * (sg * w) + ZAX * zz) for o, sg in ((-.04, -1), (.018, -1), (.018, 1), (-.04, 1))]
        hexa(ring(z0, .045) + ring(zm, .06), 'glow', name='slot', occlude=False); hexa(ring(zm, .06) + ring(z1, .11), 'glow', name='slot', occlude=False)

    # ---- what was above: its underside fits the break; the tip in one piece, the rest in three tiers of four shards,
    # each drifted up and outward and turned a little, so that the outline of the obelisk still shows
    upper = solid_clip(OB, ZAX * (ZK + .45), -tilted(LOW_AZ, 45), 'break')
    for pt, nrm in tops: upper = solid_clip(upper, pt + ZAX * .22, -nrm, 'break')
    body, tip = solid_split(upper, ZAX * (ZS - .15), tilted(250, 20)); tiers = [body]
    for zc, az, tl in ((ZK + 1.35, 70, 30), (ZK + 2.05, 290, 24)): tiers = [x for s in tiers for x in solid_split(s, ZAX * zc, tilted(az, tl)) if x]
    parts = [x for i, s in enumerate(tiers) for x in shatter(s, 4, seed=7 + i, share=.2, steep=(0, 30), spread=.12)]
    z_lo = ZK + .5; vols = sorted(solid_volume(s) for s in parts)
    for i, s in enumerate(parts):
        V, c = solid_volume(s, True); hh = min(max((c[2] - z_lo) / (ZT - z_lo), 0.), 1.); l = math.hypot(c[0], c[1])
        d = np.array((c[0] / l, c[1] / l, 0.)) if l > .06 else hdir(r.uniform(0, 360)); far = V <= vols[1]
        out = d * (.16 + .34 * math.sin(math.pi * min(1., hh * 1.6)) + r.uniform(0, .12)) * (2.2 if far else 1.) + ZAX * (.34 + 1.2 * hh + r.uniform(-.05, .1))
        ax = unit(np.array((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .5)))); ang = math.radians((r.uniform(3, 9) + 6 * hh) * (2.5 if far else 1.)) * r.choice((-1, 1))
        faces_mesh(glaze(s, r), 'glass', 'shard', M=T(*(c + out)) @ Matrix.Rotation(ang, 4, Vector(ax)) @ T(*(-c)))
    V, c = solid_volume(tip, True); Mt = T(*(c + np.array((.14, -.08, 1.08)))) @ Matrix.Rotation(math.radians(17), 4, Vector(hdir(200))) @ T(*(-c))
    tip, cap = solid_split(tip, ZAX * (ZT - .55), ZAX, 'capcut')          # the gold cap of the pyramid
    faces_mesh(glaze(tip, r), 'glass', 'tip', M=Mt); faces_mesh([(poly, WHITE) for poly, tag in cap], 'trim', 'tipcap', M=Mt)

    # ---- the core of light: up through the break into the shards
    tube([(0, 0, ZK - 1.0), (0, 0, ZK + .9), (.03, .02, ZK + 2.2), (.07, -.02, ZK + 3.3)], [.24, .22, .13, .03], 'glow', 6, shade='flat', name='core', occlude=False)

    # ---- splinters hanging round the break
    for i in range(10):
        a = r.uniform(0, 360); q = r.uniform(.75, 1.5); zc = ZK + r.uniform(-.5, 1.7) - .5 * float(hdir(a) @ low)
        M = T(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), zc) @ Matrix.Rotation(r.uniform(0, TAU), 4, Vector(unit(np.array((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))))))
        sz = r.uniform(.13, .26); faces_mesh(frost(bit(sz, 60 + i), lambda p: .62 + .38 * (p[0] / sz * .5 + .5), r), 'glass', 'splinter', M=M)

    # ---- fallen shards: stuck in the ground, lying on the steps
    FALLEN = [  # length, half width, half thickness, x, y, turn, lean (degrees from upright, toward its turn + 90), seed
        (2.6, .42, .12, 3.05, -2.1, 35, 24, 1), (1.7, .30, .10, -3.4, 1.3, 200, -34, 2), (1.25, .24, .08, -2.3, -3.3, 110, 40, 3),
        (2.0, .34, .11, 1.2, 3.5, 300, 62, 4), (1.1, .2, .07, 3.6, 1.5, 250, -20, 5), (.9, .2, .07, -1.9, -2.25, 20, 74, 6)]
    for L, w, t, x, y, turn, lean, seed in FALLEN:
        s = on_ground(blade(L, w, t, seed), T(x, y, -.12 * L) @ R(turn) @ R(lean, 'X'))
        Mi = np.array((T(x, y, -.12 * L) @ R(turn) @ R(lean, 'X')).inverted())
        faces_mesh(frost(s, lambda p: .32 + .68 * float((Mi[:3, :3] @ p + Mi[:3, 3])[2]) / L, r), 'glass', 'fallen')

    # ---- small crystals growing at the plinth's foot
    CLUSTERS = [(-3.3, -2.5, 3), (3.45, 2.6, 4), (-2.0, 3.6, 3), (3.6, -.4, 2)]
    for ci, (x, y, n) in enumerate(CLUSTERS):
        for j in range(n):
            L = r.uniform(.55, 1.5) * (1. if j else 1.25); q = L * r.uniform(.13, .19); az = r.uniform(0, 360); ln = r.uniform(4, 30) if j else r.uniform(0, 10)
            M = T(x + r.uniform(-.25, .25), y + r.uniform(-.25, .25), -.1) @ R(az) @ R(ln, 'Y')
            s = on_ground(prism(L, q, 6, 100 + ci * 10 + j), M); Mi = np.array(M.inverted())
            faces_mesh(frost(s, lambda p: float((Mi[:3, :3] @ p + Mi[:3, 3])[2]) / L, r), 'glass', 'crystal')
    report()
    return finish()

run({'lm-glasswaste': glasswaste})
