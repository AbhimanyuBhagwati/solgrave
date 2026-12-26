#!/usr/bin/env python3
"""Is every sound in the film where the picture says it is?

    python3 check_sound.py out/making.mp4

Takes the film's own sound, and for every line of the voice and every one of the game's sounds that the film plays
as itself (five pieces of music, eighteen effects) lays the original over the place the plan gives it: how well
they match (1.0: the same sound) and how far off in time the best match is. A report, nothing is changed.
"""
import os
import pathlib
import subprocess as sp
import sys

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))
import filmtools as ft  # noqa: E402


def main(film):
    try:
        import skia  # noqa: F401
    except ImportError:
        py = os.path.expanduser(ft.settings().get('lesson_python') or ft.settings().get('kokoro_python'))
        os.execv(py, [py, __file__] + sys.argv[1:])
    import numpy as np
    import lesson
    import synth
    import sound
    F = lesson.load(str(HERE / 'making.py'))[0]
    plan, length = F.plan()
    raw = sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', film, '-map', '0:a:0', '-f', 'f32le', '-ac', '1', '-ar', str(synth.SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<f4').astype(float)
    print('%s: %.2f s of sound; the plan is %.2f s' % (pathlib.Path(film).name, x.size / synth.SR, length))

    def match(part, at, reach=.3):
        """(likeness 0..1, seconds off) of `part` laid on the film's sound at `at`."""
        part = part[:int(2.5 * synth.SR)]
        a, n, r = int(at * synth.SR), part.size, int(reach * synth.SR)
        seg = x[max(0, a - r):a + n + r]
        if seg.size < n + 2 or not np.any(part):
            return 0., 0.
        c = np.correlate(seg, part, 'valid')
        e = np.sqrt(np.convolve(seg ** 2, np.ones(n), 'valid') * (part ** 2).sum()) + 1e-12
        k = int(np.argmax(c / e))
        return float((c / e)[k]), (k - (a - max(0, a - r))) / synth.SR

    worst = []
    rows = []
    for p in plan:
        for wav, at in p['wavs']:
            v = synth.load(wav).mean(axis=0)
            rows.append(('voice', pathlib.Path(wav).stem[:8], p['name'], at) + match(v, at))
        for c in p['cues']:
            s = synth.load(sound.AUDIO / (c['file'] + '.mp3')).mean(axis=0)
            a = int(c.get('start', 0) * synth.SR)
            s = s[a + int(.6 * synth.SR):] if c.get('fade', (0, 0))[0] else s[a:]         # after the fade-in, for music
            off = .6 if c.get('fade', (0, 0))[0] else 0
            rows.append(('game sound', c['file'], p['name'], p['start'] + c['at'] + off) + match(s, p['start'] + c['at'] + off))
    for kind in ('voice', 'game sound'):
        some = [r for r in rows if r[0] == kind]
        like, off = [r[4] for r in some], [abs(r[5]) for r in some]
        print('%-10s %2d placed: likeness %.2f to %.2f, at most %.0f ms off' % (kind, len(some), min(like), max(like), max(off) * 1000))
    for r in rows:
        if r[0] == 'game sound' or r[4] < .5 or abs(r[5]) > .05:
            print('  %-10s %-14s in %-8s at %6.2f s: likeness %.2f, %+.0f ms' % (r[0], r[1], r[2], r[3], r[4], r[5] * 1000))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else str(HERE / 'out' / 'making.mp4'))
