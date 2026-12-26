"""Saltgrave's landmark (`lm-saltgrave`): a colossal skull and ribs crusted in salt, a tomb door in the brow.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_lm_saltgrave.py -- lm-saltgrave        (add  dry  to try it)

A giant died sitting here and the salt took it. Its backbone still stands at the back, the ribs curving forward
round the place where the skull fell and lies looking up. Somebody later cut a terrace into the brow of the skull and
built a door there, sealed in bronze with the black sun; light leaks from its seam. Salt lies on everything that
faces the sky, creeps up from the ground and hangs from the ribs.
The front is -Y. The skull is made as one solid (unions and cuts of simple shapes) in its own space: X to its left
cheek... its own right, -Y its face, Z its crown, the edge of the upper jaw on Z=0; then it is laid in place by SK.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

MR = 4.85                                              # the salt mound's radius
SK = T(0, -1.4, -.03) @ R(-16, 'X')                     # where the skull lies: its face turned up a little
BARE = (.56, .45, .32)                                 # bare old bone, as a tint of the pale bone material; salt is the untinted colour

def rim(a):
    """The mound's edge at angle a (radians): lobes of crust, between 4.2 and MR."""
    return MR - .65 * (.5 + .5 * math.sin(a * 3 + 1.3) * math.cos(a * 5 - .4)) ** 1.5 - .1 * (.5 + .5 * math.sin(a * 11))

def mound_z(x, y):
    r = math.hypot(x, y); e = rim(math.atan2(y, x))
    if r >= e: return 0.
    n = float(fbm3(np.array([[x * .5, y * .5, 0.]]), 3, 3)[0])
    h = 1.05 * (1 - float(smooth(1.5, e, r * (1 + .12 * n))))
    hq = math.floor(h / .21 + .5) * .21                                    # terraces of crust
    return max(lerp(h, hq, .78), 0.) * min(1., (e - r) / .3)

def mound(rnd):
    radii = [0., 1.0, 1.9, 2.6, 3.15, 3.6, 3.95, 4.25, 4.5, 4.7, MR]; n = 34; V, F = [(0, 0, mound_z(0, 0))], []
    for j in range(1, len(radii)):
        for k in range(n):
            a = TAU * (k + (.5 if j % 2 else 0) + rnd.uniform(-.22, .22)) / n; last = j == len(radii) - 1
            r = rim(a) if last else radii[j] * rim(a) / MR * (1 + rnd.uniform(-.03, .03))
            V.append((r * math.cos(a), r * math.sin(a), 0. if last else mound_z(r * math.cos(a), r * math.sin(a))))
    for k in range(n): F.append((0, 1 + k, 1 + (k + 1) % n))
    for j in range(1, len(radii) - 1):
        A = 1 + (j - 1) * n; B = A + n
        for k in range(n):
            k2 = (k + 1) % n
            if j % 2: F += [(A + k, B + k2, A + k2), (A + k, B + k, B + k2)] if True else []
            else: F += [(A + k, B + k, A + k2), (A + k2, B + k, B + k2)]
    return mesh(V, F, 'salt', 'flat', name='mound')

# ---------------------------------------------------------------- tools
def solid(c, r, sub=3, p=2., turn=None, mat=None, name='solid'):
    """A closed ball with radii r at c (p > 2 makes it boxier), bare unless mat is given: the skull's clay."""
    o = ico(1., mat, sub, name=name); co = get_co(o)
    if p != 2.: co = co / ((np.abs(co) ** p).sum(1, keepdims=True) ** (1. / p))
    co = co * np.asarray(r, float)
    if turn is not None: co = co @ np.array(turn.to_3x3()).T
    set_co(o, co + np.asarray(c, float)); return o

def prism(outline, y0, y1, shrink=1., about=(0., 0.)):
    """A bare closed prism: an outline in X and Z pushed from y0 to y1, scaled by `shrink` about a point at the far end."""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in outline]; n = len(a)
    b = [bm.verts.new((about[0] + (x - about[0]) * shrink, y1, about[1] + (z - about[1]) * shrink)) for x, z in outline]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return from_bm(bm, None, name='prism')

