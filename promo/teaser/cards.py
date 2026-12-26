"""The words on screen, from film.cards(): transparent pictures for each cut, which edit.py fades in and out.

    blender -b --factory-startup -P cards.py        → build/cards/wide/000.png, build/cards/feed/000.png, …

Set in the game's own typefaces (assets/fonts, SIL Open Font License): Cinzel for names and numbers, Cormorant
Garamond for sentences, in the game's own gold and ink. Drawn flat so the edges are clean, with a soft dark
shadow so they stay readable over bright pictures. The 4:5 cut gets its own layout: it is watched on a phone.
Words that lie over a bright or busy picture get something dark behind them: what is being said stands on a
soft dark plate, and a name over a figure's feet (4:5) on a shade that rises from the foot of the picture.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402

FONTS = os.path.join(film.ROOT, 'assets', 'fonts')
DISPLAY, BODY, ITALIC = 'Cinzel-latin.woff2', 'CormorantGaramond-latin.woff2', 'CormorantGaramond-Italic-latin.woff2'
INK, DIM, GOLD, GOLD2 = 'efe6d2', 'b9b0c4', 'e9c46a', 'ffdf9a'        # the game's own (css/style.css)


def lin(c):
    c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def text(body, x, y, size, col=INK, align='CENTER', tracking=0., caps=False, font=BODY):
    """body with its middle line at pixel (x, y) from the top left."""
    c = bpy.data.curves.new(body, 'FONT')
    c.body = body.upper() if caps else body
    c.font = bpy.data.fonts.load(os.path.join(FONTS, font), check_existing=True)
    c.size, c.space_character, c.align_x, c.align_y = size, 1 + tracking, align, 'CENTER'
    m = bpy.data.materials.new(body)
    m.diffuse_color = (*lin(col), 1)
    c.materials.append(m)
    o = bpy.data.objects.new(body, c)
    o.location = (x, -y, 0)
    bpy.context.scene.collection.objects.link(o)
    return o


def light(col, least=.5):
    """A house's colour, made lighter until it reads on a dark picture (Thorne's red and Morrow's violet are too
    dark for words as they are; the gold of Vael stays as it is)."""
    c = [int(col[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    for _ in range(40):
        if sum(k * v for k, v in zip((.2126, .7152, .0722), lin(''.join('%02x' % round(v * 255) for v in c)))) >= least:
            break
        c = [v + (1 - v) * .04 for v in c]
    return ''.join('%02x' % round(v * 255) for v in c)


def name(body, x, y, size, col=GOLD2, align='CENTER', tracking=.1):
    return text(body, x, y, size, col, align, tracking, True, DISPLAY)


def rule(x, y, length, col=GOLD, thick=2.):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + length / 2, -y, 0))
    o = bpy.context.object
    o.scale = (abs(length), thick, 1)
    m = bpy.data.materials.new('rule')
    m.diffuse_color = (*lin(col), 1)
    o.data.materials.append(m)


# ── the kinds of card ────────────────────────────────────────────────────────
def title(cut, w, h, words):
    """The game's name and its line, low in the picture, under the dying sun."""
    if cut == 'wide':
        name(words[0], w / 2 + 18, 724, 198, tracking=.2)
        text(words[1], w / 2, 862, 60, INK, tracking=.03)
    else:
        name(words[0], w / 2 + 9, 996, 136, tracking=.12)
        text(words[1], w / 2, 1104, 49, INK, tracking=.02)
    return 16, .7


SHADE = ('shade', 850, 1190, .72)       # 4:5: the picture darkens from this height down to this one, by this much


def house(cut, w, h, words):
    """A house's name in its colour and what it is called."""
    col = film.HOUSES[words[2]]
    if cut == 'wide':
        rule(112, 688, 84, col, 4.)                 # small enough to stay clear of a staff or an axe held out to the side
        name(words[0], 107, 768, 116, light(col), 'LEFT', .12)
        text(words[1], 112, 858, 60, INK, 'LEFT', font=ITALIC)
        return 18, .8
    rule(w / 2 - 42, 1062, 84, col, 4.)
    name(words[0], w / 2 + 6, 1140, 112, light(col), tracking=.12)
    text(words[1], w / 2, 1232, 58, INK, font=ITALIC)
    return 16, .6, SHADE


