"""Solgrave's own things for the film's shots: the game's real figure models, the dark stage they stand on, the
dying sun's ring behind them, drifting embers, walls of the project's real source text, and the music's own
frequencies as bars.

Everything here shows real files of the game: the .glb models in assets/models exactly as the game loads them
(their painted colours are the `Color` attribute the build scripts stored), text pictures made by text.py from
lines read out of the real scripts and logs, and numbers computed from the real sound files.
"""
import math
import os
import random
import subprocess

import bmesh
import bpy
import numpy as np

from studio import *  # noqa: F401,F403
import film

ROOT = film.ROOT
MODELS = os.path.join(ROOT, 'assets', 'models')
UNIT = .045                     # one game unit in metres: a Champion (7 units) stands 31 cm tall, like a statuette
HEIGHT = {'vael-champion': 6.14, 'morrow-champion': 7.28, 'thorne-champion': 7.0, 'ilex-champion': 7.26, 'solar-colossus': 8.72,
          'pyre-wyrm': 6.23, 'glass-seraph': 6.39, 'umbral-stag': 6.15, 'eclipse-moth': 5.61, 'cinder-hound': 3.23,
          'vael-blade': 5.27, 'morrow-blade': 5.22, 'thorne-blade': 5.04, 'ilex-blade': 5.43}


def span():
    """The first and the last moment of this shot, in seconds from its first beat."""
    return times()[0], times()[-1]


# ── the figures ──────────────────────────────────────────────────────────────
def model_path(name):
    for sub in ('units', 'eidolons'):
        p = os.path.join(MODELS, sub, name + '.glb')
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def figure(name, tint=None, at=(0, 0, 0), turn=0., scale=UNIT):
    """A figure of the game, from its real model file, standing on z = 0 and facing -y. A creature's white `house`
    material is tinted to a house colour, as the game does when a house summons it. Returns its root (an empty);
    root['meshes'] names its mesh objects."""
    before = set(bpy.data.objects)
    mats = set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=model_path(name))
    root = empty(name, at, turn)
    root.scale = (scale,) * 3
    new = [o for o in bpy.data.objects if o not in before and o is not root]
    for o in new:
        if o.parent is None:
            o.parent = root
    root['meshes'] = [o.name for o in new if o.type == 'MESH']
    for m in set(bpy.data.materials) - mats:
        if tint and m.name.split('.')[0] == 'house':
            b = m.node_tree.nodes['Principled BSDF']
            sh = Shader(m)
            inp = b.inputs['Base Color']
            src = inp.links[0].from_socket if inp.is_linked else inp.default_value[:]
            sh.set(inp, sh.mix(1., src, (*colour(tint), 1), 'MULTIPLY'))
    return root


def height(name):
    return HEIGHT[name] * UNIT


def dress(root, mat):
    """Gives every part of a figure one material (its clay, or its wires) in place of its paint."""
    for n in root['meshes']:
        o = bpy.data.objects[n]
        for slot in o.material_slots:
            slot.material = mat


def clay(col='b9b3aa'):
    return material('clay', col, .62)


def wires(col='8fe9d2', dark=(.004, .005, .010), size=1.15):
    """A mesh shown as its triangles: glowing edges on a dark body."""
    m = bpy.data.materials.new('wires')
    sh = Shader(m)
    m.node_tree.nodes.remove(sh.bsdf(m))
    edge = sh.node('ShaderNodeWireframe', {'Size': size}, use_pixel_size=True).outputs[0]
    sh.output(sh.node('ShaderNodeEmission', {'Color': sh.mix(edge, (*dark, 1), (*colour(col), 1)), 'Strength': 1.4}).outputs[0])
    return m


# ── the stage ────────────────────────────────────────────────────────────────
STAGE = {}


def stage(col='07060d', floor_col='0b0a11', rough=.3):
    """The dark the figures stand in: the faintest violet instead of black, and a floor that mirrors a little."""
    world(col, 1.)
    STAGE['floor'] = plate('floor', 30., 30., 0., material('floor', floor_col, rough, Specular_IOR_Level=.6), at=(0, 0, 0))
    return STAGE['floor']


def only(lamp, objects, state='EXCLUDE'):
    """Light linking: this lamp leaves these objects out (EXCLUDE), or lights nothing but them (INCLUDE)."""
    c = bpy.data.collections.new(lamp.name + ' lights')
    for o in objects:
        c.objects.link(o)
    lamp.light_linking.receiver_collection = c
    for co in c.collection_objects:
        co.light_linking.link_state = state
    return lamp


