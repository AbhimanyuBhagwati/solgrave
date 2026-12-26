# Solar Colossus (eidolon): a towering armoured giant of weathered stone plate with a sun disc for a head.
#   /opt/homebrew/bin/blender -b -P tools/art3d/fig_solar_colossus.py            (add  -- quick  for a clay look only)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
QUICK = 'quick' in sys.argv

begin(eidolon=True)
base('eidolon')
rig = Rig('eidolon', height=6.95, build=1.34, shoulders=1.24, arms=1.20, legs=1.02, hands=1.55, feet=1.36)
hu = rig.hu; rig.girth = 1.30
rig.stance(feet={'L': (.70, -.40, 16), 'R': (-.74, .30, -30)}, crouch=.04, yaw=-8, lean=1)
rig.torso(spine=(2, 0, 3), chest=(-1, 0, 5), neck=(0, 0, 0), head=(0, 0, 0))

# the great mace rests head-down on the base at the giant's right; the right hand holds the top of its haft
foot = V((-1.72, -.70, rig.ground)); ax = V((-.10, .05, 1)).normalized()
G = foot + ax * 3.62
rig.grip('R', G, ax, r=.125, elbow=(-.9, .6, .1))
rig.arm('L', swing=(22, 16), bend=50, toward=(-.25, -1, .25))

PL = 'bone'                                    # sun-bleached stone plate
plate = dict(mat=PL, rim='trim')
parts = body(rig, {'all': 'dark'}, hand_mat=PL, headless=True)
arm_ = []
torso_armour = [cuirass(rig, PL, pad=.05, keel=.12), gorget(rig, PL, height=.26), plackart(rig, PL, pad=.10, tone=.9), plackart(rig, PL, pad=.10, back=True, half=70, point=.4, tone=.9)] + fauld(rig, lames=3, mat=PL, drop=.28, flare=.08, tone=.94)

def round_cop(joint, size=1.0):
    """A clean round cop over a knee or elbow: a shallow dome with a gold rim and a small sun at its centre."""
    kind, s = joint.split('_'); sg = 1 if s == 'L' else -1
    ba, bb = (('thigh_', 'shin_') if kind == 'knee' else ('uparm_', 'forearm_'))
    Fa, Fb = rig.F[ba + s].to_3x3(), rig.F[bb + s].to_3x3(); J = rig.J[joint]
    z = (Fa @ V((0, 0, 1)) + Fb @ V((0, 0, 1))).normalized()
    fr = Fa @ V((0, -1, 0)) + Fb @ V((0, -1, 0)); fr = (fr - z * fr.dot(z)).normalized()
    if kind == 'elbow': fr = -fr
    lat = Fa @ V((sg, 0, 0)); lat = (lat - z * lat.dot(z) - fr * lat.dot(fr)).normalized()
    r = sum(rig.radii[joint]) / 2 * size; rx, ry, rz = r * 1.06, r * 1.22, r * .90
    Md = Matrix((lat, z, fr)).transposed().to_4x4(); Md.translation = J + fr * (r * .34)
    out = [dome(Md, (rx, ry, rz), (0, 90), nu=16, nv=5, mat=PL, name='cop_' + joint, rim='trim', thick=.03, angle=180, tone=.96)]
    out += sunburst(look(J + fr * (r * .34 + rz + .005), fr, up=z), r * .25, 8, 1.9, 1.4, 'trim', thick=.02, name='cop_sun_' + joint,
                    surf=lambda x, y: rz * (1 - math.sqrt(max(0.0, 1 - (x / rx) ** 2 - (y / ry) ** 2))))
    return out

for s in 'LR':
    arm_ += pauldron(rig, s, size=1.34, lames=3, mat=PL, cap=.52)
    arm_.append(limb_plate(rig, 'uparm_' + s, .58, .92, pad=.05, tone=.92, **plate))
    arm_ += round_cop('elbow_' + s, 1.02)
    arm_.append(limb_plate(rig, 'forearm_' + s, .08, 1.0, pad=(.10, .10), bulge=.05, flare1=.10, flare0=.06, ridge=.05, **plate))
    arm_.append(limb_plate(rig, 'forearm_' + s, .30, .96, pad=(.17, .19), cover=190, face=100, bulge=.03, ridge=.06, rim_w=.16, tone=.9, name='guard_' + s, **plate))
    arm_.append(limb_plate(rig, 'thigh_' + s, .12, .86, pad=.07, ridge=.05, tone=.92, **plate))
    arm_.append(limb_plate(rig, 'thigh_' + s, .04, .50, pad=(.13, .18), cover=170, face=38, ridge=.05, rim_w=.16, tone=.9, name='tasset_' + s, **plate))
    arm_ += round_cop('knee_' + s, 1.0)
    arm_.append(limb_plate(rig, 'shin_' + s, .10, .94, pad=(.08, .07), bulge=.03, ridge=.07, flare1=.05, **plate))
    arm_.append(limb_plate(rig, 'shin_' + s, .16, .66, pad=(.16, .13), cover=200, face=0, ridge=.09, rim_w=.14, tone=.9, name='greave_' + s, **plate))
