"""Solgrave prop kit: build a model from simple parts, paint it, export it as GLB, check it and picture it.

The contract is tools/art3d/README.md. This kit does the parts of it that are the same for every prop and
structure, so a model script only has to describe shapes.

A model script (its file name must start with "prop"):

    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from propkit import *

    def rock_a():
        begin('rock-a')                          # empty scene, default materials
        rock(1.4, seed=3)                        # parts are ordinary Blender mesh objects
        finish()                                 # join, paint, export, check, picture, log

    run({'rock-a': rock_a})

    /opt/homebrew/bin/blender -b -P tools/art3d/props_rocks.py -- rock-a       (several names, or: all)
    add  nopreview  to skip the picture, and  dry  to try a model without touching assets/ (the file and its
    picture go to tools/art3d/_preview/NAME.DRY.glb and NAME.png).

What finish() does, in order:
  1. applies modifiers and transforms, joins every mesh object in the scene into one;
  2. paints it: a float colour per vertex (ambient occlusion from 24 cosine-weighted rays against the model
     and the ground, a soft top-down highlight, lighter worn edges, darker creases, and each material's own
     colour variation such as strata in rock), kept between 0.30 and 1.0 with flat open areas near 0.85;
  3. shades it: smooth by angle (35 degrees) unless a part says shade='flat' or shade='smooth';
  4. exports assets/models/props/NAME.glb (Y up, COLOR_0 as float RGB, no UVs) only if the README's own limits for
     that model (triangles, height, radius) and `node tools/art3d/glb.mjs check` both pass;
  5. renders tools/art3d/_preview/NAME.png from the exported file: front, three-quarter, back three-quarter and
     the game view (camera in the south, 45 degrees up), all in the game's own dusk light (low warm sun to the
     left and a little toward the camera, violet sky, cool fill from the right), tone-mapped as the game does
     it, with the model again at 80 and 40 pixels tall in the corner, which is how the game mostly shows it;
  6. appends a line to tools/art3d/_preview/progress-props.log.

Paint controls. Every part (object) can carry these, as keyword arguments of the helpers or with style():
    shade    'auto' (smooth by angle), 'flat' (facets), 'smooth' (round, whatever the angle)
    ao, edge, top    strength of occlusion, edge wear and top light for this part (default 1)
    occlude  False: the part does not cast occlusion on others (leaf quads, flames)
    fixed    a number: skip the paint and use this value (glow parts are always 1.0)
    tint     an (r, g, b) multiplier for the whole part, or one per vertex: this is where colour variation
             goes (stone blocks a little lighter or darker, leaves lighter at the top of a canopy)
recipe('rock', strata=.1) changes how one material is painted in this model; palette('leaf', '#2f4a40') changes
a material's own colour in this model. Both are called after begin().

Vertex colours are per vertex, so paint can only change where there are vertices: a large flat face takes its
colour from its corners. Put an edge loop where you want a shadow line or a worn edge to stop.

House style (keep every model inside it):
  * Readable from far away first: a strong silhouette and three or four clear colour areas. The game camera
    looks from the south (-Y), 45 degrees up; the sun stands low in the west-south-west (to the camera's left and
    a little toward it), so the front and left of a model are lit warm and its right side is in cool violet shade.
  * Foliage is a few big lobed clumps (clump(): lumpy flattened icospheres, shade='auto'), one dominant and the
    others smaller and lower, overlapping into one layered cloud. The paint makes the tops bright and warm and the
    undersides dark and cool. No smooth balls, no confetti of small leaves.
  * Stone is built from blocks and courses (masonry(), wall(), arch(), column(), box(bevel=...)), never one smooth
    lump. Wood is beams. Roofs are rows of plates (plates()). Rock is faceted (shade='flat') with strata in the paint.
  * Gold (`trim`) and `glow` are jewels: thin lines, small caps, a few points. Never a whole surface.
  * Motifs: the sun and the eclipse: discs, rings, rays, concentric arcs. Nothing Norse, nothing copied.
  * Nothing tall may lean out over a place where pieces stand.

Facts about the game that shape a model (from js/world/props.js and atmo.js, read 25 Dec 21:40):
  * Only `leaf`, `blossom` and `reed` are drawn two-sided. Every other surface is drawn from its front only, so a
    part must be a closed shape with outward faces, and a flat sheet (a banner, a roof seen from below) needs a
    second sheet facing the other way. In the picture a face seen from behind is a hole: look for holes.
  * Scattered props are turned at random, scaled 0.8 to 1.25 (trees about 0.6), sunk 0.06 into the ground and may
    stand on slopes: close the underside, and let nothing float if the ground tilts a little.
  * The vertex colours are the final colours (times the material colour): nothing is tinted afterwards.
  * The game raises `glow` to an emission strength of at least 2.5 and blooms it.
"""
import bpy, bmesh, os, sys, math, random, json, struct, subprocess, shutil, time, tempfile, zlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'models', 'props')
PREVIEW = os.path.join(HERE, '_preview')
LOG = os.path.join(PREVIEW, 'progress-props.log')
CHECKER = os.path.join(HERE, 'glb.mjs')
TAU = math.tau
SMOOTH_DEG = 35
LO, HI = .30, 1.0

# ---------------------------------------------------------------- the README's tables, as limits
SPECS = [  # (name prefix, kind, triangles, height range, footprint radius range, longest side range)
    # the instanced props: the game draws each of these hundreds of times (and twice more for shadows), so the
    # triangle limits here are the coordinator's tighter ones (25 Dec), not the README's
    ('tree-orchard', 'prop', 1800, (5.5, 7.0), (2.0, 2.6), None),
    ('tree-dusk', 'prop', 1800, (6.0, 9.0), (1.2, 2.0), None),
    ('tree-dead', 'prop', 1800, (5.0, 7.0), None, None),
    ('tree-ember', 'prop', 1800, (5.0, 6.0), None, None),
    ('bush', 'prop', 500, (1.0, 1.6), None, None),
    ('reed', 'prop', 300, (2.0, 2.6), None, None),
    ('rock', 'prop', 400, None, (.6, 2.2), None),
    ('crystal', 'prop', 450, (1.5, 6.0), None, None),
    ('spire', 'prop', 3000, (12.0, 22.0), (2.0, 4.0), None),
    ('salt', 'prop', 500, (1.5, 5.0), None, None),
    ('basalt', 'prop', 600, (2.0, 6.0), None, None),
    ('bones', 'prop', 2000, None, None, (8.0, 14.0)),
    ('site', 'structure', 700, (.18, .18), (2.3, 2.3), None),
    ('sunwell-ring', 'structure', 30000, (9.0, 11.0), (14.5, 14.5), None),
    ('lm-spires', 'structure', 15000, (10.0, 20.0), (0, 5.0), None),
    ('lm-', 'structure', 15000, (10.0, 14.0), (0, 5.0), None),
    ('ruin-', 'structure', 1500, (2.0, 7.0), None, None),
    ('standing-stone', 'structure', 1500, (2.0, 7.0), None, None),
    ('hut', 'structure', 2000, (1.0, 5.0), None, None),
    ('tent', 'structure', 2000, (1.0, 5.0), None, None),
    ('well', 'structure', 2000, (1.0, 5.0), None, None),
    ('brazier', 'structure', 2000, (1.0, 5.0), None, None),
    ('lantern-post', 'structure', 2000, (1.0, 5.0), None, None),
    ('fence', 'structure', 2000, (1.0, 5.0), None, None),
    ('shrine-small', 'structure', 2000, (1.0, 5.0), None, None),
]

def spec_for(name):
    for pre, kind, tris, h, r, length in SPECS:
        if name.startswith(pre): return dict(kind=kind, tris=tris, h=h, r=r, length=length)
    return dict(kind='prop', tris=5000, h=None, r=None, length=None)

# ---------------------------------------------------------------- colour and materials
def lin(h):
    """'#rrggbb' -> linear rgb tuple"""
    if not isinstance(h, str): return tuple(h)
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

# name: (colour, roughness, metallic, emission colour or None, emission strength)
PALETTE = {
    'rock': ('#958d82', .92, 0, None, 0),
    'stone': ('#c9c0ae', .88, 0, None, 0),
    'stone_dark': ('#57525f', .80, 0, None, 0),
    'wood': ('#8c6646', .82, 0, None, 0),
    'bark': ('#6b574a', .92, 0, None, 0),
    'leaf': ('#73945a', .75, 0, None, 0),
    'blossom': ('#f7ebe6', .80, 0, None, 0),
    'moss': ('#7c9150', .95, 0, None, 0),
    'reed': ('#a8a868', .75, 0, None, 0),
    'glass': ('#cdeaf5', .14, 0, None, 0),
    'salt': ('#eeeae4', .60, 0, None, 0),
    'basalt': ('#403c44', .62, 0, None, 0),
    'bone': ('#e2d7bd', .62, 0, None, 0),
    'bronze': ('#b38446', .50, .45, None, 0),
    'trim': ('#ecb94f', .38, .5, None, 0),
    'roof': ('#93614b', .82, 0, None, 0),
    'plaster': ('#dccfb8', .92, 0, None, 0),
    'cloth': ('#d0bfa2', .92, 0, None, 0),
    'dark': ('#2e2a30', .55, .3, None, 0),
    'glow': ('#ffc070', .50, 0, '#ffa040', 5.0),
}

# The game draws only these two-sided (js/world/props.js); every other material is drawn front faces only, so parts in
# other materials must be closed shapes with their faces pointing outward. The picture shows the same: a face seen from
# behind is a hole.
TWO_SIDED = ('leaf', 'blossom', 'reed')

# how each material is painted (see _paint): any key left out takes the DEFAULT
DEFAULT = dict(base=.80, ao=.85, top=.09, edge=.22, crease=.10, mottle=0., mscale=1.3, strata=0., sthick=.32, warm=0.,
               ground=0., gzone=1.2, shadow=(.93, .94, 1.), light=(1., 1., 1.), aopow=.85)
# shadow / light: the colour the paint leans to where it is dark / bright (a multiplier, at most 1). This is the
# "top-light to shadow colour change": foliage goes from a warm bright top to a cool dark underside.
RECIPES = {
    'rock': dict(mottle=.07, strata=.09, warm=.03, ground=.10),
    'stone': dict(mottle=.05, warm=.025, ground=.14),
    'stone_dark': dict(mottle=.06, warm=.02, ground=.10, edge=.30),
    'wood': dict(mottle=.08, mscale=2.5, ground=.10),
    'bark': dict(mottle=.10, mscale=2.2, ground=.12),
    'leaf': dict(edge=0, crease=0, base=.68, top=.42, ao=1., aopow=.65, shadow=(.50, .76, .90), light=(1., 1., .90)),
    'blossom': dict(edge=0, crease=0, base=.70, top=.40, ao=1., aopow=.65, shadow=(.74, .52, .72), light=(1., .98, .95)),
    'moss': dict(mottle=.10, mscale=2.0, edge=.05),
    'reed': dict(edge=0, crease=0, shadow=(.70, .85, .80)),
    'glass': dict(ao=.55, edge=.25, top=.10),
    'salt': dict(mottle=.04, strata=.05, sthick=.22, ground=.06),
    'basalt': dict(mottle=.07, edge=.30, ground=.08),
    'bone': dict(mottle=.05, mscale=2.0, ground=.10, warm=.03),
    'bronze': dict(mottle=.08, mscale=2.5, edge=.30),
    'trim': dict(ao=.7, edge=.25, mottle=.04),
    'roof': dict(mottle=.06, ground=0),
    'plaster': dict(mottle=.05, mscale=.9, ground=.16, warm=.02),
    'cloth': dict(mottle=.04, ground=.10),
    'dark': dict(edge=.35),
    'glow': dict(fixed=1.0),
}

