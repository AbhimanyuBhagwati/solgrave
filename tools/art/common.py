"""Solgrave art kit: shared geometry, materials, light, render and finishing helpers.

Every picture is rendered by Cycles to a linear float EXR with a transparent film, then finished
here in numpy (background, bloom, tone curve, vignette), so the whole set shares one look.
"""
import bpy, os, sys, math, random, tempfile
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSETS = os.path.join(ROOT, 'assets')
TAU = math.tau

def lin(h):
    """'#rrggbb' -> linear rgb tuple"""
    h = h.lstrip('#')
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

HOUSES = {'vael': '#f0b23c', 'morrow': '#9a7bff', 'thorne': '#e5484d', 'ilex': '#2fc6a4'}
INK, GOLD, EMBER, UMBRA, BONE = (lin(c) for c in ('#07060c', '#e9c46a', '#ff7a2a', '#6b3fa0', '#efe6d2'))

def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

# ---------------------------------------------------------------- scene
def reset(w, h, samples=96, ambient=(.10, .09, .16), strength=.6):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .02
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 24
    s.cycles.sample_clamp_indirect = 6
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.color_depth = '32'
    wd = bpy.data.worlds.new('w'); s.world = wd
    wd.use_nodes = True
    nt = wd.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (*ambient, 1); bg.inputs[1].default_value = strength
    return s

def camera(loc, target, lens=50, ortho=None):
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c)
    bpy.context.scene.collection.objects.link(o)
    d = Vector(target) - Vector(loc)
    up = 'Y'
    o.matrix_world = Matrix.Translation(loc) @ d.to_track_quat('-Z', up).to_matrix().to_4x4()
    c.lens = lens; c.clip_end = 5000
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    bpy.context.scene.camera = o
    bpy.context.view_layer.update()
    return o

def fit_ortho(cam, fill=.85):
    """Centre an orthographic camera on every visible mesh so that it fills `fill` of the frame."""
    dg = bpy.context.evaluated_depsgraph_get(); inv = cam.matrix_world.inverted()
    lo = np.full(2, 1e9); hi = -lo
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.get('nofit'): continue
        m = o.evaluated_get(dg).to_mesh(); M = inv @ o.matrix_world
        a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
        q = a @ np.array(M.to_3x3()).T + np.array(M.translation)
        lo = np.minimum(lo, q[:, :2].min(0)); hi = np.maximum(hi, q[:, :2].max(0))
    c = (lo + hi) / 2
    cam.matrix_world = cam.matrix_world @ Matrix.Translation((c[0], c[1], 0))
    cam.data.ortho_scale = float((hi - lo).max() / fill)
    return (hi - lo) / (hi - lo).max() * fill

