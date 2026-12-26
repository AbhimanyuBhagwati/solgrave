"""Cinder Hound (eidolon): a wolf-like hound of cracked basalt, stalking, head low, ember glow in the cracks.
   /opt/homebrew/bin/blender -b -P tools/art3d/fig_cinder_hound.py            (add  -- quick  for a clay look only)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figx_eidolons import *
QUICK = 'quick' in sys.argv

begin(eidolon=True)
base_objs = base('eidolon'); g = G; Y0 = .35
def Z(x, y, z): return (x, y + Y0, z + g)                  # heights are given above the top of the base
rnd = random.Random(5)
CHAR = (.50, .48, .52)                                      # the charred body under the plates (on `stone`)
ROCK = ((.33, .34, .40), (.27, .28, .33), (.40, .41, .47))  # basalt plates: three dark greys, a step lighter than the body (on `cloth`); the first, paler set read as pale cobbles under the game's warm light
def rock(i): return dict(tone=ROCK[i % 3], wear=.9)

# ---------------------------------------------------------------- the body: muscle masses, fused into one form
parts = []
torso = Sweep([(Z(0, 1.50, 1.86), (.26, .26, .28)), (Z(0, 1.10, 1.92), (.46, .40, .46)), (Z(0, .50, 1.94), (.35, .30, .31)),
               (Z(0, -.10, 1.92), (.47, .42, .55)), (Z(0, -.70, 1.90), (.54, .50, .66)), (Z(0, -1.12, 1.92), (.44, .44, .52))], sub=4, seg=16)
neck = Sweep([(Z(0, -.92, 2.04), (.40, .40, .46)), (Z(0, -1.42, 1.82), (.33, .32, .35)), (Z(0, -1.92, 1.54), (.29, .28, .29)),
              (Z(0, -2.30, 1.36), (.27, .26, .26))], up=(0, -.5, 1), sub=4, seg=14)
parts += [torso.mesh(), neck.mesh()]
F = (0, -1, 0)                                              # limb sections: (side, front, back)
def limb(ctrl, seg=10, **kw): return Sweep(ctrl, up=F, sub=3, seg=seg, **kw).mesh()
fore = {'L': dict(el=(.78, -.82, 1.22), wr=(.90, -1.50, .62), paw=(.95, -1.75, .24)),      # the left forepaw reaches forward
        'R': dict(el=(-.80, -.70, 1.20), wr=(-.92, -.62, .60), paw=(-.95, -.72, .24))}
hind = {'L': dict(st=(.70, .55, 1.22), hk=(.80, 1.30, .82), paw=(.90, 1.05, .24)),
        'R': dict(st=(-.70, .70, 1.20), hk=(-.78, 1.48, .84), paw=(-.86, 1.26, .24))}
for s, sx in (('L', 1), ('R', -1)):
    f = fore[s]; el, wr, pw = f['el'], f['wr'], f['paw']
    sh = (sx * .60, -1.05, 1.70)                            # point of the shoulder
    parts.append(limb([(Z(sx * .34, -.45, 2.40), (.14, .24, .24)), (Z(sx * .50, -.78, 2.08), (.22, .36, .36)), (Z(*sh), (.24, .30, .30))]))   # shoulder blade
    parts.append(limb([(Z(*sh), (.23, .28, .28)), (Z(*mix(sh, el, .5)), (.22, .25, .29)), (Z(*el), (.18, .21, .24))]))                  # upper arm
    parts.append(limb([(Z(*el), (.18, .21, .23)), (Z(*mix(el, wr, .25)), (.19, .22, .22)), (Z(*mix(el, wr, .72)), (.14, .15, .15)),
                       (Z(*wr), (.15, .16, .155)), (Z(*pw), (.155, .165, .165))]))                                                            # forearm, wrist, pastern
    h = hind[s]; st, hk, pw = h['st'], h['hk'], h['paw']
    hip = (sx * .40, 1.12, 1.98)
    parts.append(limb([(Z(*hip), (.28, .44, .46)), (Z(*mix(hip, st, .5)), (.29, .42, .42)), (Z(*st), (.21, .26, .27))]))                # thigh
    parts.append(limb([(Z(*st), (.20, .25, .25)), (Z(*mix(st, hk, .35)), (.175, .20, .23)), (Z(*hk), (.13, .135, .18)),
                       (Z(*mix(hk, pw, .5)), (.125, .13, .135)), (Z(*pw), (.15, .16, .16))]))                                                 # gaskin, hock, metatarsus
tail_pts = [Z(0, 1.46, 1.90), Z(0, 1.92, 1.96), Z(.05, 2.38, 1.88), Z(.11, 2.74, 1.68), Z(.14, 2.98, 1.50)]
tail = Sweep(list(zip(tail_pts, (.13, .20, .22, .16, .06))), up=(0, 1, 0), sub=4, seg=8)
parts.append(tail.mesh())
body = fuse(parts, voxel=.055, smooth=2, dec=.4, tone=CHAR)
print('BODY', tri_count([body]))

# ---------------------------------------------------------------- paws: a pad, four toes, claws
def paw(p, yaw=0, k=1.0):
    k *= 1.22; M_ = T(p[0], p[1] + Y0, g) @ R(yaw, 'Z') @ S(k)
    out = [ball((0, .03, .13), 1.0, 'stone', 7, 5, scale=(.20, .23, .14), name='pad', M_=M_, flat=True, tone=CHAR)]
    for i, (x, l) in enumerate(((-.165, .26), (-.058, .34), (.058, .34), (.165, .26))):
        a = x * 1.5
        pts = [M_ @ V((x * .8, -.08, .12)), M_ @ V((x + a * .10, -.08 - l * .55, .105)), M_ @ V((x + a * .2, -.08 - l, .06))]
        out.append(Sweep([(pts[0], .075 * k), (pts[1], (.07 * k, .065 * k)), (pts[2], (.05 * k, .04 * k))], up=(0, 0, 1), sub=2, seg=6, round0=.5,
                         round1=.5).mesh('cloth', 'toe', flat=True, **rock(i)))
        d = ((pts[2] - pts[1]).normalized() + V((0, 0, -.30))).normalized()
        out.append(fang(pts[2] - d * .02 + V((0, 0, .012 * k)), d, .16 * k, .036 * k, 'bone', bend=.22, toward=(0, 0, -1), name='claw', tone=.95))
    return out
for s in 'LR':
    paw(fore[s]['paw'], 10 if s == 'L' else -12, 1.0)
    paw(hind[s]['paw'], 12 if s == 'L' else -14, .94)

# ---------------------------------------------------------------- basalt armour: a few big plates on shoulders, back, haunches and breast
sf = Surf([body])
def zone(p, n):
    x, y, z = p.x, p.y - Y0, p.z - g; ax = abs(x)
    if y < -1.22 or y > 1.62: return None                                    # neck (the mane), tail (its own brush)
    if z > 1.18 and -1.22 <= y < -.28 and n.z > -.25 and (ax > .22 or n.z > .4): return 'shoulder'
    if z > 1.70 and -.28 <= y <= .74 and n.z > .30: return 'saddle'
    if z > 1.08 and .74 < y <= 1.62 and n.z > -.3 and (ax > .2 or n.z > .4): return 'haunch'
    return None
SIZE = dict(shoulder=.37, saddle=.33, haunch=.38)
seeds = surface_points([body], .33, seed=7, keep=lambda p, n: zone(p, n) is not None, size_fn=lambda p: SIZE.get(zone(p, V((0, 0, 1))), .36))
plates = plating(sf, seeds, gap=.06, thick=.10, mats=('cloth',) * 3, tones=ROCK, seed=7, sink=.05, bevel=.05, crown=.03, tiltdeg=5, glow='glow',
                 glow_frac=.50, glow_freq=1.4, glow_lift=.40, glow_w=.016, spread=.30, name='plate')
for o in plates:
    if 'seam' not in o.name: o['wear'] = .9
print('PLATES', len(seeds), tri_count(plates))
def greave(a, b, r, out, i, f0=.08, f1=.86):
    """a basalt slab strapped along a lower leg: from f0 to f1 of the way from a to b, on the side `out`"""
    a, b = V(a), V(b); d = (b - a).normalized(); o = V(out); o = (o - d * o.dot(d)).normalized()
    shard(frame(a.lerp(b, f0) + o * (r * .55), d, x=o) @ S(1.0, 1.25, 1), (b - a).length * (f1 - f0), r * 1.15, 'cloth', 5, tip=.25, seed=60 + i, name='greave',
          flat_tip=.55, taper=.82, **rock(i))
for i, (s, sx) in enumerate((('L', 1), ('R', -1))):
    greave(Z(*fore[s]['el']), Z(*fore[s]['wr']), .19, (sx, -.6, 0), i)
    greave(Z(*hind[s]['st']), Z(*hind[s]['hk']), .21, (sx, .2, .5), i + 2, .10, .80)
    greave(Z(*hind[s]['hk']), Z(*hind[s]['paw']), .15, (sx * .7, .7, 0), i + 4, .05, .70)

axis = [Z(0, -2.30, 1.36), Z(0, -1.92, 1.54), Z(0, -1.42, 1.82), Z(0, -.92, 2.04), Z(0, -.70, 1.92), Z(0, -.10, 1.92), Z(0, .50, 1.94), Z(0, 1.10, 1.92),
        Z(0, 1.50, 1.88)]
R0 = .50
pr = round_axis(sf, axis, radius=R0)
def on_back(u, deg=0.0): return pr(u, math.radians(deg) * R0)

# ---------------------------------------------------------------- the summoner's colour: a mane round the neck, a ridge down the spine
k = 0
for row, u in enumerate((.26, .58, .92)):                                 # the mane: three rows of shards laid back round the neck, longest on top
    for j, dg in enumerate(np.linspace(-78, 78, 5) + (10 if row % 2 else -10)):
        h = on_back(u + rnd.uniform(-.04, .04), dg + rnd.uniform(-6, 6))
        if not h: continue
        L = (.34 + .20 * math.cos(math.radians(dg)) + .05 * row) * rnd.uniform(.9, 1.1)
        d = (h[1] * .70 + V((0, .85, .25))).normalized()
        shard(aim(h[0] - d * .07, d) @ R(rnd.uniform(0, 360), 'Z'), L, L * .28, 'house', 5, tip=.5, seed=40 + k, name='mane'); k += 1
u = 1.34
while u < pr.length - .10:                                                # the ridge: fewer, larger, from the withers to the tail
    L = .30 + .62 * math.exp(-((u - 1.9) / .8) ** 2)
    h = on_back(u, rnd.uniform(-3, 3))
    if h:
        d = (h[1] + V((rnd.uniform(-.08, .08), .50, .0))).normalized()
        shard(aim(h[0] - d * .05, d) @ R(rnd.uniform(0, 360), 'Z') @ S(.8, 1.25, 1), L, L * .27, 'house', 5, tip=.5, seed=k, name='ridge'); k += 1
    u += .16 + L * .30

# ---------------------------------------------------------------- tail: a brush of stone slabs, its last third in the summoner's colour
for i in range(5):
    t = .14 + i * .17
    for j in range(5):
        dg = j * 72 + i * 36; p, n = tail.at(t, dg)
        tg = tail.centre(t)[1][0]
        d = (n * .50 + tg).normalized(); L = .44 - i * .02; tip_ = i >= 3
        shard(aim(p - d * .08, d) @ R(i * 77 + j * 40, 'Z'), L * (1.15 if tip_ else 1), .13 - i * .008, 'house' if tip_ else 'cloth', 5, tip=.5, seed=70 + i * 5 + j,
              name='tail_tip' if tip_ else 'tail_clump', **({} if tip_ else rock(i + j)))
tp = V(tail_pts[-1]); td = (V(tail_pts[-1]) - V(tail_pts[-2])).normalized()
for i in range(5):
    d = (td + V((rnd.uniform(-.4, .4), rnd.uniform(-.2, .4), rnd.uniform(-.3, .4)))).normalized() if i else td
    L = .62 if i == 0 else rnd.uniform(.32, .44)
    shard(aim(tp - td * .22, d) @ R(i * 60, 'Z'), L, L * .24, 'house', 5, tip=.55, seed=90 + i, name='tail_tip')

# ---------------------------------------------------------------- the head (built at the origin, then put on the neck)
def hound_head():
    hd = [blob((0, .02, 0), (.47, .47, .40))]
    for sx in (-1, 1):
        hd.append(blob((sx * .32, -.22, -.10), (.19, .30, .20)))           # cheeks
        hd.append(blob((sx * .24, -.40, .21), (.16, .18, .10)))            # brows
    hd.append(Sweep([((0, -.30, -.02), (.30, .25, .22)), ((0, -.62, -.09), (.245, .185, .17)), ((0, -.88, -.13), (.215, .16, .145)),
                     ((0, -1.00, -.145), (.18, .135, .12))], sub=4, seg=12, pw=(2, 3.5)).mesh())
    head = fuse(hd, voxel=.04, smooth=2, dec=.6, name='head', tone=CHAR)
    out = [head]; sh_ = Surf([head]); eyes = []
    for sx in (-1, 1):
        h = sh_.toward((sx * .70, -.62, .09), (0, -.46, .05))               # eyes: small embers under the brow
        if h:
            eyes.append(h[0])
            out.append(blob(h[0] - h[1] * .035, (.09, .09, .07), 'dark', name='socket'))
            out.append(ball(h[0] + h[1] * .014, .052, 'glow', 8, 5, name='eye'))
        d = V((-sx * .25, -.36, -.07)).normalized()                         # brow: a heavy wedge over each eye
        out.append(shard(aim(V((sx * .42, -.18, .255)), d) @ R(20 * sx, 'Z') @ S(1, .62, 1), .52, .11, 'cloth', 4, tip=.5, seed=20 + sx, name='brow', **rock(2)))
        Me = T(sx * .30, .10, .26) @ R(sx * 24, 'Y') @ R(-34, 'X') @ R(sx * 20, 'Z')      # ears: laid back, hollow to the front
        out.append(ear(Me, .50, .64, .08, 'cloth', **rock(0)))
        out.append(ear(Me @ T(0, -.014, .03) @ S(.60, 1, .66), .50, .64, .03, 'stone', name='ear_in', tone=CHAR))
        for i, (y, z, L) in enumerate(((-.12, -.12, .42), (.10, .02, .46))):                 # cheek ruff: two slabs swept back
            h = sh_.toward((sx * .9, y, z), (0, y, z))
            if h:
                d = (h[1] * .55 + V((sx * .25, .80, -.22))).normalized()
                out.append(shard(aim(h[0] - d * .06, d) @ R(i * 50, 'Z') @ S(1, .6, 1), L, .19, 'cloth', 4, tip=.7, seed=50 + i + sx, name='ruff', **rock(i + 1)))
    out.append(box((.22, .14, .14), 'dark', T(0, -1.035, -.10) @ R(12, 'X'), 'nose', bev=.035))
    def keep(p, n):                                                         # plates on the skull, cheeks and muzzle
        if n.z < -.05 or p.y < -.96 or (p.z < -.17 and p.y < -.30) or any((p - e).length < .12 for e in eyes): return False
        return True
    hp = plating(sh_, surface_points([head], .27, seed=12, keep=keep), gap=.04, thick=.06, mats=('cloth',) * 3, tones=ROCK, seed=12, sink=.03, bevel=.04,
                 crown=.015, tiltdeg=5, glow='glow', glow_frac=.22, glow_freq=2.0, glow_lift=.3, glow_w=.010, spread=.2, name='skull_plate')
    for o in hp:
        if 'seam' not in o.name: o['wear'] = .9
    out += hp
    def tooth(x, y, L, r, lean=0.0):
        h = sh_.ray((x, y, -1.2), (0, 0, 1))
        if h: out.append(fang(h[0] + V((0, 0, .02)), (lean * (1 if x > 0 else -1), -.12, -1), L, r, toward=(0, 1, 0), bend=.12, name='tooth'))
    for sx in (-1, 1):
        tooth(sx * .15, -.90, .30, .06)
        for x in (.045, .11): tooth(sx * x, -1.04, .085, .03)
        for y, L in ((-.76, .10), (-.62, .14), (-.48, .11)):
            tooth(sx * float(np.interp(y, [-.88, -.62, -.30], [.175, .205, .25])), y, L, .042, .12)
    # lower jaw, hanging open on its hinge
    Mj = T(0, -.12, -.30) @ R(22, 'X')
    jw = Sweep([((0, .04, 0), (.31, .13, .15)), ((0, -.44, -.04), (.23, .10, .12)), ((0, -.76, -.03), (.185, .085, .105)),
                ((0, -.87, .0), (.145, .075, .085))], sub=4, seg=12, pw=(3.5, 2)).mesh('stone', 'jaw', tone=CHAR)
    sj = Surf([jw]); jo = [jw]
    def ltooth(x, y, L, r, lean=0.0):
        h = sj.ray((x, y, 1.0), (0, 0, -1))
        if h: jo.append(fang(h[0] - V((0, 0, .02)), (lean * (1 if x > 0 else -1), -.10, 1), L, r, toward=(0, 1, 0), bend=.12, name='tooth'))
    for sx in (-1, 1):
        ltooth(sx * .128, -.80, .26, .054)
        for x in (.04, .096): ltooth(sx * x, -.865, .075, .028)
        for y, L in ((-.64, .09), (-.50, .10), (-.36, .09)):
            ltooth(sx * float(np.interp(y, [-.76, -.44, .04], [.145, .185, .24])), y, L, .038, .10)
    jp = plating(sj, surface_points([jw], .24, seed=14, keep=lambda p, n: n.z < .25 and -.83 < p.y < -.05), gap=.04, thick=.05, mats=('cloth',) * 3,
                 tones=ROCK, seed=14, sink=.03, bevel=.03, crown=.01, tiltdeg=5, spread=.2, name='jaw_plate')
    for o in jp: o['wear'] = .9
    jo += jp
    place(jo, Mj); out += jo
    out.append(blob((0, -.36, -.31), (.19, .16, .09), 'dark', name='gullet'))
    out.append(blob((0, -.46, -.325), (.10, .08, .045), 'glow', name='throat'))
    return out
Mh = T(*Z(0, -2.50, 1.30)) @ R(7, 'Z') @ R(12, 'X') @ R(-4, 'Y') @ S(1.15)        # skull centre: low and forward, nose down, turned a little
head = hound_head(); place(head, Mh)
print('HEAD', tri_count(head))

K = .95                                                     # the whole hound a little smaller: about 3.4 to the top of the ridge
creature = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in base_objs]
place(creature, T(0, 0, g) @ S(K) @ T(0, 0, -g))
if QUICK:
    qlook('', ((-90, 4), (0, 8), (-38, 14)), clay=False)
    qlook('b', ((148, 14), (12, 45), (90, 60)), clay=True)
dg = bpy.context.evaluated_depsgraph_get()
print('TOP', max((o.matrix_world @ V(c)).z for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.evaluated_get(dg).bound_box))
print('TRIS', tri_count())
if not QUICK: finish('cinder-hound', 'eidolon')
