"""Solgrave figure kit: build tabletop-miniature style characters and creatures in Blender and export them
as .glb files that meet tools/art3d/README.md.  See fig_vael_blade.py and fig_vael_champion.py for worked examples.

    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from figkit import *
    begin('vael')                                  # empty scene + the house palette  (begin(eidolon=True) for eidolons)
    base('blade')                                  # round stone base with the house rim; its top is at rig.ground
    rig = Rig('blade')                             # skeleton at heroic proportions (7.5 heads), 'blade' or 'champion'
    rig.stance(feet={'L': (.44, -.50, 14), 'R': (-.48, .46, -44)}, crouch=.10, yaw=-18, lean=3)
    rig.torso(spine=(3, 0, 6), chest=(3, 0, 8), head=(-2, 0, -10))
    rig.grip('R', point, axis)                     # arm solved so the hand closes round a weapon handle
    rig.arm('L', hand=world_point)                 # or rig.arm('L', swing=(raise, fwd), bend=60): joint angles
    parts = body(rig, {'all': 'dark'})             # fused body (Skin modifier + subdivision) with mitten hands
    ... armour, cloth, weapons (every part is its own object and takes a material NAME from the README list) ...
    finish('vael-blade', 'blade')                  # join, paint vertex colours, export, run the checker, preview

Conventions: Z up, the figure faces -Y, its LEFT side is +X.  1 unit = 1 game unit.  Lengths relative to the body
are in HEAD UNITS (hu = rig.hu, about 0.51 for a blade and 0.67 for a champion); places on the base and weapon
sizes are in world units.  rig.at(bone, (x, y, z)) turns bone-local head units into a world point.

What is here
  scene       begin  M (material by name)  finish  quicklook (fast clay picture while modelling)  tri_count
  primitives  obj  grid  loft  ring  tube  lathe  ball  box  prism  blade  dome  cone  torus  crystal  flame  leaf
              skin_graph (fused organic form from any skeleton: creatures, antlers, tails)
  placing     T R S  frame(origin, z, x=)  look(origin, front, up)  aim  place  mirror  mix
  modifiers   bevel  solid (thickness, lining material)  subsurf   (finish applies them)
  figure      base  Rig (stance, torso, arm, grip, at, dir, J, F, limb_pt, limb_r)  body  hand  boots  head
  armour      cuirass  plackart  gorget  fauld  tasset  pauldron  limb_plate (any limb)  vambrace  cuisse  greave
              joint_cop  helm  crest_disc  plume  rivets
  clothing    drape (the general hanging cloth)  cloak  tabard  robe  sleeve  hood  mask  veil  hat  fur_collar
              belt  strap  pouch  pack  scabbard
  weapons     sword  spear  glaive  scythe  axe  flail  staff  bow  kite_shield  buckler  lantern  bell  chain
              shaft  sunburst (a raised metal sun)
  devices     emblem (a sun / disc / ring / crescent / your own outline laid ON a surface like freehand paint:
              it follows the folds of a cape or the curve of a shield)
  paint       paint (ambient occlusion + top light + worn edges + variation, written to the colour attribute 'Col');
              per part options on any generator: tone=.8 or (r, g, b), grad=.3 (wash toward the bottom), wear=0..1;
              tint(o, fn) for a per-vertex tint (gradients, markings)
  export      export  check  render_preview  render_paint

Things that matter
  * Parts overlap freely (a miniature is layers); nothing needs to be watertight. Normals must face outward:
    generators do this, and for your own meshes use obj(..., recalc=True) or fix_normals(o, outward_from=point).
  * angle=35 (default) keeps hard edges crisp; pass angle=180 for organic or cloth forms, flat=True for facets.
  * Give the body under cloth the same material as the cloth: small pokes then do not show.
  * Cloth: pass over=[objects it must hang outside of]; it rests on them and its folds deepen toward the hem.
  * Keep `glow` small (it blooms in the game). Eidolon accents use `house` (white there; the game tints it).
"""
import bpy, bmesh, os, sys, math, random, subprocess, tempfile, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MODELS = os.path.join(ROOT, 'assets', 'models')
PREVIEW = os.path.join(HERE, '_preview')
TAU = math.tau
V = Vector

# ------------------------------------------------------------------------------------------------ colour
def lin(c):
    """sRGB (r,g,b) in 0..1 or '#rrggbb' -> linear rgb tuple (what Blender and glTF store)."""
    if isinstance(c, str):
        c = c.lstrip('#'); c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def _hex(c):
    c = c.lstrip('#'); return [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]

def shade(srgb, value=.35, sat=1.0):
    """Same hue, value scaled (sRGB in, sRGB out)."""
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*srgb)
    return colorsys.hsv_to_rgb(h, min(1, s * sat), v * value)

HOUSES = {'vael': '#f0b23c', 'morrow': '#9a7bff', 'thorne': '#e5484d', 'ilex': '#2fc6a4'}

# name: (sRGB colour, metallic, roughness, emission strength)
PALETTE = {
    'trim':    ((.83, .62, .22), 1.0, .35, 0),
    'steel':   ((.56, .58, .62), 1.0, .38, 0),
    'dark':    ((.06, .06, .08), .8, .45, 0),
    'leather': ((.23, .14, .09), 0, .70, 0),
    'cloth':   ((.72, .68, .60), 0, .85, 0),
    'skin':    ((.78, .57, .45), 0, .60, 0),
    'bone':    ((.85, .82, .72), 0, .55, 0),
    'wood':    ((.30, .20, .12), 0, .70, 0),
    'stone':   ((.20, .19, .22), 0, .80, 0),
    'glow':    ((1.0, .75, .35), 0, .50, 5.0),
}
MATERIAL_NAMES = ['house', 'house_dark'] + list(PALETTE)
# how strongly worn edges are lightened by the paint pass, per material
_WEAR = {'trim': 1.0, 'steel': 1.0, 'dark': .9, 'leather': .7, 'wood': .6, 'bone': .6, 'stone': .8,
         'cloth': .45, 'house': .5, 'house_dark': .5, 'skin': .35, 'glow': 0}

_S = {'house': None, 'eidolon': False, 'mats': {}}

