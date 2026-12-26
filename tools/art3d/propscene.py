"""A group picture of the delivered models, to judge them together. NOT the game: a flat mock of its map.

  /opt/homebrew/bin/blender -b -P tools/art3d/propscene.py -- map                       -> tools/art3d/_preview/_scene-map.png
  /opt/homebrew/bin/blender -b -P tools/art3d/propscene.py -- map look=3 dist=58        one province from nearer (1..6, 0 = the Sunwell)
  /opt/homebrew/bin/blender -b -P tools/art3d/propscene.py -- map look=6 lm=1 dist=30   that province's landmark from near
  /opt/homebrew/bin/blender -b -P tools/art3d/propscene.py -- hamlet                    the "signs of life" models as a small village
  options:  size=1600x1000  samples=48  out=NAME  pitch=DEGREES

map: the Sunwell's ring in the middle, the six provinces round it as flat wedges in the colours of the game's ground
(js/world/terrain.js), each with its landmark where and how the game turns it (front away from the middle, scale 0.86),
its seats (scale 1.25) and its scatter in roughly the game's numbers and sizes (js/world/props.js as of 25 Dec 22:51,
including the tints the game gives rocks and ruins). The camera and the light are the game's first view: field of view
34 degrees, 120 away, about 41 degrees up, the sun low in the west-south-west. Models that do not exist yet are skipped.
What it cannot show: the real terrain (hills, cliffs, the lake's shore), the mist, bloom, and the game's own shading.
"""
import os, sys, math, random, tempfile, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import propkit
from propkit import *

A = sys.argv[sys.argv.index('--') + 1:]; OPT = dict(x.split('=') for x in A if '=' in x); A = [x for x in A if '=' not in x]
WHAT = A[0] if A else 'map'
W, Hh = (int(v) for v in OPT.get('size', '1600x1000').split('x')); SAMPLES = int(OPT.get('samples', 48))
rad = math.radians
GROUND = {0: '#473f4e', 1: '#c8b38f', 2: '#4d4648', 3: '#74904f', 4: '#4c683b', 5: '#5c7949', 6: '#ece8de'}      # terrain.js: sunwell, sand, ash, grass, moss, spGrass, salt
RADIUS = {'tree-orchard': 1.5, 'tree-dusk': 1.1, 'tree-dead': .7, 'tree-ember': .7, 'bush': .9, 'reed': .4, 'rock': 1., 'crystal': .9, 'spire': 3., 'salt': .8, 'basalt': 1.2, 'bones': 3.6,
          'ruin-arch': 2.9, 'ruin-column': 2.3, 'ruin-wall': 3., 'standing-stone': 1.9}                             # props.js
SEATS = [(22.5, -10.5), (22.5, 10.5), (34, -15), (34, 15), (40.5, -8)]                                              # land.js
axis = lambda i: -90 + 60 * (i - 1)
def at(r, deg): return (r * math.cos(rad(deg)), -r * math.sin(rad(deg)))            # the game's (x, z) on the ground -> Blender (x, y): south is -Y

bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
TEMPL = {}; SKIPPED = set()
def variants(base):
    names = [base] if os.path.exists(os.path.join(OUT, base + '.glb')) else [base + '-' + c for c in 'abcde' if os.path.exists(os.path.join(OUT, base + '-' + c + '.glb'))]
    if not names: SKIPPED.add(base)
    return names
def template(name):
    if name not in TEMPL:
        before = set(S.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, name + '.glb')); bpy.context.view_layer.update()
        new = [o for o in S.objects if o not in before]; TEMPL[name] = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH']
        for o in new: bpy.data.objects.remove(o)
    return TEMPL[name]
COUNT = {}
def put(name, x, y, rot=0., scale=1., z=0., tint=None):
    for data, M in template(name):
        o = bpy.data.objects.new(name, data); S.collection.objects.link(o)
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(scale, 4) @ M
        if tint: c = np.array(lin(tint)) * .55 + .45; o.color = (c[0], c[1], c[2], 1.)       # as the game: the tint, 45 % of the way to white
    COUNT[name] = COUNT.get(name, 0) + 1

