"""The lesson engine of the blender-lesson-video skill, dressed for Solgrave: dusk, gold on deep violet, the game's
own fonts (Cinzel for titles, Cormorant Garamond for text), no robot. A film is a list of scenes; a scene is a few
spoken lines plus a function that draws one picture at time t. The voice comes first: every line is spoken,
measured, and the drawing is told when each line starts (its beats), so the pictures move with the words.

    L = Lesson('making', 'How Solgrave was made', GOLD, voice='bm_george')

    @L.scene("First line.", "Second line.", chapter='The idea')
    def idea(g, t, b):                       # g: the pen, t: seconds into the scene, b: when each line starts
        g.full(SHOT / 'big/06-my-turn.png', zoom=1 + .03 * t)

    films = [L]                              # make.py looks for this

Added to the kit's engine: real pictures (pic, full), clips of real footage (footage), sound drawn from the file
(wave, spectro), chapters, sound cues for the mix (scene(..., cues=...)), and silent captions for sounds
(scene(..., notes=...)). Drawing is done with skia at 1920 x 1080, 30 pictures a second, on the processor only.
"""
import functools
import json
import math
import os
import pathlib
import re
import sys

import numpy as np
import skia

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent                       # the Solgrave project folder (read only for this film)
sys.path.insert(0, str(HERE))
W, H, FPS = 1920, 1080, 30
BUILD = HERE / 'build'
CLIPS = BUILD / 'clips'
VOICE = HERE / 'voice'

# ── colours: dusk, gold on deep violet (promo/BRIEF.md, rule 7) ──────────────
BG, BG2 = '#150d26', '#0a0613'
INK, MUTED, FAINT, PALE, WHITE = '#f3ead9', '#b6a9cc', '#3d3058', '#2a1f45', '#ffffff'
PANEL, PANEL2, EDGE = '#1c1331', '#261a42', '#4a3a6e'
GOLD, VIOLET, RED, TEAL = '#f0b23c', '#9a7bff', '#e5484d', '#2fc6a4'           # Vael, Morrow, Thorne, Ilex
HOUSE = dict(vael=GOLD, morrow=VIOLET, thorne=RED, ilex=TEAL)
GOOD, BAD, GREY = '#63d391', '#e5484d', '#8d82a3'
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = VIOLET, '#f08a3c', TEAL, GOLD, '#e58ac0', GOOD


def ease(x):
    x = min(1., max(0., x))
    return 1 - (1 - x) ** 3