def creature(cut, w, h, words):
    """A creature's name under the word for its kind. [kind, name, house, 'top' when the creature itself fills the
    lower left of the 16:9 picture]"""
    col = film.HOUSES[words[2]]
    if cut == 'wide':
        y = 96 if len(words) > 3 and words[3] == 'top' else 664
        rule(112, y, 84, col, 4.)
        name(words[0], 110, y + 52, 32, GOLD2, 'LEFT', .42)
        name(words[1], 107, y + 136, 88, INK, 'LEFT', .06)
        return 18, .8
    rule(w / 2 - 42, 1076, 84, col, 4.)
    name(words[0], w / 2 + 6, 1124, 32, GOLD2, tracking=.42)
    name(words[1], w / 2 + 2, 1204, 78, INK, tracking=.06)
    return 16, .6, SHADE


def turnline(cut, w, h, words):
    """One line of the sentence in the middle of the film, on black: the edit brings them in one after another.
    [line, its number, how many lines the sentence has]; the lines after the sentence are the small print under it."""
    line, i, main = words
    wide = cut == 'wide'
    if i < main:
        text(line, w / 2, (372 if wide else 500) + i * (112 if wide else 98), 86 if wide else 72, GOLD2 if i else INK)
    else:
        text(line, w / 2, (790 if wide else 868) + (i - main) * (58 if wide else 52), 46 if wide else 40, DIM, font=ITALIC)
    return 10, .0


def proof(cut, w, h, words):
    """A number or a name in gold, and what it stands for."""
    if cut == 'wide':
        name(words[0], 108, 132, 82, GOLD2, 'LEFT', .05)
        for k, row in enumerate(words[1:]):
            text(row, 112, 214 + k * 56, 48, INK, 'LEFT')
    else:
        name(words[0], w / 2 + 2, 104, 76, GOLD2, tracking=.05)
        for k, row in enumerate(words[1:]):
            text(row, w / 2, 178 + k * 52, 46, INK)
    return 30, .85


def end(cut, w, h, words):
    """[name, what it is, where it is, the link, the credits]"""
    game, what, where, link, credit = words
    if cut == 'wide':
        name(game, w / 2 + 12, 150, 124, tracking=.2)
        rule(w / 2 - 44, 236, 88)
        text(what, w / 2, 290, 54, INK)
        text(where, w / 2, 352, 46, INK)
        text(link, w / 2, 412, 46, GOLD2)
        text(credit, w / 2, 1032, 36, 'cfc6d8', tracking=.02)
        return 18, .8, ('shade', 930, 1060, .8)
    else:
        name(game, w / 2 + 8, 226, 108, tracking=.16)
        rule(w / 2 - 44, 304, 88)
        text(what, w / 2, 358, 52, INK)
        for k, row in enumerate(film.rows(where, 40)):
            text(row, w / 2, 424 + k * 54, 45, INK)
        text(link, w / 2, 424 + len(film.rows(where, 40)) * 54 + 8, 45, GOLD2)
        for k, row in enumerate(film.rows(credit, 40)):
            text(row, w / 2, 1246 + k * 44, 35, 'cfc6d8', tracking=.02)
    return 18, .8, ('shade', 1130, 1270, .8)


def caption(cut, w, h, words):
    """What is being said, at the foot of the picture, on a soft dark plate."""
    lines = film.rows(words[0], 64 if cut == 'wide' else 36)
    foot = h - (74 if cut == 'wide' else 128)
    for k, row in enumerate(lines):
        text(row, w / 2, foot - (len(lines) - 1 - k) * 60, 52, 'fbf6ea')
    return 10, .45, ('plate', foot - (len(lines) - 1) * 60 - 42, foot + 42, .56)


