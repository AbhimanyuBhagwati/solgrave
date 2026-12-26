"""How Solgrave was made: the making-of film.

    python3 prep.py facts && python3 prep.py sound      the numbers and the sounds' shapes, read from the project
    python3 make.py voice making.py                     speaks every line (Kokoro, bm_george) and checks it by listening
    python3 make.py sheet making.py                     pictures of every scene → sheet.png
    python3 make.py film making.py [draft]              the film → out/making.mp4 and .srt (draft: small and quick)

Everything shown is real: the game's own pictures and clips, lines read from its own code where they stand, numbers
from facts.json (prep.py reads them from the project's files), the knight rebuilt from its own script (stages.py),
and the game's own sound files. Drawn diagrams are used only for ideas that have no picture.
"""
from lesson import *

F = json.loads((HERE / 'facts.json').read_text())
fact = lambda k: F[k]['value']
SHOT, PREV, ASSET, AUDIO, TURN = ROOT / 'test' / 'shots', ROOT / 'tools' / 'art3d' / '_preview', ROOT / 'assets', ROOT / 'assets' / 'audio', BUILD / 'turn'
FOOTAGE = ROOT / 'promo' / 'footage' / 'clips'

L = Lesson('making', 'How Solgrave was made', GOLD, voice='bm_george')
num = lambda n: '{:,}'.format(n)


# ── things several scenes draw ───────────────────────────────────────────────
def head(g, n, name, a=1.):
    """The chapter, small, top left."""
    g.text(110, 66, str(n), 26, 'demi', GOLD, a, fam=TITLE)
    g.text(148, 66, name.upper(), 21, 'demi', GOLD, a * .9, fam=TITLE, track=3.4)


def note(g, x, y, t, a=1., size=27, color=MUTED, al='l'):
    """A small line of explanation in italics."""
    g.text(x, y, t, size, 'regular', color, a, al, ITALIC)


def top_shade(g, a=1., h=170, k=.6):
    """Darkens the top of a real picture a little, under the chapter's name."""
    p = skia.Paint(Alphaf=a)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, h)], [col('#07040d', k), col('#07040d', 0)]))
    g.c.drawRect(skia.Rect.MakeWH(W, h), p)


def have(clip):
    return (CLIPS / (clip + '.json')).exists()


POINTERS = dict(turn='game-turn', raid='game-raid')   # my cut of a clip: the footage file whose pointer was recorded


@functools.lru_cache(4)
def pointer_of(source):
    f = FOOTAGE / (source + '.cursor.json')
    return json.loads(f.read_text()) if f.exists() else None


def near(u, v, zoom):
    """zoom, cx, cy for pic(): the point (u, v) of a picture (0 to 1) in the middle, `zoom` times larger."""
    return dict(zoom=zoom, cx=min(1, max(0, (.5 - u * zoom) / (1 - zoom))), cy=min(1, max(0, (.5 - v * zoom) / (1 - zoom))))


def game(g, clip, sec, x=0, y=0, w=W, h=H, a=1., zoom=1., cx=.5, cy=.5, r=0, edge=None, loop=False):
    """A clip of the real game, with the pointer where it really was. The hidden browser that recorded the clip
    draws no pointer, so the footage comes with its place in every frame and every click (NAME.cursor.json)."""
    if a <= 0:
        return
    g.footage(clip, sec, x, y, w, h, a, r, zoom, cx, cy, edge, False, loop)
    cur = pointer_of(POINTERS.get(clip, ''))
    if not cur:
        return
    info = clip_info(clip)
    at = info.get('start', 0) + min(max(0, sec), (info['frames'] - 1) / info['fps'])
    f = min(len(cur['x']) - 1, int(at * cur['fps']))
    k = max(w / cur['width'], h / cur['height']) * zoom
    dx, dy = x + (w - cur['width'] * k) * cx, y + (h - cur['height'] * k) * cy
    c = g.c
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h), True)
    for click in cur['clicks']:
        u = (at - click['t']) / .6
        if 0 <= u < 1:
            c.drawCircle(dx + click['x'] * k, dy + click['y'] * k, (9 + 30 * ease(u)) * max(.7, k), g.paint('#ffd27a', a * (1 - u), 4 * max(.7, k)))
    size = 1.55 * max(.8, min(1.3, k))
    path = skia.Path()
    for j, (px, py) in enumerate(((0, 0), (0, 17), (4.4, 13.2), (7.5, 20.2), (10.3, 19), (7.3, 12.1), (13, 12))):
        (path.moveTo if j == 0 else path.lineTo)(dx + cur['x'][f] * k + px * size, dy + cur['y'][f] * k + py * size)
    path.close()
    shade = g.paint('#000000', a * .45)
    shade.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
    c.save()
    c.translate(1.5, 2.5)
    c.drawPath(path, shade)
    c.restore()
    c.drawPath(path, g.paint('#ffffff', a))
    c.drawPath(path, g.paint('#1a1026', a, 1.6))
    c.restore()


def moving(g, names, sec, a=1., **kw):
    """The first of these clips that exists, playing; a path (one real picture) does as a stand-in.
    A clip may be given as (name, seconds into it at which to begin) or (name, seconds, how to frame it)."""
    for n in names:
        name, start, how = (n + ({},))[:3] if isinstance(n, tuple) else (n, 0., {})
        if isinstance(name, str):
            if have(name):
                game(g, name, sec + start, a=a, loop=clip_info(name)['fps'] < 20, **{**kw, **how})
                return name
        else:
            g.full(name, a, zoom=1 + .012 * sec)
            return name


@functools.lru_cache(1)
def turn_meta():
    return json.loads((TURN / 'meta.json').read_text())


KX, KY, KH = 1130, 40, 900                      # where the knight stands: left, top, height (its pictures are 4:5)
KW = KH * 4 / 5


def zy(z):
    """Where a height z on the knight's own axis falls in a picture of its turn: 0 at the top, 1 at the bottom."""
    m = turn_meta()
    half, e, tz = math.atan(12 / 85), math.radians(m['el']), m['target'][2]
    dist = m['span'] / 2 / math.tan(half)
    return .5 - ((z - tz) * math.cos(e)) / (dist - (z - tz) * math.sin(e)) / math.tan(half) / 2


def stage_light(g, a=1., cx=KX + KW / 2, cy=KY + KH * .5, r=560):
    """A soft violet light behind the figure, so that dark shapes stand clear of the dark."""
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(cx, cy), r, [col('#7a5fd0', .30 * a), col('#4a3590', .15 * a), col('#4a3590', 0)], [0, .5, 1]))
    g.c.drawCircle(cx, cy, r, p)
    p = g.paint('#000000', a * .5)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
    y = KY + KH * zy(.06) + 8
    g.c.drawOval(skia.Rect.MakeXYWH(cx - 235, y - 44, 470, 96), p)


def knight(g, stage, a=1., x=KX, y=KY, h=KH, sec=None):
    """The knight at a stage of its script, turning: one turn in twelve seconds, the same for every stage."""
    if a <= 0:
        return
    m = turn_meta()
    i = int((g.T if sec is None else sec) * 30) % m['n']
    g.pic(frame_image(str(TURN / stage / ('%04d.png' % i))), x, y, h * m['size'][0] / m['size'][1], h, a, 'contain', 0, edge=None, shadow=False)


def stages(g, marks, d=.6):
    """marks: [(time, stage, cross)] in order. Draws the stage of the moment; the next one fades in over d seconds
    (cross: the one before fades out meanwhile, for shapes that do not lie inside each other)."""
    i = g.step(*[m[0] for m in marks])
    if i < 0:
        return None
    k = ramp(g.t, marks[i][0], d)
    if i > 0 and k < 1:
        knight(g, marks[i - 1][1], (1 - k) if marks[i][2] else 1.)
    knight(g, marks[i][1], k)
    return marks[i][1]


# the knight's own script: the lines that matter, word for word, with their numbers
KNIGHT = ROOT / 'tools' / 'art3d' / 'fig_vael_blade.py'
K_TEXT, K_NUMS = lines_of(KNIGHT, (7, 11), 20, 23, 33, 36, 46, 51, 54)
K_ROW = {n: i for i, n in enumerate(K_NUMS) if n}