_S = dict(name=None, pal={}, rec={}, t0=0.)

def begin(name):
    """Start a model: empty scene, the default palette and paint recipes. Returns a random.Random seeded from the name."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _S.update(name=name, pal={k: list(v) for k, v in PALETTE.items()}, rec={k: dict(DEFAULT, **v) for k, v in RECIPES.items()}, t0=time.time())
    return random.Random(zlib.crc32(name.encode()))

def palette(name, color=None, rough=None, metal=None, emit=None, strength=None):
    """Change a material for this model only. Call it before the first part that uses the material."""
    p = _S['pal'][name]
    for i, v in enumerate((color, rough, metal, emit, strength)):
        if v is not None: p[i] = v

def recipe(name, **kw):
    """Change how a material is painted in this model, e.g. recipe('rock', strata=.14, sthick=.5)."""
    _S['rec'][name].update(kw)

def Mat(name):
    if name not in PALETTE: raise ValueError('material "%s" is not in the README list' % name)
    m = bpy.data.materials.get(name)
    if m: return m
    col, rough, metal, emit, strength = _S['pal'][name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = strength
    m.use_backface_culling = name not in TWO_SIDED          # -> "doubleSided" in the file
    return m

# ---------------------------------------------------------------- small maths
def unit(a):
    a = np.asarray(a, float); return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def lerp(a, b, t): return a + (b - a) * t
def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R(deg, axis='Z'): return Matrix.Rotation(math.radians(deg), 4, axis)
def S(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))
def aim(p, d, roll=0):
    """Matrix that puts the local origin at p with local +Z along d."""
    return Matrix.Translation(p) @ Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, 'Z')
def polar(r, deg, z=0):
    """Point at radius r, angle in degrees from +X toward +Y."""
    a = math.radians(deg); return Vector((r * math.cos(a), r * math.sin(a), z))

def _h3(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 1440662683 + seed * 982451653) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / 0xffffff

def noise3(p, seed=0):
    """Smooth value noise for points (n,3) -> (n,) in -1..1."""
    p = np.asarray(p, float).reshape(-1, 3); i = np.floor(p); f = p - i; u = f * f * (3 - 2 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]; ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
    c = lambda a, b, d: _h3(ix + a, iy + b, iz + d, seed)
    x00 = c(0, 0, 0) * (1 - ux) + c(1, 0, 0) * ux; x10 = c(0, 1, 0) * (1 - ux) + c(1, 1, 0) * ux
    x01 = c(0, 0, 1) * (1 - ux) + c(1, 0, 1) * ux; x11 = c(0, 1, 1) * (1 - ux) + c(1, 1, 1) * ux
    return ((x00 * (1 - uy) + x10 * uy) * (1 - uz) + (x01 * (1 - uy) + x11 * uy) * uz) * 2 - 1

def fbm3(p, oct=3, seed=0, gain=.5, lac=2.0):
    p = np.asarray(p, float).reshape(-1, 3); s = 0; a = 1; t = 0
    for i in range(oct):
        s = s + a * noise3(p * lac ** i + i * 13.7, seed + i); t += a; a *= gain
    return s / t

# ---------------------------------------------------------------- parts
def _obj(me, mat, shade, M, name, style):
    if mat: me.materials.append(Mat(mat))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o['shade'] = shade
    if M is not None: o.matrix_world = M
    tint = style.pop('tint', None); cn = style.pop('cn', None)
    for k, v in style.items(): o[k] = v
    if tint is not None: set_tint(o, tint)
    if cn is not None: set_cn(o, cn)
    return o

def mesh(v, f, mat, shade='auto', M=None, name='part', **style):
    """A part from vertices and faces (faces anticlockwise seen from outside)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(float(c) for c in p) for p in v], [], [tuple(int(i) for i in q) for q in f]); me.update()
    return _obj(me, mat, shade, M, name, style)

def from_bm(bm, mat, shade='auto', M=None, name='part', **style):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update()
    return _obj(me, mat, shade, M, name, style)

def style(o, **kw):
    """Set paint controls on a part: shade, ao, edge, top, occlude, fixed, tint."""
    tint = kw.pop('tint', None)
    for k, v in kw.items(): o[k] = v
    if tint is not None: set_tint(o, tint)
    return o

def get_co(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def set_co(o, co):
    o.data.vertices.foreach_set('co', np.asarray(co, np.float32).ravel()); o.data.update()

def set_tint(o, rgb, mul=True):
    """rgb: one multiplier for the whole part, or one per vertex (n,3). Multiplies with any tint already there."""
    me = o.data; n = len(me.vertices); a = me.attributes.get('tint'); c = np.ones((n, 4), np.float32)
    if a is None: a = me.attributes.new('tint', 'FLOAT_COLOR', 'POINT')
    elif mul: a.data.foreach_get('color', c.ravel()); c = c.reshape(-1, 4)
    c[:, :3] *= np.broadcast_to(np.asarray(rgb, np.float32).reshape(-1, 3), (n, 3))
    a.data.foreach_set('color', c.ravel())

def set_cn(o, normals):
    """Custom shading normals per vertex (n,3); a zero vector keeps the ordinary normal."""
    me = o.data; a = me.attributes.get('cn') or me.attributes.new('cn', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.asarray(normals, np.float32).ravel())

def move(o, M):
    for x in (o if isinstance(o, (list, tuple)) else [o]): x.matrix_world = M @ x.matrix_world
    return o

def bevel(o, w=.03, seg=1, angle=30):
    """Bevel modifier on edges sharper than `angle` degrees (applied by finish)."""
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle)
    return o

def hexa(c, mat, bevel=0, seg=1, shade='auto', M=None, name='block', **style):
    """A six-sided block from 8 corners: 0-3 the bottom, anticlockwise seen from above, 4-7 the top above them."""
    bm = bmesh.new(); vs = [bm.verts.new(tuple(p)) for p in c]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([vs[i] for i in q])
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, offset_type='OFFSET', segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    return from_bm(bm, mat, shade, M, name, **style)

def box(sx, sy, sz, mat, bevel=0, seg=1, base=True, taper=1.0, M=None, **kw):
    """A block sx by sy by sz, centred on X and Y; its bottom on Z=0 (base=True) or centred. taper narrows the top."""
    x, y = sx / 2, sy / 2; z0, z1 = (0, sz) if base else (-sz / 2, sz / 2); t = taper
    c = [(-x, -y, z0), (x, -y, z0), (x, y, z0), (-x, y, z0), (-x * t, -y * t, z1), (x * t, -y * t, z1), (x * t, y * t, z1), (-x * t, y * t, z1)]
    return hexa(c, mat, bevel, seg, M=M, **kw)

def beam(p0, p1, w, h, mat='wood', bevel=0, roll=0, **kw):
    """A box from p0 to p1, w wide and h deep."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    return box(w, h, d.length, mat, bevel, M=aim(p0, d, roll), **kw)

def lathe(prof, mat, seg=16, shade='auto', phase=0., flute=None, rough=0., seed=0, sx=1., sy=1., warp=None, cap=(True, True), M=None, name='lathe', **style):
    """Revolve [(r, z)] around Z. Give the profile from the bottom centre outward, up the outside, then inward at the top.
    A point with r = 0 becomes one vertex. flute=(count, depth) cuts grooves (use seg = count * 2 or more).
    warp(x, y, z) -> (x, y, z) bends the result."""
    rnd = random.Random(seed); v, f, rings = [], [], []
    for r, z in prof:
        if r <= 1e-6: rings.append([len(v)]); v.append((0, 0, z)); continue
        ids = []
        for k in range(seg):
            a = TAU * (k + phase) / seg; q = r
            if flute: q *= 1 - flute[1] * (.5 - .5 * math.cos(flute[0] * a))
            if rough: q *= 1 + rnd.uniform(-rough, rough)
            ids.append(len(v)); v.append((q * math.cos(a) * sx, q * math.sin(a) * sy, z))
        rings.append(ids)
    _skin(rings, f, seg, cap)
    if warp: v = [warp(*p) for p in v]
    return mesh(v, f, mat, shade, M, name, **style)

def _skin(rings, f, seg, cap):
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1: continue
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(A) == 1: f.append((A[0], B[k2], B[k]))
            elif len(B) == 1: f.append((A[k], A[k2], B[0]))
            else: f.append((A[k], A[k2], B[k2], B[k]))
    if cap[0] and len(rings[0]) > 1: f.append(tuple(reversed(rings[0])))
    if cap[1] and len(rings[-1]) > 1: f.append(tuple(rings[-1]))

def tube_geo(pts, rad, seg=6, cap=(True, True), rough=0., rnd=None, ell=1., base=0):
    """Vertices and faces of a tube swept through pts; rad is a number or one radius per point (0 closes to a point)."""
    pts = [Vector(p) for p in pts]; n = len(pts); rnd = rnd or random.Random(0)
    if not hasattr(rad, '__len__'): rad = [rad] * n
    v, f, rings = [], [], []; ref = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if ref is None: ref = d.orthogonal().normalized()
        ref = (ref - d * ref.dot(d)).normalized(); b = d.cross(ref)
        if rad[i] <= 1e-6: rings.append([base + len(v)]); v.append(tuple(p)); continue
        ids = []
        for k in range(seg):
            a = TAU * k / seg; q = rad[i] * (1 + (rnd.uniform(-rough, rough) if rough else 0))
            ids.append(base + len(v)); v.append(tuple(p + (ref * math.cos(a) + b * (math.sin(a) * ell)) * q))
        rings.append(ids)
    _skin(rings, f, seg, cap)
    return v, f

def tube(pts, rad, mat, seg=6, shade='smooth', cap=(True, True), rough=0., seed=0, ell=1., name='tube', **style):
    v, f = tube_geo(pts, rad, seg, cap, rough, random.Random(seed), ell)
    return mesh(v, f, mat, shade, None, name, **style)

def tubes(items, mat, shade='smooth', rough=0., seed=0, name='tubes', **style):
    """Many tubes in one part. items: (pts, rad, seg) each."""
    rnd = random.Random(seed); V, F = [], []
    for pts, rad, seg in items:
        v, f = tube_geo(pts, rad, seg, (True, True), rough, rnd, 1., len(V)); V += v; F += f
    return mesh(V, F, mat, shade, None, name, **style)

def loft(rings, mat, shade='auto', cap=(False, True), M=None, name='loft', **style):
    """Skin over rings of points (each ring the same length, anticlockwise seen from above, bottom ring first)."""
    v, ids, f = [], [], []
    for r in rings:
        ids.append(list(range(len(v), len(v) + len(r)))); v += [tuple(p) for p in r]
    _skin(ids, f, len(rings[0]), cap)
    return mesh(v, f, mat, shade, M, name, **style)

def ring(n, r, z=0., phase=0., sx=1., sy=1., centre=(0, 0)):
    """n points on a circle (anticlockwise), as a list of (x, y, z)."""
    return [(centre[0] + r * sx * math.cos(TAU * (k + phase) / n), centre[1] + r * sy * math.sin(TAU * (k + phase) / n), z) for k in range(n)]

def ico(r, mat, sub=2, scale=(1, 1, 1), jitter=0., seed=0, shade='smooth', M=None, name='ico', **style):
    """Icosphere. sub=1: 20 triangles, 2: 80, 3: 320, 4: 1280."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); rnd = random.Random(seed)
    for w in bm.verts:
        if jitter: w.co *= 1 + rnd.uniform(-jitter, jitter)
        w.co = Vector((w.co.x * scale[0], w.co.y * scale[1], w.co.z * scale[2]))
    return from_bm(bm, mat, shade, M, name, **style)