# ── drawing ──────────────────────────────────────────────────────────────────
def draw(cut, i, kind, words):
    w, h = film.CUTS[cut]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    radius, strength, *back = globals()[kind](cut, w, h, words)
    d = bpy.data.cameras.new('cards')
    d.type, d.ortho_scale = 'ORTHO', max(w, h)
    cam = bpy.data.objects.new('cards', d)
    cam.location = (w / 2, -h / 2, 10)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    s = scene.display.shading
    s.light, s.color_type, s.show_object_outline, s.show_cavity, s.show_shadows = 'FLAT', 'MATERIAL', False, False, False
    scene.display.render_aa = '32'
    scene.view_settings.view_transform = 'Standard'
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 200          # drawn twice the size, see shade()
    r.film_transparent = True
    r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'PNG', 'RGBA', '16'
    path = os.path.join(HERE, 'build', 'cards', cut, '%03d.png' % i)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    shade(path, radius, strength, back[0] if back else None)


def shade(path, radius=14, strength=.55, back=None):
    """The card is drawn at twice its size. Here its letters are made a little heavier (they grow by a pixel and
    a half all round; the game's text face is a light one, and its hairlines would flicker on film), the card
    is brought to its size, and a soft dark shadow is laid under the words. back: something darker still behind
    them, ('plate', top, bottom, how dark) round the words or ('shade', from, to, how dark) down the picture."""
    import numpy as np
    import OpenImageIO as oiio
    A = oiio.ImageBufAlgo
    big = A.dilate(oiio.ImageBuf(path), 3, 3)
    w, h = big.spec().width // 2, big.spec().height // 2
    card = oiio.ImageBuf(oiio.ImageSpec(w, h, 4, oiio.FLOAT))
    A.resize(card, big, 'lanczos3')
    card = A.clamp(card, 0., 1.)

    def under(alpha):
        """The card over black of this much opacity (an array, one value a pixel)."""
        px = np.zeros((h, w, 4), np.float32)
        px[:, :, 3] = alpha
        dark = oiio.ImageBuf(oiio.ImageSpec(w, h, 4, oiio.FLOAT))
        dark.set_pixels(oiio.ROI(0, w, 0, h), px)
        return A.over(card, dark)

    words = card.get_pixels(oiio.FLOAT)[:, :, 3]
    if strength:
        small = oiio.ImageBuf(oiio.ImageSpec(w // 4, h // 4, 1, oiio.FLOAT))
        A.resize(small, A.channels(card, (3,)))
        soft = oiio.ImageBuf(oiio.ImageSpec(w, h, 1, oiio.FLOAT))
        A.resize(soft, A.convolve(small, A.make_kernel('gaussian', radius, radius)))
        card = under(np.clip(soft.get_pixels(oiio.FLOAT)[:, :, 0] * strength * 2.4, 0., strength))
    if back and back[0] == 'plate':                           # a box with round corners and a soft edge, as wide as the words
        _, top, bottom, dark = back
        xs = np.where(words.max(axis=0) > .05)[0]
        x0, x1, corner = xs.min() - 30, xs.max() + 30, 20.
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dx = np.maximum(np.maximum(x0 + corner - xx, xx - (x1 - corner)), 0)
        dy = np.maximum(np.maximum(top + corner - yy, yy - (bottom - corner)), 0)
        card = under(np.clip(.5 - (np.sqrt(dx * dx + dy * dy) - corner) / 5., 0, 1) * dark)
    elif back:                                                # the picture darkens towards its foot
        _, y0, y1, dark = back
        u = np.clip((np.arange(h, dtype=np.float32) - y0) / (y1 - y0), 0, 1)
        card = under(np.repeat((u * u * (3 - 2 * u) * dark)[:, None], w, axis=1))
    card.set_write_format(oiio.UINT16)
    card.write(path)


only = [int(a) for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []        # a few card numbers, or all
todo = film.cards()
for cut in film.CUTS:
    for i, card in enumerate(todo):
        if not only or i in only:
            draw(cut, i, card[0], card[5])
print('cards: %d for each of %d cuts' % (len(todo), len(film.CUTS)))
