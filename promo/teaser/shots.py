"""The teaser's path-traced shots. Each function builds one shot: the set, the things in it, the light, the camera,
and what moves when (in seconds from the shot's first beat, see film.py).

    python3 make.py still vael 0.2,1.5,2.8       pictures of a shot while building it

The figures are the game's real model files (stage.figure), lit like painted miniatures under a spotlight.
Everything else that is shown is real too: the script behind a figure is the script that builds it, the bars
are the frequencies of the music that plays, the panel shows the kept output of the rules test, and the laptop
plays a capture of the game.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props import *  # noqa: E402,F403
from props import desk as props_desk  # noqa: E402
from stage import *  # noqa: E402,F403


# ── the heroes ───────────────────────────────────────────────────────────────
def hero(model, house, turn=(-24., 8.), tint=False, cam=(-9., 5.), lens=(62., 70.), fstop=4., frame=(.92, 1.22), side=-1., look=(.54, .60),
         sun=.66, body=1.):
    """One figure on the dark stage: a spotlight from above, edges in its house's colour, the dying sun's ring
    behind it, embers in the air. It turns slowly while the camera comes closer.
    frame: how much of the 16:9 picture's height the figure fills at the start and at the end; look: the height
    the camera looks at (a part of the figure's height), start and end; body: the part of the model's height
    that is the figure itself (a staff or a banner may stand taller)."""
    col = film.HOUSES[house]
    H = height(model) * body
    t0, t1 = span()
    stage()
    fig = figure(model, col if tint else None)
    keys(fig, 'rotation_euler', [(t0, r(turn[0])), (t1, r(turn[1]))], index=2, ease='linear')
    dying_sun(col, at=(.0, 1.7, H * sun), radius=.36)
    embers(col, seed=len(model))
    spotlight(H, col, side)
    # the camera: far enough for the figure to fill `frame` of the 16:9 height, then closer
    path, looks = [], []
    for k in range(2):
        d = H / frame[k] * lens[k] / 20.25
        a = r(cam[k]) * side
        z = H * look[k]
        looks.append((0, 0, z))
        path.append((d * math.sin(a), -d * math.cos(a), z * (.84 + .1 * k)))
    camera(path, looks, lens=list(lens), fstop=fstop, focus=(0, -H * .12, H * .78), amount=.35, drift=.25)
    return 0.


def vael(scene, kind):
    """The Champion of Vael, the Sunforged."""
    return hero('vael-champion', 'vael', turn=(-30., -4.))


def morrow(scene, kind):
    """The Champion of Morrow, the Mourners."""
    return hero('morrow-champion', 'morrow', turn=(26., 2.), side=1., body=.88)


def thorne(scene, kind):
    """The Champion of Thorne, the Reavers."""
    return hero('thorne-champion', 'thorne', turn=(-26., 0.))


def ilex(scene, kind):
    """The Champion of Ilex, the Wayfarers."""
    return hero('ilex-champion', 'ilex', turn=(28., 4.), side=1., body=.90)


def hound(scene, kind):
    """The Cinder Hound that House Vael summons in the game clip the shot before: its white parts take that
    house's gold, as they do in the game. It turns side on as the camera comes closer (it is long, not tall;
    the 4:5 cut follows its head: film.FRAMING)."""
    return hero('cinder-hound', 'vael', turn=(-38., -62.), tint=True, frame=(.72, .96), fstop=5.6, look=(.5, .55))


def wyrm(scene, kind):
    """The Pyre Wyrm, summoned by Thorne: its white parts take the house's red."""
    return hero('pyre-wyrm', 'thorne', turn=(30., -6.), tint=True, side=1., frame=(.80, 1.1))


# ── the proof ────────────────────────────────────────────────────────────────
def code_wall(name, picture, cam_dist, look_z, y=.5, lens=60., level=.5, cols=.56, drop=.21):
    """A wall of real source text behind the subject: its first lines start at the top left of what both cuts
    show (the 4:5 cut shows the middle `cols` of the width), `drop` of the 16:9 height below its top: the card
    sits above them."""
    wide = (cam_dist + y) * 36. / lens                       # how much the camera sees at the wall, in metres
    width = wide * 2400. / 1380.                              # about 76 letters across the picture
    tall = width * 2017. / 2400.
    left = -wide * cols / 2 + .01
    top = look_z + wide * .5625 * (.5 - drop)
    return wall(name, picture, width, (left + width / 2, y, top - tall / 2), level=level)