def displace(o, amp, freq=1., seed=0, oct=3, radial=False):
    """Push vertices along their normals (or away from the origin) by fractal noise of size amp."""
    co = get_co(o); d = fbm3(co * freq + seed * 7.31, oct, seed)
    if radial: n = unit(co)
    else:
        n = np.empty(len(co) * 3, np.float32); o.data.vertex_normals.foreach_get('vector', n); n = n.reshape(-1, 3)
    set_co(o, co + n * (amp * d)[:, None]); return o

def cut(o, co, no, fill=True):
    """Slice the part with a plane (in the part's own coordinates): what lies on the side `no` points to is removed."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=Vector(co), plane_no=Vector(no).normalized(), clear_outer=True, clear_inner=False)
    if fill:
        e = [x for x in r['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
        if e: bmesh.ops.edgeloop_fill(bm, edges=e)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def apply(o):
    """Bake the part's matrix into its vertices (so cut() and displace() work in world coordinates)."""
    o.data.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0: o.data.flip_normals()
    o.matrix_world = Matrix.Identity(4); o.data.update(); return o

def ground(o, sink=0.):
    """Move the part so that its lowest point is `sink` below Z=0, and cut off what is under the ground."""
    apply(o); co = get_co(o); co[:, 2] -= co[:, 2].min() + sink; set_co(o, co)
    if sink > 0: cut(o, (0, 0, 0), (0, 0, -1), fill=False)
    return o

def fit(h=None, r=None):
    """Scale the whole model (every part made so far) to height h; if it is then wider than radius r, squeeze it
    sideways to fit. Use it at the end of a generated model so that it lands inside the README's size range."""
    bpy.context.view_layer.update(); objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    pts = np.concatenate([get_co(o) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3] for o in objs])
    z0 = pts[:, 2].min(); H = pts[:, 2].max() - z0; Rr = np.hypot(pts[:, 0], pts[:, 1]).max()
    s = h / H if h else 1.; q = min(1., r / (Rr * s)) if r else 1.
    for o in objs: o.matrix_world = S(s * q, s * q, s) @ T(0, 0, -z0) @ o.matrix_world
    bpy.context.view_layer.update(); return s, q

def tris_of(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def rock(r=1., mat='rock', seed=0, sub=3, squash=(1, 1, .72), amp=.32, freq=1.0, cuts=5, sink=.18, shade='flat', M=None, **style):
    """A boulder: a displaced icosphere with planar cuts. r is its rough radius. About 330 to 380 triangles at sub=3."""
    rnd = random.Random(seed); o = ico(1., mat, sub, shade=shade, name='rock', **style)
    co = get_co(o); co *= (1 + amp * fbm3(co * freq + seed * 3.7, 3, seed))[:, None]; co *= np.array(squash); set_co(o, co)
    for i in range(cuts):
        n = unit(np.array([rnd.gauss(0, 1), rnd.gauss(0, 1), abs(rnd.gauss(.35, .7))]))
        reach = float((co @ n).max()); cut(o, n * reach * rnd.uniform(.68, .88), n)
    co = get_co(o); h = co[:, 2].max() - co[:, 2].min()
    cut(o, (0, 0, co[:, 2].min() + sink * h), (0, 0, -1), fill=True)      # closed underneath: props stand on slopes too
    co = get_co(o) * r; co[:, 2] -= co[:, 2].min(); set_co(o, co)
    if M is not None: o.matrix_world = M
    return o

def crystal(length, r, mat='glass', seg=6, tip=.28, chisel=.5, lean=0., seed=0, M=None, shade='auto', **style):
    """A prism shard standing on Z=0: `tip` is the share of the length taken by the bevelled point, `chisel` pushes
    the point off the axis (0 = a centred point, 1 = a slanted cut)."""
    rnd = random.Random(seed); v = []; a0 = rnd.uniform(0, TAU); zs = length * (1 - tip)
    ca = rnd.uniform(0, TAU); cx, cy = math.cos(ca) * r * chisel * .7, math.sin(ca) * r * chisel * .7
    for z, q, ox, oy in ((0, .88, 0, 0), (zs, 1., lean * zs, 0), (length, .16, lean * length + cx, cy)):
        for k in range(seg):
            a = a0 + TAU * k / seg + rnd.uniform(-.1, .1)
            v.append((ox + q * r * math.cos(a), oy + q * r * math.sin(a), z + (rnd.uniform(-.04, .04) * length if 0 < z < length else 0)))
    f = []; ids = [list(range(i * seg, (i + 1) * seg)) for i in range(3)]; _skin(ids, f, seg, (False, True))
    return mesh(v, f, mat, shade, M, 'crystal', **style)

def scatter_on(o, n, seed=0, min_nz=None, max_nz=None):
    """n random points on the surface of a part -> (points (n,3), normals (n,3)) in world coordinates.
    min_nz / max_nz keep only faces whose normal's Z lies in that range (min_nz=.6: tops and ledges)."""
    me = o.data; rnd = np.random.default_rng(seed); Mw = np.array(o.matrix_world)
    co = get_co(o) @ Mw[:3, :3].T + Mw[:3, 3]; tri, nor = [], []
    for p in me.polygons:
        nz = (o.matrix_world.to_3x3() @ p.normal).normalized()
        if (min_nz is not None and nz.z < min_nz) or (max_nz is not None and nz.z > max_nz): continue
        vs = list(p.vertices)
        for k in range(1, len(vs) - 1): tri.append((vs[0], vs[k], vs[k + 1])); nor.append(tuple(nz))
    if not tri: return np.zeros((0, 3)), np.zeros((0, 3))
    tri = np.array(tri); nor = np.array(nor); a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = rnd.choice(len(tri), n, p=area / area.sum())
    u, w = rnd.random(n), rnd.random(n); s = np.sqrt(u)
    return a[i] * (1 - s)[:, None] + b[i] * (s * (1 - w))[:, None] + c[i] * (s * w)[:, None], nor[i]

def leaves(P, N, mat='leaf', size=.4, aspect=1.5, tilt=40., up=(0, 0, 1), spin=180., soft=.55, seed=0, tint=None, vary=.25, name='leaves', **style):
    """One diamond leaf (two triangles) at each point. P: centres (n,3). N: the outward direction at each (n,3).
    tilt: how far a leaf may lean away from N, in degrees. up/spin: the long axis points along `up` (projected on
    the leaf), turned at random by up to `spin` degrees. soft: how far the shading normal is pulled from the leaf's
    own normal toward N (0..1), which makes a canopy shade as one soft volume. tint: one colour or one per leaf."""
    rnd = np.random.default_rng(seed); P = np.asarray(P, float).reshape(-1, 3); N = unit(np.asarray(N, float).reshape(-1, 3)); n = len(P)
    if n == 0: return None
    ref = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); t1 = unit(np.cross(ref, N)); t2 = np.cross(N, t1)
    ang = math.radians(tilt) * np.sqrt(rnd.random(n)); phi = rnd.random(n) * TAU
    nrm = unit(N * np.cos(ang)[:, None] + (t1 * np.cos(phi)[:, None] + t2 * np.sin(phi)[:, None]) * np.sin(ang)[:, None])
    upv = np.broadcast_to(np.asarray(up, float), (n, 3)); a = upv - nrm * (upv * nrm).sum(1, keepdims=True)
    a = np.where(np.linalg.norm(a, axis=1, keepdims=True) < 1e-3, t1, a); a = unit(a); b = np.cross(nrm, a)
    s = math.radians(spin) * (rnd.random(n) * 2 - 1); cs, sn = np.cos(s)[:, None], np.sin(s)[:, None]
    a, b = a * cs + b * sn, b * cs - a * sn
    L = (size * (1 + vary * (rnd.random(n) * 2 - 1)))[:, None]; W = L / aspect
    v = np.stack([P + a * L / 2, P + b * W / 2, P - a * L / 2, P - b * W / 2], 1).reshape(-1, 3)
    f = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)]
    cn = np.repeat(unit(N * soft + nrm * (1 - soft)), 4, 0)
    kw = dict(occlude=False, edge=0., ao=.7); kw.update(style)
    o = mesh(v, f, mat, 'smooth', None, name, cn=cn, **kw)
    if tint is not None:
        t = np.asarray(tint, float).reshape(-1, 3); set_tint(o, np.repeat(t, 4, 0) if len(t) == n else t)
    return o

def blob_points(c, radii, n, seed=0, bottom=.25, depth=(.8, 1.05)):
    """n points on (and a little inside) an ellipsoid at c with radii (rx, ry, rz) -> (P, N).
    bottom: how many of the points may sit on the underside (0 = none, 1 = as many as on top)."""
    rnd = np.random.default_rng(seed); d = unit(rnd.normal(size=(int(n * 3) + 8, 3)))
    keep = (d[:, 2] > -.15) | (rnd.random(len(d)) < bottom); d = d[keep][:n]
    q = rnd.uniform(depth[0], depth[1], (len(d), 1)); rad = np.asarray(radii, float)
    return np.asarray(c, float) + d * rad * q, unit(d / rad)

def clump(c, radii, mat='leaf', seed=0, sub=2, lump=.3, tufts=0, tuft=.5, flat=.4, tuft_mat=None, soft=.75, shade='auto', **style):
    """A foliage lobe: a lumpy icosphere, flattened underneath. c: centre, radii: (rx, ry, rz). lump: how uneven it is.
    flat: how far the underside is flattened (0..1). 80 triangles at sub=2 (20 at sub=1, 320 at sub=3).
    A canopy is a few of these overlapping, one dominant (see props_trees.py). The paint gives each a bright warm top
    and a dark cool underside, and darkens where lobes meet (the leaf and blossom recipes). tufts > 0 adds that many
    leaf diamonds (2 triangles each, size `tuft` times the mean radius) around the lobe; the house style does without.
    Returns the parts."""
    o = ico(1., mat, sub, shade=shade, name='clump', **style)
    co = get_co(o); co *= (1 + lump * fbm3(co * 1.3 + seed * 5.1, 2, seed))[:, None]
    co[:, 2] = np.where(co[:, 2] < 0, co[:, 2] * (1 - flat), co[:, 2]); set_co(o, co * np.asarray(radii, float) + np.asarray(c, float))
    out = [o]
    if tufts:
        P, N = blob_points(c, radii, tufts, seed + 1, bottom=.12, depth=(.9, 1.06))
        out.append(leaves(P, N, tuft_mat or mat, size=tuft * float(np.mean(radii)), aspect=1.25, tilt=38, soft=soft, seed=seed + 2, **style))
    return out

