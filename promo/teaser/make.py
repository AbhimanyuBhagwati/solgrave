#!/usr/bin/env python3
"""Makes the Solgrave teaser. Run it with any Python 3.9 or newer, in the film's folder.

    python3 make.py text                       the pictures of real source text and test output (text.py)
    python3 make.py plates [draft|full]        the game's real pictures (film.PLATES), cut to each cut's size
    python3 make.py cards                      the words on screen (cards.py)
    python3 make.py still SHOT 1,2.5 [Q] [P]   pictures of one shot → stills/ and stills.png (Q: draft, still or full;
                                               P: wire, clay or lit for the pass shot)
    python3 make.py sheet [Q]                  three pictures of every path-traced shot → sheet.png
    python3 make.py voice                      speaks film.VOICE (voice.py); then make the sound or the film again
    python3 make.py sound                      the game's music and effects and the voice → build/sound.wav
    python3 make.py draft                      the whole film, quickly, both cuts (half size, 16 samples a pixel)
    python3 make.py film [--detach]            the whole film in full quality, both cuts. --detach lets it go on
                                               after this terminal or session closes. Stopped? Run it again.
    python3 make.py progress                   how far the full-quality pictures are
    python3 make.py deliver draft|film         copies the films to ~/Movies/Solgrave under their names
    python3 make.py save SHOT                  the shot as SHOT.blend, to open in Blender

The graphics chip is shared (promo/BRIEF.md, "Added 02:40"): path tracing happens in parts of at most about eight
minutes, each inside promo/render.lock, which is given up between the parts.
"""
import ast
import glob
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess as sp
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
import filmtools as ft  # noqa: E402
import film  # noqa: E402

BUILD = pathlib.Path('build')
PROMO = pathlib.Path(film.ROOT) / 'promo'
LOCK, LOG = PROMO / 'render.lock', PROMO / 'progress.log'
MOVIES = pathlib.Path.home() / 'Movies' / 'Solgrave'
ME = 'teaser'
PART = 560               # seconds of path tracing inside one hold of the lock (the brief: ten minutes or less)
GAP = 75                 # seconds the lock is left alone after it is given back (the brief, "Added at 03:28": at least 60)
GAP_ALONE = 20           # … while no other maker is in the queue (the producer, 26 Dec 05:06: the other films' renders
                         # are finished; 20 s still lets in a maker who tries every 10 s). See gap().
SLOW = {'person': 6., 'tests': 6., 'end': 4.5}        # seconds a picture at least, for shots known to take longer
PACE = {'draft': 1.6, 'still': 3., 'full': 3.3}       # seconds a picture, a first guess; measured as it goes
NAMES = {'wide': '16x9', 'feed': '4x5'}


def lines(log, *starts):
    for ln in open(log, errors='replace'):
        if ln.startswith(starts):
            print(ln.rstrip())


def note(what):
    """One line in the shared log, with the time read from the clock."""
    with open(LOG, 'a') as f:
        f.write('%s %s: %s\n' % (time.strftime('%Y-%m-%d %H:%M'), ME, what))


def even(v):
    return int(round(v)) // 2 * 2


# ── the lock everyone shares ─────────────────────────────────────────────────
GIVEN_BACK = BUILD / 'lock-given-back'       # its date: when this film last gave the lock back
HOLDER = BUILD / 'lock-holder'               # the process of this film that holds the lock
OTHERS = BUILD / 'lock-others'               # its date: when this film last had to wait for another maker


def alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def gap():
    """Seconds to leave the lock alone after giving it back: the short gap only while nobody else wants the lock.
    Somebody does if this film had to wait for the lock in the last 20 minutes, or if another maker has written
    in the shared log in that time that it is waiting for it."""
    now = time.time()
    if OTHERS.exists() and now - OTHERS.stat().st_mtime < 20 * 60:
        return GAP
    try:
        recent = open(LOG, errors='replace').read().splitlines()[-40:]
    except OSError:
        return GAP
    for ln in recent:
        m = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d) ([\w-]+):(.*)', ln)
        if m and m[2] != ME and 'lock' in m[3] and 'wait' in m[3].lower() and now - time.mktime(time.strptime(m[1], '%Y-%m-%d %H:%M')) < 20 * 60:
            return GAP
    return GAP_ALONE