def begin(house=None, eidolon=False):
    """Start a new model: empty scene. house: 'vael' | 'morrow' | 'thorne' | 'ilex'; eidolon=True makes the
    `house` material white (the game tints it to the summoner's colour)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _S.update(house=house, eidolon=eidolon, mats={})
    random.seed(7); np.random.seed(7)

def M(name):
    """The plain Principled material called `name` (made on first use)."""
    if name in _S['mats']: return _S['mats'][name]
    if name not in MATERIAL_NAMES: raise ValueError('material %r is not in the README list' % name)
    if name in ('house', 'house_dark'):
        if _S['eidolon'] or not _S['house']:
            col = (1, 1, 1) if name == 'house' else (.35, .35, .35)
        else:
            hc = _hex(HOUSES[_S['house']]); col = hc if name == 'house' else shade(hc, .35)
        spec = (col, 0, .62 if name == 'house' else .7, 0)
    else:
        spec = PALETTE[name]
    m = bpy.data.materials.new(name)
    if not m.node_tree or not any(n.bl_idname == 'ShaderNodeBsdfPrincipled' for n in m.node_tree.nodes): m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    c = lin(spec[0])
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Metallic'].default_value = spec[1]
    b.inputs['Roughness'].default_value = spec[2]
    if spec[3]:
        b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = spec[3]
    else:
        b.inputs['Emission Strength'].default_value = 0
    m.diffuse_color = (*c, 1)
    _S['mats'][name] = m
    return m

# ------------------------------------------------------------------------------------------------ transforms
def T(x=0, y=0, z=0):
    if not isinstance(x, (int, float)): x, y, z = x
    return Matrix.Translation((x, y, z))
def R(deg, axis): return Matrix.Rotation(math.radians(deg), 4, axis)
def S(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))

def frame(origin, z, x=None, y=None):
    """4x4 with the given origin whose local +Z points along `z`; `x` (or `y`) is a hint for that axis."""
    z = V(z).normalized()
    if y is not None and x is None:
        y = V(y); x = y.cross(z)
        if x.length < 1e-6: x = z.orthogonal()
    else:
        x = V(x) if x is not None else z.orthogonal()
        x = x - z * x.dot(z)
        if x.length < 1e-6: x = z.orthogonal()
    x.normalize(); yy = z.cross(x)
    m = Matrix((x, yy, z)).transposed().to_4x4(); m.translation = V(origin)
    return m

def aim(p, d, up=(0, 0, 1)):
    """Frame at p with local +Z along d and local +X as close as possible to horizontal."""
    d = V(d).normalized(); x = V(up).cross(d)
    return frame(p, d, x if x.length > 1e-5 else None)

def look(origin, front, up=(0, 0, 1)):
    """Frame at origin whose local -Y (a part's front) points along `front`, with local +Z as close to `up` as it can be."""
    f = V(front).normalized(); u = V(up); u = u - f * u.dot(f)
    u = u.normalized() if u.length > 1e-6 else f.orthogonal().normalized()
    x = (-f).cross(u)
    m = Matrix((x, -f, u)).transposed().to_4x4(); m.translation = V(origin)
    return m

def rot_between(a, b):
    """Shortest rotation (3x3) taking direction a to direction b."""
    return V(a).normalized().rotation_difference(V(b).normalized()).to_matrix()

def mix(a, b, t): return V(a) * (1 - t) + V(b) * t
def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------------------------------------ meshes
def obj(name, verts, faces, mat='steel', angle=35, flat=False, recalc=False, fmat=None, M_=None, **paint):
    """Make a mesh object. mat: a material name, or a list of names with fmat giving one index per face.
    angle: smooth-shading angle in degrees (180 = fully smooth, for organic forms); flat=True for facets.
    paint options (used by finish): wear=0..1 edge lightening, tone=(r,g,b) or number multiplier,
    grad=0..1 darkening toward the lowest part of this object (a painter's wash on cloth)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in verts], [], [tuple(f) for f in faces]); me.update()
    for mn in ([mat] if isinstance(mat, str) else mat): me.materials.append(M(mn))
    if fmat is not None: me.polygons.foreach_set('material_index', np.asarray(fmat, np.int32))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o['angle'] = float(angle); o['flat'] = bool(flat)
    for k, v in paint.items(): o[k] = v
    if recalc: fix_normals(o)
    _shade(o)
    if M_ is not None: o.matrix_world = M_
    return o

def _shade(o):
    me = o.data
    if not len(me.polygons): return
    if o.get('flat'):
        me.polygons.foreach_set('use_smooth', [False] * len(me.polygons))
    else:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if float(o.get('angle', 35)) < 179: me.set_sharp_from_angle(angle=math.radians(float(o.get('angle', 35))))
    me.update()

def fix_normals(o, outward_from=None):
    """Make face normals consistent and pointing outward (closed shells), or away from `outward_from` (open sheets)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if outward_from is not None:
        c = V(outward_from); s = sum((f.calc_center_median() - c).dot(f.normal) * f.calc_area() for f in bm.faces)
        if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return o

def grid(P, mat='steel', closed_u=False, cap0=False, cap1=False, name='grid', fmat=None, flip=False, **kw):
    """Surface through rows of points P[v][u] (all rows the same length). closed_u joins each row into a ring;
    cap0 / cap1 close the first / last ring with a fan. fmat: function (v, u) -> material index, or a list."""
    P = np.asarray(P, float); nv, nu = P.shape[:2]
    verts = P.reshape(-1, 3).tolist(); faces = []; fm = []
    uu = nu if closed_u else nu - 1
    for v in range(nv - 1):
        for u in range(uu):
            a, b = v * nu + u, v * nu + (u + 1) % nu
            f = (a, b, b + nu, a + nu)
            faces.append(f[::-1] if flip else f)
            if callable(fmat): fm.append(fmat(v, u))
    ncap = 0
    for cap, row in ((cap0, 0), (cap1, nv - 1)):
        if not cap: continue
        c = len(verts); verts.append(P[row].mean(0).tolist())
        for u in range(uu):
            a, b = row * nu + u, row * nu + (u + 1) % nu
            f = (b, a, c) if row == 0 else (a, b, c)
            faces.append(f[::-1] if flip else f); ncap += 1
            if callable(fmat): fm.append(fmat(max(0, min(nv - 2, row)), u))
    if fmat is not None and not callable(fmat): fm = list(fmat) + [fmat[-1]] * (len(faces) - len(fmat))
    o = obj(name, verts, faces, mat, fmat=fm if fmat is not None else None, **kw)
    o['grid_nv'] = int(nv); o['grid_nu'] = int(nu); o['grid_closed'] = bool(closed_u)
    return o

def ring(c, x, y, rx, ry=None, n=12, start=0.0, power=2.0):
    """n points of an ellipse (or superellipse, power > 2 is boxier) centred at c in the plane of x and y."""
    ry = rx if ry is None else ry; c, x, y = V(c), V(x), V(y); out = []
    for k in range(n):
        a = start + TAU * k / n; ca, sa = math.cos(a), math.sin(a)
        if power != 2.0:
            ca = math.copysign(abs(ca) ** (2 / power), ca); sa = math.copysign(abs(sa) ** (2 / power), sa)
        out.append(c + x * (rx * ca) + y * (ry * sa))
    return out

def loft(rings, mat='steel', cap0=True, cap1=True, name='loft', **kw):
    """Closed tube through a list of rings (lists of points, same count each)."""
    return grid([[tuple(p) for p in r] for r in rings], mat, closed_u=True, cap0=cap0, cap1=cap1, name=name, **kw)

def path_frames(pts, ref=None):
    """Rotation-minimising frames along a polyline: list of (point, tangent, normal, binormal)."""
    pts = [V(p) for p in pts]; n = len(pts); out = []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        d = d.normalized() if d.length > 1e-9 else V((0, 0, 1))
        if i == 0:
            r = V(ref) if ref is not None else d.orthogonal()
        r = r - d * r.dot(d)
        if r.length < 1e-6: r = d.orthogonal()
        r.normalize(); out.append((p, d, r.copy(), d.cross(r)))
    return out

def tube(pts, rad, mat='steel', seg=8, ref=None, cap=True, name='tube', start=0.0, **kw):
    """Swept tube along pts. rad: number, one per point, or (a, b) pairs for an elliptical section
    (a along `ref`, b across it). ref: direction hint for the section's first axis."""
    fr = path_frames(pts, ref); n = len(fr)
    if not hasattr(rad, '__len__'): rad = [rad] * n
    rings = []
    for (p, d, r, b), q in zip(fr, rad):
        ra, rb = (q if hasattr(q, '__len__') else (q, q))
        rings.append(ring(p, r, b, ra, rb, seg, start))
    return loft(rings, mat, cap, cap, name, **kw)

def lathe(prof, mat='steel', seg=24, name='lathe', M_=None, cap0=True, cap1=True, sx=1.0, sy=1.0, **kw):
    """Revolve the profile [(r, z)] round Z."""
    rings = [[(r * math.cos(TAU * k / seg) * sx, r * math.sin(TAU * k / seg) * sy, z) for k in range(seg)] for r, z in prof]
    o = loft(rings, mat, cap0, cap1, name, **kw)
    if M_ is not None: o.matrix_world = M_
    return o

def ball(c, r, mat='steel', seg=10, rings=6, scale=(1, 1, 1), name='ball', M_=None, **kw):
    """UV sphere (an ellipsoid with scale) centred at c, in the local space of M_ if given."""
    c = np.asarray(c, float); P = []
    for i in range(1, rings):
        a = math.pi * i / rings; z = math.cos(a); q = math.sin(a)
        P.append([(q * math.cos(TAU * k / seg), q * math.sin(TAU * k / seg), z) for k in range(seg)])
    sc = np.asarray(scale, float) * r
    P = np.asarray(P) * sc + c
    verts = P.reshape(-1, 3).tolist() + [(c[0], c[1], c[2] + sc[2]), (c[0], c[1], c[2] - sc[2])]
    faces = []; nr = rings - 1; top, bot = len(verts) - 2, len(verts) - 1
    for i in range(nr - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg; faces.append((a, a + seg, b + seg, b))
    for k in range(seg):
        faces.append((top, k, (k + 1) % seg)); faces.append((bot, (nr - 1) * seg + (k + 1) % seg, (nr - 1) * seg + k))
    return obj(name, verts, faces, mat, M_=M_, **kw)

def box(size, mat='steel', M_=None, name='box', bev=0.0, **kw):
    """Box of full size (x, y, z) centred on the origin of M_."""
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = obj(name, v, f, mat, M_=M_, **kw)
    return bevel(o, bev) if bev else o

def prism(outline, thick, mat='steel', M_=None, name='plate', bev=0.0, **kw):
    """Flat outline [(x, z)] in the local XZ plane, given thickness along Y (centred). Outline counter-clockwise
    seen from -Y (the front)."""
    n = len(outline); t = thick / 2
    v = [(x, -t, z) for x, z in outline] + [(x, t, z) for x, z in outline]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = obj(name, v, f, mat, recalc=True, M_=M_, **kw)
    return bevel(o, bev) if bev else o

def blade(profile, thick, mat='steel', M_=None, name='blade', **kw):
    """Ground blade from a list of (z, left_x, right_x): diamond section, `thick` at the ridge where the blade is
    widest, sharp at both edges. Lies in the local XZ plane, thickness along Y."""
    v = []; f = []; wmax = max(abs(p[2] - p[1]) for p in profile) or 1.0
    for z, xl, xr in profile:
        xm = (xl + xr) / 2; t = thick * (.3 + .7 * abs(xr - xl) / wmax)
        v += [(xl, 0, z), (xm, -t / 2, z), (xr, 0, z), (xm, t / 2, z)]
    n = len(profile)
    for i in range(n - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4; f.append((a, b, b + 4, a + 4))
    f += [(3, 2, 1, 0), tuple((n - 1) * 4 + k for k in range(4))]
    return obj(name, v, f, mat, recalc=True, M_=M_, **kw)

def tint(o, fn):
    """Per-vertex tint for one part: fn(local_position) -> a number or (r, g, b), multiplied into that part's paint
    (a gradient along a blade, markings on a wing, a darker belly). Values above 1 only undo darkening elsewhere:
    the painted colour never exceeds the material's own. Call any time before finish()."""
    me = o.data; a = me.attributes.get('tint') or me.attributes.new('tint', 'FLOAT_COLOR', 'POINT'); vals = []
    for v in me.vertices:
        q = fn(v.co); q = (q, q, q) if isinstance(q, (int, float)) else tuple(q)
        vals += [q[0], q[1], q[2], 1.0]
    a.data.foreach_set('color', vals)
    return o

def place(o, M_):
    """Move an object (or list) by the matrix M_ (applied on top of its current transform)."""
    for q in (o if isinstance(o, (list, tuple)) else [o]): q.matrix_world = M_ @ q.matrix_world
    return o

def mirror(o, name=None):
    """A copy of object o mirrored across the YZ plane (x -> -x), with its faces turned the right way out."""
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    c.matrix_world = Matrix.Diagonal((-1, 1, 1, 1)) @ o.matrix_world
    if name: c.name = name
    return c

# ---- modifiers (applied by finish)
def bevel(o, w=.015, seg=1, angle=35):
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(angle); b.harden_normals = False
    return o

def solid(o, thick=.03, offset=1.0, inner=None, rim=None, even=True):
    """Give a sheet thickness. offset 1 grows outward (along the normals), -1 inward, 0 both ways.
    inner / rim: material names for the inside layer and the edge band (default: same as the sheet).
    even=False for cloth and anything sharply folded (even thickness throws a spike out of a tight fold)."""
    s = o.modifiers.new('solid', 'SOLIDIFY'); s.thickness = thick; s.offset = offset; s.use_even_offset = even
    s.use_rim = True
    names = [m.name for m in o.data.materials]
    for nm, attr in ((inner, 'material_offset'), (rim, 'material_offset_rim')):
        if nm:
            if nm not in names: o.data.materials.append(M(nm)); names.append(nm)
            setattr(s, attr, names.index(nm))        # offsets are relative to slot 0: use single-material sheets
    return o

def subsurf(o, levels=1):
    s = o.modifiers.new('ss', 'SUBSURF'); s.levels = levels; s.render_levels = levels
    return o

def apply_mods(o):
    """Replace the object's mesh by its evaluated (modifiers applied) mesh, in world space."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = o.data; o.modifiers.clear(); o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    mw = o.matrix_world.copy()
    me.transform(mw)
    if mw.determinant() < 0: me.flip_normals()
    o.matrix_world = Matrix.Identity(4)
    me.update()
    return o

def join(objs, name='joined'):
    """Join objects (modifiers applied first) into one."""
    objs = [o for o in objs if o is not None]
    for o in objs: apply_mods(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name
    return objs[0]

def tri_count(objs=None):
    """Triangles in the given objects (default: every mesh in the scene), modifiers applied."""
    dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in (objs or [o for o in bpy.context.scene.objects if o.type == 'MESH']):
        me = o.evaluated_get(dg).to_mesh(); n += sum(len(p.vertices) - 2 for p in me.polygons)
    return n

# ------------------------------------------------------------------------------------------------ paint
def _vnoise(p, freq, seed=0):
    """Smooth value noise in -1..1 for an array of points [n,3]."""
    q = p * freq + seed * 17.13; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
    def h(a, b, c):
        n = (a * 374761393 + b * 668265263 + c * 2147483647 + seed * 982451653) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out

def paint(o, rays=32, dist=1.6, seed=3, ground=0.0, verbose=True):
    """Write the 'paint job' to a float colour attribute 'Col' on the joined figure o:
    ambient occlusion (cosine-weighted rays against a BVH of the whole figure plus the ground), a soft top-down
    highlight, lighter worn edges and darker creases from curvature, and slight variation. About 0.3..1.0."""
    me = o.data; n = len(me.vertices); rng = np.random.default_rng(seed)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    nr = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3).astype(np.float64)
    polys = [tuple(p.vertices) for p in me.polygons]
    # --- ambient occlusion
    g = 60.0
    bv = [tuple(c) for c in co] + [(-g, -g, ground - 1e-3), (g, -g, ground - 1e-3), (g, g, ground - 1e-3), (-g, g, ground - 1e-3)]
    bvh = BVHTree.FromPolygons(bv, polys + [(n, n + 1, n + 2, n + 3)], all_triangles=False, epsilon=0.0)
    a = np.where(np.abs(nr[:, 0:1]) > .9, np.array([[0, 1, 0]]), np.array([[1, 0, 0]]))
    t = np.cross(nr, a); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = np.cross(nr, t)
    k = np.arange(rays); u1 = (k + .5) / rays; r = np.sqrt(u1); z = np.sqrt(1 - u1)
    ao = np.empty(n)
    phase = rng.random(n) * TAU
    org = (co + nr * 0.012).tolist()
    for i in range(n):
        ph = phase[i] + k * 2.399963229728653
        d = (np.outer(r * np.cos(ph), t[i]) + np.outer(r * np.sin(ph), b[i]) + np.outer(z, nr[i])).tolist()
        oi = org[i]; occ = 0.0
        for dk in d:
            hit = bvh.ray_cast(oi, dk, dist)
            if hit[0] is not None: occ += 1.0 - (hit[3] / dist) ** 1.5
        ao[i] = 1.0 - occ / rays
    # --- edges: smooth the AO a little, and measure curvature
    ne = len(me.edges); ed = np.empty(ne * 2, np.int32); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    deg = np.zeros(n); np.add.at(deg, ed[:, 0], 1); np.add.at(deg, ed[:, 1], 1); deg = np.maximum(deg, 1)
    def nbr_mean(x):
        s = np.zeros(n); np.add.at(s, ed[:, 0], x[ed[:, 1]]); np.add.at(s, ed[:, 1], x[ed[:, 0]]); return s / deg
    ao = .55 * ao + .45 * nbr_mean(ao)
    dv = co[ed[:, 1]] - co[ed[:, 0]]; ln = np.maximum(np.linalg.norm(dv, axis=1), 1e-9); dv /= ln[:, None]
    cv = np.zeros(n)
    np.add.at(cv, ed[:, 0], -(nr[ed[:, 0]] * dv).sum(1)); np.add.at(cv, ed[:, 1], (nr[ed[:, 1]] * dv).sum(1))
    cv /= deg; cv = .6 * cv + .4 * nbr_mean(cv)
    # --- per-vertex options carried from the parts
    wear = np.full(n, .7); tone = np.ones((n, 3)); grad = np.zeros(n)
    if '_wear' in me.attributes:
        w = np.empty(n, np.float32); me.attributes['_wear'].data.foreach_get('value', w); wear = w.astype(float)
    if '_tone' in me.attributes:
        c = np.empty(n * 4, np.float32); me.attributes['_tone'].data.foreach_get('color', c); c = c.reshape(-1, 4)
        tone = c[:, :3].astype(float); grad = c[:, 3].astype(float)
    # --- combine
    up = nr[:, 2]; zr = (co[:, 2] - co[:, 2].min()) / max(1e-6, co[:, 2].max() - co[:, 2].min())
    val = (.30 + .60 * np.clip((ao - .22) / .74, 0, 1) ** 1.25) * (.90 + .10 * up - .04 * (up < -.3)) * (.93 + .07 * np.clip(zr * 1.6, 0, 1))
    val += wear * .17 * smoothstep(.05, .45, cv) - .10 * smoothstep(.05, .5, -cv)
    val *= 1 + .035 * _vnoise(co, 1.7, seed) + .02 * _vnoise(co, 6.0, seed + 1) + .012 * (rng.random(n) - .5)
    val *= grad                                            # (1 where no wash)
    val = np.clip(val, .30, 1.0)
    sh = np.clip(1 - ao, 0, 1)[:, None] * .5               # cool shadows, warm light: a painter's two-tone
    col = val[:, None] * ((1 - sh) + sh * np.array([.86, .90, 1.0])) * (1 - .05 * np.clip(up, 0, 1)[:, None] * np.array([0, .25, 1.0]))
    col = np.clip(col * tone, .0, 1.0)
    col = np.maximum(col, .30 * np.clip(tone, 0, 1) * .85)
    for nm in ('Col', '_tone', '_wear'):
        if nm in me.attributes: me.attributes.remove(me.attributes[nm])
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    rgba = np.ones((n, 4), np.float32); rgba[:, :3] = col
    ca.data.foreach_set('color', rgba.ravel())
    me.color_attributes.active_color = ca
    try: me.color_attributes.render_color_index = list(me.color_attributes).index(ca)
    except Exception: pass
    if verbose: print('PAINT %d verts  ao mean %.2f  min %.2f  colour mean %.2f' % (n, ao.mean(), ao.min(), col.mean()), flush=True)
    return ao

def _prep(o):
    """Apply modifiers, set shading, and store the per-part paint options as attributes that survive joining."""
    apply_mods(o); me = o.data
    if not len(me.polygons): return False
    _shade(o)
    n = len(me.vertices)
    # wear per vertex from the materials of the faces around it (or the part's own setting)
    names = [m.name if m else 'steel' for m in me.materials] or ['steel']
    w = np.zeros(n, np.float32)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    fw = np.array([_WEAR.get(nm, .6) for nm in names], np.float32)[np.clip(mi, 0, len(names) - 1)]
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    np.maximum.at(w, lv, np.repeat(fw, lt))
    if 'wear' in o: w[:] = float(o['wear'])
    isglow = np.zeros(n, bool)
    if 'glow' in names:
        gi = names.index('glow'); np.logical_or.at(isglow, lv, np.repeat(mi == gi, lt))
    a = me.attributes.new('_wear', 'FLOAT', 'POINT'); a.data.foreach_set('value', w)
    tone = o.get('tone', 1.0)
    if tone is None: tone = 1.0
    tone = np.array([tone] * 3 if isinstance(tone, (int, float)) else list(tone), np.float32)
    c = np.ones((n, 4), np.float32); c[:, :3] = tone
    if 'tint' in me.attributes:                           # per-vertex tint set with tint(o, fn)
        t = np.empty(n * 4, np.float32); me.attributes['tint'].data.foreach_get('color', t); c[:, :3] *= t.reshape(-1, 4)[:, :3]
        me.attributes.remove(me.attributes['tint'])
    gr = float(o.get('grad', 0))
    if gr > 0:
        z = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', z); z = z.reshape(-1, 3)[:, 2]
        s = (z - z.min()) / max(1e-6, z.max() - z.min()); c[:, 3] = 1 - gr * (1 - s) ** 1.5
    c[isglow, :3] = 1.25; c[isglow, 3] = 1
    a = me.attributes.new('_tone', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.ravel())
    return True

KINDS = {'blade': dict(tris=30000, base=(1.5, .25), head=4.0, top=5.6, reach=3.2, span=6.6, ao=1.5),
         'champion': dict(tris=40000, base=(1.9, .30), head=5.2, top=7.4, reach=4.0, span=8.4, ao=1.9),
         'eidolon': dict(tris=45000, base=(2.1, .30), head=None, top=9.5, reach=4.5, span=10.4, ao=2.4)}

def finish(name, kind, preview=True, objs=None, small=True):
    """Join every mesh in the scene, paint it, export assets/models/{units|eidolons}/NAME.glb, run the checker,
    and render the preview sheet tools/art3d/_preview/NAME.png. Returns True when the checker prints PASS."""
    t0 = time.time(); K = KINDS[kind]
    objs = objs or [o for o in bpy.context.scene.objects if o.type == 'MESH']
    keep = []
    for o in objs:
        if _prep(o): keep.append(o)
        else: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in keep: o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    if len(keep) > 1: bpy.ops.object.join()
    fig = keep[0]; fig.name = name; fig.data.name = name
    me = fig.data
    # drop unused material slots
    used = set(np.unique(np.array([p.material_index for p in me.polygons])))
    for i in reversed(range(len(me.materials))):
        if i not in used: me.materials.pop(index=i)
    # sit on the ground
    z = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', z); zmin = float(z.reshape(-1, 3)[:, 2].min())
    if abs(zmin) > 1e-4: me.transform(Matrix.Translation((0, 0, -zmin)))
    me.update()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print('FIGURE %s: %d triangles (limit %d), %d vertices, %d parts' % (name, tris, K['tris'], len(me.vertices), len(keep)), flush=True)
    paint(fig, dist=K['ao'])
    sub = 'eidolons' if kind == 'eidolon' else 'units'
    path = os.path.join(MODELS, sub, name + '.glb'); os.makedirs(os.path.dirname(path), exist_ok=True)
    export(fig, path)
    ok = check(path, kind)
    print('BUILT %s in %.1fs' % (name, time.time() - t0), flush=True)
    if preview: render_preview(path, name, kind, small=small)
    return ok

def export(o, path):
    """Write one object as GLB: Y up, vertex colours (COLOR_0) from the active colour attribute, no UVs,
    no cameras / lights / armatures / animations."""
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_yup=True,
        export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
        export_texcoords=False, export_normals=True, export_tangents=False, export_materials='EXPORT',
        export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False,
        export_extras=False)
    print('EXPORTED %s (%.2f MB)' % (path, os.path.getsize(path) / 1048576), flush=True)

def check(path, kind):
    """Run tools/art3d/glb.mjs check on the file; prints its report and returns True on PASS."""
    try:
        r = subprocess.run(['node', os.path.join(HERE, 'glb.mjs'), 'check', path, '--kind', kind], capture_output=True, text=True)
    except FileNotFoundError:
        r = subprocess.run(['/opt/homebrew/bin/node', os.path.join(HERE, 'glb.mjs'), 'check', path, '--kind', kind], capture_output=True, text=True)
    print('CHECK ' + r.stdout.strip().replace('\n', '\nCHECK '), flush=True)
    return r.returncode == 0

# ------------------------------------------------------------------------------------------------ preview
def _cycles(samples=48):
    s = bpy.context.scene; s.render.engine = 'CYCLES'
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = d.type == 'METAL'
        s.cycles.device = 'GPU'
    except Exception as e:
        print('cycles on CPU:', e)
    s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = True; s.cycles.max_bounces = 4; s.cycles.sample_clamp_indirect = 4
    try: s.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass

def _preview_scene(path):
    """Fresh scene holding the exported GLB exactly as written, lit like a miniature on a table."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    s = bpy.context.scene
    lo = np.full(3, 1e9); hi = -lo
    for o in s.objects:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            p = o.matrix_world @ V(c); lo = np.minimum(lo, p); hi = np.maximum(hi, p)
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB')
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value = -1; mp.inputs[2].default_value = 1
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs[2], mp.inputs[0]); nt.links.new(mp.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position = .30; e[0].color = (.10, .09, .09, 1); e[1].position = .62; e[1].color = (.62, .66, .78, 1)
    m = e.new(.5); m.color = (.50, .44, .40, 1)
    nt.links.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .95
    def sun(d, power, col, angle=.12):
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = col; l.angle = angle
        ob = bpy.data.objects.new('sun', l); s.collection.objects.link(ob)
        ob.matrix_world = V(d).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    sun((-.55, -.65, .70), 3.4, (1.0, .95, .86))          # key: upper left front
    sun((.75, .55, .35), 1.6, (.70, .80, 1.0), .3)        # rim: behind right
    pm = bpy.data.meshes.new('ground'); g = 80
    pm.from_pydata([(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [], [(0, 1, 2, 3)]); pm.update()
    po = bpy.data.objects.new('ground', pm); s.collection.objects.link(po); po.is_shadow_catcher = True
    s.render.film_transparent = True
    s.view_settings.view_transform = 'Standard'
    try: s.view_settings.look = 'None'
    except Exception: pass
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    return lo, hi

def _shot(az, el, target, span, w, h, path, lens=85):
    s = bpy.context.scene
    cam = s.camera
    if cam is None:
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); s.collection.objects.link(cam); s.camera = cam
    cam.data.lens = lens; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_end = 500
    dist = span / 2 / math.tan(math.atan(12 / lens))
    a, e = math.radians(az), math.radians(el)
    d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    loc = V(target) + d * dist
    cam.matrix_world = Matrix.Translation(loc) @ (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)

def _over(a, bg):
    return a[..., :3] * a[..., 3:4] + np.asarray(bg, np.float32) * (1 - a[..., 3:4])

def _save(path, rgb):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new('out', w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.filepath_raw = path; im.save()
    bpy.data.images.remove(im)

VIEWS = [('front', 0, 8), ('three-quarter', -38, 14), ('back three-quarter', 148, 14), ('game camera', 12, 45)]

def render_preview(path, name, kind, small=True, samples=48, size=(600, 800), out=None, views=None, zoom=1.0, look_at=None):
    """Four views side by side of the exported file (front, three-quarter, back three-quarter, 45 degrees above),
    written to tools/art3d/_preview/NAME.png; with small=True also NAME-small.png, the figure at the size the game
    shows it from its overview distance (about 60 pixels tall), actual size and enlarged."""
    t0 = time.time(); K = KINDS[kind]
    lo, hi = _preview_scene(path); _cycles(samples)
    os.makedirs(PREVIEW, exist_ok=True); tmp = tempfile.mkdtemp()
    if kind == 'eidolon' and tuple(size) == (600, 800): size = (800, 800)        # creatures are often wider than tall
    w, h = size; bgc = np.array([.115, .118, .135], np.float32)
    top = float(hi[2]); span = max(K['span'] * (top + .9) / (K['top'] + .9), top + 1.0, float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.035 * h / w)
    target = (0, 0, top / 2 - .05 * span + .1)
    if look_at is not None: target = look_at
    elif zoom == 1.0:                                       # nothing may be cut off: widen the view for outspread wings, long weapons
        pts = []
        for o in bpy.context.scene.objects:
            if o.type != 'MESH' or o.name == 'ground': continue
            c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c)
            mw = np.array(o.matrix_world, np.float32); pts.append(c.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
        pts = np.concatenate(pts) - np.asarray(target, np.float32)
        for _, az, el in (views or VIEWS):
            a_, e_ = math.radians(az), math.radians(el)
            f = -np.array([math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_)], np.float32)
            r_ = np.cross(f, [0, 0, 1]); r_ /= max(1e-9, np.linalg.norm(r_)); u_ = np.cross(r_, f)
            span = max(span, 2.12 * float(np.abs(pts @ u_).max()), 2.12 * float(np.abs(pts @ r_).max()) * h / w)
    shots = [_over(_shot(az, el, target, span / zoom, w, h, os.path.join(tmp, 'v%d.png' % i)), bgc) for i, (_, az, el) in enumerate(views or VIEWS)]
    sheet = np.concatenate(shots, 1)
    out = out or os.path.join(PREVIEW, name + '.png')
    _save(out, sheet); print('PREVIEW %s (%.1fs)' % (out, time.time() - t0), flush=True)
    if small:
        # the whole figure about 60 px tall on a board-like ground, as the game shows it from far away
        px = 60; hh = 110; ww = 110
        board = np.array([.19, .17, .16], np.float32); tiles = []
        body_h = K['head'] or top                     # the character itself is 60 px tall; weapons and crests add to it
        for az, el in ((12, 45), (-150, 45), (0, 12)):
            a = _over(_shot(az, el, (0, 0, body_h * .50), body_h * hh / px, ww, hh, os.path.join(tmp, 's.png')), board)
            big = np.repeat(np.repeat(a, 4, 0), 4, 1)
            pad = np.tile(board, (big.shape[0], ww + 16, 1)); y0 = (big.shape[0] - hh) // 2
            pad[y0:y0 + hh, 8:8 + ww] = a
            tiles += [pad, big]
        _save(os.path.join(PREVIEW, name + '-small.png'), np.concatenate(tiles, 1))
        print('PREVIEW %s-small.png' % os.path.join(PREVIEW, name), flush=True)

def render_paint(path, out, kind='blade', size=(600, 800), views=((0, 8), (148, 14))):
    """Debug picture: only the vertex colours of an exported file (no lighting), to judge the paint job."""
    K = KINDS[kind]; lo, hi = _preview_scene(path); s = bpy.context.scene
    for m in bpy.data.materials:
        if not m.node_tree: continue
        nt = m.node_tree
        outn = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
        if not outn: continue
        em = nt.nodes.new('ShaderNodeEmission'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Color'
        nt.links.new(at.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], outn.inputs['Surface'])
    for o in list(s.objects):
        if o.type == 'LIGHT' or o.name == 'ground': bpy.data.objects.remove(o)
    s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    _cycles(8); top = float(hi[2]); span = max(top + 1.0, float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.38)
    tmp = tempfile.mkdtemp(); w, h = size
    shots = [_over(_shot(az, el, (0, 0, top / 2), span, w, h, os.path.join(tmp, 'p.png')), (.5, .2, .2)) for az, el in views]
    _save(out, np.concatenate(shots, 1)); print('PAINTVIEW', out, flush=True)

def quicklook(out=None, views=((0, 8), (-38, 14), (148, 14)), size=(420, 560), span=None, target=None):
    """Fast clay render of the scene as it stands (no export, no paint): for checking shapes while modelling.
    Writes tools/art3d/_preview/_quick_SCRIPTNAME.png unless `out` is given."""
    s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'
    sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_shadows = False; sh.show_object_outline = False
    s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    dg = bpy.context.evaluated_depsgraph_get(); lo = np.full(3, 1e9); hi = -lo
    for o in s.objects:
        if o.type != 'MESH': continue
        for c in o.evaluated_get(dg).bound_box:
            p = o.matrix_world @ V(c); lo = np.minimum(lo, p); hi = np.maximum(hi, p)
    w, h = size
    span = span or max(float(hi[2] - lo[2]) * 1.12, float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.1 * h / w)
    target = target or (float(hi[0] + lo[0]) / 2, float(hi[1] + lo[1]) / 2, float(hi[2] + lo[2]) / 2)
    tmp = tempfile.mkdtemp()
    shots = [_over(_shot(az, el, target, span, w, h, os.path.join(tmp, 'q.png')), (.30, .31, .34)) for az, el in views]
    if not out:
        scr = next((a for a in sys.argv if a.endswith('.py')), 'scene')
        out = os.path.join(PREVIEW, '_quick_%s.png' % os.path.splitext(os.path.basename(scr))[0])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    _save(out, np.concatenate(shots, 1)); print('QUICK', out, flush=True)

# ------------------------------------------------------------------------------------------------ base
def base(kind='blade', seed=1, radius=None, height=None, rim='house', top='stone'):
    """The round miniature base from the README: stone plinth, a rim ring in the `house` material that also shows
    from above, and a paved stone top. Its top surface (where feet stand) is at z = height. Returns the objects."""
    R_, H = KINDS[kind]['base']; R_ = radius or R_; H = height or H
    rnd = random.Random(seed); out = []
    prof = [(R_, 0), (R_, .36 * H), (R_ - .04, .44 * H), (R_ - .04, H - .045), (R_ - .085, H), (.865 * R_, H), (.845 * R_, H - .05), (0.0, H - .05)]
    seg = 56 if R_ < 1.7 else 64
    fm = lambda v, u: 0 if v < 2 or v >= 6 else 1
    out.append(lathe(prof, [top, rim], seg, 'base', cap0=False, cap1=False, fmat=fm))
    # paving: rings of slabs with gaps
    Ri = .835 * R_; zt = H - .008; gap = .028 * (R_ / 1.5) ** .5
    rings = [(0, .27, 1), (.27, .62, 5), (.62, 1.0, 9)] if R_ < 1.7 else [(0, .22, 1), (.22, .50, 5), (.50, .76, 8), (.76, 1.0, 13)]
    verts = []; faces = []
    for r0, r1, cnt in rings:
        off = rnd.random() * TAU
        cuts = sorted(off + TAU * (k + rnd.uniform(-.18, .18)) / cnt for k in range(cnt))
        for k in range(cnt):
            a0, a1 = cuts[k], (cuts[(k + 1) % cnt] + (TAU if k == cnt - 1 else 0))
            ra, rb = r0 * Ri + (gap / 2 if r0 > 0 else 0), r1 * Ri - gap / 2
            ga = gap / 2 / max(ra, .08); gb = gap / 2 / rb
            na = max(1, int((a1 - a0) / .5)); nb = max(2, int((a1 - a0) * rb / .34))
            dz = rnd.uniform(-.010, .010); tilt = (rnd.uniform(-.012, .012), rnd.uniform(-.012, .012))
            if cnt == 1:
                o = [(rb * math.cos(TAU * i / 9 + off), rb * math.sin(TAU * i / 9 + off)) for i in range(9)]
            else:
                o = [(rb * math.cos(a), rb * math.sin(a)) for a in np.linspace(a0 + gb, a1 - gb, nb + 1)]
                o += [(ra * math.cos(a), ra * math.sin(a)) for a in np.linspace(a1 - ga, a0 + ga, na + 1)]
            cx = sum(p[0] for p in o) / len(o); cy = sum(p[1] for p in o) / len(o)
            b = len(verts); n = len(o)
            for x, y in o:                                  # top face, pulled in a little: a worn bevel
                verts.append((cx + (x - cx) * .93, cy + (y - cy) * .93, zt + dz + tilt[0] * (x - cx) + tilt[1] * (y - cy)))
            for x, y in o: verts.append((x, y, zt - .022 + dz))
            for x, y in o: verts.append((x, y, H - .052))
            faces.append(tuple(range(b, b + n)))
            for i in range(n):
                j = (i + 1) % n
                faces.append((b + i, b + n + i, b + n + j, b + j)); faces.append((b + n + i, b + 2 * n + i, b + 2 * n + j, b + n + j))
    out.append(obj('paving', verts, faces, top, recalc=True, angle=30))
    return out

# ------------------------------------------------------------------------------------------------ rig
# Rest proportions in head units (1 head = body height / 7.5), feet on z = 0, facing -Y, left side +X.
PROP = dict(ankle=.40, knee=2.12, hip=3.95, hip_x=.43, pelvis=4.02, waist=4.64, chest=5.32, neck=6.40, head=6.76, top=7.5,
            shoulder_x=1.20, shoulder_y=.04, shoulder_z=6.14, uparm=1.42, forearm=1.18, hand=.80, foot=1.25)

def _rot(bend=0, side=0, twist=0):
    """Joint rotation: bend forward (+), lean to the figure's left (+), twist to the figure's left (+). Degrees."""
    return R(twist, 'Z') @ R(side, 'Y') @ R(bend, 'X')

def _ik(a, w, l1, l2, pole):
    """Two-bone IK: joint position between a and w (w pulled in if out of reach), bending toward `pole`."""
    a, w = V(a), V(w); d = w - a; D = d.length; lim = (l1 + l2) * .999
    if D > lim: w = a + d * (lim / D); d = w - a; D = lim
    D = max(D, abs(l1 - l2) + 1e-4); dn = d.normalized()
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); hh = math.sqrt(max(l1 * l1 - x * x, 0))
    p = V(pole); p = p - dn * p.dot(dn)
    p = p.normalized() if p.length > 1e-6 else dn.orthogonal().normalized()
    return a + dn * x + p * hh, w

class Rig:
    """A posed humanoid skeleton. Lengths the caller gives are in HEAD UNITS (hu; 1 hu = body height / 7.5) when they
    are relative to the body, and in world units when they are places on the base (feet).

        rig = Rig('blade')                      # or Rig('champion'); height= sets the standing body height
        rig.stance(...); rig.torso(...); rig.arm(...) / rig.grip(...)
        rig.J['wrist_R']                        # world position of a joint
        rig.F['chest']                          # 4x4 frame of a bone: local +X figure-left, -Y front, +Z up (rest)
        rig.at('chest', (0, -1, .5))            # world point from bone-local head units
        rig.girth = 1.3                         # optional: widen everything fitted round the torso (cuirass, gorget,
                                                # fauld, belt, tabard, robe, cowl, strap) to match a Rig(build=1.3) body

    Bones: pelvis spine chest neck head, and per side (_L / _R): uparm forearm hand thigh shin foot.
    Limb bones run along their local -Z (from joint to joint); spine bones along +Z.
    Joints: pelvis waist chest neck head top, shoulder_ elbow_ wrist_ hip_ knee_ ankle_ (+ L / R)."""

    def __init__(self, kind='blade', height=None, heads=7.5, hands=1.18, feet=1.1, shoulders=1.0, build=1.0, legs=1.0, arms=1.0,
                 ground=None, _rest=False):
        K = KINDS[kind]; self.kind = kind; self.build = (build, legs, arms)
        self.ground = K['base'][1] if ground is None else ground
        self.H = height or ((K['head'] or 4.0) - self.ground) * 1.03
        self.hu = self.H / heads
        self.p = dict(PROP); self.p['shoulder_x'] *= shoulders
        self.hands = hands; self.feet = feet
        self.F = {}; self.J = {}; self.grips = {}; self.footspec = {}; self.S = {}
        self._is_rest = _rest
        self.radii = {nd[0]: (nd[3][0] * self.hu * .93, nd[3][1] * self.hu * .93) for nd in _nodes(build, legs, arms)}
        if not _rest:
            self.stance(); self.torso(); self.arm('L'); self.arm('R')

    # ---- helpers
    def u(self, x): return x * self.hu
    def at(self, bone, p):
        """World point from a bone-local point given in head units."""
        return self.F[bone] @ (V(p) * self.hu)
    def dir(self, bone, d):
        """World direction from a bone-local direction."""
        return (self.F[bone].to_3x3() @ V(d)).normalized()
    def L(self, name): return self.p[name] * self.hu
    @property
    def thigh(self): return (self.p['hip'] - self.p['knee']) * self.hu
    @property
    def shin(self): return (self.p['knee'] - self.p['ankle']) * self.hu

    # ---- legs and pelvis
    def stance(self, feet=None, crouch=0.0, shift=(0, 0), yaw=0, lean=0, tilt=0, knees=None, straight=.992):
        """Place the feet and hang the pelvis over them; the legs are solved (two-bone IK).
        feet: {'L': (x, y, yaw[, lift]), 'R': ...} in WORLD units on the base: (x, y) is the point under the ankle,
              yaw turns the toes toward the figure's left (+X) in degrees (so toes-out is + for L and - for R),
              lift raises the heel by that many degrees (the foot rolls on its ball).
        crouch: lower the pelvis by this many head units below the highest reachable position.
        shift: move the pelvis (x, y) in head units from the midpoint between the feet.
        yaw / lean / tilt: pelvis turn to the left, forward lean, and sideways tilt (left hip down), degrees.
        knees: optional {'L': (x, y, z), ...} world direction each knee points to (default: along its toes)."""
        p = self.p; hx = p['hip_x'] * self.hu
        feet = dict(feet or {}); feet.setdefault('L', (hx * 1.05, 0, 6)); feet.setdefault('R', (-hx * 1.05, 0, -6))
        ah = p['ankle'] * self.hu; fl = p['foot'] * self.hu * self.feet
        for s, f in feet.items():
            x, y, yw = f[:3]; lift = f[3] if len(f) > 3 else 0
            fwd = V((math.sin(math.radians(yw)), -math.cos(math.radians(yw)), 0)); c, sn = math.cos(math.radians(lift)), math.sin(math.radians(lift))
            ballp = V((x, y, self.ground)) + fwd * (.45 * fl)
            ank = ballp + fwd * (-.45 * fl * c + ah * sn) + V((0, 0, .45 * fl * sn + ah * c))
            self.J['ankle_' + s] = ank
            self.F['foot_' + s] = T(ank) @ R(yw, 'Z') @ R(lift, 'X')
            self.footspec[s] = dict(pos=V((x, y, self.ground)), fwd=fwd, yaw=yw, lift=lift, ball=ballp, len=fl, ah=ah)
        Rp = R(yaw, 'Z') @ R(lean, 'X') @ R(tilt, 'Y')
        mid = (self.J['ankle_L'] + self.J['ankle_R']) / 2
        px, py = mid.x + shift[0] * self.hu, mid.y + shift[1] * self.hu
        hip_l = {s: Rp.to_3x3() @ V((sg * hx, 0, (p['hip'] - p['pelvis']) * self.hu)) for s, sg in (('L', 1), ('R', -1))}
        leg = self.thigh + self.shin
        z = self.ground + ah + leg + (p['pelvis'] - p['hip']) * self.hu + .2
        for _ in range(400):
            ok = all((V((px, py, z)) + hip_l[s] - self.J['ankle_' + s]).length <= straight * leg for s in 'LR')
            if ok: break
            z -= .01 * self.hu
        z -= crouch * self.hu
        self.F['pelvis'] = T(px, py, z) @ Rp
        self.J['pelvis'] = V((px, py, z))
        for s in 'LR':
            hip = V((px, py, z)) + hip_l[s]; self.J['hip_' + s] = hip
            fs = self.footspec[s]
            pole = V((knees or {}).get(s, fs['fwd'] * .8 + self.dir('pelvis', (0, -1, 0)) * .2 + V((0, 0, .05))))
            knee, _ = _ik(hip, self.J['ankle_' + s], self.thigh, self.shin, pole)
            self.J['knee_' + s] = knee
            for bone, a, b in (('thigh_' + s, hip, knee), ('shin_' + s, knee, self.J['ankle_' + s])):
                d = (b - a).normalized(); y = -(pole - d * pole.dot(d))
                self.F[bone] = frame(a, -d, y=y)
        if 'chest' in self.F: self.torso(**self._torso)       # keep the upper body attached
        return self

    # ---- spine
    def torso(self, spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0)):
        """Bend the spine. Each joint takes (bend forward, lean to the left, twist to the left) in degrees,
        relative to the bone below it: spine (at the waist), chest, neck, head."""
        p = self.p; hu = self.hu; self._torso = dict(spine=spine, chest=chest, neck=neck, head=head)
        self.F['spine'] = self.F['pelvis'] @ T(0, 0, (p['waist'] - p['pelvis']) * hu) @ _rot(*spine)
        self.F['chest'] = self.F['spine'] @ T(0, 0, (p['chest'] - p['waist']) * hu) @ _rot(*chest)
        self.F['neck'] = self.F['chest'] @ T(0, .05 * hu, (p['neck'] - p['chest']) * hu) @ _rot(*neck)
        self.F['head'] = self.F['neck'] @ T(0, 0, (p['head'] - p['neck']) * hu) @ _rot(*head)
        for j in ('spine', 'chest', 'neck', 'head'): self.J[{'spine': 'waist'}.get(j, j)] = self.F[j].translation.copy()
        self.J['top'] = self.at('head', (0, -.06, p['top'] - p['head']))
        for s, sg in (('L', 1), ('R', -1)):
            self.J['shoulder_' + s] = self.at('chest', (sg * p['shoulder_x'], p['shoulder_y'], p['shoulder_z'] - p['chest']))
        for s in 'LR':
            if s in self.S: self._arm(s, **self.S[s])
        return self

    # ---- arms
    def arm(self, side, hand=None, elbow=None, swing=None, bend=12, toward=None, hand_dir=None):
        """Pose an arm. Either give `hand`, a WORLD point for the wrist (the elbow is solved; `elbow` is a world
        direction hint for where the elbow points, default down, back and out), or give joint angles:
        swing=(raise, fwd): the upper arm is raised `raise` degrees from hanging, toward the side when fwd = 0,
        straight ahead when fwd = 90, behind when fwd = -90 (relative to the chest); bend = elbow angle in degrees,
        folding the forearm toward the chest-local direction `toward` (default forward and up).
        hand_dir: optional world direction for the hand (default: continues the forearm)."""
        self.S[side] = dict(hand=hand, elbow=elbow, swing=swing, bend=bend, toward=toward, hand_dir=hand_dir)
        self.grips.pop(side, None)
        self._arm(side, **self.S[side])
        return self

    def _arm(self, side, hand=None, elbow=None, swing=None, bend=12, toward=None, hand_dir=None, grip=None):
        sg = 1 if side == 'L' else -1; sh = self.J['shoulder_' + side]; l1, l2 = self.L('uparm'), self.L('forearm')
        if grip is not None:
            hand = self._grip_wrist(side, grip)
        if hand is not None:
            pole = V(elbow) if elbow is not None else self.dir('chest', (sg * .45, .55, -.70))
            el, w = _ik(sh, hand, l1, l2, pole)
        else:
            rs, fw = (swing or (8, 0)); rs, fw = math.radians(rs), math.radians(fw)
            d = self.dir('chest', (sg * math.sin(rs) * math.cos(fw), -math.sin(rs) * math.sin(fw), -math.cos(rs)))
            tw = self.dir('chest', toward or (-sg * .25, -1, .45))
            ax = d.cross(tw)
            ax = ax.normalized() if ax.length > 1e-6 else d.orthogonal()
            d2 = Quaternion(ax, math.radians(bend)) @ d
            el = sh + d * l1; w = el + d2 * l2
            pole = -(d2 - d * d2.dot(d)) if bend > 1 else self.dir('chest', (0, 1, 0))
        self.J['elbow_' + side] = el; self.J['wrist_' + side] = w
        for bone, a, b in (('uparm_' + side, sh, el), ('forearm_' + side, el, w)):
            d = (b - a).normalized(); y = pole - d * pole.dot(d)
            self.F[bone] = frame(a, -d, y=y if y.length > 1e-5 else None)
        fd = (w - el).normalized()
        hd = V(hand_dir).normalized() if hand_dir is not None else fd
        if side in self.grips: hd = self.grips[side]['h']
        fx = self.F['forearm_' + side].to_3x3() @ V((1, 0, 0))
        self.F['hand_' + side] = frame(w, -hd, x=fx)

    def grip(self, side, point, axis, r=.09, elbow=None, hand_dir=None, palm=None):
        """Close a hand round a weapon grip and solve the arm to reach it.
        point: WORLD centre of the gripped part of the handle; axis: WORLD direction along the handle, pointing
        the way the thumb side of the fist faces (toward the blade for a sword held point-up);
        r: handle radius in head units; elbow: world direction hint for the elbow;
        hand_dir: world direction the back of the hand runs along (wrist -> knuckles), default: from the shoulder;
        palm: optional world direction the palm faces (default follows from the side and the two directions)."""
        self.S[side] = dict(grip=dict(point=V(point), axis=V(axis).normalized(), r=r, hand_dir=hand_dir, palm=palm), elbow=elbow)
        self._arm(side, **self.S[side])
        return self

    def _grip_wrist(self, side, g):
        a = g['axis']; G = g['point']; sg = 1 if side == 'L' else -1
        v = V(g['hand_dir']) if g['hand_dir'] is not None else (G - self.J['shoulder_' + side])
        h = v - a * v.dot(a)
        h = h.normalized() if h.length > 1e-5 else a.orthogonal().normalized()
        n = a.cross(h) if side == 'R' else h.cross(a)          # palm normal: from the palm toward the handle
        if g['palm'] is not None and n.dot(V(g['palm'])) < 0: n = -n
        hs = self.hu * self.hands; Tk = .15 * hs; rg = g['r'] * self.hu
        ug = .30 * hs                                             # distance wrist -> handle along the hand
        W = G - h * ug - n * (Tk / 2 + rg)
        self.grips[side] = dict(G=G, a=a, h=h, n=n, r=rg, W=W)
        return W

    _LIMB = {'uparm': [('shoulder', 0), ('ua1', .30), ('ua2', .76), ('elbow', 1)], 'forearm': [('elbow', 0), ('fa1', .25), ('fa2', .68), ('wrist', .95)],
             'thigh': [('hip', 0), ('th1', .30), ('th2', .74), ('knee', 1)], 'shin': [('knee', 0), ('sh1', .26), ('sh2', .67), ('ankle', .965)]}
    def bone_len(self, bone):
        b = bone.split('_')[0]
        return {'uparm': self.L('uparm'), 'forearm': self.L('forearm'), 'thigh': self.thigh, 'shin': self.shin}[b]
    def limb_r(self, bone, t):
        """Radius of the body's own surface at fraction t (0 = upper joint, 1 = lower joint) along a limb bone."""
        b, sd = bone.split('_'); pts = self._LIMB[b]
        t = min(max(t, pts[0][1]), pts[-1][1])
        for (n0, t0), (n1, t1) in zip(pts, pts[1:]):
            if t <= t1:
                f = (t - t0) / (t1 - t0); f = f * f * (3 - 2 * f)
                r0 = sum(self.radii[n0 + '_' + sd]) / 2; r1 = sum(self.radii[n1 + '_' + sd]) / 2
                return r0 + (r1 - r0) * f
        return sum(self.radii[pts[-1][0] + '_' + sd]) / 2
    def limb_pt(self, bone, t, ang=None, r=0.0):
        """World point at fraction t along a limb bone; with ang (degrees: 0 front, 90 outer side, 180 back) and r,
        a point that far out from the bone's axis."""
        F = self.F[bone]; sg = 1 if bone.endswith('L') else -1; p = V((0, 0, -t * self.bone_len(bone)))
        if ang is not None:
            a = math.radians(ang); p += V((sg * math.sin(a), -math.cos(a), 0)) * r
        return F @ p

    def rest(self):
        """The same skeleton in its rest pose (legs straight, arms held a little away from the body)."""
        r = Rig(self.kind, height=self.H, hands=self.hands, feet=self.feet, ground=self.ground, _rest=True,
                build=self.build[0], legs=self.build[1], arms=self.build[2])
        r.p = dict(self.p); r.hu = self.hu
        r.stance(straight=1.0); r.torso(); r.arm('L', swing=(36, 0), bend=0); r.arm('R', swing=(36, 0), bend=0)
        return r

# ------------------------------------------------------------------------------------------------ body
# Skin skeleton: (name, kind, bone data, radius (a, b) in head units, parent, region)
#   kind 'b': a point on one bone, given in that bone's local head units
#   kind 'j': a joint shared by two bones (its ring turns half way between them)
# Radii: torso nodes (lateral, depth); limb nodes (depth, lateral). The surface ends up at about 0.9 x radius.
def _nodes(build=1.0, legs=1.0, arms=1.0):
    b = build; N = [
        ('root', 'b', ('pelvis', (0, 0, -.04)), (.58 * b, .50 * b), None, 'hips'),
        ('belly', 'b', ('pelvis', (0, -.02, .34)), (.80 * b, .53 * b), 'root', 'torso'),
        ('waist', 'j', ('waist', 'pelvis', 'spine'), (.74 * b, .50 * b), 'belly', 'torso'),
        ('ribs', 'b', ('spine', (0, -.03, .38)), (.90 * b, .58 * b), 'waist', 'torso'),
        ('chestj', 'j', ('chest', 'spine', 'chest'), (1.00 * b, .63 * b), 'ribs', 'torso'),
        ('pecs', 'b', ('chest', (0, -.05, .40)), (1.06 * b, .66 * b), 'chestj', 'torso'),
        ('yoke', 'b', ('chest', (0, .03, .86)), (.52 * b, .52 * b), 'pecs', 'torso'),
        ('neck', 'j', ('neck', 'chest', 'neck'), (.35 * b, .35 * b), 'yoke', 'neck'),
        ('nape', 'j', ('head', 'neck', 'head'), (.31 * b, .32 * b), 'neck', 'neck'),
        ('skull', 'b', ('head', (0, -.03, .30)), (.29 * b, .30 * b), 'nape', 'neck')]
    a = arms * b; l = legs * b
    for s in 'LR':
        N += [
            ('shoulder_' + s, 'j', ('shoulder_' + s, 'chest', 'uparm_' + s), (.43 * a, .43 * a), 'yoke', 'uparm'),
            ('ua1_' + s, 'b', ('uparm_' + s, (0, 0, -.42)), (.38 * a, .38 * a), 'shoulder_' + s, 'uparm'),
            ('ua2_' + s, 'b', ('uparm_' + s, (0, 0, -1.08)), (.30 * a, .30 * a), 'ua1_' + s, 'uparm'),
            ('elbow_' + s, 'j', ('elbow_' + s, 'uparm_' + s, 'forearm_' + s), (.265 * a, .265 * a), 'ua2_' + s, 'forearm'),
            ('fa1_' + s, 'b', ('forearm_' + s, (0, 0, -.30)), (.30 * a, .30 * a), 'elbow_' + s, 'forearm'),
            ('fa2_' + s, 'b', ('forearm_' + s, (0, 0, -.80)), (.225 * a, .225 * a), 'fa1_' + s, 'forearm'),
            ('wrist_' + s, 'b', ('forearm_' + s, (0, 0, -1.12)), (.18 * a, .18 * a), 'fa2_' + s, 'forearm'),
            ('hip_' + s, 'j', ('hip_' + s, 'pelvis', 'thigh_' + s), (.55 * l, .54 * l), 'root', 'hips'),
            ('th1_' + s, 'b', ('thigh_' + s, (0, 0, -.55)), (.54 * l, .52 * l), 'hip_' + s, 'thigh'),
            ('th2_' + s, 'b', ('thigh_' + s, (0, 0, -1.35)), (.43 * l, .41 * l), 'th1_' + s, 'thigh'),
            ('knee_' + s, 'j', ('knee_' + s, 'thigh_' + s, 'shin_' + s), (.35 * l, .34 * l), 'th2_' + s, 'shin'),
            ('sh1_' + s, 'b', ('shin_' + s, (0, .07, -.45)), (.40 * l, .37 * l), 'knee_' + s, 'shin'),
            ('sh2_' + s, 'b', ('shin_' + s, (0, .01, -1.15)), (.27 * l, .27 * l), 'sh1_' + s, 'shin'),
            ('ankle_' + s, 'b', ('shin_' + s, (0, 0, -1.66)), (.21 * l, .21 * l), 'sh2_' + s, 'shin')]
    return N

def _node_pos(rig, nd):
    return rig.J[nd[2][0]].copy() if nd[1] == 'j' else rig.at(nd[2][0], nd[2][1])

def body(rig, mats=None, smooth=1, name='body', hands=True, hand_mat=None, headless=False, **kw):
    """The fused organic body: Skin modifier over the rig's skeleton (made in the rest pose, then carried to the
    pose ring by ring), plus subdivision. mats maps regions to material names; regions: hips torso neck uparm
    forearm thigh shin, or the groups 'arms', 'legs', 'all'. Thickness comes from Rig(build=, legs=, arms=).
    Mitten hands are added (hand_mat, default the forearm's material) unless hands=False. headless=True ends the
    body at the neck stump (for creatures whose head is something else). Returns [body, hands...]."""
    build, legs, arms = rig.build
    mats = dict(mats or {}); reg = {}
    for r in ('hips', 'torso', 'neck', 'uparm', 'forearm', 'thigh', 'shin'):
        grp = 'arms' if r in ('uparm', 'forearm') else 'legs' if r in ('hips', 'thigh', 'shin') else None
        reg[r] = mats.get(r, mats.get(grp, mats.get('all', 'dark')))
    N = _nodes(build, legs, arms)
    if headless: N = [nd for nd in N if nd[0] not in ('nape', 'skull')]
    idx = {nd[0]: i for i, nd in enumerate(N)}
    r0 = rig.rest(); hu = rig.hu
    P0 = [_node_pos(r0, nd) for nd in N]; P1 = [_node_pos(rig, nd) for nd in N]
    # exact symmetry / verticality in the rest skeleton keeps the Skin frames predictable
    me = bpy.data.meshes.new('skel')
    me.from_pydata([tuple(round(c, 5) for c in p) for p in P0], [(idx[nd[4]], i) for i, nd in enumerate(N) if nd[4]], []); me.update()
    sk = bpy.data.objects.new('skel', me); bpy.context.scene.collection.objects.link(sk)
    for i, nd in enumerate(N): sk.vertex_groups.new(name=nd[0]).add([i], 1.0, 'REPLACE')
    md = sk.modifiers.new('skin', 'SKIN'); md.use_x_symmetry = True; md.branch_smoothing = 0.0
    for i, d in enumerate(me.skin_vertices[0].data):
        d.radius = (N[i][3][0] * hu, N[i][3][1] * hu); d.use_root = (i == 0)
    dg = bpy.context.evaluated_depsgraph_get()
    cage = bpy.data.meshes.new_from_object(sk.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    bpy.data.objects.remove(sk)
    # which node made each cage vertex (hull vertices at branch nodes carry no group: take the nearest branch node)
    nchild = {}
    for nd in N:
        if nd[4]: nchild[nd[4]] = nchild.get(nd[4], 0) + 1
    branch = [i for i, nd in enumerate(N) if nchild.get(nd[0], 0) + (1 if nd[4] else 0) > 2]
    own = []; blend = {}
    segs = [(i, idx[nd[4]]) for i, nd in enumerate(N) if nd[4]]
    for vi, v in enumerate(cage.vertices):
        g = [x.group for x in v.groups if x.weight > .5]
        if g: own.append(g[0]); continue
        nb = min(branch, key=lambda i: (P0[i] - v.co).length)
        if (P0[nb] - v.co).length <= 1.8 * max(N[nb][3]) * hu: own.append(nb); continue        # hull of a branch node
        # the Skin modifier sometimes adds rings between nodes (thin limbs): carry those between the two nodes
        best = None
        for a_, b_ in segs:
            ab = P0[b_] - P0[a_]; t = max(0.0, min(1.0, (v.co - P0[a_]).dot(ab) / max(ab.length_squared, 1e-12)))
            d = (v.co - (P0[a_] + ab * t)).length
            if best is None or d < best[0]: best = (d, a_, b_, t)
        d, a_, b_, t = best
        own.append(a_ if t < .5 else b_); blend[vi] = (a_, b_, t)
    # rotation of each bone from rest to pose; arms use twist-free (swing only) rotations so tubes never wring
    def q_of(bn): return (rig.F[bn].to_3x3() @ r0.F[bn].to_3x3().transposed()).to_quaternion()
    Q = {bn: q_of(bn) for bn in ('pelvis', 'spine', 'chest', 'neck', 'head', 'thigh_L', 'thigh_R', 'shin_L', 'shin_R')}
    for s in 'LR':
        par = Q['chest']
        for bn, a, b in (('uparm_' + s, 'shoulder_' + s, 'elbow_' + s), ('forearm_' + s, 'elbow_' + s, 'wrist_' + s)):
            d0 = par @ (r0.J[b] - r0.J[a]).normalized(); d1 = (rig.J[b] - rig.J[a]).normalized()
            Q[bn] = d0.rotation_difference(d1) @ par; par = Q[bn]
    nq = []; stretch = {}
    for i, nd in enumerate(N):
        if nd[1] == 'j':
            qa, qb = Q[nd[2][1]], Q[nd[2][2]]
            nq.append(qa.slerp(qb, .5))
        else: nq.append(Q[nd[2][0]])
    def carried(i, p): return P1[i] + nq[i] @ (p - P0[i])
    co = [carried(blend[i][0], v.co).lerp(carried(blend[i][1], v.co), blend[i][2]) if i in blend else carried(own[i], v.co)
          for i, v in enumerate(cage.vertices)]
    # fatten the ring at a bent elbow or knee so the joint keeps its width
    for s in 'LR':
        for jn, a, c in (('elbow_' + s, 'shoulder_' + s, 'wrist_' + s), ('knee_' + s, 'hip_' + s, 'ankle_' + s)):
            j = rig.J[jn]; d1 = (j - rig.J[a]).normalized(); d2 = (rig.J[c] - j).normalized()
            ang = d1.angle(d2); k = min(1.0 / max(math.cos(ang / 2), .5), 1.45) - 1
            if k < .02: continue
            uax = (d2 - d1).normalized(); ni = idx[jn]
            for i, o in enumerate(own):
                if o == ni:
                    q = co[i] - j; co[i] = co[i] + uax * (q.dot(uax) * k)
    faces = [tuple(p.vertices) for p in cage.polygons]
    names = sorted(set(reg.values())); regs = [N[o][5] for o in own]
    fm = []
    for f in faces:
        rs = [regs[i] for i in f]; fm.append(names.index(reg[max(set(rs), key=rs.count)]))
    bpy.data.meshes.remove(cage)
    o = obj(name, co, faces, names, fmat=fm, angle=180, recalc=True, **kw)
    if smooth: subsurf(o, smooth)
    out = [o]
    if hands:
        for s in 'LR': out.append(hand(rig, s, hand_mat or reg['forearm']))
    return out

def hand(rig, side, mat='leather', curl=None, name='hand', fingers=True, **kw):
    """Mitten hand at the wrist. If rig.grip() was used for this side it closes round that handle; otherwise it is a
    loose fist (curl = inner radius in head units; about .5 gives a nearly open hand)."""
    hs = rig.hu * rig.hands; sg = 1 if side == 'L' else -1
    Wd, Tk = .40 * hs, .15 * hs; ug = .30 * hs
    g = rig.grips.get(side)
    if g:
        W, h, n, a, rg = rig.J['wrist_' + side], g['h'], g['n'], g['a'], g['r']
    else:
        Fh = rig.F['hand_' + side].to_3x3(); W = rig.J['wrist_' + side]
        h = -(Fh @ V((0, 0, 1))); a = -(Fh @ V((0, 1, 0))); n = a.cross(h) if side == 'R' else h.cross(a)
        rg = (curl if curl is not None else .05) * rig.hu
    Rc = rg + Tk / 2; cen = V((ug, Tk / 2 + rg))
    fl = .62 * hs; phi = min(math.radians(255), fl / Rc)
    # centre line in the hand plane (u along the hand, v toward the palm side), with outward normals
    path = [(-.10 * hs, 0, 0, -1, 0.0), (.06 * hs, 0, 0, -1, .1), (.20 * hs, 0, 0, -1, .2), (ug, 0, 0, -1, .3)]
    na = max(4, int(phi / math.radians(26)))
    for i in range(1, na + 1):
        t = phi * i / na; ang = -math.pi / 2 + t
        path.append((cen.x + Rc * math.cos(ang), cen.y + Rc * math.sin(ang), math.cos(ang), math.sin(ang), .3 + .7 * i / na))
    rings = []
    for u, v, mu, mv, s in path:
        c = W + h * u + n * v; m = h * mu + n * mv
        wx = Wd / 2 * (1.0 - .16 * max(0, s - .3) / .7) * (.74 if s == 0 else .9 if s < .15 else 1)
        ty = Tk / 2 * (1.0 - .30 * max(0, s - .35) / .65) * (.8 if s == 0 else 1.0)
        gr = (.30 if fingers else 0) * min(1, max(0, (s - .28) / .15))           # finger grooves beyond the knuckles
        kn = 1 + .16 * math.exp(-((s - .34) / .09) ** 2)                          # knuckle ridge
        pts = []
        for k in range(9):
            x = -1 + 2 * k / 8; edge = 1 - .45 * abs(x) ** 4
            y = ty * kn * edge * (1 - gr * (1 if k % 2 == 0 and 0 < k < 8 else 0))
            pts.append(c + a * (x * wx * .93) + m * y)
        pts.append(c + a * wx)
        for x in (.72, 0, -.72): pts.append(c + a * (x * wx) - m * ty)
        pts.append(c - a * wx)
        rings.append(pts)
    o = loft(rings, mat, True, True, name + '_' + side, angle=60, **kw); fix_normals(o)
    # thumb: over the handle on the thumb side, locking down on the fingers
    x0, x1 = Wd / 2 * .70, Wd / 2 + .035 * hs; top = Tk / 2 + 2 * rg
    tp = [(.00 * hs, Tk * .1, x0), (.15 * hs, Tk * .5 + rg * .7, x1), (ug + .00 * hs, top + Tk * .28, x1), (ug + Rc * .85, top - rg * .5 + Tk * .1, x1 * .9)]
    tpts = [W + h * u + n * v + a * x for u, v, x in tp]
    th = tube(tpts, [.085 * hs, .078 * hs, .066 * hs, .05 * hs], mat, 6, name='thumb_' + side, angle=180, **kw)
    return [o, th]

def boots(rig, mat='leather', sole='dark', top=.42, cuff=None, cuff_mat=None, name='boot', width=1.0, **kw):
    """Booted feet planted where rig.stance() put them. top: how far up the shin the boot leg reaches (0..1);
    cuff: thickness of a turned-down cuff at the top (world units), cuff_mat its material. Returns the objects."""
    out = []; hu = rig.hu
    S_ = [0.0, .07, .22, .40, .58, .76, .90, 1.0]
    Wp = [.50, .78, .90, .93, 1.0, .97, .80, .40]
    Hp = [.62, 1.0, 1.22, 1.02, .74, .56, .46, .26]
    for s in 'LR':
        fs = rig.footspec[s]; fl = fs['len']; ah = fs['ah']; hw = .25 * hu * rig.feet * width
        Ff = rig.F['foot_' + s]; lat = (R(fs['yaw'], 'Z') @ V((1, 0, 0)))
        sg = 1 if s == 'L' else -1
        rings = []
        for t, wf, hf in zip(S_, Wp, Hp):
            y = (-.28 + t) * fl                     # distance forward of the ankle
            w = hw * wf; hgt = ah * hf * 1.06
            skew = sg * .035 * hu * math.sin(math.pi * min(1, t / .8))    # the ball of the foot swells outward
            pts = []
            def P(x, z):
                if y <= .45 * fl: return Ff @ V((x, -y, -ah + z))
                return fs['ball'] + fs['fwd'] * (y - .45 * fl) + lat * x + V((0, 0, z))
            pts += [P(-w * .9 + skew, 0), P(skew, 0), P(w * .9 + skew, 0), P(w + skew, .035)]
            for k in range(1, 6):
                a = math.pi * k / 6
                pts.append(P(w * math.cos(a) + skew * (1 - k / 6), .035 + (hgt - .035) * math.sin(a) ** .8))
            pts.append(P(-w + skew, .035))
            rings.append(pts)
        fm = lambda v, u: 1 if u in (2, 9, 0, 1) else 0
        o = loft(rings, [mat, sole], True, True, name + '_' + s, fmat=fm, angle=50, **kw); fix_normals(o); out.append(o)
        # the leg of the boot
        kn, an = rig.J['knee_' + s], rig.J['ankle_' + s]; Fs = rig.F['shin_' + s]
        ra = getattr(rig, 'radii', {}).get('ankle_' + s, (.14 * hu, .14 * hu))[0]
        rc = getattr(rig, 'radii', {}).get('sh1_' + s, (.27 * hu, .27 * hu))[0]
        ts = [1.04, .86, .70, 1 - top - .06, 1 - top]
        rr = [ra * 1.22, ra * 1.25, ra * 1.25 + (rc - ra) * .35, ra + (rc - ra) * min(1, top / .55) * 1.02 + .02, ra + (rc - ra) * min(1, top / .55) * 1.05 + .035]
        keep = [i for i in range(5) if i in (0, 3, 4) or ts[i] > ts[3] + .05]       # a short boot: no ring above its own top
        ts = [ts[i] for i in keep]; rr = [rr[i] for i in keep]
        pts = [mix(kn, an, t) + (Fs.to_3x3() @ V((0, .03 * hu * (1 - t), 0))) for t in ts]
        sh = tube(pts, rr, mat, 10, ref=Fs.to_3x3() @ V((1, 0, 0)), name=name + '_leg_' + s, angle=60, **kw); out.append(sh)
        if cuff:
            cp = [mix(kn, an, 1 - top + .10), mix(kn, an, 1 - top - .015)]
            out.append(tube(cp, [rr[-1] + cuff * .6, rr[-1] + cuff], cuff_mat or mat, 10, ref=Fs.to_3x3() @ V((1, 0, 0)), name=name + '_cuff_' + s, angle=40, **kw))
    return out

def head(rig, mat='skin', name='head', scale=1.0, face=True, **kw):
    """A plain head on the neck: skull and jaw, and (face=True) the big planes of a face: brow, nose.
    Usually mostly hidden by a helm, hood, mask or veil."""
    hu = rig.hu * scale; F = rig.F['head']; n = 12; rows = []
    #        z     rx   front  back
    prof = [(-.26, .15, .31, -.10), (-.19, .25, .40, .02), (-.06, .32, .44, .20), (.09, .37, .46, .38), (.24, .39, .47, .46),
            (.39, .40, .47, .50), (.53, .38, .44, .48), (.65, .30, .35, .40), (.725, .16, .20, .22)]
    for z, rx, rf, rb in prof:
        row = []
        for k in range(n):
            a = TAU * k / n; yy = -math.cos(a)
            row.append(F @ (V((math.sin(a) * rx, yy * (rf if yy < 0 else rb) - .02, z)) * hu))
        rows.append(row)
    o = loft(rows, mat, True, True, name, angle=180, **kw); fix_normals(o); subsurf(o, 1)
    out = [o]
    if face:
        nose = [F @ (V(p) * hu) for p in ((0, -.44, .30), (0, -.54, .13), (0, -.46, .08))]
        out.append(tube(nose, [.03 * hu, .06 * hu, .04 * hu], mat, 5, name='nose', angle=180, **kw))
        brow = [F @ (V(p) * hu) for p in ((-.27, -.37, .33), (-.12, -.455, .34), (.12, -.455, .34), (.27, -.37, .33))]
        out.append(tube(brow, [.03 * hu, .045 * hu, .045 * hu, .03 * hu], mat, 5, name='brow', angle=180, **kw))
    return out

# ------------------------------------------------------------------------------------------------ armour
def dome(M_, radii, polar=(0, 90), az=(0, 360), nu=14, nv=5, mat='steel', name='dome', ridge=0.0, point=0.0,
         thick=0.0, rim=None, rim_rows=1, inner=None, **kw):
    """Part of an ellipsoid in the frame M_. radii = (x, y, z); polar angles (degrees) are measured from local +Z,
    azimuth from local -Y round toward +X. ridge: raised crest along the local YZ meridian; point: sharpens the pole.
    thick > 0 gives the shell thickness (inward). rim: material for the last rim_rows rows (an edging band)."""
    rx, ry, rz = radii; p0, p1 = (math.radians(a) for a in polar); a0, a1 = (math.radians(a) for a in az)
    closed = abs((az[1] - az[0]) - 360) < 1e-3; pole = polar[0] <= 1e-3
    cols = nu if closed else nu + 1; rows = []
    for i in range(1 if pole else 0, nv + 1):
        th = p0 + (p1 - p0) * i / nv; row = []
        for k in range(cols):
            a = a0 + (a1 - a0) * k / nu
            q = 1 + ridge * math.exp(-(math.sin(a) * math.sin(th) / .22) ** 2)
            zz = rz * math.cos(th) * (1 + point * math.cos(th) ** 6)
            row.append(M_ @ V((rx * q * math.sin(th) * math.sin(a), -ry * q * math.sin(th) * math.cos(a), zz * q)))
        rows.append(row)
    nr = len(rows)
    fm = (lambda v, u: 1 if v >= nr - 1 - rim_rows else 0) if rim else None
    o = grid(rows, [mat, rim] if rim else mat, closed_u=closed, cap0=False, name=name, fmat=fm, **kw)
    if pole:                                   # close the top with a fan to the pole
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        first = [bm.verts[k] for k in range(cols)]
        top = bm.verts.new(M_ @ V((0, 0, rz * (1 + point) * (1 + ridge))))
        for k in range(cols if closed else cols - 1):
            f = bm.faces.new((first[(k + 1) % cols], first[k], top)); f.material_index = 0; f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
    fix_normals(o, outward_from=M_.translation)
    if thick: solid(o, thick, -1, inner=inner)
    _shade(o)
    return o

def limb_plate(rig, bone, t0=.1, t1=.9, pad=.035, mat='steel', seg=12, rows=5, cover=360, face=0, bulge=0.0,
               flare0=0.0, flare1=0.0, ridge=0.0, rim=None, rim_w=.10, thick=.022, name=None, squash=1.0, **kw):
    """Armour or clothing shell round a limb bone ('uparm_L', 'forearm_R', 'thigh_L', 'shin_R' ...) between the
    fractions t0..t1 of its length. Radius = the limb's own radius + pad (world units; a number or (pad0, pad1)),
    + bulge (barrel shape) and flare0 / flare1 at the two ends. cover < 360 makes an open plate centred on `face`
    (degrees round the limb: 0 front, 90 outer side, 180 back). ridge: raised crease down the centre of the face.
    rim: material of an edging band at both ends (rim_w = its width as a fraction of the length)."""
    sg = 1 if bone.endswith('L') else -1; F = rig.F[bone]; Lb = rig.bone_len(bone)
    closed = cover >= 359.9; nu = seg if closed else seg + 1
    p0, p1 = (pad if hasattr(pad, '__len__') else (pad, pad))
    ts = list(np.linspace(t0, t1, rows))
    if rim: ts = [t0, t0 + (t1 - t0) * rim_w] + [t for t in ts[1:-1] if t0 + (t1 - t0) * rim_w * 1.5 < t < t1 - (t1 - t0) * rim_w * 1.5] + [t1 - (t1 - t0) * rim_w, t1]
    P = []
    def row(t, extra=0.0, inner=False):
        s = (t - t0) / max(1e-6, t1 - t0)
        r = rig.limb_r(bone, t)
        if not inner: r += p0 + (p1 - p0) * s + bulge * math.sin(math.pi * s) + flare0 * (1 - s) ** 3 + flare1 * s ** 3 + extra
        out = []
        for k in range(nu):
            a = face + (360.0 * k / seg if closed else -cover / 2 + cover * k / seg)
            da = ((a - face + 180) % 360) - 180
            rr = r * (1 + (0 if inner else ridge) * math.exp(-(da / 16.0) ** 2))
            ar = math.radians(a)
            out.append(F @ V((sg * math.sin(ar) * rr, -math.cos(ar) * rr * squash, -t * Lb)))
        return out
    lift = .010 if rim else 0
    if closed: P.append(row(ts[0], inner=True))
    for i, t in enumerate(ts):
        edge = rim and (i in (0, 1, len(ts) - 2, len(ts) - 1))
        P.append(row(t, lift if edge else 0))
    if closed: P.append(row(ts[-1], inner=True))
    nrow = len(P); off = 1 if closed else 0
    def fm(v, u):
        if not rim: return 0
        return 1 if (v - off == 0 or v - off == len(ts) - 2) else 0
    o = grid(P, [mat, rim] if rim else mat, closed_u=closed, name=name or ('plate_' + bone), fmat=fm if rim else None, **kw)
    fix_normals(o, outward_from=F @ V((0, 0, -(t0 + t1) / 2 * Lb)))
    if not closed and thick: solid(o, thick, -1)
    _shade(o)
    return o

def vambrace(rig, side, mat='steel', rim='trim', pad=.05, flare=.045, guard=False, **kw):
    """Forearm armour: a full sleeve from below the elbow to the wrist, flared at the cuff. guard=True adds a second
    plate along the outer side. Returns a list."""
    out = [limb_plate(rig, 'forearm_' + side, .12, 1.0, pad=(pad, pad), bulge=.01, flare1=flare, mat=mat, rim=rim, **kw)]
    if guard: out.append(limb_plate(rig, 'forearm_' + side, .30, .96, pad=(pad + .07, pad + .09), cover=190, face=100, ridge=.05, rim_w=.16, mat=mat, rim=rim,
                                    name='guard_' + side, **kw))
    return out

def greave(rig, side, mat='steel', rim='trim', pad=.05, front=False, **kw):
    """Shin armour: a full sleeve from below the knee to the ankle with a crease down the front. front=True adds a
    second plate over the front of the shin. Returns a list."""
    out = [limb_plate(rig, 'shin_' + side, .10, .93, pad=(pad, pad * .8), ridge=.05, mat=mat, rim=rim, **kw)]
    if front: out.append(limb_plate(rig, 'shin_' + side, .16, .66, pad=(pad + .08, pad + .06), cover=200, face=0, ridge=.08, rim_w=.14, mat=mat, rim=rim,
                                    name='greave_' + side, **kw))
    return out

def cuisse(rig, side, mat='steel', rim='trim', pad=.045, **kw):
    """Thigh armour: a plate round the front and outside of the thigh (open at the back)."""
    return limb_plate(rig, 'thigh_' + side, .30, .90, pad=pad, cover=250, face=10, ridge=.04, mat=mat, rim=rim, **kw)

def tasset(rig, side, mat='steel', rim='trim', pad=.11, length=.50, cover=170, **kw):
    """Tasset: the plate that hangs from the fauld over the top of the thigh (front and outer side)."""
    return limb_plate(rig, 'thigh_' + side, .04, length, pad=(pad, pad + .05), cover=cover, face=38, ridge=.05, rim_w=.16, mat=mat, rim=rim,
                      name='tasset_' + side, **kw)

def joint_cop(rig, joint, mat='steel', pad=.045, size=1.0, fan=True, rim='trim', name=None, lames=True, **kw):
    """Knee cop (joint='knee_L' / 'knee_R') or elbow cop ('elbow_L' / 'elbow_R'): a pointed dome over the joint,
    a side wing (fan) on the outer side, and narrow lames above and below."""
    kind, side = joint.split('_'); sg = 1 if side == 'L' else -1
    ba, bb = (('thigh_', 'shin_') if kind == 'knee' else ('uparm_', 'forearm_'))
    Fa, Fb = rig.F[ba + side].to_3x3(), rig.F[bb + side].to_3x3(); J = rig.J[joint]
    z = (Fa @ V((0, 0, 1)) + Fb @ V((0, 0, 1))).normalized()
    fr = (Fa @ V((0, -1, 0)) + Fb @ V((0, -1, 0)))
    fr = (fr - z * fr.dot(z)).normalized()
    if kind == 'elbow': fr = -fr                       # the elbow's point is at the back
    lat = (Fa @ V((sg, 0, 0)));  lat = (lat - z * lat.dot(z) - fr * lat.dot(fr)).normalized()
    r = sum(rig.radii[joint]) / 2 + pad
    Md = Matrix((lat, z, fr)).transposed().to_4x4(); Md.translation = J      # dome frame: local Z = the joint's point
    out = [dome(Md, (r * 1.10 * size, r * 1.42 * size, r * 1.22 * size), (0, 96), nu=12, nv=5, mat=mat, name=name or ('cop_' + joint),
                ridge=.07, point=.10, rim=rim, **kw)]
    if lames:
        for k, (bone, t) in enumerate(((ba + side, .93), (bb + side, .07))):
            F = rig.F[bone]; Lb = rig.bone_len(bone)
            c = F @ V((0, 0, -t * Lb)); zz = F.to_3x3() @ V((0, 0, 1))
            Ml = Matrix((lat, zz.cross(lat), zz)).transposed().to_4x4(); Ml.translation = c + fr * (.01)
            rr = r * 1.02
            pts = []
            for kk in range(9):
                a = math.radians(-115 + 230 * kk / 8)
                d = fr * math.cos(a) + lat * math.sin(a)
                pts.append([c + d * rr * 1.0 + zz * (.11 * rig.hu), c + d * rr * 1.06 - zz * (.11 * rig.hu)])
            P = [[p[0] for p in pts], [p[1] for p in pts]] if k == 0 else [[p[1] for p in pts], [p[0] for p in pts]]
            o = grid(P, mat, name='lame_' + joint, **kw); fix_normals(o, outward_from=c); solid(o, .018, -1); out.append(o)
    if fan:
        c = J + lat * (r * .98 * size) + fr * (r * .10)
        Mf = frame(c, lat, x=z)
        out.append(lathe([(0, .035), (r * .34 * size, .03), (r * .62 * size, .008), (r * .66 * size, -.012)], mat, 10, 'fan_' + joint, Mf, cap0=False, sy=1.25, **kw))
        if rim: out.append(lathe([(r * .05, .04), (r * .12, .055), (r * .0, .075)], rim, 6, 'fanboss_' + joint, Mf, cap0=False, **kw))
    return out

def pauldron(rig, side, mat='steel', rim='trim', size=1.0, lames=3, pad=.05, name=None, spike=None, cap=None, **kw):
    """Layered shoulder armour: a big cap over the shoulder and `lames` overlapping plates down the upper arm.
    size scales the whole piece; rim is the edging material (None for plain). cap=0.3..0.8 adds a second, raised
    plate over that much of the top of the cap, with its own rim."""
    sg = 1 if side == 'L' else -1; hu = rig.hu; J = rig.J['shoulder_' + side]; Fc = rig.F['chest'].to_3x3(); Fa = rig.F['uparm_' + side]
    arm = -(Fa.to_3x3() @ V((0, 0, 1)))                        # along the upper arm
    up = Fc @ V((0, 0, 1)); out_ = Fc @ V((sg, 0, 0)); fwd = Fc @ V((0, -1, 0))
    pole = (up * .80 + out_ * .62 - arm * .30).normalized()
    x = fwd - pole * fwd.dot(pole); x.normalize()
    Mc = Matrix((pole.cross(x) * 1.0, -x, pole)).transposed().to_4x4()
    # local axes: X = across, -Y = front, Z = pole
    r = sum(rig.radii['shoulder_' + side]) / 2 + pad
    c = J + up * (.02 * hu) - out_ * (.06 * hu)
    Mc.translation = c
    parts = [dome(Mc, (r * 1.22 * size, r * 1.42 * size, r * 1.16 * size), (0, 84), nu=16, nv=6, mat=mat, name=name or ('pauldron_' + side),
                  ridge=.05, rim=rim, thick=.02, **kw)]
    if cap:
        parts.append(dome(Mc, (r * 1.26 * size, r * 1.46 * size, r * 1.21 * size), (0, 84 * cap), nu=16, nv=4, mat=mat, name=(name or ('pauldron_' + side)) + '_cap',
                          ridge=.05, rim=rim, thick=.02, **kw))
    # lames down the arm
    for k in range(lames):
        t0 = .10 + .17 * k; t1 = t0 + .25
        parts.append(limb_plate(rig, 'uparm_' + side, t0, t1, pad=(pad + .075 * size - .012 * k, pad + .115 * size - .012 * k), mat=mat, seg=10, rows=2,
                                cover=215, face=95, rim=rim, rim_w=.28, thick=.02, name='pauldron_lame_%s%d' % (side, k), **kw))
    if spike:
        parts.append(tube([c + pole * (r * 1.05 * size), c + pole * (r * 1.05 * size + spike)], [.05 * hu, .004], rim or mat, 6, name='pauldron_spike_' + side))
    return parts

def _torso_ring(rig, bone, z, a, df, db, n=20, power=2.3, keel=0.0, y0=0.0, az=None):
    """Ring of n points round the torso in a spine bone's frame at local height z (head units): half-width a,
    front depth df, back depth db; keel pushes the centre of the front out to a crease. az=(a0, a1) in degrees
    (0 = front, 90 = the figure's left, 180 = back) gives an open arc of n + 1 points instead of a ring."""
    F = rig.F[bone]; hu = rig.hu; out = []
    g = getattr(rig, 'girth', 1.0); a, df, db = a * g, df * g, db * g      # rig.girth: see Rig
    ths = [TAU * k / n for k in range(n)] if az is None else [math.radians(az[0] + (az[1] - az[0]) * k / n) for k in range(n + 1)]
    for th in ths:
        s, c = math.sin(th), math.cos(th); e = 2 / power
        x = a * math.copysign(abs(s) ** e, s); d = df if c > 0 else db
        y = -d * math.copysign(abs(c) ** e, c)
        if keel and c > 0:
            t = (th + math.pi) % TAU - math.pi; y -= keel * math.exp(-t * t / (2 * .30 ** 2))
        out.append(F @ (V((x, y + y0, z)) * hu))
    return out

# torso sections used by cuirass / tabard / robes: (bone, z, half-width, front depth, back depth, keel weight), head units
TORSO = [('pelvis', .30, .88, .60, .58, 0), ('spine', -.17, .86, .60, .56, 0), ('spine', -.10, .80, .56, .53, 0), ('spine', .02, .74, .53, .50, .2),
         ('spine', .36, .90, .62, .57, .7), ('chest', .06, 1.01, .70, .62, 1), ('chest', .40, 1.07, .72, .66, .9),
         ('chest', .72, 1.00, .62, .62, .5), ('chest', .96, .72, .46, .50, .15)]

def cuirass(rig, mat='steel', rim='trim', pad=.06, seg=24, keel=.10, name='cuirass', waist_rim=True, **kw):
    """Breastplate and backplate as one shell round the torso, from the waist to the collar, with a keeled front.
    pad: clearance over the body in head units."""
    p = pad
    rows = [(b, z, a + p, df + p, db + p, k) for b, z, a, df, db, k in TORSO[1:]] + [('chest', 1.08, .50, .40, .42, 0)]
    R_ = [_torso_ring(rig, b, z, a, df, db, seg, keel=keel * k) for b, z, a, df, db, k in rows]
    fm = (lambda v, u: 1 if v == 0 else 0) if (rim and waist_rim) else None
    o = loft(R_, [mat, rim] if fm else mat, cap0=False, cap1=True, name=name, fmat=fm, **kw)
    fix_normals(o, outward_from=rig.at('chest', (0, 0, .3)))
    return o

def plackart(rig, mat='steel', rim='trim', lo=1, hi=4, pad=.11, half=78, point=.55, name='plackart', seg=14, back=False, thick=.02, **kw):
    """A second plate laid over the lower cuirass (belly plate), rising to a point in the middle, edged along its top.
    lo / hi: the TORSO rows it spans (1 = waist ... 8 = collar); half: half-width in degrees round the body;
    point: how far the centre of the top edge rises toward the next row (0..1); back=True puts it on the back."""
    cen = 180 if back else 0; rows = []
    for b, z, a, df, db, k in TORSO[lo:hi + 1]:
        rows.append(_torso_ring(rig, b, z, a + pad, df + pad, db + pad, seg, keel=.10 * k, az=(cen - half, cen + half)))
    b, z, a, df, db, k = TORSO[min(hi + 1, len(TORSO) - 1)]
    nxt = _torso_ring(rig, b, z, a + pad, df + pad, db + pad, seg, keel=.10 * k, az=(cen - half, cen + half))
    n = len(rows[-1]); top = []
    for i in range(n):
        u = abs(2 * i / (n - 1) - 1); top.append(rows[-1][i].lerp(nxt[i], point * (1 - u) ** 1.3))
    edge = [p.copy() for p in rows[-1]]; rows[-1] = [p.lerp(q, .55) for p, q in zip(rows[-2], top)]
    rows += [top]
    nr = len(rows); fm = (lambda v, u: 1 if v >= nr - 2 else 0) if rim else None
    o = grid(rows, [mat, rim] if rim else mat, name=name, fmat=fm, **kw)
    fix_normals(o, outward_from=rig.at('spine', (0, 0, .2))); solid(o, thick * rig.hu / .5, -1)
    return o

def gorget(rig, mat='steel', rim='trim', height=.34, name='gorget', **kw):
    """Standing collar plate round the neck."""
    rows = [('chest', .92, .74, .52, .56), ('chest', 1.06, .56, .46, .48), ('chest', 1.06 + height * .55, .47, .44, .45), ('chest', 1.06 + height, .50, .47, .48),
            ('chest', 1.06 + height, .40, .37, .38)]
    R_ = [_torso_ring(rig, b, z, a, df, db, 18, power=2.0, y0=.05) for b, z, a, df, db in rows]
    fm = (lambda v, u: 1 if v >= 2 else 0) if rim else None
    o = loft(R_, [mat, rim] if rim else mat, cap0=False, cap1=False, name=name, fmat=fm, **kw)
    fix_normals(o, outward_from=rig.at('chest', (0, 0, 1.2)))
    return o

def fauld(rig, lames=3, mat='steel', rim='trim', pad=.06, drop=.26, flare=.085, top=.60, name='fauld', seg=24, gap=0.0, **kw):
    """Hoops of plate below the waist (a skirt of lames) in the pelvis frame. drop: height of each lame in head
    units; flare: how much each widens downward. top: where the first starts (head units above the pelvis joint)."""
    out = []
    for k in range(lames):
        z0 = top - k * drop * .78; z1 = z0 - drop
        a0 = .80 + pad + k * flare * .8; a1 = a0 + flare
        r0 = _torso_ring(rig, 'pelvis', z0, a0, a0 * .70, a0 * .66, seg, 2.2)
        r1 = _torso_ring(rig, 'pelvis', z1 + .05, a1 * .985, a1 * .70, a1 * .66, seg, 2.2)
        r2 = _torso_ring(rig, 'pelvis', z1, a1 + .012, a1 * .705 + .012, a1 * .665 + .012, seg, 2.2)
        r3 = _torso_ring(rig, 'pelvis', z1, a1 - .05, a1 * .70 - .05, a1 * .66 - .05, seg, 2.2)
        fm = (lambda v, u: 1 if v == 1 else 0) if rim else None
        o = loft([r0, r1, r2, r3], [mat, rim] if rim else mat, cap0=False, cap1=False, name='%s%d' % (name, k), fmat=fm, **kw)
        fix_normals(o, outward_from=rig.at('pelvis', (0, 0, (z0 + z1) / 2))); out.append(o)
    return out

def helm(rig, mat='steel', rim='trim', slit='dark', scale=1.0, snout=1.0, comb=.10, name='helm', seg=20, breaths=0, **kw):
    """Closed great helm on the head: domed skull, keeled visor with a dark eye slit, flared neck rim, and a comb
    (fin) over the top. snout: how far the visor's keel juts out; comb: height of the fin in head units (0 = none);
    breaths: number of upright breathing slits on each side of the visor's keel (0 = none)."""
    hu = rig.hu * scale; F = rig.F['head']; out = []
    #        z     rx    front  back  snout
    prof = [(-.47, .52, .52, .54, 0), (-.42, .47, .48, .50, .1), (-.26, .45, .50, .47, .55), (-.08, .47, .54, .50, 1.0), (.09, .50, .565, .54, .9),
            (.205, .51, .57, .56, .55), (.25, .51, .57, .565, .45), (.295, .51, .60, .57, .30), (.37, .51, .605, .57, .2),
            (.50, .49, .555, .56, 0), (.64, .43, .48, .49, 0), (.76, .32, .36, .37, 0), (.845, .17, .19, .20, 0)]
    rows = []
    for i, (z, rx, rf, rb, sn) in enumerate(prof):
        row = []
        for k in range(seg):
            th = TAU * k / seg; s_, c_ = math.sin(th), math.cos(th); t = (th + math.pi) % TAU - math.pi
            x = rx * s_; y = -(rf if c_ > 0 else rb) * c_
            if c_ > 0: y -= snout * sn * .11 * math.exp(-t * t / (2 * .42 ** 2))
            if i == 6 and abs(t) < math.radians(64): x *= .93; y += .055        # the eye slit is cut in
            row.append(F @ (V((x, y - .02, z)) * hu))
        rows.append(row)
    def fm(v, u):
        t = ((TAU * (u + .5) / seg) + math.pi) % TAU - math.pi
        if v in (5, 6) and abs(t) < math.radians(60): return 2
        if v == 0 or (v == 7 and abs(t) < math.radians(105)): return 1
        return 0
    o = grid(rows, [mat, rim or mat, slit], closed_u=True, cap1=True, name=name, fmat=fm, **kw)
    fix_normals(o, outward_from=F @ (V((0, 0, .2)) * hu)); out.append(o)
    if breaths:
        def surf(th, z):                                    # point on the helm's surface (head units) at azimuth th, height z
            for (z0, rx0, rf0, rb0, sn0), (z1, rx1, rf1, rb1, sn1) in zip(prof, prof[1:]):
                if z <= z1 or z1 == prof[-1][0]:
                    f = max(0.0, min(1.0, (z - z0) / (z1 - z0))); rx, rf, sn = rx0 + (rx1 - rx0) * f, rf0 + (rf1 - rf0) * f, sn0 + (sn1 - sn0) * f
                    return V((rx * math.sin(th), -rf * math.cos(th) - snout * sn * .11 * math.exp(-th * th / (2 * .42 ** 2)) - .02, z))
        for sg in (1, -1):
            for k in range(breaths):
                th = sg * math.radians(17 + 11.5 * k); zc = -.065 - .012 * k
                p0, p1 = surf(th, zc - .085), surf(th, zc + .085); pm = surf(th, zc); pe = surf(th + .05, zc)
                nrm = (p1 - p0).cross(pe - pm); nrm = nrm.normalized() if nrm.dot(V((pm.x, pm.y, 0))) > 0 else -nrm.normalized()
                Mb = F @ frame(pm * hu, (p1 - p0).normalized(), y=nrm)
                out.append(box((.034 * hu, .03 * hu, .17 * hu), slit, Mb, name + '_breath', wear=0))
    if comb:
        pts = []
        for i in range(12):                                 # along the top meridian, brow to nape
            a = math.radians(-58 + 190 * i / 11); hgt = comb * (math.sin(math.pi * i / 11) ** .6) * (1.0 + .5 * i / 11)
            ry = .545 if a < 0 else .55; rz = .875
            y, z = ry * math.sin(a), .0 + rz * math.cos(a) * (1 if math.cos(a) > 0 else .9)
            n_ = V((0, math.sin(a) / ry, math.cos(a) / rz)).normalized()
            base_ = V((0, y - .02, max(z, -.3))); pts.append((base_ - n_ * .03, base_ + n_ * hgt))
        P = [[F @ (p[0] * hu) for p in pts], [F @ (p[1] * hu) for p in pts]]
        c = grid(P, rim or mat, name=name + '_comb', **kw); solid(c, .05 * hu, 0); out.append(c)
    return out

def sunburst(M_, r=.3, rays=12, long=1.9, short=1.45, mat='trim', thick=.03, name='sun', boss=True, ring=None, surf=None, hole=0.0,
             ray_w=.92, **kw):
    """A sun: disc of radius r with pointed rays (alternately long and short, as multiples of r), in the local XZ
    plane of M_, facing local -Y. hole: inner radius as a fraction of r (a ring instead of a disc, for a halo).
    surf: optional function (x, z) -> y to wrap it on a curved surface."""
    out = []; f = surf or (lambda x, z: 0.0); n = rays * 2
    verts = []; faces = []
    if hole:
        for q in (hole, 1.0):
            for k in range(n):
                a = TAU * k / n; x, z = r * q * math.sin(a), r * q * math.cos(a); verts.append((x, f(x, z) - thick, z))
        for k in range(n): faces.append((k, n + k, n + (k + 1) % n, (k + 1) % n))
    else:
        verts.append((0, f(0, 0) - thick, 0))
        for k in range(n):
            a = TAU * k / n; x, z = r * math.sin(a), r * math.cos(a); verts.append((x, f(x, z) - thick, z))
        for k in range(n): faces.append((0, 1 + k, 1 + (k + 1) % n))
    for k in range(rays):
        a = TAU * (2 * k) / n; L = r * (long if k % 2 == 0 else short); hw = TAU / n * ray_w
        tip = (L * math.sin(a), L * math.cos(a)); b0 = (r * .98 * math.sin(a - hw), r * .98 * math.cos(a - hw)); b1 = (r * .98 * math.sin(a + hw), r * .98 * math.cos(a + hw))
        i = len(verts)
        verts += [(b0[0], f(*b0) - thick * .8, b0[1]), (b1[0], f(*b1) - thick * .8, b1[1]), (tip[0], f(*tip) - thick * .35, tip[1])]
        faces.append((i, i + 2, i + 1))
    back = len(verts)
    verts += [(x, f(x, z) + .004, z) for x, y, z in verts]
    o = obj(name, verts, faces, mat, M_=M_, **kw)
    # close the sides down to the surface
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    edges = [e for e in bm.edges if len(e.link_faces) == 1]
    for e in edges:
        a, b = e.verts[0].index, e.verts[1].index
        if a < back and b < back: bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[b + back], bm.verts[a + back]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); _shade(o); out.append(o)
    if boss and not hole:
        out.append(lathe([(r * .62, 0), (r * .50, thick * 1.2), (r * .2, thick * 2.0), (0, thick * 2.2)], mat, 12, name + '_boss',
                         M_ @ T(0, f(0, 0) - thick, 0) @ R(90, 'X'), cap0=False, cap1=False, **kw))
    if ring:
        pts = [M_ @ V((r * ring * math.sin(TAU * k / 24), f(0, 0) - thick * .5, r * ring * math.cos(TAU * k / 24))) for k in range(24)]
        out.append(tube(pts + [pts[0]], thick * .7, mat, 5, cap=False, name=name + '_ring', **kw))
    return out

def _emblem_pieces(shape, r, rays, long, short, hole):
    """The emblem's outline as a list of CONVEX polygons [(x, z), ...] that fit together without gaps."""
    def circ(n, rad, ph=0.0): return [(math.sin(TAU * (k + ph) / n) * rad, math.cos(TAU * (k + ph) / n) * rad) for k in range(n)]
    pieces = []
    if shape == 'sun':
        n = 2 * rays; D = circ(n, r, .5)
        if hole: I = circ(n, r * hole, .5); pieces += [[I[k], D[k], D[(k + 1) % n], I[(k + 1) % n]] for k in range(n)]
        else: pieces.append(D)
        for k in range(rays):
            L = r * (long if k % 2 == 0 else short); a_ = TAU * 2 * k / n
            pieces.append([D[(2 * k - 1) % n], D[(2 * k) % n], (math.sin(a_) * L, math.cos(a_) * L)])
    elif shape == 'disc': pieces.append(circ(28, r))
    elif shape == 'ring':
        D = circ(28, r); I = circ(28, r * (hole or .7)); pieces += [[I[k], D[k], D[(k + 1) % 28], I[(k + 1) % 28]] for k in range(28)]
    elif shape == 'diamond': pieces.append([(0, r * 1.35), (r * .8, 0), (0, -r * 1.35), (-r * .8, 0)])
    elif shape == 'crescent':
        q, d = r * .80, r * .38; z0 = (r * r - q * q + d * d) / (2 * d); x0 = math.sqrt(max(0.0, r * r - z0 * z0))
        a0 = math.atan2(x0, z0); b0 = math.atan2(x0, z0 - d); m = 18
        O = [(math.sin(a0 + (TAU - 2 * a0) * k / m) * r, math.cos(a0 + (TAU - 2 * a0) * k / m) * r) for k in range(m + 1)]
        I = [(math.sin(b0 + (TAU - 2 * b0) * k / m) * q, d + math.cos(b0 + (TAU - 2 * b0) * k / m) * q) for k in range(m + 1)]
        for k in range(m):
            quad = [O[k], O[k + 1], I[k + 1], I[k]]
            pieces.append([pt for i, pt in enumerate(quad) if all(math.hypot(pt[0] - o[0], pt[1] - o[1]) > 1e-6 for o in quad[:i])])
    else:
        B = [tuple(q) for q in shape]; nb = len(B)
        cr = [(B[(i + 1) % nb][0] - B[i][0]) * (B[(i + 2) % nb][1] - B[(i + 1) % nb][1]) - (B[(i + 1) % nb][1] - B[i][1]) * (B[(i + 2) % nb][0] - B[(i + 1) % nb][0]) for i in range(nb)]
        if all(c >= -1e-9 for c in cr) or all(c <= 1e-9 for c in cr): pieces.append(B)
        else: pieces += [[(0.0, 0.0), B[i], B[(i + 1) % nb]] for i in range(nb)]
    return [pc for pc in pieces if len(pc) >= 3]

def _cut_pieces(pieces, FV):
    """Cut the flat-ish faces FV (lists of points; the outline lives in their XZ plane) to the convex pieces.
    Returns a bmesh of what is inside (y kept as it was)."""
    lo = np.array([[min(v.x for v in f), min(v.z for v in f)] for f in FV]); hi = np.array([[max(v.x for v in f), max(v.z for v in f)] for f in FV])
    out = bmesh.new()
    for pc in pieces:
        px = [q[0] for q in pc]; pz = [q[1] for q in pc]
        sel = np.nonzero((hi[:, 0] >= min(px)) & (lo[:, 0] <= max(px)) & (hi[:, 1] >= min(pz)) & (lo[:, 1] <= max(pz)))[0]
        if not len(sel): continue
        bm = bmesh.new()
        for i in sel:
            try: bm.faces.new([bm.verts.new(v) for v in FV[i]])
            except ValueError: pass
        cx, cz = sum(px) / len(pc), sum(pz) / len(pc)
        for i in range(len(pc)):
            (ax_, az_), (bx_, bz_) = pc[i], pc[(i + 1) % len(pc)]
            nx, nz = bz_ - az_, -(bx_ - ax_)
            if nx * (cx - ax_) + nz * (cz - az_) > 0: nx, nz = -nx, -nz
            ln = math.hypot(nx, nz)
            if ln < 1e-9 or not bm.faces: continue
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=(ax_, 0, az_), plane_no=(nx / ln, 0, nz / ln),
                                   clear_outer=True, clear_inner=False)
        for f in bm.faces:
            try: out.faces.new([out.verts.new(v.co) for v in f.verts])
            except ValueError: pass
        bm.free()
    bmesh.ops.remove_doubles(out, verts=out.verts, dist=1e-5)
    return out

def emblem(M_, shape='sun', r=.3, mat='trim', onto=None, offset=.016, rays=12, long=1.9, short=1.45, hole=0.0,
           name='emblem', far=1.0, wrap=None, at=None, stretch=None, **kw):
    """A flat device laid ON a surface like freehand paint or applique: a sun on the back of a cape, a sigil on a
    robe, a roundel on a curved shield. It is cut out of the surface itself and lifted `offset` off it, so it
    follows every fold and curve exactly.
    shape: 'sun' (disc of radius r with `rays` pointed rays, alternately long / short as multiples of r; hole > 0
    leaves the middle open), 'disc', 'ring' (hole = inner radius as a fraction of r), 'diamond', 'crescent' (horns
    up), or your own outline [(x, z), ...] (convex, or any outline the origin can see all of).
    Two ways of laying it on, chosen by what `onto` is:
      * onto = ONE piece of cloth or sheet made by this kit (cloak, tabard, robe, drape, hood, veil, the plate of
        a kite_shield ...): the emblem is drawn in the cloth's own flat pattern, as if painted before it was hung,
        so it runs down into the folds. Its centre is the point of the cloth nearest to M_'s origin, or
        at=(across, down) as fractions of the sheet (M_ may then be None); its top is toward the cloth's top edge.
        stretch: widening that makes up for the gathering of the folds (default: measured, so the device looks
        round from outside; 1 = none). (wrap=False forces the other way.)
      * anything else (armour, several objects): the shape is drawn in the local XZ plane of M_ (facing local -Y;
        put M_ in front of the surface, within `far` of it) and dropped straight onto the faces that face it.
    Emblems can be stacked: give the upper one a larger offset. Returns the object (None if nothing was under it)."""
    pieces = _emblem_pieces(shape, r, rays, long, short, hole)
    targets = flat_list(onto)
    use_wrap = (wrap is not False) and len(targets) == 1 and 'grid_nv' in targets[0]
    if (wrap or at is not None) and not use_wrap: raise ValueError('emblem(wrap=True / at=...) needs onto = one grid-made object')
    if use_wrap:
        t = targets[0]; me = t.data; nv, nu, closed = int(t['grid_nv']), int(t['grid_nu']), bool(t['grid_closed'])
        W = t.matrix_world; W3 = W.to_3x3(); sgn = -1.0 if W.determinant() < 0 else 1.0
        co = [W @ me.vertices[i].co for i in range(nv * nu)]
        nr = [(W3 @ V(me.vertex_normals[i].vector)).normalized() * sgn for i in range(nv * nu)]
        cu = (lambda u: u % nu) if closed else (lambda u: max(0, min(nu - 1, u)))
        P = lambda v, u: co[v * nu + cu(u)]
        ncol = nu if closed else nu - 1
        Wd = [sum((P(v, u + 1) - P(v, u)).length for u in range(ncol)) / ncol for v in range(nv)]            # column spacing per row
        Z = [0.0]
        for v in range(1, nv): Z.append(Z[-1] - sum((P(v, u) - P(v - 1, u)).length for u in range(nu)) / nu)
        if at is not None:
            uf = at[0] * (ncol if closed else nu - 1); vf = max(0.0, min(nv - 1.0, at[1] * (nv - 1)))
            u0 = int(math.floor(uf)); v0 = int(round(vf)); vi = min(nv - 2, int(math.floor(vf)))
            dx = (uf - u0) * Wd[v0]; cz = Z[vi] + (Z[vi + 1] - Z[vi]) * (vf - vi)
        else:
            c = M_.translation; i0 = min(range(nv * nu), key=lambda i: (co[i] - c).length_squared); v0, u0 = divmod(i0, nu)
            ex = P(v0, u0 + 1) - P(v0, u0 - 1); ez = P(max(0, v0 - 1), u0) - P(min(nv - 1, v0 + 1), u0)
            dx = (c - co[i0]).dot(ex.normalized()) if ex.length > 1e-9 else 0.0; dz = (c - co[i0]).dot(ez.normalized()) if ez.length > 1e-9 else 0.0
            dx = max(-Wd[v0], min(Wd[v0], dx)); cz = Z[v0] + max(-.5, min(.5, dz))
        half = max(abs(q[0]) for pc in pieces for q in pc); ratio = 1.0
        if stretch is None or stretch is True:                # how much the folds gather the cloth across the emblem
            for _ in range(3):
                Kx = max(1, int(round(half * ratio / Wd[v0])))
                ua, ub = (u0 - Kx, u0 + Kx) if closed else (max(0, u0 - Kx), min(nu - 1, u0 + Kx))
                arc = sum((P(v0, u + 1) - P(v0, u)).length for u in range(ua, ub)); chord = (P(v0, ub) - P(v0, ua)).length
                ratio = max(1.0, min(3.0, arc / max(1e-6, chord)))
        elif stretch: ratio = float(stretch)
        pieces = [[(x * ratio, z) for x, z in pc] for pc in pieces]
        ext_x = half * ratio * 1.05 + abs(dx); ext_z = max(abs(q[1]) for pc in pieces for q in pc) * 1.05
        K = int(ext_x / max(1e-6, min(Wd))) + 2
        if closed: K = min(K, nu // 2 - 1)
        k_lo, k_hi = (-K, K) if closed else (max(-K, -u0), min(K, nu - 1 - u0))
        fx = lambda k, v: k * Wd[v] - dx
        diag = {}                                           # which way each cell is split into triangles (as the mesh is)
        FV = []
        for v in range(nv - 1):
            if Z[v + 1] - cz > ext_z or Z[v] - cz < -ext_z: continue
            for k in range(k_lo, k_hi):
                u = cu(u0 + k); A, B, C, D = v * nu + u, v * nu + cu(u + 1), (v + 1) * nu + cu(u + 1), (v + 1) * nu + u
                pv = list(me.polygons[v * ncol + u].vertices) if v * ncol + u < len(me.polygons) else [A, B, C, D]
                ac = len(pv) < 4 or {pv[0], pv[2]} == {A, C}; diag[(v, k)] = ac
                a_, b_, c_, d_ = V((fx(k, v), 0, Z[v] - cz)), V((fx(k + 1, v), 0, Z[v] - cz)), V((fx(k + 1, v + 1), 0, Z[v + 1] - cz)), V((fx(k, v + 1), 0, Z[v + 1] - cz))
                FV += ([[a_, b_, c_], [a_, c_, d_]] if ac else [[a_, b_, d_], [b_, c_, d_]])
        if not FV: return None
        out = _cut_pieces(pieces, FV)
        if not out.faces: out.free(); return None
        def bary(p, a_, b_, c_):
            d = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (c_[0] - a_[0]) * (b_[1] - a_[1])
            if abs(d) < 1e-14: return (1.0, 0.0, 0.0)
            w1 = ((p[0] - a_[0]) * (c_[1] - a_[1]) - (c_[0] - a_[0]) * (p[1] - a_[1])) / d
            w2 = ((b_[0] - a_[0]) * (p[1] - a_[1]) - (p[0] - a_[0]) * (b_[1] - a_[1])) / d
            return (1 - w1 - w2, w1, w2)
        for vt in out.verts:
            x, z = vt.co.x, vt.co.z + cz
            v = max(0, min(nv - 2, next((j for j in range(nv - 1) if z >= Z[j + 1] - 1e-9), nv - 2)))
            tt = max(0.0, min(1.0, (Z[v] - z) / max(1e-9, Z[v] - Z[v + 1])))
            k = int(math.floor((x + dx) / max(1e-9, Wd[v] + (Wd[v + 1] - Wd[v]) * tt) + 1e-9)); k = max(k_lo, min(k_hi - 1, k))
            u = cu(u0 + k); I4 = (v * nu + u, v * nu + cu(u + 1), (v + 1) * nu + cu(u + 1), (v + 1) * nu + u)
            F4 = ((fx(k, v), Z[v]), (fx(k + 1, v), Z[v]), (fx(k + 1, v + 1), Z[v + 1]), (fx(k, v + 1), Z[v + 1])); q = (x, z)
            if diag.get((v, k), True):
                side = (F4[2][0] - F4[0][0]) * (q[1] - F4[0][1]) - (F4[2][1] - F4[0][1]) * (q[0] - F4[0][0])
                tri = (0, 1, 2) if side >= 0 else (0, 2, 3)
                if any(w < -1e-6 for w in bary(q, *[F4[i] for i in tri])): tri = (0, 2, 3) if tri == (0, 1, 2) else (0, 1, 2)
            else:
                side = (F4[3][0] - F4[1][0]) * (q[1] - F4[1][1]) - (F4[3][1] - F4[1][1]) * (q[0] - F4[1][0])
                tri = (0, 1, 3) if side >= 0 else (1, 2, 3)
                if any(w < -1e-6 for w in bary(q, *[F4[i] for i in tri])): tri = (1, 2, 3) if tri == (0, 1, 3) else (0, 1, 3)
            w = bary(q, *[F4[i] for i in tri]); w = [max(0.0, x_) for x_ in w]; sw_ = sum(w) or 1.0
            p = sum((co[I4[i]] * (wi / sw_) for i, wi in zip(tri, w)), V()); n_ = sum((nr[I4[i]] * (wi / sw_) for i, wi in zip(tri, w)), V())
            vt.co = p + (n_.normalized() if n_.length > 1e-9 else V((0, 0, 1))) * offset
        Mo = Matrix.Identity(4); cen = P(v0, u0); outward = sum((nr[v0 * nu + cu(u0 + k)] for k in (-1, 0, 1)), V()).normalized()
    else:
        # the faces of the target that face the emblem and that it can see, in the emblem's own space
        dg = bpy.context.evaluated_depsgraph_get(); inv = M_.inverted(); FV = []; allv = []; allp = []
        for t in targets:
            ob = t.evaluated_get(dg); me = ob.to_mesh(); W = inv @ t.matrix_world; flip = W.determinant() < 0
            co = [W @ v.co for v in me.vertices]; b0 = len(allv); allv += co
            for pl in me.polygons:
                allp.append(tuple(b0 + i for i in pl.vertices))
                vs = [co[i] for i in pl.vertices]
                if flip: vs = vs[::-1]
                nrm = (vs[1] - vs[0]).cross(vs[2] - vs[0])
                if len(vs) > 3: nrm += (vs[2] - vs[0]).cross(vs[3] - vs[0])
                if nrm.y < -1e-9 and min(abs(v.y) for v in vs) < far: FV.append(vs)
            ob.to_mesh_clear()
        if FV:
            bvh = BVHTree.FromPolygons(allv, allp, all_triangles=False, epsilon=0.0); keep = []
            for vs in FV:
                cc = sum(vs, V()) / len(vs); hit = bvh.ray_cast(V((cc.x, -far - .01, cc.z)), V((0, 1, 0)), 2 * far + 1)
                if hit[0] is None or hit[3] > (cc.y + far + .01) - 2e-3: keep.append(vs)
            FV = keep
        if not FV: return None
        out = _cut_pieces(pieces, FV)
        if not out.faces: out.free(); return None
        out.normal_update()
        for vt in out.verts:
            nrm = vt.normal if vt.normal.y < 0 else V((0, -1, 0))
            vt.co = vt.co + (nrm + V((0, -.35, 0))).normalized() * offset
        Mo = M_; outward = None
    me = bpy.data.meshes.new(name); out.to_mesh(me); out.free()
    me.materials.append(M(mat))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o['angle'] = 180.0; o['flat'] = False; o['wear'] = kw.pop('wear', .15)
    for k, v in kw.items(): o[k] = v
    if outward is not None: fix_normals(o, outward_from=cen - outward * 50.0)
    _shade(o); o.matrix_world = Mo
    return o

def sword(M_, length=2.4, width=.17, grip=.42, guard=.62, mat='steel', trim='trim', grip_mat='leather', thick=.05, pommel=.085,
          name='sword', tip=.22, wave=0.0, **kw):
    """Straight double-edged sword in the frame M_: the origin is the middle of the grip, the blade runs along local
    +Z, edges toward +-X. length is the blade's length; guard the width of the crossguard; world units."""
    g = grip / 2; w = width / 2
    prof = [(g + .02, -w * .95, w * .95), (g + length * .5, -w * .86, w * .86), (g + length * (1 - tip), -w * .70, w * .70), (g + length * (1 - tip * .35), -w * .40, w * .40), (g + length, -.004, .004)]
    out = [blade(prof, thick, mat, M_, name + '_blade', **kw)]
    # fuller: a dark groove line is too fine to read; a raised central ridge comes from the diamond section itself
    gd = [(-guard / 2, g + .035), (-guard / 2 - .03, g - .035), (-guard * .2, g - .03), (0, g - .05), (guard * .2, g - .03), (guard / 2 + .03, g - .035), (guard / 2, g + .035), (guard * .18, g + .03), (-guard * .18, g + .03)]
    out.append(prism(gd[::-1], thick * 1.9, trim, M_, name + '_guard', angle=30, **kw))
    out.append(lathe([(.034, -g), (.040, -g * .5), (.036, 0), (.040, g * .5), (.034, g)], grip_mat, 8, name + '_grip', M_, **kw))
    for z in (-g * .45, g * .45): out.append(lathe([(.044, z - .012), (.048, z), (.044, z + .012)], trim, 8, name + '_wire', M_, cap0=False, cap1=False, **kw))
    out.append(lathe([(0, -g - pommel * 1.5), (pommel * .7, -g - pommel * 1.25), (pommel, -g - pommel * .7), (pommel * .7, -g - pommel * .15), (.03, -g)], trim, 10, name + '_pommel', M_, sy=.62, cap0=False, cap1=False, **kw))
    return out

def kite_shield(M_, height=2.3, width=1.35, curve=.30, mat='house', rim='trim', back='wood', thick=.05, emblem='sun', emblem_mat='trim',
                name='shield', straps=True, field=None, **kw):
    """Tall kite shield in the frame M_: the origin is on its back at the arm strap (a third of the way down),
    its face looks toward local -Y, its top is toward +Z. field: material of a painted roundel behind the sun
    (e.g. 'house_dark': a gold sun on a dark roundel reads much better than gold on gold). Returns the parts."""
    W = width / 2; top = height * .36
    prof = [(0.0, .80), (.045, .95), (.14, 1.0), (.30, .97), (.48, .84), (.66, .62), (.82, .36), (.93, .16), (1.0, .0)]
    def wv(v):
        for (v0, w0), (v1, w1) in zip(prof, prof[1:]):
            if v <= v1: f = (v - v0) / (v1 - v0); return w0 + (w1 - w0) * f
        return 0.0
    def surf(x, z): return curve * (x / W) ** 2 * 1.0 + .10 * curve * ((z - top + height * .4) / height) ** 2
    nu, nv = 8, len(prof) + 3
    vs = sorted(set([p[0] for p in prof] + [.22, .39, .57]))
    rows = []
    for v in vs:
        w = wv(v) * W; row = []
        for k in range(nu + 1):
            u = -1 + 2 * k / nu; x = u * w; z = top - v * height + (.05 * height * (1 - u * u) if v < .05 else 0) * (1 - v / .05 if v < .05 else 0)
            row.append((x, surf(x, z) - curve, z))
        rows.append(row)
    o = grid(rows, mat, name=name, M_=M_, **kw); fix_normals(o, outward_from=M_ @ V((0, 3, 0))); solid(o, thick, -1, inner=back, rim=rim)
    out = [o]
    # raised rim round the edge
    edge = [rows[0][k] for k in range(nu + 1)] + [r[-1] for r in rows[1:]] + [r[0] for r in rows[-2:0:-1]]
    ep = [M_ @ (V(p) + V((0, -.012, 0))) for p in edge]
    out.append(tube(ep + [ep[0]], .042, rim, 6, cap=False, name=name + '_rim', ref=M_.to_3x3() @ V((0, 1, 0)), angle=50, **kw))
    if emblem == 'sun':
        Me = M_ @ T(0, 0, top - height * .34)
        out += sunburst(Me, r=W * .26, rays=12, long=2.5, short=1.75, mat=emblem_mat, thick=.035, name=name + '_sun',
                        surf=lambda x, z: surf(x, z + top - height * .34) - curve, **kw)
        if field:
            bpy.context.view_layer.update()
            fo = globals()['emblem'](Me @ T(0, -curve - .3, 0), 'disc', W * .26 * 2.5 * 1.10, field, onto=[o], name=name + '_field')
            if fo: out.append(fo)
    if straps:
        for z in (.18, -.22): out.append(box((.50, .05, .09), 'leather', M_ @ T(0, .03, z), name + '_strap'))
    return out

def belt(rig, mat='leather', buckle='trim', z=.52, a=.90, d=.64, width=.16, bone='pelvis', name='belt', seg=20, thick=.035, tilt=0.0, **kw):
    """Belt round the waist or hips: z height in head units in the bone's frame, a / d its half-width and depth
    (head units; make them a little larger than what it sits on). buckle: material of the front buckle or None."""
    hu = rig.hu
    r0 = _torso_ring(rig, bone, z + width / 2, a, d, d * .96, seg, 2.2); r1 = _torso_ring(rig, bone, z - width / 2, a * 1.01, d * 1.01, d * .97, seg, 2.2)
    i0 = _torso_ring(rig, bone, z + width / 2, a - thick * 2, d - thick * 2, d * .96 - thick * 2, seg, 2.2); i1 = _torso_ring(rig, bone, z - width / 2, a - thick * 2, d - thick * 2, d * .96 - thick * 2, seg, 2.2)
    o = loft([i0, r0, r1, i1], mat, cap0=False, cap1=False, name=name, **kw); fix_normals(o, outward_from=rig.at(bone, (0, 0, z)))
    out = [o]
    if buckle:
        Mb = rig.F[bone] @ T(0, -(d + .025) * hu, z * hu)
        out.append(box((width * 1.5 * hu, .05 * hu, width * 1.35 * hu), buckle, Mb, name + '_buckle', bev=.008))
    return out

# ------------------------------------------------------------------------------------------------ cloth
def _bvh(objs):
    """One BVH tree of the given objects as they stand now (modifiers applied, world space)."""
    dg = bpy.context.evaluated_depsgraph_get(); vs = []; ps = []
    for o in objs:
        if o is None: continue
        ob = o.evaluated_get(dg); me = ob.to_mesh(); b = len(vs); mw = o.matrix_world
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(b + i for i in p.vertices) for p in me.polygons]
        ob.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps, all_triangles=False, epsilon=0.0) if ps else None

