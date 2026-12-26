"""The film's sound: the game's own music and effects (assets/audio, every one of them computed by tools/audio)
and the spoken lines, mixed and mastered. Runs in Blender's Python (it has numpy); make.py starts it.

    blender -b --factory-startup -P sound.py -- OUT.wav

Nothing is composed here. film.MUSIC says which stretch of which piece of the game's music plays when, and
film.EFFECTS which of the game's effects falls on which cut. Voice at -16 LUFS, music under it at -17 and 9 dB
lower while someone speaks, effects at -20, the whole at -14 LUFS with peaks under -1 dB: what LinkedIn,
YouTube and Instagram play at.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402
import synth as S  # noqa: E402

AUDIO = os.path.join(film.ROOT, 'assets', 'audio')
_files = {}


def game(name):
    """One of the game's sound files, as stereo at the film's sample rate."""
    if name not in _files:
        _files[name] = S.load(os.path.join(AUDIO, name + '.mp3'))
    return _files[name]


def music(length):
    x = S.silence(length)
    for name, start, at, seconds, fade_in, fade_out, level in film.MUSIC:
        piece = game(name)
        a = int(round(start * S.SR))
        part = piece[:, a:a + int(round(seconds * S.SR))].copy()
        if part.shape[1] < int(seconds * S.SR) - S.SR // 10:
            print('  %s is shorter than the stretch asked for: %.1f s of %.1f' % (name, part.shape[1] / S.SR, seconds))
        n, m = max(1, int(fade_in * S.SR)), max(1, int(fade_out * S.SR))
        part[:, :n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
        part[:, -m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
        S.add(x, at, part, level)
    return x


def effects(length):
    x = S.silence(length)
    for name, at, level, side in film.EFFECTS:
        s = game(name) * np.array([[min(1., 1. - side)], [min(1., 1. + side)]])
        S.add(x, at, s, level)
    return x


def voice(length):
    x = S.silence(length)
    try:
        book = json.load(open(os.path.join(HERE, 'voice', 'lines.json')))
    except FileNotFoundError:
        return x, []
    placed = []
    for v in film.VOICE:
        shot, t, words = v[:3]
        if words not in book:
            print('  not spoken yet: "%s" (python3 make.py voice)' % words)
            continue
        at = film.seconds(shot, t)
        line = S.load(os.path.join(HERE, 'voice', book[words]['file']))
        S.add(x, at, line, 1.)
        placed.append((at, at + line.shape[1] / S.SR, words))
    for (a, b, w), (c, _, v) in zip(placed, placed[1:]):
        if b > c - .15:
            print('  "%s" runs into "%s": move one of them in film.VOICE' % (w[:30], v[:30]))
    return x, placed


def main():
    out = sys.argv[sys.argv.index('--') + 1]
    length = film.total() / film.FPS
    v, placed = voice(length)
    m, e = music(length), effects(length)
    if v.any():
        v = S.to_loudness(S.speech(v), -16.)
        m, e = S.to_loudness(m, -17.) * S.under(v, 9.), S.to_loudness(e, -20.) * S.under(v, 4.)
    else:
        m, e = S.to_loudness(m, -17.), S.to_loudness(e, -20.)
    stems = os.path.join(os.path.dirname(out), 'stems')
    os.makedirs(stems, exist_ok=True)
    for name, part in (('voice', v), ('music', m), ('effects', e)):
        S.save(os.path.join(stems, name + '.wav'), part)
        print('  %-7s %.1f LUFS' % (name, S.loudness(part)))
    mix = S.master(v + m + e)
    fade = int(.75 * S.SR)
    mix[:, -fade:] *= np.linspace(1, 0, fade)
    S.save(out, mix)
    json.dump(placed, open(os.path.join(os.path.dirname(out), 'said.json'), 'w'))
    # how far the voice stands in front of everything else while it speaks (the brief: clearly in front)
    speaking = np.abs(v).max(axis=0) > 10 ** (-40 / 20)
    if speaking.any():
        rest = m + e
        print('  while speaking: voice %.1f dB above music and effects' % (
            10 * np.log10((v[:, speaking] ** 2).mean() / max((rest[:, speaking] ** 2).mean(), 1e-12))))


main()