def area(loc, target, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = power; l.color = color
    o = bpy.data.objects.new('a', l); bpy.context.scene.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(loc) @ (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    return o

def sun(direction, power, color=(1, 1, 1), angle=.02):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = color; l.angle = angle
    o = bpy.data.objects.new('s', l); bpy.context.scene.collection.objects.link(o)
    o.matrix_world = Vector(direction).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    return o

def point(loc, power, color=(1, 1, 1), radius=.1):
    l = bpy.data.lights.new('p', 'POINT'); l.energy = power; l.color = color; l.shadow_soft_size = radius
    o = bpy.data.objects.new('p', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o

# ---------------------------------------------------------------- materials
class Nodes:
    """Tiny node-graph builder: n('ShaderNodeX', {input: value or socket}, attr=...) returns the node."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True
        s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def __call__(s, kind, ins=None, **kw):
        n = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (ins or {}).items(): s.put(n.inputs[k], v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        elif sock.type == 'RGBA' and len(v) == 3: sock.default_value = (*v, 1)
        else: sock.default_value = v
    def math(s, op, a, b=0.0, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]
    def mix(s, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def ramp(s, f, stops):
        n = s.t.nodes.new('ShaderNodeValToRGB'); s.put(n.inputs[0], f)
        e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops):
            x.position = p; x.color = (*c, 1) if len(c) == 3 else c
        return n.outputs[0]
    def attr(s, name): return s('Attribute', attribute_name=name).outputs['Fac']
    def acol(s, name): return s('Attribute', attribute_name=name).outputs['Color']
    def pos(s): return s('NewGeometry').outputs['Position']
    def obj(s): return s('TexCoord').outputs['Object']
    def noise(s, scale, detail=4, rough=.55, vec=None):
        return s('TexNoise', {'Vector': vec or s.obj(), 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]
    def bump(s, h, strength=.3, dist=.02):
        return s('Bump', {'Height': h, 'Strength': strength, 'Distance': dist}).outputs[0]
    def finish(s, shader):
        s.t.links.new(shader.outputs[0], s.out.inputs[0]); return s.m

def stone(name='basalt', col=(.030, .028, .040), rough=.55, var=2.2, scale=6, bump=.35):
    n = Nodes(name); f = n.noise(scale, 6)
    c = n.mix(n.ramp(f, [(.35, (0, 0, 0)), (.7, (1, 1, 1))]), col, tuple(min(1, x * var) for x in col))
    return n.finish(n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Normal': n.bump(n.noise(scale * 4, 6), bump, .03)}))

def metal(name='gold', col=(.90, .56, .20), rough=.27, metallic=1.0):
    n = Nodes(name)
    r = n.math('ADD', n.math('MULTIPLY', n.noise(9), .18), rough - .09)
    return n.finish(n('BsdfPrincipled', {'Base Color': col, 'Metallic': metallic, 'Roughness': r}))

def paint(name, col, rough=.5, emit=0.0, zlo=0.0, zhi=2.0, dark=.35):
    """Painted cloth: darker toward the hem like a washed miniature."""
    n = Nodes(name)
    z = n('SeparateXYZ', {0: n.pos()}).outputs[2]
    f = n('MapRange', {0: z, 1: zlo, 2: zhi}).outputs[0]
    c = n.mix(f, tuple(x * dark for x in col), col)
    return n.finish(n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Coat Weight': .15,
        'Emission Color': col, 'Emission Strength': emit, 'Normal': n.bump(n.noise(22), .12, .02)}))

def glow(name, col, strength=5.0):
    n = Nodes(name)
    return n.finish(n('Emission', {'Color': col, 'Strength': strength}))

def crystal_mat(name, col, strength=1.6):
    """Glassy lit crystal: saturated heart, pale bright edges, real gloss on the facets."""
    n = Nodes(name)
    fw = n('LayerWeight', {'Blend': .35}).outputs['Facing']
    pale = tuple(.45 + .55 * x for x in col)
    c = n.mix(fw, col, pale)
    return n.finish(n('BsdfPrincipled', {'Base Color': tuple(x * .6 for x in col), 'Roughness': .12, 'Coat Weight': .6,
        'Emission Color': c, 'Emission Strength': n.math('ADD', n.math('MULTIPLY', fw, strength * 1.3), strength * .45)}))

def flame_mat(name='flame', hot=(1, .75, .30), mid=(1, .30, .04), cool=(.75, .05, .01), zlo=0, zhi=1, strength=7.0):
    n = Nodes(name)
    z = n('SeparateXYZ', {0: n.pos()}).outputs[2]
    h = n('MapRange', {0: z, 1: zlo, 2: zhi}).outputs[0]
    fw = n('LayerWeight', {'Blend': .5}).outputs['Facing']
    f = n.math('ADD', n.math('MULTIPLY', h, .75), n.math('MULTIPLY', fw, .55), True)
    c = n.ramp(f, [(0, hot), (.45, mid), (1, cool)])
    e = n('Emission', {'Color': c, 'Strength': n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', 1.0, f), strength), .8)})
    a = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.math('POWER', fw, 2.2)), .8, True)
    return n.finish(n('MixShader', {0: a, 1: n('BsdfTransparent'), 2: e}))

# ---------------------------------------------------------------- geometry
def mesh(name, v, f, mat, smooth=False, M=None):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(p) for p in v], [], f); m.update()
    if mat: m.materials.append(mat)
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if M is not None: o.matrix_world = M
    return o

def bevel(o, w=.015, seg=2):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = .6
    return o

def lathe(prof, mat, seg=24, fold=None, sx=1, sy=1, smooth=False, M=None, warp=None, cap=True):
    """Revolve [(r,z)]. fold=(amp,count,phase): pleats growing toward the first profile point.
    warp(x,y,z,t)->(x,y,z) bends the result."""
    v, f = [], []; n = len(prof)
    for i, (r, z) in enumerate(prof):
        t = i / (n - 1)
        for k in range(seg):
            a = TAU * k / seg; q = r
            if fold: q *= 1 + fold[0] * (1 - t) ** .7 * math.cos(fold[1] * a + (fold[2] if len(fold) > 2 else 0))
            p = (q * math.cos(a) * sx, q * math.sin(a) * sy, z)
            v.append(warp(*p, t) if warp else p)
    for i in range(n - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            f.append((a, b, b + seg, a + seg))
    if cap:
        f.append(tuple(range(seg - 1, -1, -1))); f.append(tuple(range((n - 1) * seg, n * seg)))
    return mesh('lathe', v, f, mat, smooth, M)

def tube(pts, rad, mat, seg=8, smooth=False, cap=True):
    """Swept tube through pts; rad is a number or one radius per point."""
    pts = [Vector(p) for p in pts]; n = len(pts)
    if not hasattr(rad, '__len__'): rad = [rad] * n
    v, f = [], []; ref = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if ref is None: ref = d.orthogonal().normalized()
        ref = (ref - d * ref.dot(d)).normalized(); b = d.cross(ref)
        for k in range(seg):
            a = TAU * k / seg
            v.append(p + (ref * math.cos(a) + b * math.sin(a)) * rad[i])
    for i in range(n - 1):
        for k in range(seg):
            a, c = i * seg + k, i * seg + (k + 1) % seg
            f.append((a, c, c + seg, a + seg))
    if cap: f.append(tuple(range(seg - 1, -1, -1))); f.append(tuple(range((n - 1) * seg, n * seg)))
    return mesh('tube', v, f, mat, smooth)

def plate(outline, thick, mat, bev=.01, M=None):
    """Flat outline [(x,z)] given thickness along Y."""
    n = len(outline); t = thick / 2
    v = [(x, -t, z) for x, z in outline] + [(x, t, z) for x, z in outline]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = mesh('plate', v, f, mat, False, M)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return bevel(o, bev, 2) if bev else o

def keen(edge, spine, thick, mat, M=None):
    """Ground blade: `edge` and `spine` are matching [(x,z)] lists; thick at the spine side, sharp at the edge."""
    n = len(edge); v = []
    for (ex, ez), (sx, sz) in zip(edge, spine):
        mx, mz = sx + (ex - sx) * .45, sz + (ez - sz) * .45
        v += [(ex, 0, ez), (mx, -thick / 2, mz), (sx, -thick * .3, sz), (sx, thick * .3, sz), (mx, thick / 2, mz)]
    f = []
    for i in range(n - 1):
        for k in range(5):
            a, b = i * 5 + k, i * 5 + (k + 1) % 5
            f.append((a, b, b + 5, a + 5))
    f += [(4, 3, 2, 1, 0), tuple((n - 1) * 5 + k for k in range(5))]
    return mesh('keen', v, f, mat, False, M)

def crystal(length, r, mat, seg=6, waist=.35, M=None, seed=0):
    rnd = random.Random(seed); v = [(0, 0, -length * waist)]
    for z, q in ((-length * .06, 1), (length * .16, .86)):
        for k in range(seg):
            a = TAU * k / seg + rnd.uniform(-.15, .15)
            v.append((q * r * math.cos(a), q * r * math.sin(a), z + rnd.uniform(-.05, .05) * length))
    v.append((0, 0, length * (1 - waist)))
    f = [(0, 1 + (k + 1) % seg, 1 + k) for k in range(seg)]
    f += [(1 + k, 1 + (k + 1) % seg, 1 + seg + (k + 1) % seg, 1 + seg + k) for k in range(seg)]
    f += [(1 + seg + k, 1 + seg + (k + 1) % seg, 1 + 2 * seg) for k in range(seg)]
    return mesh('crystal', v, f, mat, False, M)

def ico(r, mat, sub=1, loc=(0, 0, 0), smooth=False, scale=(1, 1, 1), jitter=0, seed=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object; o.data.materials.append(mat); o.scale = scale
    if smooth: o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    if jitter:
        rnd = random.Random(seed)
        for w in o.data.vertices: w.co *= 1 + rnd.uniform(-jitter, jitter)
    return o

def torus(R, r, mat, M=None, seg=64, rs=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=rs)
    o = bpy.context.object; o.data.materials.append(mat)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    if M is not None: o.matrix_world = M
    return o

def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R(deg, axis): return Matrix.Rotation(math.radians(deg), 4, axis)
def S(x, y=None, z=None): return Matrix.Diagonal((x, y or x, z or x, 1))
def aim(p, d): return Matrix.Translation(p) @ Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4()

class Group:
    """Collects the objects made inside `with Group() as g:` so they can be moved together."""
    def __enter__(s): s.before = set(bpy.data.objects); return s
    def __exit__(s, *a):
        bpy.context.view_layer.update()
        s.objs = [o for o in bpy.data.objects if o not in s.before]
    def move(s, M):
        for o in s.objs: o.matrix_world = M @ o.matrix_world
        bpy.context.view_layer.update(); return s

def instances(src, mats):
    """Linked copies of the object list `src` at each matrix; the originals are hidden."""
    bpy.context.view_layer.update()
    base = [(o, o.matrix_world.copy()) for o in src]
    for M in mats:
        for o, b in base:
            c = o.copy(); bpy.context.scene.collection.objects.link(c); c.matrix_world = M @ b
    for o, _ in base: o.hide_render = True; o['nofit'] = 1

def embers(n, fn, mat, seed=1):
    """n tiny glowing flecks; fn(rnd) -> ((x,y,z), radius). Returned as one mesh."""
    rnd = random.Random(seed); v, f = [], []
    for _ in range(n):
        (x, y, z), r = fn(rnd); b = len(v); s = rnd.uniform(1, 2.2)
        v += [(x - r, y, z), (x, y - r, z), (x + r, y, z), (x, y + r, z), (x, y, z - r), (x + r * rnd.uniform(-1, 1), y, z + r * s)]
        f += [(b + i, b + (i + 1) % 4, b + 4) for i in range(4)] + [(b + i, b + (i + 1) % 4, b + 5) for i in range(4)]
    return mesh('embers', v, f, mat)

# ---------------------------------------------------------------- numpy noise and terrain
def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 982451653) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / 0xffffff

def noise(x, y, seed=0):
    ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    u, w = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    def g(a, b):
        t = _hash(ix + a, iy + b, seed) * TAU
        return np.cos(t) * (fx - a) + np.sin(t) * (fy - b)
    return ((g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - w) + (g(0, 1) * (1 - u) + g(1, 1) * u) * w) * 1.5

def fbm(x, y, oct=6, seed=0, gain=.5, ridged=False):
    s = 0; a = 1; t = 0
    for i in range(oct):
        v = noise(x * 2 ** i + i * 17.3, y * 2 ** i - i * 9.1, seed + i)
        s = s + a * ((1 - 2 * np.abs(v)) if ridged else v); t += a; a *= gain
    return s / t

def voronoi(x, y, seed=0, jitter=.9, full=False):
    """-> distance to nearest border, F1, cell id in 0..1 (full: also the vector to the cell's own site)"""
    ix, iy = np.floor(x), np.floor(y)
    f1 = np.full(x.shape, 9.); px = np.zeros_like(x); py = np.zeros_like(x); cid = np.zeros_like(x)
    pts = []
    for a in range(-2, 3):
        for b in range(-2, 3):
            cx, cy = ix + a, iy + b
            qx = cx + .5 + (_hash(cx, cy, seed) - .5) * jitter - x; qy = cy + .5 + (_hash(cx, cy, seed + 7) - .5) * jitter - y
            d = qx * qx + qy * qy; pts.append((qx, qy))
            m = d < f1; f1 = np.where(m, d, f1); px = np.where(m, qx, px); py = np.where(m, qy, py)
            cid = np.where(m, _hash(cx, cy, seed + 13), cid)
    e = np.full(x.shape, 9.)
    for qx, qy in pts:
        dx, dy = qx - px, qy - py; l = np.sqrt(dx * dx + dy * dy)
        e = np.where(l > 1e-6, np.minimum(e, ((px + qx) * dx + (py + qy) * dy) / 2 / np.maximum(l, 1e-6)), e)
    return (e, np.sqrt(f1), cid, px, py) if full else (e, np.sqrt(f1), cid)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def grid(size, n):
    a = np.linspace(-size / 2, size / 2, n); return np.meshgrid(a, a)

def terrain(X, Y, Z, mat, attrs=None, colors=None, smooth_shade=True):
    h, w = X.shape
    co = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(h * w).reshape(h, w)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    m = bpy.data.meshes.new('terrain'); m.vertices.add(len(co)); m.vertices.foreach_set('co', co.ravel())
    m.loops.add(q.size); m.loops.foreach_set('vertex_index', q.ravel().astype(np.int32))
    m.polygons.add(len(q)); m.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32))
    m.update(calc_edges=True)
    if smooth_shade: m.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    for k, a in (attrs or {}).items():
        m.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(a, X.shape).astype(np.float32).ravel())
    for k, c in (colors or {}).items():
        c = np.concatenate([c, np.ones(c.shape[:2] + (1,))], -1)
        m.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.astype(np.float32).ravel())
    m.materials.append(mat)
    o = bpy.data.objects.new('terrain', m); bpy.context.scene.collection.objects.link(o)
    return o

