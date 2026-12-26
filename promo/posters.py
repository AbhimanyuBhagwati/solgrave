#!/usr/bin/env python3
"""Makes the pictures that stand for the films in the README: docs/films/*.jpg.

Each is one frame of the finished film, with the film's name, its measured length and a play mark, drawn by a hidden
Chrome at 1280x720. A film that is not in ~/Movies/Solgrave yet is left out.

It also makes docs/films/the-four-champions.jpg: four frames of the tall teaser side by side, one for each house's
Champion (the game's own model files, path traced in Blender for the teaser).

    python3 promo/posters.py            make them all
    python3 promo/posters.py --list     only say what it would make

Needs ffmpeg and Google Chrome.
"""
import base64
import html
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILMS_DIR = Path.home() / 'Movies' / 'Solgrave'
OUT = ROOT / 'docs' / 'films'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

# (the film's file, the picture's name, the words on it, the second of the film that is shown)
POSTERS = [
    ('Solgrave - teaser (16x9).mp4', 'teaser.jpg', 'THE TEASER', 9.0),
    ('Solgrave - how to play.mp4', 'how-to-play.jpg', 'HOW TO PLAY', 30.0),
    ('Solgrave - how it was made.mp4', 'how-it-was-made.jpg', 'HOW IT WAS MADE', 62.0),
    ('Solgrave - the sound.mp4', 'the-sound.jpg', 'THE SOUND', 16.5),
]

# the tall teaser, and the second at which each house's Champion stands with its name
CHAMPIONS = ('Solgrave - teaser (4x5).mp4', 'the-four-champions.jpg', (9.6, 12.6, 15.6, 18.6))

PAGE = '''<!DOCTYPE html><meta charset="utf-8">
<style>
@font-face { font-family: 'Cinzel'; src: url(data:font/woff2;base64,%(font)s) format('woff2'); font-weight: 400 900; }
html, body { margin: 0; width: 1280px; height: 720px; overflow: hidden; background: #05040a; }
.frame { position: absolute; inset: 0; background: url("%(frame)s") center / cover; }
.shade { position: absolute; inset: 0;
         /* solid at the foot, so that the film's own caption does not show under the words */
         background: linear-gradient(180deg, rgba(5,4,10,.10) 0%%, rgba(5,4,10,0) 30%%, rgba(5,4,10,.70) 66%%, rgba(5,4,10,1) 84%%); }
.play { position: absolute; left: 50%%; top: 40%%; width: 156px; height: 156px; margin: -78px 0 0 -78px;
        border-radius: 50%%; background: rgba(10,7,18,.62); border: 4px solid #e9c46a;
        box-shadow: 0 0 70px rgba(233,196,106,.40); }
.play::after { content: ''; position: absolute; left: 60px; top: 42px; border-left: 56px solid #ffdf9a;
               border-top: 34px solid transparent; border-bottom: 34px solid transparent; }
h1 { position: absolute; left: 0; right: 0; bottom: 104px; margin: 0; text-align: center; white-space: nowrap;
     font: 700 84px/1 'Cinzel', serif; letter-spacing: .12em; padding-left: .12em; color: #ffe9b0;
     text-shadow: 0 3px 26px #000, 0 0 2px #000; }
p { position: absolute; left: 0; right: 0; bottom: 42px; margin: 0; text-align: center;
    font: 500 38px/1 -apple-system, 'Helvetica Neue', sans-serif; letter-spacing: .05em; color: #efe6d2;
    text-shadow: 0 2px 14px #000; }
</style>
<div class="frame"></div><div class="shade"></div><div class="play"></div>
<h1>%(title)s</h1><p>%(length)s</p>
'''


def seconds(film):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(film)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def spoken(s):
    s = int(round(s))
    return ('%d min %02d s' % (s // 60, s % 60)) if s >= 60 else '%d s' % s


def make(film, name, title, at, work):
    frame, page, shot = work / 'frame.jpg', work / 'poster.html', work / 'poster.png'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(at), '-i', str(film), '-frames:v', '1',
                    '-vf', 'scale=1280:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1280:720',
                    '-q:v', '2', str(frame)], check=True)
    font = base64.b64encode((ROOT / 'assets' / 'fonts' / 'Cinzel-latin.woff2').read_bytes()).decode()
    page.write_text(PAGE % dict(font=font, frame=frame.name, title=html.escape(title), length=spoken(seconds(film))))
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--user-data-dir=' + str(work / 'chrome'),
                    '--window-size=1280,720', '--screenshot=' + str(shot), page.as_uri()],
                   capture_output=True, check=True, timeout=120)
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(shot), '-vf', 'crop=1280:720:0:0', '-q:v', '3',
                    str(OUT / name)], check=True)
    return OUT / name


def champions(film, name, times, work):
    """Four frames of the tall teaser side by side, 2560 wide."""
    frames = []
    for i, at in enumerate(times):
        frame = work / ('champion-%d.png' % i)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(at), '-i', str(film), '-frames:v', '1',
                        str(frame)], check=True)
        frames.append(frame)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error']
    for frame in frames:
        cmd += ['-i', str(frame)]
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd + ['-filter_complex', 'hstack=%d,scale=2560:-2:flags=lanczos' % len(frames), '-q:v', '3',
                          str(OUT / name)], check=True)
    return OUT / name


if __name__ == '__main__':
    for file, name, title, at in POSTERS:
        film = FILMS_DIR / file
        if not film.exists():
            print('not there yet: %s' % file)
            continue
        if '--list' in sys.argv:
            print('%s -> docs/films/%s (%s)' % (file, name, spoken(seconds(film))))
            continue
        with tempfile.TemporaryDirectory() as work:
            out = make(film, name, title, at, Path(work))
        print('%s: %d kB' % (out.relative_to(ROOT), out.stat().st_size // 1000))
    file, name, times = CHAMPIONS
    film = FILMS_DIR / file
    if not film.exists():
        print('not there yet: %s' % file)
    elif '--list' in sys.argv:
        print('%s -> docs/films/%s (frames at %s s)' % (file, name, ', '.join('%g' % t for t in times)))
    else:
        with tempfile.TemporaryDirectory() as work:
            out = champions(film, name, times, Path(work))
        print('%s: %d kB' % (out.relative_to(ROOT), out.stat().st_size // 1000))