def figures(scene, kind):
    """One figure three ways while it turns: its triangles, its clay, its paint (film.PASSES; the edit wipes from
    one to the next). Behind it, the first lines of the script that builds it."""
    model, col = 'vael-champion', film.HOUSES['vael']
    H = height(model)
    t0, t1 = span()
    stage()
    fig = figure(model)
    if kind == 'wire':
        dress(fig, wires())
    elif kind == 'clay':
        dress(fig, clay())
    keys(fig, 'rotation_euler', [(t0, r(-40.)), (t1, r(24.))], index=2, ease='linear')
    d0, d1 = H / .74 * 60. / 20.25, H / .86 * 64. / 20.25
    z = H * .52
    code_wall('script', text('figure-script'), d0, z)
    dusk((0, 2.6, .5), level=.8)
    spotlight(H, col, -1., key=280.)
    camera([(-.10, -d0, z * .96), (.07, -d1, z * 1.0)], (0, 0, z), lens=[60., 64.], fstop=10., focus=(0, 0, z), amount=.3, drift=.2)
    return 0.


def bars_light(centre, r0, r1):
    """Light that is gold near the ring and violet at the tips of the bars."""
    m = bpy.data.materials.new('bars')
    sh = Shader(m)
    m.node_tree.nodes.remove(sh.bsdf(m))
    pos = sh.node('ShaderNodeNewGeometry').outputs['Position']
    d = sh.vec('LENGTH', sh.vec('SUBTRACT', pos, centre))
    k = sh.remap(d, r0, r1, 0., 1.)
    warm = sh.mix(sh.remap(k, 0., .55), (*colour('ffd27a'), 1), (*colour('e5484d'), 1))
    col = sh.mix(sh.remap(k, .45, 1.), warm, (*colour('9a7bff'), 1))
    sh.output(sh.node('ShaderNodeEmission', {'Color': col, 'Strength': 3.2}).outputs[0])
    return m


def sound(scene, kind):
    """The music that is playing, as it plays: every bar is one band of its frequencies, the low notes at the
    foot of the ring and the high ones at its top, the same on both sides. Read from the game's own sound file.
    Behind it, the first lines of the script that computes every sound."""
    stage()
    bands, R, L = 40, .15, .15
    zc = .36
    level = spectrum('sound', bands)
    mat = bars_light((0, 0, zc), R, R + L)
    wide = 2 * math.pi * R / (2 * bands) * .56
    for side in (-1, 1):
        for k in range(bands):
            a = r(-90 + 180 * (k + .5) / bands)
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(p) for p in ((0, 0, -wide / 2), (1, 0, -wide / 2), (1, 0, wide / 2), (0, 0, wide / 2))])
            o = mesh_object('bar', bm, mat, None, (side * (R + .012) * math.cos(a), 0, zc + (R + .012) * math.sin(a)), smooth=False)
            o.rotation_euler.y = -a if side > 0 else -(math.pi - a)
            o.visible_shadow = False
            every_frame(o, 'scale', [(.012 + L * float(v), 1, 1) for v in level[:, k]])
    disc('ring', R, flat_light('ring', 'ffd27a', 3.), (0, 0, zc), inner=R * .965)
    disc('corona', R * 2.9, falloff('corona', 'f0b23c', .05, R * .9, R * 2.9, 3., clear=True), (0, .02, zc), inner=R * .9)
    disc('dark of the sun', R * .97, flat_light('dark', '05030b', 1.), (0, .01, zc))
    d0, d1 = 1.52, 1.34
    code_wall('script', text('synth-script'), d0, zc, y=.42, lens=58., level=.42)
    dusk((0, 2.6, .5), level=.8)
    camera([(.08, -d0, zc * .92), (-.05, -d1, zc * .97)], (0, 0, zc), lens=58., fstop=9., focus=(0, 0, zc), amount=.3, drift=.2)
    return 0.


def tests(scene, kind):
    """The kept output of the rules test on a pane of glass. Behind it a wall of 500 lights, one for each game, in
    the colour of the house that won it: 113 gold, 143 violet, 132 red, 112 teal (the log's own numbers). The log
    keeps no order of the games, so the lights are shuffled. They come on from the floor up. The wall leaves the
    top left free, where the 16:9 cut has its words; the pane stands in front of some of the lights."""
    stage()
    t0, t1 = span()
    zc = .30
    panel(at=(0, 0, zc), turn=-5., w=.43, h=.43 * 760 / 1480, picture=text('terminal'), level=.82)
    wins = [('vael', 113), ('morrow', 143), ('thorne', 132), ('ilex', 112)]
    cols, rows_, pitch, back = 36, 16, .0345, .75                             # as wide and as high as the 16:9 cut sees there
    places = [(.042 + (col - (cols - 1) / 2) * pitch, back, .03 + row * pitch) for row in range(rows_) for col in range(cols)]
    places = [p for p in places if not (p[0] < -.05 and p[2] > .40)]          # the words of the 16:9 cut stand there: 501 places
    rnd = random.Random(7)
    order = [h for h, n in wins for _ in range(n)]
    assert len(places) >= len(order), 'the wall has room for %d lights only' % len(places)
    rnd.shuffle(order)
    lamps = {h: glow(film.HOUSES[h], 22.) for h, _ in wins}
    for i, (house, at) in enumerate(zip(order, places)):       # from the floor up, row by row
        o = sphere('game', .0034, lamps[house], at=at, seg=8)
        o.visible_shadow = False
        ti = t0 + .1 + 2.5 * (.7 * i / len(order) + .3 * rnd.random())
        keys(o, 'scale', [(ti, (.001, .001, .001)), (ti + .22, (1, 1, 1))])
    dusk((0, 2.6, .5), level=.7)
    light('edge', (.7, .5, .75), (0, 0, zc), 26., film.HOUSES['morrow'], .2, .8)
    light('edge two', (-.75, .45, .7), (0, 0, zc), 18., film.HOUSES['vael'], .2, .8)
    d0, d1 = 1.38, 1.26
    camera([(-.16, -d0, zc * .86), (-.06, -d1, zc * .93)], (0, 0, zc), lens=58., fstop=1.8, focus=(0, 0, zc), amount=.3, drift=.2)
    return 0.


