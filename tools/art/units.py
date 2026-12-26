"""Unit miniatures. blender -b -P units.py -- [house|all] [blade|champion|eidolon|all] [samples] [board|hero|both]

board: assets/units/{house}-{kind}.png, 512 px, seen by the board's own camera angle (orthographic, asin(.66) = 41.30 deg
       above the horizon), plus assets/units/anchors.json (where each kind stands in its picture, and its scale).
hero:  assets/units/{house}-{kind}-hero.png, 640 px, almost from the front (16 deg up, swung 20 deg), for the battle
       screen, plus assets/units/anchors-hero.json (same shape).
The frame of a kind is fitted once, to all four houses together, so one anchor per kind is true for every house."""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from bpy_extras.object_utils import world_to_camera_view

def mats(house):
    c = lin(HOUSES[house]); m = {}
    m['c'] = c; k = max(c); d = tuple(.62 * (x / k) ** 1.25 for x in c)   # d: deeper pigment, the tone curve lightens it back
    m['stone'] = stone(); m['pale'] = stone('slate', (.075, .070, .095), .6)
    m['gold'] = metal(); m['steel'] = metal('steel', (.80, .80, .86), .24)
    m['black'] = stone('obsidian', (.012, .010, .018), .18, bump=.05)
    m['cloth'] = paint('cloth', d, .6, .05, 0, 1.6, .22)
    m['cloth2'] = paint('hood', d, .55, .07, .5, 1.7, .45)
    m['rim'] = paint('rim', d, .4, .22, -2, -1, 1)
    m['glow'] = glow('glow', tuple(.04 + .96 * x for x in d), 6)
    m['lamp'] = glow('lamp', (1, .72, .34), 11)
    m['crys'] = crystal_mat('crys', d, 1.25)
    m['core'] = crystal_mat('core', d, 4.2)
    m['edge'] = glow('edge', tuple(.06 + .94 * x for x in d), 2.6)
    return m

def base(m, r, ticks):
    """Round plinth: obsidian foot, house-colour rim, gold ring, slate top."""
    with Group() as g:
        lathe([(r * 1.0, -.30), (r * 1.04, -.27), (r * 1.04, -.22)], m['black'], 72)
        lathe([(r * 1.02, -.24), (r * 1.02, -.07), (r * .98, -.03)], m['rim'], 72, smooth=False)
        lathe([(r * .985, -.06), (r * .97, .0), (r * .90, .0)], m['gold'], 72)
        lathe([(r * .90, -.05), (r * .895, .012), (.01, .012)], m['stone'], 72)
    for o in g.objs: o['plinth'] = 1                         # measured for anchors.json
    for i in range(ticks):                                   # gold studs breaking up the rim
        a = TAU * (i + .5) / ticks
        o = mesh('stud', *_box(.045, .05, .10), m['gold'], M=T(math.cos(a) * r * 1.02, math.sin(a) * r * 1.02, -.15) @ R(math.degrees(a), 'Z'))
    rnd = random.Random(4)
    for i in range(9):
        a = rnd.uniform(0, TAU); q = rnd.uniform(.62, .82) * r
        ico(rnd.uniform(.03, .065), m['pale'], 1, (q * math.cos(a), q * math.sin(a), .02), jitter=.25, seed=i)

def _box(x, y, z):
    v = [(a * x, b * y, c * z) for a in (-.5, .5) for b in (-.5, .5) for c in (-.5, .5)]
    return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

def hood(m, z, s=1.0, crown=False):
    """Pointed cowl with a dark face and two lit eyes, looking a little upward at the player."""
    with Group() as g:
        def w(x, y, zz, t):                                  # peak droops backward
            return (x, y + .30 * max(0, t - .5) ** 1.4 + .02, zz)
        lathe([(.30, -.22), (.275, -.06), (.27, .08), (.245, .19), (.185, .275), (.10, .325), (.02, .34)], m['cloth2'], 12, warp=w, sy=1.12)
        tube([(0, .12, .16), (0, .26, .17), (0, .42, .08), (0, .50, -.06)], [.13, .13, .08, .012], m['cloth2'], 8)   # soft tail falling down the back
        ico(.185, m['black'], 2, (0, -.135, .055), scale=(.92, .92, 1.12))                      # face shadow
        tube([(.17 * math.sin(a), -.255 + .05 * abs(math.sin(a)) - .02 * math.cos(a), .06 + .225 * math.cos(a) * (1 if math.cos(a) > 0 else .9)) for a in [TAU * k / 20 for k in range(21)]],
             .024, m['gold'], 6, cap=False)                                                    # gold hem of the cowl
        for sx in (-1, 1): ico(.034, m['glow'], 1, (sx * .068, -.305, .075), scale=(1.25, .6, .7))
    return g.move(T(0, 0, z) @ R(-20, 'X') @ S(s))