def smooth(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def ramp(t, a, d=.6):
    """0 before a, then up to 1 over d seconds: the usual way to fade something in at a moment."""
    return ease((t - a) / d) if d else float(t >= a)


def window(t, a, z, d=.5, out=None):
    """1 between a and z, fading in over d before... after a, and out over `out` (or d) before z."""
    return min(ramp(t, a, d), 1 - ramp(t, z - (out or d), out or d))


def mix(a, b, k):
    return a + (b - a) * k


def col(h, a=1.):
    h = h.lstrip('#')
    return skia.Color(int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(255 * min(1, max(0, a))))


def blend(a, b, k):
    f = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join('%02x' % round(mix(x, y, k)) for x, y in zip(f(a), f(b)))


# ── letters: the game's own fonts, read where they are ───────────────────────
FONTS = ROOT / 'assets' / 'fonts'
TITLE, SERIF, ITALIC = 'Cinzel', 'Cormorant', 'CormorantItalic'
_FILE = {TITLE: FONTS / 'Cinzel-latin.woff2', SERIF: FONTS / 'CormorantGaramond-latin.woff2',
         ITALIC: FONTS / 'CormorantGaramond-Italic-latin.woff2'}
_fonts = skia.FontMgr.RefDefault()


def family(*names):
    return next((n for n in names if _fonts.matchFamily(n).count()), names[-1])


SANS = SERIF
MONO = family('Menlo', 'SF Mono', 'JetBrains Mono', 'Consolas', 'DejaVu Sans Mono', 'Courier New')
WEIGHT = dict(light=300, regular=400, medium=500, demi=600, bold=700, black=900)
_WGHT = 2003265652                               # the 'wght' axis of a variable font


@functools.lru_cache(None)
def face(fam, weight):
    if fam in _FILE:
        tf = skia.Typeface.MakeFromFile(str(_FILE[fam]))
        if fam == ITALIC:
            return tf
        lo, hi = (400, 900) if fam == TITLE else (300, 700)
        C = skia.FontArguments.VariationPosition.Coordinate
        args = skia.FontArguments()
        args.setVariationDesignPosition(skia.FontArguments.VariationPosition(
            skia.FontArguments.VariationPosition.Coordinates([C(_WGHT, float(min(hi, max(lo, weight))))])))
        return tf.makeClone(args)
    return skia.Typeface(fam, skia.FontStyle(weight, 5, skia.FontStyle.kUpright_Slant))


@functools.lru_cache(None)
def font(size, w='regular', fam=None):
    f = skia.Font(face(fam or SERIF, WEIGHT[w]), size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setHinting(skia.FontHinting.kNone)            # so that letters do not jump when the picture moves slowly
    f.setLinearMetrics(True)
    return f


@functools.lru_cache(None)
def has(ch, fam):
    return font(30, 'regular', fam).unicharToGlyph(ord(ch)) != 0


_SYMBOLS = ('Helvetica Neue', 'STIX Two Math', 'Arial Unicode MS', 'Apple Symbols', 'Menlo')


@functools.lru_cache(4000)
def runs(t, fam):
    """Text as (font family, text, size factor) pieces. Cormorant's figures are old-style (its 1 looks like an I),
    so numbers inside serif text are set in Cinzel, a little smaller; signs a font lacks come from a system font."""
    out = []
    for i, ch in enumerate(t):
        f, k = fam, 1.
        if fam in (SERIF, ITALIC) and (ch.isdigit() or (ch in '.,:' and 0 < i < len(t) - 1 and t[i - 1].isdigit() and t[i + 1].isdigit())):
            f, k = TITLE, .86
        elif not (ch.isascii() or has(ch, fam)):
            f = next((x for x in _SYMBOLS if _fonts.matchFamily(x).count() and has(ch, x)), fam)
        if out and out[-1][0] == f and out[-1][2] == k:
            out[-1][1] += ch
        else:
            out.append([f, ch, k])
    return tuple((a, b, c) for a, b, c in out)


# ── code and pictures ────────────────────────────────────────────────────────
KEYWORDS = set('def import from lambda and or not None True False class with return if else elif for in while break continue '
               'try except raise yield async await pass const let var function new this of throw'.split())
TOKEN = re.compile(r'(//.*|#(?!\[).*)|("[^"]*"|\'[^\']*\')|(\b\d[\d_.]*\b)|([A-Za-z_][A-Za-z0-9_]*!?)|(\s+)|(.)')
CODE = dict(c='#8478a0', s='#8fe0c4', n='#f6c56a', k='#b9a2ff', t='#f3d9a0', x='#ece4f5')
SMOOTH = skia.SamplingOptions(skia.CubicResampler.Mitchell())
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


@functools.lru_cache(160)
def image(path):
    m = skia.Image.open(str(path))
    if m is None:
        raise SystemExit('this picture cannot be read: %s' % path)
    return m


@functools.lru_cache(6)
def frame_image(path):
    return skia.Image.open(str(path))


@functools.lru_cache(64)
def clip_info(name):
    """A clip of real footage, cut into pictures by prep.py: build/clips/NAME/0001.jpg … and NAME.json."""
    return json.loads((CLIPS / (name + '.json')).read_text())


@functools.lru_cache(64)
def sound_info(name):
    """The shape of a sound, measured from its file by prep.py: build/sound/NAME.json (and NAME.png, its spectrum)."""
    return json.loads((BUILD / 'sound' / (name + '.json')).read_text())


@functools.lru_cache(1)
def backdrop():
    """Dusk: deep violet falling to near black, a low warm glow, darker corners."""
    s = skia.Surface(W, H)
    with s as c:
        p = skia.Paint()
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [col('#1d1236'), col('#120a22'), col('#08050f')], [0, .55, 1]))
        c.drawRect(skia.Rect.MakeWH(W, H), p)
        p = skia.Paint()
        p.setShader(skia.GradientShader.MakeRadial(skia.Point(W * .78, -H * .25), H * 1.25, [col(GOLD, .13), col(GOLD, .04), col(GOLD, 0)], [0, .5, 1]))
        c.drawRect(skia.Rect.MakeWH(W, H), p)
        p = skia.Paint()
        p.setShader(skia.GradientShader.MakeRadial(skia.Point(W * .1, H * 1.2), H * 1.1, [col(VIOLET, .10), col(VIOLET, 0)], [0, 1]))
        c.drawRect(skia.Rect.MakeWH(W, H), p)
        p = skia.Paint()
        p.setShader(skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), W * .68, [col('#000000', 0), col('#000000', 0), col('#000000', .42)], [0, .62, 1]))
        c.drawRect(skia.Rect.MakeWH(W, H), p)
    return s.makeImageSnapshot()


