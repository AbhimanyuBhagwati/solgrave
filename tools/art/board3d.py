"""The tilted tabletop: stone slab, six province reliefs and the Sunwell, each rendered alone by ONE fixed
orthographic camera, cropped, and saved as WebP with alpha plus its place in assets/board3d/board.json.

  blender -b -P tools/art/board3d.py -- [name,name|all] [samples=128] [folder=assets/board3d]
  blender -b -P tools/art/board3d.py -- check        composite + outline overlay into the scratch folder
  blender -b -P tools/art/board3d.py -- markers      measures the camera against the contract
  blender -b -P tools/art/board3d.py -- borders      measures each province's ground outline against its plain wedge

names: slab glasswaste cinderreach orchards hollowmere spires saltgrave sunwell

Contract (see assets/ART.md). Plane units are the game's drawing space: centre (500, 500), y grows DOWN.
World: X = (x - 500) / 35, Y = -(y - 500) / 35, Z up; the table top is Z = 0. Camera: orthographic, looking
at the origin from -Y at elevation asin(.66); picture = screen x -30..1030, y 100..900 at 2 px per unit.
The province designs, materials and props are the flat tiles' ones (terrain.py), rebuilt as relief on a wedge.
"""
import os, sys, json, subprocess, fcntl, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import terrain as flat

U = 35.0                                   # plane units per world unit
E = math.asin(.66)                         # camera elevation above the horizon
FRAME = dict(x=-30, y=100, w=1060, h=800, pxPerUnit=2)
PXW, PXH = FRAME['w'] * 2, FRAME['h'] * 2
R_IN, R_OUT, HALF = 172, 446, 27.2         # a province wedge, plane units and degrees
R_WELL, R_SLAB = 152, 503
RC = 309 / U                               # the flat tile's centre on the wedge axis, world units
PROV = ['glasswaste', 'cinderreach', 'orchards', 'hollowmere', 'spires', 'saltgrave']
NAMES = ['slab'] + PROV + ['sunwell']
FOUR = [(255, -13), (255, 13), (335, -10.5), (335, 10.5)]
FIVE = [(255, -13), (255, 13), (335, -17), (335, 0), (335, 17)]
SPOTS = dict(glasswaste=FOUR, cinderreach=FIVE, orchards=FOUR, hollowmere=FIVE, spires=FOUR, saltgrave=FIVE)
CLEAR, BADGE = 24, (206, 0, 22)            # clearing radius; prize-badge spot (radius, angle, radius)
STAND = dict(province=.05, sunwell=.22)    # world height of the ground the pieces stand on
SKYGLOW = 60000                            # power of the reflection-only sky light
OUT = os.path.join(ASSETS, 'board3d')
SCRATCH = os.environ.get('SOLGRAVE_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '_scratch')   # check pictures, previews, progress.log
FFMPEG = '/opt/homebrew/bin/ffmpeg'            # decodes WebP (this build has no libwebp encoder)
CWEBP = '/opt/homebrew/bin/cwebp'              # libwebp's own encoder
rgb = lambda h: np.array(lin(h))
BASALT = rgb('#17151c')

# ---------------------------------------------------------------- stage: the one camera, the one light
def plane_to_world(x, y, z=0.): return ((x - 500) / U, -(y - 500) / U, z)
def plane_to_px(x, y, z=0.):
    """Plane point (and world height) -> pixel in the full frame, as the contract says."""
    return (x - FRAME['x']) * 2, (500 + (y - 500) * .66 - U * z * math.cos(E) - FRAME['y']) * 2

def project(p):
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene; v = world_to_camera_view(s, s.camera, Vector(p)); return v.x * PXW, (1 - v.y) * PXH

def stage(samples):
    s = reset(PXW, PXH, samples, (.11, .12, .20), 1.1)
    d = 90.; cam = camera((0, -d * math.cos(E), d * math.sin(E)), (0, 0, 0), ortho=FRAME['w'] / U)
    cam.data.clip_start = 1.; flat.sky(.8)
    for p, want in (((0, 0, 0), (1060, 800)), ((10, 0, 0), (1760, 800)), ((0, 10, 0), (1060, 338)), ((0, 0, 1), (1060, 800 - 2 * U * math.cos(E)))):
        got = project(p); assert abs(got[0] - want[0]) < .02 and abs(got[1] - want[1]) < .02, ('camera is off the contract', p, got, want)
    el, hd = math.radians(30), math.radians(-40)             # low warm sun from the far left; shadows fall to the lower right
    sun((math.cos(hd) * math.cos(el), math.sin(hd) * math.cos(el), -math.sin(el)), 5.5, (1, .74, .46), .10)
    el, hd = math.radians(40), math.radians(165)             # dim cool fill from the right
    sun((math.cos(hd) * math.cos(el), math.sin(hd) * math.cos(el), -math.sin(el)), 1.0, (.56, .69, 1), .6)
    g = area((-19, 30, 19), (0, 0, 0), 24, SKYGLOW, (1, .86, .70)); g.visible_diffuse = False   # the dying sun's glow in the sky: seen only in reflections
    return s

def catcher(z, r=None):
    """Invisible ground that only records the shadow falling on it (as alpha)."""
    if r: v = [(r * math.cos(TAU * k / 360), r * math.sin(TAU * k / 360), z) for k in range(360)]; f = [tuple(range(360))]
    else: v = [(-60, -60, z), (60, -60, z), (60, 60, z), (-60, 60, z)]; f = [(0, 1, 2, 3)]
    o = mesh('catcher', v, f, None); o.is_shadow_catcher = True; o['nofit'] = 1; return o

def relief_mesh(X, Y, Z, keep, mat, attrs=None, colors=None, name='relief'):
    """Like the kit's terrain(), but only the grid cells that touch `keep`."""
    h, w = X.shape; i = np.arange(h * w).reshape(h, w)
    kq = keep[:-1, :-1] | keep[:-1, 1:] | keep[1:, 1:] | keep[1:, :-1]
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[kq]
    used = np.zeros(h * w, bool); used[q.ravel()] = True; q = (np.cumsum(used) - 1)[q]
    co = np.stack([X, Y, Z], -1).reshape(-1, 3)[used].astype(np.float32)
    m = bpy.data.meshes.new(name); m.vertices.add(len(co)); m.vertices.foreach_set('co', co.ravel())
    m.loops.add(q.size); m.loops.foreach_set('vertex_index', q.ravel().astype(np.int32))
    m.polygons.add(len(q)); m.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32))
    m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    for k, a in (attrs or {}).items():
        m.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(a, X.shape).ravel()[used].astype(np.float32))
    for k, c in (colors or {}).items():
        c = np.concatenate([np.broadcast_to(c, X.shape + (3,)), np.ones(X.shape + (1,))], -1).reshape(-1, 4)[used]
        m.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.astype(np.float32).ravel())
    m.materials.append(mat)
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o

def with_alpha(mat, attr='a'):
    """Drive a ground material's opacity from a vertex attribute, so the relief can dissolve at its border."""
    nt = mat.node_tree; pr = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = attr; nt.links.new(at.outputs['Fac'], pr.inputs['Alpha']); return mat