# ---------------------------------------------------------------- trees
def skeleton(seed, trunk, levels, origin=(0, 0, 0)):
    """A branching skeleton -> list of limbs, each dict(pts, rad, level, tip).
    trunk: dict(len, r0, r1, n, bend, pull=(x,y,z), dir=(x,y,z))
    levels: list of dict(count=(a,b), at=(t0,t1), len=(a,b), ratio, taper, angle=(a,b), n, bend, pull, tip=False)
      count: children per parent limb; at: where along the parent they start (0 base, 1 end); ratio: child radius
      over the parent's radius there; taper: end radius over start radius; angle: degrees away from the parent's
      direction; bend: how much the limb wanders; pull: a steady drift, e.g. (0,0,.1) curls it upward;
      tip=True adds one more child that carries on from the parent's end."""
    rnd = random.Random(seed); limbs = []
    def path(p, d, length, r0, r1, n, bend, pull):
        pts, rad = [Vector(p)], [r0]; d = Vector(d).normalized()
        for i in range(1, n + 1):
            if i > 1 or not straight: d = (d + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * bend + Vector(pull)).normalized()
            pts.append(pts[-1] + d * (length / n)); rad.append(r0 + (r1 - r0) * (i / n) ** .85)
        return pts, rad
    straight = True                # the trunk leaves the ground straight, so its foot sits flat
    t = trunk; pts, rad = path(origin, t.get('dir', (0, 0, 1)), t['len'], t['r0'], t['r1'], t['n'], t.get('bend', .08), t.get('pull', (0, 0, 0))); straight = False
    limbs.append(dict(pts=pts, rad=rad, level=0, tip=True)); parents = [limbs[0]]
    for li, L in enumerate(levels, 1):
        kids = []; phi = rnd.uniform(0, TAU)
        for par in parents:
            cnt = rnd.randint(*L['count']); ts = [lerp(L['at'][0], L['at'][1], (k + rnd.uniform(.15, .85)) / cnt) for k in range(cnt)]
            if L.get('tip'): ts.append(1.0)
            for k, tt in enumerate(ts):
                x = tt * (len(par['pts']) - 1); i = min(int(x), len(par['pts']) - 2); fr = x - i
                p = par['pts'][i].lerp(par['pts'][i + 1], fr); pr = lerp(par['rad'][i], par['rad'][i + 1], fr)
                dp = (par['pts'][i + 1] - par['pts'][i]).normalized(); u = dp.orthogonal().normalized(); w = dp.cross(u)
                phi += 2.39996 + rnd.uniform(-.5, .5); th = math.radians(rnd.uniform(*L['angle']) * (.35 if tt == 1.0 and L.get('tip') and k == len(ts) - 1 else 1))
                d = dp * math.cos(th) + (u * math.cos(phi) + w * math.sin(phi)) * math.sin(th)
                r0 = max(pr * L['ratio'], .012); ln = rnd.uniform(*L['len'])
                pts, rad = path(p, d, ln, r0, r0 * L['taper'], L['n'], L.get('bend', .15), L.get('pull', (0, 0, 0)))
                kids.append(dict(pts=pts, rad=rad, level=li, tip=True)); par['tip'] = False
        limbs += kids; parents = kids
    return limbs

def limbs_mesh(limbs, mat='bark', sides=(8, 6, 4, 3), rough=.05, flare=.45, seed=0, **style):
    """Tubes for a skeleton, one part. sides: tube sides per level. flare widens the foot of the trunk."""
    items = []
    for L in limbs:
        rad = list(L['rad'])
        if L['level'] == 0 and flare:
            n = len(rad); rad = [r * (1 + flare * max(0., 1 - (i / (n - 1)) / .3) ** 2) for i, r in enumerate(rad)]
        items.append((L['pts'], rad, sides[min(L['level'], len(sides) - 1)]))
    return tubes(items, mat, 'smooth', rough, seed, 'limbs', **style)

def limb_tips(limbs, level=None):
    """End points and end directions of the limbs (of one level, or of every limb that has no children)."""
    out = []
    for L in limbs:
        if (level is None and L['tip']) or (level is not None and L['level'] == level):
            out.append((L['pts'][-1].copy(), (L['pts'][-1] - L['pts'][-2]).normalized()))
    return out

# ---------------------------------------------------------------- stonework and building parts
def masonry(fn, rows, cols, mat='stone', gap=.03, depth=.045, stagger=.5, jitter=.2, bulge=.02, tintvar=.10, useg=1, wrap=False,
            keep=None, seed=0, backing=True, name='masonry', **style):
    """Courses of blocks laid on a surface. fn(u, v) -> (point, outward normal) for u (along a course) and v (up) in 0..1.
    Each block is a face with four sloping joint sides (10 triangles when useg=1). rows: number of courses, or a list
    of v boundaries. cols: blocks per course. wrap=True when u closes on itself (a round tower). useg: face segments
    along u, to follow a curve. keep(row, i, u0, u1, v0, v1) -> False leaves a block out (ruins). backing: a dark
    surface behind the joints so nothing shows through."""
    rnd = random.Random(seed); V, F, TINT = [], [], []
    vs = list(rows) if hasattr(rows, '__len__') else [j / rows for j in range(rows + 1)]
    def P(u, v, off):
        p, n = fn(u % 1.0 if wrap else min(max(u, 0.), 1.), v); return Vector(p) + Vector(n).normalized() * off
    for j in range(len(vs) - 1):
        v0, v1 = vs[j], vs[j + 1]; n = cols if isinstance(cols, int) else cols[j]
        off = (stagger * (j % 2) + rnd.uniform(-.1, .1)) / n
        us = [off + (i + rnd.uniform(-jitter, jitter) * .5) / n for i in range(n + 1)]
        if wrap: us[-1] = us[0] + 1.0
        else: us = [0.] + [u for u in us if .14 / n < u < 1 - .14 / n] + [1.]      # half blocks at the ends of every other course
        for i in range(len(us) - 1):
            u0, u1 = us[i], us[i + 1]
            if u1 - u0 < 1e-4 or (keep and not keep(j, i, u0, u1, v0, v1)): continue
            lu = (P(u1, (v0 + v1) / 2, 0) - P(u0, (v0 + v1) / 2, 0)).length; lv = (P((u0 + u1) / 2, v1, 0) - P((u0 + u1) / 2, v0, 0)).length
            gu = min(gap / max(lu, 1e-6), .3) * (u1 - u0); gv = min(gap / max(lv, 1e-6), .3) * (v1 - v0)
            b = rnd.uniform(-bulge, bulge); tv = 1 - tintvar * rnd.random(); warm = rnd.uniform(-.025, .025)
            tc = (tv * (1 + warm), tv, tv * (1 - warm)); base = len(V); k = useg
            for s in range(k + 1):            # outer (joint) line bottom, top; inner (face) line bottom, top
                uo = lerp(u0, u1, s / k); ui = lerp(u0 + gu, u1 - gu, s / k)
                V += [P(uo, v0, -depth), P(uo, v1, -depth), P(ui, v0 + gv, b), P(ui, v1 - gv, b)]
                TINT += [tuple(c * .62 for c in tc)] * 2 + [tc] * 2
            for s in range(k):
                a = base + 4 * s; c = a + 4
                F += [(a + 2, c + 2, c + 3, a + 3), (a, c, c + 2, a + 2), (a + 3, c + 3, c + 1, a + 1)]
            e = base + 4 * k
            F += [(base + 1, base, base + 2, base + 3), (e, e + 1, e + 3, e + 2)]
    o = mesh(V, F, mat, 'auto', None, name, **style); set_tint(o, np.array(TINT))
    if backing:
        nu = max(4, (cols if isinstance(cols, int) else max(cols)) * useg); nv = len(vs) - 1; BV, BF = [], []
        for j in range(nv + 1):
            for i in range(nu + 1): BV.append(P(i / nu, vs[j], -depth * 1.02))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i; BF.append((a, a + 1, a + nu + 2, a + nu + 1))
        bo = mesh(BV, BF, mat, 'smooth', None, name + '-back', tint=(.5, .5, .5), edge=0.)
        return [o, bo]
    return [o]

def wall_fn(p0, p1, h, lean=0.):
    """Surface function for masonry(): a straight wall face from p0 to p1 (on the ground), h high, facing to the
    right of the direction p0 -> p1. lean tilts the top back."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; n = Vector((d.y, -d.x, 0)).normalized()
    return lambda u, v: (p0 + d * u + Vector((0, 0, h * v)) - n * (lean * h * v), n)

def wall(p0, p1, h, thick, rows, cols, mat='stone', top=True, ends=True, seed=0, **kw):
    """A free-standing straight wall of coursed blocks from p0 to p1 (on the ground): both faces, the top and the two
    ends. cols: blocks per course along the length. Extra keywords go to masonry() (gap, depth, bulge, keep ...)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; n = Vector((d.y, -d.x, 0)).normalized() * (thick / 2); z = Vector((0, 0, h)); out = []
    a, b, c, e = p0 + n, p1 + n, p1 - n, p0 - n                    # a -> b is the face on the right of p0 -> p1
    out += masonry(wall_fn(a, b, h), rows, cols, mat, seed=seed, **kw) + masonry(wall_fn(c, e, h), rows, cols, mat, seed=seed + 1, **kw)
    if ends:
        k = max(1, round(thick / max(d.length / (cols if isinstance(cols, int) else cols[0]), 1e-6)))
        out += masonry(wall_fn(b, c, h), rows, k, mat, seed=seed + 2, **kw) + masonry(wall_fn(e, a, h), rows, k, mat, seed=seed + 3, **kw)
    if top:
        up = Vector((0, 0, 1)); fn = lambda u, v: (a + d * u - n * (2 * v) + z, up)
        out += masonry(fn, 1, cols if isinstance(cols, int) else cols[-1], mat, seed=seed + 4, **kw)
    return out

def round_fn(r0, r1, h, z0=0., a0=0., a1=360., centre=(0, 0)):
    """Surface function for masonry(): a round wall (radius r0 at the bottom, r1 at the top) from angle a0 to a1 degrees."""
    def fn(u, v):
        a = math.radians(lerp(a0, a1, u)); r = lerp(r0, r1, v)
        return (centre[0] + r * math.cos(a), centre[1] + r * math.sin(a), z0 + h * v), (math.cos(a), math.sin(a), (r0 - r1) / max(h, 1e-6))
    return fn

