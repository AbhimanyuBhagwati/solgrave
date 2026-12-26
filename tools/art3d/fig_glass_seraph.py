# Glass Seraph (eidolon): a winged figure of faceted glass, four wings of crystal blades, a blade of light.
#   /opt/homebrew/bin/blender -b -P tools/art3d/fig_glass_seraph.py            (add  -- quick  for a clay look only)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
QUICK = 'quick' in sys.argv
rnd = random.Random(11)
ICE = (.80, .92, 1.06)                       # cool tint for the glass
FROST = (.86, .95, 1.08)
PANE = (.67, .75, 1.0)                       # on `bone`: takes the warmth out, leaving a pale frosted pane
# The game tints `house` to the summoner's colour, so it is kept to accents (halo, heart, blade of light, the short
# covert blades on the wings, two sash blades, the crown's centre). The glass itself is frosted `bone` and `steel`.

begin(eidolon=True)
base('eidolon')
g0 = .30; perch = 1.42                       # top of the base; height of the crystal the seraph stands on

# ---- the figure: slender, on tiptoe, chest lifted, head bowed to the board
rig = Rig('eidolon', height=4.25, ground=perch, build=.84, shoulders=.98, legs=.92, arms=.90, hands=1.05, feet=.95)
hu = rig.hu; rig.girth = .84
rig.stance(feet={'L': (.16, .16, 8, 58), 'R': (-.15, .34, -14, 64)}, crouch=.03, yaw=6, lean=-2)
rig.torso(spine=(-5, 0, -4), chest=(-7, 0, -6), neck=(6, 0, 4), head=(10, 0, 8))
ax = V((-.26, -.80, -.54)).normalized()                      # the blade of light: down and forward from the right hand
G = rig.at('chest', (-1.50, -.50, -1.30))
rig.grip('R', G, ax, r=.06, elbow=(-.7, .7, -.1))
ax2 = V((.10, -.22, 1)).normalized(); G2 = rig.at('chest', (.86, -1.00, .30))      # a prism held up in the left hand
rig.grip('L', G2, ax2, r=.065, elbow=(.9, .2, -.6))

CORE = (.42, .50, .64)                                       # the darker core that shows at the joints
parts = body(rig, {'all': 'steel'}, hands=False, tone=CORE)
hand(rig, 'R', 'steel', tone=FROST); hand(rig, 'L', 'steel', tone=FROST)
feet_ = boots(rig, mat='steel', sole='steel', top=.12, tone=ICE)
for o in flat_list(feet_, head(rig, 'steel', face=False, scale=1.04)): o['flat'] = True

# cut-glass plates over the core: six-sided sleeves on the limbs, an eight-sided breastplate
gl = dict(seg=6, rows=2, flat=True, thick=.03)
for s_ in 'LR':
    limb_plate(rig, 'uparm_' + s_, .16, .88, pad=.035, mat='bone', bulge=.02, tone=PANE, **gl)
    limb_plate(rig, 'forearm_' + s_, .10, .96, pad=(.045, .03), mat='steel', flare0=.03, **gl)
    limb_plate(rig, 'thigh_' + s_, .10, .90, pad=.04, mat='bone', bulge=.02, tone=PANE, **gl)
    limb_plate(rig, 'shin_' + s_, .08, .92, pad=(.05, .03), mat='steel', flare0=.04, **gl)
cuirass(rig, 'bone', rim=None, pad=.05, seg=8, keel=.20, tone=PANE)['flat'] = True
plackart(rig, 'steel', rim=None, pad=.10, half=64, point=.8, flat=True, tone=FROST, seg=6)
plackart(rig, 'steel', rim=None, pad=.10, half=58, point=.6, back=True, flat=True, tone=FROST, seg=6)
for o in mask(rig, 'bone', eyes=None, w=.30, h=.44, depth=.20, tone=PANE): o['flat'] = True
Mg = rig.F['chest'] @ T(0, -(.72 * .84 + .15) * hu, .46 * hu)
crystal(Mg @ R(90, 'X'), .22, .13, 'house', seed=3, waist=.6, name='heart')
ball((0, -.17, 0), .05, 'glow', 6, 4, name='heart_light', M_=Mg)
torus(rig.F['head'] @ T(0, .10 * hu, 1.02 * hu) @ R(-12, 'X'), .46 * hu, .035 * hu, 'house', 20, 5, 'halo')

# ---- the crystal outcrop it alights on: one tall crystal under the toes of each foot, smaller ones round them
for k, o in enumerate(q for q in flat_list(feet_) if 'leg' not in q.name):
    lo = min((o.matrix_world @ v.co for v in o.data.vertices), key=lambda q: q.z)
    L = lo.z - g0 + .30; r = .34
    lathe([(0.0, 0.0), (r * .85, .02), (r, L * .42), (r * .78, L * .80), (r * .34, L + .02), (0.0, L + .05)], 'steel', 6, 'perch',
          T(lo.x * .9, lo.y * .9 + .05, g0 - .25) @ R(20 + 31 * k, 'Z'), flat=True, tone=ICE)
