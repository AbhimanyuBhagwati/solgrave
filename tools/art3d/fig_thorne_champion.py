"""House Thorne, Champion: the Briar King. Massive and planted wide, one fist on a great barbed glaive stood on the
ground, a thorn-headed flail hanging from the other; a thorn crown rising like a hedge round the helm, heavy layered
shoulders with long thorns, lamellar coat to the knees, a long torn red cloak edged with thorns.
    blender -b -P tools/art3d/fig_thorne_champion.py [-- quick] [tris]   (quick: clay picture only; tris: triangles by part)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figx_thorne import *
QUICK = 'quick' in sys.argv

begin('thorne')
base_ = base('champion')
BUILD = 1.28
rig = Rig('champion', height=5.12, build=BUILD, shoulders=1.24, arms=1.10, legs=1.04)
rig.girth = BUILD                      # everything fitted round the torso follows the heavy build
hu = rig.hu
rig.stance(feet={'L': (.84, -.30, 26), 'R': (-.84, .24, -30)}, crouch=.10, yaw=4, lean=4)
rig.torso(spine=(3, 0, 0), chest=(4, 0, 3), neck=(0, 0, 0), head=(2, 0, 10))
print('TOP', rig.J['top'].z)

# the great glaive stands on the ground at his right, leaning out; the right fist holds it just below the shoulder
gd = V((-.17, .03, 1)).normalized()
butt = V((-1.28, -.86, rig.ground))
GR = butt + gd * ((3.95 - rig.ground) / gd.z)
rig.grip('R', GR, gd, r=.10, elbow=(-.35, .45, -1))
# the flail's haft low in the left fist, its head hanging on the chain
fa = V((.30, -.82, .42)).normalized()
GL = rig.J['shoulder_L'] + V((.42, -.42, -1.58))
rig.grip('L', GL, fa, r=.08, elbow=(.25, 1, -.1))

parts = body(rig, {'torso': 'house', 'hips': 'leather', 'thigh': 'leather', 'shin': 'leather', 'uparm': 'skin', 'forearm': 'skin', 'neck': 'dark'},
             hand_mat='leather')
bod = parts[:1]

# ---- legs: boots, blackened greaves with a row of thorns, knee cops with a thorn
boots(rig, mat='leather', sole='dark', top=.08, tone=.85)
legs_ = []
for s in 'LR':
    legs_.append(limb_plate(rig, 'shin_' + s, .09, .90, pad=(.06, .066), mat='dark', rim='steel', ridge=.06, rim_w=.08))
    legs_ += joint_cop(rig, 'knee_' + s, mat='dark', rim='steel', fan=False, size=1.08)
    legs_ += knee_thorn(rig, s, .42)
    legs_ += limb_thorns(rig, 'shin_' + s, [(.30, 0, .22), (.50, 0, .19), (.70, 0, .16)], pad=.07, lean=30)

# ---- the lamellar coat: torso and a skirt to the knees (open in front, where the red apron hangs)
NP = 20
coat = lamellar([torso_ring(rig, h, .07, NP * 3) for h in (1.44, 1.14, .84, .54, .24, -.06, -.34)], closed=True, plates=NP, step=.040, name='lam_torso')
skirt = lamellar_skirt(rig, az=(40, 320), h=-.30, pad=.13, length=2.25, bands=6, plates=21, over=bod, step=.042)
sash = belt(rig, 'house', None, z=.47, a=1.00, d=.76, width=.46, name='sash', tone=.92)
belt(rig, 'leather', None, z=.50, a=1.05, d=.81, width=.20)
thorn_whorl(look(rig.at('pelvis', (0, -(.81 * BUILD + .10), .50)), rig.dir('pelvis', (0, -1, 0)), up=rig.dir('pelvis', (0, 0, 1))), r=.15, n=7, name='buckle')
baldric(rig, (-40, 1.42), (100, .30), 'leather', width=.20, pad=.15, name='strap_a')
baldric(rig, (42, 1.42), (-100, .30), 'leather', width=.16, pad=.165, name='strap_b', tone=.85)

# ---- arms: bare upper arms bound with a band and a red wrap (no thorns there: the mantle lies over them), heavy
# thorned bracers
for s in 'LR':
    limb_plate(rig, 'uparm_' + s, .56, .68, pad=.026, mat='leather', rim='steel', seg=12, rows=2, rim_w=.22, name='armband_' + s)
    limb_plate(rig, 'uparm_' + s, .72, .90, pad=.016, mat='house', seg=12, rows=3, name='armwrap_' + s, tone=.9)
    limb_plate(rig, 'forearm_' + s, .12, .94, pad=(.05, .04), mat='leather', rim='steel', flare0=.03, bulge=.01, rim_w=.09)
limb_thorns(rig, 'forearm_R', [(.56, 165, .26), (.73, 172, .26), (.90, 165, .19)], pad=.045)   # outward, clear of the mantle that lies over the elbow
pts, away = wind_limb(rig, 'forearm_L', .20, .90, turns=2.4, pad=.075, a0=20)             # a briar wound round the flail arm
briar(pts, .032, every=.24, thorn_len=.14, away=away, seed=7, name='briar_arm', spin=40)

# ---- head: helm and the crown, a hedge of thorns round the brow
HS = 1.32
thorn_helm(rig, scale=HS)
thorn_crown(rig, scale=HS, n=17, long=1.00, short=.50, lean=30, back=1.12, front=.55, vines=3, vine_r=.065, jitter=.45, thick=.15,
            pattern=(1.0, .50, .78, .50))

# ---- cloth: cowl, the long torn cloak (thorns along its shoulder line and at its tatters, the house device on its
# back), and the apron
scarf(rig, 'house', coils=3, r=.20)
cl, CP = torn_cloak(rig, 'house', length=5.7, spread=1.42, wrap=94, folds=6, depth=.26, flare=.20, sweep=(.20, .28, 0), cols=44,
                    over=bod + coat + skirt + legs_, pad=.46, nv=13, ground=rig.ground, tone=(.93, .85, .85), margin=.10,
                    torn=dict(seed=9, tongues=9, notch=.07, vary=.14, tears=4, tear=.34, ends=.14))
row_thorns(CP[-1][1:-1], rig.J['pelvis'], length=.22, every=3, lift=-.9, name='hem_thorn')
# a second, shorter layer over the shoulders: the king's mantle, deeper red, fringed with thorns, with the house device
mt, MP = torn_cloak(rig, 'house', length=2.25, spread=1.46, wrap=92, folds=5, depth=.11, flare=.15, sweep=(.10, .14, 0), cols=36, seed=7,
                    over=[cl] + bod + coat, pad=.53, nv=6, tone=(.70, .60, .60), name='mantle',
                    torn=dict(seed=4, tongues=7, notch=.12, vary=.16, tears=2, tear=.36, ends=.10))
thorn_ring(mt, (.5, .56), r=.30, n=6, mat='dark')
row_thorns(MP[-1][1:-1], rig.at('chest', (0, 0, -1)), length=.20, every=3, lift=-.7, name='fringe_thorn', seed=6)
ctr = rig.at('chest', (0, 0, .2))
briar([p + (p - ctr).normalized() * .05 for p in MP[1][5:-5:3]], .065, every=.17, thorn_len=.30, away=ctr, seed=9, name='briar_collar', taper=1.0, spin=30)
ap = loincloth(rig, 0, 44, 3.1, over=bod + coat + skirt + legs_, folds=2.4, depth=.08, flare=.07, nv=10, cols=16, thick=0, pad=.24)
tear_hem(ap, torn_profile(17, seed=5, tongues=3, notch=.07, vary=.10, tears=1, tear=.26), keep=2)
thorn_ring(ap, (.5, .52), r=.20, n=6, mat='dark', name='apron_device')

# ---- shoulders: three caps one on another, long thorns
for s in 'LR':
    thorn_pauldron(rig, s, size=1.10, lames=2, tiers=3, studs=10, top_mat='dark', flat=.92,
                   thorns=((8, 0, 1.00), (40, 70, .74, 1), (42, -150, .78, 1), (40, -30, .60, 1), (56, 150, .52, 0), (58, 95, .50, 0), (58, 20, .46, 0)))

# ---- weapons
Mg = frame(GR, gd, x=V((-1, 0, 0)))
briar_glaive(Mg, above=1.18, below=(3.95 - rig.ground) / gd.z, head=1.9, width=.82, r=.068, barbs=3)
pts, away = wind_shaft(Mg, -2.6, .88, .092, turns=5.0)
briar(pts, .030, every=.19, thorn_len=.13, away=away, seed=4)
rag(Mg @ T(0, 0, .95), length=1.0, width=.34, sweep=(.06, .34, 0), seed=3, shift=.10)
Mf = frame(GL, fa, x=V((1, 0, 0)))
fl = flail(Mf, above=1.0, below=.26, chain_len=.95, ball_r=.33, spikes=12, metal='steel', spike_mat='bone', swing=tuple(Mf.to_3x3().inverted() @ V((.06, -.10, -1))))
set_mat(fl[1], 'steel')                                    # the kit's butt cap is always `trim`
set_mat(fl[2:4], 'steel')                                  # chain and ball in dark gunmetal: black iron is lost against the board
for o in fl[2:4]: o['tone'] = .42

# ---- brambles round his feet
g = rig.ground
for i, (pp, sd) in enumerate(((((-1.58, .30), (-1.50, .70), (-1.20, 1.12), (-.74, 1.42), (-.30, 1.56)), 11),
                              (((1.60, .10), (1.56, -.42), (1.30, -.92), (.90, -1.30), (.44, -1.52), (.02, -1.58)), 12),
                              (((-.50, -1.52), (-.10, -1.30), (.24, -1.22)), 13))):
    pts = [V((x, y, g + .04 + .10 * abs(math.sin(1.9 * k + i)))) for k, (x, y) in enumerate(pp)]
    briar(pts, .042, every=.19, thorn_len=.14, away=(0, 0, -3), seed=sd, name='bramble%d' % i, taper=.4, spin=55)

quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)))
print('TRIS', tri_count())
if 'tris' in sys.argv:
    import re, collections
    c = collections.Counter()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': c[re.sub(r'[\d.]+$', '', o.name).rstrip('_LR').rstrip('_')] += tri_count([o])
    print('BY PART', ', '.join('%s %d' % kv for kv in c.most_common()))
if not QUICK: finish('thorne-champion', 'champion')