def arch(r, thick, depth, n=9, a0=0., a1=180., mat='stone', bevel=.03, key=1.18, keep=None, tintvar=.10, seed=0, M=None, **kw):
    """A round arch of n wedge blocks in the XZ plane, centred on the origin: inner radius r, ring thickness `thick`,
    `depth` along Y. Angles in degrees from +X (0) over the top (90) to -X (180). key: how much the keystone stands
    proud. keep: indices of the blocks to make (default all)."""
    rnd = random.Random(seed); out = []
    for i in range(n):
        if keep is not None and i not in keep: continue
        b0, b1 = math.radians(lerp(a0, a1, i / n)), math.radians(lerp(a0, a1, (i + 1) / n))
        t = thick * (key if (n % 2 and i == n // 2) else 1) * rnd.uniform(.97, 1.05); d = depth * rnd.uniform(.96, 1.04) / 2
        c = lambda a, q, y: (q * math.cos(a), y, q * math.sin(a))
        # bottom face = the inner (intrados) side; anticlockwise seen from the arch centre outward
        cs = [c(b0, r, -d), c(b0, r, d), c(b1, r, d), c(b1, r, -d), c(b0, r + t, -d), c(b0, r + t, d), c(b1, r + t, d), c(b1, r + t, -d)]
        tv = 1 - tintvar * rnd.random()
        out.append(hexa(cs, mat, bevel, M=M, name='voussoir', tint=(tv, tv, tv), **kw))
    return out

def column(r, h, mat='stone', flutes=12, seg=None, entasis=.12, base=True, capital=True, M=None, **kw):
    """A column standing on Z=0: fluted shaft (flutes=0 for a plain one), moulded base and capital. Returns the parts."""
    seg = seg or (flutes * 2 if flutes else 14); out = []; z0 = 0.; z1 = h
    if base:
        bh = r * .55; out.append(box(r * 2.5, r * 2.5, r * .28, mat, bevel=r * .04, M=M, **kw))
        out.append(lathe([(r * 1.2, r * .28), (r * 1.22, r * .40), (r * 1.08, r * .48), (r * 1.02, bh), (r * .8, bh)], mat, max(12, seg), cap=(False, False), M=M, **kw)); z0 = bh
    if capital:
        ch = r * .7; z1 = h - ch
        out.append(lathe([(r * .84, z1), (r * .98, z1 + ch * .2), (r * .9, z1 + ch * .32), (r * 1.25, z1 + ch * .7), (r * 1.25, z1 + ch * .72), (0, z1 + ch * .72)], mat, max(12, seg), cap=(False, False), M=M, **kw))
        out.append(box(r * 2.7, r * 2.7, ch * .28, mat, bevel=r * .04, M=(M if M is not None else Matrix.Identity(4)) @ T(0, 0, z1 + ch * .72), **kw))
    n = 6; prof = [(r * (1 - entasis * (i / n) ** 1.6), lerp(z0, z1, i / n)) for i in range(n + 1)]
    out.append(lathe(prof, mat, seg, flute=(flutes, .13) if flutes else None, cap=(False, not capital), M=M, name='shaft', **kw))
    return out

def plates(fn, rows, cols, mat='roof', overlap=.35, lift=.05, jitter=.18, tintvar=.16, seed=0, backing=True, thick=0., wrap=False, name='plates', **style):
    """Rows of small overlapping plates (roof tiles, shingles, scales). fn(u, v) -> (point, outward normal); v=0 is the
    eave (bottom row), v=1 the ridge. cols: plates per row, a number or a list (fewer toward the top of a cone).
    wrap=True when u closes on itself (a cone or a dome). Each plate is lifted at its lower edge by `lift` so that the
    rows read; thick > 0 adds a lower lip. The plates face outward only: close the underside yourself if it can be seen."""
    rnd = random.Random(seed); V, F, TINT = [], [], []
    for j in range(rows):
        n = cols if isinstance(cols, int) else cols[j]; v0 = j / rows; v1 = min(1., (j + 1 + overlap) / rows); off = rnd.random()
        for i in range(-1, n):
            u0 = (i + off + rnd.uniform(-jitter, jitter) * .5) / n; u1 = u0 + 1 / n * rnd.uniform(.94, 1.04)
            if wrap and i < 0: continue
            if not wrap:
                u0, u1 = max(u0, 0.), min(u1, 1.)
                if u1 - u0 < .2 / n: continue
            def P(u, v, d):
                p, nn = fn(u % 1.0 if wrap else u, v); return Vector(p) + Vector(nn).normalized() * d
            lf = lift * rnd.uniform(.7, 1.3); b = len(V)
            V += [P(u0, v0, lf), P(u1, v0, lf), P(u1, v1, .004), P(u0, v1, .004)]; F.append((b, b + 1, b + 2, b + 3))
            tv = 1 - tintvar * rnd.random(); w = rnd.uniform(-.03, .03); tc = (tv * (1 + w), tv, tv * (1 - w)); TINT += [tuple(c * .92 for c in tc)] * 2 + [tc] * 2
            if thick:
                V += [P(u0, v0, lf - thick), P(u1, v0, lf - thick)]; F.append((b + 4, b + 5, b + 1, b)); TINT += [tuple(c * .6 for c in tc)] * 2
    o = mesh(V, F, mat, 'flat', None, name, **style); set_tint(o, np.array(TINT)); out = [o]
    if backing:
        nu = max(6, cols if isinstance(cols, int) else max(cols)); BV, BF = [], []
        for j in range(rows + 1):
            for i in range(nu + 1):
                p, nn = fn(i / nu, j / rows); BV.append(Vector(p) - Vector(nn).normalized() * .01)
        for j in range(rows):
            for i in range(nu):
                a = j * (nu + 1) + i; BF.append((a, a + 1, a + nu + 2, a + nu + 1))
        out.append(mesh(BV, BF, mat, 'smooth', None, name + '-back', tint=(.55, .55, .55), edge=0.))
    return out

def cone_fn(r, h, z0=0., r_top=0.02, centre=(0, 0), sag=0.):
    """Surface function for plates(): a cone roof, eave radius r at z0, apex h above. sag > 0 curves it inward."""
    def fn(u, v):
        a = TAU * u; q = lerp(r, r_top, v) - sag * math.sin(math.pi * v) * r; s = r / max(h, 1e-6)
        return (centre[0] + q * math.cos(a), centre[1] + q * math.sin(a), z0 + h * v), (math.cos(a), math.sin(a), s)
    return fn

def slope_fn(p0, p1, up):
    """Surface function for plates(): a flat roof slope. p0 -> p1 is the eave line, `up` the vector from eave to ridge.
    The outward side is the one from which p0 -> p1 runs anticlockwise (left to right when looking at the slope)."""
    p0, p1, up = Vector(p0), Vector(p1), Vector(up); n = (p1 - p0).cross(up).normalized()
    return lambda u, v: (p0 + (p1 - p0) * u + up * v, n)

def bell(r, h, mat='bronze', seg=20, M=None, **kw):
    """A bell hanging from the local origin (its crown at Z=0, its mouth at Z=-h), with a clapper. Returns the parts."""
    o = [(0, 0), (r * .22, 0), (r * .42, -h * .05), (r * .52, -h * .18), (r * .56, -h * .45), (r * .66, -h * .68), (r * .86, -h * .88), (r * 1.0, -h * .97), (r * 1.0, -h)]
    i = [(r * .9, -h), (r * .78, -h * .86), (r * .58, -h * .66), (r * .48, -h * .4), (r * .40, -h * .16), (0, -h * .10)]
    prof = list(reversed(o + i))                      # from the inside top, down the inside, around the lip, up the outside
    out = [lathe(prof, mat, seg, cap=(False, False), M=M, name='bell', **kw)]
    I = M if M is not None else Matrix.Identity(4)
    out.append(lathe([(0, -h * 1.04), (r * .13, -h * .98), (r * .13, -h * .9), (r * .04, -h * .84), (r * .03, -h * .12), (0, -h * .12)], 'dark', 8, M=I, name='clapper'))
    out.append(lathe([(r * .30, 0), (r * .30, h * .05), (r * .12, h * .07), (r * .12, h * .16), (0, h * .16)], mat, 10, cap=(True, False), M=I, name='crown', **kw))
    return out

def flame(r, h, seed=0, n=3, mat='glow', M=None):
    """A small fire: n twisted tongues, flat shaded, never painted."""
    rnd = random.Random(seed); out = []
    for i in range(n):
        q = r * rnd.uniform(.55, 1.) * (1 if i == 0 else .7); hh = h * (1 if i == 0 else rnd.uniform(.5, .8)); a = rnd.uniform(0, TAU)
        off = (0, 0) if i == 0 else (math.cos(a) * r * .45, math.sin(a) * r * .45); rings = []
        for j, (t, s) in enumerate(((0, .55), (.22, 1.), (.55, .62), (.82, .28))):
            ph = rnd.uniform(0, 1) + j * .35; sw = r * .22 * t
            rings.append(ring(5, q * s, hh * t, ph, centre=(off[0] + sw * math.cos(a + j), off[1] + sw * math.sin(a + j))))
        v = [p for rg in rings for p in rg] + [(off[0] + r * .3 * math.cos(a + 3), off[1] + r * .3 * math.sin(a + 3), hh)]
        f = []; ids = [list(range(k * 5, k * 5 + 5)) for k in range(4)] + [[20]]; _skin(ids, f, 5, (True, False))
        out.append(mesh(v, f, mat, 'flat', M, 'flame', occlude=False))
    return out

# ---------------------------------------------------------------- finish: join, paint, shade, export, check, picture
def _hemi(n=24):
    i = np.arange(n) + .5; r = np.sqrt(i / n); a = i * 2.399963
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1)

def _attr(me, name, kind, domain, key, default):
    a = me.attributes.get(name)
    if a is None:
        a = me.attributes.new(name, kind, domain); n = len(a.data)
        a.data.foreach_set(key, np.tile(np.asarray(default, np.float32), n))
    return a

def _join():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); objs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and len(o.data.polygons)]
    if not objs: raise RuntimeError('the scene has no mesh parts')
    done = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        Mw = o.matrix_world.copy(); me.transform(Mw)
        if Mw.determinant() < 0: me.flip_normals()
        n = len(me.vertices); shade = o.get('shade', 'auto')
        me.polygons.foreach_set('use_smooth', [shade != 'flat'] * len(me.polygons))
        if 'sharp_edge' in me.attributes: me.attributes.remove(me.attributes['sharp_edge'])
        if shade == 'auto': me.set_sharp_from_angle(angle=math.radians(SMOOTH_DEG))
        a = me.attributes.get('cn')
        if a is not None:
            c = np.empty(n * 3, np.float32); a.data.foreach_get('vector', c); c = c.reshape(-1, 3)
            N3 = np.array(Mw.to_3x3().inverted_safe().transposed()); c = c @ N3.T
            l = np.linalg.norm(c, axis=1, keepdims=True); c = np.where(l > 1e-6, c / np.maximum(l, 1e-9), 0); a.data.foreach_set('vector', c.astype(np.float32).ravel())
        else: _attr(me, 'cn', 'FLOAT_VECTOR', 'POINT', 'vector', (0, 0, 0))
        _attr(me, 'tint', 'FLOAT_COLOR', 'POINT', 'color', (1, 1, 1, 1))
        fixed = o.get('fixed', None)
        _attr(me, 'pw', 'FLOAT_VECTOR', 'POINT', 'vector', (float(o.get('ao', 1.)), float(o.get('edge', 1.)), float(o.get('top', 1.))))
        _attr(me, 'fx', 'FLOAT', 'POINT', 'value', (-1. if fixed is None else float(fixed),))
        _attr(me, 'oc', 'FLOAT', 'POINT', 'value', (1. if o.get('occlude', True) else 0.,))
        extra = [a.name for a in me.attributes if a.name not in ('cn', 'tint', 'pw', 'fx', 'oc', 'position', 'sharp_edge', 'sharp_face', 'material_index') and not a.is_internal and not a.is_required]
        for nm in extra: me.attributes.remove(me.attributes[nm])      # anything else would only confuse the join
        o2 = bpy.data.objects.new(o.name, me); bpy.context.scene.collection.objects.link(o2); done.append(o2)
    for o in list(bpy.context.scene.objects):
        if o not in done: bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    for o in done: o.select_set(True)
    bpy.context.view_layer.objects.active = done[0]
    if len(done) > 1:
        with bpy.context.temp_override(active_object=done[0], selected_editable_objects=done, selected_objects=done): bpy.ops.object.join()
    return done[0]

