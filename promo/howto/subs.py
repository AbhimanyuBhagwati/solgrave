"""Chapter marks and subtitles for "Solgrave - how to play".   python3 subs.py CHAPTERS.txt SUBTITLES.srt

Reads build/film.json (written by tour.py). The subtitles are the lines as they are shown in the film's captions
(numbers as figures), one cue for each spoken line, in two rows when a line is long.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import filmtools

d = json.load(open(os.environ.get('FILM_JSON') or HERE + '/build/film.json'))
clean = lambda s: re.sub(r'([=;#\\])', r'\\\1', s)
marks = sorted((max(t, 0.), title) for t, title in d['chapters'])
with open(sys.argv[1], 'w') as f:
    f.write(';FFMETADATA1\ntitle=%s\n' % clean(d['name']))
    for (a, title), b in zip(marks, [m[0] for m in marks[1:]] + [d['end']]):
        f.write('[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s\n' % (a * 1000, b * 1000, clean(title)))


def rows(s):
    if len(s) <= 46:
        return s
    cuts = [i for i, c in enumerate(s) if c == ' ']
    i = min(cuts, key=lambda i: abs(i - len(s) / 2) - (6 if s[i - 1] in ',.:;' else 0))
    return s[:i] + '\n' + s[i + 1:]


if len(sys.argv) > 2:
    lines = sorted(d['lines'])
    cues = [(a, min(b + .12, nxt - .02), rows(w)) for (a, b, w, k), nxt in zip(lines, [x[0] for x in lines[1:]] + [d['end']])]
    filmtools.srt(cues, sys.argv[2])
    print('  %d chapters, %d subtitles' % (len(marks), len(cues)))