def falloff(name, col, strength, inner=0., outer=1., power=2., clear=False):
    """Light only, fading from the middle of the object (inner … outer in its own units) to nothing.
    clear: what is behind it shows through (otherwise it is black where it does not shine)."""
    m = bpy.data.materials.new(name)
    sh = Shader(m)
    m.node_tree.nodes.remove(sh.bsdf(m))
    d = sh.vec('LENGTH', sh.coords('Object'))
    k = sh.math('POWER', sh.remap(d, inner, outer, 1., 0., smooth=True), power)
    level = sh.node('ShaderNodeValue', name='on', label='on')
    level.outputs[0].default_value = 1.
    shine = sh.node('ShaderNodeEmission', {'Color': (*colour(col), 1), 'Strength': sh.mul(sh.mul(k, strength), level.outputs[0])}).outputs[0]
    if clear:
        both = sh.node('ShaderNodeAddShader')
        m.node_tree.links.new(shine, both.inputs[0])
        m.node_tree.links.new(sh.node('ShaderNodeBsdfTransparent').outputs[0], both.inputs[1])
        shine = both.outputs[0]
    sh.output(shine)
    return m


def flat_light(name, col, strength):
    m = bpy.data.materials.new(name)
    sh = Shader(m)
    m.node_tree.nodes.remove(sh.bsdf(m))
    level = sh.node('ShaderNodeValue', name='on', label='on')
    level.outputs[0].default_value = 1.
    sh.output(sh.node('ShaderNodeEmission', {'Color': (*colour(col), 1), 'Strength': sh.mul(level.outputs[0], strength)}).outputs[0])
    return m