def knight_code(g, a=1., lit=None):
    hl = None if lit is None else {K_ROW[n] for n in lit}
    return g.code(110, 110, 950, K_TEXT, a, hl, name='tools/art3d/fig_vael_blade.py  ·  %d lines' % fact('knight_lines'), nums=K_NUMS, cut=66, maxsize=22, lead=1.42)


def rows_of(nums, *lines):
    """The rows of a code panel that show these lines of the real file."""
    return {nums.index(n) for n in lines}


def ticks(g, x, y, a=1., r=17):
    g.mark(x, y, True, r, a)


def log_line(g, x, y, t, a=1., size=21, width=1500, color='#cfc4e6'):
    """A line of a real log, in the letters of a terminal, cut to the width."""
    n = int(width / (size * .602))
    g.text(x, y, t if len(t) <= n else t[:n - 1] + '…', size, 'regular', color, a, fam=MONO)


# ── 1. the idea ──────────────────────────────────────────────────────────────
@L.scene("This is Solgrave: a board game on a living island, played in a web browser.",
         "One person built it in one evening, by directing Claude Code.",
         "This is how it was really made.",
         chapter='The idea', bed='music-title', lead=1.1, tail=1.5, fade=(.9, .4))
def idea(g, t, b):
    # the finished game first: the real world, then moments of a real game
    shots = [(0., ['world-title', SHOT / 'title-a.png']), (b[0] + 1.9, [('turn', 2.0), SHOT / 'big' / '06-my-turn.png']),
             (b[1] + .5, [('fight', .75), SHOT / 'big' / '12-battle-choose-card.png']), (b[1] + 3.1, ['island', SHOT / 'big' / '13-battle-result.png'])]
    i = g.step(*[s[0] for s in shots])
    k = ramp(t, shots[i][0], .8)
    if i > 0 and k < 1:
        moving(g, shots[i - 1][1], t - shots[i - 1][0])
    moving(g, shots[i][1], t - shots[i][0], k)
    g.veil(0, .7)
    for j, (words, at) in enumerate(zip(['one person', 'one evening: 25 December 2026', 'directing Claude Code'], g.spread(1, 3, .1, 1.2))):
        g.chip(110 + [0, 250, 700][j], 880, words.upper(), GOLD, ramp(t, at, .4) * (1 - ramp(t, b[2] - .2, .4)), 22)
    q = ramp(t, b[2] - .25, .7)
    if q > 0:
        g.c.drawRect(skia.Rect.MakeWH(W, H), g.paint('#07040d', q * .72))
        g.text(W / 2, 505, 'HOW SOLGRAVE WAS MADE', 86, 'demi', GOLD, q, 'c', TITLE, track=7)
        g.line(W / 2 - 330 * q, 548, W / 2 + 330 * q, 548, GOLD, 2, q * .7)
        g.text(W / 2, 612, 'ONE PERSON  ·  ONE EVENING  ·  CLAUDE CODE', 27, 'medium', INK, q * .9, 'c', TITLE, track=4)


# ── 2. the first version, and the change of course ───────────────────────────
PROVINCES = [('sunwell', 'The Sunwell'), ('glasswaste', 'Glasswaste'), ('cinderreach', 'Cinderreach'), ('orchards', 'The Pale Orchards'),
             ('hollowmere', 'Hollowmere'), ('spires', 'Vigil Spires'), ('saltgrave', 'Saltgrave')]


@L.scene("The first version was a flat board on a table, with flat pictures for pieces.",
         "About an hour in, its maker said it looked like a piece of board, and asked for a real world instead.",
         "It was not good enough. So it was rebuilt as a living island.",
         chapter='The first version', tail=1.6, push=.02)
def first(g, t, b):
    new = ramp(t, b[2] + 1.9, .9)                  # the island comes
    a = 1 - new
    head(g, 2, 'The first version', a)
    z = 1 + .01 * t
    g.pic(ASSET / 'title.jpg', 110, 110, 640, 360, a * ramp(t, .15), zoom=z)
    note(g, 110, 505, 'its title picture', a * ramp(t, .15))
    g.pic(ASSET / 'board' / 'table.jpg', 790, 110, 360, 360, a * ramp(t, .45), zoom=z)
    note(g, 790, 505, 'its board: a dark round table', a * ramp(t, .45))
    k = a * ramp(t, b[0] + 1.9)                    # "flat pictures for pieces"
    g.box(1190, 110, 620, 360, '#221838', k, 14, EDGE, 1.5, True)
    for j, name in enumerate(['vael-champion-hero', 'morrow-blade-hero', 'thorne-blade-hero', 'ilex-blade-hero']):
        g.pic(ASSET / 'units' / (name + '.png'), 1200 + j * 150, 170, 150, 240, k * ramp(t, b[0] + 1.9 + j * .12), 'contain', 0, edge=None, shadow=False)
    note(g, 1190, 505, 'the pieces: flat pictures of hooded figures', k)
    for j, (key, name) in enumerate(PROVINCES):
        q = a * ramp(t, .5 + j * .08)
        g.pic(ASSET / 'board' / (key + '.jpg'), 110 + j * 246, 548, 224, 224, q, r=112, zoom=z)
        g.text(222 + j * 246, 806, name, 23, 'medium', MUTED, q, 'c')
    # the evening, to scale: 19:28 to 23:40
    x0, x1, y = 250, 1670, 890
    mins = lambda hhmm: int(hhmm[:2]) * 60 + int(hhmm[3:])
    t0, t1, tc = mins(fact('first_message')), mins(fact('last_checks')), mins(fact('change_of_course'))
    xc = mix(x0, x1, (tc - t0) / (t1 - t0))
    k = ramp(t, .7, .5)
    g.line(x0, y, x1, y, FAINT, 6, k)
    g.line(x0, y, xc, y, MUTED, 6, k, ramp(t, b[1], 1.4))
    g.line(xc, y, x1, y, GOLD, 6, k * ramp(t, b[2] + .9, .3), ramp(t, b[2] + .9, 1.4))
    for x, hhmm, words, at, colour in ((x0, fact('first_message'), 'the first message', .8, MUTED),
                                       (xc, fact('change_of_course'), 'its maker asks for a real world instead', b[1] + 1.5, INK),
                                       (x1, 'about ' + fact('last_checks'), 'the last checks pass', b[2] + 2.0, GOLD)):
        q = ramp(t, at, .4)
        g.dot(x, y, 9, colour, q, ring='#150d26')
        g.text(x, y - 24, hhmm, 26, 'demi', colour, q, 'c', TITLE)
        g.text(x, y + 44, words, 25, 'medium', colour, q, 'c')
    if new > 0:
        moving(g, [('island', 7.), SHOT / 'world-overview.png'], t - b[2] - 1.9, new)
        g.veil(0, .78, new, .62)
        g.chip(110, 800, 'REBUILT AS A LIVING ISLAND, DRAWN LIVE IN 3D', GOLD, new * ramp(t, b[2] + 2.5, .5), 22)
        g.line(x0, y, x1, y, FAINT, 6, new)
        g.line(x0, y, xc, y, MUTED, 6, new)
        g.line(xc, y, x1, y, GOLD, 6, new)
        for x, hhmm, colour in ((x0, fact('first_message'), MUTED), (xc, fact('change_of_course'), INK), (x1, 'about ' + fact('last_checks'), GOLD)):
            g.dot(x, y, 9, colour, new, ring='#150d26')
            g.text(x, y - 24, hhmm, 26, 'demi', colour, new, 'c', TITLE)


# ── 3. rules you can trust ───────────────────────────────────────────────────
ENGINE = ROOT / 'js' / 'engine.js'
E_TEXT, E_NUMS = lines_of(ENGINE, (348, 363))                     # how a fight is settled
E_FIRST = ENGINE.read_text().split('\n')[0]
assert 'Pure logic, no DOM. Runs in the browser and in Node.' in E_FIRST, E_FIRST
SIM = ROOT / 'test' / 'sim.js'
S_TEXT, S_NUMS = lines_of(SIM, (7, 19), 53)
WINS = fact('wins')
RAID_FROM = 1.2                                      # the raid clip begins this long after the scene does
RAID_TOTALS = (9, 8)                                 # read off the clip's own score sheet: Vael 7 + 2, Ilex 6 + 2 (promo/footage/clips/game-raid.mp4 at 10.4 s)
HOUSES = [('Vael', GOLD), ('Morrow', VIOLET), ('Thorne', RED), ('Ilex', TEAL)]


