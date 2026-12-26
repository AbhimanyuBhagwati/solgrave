"""House Vael, Champion: the Sun-Marshal. Great two-handed sword carried across the body, a radiant sun disc
rising behind the helm, layered pauldrons, long cape and tabard.   blender -b -P tools/art3d/fig_vael_champion.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
QUICK = 'quick' in sys.argv

begin('vael')
base('champion')
rig = Rig('champion', shoulders=1.08, legs=1.08, build=1.05)
rig.stance(feet={'L': (.50, -.62, 10), 'R': (-.56, .52, -36)}, crouch=.06, yaw=-10, lean=2)
rig.torso(spine=(2, 0, 4), chest=(-2, 0, 6), neck=(0, 0, 0), head=(-3, 0, 8))
hu = rig.hu

# greatsword carried across the body: hands low on the right, blade rising to the left
ax = V((.60, -.30, .74)).normalized()
G1 = rig.at('chest', (-.55, -1.30, -.95)); G2 = G1 - ax * (.62 * hu)
rig.grip('R', G1, ax, r=.085, elbow=(-.9, .3, -.3))
rig.grip('L', G2, ax, r=.085, elbow=(.8, .4, -.5))

parts = body(rig, {'all': 'dark'}, hand_mat='steel')
arm_ = []
steel = dict(mat='steel', rim='trim')
torso_armour = [cuirass(rig), gorget(rig, height=.40)] + fauld(rig, lames=3)
for s in 'LR':
    arm_ += pauldron(rig, s, size=1.22, lames=4, cap=.5)
    arm_.append(limb_plate(rig, 'uparm_' + s, .60, .90, pad=.05, **steel))
    arm_ += joint_cop(rig, 'elbow_' + s, size=1.0)
    arm_.append(limb_plate(rig, 'forearm_' + s, .12, 1.0, pad=(.06, .06), bulge=.012, flare1=.06, **steel))
    arm_.append(limb_plate(rig, 'thigh_' + s, .30, .90, pad=.055, cover=250, face=10, ridge=.04, **steel))
    arm_ += joint_cop(rig, 'knee_' + s, size=1.05)
    arm_.append(limb_plate(rig, 'shin_' + s, .10, .93, pad=(.06, .05), ridge=.05, **steel))
boots(rig, mat='steel', sole='dark', top=.2)
helm(rig, scale=1.15, comb=.16, breaths=5)
legs_ = [o for o in arm_ if 'thigh' in o.name or 'knee' in o.name or 'shin' in o.name]
tab = tabard(rig, over=torso_armour + legs_ + parts[:1], length=2.5, dags=3, folds=2.6, depth=.13, flare=.12, hem='trim')
belt(rig, z=.60, a=.99, d=.73, width=.2)
emblem(rig.F['chest'] @ T(0, -1.25 * hu, .38 * hu), 'disc', .57 * hu, 'house_dark', onto=tab[:1], name='chest_field')
sunburst(rig.F['chest'] @ T(0, -(.72 + .14) * hu, .38 * hu) @ R(-4, 'X'), .26 * hu, 12, 1.9, 1.45, 'trim', thick=.03 * hu, name='chest_sun')

# the radiant disc behind the helm
Mh = rig.F["chest"] @ T(0, .90 * hu, 1.80 * hu) @ R(4, "X")
sunburst(Mh, .98 * hu, 12, 1.78, 1.36, 'trim', thick=.05 * hu, name='halo', hole=.74, ray_w=.80)
sunburst(Mh @ R(180, 'Z'), .98 * hu, 12, 1.78, 1.36, 'trim', thick=.05 * hu, name='halo_b', hole=.74, ray_w=.80)
lathe([(.76 * hu, -.012 * hu), (.76 * hu, .012 * hu)], 'house', 24, 'halo_disc', Mh @ R(90, 'X'), tone=.92)
tube([rig.at('chest', (0, .56, .66)), rig.at('chest', (0, .90, 1.06))], [.17 * hu, .11 * hu], 'trim', 8, name='halo_mount')
sunburst(Mh @ R(180, 'Z') @ T(0, -.02 * hu, 0), .26 * hu, 12, 1.9, 1.4, 'trim', thick=.03 * hu, name='halo_boss')

cape = cloak(rig, over=torso_armour + legs_ + parts[:1], length=5.3, wrap=96, folds=6, depth=.24, flare=.24, sweep=(.55, .25, 0), ground=rig.ground, pad=.30,
             hem='house_dark', nv=14)
# the house device painted on the back of the cape: it follows the folds
emblem(None, 'disc', 1.22 * hu, 'house_dark', onto=cape, at=(.5, .36), name='cape_field')
emblem(None, 'sun', .54 * hu, 'trim', onto=cape, at=(.5, .36), offset=.03, name='cape_sun', long=2.0, short=1.5)

sword(frame(G1 - ax * (.31 * hu), ax, x=rig.dir('chest', (.25, -1, 0))), length=3.5, width=.50, grip=1.05, guard=1.15, thick=.09, pommel=.12)
quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)))
print('TRIS', tri_count())
if not QUICK: finish('vael-champion', 'champion')
