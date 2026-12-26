"""Cuts the film: the shots' pictures, dissolves, the grade, the framing of each cut and the words on screen, into
pieces of H.264 that make.py joins with the sound. Runs in Blender only for its numpy and OpenImageIO.

    blender -b --factory-startup -P edit.py -- CUT QUALITY PART PARTS OUT.mp4

Three kinds of shot (film.SHOTS):
  plate   real pictures of the game, already cut to each cut's size by make.py (build/plates/QUALITY/CUT/SHOT)
  cycles  rendered at film.SIZE (build/QUALITY/SHOT); the wide cut shows the middle 1920 x 1080 of it and the feed
          cut the middle 1080 x 1350, moved by film.FRAMING. The pass shot is three renders that wipe into each
          other from left to right (film.PASSES). These are graded: the dark parts lifted, a little more colour.
  words   black, for the cards alone
A shot with a lead dissolves in over the end of the shot before it; without one it cuts.
"""
import os
import subprocess
import sys

import numpy as np
import OpenImageIO as oiio

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402
import filmtools as ft  # noqa: E402

END_FADE = 20            # pictures over which the film goes to black at its end


def read(path, channels=3):
    buf = oiio.ImageBuf(path)
    if buf.has_error:
        raise SystemExit('%s: %s' % (path, buf.geterror()))
    return buf.get_pixels(oiio.FLOAT)[:, :, :channels]


def curve(points):
    """A smooth curve through (x, y) points from 0 to 1, as a table of 4096 values (monotone cubic)."""
    x, y = np.array([p[0] for p in points]), np.array([p[1] for p in points])
    d = np.diff(y) / np.diff(x)
    m = np.concatenate([[d[0]], (d[:-1] + d[1:]) / 2, [d[-1]]])
    for i in range(len(d)):
        if d[i] == 0:
            m[i] = m[i + 1] = 0
        else:
            a, b = m[i] / d[i], m[i + 1] / d[i]
            s = a * a + b * b
            if s > 9:
                m[i], m[i + 1] = 3 * a / s ** .5 * d[i], 3 * b / s ** .5 * d[i]
    u = np.linspace(0, 1, 4096)
    k = np.clip(np.searchsorted(x, u) - 1, 0, len(d) - 1)
    h, t = x[k + 1] - x[k], (u - x[k]) / (x[k + 1] - x[k])
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * y[k] + (t ** 3 - 2 * t ** 2 + t) * h * m[k] + (-2 * t ** 3 + 3 * t ** 2) * y[k + 1]
            + (t ** 3 - t ** 2) * h * m[k + 1]).astype(np.float32)


_luts = {}


def grade(img, amount):
    """Opens the shadows and the middle a little and adds colour; amount 0 leaves the picture alone."""
    if amount <= 0:
        return img
    if amount not in _luts:
        _luts[amount] = curve([(0, 0)] + [(x, x + lift * amount) for x, lift in ((.06, .03), (.25, .11), (.5, .12), (.8, .08))] + [(1, 1)])
    out = _luts[amount][np.clip((img * 4095).astype(np.int32), 0, 4095)]
    luma = (out * np.array([.2126, .7152, .0722], np.float32)).sum(axis=2, keepdims=True)
    return np.clip(luma + (out - luma) * (1 + .18 * amount), 0, 1)


