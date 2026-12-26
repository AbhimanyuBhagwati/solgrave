"""Blender: the real knight, stopped after each stage of its own script, turning on its base.

    blender -b -P stages.py -- probe                      one small picture of every stage (to look at), with timings
    blender -b -P stages.py -- turn STAGES N WxH [A-B]    N pictures a turn of each stage (only pictures A to B if given)
    blender -b -P stages.py -- rays WxH                   the kit's own 32 rays for chosen corners, and three stills

The stages stand, pose, body, armour and full are made by running tools/art3d/fig_vael_blade.py (unchanged, read from
where it is) up to a line, and drawing the scene with the kit's own quick-look settings (Workbench, material colours).
paint and final load the finished model file assets/models/units/vael-blade.glb through the kit's own preview scene:
paint shows only the stored light and shadow (as the kit's render_paint does), final is the figure as painted.
The gold bones of stand and pose are drawn here from the joints the kit computed (rig.J): they are a picture of the
skeleton, which the kit itself keeps only as numbers.

Nothing in the project is changed: this file writes only to build/turn/ beside it, and never calls the kit's finish().
"""
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ART = os.path.join(ROOT, 'tools', 'art3d')
GLB = os.path.join(ROOT, 'assets', 'models', 'units', 'vael-blade.glb')
OUT = os.path.join(HERE, 'build', 'turn')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
sys.argv.append('quick')                                   # the knight's script: never finish(), never export
sys.path.insert(0, ART)

import bpy                                                 # noqa: E402
import numpy as np                                         # noqa: E402
from bpy_extras.object_utils import world_to_camera_view   # noqa: E402
from mathutils import Matrix, Vector as V                  # noqa: E402
import figkit                                              # noqa: E402

SCRIPT = os.path.join(ART, 'fig_vael_blade.py')
SRC = open(SCRIPT).read().split('\n')
CUTS = [('stand', 9, 'rig = Rig('), ('pose', 18, "rig.arm('L'"), ('body', 20, 'parts = body('), ('armour', 34, 'crest_disc('), ('full', 51, 'kite_shield(')]
for _, n, words in CUTS:
    assert SRC[n - 1].startswith(words), 'the knight\'s script has changed at line %d: %s' % (n, SRC[n - 1])
NS = {'__file__': SCRIPT, '__name__': 'stage'}
EL = 11.0                                                  # the camera's height above the horizon, degrees
AZ0 = -38.0                                                # where the turn begins: the kit's three-quarter view


def run(a, b):
    """Runs lines a to b of the knight's script (whole statements), exactly as written."""
    exec(compile('\n' * (a - 1) + '\n'.join(SRC[a - 1:b]), SCRIPT, 'exec'), NS)


def workbench():
    """The kit's quick-look settings (figkit.quicklook), with a clear background."""
    s = bpy.context.scene
    s.render.engine = 'BLENDER_WORKBENCH'
    sh = s.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_shadows = False; sh.show_object_outline = False
    s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.compression = 20