def carve(o, tool, op='DIFFERENCE'):
    """Cut `tool` out of the part (or 'UNION': add it); the tool is used up."""
    m = o.modifiers.new('carve', 'BOOLEAN'); m.operation = op; m.object = tool; m.solver = 'MANIFOLD'      # 'EXACT' loses the whole skull at the second eye
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    keep = [m for m in me.materials if m is not None]
    if len(keep) != len(me.materials):                                     # the bare tool leaves an empty material slot behind
        idx = [keep.index(m) if m is not None else 0 for m in me.materials]
        for q in me.polygons: q.material_index = idx[q.material_index]
        me.materials.clear()
        for m in keep: me.materials.append(m)
    o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old); bpy.data.objects.remove(tool, do_unlink=True)
    return o

def sweep(pts, wid, hgt, mat, up=(0, 0, 1), seg=6, shade='smooth', name='sweep', **style):
    """A bar through pts with an oval section: `wid` across and `hgt` along `up` (half sizes; numbers or one per point,
    0 at the last point ends it in a tip)."""
    pts = [Vector(p) for p in pts]; n = len(pts); up = Vector(up).normalized(); rings = []
    W = list(wid) if hasattr(wid, '__len__') else [wid] * n; Hh = list(hgt) if hasattr(hgt, '__len__') else [hgt] * n
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); u = up - d * up.dot(d)
        u = u.normalized() if u.length > 1e-4 else d.orthogonal().normalized(); s = u.cross(d)
        if W[i] <= 1e-6: rings.append([tuple(p)])
        else: rings.append([tuple(p + s * (W[i] * math.cos(TAU * k / seg)) + u * (Hh[i] * math.sin(TAU * k / seg))) for k in range(seg)])
    return loft(rings, mat, shade, cap=(True, True), name=name, **style)

def world(o):
    Mw = np.array(o.matrix_world); co = get_co(o) @ Mw[:3, :3].T + Mw[:3, 3]
    n = np.empty(len(co) * 3, np.float32); o.data.vertex_normals.foreach_get('vector', n)
    return co, unit(n.reshape(-1, 3).astype(float) @ Mw[:3, :3].T)

def salted(o, amount=1., lift=0.):
    """Paint a bone part: bare bone is the pale material tinted down to tan; salt (untinted) lies on what faces up
    and creeps up from the ground."""
    co, nr = world(o); ns = fbm3(co * .85, 3, 7); g = np.array([mound_z(x, y) for x, y in co[:, :2]])
    up = smooth(.30, .78, nr[:, 2] + .40 * ns); low = 1 - smooth(.15, 1.15 + lift, co[:, 2] - g + .45 * ns)
    s = np.clip(np.maximum(up * .92, low), 0, 1)[:, None] * amount
    set_tint(o, np.array(BARE)[None, :] * (1 - s) + s); return o

def hollow(o, test):
    """Faces for which test(centre, normal) holds become `dark`: the depth of a hole."""
    me = o.data; me.materials.append(Mat('dark')); k = len(me.materials) - 1
    for p in me.polygons:
        if test(p.center, p.normal): p.material_index = k

# ---------------------------------------------------------------- the skull
EYE = [((sx * .98, -2.5, 2.08), (.66, 1.15, .56)) for sx in (-1, 1)]
BREACH = ((-.95, 2.3, 4.25), (.8, .7, .85))
NOSE = [(0, 1.98), (.2, 1.6), (.42, 1.16), (.37, .94), (.14, .85), (0, .97), (-.14, .85), (-.37, .94), (-.42, 1.16), (-.2, 1.6)]