def blade(house):
    m = mats(house); base(m, .60, 8)
    # robe: pleated, slim
    lathe([(.43, .01), (.40, .12), (.32, .45), (.26, .80), (.255, 1.02), (.30, 1.22), (.24, 1.34), (.12, 1.40)], m['cloth'], 40, fold=(.13, 10))
    lathe([(.285, .82), (.29, .90), (.28, .95)], m['gold'], 24, cap=False)                        # belt
    plate([(-.075, .10), (.075, .10), (.095, .86), (-.095, .86)], .03, m['black'], .008, T(0, -.335, 0) @ R(-9.5, 'X'))
    plate([(0, .30), (.05, .37), (0, .44), (-.05, .37)], .03, m['gold'], .004, T(0, -.36, 0) @ R(-9.5, 'X'))
    lathe([(.43, 1.03), (.40, 1.17), (.28, 1.33), (.15, 1.40)], m['black'], 9, sy=.86)            # mantle
    lathe([(.442, 1.01), (.440, 1.05)], m['gold'], 9, sy=.86)
    hood(m, 1.50, 1.12)
    # glaive in the right hand, leaning out
    with Group() as g:
        tube([(0, 0, -1.15), (0, 0, 1.18)], .034, m['black'], 8)
        for z in (-1.15, -.1, .22, 1.10): lathe([(.046, z), (.052, z + .03), (.046, z + .07)], m['gold'], 10)
        e = [(-.05, 0), (-.20, .13), (-.29, .36), (-.27, .62), (-.12, .90), (.10, 1.10)]
        s = [(.05, 0), (.045, .13), (.02, .34), (.005, .56), (.03, .82), (.10, 1.10)]
        keen(e, s, .075, m['steel'], T(0, 0, 1.14))
        tube([(x, 0, z + 1.14) for x, z in e], [.008, .016, .019, .019, .016, .004], m['edge'], 6)
        keen([(.05, .06), (.13, .12), (.23, .10)], [(.05, .0), (.12, .04), (.23, .10)], .05, m['gold'], T(0, 0, 1.14))
    g.move(T(-.50, -.16, 1.12) @ R(-9, 'Y') @ R(4, 'X') @ R(12, 'Z'))
    tube([(-.27, 0, 1.22), (-.42, -.06, 1.05), (-.51, -.16, 1.10)], [.11, .095, .06], m['cloth2'], 8)
    ico(.07, m['black'], 1, (-.50, -.17, 1.12))
    # lantern in the left hand
    tube([(.27, 0, 1.22), (.42, -.12, 1.04), (.50, -.30, 1.10)], [.11, .095, .06], m['cloth2'], 8)
    ico(.065, m['black'], 1, (.505, -.32, 1.11))
    with Group() as g:
        torus(.05, .012, m['gold'], T(0, 0, .22) @ R(90, 'X'), 20, 6)
        lathe([(.12, .08), (.08, .15), (.02, .19)], m['gold'], 6); lathe([(.10, -.17), (.125, -.13), (.11, -.10)], m['gold'], 6)
        crystal(.26, .085, m['lamp'], 6, .5)
        for k in range(6): a = TAU * k / 6; tube([(.105 * math.cos(a), .105 * math.sin(a), -.12), (.105 * math.cos(a), .105 * math.sin(a), .10)], .010, m['gold'], 5)
    g.move(T(.51, -.34, .80) @ S(1.25))

