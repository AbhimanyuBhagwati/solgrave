#!/usr/bin/env python3
"""Cuts the chapter about the sound out of "How it was made", as a short film of its own.

    python3 promo/soundfilm.py

It takes two pieces of the finished film in ~/Movies/Solgrave ("Solgrave - how it was made.mp4"): the chapter
"The sound" and the end card. It joins them with a half-second cross-fade, brings the loudness to -14 LUFS, and
writes "Solgrave - the sound.mp4" with its captions (.srt) beside it. The pieces are found from the film's own
chapter marks and the captions from its .srt, so nothing is drawn or spoken anew.

Needs ffmpeg.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FILMS = Path.home() / 'Movies' / 'Solgrave'
SOURCE = FILMS / 'Solgrave - how it was made.mp4'
OUT = FILMS / 'Solgrave - the sound.mp4'
CROSS = 0.5            # seconds of cross-fade between the chapter and the end card
FPS = 30               # pictures a second in the source film
TARGET, CEILING = -14.0, -1.0       # loudness (LUFS) and the highest true peak allowed (dB)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=True, **kw)


def chapters():
    j = json.loads(run(['ffprobe', '-v', 'error', '-show_chapters', '-of', 'json', str(SOURCE)]).stdout)
    return {c['tags']['title']: (float(c['start_time']), float(c['end_time'])) for c in j['chapters']}


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-vn', '-af', 'ebur128=peak=true',
                        '-f', 'null', '-'], capture_output=True, text=True)
    tail = r.stderr.split('Summary:')[-1]
    return (float(re.search(r'I:\s+(-?[\d.]+) LUFS', tail).group(1)),
            float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail).group(1)))


def stamp(t):
    ms = int(round(t * 1000))
    return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def seconds(s):
    h, m, rest = s.split(':')
    return int(h) * 3600 + int(m) * 60 + float(rest.replace(',', '.'))


def captions(pieces):
    """The source film's captions that fall inside the pieces, moved to the new film's clock."""
    out, at = [], 0.0
    blocks = [b for b in SOURCE.with_suffix('.srt').read_text().strip().split('\n\n') if '-->' in b]
    for start, end in pieces:
        start, end = round(start * FPS) / FPS, round(end * FPS) / FPS
        for b in blocks:
            lines = b.split('\n')
            a, z = (seconds(x.strip()) for x in lines[1].split('-->'))
            if a >= start - .01 and z <= end + .01:
                out.append((a - start + at, z - start + at, '\n'.join(lines[2:])))
        at += end - start - CROSS
    return ''.join('%d\n%s --> %s\n%s\n\n' % (i, stamp(a), stamp(z), text) for i, (a, z, text) in enumerate(out, 1))


def graph(sound, card, gain, picture=True):
    # Cut on whole pictures (30 a second), and cut the sound at exactly the same moments, so that picture and
    # sound stay together to the sample.
    n1, m1, n2, m2 = (round(t * FPS) for t in sound + card)
    video = ('[0:v]split[va][vb];'
             '[va]trim=start_frame=%(n1)d:end_frame=%(m1)d,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.4[v1];'
             '[vb]trim=start_frame=%(n2)d:end_frame=%(m2)d,setpts=PTS-STARTPTS[v2];'
             '[v1][v2]xfade=transition=fade:duration=%(x)s:offset=%(off).6f,format=yuv420p[v];')
    audio = ('[0:a]asplit[aa][ab];'
             '[aa]atrim=start=%(s1).6f:end=%(e1).6f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.3[a1];'
             '[ab]atrim=start=%(s2).6f:end=%(e2).6f,asetpts=PTS-STARTPTS[a2];'
             '[a1][a2]acrossfade=d=%(x)s:c1=tri:c2=tri,volume=%(gain).2fdB[a]')
    return ((video if picture else '') + audio) % dict(
        n1=n1, m1=m1, n2=n2, m2=m2, s1=n1 / FPS, e1=m1 / FPS, s2=n2 / FPS, e2=m2 / FPS, x=CROSS,
        off=(m1 - n1) / FPS - CROSS, gain=gain)


if __name__ == '__main__':
    if not SOURCE.exists():
        sys.exit('not there: %s' % SOURCE)
    ch = chapters()
    sound, card = ch['The sound'], ch['Open source']
    with tempfile.TemporaryDirectory() as work:
        # 1. the sound alone, to measure it
        probe = Path(work) / 'sound.wav'
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(SOURCE), '-filter_complex', graph(sound, card, 0, picture=False), '-map', '[a]',
             str(probe)])
        had, peak = loudness(probe)
        gain = min(TARGET - had, CEILING - peak)
        # 2. the film
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(SOURCE), '-filter_complex', graph(sound, card, gain),
             '-map', '[v]', '-map', '[a]', '-map_chapters', '-1', '-map_metadata', '-1',
             '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-r', '30', '-profile:v', 'high',
             '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-colorspace', 'bt709', '-color_range', 'tv',
             '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=13:matrix_coefficients=1',
             '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', str(OUT)])
    OUT.with_suffix('.srt').write_text(captions([sound, card]))
    now, top = loudness(OUT)
    length = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(OUT)]).stdout)
    print('%s: %.1f s, %.1f LUFS (was %.1f, changed by %+.2f dB), peak %.1f dB, %.0f MB'
          % (OUT.name, length, now, had, gain, top, OUT.stat().st_size / 1e6))