def size(cut, scale):
    """The cut's picture size at this scale, in even numbers (H.264 needs them)."""
    return tuple(int(v * scale) // 2 * 2 for v in film.CUTS[cut])


def window(img, cut, shot, t, scale):
    """The part of a rendered frame this cut shows."""
    H, W = img.shape[:2]
    w, h = size(cut, scale)
    move = film.FRAMING.get(cut, {}).get(shot, (0, 0))
    if isinstance(move, list):
        ts, xs = zip(*move)
        move = (float(np.interp(t, ts, xs)), 0)
    x0 = int(round((W - w) / 2 + move[0] * scale))
    y0 = int(round((H - h) / 2 - move[1] * scale))
    x0, y0 = min(max(x0, 0), W - w), min(max(y0, 0), H - h)
    return img[y0:y0 + h, x0:x0 + w]


def rendered(quality, shot, n):
    """Picture n of a path-traced shot (the pass shot: its passes, wiping into each other)."""
    if shot != film.PASS_SHOT:
        return read(os.path.join(HERE, 'build', quality, shot, '%04d.png' % n))
    starts = [(kind, round(film.local(shot, s)), wipe) for kind, s, wipe in film.PASSES]
    k = max(i for i, (_, s, _) in enumerate(starts) if n >= s or i == 0)
    img = read(os.path.join(HERE, 'build', quality, '%s-%s' % (shot, starts[k][0]), '%04d.png' % n))
    if k > 0 and n < starts[k][1] + starts[k][2]:              # still wiping in over the pass before
        under = read(os.path.join(HERE, 'build', quality, '%s-%s' % (shot, starts[k - 1][0]), '%04d.png' % n))
        u = (n - starts[k][1] + .5) / starts[k][2]
        u = u * u * (3 - 2 * u)
        x = np.linspace(0, 1, img.shape[1], dtype=np.float32)
        edge = np.clip((u * 1.1 - .05 - x) / .05 + .5, 0, 1)[None, :, None]
        img = under * (1 - edge) + img * edge
    return img


_kept = {}


def kept(quality, shot, n):
    """rendered(), remembering the last few pictures: each is needed for its neighbours too."""
    key = (quality, shot, n)
    if key not in _kept:
        for old in [k for k in _kept if k[1] != shot or abs(k[2] - n) > 4]:
            del _kept[old]
        img = rendered(quality, shot, n)
        H, W = int(round(film.SIZE[1] * (.5 if quality == 'draft' else 1.))), int(round(film.SIZE[0] * (.5 if quality == 'draft' else 1.)))
        if img.shape[:2] != (H, W):                             # rendered smaller to save time (film.FULL): scaled up here
            buf = oiio.ImageBuf(oiio.ImageSpec(img.shape[1], img.shape[0], 3, oiio.FLOAT))
            buf.set_pixels(oiio.ROI(0, img.shape[1], 0, img.shape[0]), img)
            big = oiio.ImageBuf(oiio.ImageSpec(W, H, 3, oiio.FLOAT))
            oiio.ImageBufAlgo.resize(big, buf, 'lanczos3')
            img = np.clip(big.get_pixels(oiio.FLOAT), 0, 1)
        _kept[key] = img
    return _kept[key]


def blocks(a, n=4):
    """Each pixel's value replaced by the mean of its n by n block."""
    h, w = a.shape
    hh, ww = -(-h // n) * n, -(-w // n) * n
    b = np.pad(a, ((0, hh - h), (0, ww - w)), mode='edge').reshape(hh // n, n, ww // n, n).mean(axis=(1, 3))
    return np.repeat(np.repeat(b, n, axis=0), n, axis=1)[:h, :w]


def steady(cur, others):
    """Evens out what the path tracer's denoiser leaves behind: faint blotches that are different in every picture
    and would shimmer in the film. Where a neighbouring picture (in time) differs from this one by no more than
    such a blotch, it is averaged in; where it differs more, something moved there and it is left out. So no place
    in the picture changes by more than about film.STEADY[1] by this, and nothing that moves leaves a trail."""
    low, high = film.STEADY
    acc, total = cur.copy(), np.ones(cur.shape[:2] + (1,), np.float32)
    for img, weight in others:
        d = np.abs(img - cur).max(axis=2)
        w = np.clip((high - blocks(d)) / (high - low), 0, 1) * np.clip((4 * high - d) / (2 * high), 0, 1)      # the place, and the pixel itself
        w = (w * weight)[:, :, None].astype(np.float32)
        acc += img * w
        total += w
    return acc / total


def traced(quality, cut, shot, n, t, scale):
    """Picture n of a path-traced shot as this cut shows it, steadied by its neighbours in time."""
    cur = window(kept(quality, shot, n), cut, shot, t, scale)
    if not film.STEADY:
        return cur
    others = [(window(kept(quality, shot, n + k), cut, shot, t, scale), weight)
              for k, weight in ((-2, .5), (-1, 1.), (1, 1.), (2, .5)) if 1 <= n + k <= film.frames(shot)]
    return steady(cur, others)


def picture(quality, cut, shot, n, scale):
    """Picture n of a shot as this cut shows it."""
    kind = film.kind(shot)
    t = (n - 1 - film.lead(shot)) / film.FPS
    w, h = size(cut, scale)
    if kind == 'words':
        img = np.zeros((h, w, 3), np.float32)
    elif kind == 'plate':
        img = read(os.path.join(HERE, 'build', 'plates', quality, cut, shot, '%04d.png' % n))
        if img.shape[:2] != (h, w):
            raise SystemExit('the plate %s is %s, not %s: make the plates again' % (shot, img.shape[:2], (h, w)))
    else:
        img = grade(traced(quality, cut, shot, n, t, scale), film.GRADE.get(shot, 0.))
    levels = film.LEVELS.get(shot)
    if levels:
        ts, vs = zip(*levels)
        img = img * float(np.interp(t, ts, vs))
    return img


def cards(cut, scale):
    out = []
    for i, (kind, first, last, fade_in, fade_out, words) in enumerate(film.cards()):
        buf = oiio.ImageBuf(os.path.join(HERE, 'build', 'cards', cut, '%03d.png' % i))
        if buf.has_error:
            raise SystemExit('card %d is missing: %s' % (i, buf.geterror()))
        if scale != 1:
            w, h = size(cut, scale)
            small = oiio.ImageBuf(oiio.ImageSpec(w, h, 4, oiio.FLOAT))
            oiio.ImageBufAlgo.resize(small, buf)
            buf = small
        out.append((first, last, fade_in, fade_out, buf.get_pixels(oiio.FLOAT)))
    return out


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    cut, quality, part, parts, out = a[0], a[1], int(a[2]), int(a[3]), a[4]
    scale = .5 if quality == 'draft' else 1.          # the draft's pictures are half size
    w, h = size(cut, scale)
    total = film.total()
    first, last = 1 + total * part // parts, total * (part + 1) // parts
    words = cards(cut, scale)
    rng = np.random.default_rng(part)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(film.FPS),
                            '-i', '-', '-vf', ft.COLOUR % '', '-c:v', 'libx264', '-preset', 'veryfast' if quality == 'draft' else 'slow',
                            '-crf', '20' if quality == 'draft' else '15', '-x264-params', 'aq-mode=3', '-g', str(film.FPS * 2), *ft.TAGS, out],
                           stdin=subprocess.PIPE)
    for g in range(first, last + 1):
        frame = None
        for name in film.names():
            n = g - film.first(name) + 1
            if 1 <= n <= film.frames(name):
                img = picture(quality, cut, name, n, scale)
                if frame is None:
                    frame = img
                else:                                          # this shot dissolves in over the one before
                    k = min(1., n / (film.lead(name) + 1.))
                    frame = frame * (1 - k) + img * k
        for a0, b0, fade_in, fade_out, c in words:
            if a0 <= g <= b0:
                k = max(0., min(1., (g - a0 + 1) / fade_in, (b0 - g + 1) / fade_out))
                frame = c[:, :, :3] * k + frame * (1 - c[:, :, 3:] * k)
        frame = frame * min(1., (total - g) / END_FADE)        # the film ends by going to black
        frame = np.floor(np.clip(frame, 0, 1) * 255 + rng.random(frame.shape, np.float32)).clip(0, 255).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('ffmpeg could not write ' + out)
    print('edit %s %d/%d: frames %d-%d' % (cut, part + 1, parts, first, last))


if __name__ == '__main__':
    main()