def sunhalo(m, house):
    """The champion's halo; each house breaks its sun in its own way. Built facing -Y about the origin."""
    torus(.50, .045, m['gold'], R(90, 'X'), 72, 10)
    torus(.36, .018, m['glow'], R(90, 'X'), 72, 8)
    lathe([(.34, 0), (.34, .02)], m['black'], 48, M=T(0, .02, 0) @ R(90, 'X'))
    def ray(a, l, w, mat, r0=.53): plate([(-w, 0), (w, 0), (0, l)], .045, mat, .006, R(a, 'Y') @ T(0, 0, r0))
    if house == 'vael':
        for i in range(16): ray(i * 22.5, .27 if i % 2 == 0 else .15, .075, m['gold'] if i % 2 == 0 else m['cloth2'])
    elif house == 'morrow':                                   # a sun in eclipse: long rays above, tears below
        for i in range(-3, 4): ray(i * 24, .34 - abs(i) * .05, .06, m['gold'] if i % 2 == 0 else m['crys'])
        torus(.62, .02, m['cloth2'], R(90, 'X'), 72, 8)
    elif house == 'thorne':                                   # barbed, hooked rays
        for i in range(9):
            plate([(-.08, 0), (.08, 0), (.17, .20), (.21, .33), (.05, .20)], .05, m['crys'] if i % 2 else m['gold'], .006, R(i * 40, 'Y') @ T(0, 0, .52))
    else:                                                     # ilex: compass star
        for i in range(8): ray(i * 45, .36 if i % 2 == 0 else .16, .10 if i % 2 == 0 else .06, m['gold'] if i % 2 == 0 else m['crys'])

def champion(house):
    m = mats(house); base(m, .84, 12)
    lathe([(.62, .012), (.60, .06), (.56, .10), (.52, .11)], m['pale'], 9)                         # rock step
    with Group() as g:
        # sweeping cape behind, armoured body in front
        def w(x, y, z, t): return (x, y * (1.0 if y < 0 else 1 + .45 * (1 - t) ** 1.5) + .10, z)
        lathe([(.60, .0), (.55, .16), (.44, .55), (.40, .95), (.44, 1.28), (.40, 1.42), (.20, 1.52)], m['cloth'], 48, fold=(.12, 12), warp=w, sy=.85)
        lathe([(.36, .02), (.30, .45), (.27, .80), (.34, 1.05), (.40, 1.28), (.30, 1.45)], m['black'], 10, M=T(0, -.12, 0), sy=.92)
        plate([(-.17, .02), (0, -.06), (.17, .02), (.15, .82), (-.15, .82)], .04, m['cloth2'], .008, T(0, -.47, .06) @ R(-7, 'X'))
        plate([(-.17, .02), (0, -.06), (.17, .02), (.17, .07), (0, -.005), (-.17, .07)], .05, m['gold'], .006, T(0, -.475, .06) @ R(-7, 'X'))
        lathe([(.315, .78), (.33, .86), (.32, .92)], m['gold'], 20, M=T(0, -.12, 0), sy=.95, cap=False)
        for s in (-1, 1):                                       # layered pauldrons
            for k, (r, mt) in enumerate(((.30, 'gold'), (.265, 'black'), (.20, 'cloth2'))):
                lathe([(r, 0), (r * .92, .10), (r * .62, .19), (.02, .235)], m[mt], 9, M=T(s * (.50 - k * .015), -.03, 1.27 + k * .065) @ R(s * 24, 'Y'))
            tube([(s * .54, -.05, 1.28), (s * .52, -.30, 1.02), (s * .10, -.62, 1.10)], [.14, .12, .085], m['black'], 9)
            lathe([(.12, 0), (.135, .05), (.12, .16)], m['gold'], 9, M=aim((s * .38, -.43, 1.045), (-s * .42, -.32, .08)))
            ico(.088, m['black'], 1, (s * .055, -.63, 1.12 - s * .06))
        hood(m, 1.62, 1.18)
        for i in range(-2, 3): plate([(-.045, 0), (.045, 0), (0, .20 - abs(i) * .035)], .03, m['gold'], .004, T(0, 0, 1.76) @ R(-14, 'X') @ R(i * 27, 'Y') @ T(0, -.16, .20))
    g.move(T(0, .04, .11))
    # greatsword planted before them
    with Group() as g:
        L = 1.05
        e = [(0, 0), (-.105, .18), (-.10, L)]; s = [(0, 0), (.105, .18), (.10, L)]
        v = [];                                                  # diamond section
        for (a, z) in ((.002, 0), (.12, .18), (.115, L)): v += [(-a, 0, z), (0, -.035, z), (a, 0, z), (0, .035, z)]
        mesh('sword', v, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(2) for k in range(4)] + [(8, 9, 10, 11)], m['steel'])
        plate([(-.02, .24), (.02, .24), (.02, L - .06), (-.02, L - .06)], .085, m['glow'], 0)
        plate([(-.34, L + .07), (-.28, L - .02), (.28, L - .02), (.34, L + .07), (.10, L + .075), (-.10, L + .075)], .10, m['gold'], .012)
        tube([(0, 0, L + .05), (0, 0, L + .40)], .045, m['black'], 8); ico(.085, m['gold'], 1, (0, 0, L + .43))
    g.move(T(0, -.66, .02) @ R(-3, 'X'))
    with Group() as g: sunhalo(m, house)
    g.move(T(0, .30, 2.02) @ R(-38, 'X') @ S(1.02))

