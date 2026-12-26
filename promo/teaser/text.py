"""Pictures of real text for the shots: lines read out of the project's real scripts and logs, set in a
typewriter face, to stand behind a figure as a wall of its own source code or to fill a glass panel.

    blender -b --factory-startup -P text.py        → build/text/figure-script.png, synth-script.png, terminal.png

Nothing here is written by hand: every line is read from the file named beside it, and a line that the file
does not hold stops the script.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402

OUT = os.path.join(HERE, 'build', 'text')
MONO = os.path.join(bpy.utils.system_resource('DATAFILES', path='fonts'), 'DejaVuSansMono.woff2')
DIM, PLAIN, GOLD = '6d6791', 'c4bde2', 'f0b23c'


def lin(c):
    c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def picture(name, lines, width, px=30, gap=1.4, margin=(56, 64), back=None, height=None):
    """lines: [(text, hex colour)] → build/text/NAME.png, see-through unless a paper colour is given."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    font = bpy.data.fonts.load(MONO, check_existing=True)
    inks = {}
    for i, (body, col) in enumerate(lines):
        if not body.strip():
            continue
        c = bpy.data.curves.new('line', 'FONT')
        c.body, c.font, c.size, c.align_x, c.align_y = body.replace('\t', '    '), font, px, 'LEFT', 'CENTER'
        if col not in inks:
            inks[col] = bpy.data.materials.new('ink ' + col)
            inks[col].diffuse_color = (*lin(col), 1)
        c.materials.append(inks[col])
        o = bpy.data.objects.new('line', c)
        o.location = (margin[0], -(margin[1] + i * px * gap), 0)
        scene.collection.objects.link(o)
    h = height or int(margin[1] * 2 + (len(lines) - 1) * px * gap)
    d = bpy.data.cameras.new('text')
    d.type, d.sensor_fit, d.ortho_scale = 'ORTHO', 'HORIZONTAL', width
    cam = bpy.data.objects.new('text', d)
    cam.location = (width / 2, -h / 2, 10)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    s = scene.display.shading
    s.light, s.color_type, s.show_object_outline, s.show_cavity, s.show_shadows = 'FLAT', 'MATERIAL', False, False, False
    scene.display.render_aa = '16'
    scene.view_settings.view_transform = 'Standard'
    rd = scene.render
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = width, h, 100
    rd.film_transparent = back is None
    if back is not None:
        w = bpy.data.worlds.new('paper')
        w.color = lin(back)
        scene.world = w
        s.background_type = 'WORLD'
    rd.image_settings.media_type = 'IMAGE'
    rd.image_settings.file_format, rd.image_settings.color_mode = 'PNG', 'RGBA' if back is None else 'RGB'
    os.makedirs(OUT, exist_ok=True)
    rd.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('text: %s, %d lines, %d x %d' % (name, len(lines), width, h))


def source(rel, first, last, mark=(), cut=118):
    """Lines first…last of a real file, as they are (cut at the wall's edge): comments dim, the lines in `mark` gold."""
    rows = open(os.path.join(film.ROOT, rel), errors='replace').read().split('\n')
    out = []
    for i in range(first, last + 1):
        row = rows[i - 1].rstrip()
        col = GOLD if i in mark else DIM if row.lstrip().startswith('#') else PLAIN
        out.append((row[:cut], col))
    return out


def expect(rel, *needles):
    text = open(os.path.join(film.ROOT, rel), errors='replace').read()
    for n in needles:
        if n not in text:
            raise SystemExit('%s no longer holds the line "%s": the film must not show it' % (rel, n))
    return text


# the script that builds the figure seen in the `figures` shot
expect('tools/art3d/fig_vael_champion.py', "begin('vael')", "base('champion')", 'House Vael, Champion')
picture('figure-script', source('tools/art3d/fig_vael_champion.py', 1, 46, mark=(1, 2, 7, 8, 9, 10, 11)), 2400)

# the script every sound of the game is computed by
expect('tools/audio/synth.py', 'every sound is computed here from sines and noise', 'No samples, no presets.')
picture('synth-script', source('tools/audio/synth.py', 1, 46, mark=(1, 3)), 2400)

# the rules test: the command the test runner uses (test/run-all.sh) and the output it kept (the log)
expect('test/run-all.sh', 'check rules-simulation            node test/sim.js')
log = expect('test/shots/logs/rules-simulation.log', '500 games completed with no rule violations.').split('\n')
houses = {'Vael': film.HOUSES['vael'], 'Morrow': film.HOUSES['morrow'], 'Thorne': film.HOUSES['thorne'], 'Ilex': film.HOUSES['ilex']}
rows = [('$ node test/sim.js', DIM), ('', DIM)]
for row in log[:5]:
    rows.append((row, GOLD if row.startswith('500') else houses.get(row.split(' ')[0], PLAIN)))
picture('terminal', rows, 1480, px=52, gap=1.62, margin=(52, 118), back='0c0a14', height=760)