def principled(mat): return next(x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')

# ---------------------------------------------------------------- a province wedge
class Wedge:
    """Tile-local coordinates (x right, y away from the board centre, as in terrain.py) for province `name`,
    the mask that cuts the tile to its wedge, the clearings, and the matrix that puts it on the board."""
    def __init__(s, name, step=.0115):
        s.name = name; s.i = PROV.index(name); a = math.radians(-90 + 60 * s.i)
        o = (math.cos(a), -math.sin(a)); t = (-math.sin(a), -math.cos(a))          # outward and tile-right, in the world
        s.M = Matrix(((t[0], o[0], 0, o[0] * RC), (t[1], o[1], 0, o[1] * RC), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.step = step; s.x0, s.y0 = -6.0, -4.1
        s.X, s.Y = np.meshgrid(np.arange(s.x0, 6.0 + step / 2, step), np.arange(s.y0, 4.1 + step / 2, step))
        r = U * np.hypot(s.X, s.Y + RC); dl = np.degrees(np.arctan2(s.X, s.Y + RC))
        d = [r - R_IN, R_OUT - r, r * np.sin(np.radians(np.clip(HALF - np.abs(dl), -90, 90)))]
        k = 8.; far = np.minimum.reduce(d); s.d = np.where(far >= k, far, k - np.sqrt(sum(np.maximum(k - q, 0) ** 2 for q in d)))   # plane units inside the border, corners rounded
        s.e = s.d - .6 + 2. * np.clip(1.8 * fbm(s.X * 1.1, s.Y * 1.1, 3, 100 + s.i), -1, 1)   # slightly irregular outline
        s.melt = smooth(0, 8, s.e) * (.32 + .68 * smooth(3, 36, s.e))              # heights sink into the slab at the border: a long shoulder, then the last 8 units
        pol = lambda r_, dg, rad: (r_ * math.sin(math.radians(dg)) / U, r_ * math.cos(math.radians(dg)) / U - RC, rad / U)
        s.spots = [pol(r_, dg, CLEAR) for r_, dg in SPOTS[name]]; s.badge = pol(*BADGE); s.flats = s.spots + [s.badge]
        s.q = np.minimum.reduce([np.hypot(s.X - x, s.Y - y) - rr for x, y, rr in s.flats])   # world distance outside the nearest clearing
        s.clear = smooth(.30, .0, s.q); s.Z = None

    def idx(s, x, y):
        return (int(np.clip(round((y - s.y0) / s.step), 0, s.X.shape[0] - 1)), int(np.clip(round((x - s.x0) / s.step), 0, s.X.shape[1] - 1)))
    def at(s, x, y): return float(s.Z[s.idx(x, y)])
    def ok(s, x, y, rb=.05, gap=.04):
        """May an object with base radius rb stand here? 6 plane units inside the border, and out of the clearings."""
        return s.e[s.idx(x, y)] >= 6 + rb * U and all(math.hypot(x - a, y - b) >= rr + rb + gap for a, b, rr in s.flats)
    def scatter(s, n, seed, rmin, rb=.05, gap=.04, ok=lambda x, y: True):
        rnd = random.Random(seed); out = []; tries = 0
        while len(out) < n and tries < n * 80:
            tries += 1; x, y = rnd.uniform(-5.9, 5.9), rnd.uniform(-4.0, 4.0)
            if s.ok(x, y, rb, gap) and ok(x, y) and all((x - a) ** 2 + (y - b) ** 2 > rmin ** 2 for a, b in out): out.append((x, y))
        return out
    def settle(s, Z, level=None, keep=.15):
        """Flatten the clearings to a low level, keeping a little of the surface."""
        level = STAND['province'] if level is None else level
        return Z * (1 - s.clear * (1 - keep)) + level * s.clear
    def ground(s, Z, mat, attrs, colors, alpha=None, fade=True, lift=.004):
        """Add a height field (already settled) to the board: melted at the border, dissolved along the outline."""
        Z = np.maximum(Z, 0) * s.melt + lift
        if s.Z is None: s.Z = Z
        attrs = dict(attrs); attrs['a'] = smooth(0, 2.5, s.e) if alpha is None else alpha
        if 'emi' in attrs: attrs['emi'] = attrs['emi'] * smooth(3, 12, s.e)
        if fade: colors = {k: cmix(smooth(7.5, 1.5, s.e) * .9, c, BASALT) for k, c in colors.items()}
        M = np.array(s.M); wx = M[0, 0] * s.X + M[0, 1] * s.Y + M[0, 3]; wy = M[1, 0] * s.X + M[1, 1] * s.Y + M[1, 3]
        return relief_mesh(wx, wy, Z, s.e > -.5, with_alpha(mat), attrs, colors, s.name)

# ---------------------------------------------------------------- the six provinces
def glasswaste(W):
    X, Y = W.X, W.Y
    wx, wy = X + .35 * fbm(X * .5, Y * .5, 4, 3), Y + .35 * fbm(X * .5, Y * .5, 4, 9)
    e, _, cid, px, py = voronoi(wx * .62, wy * .62, 5, full=True); e2, _, c2 = voronoi(wx * 1.9 + 7, wy * 1.9, 21)
    up = smooth(.3, .9, fbm(X * .28, Y * .28, 3, 40) + .45 + cid * .5) * (1 - W.clear)       # which plates have heaved
    across = -(np.cos(cid * 40) * px + np.sin(cid * 40) * py) / .62                          # position across the plate along its own tilt axis
    g = (.03 + .21 * up) * (1 - W.clear); inner = smooth(0, .035, e)
    Z = W.settle(.085 + .05 * fbm(X * .22, Y * .22, 4, 1), .012) + (.05 + .07 * cid * up + g * (across + .55)) * inner
    Z = Z - .028 * (1 - smooth(0, .035, e2)) * smooth(.25, .75, c2) + .008 * fbm(X * 3, Y * 3, 4, 2)
    crack = 1 - smooth(0, .034, e); hair = (1 - smooth(0, .03, e2)) * smooth(.25, .75, c2)
    band = fbm(wx * .8 + cid * 9, wy * 2.2, 5, 33)
    col = cmix(smooth(-.5, .6, band), rgb('#4c5a6a'), rgb('#9fb0ba')); col = cmix(cid * .45, col, rgb('#66708a'))
    col = cmix(hair * .7, col, rgb('#c9dfe8')); col = cmix(crack * .92, col, rgb('#0a0e1c'))
    m = flat.tmat(1, .7, .07, 3, [(0, (0, 0, 0)), (1, (.10, .42, .62))])
    W.ground(Z, m, {'rgh': np.clip(.20 + .25 * fbm(X * 2, Y * 2, 4, 8) + crack * .5, .08, 1), 'emi': crack * smooth(.05, .5, fbm(X * .35, Y * .35, 3, 71)) * .45}, {'col': col})
    rnd = random.Random(3); g = crystal_mat('shard', lin('#8fc3d8'), .22)
    for x, y in W.scatter(12, 8, 1.25, .30):
        for i in range(rnd.randint(4, 8)):
            q = rnd.uniform(0, .30); a = rnd.uniform(0, TAU); px_, py_ = x + q * math.cos(a), y + q * math.sin(a)
            if W.ok(px_, py_, .08): crystal(rnd.uniform(.40, 1.05) * (1.2 - q), rnd.uniform(.06, .12), g, 5, .1, aim((px_, py_, W.at(px_, py_)), (math.cos(a) * q * 1.6 + .1, math.sin(a) * q * 1.6, 1)), i)
    return dict(glowing=.3, thresh=1.3)

def cinderreach(W):
    X, Y = W.X, W.Y
    wx, wy = X + .8 * fbm(X * .45, Y * .45, 5, 3), Y + .8 * fbm(X * .45, Y * .45, 5, 19)
    e, _, cid = voronoi(wx * .42, wy * .42, 14); e2, _, _ = voronoi(wx * 1.25, wy * 1.25, 4)
    r = fbm(X * .5, Y * .5, 7, 5, .45, True)
    Z = .20 + .24 * r + .15 * cid + .05 * fbm(X * 3, Y * 3, 5, 6, .5, True)
    d = np.zeros_like(X)                                          # cones with lit craters, set between the standing places
    for cx, cy, R0, h in ((-1.55, 2.55, 1.05, .98), (1.95, 2.40, .85, .72), (-3.30, -.95, .52, .40), (3.45, -1.25, .46, .34)):
        ang = np.arctan2(Y - cy, X - cx); q = np.hypot(X - cx, Y - cy) * (1 + .12 * fbm(ang * 2.2, Z * 0 + cx, 3, 8))
        cone = h * np.clip(1 - q / R0, 0, 1) ** .9; rim = h * .70
        flut = .05 * np.cos(ang * 17 + fbm(X * 2, Y * 2, 3, 2) * 3) * smooth(0, .4, cone) * smooth(0, .3, q / R0)
        pit = smooth(.30 * R0, .20 * R0, q)
        Z = np.maximum(Z * smooth(.2 * R0, 1.2 * R0, q) + cone + flut, Z * .2) * (1 - pit) + pit * (rim * .74); d = np.maximum(d, pit)
    hot = smooth(-.22, .40, fbm(X * .3 + 5, Y * .3, 3, 50))
    fis = (1 - smooth(.0, .055, e)) * hot; fine = (1 - smooth(0, .035, e2)) * smooth(.45, .85, hot) * .55
    glowm = np.clip(np.maximum(np.maximum(fis, fine) * (1 - d), d * (.72 + .5 * fbm(X * 4, Y * 4, 4, 9))), 0, 1)
    heat = np.clip((1 - smooth(0, .24, e)) * hot, 0, 1)
    Z = W.settle(Z, .09, .12) - (.16 * (1 - smooth(0, .10, e)) + .04 * fine) * (1 - .55 * W.clear)
    col = cmix(smooth(-.2, .8, r), rgb('#2a262e'), rgb('#6a6068')); col = cmix(heat * .5, col, rgb('#5a2413'))
    m = flat.tmat(.72, 0, .8, 7, [(0, (0, 0, 0)), (.25, (.55, .02, .003)), (.6, (1, .13, .012)), (1, (1, .36, .06))])
    principled(m).inputs['Emission Strength'].links[0].from_node.inputs[1].default_value = 3.6
    W.ground(Z, m, {'rgh': X * 0 + 1, 'emi': glowm * (1 - .45 * W.clear)}, {'col': col})
    rnd = random.Random(2); s = stone('clinker', (.035, .03, .036), .6)
    for i, (x, y) in enumerate(W.scatter(70, 12, .30, .12)): r0 = rnd.uniform(.04, .12); ico(r0, s, 1, (x, y, W.at(x, y) + r0 * .3), jitter=.3, seed=i)
    return dict(glowing=.5, thresh=1.4)

def orchards(W):
    X, Y = W.X, W.Y; SX, SY = .15, -.55                                # the shrine, in the middle of the standing places
    pathy = lambda x: .9 * np.sin(x * .55 + .6) - .25
    path = Y - pathy(X); fur = np.cos((Y + .35 * np.sin(X * .5)) * TAU / .30)
    pm = 1 - smooth(.18, .34, np.abs(path) + .08 * fbm(X * 2, Y * 2, 4, 3))
    f = fbm(X * .8, Y * .8, 6, 11)
    Z = W.settle(.17 + .26 * fbm(X * .2, Y * .2, 4, 6), keep=.12) + .024 * fur * (1 - pm) * smooth(-.4, .2, f) + .035 * fbm(X * 2.5, Y * 2.5, 5, 12) - .035 * pm
    col = cmix(smooth(-.5, .5, f), rgb('#43452a'), rgb('#7a784c')); col = cmix(smooth(.15, .6, fbm(X * .5 + 9, Y * .5, 5, 60)) * .7, col, rgb('#8b8160'))
    col = cmix(np.clip(-fur, 0, 1) * .35 * (1 - pm), col, rgb('#26261a')); col = cmix(pm * .85, col, rgb('#9b8c6c'))
    W.ground(Z, flat.tmat(.95, 0, .6, 10, spec=.2), {'rgh': X * 0 + 1}, {'col': col})
    rnd = random.Random(5)
    bark = stone('bark', (.30, .27, .24), .8); leaf = stone('leaf', (.46, .47, .38), .75, 1.4, 9, .3); leaf2 = stone('leaf2', (.30, .33, .24), .8, 1.4, 9, .3)
    spots = []
    for j in range(-6, 7):
        for i in range(-9, 10):
            x = i * .82 + (j % 2) * .41 + rnd.uniform(-.07, .07); y = j * .90 - .35 * math.sin(x * .5) + rnd.uniform(-.05, .05)
            if abs(y - float(pathy(x))) < .55 or rnd.random() < .08 or math.hypot(x - SX, y - SY) < 1.0: continue
            if W.ok(x, y, .12, .20): spots.append((x, y))
    for v in range(4):
        with Group() as g: flat.tree(v + 1, bark, leaf, leaf2)
        instances(g.objs, [T(x, y, W.at(x, y) + .08) @ R(rnd.uniform(0, 360), 'Z') @ S(rnd.uniform(.85, 1.12)) for x, y in spots[v::4]])
    st = stone('shrine', (.22, .20, .18), .7); z = W.at(SX, SY)        # little round shrine among the standing places
    lathe([(.56, -z), (.56, .06), (.45, .06), (.45, .12), (.01, .12)], st, 24, M=T(SX, SY, z))
    for i in range(6): a = TAU * i / 6; lathe([(.065, 0), (.05, .40), (.075, .44)], st, 8, M=T(SX + .38 * math.cos(a), SY + .38 * math.sin(a), z + .06))
    ico(.09, glow('ember', (1, .62, .22), 9), 1, (SX, SY, z + .24)); point((SX, SY, z + .42), 12, (1, .6, .25), .1)
    return dict(glowing=.35, thresh=1.3)

def hollowmere(W):
    X, Y = W.X, W.Y; zw = .06                                          # the water stands this far above the table
    f = fbm(X * .42 + 3.3, Y * .42 + 1.7, 7, 23, .5)
    shore = smooth(30, 10, W.e + 10 * fbm(X * .5, Y * .5, 4, 8))        # a bank all round keeps the water in
    qs = np.minimum.reduce([np.hypot(X - x, Y - y) - rr for x, y, rr in W.spots])   # the standing places; the badge floats on open water
    isle = smooth(.55, -.12, qs + .34 * fbm(X * .8 + 5, Y * .8, 4, 61)); cl = smooth(.30, .0, qs)   # each one a low islet with a ragged shore
    Hn = np.maximum(f * 1.5 - .66 + .85 * shore, .55 * smooth(13, 7, W.e)); H = np.maximum(Hn, 1.5 * isle - .25)
    hl = np.where(Hn > 0, .030 + .30 * (1 - np.exp(-Hn * 1.8)), 0) * (1 - cl)
    hi = np.where(H > 0, .030 + .03 * smooth(0, .5, H), 0)
    Zl = zw + np.where(H > 0, np.maximum(hl, hi), -.05) + .025 * fbm(X * 3, Y * 3, 5, 4) * smooth(.0, .3, H) * (1 - .8 * cl)
    g = smooth(.02, .35, H + .1 * fbm(X * 3, Y * 3, 4, 77))
    col = cmix(g, rgb('#6b5f42'), rgb('#3f5a3c')); col = cmix(smooth(.35, .8, H) * .8, col, rgb('#7d8a5a'))
    col = cmix(smooth(-.1, .45, fbm(X * 2.3, Y * 2.3, 5, 33)) * .45 * g, col, rgb('#2c4a30')); col = cmix(smooth(.1, .5, fbm(X * 1.1 + 3, Y * 1.1, 4, 35)) * .30 * g, col, rgb('#9a9a62'))
    W.ground(Zl, flat.tmat(.9, 0, .7, 9, spec=.25), {'rgh': X * 0 + 1}, {'col': col})
    ring = np.zeros_like(X)
    for cx, cy, k in ((-1.2, -.6, 1), (2.0, 1.4, .8), (.6, -3.1, .7), (-3.0, 2.5, .6)):
        q = np.hypot(X - cx, Y - cy); ring += k * np.sin(q * 17) * np.exp(-q * 1.05) * smooth(0, .15, q)
    near = np.sin(np.clip(-H, 0, 1) * 85) * np.exp(-np.clip(-H, 0, 1) * 9)      # wavelets echoing the shore
    wz = zw + .010 * ring + .005 * near + .010 * fbm(X * 1.7, Y * 3.2, 5, 91)
    dep = smooth(0, .55, -H); wc = cmix(dep, rgb('#2f7f78'), rgb('#07303a'))
    wc = cmix(np.clip(1 - np.abs(H + .012) / .035, 0, 1) * .5, wc, rgb('#b6d6c8'))
    M = np.array(W.M); wat = relief_mesh(M[0, 0] * X + M[0, 1] * Y + M[0, 3], M[1, 0] * X + M[1, 1] * Y + M[1, 3], wz, (W.e > 6) & (H < .2),
                                         with_alpha(flat.tmat(1, .6, .04, 3)), {'rgh': X * 0 + .09, 'a': smooth(6.5, 9, W.e)}, {'col': wc}, 'water')
    hh = lambda x, y: float(H[W.idx(x, y)]); rnd = random.Random(6); reed = paint('reed', lin('#a7a468'), .8, 0, zw - .1, zw + .5, .5)
    for x, y in W.scatter(150, 31, .20, .04, .0, lambda x, y: -.10 < hh(x, y) < .05):
        for i in range(6):
            a = rnd.uniform(0, TAU); q = rnd.uniform(0, .09); l = rnd.uniform(.22, .42)
            tube([(x + q * math.cos(a), y + q * math.sin(a), zw - .04), (x + q * 2 * math.cos(a), y + q * 2 * math.sin(a), zw + l)], [.013, .003], reed, 4)
    pad = paint('pad', lin('#5f8f5a'), .5, 0, -1, 0, .8)
    for i, (x, y) in enumerate(W.scatter(60, 77, .22, .12, .0, lambda x, y: -.34 < hh(x, y) < -.10)):
        r = rnd.uniform(.07, .14); mesh('pad', [(0, 0, 0)] + [(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(.35, TAU, 12)], [(0, k, k + 1) for k in range(1, 12)], pad, M=T(x, y, zw + .033) @ R(rnd.uniform(0, 360), 'Z'))
    wood = stone('dead', (.14, .12, .11), .8)
    for i, (x, y) in enumerate(W.scatter(8, 5, 1.2, .22, .10, lambda x, y: .10 < float(Hn[W.idx(x, y)]))):
        z = W.at(x, y); tube([(x, y, z - .06), (x + .05, y, z + .4), (x - .04, y + .05, z + .8)], [.07, .045, .01], wood, 6)
        for k in range(5): a = TAU * k / 5 + i; tube([(x + .03, y, z + .3 + k * .08), (x + .25 * math.cos(a), y + .25 * math.sin(a), z + .55 + k * .09)], [.03, .006], wood, 5)
    lamp = glow('wisp', (.35, 1, .75), 7)
    for x, y in W.scatter(7, 15, 1.5, .05, .25, lambda x, y: hh(x, y) < -.12): ico(.045, lamp, 1, (x, y, zw + .28)); point((x, y, zw + .28), 3.5, (.35, 1, .75), .05)
    return dict(glowing=.4, thresh=1.3)

def spires(W):
    X, Y = W.X, W.Y
    f = fbm(X * .24, Y * .24, 3, 44) + .05 * fbm(X * 1.6, Y * 1.6, 4, 45); st = (f * 1.1 + .6) * 6; t = np.floor(st) + smooth(.62, .95, st % 1)   # terraces
    r = fbm(X * .9, Y * .9, 5, 5, .42, True)
    Z = W.settle(.10 + t * .075, keep=.0) + .035 * r + .008 * fbm(X * 5, Y * 5, 4, 7)
    edge = smooth(.55, .75, st % 1) * (1 - smooth(.90, 1, st % 1)) * (1 - W.clear)
    col = cmix(smooth(-.2, .8, r), rgb('#474456'), rgb('#726e80')); col = cmix(edge * .6, col, rgb('#292338')); col = cmix(smooth(.1, .5, fbm(X * .6, Y * .6, 4, 90)) * .35, col, rgb('#8d7484'))
    W.ground(Z, flat.tmat(.85, 0, .35, 6, spec=.3), {'rgh': X * 0 + 1}, {'col': col})
    rnd = random.Random(9); s = stone('needle', (.44, .41, .52), .45, 1.5, 5, .3); s2 = stone('needle2', (.22, .18, .31), .45, 1.7, 5, .3)
    tip = glow('tip', (1, .70, .32), 8); gold = metal()
    for ci, (x, y) in enumerate(W.scatter(22, 23, 1.08, .14, .06)):
        big = rnd.uniform(.80, 1.08) if ci % 4 else 1.27
        for i in range(rnd.randint(7, 12)):
            q = 0 if i == 0 else rnd.uniform(.16, .48); a = rnd.uniform(0, TAU); h = big * (1 if i == 0 else rnd.uniform(.25, .7)); r0 = .058 + h * .066
            px_, py_ = x + q * math.cos(a), y + q * math.sin(a)
            if not W.ok(px_, py_, r0 * 1.25, .02): continue
            z = W.at(px_, py_)
            lathe([(r0 * 1.25, -min(.2, z)), (r0, .12 * h), (r0 * .72, .42 * h), (r0 * .60, .45 * h), (r0 * .34, .82 * h), (.006, h)], s if i % 2 == 0 else s2, rnd.choice((5, 6, 7)),
                  M=T(px_, py_, z) @ (R(0, 'X') if i == 0 else R(rnd.uniform(-4, 4), 'X') @ R(rnd.uniform(-4, 4), 'Y')) @ R(rnd.uniform(0, 90), 'Z'))
            if i == 0 and ci % 4 == 0:                                  # a vigil lamp burns on the tallest
                torus(r0 * .80, .022, gold, T(px_, py_, z + .45 * h)); ico(.05, tip, 1, (px_, py_, z + h)); point((px_, py_ - .1, z + h + .05), 5, (1, .65, .3), .05)
    for i, (x, y) in enumerate(W.scatter(80, 3, .28, .10)): r0 = rnd.uniform(.03, .10); ico(r0, s2, 1, (x, y, W.at(x, y) + r0 * .3), jitter=.3, seed=i)
    return dict(glowing=.35, thresh=1.3)

def saltgrave(W):
    X, Y = W.X, W.Y
    wx, wy = X + .16 * fbm(X * 1.2, Y * 1.2, 4, 3), Y + .16 * fbm(X * 1.2, Y * 1.2, 4, 9)
    e, f1, cid = voronoi(wx * 1.05, wy * 1.05, 8); e2, _, _ = voronoi(wx * 3.2, wy * 3.2, 31)
    rim = np.exp(-((e - .075) / .045) ** 2); crack = 1 - smooth(.0, .022, e)
    fine = (1 - smooth(0, .035, e2)) * smooth(0, .4, fbm(X * .5, Y * .5, 3, 65))
    Z = W.settle(.15 + .12 * fbm(X * .22, Y * .22, 4, 6) + .045 * cid, .06, .1) + .075 * rim - .055 * crack - .016 * fine + .014 * fbm(X * 4, Y * 4, 6, 7)
    col = cmix(smooth(-.5, .5, fbm(X * .7, Y * .7, 6, 12)), rgb('#d6cebf'), rgb('#f3eee4')); col = cmix(rim * .6, col, rgb('#f6f0e4')); col = cmix(crack * .85, col, rgb('#6b5b56')); col = cmix(fine * .4, col, rgb('#8a7a6c'))
    col = cmix(smooth(.2, .55, fbm(X * .33 + 4, Y * .33, 4, 70)) * .45, col, rgb('#9a93a8'))
    W.ground(Z, flat.tmat(.8, 0, .45, 9, spec=.4), {'rgh': X * 0 + 1}, {'col': col})
    rnd = random.Random(12); s = stone('menhir', (.10, .09, .115), .75, 2.2, 5, .6)
    cx, cy = .0, 2.52                                                    # a ring of stones beyond the standing places, and outliers
    P = [(cx + 1.02 * math.cos(a), cy + .98 * math.sin(a)) for a in np.linspace(.25, TAU + .25, 10)[:-1]]
    P += [(-3.55, 2.15), (3.75, 1.95), (-3.05, -1.55), (3.10, -1.45), (-1.25, -3.05), (1.30, -3.10), (-4.55, .55), (4.50, .75), (-2.55, 2.75), (2.85, 2.85)]
    for i, (x, y) in enumerate(P):
        h = rnd.uniform(.62, 1.12); w = rnd.uniform(.17, .26); dd = w * .55; v = []
        a = math.degrees(math.atan2(y - cy, x - cx)) + 90 if i < 9 else rnd.uniform(0, 180)
        lean = (rnd.uniform(-16, 16), rnd.uniform(-14, 14))
        if not W.ok(x, y, w * 1.2, .0): continue
        z = W.at(x, y)
        for zz, q in ((-min(.3, z), 1.1), (h * .5, 1.0), (h * .88, .82), (h, .45)):
            v += [(sx * w * q + rnd.uniform(-.03, .03), sy * dd * q + rnd.uniform(-.03, .03), zz + rnd.uniform(-.04, .04) * (zz > 0)) for sx, sy in ((-1, -1), (0, -1.3), (1, -1), (1, 1), (0, 1.3), (-1, 1))]
        F = [(j * 6 + k, j * 6 + (k + 1) % 6, j * 6 + 6 + (k + 1) % 6, j * 6 + 6 + k) for j in range(3) for k in range(6)] + [tuple(range(18, 24))]
        bevel(mesh('menhir', v, F, s, M=T(x, y, z) @ R(lean[0], 'X') @ R(lean[1], 'Y') @ R(a, 'Z')), .03, 2)
        lathe([(w * 1.9, -.03), (w * 1.5, .015), (w * .9, .06)], flat.tmatsalt(), 14, M=T(x, y, z), smooth=True)   # drifted salt at the foot
    for i, (x, y) in enumerate(W.scatter(40, 4, .4, .08)): r0 = rnd.uniform(.03, .08); ico(r0, s, 1, (x, y, W.at(x, y)), jitter=.3, seed=i)
    return dict(glowing=.2, thresh=1.4)

def province(name, samples):
    stage(samples); W = Wedge(name)
    with Group() as g: kw = globals()[name](W)
    g.move(W.M)
    for o in g.objs:                                       # the ground meshes are already in board space
        if o.type == 'MESH' and o.name.split('.')[0] in (name, 'water'): o.matrix_world = Matrix.Identity(4)
    catcher(-.002, R_SLAB / U - .06)
    kw['stand'] = round(float(np.mean([W.at(x, y) for x, y, _ in W.spots])), 3)      # the ground the pieces stand on, measured
    return kw

# ---------------------------------------------------------------- the Sunwell
def sunwell(samples):
    stage(samples); step = .008; a1 = np.arange(-4.42, 4.42 + step / 2, step); X, Y = np.meshgrid(a1, a1)
    rw = np.hypot(X, Y); r = rw * U; a = np.arctan2(-Y, X)              # r in plane units; a = the game's angle (clockwise on screen)
    up = lambda r0, w=1.0: smooth(r0 + w / 2, r0 - w / 2, r)            # 1 inside r0
    Z = .07 * up(150.2, 3.2) + .07 * up(142.5) + .08 * up(130.5) + .07 * up(67.2) + .12 * up(57.6) - .30 * up(50.2, .8)
    ringc = lambda r0, w: smooth(w, w * .6, np.abs(r - r0))
    def seg(n, w, lo, hi, off=0.):
        d = np.abs((a / TAU * n + off) % 1 - .5) / n * TAU * r; return smooth(w, w * .5, d) * (r > lo) * (r < hi)
    cut = np.maximum.reduce([seg(48, .6, 143.2, 150), seg(36, .6, 131.2, 142), seg(7, .7, 68, 130, 1.75), seg(14, .6, 58.4, 66.6, 1.75), seg(28, .5, 50.8, 57)])
    tri = np.abs((a / TAU * 42 + 10.5) % 1 - .5) * 2; ray = smooth(.06, -.06, tri - (1 - (r - 111.5) / 15)) * (r > 111.5) * (r < 126.5)   # carved sun-rays
    k = 18; b = (np.floor(a / TAU * k) + .5) / k * TAU; cx, cy = 136.6 * np.cos(b) / U, -136.6 * np.sin(b) / U                          # crescents and dots
    q = np.hypot(X - cx, Y - cy) * U; q2 = np.hypot(X - cx * 1.03, Y - cy * 1.03) * U; odd = np.floor(a / TAU * k) % 2 == 0
    moon = np.where(odd, smooth(3.9, 3.6, q) * smooth(2.7, 3.0, q2), np.maximum(smooth(1.7, 1.4, q), smooth(.42, .25, np.abs(q - 3.3))))
    k = 7; b = np.round((a + math.pi / 2) / TAU * k) / k * TAU - math.pi / 2; q = np.hypot(X - 100 * np.cos(b) / U, Y + 100 * np.sin(b) / U) * U
    seat = np.maximum(smooth(.55, .3, np.abs(q - 19.5)), smooth(2.4, 2.0, q))                                                           # where the seven pieces stand
    gold = np.maximum.reduce([ringc(54.2, 1.5), ringc(71.2, .7), ringc(128.4, .7), ringc(146.6, .8), moon * .95, seat * .9]) * (r < 151)
    Z = Z - .028 * cut - .012 * ray + .004 * gold + .028 * ringc(54.2, 1.9)
    wear = fbm(X * 1.6, Y * 1.6, 7, 9); flatring = (r > 67.5) * (r < 130)
    Z = Z + (.012 * wear - .03 * smooth(.34, .62, fbm(X * 1.0, Y * 1.0, 6, 88))) * np.where(flatring, .25, 1.) * (r > 50.5) * (r < 149)
    col = cmix(smooth(-.5, .5, wear), rgb('#322d3a'), rgb('#5d5561')); col = cmix(np.maximum(cut, ray) * .8, col, rgb('#120f18')); col = cmix(gold, col, rgb('#f0bb5c'))
    ko = 1.62 / (50.2 / U); Xo, Yo, ro = X * ko, Y * ko, rw * ko          # molten light: spiral convection, as in the flat tile
    an = np.arctan2(Yo, Xo) + 1.6 * np.log(np.maximum(ro, .05)); sw = fbm(np.cos(an) * 2.2 + ro * 1.2, np.sin(an) * 2.2, 6, 17); e, _, _ = voronoi(Xo * 2.1 + sw * .9, Yo * 2.1 + sw * .9, 6)
    mol = np.clip(.42 + .70 * sw + .34 * (1 - smooth(0, .16, e)) + .55 * np.exp(-(ro / .75) ** 2), .12, 1) * smooth(1.63, 1.58, ro)
    Z = Z + .03 * sw * (r < 49.5)
    n = flat.tmat(.62, 0, .35, 8, [(0, (0, 0, 0)), (.15, (.65, .10, .01)), (.5, (1, .33, .03)), (1, (1, .66, .20))])
    pr = principled(n); at = n.node_tree.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'gol'; n.node_tree.links.new(at.outputs['Fac'], pr.inputs['Metallic'])
    pr.inputs['Emission Strength'].links[0].from_node.inputs[1].default_value = 1.9
    relief_mesh(X, Y, np.maximum(Z, 0) + .004, r < R_WELL + .4, with_alpha(n), {'rgh': 1 - .45 * gold, 'emi': mol, 'gol': gold * .85, 'a': smooth(R_WELL + .3, R_WELL - .5, r)}, {'col': col}, 'sunwell')
    point((0, 0, .95), 110, (1, .60, .24), .5)
    catcher(-.002, R_SLAB / U - .06)
    return dict(glowing=.3, thresh=1.5, stand=STAND['sunwell'])

# ---------------------------------------------------------------- the slab
def slab(samples):
    stage(samples)
    prof = [(.5, 0), (60, 0), (120, 0), (150, 0)] + [(q, 0) for q in np.arange(156, 447, 2.)] + [(448, 0), (450, 0), (451.0, 0), (451.4, -.012), (452.2, -.012), (452.6, 0),
            (460, 0), (470, 0), (480, 0), (486.4, 0), (486.8, -.012), (487.6, -.012), (488, 0), (491.5, 0), (491.9, .005), (496.1, .005), (496.5, 0), (498.4, 0),
            (499.2, -.006), (500.6, -.034), (502.0, -.085), (502.8, -.15), (503, -.20), (503, -.31), (501.7, -.35), (501.7, -.57), (503, -.61), (503, -.83), (502.7, -.875), (501.4, -.9), (470, -.9)]
    R = np.array([p[0] for p in prof]) / U; ZP = np.array([p[1] for p in prof]); th = np.linspace(0, TAU, 2881)
    RR, TH = np.meshgrid(R, th, indexing='ij'); ZZ = np.repeat(ZP[:, None], len(th), 1); rp = RR * U
    X, Y = RR * np.cos(TH), -RR * np.sin(TH)                              # TH is the game's angle
    top = (ZZ > -.02) & (np.arange(len(R))[:, None] < len(R) - 12)
    ch = np.zeros_like(RR)
    for k in range(6):                                                    # six channels between the provinces
        dth = (TH - math.radians(30 + 60 * k) + math.pi) % TAU - math.pi
        ch = np.maximum(ch, smooth(4.7, 2.0, rp * np.abs(np.sin(dth))) * (np.cos(dth) > 0))
    ch = ch * smooth(159, 166, rp) * smooth(449, 442, rp) * top
    gold = ((rp > 491.7) & (rp < 496.3) & top).astype(float); bezel = smooth(449, 453, rp) * smooth(490, 487, rp) * top
    f = fbm(X * .5, Y * .5, 5, 5)
    col = cmix(ch * .55, cmix(smooth(-.5, .6, f), rgb('#14121a'), rgb('#1c1a23')), rgb('#0a090e')); col2 = cmix(ch * .55, np.broadcast_to(rgb('#29252f'), col.shape), rgb('#111016'))
    col = cmix(gold, col, rgb('#eab04e')); col2 = cmix(gold, col2, rgb('#eab04e'))
    n = Nodes('slab'); v = n.ramp(n.noise(1.6, 7, .62, n.pos()), [(.32, (0, 0, 0)), (.72, (1, 1, 1))])
    c = n.mix(n.math('MULTIPLY', v, n.attr('var')), n.acol('col'), n.acol('col2'))
    n.finish(n('BsdfPrincipled', {'Base Color': c, 'Metallic': n.attr('gol'), 'Roughness': n.attr('rgh'),
                                  'Normal': n.bump(n.noise(11, 8, .65, n.pos()), n.math('MULTIPLY', n.attr('bmp'), .28), .02)}))
    relief_mesh(X, Y, ZZ - .095 * ch, np.ones(RR.shape, bool), n.m, {'gol': gold * .95, 'rgh': .56 - .26 * gold - .06 * bezel - .22 * ch, 'var': 1 - .7 * bezel - gold, 'bmp': 1 - .75 * bezel - .8 * gold}, {'col': col, 'col2': col2}, 'slab')
    g = metal()
    for k in range(6):                                                    # gold studs on the bezel, at the channel angles
        a = math.radians(30 + 60 * k); x, y, _ = plane_to_world(500 + 468.5 * math.cos(a), 500 + 468.5 * math.sin(a))
        lathe([(.135, -.01), (.135, .012), (.118, .040), (.075, .066), (.002, .078)], g, 28, smooth=True, M=T(x, y, 0))
        lathe([(.175, -.01), (.175, .008), (.150, .008)], g, 36, M=T(x, y, 0))
    catcher(-.9)
    return dict(glowing=.15, thresh=1.6, edge=18)

# ---------------------------------------------------------------- finishing: crop, WebP, board.json
def bleed(col, A):
    """Carry the edge colours out under the transparent pixels, so lossy chroma has nothing dark to pull in."""
    known = (A > .03).astype(np.float64); out = col * known
    for sig in (1.2, 3, 8, 24):
        bw = blur(known, sig); fill = blur(out * known, sig) / np.maximum(bw, 1e-4); m = (known < .5) & (bw > .02)
        out = np.where(m, fill, out); known = np.maximum(known, m)
    return out

def decode(path):
    """Image file -> uint8 RGBA, top row first (through ffmpeg, so it is what a browser would get)."""
    wh = subprocess.run([FFMPEG.replace('ffmpeg', 'ffprobe'), '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path], capture_output=True, text=True, check=True).stdout.strip().split(',')
    raw = subprocess.run([FFMPEG, '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(int(wh[1]), int(wh[0]), 4)

def finish_layer(name, a, outdir, exposure=1.0, glowing=.3, thresh=1.3, edge=0, stand=None):
    a = a[::-1]; rgb_, al = a[..., :3], a[..., 3:4]                        # top row first from here on
    b = bloom(rgb_, glowing, thresh, (.003, .010)); ba = np.clip(tone(b, exposure).max(-1, keepdims=True), 0, 1) * .85
    A = al + (1 - al) * ba; A = np.clip((A - .012) / .988, 0, 1)
    if edge:                                                              # a shadow must not end in a hard line at the frame
        y, x = np.mgrid[0:PXH, 0:PXW]; A = A * (smooth(0, edge, x) * smooth(PXW - 1, PXW - 1 - edge, x) * smooth(0, edge, y) * smooth(PXH - 1, PXH - 1 - edge, y))[..., None]
    A = A * (blur(A, 2.) > 1.5 / 255)                                    # no stray specks of shadow
    col = tone((rgb_ + b) / np.maximum(A, .02), exposure)
    ys, xs = np.nonzero(A[..., 0] > 2.5 / 255); pad = 6
    x0, y0 = max(0, (xs.min() - pad) // 2 * 2), max(0, (ys.min() - pad) // 2 * 2)
    x1, y1 = min(PXW, -((-(xs.max() + 1 + pad)) // 2) * 2), min(PXH, -((-(ys.max() + 1 + pad)) // 2) * 2)
    col, A = col[y0:y1, x0:x1], A[y0:y1, x0:x1]; col = bleed(col, A)
    rs = np.random.default_rng(2); A = np.where((A > 0) & (A < 1), np.clip(A + (rs.random(A.shape) - .5) / 255, 0, 1), A)
    os.makedirs(outdir, exist_ok=True); png = os.path.join(SCRATCH, 'tmp', f'{name}-{os.getpid()}.png'); webp = os.path.join(outdir, name + '.webp')
    save(png, np.concatenate([col, A], -1)[::-1])
    subprocess.run([CWEBP, '-quiet', '-q', '90', '-m', '6', '-alpha_q', '100', '-sharp_yuv', png, '-o', webp], check=True)
    src, back = decode(png), decode(webp); os.remove(png)
    assert back.shape == src.shape, (back.shape, src.shape)
    da = int(np.abs(back[..., 3].astype(int) - src[..., 3].astype(int)).max()); vis = src[..., 3] > 200
    dc = float(np.abs(back[..., :3].astype(int) - src[..., :3].astype(int))[vis].mean()) if vis.any() else 0.
    assert da <= 1, f'alpha did not survive WebP: max difference {da}'
    box = dict(file=name + '.webp', x=x0 / 2 + FRAME['x'], y=y0 / 2 + FRAME['y'], w=(x1 - x0) / 2, h=(y1 - y0) / 2)
    box = {k: (int(v) if isinstance(v, float) and v == int(v) else v) for k, v in box.items()}
    if stand is not None: box['standZ'] = stand                          # extra: world height of the ground under the pieces
    jp = os.path.join(outdir, 'board.json')
    with open(os.path.join(outdir, '.board.lock'), 'w') as lk:           # several layers may be rendering at once
        fcntl.flock(lk, fcntl.LOCK_EX)
        j = json.load(open(jp)) if os.path.exists(jp) else {}
        j['frame'] = FRAME; L = j.get('layers', {}); L[name] = box; j['layers'] = {k: L[k] for k in NAMES if k in L}
        with open(jp, 'w') as fh: fh.write('{ "frame": ' + json.dumps(j['frame']) + ',\n  "layers": {\n' + ',\n'.join(f'    "{k}": {json.dumps(v)}' for k, v in j['layers'].items()) + '\n  }\n}\n')
    print(f'LAYER {name} {x1 - x0}x{y1 - y0}px {os.path.getsize(webp)} bytes box={box} alpha max diff {da}, colour mean diff {dc:.2f}', flush=True)
    log(f'{name} rendered ({x1 - x0}x{y1 - y0})')

def log(msg):
    with open(os.path.join(SCRATCH, 'progress.log'), 'a') as fh: fh.write(time.strftime('%H:%M ') + msg + '\n')

# ---------------------------------------------------------------- checks
def outline_px(n=400):
    """The contract's plain outlines as pixel polylines: six wedges, the well circle, the slab circle."""
    P = []
    for i in range(6):
        a0 = math.radians(-90 + 60 * i - HALF); a1 = math.radians(-90 + 60 * i + HALF); t = np.linspace(a0, a1, n)
        seq = [(R_IN * np.cos(t), R_IN * np.sin(t)), (np.linspace(R_IN, R_OUT, n) * math.cos(a1), np.linspace(R_IN, R_OUT, n) * math.sin(a1)),
               (R_OUT * np.cos(t[::-1]), R_OUT * np.sin(t[::-1])), (np.linspace(R_OUT, R_IN, n) * math.cos(a0), np.linspace(R_OUT, R_IN, n) * math.sin(a0))]
        P.append(np.concatenate([np.stack(plane_to_px(500 + x, 500 + y), -1) for x, y in seq]))
    t = np.linspace(0, TAU, 6 * n)
    for rr in (R_WELL, R_SLAB): P.append(np.stack(plane_to_px(500 + rr * np.cos(t), 500 + rr * np.sin(t)), -1))
    return P

def composite(outdir, bg=(.040, .036, .055)):
    j = json.load(open(os.path.join(outdir, 'board.json'))); img = np.empty((PXH, PXW, 3)); img[:] = bg; lay = {}
    for k, L in j['layers'].items():
        a = decode(os.path.join(outdir, L['file'])).astype(np.float64) / 255; x0 = round((L['x'] - FRAME['x']) * 2); y0 = round((L['y'] - FRAME['y']) * 2)
        assert a.shape[1] == round(L['w'] * 2) and a.shape[0] == round(L['h'] * 2), (k, a.shape, L)
        v = img[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]; v[:] = a[..., :3] * a[..., 3:] + v * (1 - a[..., 3:]); lay[k] = (a, x0, y0)
    return img, lay, j

def check(outdir):
    img, lay, j = composite(outdir); save(os.path.join(SCRATCH, 'board-composite.png'), img[::-1])
    P = outline_px(); ov = img.copy()
    for i, p in enumerate(P):
        c = (0., 1., 1.) if i < 6 else (1., .2, 1.)
        for dx in (0, 1):
            for dy in (0, 1):
                x = np.clip(np.round(p[:, 0]).astype(int) + dx, 0, PXW - 1); y = np.clip(np.round(p[:, 1]).astype(int) + dy, 0, PXH - 1); ov[y, x] = c
    save(os.path.join(SCRATCH, 'board-check.png'), ov[::-1])
    # rough figure from the finished layers; `borders` measures the ground alone
    rep = []
    for i, name in enumerate(PROV):
        if name not in lay: continue
        a, x0, y0 = lay[name]; A = np.zeros((PXH, PXW)); A[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = a[..., 3]
        offs = march(A, i); rep.append((name, len(offs), float(np.median(offs)), float(offs.min()), float(offs.max())))
    for name, n, med, lo, hi in rep: print(f'BORDER {name} (finished layer, so shadows and overhanging props count too): {n} samples, half-opaque edge {med:+.2f} screen units inside the plain outline (range {lo:+.2f} .. {hi:+.2f})', flush=True)
    log('alignment check written'); return rep

def march(A, i):
    """Offsets (screen units, + = inside) of the half-opaque edge of alpha map A from province i's plain outline."""
    offs = []; ax = math.radians(-90 + 60 * i)
    for side in ('in', 'out', 'left', 'right'):
        for u in np.linspace(.06, .94, 60):
            if side in ('in', 'out'): rr = R_IN if side == 'in' else R_OUT; an = ax + math.radians(HALF) * (2 * u - 1); nx, ny = math.cos(an), math.sin(an); sg = 1 if side == 'in' else -1
            else: rr = R_IN + (R_OUT - R_IN) * u; an = ax + math.radians(HALF) * (-1 if side == 'left' else 1); sg = 1 if side == 'left' else -1; nx, ny = -math.sin(an), math.cos(an)
            bx, by = 500 + rr * math.cos(an), 500 + rr * math.sin(an)
            t = np.arange(-9, 9.01, .125); px, py = plane_to_px(bx + sg * nx * t, by + sg * ny * t)       # t > 0 is inside the wedge
            al = A[np.clip(np.round(py).astype(int), 0, PXH - 1), np.clip(np.round(px).astype(int), 0, PXW - 1)]
            k = np.nonzero(al >= .5)[0]
            if len(k) and k[0] > 0: offs.append(t[k[0]] * math.hypot(nx, ny * .66))
    return np.array(offs)

def borders():
    """Render each province's ground alone (no shadow, no props) and measure its outline against the contract's."""
    for i, name in enumerate(PROV):
        province(name, 8); s = bpy.context.scene; s.cycles.use_denoising = False
        for o in s.objects:
            if o.type == 'MESH' and o.name.split('.')[0] not in (name, 'water'): o.hide_render = True
        o = march(render()[::-1][..., 3], i)
        msg = f'{name}: ground outline sits {np.median(o):+.2f} screen units inside the plain wedge (median of {len(o)}; from {o.min():+.2f} to {o.max():+.2f})'
        print('BORDERS ' + msg, flush=True); log('border ' + msg)

def markers():
    """Render tiny lights at known plane points and measure where they land."""
    stage(16); s = bpy.context.scene; s.cycles.use_denoising = False; g = glow('mark', (1, 1, 1), 3); pts = [(500, 500, 0.), (850, 500, 0.), (500, 150, 0.), (500, 500, 1.)]
    for i in range(6):
        for rr in (R_IN, R_OUT):
            for sg in (-1, 1): an = math.radians(-90 + 60 * i + sg * HALF); pts.append((500 + rr * math.cos(an), 500 + rr * math.sin(an), 0.))
    for k in range(12): an = TAU * k / 12 + .2; pts += [(500 + R_WELL * math.cos(an), 500 + R_WELL * math.sin(an), 0.), (500 + R_SLAB * math.cos(an), 500 + R_SLAB * math.sin(an), 0.)]
    for x, y, z in pts: ico(.06, g, 3, plane_to_world(x, y, z))
    a = render()[::-1][..., 3]; err = []
    for x, y, z in pts:
        px, py = plane_to_px(x, y, z); x0, y0 = int(round(px)) - 9, int(round(py)) - 9; w = a[max(y0, 0):y0 + 19, max(x0, 0):x0 + 19]
        yy, xx = np.mgrid[max(y0, 0):max(y0, 0) + w.shape[0], max(x0, 0):max(x0, 0) + w.shape[1]]
        if w.sum() < 1: err.append((9e9, 9e9)); continue
        err.append((float((w * (xx + .5)).sum() / w.sum() - px), float((w * (yy + .5)).sum() / w.sum() - py)))
    e = np.array(err); worst = float(np.hypot(e[:, 0], e[:, 1]).max())
    print(f'MARKERS {len(pts)} points: worst error {worst:.3f} px = {worst / 2:.3f} screen units; mean {np.hypot(e[:, 0], e[:, 1]).mean():.3f} px', flush=True)
    log(f'camera markers: worst {worst / 2:.3f} screen units')

if __name__ == '__main__':
    A = args() + ['all', '128', OUT][len(args()):]
    os.makedirs(os.path.join(SCRATCH, 'tmp'), exist_ok=True)
    if A[0] == 'check': check(A[2])
    elif A[0] == 'markers': markers()
    elif A[0] == 'borders': borders()
    else:
        for t in NAMES if A[0] == 'all' else A[0].split(','):
            t0 = time.time(); kw = province(t, int(A[1])) if t in PROV else globals()[t](int(A[1]))
            t1 = time.time(); a = render(); print(f'TIME {t}: build {t1 - t0:.1f}s render {time.time() - t1:.1f}s', flush=True)
            finish_layer(t, a, A[2], **kw)