def skull(rnd):
    s = solid((0, 0, 0), (2.1, 2.8, 2.0), 4, p=2.45, mat='bone', name='skull'); co = get_co(s)
    co[:, 0] *= lerp(.84, 1.0, smooth(-2.4, 1.0, co[:, 1]))                # narrower at the forehead
    co[:, 2] = np.where(co[:, 2] < -1.25, -1.25 + (co[:, 2] + 1.25) * .45, co[:, 2])   # a flattish base
    set_co(s, co + np.array([0, .3, 3.3]))
    f = solid((0, 0, 0), (1.45, 1.0, 1.6), 3, p=3.0); co = get_co(f)       # the face: cheeks down to the upper jaw
    co[:, 0] *= lerp(.70, 1., smooth(-1.5, .5, co[:, 2])); co[:, 1] -= .14 * (1 - smooth(-1.6, .4, co[:, 2]))
    set_co(f, co + np.array([0, -1.72, 1.55])); carve(s, f, 'UNION')
    for sx in (-1, 1):
        carve(s, solid((sx * 1.56, -1.62, 1.6), (.52, .74, .44), 2), 'UNION')                                   # cheekbone
        carve(s, sweep([(sx * 1.7, -1.3, 1.58), (sx * 2.02, -.55, 1.64), (sx * 2.04, .2, 1.78), (sx * 1.3, 1.1, 2.1)], .15, .27, None), 'UNION')
        carve(s, sweep([(sx * .40, -2.58, 2.60), (sx * 1.0, -2.66, 2.86), (sx * 1.6, -2.32, 2.76), (sx * 1.98, -1.72, 2.38), (sx * 1.98, -1.25, 1.95)],
                       (.30, .34, .30, .24, .2), (.30, .33, .29, .25, .22), None, seg=8), 'UNION')                # brow ridge
    for sx, (c, r) in zip((-1, 1), EYE): carve(s, solid(c, r, 3, turn=R(9 * sx, 'Y')))
    carve(s, prism(NOSE, -3.4, -1.85, .62, (0, 1.35)))
    for sx in (-1, 1): carve(s, solid((sx * 2.22, -.5, 2.62), (.55, .9, .62), 2))                                 # temples
    b = ico(1., None, 2, jitter=.2, seed=4); set_co(b, get_co(b) * np.array(BREACH[1]) + np.array(BREACH[0])); carve(s, b)
    s.matrix_world = SK; apply(s)
    # the terrace cut into the brow, and the door at its back
    co = get_co(s); tree = BVHTree.FromPolygons(co.tolist(), [list(p.vertices) for p in s.data.polygons])
    zf = (SK @ Vector((0, -2.6, 2.84))).z; yb = tree.ray_cast((0, -9, zf + .02), (0, 1, 0), 20)[0].y; yw = yb + .74
    carve(s, box(1.72, yw - yb + 1.5, 3.2, None, M=T(0, (yb - 1.5 + yw) / 2, zf)))
    Si = SK.inverted(); R3 = Si.to_3x3()
    def test(c, n):
        p = Si @ c; d = R3 @ n
        for cc, rr in EYE + [BREACH]:
            q = Vector(((p.x - cc[0]) / rr[0], (p.y - cc[1]) / rr[1], (p.z - cc[2]) / rr[2]))
            if q.length < 1.3 and d.dot(Vector(cc) - p) > 0 and (p.y > -2.3 if cc is not BREACH[0] else q.length < 1.25 and p.y < 2.75): return True
        return abs(p.x) < .47 and .8 < p.z < 2.02 and -2.45 < p.y < -1.8
    hollow(s, test); salted(s)
    co = get_co(s); tree = BVHTree.FromPolygons(co.tolist(), [list(p.vertices) for p in s.data.polygons])
    for guide, seed in (([(0, -1.75, 5.2), (0, -.8, 5.6), (0, .5, 5.7), (-.25, 1.6, 5.4), (-.6, 2.1, 5.0)], 1),
                        ([(-2.0, -.55, 3.7), (-1.3, -.7, 5.0), (0, -.8, 5.6), (1.3, -.7, 5.0), (2.0, -.55, 3.7)], 2),
                        ([(1.5, -2.5, 3.05), (1.7, -2.0, 3.7), (1.45, -1.7, 4.4), (1.65, -1.0, 4.8)], 3),
                        ([(-1.3, 2.6, 3.9), (-1.7, 2.3, 3.2), (-1.5, 2.5, 2.6)], 4)):
        crack(tree, [SK @ Vector(g) for g in guide], seed)
    # teeth
    for i in range(13):
        if i in (3, 9): continue
        a = math.radians(198 + 12 * i); fang = i in (4, 8); front = 4 < i < 8
        w = .34 if front else .29; h = .95 if fang else (.74 if front else .62)
        M = SK @ T(1.0 * math.cos(a), -1.5 + 1.22 * math.sin(a), .1) @ R(math.degrees(a) + 90) @ R(180, 'X') @ R(rnd.uniform(-5, 5), 'Y')
        salted(cut(apply(box(w, .34, h, 'bone', taper=.4 if fang else .72, M=M, shade='flat')), (0, 0, 0), (0, 0, -1)), lift=-.3)   # buried from the ground down
    door(yb, yw, zf)
    return s

