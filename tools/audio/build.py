"""Render Solgrave audio.   python build.py [names...]   (no names = everything)
Names: title play dusk3 battle end, or any effect (click, horn, ...)."""
import os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "2")
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music, sfx
from synth import encode, lufs, true_peak, db, SR
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "audio")


def job(name):
    t = time.time()
    if name in music.PIECES:
        x, ttl, stems = music.render(name)
        encode(f"{OUT}/music-{name}.mp3", x, 160, "Solgrave: " + ttl, loop=name != "end")
        extra = " ".join(f"{k}:{v:.0f}" for k, v in stems.items())
    else:
        x, ttl = sfx.render(name)
        encode(f"{OUT}/{name}.mp3", x, 128, "Solgrave: " + name)
        extra = ""
    return f"{name:10s} {x.shape[1]/SR:8.3f}s {lufs(x):6.1f} LUFS  tp {20*np.log10(true_peak(x)):5.1f} dB  [{time.time()-t:.0f}s] {extra}"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(music.PIECES) + list(sfx.SFX)
    with ProcessPoolExecutor(5) as ex:
        for line in ex.map(job, names):
            print(line, flush=True)
