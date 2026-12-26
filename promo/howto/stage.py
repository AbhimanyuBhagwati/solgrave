"""The stage of "Solgrave - how to play": real pictures of the real game on the kit's 2.5D stage.

The kit (kit.py, parts.py) gives the camera, the pointer, text and animation. This file adds what this film needs:

    still(), play(), foot()    a real capture as the screen: a double-density still, one of my clips, a footage clip
    view(), push()             the camera, in the game's own screen dots (1920 x 1080)
    mark(), label()            a gold outline round a panel, a small note beside a piece
    ptr(), tap(), follow()     the pointer: by hand, or along the path recorded with a clip
    line()                     a spoken line with its caption
    chapter()                  a chapter card
    sfx(), music()             the game's own sounds and music, for mix.py

Nothing here draws the game: every picture of it is a capture (build/caps, clips/, promo/footage/clips).
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.dirname(os.path.dirname(HERE)) + '/'              # the Solgrave folder
sys.path.insert(0, HERE)
import kit

kit.FONTS['head'] = (G + 'assets/fonts/Cinzel-latin.woff2',)
kit.FONTS['body'] = (G + 'assets/fonts/CormorantGaramond-latin.woff2',)
kit.FONTS['ital'] = (G + 'assets/fonts/CormorantGaramond-Italic-latin.woff2',)
from parts import *
import parts
import output
from script import L, CHAPTERS

GOLD, PALE, MIST, NIGHT = 'f0b23c', 'f6eedb', 'b9acd0', '0b0816'
theme(accent=GOLD, text=PALE, dim=MIST)
kit.COL['s'] = GOLD
backdrop('07050e', ('3a1f74', '6b3d0e', '4b2472'), .40)

K = 1600 / 1920                       # stage pixels for one dot of the game's screen
FULL = (960, 540, 1920)               # the game fills the picture
WIDE = (960, 617, 2286)               # the whole game screen with room for the caption below it
STILLS = HERE + '/build/caps/'
OLD = HERE + '/build/caps-old/'
CLIPS = HERE + '/clips/'
FOOT = G + 'promo/footage/clips/'

collection('Screen')
scr = N('screen', world, 0, 20, 1600, 900, 0)
frame(scr, -3, -3, 1606, 906, 5, 3, '57431f', z=-.006, name='screen edge')
disc(scr, 800, 500, 100, '000000', -.5, .55, 'screen shadow', soft=True).scale = (11.2, 7.6, 1)

LINES, CHAPS, SFX, MUSIC, T = [], [], [], [], {}
SHOTS, WKEYS = [], [(0., 1920.)]


def q(t):
    """A time on the picture grid: cuts of the picture and of the camera must fall on the same frame."""
    return round(t * FPS) / FPS


# ── what a still knows about itself ──────────────────────────────────────────
_json = {}


def J(name):
    if name not in _json:
        p = STILLS + name + '.json'
        _json[name] = json.load(open(p if os.path.exists(p) else OLD + name + '.json'))
    return _json[name]


def box(name, sel):
    b = J(name)['one'][sel]
    if not b:
        raise SystemExit('%s has no %s' % (name, sel))
    return b


def union(*boxes):
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return [x0, y0, max(b[0] + b[2] for b in boxes) - x0, max(b[1] + b[3] for b in boxes) - y0]


def mid(b):
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def still_file(name, hi):
    src = STILLS + name + '.png'
    if not os.path.exists(src):
        src = OLD + name + '.png'
        print('  old still used for now: ' + name)
    if hi:
        return src
    small = HERE + '/build/pics/' + name + '.png'
    if not os.path.exists(small) or os.path.getmtime(small) < os.path.getmtime(src):
        os.makedirs(HERE + '/build/pics', exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'scale=1920:1080:flags=area', small], check=True)
    return small


# ── clips ────────────────────────────────────────────────────────────────────
GUESS = dict(                                             # where things happen in a clip that is not made yet (from the previews)
    title=dict(dur=6.6), muster=dict(dur=7.4, chosen=2.0, placed=3.75),
    closeups=dict(dur=12.8, **{'the camera leaves for Glasswaste': 5.6, 'the Glass Seraph in view': 8.2}),
    march=dict(dur=6.6, march=0.9, **{'from': 1.9}, to=4.0), look=dict(dur=10.2, **{'drag: the land moves': 1.15, 'scroll: closer': 2.8,
               'right-drag: the view turns': 4.1, 'H: the whole board comes back': 6.3}),
    raidfree=dict(dur=7.5, raid=2.0, province=3.7), battle=dict(dur=22., raid=1.8, province=3.5, sheet=4.6, committed=8.3, turned=10.4, result=13.6, **{'continue': 19.5}),
    nightfall=dict(dur=12.5, swallow=4.0, ledger=9.5))
_info = {}
ONLY = [k for k in os.environ.get('HOWTO_CLIPS', '').split(',') if k]      # a render may be told which of my clips to use (those that were whole when it began)


def info(name):
    """What is known about one of my clips: its length, its named moments, its sounds and the pointer's path."""
    if name in _info:
        return _info[name]
    p, d = CLIPS + name, dict(GUESS.get(name, {}))
    d.update(ok=os.path.exists(p + '.mp4') and os.path.exists(p + '.meta.json') and (not ONLY or name in ONLY), sounds=[], cursor=None, where=[])
    if d['ok']:
        d['dur'] = json.load(open(p + '.meta.json'))['frames'] / 60
        if os.path.exists(p + '.events.json'):
            ev = json.load(open(p + '.events.json'))
            d['sounds'] = ev.get('sounds', [])
            for m in ev.get('marks', []):
                if m['label'].startswith('where '):
                    d['where'].append((m['t'], json.loads(m['label'][6:])))
                else:
                    d[m['label']] = m['t']
        if os.path.exists(p + '.cursor.json'):
            d['cursor'] = json.load(open(p + '.cursor.json'))
    else:
        print('  clip not made yet: ' + name)
    _info[name] = d
    return d