def _arr(coll, key, n, k=1, dt=np.float32):
    a = np.empty(n * k, dt); coll.foreach_get(key, a); return a.reshape(-1, k) if k > 1 else a

def _paint(me, quiet=False):
    """-> (n,3) colours for the joined mesh."""
    n = len(me.vertices); npoly = len(me.polygons); nl = len(me.loops)
    co = _arr(me.vertices, 'co', n, 3).astype(float); vn = _arr(me.vertex_normals, 'vector', n, 3).astype(float)
    lv = _arr(me.loops, 'vertex_index', nl, 1, np.int32); ls = _arr(me.polygons, 'loop_start', npoly, 1, np.int32); lt = _arr(me.polygons, 'loop_total', npoly, 1, np.int32)
    mi = _arr(me.polygons, 'material_index', npoly, 1, np.int32); pn = _arr(me.polygons, 'normal', npoly, 3).astype(float)
    lp = np.repeat(np.arange(npoly), lt)
    if not np.array_equal(ls, np.concatenate([[0], np.cumsum(lt)[:-1]])):
        lp = np.empty(nl, np.int64)
        for i in range(npoly): lp[ls[i]:ls[i] + lt[i]] = i
    names = [m.name for m in me.materials]; vm = np.zeros(n, np.int64); vm[lv] = mi[lp]
    tint = _arr(me.attributes['tint'].data, 'color', n, 4)[:, :3].astype(float); cn = _arr(me.attributes['cn'].data, 'vector', n, 3).astype(float)
    pw = _arr(me.attributes['pw'].data, 'vector', n, 3).astype(float); fx = _arr(me.attributes['fx'].data, 'value', n).astype(float); oc = _arr(me.attributes['oc'].data, 'value', n)
    has_cn = np.linalg.norm(cn, axis=1) > .5; nr = np.where(has_cn[:, None], cn, vn); nr = unit(nr)
    lo, hi = co.min(0), co.max(0); diag = float(np.linalg.norm(hi - lo)); H = float(hi[2] - lo[2])
    dist = min(max(.22 * diag, .35), 4.0); eps = min(max(.0025 * diag, .002), .02)
    # occluders
    polys = []; lvl = lv.tolist(); ocv = oc > .5
    for s, t in zip(ls.tolist(), lt.tolist()):
        q = lvl[s:s + t]
        if all(ocv[i] for i in q): polys.append(q)
    occ = np.zeros(n); dirs = _hemi(24)
    ref = np.where(np.abs(nr[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); t1 = unit(np.cross(ref, nr)); t2 = np.cross(nr, t1)
    D = dirs[None, :, 0:1] * t1[:, None, :] + dirs[None, :, 1:2] * t2[:, None, :] + dirs[None, :, 2:3] * nr[:, None, :]
    O = co + nr * eps
    dz = D[:, :, 2]; tg = np.where(dz < -1e-6, np.maximum(O[:, None, 2], 0) / np.maximum(-dz, 1e-6), np.inf)
    hit = np.clip(1 - tg / dist, 0, 1) * .85
    todo = np.nonzero((pw[:, 0] > 0) & (fx < 0))[0]
    if polys and len(todo):
        bvh = BVHTree.FromPolygons(co.tolist(), polys, all_triangles=False, epsilon=0.0); rc = bvh.ray_cast
        Ol = O.tolist(); Dl = D.tolist()
        for i in todo.tolist():
            o = Ol[i]; row = Dl[i]; h = hit[i]
            for k in range(24):
                r = rc(o, row[k], dist)
                if r[0] is not None:
                    w = 1 - r[3] / dist
                    if w > h[k]: h[k] = w
    occ = hit.mean(1)
    # edges: mean curvature sign, and how far the vertex normal stands from its faces
    ne = len(me.edges); ev = _arr(me.edges, 'vertices', ne, 2, np.int32)
    cnt = np.zeros(n); np.add.at(cnt, ev[:, 0], 1); np.add.at(cnt, ev[:, 1], 1); cnt = np.maximum(cnt, 1)
    acc = np.zeros(n); np.add.at(acc, ev[:, 0], occ[ev[:, 1]]); np.add.at(acc, ev[:, 1], occ[ev[:, 0]])
    occ = np.where(has_cn, occ, .7 * occ + .3 * acc / cnt)
    e = unit(co[ev[:, 1]] - co[ev[:, 0]]); s = np.zeros(n)
    np.add.at(s, ev[:, 0], (vn[ev[:, 0]] * e).sum(1)); np.add.at(s, ev[:, 1], -(vn[ev[:, 1]] * e).sum(1)); curv = -s / cnt
    mind = np.ones(n); np.minimum.at(mind, lv, (vn[lv] * pn[lp]).sum(1)); div = 1 - mind
    edge = np.sign(curv) * smooth(.012, .26, div) * (np.abs(curv) > .02)
    rgb = np.ones((n, 3)); zrel = co[:, 2]
    for k, nm in enumerate(names):
        m = vm == k
        if not m.any(): continue
        Rc = _S['rec'].get(nm) or dict(DEFAULT)
        if Rc.get('fixed') is not None: rgb[m] = Rc['fixed'] * tint[m]; continue
        p = co[m]; v = Rc['base'] * (1 - Rc['ao'] * pw[m, 0] * occ[m] ** Rc['aopow']) * (1 + Rc['top'] * pw[m, 2] * nr[m, 2])
        eg = edge[m] * pw[m, 1]; v *= 1 + np.where(eg > 0, Rc['edge'], Rc['crease']) * eg
        if Rc['ground']: v *= 1 - Rc['ground'] * (1 - smooth(0, min(Rc['gzone'], .35 * max(H, .01)), zrel[m]))
        t = smooth(.36, .88, v)[:, None]; c = v[:, None] * (np.array(Rc['shadow'], float) * (1 - t) + np.array(Rc['light'], float) * t)
        if Rc['mottle']: c *= (1 + Rc['mottle'] * fbm3(p * Rc['mscale'] + 31.7, 3, 5))[:, None]
        if Rc['strata']:
            z = p[:, 2] + .12 * p[:, 0] + .07 * p[:, 1] + .35 * Rc['sthick'] * noise3(p * .9, 9); b = np.floor(z / Rc['sthick'])
            h1 = _h3(b, b * 0 + 3, b * 0 + 7, 11); h2 = _h3(b, b * 0 + 5, b * 0 + 1, 23); fr = z / Rc['sthick'] - b
            c *= (1 + Rc['strata'] * (h1 * 2 - 1) - Rc['strata'] * .8 * (fr < .12))[:, None]
            c *= 1 + .04 * (h2[:, None] * 2 - 1) * np.array([1., 0, -1.])
        if Rc['warm']:
            w = Rc['warm'] * noise3(p * .6 + 5.5, 17); c *= 1 + w[:, None] * np.array([1., 0, -1.])
        rgb[m] = c * tint[m]
    f = fx >= 0; rgb[f] = fx[f][:, None] * tint[f]
    if not quiet: print('PAINT  %d vertices, %d occluding faces, ray length %.2f, mean %.3f' % (n, len(polys), dist, float(rgb.mean())), flush=True)
    return np.clip(rgb, LO, HI), cn, has_cn

def _colors_to_float(path):
    """Blender writes COLOR_0 as normalised 16-bit integers with an alpha; the README asks for float. Rewrite the file's
    buffer with float red, green, blue (VEC3: the alpha was always 1, and the game drops it anyway)."""
    d = open(path, 'rb').read(); jl = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + jl]); o = 20 + jl
    bl = struct.unpack('<I', d[o:o + 4])[0]; b = d[o + 8:o + 8 + bl]
    acc = j['accessors']; cols = {p['attributes']['COLOR_0'] for m in j['meshes'] for p in m['primitives'] if 'COLOR_0' in p['attributes']}
    used = {}
    for i, a in enumerate(acc): used.setdefault(a.get('bufferView'), []).append(i)
    conv = {}
    for i in cols:
        a = acc[i]; bv = a['bufferView']
        if a['componentType'] == 5126 and a['type'] == 'VEC3': continue
        assert len(used[bv]) == 1 and 'byteStride' not in j['bufferViews'][bv] and not a.get('byteOffset'), 'unexpected colour layout'
        conv[bv] = i
    out = bytearray()
    for k, bv in enumerate(j['bufferViews']):
        chunk = b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        if k in conv:
            a = acc[conv[k]]; dt, mx = {5123: ('<u2', 65535.), 5121: ('u1', 255.), 5126: ('<f4', 1.)}[a['componentType']]
            v = (np.frombuffer(chunk, dt).astype(np.float32) / mx).reshape(-1, 4 if a['type'] == 'VEC4' else 3)[:, :3]
            chunk = np.ascontiguousarray(v).astype('<f4').tobytes()
            a['componentType'] = 5126; a['type'] = 'VEC3'; a.pop('normalized', None); a.pop('min', None); a.pop('max', None)
        while len(out) % 4: out.append(0)
        bv['byteOffset'] = len(out); bv['byteLength'] = len(chunk); out += chunk
    while len(out) % 4: out.append(0)
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)
    vals = [(acc[i]['componentType'], acc[i]['type']) for i in cols]
    return all(v == (5126, 'VEC3') for v in vals)

def _node():
    return shutil.which('node') or next((p for p in ('/opt/homebrew/bin/node', '/usr/local/bin/node', os.path.expanduser('~/.nvm/versions/node/v24.19.0/bin/node')) if os.path.exists(p)), 'node')

