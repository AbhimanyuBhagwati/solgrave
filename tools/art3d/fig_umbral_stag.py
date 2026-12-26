"""Umbral Stag (eidolon): a tall stag made of shadow, one foreleg lifted, a wide crown of antlers strung with stars.
   /opt/homebrew/bin/blender -b -P tools/art3d/fig_umbral_stag.py            (add  -- quick  for a clay look only)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figx_eidolons import *
QUICK = 'quick' in sys.argv

begin(eidolon=True)
base_objs = base('eidolon'); g = G; Y0 = .30; K = 1.08     # the stag is modelled a little small and scaled up by K at the end
def Z(x, y, z): return (x, y + Y0, z + g)                  # heights are given above the top of the base
rnd = random.Random(11)
SH = (.82, .90, 1.12)                                       # the cool cast of the shadow body (on `dark`)
SMOKE = (.56, .64, .92); SMOKE2 = (.42, .50, .78)           # mane, tail and wisps: slate-blue smoke (on `stone`)

# ---------------------------------------------------------------- body: torso, neck, shoulders, thighs, upper legs (fused)
F = (0, -1, 0)
def limb(ctrl, seg=10, **kw): return Sweep(ctrl, up=F, sub=3, seg=seg, **kw)
torso = Sweep([(Z(0, 1.30, 2.52), (.30, .27, .31)), (Z(0, .95, 2.50), (.53, .41, .49)), (Z(0, .35, 2.46), (.49, .37, .41)),
               (Z(0, -.25, 2.36), (.58, .45, .60)), (Z(0, -.80, 2.30), (.56, .52, .68)), (Z(0, -1.15, 2.42), (.41, .42, .52))], sub=4, seg=16)
HEAD = V(Z(.10, -1.66, 3.74))                               # centre of the skull
neck = Sweep([(Z(0, -.90, 2.58), (.40, .46, .52)), (Z(.01, -1.30, 2.98), (.31, .35, .39)), (Z(.04, -1.50, 3.42), (.24, .26, .27)),
              (tuple(HEAD + V((-.03, .18, -.12))), (.215, .22, .22))], up=(0, .8, .6), sub=4, seg=14)
parts = [torso.mesh(), neck.mesh()]
fore = {'R': dict(el=(-.36, -.66, 1.72), kn=(-.35, -.74, .98), ft=(-.35, -.72, .34), hoof=(-.35, -.80), lift=None),
        'L': dict(el=(.36, -.70, 1.74), kn=(.36, -1.26, 1.46), ft=(.36, -1.14, .86), hoof=None, lift=(.36, -1.02, .60))}
hind = {'L': dict(st=(.42, .50, 1.74), hk=(.36, 1.14, 1.08), ft=(.36, 1.04, .34), hoof=(.36, .94)),
        'R': dict(st=(-.42, .58, 1.72), hk=(-.36, 1.36, 1.06), ft=(-.36, 1.34, .34), hoof=(-.36, 1.24))}
for s, sx in (('L', 1), ('R', -1)):
    f = fore[s]; el, kn = f['el'], f['kn']; sh = (sx * .43, -1.00, 2.08)
    parts.append(limb([(Z(sx * .24, -.58, 2.72), (.11, .21, .21)), (Z(sx * .39, -.84, 2.36), (.18, .31, .31)), (Z(*sh), (.18, .23, .23))]).mesh())
    parts.append(limb([(Z(*sh), (.17, .22, .22)), (Z(*mix(sh, el, .5)), (.17, .20, .24)), (Z(*el), (.14, .16, .18))]).mesh())
    parts.append(limb([(Z(*el), (.135, .16, .17)), (Z(*mix(el, kn, .3)), (.125, .145, .15)), (Z(*mix(el, kn, .7)), (.098, .10, .10)), (Z(*kn), (.098, .105, .098))]).mesh())
    h = hind[s]; st, hk = h['st'], h['hk']; hip = (sx * .30, .98, 2.42)
    parts.append(limb([(Z(*hip), (.25, .37, .41)), (Z(*mix(hip, st, .5)), (.27, .35, .37)), (Z(*st), (.17, .20, .21))]).mesh())
    parts.append(limb([(Z(*st), (.15, .18, .19)), (Z(*mix(st, hk, .4)), (.125, .14, .16)), (Z(*hk), (.092, .098, .125))]).mesh())
body = fuse(parts, voxel=.055, smooth=2, dec=.4, mat='dark', tone=SH)
print('BODY', tri_count([body]))
sf = Surf([body])

# ---------------------------------------------------------------- lower legs and cloven hooves
def lower(a, b, c, hind_=False):
    """knee / hock a -> fetlock b -> end of the pastern c (thin: left out of the fused body)"""
    a, b, c = V(a), V(b), V(c); up_ = (a - b).normalized()
    ctrl = [(a + up_ * .10, (.078, .082, .088)), (a, (.104, .11, .13 if hind_ else .104)), (a.lerp(b, .17), (.084, .088, .098 if hind_ else .088)),
            (a.lerp(b, .80), (.078, .08, .088)), (b, (.098, .10, .116)), (b.lerp(c, .6), (.082, .086, .086)), (c, (.084, .088, .088))]
    return Sweep(ctrl, up=F, sub=3, seg=8, round0=.3, round1=.3).mesh('dark', 'cannon', tone=SH)
HK = 1.32
for s in 'LR':
    f = fore[s]
    if f['hoof']:
        hx, hy = f['hoof']; lower(Z(*f['kn']), Z(*f['ft']), Z(hx, hy + .07, .21))
        cloven_hoof(T(hx, hy + Y0, g) @ R(6 if s == 'L' else -6, 'Z'), HK, 'bone', tone=.80)
    else:                                                   # the lifted foreleg: the hoof hangs, toes down, from the bent fetlock
        tip = V(Z(*f['lift'])); ft = V(Z(*f['ft'])); d = (tip - ft).normalized()
        lower(Z(*f['kn']), ft, tip)
        Mh_ = look(V(), d, up=(0, -1, .2)); cloven_hoof(T(*(tip - Mh_ @ V((0, .045 * HK, .15 * HK)))) @ Mh_, HK, 'bone', tone=.80)
    h = hind[s]; hx, hy = h['hoof']
    lower(Z(*h['hk']), Z(*h['ft']), Z(hx, hy + .07, .21), True)
    cloven_hoof(T(hx, hy + Y0, g) @ R(8 if s == 'L' else -10, 'Z'), HK, 'bone', tone=.80)

# ---------------------------------------------------------------- the head (built at the origin, then put on the neck)
def stag_head():
    hd = [blob((0, 0, 0), (.25, .28, .22))]
    for sx in (-1, 1): hd.append(blob((sx * .125, -.12, -.115), (.11, .20, .14)))              # cheeks and jaw
    hd.append(Sweep([((0, -.18, -.02), (.205, .175, .16)), ((0, -.42, -.09), (.155, .125, .125)), ((0, -.60, -.15), (.125, .10, .098)),
                     ((0, -.69, -.17), (.108, .086, .082))], sub=4, seg=12).mesh())
    head = fuse(hd, voxel=.035, smooth=2, dec=.55, name='head', mat='dark', tone=SH)
    out = [head]; sh_ = Surf([head])
    out.append(blob((0, -.745, -.15), (.09, .06, .066), 'stone', name='nose', tone=.7))
    for sx in (-1, 1):
        h = sh_.toward((sx * .6, -.22, .08), (0, -.16, .03))
        if h: out.append(ball(h[0] + h[1] * .004, .046, 'glow', 8, 5, name='eye'))
        out.append(shard(aim(V((sx * .26, -.08, .145)), V((-sx * .5, -.8, -.25))) @ S(1, .6, 1), .34, .07, 'dark', 4, tip=.55, seed=3 + sx, name='brow', tone=SH))
        Me = T(sx * .20, .13, .12) @ R(sx * 62, 'Y') @ R(-22, 'X') @ R(sx * 30, 'Z')                 # ears, held out and back
        out.append(leaf(Me, .50, .22, 'dark', curl=-.10, name='ear', thick=.03, tone=SH))
        out.append(leaf(Me @ T(0, -.022, .05), .36, .12, 'stone', curl=-.10, name='ear_in', thick=.012, tone=SMOKE))
    return out
HS = 1.36
Mh = T(*HEAD) @ R(24, 'Z') @ R(10, 'X') @ S(HS)            # head high, turned toward its left
head = stag_head(); place(head, Mh)

# ---------------------------------------------------------------- antlers: a wide branching crown in the summoner's colour
AX, AY, AZ = 1.22, 1.0, .75
TIPS = {}
def antler(sx):
    N = []
    def add(p, r, parent): N.append((V((p[0] * sx * AX, p[1] * AY, p[2] * AZ)), r, parent)); return len(N) - 1
    def tine(parent, pts, r0, r1, key=None):
        for i, p in enumerate(pts): parent = add(p, r0 + (r1 - r0) * (i + 1) / len(pts), parent)
        if key: TIPS[(key, sx)] = N[parent][0]
    b = add((.07, .08, .13), .10, None)
    beam = [((.14, .13, .28), .105), ((.34, .25, .48), .098), ((.60, .38, .72), .092), ((.84, .42, 1.00), .084), ((.96, .34, 1.30), .074), ((.98, .19, 1.56), .064)]
    idx = [b]
    for p, r in beam: idx.append(add(p, r, idx[-1]))
    tine(idx[1], [(.18, -.08, .40), (.22, -.32, .54), (.28, -.50, .78)], .072, .030, 'brow')
    tine(idx[2], [(.44, .06, .64), (.56, -.16, .82), (.64, -.30, 1.08)], .068, .030, 'bez')
    tine(idx[3], [(.82, .22, .86), (1.00, .06, 1.02), (1.12, -.04, 1.28)], .066, .028, 'trez')
    tine(idx[4], [(.96, .60, 1.08), (1.10, .78, 1.24), (1.18, .88, 1.48)], .064, .028, 'back')
    tine(idx[6], [(1.10, .25, 1.70), (1.24, .29, 1.90)], .056, .028, 'c1')
    tine(idx[6], [(.94, .05, 1.76), (.90, -.11, 1.98)], .056, .028, 'c2')
    tine(idx[6], [(1.00, .37, 1.78), (1.02, .53, 2.00)], .054, .028, 'c3')
    return N
ant = [skin_graph(antler(sx), 'house', smooth=1, name='antler', grad=.28) for sx in (1, -1)]
place(ant, Mh @ S(1 / HS))
MA = Mh @ S(1 / HS)
for sx in (-1, 1): torus(MA @ T(sx * .105 * AX, .105, .205 * AZ) @ R(sx * 30, 'Y') @ R(-22, 'X'), .112, .040, 'bone', 10, 5, 'burr', tone=.85)

# stars caught in the antlers: one on most of the tine tips, and a chain of three strung between the two trez tines
def tip(key, sx): return MA @ TIPS[(key, sx)]
fwd = MA.to_3x3() @ V((0, -1, 0))
def hang(p, r, pts=4, mat='house', spin=0.0):
    star4(look(p, fwd) @ R(90, 'X') @ R(spin, 'Z'), r, mat, points=pts, name='star_c', inner=.28)
a_, b_ = tip('trez', 1), tip('trez', -1)
chain_ = [a_.lerp(b_, t) + V((0, 0, -.20 * 4 * t * (1 - t))) for t in np.linspace(0, 1, 9)]
tube(chain_, .008, 'house', 4, name='thread')
hang(chain_[4] + V((0, 0, -.03)), .24, 8); ball(chain_[4] + fwd * .055 + V((0, 0, -.03)), .05, 'glow', 8, 5, name='star_core')
hang(chain_[2], .10, 4, spin=45); hang(chain_[6], .10, 4, spin=45)
for i, (key, sx, r) in enumerate((('c1', 1, .10), ('c2', 1, .08), ('c3', 1, .08), ('back', 1, .09), ('brow', 1, .07), ('c1', -1, .10), ('c2', -1, .08),
                                  ('c3', -1, .08), ('back', -1, .09), ('brow', -1, .07), ('bez', 1, .07), ('bez', -1, .07))):
    hang(tip(key, sx) + V((0, 0, .03)), r, 4, spin=45 * (i % 2))

# ---------------------------------------------------------------- mane: a ruff of shadow tufts round the neck and chest, a crest behind the head
items = [[], []]
for row in range(9):
    t = .04 + row * .10
    c, (tg, up_, sd) = neck.centre(t)
    n_t = 10 if row < 5 else 8
    for j in range(n_t):
        dg = 360 * (j + .5 * (row % 2)) / n_t + rnd.uniform(-9, 9)
        p, n = neck.at(t + rnd.uniform(-.02, .02), dg)
        crest = abs((dg + 180) % 360 - 180) < 50                       # the back of the neck
        if crest:
            d = (n * 1.0 - tg * .7).normalized(); L = rnd.uniform(.26, .36) * (1.15 - .4 * t)
        else:
            d = (n * .50 - tg * 1.0 + V((0, 0, -.25))).normalized(); L = rnd.uniform(.36, .52) * (1.25 - .7 * t)
        items[(row + j) % 2].append((p - d * .05, d, L, L * .42, .16, n))
for j in range(9):                                                      # the chest ruff
    a = math.radians(-70 + j * 17.5); p0 = V(Z(.44 * math.sin(a), -1.20 - .30 * math.cos(a), 2.36 - .10 * abs(math.sin(a))))
    h = sf.toward(p0 + V((math.sin(a), -math.cos(a), 0)) * .8, V(Z(0, -.9, 2.3)))
    if h:
        d = (h[1] * .35 + V((0, 0, -1))).normalized(); L = rnd.uniform(.42, .58)
        items[j % 2].append((h[0] - d * .06, d, L, L * .40, .14, h[1]))
for j in range(7):                                                      # the tail: a short flag of tufts
    a = math.radians(-60 + j * 20)
    d = V((math.sin(a) * .5, .75, -.55 + .25 * math.cos(a))).normalized(); L = rnd.uniform(.34, .48)
    items[j % 2].append((V(Z(.10 * math.sin(a), 1.50, 2.52 + .06 * math.cos(a))) - d * .08, d, L, L * .42, .2, V((0, .3, 1))))
tufts(items[0], 'stone', 'mane_a', tone=SMOKE); tufts(items[1], 'stone', 'mane_b', tone=SMOKE2)

# ---------------------------------------------------------------- wisps of shadow rising off the back, rump and legs
def rise(root, n, L, back=.5, r=.05, amp=.10, sway=.07):
    root = V(root); n = V(n).normalized(); bk = V((0, 1, 0)); sd = V((1, 0, 0)); ph, ph2 = rnd.uniform(0, 1), rnd.uniform(0, 1)
    pts = [root - n * .06]
    for i in range(1, 9):
        t = i / 8
        pts.append(root + n * (.10 * L * min(1.0, t * 3)) + V((0, 0, L * t * .95)) + bk * (back * L * t ** 1.6 + amp * L * t * math.sin(TAU * (t * 1.2 + ph)))
                   + sd * (sway * L * t * math.sin(TAU * (t * .9 + ph2))))
    return wisp(pts, r, 'stone', flat=.5, up=(math.cos(ph * 3), math.sin(ph * 3), .2), sub=3, name='wisp', tone=SMOKE2 if rnd.random() < .5 else SMOKE)
for i, t in enumerate((.04, .22, .40, .58, .76, .93)):                   # along the back, from the rump to the withers: a few large plumes
    p, n = torso.at(t, rnd.uniform(-30, 30))
    L = (1.10, .70, .95, .62, .90, .66)[i] * rnd.uniform(.94, 1.08)
    rise(p, n, L, back=rnd.uniform(.35, .7), r=.055 + .045 * L, amp=rnd.uniform(.08, .13))
for j in range(3):                                                      # the tail streams away as smoke
    rise(V(Z(-.08 + j * .08, 1.52, 2.50)), (0, 1, .2), rnd.uniform(.75, .95), back=rnd.uniform(.9, 1.2), r=.07, amp=.12)
for sx in (-1, 1):
    for (x, y, z), L in (((.50, .86, 2.52), .55), ((.42, -.66, 2.62), .50)):                                                  # haunch and shoulder
        h = sf.toward(V(Z(sx * .9, y, z + 1.0)), V(Z(sx * .2, y, z - .4)))
        if h: rise(h[0], h[1], L * rnd.uniform(.85, 1.15), back=rnd.uniform(.4, .7), r=.045)
fl = []
for s in 'LR':                                                          # smoke curling off the hocks; feathering at the fetlocks
    rise(V(Z(*hind[s]['hk'])) + V((0, .09, .02)), (0, 1, .3), rnd.uniform(.40, .52), back=.5, r=.034)
    for pt in (hind[s]['ft'], fore[s]['ft']):
        c = V(Z(*pt))
        for j in range(4):
            a = math.radians(-75 + j * 50); o = V((math.sin(a), math.cos(a), 0))
            fl.append((c + o * .06 + V((0, 0, .02)), (o * .55 + V((0, 0, -.8))).normalized(), rnd.uniform(.20, .28), .10, .25, o))
tufts(fl, 'stone', 'feather', tone=SMOKE2)

# ---------------------------------------------------------------- star flecks on the flanks, haunches, shoulders and neck
def keep_star(p, n):
    return abs(n.x) > .35 and n.z > -.45 and p.z > 1.75 + g
flecks = surface_points([body], .30, seed=5, keep=keep_star)
rnd.shuffle(flecks)
for i, (p, n, _) in enumerate(flecks[:46]):
    r = rnd.choice((.05, .06, .07, .085, .11)); glow = i in (3, 11, 19, 27)
    star4(aim(p + n * .012, n) @ R(rnd.uniform(0, 90), 'Z'), .075 if glow else r, 'glow' if glow else 'house', inner=.26, name='fleck')

for sx in (-1, 1):                                                      # a few on the upper neck and the cheeks
    for t, dg in ((.80, 78), (.88, 112), (.93, 60), (.72, 100)):
        p, n = neck.at(t, sx * dg + rnd.uniform(-8, 8))
        star4(aim(p + n * .03, n) @ R(rnd.uniform(0, 90), 'Z'), rnd.choice((.05, .06, .075)), 'house', inner=.26, name='fleck')

creature = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in base_objs]
place(creature, T(0, 0, g) @ S(K) @ T(0, 0, -g))

if QUICK:
    qlook('', ((-90, 4), (0, 8), (-38, 14)), size=(560, 640), clay=True)
    qlook('b', ((148, 14), (12, 45), (90, 60)), size=(560, 640), clay=False)
print('TRIS', tri_count())
if not QUICK: finish('umbral-stag', 'eidolon')