_pending = [None]


def _flush(t_next):
    """The clip that was playing is replaced at t_next. Only now is it known how much of it is seen, so only now are
    its sounds put into the film and the pointer given its recorded path: nothing of the clip goes on after the cut."""
    p, _pending[0] = _pending[0], None
    if not p:
        return
    d, t, src = p['d'], p['t'], p['src']
    dur = min(p['dur'], max(0., t_next - t))
    if p['sounds']:
        for s in d['sounds']:
            if src <= s['t'] < min(src + dur, p['quiet_after'] or 1e9) and s['sound'] != 'hover':
                sfx(t + s['t'] - src, s['sound'], s['vol'] * p['level'])
    if p['pointer'] and d['cursor']:
        follow(d['cursor'], t, src, dur if p['pointer_to'] is None else min(dur, p['pointer_to'] - src))


def still(name, t, fade=0.):
    """A still of the game is the screen from t on (until the next still or clip)."""
    _flush(q(t) + fade)
    SHOTS.append(dict(kind='still', name=name, t0=q(t), fade=fade))


def play(name, t, src=0., dur=None, fade=0., fallback=None, sounds=True, pointer=True, level=1., pointer_to=None, quiet_after=None):
    """One of my clips plays on the screen from t, starting src seconds into it; after dur seconds its last picture stays.
    Its sounds are put into the film and the pointer follows the recorded path (until pointer_to seconds into the clip,
    if given), both only for as long as the clip is on the screen. quiet_after: the clip's sounds later than this many
    seconds into it are left out (the rivals' moves that follow mine: one idea at a time). Returns what is known about the clip."""
    d, t = info(name), q(t)
    if not d['ok']:
        if fallback:
            still(fallback, t, fade)
        return d
    _flush(t + fade)
    dur = min(dur if dur is not None else 1e9, d['dur'] - src)
    SHOTS.append(dict(kind='clip', path=CLIPS + name + '.mp4', name=name, t0=t, fade=fade, src=src, dur=dur))
    _pending[0] = dict(d=d, t=t, src=src, dur=dur, sounds=sounds, pointer=pointer, level=level, pointer_to=pointer_to, quiet_after=quiet_after)
    return d