# ── the pen ──────────────────────────────────────────────────────────────────
class Pen:
    """Draws one picture. Every call takes a, an opacity, so anything can fade in: a=ramp(t, b[1])."""

    def __init__(s, canvas):
        s.c = canvas

    def at(s, film, i, plan, t):
        s.film, s.i, s.P, s.t, s.b, s.T = film, i, plan, t, plan[i]['beats'], plan[i]['start'] + t
        s.dur = plan[i]['dur']

    def on(s, i, d=.5, pre=.1):
        """Fades in as spoken line i starts (0 if the scene has no line i)."""
        return ramp(s.t, s.b[i] - pre, d) if i < len(s.b) else 0.

    def step(s, *marks):
        """Index of the last of these moments that has passed, or -1."""
        return max([i for i, m in enumerate(marks) if s.t >= m] + [-1])

    def spread(s, i, n, pre=.3, post=.6):
        """n moments spread evenly over spoken line i: for things that appear one by one while it is said."""
        a = s.b[i] + pre
        z = (s.b[i + 1] if i + 1 < len(s.b) else s.P[s.i]['dur'] - 1) - post
        return [a + (z - a) * k / max(n, 1) for k in range(n)]

    # basic marks
    def paint(s, color, a=1., stroke=0):
        p = skia.Paint(AntiAlias=True, Color=col(color, a))
        if stroke:
            p.setStyle(skia.Paint.kStroke_Style)
            p.setStrokeWidth(stroke)
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
        return p

    def width(s, t, size, w='regular', fam=None):
        return sum(font(size * k, w if f in (fam or SERIF, TITLE) else 'regular', f).measureText(x) for f, x, k in runs(t, fam or SERIF))

    def text(s, x, y, t, size=34, w='regular', color=INK, a=1., al='l', fam=None, track=0.):
        """Text whose baseline starts at (x, y); al: l, c or r. track: extra space between letters (titles)."""
        if a <= 0 or not t:
            return
        fam = fam or SERIF
        if track:
            tw = sum(font(size, w, fam).measureText(ch) + track for ch in t) - track
            x -= {'l': 0, 'c': .5, 'r': 1}[al] * tw
            f, p = font(size, w, fam), s.paint(color, a)
            for ch in t:
                s.c.drawString(ch, x, y, f, p)
                x += f.measureText(ch) + track
            return
        x -= {'l': 0, 'c': .5, 'r': 1}[al] * s.width(t, size, w, fam)
        for f, z, k in runs(t, fam):
            f = font(size * k, w if f in (fam, TITLE) else 'regular', f)
            s.c.drawString(z, x, y, f, s.paint(color, a))
            x += f.measureText(z)

    def wrap(s, x, y, t, size=34, width=800, lead=1.3, w='regular', color=INK, a=1., al='l', fam=None):
        """Text broken into lines of at most width pixels. Returns the y below it."""
        out, cur = [], ''
        for z in t.split():
            if cur and s.width(cur + ' ' + z, size, w, fam) > width:
                out.append(cur)
                cur = z
            else:
                cur = (cur + ' ' + z).strip()
        for i, ln in enumerate(out + [cur]):
            s.text(x, y + i * size * lead, ln, size, w, color, a, al, fam)
        return y + (len(out) + 1) * size * lead

    def box(s, x, y, w, h, color=PANEL, a=1., r=14, stroke=None, sw=2., shadow=False):
        if a <= 0 or w <= 0 or h <= 0:
            return
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
        if shadow:
            p = s.paint('#000000', a * .5)
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
            s.c.drawRRect(rr.makeOffset(0, 8), p)
        if color:
            s.c.drawRRect(rr, s.paint(color, a))
        if stroke:
            s.c.drawRRect(rr, s.paint(stroke, a, sw))

    def line(s, x1, y1, x2, y2, color=INK, sw=4, a=1., k=1.):
        """A line drawn k of the way (0 to 1), so it can grow."""
        if a > 0 and k > 0:
            s.c.drawLine(x1, y1, mix(x1, x2, k), mix(y1, y2, k), s.paint(color, a, sw))

    def arrow(s, x1, y1, x2, y2, color=MUTED, sw=4, a=1., k=1., head=16):
        if a <= 0 or k <= 0:
            return
        x, y = mix(x1, x2, k), mix(y1, y2, k)
        t = math.atan2(y2 - y1, x2 - x1)
        s.line(x1, y1, x - math.cos(t) * head * .7, y - math.sin(t) * head * .7, color, sw, a)
        p = skia.Path()
        p.moveTo(x, y)
        for d in (.5, -.5):
            p.lineTo(x - head * math.cos(t + d), y - head * math.sin(t + d))
        p.close()
        s.c.drawPath(p, s.paint(color, a))

    def dot(s, x, y, r, color=INK, a=1., stroke=0, ring=None):
        if a <= 0:
            return
        if ring:
            s.c.drawCircle(x, y, r + 3, s.paint(ring, a))
        s.c.drawCircle(x, y, r, s.paint(color, a, stroke))

    def poly(s, pts, color=INK, sw=5, a=1., k=1.):
        """A line through points, drawn k of the way."""
        if a <= 0 or len(pts) < 2:
            return
        n = (len(pts) - 1) * k
        p = skia.Path()
        p.moveTo(*pts[0])
        for q in pts[1:int(n) + 1]:
            p.lineTo(*q)
        if int(n) + 1 < len(pts):
            f, u, v = n - int(n), pts[int(n)], pts[int(n) + 1]
            p.lineTo(mix(u[0], v[0], f), mix(u[1], v[1], f))
        s.c.drawPath(p, s.paint(color, a, sw))

    def mark(s, x, y, ok, r=24, a=1.):
        """A round tick (ok) or cross."""
        s.dot(x, y, r, GOOD if ok else BAD, a)
        p, pth = s.paint('#0a0613', a, r * .2), skia.Path()
        if ok:
            pth.moveTo(x - r * .42, y + r * .02)
            pth.lineTo(x - r * .1, y + r * .34)
            pth.lineTo(x + r * .44, y - r * .32)
        else:
            pth.moveTo(x - r * .34, y - r * .34)
            pth.lineTo(x + r * .34, y + r * .34)
            pth.moveTo(x + r * .34, y - r * .34)
            pth.lineTo(x - r * .34, y + r * .34)
        s.c.drawPath(pth, p)

    # things made of marks
    def chip(s, x, y, t, color=GOLD, a=1., size=24, fill=False, al='l', fam=None, ink=None):
        """A small tag in small capitals. Returns its width."""
        fam = fam or TITLE
        w = s.width(t, size, 'demi', fam) + size * 1.4
        x -= {'l': 0, 'c': .5, 'r': 1}[al] * w
        s.box(x, y, w, size * 1.8, color if fill else '#0d0818', a * (1 if fill else .82), size * .9, None if fill else color, 1.6)
        s.text(x + size * .7, y + size * 1.24, t, size, 'demi', ink or ('#120a22' if fill else color), a, fam=fam)
        return w

    def title(s, t, sub='', a=1., x=140, y=150, size=58, color=GOLD):
        """The scene's heading: Cinzel in gold, a line of text under it."""
        s.text(x, y, t, size, 'demi', color, a, fam=TITLE)
        if sub:
            s.text(x, y + size * .9, sub, 36, 'medium', MUTED, a)

    def label(s, x, y, t, color=INK, a=1., size=30, al='c', edge=GOLD):
        """A word on a dark tag with a fine gold edge: for pointing at things in pictures."""
        if a <= 0:
            return
        w = s.width(t, size, 'demi') + 32
        x0 = x - {'l': 0, 'c': .5, 'r': 1}[al] * w
        s.box(x0, y - size * 1.0, w, size * 1.55, '#0d0818', a * .9, 9, edge, 1.5, True)
        s.text(x0 + 16, y + size * .12, t, size, 'demi', color, a)

    def bullets(s, x, y, items, first=0, width=1500, size=38, gap=22, color=None, a=1., dot=True):
        """Points that appear one per spoken line, from line `first` (None: all at once)."""
        for i, t in enumerate(items):
            k = s.on(first + i) * a if first is not None else a
            if dot:
                s.dot(x + 8, y - size * .30, 6, color or GOLD, k)
            y = s.wrap(x + (34 if dot else 0), y, t, size, width, 1.25, 'medium', INK, k) + gap
        return y

    def bars(s, x, y, w, rows, starts, hi=None, gap=92, fmt='{:.0f}', label=300, h=44, size=40):
        """Horizontal bars that grow, one per start time. rows: (name, value, colour)."""
        hi = hi or max(r[1] for r in rows)
        for i, (n, v, c) in enumerate(rows):
            k, a, yy = ramp(s.t, starts[i], .9), ramp(s.t, starts[i], .3), y + i * gap
            s.text(x + label - 26, yy + h * .78, n, size, 'demi', c, a, 'r', fam=TITLE)
            bw = (w - label) * v / hi * k
            s.box(x + label, yy, max(bw, 3 if a else 0), h, c, a, 6)
            s.text(x + label + bw + 20, yy + h * .80, fmt.format(v * k), size + 2, 'demi', INK, a, fam=TITLE)

    def code(s, x, y, w, text, a=1., hl=None, size=None, name='', maxsize=27, lead=1.5, cut=None, dim=.36, h=None, nums=None):
        """A dark code panel with coloured words. hl: line numbers (0 = the first shown) to keep bright; the rest dims.
        nums: the lines' numbers in their real file, drawn in the margin (None for a gap, shown as dots).
        Returns the panel's height."""
        if a <= 0:
            return 0
        L = [ln if not cut or len(ln) <= cut else ln[:cut - 2] + ' …' for ln in text.split('\n')]
        n = max(len(ln) for ln in L)
        gut = 62 if nums else 0
        size = size or min(maxsize, (w - 60 - gut) / n / .602, (936 - y - (64 if name else 40)) / len(L) / lead)
        lh, top = size * lead, 54 if name else 26
        hh = h or top + lh * len(L) + 16
        s.box(x, y, w, hh, '#0c0816', a * .96, 14, EDGE, 1.5, True)
        if name:
            s.text(x + 28, y + 37, name, 21, 'regular', '#a497c0', a, fam=MONO)
        for i, ln in enumerate(L):
            on = hl is None or i in hl
            X, Y, u = x + 30 + gut, y + top + lh * (i + .72), a * (1 if on else dim)
            if hl is not None and on:
                s.box(x + 10, Y - size * 1.05, w - 20, lh, '#2a1f47', a, 6)
                s.box(x + 10, Y - size * 1.05, 4, lh, GOLD, a, 2)
            if nums:
                num = nums[i] if i < len(nums) else None
                if num is None:                                 # lines left out here: three small dots
                    for d_ in (-1, 0, 1):
                        s.c.drawCircle(x + gut - 4, Y - size * .3 + d_ * size * .3, max(1.3, size * .075), s.paint('#5d5480', a * .85))
                else:
                    f = font(size * .8, 'regular', MONO)
                    t_ = str(num)
                    s.c.drawString(t_, x + 22 + gut - 18 - f.measureText(t_), Y, f, s.paint('#6f6590', u if on else a * .5))
            for c, q, d, t, sp, o in TOKEN.findall(ln):
                z = c or q or d or t or sp or o
                k = 'c' if c else 's' if q else 'n' if d else ('k' if t in KEYWORDS else 't' if t[:1].isupper() else 'x') if t else 'x'
                if not sp:
                    f = font(size, 'regular', MONO if (z.isascii() or has(z[0], MONO)) else 'Menlo')
                    s.c.drawString(z, X, Y, f, s.paint(CODE[k], u))
                X += size * .602 * len(z)
        return hh

    # real pictures
    def pic(s, path, x, y, w, h, a=1., fit='cover', r=14, zoom=1., cx=.5, cy=.5, edge=EDGE, shadow=True, crop=None, bg=None, sw=1.5):
        """A real picture in a frame. fit: cover (fills the frame) or contain (all of it, on bg). zoom and (cx, cy)
        move inside it; crop=(l, t, r, b) as fractions takes a part of the picture first."""
        if a <= 0:
            return
        m = path if isinstance(path, skia.Image) else image(path)
        sx0, sy0, sw_, sh_ = 0, 0, m.width(), m.height()
        if crop:
            sx0, sy0, sw_, sh_ = crop[0] * m.width(), crop[1] * m.height(), (crop[2] - crop[0]) * m.width(), (crop[3] - crop[1]) * m.height()
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
        if shadow:
            p = s.paint('#000000', a * .55)
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22))
            s.c.drawRRect(rr.makeOffset(0, 10), p)
        s.c.save()
        s.c.clipRRect(rr, True)
        if bg:
            s.c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), s.paint(bg, a))
        k = (max if fit == 'cover' else min)(w / sw_, h / sh_) * zoom
        dw, dh = sw_ * k, sh_ * k
        dx, dy = x + (w - dw) * cx, y + (h - dh) * cy
        s.c.drawImageRect(m, skia.Rect.MakeXYWH(sx0, sy0, sw_, sh_), skia.Rect.MakeXYWH(dx, dy, dw, dh), SMOOTH, skia.Paint(AntiAlias=True, Alphaf=min(1, a)))
        s.c.restore()
        if edge:
            s.c.drawRRect(rr, s.paint(edge, a, sw))

    def full(s, path, a=1., zoom=1., cx=.5, cy=.5, shade=.0, crop=None):
        """A real picture over the whole screen (zoom and centre move slowly for life), darkened by `shade`."""
        if a <= 0:
            return
        s.pic(path, 0, 0, W, H, a, 'cover', 0, zoom, cx, cy, None, False, crop)
        if shade:
            s.c.drawRect(skia.Rect.MakeWH(W, H), s.paint('#07040d', a * shade))

    def veil(s, top=0., bottom=.75, a=1., y0=.55):
        """Darkens the lower part of the screen under text or captions."""
        p = skia.Paint(Alphaf=a)
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, H * y0), skia.Point(0, H)], [col('#07040d', top), col('#07040d', bottom)]))
        s.c.drawRect(skia.Rect.MakeXYWH(0, H * y0, W, H * (1 - y0)), p)

    def footage(s, name, sec, x=0, y=0, w=W, h=H, a=1., r=0, zoom=1., cx=.5, cy=.5, edge=None, shadow=False, loop=False, crop=None):
        """The picture of a clip of real footage `sec` seconds after its beginning (held at its ends, or looped)."""
        if a <= 0:
            return
        info = clip_info(name)
        n = info['frames']
        at = max(0., sec * info['fps'])
        f = int(at)
        f = f % n if loop else min(n - 1, f)
        s.pic(frame_image(CLIPS / name / ('%04d.jpg' % (f + 1))), x, y, w, h, a, 'cover', r, zoom, cx, cy, edge, shadow, crop)
        if info['fps'] < 20 and at - int(at) > .02 and (loop or f + 1 < n):       # single pictures: each melts into the next
            s.pic(frame_image(CLIPS / name / ('%04d.jpg' % ((f + 1) % n + 1))), x, y, w, h, a * (at - int(at)), 'cover', r, zoom, cx, cy, None, False, crop)

    # sound, drawn from the file
    def wave(s, name, x, y, w, h, a=1., k=None, color=GOLD, dim=.38, lo=0., hi=1., gain=1., bars=None):
        """The waveform of a sound (the loudest moment in each slice of its file) between lo and hi of its length.
        k: how far it has played (0 to 1 of the part shown): the played part is bright."""
        if a <= 0:
            return
        env = sound_info(name)['env']
        n = len(env)
        i0, i1 = int(lo * n), max(int(lo * n) + 1, int(hi * n))
        part = env[i0:i1]
        m = bars or min(len(part), max(8, int(w / 5)))
        step, bw = len(part) / m, w / m
        mid = y + h / 2
        s.c.drawLine(x, mid, x + w, mid, s.paint(color, a * .25, 1))
        for j in range(m):
            v = max(part[int(j * step):max(int(j * step) + 1, int((j + 1) * step))]) * gain
            bh = max(1.5, min(1, v) * h / 2)
            on = k is None or (j + .5) / m <= k
            s.c.drawRect(skia.Rect.MakeXYWH(x + j * bw + bw * .12, mid - bh, bw * .76, bh * 2), s.paint(color if on else blend(color, '#ffffff', .0), a * (1 if on else dim)))
        if k is not None and 0 < k < 1:
            s.c.drawLine(x + w * k, y - 6, x + w * k, y + h + 6, s.paint(WHITE, a * .9, 2))

    def spectro(s, name, x, y, w, h, a=1., k=None, r=8, lo=0., hi=1.):
        """The spectrum of a sound over time (low notes at the bottom), as prep.py drew it from the file."""
        if a <= 0:
            return
        s.pic(BUILD / 'sound' / (name + '.png'), x, y, w, h, a, 'cover', r, 1, .5, .5, EDGE, False, (lo, 0, hi, 1))
        if k is not None and 0 < k < 1:
            s.c.drawLine(x + w * k, y, x + w * k, y + h, s.paint(WHITE, a * .9, 2))

    def play(s, *keys):
        """A value that moves between moments: play((t0, v0), (t1, v1), …)."""
        for (t0, f0), (t1, f1) in reversed(list(zip(keys, keys[1:]))):
            if s.t >= t0:
                return mix(f0, f1, min(1, max(0, (s.t - t0) / max(t1 - t0, 1e-3))))
        return keys[0][1]