for k, (x, y, L, r, lx, ly) in enumerate(((.62, .12, .86, .24, 18, -6), (-.66, .26, .74, .22, -20, -8), (.20, -.86, .52, .19, 6, 24), (-.44, -.78, .44, .17, -12, 20),
                                         (.02, .62, .98, .22, 2, -18), (.98, -.30, .40, .15, 30, 8), (-1.00, -.20, .44, .15, -30, 4), (.46, .86, .50, .15, 14, -24),
                                         (-.56, .92, .42, .14, -18, -26), (1.28, .34, .30, .12, 34, -6), (-1.26, .44, .28, .11, -36, -8))):
    tint(crystal(T(x, y, g0 - .12) @ R(lx, 'Y') @ R(ly, 'X'), L + .12, r, ('steel', 'house' if k in (2, 9) else 'bone', 'steel')[k % 3], seed=k + 2, tone=(FROST, None if k in (2, 9) else PANE, ICE)[k % 3], name='shard'), lambda p, L=L: .45 + .55 * max(0.0, min(1.0, p.z / (L + .12))))

def shard(origin, d, n, L, w, mat='steel', thick=None, twist=0.0, name='feather', tone=None, taper=.72):
    """A long ground blade of glass from `origin` along d; n = the normal of its flat face."""
    Mf = frame(origin, d, y=n) @ R(twist, 'Z')
    prof = [(0.0, -w * .16, w * .16), (L * .16, -w * .5, w * .5), (L * taper, -w * .36, w * .36), (L, -.004, .004)]
    q = rnd.uniform(.80, 1.0)                                # every pane catches the light a little differently
    o = blade(prof, thick or w * .34, mat, Mf, name, flat=True, tone=tuple(c * q for c in (tone or (1, 1, 1))))
    return tint(o, lambda p: .36 + .64 * max(0.0, min(1.0, p.z / L)) ** 1.15)      # dark at the root, clear at the tip

def wing(root, sx, arm_deg, arm_len, phis, lens, sweep=24, tilt=18, w=.50, n=8, name='wing'):
    """A wing of crystal blades: an arm runs from the root outward at arm_deg above the horizontal for arm_len;
    n blades stand along it, their directions turning from phis[0] (at the root) to phis[1] (at the arm's tip),
    their lengths going from lens[0] to lens[1]."""
    sw, tl = math.radians(sweep), math.radians(tilt)
    X = rig.dir('chest', (sx * math.cos(sw), math.sin(sw), 0)); Z = rig.dir('chest', (0, math.sin(tl), math.cos(tl)))
    N = X.cross(Z).normalized() * sx                         # the wing's face normal (toward the front)
    aa = math.radians(arm_deg); A = (X * math.cos(aa) + Z * math.sin(aa)).normalized()
    out = [tube([root - A * .10, root + A * arm_len * .5, root + A * (arm_len + .12)], [.13, .10, .03], 'steel', 6, ref=N, name=name + '_arm', flat=True, tone=FROST)]
    for i in range(n):
        t = i / (n - 1); ph = math.radians(phis[0] + (phis[1] - phis[0]) * t ** .85); L = lens[0] + (lens[1] - lens[0]) * math.sin(t * math.pi / 2) ** 1.2
        if i == n - 1: L *= .82
        d = (X * math.cos(ph) + Z * math.sin(ph)).normalized()
        o = root + A * (arm_len * (.04 + .96 * t)) + N * (.03 * (i % 2) - .015) - d * .06
        m = ('bone', 'steel')[i % 2]
        out.append(shard(o, d, -N, L, w * (.86 + .22 * t), m, twist=rnd.uniform(-4, 4) + sx * 4, name=name, tone={'bone': PANE, 'steel': FROST}[m]))
        if i % 2 == 1:                                       # a short covert blade over the roots
            for side in (-1, 1):                              # the summoner's colour shows on both faces of the wing
                out.append(shard(o + N * (.07 * side) + d * .04, d, -N, L * (.42 if side < 0 else .36), w * .80, 'house', twist=rnd.uniform(-5, 5), name=name + '_covert'))
    return out