def flat(verts, faces, color, rough=1., z=0., name='ground'):
    m = bpy.data.meshes.new(name); m.from_pydata([(x, y, z) for x, y in verts], [], faces)
    mt = bpy.data.materials.new('_' + name); mt.use_nodes = True; b = next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*lin(color), 1); b.inputs['Roughness'].default_value = rough; m.materials.append(mt)
    o = bpy.data.objects.new(name, m); S.collection.objects.link(o); return o
def wedge(a0, a1, r0, r1, color, z=0., n=24, **kw):
    if r0: v = [at(r, lerp(a0, a1, i / n)) for i in range(n + 1) for r in (r0, r1)]; f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
    else: v = [(0., 0.)] + [at(r1, lerp(a0, a1, i / n)) for i in range(n + 1)]; f = [(0, i + 2, i + 1) for i in range(n)]
    return flat(v, f, color, z=z, **kw)

taken = []
def free(x, y, r, gap=.8): return all(math.hypot(t[0] - x, t[1] - y) >= (t[2] + r) * gap for t in taken)
def sow(rnd, base, prov, count, s=(.85, 1.2), r=(16.5, 50.), cluster=0, spread=4., gap=.8, tint=None, ok=None, tries=60):
    names = variants(base); made = 0; last = None
    if not names: return 0
    for _ in range(count * tries):
        if made >= count: break
        x, y = at(math.sqrt(r[0] ** 2 + rnd.random() * (r[1] ** 2 - r[0] ** 2)), axis(prov) + (rnd.random() - .5) * 56)
        if cluster and made % cluster and last: x, y = last[0] + (rnd.random() - .5) * spread, last[1] + (rnd.random() - .5) * spread
        sc = rnd.uniform(*s); rr = RADIUS[base] * sc
        q = math.hypot(x, y); da = abs((math.degrees(math.atan2(-y, x)) - axis(prov) + 180) % 360 - 180)
        if q < 16.5 or q > 52 or da > 28.5 or (ok and not ok(x, y)) or not free(x, y, rr, gap): continue
        put(rnd.choice(names), x, y, rnd.uniform(0, TAU), sc, -.06 * sc, tint); taken.append((x, y, rr))
        if not cluster or made % cluster == 0: last = (x, y)
        made += 1
    return made

