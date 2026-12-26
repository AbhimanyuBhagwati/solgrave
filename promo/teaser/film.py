"""The Solgrave teaser on one page: its shots, the words on screen, the spoken lines, the music and the framing.

Time is counted in pictures (24 a second). The score is the game's own: the title piece runs at 60 beats a
minute (a beat is 24 pictures) and the raid piece at 144 (a bar of four is 40 pictures), so every cut below
falls on a beat of the piece that plays under it. A time inside a shot is in seconds from the shot's first
beat; a shot that dissolves in already shows during the pictures before it (t < 0). Music, effects, words and
spoken lines are all placed by shot, so a shot can change its length without anything else being moved by hand.

No Blender here: every other script reads this file. facts.md lists where every claim comes from.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))          # the game's folder

NAME = 'Solgrave-teaser'             # the films are made as Solgrave-teaser-16x9.mp4 and -4x5.mp4, then delivered
FPS = 24
FADE = 12                            # pictures of an ordinary cross-dissolve
SIZE = (1920, 1350)                  # every rendered shot is this size; each cut shows the middle of it:
CUTS = {'wide': (1920, 1080),        # 16:9
        'feed': (1080, 1350)}        # 4:5 for the LinkedIn feed
HOUSES = {'vael': 'f0b23c', 'morrow': '9a7bff', 'thorne': 'e5484d', 'ilex': '2fc6a4'}

# name, pictures, kind, pictures of dissolve from the shot before (0: a hard cut), what happens
#   plate: real pictures of the game (a clip or a still, see PLATES)    cycles: path-traced in Blender (shots.py)
#   words: only words on black
SHOTS = [
    ('hook', 120, 'plate', 0, 'the dying sun over the island; the title'),
    ('island', 72, 'plate', 12, 'the living island from the air'),
    ('vael', 72, 'cycles', 0, 'the Champion of Vael, gold, under a spotlight'),
    ('morrow', 72, 'cycles', 0, 'the Champion of Morrow, violet'),
    ('thorne', 72, 'cycles', 0, 'the Champion of Thorne, red'),
    ('ilex', 72, 'cycles', 0, 'the Champion of Ilex, teal'),
    ('summon', 80, 'plate', 0, 'the real game, whole screen: the player plays a Rite and a creature arrives in a shaft of light'),
    ('hound', 80, 'cycles', 0, 'that creature, the Cinder Hound, in the gold of the house that summoned it'),
    ('wyrm', 80, 'cycles', 0, 'the Pyre Wyrm, tinted red'),
    ('raid', 120, 'plate', 0, 'a raid in the game: the charge and the blows'),
    ('nightfall', 48, 'plate', 0, 'the real game: the word NIGHTFALL over the island'),
    ('swallow', 120, 'plate', 0, 'close: the dark takes a province, the land falls away with the pieces on it'),
    ('turn', 192, 'words', 24, 'black: everything you just saw was made from scratch, in one evening; then what that means'),
    ('figures', 96, 'cycles', 0, 'a figure turning: its triangles, its clay, its paint; its script behind it'),
    ('sound', 96, 'cycles', 0, 'the music as it plays, as bars of its own frequencies; the synthesis script behind'),
    ('tests', 96, 'cycles', 0, 'the real output of the rules test on a glass panel'),
    ('person', 96, 'cycles', 0, 'an evening desk: the game on a laptop'),
    ('end', 168, 'cycles', 12, 'the four Champions in the dark under the end card'),
]

# Real pictures of the game for the plate shots: a clip from promo/footage (from `start` seconds in it, at the
# speed it was captured; zoom: how much closer the 16:9 cut shows it) or, until a clip exists, a still with a slow
# move in (zoom: how far in at the start and the end). focus: the point (0…1 from the top left) that the 4:5 cut
# keeps in its middle and that a closer view is cut round.
FOOTAGE = os.path.join(ROOT, 'promo', 'footage', 'clips')
SHOTS_DIR = os.path.join(ROOT, 'test', 'shots')
PLATES = {
    'hook': dict(clip='world-title.mp4', start=6.8, focus=(.45, .5)),
    'island': dict(clip='world-overview.mp4', start=2.0, focus=(.5, .5)),
    # a real game, the whole screen (player: House Vael): the Cinder Hound card is clicked in the hand 22.17 s into
    # the clip and the provinces it may go to light up; the province is clicked at 23.72, a shaft of light falls
    # and the creature stands there by 24.4 (game-turn.events.json). From 22.05 the second click falls two beats
    # of the raid piece into the shot, where that piece begins.
    'summon': dict(clip='game-turn.mp4', start=22.05, focus=(.58, .5)),
    # the fight: its three blows land 1.77, 2.27 and 2.77 s into the clip (anim-fight.events.json); from 0.6 s the
    # second one falls on a beat of the raid music
    'raid': dict(clip='anim-fight.mp4', start=.6, focus=(.5, .5)),
    # the same real game: the banner the game shows at Nightfall is fully there from 0.8 to 2.2 s into the clip
    'nightfall': dict(clip='game-nightfall.mp4', start=.35, focus=(.5016, .5)),     # the 4:5 cut: the word has 30 of the clip's pixels free on each side
    # the game's own Nightfall on the Pale Orchards, close: the Umbra takes the province 0.98 s into the clip, the
    # pieces sink from 2.66, the land has fallen by 4.2 (anim-swallow.events.json)
    'swallow': dict(clip='anim-swallow.mp4', start=.6, focus=(.53, .5)),
}
SCREEN = dict(clip='game-turn.mp4', start=1.8)        # what the laptop in `person` plays: the same real game, a Blade mustered

# Words on screen: (kind, shot, from, to, words[, options]). cards.py draws each kind for both cuts.
CARDS = [
    ('title', 'hook', .25, 4.7, ['Solgrave', 'Four houses. Three dusks. One dying sun.']),
    ('house', 'vael', .12, 2.85, ['Vael', 'The Sunforged', 'vael']),
    ('house', 'morrow', .12, 2.85, ['Morrow', 'The Mourners', 'morrow']),
    ('house', 'thorne', .12, 2.85, ['Thorne', 'The Reavers', 'thorne']),
    ('house', 'ilex', .12, 2.85, ['Ilex', 'The Wayfarers', 'ilex']),
    ('creature', 'hound', .15, 3.15, ['Eidolon', 'Cinder Hound', 'vael', 'top']),      # 16:9: above its head, which fills the lower left
    ('creature', 'wyrm', .15, 3.15, ['Eidolon', 'Pyre Wyrm', 'thorne']),
    # one line after another, each as it is spoken (the voice begins 'was' 1.40 s and 'in one evening' about 3.0 s
    # into its line); then, while nobody speaks, the small print in two rows
    ('turn', 'turn', 0., 7.9, ['Everything you just saw', 'was made from scratch,', 'in one evening.',
                               'Every model, picture and sound was made for it.', 'Only a 3D library and two fonts came from elsewhere.'],
     {'beats': (.45, 1.85, 3.5, 4.3, 5.1), 'main': 3}),
    ('proof', 'figures', .15, 3.85, ['14 figures', 'Each one built by a Blender script.', 'None sculpted by hand.']),
    ('proof', 'sound', .15, 3.85, ['23 sounds', 'Five pieces of music, 18 effects.', 'No samples.']),
    ('proof', 'tests', .15, 3.85, ['500 whole games', 'played by the computer', 'to check the rules']),
    ('proof', 'person', .15, 3.85, ['One evening', '25 December 2026']),
    ('end', 'end', .5, 7.0, ['Solgrave', 'An original game.', 'Code, models and sound are open source (MIT) on GitHub.',
                            'Link in the post.', 'Made with Claude Code and Blender. Narration: a computer voice (Kokoro).']),
]

# Spoken lines: (shot, from, words[, caption]). {shown|spoken} where a word is said differently from how it is
# written. caption False: a card on screen already shows these words, so no caption is burned in over them
# (the .srt has every line).
VOICE = [
    ('hook', 1.3, 'The sun is dying.'),
    ('island', .2, 'Four houses fight for its last light.'),
    ('vael', .35, 'Vael, the Sunforged.', False),
    ('morrow', .35, 'Morrow, the Mourners.', False),
    ('thorne', .35, 'Thorne, the Reavers.', False),
    ('ilex', .35, 'Ilex, the Wayfarers.', False),
    ('summon', .25, 'They summon great creatures.'),
    ('raid', .35, 'They raid.'),
    ('nightfall', .25, 'And at every nightfall, the dark swallows a province, for good.'),      # 'the dark' falls on the cut to the province
    ('turn', .55, 'Everything you just saw was made from scratch, in one evening.', False),
    ('figures', .2, 'Every figure was sculpted by a Blender script.'),
    ('sound', .2, 'Every sound was computed from sines and noise.'),
    ('tests', .15, 'The rules are checked by playing five hundred whole games.'),
    ('person', .3, 'One person, directing Claude Code.'),
    ('end', .9, 'Solgrave. An original game, open source. The link is in the post.', False),
]
VOICE_NAME, VOICE_SPEED = 'bm_george', .92

# The score, all of it the game's own (assets/audio): (file, from seconds in it, shot, seconds after that shot's
# first beat, seconds long or (shot, seconds) where it ends, fade in, fade out, level). Beat b of a looping piece
# is at 0.05 + b * 60 / its tempo.
SCORE = [
    ('music-title', .05, 'hook', 0., ('summon', 1.95), .0, 1.5, 1.),   # gong and bells over the sun and the island; its theme
                                                                  # begins on beat 8, with the first house; it thins out
                                                                  # while the card is chosen in the game
    ('music-battle', .05, 'summon', 1.667, 13.45, .01, .30, 1.),  # eight bars of the raid piece from the click that plays the
                                                                  # Rite; its horn calls fall on the cuts to the wyrm and to the raid
    ('music-title', 32.05, 'turn', 0., 24.2, 2.2, .5, 1.),        # the theme comes back under the turn (beat 32), is quiet
                                                                  # while the small print is read (beats 37 to 39) and rises: a
                                                                  # big drum every four beats from beat 40, one for each proof
    ('music-end', 25.40, 'end', -.05, 11.6, .02, 5., 1.),         # the last chord of the closing piece: D major, the shadow lifts
]
# The game's own effects on the cuts: (file, shot, seconds after its first beat, level 0…1, side -1…1)
CUES = [
    ('horn', 'hook', .05, .8, 0.),
    ('muster', 'vael', 0., .9, -.2), ('muster', 'morrow', 0., .9, .2), ('muster', 'thorne', 0., .9, -.2), ('muster', 'ilex', 0., .9, .2),
    ('rite', 'summon', 1.65, .8, 0.),                       # where the game itself played it: on the click that plays the Rite
    ('muster', 'summon', 3.0, .5, .3),                      # and this when the creature had landed
    ('clash', 'raid', 1.167, .6, -.2), ('clash', 'raid', 1.667, .6, .2), ('clash', 'raid', 2.167, .9, 0.),      # the blows of the fight clip
    ('nightfall', 'nightfall', .0, .7, 0.),                 # where the game plays them: with the banner,
    ('swallow', 'swallow', .38, 1., 0.),                    # and as the Umbra takes the province
    ('turn', 'turn', .42, .6, 0.),
    ('gain', 'figures', .12, .4, .2), ('gain', 'sound', .12, .4, -.2), ('gain', 'tests', .12, .4, .2), ('gain', 'person', .12, .4, -.2),
]

# Which part of a rendered frame a cut shows, when not the middle: a shift in pixels (+x right, +y up), or a pan
# [(t, dx), …] through the shot.
FRAMING = {'wide': {},
           'feed': {'hound': [(0., -130.), (3.33, -420.)]}}     # the hound stands side on, too long for 4:5: this cut follows its head

# The grade, per shot: how much the picture is lifted and enriched in the edit (0: as rendered or as captured).
GRADE = {'hook': 0., 'island': 0., 'summon': 0., 'raid': 0., 'nightfall': 0., 'swallow': 0., 'vael': .45, 'morrow': .45, 'thorne': .45, 'ilex': .45,
         'hound': .45, 'wyrm': .45, 'figures': .4, 'sound': .4, 'tests': .4, 'person': .7, 'end': .35}

# How bright a shot is through its time, when not as it is: [(t, 0…1), …] (a fade to black, a fade up).
LEVELS = {}

# Full quality is fitted to about one hour of path tracing for all 1,058 pictures (the producer's budget of 26 Dec,
# 04:06: "a clean film in an hour is worth more tonight than a perfect one at dawn"). Measured on this Mac at
# 1920 x 1350 on the hero shot `vael` (build/try/qual.log and qual2.log; "flicker" is how much two runs of the noise
# differ in 8 x 8 blocks, as rms of 255 levels, which is what would shimmer from one picture to the next):
#   192 samples, best denoiser, on the processor, motion blur   13.3 s a picture   flicker 0.55   (5 hours in all)
#   128 samples                                                  9.1 s             0.63
#    64 samples                                                  6.8 s             0.84
#    48 samples                                                  6.1 s             0.98
#    48 samples, denoiser on the graphics chip                   4.6 s             0.98
#    48 samples, the same with its quick prefilter               3.5 s             1.00
#    48 samples, on the chip, no motion blur                     3.3 s             0.93
#    96 samples at three quarters of the size, scaled up         3.8 s             0.97   (no better than full size)
# So: full size, the denoiser on the graphics chip with its quick prefilter, and no motion blur (the ring behind a
# figure moves most, about five pixels from one picture to the next; the figures themselves about two). In the
# film's own render a figure shot
# at 64 samples then took 3.8 s a picture (04:18), a little more than the hour allows for every shot, so:
#   64 samples   the six figure shots (the four Champions and the two creatures): they are what the film is for
#   96 samples   the wall of 500 lights: it flickers twice as much as a figure at the same samples, and is cheap
#   48 samples   the three making-of shots' figure and bars, and the end card (little moves there, and the edit's
#                steadying (STEADY) works best where little moves)
#   32 samples   the desk: it costs most for each sample (5 s a picture at 48), and its light is soft
FULL = {
    'tests': dict(samples=96, least=24, threshold=.015),
    'figures': dict(samples=48, least=12, threshold=.03),
    'sound': dict(samples=48, least=12, threshold=.03),
    'end': dict(samples=48, least=12, threshold=.03),
    'person': dict(samples=32, least=8, threshold=.04),
}

# The path-traced shots are steadied in the edit (edit.steady): a neighbouring picture in time is averaged in where
# it differs from this one by less than the first number, and not at all where it differs by more than the second
# (parts of full brightness, measured on 4 x 4 blocks). None: the pictures are used as they are.
STEADY = (2. / 255, 6. / 255)

# The poster: this moment of the 16:9 film (shot, seconds after its first beat).
POSTER = ('hook', 3.65)        # the title over the dying sun: the name and its line are fully in, the first caption has gone

# The `figures` shot is one camera move rendered three ways; each pass wipes in over the one before it at these
# seconds, over this many pictures.
PASS_SHOT = 'figures'
PASSES = [('wire', -1., 1), ('clay', .55, 14), ('lit', 1.75, 30)]


# ── time ─────────────────────────────────────────────────────────────────────
def names(kind=None):
    return [s[0] for s in SHOTS if kind is None or s[2] == kind]


def shot(name):
    for s in SHOTS:
        if s[0] == name:
            return s
    raise KeyError(name)


def length(name):
    """Pictures from a shot's first beat to the next shot's."""
    return shot(name)[1]


def kind(name):
    return shot(name)[2]


def lead(name):
    """Pictures a shot shows before its first beat (its dissolve)."""
    return shot(name)[3]


def beat(name):
    """The film's picture (from 1) on which a shot's first beat falls."""
    frame = 1
    for s in SHOTS:
        if s[0] == name:
            return frame
        frame += s[1]
    raise KeyError(name)


def frames(name):
    """How many pictures of this shot there are."""
    return lead(name) + length(name)


def first(name):
    """The film's picture that shows the shot's first one."""
    return beat(name) - lead(name)


def local(name, t):
    """The shot's own picture number (from 1) at t seconds after its first beat."""
    return lead(name) + 1 + t * FPS


