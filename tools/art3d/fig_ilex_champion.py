"""House Ilex, Champion: the Pathwarden. Tall and hooded, a great staff topped by an astrolabe ring planted beside
him, a hawk on the gloved fist, a leaf-dagged mantle and a long cloak.   blender -b -P tools/art3d/fig_ilex_champion.py [-- quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figx_ilex import *
QUICK = 'quick' in sys.argv

begin('ilex')
base('champion')
rig = Rig('champion', shoulders=.97, legs=1.08, build=.94); rig.girth = .94
rig.stance(feet={'L': (.38, -.46, 18), 'R': (-.40, .22, -18)}, crouch=.02, shift=(-.10, .02), yaw=-4, lean=0)
rig.torso(spine=(0, 0, 3), chest=(-2, 0, 4), neck=(0, 0, 0), head=(-3, 0, 10))
hu = rig.hu

# the great staff: planted at the right, almost upright; the hand holds it at chest height
sax = V((-.05, -.02, 1)).normalized()
butt = V((-1.12, -.50, rig.ground))
G = butt + sax * 3.72
rig.grip('R', G, sax, r=.075, elbow=(-.3, .4, -.85))
# the hawk's arm: forearm level, pointing forward and out; the fist closed with the thumb on top
FG = V((1.62, -.82, 3.54))
rig.grip('L', FG, (0, 0, 1), r=.05, elbow=(.15, .4, -.9))
print('HEAD TOP %.2f' % rig.J['top'].z)
for k in ('pelvis', 'chest', 'shoulder_L', 'shoulder_R', 'elbow_L', 'elbow_R', 'wrist_L', 'wrist_R'): print('J', k, tuple(round(c, 2) for c in rig.J[k]))

# ---- body, legs, boots
parts = body(rig, {'torso': 'house_dark', 'uparm': 'house_dark', 'neck': 'cloth', 'forearm': 'house_dark', 'legs': 'bone'}, hand_mat='leather')
legs = split_off(parts[0], ['bone'], 'legs', to='leather', tone=1.12)
bt = boots(rig, 'leather', cuff=.06, top=.62, tone=.66)
for s_ in 'LR': garter(rig, s_, tone=.9)

# ---- the long coat (open down the front), sash and belt
coat = long_coat(rig, parts[:1] + [legs], length=2.3, folds=6, depth=.09, flare=.10, pad=.10)
sash = belt(rig, 'house', buckle=None, z=.58, a=.99, d=.74, width=.50, name='sash', tone=.92)
bl = belt(rig, 'leather', z=.58, a=1.02, d=.77, width=.20, tone=.8)
se = sash_ends(rig, parts[:1] + [legs, coat], az=36, z=.36, a=1.0, d=.77)
br = bracer(rig, 'R', t0=.64, pad=.045)
gl = falcon_glove(rig, 'L')
under = parts[:1] + [legs, coat]

# ---- cloak to the ground, mantle, and the hood's own dagged cape
rows = [(1.16, .46, .46, .40, 150, 1.0), (1.10, .86, .58, .48, 128, .9), (1.02, 1.18, .66, .48, 112, .65),
        (.88, 1.36, .72, .46, 100, .25), (.62, 1.40, .76, .42, 94, .0)]
ztop = rig.at('chest', (0, 0, rows[-1][0])).z; amp = .045
L = (ztop - rig.ground - .05) / (1 + amp) / hu
ck = wayfarer_cloak(rig, under + sash + bl + br + gl[:2], length=L, dags=9, amp=amp, folds=5, depth=.18, gather=.2, flare=.08, sweep=(.05, .16, 0), ground=rig.ground,
                    hem='house_dark', nv=14, skew=.08, pad=.04, tone=.9, rows=rows, snap=True, margin=.08)
emblem(None, holly_outline(1.80, 1.16, 3, .55, n=18), mat='house_dark', onto=ck, at=(.5, .49), name='cloak_leaf')
emblem(None, star_outline(.36, 4, inner=.40, minor=0, tall=1.3), mat='trim', onto=ck, at=(.5, .49), offset=.03, name='cloak_star')
m1 = mantle(rig, under + [ck] + br + gl[:2], length=.80, dags=10, amp=.24, hem='house_dark', sharp=2.2, snap=True, name='mantle', tone=.94, pad=.05,
            rows=[(1.20, .46, .46, .42, 1.0), (1.15, .86, .60, .54, .9), (1.06, 1.20, .70, .60, .65), (.92, 1.40, .76, .64, .3)],
            flare=.04, depth=.04, margin=.035)
m2 = mantle(rig, under + [ck, m1], length=.32, dags=8, amp=.36, hem='trim', sharp=2.0, phase=.5, snap=True, pad=.04, name='hood_cape',
            rows=[(1.26, .40, .40, .36, 1.0), (1.22, .68, .54, .48, .9), (1.15, .92, .62, .54, .7)], flare=.45, folds=4, depth=.03, nv=4, margin=.03)

# ---- head: leaf hood, leaf mask, scarf over the lower face
head(rig, 'dark')
hd = leaf_hood(rig)
leaf_mask(rig)
face_wrap(rig, 'cloth', top=.15, tone=(1.12, 1.05, .93))
Fn, Fh = rig.F['neck'], rig.F['head']
wrap_ring(Fn @ T(0, .02 * hu, .14 * hu) @ R(7, 'X'), .62 * hu, .58 * hu, .19 * hu, .15 * hu, back=.56 * hu, seed=2, name='scarf_a', tone=(1.06, 1.0, .90))

# ---- brooch
pc = push_out(rig.at('chest', (0, -.80, 1.00)), rig.dir('chest', (0, -1, .45)), bvh_of(m2, m1), margin=.014, snap=True)
holly(look(pc, rig.dir('chest', (0, -1, .45)), up=rig.dir('chest', (0, 0, -1))) @ T(0, 0, -.14), .38, .23, 'trim', name='brooch', curl=.05)

# ---- belt gear
pouch(rig.F['pelvis'] @ T(-.56 * hu, -.66 * hu, .50 * hu) @ R(-34, 'Z'), (.22, .11, .22))
knife(rig.F['pelvis'] @ T(-.80 * hu, -.50 * hu, .66 * hu) @ R(-58, 'Z') @ R(-24, 'Y'), length=.46)
map_case(rig.F['pelvis'] @ T(.98 * hu, -.16 * hu, .16 * hu) @ R(78, 'Z') @ R(14, 'X') @ R(8, 'Y'), length=.80, r=.085)

# ---- staff and hawk
st = astrolabe_staff(frame(G, sax, x=(1, 0, 0)), above=2.10, below=3.63, ribbons=(.10, .50, 0))
hl = parts[1]; top = max((o.matrix_world @ v.co).z for o in flat_list(hl) for v in o.data.vertices)
fd = (rig.J['wrist_L'] - rig.J['elbow_L']); fd.z = 0; fd.normalize()
Hp = V((FG.x, FG.y, top - .012)) - fd * .03
Mhawk = look(Hp, V((-.30, -.95, 0)).normalized()) @ R(8, 'X')
hs = 1.12
hawk(Mhawk, hs, turn=68, pitch=4)
jm = V((FG.x, FG.y, top)) + V((-.03, -.13, -.17)); je = jm + V((.03, -.03, -.34))          # jesses: down past the knuckles, ends hanging
for k, sx in enumerate((-1, 1)):
    a_ = Mhawk @ V((sx * .064 * hs, -.010 * hs, .055 * hs)); e_ = je + V((sx * .045, 0, .03 * k))
    tube(spline([a_, a_ + V((0, -.06, -.02)), jm + V((sx * .025, 0, .07)), jm, e_], 10), .011, 'house', 5, name='jess', angle=180)
    ball(e_, .022, 'trim', 6, 4, name='jess_bead')
print('STAFF TOP %.2f' % max((o.matrix_world @ v.co).z for o in flat_list(st) for v in o.data.vertices))

if 'back' in sys.argv: quicklook(views=((180, 10), (150, 30), (215, 10), (180, 55)), size=(560, 750))
elif 'up' in sys.argv: quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)), size=(560, 750), span=3.4, target=(0, -.1, 4.3))
elif 'low' in sys.argv: quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)), size=(560, 750), span=3.4, target=(0, 0, 1.8))
else: quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)), size=(560, 750))
print('TRIS', tri_count())
if not QUICK: finish('ilex-champion', 'champion')