def check(path, kind):
    r = subprocess.run([_node(), CHECKER, 'check', path, '--kind', kind], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()

def index():
    r = subprocess.run([_node(), CHECKER, 'index'], capture_output=True, text=True); print((r.stdout + r.stderr).strip(), flush=True)

def log(msg):
    os.makedirs(PREVIEW, exist_ok=True)
    with open(LOG, 'a') as f: f.write(time.strftime('%H:%M ') + msg + '\n')

def finish(picture=None, sink=None, land=None, water=None):
    """Join, paint, shade, export, check, picture and log the model begun with begin(). Returns True when it passed.
    land (a function (x, y) -> z) and water (a height) only change the picture: see preview()."""
    name = _S['name']; sp = spec_for(name); o = _join(); me = o.data; o.name = name; me.name = name
    n = len(me.vertices); co = _arr(me.vertices, 'co', n, 3)
    zmin = float(co[:, 2].min())
    if abs(zmin) > 1e-4:
        me.transform(Matrix.Translation((0, 0, -zmin))); print('NOTE   moved %.3f in Z so that the lowest point is on the ground' % -zmin, flush=True)
    me.update(); co = _arr(me.vertices, 'co', n, 3)
    rgb, cn, has_cn = _paint(me)
    for nm in ('tint', 'pw', 'fx', 'oc', 'cn'): me.attributes.remove(me.attributes[nm])
    col = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    col.data.foreach_set('color', np.concatenate([rgb, np.ones((n, 1))], 1).astype(np.float32).ravel())
    i = me.color_attributes.find('Color'); me.color_attributes.active_color_index = i; me.color_attributes.render_color_index = i
    if has_cn.any(): me.normals_split_custom_set_from_vertices([tuple(c) for c in np.where(has_cn[:, None], cn, 0.)])
    me.update()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    h = float(co[:, 2].max()); rad = float(np.hypot(co[:, 0], co[:, 1]).max()); ext = co.max(0) - co.min(0); cen = (co.max(0) + co.min(0)) / 2
    mats = sorted({me.materials[p.material_index].name for p in me.polygons})
    bad = []; tol = lambda v, r: r[0] * .97 - .005 <= v <= r[1] * 1.005 + .005
    if tris > sp['tris']: bad.append('%d triangles, the README allows %d' % (tris, sp['tris']))
    if sp['h'] and not tol(h, sp['h']): bad.append('height %.2f is outside %s' % (h, sp['h']))
    if sp['r'] and not tol(rad, sp['r']): bad.append('footprint radius %.2f is outside %s' % (rad, sp['r']))
    if sp['length'] and not tol(float(max(ext[0], ext[1])), sp['length']): bad.append('length %.2f is outside %s' % (max(ext[0], ext[1]), sp['length']))
    if sp['kind'] == 'prop' and len(mats) > 3: bad.append('%d materials (%s); a scattered prop may use three' % (len(mats), ', '.join(mats)))
    if math.hypot(cen[0], cen[1]) > .35 * max(rad, .1): print('NOTE   the model is off centre: its box centre is at (%.2f, %.2f)' % (cen[0], cen[1]), flush=True)
    tmp = os.path.join(tempfile.mkdtemp(prefix='solgrave-prop-'), name + '.glb')
    bpy.ops.export_scene.gltf(filepath=tmp, export_format='GLB', export_yup=True, export_apply=True, export_texcoords=False, export_normals=True,
        export_tangents=False, export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=True, export_cameras=False, export_lights=False, export_animations=False,
        export_skins=False, export_morph=False, export_extras=False, use_selection=False)
    if not _colors_to_float(tmp): bad.append('COLOR_0 is not float')
    ok, text = check(tmp, sp['kind']); print(text, flush=True)
    for b in bad: print('  FAIL (README table): ' + b, flush=True)
    ok = ok and not bad
    line = text.splitlines()[0] if text else name
    os.makedirs(PREVIEW, exist_ok=True)
    if ok and 'dry' in sys.argv:
        final = os.path.join(PREVIEW, name + '.DRY.glb'); shutil.copyfile(tmp, final); print('DRY RUN: passed, kept as %s, assets untouched' % final, flush=True)
    elif ok:
        os.makedirs(OUT, exist_ok=True); final = os.path.join(OUT, name + '.glb'); shutil.copyfile(tmp, final + '.tmp'); os.replace(final + '.tmp', final)
        print('WROTE  ' + final, flush=True)
    else:
        final = os.path.join(PREVIEW, name + '.FAILED.glb'); shutil.copyfile(tmp, final); print('NOT WRITTEN to assets (kept as %s)' % final, flush=True)
    shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
    if picture is None: picture = 'nopreview' not in sys.argv
    if picture:
        try: preview(name, final, label='%s  %d TRIS  H %.1f  R %.1f%s' % (name, tris, h, rad, '' if ok else '  FAILED'), land=land, water=water)
        except Exception as e: print('PREVIEW FAILED: %r' % (e,), flush=True)
    if 'dry' not in sys.argv: log('%s  %s  (%.0fs)%s' % ('PASS' if ok else 'FAIL', line, time.time() - _S['t0'], '' if ok else '  ' + '; '.join(bad)))
    return ok

def run(models):
    """Call from a model script: builds the models named after `--` on the command line (or all)."""
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if a not in ('nopreview', 'dry')]
    names = list(models) if (not args or args == ['all']) else args; res = {}
    for nm in names:
        if nm not in models: print('unknown model ' + nm + '; this script makes: ' + ' '.join(models), flush=True); res[nm] = False; continue
        try: r = models[nm](); res[nm] = True if r is None else bool(r)
        except Exception:
            import traceback; traceback.print_exc(); res[nm] = False
            if 'dry' not in sys.argv: log(nm + ' ERROR (see the console)')
    if 'dry' not in sys.argv: index()
    print('SUMMARY ' + '  '.join('%s:%s' % (k, 'PASS' if v else 'FAIL') for k, v in res.items()), flush=True)
    return res

# ---------------------------------------------------------------- the picture
_FONT = {
 'A': '.###.#...##...#######...##...##...#', 'B': '####.#...##...#####.#...##...#####.', 'C': '.###.#...##....#....#....#...#.###.',
 'D': '####.#...##...##...##...##...#####.', 'E': '######....#....####.#....#....#####', 'F': '######....#....####.#....#....#....',
 'G': '.###.#...##....#.####...##...#.###.', 'H': '#...##...##...#######...##...##...#', 'I': '.###...#....#....#....#....#...###.',
 'J': '..###...#....#....#....#.#..#..##..', 'K': '#...##..#.#.#..##...#.#..#..#.#...#', 'L': '#....#....#....#....#....#....#####',
 'M': '#...###.###.#.##.#.##...##...##...#', 'N': '#...###..##.#.##..###...##...##...#', 'O': '.###.#...##...##...##...##...#.###.',
 'P': '####.#...##...#####.#....#....#....', 'Q': '.###.#...##...##...##.#.##..#..##.#', 'R': '####.#...##...#####.#.#..#..#.#...#',
 'S': '.#####....#.....###.....#....#####.', 'T': '#####..#....#....#....#....#....#..', 'U': '#...##...##...##...##...##...#.###.',
 'V': '#...##...##...##...##...#.#.#...#..', 'W': '#...##...##...##.#.##.#.###.###...#', 'X': '#...##...#.#.#...#...#.#.#...##...#',
 'Y': '#...##...#.#.#...#....#....#....#..', 'Z': '#####....#...#...#...#...#....#####', '0': '.###.#...##..###.#.###..##...#.###.',
 '1': '..#...##....#....#....#....#...###.', '2': '.###.#...#....#...#...#...#...#####', '3': '####.....#....#.###.....#....#####.',
 '4': '...#...##..#.#.#..#.#####...#....#.', '5': '######....####.....#....##...#.###.', '6': '.###.#....#....####.#...##...#.###.',
 '7': '#####....#...#...#....#....#....#..', '8': '.###.#...##...#.###.#...##...#.###.', '9': '.###.#...##...#.####....#....#.###.',
 '-': '...............#####...............', '.': '..........................##...##..', ' ': '...................................',
 ':': '.......##...##.........##...##.....', '/': '....#....#...#...#...#...#....#....', '%': '##..###..#...#...#...#...#..###..##',
}

def stamp(img, text, x, y, scale=2, color=(1, 1, 1)):
    """Write text into an image array (h, w, 3 or 4), row 0 at the top. Capital letters, digits and - . : / only."""
    for ch in text.upper():
        g = _FONT.get(ch, _FONT[' '])
        for r in range(7):
            for c in range(5):
                if g[r * 5 + c] == '#': img[y + r * scale:y + (r + 1) * scale, x + c * scale:x + (c + 1) * scale, :3] = color
        x += 6 * scale
    return img

def _resize(a, h2, w2):
    """Area-average an image array to (h2, w2)."""
    def ax(a, n2, axis):
        n = a.shape[axis]; c = np.concatenate([np.zeros_like(np.take(a, [0], axis)), np.cumsum(a, axis)], axis)
        e = np.linspace(0, n, n2 + 1); i = np.minimum(np.floor(e).astype(int), n - 1); f = (e - i).reshape([-1 if k == axis else 1 for k in range(a.ndim)])
        ce = np.take(c, i, axis) * (1 - f) + np.take(c, i + 1, axis) * f
        return np.diff(ce, axis=axis) / (n / n2)
    return ax(ax(a, h2, 0), w2, 1)

def _tone(x, exposure=1.0):
    """three.js ACESFilmicToneMapping (what js/world/world.js uses), then the sRGB curve."""
    A = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]])
    B = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
    v = np.maximum(x * (exposure / .6), 0) @ A.T; v = (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .4329510) + .238081)
    y = np.clip(v @ B.T, 0, 1)
    return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055)

def save_png(path, rgb):
    """rgb: (h, w, 3) display values 0..1, row 0 at the top."""
    h, w = rgb.shape[:2]; a = np.concatenate([rgb[::-1], np.ones((h, w, 1))], -1)
    im = bpy.data.images.new('out', w, h, alpha=False); im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel()); im.update()
    im.file_format = 'PNG'; im.filepath_raw = path; im.save(); bpy.data.images.remove(im)

def load_png(path):
    """-> (h, w, 3) display values, row 0 at the top."""
    im = bpy.data.images.load(path); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()

# The game's first Dusk (js/world/atmo.js as of 25 Dec 21:31): the sun 28 degrees up in the west-south-west (to the left
# of the camera and a little toward it), a hemisphere light, the sky as environment at half strength, and a cool fill
# from the right. az: degrees from straight ahead of the camera toward its left.
SUN = dict(elev=28., az=120., color='#ffd9ae', power=3.7)
SKY = dict(sky='#8f8ad8', ground='#5a4334', power=.7, top='#161b4e', mid='#6a5596', hor='#ffb277', env=.5)
FILL = dict(color='#93a4ff', power=.35, az=-60.6, elev=30.9)
# (name, camera azimuth, camera elevation, sun az, sun elevation). In the first three the light turns with the camera,
# so each shows its side of the model lit as the game lights the front; the last is the game itself: camera in the
# south, 45 degrees up.
VIEWS = [('front', 0., 10., SUN['az'], SUN['elev']), ('three-quarter', 38., 22., SUN['az'], SUN['elev']), ('back three-quarter', -142., 22., SUN['az'], SUN['elev']), ('game', 0., 45., SUN['az'], SUN['elev'])]