def cmix(f, a, b):
    f = np.asarray(f)[..., None]; return np.asarray(a) * (1 - f) + np.asarray(b) * f

# ---------------------------------------------------------------- finishing
def render():
    """Render the scene; returns linear premultiplied RGBA, row 0 at the bottom."""
    s = bpy.context.scene; p = os.path.join(tempfile.mkdtemp(), 'r.exr')
    s.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color' if 'Non-Color' in im.colorspace_settings.bl_rna.properties['name'].enum_items else im.colorspace_settings.name
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4); os.remove(p); return a

def blur(a, sig):
    h, w = a.shape[:2]; pad = int(min(sig * 3, min(h, w) - 1)); b = np.pad(a, ((pad, pad), (pad, pad), (0, 0)))
    H, W = b.shape[:2]
    g = np.exp(-2 * (math.pi * sig) ** 2 * (np.fft.fftfreq(H)[:, None] ** 2 + np.fft.rfftfreq(W)[None] ** 2))
    r = np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * g[..., None], s=(H, W), axes=(0, 1))
    return np.maximum(r[pad:pad + h, pad:pad + w], 0)

def bloom(rgb, amount, thresh=1.0, sizes=(.006, .02, .06)):
    l = rgb.max(-1, keepdims=True); hi = np.minimum(rgb * np.clip((l - thresh) / np.maximum(l, 1e-6), 0, 1), 12)
    w = rgb.shape[1]; return amount * sum(blur(hi, max(.7, s * w)) for s in sizes) / len(sizes)