def seconds(name, t=0.):
    """Seconds into the film."""
    return (beat(name) - 1) / FPS + t


def total():
    last = SHOTS[-1]
    return beat(last[0]) + last[1] - 1


# the score and the effects in seconds of the film (what sound.py and the `sound` shot read)
MUSIC = [(name, src, seconds(shot, t), length if isinstance(length, float) else seconds(*length) - seconds(shot, t), fade_in, fade_out, level)
         for name, src, shot, t, length, fade_in, fade_out, level in SCORE]
EFFECTS = [(name, seconds(shot, t), level, side) for name, shot, t, level, side in CUES]


def pass_frames(which):
    """(first, last) of the pass shot's pictures that show this pass, wipes included."""
    k = [p[0] for p in PASSES].index(which)
    a = max(1, round(local(PASS_SHOT, PASSES[k][1])))
    b = round(local(PASS_SHOT, PASSES[k + 1][1])) + PASSES[k + 1][2] if k + 1 < len(PASSES) else frames(PASS_SHOT)
    return a, min(b, frames(PASS_SHOT))


# ── words ────────────────────────────────────────────────────────────────────
def shown(line):
    return re.sub(r'\{([^|{}]*)\|[^{}]*\}', r'\1', line)


def rows(words, most=42):
    """A line as rows of at most `most` letters, of about equal length (no single word left alone on a row)."""
    text = shown(words)
    count = -(-len(text) // most)
    out = []
    for k in range(count, 1, -1):
        aim = len(text) / k
        spaces = [i for i, ch in enumerate(text) if ch == ' ' and i <= most]
        if not spaces:
            break
        cut = min(spaces, key=lambda i: abs(i - aim))
        out.append(text[:cut])
        text = text[cut + 1:]
    return out + [text]


def spoken():
    """Every spoken line that has been made: (from, to, words, captioned) in seconds of the film."""
    try:
        book = json.load(open(os.path.join(HERE, 'voice', 'lines.json')))
    except FileNotFoundError:
        return []
    out = []
    for v in VOICE:
        if v[2] in book:
            at = seconds(v[0], v[1])
            out.append((at, at + book[v[2]]['seconds'], v[2], len(v) < 4 or v[3]))
    return out


def subtitles():
    """The spoken lines for the .srt: [(from, to, words)], at most two rows of 42 letters on screen at once."""
    out = []
    for a, b, words, _ in spoken():
        r = rows(words)
        parts = [r[k:k + 2] for k in range(0, len(r), 2)]
        share = (b - a) / len(parts)
        for k, part in enumerate(parts):
            out.append((a + share * k, a + share * (k + 1) + (.3 if k == len(parts) - 1 else 0.), '\n'.join(part)))
    return out


def cards():
    """Every card of the film: (kind, first, last, fade in, fade out, words), times in pictures of the film.
    cards.py draws them in this order (build/cards/CUT/NNN.png) and edit.py lays them over the pictures."""
    out = []
    for c in CARDS:
        k, name, a, b, words = c[:5]
        opts = c[5] if len(c) > 5 else {}
        if k == 'turn':
            for i, (line, t) in enumerate(zip(words, opts['beats'])):
                out.append(('turnline', beat(name) + t * FPS, beat(name) + b * FPS, 14, 12, [line, i, opts['main']]))
        elif k == 'end':
            out.append((k, beat(name) + a * FPS, total() + 1, 22, 1, words))
        else:
            out.append((k, beat(name) + a * FPS, beat(name) + b * FPS, 20 if k == 'title' else 9, 20 if k == 'title' else 8, words))
    cuts = [beat(n) for n in names()] + [total() + 1]
    for a, b, words, burn in spoken():
        if burn:                        # it stays a moment after the line, but never over the cut that follows the line
            last = min(1 + b * FPS + 7, min(c for c in cuts if c > b * FPS - 1) - 1)
            out.append(('caption', 1 + a * FPS - 3, last, 4, 5, [shown(words)]))
    return out


if __name__ == '__main__':
    for s in SHOTS:
        print('%-9s %5.2f s  pictures %4d-%4d  %-6s %s' % (s[0], seconds(s[0]), first(s[0]), first(s[0]) + frames(s[0]) - 1, s[2], s[4]))
    print('%d pictures, %.2f s; rendered in Blender: %d pictures' % (total(), total() / FPS, sum(frames(n) for n in names('cycles'))))
