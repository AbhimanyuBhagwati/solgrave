"""Eclipse Moth (eidolon): a giant moth hovering on a twisting column of smoke, its four wings spread toward the
viewer, each marked with an eclipse: a dark disc in a bright ring.
   /opt/homebrew/bin/blender -b -P tools/art3d/fig_eclipse_moth.py            (add  -- quick  for a clay look only)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figx_eidolons import *
QUICK = 'quick' in sys.argv

begin(eidolon=True)
base_objs = base('eidolon'); g = G
rnd = random.Random(31)

# The moth is built in its own frame (Z toward its head, -Y its underside, wings in the XZ plane), then leant back
# a little so that its underside and its upper wings look up at the game camera. The lower wings fold the other
# way (FOLD), so that from behind and above (the summoner's own view) their backs are seen as well.
LEAN = 14; FOLD = 22; SC = .87
MM = T(0, .35, 3.50 + g) @ R(-LEAN, 'X') @ S(SC)
FUR = (1.12, 1.06, 1.12); FUR2 = (.84, .80, .88)             # thorax fur (on `stone`)
PALE = (1.0, .97, .90)

# ---------------------------------------------------------------- wings
DIH = 9.0                                                   # the tips come forward: a shallow V seen from above
TS = [.05, .11, .17, .25, .32, .36, .40, .47, .54, .62, .70, .76, .80, .845, .875, .92, .96, 1.0]
WM = ('bone', 'house', 'cloth', 'stone')                    # ground, the bright line inside the margin, furred root and inner band, dark margin
def w_mat(t, th): return 2 if (t < .17 or .32 < t < .40) else 1 if .80 < t < .845 else 3 if t > .875 else 0
def outline(tab, th0, th1, nv, scal):
    A = spline([list(r) for r in tab], 8); xs, ys = A[:, 0], A[:, 1]
    def R_(th):
        x = (th - th0) / (th1 - th0) * nv; fr = x - math.floor(x + 1e-9)
        return float(np.interp(th, xs, ys)) * (1 - scal * (1 - abs(math.sin(math.pi * fr)) ** .8))
    return R_
def make_wing(W, sx):
    th0, th1 = W['th']; nv = W['nv']; R_ = outline(W['tab'], th0, th1, nv, W['scal']); a0 = W['root'][0]
    ths = [th0 + (th1 - th0) * k / (nv * 4) for k in range(nv * 4 + 1)]
    sc, sr = W['spot']
    def depth(a, b, th, t):
        x = (th - th0) / (th1 - th0); fr = x * nv - math.floor(x * nv + 1e-9)
        flat = smoothstep(sr, sr + .22, math.hypot(a - sc[0], b - sc[1]))               # the membrane lies smooth under the eclipse mark
        return W['y0'] - math.tan(math.radians(DIH)) * (a - a0) + math.sin(math.pi * fr) * .05 * t * flat - .10 * (x - .5) * t   # sag between veins; a twist
    def col(th, t):
        k = round((th - th0) / (th1 - th0) * nv * 4); vein = k % 4 == 0
        c = V((.60, .57, .58)) if t < .17 else V((.84, .79, .74)).lerp(V((1, 1, 1)), smoothstep(.17, .45, t)).lerp(V((.90, .89, .90)), smoothstep(.6, .82, t))
        if .32 < t < .40: c = V((.66, .62, .62))             # the inner band: a soft grey bar
        if vein and t > .14: c = c * (.62 if t < .875 else .8)
        return tuple(c)
    return fan_wing(W['root'], ths, TS, R_, sx, W['curve'], depth, WM, w_mat, col, thick=.032, name=W['name'])
FW = dict(name='forewing', root=(.22, .20), th=(-28, 36), nv=8, y0=.07, curve=-7, scal=.035, spot=((1.96, .32), .56),
          tab=((-28, 1.75), (-20, 2.15), (-10, 2.55), (0, 2.85), (10, 3.05), (20, 3.25), (28, 3.44), (33, 3.50), (36, 3.40)))
HW = dict(name='hindwing', root=(.20, -.10), th=(-98, 6), nv=7, y0=.125, curve=3, scal=.10, spot=((1.10, -.87), .40),
          tab=((-98, 1.25), (-82, 1.62), (-64, 1.94), (-46, 2.12), (-28, 2.16), (-10, 2.07), (6, 1.90)))
def eclipse(wing, sx, c, r, ring_w, cres):
    """the mark on a wing: a dark disc, a bright ring round it, and a sliver of light inside the ring; on both faces"""
    sf_ = Surf([wing]); ex = V((sx, 0, 0)); ez = V((0, 0, 1)); c3 = V((sx * c[0], 0, c[1])); out = []
    for into in (V((0, 1, 0)), V((0, -1, 0))):
        out.append(decal(sf_, c3, ex, ez, disc_polys(r, 24, 2), into, 'dark', lift=.006, name='moon'))
        out.append(decal(sf_, c3, ex, ez, ring_polys(r, r + ring_w, 28), into, 'house', lift=.010, name='corona'))
        out.append(decal(sf_, c3, ex, ez, crescent_polys(r * .93, cres, math.radians(48), 12), into, 'glow', lift=.012, name='sliver'))
    return out
for sx in (1, -1):
    fw = make_wing(FW, sx); eclipse(fw, sx, FW['spot'][0], .40, .13, .11)
    hw = make_wing(HW, sx); marks = eclipse(hw, sx, HW['spot'][0], .27, .10, .08)
    piv = T(0, HW['y0'], HW['root'][1] + .28)                # the lower wing swings back about its front edge
    place([hw] + marks, piv @ R(FOLD, 'X') @ piv.inverted())

# ---------------------------------------------------------------- body: furred thorax, head, banded abdomen
TC = V((0, -.04, 0)); TR = (.46, .44, .56)
blob(TC, TR, 'stone', seg=14, rings=10, name='thorax', tone=.85)
fur = [[], []]; n_t = 0
for row, (ph, cnt, L) in enumerate(((28, 7, .30), (52, 10, .36), (76, 12, .38), (100, 12, .38), (124, 10, .36), (148, 7, .34))):
    for j in range(cnt):
        ps = TAU * (j + .5 * (row % 2)) / cnt + rnd.uniform(-.12, .12); sp, cp = math.sin(math.radians(ph)), math.cos(math.radians(ph))
        p = TC + V((TR[0] * sp * math.cos(ps), TR[1] * sp * math.sin(ps), TR[2] * cp))
        n = V((sp * math.cos(ps) / TR[0], sp * math.sin(ps) / TR[1], cp / TR[2])).normalized()
        d = (n * .55 + V((0, 0, -.85))).normalized(); Lr = L * rnd.uniform(.85, 1.15)
        fur[n_t % 2].append((p - d * .06, d, Lr, Lr * .52, .18, n)); n_t += 1
tufts(fur[0], 'stone', 'fur_a', tone=FUR); tufts(fur[1], 'stone', 'fur_b', tone=FUR2)
collar = []
for j in range(11):                                         # a pale ruff under the head
    ps = TAU * j / 11; n = V((math.cos(ps), math.sin(ps), .25)).normalized()
    p = V((.27 * math.cos(ps), -.07 + .26 * math.sin(ps), .50)); d = (n * .8 + V((0, 0, -.7))).normalized()
    collar.append((p - d * .05, d, rnd.uniform(.30, .38), .20, .2, n))
tufts(collar, 'bone', 'collar', tone=PALE)

HD = V((0, -.15, .72))
blob(HD, (.235, .22, .21), 'stone', name='head', tone=1.0)
for sx in (-1, 1):
    ball(HD + V((sx * .17, -.085, .02)), .13, 'dark', 10, 7, name='eye')
    tuft(HD + V((sx * .05, -.16, -.10)), (sx * .15, -.5, -.8), .22, .09, 'bone', bend=.2, toward=(0, -1, 0), name='palp', tone=PALE)
# feathered antennae: a curved stem with a comb of barbs on both sides
def antenna(sx):
    b0 = HD + V((sx * .075, -.02, .16))
    ctl = [b0, b0 + V((sx * .20, -.10, .40)), b0 + V((sx * .52, -.20, .74)), b0 + V((sx * .90, -.24, .96)), b0 + V((sx * 1.20, -.20, 1.02))]
    A = spline([list(p) for p in ctl], 5); pts = [V(a) for a in A]; n = len(pts)
    tube(pts, [.034 - .022 * i / (n - 1) for i in range(n)], 'dark', 5, name='antenna')
    barbs = []
    for i in range(1, n - 1):
        t = i / (n - 1); tg = (pts[i + 1] - pts[i - 1]).normalized(); sd = tg.cross(V((0, -1, 0))).normalized()
        L = .27 * math.sin(math.pi * t ** .75) ** .8 + .03
        for s_ in (-1, 1):
            d = (sd * s_ + tg * .55).normalized(); barbs.append((pts[i] - d * .01, d, L, .045, .12, V((0, -1, 0))))
    tufts(barbs, 'stone', 'comb', tone=(1.17, 1.1, 1.05))
for sx in (-1, 1): antenna(sx)

AB = [((0, .02, -.40), .37), ((0, .02, -.70), .40), ((0, -.01, -1.0), .38), ((0, -.08, -1.28), .33), ((0, -.18, -1.54), .27), ((0, -.30, -1.76), .20),
      ((0, -.41, -1.92), .12)]
ctrl = []
for i in range(len(AB) - 1):                                # each segment swells toward its rear edge, then steps in
    (p0, r0), (p1, r1) = AB[i], AB[i + 1]; p0, p1 = V(p0), V(p1)
    for f, q in ((.0, .86), (.30, 1.0), (.68, 1.07), (.93, 1.02)):
        ctrl.append((tuple(p0.lerp(p1, f)), (r0 + (r1 - r0) * f) * q))
ctrl.append((AB[-1][0], AB[-1][1] * .8))
ab = Sweep(ctrl, up=(0, -1, 0), sub=2, seg=14, round0=.5, round1=.9)
abdomen = ab.mesh('cloth', 'abdomen')
segs = [V(p) for p, r in AB]
def ab_col(p):                                              # dark fur with a pale band at the rear of every segment
    best = None
    for i in range(len(segs) - 1):
        a, b = segs[i], segs[i + 1]; f = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared)); dd = (a.lerp(b, f) - p).length
        if best is None or dd < best[0]: best = (dd, f)
    return PALE if best[1] > .70 else (.36, .34, .39)
tint(abdomen, ab_col)
tail = []
for j in range(6):
    a = TAU * j / 6; d = V((.35 * math.cos(a), -.45 + .2 * math.sin(a), -1)).normalized()
    tail.append((V(AB[-1][0]) + V((.05 * math.cos(a), .05 * math.sin(a), 0)), d, .26, .12, .2, V((math.cos(a), math.sin(a), 0))))
tufts(tail, 'bone', 'tail_tuft', tone=PALE)

# six thin legs, folded under the thorax and hanging beside the abdomen
def leg(pts, r=.034):
    A = spline([list(p) for p in pts], 4); P_ = [V(a) for a in A]; n = len(P_)
    tube(P_, [r * (1 - .5 * i / (n - 1)) for i in range(n)], 'stone', 5, name='leg', tone=.75)
for sx in (-1, 1):
    leg([(sx * .20, -.36, .24), (sx * .46, -.62, .32), (sx * .34, -.80, .10), (sx * .18, -.76, -.14)])
    leg([(sx * .26, -.38, .0), (sx * .58, -.58, -.14), (sx * .50, -.68, -.50), (sx * .34, -.64, -.78)])
    leg([(sx * .24, -.34, -.24), (sx * .54, -.48, -.52), (sx * .48, -.56, -.96), (sx * .38, -.52, -1.28)])

moth = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in base_objs]
place(moth, MM)

# ---------------------------------------------------------------- the column of smoke that carries it
top = MM @ V(AB[-1][0]); H = top.z - g + .05
def axis(f):                                                 # it sways as it climbs from the middle of the base to the moth
    sway = V((.20 * math.sin(TAU * .8 * f + .5), .12 * math.sin(TAU * .7 * f + 2.0), 0)) * math.sin(math.pi * f)
    return V((top.x, top.y, 0)) * smoothstep(.15, .95, f) + sway + V((0, 0, g - .04 + f * H))
def col_R(f): return .62 * (1 - f) ** 1.25 + .15 + .34 * max(0.0, 1 - f / .16) ** 2      # narrowing upward, with a foot that spreads on the base
NL = 3; TW = 1.2                                            # three strands, twisted round each other
rings_ = []
for i in range(30):
    f = i / 29; c = axis(f); R_ = col_R(f)
    rings_.append([c + V((math.cos(TAU * k / 24), math.sin(TAU * k / 24), 0)) * (R_ * (1 + .27 * math.cos(NL * (TAU * k / 24 - TAU * TW * f)))) for k in range(24)])
parts = [loft(rings_, 'cloth', True, True, 'smoke_core')]
for l in range(NL):                                         # billows riding up the strands
    for j in range(5):
        f = (j + .35 + l / NL) / 5.5; th = TAU * TW * f + l * TAU / NL; R_ = col_R(f); r = (.40 * R_ + .10) * rnd.uniform(.9, 1.15)
        c = axis(f) + V((math.cos(th), math.sin(th), 0)) * (R_ * 1.02); c.z = max(c.z, g + r * .8 - .08)
        parts.append(blob(tuple(c), (r, r, r * .8)))
smoke = fuse(parts, voxel=.05, smooth=1, dec=.25, name='smoke', mat='cloth')
zt = top.z
tint(smoke, lambda p: tuple(V((.37, .39, .47)).lerp(V((.74, .77, .86)), smoothstep(g, zt, p.z))))
for i in range(4):                                          # thin curls of smoke leaving the column
    f = .30 + i * .17; a = TAU * TW * f + i * 2.3; c = axis(f); R_ = col_R(f) * 1.2; o = V((math.cos(a), math.sin(a), 0)); tn = V((-math.sin(a), math.cos(a), 0))
    wisp([c + o * (R_ * .5), c + o * (R_ + .08) + tn * .12 + V((0, 0, .10)), c + o * (R_ + .20) + tn * .32 + V((0, 0, .28)),
          c + o * (R_ + .17) + tn * .46 + V((0, 0, .52)), c + o * (R_ + .02) + tn * .44 + V((0, 0, .70))], .085, 'cloth', flat=.6, up=tuple(o),
         name='curl', tone=(.66, .69, .78))
print('SMOKE', tri_count([smoke]), 'H %.2f' % H)

if QUICK:
    qlook('', ((-90, 4), (0, 8), (-38, 14)), size=(560, 640), clay=True)
    qlook('b', ((148, 14), (12, 45), (90, 60)), size=(560, 640), clay=False)
print('TRIS', tri_count())
if not QUICK: finish('eclipse-moth', 'eidolon')