def tone(x, exposure=1.0):
    x = x * exposure; y = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); y = np.clip(y, 0, 1)
    return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055)

def radial(w, h, cx=.5, cy=.5):
    """Distance from (cx,cy) in units of half the image height, plus angle."""
    y, x = np.mgrid[0:h, 0:w]; x = (x + .5 - cx * w) / (h / 2); y = (y + .5 - cy * h) / (h / 2)
    return np.hypot(x, y), np.arctan2(y, x), x, y

def save(path, rgba, quality=88):
    h, w = rgba.shape[:2]; jpg = path.endswith('.jpg')
    if rgba.shape[2] == 3: rgba = np.concatenate([rgba, np.ones((h, w, 1))], -1)
    rgba = rgba.copy()
    rgba[..., :3] += (np.random.default_rng(1).random((h, w, 1)) - .5) / 255   # dither: no banding in the darks
    im = bpy.data.images.new('out', w, h, alpha=not jpg); im.alpha_mode = 'STRAIGHT'
    im.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel()); im.update()
    im.file_format = 'JPEG' if jpg else 'PNG'
    path = os.path.join(ASSETS, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    im.filepath_raw = path; im.save(quality=quality) if jpg else im.save()
    print('SAVED', path, flush=True)

def finish_cutout(path, a, exposure=1.0, glowing=.8, thresh=1.2):
    """Transparent PNG. The bloom spills outside the piece as soft coloured alpha."""
    rgb, al = a[..., :3], a[..., 3:4]
    b = bloom(rgb, glowing, thresh, (.008, .03))
    tot = rgb + b; ba = np.clip(tone(b, exposure).max(-1, keepdims=True), 0, 1) * .85
    A = al + (1 - al) * ba
    A = np.clip((A - .004) / .996, 0, 1)
    save(path, np.concatenate([tone(tot / np.maximum(A, .02), exposure), A], -1))

def finish(path, a, bg=None, exposure=1.0, glowing=.7, thresh=1.0, vig=.5, sizes=(.006, .02, .06), quality=88):
    rgb = a[..., :3]
    if bg is not None: rgb = rgb + bg * (1 - a[..., 3:4])
    rgb = rgb + bloom(rgb, glowing, thresh, sizes)
    h, w = rgb.shape[:2]; y, x = np.mgrid[0:h, 0:w]
    r = np.hypot((x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1) / math.sqrt(2)
    rgb = rgb * (1 - vig * smooth(.45, 1.0, r))[..., None]
    save(path, tone(rgb, exposure), quality)
