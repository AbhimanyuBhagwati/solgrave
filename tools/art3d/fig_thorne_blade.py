"""House Thorne, Blade: a Reaver in a low lunge. Hooked buckler punched forward on the leading arm, barbed axe
swung back high to hew, thorn-crown helm, lamellar coat, ragged red cloak streaming behind.
    blender -b -P tools/art3d/fig_thorne_blade.py [-- quick] [tris]      (quick: clay picture only; tris: triangles by part)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figx_thorne import *
QUICK = 'quick' in sys.argv

begin('thorne')
base_ = base('blade')
# a deep lunge lowers the head, so the body is built taller than a standing blade (head top ends near 3.9)
rig = Rig('blade', height=4.40, build=.95, shoulders=1.06, arms=1.04)
hu = rig.hu
# deep lunge along a diagonal of the base: left foot leads, right leg stretched back on the ball of its foot
rig.stance(feet={'L': (.43, -.56, 22), 'R': (-.62, 1.60, 0, 55)}, shift=(.30, -1.12), yaw=-24, lean=16, tilt=-4)
rig.torso(spine=(14, 0, -8), chest=(10, 0, -10), neck=(-12, 0, 10), head=(-14, 0, 24))
print('TOP', rig.J['top'].z)

# buckler punched forward on the left fist
fw = V((.30, -1, -.06)).normalized()
GL = rig.J['shoulder_L'] + V((.22, -.86, .0))
rig.grip('L', GL, (0, 0, 1), r=.07, elbow=(.9, .3, -.5))
# axe cocked back and high on the right
ax = V((-.42, .46, .78)).normalized()
GR = rig.J['shoulder_R'] + V((-.52, .34, .58))
rig.grip('R', GR, ax, r=.075, elbow=(-.9, .35, -.25))

parts = body(rig, {'torso': 'house', 'hips': 'leather', 'thigh': 'leather', 'shin': 'leather', 'uparm': 'skin', 'forearm': 'skin', 'neck': 'dark'},
              hand_mat='leather')
bod = parts[:1]

# ---- legs: boots, blackened greaves, knee cops with a thorn, lamellar hanging over the thighs
boots(rig, mat='leather', sole='dark', top=.08, tone=.85)        # the boot tops end just under the greaves
legs_ = []
for s in 'LR':
    legs_.append(limb_plate(rig, 'shin_' + s, .09, .90, pad=(.05, .058), mat='dark', rim='steel', ridge=.05, rim_w=.08))
    legs_ += joint_cop(rig, 'knee_' + s, mat='dark', rim='steel', fan=False, size=1.0, lames=(s == 'L'))   # the lames cross on a straight knee
    legs_ += knee_thorn(rig, s, .30)
    rows, axis = limb_rows(rig, 'thigh_' + s, (-.02, .16, .34, .52), pad=(.075, .07, .065, .06), cover=215, face=62, n=8 * 3)
    legs_ += lamellar(rows, plates=8, step=.032, centre=axis, name='lam_thigh_' + s)

# ---- torso: lamellar coat, red sash and belt, crossed straps
NP = 18
coat = lamellar([torso_ring(rig, h, .07, NP * 3) for h in (1.44, 1.14, .84, .54, .24, -.06, -.34)], closed=True, plates=NP, step=.034, name='lam_torso')
sash = belt(rig, 'house', None, z=.47, a=1.00, d=.76, width=.40, name='sash', tone=.92)
belt(rig, 'leather', 'steel', z=.50, a=1.045, d=.80, width=.15)
strap(rig, (-34, .70), (95, -.50), 'leather', width=.15, pad=.19, name='strap_a')
strap(rig, (36, .70), (-95, -.50), 'leather', width=.12, pad=.20, name='strap_b', tone=.85)
thorn_whorl(look(rig.at('chest', (.02, -.98, .22)), rig.dir('chest', (0, -1, .12)), up=rig.dir('chest', (0, 0, 1))), r=.085, n=6)   # the badge where they cross
pouch(rig.F['pelvis'] @ T(-.80 * hu, -.62 * hu, .46 * hu) @ R(-38, 'Z'), (.21, .11, .21), clasp='steel')

# ---- arms: bare upper arms bound with a thorned leather band and a red wrap, thorned leather bracers
for s, t0 in (('L', .52), ('R', .41)):
    limb_plate(rig, 'uparm_' + s, t0, t0 + .13, pad=.024, mat='leather', rim='steel', seg=12, rows=2, rim_w=.22, name='armband_' + s)
    limb_thorns(rig, 'uparm_' + s, [(t0 + .065, a, .13) for a in (45, 100, 155)], pad=.03, lean=12, name='armband_thorn')
    limb_plate(rig, 'uparm_' + s, .68, .88, pad=.014, mat='house', seg=12, rows=3, name='armwrap_' + s, tone=.9)
    limb_plate(rig, 'forearm_' + s, .14, .93, pad=(.04, .032), mat='leather', rim='steel', flare0=.025, bulge=.008, rim_w=.09)
limb_thorns(rig, 'forearm_L', [(.26, 105, .17), (.48, 110, .20), (.70, 105, .15)], pad=.035, lean=25)
pts, away = wind_limb(rig, 'forearm_R', .18, .88, turns=2.4, pad=.062, a0=40)            # a briar wound round the axe arm
briar(pts, .026, every=.15, thorn_len=.11, away=away, seed=7, name='briar_arm')

# ---- head
thorn_helm(rig, scale=1.08)
thorn_crown(rig, scale=1.08, n=13, long=.56, short=.24)

# ---- cloth: scarf, ragged cloak streaming back, loincloth
scarf(rig, 'house', coils=3)
cl, CP = torn_cloak(rig, 'house', length=3.4, spread=1.12, wrap=104, folds=5, depth=.25, flare=.16, sweep=(.22, 1.12, .46),
                    over=bod + coat + sash + legs_, pad=.20, nv=12, ground=rig.ground, skew=.25, tone=(.93, .85, .85), margin=.09,
                    torn=dict(seed=6, tongues=8, notch=.09, vary=.20, tears=3, tear=.42, ends=.10))
thorn_ring(cl, (.5, .50), r=.28, n=6, mat='dark')                                 # the house device on its back
ctr = rig.at('chest', (0, 0, .2))
briar([p + (p - ctr).normalized() * .03 for p in CP[1][5:-5:3]], .034, every=.15, thorn_len=.15, away=ctr, seed=9, name='briar_collar', taper=1.0)
lc = loincloth(rig, -14, 30, 2.1, over=bod + coat + sash + legs_, folds=2.0, depth=.06, flare=.06, sweep=(.0, .25, 0), nv=9, cols=12, thick=0)
tear_hem(lc, torn_profile(13, seed=3, tongues=3, notch=.08, vary=.12, tears=1, tear=.30), keep=2)

# ---- shoulders
thorn_pauldron(rig, 'L', size=1.12, thorns=((12, 0, .62), (38, 75, .40), (40, -150, .46), (38, -15, .36), (50, 160, .30)), studs=9)
thorn_pauldron(rig, 'R', size=.95, lames=1, thorns=((12, 0, .50), (40, 170, .38), (40, 55, .32)), studs=8)

# ---- weapons
Ma = frame(GR, ax, x=V((.85, -.10, .45))) @ R(25, 'Z')     # the head's face shows from the front, the side, the back and above
reaver_axe(Ma, above=1.18, below=.50, head=.74, width=.62, spike=.34)
pts, away = wind_shaft(Ma, .16, .78, .06, turns=1.8)
briar(pts, .024, every=.15, thorn_len=.10, away=away, seed=4)
Mb = look(GL + fw * .16, fw, up=(0, 0, 1))
bk = buckler(Mb, r=.62, mat='house', rim='steel', spikes=7, hook=True)
set_mat(bk[-1], 'steel')
thorn_whorl(Mb @ T(0, -.125, 0), r=.27, n=7, length=.95, dish=.22, ring=False, boss=False, name='buckler_whorl')
tube([GL - V((0, 0, .17)), GL + V((0, 0, .17))], .07 * hu, 'dark', 6, name='buckler_grip')

# the whole figure is turned on its base so that the lunge runs along a diagonal: from the front and from the game's
# camera the long line from the back foot to the buckler is then seen partly from the side, not end on
TURN = 20
fixed = set(flat_list(base_))
place([o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in fixed], R(TURN, 'Z'))

# ---- brambles creeping over the base, in the two quarters the lunge leaves empty
g = rig.ground
for i, (pp, sd) in enumerate(((((-1.22, -.20), (-1.02, -.66), (-.66, -1.02), (-.20, -1.22), (.16, -1.22)), 11),
                              (((1.02, .66), (.66, 1.04), (.24, 1.22), (-.16, 1.24), (-.44, 1.16)), 12))):
    pts = [V((x, y, g + .035 + .09 * abs(math.sin(1.9 * k + i)))) for k, (x, y) in enumerate(pp)]
    briar(pts, .036, every=.17, thorn_len=.12, away=(0, 0, -3), seed=sd, name='bramble%d' % i, taper=.4, spin=55)

quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)))
print('TRIS', tri_count())
if 'tris' in sys.argv:
    import re, collections
    c = collections.Counter()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': c[re.sub(r'[\d.]+$', '', o.name).rstrip('_LR').rstrip('_')] += tri_count([o])
    print('BY PART', ', '.join('%s %d' % kv for kv in c.most_common()))
if not QUICK: finish('thorne-blade', 'blade')