def camera(az, el, target, span, w, h, lens=85):
    """The kit's camera (figkit._shot), without rendering."""
    s = bpy.context.scene
    cam = s.camera
    if cam is None:
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); s.collection.objects.link(cam); s.camera = cam
    cam.data.lens = lens; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_end = 500
    dist = span / 2 / math.tan(math.atan(12 / lens))
    a, e = math.radians(az), math.radians(el)
    d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.matrix_world = Matrix.Translation(V(target) + d * dist) @ (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    return cam


def shot(path, az, w, h, el=EL):
    cam = camera(az, el, FRAME['target'], FRAME['span'], w, h)
    for o, m in LIGHTS:                                    # the lamps turn with the camera: a figure turning on a table
        if o.name in bpy.data.objects:
            o.matrix_world = Matrix.Rotation(math.radians(az), 4, 'Z') @ m
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return cam


# one frame for every stage, so the pictures lie exactly on each other: fitted to the finished figure
FRAME = dict(target=(0, 0, 2.75), span=6.6)


def bones(rig):
    """A picture of the skeleton: a gold stick for every bone and a pale ball at every joint the kit computed."""
    made = []
    J, hu = rig.J, rig.hu
    gold = bpy.data.materials.new('viz_bone'); gold.diffuse_color = (*figkit.lin(figkit._hex('#f0b23c')), 1)
    pale = bpy.data.materials.new('viz_joint'); pale.diffuse_color = (*figkit.lin(figkit._hex('#fff4d6')), 1)

    def stick(a, b, r0=.060, r1=.036):
        o = figkit.tube([V(a), V(b)], [r0, r1], 'trim', seg=10, name='viz_stick'); o.data.materials[0] = gold; made.append(o)

    def joint(p, r=.085):
        o = figkit.ball(V(p), r, 'trim', seg=14, rings=8, name='viz_joint'); o.data.materials[0] = pale; made.append(o)

    for chain in (['pelvis', 'waist', 'chest', 'neck', 'head'], ['neck', 'shoulder_L', 'elbow_L', 'wrist_L'], ['neck', 'shoulder_R', 'elbow_R', 'wrist_R'],
                  ['pelvis', 'hip_L', 'knee_L', 'ankle_L'], ['pelvis', 'hip_R', 'knee_R', 'ankle_R']):
        for a, b in zip(chain, chain[1:]):
            stick(J[a], J[b])
    for name in J:
        if name != 'top':
            joint(J[name])
    for s in 'LR':
        f = rig.footspec[s]
        toe = f['ball'] + f['fwd'] * (.55 * f['len'])
        stick(J['ankle_' + s], f['ball'], .05, .034); stick(f['ball'], toe, .034, .026); joint(f['ball'], .055)
        hand = rig.F['hand_' + s] @ V((0, 0, -rig.p['hand'] * hu * rig.hands * .8))
        stick(J['wrist_' + s], hand, .045, .026)
    # the head: one head unit tall, from the chin to the top
    top, head = J['top'], J['head']
    mid = head + (top - head) * .42
    o = figkit.ball((0, 0, 0), 1.0, 'trim', seg=18, rings=10, scale=(.36 * hu, .42 * hu, .50 * hu), name='viz_head',
                    M_=Matrix.Translation(mid) @ rig.F['head'].to_3x3().to_4x4())
    o.data.materials[0] = pale; made.append(o)
    return made


def build(upto, each=None):
    """Runs the knight's script stage by stage up to `upto`; calls each(stage) after every stage."""
    LIGHTS.clear()
    a = 1
    viz = []
    for name, b, _ in CUTS:
        run(a, b)
        a = b + 1
        for o in viz:
            bpy.data.objects.remove(o)
        viz = bones(NS['rig']) if name in ('stand', 'pose') else []
        if each:
            workbench()
            each(name)
        if name == upto:
            break
    for o in viz:
        bpy.data.objects.remove(o)
    return NS['rig']


LIGHTS = []                                                # the lamps of the preview scene, as the kit placed them


def model(stage, engine='eevee', samples=64):
    """The finished model file in the kit's own preview scene (its lamps and sky), without the ground under it.
    paint: only the stored light and shadow, flat (the same picture as the kit's render_paint, drawn faster).
    final: the figure as painted: EEVEE for the many pictures of a turn, Cycles for a still."""
    lo, hi = figkit._preview_scene(GLB)
    s = bpy.context.scene
    for o in list(s.objects):
        if o.name == 'ground':
            bpy.data.objects.remove(o)
    if stage == 'paint':
        workbench()
        sh = s.display.shading; sh.light = 'FLAT'; sh.color_type = 'VERTEX'; sh.show_cavity = False
    elif engine == 'eevee':
        s.render.engine = 'BLENDER_EEVEE'
        s.eevee.taa_render_samples = 48
    else:
        figkit._cycles(samples)
    s.render.image_settings.compression = 20
    LIGHTS[:] = [(o, o.matrix_world.copy()) for o in s.objects if o.type == 'LIGHT']
    return lo, hi


def angle(i, n):
    return AZ0 + 360.0 * i / n


def turn(stages, n, w, h, a=0, b=None):
    b = n - 1 if b is None else b
    todo = lambda st: [i for i in range(a, b + 1) if not os.path.exists(os.path.join(OUT, st, '%04d.png' % i))]

    def draw(st):
        if st not in stages:
            return
        os.makedirs(os.path.join(OUT, st), exist_ok=True)
        t0 = time.time(); frames = todo(st)
        for k, i in enumerate(frames):
            shot(os.path.join(OUT, st, '%04d.png' % i), angle(i, n), w, h)
            if k % 20 == 0:
                print('TURN %s %d of %d  %.1fs' % (st, k + 1, len(frames), time.time() - t0), flush=True)
        print('TURN %s done: %d pictures in %.1fs' % (st, len(frames), time.time() - t0), flush=True)

    made = [c[0] for c in CUTS]
    if any(st in made for st in stages):
        build(max((st for st in stages if st in made), key=made.index), draw)
    for st in ('paint', 'final'):
        if st in stages:
            model(st)
            draw(st)
    meta_path = os.path.join(OUT, 'meta.json')
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    meta.update(n=n, size=[w, h], az0=AZ0, el=EL, target=FRAME['target'], span=FRAME['span'])
    json.dump(meta, open(meta_path, 'w'), indent=1)


def probe():
    os.makedirs(os.path.join(OUT, 'probe'), exist_ok=True)
    w, h = 400, 500
    info = {}

    def draw(st):
        t0 = time.time()
        for az in (AZ0, 0, 148):
            shot(os.path.join(OUT, 'probe', '%s_%d.png' % (st, az)), az, w, h)
        info[st] = round((time.time() - t0) / 3, 2)
        if st == 'stand':
            rig = NS['rig']
            cam = camera(0, EL, FRAME['target'], FRAME['span'], w, h)
            ys = [world_to_camera_view(bpy.context.scene, cam, V((0, 0, rig.ground + k * rig.hu)))[1] for k in range(9)]
            info['ruler'] = dict(hu=rig.hu, ground=rig.ground, height=rig.H, y=[round(1 - y, 4) for y in ys],
                                 top=round(1 - world_to_camera_view(bpy.context.scene, cam, V((0, 0, rig.ground + 7.5 * rig.hu)))[1], 4))

    rig = build('full', draw)
    pts = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in bpy.context.scene.objects if o.type == 'MESH'])
    info['bounds'] = dict(lo=pts.min(0).round(3).tolist(), hi=pts.max(0).round(3).tolist(), radius=float(np.hypot(pts[:, 0], pts[:, 1]).max().round(3)))
    info['tris'] = int(figkit.tri_count())
    for st in ('paint', 'final'):
        lo, hi = model(st)
        t0 = time.time()
        for az in (AZ0, 0, 148):
            shot(os.path.join(OUT, 'probe', '%s_%d.png' % (st, az)), az, w, h)
        info[st] = round((time.time() - t0) / 3, 2)
        info['glb_' + st] = dict(lo=np.asarray(lo).round(3).tolist(), hi=np.asarray(hi).round(3).tolist())
    json.dump(info, open(os.path.join(OUT, 'probe', 'info.json'), 'w'), indent=1)
    print('PROBE', json.dumps(info), flush=True)