boots(rig, mat=PL, sole='dark', top=.2, tone=.9)
for s in 'LR':                                   # sabatons: a gold toe cap
    fs = rig.footspec[s]; fl = fs['len']; ah = fs['ah']; hw = .25 * hu * rig.feet
    dome(look(fs['ball'] + fs['fwd'] * (.02 * fl), fs['fwd']), (hw * 1.00, .29 * fl, ah * .66), (0, 90), az=(-90, 90), nu=10, nv=4, mat='trim',
         name='toecap_' + s, thick=.02, angle=180)

# ---- the sun disc that is its head, carried in a yoke that rises from the collar
C = rig.at('chest', (0, .08, 2.30)); Rd = 1.06 * hu
Md = rig.F['chest'].copy(); Md.translation = C; Md = Md @ R(-13, 'X')
for face in (0, 180):
    Mf = Md @ R(face, 'Z')
    sunburst(Mf @ T(0, -.02 * hu, 0), Rd, 16, 1.50, 1.25, 'house', thick=.07 * hu, name='rays', hole=.80, ray_w=.86, boss=False)
    sunburst(Mf @ T(0, -.115 * hu, 0), Rd * .46, 8, 1.62, 1.28, 'trim', thick=.035 * hu, name='face_sun', boss=False)
    lathe([(0.0, .20 * hu), (.07 * hu, .19 * hu), (.13 * hu, .14 * hu), (.15 * hu, .10 * hu)], 'glow', 10, 'core', Mf @ R(90, 'X'), cap0=False, cap1=False)
lathe([(0.0, -.10 * hu), (Rd * .45, -.115 * hu), (Rd * .80, -.085 * hu), (Rd * .84, -.03 * hu), (Rd * .84, .03 * hu), (Rd * .80, .085 * hu), (Rd * .45, .115 * hu), (0.0, .10 * hu)],
      'dark', 32, 'disc', Md @ R(90, 'X'), cap0=False, cap1=False, tone=1.6)
torus(Md @ R(90, 'X'), Rd * .86, .085 * hu, 'trim', 32, 8, 'disc_rim')
torus(Md @ R(90, 'X') @ R(180, 'Z') @ R(8, 'Z'), Rd * 1.07, .14 * hu, PL, 18, 8, 'yoke', arc=164)
tube([rig.at('chest', (0, .06, 1.00)), C + (Md.to_3x3() @ V((0, 0, -1))) * (Rd * 1.05)], [.50 * hu, .24 * hu], PL, 10, name='yoke_stem')

legs_ = [o for o in arm_ if any(k in o.name for k in ('thigh', 'knee', 'shin', 'tasset', 'greave'))]
tabard(rig, 'house', hem='trim', top_row=3, half=34, length=2.9, over=torso_armour + legs_ + parts[:1], dags=1, folds=2.2, depth=.12, flare=.10)
belt(rig, 'dark', z=.58, a=.99, d=.73, width=.26)
Mc = rig.F['chest'] @ T(0, -(.72 * 1.3 + .13) * hu, .46 * hu) @ R(-6, 'X')
lathe([(0.0, .02 * hu), (.36 * hu, .02 * hu), (.40 * hu, .06 * hu), (.44 * hu, .06 * hu), (.46 * hu, -.10 * hu)], 'trim', 20, 'medal_rim', Mc @ R(90, 'X'), cap0=False, cap1=False)
lathe([(0.0, .03 * hu), (.37 * hu, .03 * hu)], 'dark', 20, 'medal', Mc @ R(90, 'X'), cap0=False, cap1=False, tone=1.6)
sunburst(Mc @ T(0, -.035 * hu, 0), .17 * hu, 8, 1.95, 1.45, 'trim', thick=.03 * hu, name='chest_sun')
sunburst(rig.F['chest'] @ R(180, 'Z') @ T(0, -(.66 * 1.3 + .08) * hu, .42 * hu) @ R(-3, 'X'), .32 * hu, 12, 1.9, 1.45, 'trim', thick=.03 * hu, name='back_sun')

# ---- the mace: head on the ground, haft up to the hand
Mm = frame(foot, ax, x=rig.dir('chest', (1, 0, 0)))
hz = .62; top = (G - foot).length + .42                        # centre of the head above the ground; top of the haft
lathe([(.10, hz + .50), (.105, top * .6), (.10, top)], 'dark', 10, 'mace_haft', Mm, cap0=False, cap1=False, tone=1.4)
lathe([(.10, top - .02), (.16, top + .04), (.17, top + .14), (.10, top + .22), (0.0, top + .25)], 'trim', 10, 'mace_pommel', Mm, cap0=False)
for z in (hz + .62, hz + 1.5, top - .78):
    lathe([(.108, z - .07), (.145, z), (.108, z + .07)], 'trim', 10, 'mace_band', Mm, cap0=False, cap1=False)
lathe([(0.0, hz - .60), (.16, hz - .50), (.27, hz - .30), (.30, hz), (.27, hz + .30), (.16, hz + .52), (.10, hz + .60)], PL, 12, 'mace_core', Mm, cap1=False, tone=.85)
for k in range(8):
    prism([(.22, hz - .50), (.60, hz - .22), (.66, hz + .06), (.48, hz + .24), (.20, hz + .52)], .07, 'trim' if k % 2 == 0 else 'house', Mm @ R(k * 45 + 22.5, 'Z'), 'mace_flange', bev=.016)

quicklook(views=((0, 8), (-38, 14), (148, 14), (12, 45)))
print('TRIS', tri_count())
if not QUICK: finish('solar-colossus', 'eidolon')