def flat_list(*items):
    """Flatten nested lists of objects (parts return lists) into one list."""
    out = []
    for it in items:
        if it is None: continue
        if isinstance(it, (list, tuple)): out += flat_list(*it)
        else: out.append(it)
    return out

def drape(top, length, mat='house', out=None, centre=(0, 0, 0), cols=None, nv=10, flare=.22, folds=4, depth=.07, sweep=(0, 0, 0),
          over=None, margin=.06, thick=.03, inner=None, closed=False, ragged=0.0, dags=0, seed=1, ground=None, name='cloth',
          grad=.22, skew=0.0, hem=None, relax=.45, stiff=.10, gather=.35, reach=.55, **kw):
    """A hanging cloth: cloak, robe skirt, tabard, banner, veil.
    top: where it hangs from. Either one row of WORLD points, or several rows (an upper part that is already shaped,
         e.g. over the chest); the cloth continues downward from the last row.
    length: how far it hangs below the last row (world units); a number or one value per top point.
    out: outward direction(s), one or one per top point; default: horizontally away from `centre`.
    flare: how much it swings outward toward the hem (fraction of the length); folds: number of fold waves across
    its width; depth: fold depth at the hem (world units; folds deepen toward the hem); sweep: (x, y, z) world offset
    the hem is blown by (wind); skew: folds lean sideways toward the hem (in fold-waves).
    over: objects the cloth must lie on top of (it is pushed out along `out` and then hangs from whatever it rests
    on); margin: clearance; reach: the furthest it may be pushed out (world units), so that an arm or weapon held
    away from the body does not drag the cloth to it. thick: cloth thickness (Solidify); inner: lining material.
    closed: the top is a closed ring (a skirt). ragged: 0..1 torn hem; dags: number of pointed tongues cut in the hem.
    hem: material for an edging band along the hem. ground: z the cloth may not pass below."""
    rnd = random.Random(seed)
    rows = [[V(p) for p in r] for r in (top if hasattr(top[0][0], '__len__') else [top])]
    last = rows[-1]; n0 = len(last)
    # resample every upper row to `cols` columns
    seglen = [(last[(i + 1) % n0] - last[i]).length for i in range(n0 if closed else n0 - 1)]; total = sum(seglen)
    nc = cols or max(n0 - (0 if closed else 1), int(folds * 7), 6)
    def resample(r):
        m = len(r); cum = [0.0]
        for i in range(m if closed else m - 1): cum.append(cum[-1] + (r[(i + 1) % m] - r[i]).length)
        out_ = []
        for k in range(nc if closed else nc + 1):
            s = cum[-1] * k / nc; j = max(0, min(len(cum) - 2, next((i for i in range(len(cum) - 1) if cum[i + 1] >= s - 1e-9), len(cum) - 2)))
            f = (s - cum[j]) / max(1e-9, cum[j + 1] - cum[j]); out_.append(r[j].lerp(r[(j + 1) % m], f))
        return out_
    rows = [resample(r) for r in rows]; last = rows[-1]; m = len(last)
    if hasattr(length, '__len__'):
        Ls = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(length)), length)
    else: Ls = np.full(m, float(length))
    cen = V(centre)
    if out is None:
        outs = []
        for i, p in enumerate(last):
            a = last[(i - 1) % m] if (closed or i > 0) else p; b = last[(i + 1) % m] if (closed or i < m - 1) else p
            t = (b - a); t.z = 0
            nrm = V((t.y, -t.x, 0))
            if nrm.length < 1e-6: nrm = V((p.x - cen.x, p.y - cen.y, 0))
            nrm.normalize()
            if nrm.dot(V((p.x - cen.x, p.y - cen.y, 0))) < 0: nrm = -nrm
            outs.append(nrm)
    elif hasattr(out[0], '__len__'):
        o_ = [V(q).normalized() for q in out]
        outs = [o_[min(len(o_) - 1, int(round(i * (len(o_) - 1) / max(1, m - 1))))] for i in range(m)] if len(o_) != m else o_
    else: outs = [V(out).normalized()] * m
    tans = []
    for i in range(m):
        a = last[(i - 1) % m] if (closed or i > 0) else last[i]; b = last[(i + 1) % m] if (closed or i < m - 1) else last[i]
        t = b - a; tans.append(t.normalized() if t.length > 1e-9 else V((1, 0, 0)))
    # fold pattern across the width
    ks = [max(1, round(folds)), max(1, round(folds * 1.9)), max(1, round(folds * .5))] if closed else [folds, folds * 1.9, folds * .55]
    ph = [rnd.random() * TAU for _ in ks]; wt = [1.0, .38, .45]
    def fold(u, v):
        s = sum(w * math.sin(TAU * (k * u + skew * v * (1 if j == 0 else .6)) + p) for j, (k, w, p) in enumerate(zip(ks, wt, ph)))
        return math.copysign(min(1.0, abs(s / 1.25)) ** .62, s)
    def dfold(u, v):
        return sum(w * math.cos(TAU * (k * u + skew * v) + p) for k, w, p in zip(ks, wt, ph)) / 1.4
    # hem length variation
    hl = []
    for i in range(m):
        u = i / (m if closed else m - 1); q = 1.0
        if ragged: q -= ragged * (.5 * abs(math.sin(TAU * (u * 5.3 + rnd.random() * .15))) ** 3 + .5 * rnd.random() * (i % 2))
        if dags: q += .13 * (2 * abs(((u * dags) % 1.0) - .5) - .5) * -2 * 1.0
        hl.append(q)
    bvh = _bvh(flat_list(over)) if over else None
    sw = V(sweep); far = 4.0
    base_ = []; req = []
    for j in range(1, nv + 1):                            # the smooth sheet first (no folds), and where the body pushes it out
        v = j / nv; row = []; rq = []
        for i in range(m):
            L = Ls[i] * (1 + (hl[i] - 1) * v ** 2)
            p = last[i] + V((0, 0, -L * v)) + outs[i] * (flare * L * v ** 1.35) + sw * v ** 1.8
            row.append(p); r = 0.0
            if bvh:
                hit = bvh.ray_cast(p + outs[i] * far, -outs[i], far + 1.2)
                if hit[0] is not None:
                    s_ = far - hit[3]
                    if s_ > reach:                        # the outermost thing is far away (an arm, a weapon): look nearer
                        s_ = -9.0; q = p + outs[i] * reach; left = reach + 1.2
                        for _ in range(6):
                            h2 = bvh.ray_cast(q, -outs[i], left)
                            if h2[0] is None: break
                            if h2[1].dot(outs[i]) > 0:    # a surface facing outward: the cloth rests on it
                                s_ = (h2[0] - p).dot(outs[i]); break
                            left -= h2[3] + 1e-3; q = h2[0] - outs[i] * 1e-3   # we were inside something: carry on
                    if s_ > -margin: r = s_ + margin
            rq.append(r)
        base_.append(row); req.append(rq)
    req = np.asarray(req)
    if bvh:                                               # widen every push by one column and one row: no corners poke through
        d = req.copy()
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                sh = np.roll(req, (dj, di), (0, 1))
                if not closed:
                    if di == 1: sh[:, 0] = req[:, 0]
                    if di == -1: sh[:, -1] = req[:, -1]
                if dj == 1: sh[0] = req[0]
                if dj == -1: sh[-1] = req[-1]
                d = np.maximum(d, sh * (1.0 if (di == 0 and dj == 0) else .92))
        req = d
    hang = []; off = np.zeros(m)
    dv = float(np.mean(Ls)) / nv
    for j in range(nv):                                   # then the folds on top: valleys rest on the body, ridges stand off it
        v = (j + 1) / nv
        off = np.maximum(req[j], off - relax * dv)
        row = base_[j]; amp = depth * (stiff + (1 - stiff) * v ** .9)
        for i in range(m):
            u = i / (m if closed else m - 1)
            w = min(1.0, float(off[i]) / .04) if bvh else 0.0
            row[i] = row[i] + outs[i] * (float(off[i]) + amp * (fold(u, v) + .75 * w)) + tans[i] * (amp * gather * dfold(u, v))
            if ground is not None and row[i].z < ground + .012:
                dd = ground + .012 - row[i].z; row[i].z = ground + .012; row[i] += outs[i] * (dd * .7)
        hang.append(row)
    P = rows + hang
    nrows = len(P)
    fm = (lambda v_, u_: 1 if v_ >= nrows - 2 else 0) if hem else None
    o = grid(P, [mat, hem] if hem else mat, closed_u=closed, name=name, fmat=fm, angle=kw.pop('angle', 180), grad=grad, **kw)
    cmid = sum((p for p in last), V()) / m
    fix_normals(o, outward_from=cmid - sum(outs, V()) / m * 2.0 if not closed else cen + V((0, 0, cmid.z)))
    if thick: solid(o, thick, -1, inner=inner, even=False)
    return o