def rays(w, h, az=AZ0, el=14.0):
    """The kit's own rays (figkit.paint, same numbers) for corners of the finished, joined mesh, seen from one camera.
    Writes build/turn/rays.json and three stills that lie on each other: rays_full.png, rays_paint.png, rays_final.png."""
    from mathutils.bvhtree import BVHTree
    build('full')
    workbench()
    cam = shot(os.path.join(OUT, 'rays_full.png'), az, w, h, el)
    campos = cam.matrix_world.translation.copy()
    # join as figkit.finish does (in memory only: nothing is exported)
    keep = []
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        if figkit._prep(o): keep.append(o)
        else: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in keep: o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    bpy.ops.object.join()
    fig = keep[0]; me = fig.data
    z = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', z); zmin = float(z.reshape(-1, 3)[:, 2].min())
    if abs(zmin) > 1e-4: me.transform(Matrix.Translation((0, 0, -zmin)))
    me.update()
    n = len(me.vertices); dist = figkit.KINDS['blade']['ao']; count = 32
    ao = figkit.paint(fig, dist=dist)                      # the kit's own paint: its light and shadow for every corner
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    nr = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3).astype(np.float64)
    polys = [tuple(p.vertices) for p in me.polygons]
    g = 60.0; ground = 0.0
    bv = [tuple(c) for c in co] + [(-g, -g, ground - 1e-3), (g, -g, ground - 1e-3), (g, g, ground - 1e-3), (-g, g, ground - 1e-3)]
    bvh = BVHTree.FromPolygons(bv, polys + [(n, n + 1, n + 2, n + 3)], all_triangles=False, epsilon=0.0)
    a_ = np.where(np.abs(nr[:, 0:1]) > .9, np.array([[0, 1, 0]]), np.array([[1, 0, 0]]))
    t = np.cross(nr, a_); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = np.cross(nr, t)
    k = np.arange(count); u1 = (k + .5) / count; r = np.sqrt(u1); zz = np.sqrt(1 - u1)
    phase = np.random.default_rng(3).random(n) * math.tau
    scene = bpy.context.scene

    def project(p):
        x, y, _ = world_to_camera_view(scene, cam, V(p))
        return [round(float(x), 5), round(float(1 - y), 5)]

    def cast(i):
        ph = phase[i] + k * 2.399963229728653
        d = np.outer(r * np.cos(ph), t[i]) + np.outer(r * np.sin(ph), b[i]) + np.outer(zz, nr[i])
        oi = (co[i] + nr[i] * 0.012).tolist(); out = []; occ = 0.0
        for dk in d.tolist():
            hit = bvh.ray_cast(oi, dk, dist)
            if hit[0] is not None:
                occ += 1.0 - (hit[3] / dist) ** 1.5
                out.append(project(hit[0]) + [1, round(hit[3] / dist, 3)])
            else:
                out.append(project(V(oi) + V(dk) * dist) + [0, 1.0])
        return out, 1.0 - occ / count

    # corners the camera sees: facing it, and nothing between
    to_cam = campos - V((0, 0, 0))
    seen = []
    for i in range(n):
        v = V(co[i]); d = (campos - v); L = d.length; d.normalize()
        if V(nr[i]).dot(d) < .35:
            continue
        if bvh.ray_cast(v + V(nr[i]) * .02, d, L)[0] is None:
            seen.append(i)
    seen = np.array(seen)
    # a spread of the corners it sees, from the darkest to the lightest, with the rays of each
    picks = []
    rnd = np.random.default_rng(11)
    for i in rnd.permutation(seen):
        if not .45 < co[i][2] < 5.0:
            continue
        p = project(co[i])
        if any(math.hypot(p[0] - q['p'][0], p[1] - q['p'][1]) < .022 for q in picks):
            continue
        rr, value = cast(int(i))
        picks.append(dict(i=int(i), p=p, z=round(float(co[i][2]), 3), ao=round(float(ao[i]), 3), mine=round(value, 3),
                          blocked=sum(x[2] for x in rr), reach=round(float(np.mean([x[3] for x in rr])), 3), rays=rr))
        if len(picks) == 400:
            break
    json.dump(dict(size=[w, h], az=az, el=el, dist=dist, count=count, corners=n, picks=picks), open(os.path.join(OUT, 'rays.json'), 'w'))
    print('RAYS %d corners seen, %d kept' % (len(seen), len(picks)), flush=True)
    for st in ('paint', 'final'):
        model(st, engine='cycles', samples=96)
        shot(os.path.join(OUT, 'rays_%s.png' % st), az, w, h, el)
    print('RAYS done', flush=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    size = lambda v: tuple(int(x) for x in v.split('x'))
    if ARGS[:1] == ['probe']:
        probe()
    elif ARGS[:1] == ['turn']:
        w, h = size(ARGS[3])
        a, b = (int(x) for x in ARGS[4].split('-')) if len(ARGS) > 4 else (0, None)
        turn(ARGS[1].split(','), int(ARGS[2]), w, h, a, b)
    elif ARGS[:1] == ['rays']:
        rays(*size(ARGS[1]))
    else:
        raise SystemExit(__doc__)
