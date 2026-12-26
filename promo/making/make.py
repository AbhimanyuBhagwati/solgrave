#!/usr/bin/env python3
"""Makes the film. Run it with any Python 3.9 or newer, in this folder; the drawing needs skia-python, so it moves
itself into the Python that has it (settings: lesson_python, else kokoro_python).

    python3 make.py voice making.py           speaks every line and checks it by listening (voice.py)
    python3 make.py still making.py SCENE T   one picture → _work/still.png: scene number or name, T seconds in (negative: from its end)
    python3 make.py sheet making.py           pictures all through every scene → _work/sheet.png (and what is where)
    python3 make.py sound making.py           the film's sound alone → build/mix/sound.wav (film makes it too, if it is not there)
    python3 make.py film making.py draft      the whole film, small and quick → out/making-draft.mp4
    python3 make.py film making.py            the film at full quality → out/making.mp4, .srt and .json

Order: prep.py (facts, sound), stages.py (the knight), voice, sheet (look at it), film draft, film.
The film is drawn on the processor only (skia and x264), a few pieces side by side at low priority, so that it
does not get in the way of anything that needs the graphics chip.
"""
import functools
import json
import os
import pathlib
import subprocess as sp
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))
import filmtools as ft  # noqa: E402

OUT, BUILD = HERE / 'out', HERE / 'build'
LOOK = HERE / '_work'           # test pictures (still, sheet): throw-away
PIECE = 120                     # pictures per piece; pieces are drawn side by side
WORKERS = 6
QUALITY = dict(draft=dict(scale=.5, preset='veryfast', crf=27), full=dict(scale=1., preset='slow', crf=17))


def into_skia():
    """Goes on in the Python that has skia-python, numpy and soundfile."""
    try:
        import skia  # noqa: F401
        import numpy  # noqa: F401
        return
    except ImportError:
        pass
    s = ft.settings()
    py = s.get('lesson_python') or s.get('kokoro_python') or str(pathlib.Path.home() / '.local/share/blender-video/kokoro/bin/python')
    py = os.path.expanduser(py)
    if not os.path.exists(py) or os.path.realpath(py) == os.path.realpath(sys.executable):
        sys.exit('The film is drawn with skia-python. Put the path of a Python that has it into\n'
                 '~/.config/blender-video/settings.json as "lesson_python".')
    os.execv(py, [py, __file__] + sys.argv[1:])


# ── drawing, in pieces side by side ──────────────────────────────────────────
@functools.lru_cache(4)
def planned(path, j=0):
    import lesson
    F = lesson.load(path)[j]
    plan, length = F.plan()
    return F, plan, length


