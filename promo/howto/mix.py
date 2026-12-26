"""The sound of "Solgrave - how to play": the voice in front, the game's own music under it, the game's own effects.

    blender -b -P mix.py -- OUT.wav        (Blender's Python has numpy; film.py runs it this way)

Reads build/film.json, which tour.py writes: where each line is spoken, where the music changes, where each effect falls.
Music and effects are the game's files in assets/audio, nothing else. The balance between effects and music is the game's
own (js/fx.js: effects bus 0.8, music bus 0.55, each effect at the level the game gives it).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from synth import *

AUDIO = os.path.dirname(os.path.dirname(HERE)) + '/assets/audio/'
D = json.load(open(os.environ.get('FILM_JSON') or HERE + '/build/film.json'))
END = D['end']
N = END + .4
MUSIC, DUCK = -21., 10.            # the music's loudness before the voice lowers it, and by how many dB it is lowered under speech
CROSS = 2.2                        # the game cross-fades its music over 2.2 s (js/fx.js)
EFFECTS = .8                       # the effects, against the game's own balance with the music (1 is the game's)


def ramp(n, up, down):
    e = np.ones(n)
    a, b = min(n, int(up * SR)), min(n, int(down * SR))
    if a:
        e[:a] = np.linspace(0, 1, a) ** 2
    if b:
        e[-b:] *= np.linspace(1, 0, b) ** 2
    return e


def music():
    """One piece after another, each from its beginning, cross-fading as the game does. Returns the track and the gain the
    first piece got (the effects are set against it)."""
    out, ref = silence(N), None
    cues = [(t, name) for t, name in D['music']] + [(N, None)]
    for (t0, name), (t1, _) in zip(cues, cues[1:]):
        x = load(AUDIO + name + '.mp3')
        g = 10 ** ((MUSIC - loudness(x)) / 20)
        ref = ref or g
        n = int((min(t1 + CROSS, N) - t0) * SR)
        while x.shape[1] < n:                                # a piece shorter than its stretch begins again
            x = np.concatenate([x[:, :-int(.5 * SR)], x], axis=1)
        y = x[:, :n] * g * ramp(n, .8 if t0 == 0 else CROSS, CROSS)
        add(out, t0, y)
        print('  music %-13s from %6.1f s for %5.1f s' % (name, t0, n / SR))
    return out, ref


def effects(ref):
    out, cache = silence(N), {}
    for t, name, vol in D['sfx']:
        if name not in cache:
            cache[name] = load(AUDIO + name + '.mp3')
        add(out, t, cache[name], ref * (.8 / .55) * vol * EFFECTS)
    peak = np.abs(out).max()
    if peak > .5:                                            # nothing the game plays may stand over the voice
        out *= .5 / peak
    print('  %d effects of the game: %s' % (len(D['sfx']), ' '.join(sorted({n for _, n, _ in D['sfx']}))))
    return out


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    spoken, voice = json.load(open(HERE + '/voice/lines.json')), silence(N)
    for t, words in D['said']:
        add(voice, t, load(HERE + '/voice/' + spoken[words]['file']))
    voice = to_loudness(speech(voice), -16)
    m, ref = music()
    x = m * under(voice, DUCK) + effects(ref) * under(voice, 5.) + voice
    x = master(x)
    a, b = int((END - 1.5) * SR), int((END - .1) * SR)                      # the film ends in silence, just before its last picture
    x[:, a:b] *= np.linspace(1, 0, b - a) ** 1.5
    x[:, b:] = 0
    save(args[0], x)
    print('  sound: %.1f s, voice %d lines' % (x.shape[1] / SR, len(D['said'])))


main()
