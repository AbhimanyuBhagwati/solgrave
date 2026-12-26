"""House Ilex, Blade: a Wayfarer on the road. Mid-stride, leaning on the spear he carries as a walking staff, a
lantern lifted ahead to light the way; wide hat, cowl over the face, long travelling cloak, pack and bedroll.
    blender -b -P tools/art3d/fig_ilex_blade.py [-- quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
from figx_ilex import *
QUICK = 'quick' in sys.argv

begin('ilex')
base('blade')
rig = Rig('blade', shoulders=.97, legs=1.10, build=.94); rig.girth = .94
rig.stance(feet={'L': (.30, -.66, 6), 'R': (-.32, .70, -14, 40)}, crouch=.08, shift=(0, -.45), yaw=-12, lean=7)
rig.torso(spine=(4, 0, 6), chest=(2, 0, 8), neck=(0, 0, 0), head=(-6, 0, 22))
hu = rig.hu

# spear as a walking staff in the right hand: planted ahead of him, his weight on it
ax = V((.0, .15, 1)).normalized()                               # clear of the hat brim
butt = V((-.86, -1.00, rig.ground))
G = butt + ax * 2.50
rig.grip('R', G, ax, r=.065, elbow=(-.05, .5, -.85))
# lantern lifted forward and out in the left hand
LG = V((1.02, -1.22, 3.12)); lax = V((-.9, -.4, 0)).normalized()
rig.grip('L', LG, lax, r=.04, palm=(0, 0, -1), elbow=(.35, .3, -.9))
print('HEAD TOP %.2f' % rig.J['top'].z)
for k in ('pelvis', 'chest', 'shoulder_L', 'shoulder_R', 'elbow_L', 'elbow_R', 'wrist_L', 'wrist_R'): print('J', k, tuple(round(c, 2) for c in rig.J[k]))

# ---- body and clothes, from the skin outward
parts = body(rig, {'torso': 'house_dark', 'uparm': 'house_dark', 'neck': 'house_dark', 'forearm': 'cloth', 'legs': 'bone'}, hand_mat='leather')
legs = split_off(parts[0], ['bone'], 'legs', to='leather', tone=1.12)               # leather trousers
bt = boots(rig, 'leather', cuff=.03, top=.22, tone=.68)
pt = [puttees(rig, s_, seg=8, tone=(.96, .88, .74)) for s_ in 'LR']                         # leg wrappings
tunic = robe(rig, 'house_dark', hem='house', over=parts[:1] + [legs], length=1.22, top_row=7, folds=5, depth=.08, flare=.15, ground=False, pad=.11, nv=6)
sl = [limb_plate(rig, 'uparm_' + s, .80, .98, pad=(.022, .034), mat='house', seg=10, rows=3, name='cuff_' + s) for s in 'LR']     # tunic sleeves end in a teal band
br = [bracer(rig, s, t0=.40, pad=.04) for s in 'LR']
bl = belt(rig, 'leather', z=.58, a=1.0, d=.76, width=.26, tone=.8)
under = parts[:1] + [legs, tunic] + sl
rows = [(1.16, .46, .46, .40, (150, 150), 1.0), (1.10, .86, .58, .48, (112, 128), .9), (1.02, 1.18, .66, .48, (84, 112), .65),
        (.88, 1.36, .72, .46, (66, 104), .25), (.62, 1.40, .76, .42, (58, 100), .0)]       # thrown back off the lantern arm
ztop = rig.at('chest', (0, 0, rows[-1][0])).z; amp = .06
L = (ztop - rig.ground - .14) / (1 + amp) / hu
ck = wayfarer_cloak(rig, under + bl + br, length=L, dags=8, amp=amp, folds=4.5, depth=.17, gather=.2, flare=.10, sweep=(.10, .55, 0), ground=rig.ground,
                    hem='house_dark', nv=13, skew=.12, pad=.04, tone=.9, rows=rows, snap=True, grad=.42)
emblem(T(*rig.at('chest', (-.25, 1.6, -1.95))), holly_outline(1.05, .74, 3, .50, n=18), mat='house_dark', onto=ck, name='cloak_leaf')
emblem(T(*rig.at('chest', (-1.25, 1.2, -3.4))), [(-.11, -.09), (.115, -.105), (.125, .095), (-.10, .105)], mat='cloth', onto=ck, name='patch', tone=(.80, .74, .60))
mt = mantle(rig, under + [ck] + br, length=.70, dags=10, amp=.27, hem='house_dark', sharp=2.3, snap=True, pad=.05, margin=.035, flare=.05,
            rows=[(1.20, .46, .46, .42, 1.0), (1.15, .86, .60, .54, .9), (1.06, 1.14, .70, .60, .65), (.94, 1.27, .74, .62, .3)])

# ---- pack over the cloak, its straps crossing on the chest
bk = rig.dir('chest', (0, 1, 0))
pp = push_out(rig.at('chest', (0, .45, .12)), bk, bvh_of(ck, mt), margin=.0, snap=True)
Mp = rig.F['chest'] @ T(0, (rig.F['chest'].inverted() @ pp).y, .12 * hu)
pk = rucksack(Mp)
bv = bvh_of(under, ck, mt)
sa = fit_strap(rig, [(-.42, .86, .98), (-.62, .30, 1.42), (-.64, -.40, 1.28), (-.24, -.80, .62), (.36, -.76, -.05), (.84, -.40, -.56), (.92, -.05, -.70)], bv, name='strap_a')
sb = fit_strap(rig, [(.42, .86, .98), (.62, .30, 1.42), (.64, -.40, 1.28), (.24, -.80, .62), (-.36, -.76, -.05), (-.84, -.40, -.56), (-.92, -.05, -.70)], bv, name='strap_b', tone=.9)
bv2 = bvh_of(tunic, mt, sa, sb)
pb = push_out(rig.at('chest', (0, -.6, .30)), rig.dir('chest', (0, -1, 0)), bv2, margin=.012, snap=True)
torus(look(pb, rig.dir('chest', (0, -1, 0))) @ R(90, 'X'), .075, .022, 'trim', 12, 5, 'strap_ring')
Mb = lay_on(rig.at('chest', (0, -.5, .80)), rig.dir('chest', (0, -1, .3)), bvh_of(mt), margin=.016, up=rig.dir('chest', (0, 0, -1)))
holly(Mb @ T(0, 0, -.16), .32, .19, 'trim', name='brooch', curl=.04)

# ---- belt gear
pouch(rig.F['pelvis'] @ T(-.52 * hu, -.63 * hu, .52 * hu) @ R(-32, 'Z'), (.19, .10, .19))
knife(rig.F['pelvis'] @ T(.56 * hu, -.66 * hu, .62 * hu) @ R(28, 'Z') @ R(38, 'Y'), length=.40)

# ---- head: cowl over the head, a wrap over nose and mouth, the eyes a dark strip under the brim; scarf round the neck
head(rig, 'skin')
hood(rig, 'house_dark', pad=.055, peak=0, brim=.02, open_=52, cowl=False, name='coif')
Fn, Fh = rig.F['neck'], rig.F['head']
# the scarf is wound twice over the face: one wind over mouth and chin, the next over the nose, its edge running down across the cheek
fu = face_wrap(rig, 'house', top=.04, bottom=-.42, pad=.045, side_pad=.095, roll=False, fr=(.34, .68, 1.0), n=14, nose=.03, name='face_wind', tone=.78)
fw = face_wrap(rig, 'house', top=.17, bottom=-.10, slope=.13, lip=.03, pad=.078, side_pad=.128, fr=(.16, .40, .66, .88, 1.0), n=14, edge='house_dark',
               tone=.96, nose=.12)
for sx in (-1, 1):                                              # eyes in the shadow of the brim
    box((.13 * hu, .05 * hu, .034 * hu), 'dark', Fh @ T(sx * .155 * hu, -.435 * hu, .30 * hu) @ R(sx * -8, 'Y') @ R(sx * 6, 'Z'), 'eye')
sc = wrap_ring(Fn @ T(0, .02 * hu, .08 * hu) @ R(8, 'X'), .62 * hu, .58 * hu, .16 * hu, .135 * hu, back=.56 * hu, seed=2, lump=.07, ridge=.09, name='scarf', tone=(1.06, 1.0, .90))
bandana_point(rig, [sc, fw, fu], length=.36, half=44, tone=.92)
# the knot behind the right shoulder and the two ends flying from it
S0 = rig.at('neck', (-.42, .42, .10)); so = rig.dir('neck', (-.62, .78, 0)); st = V((so.y, -so.x, 0))
ball(S0, .17 * hu, 'cloth', 8, 5, scale=(1, .8, .9), name='scarf_knot', tone=.92)
for k, (L_, w, sw, sd) in enumerate(((1.75, .30, (-.10, .30, 0), 3), (1.05, .25, (-.20, .18, 0), 7))):
    row = [S0 + st * (w * hu * (i / 3 - .5)) + so * (.02 * k) + V((0, 0, -.03)) for i in range(4)]
    drape(row, L_ * hu, 'cloth', out=so, folds=1.3, depth=.035, flare=.10, sweep=sw, over=[ck, mt] + pk, margin=.03 + .03 * k, thick=.022, ragged=.35, seed=sd,
          nv=8, cols=6, name='scarf_end%d' % k, tone=.95 - .06 * k, grad=.1)
_, Mh = wayfarer_hat(rig, 'leather', 'house', brim=1.20, z=.64, tilt=(-5, -4))
a = math.radians(50); o_ = Mh.to_3x3() @ V((math.sin(a), -math.cos(a), 0))
holly_sprig(look(Mh @ (V((.535 * math.sin(a), -.565 * math.cos(a), .16)) * hu), o_, up=Mh.to_3x3() @ V((0, 0, 1))) @ R(-14, 'Y'), .32, name='hat_sprig', lobes=3)

# ---- in the hands
sp = leaf_spear(frame(G, ax, x=(1, 0, 0)), above=1.98, below=2.41, head=.76, width=.32, r=.048, pennon=(-.10, .52, 0))
trail_lantern(frame(LG, (0, 0, 1), x=lax), size=.38, chain_len=.08, swing=-6)
print('SPEAR TOP %.2f' % max((o.matrix_world @ v.co).z for o in flat_list(sp) for v in o.data.vertices))
if 'back' in sys.argv: quicklook(views=((180, 10), (150, 30), (215, 10), (180, 55)), size=(560, 750))
elif 'up' in sys.argv: quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)), size=(560, 750), span=2.6, target=(0, -.1, 3.2))
elif 'low' in sys.argv: quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)), size=(560, 750), span=2.6, target=(0, 0, 1.4))
else: quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)), size=(560, 750))
print('TRIS', tri_count())
if 'count' in sys.argv:
    import collections; cnt = collections.Counter()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': cnt[o.name.split('.')[0].rstrip('0123456789_LR')] += tri_count([o])
    for k, v in cnt.most_common(40): print('  %5d %s' % (v, k))
if not QUICK: finish('ilex-blade', 'blade')
