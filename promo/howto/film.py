#!/usr/bin/env python3
"""Makes "Solgrave - how to play": renders the frames in turns with the lock the makers share, then joins them with the sound.

    python3 film.py rough      a first look: half size, 3 pictures a second, under two minutes of the graphics chip, so without the lock
    python3 film.py draft      half size -> ~/Movies/Solgrave/drafts/howto-draft.mp4 and howto-draft-sheet.jpg
    python3 film.py film       1920x1080 -> ~/Movies/Solgrave/Solgrave - how to play.mp4 and .srt
    python3 film.py sound      only the sound -> build/sound.wav
    python3 film.py status     how far the frames are

    STEP=4 (draft: every 4th frame, 15 pictures a second) or STEP=1 (film: 60 a second; 2 gives 30) can be set.

One Blender at a time, and only while this film holds promo/render.lock (promo/BRIEF.md): a turn lasts at most TURN
seconds, then the lock goes back and is left free for at least a minute. A stopped run goes on where it stopped.
"""
import glob
import hashlib
import json
import os
import pathlib
import shutil
import subprocess as sp
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))
import filmtools as ft

PROMO = HERE.parent
LOCK, RELEASED = PROMO / 'render.lock', HERE / '_work' / 'render-lock-released'
MOVIES = pathlib.Path.home() / 'Movies' / 'Solgrave'
BUILD = pathlib.Path('build')
TURN = float(os.environ.get('TURN', 8.5 * 60))
NAME = 'Solgrave - how to play'
holding = [0.]


def say(s):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), s), flush=True)


def progress_line(s):
    with open(PROMO / 'progress.log', 'a') as f:
        f.write('%s howto: %s\n' % (time.strftime('%Y-%m-%d %H:%M'), s))


# ── the lock ─────────────────────────────────────────────────────────────────
def take():
    try:
        rest = RELEASED.stat().st_mtime + 62 - time.time()
    except OSError:
        rest = 0
    if rest > 0:
        say('leaving the render lock free for %d s more (others get their turn)' % rest)
        time.sleep(rest)
    waited = 0
    while True:
        try:
            os.mkdir(LOCK)
            (LOCK / 'who').write_text('howto\n')
            holding[0] = time.time()
            if waited:
                say('got the render lock after %d s' % waited)
            return
        except FileExistsError:
            try:
                who, age = (LOCK / 'who').read_text().strip(), (time.time() - (LOCK / 'who').stat().st_mtime) / 60
            except OSError:
                who, age = '?', 0
            if age > 30:
                say('the render lock is %d minutes old (held by "%s"): removing it, as the brief allows' % (age, who))
                shutil.rmtree(LOCK, ignore_errors=True)
                continue
            if waited % 120 == 0:
                say('waiting for the render lock (held by "%s")' % who)
            if waited == 900:
                progress_line('has now waited 15 minutes for the render lock (held by "%s")' % who)
            time.sleep(10)
            waited += 10


def give():
    if not holding[0]:
        return
    try:
        if (LOCK / 'who').read_text().strip() == 'howto':
            shutil.rmtree(LOCK, ignore_errors=True)
    except OSError:
        pass
    RELEASED.parent.mkdir(exist_ok=True)
    RELEASED.write_text(time.strftime('%Y-%m-%d %H:%M:%S\n'))
    say('gave the render lock back (this turn: %d s)' % (time.time() - holding[0]))
    holding[0] = 0.


# ── building ─────────────────────────────────────────────────────────────────
def lines(log, *starts):
    for ln in open(log, errors='replace'):
        if ln.startswith(starts):
            print(ln.rstrip(), flush=True)


def build():
    """Runs tour.py once without rendering: writes build/film.json and prints what it noticed."""
    log = ft.farm('tour.py', [['list']], BUILD / 'log')[0]
    lines(log, 'length', '  ')
    return json.load(open(BUILD / 'film.json'))


def stamp(extra):
    """Changes when anything that draws changes. Frames from older scripts or clips can't be mixed with new ones."""
    h = hashlib.sha1((extra + os.environ.get('HOWTO_CLIPS', '')).encode())
    for p in ('kit.py', 'output.py', 'parts.py', 'stage.py', 'tour.py', 'script.py', 'voice/lines.json'):
        h.update(open(p, 'rb').read())
    for p in sorted(glob.glob('clips/*.mp4')) + sorted(glob.glob(str(PROMO / 'footage/clips/world-*.mp4'))):
        h.update(('%s %d %d' % (p, os.path.getsize(p), os.path.getmtime(p))).encode())
    return h.hexdigest()


def sound():
    say('sound')
    lines(ft.farm('mix.py', [[HERE / BUILD / 'sound.wav']], BUILD / 'log')[0], '  ')
    return BUILD / 'sound.wav'


