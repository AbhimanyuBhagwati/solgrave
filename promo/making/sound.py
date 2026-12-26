"""The film's sound: the voice in front, the game's own music quietly under it, and the game's own sounds where
they are the subject. Everything played is a file from assets/audio, as it is (nothing is made here).

    soundtrack(film, plan, length, 'build/making/sound.wav')

Levels: the voice alone at -16 LUFS; the music under it BED dB below its file's level and a further DUCK dB lower
while someone speaks; sounds that a scene asks for (its cues) at the level of their files; the whole film at -14 LUFS
with peaks under -1 dB.
"""
import pathlib

import numpy as np

import synth

HERE = pathlib.Path(__file__).resolve().parent
AUDIO = HERE.parent.parent / 'assets' / 'audio'
BED, DUCK = -9.5, 9.0
ALIGN = {'music-end': ('end', .45, 28 * 60 / 66)}       # the last chord of the scoreboard piece (beat 28 at 66 a minute) lands on the end card


def faded(x, a, b):
    x = x.copy()
    n, m = min(x.shape[1], int(a * synth.SR)), min(x.shape[1], int(b * synth.SR))
    if n > 1:
        x[:, :n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    if m > 1:
        x[:, -m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return x


def beds(plan, length):
    """[(file, from, to)]: which music lies under which stretch of the film."""
    runs, cur = [], None
    for p in plan:
        b = p['bed']
        if b is ...:
            continue
        if cur:
            runs.append((cur[0], cur[1], p['start']))
        cur = (b, p['start']) if b else None
    if cur:
        runs.append((cur[0], cur[1], length))
    return runs


def soundtrack(F, plan, length, out, cross=2.2):
    total = length + .6
    voice = synth.silence(total)
    for p in plan:
        for wav, at in p['wavs']:
            synth.add(voice, at, synth.load(wav))
    print('  voice alone:', end='')
    voice = synth.master(voice, -16., -1.5)
    under = synth.under(voice, DUCK)
    music = synth.silence(total)
    report = []
    for name, a, e in beds(plan, length):
        x = synth.load(AUDIO / (name + '.mp3'))
        begin = a - (cross / 2 if a > 0 else 0)                 # the film's time at which this stretch starts to sound
        offset = 0.
        if name in ALIGN:
            scene, after, moment = ALIGN[name]
            when = next(p['start'] for p in plan if p['name'] == scene) + after
            begin, offset = max(begin, when - moment), max(0., begin - (when - moment))
        n = int((e + cross / 2 - begin) * synth.SR)
        part = x[:, int(offset * synth.SR):int(offset * synth.SR) + n]
        while part.shape[1] < n and name not in ALIGN:          # a loop piece: it starts again
            part = np.concatenate([part, x[:, :n - part.shape[1]]], axis=1)
        last = e >= length - .01
        synth.add(music, begin, faded(part, cross if a > 0 else .8, 1.4 if last else cross))
        report.append('%s from %.1f s to %.1f s (the file from %.1f s)' % (name, begin, begin + part.shape[1] / synth.SR, offset))
    music *= under * 10 ** (BED / 20)
    played = synth.silence(total)
    for p in plan:
        for c in p['cues']:
            x = synth.load(AUDIO / (c['file'] + '.mp3'))
            a = int(c.get('start', 0) * synth.SR)
            x = x[:, a:a + int(c['seconds'] * synth.SR)] if c.get('seconds') else x[:, a:]
            synth.add(played, p['start'] + c['at'], faded(x, *c.get('fade', (0, 0))), 10 ** (c.get('gain', 0.) / 20))
    print('  the film:', end='')
    mix = synth.master(voice + music + played, -14., -1.3)
    synth.save(out, mix[:, :int(round(length * synth.SR))])
    for r in report:
        print('  music under the voice: ' + r)
    print('  %d sounds played as themselves' % sum(len(p['cues']) for p in plan))
    return out