@L.scene("The rules live apart from the drawing, in one file of 460 lines.",
         "They are tested by playing 500 whole games, checking the board after every single move.",
         "No rule was broken, and each house won between 112 and 143 games.",
         chapter='Rules you can trust', bed='music-play', tail=1.3, push=.02)
def rules(g, t, b):
    head(g, 3, 'Rules you can trust')
    k = 1 - ramp(t, b[1] - .45, .4)
    # the rules themselves: how a fight is settled, as it stands in the file
    g.code(110, 110, 950, E_TEXT, k * ramp(t, .1), rows_of(E_NUMS, *([348] if t < b[0] + 2.2 else [361, 362, 363])), name='js/engine.js  ·  %d lines  ·  how a fight is settled' % fact('engine_lines'),
           nums=E_NUMS, cut=76, maxsize=20, lead=1.46, dim=.55)
    q = k * ramp(t, b[0] + 1.0)
    g.text(110, 742, '“Pure logic, no DOM. Runs in the browser and in Node.”', 36, 'demi', GOLD, q, fam=ITALIC)
    note(g, 110, 786, 'the first line of js/engine.js', q, 26)
    note(g, 110, 880, 'All the game’s JavaScript: about %s lines.' % num(round(fact('js_lines'), -2)), k * ramp(t, b[0] + 3.2), 28)
    # apart: the rules here, the drawing there
    q = k * ramp(t, .3)
    g.box(1150, 110, 660, 150, PANEL, q, 16, GOLD, 2, True)
    g.text(1182, 164, 'THE RULES', 32, 'demi', GOLD, q, fam=TITLE, track=3)
    g.text(1182, 214, 'one file of %d lines; it also runs with no screen' % fact('engine_lines'), 30, 'medium', INK, q)
    q = k * ramp(t, b[0] + 1.3)
    g.line(1480, 272, 1480, 314, MUTED, 3, q)
    note(g, 1500, 303, 'kept apart', q, 27)
    g.box(1150, 326, 660, 560, PANEL, q, 16, VIOLET, 2, True)
    g.text(1182, 380, 'THE DRAWING', 32, 'demi', VIOLET, q, fam=TITLE, track=3)
    g.text(1182, 428, 'js/world/ and js/ui.js: the island, figures, panels', 29, 'medium', INK, q)
    if have('raid'):                                 # a raid in a real game, as the lines on the left settle it: the cards turn, the totals stand, the pieces fight
        game(g, 'raid', t - RAID_FROM, 1182, 458, 596, 335, q, zoom=1.28, cx=.5, cy=1., r=10)
        note(g, 1182, 842, 'a real raid in the game: %d against %d, and the higher total wins' % RAID_TOTALS, q, 25)
    else:
        g.pic(SHOT / 'big' / '06-my-turn.png', 1182, 458, 596, 335, q, r=10, zoom=1 + .006 * t)
        note(g, 1182, 842, 'a real screen of the game', q, 25)
    # the test: six things that must hold, checked after every move
    k2 = ramp(t, b[1] - .15, .5)
    run = min(1., max(0., (t - b[1] - .3) / max(1., b[2] - b[1] - 1.2)))
    six = [10, 11, 12, 15, 16, 17]                  # the six checks: their lines in test/sim.js
    hl = rows_of(S_NUMS, six[int(run * 24) % 6]) if 0 < run < 1 else (rows_of(S_NUMS, 53) if run >= 1 else None)
    g.code(110, 110, 950, S_TEXT, k2, hl, name='test/sim.js  ·  check(): six things that must hold, after every move', nums=S_NUMS, cut=74, maxsize=20, lead=1.46)
    # 500 games: one dot each
    n, cols, x0, y0, step = fact('games'), 25, 1150, 150, 26.4
    done = int(n * run)
    order = [h for h, _ in HOUSES for _ in range(WINS[h])]
    when = {h: b[2] + 2.2 + .5 * j for j, (h, _) in enumerate(HOUSES)}          # "each house won ..."
    for i in range(n):
        x, y = x0 + (i % cols) * step, y0 + (i // cols) * step
        if i < done:
            g.dot(x, y, 8.2, blend(INK, dict(HOUSES)[order[i]], ramp(t, when[order[i]], .5)), k2)
        else:
            g.dot(x, y, 8.2, FAINT, k2 * .9)
    g.text(1150, 728, num(done), 62, 'demi', INK, k2, fam=TITLE)
    g.text(1150 + g.width(num(done), 62, 'demi', TITLE) + 18, 728, 'whole games played', 34, 'medium', MUTED, k2)
    note(g, 1150, 772, 'about %d moves in each; the board is checked after every one' % round(fact('actions_per_game')), k2 * ramp(t, b[1] + 2.2), 28)
    # the result, from the test's own log
    q = ramp(t, b[2] - .1)
    g.box(1150, 800, 660, 56, '#0c0816', q, 10, EDGE, 1.2)
    log_line(g, 1170, 836, fact('sim_line'), q, 23, 640, '#9fe3b0')
    x, least, most = 1150, min(WINS.values()), max(WINS.values())
    for h, colour in HOUSES:
        qq = ramp(t, when[h], .4)
        g.dot(x + 9, 896, 9, colour, qq)
        g.text(x + 28, 906, '%s %d' % (h, round(WINS[h] * ramp(t, when[h], .7))), 29, 'demi', INK, qq)
        wide = g.width('%s %d' % (h, WINS[h]), 29, 'demi')
        if WINS[h] in (least, most):                  # "between 112 and 143"
            note(g, x + 28 + wide / 2, 938, 'the fewest' if WINS[h] == least else 'the most', ramp(t, b[2] + (4.3 if WINS[h] == least else 5.6), .4), 23, colour, 'c')
        x += 28 + wide + 30


# ── 4. sculpting by script ───────────────────────────────────────────────────
@L.scene("Nobody sculpted the figures by hand, and none were downloaded. Each one is a Blender script.",
         "This knight is 54 lines. A kit of about 2,500 lines does the work.",
         chapter='Sculpting by script', tail=.35, fade=(.3, 0))
def script(g, t, b):
    head(g, 4, 'Sculpting by script')
    stage_light(g, ramp(t, .1))
    knight(g, 'final', ramp(t, .15, .7))
    knight_code(g, ramp(t, b[0] + 3.4, .6))
    q = ramp(t, b[1] + 1.5)
    g.box(110, 800, 950, 110, PANEL, q, 16, GOLD, 1.6, True)
    g.text(146, 846, 'THE KIT', 26, 'demi', GOLD, q, fam=TITLE, track=3)
    g.text(146, 888, 'tools/art3d/figkit.py: about %s lines of Blender Python' % num(round(fact('figkit_lines'), -2)), 30, 'medium', INK, q)


STAGE_NAMES = dict(stand='A SKELETON, 7½ HEADS TALL', pose='SET IN ITS POSE', body='A BODY OVER THE BONES', armour='ARMOUR', full='CLOTH AND WEAPONS',
                   paint='LIGHT AND SHADOW, STORED AS COLOUR', final='THE FINISHED FIGURE')
STAGE_LINES = dict(stand=[9], pose=[10, 11], body=[20], armour=[23, 33], full=[36, 46, 51], final=[54])


def stage_tag(g, name, a=1.):
    g.chip(KX + KW / 2, 905, STAGE_NAMES[name], GOLD, a, 21, al='c')


@L.scene("First, a skeleton, seven and a half heads tall, set in its pose.",
         "It grows a body over the bones,",
         "then adds armour, cloth with folds, and weapons.",
         lead=.25, gap=.3, tail=.6, fade=(0, 0))
def build(g, t, b):
    head(g, 4, 'Sculpting by script')
    stage_light(g)
    marks = [(-1., 'final', False), (b[0] - .15, 'stand', True), (b[0] + 3.0, 'pose', True), (b[1] - .05, 'body', False),
             (b[2] + .35, 'armour', False), (b[2] + 1.75, 'full', False)]
    now = stages(g, marks)
    knight_code(g, 1, STAGE_LINES.get(now, None) if now != 'final' else None)
    g.box(110, 800, 950, 110, PANEL, 1 - ramp(t, .1, .4), 16, GOLD, 1.6, True)
    # the measure: seven and a half heads
    k = window(t, b[0] + .2, b[0] + 3.3, .5)
    if k > 0:
        hu, z0, x = fact('head_unit'), fact('base_top'), KX + 150
        ya, yb = KY + KH * zy(z0), KY + KH * zy(z0 + 7.5 * hu)
        g.line(x, ya, x, yb, GOLD, 3, k, ramp(t, b[0] + .3, 1.3))
        for j in range(8):
            y = KY + KH * zy(z0 + j * hu)
            q = k * ramp(t, b[0] + .3 + j * .15, .2)
            g.line(x - 12, y, x + 12, y, GOLD, 3, q)
            if j:
                g.text(x - 26, y + KH * (zy(z0 + (j - .5) * hu) - zy(z0 + j * hu)) + 9, str(j), 24, 'demi', GOLD, q, 'r', TITLE)
        g.line(x - 12, yb, x + 12, yb, GOLD, 3, k * ramp(t, b[0] + 1.5, .2))
        g.text(x - 26, (yb + KY + KH * zy(z0 + 7 * hu)) / 2 + 8, '½', 24, 'demi', GOLD, k * ramp(t, b[0] + 1.5, .2), 'r')
    if now and now != 'final':
        j = [m[1] for m in marks].index(now)
        stage_tag(g, now, ramp(t, marks[j][0] + .1, .4))


PAINT_TEXT, PAINT_NUMS = lines_of(ROOT / 'tools' / 'art3d' / 'figkit.py', 425, 439, (444, 444), (447, 450))
RAYS = json.loads((TURN / 'rays.json').read_text()) if (TURN / 'rays.json').exists() else dict(picks=[], size=[1200, 1500])
CORNER = {q['i']: q for q in RAYS['picks']}
SHOWN = [(3641, 'on the shoulder', 'stays light', GOLD), (3159, 'behind the shield', 'goes darker', '#ff8a5c'), (2764, 'between arm and chest', 'goes darkest', '#ff5d6c')]


def ray_fan(g, q, colour, k, a=1., fly=None):
    """The kit's own rays from one corner: free ones run their whole reach, blocked ones stop where they hit.
    fly: seconds since the rays were drawn; a spark then runs out along each ray, again and again."""
    x0, y0 = KX + q['p'][0] * KW, KY + q['p'][1] * KH
    n = len(q['rays'])
    for j, (ex, ey, hit, _) in enumerate(q['rays']):
        kk = min(1., max(0., k * 1.6 - j / n * .6))
        if kk <= 0:
            continue
        x1, y1 = KX + ex * KW, KY + ey * KH
        if hit:
            g.line(x0, y0, x1, y1, '#ff5d6c', 2.2, a * .95, kk)
            if kk >= 1:
                g.dot(x1, y1, 3.6, '#ff5d6c', a)
        else:
            g.line(x0, y0, x1, y1, '#ffd27a', 1.8, a * .8, kk)
        if fly is not None and kk >= 1:              # a spark runs out along the ray: a short bright streak
            u = (fly / 1.6 + j * .381966) % 1.
            v = max(0., u - .09)
            g.line(mix(x0, x1, v), mix(y0, y1, v), mix(x0, x1, u), mix(y0, y1, u), '#ffe1e4' if hit else '#fffbe8', 4.2, a * min(1, u * 9) * (1 if hit else 1 - u * .6))
    g.dot(x0, y0, 7, WHITE, a * min(1, k * 4), ring='#150d26')


@L.scene("Then it paints. From every corner of the mesh, it casts 32 rays.",
         "Where rays fly free, the surface stays light. Where they are blocked, it goes dark.",
         "That shading is stored as colour.",
         lead=.3, tail=1.5, fade=(0, .3))
def paint(g, t, b):
    head(g, 4, 'Sculpting by script')
    stage_light(g)
    still = ramp(t, .05, .6)
    knight(g, 'full', 1 - still)
    stored, done = ramp(t, b[2] - .1, .9), ramp(t, b[2] + 2.0, .9)
    # three pictures of the same figure from the same place, each fading in over the one before
    put = lambda name, a: g.pic(TURN / name, KX, KY, KW, KH, a, 'contain', 0, edge=None, shadow=False)
    if done < 1:
        if stored < 1:
            put('rays_full.png', still)
        put('rays_paint.png', stored)
    put('rays_final.png', done)
    lit = rows_of(PAINT_NUMS, *([425] if t < b[0] + 1.6 else [439, 444] if t < b[1] else [447, 448, 449] if t < b[2] else [450]))
    g.code(110, 110, 950, PAINT_TEXT, 1, lit, name='tools/art3d/figkit.py  ·  paint()', nums=PAINT_NUMS, cut=74, maxsize=20, lead=1.46)
    # every corner the camera sees, then three of them with their rays
    fade = 1 - ramp(t, b[2] - .3, .6) * .78
    for j, q in enumerate(RAYS['picks']):
        g.dot(KX + q['p'][0] * KW, KY + q['p'][1] * KH, 2.1, '#fff4d6', .75 * fade * ramp(t, b[0] + 1.3 + (j * 37 % 100) / 100 * .9, .2) * (1 - ramp(t, b[1] + .2, .8) * .6))
    times = [b[0] + 2.3, b[1] + 2.45, b[1] + 3.5]
    for (i, where, what, colour), at in zip(SHOWN, times):
        q = CORNER.get(i)
        if not q:
            continue
        ray_fan(g, q, colour, ramp(t, at, 1.0), fade * (1 - done * .9), t - at - 1.0 if t > at + 1.0 else None)
    for j, ((i, where, what, colour), at) in enumerate(zip(SHOWN, [b[1] + .1, b[1] + 2.9, b[1] + 3.9])):
        q = CORNER.get(i)
        if not q:
            continue
        a = ramp(t, at, .4)
        y = 560 + j * 78
        g.dot(134, y - 10, 11, colour, a)
        g.text(162, y, '%s: %d of %d rays blocked' % (where, q['blocked'], RAYS.get('count', 32)), 33, 'demi', INK, a)
        note(g, 760, y, what, a, 31, colour)
    a = ramp(t, b[2] + .2)
    g.box(110, 800, 950, 110, PANEL, a, 16, GOLD, 1.6, True)
    g.text(146, 846, '%s corners  ×  %d rays, then a top light and worn edges' % (num(fact('knight_corners')), fact('rays')), 31, 'demi', INK, a)
    note(g, 146, 888, 'kept in the model file as a colour for every corner: no picture files at all', a, 28)
    if stored > 0:
        stage_tag(g, 'paint' if done < .5 else 'final', stored if done < .5 else done)


CHECK_TEXT, CHECK_NUMS = lines_of(ROOT / 'tools' / 'art3d' / 'glb.mjs', (14, 17), 20)


@L.scene("A checker refuses any figure that is too heavy, too tall, or uses a wrong material.", tail=1.2, lead=.4, push=.02)
def check(g, t, b):
    head(g, 4, 'Sculpting by script')
    g.code(110, 110, 1700, CHECK_TEXT, ramp(t, .1), rows_of(CHECK_NUMS, 15, 16, 17), name='tools/art3d/glb.mjs  ·  the limits', nums=CHECK_NUMS, maxsize=22, lead=1.46)
    for j, (words, key, at) in enumerate((('too heavy', 'tris, mb: triangles and megabytes', b[0] + 2.3), ('too tall', 'top, reach: how high and how far it stands', b[0] + 3.2),
                                          ('a wrong material', 'mats: only the twelve names the game knows', b[0] + 4.2))):
        a = ramp(t, at, .4)
        g.mark(134, 416 + j * 62, False, 15, a)
        g.text(166, 427 + j * 62, words, 33, 'demi', INK, a)
        note(g, 440, 427 + j * 62, key, a, 28)
    # the checker's own answers for the 14 figures
    rows = fact('checked')
    g.box(110, 590, 1700, 350, '#0c0816', ramp(t, b[0] + .6), 14, EDGE, 1.5, True)
    for j, (name, tris, mb, hgt, ok) in enumerate(rows):
        a = ramp(t, b[0] + .8 + j * .3, .25)
        x, y = 140 + (j // 7) * 850, 634 + (j % 7) * 43
        g.text(x, y, name + '.glb', 22, 'regular', '#ece4f5', a, fam=MONO)
        g.text(x + 430, y, '%s tris' % num(tris), 22, 'regular', '#f6c56a', a, 'r', MONO)
        g.text(x + 610, y, 'height %.2f' % hgt, 22, 'regular', '#b9a2ff', a, 'r', MONO)
        g.text(x + 640, y, ok, 22, 'regular', '#9fe3b0' if ok == 'PASS' else BAD, a, fam=MONO)
        g.mark(x + 740, y - 8, ok == 'PASS', 12, a)


def cell(pic, cols, rows, i):
    """Part i of a picture made of cols × rows equal parts (counted along the rows from the top left)."""
    return (i % cols / cols, i // cols / rows, (i % cols + 1) / cols, (i // cols + 1) / rows)


UNITS, EIDOLONS = PREV / 'lineup-units.png', PREV / 'lineup-eidolons-tinted.png'
TEAM = [('HELPER', 'the Morrow pair', [(UNITS, 4, 2, 1), (UNITS, 4, 2, 5)], VIOLET), ('HELPER', 'the Thorne pair', [(UNITS, 4, 2, 2), (UNITS, 4, 2, 6)], RED),
        ('HELPER', 'the Ilex pair', [(UNITS, 4, 2, 3), (UNITS, 4, 2, 7)], TEAL),
        ('HELPER', 'four creatures', [(EIDOLONS, 3, 2, 0), (EIDOLONS, 3, 2, 2), (EIDOLONS, 3, 2, 3), (EIDOLONS, 3, 2, 5)], '#e9dcc0')]
LOGS = [fact('log_review'), fact('log_hound'), fact('log_morrow')]


def thumb(g, spec, x, y, w, h, a):
    pic, cols, rows, i = spec
    g.pic(pic, x, y, w, h, a, 'cover', 8, 1.08, .5, .42, EDGE, False, cell(pic, cols, rows, i))


@L.scene("One lead agent wrote the kit and the first knight. Four helpers made the other houses, and four of the six creatures.",
         "The lead agent reviewed their work, and sent figures back to be reworked.",
         "Fourteen figures, in a little over two hours.", tail=1.6, push=.02)
def team(g, t, b):
    head(g, 4, 'Sculpting by script')
    out = 1 - ramp(t, b[2] - .3, .5)
    # the lead
    a = out * ramp(t, .15)
    g.box(560, 100, 800, 250, PANEL, a, 16, GOLD, 2, True)
    g.text(590, 146, 'LEAD AGENT', 27, 'demi', GOLD, a, fam=TITLE, track=3)
    g.wrap(590, 190, 'wrote the kit and the first knight, then the Vael champion and two creatures', 28, 330, 1.2, 'medium', INK, a)
    for j, spec in enumerate([(UNITS, 4, 2, 0), (UNITS, 4, 2, 4), (EIDOLONS, 3, 2, 1), (EIDOLONS, 3, 2, 4)]):
        thumb(g, spec, 940 + j * 102, 124, 94, 202, a * ramp(t, .35 + j * .25))
    # the helpers
    for j, (role, what, pics, colour) in enumerate(TEAM):
        x = 110 + j * 430
        named = ramp(t, b[0] + 3.2 + j * .25)
        a = out * (.3 * ramp(t, .8 + j * .12) + .7 * named)
        g.box(x, 440, 410, 250, PANEL, a, 16, colour, 1.6, True)
        g.text(x + 24, 484, role, 23, 'demi', colour, a, fam=TITLE, track=3)
        g.text(x + 24, 524, what, 30, 'demi', INK, a)
        n = len(pics)
        for i, spec in enumerate(pics):
            thumb(g, spec, x + 24 + i * (372 / n), 546, 372 / n - 8, 128, a)
        g.arrow(960, 356, x + 205, 432, MUTED, 2.5, out * named * .8, ramp(t, b[0] + 3.2 + j * .25, .5), 12)
    note(g, 1380, 300, 'the kit goes down;', out * ramp(t, b[0] + 4.4), 27)
    note(g, 1380, 334, 'pictures come back for review', out * ramp(t, b[0] + 4.4), 27)
    # the log's own lines: how it began, then the reviews
    a = out * ramp(t, .3)
    g.box(110, 726, 1700, 206, '#0c0816', a, 14, EDGE, 1.5, True)
    g.text(138, 762, 'tools/art3d/_preview/progress-figures.log', 20, 'regular', '#a497c0', a, fam=MONO)
    early = 1 - ramp(t, b[1] - .35, .3)
    for j, (ln, at) in enumerate(((fact('log_first'), 1.2), (fact('log_helpers'), b[0] + 3.4))):
        log_line(g, 138, 806 + j * 44, ln[11:], a * early * ramp(t, at, .4), 19, 1650)
    cut = 'lead: tested eidolons with house tinted to each house colour'
    for j, ln in enumerate(LOGS):
        words = ln[11:]
        if cut in words:                             # the middle of this long line is left out, and marked
            words = words[:words.index(cut) + len(cut)] + ' … ' + words[words.index('reviews sent'):]
        log_line(g, 138, 806 + j * 44, words, a * ramp(t, b[1] + .1 + j * 1.0, .4), 19, 1650)
    # all fourteen
    a = ramp(t, b[2] - .15, .6)
    z = 1 + .008 * max(0, t - b[2])
    g.pic(UNITS, 110, 110, 905, 580, a, zoom=z)
    g.pic(EIDOLONS, 1049, 110, 761, 580, a, zoom=z)
    note(g, 110, 728, 'the eight house pieces', a)
    note(g, 1049, 728, 'the six creatures, tinted to the house that summons them', a)
    g.text(110, 840, fact('log_start')[11:], 44, 'demi', MUTED, a, fam=TITLE)
    g.text(250, 840, 'the first line of the figures’ log', 30, 'medium', MUTED, a)
    g.text(110, 902, fact('log_final')[11:16], 44, 'demi', GOLD, a, fam=TITLE)
    g.text(250, 902, '“All 14 figures finished … 14 of 14 PASS”', 30, 'medium', INK, a)
    note(g, 1049, 902, '10,000 to 31,000 triangles each', a * ramp(t, b[2] + 1.2), 28)


# ── 5. scenery and the world ─────────────────────────────────────────────────
PROPS_TEXT, PROPS_NUMS = lines_of(ROOT / 'js' / 'world' / 'props.js', 2, 102, 111, 115, 117)


@L.scene("The scenery was made the same way: 63 pieces, by a second lead agent with three helpers.",
         "They are scattered over the island by rule, not by hand.",
         chapter='Scenery and the world', tail=1.0, push=.02)
def scenery(g, t, b):
    head(g, 5, 'Scenery and the world')
    out = 1 - ramp(t, b[1] - .4, .5)
    g.pic(PREV / '_sheet-all-props.png', 110, 110, 930, 820, out * ramp(t, .15), zoom=1.0 + .012 * t, cy=mix(.0, .25, min(1, t / 8)))
    a = out * ramp(t, .5)
    g.text(1100, 250, str(fact('props')), 170, 'demi', GOLD, a, fam=TITLE)
    g.text(1100, 316, 'pieces of scenery, each a Blender script', 36, 'medium', INK, a)
    g.wrap(1100, 392, 'trees, rocks, crystals, ruins, huts, wells, and six landmarks', 32, 660, 1.25, 'medium', MUTED, out * ramp(t, b[0] + 2.2))
    for j, words in enumerate(('a second lead: the kit, the sunwell, two landmarks', 'helper: flora', 'helper: minerals', 'helper: landmarks')):
        q = out * ramp(t, b[0] + 3.2 + j * .2)
        g.dot(1112, 540 + j * 56, 7, GOLD if j == 0 else MUTED, q)
        g.text(1138, 550 + j * 56, words, 31, 'demi' if j == 0 else 'medium', INK, q)
    note(g, 1100, 800, fact('props_done')[:5] + ': all 63 pass the checker', out * ramp(t, b[0] + 4.4), 29, GOLD)
    # by rule
    a = ramp(t, b[1] - .2, .5)
    g.pic(SHOT / 'looks' / 'settlements.png', 1100, 110, 710, 532, a, zoom=1.02 + .012 * max(0, t - b[1]))
    note(g, 1100, 682, 'a hamlet, set down where the rules found room', a)
    g.code(110, 110, 950, PROPS_TEXT, a, rows_of(PROPS_NUMS, 102 if t < b[1] + 1.5 else 111), name='js/world/props.js  ·  where things go', nums=PROPS_NUMS, cut=72, maxsize=20, lead=1.5)
    for j, words in enumerate(('one fixed seed, so the island is the same every time', 'not on a border, the island’s edge or a slope',
                               'not where it would hide a seat, not inside another thing')):
        q = a * ramp(t, b[1] + .7 + j * .7)
        g.mark(134, 520 + j * 64, True, 14, q)
        g.text(166, 531 + j * 64, words, 32, 'medium', INK, q)


@L.scene("The world is drawn live: the island, the water and mist, the sun and its eclipse.",
         "The figures move as whole pieces: a leap to march, a charge and three blows in a fight.",
         "And when the shadow takes a province, they sink into the dark.", tail=1.6, fade=(.3, .5))
def world(g, t, b):
    shots = [(0., [('island', 3.), SHOT / 'world-overview.png'], 'THE ISLAND, DRAWN LIVE WITH THREE.JS (OPEN SOURCE)'),
             (b[0] + 2.9, ['eclipse', ('world-title', 4.5)], 'THE SUN AND ITS ECLIPSE'),
             (b[1] - .1, ['march', ('turn', 15.7, near(.586, .402, 1.9)), 'm-march'], 'A LEAP TO MARCH'),
             (b[1] + 2.5, [('fight', .7), 'm-fight'], 'A CHARGE AND THREE BLOWS'),
             (b[2] - .1, ['swallow', 'm-swallow'], 'THE SHADOW TAKES A PROVINCE')]
    i = g.step(*[s[0] for s in shots])
    k = ramp(t, shots[i][0], .7)
    if i > 0 and k < 1:
        moving(g, shots[i - 1][1], t - shots[i - 1][0])
    used = moving(g, shots[i][1], t - shots[i][0], k)
    g.veil(0, .72)
    top_shade(g)
    head(g, 5, 'Scenery and the world')
    g.chip(110, 880, shots[i][2], GOLD, k, 22)
    if isinstance(used, str) and used.startswith('m-'):
        note(g, 1810, 906, 'pictures from the game’s own animation test', k, 25, INK, 'r')


# ── 6. the sound ─────────────────────────────────────────────────────────────
SYNTH_TEXT, SYNTH_NUMS = lines_of(ROOT / 'tools' / 'audio' / 'synth.py', (1, 3), (274, 284), dedent=False)
THEME = fact('theme')[:5]
PIECE = fact('pieces')
NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
pitch = lambda n: NAMES.index(n[:-1]) + 12 * int(n[-1])
SHOW = dict(Bb='B♭', Eb='E♭', Ab='A♭')
shown_note = lambda n: SHOW.get(n[:-1], n[:-1].replace('#', '♯'))
# the five pieces: file, the part played here (from, seconds), where the theme begins in it (beat), how the beats run,
# the notes, and the composer's own note in the code
beat = lambda key: 60 / PIECE[key]['bpm']
MUSIC = [
    dict(key='title', start=7.6, seconds=6.0, at=fact('preroll') + 8 * beat('title'), step=beat('title'), notes=THEME, octave=0, who='in the ney, a reed flute',
         says='the theme, one statement'),
    dict(key='play', start=39.62, seconds=5.0, at=fact('preroll') + 48 * beat('play'), step=beat('play'), notes=THEME, octave=0, who='in the ney, over the lyre and frame drum',
         says='ney answers with phrase A1'),
    dict(key='dusk3', start=26.3, seconds=5.0, at=fact('preroll') + 32 * beat('dusk3'), step=beat('dusk3'), notes=THEME, octave=-1, who='an octave down, in the cellos',
         says='theme, an octave down, in cellos with horn shadowing'),
    dict(key='battle', start=12.95, seconds=5.0, at=fact('preroll') + 32 * beat('battle'), step=2 * beat('battle'), notes=THEME, octave=-1, who='at half speed, in the horns',
         says='theme at half speed = the gameplay tempo, in horns'),
    dict(key='end', start=14.12, seconds=5.6, at=16 * beat('end'), step=beat('end'), notes=[[b_ - 16, d, n] for b_, d, n in fact('end_close')[:5]], octave=0,
         who='in the viol: F becomes F♯, B♭ becomes B', says='the close: F becomes F#, Eb becomes E - the shadow lifts'),
]
GAP = .42
for m_ in MUSIC:
    assert m_['says'] in (ROOT / 'tools' / 'audio' / 'music.py').read_text(), m_['says']


def music_times(t0):
    out, t = [], t0
    for m in MUSIC:
        out.append(t)
        t += m['seconds'] + GAP
    return out, t


def roll(g, x, y, w, h, m, sec=None, a=1., from_=None, span=None):
    """The theme's first five notes as bars: left to right in time, higher notes higher. sec: seconds into the part
    played (None: all lit). The bars stand where the notes sound in the file."""
    from_ = m['start'] if from_ is None else from_
    span = m['seconds'] if span is None else span
    lo, hi = pitch('D4') - 1, pitch('B4') + 2
    for j, (b_, d, n) in enumerate(m['notes']):
        t0 = m['at'] + b_ * m['step'] - from_
        t1 = t0 + d * m['step']
        if t0 > span:
            continue
        x0, x1 = x + w * max(0, t0) / span, x + w * min(span, t1) / span
        yy = y + h * (1 - (pitch(n) - lo) / (hi - lo))
        on = sec is None or sec >= t0
        changed = n not in [q[2] for q in THEME]
        colour = ('#8fe0c4' if changed else GOLD) if on else FAINT
        g.box(x0, yy - 13, max(8, x1 - x0 - 5), 26, colour, a * (1 if on else .9), 8)
        g.text(x0 + 10, yy + 9, shown_note(n), 24, 'demi', '#120a22' if on else MUTED, a, fam=TITLE)


@L.scene("Every sound in the game is computed, from sine waves and noise. There are no recordings.",
         "Five pieces of music grow from one theme, The Last Light, in D Phrygian.",
         "Listen.",
         chapter='The sound', bed=None, tail=.35, fade=(.3, 0))
def sound(g, t, b):
    head(g, 6, 'The sound')
    out = 1 - ramp(t, b[1] - .4, .45)
    g.code(110, 110, 1010, SYNTH_TEXT, out * ramp(t, .1), rows_of(SYNTH_NUMS, *([1, 3] if t < b[0] + 3 else [282, 283])), name='tools/audio/synth.py  ·  a bell', nums=SYNTH_NUMS, cut=84, maxsize=19, lead=1.42)
    # sines and noise become a bell: the game's own "your turn" bell, drawn from its file
    a = out * ramp(t, b[0] + .8)
    x, w = 1180, 630
    for j, (f, amp_) in enumerate(((1, 1.), (2, .55), (2.98, .2))):
        y = 190 + j * 92
        pts = [(x + i * w / 120, y + 30 * amp_ * math.sin(i / 120 * math.tau * 3 * f + t * 2.2) * math.exp(-i / 120 * 1.4)) for i in range(121)]
        g.poly(pts, GOLD, 3, a * ramp(t, b[0] + .9 + j * .25))
    note(g, x, 150, 'sines', a)
    rnd = np.random.default_rng(int(t * 12))
    pts = [(x + i * w / 160, 470 + rnd.uniform(-1, 1) * 26 * math.exp(-i / 160 * 9)) for i in range(161)]
    g.poly(pts, VIOLET, 2, a * ramp(t, b[0] + 1.9))
    note(g, x, 432, 'a little noise, for the strike', a * ramp(t, b[0] + 1.9))
    g.arrow(x + w / 2, 520, x + w / 2, 580, MUTED, 3, a * ramp(t, b[0] + 2.6), ramp(t, b[0] + 2.6, .4))
    g.box(x, 600, w, 190, '#0c0816', a * ramp(t, b[0] + 2.9), 14, EDGE, 1.5)
    g.wave('turn', x + 20, 620, w - 40, 150, a * ramp(t, b[0] + 2.9), min(1, max(0, (t - b[0] - 3.0) / 1.4)))
    note(g, x, 830, 'the “your turn” bell: assets/audio/turn.mp3, as it is in the file', a * ramp(t, b[0] + 2.9), 26)
    g.text(110, 900, '“No samples, no presets.”', 40, 'demi', GOLD, out * ramp(t, b[0] + 4.3), fam=ITALIC)
    # the theme
    a = ramp(t, b[1] - .15, .5)
    g.text(110, 190, 'THE LAST LIGHT', 76, 'demi', GOLD, a, fam=TITLE, track=6)
    g.text(110, 252, 'one theme, in ' + fact('key').replace('Bb', 'B♭').replace('Eb', 'E♭'), 36, 'medium', INK, a)
    g.box(110, 300, 1700, 300, PANEL, a, 16, EDGE, 1.5, True)
    m = MUSIC[0]
    lit = None if t < b[1] + .5 else (t - b[1] - .5) * 2.4
    roll(g, 150, 330, 1620, 240, m, lit, a, from_=m['at'] - .4, span=8.3)
    note(g, 110, 640, 'its first five notes, from tools/audio/music.py', a, 27)
    for j, mm in enumerate(MUSIC):
        q = a * ramp(t, b[1] + 2.0 + j * .3)
        use, name = PIECE[mm['key']]['title'].split(' - ')
        x = 110 + j * 344
        g.box(x, 700, 324, 150, PANEL, q, 14, EDGE, 1.3)
        g.text(x + 22, 742, use.upper(), 20, 'demi', MUTED, q, fam=TITLE, track=2.5)
        g.text(x + 22, 792, name, 33, 'demi', INK, q)
        g.text(x + 22, 830, '%d beats a minute' % PIECE[mm['key']]['bpm'], 24, 'medium', MUTED, q)


def music_cues(b, dur, said):
    times, _ = music_times(.45)
    return [dict(file='music-' + m['key'], at=at, start=m['start'], seconds=m['seconds'], fade=(.3, .55), gain=0.) for m, at in zip(MUSIC, times)]


def music_notes(b, dur, said):
    times, _ = music_times(.45)
    return [(at + .05, at + m['seconds'] - .1, '♪ %s: “%s”' % tuple(PIECE[m['key']]['title'].split(' - '))) for m, at in zip(MUSIC, times)]


@L.scene(music_times(.45)[1] - .45, cues=music_cues, notes=music_notes, lead=.45, tail=.25, fade=(0, .3))
def music(g, t, b):
    head(g, 6, 'The sound')
    times, _ = music_times(.45)
    i = max(0, g.step(*times))
    m, sec = MUSIC[i], t - times[i]
    k = min(ramp(sec, 0, .3), 1 - ramp(sec, m['seconds'] + GAP - .25, .25)) if i < len(MUSIC) - 1 or sec < m['seconds'] else 1
    # the five, the one that plays lit
    for j, mm in enumerate(MUSIC):
        on = j == i
        use, name = PIECE[mm['key']]['title'].split(' - ')
        y = 118 + j * 164
        g.box(110, y, 470, 146, PANEL2 if on else PANEL, 1, 14, GOLD if on else EDGE, 2.4 if on else 1.2, on)
        g.text(134, y + 40, use.upper(), 20, 'demi', GOLD if on else MUTED, 1, fam=TITLE, track=2.5)
        g.text(134, y + 88, name, 35, 'demi', INK if on or j < i else MUTED, 1)
        info = fact('measured')['music-' + mm['key']]
        g.text(134, y + 124, '%d beats a minute  ·  %s' % (PIECE[mm['key']]['bpm'], ('%d min %02d s' % divmod(round(info['seconds']), 60)) if info['seconds'] >= 60 else '%d s' % round(info['seconds'])),
               23, 'medium', MUTED, 1)
        if j < i:
            g.mark(548, y + 34, True, 11, .9)
    # the piece that plays
    use, name = PIECE[m['key']]['title'].split(' - ')
    g.box(620, 118, 1190, 802, PANEL, 1, 16, EDGE, 1.5, True)
    g.text(660, 196, name.upper(), 62, 'demi', GOLD, k, fam=TITLE, track=4)
    g.text(660, 250, 'the theme ' + m['who'], 35, 'medium', INK, k)
    note(g, 660, 296, 'in the code:  # ' + m['says'], k, 26)
    roll(g, 660, 330, 1110, 250, m, sec, k)
    g.line(660, 600, 1770, 600, FAINT, 1.5, k)
    p = min(1, max(0, sec / m['seconds']))
    info = sound_info('music-' + m['key'])
    lo, hi = m['start'] / info['seconds'], (m['start'] + m['seconds']) / info['seconds']
    g.wave('music-' + m['key'], 660, 628, 1110, 210, k, p, lo=lo, hi=hi, gain=1.5, bars=220)
    note(g, 660, 884, 'assets/audio/music-%s.mp3, from %.1f s: its real waveform' % (m['key'], m['start']), k, 25)
    g.text(1770, 884, '%d of 5' % (i + 1), 27, 'demi', MUTED, 1, 'r', TITLE)


# the eighteen effects: the order, names and words of tools/audio/sfx.py; the lengths as measured from the files
SFX = fact('sfx')
# how long each one has the screen: at least until it has died away (to a twentieth of its loudest; measured from the files)
SLOT = dict(click=.85, hover=.85, card=.9, draft=1.0, muster=.92, march=1.05, rite=1.5, vow=1.35, horn=1.95, clash=1.65, gain=1.0, track=1.15,
            turn=1.1, nightfall=3.75, swallow=3.3, victory=3.9, defeat=3.6)
SLOT['pass'] = .97


def effect_times(t0):
    out, t = [], t0
    for name, _, _ in SFX:
        out.append(t)
        t += SLOT[name]
    return out, t


EFFECTS_LINE = "And eighteen effects, tuned to the same key."


def effect_cues(b, dur, said):
    times, _ = effect_times(said[0][1] + .55)
    return [dict(file=name, at=at, start=0, seconds=None, fade=(0, 0), gain=0.) for (name, _, _), at in zip(SFX, times)]


def effect_notes(b, dur, said):
    times, end = effect_times(said[0][1] + .55)
    return [(times[0], times[14] - .1, '♪ the 18 sound effects, one after another'), (times[14], end - .4, '♪ the last four: nightfall, a province swallowed, victory, defeat')]


@L.scene(EFFECTS_LINE, effect_times(0)[1] + .2, cues=effect_cues, notes=effect_notes, lead=.5, tail=.8)
def effects(g, t, b):
    head(g, 6, 'The sound')
    times, end = effect_times(g.P[g.i]['spoken'][0][1] + .55)
    i = g.step(*times)
    a = ramp(t, .1)
    cw, ch, gx, gy = 276, 150, 14, 14
    for j, (name, peak, words) in enumerate(SFX):
        x, y = 110 + (j % 6) * (cw + gx), 110 + (j // 6) * (ch + gy)
        on, was = j == i, j < i
        sec = t - times[j]
        info = sound_info(name)
        lit = window(t, .7 + j * .15, 1.3 + j * .15, .2) if i < 0 else 0.
        g.box(x, y, cw, ch, PANEL2 if on else PANEL, a, 12, GOLD if on else blend(EDGE, GOLD, lit * .85), 2.4 if on else 1.1 + lit, on)
        g.text(x + 18, y + 38, name.upper(), 23, 'demi', GOLD if on else (INK if was else blend(MUTED, INK, lit)), a, fam=TITLE, track=2)
        g.text(x + cw - 16, y + 38, '%.2f s' % info['seconds'], 19, 'regular', MUTED, a, 'r', TITLE)
        g.wave(name, x + 18, y + 52, cw - 36, 46, a, (min(1, sec / info['seconds']) if on else 1 if was else 0), color=GOLD if on or was else blend(MUTED, GOLD, lit), dim=.55 + .45 * lit, bars=60)
        short = words if g.width(words, 20, 'regular', ITALIC) <= cw - 34 else words.split(':')[0].split(' (')[0]
        g.text(x + 18, y + 122, short, 20, 'regular', MUTED if not on else INK, a, fam=ITALIC)
    # the one that sounds, large: its real spectrum over time, low notes at the bottom
    g.box(110, 612, 1700, 318, PANEL, a, 16, EDGE, 1.5, True)
    if i < 0:
        g.text(150, 700, '18 EFFECTS', 54, 'demi', GOLD, a, fam=TITLE, track=4)
        g.wrap(150, 760, 'each computed from sines and noise in tools/audio/sfx.py, and tuned to the music’s key centre, D', 33, 1500, 1.25, 'medium', INK, a)
        return
    name, peak, words = SFX[i]
    info = sound_info(name)
    sec = t - times[i]
    k = ramp(sec, 0, .12)
    p = min(1, max(0, sec / info['seconds']))
    g.text(150, 700, name.upper(), 62, 'demi', GOLD, k, fam=TITLE, track=4)
    g.wrap(150, 756, words, 32, 520, 1.2, 'medium', INK, k)
    g.text(150, 892, '%d of 18  ·  %.2f s  ·  assets/audio/%s.mp3' % (i + 1, info['seconds'], name), 23, 'medium', MUTED, k)
    g.spectro(name, 720, 654, 1060, 184, k, p)
    g.wave(name, 720, 850, 1060, 60, k, p, bars=212)
    note(g, 1780, 642, 'its spectrum: low notes at the bottom', k * .9, 21, MUTED, 'r')


# ── 7. proof, and the limits ─────────────────────────────────────────────────
SIZES = [(SHOT / 'small' / '06-my-turn.png', 1280, 720), (SHOT / '06-my-turn.png', 1440, 900), (SHOT / 'big' / '06-my-turn.png', 1920, 1080), (SHOT / 'huge' / '06-my-turn.png', 2560, 1440)]
CLICK_LOG = (SHOT / 'logs' / 'real-clicks-vael-2560.log').read_text().split('\n')
SPEED_LOG = (SHOT / 'logs' / 'speed-retina-size.log').read_text().split('\n')


@L.scene("The tests play whole games with real mouse clicks, in a hidden browser, at four screen sizes.",
         "On the laptop it was built on, it runs at 58 to 60 frames a second, with 3.4 million triangles in every frame.",
         chapter='Proof, and the limits', bed='music-end', tail=1.0, push=.02)
def proof(g, t, b):
    head(g, 7, 'Proof, and the limits')
    out = 1 - ramp(t, b[1] - .4, .5)
    # a real game, every move of the player a real click (the pointer is drawn where it was)
    a = out * ramp(t, .15)
    if have('turn'):
        game(g, 'turn', 19.4 + t, 110, 110, 1000, 562, a, r=12, edge=EDGE)
        note(g, 110, 708, 'a real game: every move of the player is a real click on the page, in a hidden browser', a, 26)
    else:
        g.pic(SHOT / 'big' / '06-my-turn.png', 110, 110, 1000, 562, a, zoom=1 + .006 * t)
        note(g, 110, 708, 'a screen from one of the games the tests played', a, 26)
    # six games, at four sizes
    q = out * ramp(t, b[0] + .5)
    g.text(1170, 196, str(fact('real_click_games')), 110, 'demi', GOLD, q, fam=TITLE)
    g.wrap(1262, 150, 'whole games played by real clicks, each finished without a page error', 30, 540, 1.2, 'medium', INK, q)
    lit = ramp(t, b[0] + 4.3, .4)                    # "at four screen sizes"
    for j, (pic, w, h) in enumerate(SIZES):
        q = out * ramp(t, b[0] + 1.3 + j * .25)
        x, y = 1170 + (j % 2) * 328, 250 + (j // 2) * 226
        g.pic(pic, x, y, 312, 176, q, r=8, zoom=1 + .006 * t, edge=blend(EDGE, GOLD, lit), sw=1.5 + lit)
        g.text(x + 156, y + 210, '%d × %d' % (w, h), 25, 'demi', blend(MUTED, INK, lit), q, 'c', TITLE)
    # the log of one of the six
    a = out * ramp(t, b[0] + 1.9)
    g.box(110, 740, 1700, 190, '#0c0816', a, 14, EDGE, 1.5, True)
    g.text(138, 778, 'test/shots/logs/real-clicks-vael-2560.log', 20, 'regular', '#a497c0', a, fam=MONO)
    for j, (ln, at) in enumerate(((CLICK_LOG[0], 2.2), (CLICK_LOG[3], 3.0), (CLICK_LOG[4], 3.8))):
        q = a * ramp(t, b[0] + at, .3)
        log_line(g, 138, 824 + j * 40, ln, q, 21, 1560, '#9fe3b0' if j else '#cfc4e6')
        if j:
            g.mark(1766, 816 + j * 40, True, 12, q)
    # the speed, from the test's own log
    a = ramp(t, b[1] - .15, .5)
    g.pic(SHOT / 'speed-default.png', 110, 110, 1000, 646, a, zoom=1.02 + .01 * max(0, t - b[1]))
    note(g, 110, 794, 'the picture that was measured: window 1728 × 1117, default quality', a, 27)
    fps = fact('fps')
    g.text(1170, 250, '%d–%d' % tuple(fps), 150, 'demi', GOLD, a, fam=TITLE)
    g.text(1170, 310, 'frames a second', 40, 'medium', INK, a)
    q = ramp(t, b[1] + 2.4)
    g.text(1170, 470, '%.1f million' % fact('million_tris'), 104, 'demi', GOLD, q, fam=TITLE)
    g.text(1170, 528, 'triangles in every frame', 40, 'medium', INK, q)
    note(g, 1170, 600, 'measured on one Mac, a 16-inch MacBook Pro, in the hidden test', q * ramp(t, b[1] + 3.0), 26)
    note(g, 1170, 638, 'browser, at default quality; 44 to 48 at high quality', q * ramp(t, b[1] + 3.0), 26)
    g.box(110, 830, 1700, 100, '#0c0816', a, 14, EDGE, 1.5, True)
    log_line(g, 138, 872, SPEED_LOG[1], a * ramp(t, b[1] + 2.4), 21, 1640)
    log_line(g, 138, 908, SPEED_LOG[3], a * ramp(t, b[1] + .6), 21, 1640, '#9fe3b0')


@L.scene("The honest limits: when the checks were written, nobody had listened to the sound.",
         "It has run on one Mac, and nobody has judged how hard the computer players are to beat.", tail=1.3, push=.02)
def limits(g, t, b):
    head(g, 7, 'Proof, and the limits')
    g.text(110, 210, 'NOT TESTED', 70, 'demi', GOLD, ramp(t, .1), fam=TITLE, track=6)
    note(g, 110, 262, 'from the project’s README, “What was not tested”, as it stood when the checks were written', ramp(t, .3), 29)
    rows = [('How it sounds', 'The files play and are not silent. Nobody had listened to them.', b[0] + 1.5),
            ('Other computers', 'One Mac, and a hidden test browser. Other Macs, Windows, phones, touch screens: not tried.', b[1] - .15),
            ('How hard it is', 'Nobody has judged how hard the computer players are to beat.', b[1] + 1.7)]
    for j, (title, words, at) in enumerate(rows):
        a = ramp(t, at)
        y = 322 + j * 186
        g.box(110, y, 1700, 160, PANEL, a, 16, EDGE, 1.5, True)
        g.box(110, y, 8, 160, GOLD, a * ramp(t, at + .15, .5), 4)
        g.text(160, y + 66, title.upper(), 30, 'demi', GOLD, a, fam=TITLE, track=3)
        g.text(160, y + 120, words, 37, 'medium', INK, a)
    note(g, 110, 916, 'The whole list is in the README.', ramp(t, b[1] + 3.6), 27)


# ── 8. the end card ──────────────────────────────────────────────────────────
@L.scene("Everything is open source on GitHub: the game, every Blender script, every sound. The link is in the post.",
         chapter='Open source', lead=.9, tail=2.6, fade=(.6, 1.2))
def end(g, t, b):
    moving(g, ['world-title', SHOT / 'title-a.png'], t)
    g.c.drawRect(skia.Rect.MakeWH(W, H), g.paint('#07040d', .66))
    a = ramp(t, .3, .9)
    g.text(W / 2, 400, 'SOLGRAVE', 170, 'demi', GOLD, a, 'c', TITLE, track=26)
    g.line(W / 2 - 360 * a, 452, W / 2 + 360 * a, 452, GOLD, 2, a * .7)
    q = ramp(t, b[0] - .1, .6)
    g.text(W / 2, 560, 'Everything is open source (MIT) on GitHub:', 50, 'medium', INK, q, 'c')
    g.text(W / 2, 628, 'the game, every Blender script, every sound.', 50, 'medium', INK, q, 'c')
    g.text(W / 2, 716, 'Link in the post.', 46, 'demi', GOLD, ramp(t, b[0] + 4.6, .6), 'c')
    g.text(W / 2, 900, 'Made with Claude Code and Blender.  Narration: a computer voice (Kokoro).', 30, 'medium', MUTED, ramp(t, b[0] + 1.2, .8), 'c')


films = [L]