def frames(base, wanted, step, percent, samples, lock=True):
    """Renders what is missing, one turn with the lock after another."""
    os.makedirs(base / 'frames', exist_ok=True)
    if not lock:                                             # a light job (well under two minutes of the graphics chip): BRIEF.md asks no lock for it
        log = ft.farm('tour.py', [['render', wanted[0], wanted[-1], step, base / 'frames', percent]], BUILD / 'log', {'SAMPLES': str(samples)})
        return
    status = HERE / '_work' / 'render-status.txt'
    while True:
        todo = ft.missing(base / 'frames', wanted)
        if not todo:
            return
        take()
        log = open(BUILD / 'log' / ('render-%s.txt' % base.name), 'a')
        p = sp.Popen(ft.command('tour.py', ['render', todo[0], wanted[-1], step, base / 'frames', percent]), stdin=sp.DEVNULL, stdout=log,
                     stderr=sp.STDOUT, env={**os.environ, 'SAMPLES': str(samples)})
        try:
            while p.poll() is None:
                time.sleep(3)
                done = len(wanted) - len([n for n in wanted if not (base / 'frames' / ('f%05d.png' % n)).exists()])
                status.write_text('%s %s: %d of %d frames (%d %%)\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), base.name, done, len(wanted), 100 * done // len(wanted)))
                if time.time() - holding[0] > TURN:
                    say('this turn with the render lock is over: %d of %d frames' % (done, len(wanted)))
                    p.terminate()
                    p.wait()
                    break
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait()
            log.close()
            give()
        if p.returncode not in (0, -15) and len(ft.missing(base / 'frames', wanted)) == len(todo):
            sys.exit('Blender stopped with an error and made no frame; see build/log/render-%s.txt' % base.name)


def in_a_row(files, folder):
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    for i, f in enumerate(files, 1):
        try:
            os.link(f, '%s/f%05d.png' % (folder, i))
        except OSError:
            shutil.copy(f, '%s/f%05d.png' % (folder, i))


def film(final, rough=False):
    began = time.time()
    ft.awake()
    d = build()
    last = round(d['end'] * 60) + 1
    step = int(os.environ.get('STEP', 1 if final else 20 if rough else 4))
    percent, samples = (100, int(os.environ.get('SAMPLES', 16))) if final else (50, 8)
    base = BUILD / ('film' if final else 'rough' if rough else 'draft')
    now = stamp('%d %d %d' % (step, percent, samples))
    if base.exists() and (not (base / 'made-from').exists() or (base / 'made-from').read_text() != now):
        say('the scripts or clips have changed, so the frames start anew')
        shutil.rmtree(base)
    os.makedirs(base / 'frames', exist_ok=True)
    (base / 'made-from').write_text(now)
    if not (base / 'film.json').exists() or len(list((base / 'frames').glob('*.png'))) == 0:
        shutil.copy(BUILD / 'film.json', base / 'film.json')
    wanted = list(range(1, last + 1, step))
    say('%d of %d frames to make (%d x %d, %g pictures a second)' % (len(ft.missing(base / 'frames', wanted)), len(wanted), 1920 * percent // 100, 1080 * percent // 100, 60 / step))
    frames(base, wanted, step, percent, samples, lock=not rough)
    files = {ft.number(p): p for p in (base / 'frames').glob('*.png')}
    in_a_row([files[n] for n in wanted], base / 'row')
    os.environ['FILM_JSON'] = str((base / 'film.json').resolve())      # the lines and sounds as they were when these frames began
    out = MOVIES / (NAME + '.mp4') if final else MOVIES / 'drafts' / 'howto-draft.mp4'
    os.makedirs(out.parent, exist_ok=True)
    srt = out.with_suffix('.srt') if final else BUILD / 'howto-draft.srt'
    sp.run([sys.executable, 'subs.py', BUILD / 'chapters.txt', srt], check=True)
    work = BUILD / ('film.mp4' if final else 'draft.mp4')
    ft.join(base / 'row/f%05d.png', '60/%d' % step, sound(), work, chapters=BUILD / 'chapters.txt', crf=16 if final else 22)
    shutil.copy(work, out)
    say('%s, made in %s' % (out, ft.clock(time.time() - began)))
    wrong = ft.check(out)
    sheet = out.with_name('howto-draft-sheet.jpg') if not final else BUILD / 'film-sheet.jpg'
    ft.sheet(sheet, [out], 30, 6, 480)
    say(str(sheet))
    return out, wrong


def main():
    a = sys.argv[1:] or ['help']
    if a[0] in ('draft', 'film', 'rough'):
        try:
            film(a[0] == 'film', a[0] == 'rough')
        finally:
            give()
    elif a[0] == 'sound':
        build()
        print(HERE / sound())
    elif a[0] == 'status':
        for k in ('draft', 'film'):
            if (BUILD / k / 'frames').exists():
                print(k, len(list((BUILD / k / 'frames').glob('*.png'))), 'frames')
        f = HERE / '_work' / 'render-status.txt'
        print(f.read_text() if f.exists() else 'no render yet')
    else:
        print(__doc__)


main()
