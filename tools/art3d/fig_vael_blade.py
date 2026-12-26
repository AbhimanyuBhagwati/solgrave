"""House Vael, Blade: a Sunforged knight in guard stance. Longsword, tall kite shield with a sunburst, closed helm
with a small sun-disc crest, short tabard.   blender -b -P tools/art3d/fig_vael_blade.py [-- quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
QUICK = 'quick' in sys.argv

begin('vael')
base('blade')
rig = Rig('blade', shoulders=1.04, legs=1.12)
rig.stance(feet={'L': (.44, -.50, 14), 'R': (-.48, .46, -44)}, crouch=.07, yaw=-18, lean=3)
rig.torso(spine=(3, 0, 6), chest=(3, 0, 8), neck=(2, 0, 0), head=(-2, 0, -10))
hu = rig.hu

# sword: held high on the right, blade up and a little forward
G = rig.at('chest', (-1.66, -.72, .0)); ax = V((-.20, -.34, 1)).normalized()
rig.grip('R', G, ax, r=.075, elbow=(-.6, .5, -.6))
# shield arm: upper arm down, forearm forward and inward, so the shield faces front-left
rig.arm('L', hand=rig.at('chest', (.80, -1.30, -.55)), elbow=(.9, .5, -.6))

parts = body(rig, {'all': 'dark'}, hand_mat='steel')
arm_ = []
steel = dict(mat='steel', rim='trim')
torso_armour = [cuirass(rig), gorget(rig)] + fauld(rig, lames=2)
for s in 'LR':
    arm_ += pauldron(rig, s, size=1.0)
    arm_.append(limb_plate(rig, 'uparm_' + s, .52, .90, pad=.04, **steel))
    arm_ += joint_cop(rig, 'elbow_' + s, size=.95)
    arm_.append(limb_plate(rig, 'forearm_' + s, .12, 1.0, pad=(.05, .05), bulge=.01, flare1=.045, **steel))
    arm_.append(limb_plate(rig, 'thigh_' + s, .30, .90, pad=.045, cover=250, face=10, ridge=.04, **steel))
    arm_ += joint_cop(rig, 'knee_' + s)
    arm_.append(limb_plate(rig, 'shin_' + s, .10, .93, pad=(.05, .04), ridge=.05, **steel))
boots(rig, mat='steel', sole='dark', top=.2)
helm(rig, scale=1.1, breaths=4)
crest_disc(rig, r=.30, scale=1.1)
legs_ = [o for o in arm_ if 'thigh' in o.name or 'knee' in o.name]
tab = tabard(rig, over=torso_armour + legs_ + parts[:1], length=1.45, dags=3, folds=2.6, depth=.10, flare=.14)
belt(rig, z=.60, a=.98, d=.72)
# the house device: a gold sun on a dark roundel, on the chest, the back and the shield
emblem(rig.F['chest'] @ T(0, -1.25 * hu, .38 * hu), 'disc', .53 * hu, 'house_dark', onto=tab[:1], name='chest_field')
sunburst(rig.F['chest'] @ T(0, -(.72 + .135) * hu, .38 * hu) @ R(-4, 'X'), .24 * hu, 10, 1.9, 1.45, 'trim', thick=.03 * hu, name='chest_sun')
emblem(rig.F['chest'] @ R(180, 'Z') @ T(0, -1.2 * hu, .42 * hu), 'disc', .56 * hu, 'house_dark', onto=tab[1:], name='back_field')
sunburst(rig.F['chest'] @ R(180, 'Z') @ T(0, -(.66 + .135) * hu, .42 * hu) @ R(-3, 'X'), .26 * hu, 10, 1.9, 1.45, 'trim', thick=.03 * hu, name='back_sun')
scabbard(rig, 'L')
pouch(rig.F['pelvis'] @ T(-.80 * hu, -.52 * hu, .52 * hu) @ R(-35, 'Z'), (.2, .11, .2))

sword(frame(G, ax, x=rig.dir('chest', (1, .25, 0))), length=2.45, width=.24, guard=.70, thick=.06)
# shield on the left forearm
el, wr = rig.J['elbow_L'], rig.J['wrist_L']; f = (wr - el).normalized()
n = f.cross(V((0, 0, 1))); n = n if n.y < 0 else -n; n = (n + V((0, 0, .08))).normalized()
Ms = look(mix(el, wr, .55) + n * (.17 * hu + .09), n, up=(0.05, .10, 1)) @ T(0, 0, -.08)
kite_shield(Ms, height=2.45, width=1.40, field='house_dark')
quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)))
print('TRIS', tri_count())
if not QUICK: finish('vael-blade', 'blade')