def screen_picture(name):
    """What a screen plays: build/screens/NAME (numbered pictures, made by make.py) or NAME.png."""
    folder = os.path.join(BUILD, 'screens', name)
    return folder if os.path.isdir(folder) else folder + '.png'


def person(scene, kind):
    """An evening desk by a window, and the game on a laptop: a capture of the real game plays on its screen."""
    world('04050b', 1.)
    props_desk()
    room(wall='4a4458')
    lap = laptop(at=(.0, -.02, 0), turn=5, angle=111, picture=screen_picture('person-laptop'), level=1.)
    lap.backlight.default_value = .7
    mug(at=(-.30, .07, 0), turn=30, col='d9cdb8')
    notebook(at=(-.35, -.19, 0), turn=14)
    book(at=(.39, .15, 0), turn=-8, cover='3a2f5c')
    book(at=(.40, .16, .028), turn=-3, size=(.15, .22, .022), cover='7a2e2a')
    lamp(at=(.60, .30, 0), warm=2500, power=11.)
    light('window', (0, 1.4, .9), (0, 0, .1), 70., '7a6cff', 1.2, .9)
    light('key', (-1.1, -.5, .8), (0, 0, .1), 14., 3600, 1.2)
    light('rim', (.8, .5, .6), (0, 0, .1), 20., 3400, .5)
    camera([(-.36, -.70, .31), (-.20, -.66, .26), (-.08, -.60, .225)], [(-.06, .04, .10), (-.03, .04, .125), (-.035, .05, .135)],
           lens=[40., 45., 50.], fstop=2.4, focus=[(-.02, .02, .12), (.0, .04, .135)], amount=.4, drift=.3)
    return .1


def end(scene, kind):
    """The four Champions together in the dark, each edged in its own colour, under the end card."""
    stage()
    t0, t1 = span()
    places = [('vael', -.240, .07, 20.), ('morrow', -.082, -.02, 7.), ('thorne', .082, -.02, -7.), ('ilex', .240, .07, -20.)]
    for house, x, y, turn in places:
        model = house + '-champion'
        H = height(model)
        fig = figure(model, at=(x, y, 0), turn=turn)
        keys(fig, 'rotation_euler', [(t0, r(turn - 3.)), (t1, r(turn + 3.))], index=2, ease='linear')
        only(light('rim ' + house, (x * 1.5, y + .42, H * 1.2), (x, y, H * .6), 16., film.HOUSES[house], .06, .5, spread=70.), [STAGE['floor']])
        only(light('sheen ' + house, (x * 1.3, y + 1.0, .36), (x, y + .12, 0), 2.6, film.HOUSES[house], .5, .3), [STAGE['floor']], 'INCLUDE')
    spot('key', (-.5, -.95, .95), (0, 0, .14), 150., 4500, 46.)
    light('fill', (.9, -.7, .3), (0, 0, .15), 3., 8000, 1.1)
    light('top', (0, .3, .9), (0, 0, .25), 8., 6500, .5, spread=100.)
    for x in (-1.2, 1.2):
        card = light('card', (x, -.35, .5), (0, 0, .16), 16., 6000, .5, 1.6)
        card.visible_diffuse = False
    dusk((0, 3.0, .75), level=1.25)
    embers(film.HOUSES['vael'], count=60, box=((-.7, -.4, .02), (.7, 1.0, .7)), seed=9)
    zl = .265
    camera([(.03, -1.84, .225), (-.02, -1.74, .215)], (0, 0, zl), lens=50., fstop=3.2, focus=(0, -.02, .2), amount=.3, drift=.2)
    return 0.


if __name__ == '__main__':
    run({'vael': vael, 'morrow': morrow, 'thorne': thorne, 'ilex': ilex, 'hound': hound, 'wyrm': wyrm,
         'figures': figures, 'sound': sound, 'tests': tests, 'person': person, 'end': end})