def tabard(rig, mat='house', hem='house_dark', inner=None, half=58, pad=.11, length=1.55, front=True, back=True, over=None, folds=2.2,
           depth=.05, dags=0, flare=.10, sweep=(0, 0, 0), name='tabard', seg=12, top_row=8, seed=2, **kw):
    """Sleeveless heraldic coat over the torso armour: a front and a back panel from the collar to the waist, falling
    on as a skirt to `length` head units below the waist. half: half-width of each panel as an angle round the body
    (degrees); pad: clearance over the body (head units); over: objects the skirt must hang outside of."""
    out = []; hu = rig.hu
    for which, on, cen in (('front', front, 0), ('back', back, 180)):
        if not on: continue
        rows = []
        for b, z, a, df, db, k in TORSO[top_row:1:-1]:
            hw = half * (1.0 if b != 'chest' or z < .5 else (.80 if z < .9 else .62))
            rows.append(_torso_ring(rig, b, z, a + pad, df + pad, db + pad, seg, keel=.08 * k, az=(cen - hw, cen + hw)))
        if which == 'back': rows = [r[::-1] for r in rows]
        fwd = rig.dir('pelvis', (0, -1 if which == 'front' else 1, 0)); fwd.z = 0
        o = drape(rows, length * hu, mat, out=fwd, folds=folds, depth=depth, flare=flare, over=over, hem=hem, inner=inner, dags=dags,
                  sweep=sweep, name=name + '_' + which, seed=seed + (which == 'back'), nv=9, **kw)
        out.append(o)
    return out