def preview(name, glb=None, label=None, size=512, samples=48, land=None, water=None):
    """Render tools/art3d/_preview/NAME.png from the exported file: four views side by side.
    land: a function (x, y) -> z, the ground the game puts the model in (it buries what is below it); default flat.
    water: the height of a water surface to draw (for the model that stands in the lake)."""
    glb = glb or os.path.join(OUT, name + '.glb'); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
    s = bpy.context.scene; objs = [o for o in s.objects if o.type == 'MESH']; bpy.context.view_layer.update()
    for m in bpy.data.materials:
        if m.name.split('.')[0] in TWO_SIDED or not m.node_tree: continue
        nt = m.node_tree; o_ = next((x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'), None)
        if not o_ or not o_.inputs[0].links: continue
        src = o_.inputs[0].links[0].from_socket; mx = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ge = nt.nodes.new('ShaderNodeNewGeometry')
        nt.links.new(ge.outputs['Backfacing'], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
    pts = np.concatenate([get_co(o) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3] for o in objs])
    lo, hi = pts.min(0), pts.max(0); cen = (lo + hi) / 2; rad = float(np.linalg.norm(hi - lo)) / 2
    if label is None:
        label = '%s  %d TRIS  H %.1f  R %.1f' % (name, sum(len(q.vertices) - 2 for o in objs for q in o.data.polygons), hi[2], float(np.hypot(pts[:, 0], pts[:, 1]).max()))
    if len(pts) > 6000: pts = pts[np.random.default_rng(1).choice(len(pts), 6000, False)]
    pts = np.concatenate([pts, [[lo[0], lo[1], lo[2]], [hi[0], hi[1], hi[2]], [lo[0], hi[1], hi[2]], [hi[0], lo[1], hi[2]], [lo[0], lo[1], hi[2]], [hi[0], hi[1], lo[2]], [lo[0], hi[1], lo[2]], [hi[0], lo[1], lo[2]]]])
    wide = max(hi[0] - lo[0], hi[1] - lo[1]); tall = hi[2] - lo[2]
    W, Hh = (size, size) if .6 < tall / max(wide, 1e-6) < 1.7 else ((int(size * .78), int(size * 1.25)) if tall > wide else (int(size * 1.25), int(size * .78)))
    s.render.engine = 'CYCLES'
    try:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = d.type == 'METAL'
        s.cycles.device = 'GPU'
    except Exception: s.cycles.device = 'CPU'
    s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03; s.cycles.use_denoising = True
    s.cycles.max_bounces = 3; s.cycles.diffuse_bounces = 1; s.cycles.glossy_bounces = 2; s.cycles.sample_clamp_indirect = 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, Hh, 100; s.render.film_transparent = False
    s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.color_depth = '32'
    s.view_settings.view_transform = 'Standard'
    # world: the game's hemisphere light plus its sky as the environment at half strength (js/world/atmo.js, world.js);
    # the camera itself sees a plain dark backdrop
    wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
    hgt = 64; h_ = np.sin((np.arange(hgt) + .5) / hgt * math.pi - math.pi / 2)[:, None]            # row -> height of the direction
    top, mid, hor = (np.array(lin(c)) for c in (SKY['top'], SKY['mid'], SKY['hor']))
    c = hor + (mid - hor) * smooth(-.03, .22, h_); c = c + (top - c) * smooth(.15, .75, h_); c = c + (hor * .12 - c) * smooth(0., -.12, h_)
    hemi = (np.array(lin(SKY['ground'])) * (1 - smooth(-.25, .25, h_)) + np.array(lin(SKY['sky'])) * smooth(-.25, .25, h_)) * SKY['power'] / math.pi
    env = np.concatenate([np.repeat((c * SKY['env'] + hemi)[:, None, :], 2 * hgt, 1), np.ones((hgt, 2 * hgt, 1))], -1)
    ei = bpy.data.images.new('env', 2 * hgt, hgt, alpha=False, float_buffer=True); ei.pixels.foreach_set(env.astype(np.float32).ravel())
    ep = os.path.join(tempfile.gettempdir(), 'solgrave-env-%d.exr' % os.getpid()); ei.file_format = 'OPEN_EXR'; ei.filepath_raw = ep; ei.save(); bpy.data.images.remove(ei)
    ei = bpy.data.images.load(ep); ei.colorspace_settings.name = 'Non-Color' if 'Non-Color' in [x.identifier for x in type(ei.colorspace_settings).bl_rna.properties['name'].enum_items] else ei.colorspace_settings.name
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tex = nt.nodes.new('ShaderNodeTexEnvironment'); tex.image = ei
    lp = nt.nodes.new('ShaderNodeLightPath'); cam_mix = nt.nodes.new('ShaderNodeMix'); cam_mix.data_type = 'RGBA'
    nt.links.new(lp.outputs['Is Camera Ray'], cam_mix.inputs[0]); nt.links.new(tex.outputs[0], cam_mix.inputs[6]); cam_mix.inputs[7].default_value = (.045, .042, .065, 1)
    nt.links.new(cam_mix.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.; nt.links.new(bg.outputs[0], out.inputs[0])
    def sun(direction, power, color, angle):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = color; l.angle = angle
        ob = bpy.data.objects.new('s', l); s.collection.objects.link(ob); ob.matrix_world = Vector(direction).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); return ob
    key = sun((0, 0, -1), SUN['power'], lin(SUN['color']), .03); fill = sun((0, 1, -.55), FILL['power'], lin(FILL['color']), .5)
    g = bpy.data.meshes.new('ground'); G = max(rad * 14, 30.); g.from_pydata([(-G, -G, 0), (G, -G, 0), (G, G, 0), (-G, G, 0)], [], [(0, 1, 2, 3)])
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True; gb = next(x for x in gm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    gb.inputs['Base Color'].default_value = (.115, .105, .11, 1); gb.inputs['Roughness'].default_value = 1; g.materials.append(gm)
    go = bpy.data.objects.new('ground', g); s.collection.objects.link(go); go.location = (0, 0, -.002)
    if land is not None:                                     # the game's ground round the model, as a fine grid
        N = 220; E = max(rad * 1.7, 8.); ax = np.linspace(-E, E, N); zf = float(land(1e4, 0.))      # far away the land is flat
        g.clear_geometry(); g.from_pydata([(-G, -G, zf), (G, -G, zf), (G, G, zf), (-G, G, zf), (-E, -E, zf), (E, -E, zf), (E, E, zf), (-E, E, zf)], [],
                                          [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); g.materials.append(gm); go.location = (0, 0, 0)
        gv = [(float(x), float(y), float(land(float(x), float(y)))) for y in ax for x in ax]
        gf = [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)]
        g2 = bpy.data.meshes.new('land'); g2.from_pydata(gv, [], gf); g2.materials.append(gm); g2.polygons.foreach_set('use_smooth', [True] * len(g2.polygons))
        s.collection.objects.link(bpy.data.objects.new('land', g2))
    if water is not None:
        wm_ = bpy.data.materials.new('water'); wm_.use_nodes = True; wb = next(x for x in wm_.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        wb.inputs['Base Color'].default_value = (.02, .075, .085, 1); wb.inputs['Roughness'].default_value = .12
        w2 = bpy.data.meshes.new('water'); w2.from_pydata([(-G, -G, water), (G, -G, water), (G, G, water), (-G, G, water)], [], [(0, 1, 2, 3)]); w2.materials.append(wm_)
        s.collection.objects.link(bpy.data.objects.new('water', w2))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); s.collection.objects.link(cam); s.camera = cam; cd.lens = 70; cd.clip_start = .05; cd.clip_end = 5000
    from bpy_extras.object_utils import world_to_camera_view
    panels = []; small = None
    for vname, az, el, saz, sel in VIEWS:
        a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.matrix_world = Matrix.Translation(Vector(cen) + d * rad * 6) @ (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        fa, fe = math.radians(FILL['az']) + a, math.radians(FILL['elev'])
        fill.matrix_world = Vector((math.sin(fa) * math.cos(fe), -math.cos(fa) * math.cos(fe), -math.sin(fe))).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        se, sa = math.radians(sel), math.radians(saz) + a
        key.matrix_world = Vector((math.sin(sa) * math.cos(se), -math.cos(sa) * math.cos(se), -math.sin(se))).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        loc, _ = cam.camera_fit_coords(dg, [float(x) for x in pts.ravel()])
        cam.matrix_world = Matrix.Translation(Vector(loc) + d * (Vector(loc) - Vector(cen)).length * .09) @ (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        bpy.context.view_layer.update()
        tmp = os.path.join(tempfile.gettempdir(), 'solgrave-prev-%d.exr' % os.getpid()); s.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp); px = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); os.remove(tmp)
        img = _tone(px.reshape(Hh, W, 4)[::-1, :, :3].astype(float))
        if vname == 'game':                                   # the same view shrunk until the model is 80 and 40 pixels tall
            uv = np.array([world_to_camera_view(s, cam, Vector(q))[:2] for q in pts[::5]]); x0, y0 = uv.min(0); x1, y1 = uv.max(0)
            mx, my = (x1 - x0) * .12 + .01, (y1 - y0) * .12 + .01
            cx0, cx1 = int(max(0, (x0 - mx) * W)), int(min(W, (x1 + mx) * W)); cy0, cy1 = int(max(0, (1 - y1 - my) * Hh)), int(min(Hh, (1 - y0 + my) * Hh))
            crop = img[cy0:cy1, cx0:cx1]; ph = max((y1 - y0) * Hh, 4.)
            small = [_resize(crop, max(4, int(round(crop.shape[0] * t / ph))), max(4, int(round(crop.shape[1] * t / ph)))) for t in (80, 40)]
        panels.append(img)
    gap = 6; strip = 118; sheet = np.full((Hh + strip, W * 4 + gap * 3, 3), .03)
    for i, img in enumerate(panels): sheet[:Hh, i * (W + gap):i * (W + gap) + W] = img
    x = sheet.shape[1] - 6
    for sm in small:
        hh, ww = min(sm.shape[0], strip - 10), min(sm.shape[1], W // 2); x -= ww
        sheet[Hh + 5:Hh + 5 + hh, x:x + ww] = sm[:hh, (sm.shape[1] - ww) // 2:(sm.shape[1] - ww) // 2 + ww]; x -= 10
    stamp(sheet, 'at 80 and 40 px', x - 6 * 15, Hh + 8, 1, (.55, .55, .6))
    stamp(sheet, label or name, 8, Hh + 26, 2, (.92, .88, .75))
    for i, vname in enumerate(v[0] for v in VIEWS): stamp(sheet, vname, i * (W + gap) + 6, Hh + 8, 1, (.55, .55, .6))
    os.makedirs(PREVIEW, exist_ok=True); path = os.path.join(PREVIEW, name + '.png'); save_png(path, sheet)
    print('PICTURE %s (%.0fs)' % (path, time.time() - t0), flush=True)
    return path

def sheet(names, out, panels=(1, 3), cols=4, scale=.5):
    """A contact sheet of existing previews: for each name the chosen panels (0 front, 1 three-quarter, 2 back, 3 game)."""
    tiles = []
    for nm in names:
        p = os.path.join(PREVIEW, nm + '.png')
        if not os.path.exists(p): continue
        a = load_png(p); W = (a.shape[1] - 18) // 4; H = a.shape[0] - 118
        t = np.concatenate([a[:H, k * (W + 6):k * (W + 6) + W] for k in panels], 1)
        t = _resize(t, int(t.shape[0] * scale), int(t.shape[1] * scale)); t = np.concatenate([t, np.full((16, t.shape[1], 3), .03)], 0)
        stamp(t, nm, 4, t.shape[0] - 13, 1, (.95, .9, .75)); tiles.append(t)
    if not tiles: return None
    th = max(t.shape[0] for t in tiles); tw = max(t.shape[1] for t in tiles); rows = (len(tiles) + cols - 1) // cols
    S_ = np.full((rows * (th + 6), cols * (tw + 6), 3), .03)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols); S_[r * (th + 6):r * (th + 6) + t.shape[0], c * (tw + 6):c * (tw + 6) + t.shape[1]] = t
    save_png(out, S_); print('SHEET ' + out, flush=True); return out