def take():
    """Takes promo/render.lock, waiting for whoever holds it; never sooner than gap() seconds after this film gave
    it back, so that the others get their turn."""
    if GIVEN_BACK.exists():
        rest = gap() - (time.time() - GIVEN_BACK.stat().st_mtime)
        if rest > 0:
            print('  leaving the render lock to the others for %d s more' % rest, flush=True)
            time.sleep(rest)
    waited, told = 0, False
    while True:
        try:
            os.mkdir(LOCK)
            (LOCK / 'who').write_text(ME + '\n')
            HOLDER.write_text(str(os.getpid()))
            if waited:
                print('  got the render lock after %s' % ft.clock(waited), flush=True)
            return
        except FileExistsError:
            try:
                who = (LOCK / 'who').read_text().strip()
                age = time.time() - (LOCK / 'who').stat().st_mtime
            except OSError:
                who, age = '?', 0
            if who == ME and not (HOLDER.exists() and alive(HOLDER.read_text())):
                shutil.rmtree(LOCK, ignore_errors=True)     # left behind by a run of this film that was killed
                continue
            if age > 30 * 60:
                print('  the render lock is %d minutes old (held by "%s"): removing it, as the brief allows' % (age // 60, who), flush=True)
                shutil.rmtree(LOCK, ignore_errors=True)
                continue
            if waited % 120 == 0:
                print('  waiting for the render lock (held by "%s")' % who, flush=True)
            if who != ME:
                OTHERS.write_text(who + '\n')                # another maker is rendering: the longer gap again
            if waited > 15 * 60 and not told:
                note('has waited more than 15 minutes for the render lock (held by "%s")' % who)
                told = True
            time.sleep(10)
            waited += 10


def release():
    try:
        if (LOCK / 'who').read_text().strip() == ME:
            shutil.rmtree(LOCK, ignore_errors=True)
            GIVEN_BACK.write_text(time.strftime('%Y-%m-%d %H:%M:%S') + '\n')
    except OSError:
        pass


# ── the game's real pictures ─────────────────────────────────────────────────
def source_stamp(path):
    st = os.stat(path)
    return '%s %d %d' % (path, st.st_size, int(st.st_mtime))


def from_clip(spec, n, vf, out):
    """n pictures of a clip from `start` seconds, at the speed it was captured: two neighbouring pictures of its 60
    a second are laid over each other for every one of the film's 24 (an even, slightly soft movement)."""
    ft.ffmpeg('-ss', '%.3f' % spec.get('start', 0.), '-i', os.path.join(film.FOOTAGE, spec['clip']),
              '-vf', "tmix=frames=2:weights='1 1',fps=%d,%s" % (film.FPS, vf), '-frames:v', n, out / '%04d.png')


def cover(spec, src_w, src_h, w, h, closer=1.):
    """How to cut a w x h picture out of the source around its focus: (crop w, crop h, x, y)."""
    fx, fy = spec.get('focus', (.5, .5))
    if src_w / src_h > w / h:
        cw, ch = src_h * w / h, src_h
    else:
        cw, ch = src_w, src_w * h / w
    cw, ch = even(cw / closer), even(ch / closer)
    return cw, ch, int(min(max(fx * src_w - cw / 2, 0), src_w - cw)), int(min(max(fy * src_h - ch / 2, 0), src_h - ch))


def picture_size(path):
    d = json.loads(sp.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', str(path)],
                          capture_output=True, text=True, check=True).stdout)['streams'][0]
    return d['width'], d['height']


def plates(quality):
    scale = .5 if quality == 'draft' else 1.
    for shot, spec in film.PLATES.items():
        n = film.frames(shot)
        src = os.path.join(film.FOOTAGE, spec['clip']) if 'clip' in spec else spec['still']
        sw, sh = picture_size(src)
        for cut, (W, H) in film.CUTS.items():
            w, h = even(W * scale), even(H * scale)
            out = BUILD / 'plates' / quality / cut / shot
            stamp = repr((sorted(spec.items()), n, w, h, source_stamp(src)))
            if (out / 'made-from').exists() and (out / 'made-from').read_text() == stamp and len(list(out.glob('*.png'))) == n:
                continue
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            cw, ch, x, y = cover(spec, sw, sh, w, h, spec.get('zoom', 1.) if 'clip' in spec and cut == 'wide' else 1.)
            if 'clip' in spec:
                from_clip(spec, n, 'crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos' % (cw, ch, x, y, w, h), out)
            else:                                           # a still, with a slow move in (drawn three times the size: the move is smooth)
                z0, z1 = spec.get('zoom', (1., 1.))
                fx, fy = spec.get('focus', (.5, .5))
                ft.ffmpeg('-loop', 1, '-i', src, '-vf',
                          "crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos,zoompan=z='%g+%g*on/%d':x='(iw-iw/zoom)*%g':y='(ih-ih/zoom)*%g':d=%d:s=%dx%d:fps=%d"
                          % (cw, ch, x, y, w * 3, h * 3, z0, z1 - z0, max(1, n - 1), fx, fy, n, w, h, film.FPS), '-frames:v', n, out / '%04d.png')
            made = len(list(out.glob('*.png')))
            if made != n:
                sys.exit('%s: %d pictures of %d (is the clip long enough from %.1f s?)' % (out, made, n, spec.get('start', 0.)))
            (out / 'made-from').write_text(stamp)
            print('plate %s %s %s: %d pictures of %s' % (quality, cut, shot, n, os.path.basename(src)), flush=True)


def screen():
    """What the laptop in `person` plays (film.SCREEN): a still or a clip of the real game, as 1920 x 1200."""
    spec, n = film.SCREEN, film.frames('person')
    src = os.path.join(film.FOOTAGE, spec['clip']) if 'clip' in spec else spec['still']
    folder, still = BUILD / 'screens' / 'person-laptop', BUILD / 'screens' / 'person-laptop.png'
    stamp, made = repr((sorted(spec.items()), n, source_stamp(src))), BUILD / 'screens' / 'made-from'
    if made.exists() and made.read_text() == stamp:
        return
    shutil.rmtree(folder, ignore_errors=True)
    still.unlink(missing_ok=True)
    (BUILD / 'screens').mkdir(parents=True, exist_ok=True)
    cw, ch, x, y = cover(spec, *picture_size(src), 1920, 1200)
    vf = 'crop=%d:%d:%d:%d,scale=1920:1200:flags=lanczos' % (cw, ch, x, y)
    if 'clip' in spec:
        folder.mkdir()
        from_clip(spec, n, vf, folder)
    else:
        ft.ffmpeg('-i', src, '-vf', vf, '-frames:v', 1, '-update', 1, still)
    made.write_text(stamp)
    print('screen: %s' % os.path.basename(src), flush=True)


def text():
    made, stamp = BUILD / 'text' / 'made-from', hashlib.sha1(open('text.py', 'rb').read()).hexdigest()
    if not made.exists() or made.read_text() != stamp:
        lines(ft.farm('text.py', [[]], BUILD / 'log')[0], 'text')
        made.write_text(stamp)


def cards():
    h = hashlib.sha1(open('cards.py', 'rb').read() + repr(film.cards()).encode() + repr(film.CUTS).encode()).hexdigest()
    made = BUILD / 'cards' / 'made-from'
    if not made.exists() or made.read_text() != h:
        print('cards', flush=True)
        shutil.rmtree(BUILD / 'cards', ignore_errors=True)
        ft.farm('cards.py', [[]], BUILD / 'log')
        made.write_text(h)


def ready():
    """Everything the shots and the edit need that is not path traced."""
    text()
    screen()


# ── path tracing ─────────────────────────────────────────────────────────────
def jobs():
    """(shot, pass, first, last) for every stretch of pictures the film needs from Blender."""
    out = []
    for name in film.names('cycles'):
        if name == film.PASS_SHOT:
            out += [(name, kind, *film.pass_frames(kind)) for kind, _, _ in film.PASSES]
        else:
            out.append((name, '', 1, film.frames(name)))
    return out


def folder(quality, shot, kind):
    return BUILD / quality / (shot + ('-' + kind if kind else ''))


def under(shot):
    """The music that plays under a shot: (file, seconds into it at the shot's first beat)."""
    t = film.seconds(shot)
    return [(m[0], round(m[1] + t - m[2], 3)) for m in film.MUSIC if m[2] <= t < m[2] + m[3]]


def stamp(shot):
    """Changes when anything this shot draws changes: its function in shots.py and the ones it calls (there and in
    stage.py), studio.py, props.py, its length in film.py and the pictures it shows. Only changed shots are made again."""
    defs = {}
    for p in ('stage.py', 'shots.py'):
        src = open(p).read()
        defs.update({n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)})
    seen, todo = set(), [shot]
    while todo:
        name = todo.pop()
        if name in defs and name not in seen:
            seen.add(name)
            todo += re.findall(r'\b(\w+)\(', defs[name])
    body = ''.join(defs[n] for n in sorted(seen))
    h = hashlib.sha1()
    for p in ('studio.py', 'props.py'):
        h.update(open(p, 'rb').read())
    h.update(body.encode())
    h.update(repr([s[:4] for s in film.SHOTS if s[0] == shot] + [film.SIZE, film.FPS]
                  + ([film.PASSES] if shot == film.PASS_SHOT else [])
                  + (under(shot) if 'spectrum(' in body else [])).encode())                         # it follows the music
    for name in sorted(set(re.findall(r"text\('([\w-]+)'\)", body))):
        h.update(str(os.path.getsize(BUILD / 'text' / (name + '.png'))).encode())
    if 'screen_picture(' in body:
        h.update((BUILD / 'screens' / 'made-from').read_bytes())
    return h.hexdigest()