def cloak(rig, mat='house', inner='house_dark', length=4.2, spread=1.25, wrap=95, folds=5, depth=.11, flare=.20, sweep=(0, 0, 0), over=None,
          drop=.0, pad=.16, name='cloak', seed=4, ragged=0.0, hem=None, collar=True, nv=12, skew=0.0, **kw):
    """Cloak or cape hung from the shoulders down the back. length in head units; wrap: how far it comes round each
    side (degrees from the centre of the back; 180 would close in front); spread: widening of the shoulder line;
    pad: clearance over the shoulders and back (head units)."""
    hu = rig.hu; n = 14; top = []; upper = []
    for zz, a_, d_, yy in ((1.02, .60, .50, .0), (.90, .95 * spread, .62, .02), (.66, 1.10 * spread, .70, .04)):
        row = []
        for k in range(n + 1):
            az = 180 - wrap + 2 * wrap * k / n
            th = math.radians(az); s_, c_ = math.sin(th), math.cos(th)
            x = (a_ + pad) * s_; y = -(d_ + pad) * c_ if c_ < 0 else -(d_ * .8 + pad) * c_
            row.append(rig.at('chest', (x, y + yy, zz - drop)))
        upper.append(row[::-1])
    cen = rig.at('chest', (0, 0, .5))
    o = drape(upper, length * hu, mat, centre=cen, folds=folds, depth=depth, flare=flare, sweep=sweep, over=over, inner=inner,
              ragged=ragged, hem=hem, name=name, seed=seed, nv=nv, skew=skew, **kw)
    return [o]