def disc(name, radius, mat, at, inner=0., seg=128):
    """A flat disc (or a ring, with inner > 0) standing upright, facing -y."""
    bm = bmesh.new()
    outer = [bm.verts.new((radius * math.cos(2 * math.pi * i / seg), 0, radius * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    if inner > 0:
        ins = [bm.verts.new((inner * math.cos(2 * math.pi * i / seg), 0, inner * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((outer[i], outer[j], ins[j], ins[i]))
    else:
        bm.faces.new(outer)
    o = mesh_object(name, bm, mat, None, at, smooth=False)
    o.visible_shadow = False
    return o


def dusk(at=(0, 3.3, .45), radius=4.5, level=1., col='4a2a8c'):
    """The dusk far behind everything: a wide, faint violet glow, so the dark is never flat black."""
    return disc('dusk', radius, falloff('dusk', col, .30 * level, 0., radius, 2.4), at)


def dying_sun(col, at=(0, 1.7, .22), radius=.34, level=1., ring=2.6, glow=.05, thin=.955):
    """The game's eclipsed sun as a backdrop: a thin bright ring around a dark disc, a soft corona outside it and
    the dusk behind. Returns the ring and the corona, whose brightness is on(material)."""
    ringo = disc('sun ring', radius, flat_light('ring', col, ring * level), at, inner=radius * thin)
    corona = disc('sun corona', radius * 3.4, falloff('corona', col, glow * level, radius * .9, radius * 3.4, 3.), (at[0], at[1] + .02, at[2]),
                  inner=radius * .9)
    disc('sun dark', radius * .96, flat_light('dark of the sun', '05030b', 1.), (at[0], at[1] + .01, at[2]))
    dusk((at[0], at[1] + 1.6, at[2] + .2), level=level)
    return ringo, corona


def embers(col, count=46, box=((-.55, -.5, .02), (.55, .9, .62)), rise=.05, seed=1, strength=9., size=(.0006, .0016), warm='ffc978'):
    """Small sparks drifting slowly upward through the shot, most of them out of focus."""
    rnd = random.Random(seed)
    mats = [glow(c, strength) for c in (col, warm, warm)]
    t0, t1 = span()
    for i in range(count):
        p = [rnd.uniform(box[0][k], box[1][k]) for k in range(3)]
        o = sphere('ember', rnd.uniform(*size), mats[i % 3], at=p, seg=8)
        o.visible_shadow = False
        up = rise * rnd.uniform(.5, 1.6)
        side = rnd.uniform(-.012, .012)
        keys(o, 'location', [(t0, p), (t1, (p[0] + side, p[1], p[2] + up))], ease='linear')


def spot(name, at, target, power, col=4600, cone=34., soft=.035, blend=.6):
    o = light(name, at, target, power, col, soft, kind='SPOT', cone=cone)
    o.data.spot_blend = blend
    return o


def spotlight(H, col, side=-1., key=300., rim=1., at=(0, 0, 0), sheen=1.):
    """The light of a painted miniature under a spotlight: one warm spot from above and the front, two narrow
    lights from behind in the house's colour for the edges (they leave the floor alone: seen from the front it
    would mirror them as a white glare), a soft sheen of the same colour on the floor, a cool whisper of fill,
    and two long white cards that only the metal sees."""
    x, y, z = at
    floor = [STAGE['floor']] if 'floor' in STAGE else []
    spot('key', (x + .55 * side, y - .85, 1.00), (x, y, H * .5), key, 4700, 34.)
    for name, px, py, pz, power in (('rim one', -.52, .46, 1.15, 22.), ('rim two', .58, .40, 1.25, 30.)):
        only(light(name, (x + px, y + py, H * pz), (x, y, H * .62), power * rim, col, .07, .55, spread=75.), floor)
    if floor and sheen:
        only(light('sheen', (x - .25 * side, y + 1.25, .42), (x, y + .1, 0), 9. * sheen, col, 1.1, .35), floor, 'INCLUDE')
    light('top', (x + .04, y + .28, H + .55), (x, y, H * .85), 10., 6500, .28, spread=90.)
    light('fill', (x - .95 * side, y - .75, .28), (x, y, H * .5), 3., 8000, 1.1)
    for px in (-1.1, 1.1):
        card = light('card', (x + px, y - .35, .55), (x, y, H * .5), 24., 6000, .5, 1.6)
        card.visible_diffuse = False


# ── real text and real sound ─────────────────────────────────────────────────
def text(name):
    """A text picture made by text.py (build/text/NAME.png)."""
    return os.path.join(BUILD, 'text', name + '.png')


def wall(name, picture, width, at, turn=0., level=1., tilt=0.):
    """A picture standing upright as light only (text glowing in the dark), facing -y. Its brightness is on(material)."""
    img = bpy.data.images.load(picture)
    w, h = img.size
    m = bpy.data.materials.new(name)
    sh = Shader(m)
    m.node_tree.nodes.remove(sh.bsdf(m))
    tex = sh.node('ShaderNodeTexImage', interpolation='Cubic', extension='CLIP')
    tex.image = img
    lvl = sh.node('ShaderNodeValue', name='on', label='on')
    lvl.outputs[0].default_value = 1.
    emit = sh.node('ShaderNodeEmission', {'Color': tex.outputs['Color'], 'Strength': sh.mul(lvl.outputs[0], level)}).outputs[0]
    clear = sh.node('ShaderNodeBsdfTransparent').outputs[0]
    mixed = sh.node('ShaderNodeMixShader', {0: tex.outputs['Alpha']})
    m.node_tree.links.new(clear, mixed.inputs[1])
    m.node_tree.links.new(emit, mixed.inputs[2])
    sh.output(mixed.outputs[0])
    o = plate(name, width, width * h / w, 0., m, at=at)
    o.rotation_euler = (r(90 + tilt), 0, r(turn))
    o.visible_shadow = False
    return o


def music_at(seconds):
    """(file, seconds into it) of the piece of the game's music that plays at this moment of the film."""
    for name, src, at, length, *_ in film.MUSIC:
        if at <= seconds < at + length:
            return os.path.join(ROOT, 'assets', 'audio', name + '.mp3'), src + seconds - at
    return None, 0.


def spectrum(name, bands=44, low=55., high=7000., size=8192, rate=48000):
    """How loud each band of frequencies of the film's music is at every picture of a shot: [picture][band], 0…1.
    Read from the real sound file that plays under the shot."""
    ts = [film.seconds(name, t) for t in times()]
    path, start = music_at(max(ts[0], 0.))
    if not path:
        return np.zeros((len(ts), bands))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-ss', '%.3f' % max(0., start - 1.), '-t', '%.3f' % (ts[-1] - ts[0] + 3.), '-i', path,
                          '-f', 'f32le', '-ac', '1', '-ar', str(rate), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<f4')
    offset = min(start, 1.)
    edges = np.geomspace(low, high, bands + 1)
    freqs = np.fft.rfftfreq(size, 1 / rate)
    win = np.hanning(size)
    out = np.zeros((len(ts), bands))
    for i, t in enumerate(ts):
        k = int((offset + t - ts[0]) * rate)
        seg = x[max(0, k - size // 2):max(0, k - size // 2) + size]
        if seg.size < size:
            seg = np.pad(seg, (0, size - seg.size))
        power = np.abs(np.fft.rfft(seg * win)) ** 2
        for b in range(bands):
            sel = (freqs >= edges[b]) & (freqs < edges[b + 1])
            out[i, b] = power[sel].mean() if sel.any() else np.interp((edges[b] * edges[b + 1]) ** .5, freqs, power)
    db = 10 * np.log10(out + 1e-12) + np.linspace(0, 14, bands)          # tilt: high notes are quieter but count as much
    top = np.percentile(db, 99.5)
    level = np.clip((db - (top - 38.)) / 38., 0., 1.) ** 1.4
    for i in range(1, len(ts)):                                           # falls slower than it rises
        level[i] = np.maximum(level[i], level[i - 1] * .86)
    return level