def the_map():
    rnd = random.Random(20261225)
    flat([(-400, -400), (400, -400), (400, 400), (-400, 400)], [(0, 1, 2, 3)], '#15131c', z=-.05, name='umbra')
    wedge(0, 360, 0, 16.5, GROUND[0], n=48)
    for i in range(1, 7): wedge(axis(i) - 30, axis(i) + 30, 16.5, 54, GROUND[i])
    put('sunwell-ring', 0, 0, 0, 1, -.01); taken.append((0, 0, 16.2))
    lm = {}
    for i, nm in enumerate(['glasswaste', 'cinderreach', 'orchards', 'hollowmere', 'spires', 'saltgrave'], 1):
        for r_, da in SEATS:
            x, y = at(r_, axis(i) + da); put('site', x, y, 0, 1.25, .02); taken.append((x, y, 3.4))
        x, y = at(36.5, axis(i) + (9 if i != 4 else 4)); lm[i] = (x, y); taken.append((x, y, 5.4))
        if os.path.exists(os.path.join(OUT, 'lm-' + nm + '.glb')): put('lm-' + nm, x, y, math.atan2(x, -y), .86, -.05 - (1.8 if i == 4 else 0))
    lx, ly = lm[4]; lake = lambda x, y: math.hypot(x - lx, (y - ly) * 1.25)                # Hollowmere's lake, as a pond round the bell tower
    v = [(lx + 10.5 * math.cos(t / 40 * TAU) * (1 + .1 * math.sin(3 * t / 40 * TAU)), ly + 8.4 * math.sin(t / 40 * TAU)) for t in range(40)]
    flat(v, [tuple(range(40))], '#12333a', rough=.15, z=.03, name='water')
    dryland = lambda x, y: lake(x, y) > 12.5
    old = dict(gap=1.1, s=(.85, 1.2), tries=300)                                             # what an older people left behind
    r2 = random.Random(4242)
    sow(r2, 'bones', 6, 4, s=(.9, 1.3), gap=1., tries=400)
    sow(r2, 'ruin-column', 3, 4, **old); sow(r2, 'ruin-wall', 3, 2, **old); sow(r2, 'ruin-arch', 3, 1, **old)
    sow(r2, 'ruin-wall', 4, 2, ok=dryland, **old); sow(r2, 'ruin-column', 4, 2, ok=dryland, **old); sow(r2, 'standing-stone', 4, 2, ok=dryland, **old)
    sow(r2, 'standing-stone', 5, 5, **old); sow(r2, 'ruin-arch', 5, 1, **old)
    sow(r2, 'standing-stone', 6, 3, tint='#e6dfd2', **old); sow(r2, 'ruin-column', 6, 2, tint='#e6dfd2', **old)
    sow(r2, 'standing-stone', 1, 3, tint='#bcd3e0', **old); sow(r2, 'ruin-arch', 1, 1, tint='#bcd3e0', **old)
    sow(r2, 'ruin-wall', 2, 2, tint='#5a5052', **old); sow(r2, 'ruin-column', 2, 2, tint='#5a5052', **old)
    # 1 Glasswaste
    sow(rnd, 'crystal', 1, 90, s=(.45, 1.3), cluster=4, spread=4.5, gap=.55); sow(rnd, 'crystal', 1, 24, s=(1., 2.6), r=(44, 52), cluster=3, spread=5, gap=.6)
    sow(rnd, 'rock', 1, 26, s=(.6, 1.5), tint='#9fc0d0'); sow(rnd, 'tree-dead', 1, 10, s=(.6, .9))
    # 2 Cinderreach
    sow(rnd, 'basalt', 2, 44, s=(.6, 1.3), cluster=3, spread=4, gap=.6); sow(rnd, 'basalt', 2, 10, s=(1., 1.9), r=(44, 52), cluster=3, spread=5, gap=.6)
    sow(rnd, 'tree-ember', 2, 60, s=(.55, .9)); sow(rnd, 'rock', 2, 50, s=(.6, 2.2), tint='#3a3436')
    # 3 The Pale Orchards: rows
    names = variants('tree-orchard'); a0 = rad(axis(3)); ux, uz = math.cos(a0), math.sin(a0); vx, vz = -uz, ux
    for i in range(11):
        for j in range(-8, 9):
            gx = ux * (18.5 + i * 3.) + vx * (j * 3.4 + (i % 2) * 1.7) + (rnd.random() - .5) * 1.1; gz = uz * (18.5 + i * 3.) + vz * (j * 3.4 + (i % 2) * 1.7) + (rnd.random() - .5) * 1.1
            sc = .52 + rnd.random() * .28; x, y = gx, -gz; q = math.hypot(x, y); da = abs((math.degrees(math.atan2(gz, gx)) - axis(3) + 180) % 360 - 180)
            if not names or q < 17.5 or q > 50 or da > 27 or rnd.random() < .1 or not free(x, y, 1.5 * sc, .8): continue
            put(rnd.choice(names), x, y, rnd.uniform(0, TAU), sc, -.06 * sc); taken.append((x, y, 1.5 * sc))
    sow(rnd, 'bush', 3, 70, s=(.6, 1.)); sow(rnd, 'rock', 3, 16, s=(.5, 1.1), tint='#b8ad98'); sow(rnd, 'tree-dusk', 3, 36, s=(.45, .75), r=(44, 52))
    # 4 Hollowmere
    sow(rnd, 'reed', 4, 200, s=(.7, 1.3), gap=.45, ok=lambda x, y: 9.6 < lake(x, y) < 12.2, tries=200)
    sow(rnd, 'tree-dead', 4, 26, s=(.6, 1.), ok=lambda x, y: 9. < lake(x, y) < 14.); sow(rnd, 'tree-dusk', 4, 70, s=(.45, .8), ok=dryland)
    sow(rnd, 'bush', 4, 50, s=(.6, 1.), ok=dryland); sow(rnd, 'rock', 4, 14, s=(.5, 1.2), tint='#55574a', ok=dryland)
    # 5 Vigil Spires
    sow(rnd, 'spire', 5, 12, s=(.6, 1.1), gap=1.); sow(rnd, 'tree-dusk', 5, 330, s=(.42, .82), gap=.62); sow(rnd, 'rock', 5, 40, s=(.6, 1.9), tint='#6d6878'); sow(rnd, 'bush', 5, 40, s=(.6, 1.))
    # 6 Saltgrave
    sow(rnd, 'salt', 6, 80, s=(.5, 1.5), cluster=3, spread=3.5, gap=.6); sow(rnd, 'salt', 6, 24, s=(1., 2.4), r=(44, 52), cluster=3, spread=5, gap=.6)
    sow(rnd, 'rock', 6, 24, s=(.5, 1.6), tint='#d8d2c6'); sow(rnd, 'tree-dead', 6, 10, s=(.6, .9))
    # the Umbra: a few stacks out in the dark, feet below the land
    for k in range(9):
        x, y = at(rnd.uniform(62, 80), rnd.uniform(-175, -5)); nm = variants('spire')
        if nm: put(rnd.choice(nm), x, y, rnd.uniform(0, TAU), rnd.uniform(.7, 1.6), -rnd.uniform(5, 10))
    look = int(OPT.get('look', -1))
    if look < 0: return (0., -4., 2.), float(OPT.get('dist', 120))
    x, y = lm[look] if 'lm' in OPT else at(33, axis(look)) if look else (0., 0.); return (x, y, 3. if 'lm' in OPT else 2.), float(OPT.get('dist', 58))