def freeze(name, t, src=0., fade=0.):
    """One picture of one of my clips stands as a still from t (before the clip runs, or to stop on)."""
    d = info(name)
    if not d['ok']:
        return
    _flush(q(t) + fade)
    n = int(round(src * 60))
    out = HERE + '/build/pics/%s-f%05d.png' % (name, n)
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(CLIPS + name + '.mp4'):
        os.makedirs(HERE + '/build/pics', exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', CLIPS + name + '.mp4', '-vf', 'select=eq(n\\,%d)' % n, '-frames:v', '1', out], check=True)
    SHOTS.append(dict(kind='still', name='%s frame %d' % (name, n), path=out, t0=q(t), fade=fade))


def run(name, t_show, t_sync, moment=None, until=None, fallback=None, **kw):
    """One of my clips is on the screen from t_show, timed so that its named moment falls at t_sync (no moment: its
    first picture). Before its first picture is due, that picture stands still. Returns what is known about the clip,
    and the film time of the clip's first picture (None when the clip is not made yet: then the fallback still shows)."""
    d = info(name)
    if not d['ok']:
        if fallback:
            still(fallback, t_show)
        return d, None
    c0 = t_sync - (d[moment] if moment else 0.)
    if c0 > t_show + 1 / FPS:
        freeze(name, t_show, 0.)
    start = max(c0, t_show)
    play(name, start, src=max(0., t_show - c0), dur=(until - start) if until else None, **kw)
    return d, c0


def foot(name, t, src=0., dur=None, fade=0.):
    """A clip of the footage maker (the world alone) plays on the screen from t."""
    _flush(q(t) + fade)
    p = FOOT + name + '.mp4'
    n = json.load(open(FOOT + name + '.meta.json'))['frames'] / 60
    SHOTS.append(dict(kind='clip', path=p, name=name, t0=q(t), fade=fade, src=src, dur=min(dur or 1e9, n - src)))


def _movie(path, t0, src, dur, z, name):
    img = bpy.data.images.load(path, check_existing=False)       # its own copy: the same clip may play twice, from different places
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    out, em, obj_, tr, mix, tex = (new('ShaderNode' + k) for k in ('OutputMaterial', 'Emission', 'ObjectInfo', 'BsdfTransparent', 'MixShader', 'TexImage'))
    tex.image, tex.extension = img, 'EXTEND'
    u, first = tex.image_user, int(round(src * 60))
    u.frame_start, u.frame_offset, u.frame_duration = frame_no(t0), first, max(1, min(img.frame_duration - first, int(round(dur * 60))))
    u.use_auto_refresh, u.use_cyclic = True, False
    link(tex.outputs['Color'], em.inputs['Color'])
    link(obj_.outputs['Alpha'], mix.inputs[0])
    link(tr.outputs[0], mix.inputs[1])
    link(em.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'                       # a cross-fade must be a true blend: dithering speckles it
    pts = kit._round(1600, 900, 0, 9)
    me = kit._mesh(name, [(a, b, 0) for a, b in pts], [tuple(range(len(pts)))], m)
    iw, ih = img.size
    k = min(iw / 1600, ih / 900)
    uv = me.uv_layers.new(name='UVMap').data
    for i, (a, b) in enumerate(pts):
        uv[i].uv = (.5 + a * 100 * k / iw, .5 + b * 100 * k / ih)
    return kit.leaf(scr, me, name, 800, 450, z)


def _w_at(t):
    a = [k for k in WKEYS if k[0] <= t]
    b = [k for k in WKEYS if k[0] > t]
    if not b:
        return a[-1][1]
    (t0, w0), (t1, w1) = a[-1], b[0]
    return w0 + (w1 - w0) * (t - t0) / max(t1 - t0, 1e-6)


def build_shots(end):
    """Makes the screen's pictures. A still the camera goes close to is taken at double density, the others at 1920."""
    collection('Screen')
    SHOTS.sort(key=lambda s: s['t0'])
    WKEYS.sort()
    for i, s in enumerate(SHOTS):
        nxt = SHOTS[i + 1] if i + 1 < len(SHOTS) else None
        s['t1'] = nxt['t0'] + nxt['fade'] if nxt else end + 1
        s['z'] = .002 * (i % 2)
        if s['kind'] == 'still':
            closest = min([_w_at(s['t0']), _w_at(s['t1'])] + [w for t, w in WKEYS if s['t0'] <= t <= s['t1']])
            s['o'] = picture(scr, s.get('path') or still_file(s['name'], closest < 1750), 0, 0, 1600, 900, z=s['z'], name='still ' + s['name'])
            s['o'].data.materials[0].surface_render_method = 'BLENDED'
        else:
            s['o'] = _movie(s['path'], s['t0'], s['src'], s['dur'], s['z'], 'clip ' + s['name'])
        show(s['o'], s['t0'], s['t1'])
        if s['fade'] and i:
            if s['z'] > SHOTS[i - 1]['z']:
                fade_in(s['o'], s['t0'], s['t0'] + s['fade'])
            else:
                fade(SHOTS[i - 1]['o'], s['t0'], s['t0'] + s['fade'], 0.)


# ── camera, in the game's screen dots ────────────────────────────────────────
_cam_end = [0.]
CAMV = []                                                  # every camera move, in order: (from, to, width in the game's dots)


def _cam_w(t):
    """How wide the picture is at t, in the game's dots (a move counts from its start)."""
    w = 1920.
    for a, b, v in CAMV:
        if a <= t + 1e-6:
            w = v
    return w


def view(t0, t1, cx, cy, w, ease='io'):
    t0, t1 = q(t0), q(t1)
    if t0 < _cam_end[0] - 1e-6:
        print('  camera moves overlap at %.2f s (the one before ends at %.2f s)' % (t0, _cam_end[0]))
    _cam_end[0] = max(_cam_end[0], t1)
    cam(t0, t1, cx * K, cy * K + 20, w * K, ease=ease)
    CAMV.append((t0, t1, w))
    WKEYS.append((t0, WKEYS[-1][1] if t1 > t0 else w))
    WKEYS.append((t1, w))


def cut(t, cx, cy, w):
    view(t, t, cx, cy, w)


def push(t0, t1, a, b, ease='lin'):
    """From one framing to another between two cuts."""
    cut(t0, *a)
    view(t0, t1, *b, ease=ease)


def around(b, w, up=.42, low=None):
    """A framing w dots wide that has the box b a little above the middle (the caption is below), kept on the screen.
    The picture may go a little past the screen's lower edge, so that panels at the very bottom stand above the caption."""
    h = w * 9 / 16
    cx, cy = mid(b)
    cy += (.5 - up) * h
    cx = min(max(cx, w / 2 - 30), 1920 - w / 2 + 30)
    cy = min(max(cy, h / 2 - 30), 1080 - h / 2 + (h * .16 if low is None else low))
    return cx, cy, w


# ── outlines and notes ───────────────────────────────────────────────────────
collection('Marks')


def mark(t0, t1, b, pad=7, col=GOLD, r=9, line_=4.2):
    """A gold outline round a box of the game's screen from t0 to t1."""
    x, y, w, h = (b[0] - pad) * K, (b[1] - pad) * K, (b[2] + 2 * pad) * K, (b[3] + 2 * pad) * K
    th = line_ * parts.CAM['W'] / 1920
    n = N('mark', scr, x, y, w, h, .03)
    sh = frame(n, -th * .5, -th * .5, w + th, h + th, r * K + th * .5, th * 2.2, '000000', z=-.004, alpha=.32, name='mark shade')
    sh.data.materials[0] = kit.mat('000000', blend=True)
    frame(n, 0, 0, w, h, r * K, th, col, name='mark line')
    pop(n, t0, .26, .93, 'out')
    unpop(n, t1 - .2, .2)
    return n


def label(t0, t1, pts, words, side=1, F=27, gap=64):
    """A small note beside something in the world, joined to it by a line. pts: [(t, x, y)] where the thing is on the
    game's screen as time goes on; side 1 puts the note on its right, -1 on its left."""
    f = F * parts.CAM['W'] / 1920
    g = gap * parts.CAM['W'] / 1920
    head, _, rest = words.partition(' · ')
    wh = width(head.upper(), 'head', f * .74)
    w = wh + (width(rest, 'body', f) + f * .5 if rest else 0) + f * 1.3
    h = f * 1.8
    n = N('label ' + words, scr, 0, 0, w, h, .04)
    plate(n, 0, 0, w, h, '120d20', r=h * .3, alpha=.92, blend=True, name='label back')
    frame(n, 0, 0, w, h, h * .3, max(1.2, f * .06), 'd9a136', z=.004, name='label edge')
    text(n, head.upper(), f * .65, h * .67, f * .74, GOLD, 'head', .008)
    if rest:
        text(n, rest, f * .65 + wh + f * .5, h * .67, f, PALE, 'body', .008)
    x0 = -g if side > 0 else w
    th = max(1.6, f * .09)
    plate(n, x0, h / 2 - th / 2, g, th, 'd9a136', z=.006, name='label line')
    disc(n, -g if side > 0 else w + g, h / 2, f * .24, GOLD, .008, name='label dot')
    show(n, t0, t1)
    place = lambda x, y: (x * K + (g if side > 0 else -g - w), y * K - h / 2)
    pts = [p for p in pts if t0 - 1 <= p[0] <= t1 + 1] or pts[:1]
    move(n, pts[0][0], pts[0][0], *place(*pts[0][1:]))
    for a_, b_ in zip(pts, pts[1:]):
        move(n, a_[0], b_[0], *place(*b_[1:]), ease='lin')
    fade_in(n, t0, t0 + .25)
    fade(n, t1 - .25, t1, 0.)
    return n


# ── the pointer ──────────────────────────────────────────────────────────────
PZ = .05


def ptr(t0, t1, x, y):
    """The pointer goes to a place on the game's screen."""
    cursor.to(t0, t1, x * K, y * K + 20, PZ)


def tap(t, sound_='click', vol=.5):
    cursor.click(t, quiet=True, col='ffe7ad')
    if sound_:
        sfx(t, sound_, vol)


def seen(t0, t1):
    show(cursor.n, t0, t1)


def follow(cu, t, src, dur):
    """The pointer takes the path that was recorded with a clip (a hidden browser draws no pointer)."""
    f0 = int(round(src * 60))
    f1 = min(len(cu['x']) - 1, f0 + int(round(dur * 60)))
    if f1 <= f0:
        return
    t_end = t + (f1 - f0) / 60
    seen(t, t_end)
    n = cursor.n
    X = lambda f: (cu['x'][f] * K - 800) / 100
    Y = lambda f: (470 - cu['y'][f] * K - 20) / 100
    key(n, 'location', 0, t, t, X(f0))
    key(n, 'location', 1, t, t, Y(f0))
    key(n, 'location', 2, t, t, PZ)
    last = f0
    for f in range(f0 + 2, f1 + 1, 2):
        if cu['x'][f] != cu['x'][last] or cu['y'][f] != cu['y'][last] or f + 2 > f1:
            if f - last > 2:                              # it stood still: stay there until just before it moves again
                key(n, 'location', 0, t + (last - f0) / 60, t + (f - 2 - f0) / 60, X(last), 'lin')
                key(n, 'location', 1, t + (last - f0) / 60, t + (f - 2 - f0) / 60, Y(last), 'lin')
                last = f - 2
            key(n, 'location', 0, t + (last - f0) / 60, t + (f - f0) / 60, X(f), 'lin')
            key(n, 'location', 1, t + (last - f0) / 60, t + (f - f0) / 60, Y(f), 'lin')
            last = f
    cursor.x, cursor.y, cursor.z = cu['x'][f1] * K, cu['y'][f1] * K + 20, PZ
    # its size: the same on the picture however close the camera is, also while the camera moves; and its clicks
    ev = [(a, 0, b, w) for a, b, w in CAMV if t < a < t_end]
    ev += [(t + (c['frame'] - f0) / 60, 1, c, None) for c in cu['clicks'] if f0 <= c['frame'] <= f1 and 'up' not in c['what']]
    scale(n, t, t, _cam_w(t) * K / 1750)
    W0 = parts.CAM['W']
    for a, kind, b, w in sorted(ev, key=lambda e: (e[0], e[1])):
        if kind == 0:
            scale(n, a, max(a, min(b, t_end)), w * K / 1750)
        else:
            parts.CAM['W'] = _cam_w(a) * K
            x, y, z = cursor.x, cursor.y, cursor.z
            cursor.x, cursor.y = b['x'] * K, b['y'] * K + 20
            cursor.click(a, quiet=True, col='ffe7ad')
            cursor.x, cursor.y, cursor.z = x, y, z
    parts.CAM['W'] = W0


# ── sound ────────────────────────────────────────────────────────────────────
def sfx(t, name, vol=.8):
    """One of the game's own sound effects (assets/audio/NAME.mp3) at t; vol is the level the game gives it."""
    SFX.append((round(t, 3), name, round(vol, 3)))


def music(t, name):
    """The game's music changes to this piece at t (it cross-fades, as in the game)."""
    MUSIC.append((round(t, 3), name))


# ── spoken lines and their captions ──────────────────────────────────────────
collection('Camera and captions')


def shown(s):
    return re.sub(r'\{([^|{}]*)\|[^{}]*\}', r'\1', s)


def caption(t0, t1, words, F=43, tint=None):
    """The spoken line at the bottom, its first words in gold when they name the thing."""
    rows = [words]
    if tint:
        kit.COL['h'] = tint
    if width(words, 'body', F) > 1540:
        cuts = [i for i, c in enumerate(words) if c == ' ']
        i = min(cuts, key=lambda i: abs(width(words[:i], 'body', F) - width(words[i + 1:], 'body', F)) - (40 if words[i - 1] in ',.:;' else 0))
        rows = [words[:i], words[i + 1:]]
    gold = re.match(r'^[^:]{2,26}:', rows[0])
    w = max(width(r, 'body', F) for r in rows) + 92
    h = 30 + 54 * len(rows)
    y = 1047 - h                                            # a caption of two rows grows upward: its lower edge stays where it is
    n = N('caption: ' + words[:28], hud, 960 - w / 2, y, w, h, 0)
    plate(n, 0, 0, w, h, '0c0917', r=20, z=-.12, alpha=.95, blend=True, name='caption back')       # dark enough to read over the game's own cards
    frame(n, 0, 0, w, h, 20, 1.5, '54452a', z=-.1, name='caption edge')
    for i, r in enumerate(rows):
        if i == 0 and gold:
            r = '[%s]' % ('h' if tint else 's') + r[:gold.end()] + '[/]' + r[gold.end():]
        text(n, r, w / 2, 58 + 54 * i, F, PALE, 'body', 0, 'CENTER')
    show(n, t0, t1)
    fade_in(n, t0, t0 + .2)
    fade(n, t1 - .16, t1, 0.)
    parts.CAPS.append((round(t0, 3), round(t1, 3), words, ''))


def line(k, t, gap=.32, tint=None, cap=True):
    """Speaks the line k of script.py from t, with its caption (its first words in the colour tint, or gold).
    Returns when the next thing may begin."""
    t = round(t, 3)
    end = say(t, L[k])
    T[k] = (t, end)
    if cap:
        caption(t - .06, end + .16, shown(L[k]), tint=tint)
    LINES.append((t, end, shown(L[k]), k))
    return end + gap


def length(k):
    """How long the spoken line k is, in seconds."""
    w = L[k]
    return parts._voice[w]['seconds'] if w in parts._voice else len(w) / 15.5 + .3


def at(k, part=0., plus=0.):
    """A moment in a spoken line: part 0 is its start, 1 its end."""
    a, b = T[k]
    return a + (b - a) * part + plus


# ── chapter cards ────────────────────────────────────────────────────────────
ROMAN = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII')


def chapter(t, i, hold=1.55, card=True):
    """The card of chapter i (0 is the first) from t. Returns when the chapter's first line may begin."""
    CHAPS.append((round(max(t, 0), 3), CHAPTERS[i][1]))
    if not card:
        return t
    t1 = t + hold
    d = plate(hud, -60, -60, 2040, 1200, '06040c', z=-1.2, alpha=1., blend=True, name='chapter dim')
    show(d, t, t1 + .3)
    fade_in(d, t, t + .3, .87)
    fade(d, t1 - .05, t1 + .3, 0.)
    n = N('chapter ' + CHAPTERS[i][1], hud, 0, 400, 1920, 280, .1)
    plate(n, -60, -4, 2040, 288, '06040c', z=-.03, alpha=.8, blend=True, name='chapter band')          # the title reads over anything
    plate(n, -60, -4, 2040, 1.5, '54452a', z=-.02, name='chapter band line')
    plate(n, -60, 282.5, 2040, 1.5, '54452a', z=-.02, name='chapter band line')
    a = text(n, ROMAN[i], 960, 74, 38, 'd9a136', 'head', 0, 'CENTER')
    plate(n, 960 - 46, 96, 92, 2, 'b4862f', name='chapter rule')
    b = text(n, CHAPTERS[i][1].upper(), 960, 196, 82, PALE, 'head', 0, 'CENTER')
    b.data.space_character = 1.12
    show(n, t, t1 + .25)
    preset(n, 'location', 1, n.o.location[1] - .12)
    move(n, t + .05, t + .6, y=400, ease='out')
    fade_in(n, t + .05, t + .4)
    fade(n, t1 - .1, t1 + .22, 0.)
    sfx(t + .1, 'turn', .32)
    return t1 + .2


def hint(t0, t1, words, cap=None):
    """A small note at the top of the picture: what the hand is doing (drag, scroll), or a key."""
    F = 36
    kw = 74 if cap else 0
    w = width(words, 'body', F) + 76 + kw
    n = N('hint ' + words, hud, 960 - w / 2, 112, w, 68, 0)
    plate(n, 0, 0, w, 68, '0e0a1b', r=34, z=-.12, alpha=.88, blend=True, name='hint back')
    frame(n, 0, 0, w, 68, 34, 1.6, 'cf9a35', z=-.1, name='hint edge')
    if cap:                                                 # a key, in the film's own look
        plate(n, 14, 9, 50, 50, '241a3d', r=11, z=.02, name='hint key')
        frame(n, 14, 9, 50, 50, 11, 1.8, 'cf9a35', z=.03, name='hint key edge')
        text(n, cap, 39, 46, 30, GOLD, 'head', .04, 'CENTER')
    text(n, words, (w + kw) / 2, 46, F, PALE, 'body', 0, 'CENTER')
    show(n, t0, t1)
    fade_in(n, t0, t0 + .2)
    fade(n, t1 - .18, t1, 0.)


# ── the film's own first and last words ──────────────────────────────────────
def end_card(t, hold=5.6):
    """SOLGRAVE and where to find it, over the living world, then dark. Returns the film's end."""
    end = t + hold
    d = plate(hud, -60, -60, 2040, 1200, '06040c', z=-1.2, alpha=1., blend=True, name='end dim')
    show(d, t, end + 1)
    fade_in(d, t, t + .8, .74)
    n = N('end card', hud, 0, 262, 1920, 520, .1)
    a = text(n, 'SOLGRAVE', 960, 130, 132, GOLD, 'head', 0, 'CENTER')
    a.data.space_character = 1.28
    plate(n, 960 - 70, 172, 140, 2, 'b4862f', name='end rule')
    text(n, 'Open source (MIT) on GitHub.', 960, 262, 50, PALE, 'body', 0, 'CENTER')
    text(n, 'Get it there and play it in your browser.', 960, 334, 50, PALE, 'body', 0, 'CENTER')
    text(n, 'Link in the post.', 960, 412, 44, 'e2b660', 'body', 0, 'CENTER')
    show(n, t + .3, end + 1)
    fade_in(n, t + .3, t + 1.0)
    s = text(hud, 'Made with Claude Code and Blender. Narration: a computer voice (Kokoro).', 960, 1030, 30, 'a79cbd', 'ital', .1, 'CENTER')
    show(s, t + .9, end + 1)
    fade_in(s, t + .9, t + 1.5)
    o = plate(hud, -80, -80, 2080, 1240, '05040a', z=1.2, blend=True, name='fade to dark')
    show(o, end - 1., end + 1)
    fade_in(o, end - .9, end - .05)
    return end


# ── the picture settings this film needs ─────────────────────────────────────
_finish = parts.finish


def finish(name='Tour'):
    """The kit's own settings, then two changes: the camera does not sway (a real capture must stand dot on dot),
    and the picture filter is tight (the kit's soft filter blurs a screenshot's small letters)."""
    _finish(name)
    scene.render.filter_size = .6
    for fc in parts.sway.o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for m in list(fc.modifiers):
            fc.modifiers.remove(m)


output.finish = finish


def done(end, name):
    """The last line of tour.py: builds the screen, writes what mix.py and subs.py need, and hands over to the kit."""
    _flush(end)
    build_shots(end)
    json.dump(dict(end=end, name=name, lines=LINES, chapters=sorted(CHAPS), sfx=sorted(SFX), music=sorted(MUSIC), said=sorted(parts.SAID)),
              open(HERE + '/build/film.json', 'w'), indent=0)
    print('  %d shots, %d spoken lines, %d sounds of the game, %d chapters' % (len(SHOTS), len(LINES), len(SFX), len(CHAPS)))
    output.run(end, name)