def eidolon(house):
    m = mats(house); base(m, .66, 6); rnd = random.Random(11)
    for i in range(7):                                         # shards breaking from the plinth
        a = TAU * i / 7 + .2; q = .40
        crystal(rnd.uniform(.26, .42), .07, m['crys'] if i % 2 else m['black'], 5, .1, aim((q * math.cos(a), q * math.sin(a), .03), (math.cos(a) * .5, math.sin(a) * .5, 1)), i)
    lathe([(.21, .012), (.19, .03), (.02, .035)], m['crys'], 6)
    torus(.30, .014, m['edge'], T(0, 0, .02), 48, 6)
    H = 1.22
    ico(.27, m['core'], 1, (0, 0, H), scale=(1, 1, 1.15))      # core
    for i in range(6):                                        # dark claws of obsidian caging the core
        a = TAU * i / 6 + .3
        p = [(.40 * math.cos(b) * math.cos(a), .40 * math.cos(b) * math.sin(a), H + .46 * math.sin(b)) for b in np.linspace(-1.25, 1.0, 7)]
        tube(p, [.012, .035, .05, .055, .045, .03, .006], m['black'], 5)
    with Group() as g:
        N = 10
        for i in range(N):
            a = TAU * i / N; big = i % 2 == 0; r = .70 if big else .62
            d = (math.cos(a), math.sin(a), .42 if big else -.1)
            crystal(.66 if big else .40, .115 if big else .075, m['crys'], 6, .35, aim((r * math.cos(a), r * math.sin(a), .04 if big else -.05), d), i + 20)
        torus(.545, .017, m['gold'], None, 72, 8)
    g.move(T(0, 0, H) @ R(8, 'X') @ R(6, 'Y'))
    for i in range(5): crystal(.17 - i * .022, .05 - i * .006, m['crys'], 5, .5, T(.05 * math.sin(i * 2), .05 * math.cos(i * 2), .78 - i * .13), i)
    crystal(.52, .10, m['crys'], 6, .2, T(0, .02, H + .42), 3)

# ---------------------------------------------------------------- camera, anchors, render
KINDS = ('blade', 'champion', 'eidolon')
OUT = 'units'                                                # folder inside assets/ (a test driver may point it elsewhere)
VIEWS = {'board': dict(px=512, el=math.asin(.66), az=0.0, fill=.87, wide=1, soft=1, tag='', json='anchors.json'),   # the board camera's angle
         'hero': dict(px=640, el=math.radians(16), az=math.radians(20), fill=.88, wide=4, soft=1.5, tag='-hero', json='anchors-hero.json')}
# wide, soft: seen from the front, the flat facets of the polished black armour mirror the lights as blown white patches,
# so the hero key is a wide strip (same height, 4x the width) and the other lights are 1.5x larger. Same places, colours, power.

def aimed(V, d=12):
    """Orthographic camera `el` above the horizon, swung `az` round the piece toward +x; not yet fitted."""
    el, az = V['el'], V['az']
    return camera((d * math.cos(el) * math.sin(az), -d * math.cos(el) * math.cos(az), d * math.sin(el)), (0, 0, 0), ortho=3)

def extent(cam):
    """Box around every mesh as the camera sees it: (left, bottom), (right, top) in world units."""
    dg = bpy.context.evaluated_depsgraph_get(); inv = cam.matrix_world.inverted(); lo = np.full(2, 1e9); hi = -lo
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.get('nofit'): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); M = inv @ o.matrix_world
        a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
        q = a @ np.array(M.to_3x3()).T + np.array(M.translation)
        lo = np.minimum(lo, q[:, :2].min(0)); hi = np.maximum(hi, q[:, :2].max(0)); e.to_mesh_clear()
    return lo, hi