def render(quality, keep=False):
    base = BUILD / quality
    base.mkdir(parents=True, exist_ok=True)
    stamps = {shot: stamp(shot) for shot in film.names('cycles')}
    for f in base.iterdir():
        shot, made = f.name.split('-')[0], f / 'made-from'
        if f.is_dir() and shot in stamps and any(f.glob('*.png')) and not keep and (not made.exists() or made.read_text() != stamps[shot]):
            print('%s changed since these pictures were made: %s is made again' % (shot, f.name), flush=True)
            shutil.rmtree(f)
    for shot, kind, a, b in jobs():
        folder(quality, shot, kind).mkdir(parents=True, exist_ok=True)
        (folder(quality, shot, kind) / 'made-from').write_text(stamps[shot])

    def left():
        out = []
        for shot, kind, a, b in jobs():
            miss = ft.missing(folder(quality, shot, kind), range(a, b + 1))
            if miss:
                out.append((shot, kind, miss))
        return out

    todo, total = left(), sum(b - a + 1 for _, _, a, b in jobs())
    count = sum(len(m) for _, _, m in todo)
    print('%d of %d pictures to make' % (count, total), flush=True)
    pace_file = BUILD / 'pace.json'
    pace = json.loads(pace_file.read_text()).get(quality, PACE[quality]) if pace_file.exists() else PACE[quality]
    tries, told = 0, 4 * (total - count) // total
    while todo:
        take()
        try:
            began = time.time()
            while todo and time.time() - began < PART - 2 * pace:
                shot, kind, miss = todo[0]
                room = max(3, int((PART - (time.time() - began) - 6) / max(pace, SLOW.get(shot, 0.))))
                a, b = miss[0], miss[min(room, len(miss)) - 1]
                t0 = time.time()
                print('  %s %s%s %d-%d' % (time.strftime('%H:%M'), shot, ' ' + kind if kind else '', a, b), flush=True)
                try:
                    ft.farm('shots.py', [[shot, 'render', a, b, quality, kind or 'lit']], BUILD / 'log')
                except SystemExit as e:
                    if str(e) == 'stopped':                 # this program was told to stop
                        raise
                    # Blender fell over (it did once, 26 Dec 04:05, while the graphics chip's programs were being
                    # stored): the pictures it made are kept, and the rest is asked for again
                    print('    Blender stopped early: %s' % (str(e).strip().splitlines() or ['?'])[-1][:160], flush=True)
                now = left()
                made = count - sum(len(m) for _, _, m in now)
                if made > 0:
                    pace = .5 * pace + .5 * (time.time() - t0) / made
                    pace_file.write_text(json.dumps({**(json.loads(pace_file.read_text()) if pace_file.exists() else {}), quality: pace}))
                    tries = 0
                else:
                    tries += 1
                    if tries > 2:
                        sys.exit('no pictures came out of %s; build/log says more' % shot)
                todo, count = now, count - made
                print('    %d left, %.1f s a picture, about %s of path tracing left' % (count, pace, ft.clock(count * pace)), flush=True)
                quarter = 4 * (total - count) // total
                if quality == 'full' and quarter > told and count:
                    told = quarter                          # the owner can see in the shared log how far it has got
                    note('full quality: %d of %d path-traced pictures made (%d%%), %.1f s a picture, about %s of render time left (the lock\'s turns come on top)'
                         % (total - count, total, 100 * (total - count) // total, pace, ft.clock(count * pace)))
        finally:
            release()


# ── sound, edit ──────────────────────────────────────────────────────────────
def sound():
    print('sound', flush=True)
    lines(ft.farm('sound.py', [[HERE / BUILD / 'sound.wav']], BUILD / 'log')[0], '  ')
    return BUILD / 'sound.wav'


def film_name(cut, quality):
    return '%s-%s%s.mp4' % (film.NAME, NAMES[cut], '-draft' if quality == 'draft' else '')


def edit(quality, wav):
    """Both cuts at once, each in five parts side by side (ten programs: the edit is sums on the processor)."""
    pieces = BUILD / 'pieces'
    pieces.mkdir(exist_ok=True)
    parts = 5
    files = {cut: [HERE / pieces / ('%s-%d.mp4' % (cut, i)) for i in range(parts)] for cut in film.CUTS}
    ft.farm('edit.py', [[cut, quality, i, parts, f] for cut in film.CUTS for i, f in enumerate(files[cut])], BUILD / 'log')
    outs = []
    for cut in film.CUTS:
        name = film_name(cut, quality)
        listing = pieces / ('%s.txt' % cut)
        listing.write_text(''.join("file '%s'\n" % f for f in files[cut]))
        # the colour labels are written here: given to the encoder (ft.TAGS) only the matrix reached the file with
        # this ffmpeg, and a player that is not told the rest may show the film a little lighter
        ft.ffmpeg('-f', 'concat', '-safe', 0, '-i', listing, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                  '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=13:matrix_coefficients=1',
                  '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-colorspace', 'bt709', '-c:a', 'aac',
                  '-b:a', '256k', '-shortest', '-movflags', '+faststart', name)
        ft.srt(film.subtitles(), name[:-4] + '.srt')
        outs.append(name)
    return outs


def make(quality, keep=False):
    began = time.time()
    ft.awake()
    ready()
    plates(quality)
    cards()
    render(quality, keep)
    wav = sound()
    wrong = []
    for out in edit(quality, wav):
        print('%s, made in %s' % (HERE / out, ft.clock(time.time() - began)), flush=True)
        wrong += ft.check(out)
    return wrong


# ── looking ──────────────────────────────────────────────────────────────────
def stills(shot, times, quality='still', kind='lit'):
    shutil.rmtree('stills', ignore_errors=True)
    ready()
    lines(ft.farm('shots.py', [[shot, 'still', times, HERE / 'stills', quality, kind]], BUILD / 'log')[0], 'picture')
    ft.sheet('stills.png', sorted(glob.glob('stills/*.png')), width=640)
    print(HERE / 'stills.png')


def sheet(quality='draft'):
    shutil.rmtree('stills', ignore_errors=True)
    ready()
    for name in film.names('cycles'):
        end = (film.length(name) - 1) / film.FPS
        ft.farm('shots.py', [[name, 'still', '%.2f,%.2f,%.2f' % (end * .1, end * .5, end * .9), HERE / 'stills', quality]], BUILD / 'log')
    files = [f for name in film.names('cycles') for f in sorted(glob.glob('stills/%s-*.png' % name), key=lambda p: float(p.rsplit('-', 1)[1][:-4]))]
    ft.sheet('sheet.png', files, cols=3, width=480)
    print(HERE / 'sheet.png')


def progress():
    total = sum(b - a + 1 for _, _, a, b in jobs())
    done, pace, left = ft.progress(BUILD / 'full', total)
    print('%d of %d pictures, %.0f s each lately (waiting for the shared lock included), about %s left' % (min(done, total), total, pace, ft.clock(left)))


def poster():
    """The film's poster: the frame of the 16:9 film that film.POSTER names."""
    shot, t = film.POSTER
    at = film.seconds(shot, t)
    out = MOVIES / 'Solgrave - teaser poster.jpg'
    ft.ffmpeg('-ss', '%.3f' % at, '-i', film_name('wide', 'full'), '-frames:v', 1, '-update', 1, '-q:v', 2, out)
    return out


def deliver(what):
    if what == 'draft':
        (MOVIES / 'drafts').mkdir(parents=True, exist_ok=True)
        for cut, name in (('wide', 'teaser-draft'), ('feed', 'teaser-draft-4x5')):
            src = film_name(cut, 'draft')
            shutil.copyfile(src, MOVIES / 'drafts' / (name + '.mp4'))
            ft.sheet(MOVIES / 'drafts' / (name + '-sheet.jpg'), [src], 24 if cut == 'wide' else 27, cols=6 if cut == 'wide' else 9,
                     width=480 if cut == 'wide' else 300)
            print(MOVIES / 'drafts' / (name + '.mp4'))
    else:
        MOVIES.mkdir(parents=True, exist_ok=True)
        for cut, label in (('wide', '16x9'), ('feed', '4x5')):
            src = film_name(cut, 'full')
            shutil.copyfile(src, MOVIES / ('Solgrave - teaser (%s).mp4' % label))
            shutil.copyfile(src[:-4] + '.srt', MOVIES / ('Solgrave - teaser (%s).srt' % label))
            print(MOVIES / ('Solgrave - teaser (%s).mp4' % label))
        print(poster())


def main():
    a = sys.argv[1:] or ['help']
    if a[0] == 'text':
        (BUILD / 'text' / 'made-from').unlink(missing_ok=True)
        text()
    elif a[0] == 'plates':
        ready()
        plates(a[1] if len(a) > 1 else 'draft')
    elif a[0] == 'cards':
        (BUILD / 'cards' / 'made-from').unlink(missing_ok=True)
        cards()
    elif a[0] == 'still' and len(a) > 2:
        stills(a[1], a[2], a[3] if len(a) > 3 else 'still', a[4] if len(a) > 4 else 'lit')
    elif a[0] == 'sheet':
        sheet(a[1] if len(a) > 1 else 'draft')
    elif a[0] == 'voice':
        json.dump([v[2] for v in film.VOICE], open(BUILD / 'lines.json', 'w'))
        sp.run([sys.executable, 'voice.py', 'say', BUILD / 'lines.json', 'voice', '--voice', film.VOICE_NAME, '--speed', str(film.VOICE_SPEED), *a[1:]], check=True)
    elif a[0] == 'sound':
        print(HERE / sound())
    elif a[0] == 'draft':
        make('draft', '--keep' in a)
    elif a[0] == 'film':
        if '--detach' in a:
            ft.detach(str(HERE / 'film.log'), [sys.executable, str(HERE / 'make.py'), 'film'] + (['--keep'] if '--keep' in a else []))
        else:
            make('full', '--keep' in a)
    elif a[0] == 'progress':
        progress()
    elif a[0] == 'deliver' and len(a) > 1:
        deliver(a[1])
    elif a[0] == 'save' and len(a) > 1:
        ready()
        ft.farm('shots.py', [[a[1], 'save', HERE / (a[1] + '.blend')]], BUILD / 'log')
        print(HERE / (a[1] + '.blend'))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    BUILD.mkdir(exist_ok=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit('stopped'))       # so that the lock is given back (render's finally)
    main()