def the_hamlet():
    """The built props together, at scale 1, with trees at the game's size: is it one village?"""
    rnd = random.Random(7)
    flat([(-400, -400), (400, -400), (400, 400), (-400, 400)], [(0, 1, 2, 3)], GROUND[3], name='grass')
    def one(name, x, y, deg=0., sc=1., **kw):
        if os.path.exists(os.path.join(OUT, name + '.glb')): put(name, x, y, rad(deg), sc, **kw); taken.append((x, y, 2.2 * sc))
        else: SKIPPED.add(name)
    one('hut-a', -8, 5, 25); one('hut-b', 0, 8.5, -8); one('hut-c', 8.5, 4.5, -38); one('well', 0, -.5, 15)
    one('lantern-post', -4.2, -2.6, 200); one('lantern-post', 4.6, -3.2, -20); one('shrine-small', 11.5, -6, -25)
    for k in range(3): one('fence', -16.5 + 3.98 * k, -6.4 - .42 * k, -6)
    for k in range(2): one('fence', 14.2 + .3 * k, 3. + 3.98 * k, 86)
    one('tent-a', -13.5, -12, 30); one('tent-b', -7.5, -14.5, -25); one('brazier', -10.5, -10.2); one('brazier', 8.2, -1.2)
    one('ruin-arch-a', 17, 11, -20); one('standing-stone-b', -17, 9, 10); one('ruin-column-b', 16, -12, 40)
    for base, n, s in (('tree-orchard', 26, (.55, .8)), ('bush', 16, (.6, 1.)), ('rock', 8, (.5, 1.1))):
        names = variants(base)
        for k in range(n if names else 0):
            for _ in range(40):
                x, y = rnd.uniform(-24, 24), rnd.uniform(-18, 22); sc = rnd.uniform(*s)
                if free(x, y, RADIUS[base] * sc, 1.) and (base != 'tree-orchard' or (y > -4 and (abs(x) > 12 or y > 12))):
                    put(rnd.choice(names), x, y, rnd.uniform(0, TAU), sc, tint='#b8ad98' if base == 'rock' else None); taken.append((x, y, RADIUS[base] * sc)); break
    return (0., -1., 1.5), float(OPT.get('dist', 52))

