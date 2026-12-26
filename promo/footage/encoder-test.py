#!/usr/bin/env python3
# Encoder test: the kept pictures of one take, encoded several ways; how closely each file follows the pictures.
#
#   KEEP_PICTURES=1 node promo/footage/capture.mjs NAME          # a take with every picture kept in _work/pictures/NAME/
#   python3 promo/footage/encoder-test.py promo/footage/_work/pictures/NAME OUT_DIR [A,B,H]
#   rm -r promo/footage/_work/pictures OUT_DIR                   # the pictures are about 1.3 MB each
#
# The result of 26 December 2026 is in _work/encoder-test.json (two takes: the Cinder Hound close-up and the title screen).
# Needs ffmpeg and ffprobe. The pictures must be the JPEG pictures the tool takes by default (not FMT=png).
import json, os, re, statistics, subprocess, sys

pics, out = sys.argv[1], sys.argv[2]
only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)
W, H = 320, 180
# the same scaling and colour handling as capture.mjs gives the encoder
SCALE = 'scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p'
SRC = ['-framerate', '60', '-i', os.path.join(pics, 'f-%05d.jpg')]
TAGS = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-r', '60', '-an']
BASE = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '14']

VARIANTS = {
    'A the 31 clips (g 30)': ['-g', '30'],
    'B mbtree off (the tool now)': ['-g', '30', '-x264-params', 'mbtree=0'],
    'C no decimate, no fast skip': ['-g', '30', '-x264-params', 'no-dct-decimate=1:no-fast-pskip=1'],
    'D B+C': ['-g', '30', '-x264-params', 'mbtree=0:no-dct-decimate=1:no-fast-pskip=1'],
    'E tune grain': ['-g', '30', '-tune', 'grain'],
    'F mbtree off, ip/pb ratio 1': ['-g', '30', '-x264-params', 'mbtree=0:ipratio=1.0:pbratio=1.0'],
    'G no B-frames': ['-g', '30', '-bf', '0'],
    'H one keyframe (g 600)': ['-g', '600'],
    'I D + ip/pb ratio 1': ['-g', '30', '-x264-params', 'mbtree=0:no-dct-decimate=1:no-fast-pskip=1:ipratio=1.0:pbratio=1.0'],
}

def small(args):
    b = subprocess.run(['ffmpeg', '-loglevel', 'error'] + args + ['-f', 'rawvideo', '-'], capture_output=True).stdout
    n = len(b) // (W * H)
    return [b[i * W * H:(i + 1) * W * H] for i in range(n)]

def series(fr):   # entry i: frame i against frame i-1, mean difference of the small grey picture, 0 to 255
    return [0.0] + [sum(abs(x - y) for x, y in zip(fr[i - 1], fr[i])) / (W * H) for i in range(1, len(fr))]

pre = series(small(SRC + ['-vf', f'scale={W}:{H}:flags=area,format=gray']))
n = len(pre)
print('pictures', n)
before = [k - 1 for k in range(30, n, 30)]; at = list(range(30, n, 30))     # the frames the 31 clips' settings treat specially
other = [i for i in range(5, n - 5) if i % 30 not in (29, 0)]

def ratio(idx, s):
    r = []
    for k in idx:
        nb = [j for j in list(range(k - 4, k)) + list(range(k + 1, k + 5)) if 1 <= j < n and j % 30 not in (29, 0)]
        r.append(s[k] / statistics.median(s[j] for j in nb))
    return round(sum(r) / len(r), 3)

res = {}
for name, opts in VARIANTS.items():
    if only and name[0] not in only: continue
    f = os.path.join(out, re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + SRC + ['-vf', SCALE] + BASE + opts + TAGS + [f], check=True)
    d = series(small(['-i', f, '-vf', f'scale={W}:{H}:flags=area,format=gray']))
    stats = f + '.psnr'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f] + SRC + ['-filter_complex', f'[1:v]{SCALE}[ref];[0:v][ref]psnr=stats_file={stats}', '-f', 'null', '-'], check=True)
    py = [float(re.search(r'psnr_y:([0-9.inf]+)', l).group(1)) for l in open(stats)]
    os.remove(stats)
    types = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'frame=key_frame', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.split()
    res[name] = {
        'megabytes': round(os.path.getsize(f) / 1e6, 2), 'keyframes_after_first': sum(1 for i, k in enumerate(types) if k[0] == '1' and i > 0),
        'psnr_y_mean': round(sum(py) / len(py), 2), 'psnr_y_least': round(min(py), 2),
        'psnr_y_frames_29_59': round(sum(py[i] for i in before) / len(before), 2), 'psnr_y_frames_30_60': round(sum(py[i] for i in at) / len(at), 2), 'psnr_y_other': round(sum(py[i] for i in other) / len(other), 2),
        'change_frames_29_59_over_neighbours': ratio(before, d), 'change_frames_30_60_over_neighbours': ratio(at, d),
        'change_error_mean': round(sum(abs(d[i] - pre[i]) for i in range(1, n)) / (n - 1), 4), 'change_error_most': round(max(abs(d[i] - pre[i]) for i in range(1, n)), 3),
    }
    print(name, json.dumps(res[name]))
ref = {'change_frames_29_59_over_neighbours': ratio(before, pre), 'change_frames_30_60_over_neighbours': ratio(at, pre), 'change_least_middle_most': [round(min(pre[1:]), 3), round(statistics.median(pre[1:]), 3), round(max(pre[1:]), 3)]}
print('the pictures themselves', json.dumps(ref))
json.dump({'pictures': n, 'the_pictures_themselves': ref, 'encodings': res}, open(os.path.join(out, 'result.json'), 'w'), indent=1)