def piece(job):
    path, i, a, b, out, q = job
    os.nice(8)
    import skia
    import lesson
    F, plan, _ = planned(path)
    w, h = round(lesson.W * q['scale']), round(lesson.H * q['scale'])
    surface = skia.Surface(w, h)
    enc = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (w, h), '-r', str(lesson.FPS),
                    '-i', '-', '-vf', ft.COLOUR % '', '-c:v', 'libx264', '-preset', q['preset'], '-crf', str(q['crf']), '-threads', '2',
                    '-x264-params', 'aq-mode=3:deblock=-1,-1', '-profile:v', 'high', *ft.TAGS, out], stdin=sp.PIPE)
    for f in range(a, b):
        with surface as c:
            c.save()
            c.scale(q['scale'], q['scale'])
            F.frame(c, i, plan, f)
            c.restore()
        enc.stdin.write(surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('ffmpeg could not write ' + out)
    return out


def chapters(plan, length, path):
    """The chapters, as ffmpeg wants them."""
    marks = [(p['start'], p['chapter']) for p in plan if p['chapter']]
    text = ';FFMETADATA1\n'
    for (a, name), (e, _) in zip(marks, marks[1:] + [(length, None)]):
        text += '[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s\n' % (round(a * 1000), round(e * 1000), name)
    pathlib.Path(path).write_text(text)
    return marks


def mixed(path):
    """The film's sound, mixed once: made again only when a line, a time or a level has changed."""
    import hashlib
    import sound
    F, plan, length = planned(str(path))
    what = [round(length, 3), sound.BED, sound.DUCK, sorted(sound.ALIGN.items()), [os.path.getmtime(HERE / f) for f in ('sound.py', 'synth.py')],
            [(p['name'], round(p['start'], 3), [(pathlib.Path(w).name, round(at, 3)) for w, at in p['wavs']], None if p['bed'] is ... else p['bed'] or '', p['cues']) for p in plan]]
    key = hashlib.sha1(json.dumps(what, sort_keys=True, default=str).encode()).hexdigest()
    folder = BUILD / 'mix'
    folder.mkdir(parents=True, exist_ok=True)
    wav, mark = folder / 'sound.wav', folder / 'sound.key'
    if wav.exists() and mark.exists() and mark.read_text() == key:
        print('  the sound is mixed already: %s' % wav)
        return wav
    t0 = time.time()
    sound.soundtrack(F, plan, length, wav)
    mark.write_text(key)
    print('  mixed in %d s' % (time.time() - t0))
    return wav


def film(path, kind='full'):
    q = QUALITY[kind]
    F, plan, length = planned(str(path))
    if F.missing:
        sys.exit('%s: %d lines are not spoken yet; first: python3 make.py voice %s' % (F.name, len(F.missing), path.name))
    name = F.name + ('-draft' if kind == 'draft' else '')
    work = BUILD / name
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob('*.mp4'):
        old.unlink()
    jobs = []
    for i, p in enumerate(plan):
        n = round(p['dur'] * 30)
        for a in range(0, n, PIECE):
            jobs.append((str(path), i, a, min(n, a + PIECE), str(work / ('%02d_%05d.mp4' % (i, a))), q))
    print('%s: %d scenes, %s, %d pieces, %s' % (name, len(plan), ft.clock(length), len(jobs), kind), flush=True)
    t0, files = time.time(), []
    with ProcessPoolExecutor(WORKERS) as pool:
        for k, f in enumerate(pool.map(piece, jobs), 1):
            files.append(f)
            if k % 6 == 0 or k == len(jobs):
                print('  drawn %d of %d pieces  (%d s)' % (k, len(jobs), time.time() - t0), flush=True)
    (work / 'list.txt').write_text(''.join("file '%s'\n" % f for f in files))
    wav = mixed(path)
    marks = chapters(plan, length, work / 'chapters.txt')
    OUT.mkdir(exist_ok=True)
    out = OUT / (name + '.mp4')
    ft.ffmpeg('-f', 'concat', '-safe', 0, '-i', work / 'list.txt', '-i', wav, '-i', work / 'chapters.txt', '-map', '0:v', '-map', '1:a',
              '-map_metadata', 2, '-map_chapters', 2, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-metadata', 'title=' + F.title,
              '-movflags', '+faststart', out)
    caps = [(p['start'] + a, p['start'] + e, c) for p in plan for a, e, c, _ in p['caps']]
    ft.srt(caps, OUT / (name + '.srt'))
    (OUT / (name + '.json')).write_text(json.dumps(dict(name=name, title=F.title, seconds=round(length, 2), scenes=[dict(name=p['name'], start=round(p['start'], 2),
                                                        seconds=round(p['dur'], 2)) for p in plan], chapters=[dict(start=round(a, 2), title=n) for a, n in marks],
                                                        source=path.name, kind=kind), indent=1))
    print(out)
    for a, n in marks:
        print('  chapter  %s  %s' % (ft.clock(a), n))
    return ft.check(out)


def still(path, scene, t):
    F, plan, _ = planned(str(path))
    i = int(scene) if scene.isdigit() else next(k for k, p in enumerate(plan) if p['name'] == scene)
    LOOK.mkdir(exist_ok=True)
    F.picture(plan, i, float(t)).save(str(LOOK / 'still.png'))
    print(LOOK / 'still.png', '  scene %s lasts %.1f s; its lines start at %s' % (plan[i]['name'], plan[i]['dur'], ', '.join('%.1f' % b for b in plan[i]['beats'])))


def moments(p):
    """The moments of a scene worth looking at: just before each new line, its end, and every few seconds in between."""
    out = sorted({round(x, 2) for x in [b - .1 for b in p['beats'][1:]] + [p['dur'] - .4]})
    full, last = [], 0.
    for x in out:
        while x - last > 4.4:
            last += min(3.2, (x - last) / 2)
            full.append(round(last, 2))
        full.append(x)
        last = x
    return full


def sheet(path, only=None):
    import skia
    F, plan, length = planned(str(path))
    shots, names = [], []
    for i, p in enumerate(plan):
        if only and p['name'] not in only:
            continue
        for q in moments(p):
            shots.append(F.picture(plan, i, q))
            names.append('%s %.1f' % (p['name'], q))
    cols, w, h = 4, 640, 360
    surface = skia.Surface(cols * w, -(-len(shots) // cols) * h)
    with surface as c:
        c.clear(skia.ColorBLACK)
        for n, m in enumerate(shots):
            c.drawImageRect(m, skia.Rect.MakeXYWH(n % cols * w, n // cols * h, w - 4, h - 4), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    LOOK.mkdir(exist_ok=True)
    surface.makeImageSnapshot().save(str(LOOK / 'sheet.png'))
    print('%s: %s, %d pictures in %s%s' % (F.name, ft.clock(length), len(shots), LOOK / 'sheet.png',
                                          '' if not F.missing else '  (%d lines not spoken yet: their lengths are guessed)' % len(F.missing)))
    for r in range(0, len(names), cols):
        print('  row %2d:  %s' % (r // cols + 1, '   '.join(names[r:r + cols])))
    for p in plan:
        print('  %-9s %6.1f s  from %s%s' % (p['name'], p['dur'], ft.clock(p['start']), '   chapter: ' + p['chapter'] if p['chapter'] else ''))


def voice(path):
    import lesson
    groups = {}
    for F in lesson.load(str(path)):
        groups.setdefault((F.voice, F.speed), []).extend(F.lines())
    for (who, speed), lines in groups.items():
        BUILD.mkdir(exist_ok=True)
        (BUILD / 'lines.json').write_text(json.dumps(lines))
        sp.run([sys.executable, str(HERE / 'voice.py'), 'say', str(BUILD / 'lines.json'), str(HERE / 'voice'), '--voice', who, '--speed', str(speed)],
               check=True)


def main():
    a = sys.argv[1:] or ['help']
    if a[0] in ('voice', 'still', 'sheet', 'sound', 'film') and len(a) > 1:
        into_skia()
        path = HERE / a[1]
        if a[0] == 'voice':
            voice(path)
        elif a[0] == 'still' and len(a) > 3:
            still(path, a[2], a[3])
        elif a[0] == 'sheet':
            sheet(path, a[2:])
        elif a[0] == 'sound':
            mixed(path)
        elif a[0] == 'film':
            ft.awake()
            film(path, 'draft' if 'draft' in a[2:] else 'full')
        else:
            sys.exit(__doc__)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