def crack(tree, guide, seed, width=.035, zig=.08):
    """A dark hairline lying on a surface (given as a BVH tree) along the guide points."""
    rnd = random.Random(seed); pts = []
    for a, b in zip(guide, guide[1:]):
        for i in range(4): pts.append(a.lerp(b, i / 4))
    pts.append(guide[-1]); n = len(pts); V, F = [], []
    for i, p in enumerate(pts):
        loc, nor, _, _ = tree.find_nearest(p); t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); side = nor.cross(t).normalized()
        c = loc + nor * .022 + side * (rnd.uniform(-zig, zig) if 0 < i < n - 1 else 0); w = width * (.25 if i in (0, n - 1) else rnd.uniform(.6, 1.2))
        V += [tuple(c - side * w), tuple(c + side * w)]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    return mesh(V, F, 'dark', 'flat', name='crack', occlude=False, ao=0., edge=0.)

def door(yb, yw, zf):
    """The terrace floor, the frame, the bronze leaf with its black sun, the lit seam. yw: the wall's plane."""
    dk = 'stone_dark'
    box(1.92, yw - yb + .44, .15, dk, bevel=.03, M=T(0, (yb - .34 + yw + .1) / 2, zf - .1))
    for sx in (-1, 1):
        box(.3, .5, 1.32, dk, bevel=.035, taper=.93, M=T(sx * .63, yw - .16, zf + .04))
        box(.26, .3, .2, dk, bevel=.03, M=T(sx * .62, yb - .16, zf - .29))
    box(1.94, .64, .36, dk, bevel=.04, M=T(0, yw - .16, zf + 1.35)); box(1.5, .5, .16, dk, bevel=.03, M=T(0, yw - .12, zf + 1.71))
    box(.98, .12, 1.32, 'bronze', M=T(0, yw - .05, zf + .04))
    C = T(0, yw - .11, zf + .74) @ R(90, 'X')
    lathe([(0, 0), (.31, 0), (.31, .05), (0, .05)], 'trim', 14, M=C); lathe([(0, .04), (.215, .04), (.215, .085), (0, .085)], 'dark', 12, M=C)
    for z0, h in ((.09, .32), (1.07, .25)): box(.045, .03, h, 'glow', M=T(0, yw - .125, zf + z0))
    for i in range(7):                                                      # a small half sun on the lintel
        a = -60 + i * 20; box(.07, .05, .26 if i % 2 else .18, 'trim', taper=.3, M=T(0, yw - .42, zf + 1.87) @ R(a, 'Y'))

# ---------------------------------------------------------------- the backbone and the ribs
VZ = lambda i: .55 + .78 * i
def spine_y(z):
    t = (z - .2) / 10.6; return 3.42 + .27 * math.sin(math.pi * min(t, 1.)) - .85 * t * t

def backbone(rnd):
    pts = []
    for i in range(16):
        z = VZ(i); neck = i >= 14; r = lerp(.62, .45, i / 13) * (.8 if neck else 1.); p = Vector((0, spine_y(z) - (.22 * (i - 13) ** 2 if neck else 0), z - (.1 * (i - 13) if neck else 0)))
        d = Vector((0, spine_y(z + .3) - spine_y(z - .3) - (.5 if neck else 0), .6)).normalized(); M = aim(p, d); pts.append(p)
        v = lathe([(0, -.3), (r * .96, -.3), (r, -.22), (r * .8, 0), (r, .22), (r * .96, .3), (0, .3)], 'bone', 8, sy=.86, M=M, name='vertebra')
        if i == 15: cut(v, (0, 0, .12), (.5, .2, 1))
        salted(v)
        salted(box(.2, .26, r * 1.5, 'bone', taper=.45, M=M @ T(0, r * .62, 0) @ R(-116, 'X'), shade='flat'))
        for sx in (-1, 1): salted(box(.24, .22, r * .95, 'bone', taper=.6, M=M @ T(sx * r * .6, r * .3, 0) @ R(sx * 78, 'Y'), shade='flat'))
    salted(tube([p + Vector((0, 0, -.4)) for p in pts[:1]] + pts, .27, 'bone', 6, name='cord'), amount=.5)