def source(path, start, n=None, end=None, skip=0):
    """Lines of a real file for code(): from the first line that contains `start` (or the skip-th such line),
    n lines long or up to the line that contains `end`."""
    import textwrap
    L = pathlib.Path(path).expanduser().read_text().split('\n')
    i = [k for k, ln in enumerate(L) if start in ln][skip]
    j = i + n if n else next(k for k in range(i, len(L)) if end in L[k]) + 1
    return textwrap.dedent('\n'.join(L[i:j])).replace('\t', '    ')


def lines_of(path, *picks, dedent=True):
    """Chosen lines of a real file, word for word, with their numbers: picks are line numbers or (first, last).
    Returns (text, numbers) for code(text, nums=numbers); between picks that do not follow each other a gap is left."""
    import textwrap
    L = pathlib.Path(path).expanduser().read_text().split('\n')
    out, nums, last = [], [], None
    for p in picks:
        a, b = (p, p) if isinstance(p, int) else p
        if last is not None and a != last + 1:
            out.append(''); nums.append(None)
        for k in range(a, b + 1):
            out.append(L[k - 1].replace('\t', '    ')); nums.append(k)
        last = b
    if dedent:
        pad = min(len(ln) - len(ln.lstrip()) for ln in out if ln.strip())
        out = [ln[pad:] for ln in out]
    return '\n'.join(out), nums