def crest_disc(rig, r=.30, rays=12, mat='trim', z=1.16, y=.04, long=1.8, short=1.4, name='crest', tilt=-6, scale=1.0, **kw):
    """A sun-disc crest standing on top of the helm, facing forward and back. r in head units; z / y: its centre
    above the head joint and behind the head's axis (head units); scale: the helm's scale."""
    hu = rig.hu; Mc = rig.F['head'] @ T(0, y * hu * scale, z * hu * scale) @ R(tilt, 'X')
    out = sunburst(Mc, r * hu, rays, long, short, mat, thick=.04 * hu, name=name, **kw)
    out += sunburst(Mc @ R(180, 'Z'), r * hu, rays, long, short, mat, thick=.04 * hu, name=name + '_b', **kw)
    out.append(tube([rig.at('head', (0, y * scale, .80 * scale)), rig.at('head', (0, y * scale, (z - r * .8) * scale))], [.09 * hu, .06 * hu], mat, 6, name=name + '_stem', **kw))
    return out

def plume(rig, mat='house', length=1.3, lift=.45, width=.16, start=(0, .02, .86), back=1.0, name='plume', seed=3, **kw):
    """A horsehair or feather plume springing from the top of the helm and falling behind. length, lift (how high
    it rises before falling), width in head units."""
    hu = rig.hu; pts = []; rad = []
    for i in range(8):
        t = i / 7
        p = V(start) + V((0, back * length * t ** 1.2 * .75, lift * math.sin(math.pi * min(1, t * 1.25)) - length * .62 * t ** 2.2))
        pts.append(rig.at('head', p)); rad.append((width * hu * (.45 + 1.0 * math.sin(math.pi * (.12 + .80 * t)) ** .8) * .62, width * hu * (.45 + 1.0 * math.sin(math.pi * (.12 + .80 * t)) ** .8)))
    return [tube(pts, rad, mat, 8, ref=rig.dir('head', (1, 0, 0)), name=name, angle=180, grad=.25, **kw)]