t0 = time.time(); target, dist = the_hamlet() if WHAT == 'hamlet' else the_map()
# materials: the game culls back faces (except leaf, blossom, reed) and multiplies by the instance's tint
for m in bpy.data.materials:
    if not m.node_tree or m.name.startswith('_'): continue
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); o_ = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not b or not o_ or not o_.inputs[0].links: continue
    inp = b.inputs['Base Color']; oi = nt.nodes.new('ShaderNodeObjectInfo'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.
    if inp.links: nt.links.new(inp.links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = inp.default_value
    nt.links.new(oi.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], inp)
    if m.name.split('.')[0] in TWO_SIDED: continue
    src = o_.inputs[0].links[0].from_socket; mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ge = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(ge.outputs['Backfacing'], mix.inputs[0]); nt.links.new(src, mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o_.inputs[0])
# render settings, world and lights: the same as propkit.preview (the game's first Dusk)
S.render.engine = 'CYCLES'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    S.cycles.device = 'GPU'
except Exception: S.cycles.device = 'CPU'
S.cycles.samples = SAMPLES; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .03; S.cycles.use_denoising = True
S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 1; S.cycles.glossy_bounces = 2; S.cycles.sample_clamp_indirect = 4; S.cycles.transparent_max_bounces = 12
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = W, Hh, 100
S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.color_depth = '32'; S.view_settings.view_transform = 'Standard'
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
hgt = 64; h_ = np.sin((np.arange(hgt) + .5) / hgt * math.pi - math.pi / 2)[:, None]
top, mid, hor = (np.array(lin(c)) for c in (SKY['top'], SKY['mid'], SKY['hor']))
c = hor + (mid - hor) * smooth(-.03, .22, h_); c = c + (top - c) * smooth(.15, .75, h_); c = c + (hor * .12 - c) * smooth(0., -.12, h_)
hemi = (np.array(lin(SKY['ground'])) * (1 - smooth(-.25, .25, h_)) + np.array(lin(SKY['sky'])) * smooth(-.25, .25, h_)) * SKY['power'] / math.pi
env = np.concatenate([np.repeat((c * SKY['env'] + hemi)[:, None, :], 2 * hgt, 1), np.ones((hgt, 2 * hgt, 1))], -1)
ei = bpy.data.images.new('env', 2 * hgt, hgt, alpha=False, float_buffer=True); ei.pixels.foreach_set(env.astype(np.float32).ravel())
ep = os.path.join(tempfile.gettempdir(), 'solgrave-env-%d.exr' % os.getpid()); ei.file_format = 'OPEN_EXR'; ei.filepath_raw = ep; ei.save(); bpy.data.images.remove(ei)
ei = bpy.data.images.load(ep)
if 'Non-Color' in [x.identifier for x in type(ei.colorspace_settings).bl_rna.properties['name'].enum_items]: ei.colorspace_settings.name = 'Non-Color'
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tex = nt.nodes.new('ShaderNodeTexEnvironment'); tex.image = ei
lp = nt.nodes.new('ShaderNodeLightPath'); cm = nt.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'
nt.links.new(lp.outputs['Is Camera Ray'], cm.inputs[0]); nt.links.new(tex.outputs[0], cm.inputs[6]); cm.inputs[7].default_value = (.03, .028, .05, 1)
nt.links.new(cm.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.; nt.links.new(bg.outputs[0], out.inputs[0])
def sun(direction, power, color, angle):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = color; l.angle = angle
    ob = bpy.data.objects.new('s', l); S.collection.objects.link(ob); ob.matrix_world = Vector(direction).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); return ob
se, sa = rad(SUN['elev']), rad(SUN['az']); sun((math.sin(sa) * math.cos(se), -math.cos(sa) * math.cos(se), -math.sin(se)), SUN['power'], lin(SUN['color']), .03)
fe, fa = rad(FILL['elev']), rad(FILL['az']); sun((math.sin(fa) * math.cos(fe), -math.cos(fa) * math.cos(fe), -math.sin(fe)), FILL['power'], lin(FILL['color']), .5)
# the game's camera (js/world/view.js, world.js): field of view 34 degrees, pitch following the distance
pitch = rad(float(OPT['pitch'])) if 'pitch' in OPT else rad(lerp(29, 45, float(smooth(24, 170, dist))))
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); S.collection.objects.link(cam); S.camera = cam
cd.sensor_fit = 'VERTICAL'; cd.angle_y = rad(34); cd.clip_start = .5; cd.clip_end = 5000
d = Vector((0, -math.cos(pitch), math.sin(pitch))); cam.matrix_world = Matrix.Translation(Vector(target) + d * dist) @ (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
tmp = os.path.join(tempfile.gettempdir(), 'solgrave-scene-%d.exr' % os.getpid()); S.render.filepath = tmp; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(tmp); px = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); os.remove(tmp); os.remove(ep)
img = propkit._tone(px.reshape(Hh, W, 4)[::-1, :, :3].astype(float))
name = OPT.get('out', WHAT + ('-%s' % OPT['look'] if 'look' in OPT else '')); path = os.path.join(PREVIEW, '_scene-%s.png' % name); save_png(path, img)
print('PLACED ' + '  '.join('%s %d' % kv for kv in sorted(COUNT.items())), flush=True)
if SKIPPED: print('SKIPPED (no file yet): ' + ' '.join(sorted(SKIPPED)), flush=True)
print('SCENE %s (%.0fs)' % (path, time.time() - t0), flush=True)