def lin(lo, hi):
    return lambda v: (v - lo) / (hi - lo)


# ── speech ───────────────────────────────────────────────────────────────────
SAY = re.compile(r'\{([^|}]*)\|([^}]*)\}')        # {shown|spoken}


def shown(line):
    return SAY.sub(r'\1', line)


def chunks(line, n=70):
    """A line cut into captions of at most n letters, preferably after a comma or a full stop."""
    out, cur = [], ''
    for w in line.split():
        if cur and (len(cur) + len(w) + 1 > n or (len(cur) > 34 and cur[-1] in ',.;:?')):
            out.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if out and len(cur) < 14 and len(out[-1]) + len(cur) < n + 12:
        out[-1] += ' ' + cur
        return out
    return out + [cur]


# ── the film ─────────────────────────────────────────────────────────────────
class Lesson:
    def __init__(s, name, title, accent=GOLD, number=1, part='', voice='bm_george', speed=1.):
        s.name, s.title, s.accent, s.number, s.part, s.voice, s.speed = name, title, accent, number, part, voice, speed
        s.scenes, s.says = [], []

    # writing
    def say_as(s, written, spoken):
        """Every time `written` appears in a line, the voice says `spoken` (a regular expression is fine)."""
        s.says.append((written, spoken))

    def line(s, ln):
        """The line as the voice gets it: with {shown|spoken} added for every say_as() rule."""
        for a, b in s.says:
            ln = re.sub(r'(?<![{|\w])(%s)(?![\w}|])' % a, lambda m: '{%s|%s}' % (m.group(1), b), ln)
        return ln

    def scene(s, *lines, lead=.5, gap=.38, tail=.9, chapter=None, cues=None, notes=None, fade=(.3, .3), bed=..., push=0.):
        """Decorates a drawing function. lines: what is said (a number is a silent pause of that many seconds).
        chapter: this scene begins a chapter with this name.
        cues(b, dur, said) → sounds for the mix (see sound.py); said: (start, end) of every spoken line.
        notes(b, dur, said) → [(from, to, words)]: captions for sounds, shown and written to the .srt like spoken ones.
        fade: seconds of fading in from and out to the backdrop.
        bed: the music under this scene and the ones after it: a file name in assets/audio, None for none
        (left out: as before).
        push: how much the picture grows over the scene (.02: two per cent), a slow move towards it; captions stay."""
        def take(f):
            s.scenes.append(dict(lines=lines, f=f, lead=lead, gap=gap, tail=tail, name=f.__name__, chapter=chapter, cues=cues, notes=notes, fade=fade, bed=bed, push=push))
            return f
        return take

    def lines(s):
        return [s.line(ln) for k in s.scenes for ln in k['lines'] if isinstance(ln, str)]

    # timing
    def plan(s):
        """When every scene starts and how long it is, when each of its lines starts, and its captions.
        Uses the spoken lines' real lengths (voice/lines.json); estimates the ones not spoken yet."""
        book = json.loads((VOICE / 'lines.json').read_text()) if (VOICE / 'lines.json').exists() else {}
        start, out, s.missing = 0., [], []
        for k in s.scenes:
            t, beats, caps, wavs, spoken = k['lead'], [], [], [], []
            for ln in k['lines']:
                if isinstance(ln, (int, float)):
                    t += ln
                    continue
                said = book.get(s.line(ln))
                if said:
                    d = said['seconds']
                    wavs.append((str(VOICE / said['file']), start + t))
                else:
                    d = len(SAY.sub(r'\2', s.line(ln))) / 15. + .3
                    s.missing.append(ln)
                beats.append(t)
                spoken.append((t, t + d))
                parts = chunks(shown(ln))
                n, u = sum(map(len, parts)), t
                for c in parts:
                    e = u + d * len(c) / n
                    caps.append((u, e, c, False))
                    u = e
                t += d + k['gap']
            dur = round((t - k['gap'] + k['tail']) * FPS) / FPS
            if k['notes']:
                caps += [(a, e, c, True) for a, e, c in k['notes'](beats, dur, spoken)]
                caps.sort(key=lambda c: c[0])
            out.append(dict(start=start, dur=dur, beats=beats, caps=caps, wavs=wavs, name=k['name'], chapter=k['chapter'], spoken=spoken,
                            bed=k['bed'], cues=k['cues'](beats, dur, spoken) if k['cues'] else []))
            start += dur
        return out, start

    # drawing
    def frame(s, c, i, plan, f):
        k, p, t = s.scenes[i], plan[i], f / FPS
        c.drawImage(backdrop(), 0, 0)
        g = Pen(c)
        g.at(s, i, plan, t)
        z = 1 + k['push'] * t / p['dur']
        c.save()
        if z != 1:
            c.translate(W / 2, H / 2)
            c.scale(z, z)
            c.translate(-W / 2, -H / 2)
        k['f'](g, t, p['beats'])
        c.restore()
        last = max([e for _, e, _, n in p['caps'] if not n] + [0])
        for a, e, words, note in p['caps']:
            if a - .05 <= t < e + (.3 if e == last and not note else 0):
                fam, size = (ITALIC, 40) if note else (SERIF, 42)
                w = g.width(words, size, 'demi', fam)
                g.box(W / 2 - w / 2 - 30, 962, w + 60, 70, '#07040d', .84, 14, FAINT, 1.2)
                g.text(W / 2, 1010, words, size, 'demi', '#e9dcc0' if note else '#fbf5e8', 1, 'c', fam)
                break
        q = min(ramp(t, 0, k['fade'][0]) if k['fade'][0] else 1, ramp(p['dur'] - t, 0, k['fade'][1]) if k['fade'][1] else 1)
        if q < 1:
            c.drawImage(backdrop(), 0, 0, SMOOTH, skia.Paint(Alphaf=1 - q))

    def picture(s, plan, i, t):
        surface = skia.Surface(W, H)
        with surface as c:
            s.frame(c, i, plan, int(t * FPS) if t >= 0 else int((plan[i]['dur'] + t) * FPS))
        return surface.makeImageSnapshot()


def read_wav(path):
    import wave
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1)


def load(path):
    """The films a lesson file defines (its `films` list)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('lesson_' + pathlib.Path(path).stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.films