for sx in (1, -1):
    wing(rig.at('chest', (sx * .40, .58, .70)), sx, 22, 1.45, (82, 36), (1.55, 2.55), n=9, name='wing_up')
    wing(rig.at('chest', (sx * .36, .58, -.02)), sx, -12, 1.05, (-64, -18), (1.15, 2.05), sweep=34, tilt=6, w=.44, n=7, name='wing_low')
    # crystal cluster at the wing roots and on the shoulders
    for k, (dx, dy, dz, L, r) in enumerate(((.46, .50, .86, .52, .12), (.62, .42, .70, .40, .10), (.30, .62, .92, .44, .10))):
        p = rig.at('chest', (sx * dx, dy, dz))
        crystal(frame(p, rig.dir('chest', (sx * (.5 + .25 * k), .45, .8))), L, r, 'steel', seed=20 + k, tone=FROST, name='root')
    sh = rig.J['shoulder_' + ('L' if sx > 0 else 'R')]
    for k, (ang, L, r) in enumerate(((0, .46, .11), (38, .36, .09), (-34, .34, .09))):
        d = rig.dir('chest', (sx * (.75 + .1 * k), math.sin(math.radians(ang)) * .6, .72))
        crystal(frame(sh + d * (.20 * hu), d), L, r, 'bone' if k == 0 else 'steel', seed=30 + k, tone=PANE if k == 0 else FROST, name='pauldron')

# ---- a crown of blades behind the head
for k, (ang, L) in enumerate(((0, .62), (26, .50), (-26, .50), (52, .36), (-52, .36))):
    a = math.radians(ang); d = rig.dir('head', (math.sin(a) * .9, .42, math.cos(a)))
    shard(rig.at('head', (math.sin(a) * .22, .24, .58 + .1 * math.cos(a))), d, rig.dir('head', (0, -1, .3)), L, .13, 'house' if k == 0 else 'steel', name='crown', tone=None if k == 0 else FROST)

# ---- a skirt of long blades from the hips, and a collar of small ones
for k, (az, L, w, m) in enumerate(((30, 1.9, .34, 'house'), (-30, 1.9, .34, 'house'), (80, 1.7, .36, 'steel'), (-80, 1.7, .36, 'steel'), (146, 2.5, .40, 'bone'), (-146, 2.5, .40, 'bone'), (180, 3.0, .46, 'steel'))):
    th = math.radians(az); s_, c_ = math.sin(th), math.cos(th); inner = k < 7
    out_ = rig.dir('pelvis', (s_, -c_, 0)); p = rig.at('pelvis', (.80 * s_, -.56 * c_, .46 if inner else .56)) + out_ * (0 if inner else .05)
    d = (V((0, 0, -1)) + out_ * .20 + rig.dir('pelvis', (0, 1, 0)) * .10).normalized()
    shard(p, d, -out_, L * hu, w, m, thick=.05, twist=rnd.uniform(-5, 5), name='skirt', tone={'house': None, 'bone': PANE, 'steel': ICE}[m], taper=.66)
belt(rig, 'steel', buckle=None, z=.56, a=.95, d=.70, width=.14, tone=FROST)
for k in range(12):
    az = -165 + 30 * k; th = math.radians(az); s_, c_ = math.sin(th), math.cos(th)
    out_ = rig.dir('chest', (s_, -c_, 0)); p = rig.at('chest', (.60 * s_, -.50 * c_ + .04, 1.04))
    shard(p, (out_ * .85 + V((0, 0, -.60))).normalized(), -out_, .80 * hu, .26, 'steel' if k % 2 == 0 else 'bone', thick=.045, name='collar', tone=FROST if k % 2 == 0 else PANE)

# ---- the blade of light
Mb = frame(G, ax, x=rig.dir('chest', (1, 0, .2)))
blade([(-.02, -.05, .05), (.10, -.11, .11), (2.05, -.075, .075), (2.55, -.004, .004)], .055, 'house', Mb @ T(0, 0, .16), 'lightblade', flat=True)
blade([(0.0, -.022, .022), (2.0, -.02, .02), (2.42, -.003, .003)], .075, 'glow', Mb @ T(0, 0, .22), 'lightblade_core')
lathe([(.035, -.20), (.045, -.10), (.045, .10), (.04, .15)], 'steel', 6, 'hilt', Mb, tone=FROST, flat=True)
prism([(-.26, .13), (-.20, .10), (0, .135), (.20, .10), (.26, .13), (.20, .19), (0, .20), (-.20, .19)][::-1], .06, 'steel', Mb, 'lightblade_guard', tone=FROST, flat=True)
crystal(Mb @ T(0, 0, -.19) @ R(180, 'X'), .22, .07, 'house', seed=5, name='pommel')

Mp = frame(G2, ax2, x=rig.dir('chest', (1, 0, 0)))
tint(crystal(Mp @ T(0, 0, -.30), 1.02, .085, 'house', seed=9, waist=.5, name='prism'), lambda p: .5 + .5 * max(0.0, min(1.0, p.z)))
ball((0, 0, .70), .035, 'glow', 6, 4, name='prism_light', M_=Mp)

quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)))
print('TRIS', tri_count())
if not QUICK: finish('glass-seraph', 'eidolon')