RIB = dict(b=(3.25, 3.2, 2.95, 2.55, 1.95), w=(4.2, 4.3, 4.1, 3.55, 2.8), tip=(-1.3, -1.1, -.5, .4, 1.25), drop=(1.3, 1.4, 1.3, 1.1, .8))
def rib_path(side, k, stop=1., n=13):
    zk = VZ(3 + 2 * k); b = RIB['b'][k]; w = RIB['w'][k]; yc = spine_y(zk) - b; fe = math.asin(max(-1., (RIB['tip'][k] - yc) / b)); pts = []
    for i in range(n + 1):
        u = i / n * stop; f = math.pi / 2 - u * (math.pi / 2 - fe); q = 1 - .11 * float(smooth(.68, 1., u))
        pts.append(Vector((side * w * math.cos(f) * q, yc + b * math.sin(f) * q, zk - RIB['drop'][k] * u ** 1.25 + .3 * math.sin(math.pi * min(u * 3, 1.)))))
    return pts

def ribs(rnd):
    drips = []
    for k in range(5):
        for side in (-1, 1):
            stop = {(1, 3): .46, (-1, 4): .3, (-1, 1): .8}.get((side, k), 1.); pts = rib_path(side, k, stop); n = len(pts) - 1
            wid = [lerp(.22, .13, i / n * stop) for i in range(n + 1)]; hgt = [lerp(.38, .2, i / n * stop) * (1 + .18 * math.sin(math.pi * i / n * stop)) for i in range(n + 1)]
            if stop == 1.: wid[-1] = 0; wid[-2] *= .7; hgt[-2] *= .7
            salted(sweep(pts, wid, hgt, 'bone', name='rib'))
            for i in range(3, n, 2):
                if rnd.random() < .62: drips.append((pts[i] + Vector((0, 0, -hgt[i] * .7)), rnd.uniform(.3, .95), rnd.uniform(.07, .11)))
    return drips

def lm_saltgrave():
    rnd = begin('lm-saltgrave')
    palette('bone', '#efe8dc'); recipe('bone', mottle=.07, ground=.0, edge=.26)
    palette('salt', '#f0f2f5'); recipe('salt', strata=.07, top=.12, shadow=(.78, .86, 1.), light=(1., 1., 1.))
    mound(rnd); skull(rnd); backbone(rnd); drips = ribs(rnd)
    # salt: what hangs from the ribs and the brow, pillars round the rim, drifts against the bones
    for sx in (-1, 1):
        for (x, y, z) in ((1.0, -2.66, 2.56), (1.55, -2.34, 2.5), (1.95, -1.0, 1.42), (2.03, -.2, 1.5)):
            drips.append((SK @ Vector((sx * x, y, z)), rnd.uniform(.25, .55), .08))
    tubes([([p, p - Vector((0, 0, L))], [r, 0], 5) for p, L, r in drips], 'salt', shade='flat', name='drips')
    for a0, n, big in ((204, 4, 1.9), (236, 3, 1.2), (304, 3, 1.3), (337, 4, 2.3), (12, 3, 1.5), (168, 3, 1.7), (52, 4, 2.6), (128, 4, 2.2), (90, 3, 1.4)):
        for i in range(n):
            a = math.radians(a0 + rnd.uniform(-10, 10)); r = rnd.uniform(3.7, 4.55); x, y = r * math.cos(a), r * math.sin(a)
            h = big * (1. if i == 0 else rnd.uniform(.35, .75)); rr = rnd.uniform(.26, .4) * (1.15 if i == 0 else .9); z0 = max(mound_z(x, y) - .12, .0)
            lathe([(0, 0), (rr, 0), (rr * rnd.uniform(.8, .95), h * .35), (rr * rnd.uniform(.6, .8), h * .7), (rr * rnd.uniform(.3, .48), h * .94), (0, h)], 'salt', 6,
                  shade='flat', phase=rnd.random(), rough=.13, seed=rnd.randrange(999), M=T(x, y, z0) @ R(rnd.uniform(0, 360)),
                  tint=(rnd.uniform(.9, 1.), rnd.uniform(.88, .97), rnd.uniform(.86, .96)))
    for i, (x, y, rr) in enumerate(((-2.3, -3.3, .7), (2.4, -3.2, .75), (-2.75, -1.2, .8), (2.8, -1.4, .7), (-2.3, 1.3, .8), (2.2, 1.5, .75), (0, 2.95, .8), (-.9, 4.1, .6), (.9, 4.0, .65))):
        clump((x, y, max(mound_z(x, y) + rr * .12, rr * .32)), (rr, rr * .9, rr * .55), 'salt', seed=50 + i, sub=2, lump=.34, flat=.6, shade='flat')
    return finish()

if __name__ == '__main__': run({'lm-saltgrave': lm_saltgrave})