def plinth():
    """Widest radius and underside height of the round base, read from its meshes."""
    p = [o.matrix_world @ v.co for o in bpy.context.scene.objects if o.get('plinth') for v in o.data.vertices]
    return max(math.hypot(q.x, q.y) for q in p), min(q.z for q in p)

def fit(cam, f):
    cam.matrix_world = cam.matrix_world @ Matrix.Translation((f['c'][0], f['c'][1], 0)); cam.data.ortho_scale = f['span']
    bpy.context.view_layer.update()

_frames = {}
def frame(kind, view):
    """Camera fit and anchor of one kind in one view, the same for all four houses: every house is built and the frame
    is fitted to them all together (only the champions' halos differ, by a few hundredths of a unit)."""
    if (kind, view) in _frames: return _frames[kind, view]
    V = VIEWS[view]; box = []; foot = []
    for house in HOUSES:
        reset(V['px'], V['px'], 1); globals()[kind](house); cam = aimed(V)
        box.append(np.concatenate(extent(cam))); foot.append(plinth())
    box = np.array(box); foot = np.array(foot); lo, hi = box[:, :2].min(0), box[:, 2:].max(0)
    assert np.ptp(foot, 0).max() < 1e-6, 'the houses do not share one plinth'
    f = dict(c=(lo + hi) / 2, span=float((hi - lo).max() / V['fill']), baseR=float(foot[0, 0]), z0=float(foot[0, 1]))
    fit(cam, f)                                               # where the middle of the plinth's underside lands in the picture
    x, y, _ = world_to_camera_view(bpy.context.scene, cam, Vector((0, 0, f['z0'])))
    f['ax'], f['ay'] = float(x), float(1 - y)
    print(f'FRAME {view} {kind}: span {f["span"]:.4f} anchor ({f["ax"]:.4f}, {f["ay"]:.4f}) baseR {f["baseR"]:.4f} foot z {f["z0"]:.3f};'
          f' houses differ by {np.ptp(box, 0).max():.4f} units; fills {(hi - lo) / f["span"]}', flush=True)
    _frames[kind, view] = f; return f

def anchors(view):
    out = {k: {n: round(frame(k, view)[n], 4) for n in ('ax', 'ay', 'span', 'baseR')} for k in KINDS}
    p = os.path.join(ASSETS, OUT, VIEWS[view]['json'])
    with open(p, 'w') as fh: json.dump(out, fh, indent=2); fh.write('\n')
    print('SAVED', p, flush=True)

def shoot(house, kind, samples, view='board'):
    V = VIEWS[view]; f = frame(kind, view)
    reset(V['px'], V['px'], samples, (.20, .19, .30), .55)
    globals()[kind](house)
    fit(aimed(V), f)
    c = lin(HOUSES[house]); Z = Matrix.Rotation(V['az'], 4, 'Z'); at = lambda *p: tuple(Z @ Vector(p)); s = V['soft']   # the lights swing with the camera
    key = area(at(-3.2, -3.4, 5.0), at(0, 0, .9), 2.2, 420, (1, .90, .74))                    # warm key
    if V['wide'] != 1: key.data.shape = 'RECTANGLE'; key.data.size = 2.2 * V['wide']; key.data.size_y = 2.2
    area(at(3.6, 2.6, 2.6), at(0, 0, 1.0), 1.6 * s, 420, tuple(.35 + .65 * x for x in c))     # house rim
    area(at(-3.4, 3.0, 2.8), at(0, 0, 1.1), 1.4 * s, 380, (.80, .82, 1))                      # cool rim
    area(at(3, -4, 1.0), at(0, 0, .6), 3 * s, 60, (.75, .7, 1))                               # low fill
    finish_cutout(f'{OUT}/{house}-{kind}{V["tag"]}.png', render(), 1.0, .75, 1.6)

if __name__ == '__main__':
    a = args() + ['all', 'all', '96', 'both'][len(args()):]
    for v in VIEWS if a[3] == 'both' else a[3].split(','):
        anchors(v)
        for h in HOUSES if a[0] == 'all' else a[0].split(','):
            for k in KINDS if a[1] == 'all' else a[1].split(','): shoot(h, k, int(a[2]), v)