# ------------------------------------------------------------------------------------------------ gear
def scabbard(rig, side='L', length=2.3, width=.30, mat='leather', trim='trim', back=28, out=10, z=.42, name='scabbard', **kw):
    """Empty scabbard hung from the belt at the hip, pointing down and backward. length / width in head units;
    back / out: its lean backward and outward in degrees."""
    sg = 1 if side == 'L' else -1; hu = rig.hu
    top = rig.at('pelvis', (sg * 1.02, .02, z))
    d = rig.dir('pelvis', (sg * math.sin(math.radians(out)), math.sin(math.radians(back)), -math.cos(math.radians(back))))
    ref = rig.dir('pelvis', (0, 1, 0)); ref = (ref - d * ref.dot(d)).normalized()
    w = width * hu / 2; L = length * hu
    pts = [top + d * (L * t) for t in (0, .08, .5, .86, 1.0)]
    out_ = [tube(pts, [(w, w * .42), (w * .95, w * .40), (w * .8, w * .36), (w * .62, w * .30), (w * .2, w * .12)], mat, 8, ref=ref, name=name, **kw)]
    out_.append(tube([top - d * .01, top + d * (L * .10)], [(w * 1.12, w * .56), (w * 1.1, w * .54)], trim, 8, ref=ref, name=name + '_locket', **kw))
    out_.append(tube([top + d * (L * .84), top + d * (L * 1.02)], [(w * .70, w * .36), (w * .16, w * .12)], trim, 8, ref=ref, name=name + '_chape', **kw))
    for t in (.04, .16):
        a = top + d * (L * t); b = rig.at('pelvis', (sg * .9, .02 + .1 * (t > .1), z + .16))
        out_.append(tube([b, a], .028 * hu, 'leather', 5, name=name + '_strap', **kw))
    return out_

def pouch(M_, size=(.26, .14, .26), mat='leather', clasp='trim', name='pouch', **kw):
    """Belt pouch in the frame M_ (front toward local -Y, hanging down from the origin). size in world units."""
    x, y, z = size
    out = [box((x, y, z), mat, M_ @ T(0, 0, -z / 2), name, bev=min(x, y, z) * .22, angle=50, **kw)]
    out.append(box((x * 1.06, y * .5, z * .52), mat, M_ @ T(0, -y * .34, -z * .22), name + '_flap', bev=min(x, y, z) * .12, tone=.85, **kw))
    if clasp: out.append(box((x * .16, y * .2, z * .16), clasp, M_ @ T(0, -y * .62, -z * .45), name + '_clasp'))
    return out

def rivets(points, normals, r=.022, mat='trim', name='rivets', **kw):
    """Small domed studs at the given world points (one normal each, or one for all)."""
    verts = []; faces = []
    for i, p in enumerate(points):
        n = V(normals[i] if hasattr(normals[0], '__len__') else normals).normalized(); x = n.orthogonal().normalized(); y = n.cross(x); b = len(verts)
        for k in range(6):
            a = TAU * k / 6; verts.append(V(p) + (x * math.cos(a) + y * math.sin(a)) * r)
        verts.append(V(p) + n * r * .8)
        faces += [(b + k, b + (k + 1) % 6, b + 6) for k in range(6)]
    return obj(name, verts, faces, mat, angle=60, **kw)

