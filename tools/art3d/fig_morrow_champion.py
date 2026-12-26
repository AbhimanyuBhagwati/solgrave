"""House Morrow, Champion: the Bell-Warden. Tall and gaunt, a crown of candles over a pale veil that frames a
silver mask, a dark shroud falling from the shoulders and trailing on the base, the great bell-staff planted beside
it and a hand bell in the other hand.   blender -b -P tools/art3d/fig_morrow_champion.py [-- quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figx_morrow import *
QUICK = 'quick' in sys.argv

begin('morrow')
base('champion')
LEG, NECK = .45, .28                                      # taller and longer in the leg than the Mourner, with a long neck
rig = long_legs(Rig('champion', height=4.99 * 7.5 / (7.5 + LEG + NECK), build=.84, shoulders=.94, arms=.80, legs=.90), LEG)
rig.p['head'] += NECK; rig.p['top'] += NECK
rig.stance(feet={'L': (.26, -.62, 10), 'R': (-.26, .02, -14)}, crouch=.05, shift=(0, .10), yaw=0, lean=1)   # upright, one foot set forward
rig.torso(spine=(1, 0, 2), chest=(0, 0, 2), neck=(0, 0, 0), head=(2, 0, 0))
hu = rig.hu; HS = 1.14; g = rig.ground

# the bell-staff stands on the base before the right foot; the right hand holds it at chest height, elbow out
SP = V((-1.04, -.66, g)); sax = V((-.03, .02, 1)).normalized()
GR = SP + sax * ((rig.J['shoulder_R'].z - .50 - SP.z) / sax.z)
rig.grip('R', GR, sax, r=.08, elbow=(-1, .6, -.6))
# the left hand holds a hand bell out from the body
GL = rig.at('chest', (1.28, -1.25, -1.05)); lax = V((.22, -.12, 1)).normalized()
rig.grip('L', GL, lax, r=.05, elbow=(1, .6, -.3))
print('TOP', rig.J['top'].z, 'GR', tuple(GR), 'SHOULDER', rig.J['shoulder_R'].z)

parts = body(rig, {'all': 'house_dark', 'uparm': 'house', 'forearm': 'cloth'}, hand_mat='cloth')
bod = parts[:1]
boots(rig, 'leather', sole='dark', top=.3, tone=.9)
for s_ in 'LR': wraps(rig, s_)

# layers: bright violet under-robe to the ground, dark violet coat belted at the waist, pale stole, bright sleeves and mantle
K, CIN = .88, .84
core = [without_arms(parts[0])] + stride_hull(rig, r=(.36, .28, .20), web=.6)
under = slim_robe(rig, 'house', hem='house_dark', inner='house_dark', over=core, length=4.70, top_row=3, pad=.04, k=K, cinch=CIN, folds=7, depth=.09,
                  flare=.035, name='under', seg=24, nv=12, lift=[(15, .03, 40)], reach=1.2, margin=.04, tone=.86, wear=.9)
coat = slim_robe(rig, 'house_dark', hem='trim', over=core + [under], length=4.05, top_row=8, k=K, cinch=CIN, folds=8, depth=.07, flare=.025,
                 name='coat', lift=[(15, .06, 45)], margin=.03, reach=1.2, wear=.9)
env = ridge_envelope(coat)
st = [stole(rig, 'cloth', width=.60, k=K, cinch=CIN, length=3.3, over=core + [env])]
drop(env, core)
sl = [bell_sleeve(rig, 'R', cuff='trim', r0=.27, r1=.50, hang=.95, t_end=.70, tone=.93, wear=.9),
      bell_sleeve(rig, 'L', cuff='trim', r0=.27, r1=.50, hang=.95, t_end=.88, tone=.93, wear=.9)]

# the shroud: a dark cloth from the shoulders (under the mantle) down the back, and on over the base as a train
zs = rig.J['shoulder_L'].z
LV = [(zs + .02, .36, 30), (zs - .45, .46, 26), (rig.J['pelvis'].z + .30, .52, 20), (rig.J['knee_R'].z, .68, 14), (g, .86, 8)]
shr = shroud(rig, bod + [coat, under], LV, end_y=1.60, mat='house_dark', inner='house', wear=.9)
SIG = rig.F['chest'] @ R(180, 'Z') @ T(0, -1.7 * hu, -1.0 * hu)                                  # the house's bell on the shroud
emblem(SIG, 'ring', .52 * hu, 'trim', onto=[shr], wrap=False, hole=.84, name='sigil_ring')
emblem(SIG, bell_outline(.30 * hu), mat='trim', onto=[shr], wrap=False, offset=.02, name='sigil')
man = yoke_mantle(rig, over=bod + [coat] + st + sl + [shr], rings=((.50, .50, .48), (.70, .53, .53), (.93, .57, .58), (1.14, .62, .64), (1.32, .67, .69)),
                  neck_z=1.14, back_point=.35, point=.55, wear=.9)
row_band(man, man['nrows'], 'house_dark', rows=(-3, -2))
band_ring(rig.F['chest'] @ T(0, .03 * hu, 1.15 * hu), .50 * hu, .49 * hu, [(-.012, -.02), (.034, -.012), (.044, .012), (0, .03), (-.03, .02)], 30, 'trim', 'collar')

# head: the mask on a long dark-wrapped neck, the pale veil hanging from the crown of candles
hb = ball(rig.at('head', (0, -.02, .26)), .43 * hu * HS, 'house_dark', 10, 6, scale=(.84, .96, 1.08), name='head', angle=180)
mourner_mask(rig, scale=HS, tilt=-6, tone=1.6, wear=.3)
hx, hy, cx, cy = rig.dir('head', (1, 0, 0)), rig.dir('head', (0, -1, 0)), rig.dir('chest', (1, 0, 0)), rig.dir('chest', (0, -1, 0))
wim = loft([ring(rig.at('head', (0, -.02, .10 * HS)), hx, hy, .37 * hu * HS, .42 * hu * HS, 12), ring(rig.at('head', (0, 0, -.34)), hx, hy, .27 * hu, .30 * hu, 12),
            ring(rig.J['neck'].lerp(rig.J['head'], .35), cx, cy, .24 * hu, .26 * hu, 12), ring(rig.J['neck'], cx, cy, .30 * hu, .30 * hu, 12),
            ring(rig.at('chest', (0, .03, 1.0)), cx, cy, .47 * hu, .47 * hu, 12)], 'house_dark', False, False, 'wimple', angle=180)
crown, CM = candle_crown(rig, z=.50, rx=.42, ry=.50, scale=HS, heights=(1.0, .60, .82, .50, .50, .82, .60), r=.062, flame_h=.24, band=.12)
cap = dome(CM, (.41 * hu * HS, .49 * hu * HS, .36 * hu * HS), polar=(0, 90), nu=16, nv=4, mat='cloth', name='veil_cap', angle=180)
vl = crown_veil(rig, CM @ T(0, 0, -.06 * hu * HS), .42 * hu * HS, .50 * hu * HS, over=[hb, wim, man],
                lengths=((0, 1.9), (.14, 1.95), (.30, 1.22), (.46, 1.22), (.70, 1.9), (1, 2.25)), flare=.06)

# rope cincture with small bells, a pouch, prayer beads on the staff hand
cloth_tree = bvh_of([coat] + st)
cord, on_belt = cord_belt(rig, a=.80, d=.60, r=.040, knot_az=-58, tree=cloth_tree, fit=cloth_tree)
pel = rig.J['pelvis']
def outward(p): d = V((p.x - pel.x, p.y - pel.y, 0)); return d.normalized()
for az, cl, rr in ((52, .16, .105), (68, .30, .085), (84, .21, .095)):
    pb = on_belt(az); hang_bell(cloth_tree, pb, outward(pb), r=rr, h=rr * 1.5, handle=None, cord_len=cl, name='belt_bell')
pp = on_belt(-104); pouch(look(hang_on(cloth_tree, pp, outward(pp), .075, drop=.03), outward(pp)), (.24, .13, .25))

# the great bell-staff and the hand bell
Jz = 5.42
stf, hi, jn = bell_staff(frame(GR, sax, x=V((1, 0, 0))), above=(Jz - GR.z) / sax.z, below=(GR.z - g) / sax.z, bands=(-.9, -.32, .34, .9),
                         iron='bone', arch_r=1.25)
for sg, ph in ((-1, 0.0), (1, 1.7)):
    ribbon(jn + V((sg * .07, -.05, -.16)), (sg * .22, -.05, -1), length=.80 + .12 * sg, width=.11, mat='house', out=(0, -1, 0), phase=ph, tone=.95)
bell(frame(GL - lax * .15, lax), r=.21, h=.31, handle=.28, name='hand_bell')
print('HIGH', tuple(hi))
for o, k in ((coat, 3), (under, 3), (man, 2), (vl, 3)): trim_lining(o, keep=k)

quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45), (180, 60)))
if 'head' in sys.argv:
    quicklook(os.path.join(HERE, '_scratch', 'morrow_champion_head.png'), views=((0, 5), (-50, 10), (120, 15), (12, 45)), span=2.6, target=tuple(rig.J['head'] + V((0, 0, 0))))
print('TRIS', tri_count())
if not QUICK: finish('morrow-champion', 'champion')
