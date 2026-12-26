"""House Morrow, Blade: a hooded Mourner striding with a long war scythe carried across the body in both hands,
a hand bell at the rope belt.   blender -b -P tools/art3d/fig_morrow_blade.py [-- quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figx_morrow import *
QUICK = 'quick' in sys.argv

begin('morrow')
base('blade')
LEG = .30                                                 # a gaunt, long-legged build
rig = long_legs(Rig('blade', height=3.92 * 7.5 / (7.5 + LEG), build=.84, shoulders=.92, arms=.80, legs=.90), LEG)
rig.stance(feet={'L': (.30, -.78, 12), 'R': (-.24, .55, 4, 42)}, crouch=.16, shift=(.06, -.30), yaw=12, lean=5)
rig.torso(spine=(3, 0, -4), chest=(3, 0, -5), neck=(-2, 0, 0), head=(4, 0, -4))
hu = rig.hu; HS = 1.04

# war scythe carried at the port, held off the body: right hand low before the right hip, left hand high before the
# left shoulder, both elbows out
GR = rig.at('chest', (-.47, -1.26, -1.50)); GL = rig.at('chest', (.47, -1.18, .52))
ax = (GL - GR).normalized()
rig.grip('R', GR, ax, r=.075, elbow=(-1, .6, -.1))
rig.grip('L', GL, ax, r=.075, elbow=(1, -.1, -.6))
print('TOP', rig.J['top'].z, 'AX', tuple(ax), 'SPACING', (GL - GR).length)

parts = body(rig, {'all': 'house_dark', 'uparm': 'house', 'forearm': 'cloth'}, hand_mat='cloth')
bod = parts[:1]
boots(rig, 'leather', sole='dark', top=.3, tone=.9)
for s_ in 'LR': wraps(rig, s_)

# three values in layers: bright violet (hood, mantle, sleeves, under-robe), dark violet (the belted coat), pale linen (stole)
K, CIN = .88, .84                                         # garments scaled to the gaunt torso and pulled in at the belt
SW = V((-.05, .20, 0))                                    # the stride drags the hems back
core = [without_arms(parts[0])] + stride_hull(rig, r=(.36, .28, .20), web=.6)   # skirts lie on the torso and are stretched over the striding legs
under = slim_robe(rig, 'house', hem='house_dark', inner='house_dark', over=core, length=3.95, top_row=3, pad=.04, k=K, cinch=CIN, folds=6, depth=.06,
                  flare=.02, sweep=SW, name='under', seg=24, nv=11, lift=[(20, .09, 40), (190, .05, 50)], reach=1.2, margin=.04, tone=.86, wear=.9)
coat = slim_robe(rig, 'house_dark', hem='trim', over=core + [under], length=3.0, top_row=8, k=K, cinch=CIN, folds=7, depth=.06, flare=.02,
                 sweep=SW * .7, name='coat', lift=[(20, .13, 45)], margin=.03, reach=1.2, wear=.9)
env = ridge_envelope(coat)                               # the stole lies on the coat's folds, not in them
ST = dict(k=K, cinch=CIN, length=2.65, over=core + [env], sweep=SW * .4)
st = [stole(rig, 'cloth', width=.58, **ST), stole(rig, 'cloth', width=.64, back=True, **ST)]
drop(env, core)
sl = [bell_sleeve(rig, 'R', cuff='trim', r0=.26, r1=.42, hang=.60, t_end=.88, tone=.93, wear=.9),
      bell_sleeve(rig, 'L', cuff='trim', r0=.26, r1=.42, hang=.62, t_end=.68, tone=.93, wear=.9)]
ball(rig.at('head', (0, -.02, .26)), .43 * hu * HS, 'house_dark', 8, 5, scale=(.84, .96, 1.08), name='head', angle=180)     # only a shadow behind the mask
oval_mask(rig, scale=HS, w=.37, h=.53, y=-.37, tilt=-9, tone=1.5)
HOOD = [(0.0, -.50, .17, .44, .62, .52), (.16, -.34, .17, .55, .72, .58), (.36, -.06, .19, .62, .80, .62), (.54, .24, .20, .58, .74, .60),
        (.70, .43, .10, .49, .60, .48), (.82, .53, -.04, .38, .44, .34), (.91, .57, -.18, .25, .28, .20), (.97, .57, -.31, .12, .13, .09),
        (1.0, .55, -.40, .03, .03, .03)]                    # (v, y, z, half-width, height above, depth below) from the mouth to the tip
hd = deep_hood(rig, scale=HS, mouth_tilt=.20, ctrl=HOOD, wear=.9)
man = yoke_mantle(rig, over=bod + [coat] + st + sl, rings=((.47, .47, .46), (.70, .52, .52), (.93, .57, .58), (1.14, .62, .64), (1.32, .67, .69)), back_point=1.05, wear=.9)
SIG = rig.F['chest'] @ R(180, 'Z') @ T(0, -1.3 * hu, .12 * hu)                                  # the house's bell on the back of the cowl
emblem(SIG, 'disc', .36 * hu, 'house_dark', onto=[man], wrap=False, name='sigil_field')
emblem(SIG, bell_outline(.22 * hu), mat='trim', onto=[man], wrap=False, offset=.03, name='sigil')
bk = rig.dir('chest', (0, 1, 0)); tp = V(hd['tip']) + V((0, 0, -.02))          # a small gold drop on the point of the hood, lying on the mantle
hit = bvh_of([man, hd]).ray_cast(tp + bk * 1.5, -bk, 1.5)[0]
tp = (hit if hit is not None else tp) + bk * .03
ball(tp, .036, 'trim', 8, 5, name='hood_bead', angle=180); cone(T(tp + V((0, 0, -.02))) @ R(180, 'X'), .032, .15, 'trim', 7, 'hood_tassel', tone=.85)

# rope cincture; the hand bell of the house at the left hip, a pouch and a small bell behind, prayer beads round the right wrist
cloth_tree = bvh_of([coat] + st)
cord, on_belt = cord_belt(rig, a=.80, d=.60, r=.042, knot_az=112, tree=cloth_tree, fit=cloth_tree)
pel = rig.J['pelvis']
def outward(p): d = V((p.x - pel.x, p.y - pel.y, 0)); return d.normalized()
pb = on_belt(48); hang_bell(cloth_tree, pb, outward(pb), r=.19, h=.28, handle=.20)
pp = on_belt(-140); pouch(look(hang_on(cloth_tree, pp, outward(pp), .075, drop=.03), outward(pp)), (.24, .13, .25))
p2 = on_belt(-108); hang_bell(cloth_tree, p2, outward(p2), r=.10, h=.15, handle=None, cord_len=.20, name='bell2')
wrist_beads(rig, 'R', tree=bvh_of([coat, under] + st + sl), outward=(-.3, -1, 0))

scy, tip = war_scythe(frame(GR, ax, x=V((1, -.5, -.35))), above=(GL - GR).length + .95, below=.95, blade_len=1.68, curve=40,
                      bands=(-.50, (GL - GR).length + .34))
print('TIP', tuple(tip))
for o, k in ((coat, 3), (under, 3), (man, 2)): trim_lining(o, keep=k)

quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45), (180, 60)))
if 'head' in sys.argv:
    quicklook(os.path.join(HERE, '_scratch', 'morrow_blade_head.png'), views=((0, 5), (-50, 10), (120, 15), (12, 45)), span=2.2, target=tuple(rig.J['head'] + V((0, 0, -.2))))
print('TRIS', tri_count())
if not QUICK: finish('morrow-blade', 'blade')