# ------------------------------------------------------------------------------------------------ more shapes
def skin_graph(nodes, mat='stone', smooth=1, name='skin', angle=180, **kw):
    """Fused organic form from any skeleton (creatures, antlers, roots, tails): Skin modifier plus subdivision.
    nodes: list of (position, radius, parent_index_or_None); radius a number or (rx, ry). The first node is the root.
    The surface ends up at about 0.93 x radius."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(n[0]) for n in nodes], [(n[2], i) for i, n in enumerate(nodes) if n[2] is not None], []); me.update()
    me.materials.append(M(mat))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new('skin', 'SKIN'); md.use_x_symmetry = False; md.use_smooth_shade = True
    for i, d in enumerate(me.skin_vertices[0].data):
        r = nodes[i][1]; d.radius = (r, r) if not hasattr(r, '__len__') else tuple(r); d.use_root = (i == 0)
    if smooth: subsurf(o, smooth)
    o['angle'] = float(angle); o['flat'] = False
    for k, v in kw.items(): o[k] = v
    return o

def torus(M_, R_, r, mat='trim', seg=24, rs=6, name='ring', arc=360, **kw):
    """Ring in the local XY plane of M_ (axis = local Z): major radius R_, tube radius r. arc < 360 for a part."""
    n = seg if arc >= 360 else seg + 1
    pts = [M_ @ V((R_ * math.cos(math.radians(arc) * k / seg), R_ * math.sin(math.radians(arc) * k / seg), 0)) for k in range(n)]
    if arc >= 360: pts = pts + [pts[0]]
    return tube(pts, r, mat, rs, ref=M_.to_3x3() @ V((0, 0, 1)), cap=arc < 360, name=name, **kw) if arc < 360 else _closed_tube(pts[:-1], r, mat, rs, M_.to_3x3() @ V((0, 0, 1)), name, **kw)

def _closed_tube(pts, r, mat, rs, axis, name, **kw):
    n = len(pts); c = sum(pts, V()) / n; rings = []
    for p in pts:
        out_ = (p - c).normalized(); rings.append(ring(p, out_, axis, r, r, rs))
    rings.append(rings[0])
    o = loft(rings, mat, False, False, name, **kw); fix_normals(o)
    return o

def cone(M_, r, h, mat='steel', seg=8, name='spike', base_cap=False, bend=0.0, **kw):
    """Spike along local +Z of M_: base radius r, height h. bend curves the tip toward local +X (a thorn)."""
    rows = []
    for t in (0, .35, .7, 1.0):
        q = r * (1 - t) ** 1.15 + (.002 if t == 1 else 0); off = bend * h * t * t
        rows.append([M_ @ V((q * math.cos(TAU * k / seg) + off, q * math.sin(TAU * k / seg), h * t)) for k in range(seg)])
    o = loft(rows, mat, base_cap, True, name, **kw); fix_normals(o)
    return o

def crystal(M_, length, r, mat='steel', seg=6, waist=.25, name='crystal', seed=0, **kw):
    """Faceted shard along local +Z (flat shaded)."""
    rnd = random.Random(seed); v = [(0, 0, -length * waist * .4)]
    for z, q in ((length * .02, .8), (length * (.35 + .2 * rnd.random()), 1.0)):
        for k in range(seg):
            a = TAU * k / seg + rnd.uniform(-.2, .2); v.append((q * r * math.cos(a), q * r * math.sin(a), z + rnd.uniform(-.04, .04) * length))
    v.append((rnd.uniform(-.2, .2) * r, rnd.uniform(-.2, .2) * r, length))
    f = [(0, 1 + (k + 1) % seg, 1 + k) for k in range(seg)]
    f += [(1 + k, 1 + (k + 1) % seg, 1 + seg + (k + 1) % seg, 1 + seg + k) for k in range(seg)]
    f += [(1 + seg + k, 1 + seg + (k + 1) % seg, 1 + 2 * seg) for k in range(seg)]
    return obj(name, v, f, mat, flat=True, M_=M_, **kw)

def flame(M_, h=.3, r=.09, mat='glow', seg=6, name='flame', lean=0.0, **kw):
    """Teardrop flame along local +Z (use the `glow` material sparingly)."""
    prof = [(0.0, 0), (r * .8, h * .10), (r, h * .28), (r * .62, h * .6), (r * .2, h * .88), (0.004, h)]
    rows = [[M_ @ V((q * math.cos(TAU * k / seg) + lean * z * z / h, q * math.sin(TAU * k / seg), z)) for k in range(seg)] for q, z in prof]
    o = loft(rows, mat, True, True, name, angle=60, **kw); fix_normals(o)
    return o

def leaf(M_, length=.5, width=.2, mat='house', curl=.15, name='leaf', thick=.012, seg=6, **kw):
    """Leaf / feather blade in the local XZ plane of M_, stem at the origin, tip along +Z; curl bends it toward -Y."""
    rows = []
    for i in range(seg + 1):
        t = i / seg; w = width / 2 * math.sin(math.pi * t ** .8) ** .9 + .003; y = -curl * length * t * t
        rows.append([(-w, y + .25 * w, t * length), (0, y, t * length), (w, y + .25 * w, t * length)])
    o = grid(rows, mat, name=name, M_=M_, angle=50, **kw)
    if thick: solid(o, thick, 0)
    return o

# ------------------------------------------------------------------------------------------------ clothing
def robe(rig, mat='house', hem=None, inner=None, top_row=7, pad=.10, length=3.7, over=None, folds=7, depth=.13, flare=.15, sweep=(0, 0, 0),
         seg=24, ragged=0.0, dags=0, name='robe', seed=5, nv=12, ground=True, thick=.03, skew=0.0, **kw):
    """Long robe or coat skirt all round the body: follows the torso from TORSO row `top_row` (8 = collar, 7 = upper
    chest, 4 = ribs, 3 = waist) down to the waist, then hangs `length` head units, resting on the legs (pass the body
    as over=...) so a stride shows through the cloth. ground=True stops it at the base."""
    rows = [_torso_ring(rig, b, z, a + pad, df + pad, db + pad, seg, keel=.05 * k) for b, z, a, df, db, k in TORSO[top_row:0:-1]]
    return drape(rows, length * rig.hu, mat, centre=rig.J['pelvis'], closed=True, folds=folds, depth=depth, flare=flare, sweep=sweep, over=over,
                 hem=hem, inner=inner, ragged=ragged, dags=dags, name=name, seed=seed, nv=nv, ground=(rig.ground if ground is True else ground), thick=thick,
                 skew=skew, cols=max(seg, int(folds * 7)), **kw)

def sleeve(rig, side, mat='house', r0=.52, r1=.56, hang=.55, t_end=.92, inner='house_dark', seg=12, name='sleeve', thick=.025, **kw):
    """Wide sleeve from the shoulder to near the wrist (t_end = fraction of the forearm). r0 / r1: radius at the
    shoulder and at the cuff (head units); hang: how far the open cuff droops (head units), like a robe sleeve.
    It starts inside the shoulder, so wear it with a robe, tunic or cowl that covers the join."""
    hu = rig.hu; sh, el, wr = rig.J['shoulder_' + side], rig.J['elbow_' + side], rig.J['wrist_' + side]
    d1 = (el - sh).normalized(); inw = (rig.at('chest', (0, 0, .75)) - sh).normalized()
    pts = [sh + inw * (.34 * hu), sh + d1 * (.04 * hu), mix(sh, el, .5), el, mix(el, wr, .5), mix(el, wr, t_end)]
    rads = [r0 * .80, r0, r0 * .94, r0 * .94 + (r1 - r0 * .94) * .35, r0 * .94 + (r1 - r0 * .94) * .7, r1]
    fr = path_frames(pts, ref=V((0, 0, 1))); rings = []
    for i, (p, d, r, b) in enumerate(fr):
        t = max(0.0, (i - 1) / (len(fr) - 2)); rad = rads[i] * hu; sag = hang * hu * t ** 2.2
        row = []
        for k in range(seg):
            a = TAU * k / seg; q = p + (r * math.cos(a) + b * math.sin(a)) * rad
            w = (1 - math.cos(a)) / 2                      # 0 at the top of the ring, 1 at the bottom
            row.append(q + V((0, 0, -sag * w ** 1.5)) + d * (sag * .25 * w))
        rings.append(row)
    o = loft(rings, mat, True, False, name + '_' + side, angle=180, grad=.15, **kw); fix_normals(o, outward_from=pts[3])
    solid(o, thick, -1, inner=inner, even=False)
    return o

def hood(rig, mat='house', inner=None, pad=.10, peak=.25, brim=.14, open_=46, cowl=True, cowl_w=1.0, name='hood', thick=.03, seg=18, scale=1.0,
         point=(0, .55, .25), **kw):
    """Hood over the head with a shadowed face opening, and (cowl=True) a short cape of it over the shoulders.
    pad: clearance over the head (head units); peak: how far the crown is drawn out toward `point` (head-local
    direction, e.g. (0, .55, .25) back and up, (0, -.3, .5) forward for a leaf tip); brim: how far the edge overhangs
    the brow; open_: half-width of the face opening in degrees."""
    hu = rig.hu * scale; F = rig.F['head']; out = []; pk = V(point)
    #        z     rx    front  back   opening(half angle; 0 = closed)
    prof = [(.84, .10, .10, .14, 0), (.76, .26, .27, .32, 0), (.64, .37, .40, .45, 16), (.48, .44, .50, .52, 36), (.30, .46, .53, .54, 46),
            (.10, .46, .52, .52, 48), (-.10, .44, .48, .48, 44), (-.28, .40, .44, .42, 30), (-.40, .40, .46, .42, 0)]
    rows = []
    for i, (z, rx, rf, rb, op) in enumerate(prof):
        op = op * open_ / 46.0; row = []; rx += pad; rf += pad; rb += pad
        for k in range(seg + 1):
            az = math.radians(op + (360 - 2 * op) * k / seg); s_, c_ = math.sin(az), math.cos(az)
            p = V((rx * s_, -(rf if c_ > 0 else rb) * c_ - .02, z + pad * (z > .5)))
            w = max(0, (z - .30) / .55) ** 1.5                       # the crown is drawn out into a point
            p += pk * (peak * w * (1.4 if z > .7 else 1.0))
            if c_ > .2 and op > 0: p.y -= brim * math.sin(math.pi * min(1, max(0, (z + .1) / .75))) * c_   # overhang at the brow and cheeks
            row.append(F @ (p * hu))
        rows.append(row)
    o = grid(rows, mat, name=name, angle=180, grad=.12, **kw)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    top = [v for v in bm.verts if (v.co - rows[0][0]).length < 1e-3 or any((v.co - p).length < 1e-4 for p in rows[0])]
    if len(top) >= 3:
        try: bmesh.ops.contextual_create(bm, geom=top)
        except Exception: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    fix_normals(o, outward_from=F @ (V((0, 0, .25)) * hu)); solid(o, thick, 1, inner=inner, even=False); out.append(o)
    if cowl:
        cw = cowl_w
        rr = [('chest', 1.20, .46, .46, .44), ('chest', 1.04, .66 * cw, .52, .54), ('chest', .86, 1.02 * cw, .68, .68), ('chest', .62, 1.26 * cw, .80, .78), ('chest', .50, 1.30 * cw, .84, .80)]
        R_ = [_torso_ring(rig, b, z, a, df, db, 20, power=2.0, y0=.03) for b, z, a, df, db in rr]
        c = loft(R_, mat, False, False, name + '_cowl', angle=180, grad=.15, **kw); fix_normals(c, outward_from=rig.at('chest', (0, 0, .8)))
        solid(c, thick, 1, inner=inner, even=False); out.append(c)
    return out

def mask(rig, mat='steel', eyes='dark', w=.33, h=.46, depth=.17, z=.20, y=-.33, name='mask', scale=1.0, tilt=0, **kw):
    """Blank oval mask over the face. w / h: half-width and half-height, depth: its bulge (head units).
    eyes: material of two small eye slots, or None for a completely blank face."""
    hu = rig.hu * scale; F = rig.F['head']
    Mm = F @ T(0, y * hu, z * hu) @ R(tilt, 'X') @ R(90, 'X')            # local +Z of the dome points forward (-Y of the head)
    out = [dome(Mm, (w * hu, h * hu, depth * hu), (0, 88), nu=14, nv=5, mat=mat, name=name, thick=.02 * hu, **kw)]
    if eyes:
        for sx in (-1, 1):
            out.append(box((.15 * hu, .05 * hu, .035 * hu), eyes, F @ T(sx * .15 * hu, (y - depth * .80) * hu, (z + .07) * hu) @ R(sx * -8, 'Y'), name + '_eye'))
    return out

def veil(rig, mat='house_dark', length=2.2, open_=55, r=.52, z=.55, over=None, folds=6, depth=.07, flare=.10, sweep=(0, 0, 0), name='veil',
         thick=.014, ragged=0.0, hem=None, seed=6, nv=10, tilt=0.0, **kw):
    """Veil hung from a ring round the crown of the head, falling to `length` head units. open_: half-width in
    degrees of the gap left open over the face (0 = the veil goes all the way round)."""
    hu = rig.hu; n = 16; top = []; ups = []
    for zz, q in ((z + .22, .62), (z + .12, .9), (z, 1.0)):
        row = []
        for k in range(n + (0 if open_ == 0 else 1)):
            az = math.radians(open_ + (360 - 2 * open_) * k / n) if open_ else TAU * k / n
            row.append(rig.at('head', (r * q * math.sin(az), -r * q * math.cos(az) + .02, zz + tilt * math.cos(az))))
        ups.append(row)
    return drape(ups, length * hu, mat, centre=rig.at('head', (0, 0, z)), closed=(open_ == 0), folds=folds, depth=depth, flare=flare, sweep=sweep,
                 over=over, name=name, thick=thick, ragged=ragged, hem=hem, seed=seed, nv=nv, margin=.035, **kw)

def hat(rig, mat='leather', band='house', brim=1.15, crown=.50, height=.55, droop=.14, tilt=(-6, 4), z=.52, point=0.0, name='hat', wave=.06, scale=1.0, **kw):
    """Wide-brimmed traveller's hat. brim / crown: radii, height: crown height (head units); droop: how much the brim
    hangs at its edge; tilt: (forward, sideways) degrees; point > 0 draws the crown up into a tip; wave: brim ripple."""
    hu = rig.hu * scale; Mh = rig.F['head'] @ T(0, -.02 * hu, z * hu) @ R(tilt[0], 'X') @ R(tilt[1], 'Y'); seg = 20; rows = []
    prof = [(brim, -droop, 1), (brim * .97, -droop + .035, 1), (brim * .72, -droop * .35 + .03, 1), (crown * 1.08, .03, 0), (crown * 1.0, .10, 0), (crown * .96, .16, 2), (crown * .9, height * .55, 0),
            (crown * .68, height * .9, 0), (crown * .3, height + point * .5, 0), (.02, height + point, 0)]
    for q, zz, kind in prof:
        row = []
        for k in range(seg):
            a = TAU * k / seg; wv = wave * (q / brim) ** 3 * math.sin(a * 3 + 1.0) if kind == 1 else 0
            row.append(Mh @ (V((q * math.cos(a), q * math.sin(a) * 1.06, zz + wv)) * hu))
        rows.append(row)
    fm = (lambda v, u: 1 if v == 4 else 0) if band else None
    o = grid(rows, [mat, band] if band else mat, closed_u=True, cap1=True, name=name, fmat=fm, angle=50, **kw)
    under = [[Mh @ (V((q * math.cos(TAU * k / seg), q * math.sin(TAU * k / seg) * 1.06, zz - .03 + (wave * (q / brim) ** 3 * math.sin(TAU * k / seg * 3 + 1.0)))) * hu) for k in range(seg)]
             for q, zz in ((brim, -droop), (brim * .72, -droop * .35), (crown * .9, -.02))]
    u = grid(under, mat, closed_u=True, name=name + '_under', tone=.7, **kw)
    fix_normals(o, outward_from=Mh @ V((0, 0, .1 * hu))); fix_normals(u, outward_from=Mh @ V((0, 0, .6 * hu)))
    return [o, u]

def fur_collar(rig, mat='leather', n=14, length=.42, r=.16, z=.98, a=.80, d=.62, rows=2, name='fur', seed=8, droop=.55, **kw):
    """Collar of fur tufts (or, with a different material, feathers) round the shoulders. n tufts per row."""
    rnd = random.Random(seed); hu = rig.hu; verts = []; faces = []
    for rw in range(rows):
        for k in range(n):
            az = TAU * (k + .5 * rw + rnd.uniform(-.2, .2)) / n; s_, c_ = math.sin(az), math.cos(az)
            base_ = rig.at('chest', ((a + .16 * rw) * s_, -(d + .12 * rw) * c_ + .03, z - .16 * rw))
            out_ = rig.dir('chest', (s_, -c_, 0)); dn = V((0, 0, -1))
            L = length * hu * rnd.uniform(.75, 1.2); tip = base_ + (out_ * (1 - droop) + dn * droop).normalized() * L
            side = out_.cross(dn).normalized(); rr = r * hu * rnd.uniform(.8, 1.15); b = len(verts)
            mid = base_.lerp(tip, .45) + out_ * (rr * .5)
            verts += [base_ + side * rr * .7, base_ - side * rr * .7, base_ + out_ * rr * .6 + V((0, 0, rr * .5)), mid + side * rr, mid - side * rr, mid + out_ * rr * .7, tip]
            faces += [(b, b + 2, b + 5, b + 3), (b + 2, b + 1, b + 4, b + 5), (b + 1, b, b + 3, b + 4), (b + 3, b + 5, b + 6), (b + 5, b + 4, b + 6), (b + 4, b + 3, b + 6), (b, b + 1, b + 2)]
    return obj(name, verts, faces, mat, angle=60, recalc=True, **kw)

def strap(rig, a, b, mat='leather', width=.14, pad=.10, n=10, bone='chest', name='strap', thick=.03, **kw):
    """Strap lying over the torso between two points given as (azimuth degrees, height) in a spine bone's frame
    (0 front, 90 the figure's left, 180 back; heights in head units), e.g. a baldric from shoulder to hip."""
    hu = rig.hu; pts = []; nrm = []
    def surf(az, z):
        best = min(TORSO, key=lambda r: abs((rig.F[r[0]] @ V((0, 0, r[1] * hu))).z - (rig.F[bone] @ V((0, 0, z * hu))).z))
        b_, z_, A, DF, DB, k = best
        th = math.radians(az); s_, c_ = math.sin(th), math.cos(th)
        return rig.at(bone, ((A + pad) * s_, -((DF if c_ > 0 else DB) + pad) * c_, z))
    for i in range(n + 1):
        t = i / n; az = a[0] + (b[0] - a[0]) * t; z = a[1] + (b[1] - a[1]) * t
        pts.append(surf(az, z)); nrm.append((pts[-1] - rig.at(bone, (0, 0, z))).normalized())
    rows = [[], []]
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized(); s_ = t.cross(nrm[i]).normalized()
        rows[0].append(p + s_ * (width * hu / 2)); rows[1].append(p - s_ * (width * hu / 2))
    o = grid(rows, mat, name=name, **kw); fix_normals(o, outward_from=rig.at(bone, (0, 0, (a[1] + b[1]) / 2))); solid(o, thick, 1)
    return o

def pack(rig, mat='leather', roll='cloth', size=(.95, .5, 1.1), z=.55, name='pack', straps=True, **kw):
    """Traveller's pack on the back with a bedroll on top. size in head units (width, depth, height)."""
    hu = rig.hu; w, d, h = (s * hu for s in size)
    Mp = rig.F['chest'] @ T(0, (.70 + .05) * hu + d / 2, z * hu - h / 2 + .2 * hu)
    out = [box((w, d, h), mat, Mp, name, bev=.05 * hu * 2, angle=50, **kw)]
    out.append(box((w * 1.02, d * .5, h * .42), mat, Mp @ T(0, d * .30, h * .24), name + '_flap', bev=.03 * hu, tone=.85, **kw))
    out.append(box((w * .5, d * .3, h * .34), mat, Mp @ T(0, d * .55, -h * .22), name + '_pocket', bev=.03 * hu, tone=.9, **kw))
    if roll:
        Mr = Mp @ T(0, 0, h / 2 + .19 * hu) @ R(90, 'Y')
        out.append(lathe([(.03 * hu, -w * .62), (.20 * hu, -w * .60), (.21 * hu, 0), (.20 * hu, w * .60), (.03 * hu, w * .62)], roll, 10, name + '_roll', Mr, angle=50, **kw))
        for x in (-.32, .32): out.append(lathe([(.225 * hu, x * w - .03 * hu), (.225 * hu, x * w + .03 * hu)], 'leather', 10, name + '_rollstrap', Mr, cap0=False, cap1=False, tone=.8))
    if straps:
        for sg in (-1, 1): out.append(strap(rig, (sg * 150, .55), (sg * 28, .20), mat, width=.13, name=name + '_strap', **kw))
    return out

# ------------------------------------------------------------------------------------------------ weapons and tools
# Every weapon is built in a frame M_ whose origin is where the (main) hand grips it and whose local +Z runs along
# the handle toward the business end. Build the frame with frame(point, axis, x=...) from the same point and axis
# given to rig.grip(). Local X is the direction a blade's edge or an axe's head faces.
def shaft(M_, above, below, r=.045, mat='wood', seg=8, name='shaft', cap='trim', **kw):
    """Round handle along local Z from -below to +above (world units), with a butt cap."""
    out = [lathe([(r * .9, -below), (r, -below * .5), (r, above * .5), (r * .9, above)], mat, seg, name, M_, **kw)]
    if cap: out.append(lathe([(0.0, -below - r * 2.2), (r * 1.25, -below - r * .6), (r * 1.3, -below + r * 1.5), (r, -below + r * 1.6)], cap, seg, name + '_cap', M_, cap0=False, cap1=False))
    return out

def _edge_plate(outline, thick, mat, M_, name, bev=None, **kw):
    """Flat blade from an outline [(x, z)] in the local XZ plane, with ground (bevelled) edges."""
    o = prism(outline, thick, mat, M_, name, angle=30, **kw)
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = bev if bev is not None else thick * .46; b.segments = 1; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(60)
    return o

def spear(M_, above=2.7, below=1.3, head=.62, width=.20, mat='wood', blade_mat='steel', trim='trim', r=.042, name='spear', wings=False, **kw):
    """Spear: shaft with a leaf-shaped head. above / below: shaft length either side of the grip (world units)."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft')
    w = width / 2; z0 = above
    prof = [(z0 - .02, -r * .8, r * .8), (z0 + head * .12, -w * .55, w * .55), (z0 + head * .34, -w, w), (z0 + head * .7, -w * .55, w * .55), (z0 + head, -.004, .004)]
    out.append(blade(prof, width * .28, blade_mat, M_, name + '_head', **kw))
    out.append(lathe([(r * 1.25, z0 - .16), (r * 1.4, z0 - .10), (r * 1.2, z0 + .02)], trim, 8, name + '_collar', M_, cap0=False, cap1=False))
    if wings: out.append(prism([(-w * 1.5, z0 - .02), (-w * 1.5, z0 + .05), (w * 1.5, z0 + .05), (w * 1.5, z0 - .02)][::-1], width * .2, blade_mat, M_, name + '_wings'))
    return out

def glaive(M_, above=2.3, below=1.4, head=1.1, width=.34, mat='wood', blade_mat='steel', trim='trim', r=.045, name='glaive', hook=True, barbs=0, **kw):
    """Glaive: a long single-edged blade (edge toward local +X) on a pole. barbs: number of back-spikes."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft'); z0 = above; w = width
    ol = [(-r, z0 - .10), (w * .35, z0 - .02), (w * .78, z0 + head * .22), (w * .86, z0 + head * .55), (w * .50, z0 + head * .86), (-.02, z0 + head),
          (-w * .16, z0 + head * .70), (-w * .12, z0 + head * .30)]
    if hook: ol += [(-w * .62, z0 + head * .30), (-w * .50, z0 + head * .16), (-w * .12, z0 + head * .12)]
    ol += [(-r * 1.1, z0 + .0)]
    out.append(_edge_plate(ol[::-1], width * .16, blade_mat, M_, name + '_blade', **kw))
    for i in range(barbs):
        zz = z0 + head * (.42 + .2 * i)
        out.append(cone(M_ @ T(-w * .12, 0, zz) @ R(-100, 'Y'), width * .07, width * .55, blade_mat, 5, name + '_barb', bend=-.3))
    out.append(lathe([(r * 1.3, z0 - .22), (r * 1.5, z0 - .14), (r * 1.25, z0 - .04)], trim, 8, name + '_collar', M_, cap0=False, cap1=False))
    return out

def scythe(M_, above=2.4, below=1.5, head=1.5, width=.26, mat='wood', blade_mat='steel', trim='trim', r=.045, name='scythe', war=True, **kw):
    """Scythe. war=True: a war scythe (scythe-glaive), the curved blade set in line with the pole and sweeping
    forward toward local +X; war=False: a reaper's scythe with the blade at right angles to the pole."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft'); z0 = above; ol = []; n = 9
    if war:
        outer = []; inner = []
        for i in range(n + 1):
            t = i / n; a = math.radians(-8 + 78 * t); rad = head * 1.05
            cx, cz = rad * (1 - math.cos(a)) * .9, z0 + rad * math.sin(a) * .95
            wv = width * (1 - t) ** .7 + .004
            outer.append((cx - wv * .45, cz + wv * .25)); inner.append((cx + wv * .55, cz - wv * .30))
        ol = outer + inner[::-1]
    else:
        outer = []; inner = []
        for i in range(n + 1):
            t = i / n; x = head * t; zc = z0 + .05 - head * .28 * t * t
            wv = width * (1 - t) ** .6 + .004
            outer.append((x, zc + wv * .5)); inner.append((x, zc - wv * .5))
        ol = [(-r * 1.5, z0 + width * .5)] + outer + inner[::-1] + [(-r * 1.5, z0 - width * .45)]
    out.append(_edge_plate(ol[::-1] if war else ol, width * .2, blade_mat, M_, name + '_blade', **kw))
    out.append(lathe([(r * 1.3, z0 - .24), (r * 1.55, z0 - .14), (r * 1.3, z0 - .02)], trim, 8, name + '_collar', M_, cap0=False, cap1=False))
    return out

def axe(M_, above=.95, below=.42, head=.62, width=.56, mat='wood', blade_mat='steel', trim='trim', r=.045, name='axe', beard=.55, spike=.28, barbs=2, double=False, **kw):
    """Axe: the head's edge faces local +X. head: height of the edge; width: how far the head stands out from the haft;
    beard: how far the lower corner of the edge sweeps down; spike: back-spike length; barbs: teeth on the underside."""
    out = shaft(M_, above, below, r, mat, name=name + '_haft'); z0 = above - head * .34; W = width; h = head
    def side(sg):
        tip = (W * .92, z0 - h * (.42 + beard * .5))
        ol = [(r * .8, z0 + h * .17), (W * .50, z0 + h * .26), (W * .96, z0 + h * .50), (W * 1.06, z0 + h * .22), (W * 1.08, z0 - h * .10), tip]
        back = [(W * .58, z0 - h * .30), (W * .30, z0 - h * .17), (r * .8, z0 - h * .17)]
        pts = [tip] + back
        for i in range(barbs):                                 # teeth along the underside
            t = (i + .5) / max(1, barbs) * .8
            a0 = (tip[0] + (back[0][0] - tip[0]) * t, tip[1] + (back[0][1] - tip[1]) * t)
            a1 = (tip[0] + (back[0][0] - tip[0]) * (t + .22), tip[1] + (back[0][1] - tip[1]) * (t + .22))
            ol += [a0, ((a0[0] + a1[0]) / 2 - W * .03, min(a0[1], a1[1]) - h * .20), a1]
        ol += back
        ol = [(sg * x, z) for x, z in ol]
        return ol[::-1] if sg > 0 else ol
    out.append(_edge_plate(side(1), width * .15, blade_mat, M_, name + '_head', **kw))
    if double: out.append(_edge_plate(side(-1), width * .15, blade_mat, M_, name + '_head2', **kw))
    elif spike: out.append(cone(M_ @ T(-r * .6, 0, z0) @ R(-90, 'Y'), r * 1.5, spike, blade_mat, 6, name + '_spike'))
    out.append(lathe([(r * 1.35, z0 - h * .26), (r * 1.6, z0), (r * 1.35, z0 + h * .24), (r * .2, above + .05)], trim, 8, name + '_eye', M_, cap0=False))
    return out

def staff(M_, above=3.0, below=1.6, r=.05, mat='wood', top='ring', top_mat='trim', top_r=.34, name='staff', knots=3, **kw):
    """Great staff. top: 'ring' (an astrolabe: nested rings on a stem), 'orb', 'crook' or None."""
    out = shaft(M_, above, below, r, mat, name=name + '_shaft', cap='trim')
    for i in range(knots):
        z = -below * .5 + (above + below * .5) * (i + .5) / knots
        out.append(lathe([(r * 1.02, z - .05), (r * 1.4, z), (r * 1.02, z + .05)], mat, 8, name + '_knot', M_, cap0=False, cap1=False, tone=.85))
    z0 = above
    if top == 'ring':
        out.append(lathe([(r * 1.2, z0 - .1), (r * 1.7, z0), (r * .7, z0 + .08)], top_mat, 8, name + '_socket', M_, cap0=False))
        c = M_ @ T(0, 0, z0 + .06 + top_r)
        out.append(torus(c @ R(90, 'X'), top_r, top_r * .11, top_mat, 20, 6, name + '_ring'))
        out.append(torus(c @ R(90, 'X') @ R(62, 'Y'), top_r * .80, top_r * .07, top_mat, 18, 5, name + '_ring2'))
        out.append(torus(c @ R(18, 'Y'), top_r * .62, top_r * .06, top_mat, 16, 5, name + '_ring3'))
        out.append(ball((0, 0, 0), top_r * .20, 'glow', 8, 5, name=name + '_star', M_=c))
    elif top == 'orb':
        out.append(ball((0, 0, z0 + top_r * .8), top_r, top_mat, 12, 8, name=name + '_orb', M_=M_))
    elif top == 'crook':
        pts = [M_ @ V((top_r * (1 - math.cos(a)), 0, z0 + top_r * 1.25 * math.sin(a))) for a in np.linspace(0, math.radians(250), 12)]
        out.append(tube(pts, list(np.linspace(r, r * .45, 12)), mat, 8, name=name + '_crook'))
    return out

def bow(M_, length=2.6, curve=.45, mat='wood', string='cloth', r=.04, name='bow', **kw):
    """Bow held at its middle: limbs along local +-Z, bellied toward local +X (away from the string)."""
    pts = []; rad = []
    for i in range(13):
        t = -1 + 2 * i / 12; pts.append(M_ @ V((curve * (1 - t * t) - curve, 0, t * length / 2))); rad.append((r * (1.15 - .75 * abs(t)), r * (.8 - .35 * abs(t))))
    out = [tube(pts, rad, mat, 6, ref=M_.to_3x3() @ V((1, 0, 0)), name=name, **kw)]
    out.append(tube([pts[0], pts[-1]], .008, string, 4, name=name + '_string'))
    out.append(lathe([(r * 1.3, -.14), (r * 1.4, 0), (r * 1.3, .14)], 'leather', 8, name + '_grip', M_ @ T(0, 0, 0), cap0=False, cap1=False))
    return out

def buckler(M_, r=.42, mat='steel', rim='trim', spikes=0, hook=True, name='buckler', boss=.4, **kw):
    """Small fist shield in the frame M_ (face toward local -Y, origin behind its centre). spikes: thorns round the
    rim; hook: a hooked blade catcher at the top. Not round: it is drawn out to points top and bottom."""
    seg = 16; rows = []
    for q, yy in ((1.0, .0), (.82, -.045), (boss * 1.1, -.075), (boss, -.085), (boss * .7, -.17), (boss * .3, -.22)):
        rows.append([M_ @ V((r * q * math.sin(TAU * k / seg) * (1 - .12 * abs(math.cos(TAU * k / seg))), yy * (r / .42), r * q * math.cos(TAU * k / seg) * (1 + .22 * abs(math.cos(TAU * k / seg)) ** 3))) for k in range(seg)])
    fm = lambda v, u: 1 if v == 0 or v >= 3 else 0
    o = grid(rows, [mat, rim], closed_u=True, cap1=True, name=name, fmat=fm, **kw); fix_normals(o, outward_from=M_ @ V((0, 1, 0))); solid(o, .03, -1)
    out = [o]
    for k in range(spikes):
        a = TAU * (k + .5) / spikes
        out.append(cone(M_ @ T(r * .95 * math.sin(a), -.02, r * 1.05 * math.cos(a)) @ R(-math.degrees(a), 'Y'), .045, .22, rim, 5, name + '_thorn', bend=.2))
    if hook:
        pts = [M_ @ V((r * .1 * math.sin(a * 2), -.03, r * 1.15 + r * .42 * math.sin(a) * 1.0 + 0)) + (M_.to_3x3() @ V((r * .35 * (1 - math.cos(a)), 0, 0))) for a in np.linspace(0, math.radians(200), 8)]
        out.append(tube(pts, list(np.linspace(.05, .012, 8)), mat, 5, name=name + '_hook'))
    return out

def lantern(M_, size=.30, mat='dark', glow='glow', ring=True, name='lantern', **kw):
    """Lantern hanging below the frame's origin (the hand holds its ring at the origin): a cage round a glowing core."""
    s = size; out = []; top = -s * .45
    if ring: out.append(torus(M_ @ T(0, 0, -s * .22) @ R(90, 'X'), s * .2, s * .035, mat, 10, 4, name + '_ring'))
    out.append(lathe([(s * .08, top + s * .12), (s * .5, top - s * .12), (s * .56, top - s * .16), (s * .4, top - s * .2)], mat, 6, name + '_roof', M_, cap0=True, cap1=False, **kw))
    out.append(lathe([(s * .4, top - s * 1.22), (s * .52, top - s * 1.26), (s * .5, top - s * 1.36), (s * .2, top - s * 1.42)], mat, 6, name + '_foot', M_, cap0=False, cap1=True, **kw))
    for k in range(6):
        a = TAU * k / 6; x, y = s * .44 * math.cos(a), s * .44 * math.sin(a)
        out.append(tube([M_ @ V((x, y, top - s * .16)), M_ @ V((x, y, top - s * 1.24))], s * .035, mat, 4, name=name + '_bar'))
    out.append(lathe([(s * .05, top - s * 1.18), (s * .30, top - s * 1.02), (s * .34, top - s * .70), (s * .22, top - s * .34), (s * .04, top - s * .22)], glow, 6, name + '_light', M_, **kw))
    return out

def bell(M_, r=.28, h=.42, mat='trim', clapper='dark', name='bell', handle=None, **kw):
    """Bell hanging below the frame's origin, mouth down. handle: length of a wooden handle above it (a hand bell)."""
    prof = [(r * .16, 0), (r * .42, -h * .10), (r * .56, -h * .34), (r * .64, -h * .62), (r * .84, -h * .86), (r, -h), (r * .93, -h * 1.02), (r * .78, -h * .86), (r * .5, -h * .4)]
    out = [lathe(prof, mat, 14, name, M_, cap0=True, cap1=False, **kw)]
    out.append(ball((0, 0, -h * .96), r * .2, clapper, 6, 4, name=name + '_clapper', M_=M_))
    out.append(tube([M_ @ V((0, 0, -h * .3)), M_ @ V((0, 0, -h * .9))], r * .05, clapper, 4, name=name + '_rod'))
    out.append(torus(M_ @ T(0, 0, r * .12) @ R(90, 'X'), r * .2, r * .06, mat, 8, 4, name + '_loop'))
    if handle: out.append(lathe([(r * .14, r * .1), (r * .17, handle * .5), (r * .15, handle), (r * .22, handle * 1.06), (0.0, handle * 1.14)], 'wood', 8, name + '_handle', M_))
    return out

def chain(pts, r=.03, mat='dark', name='chain', sag=0.0, links=None, **kw):
    """Chain through the given world points, as alternating links."""
    pts = [V(p) for p in pts]; total = sum((b - a).length for a, b in zip(pts, pts[1:])); n = links or max(2, int(total / (r * 3.2)))
    out_ = []; cum = [0.0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + (b - a).length)
    def at(s):
        for i in range(len(pts) - 1):
            if s <= cum[i + 1] + 1e-9:
                f = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i]); return pts[i].lerp(pts[i + 1], f)
        return pts[-1]
    verts = []; faces = []
    for k in range(n):
        a = at(total * k / n) + V((0, 0, -sag * math.sin(math.pi * k / n))); b = at(total * (k + 1) / n) + V((0, 0, -sag * math.sin(math.pi * (k + 1) / n)))
        d = (b - a); L = d.length; d.normalize(); x = d.orthogonal().normalized(); y = d.cross(x)
        if k % 2: x, y = y, -x
        c = (a + b) / 2; i0 = len(verts)
        for q in range(6):
            ang = TAU * q / 6; p = c + d * (math.cos(ang) * L * .62) + x * (math.sin(ang) * r * 1.5)
            verts += [p + y * r * .45, p - y * r * .45]
        for q in range(6):
            a0, a1 = i0 + 2 * q, i0 + 2 * ((q + 1) % 6); faces.append((a0, a1, a1 + 1, a0 + 1))
    return obj(name, verts, faces, mat, angle=60, **kw)

def flail(M_, above=.9, below=.4, chain_len=.7, ball_r=.24, spikes=10, mat='wood', metal='dark', spike_mat='steel', name='flail', swing=(.8, 0, -.5), **kw):
    """Flail: haft, chain and spiked ball. swing: local direction the chain hangs or flies in."""
    out = shaft(M_, above, below, .05, mat, name=name + '_haft')
    a = M_ @ V((0, 0, above)); d = (M_.to_3x3() @ V(swing)).normalized(); b = a + d * chain_len
    out.append(chain([a, a.lerp(b, .5) + V((0, 0, -.05)), b], .035, metal, name + '_chain'))
    c = b + d * ball_r * .8
    out.append(ball(c, ball_r, metal, 10, 7, name=name + '_ball'))
    rnd = random.Random(3)
    for k in range(spikes):
        z = 1 - 2 * (k + .5) / spikes; rr = math.sqrt(1 - z * z); ph = k * 2.399963
        n = V((rr * math.cos(ph), rr * math.sin(ph), z))
        out.append(cone(frame(c + n * ball_r * .88, n), ball_r * .22, ball_r * .7, spike_mat, 5, name + '_spike'))
    return out
