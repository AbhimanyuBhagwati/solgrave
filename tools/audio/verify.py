"""Measure the finished MP3s: length, loudness, peaks, DC, seam, gaps, tone balance, pitch."""
import json, re, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from synth import SR, decode, hz
import music, sfx

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "audio")


def ebu(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    e = e[e.rindex("Summary"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf|nan)", e)[1])
    return g("I"), g("LRA"), g("Peak")


def bands(x):
    P = np.abs(np.fft.rfft(x.mean(0))) ** 2
    f = np.fft.rfftfreq(x.shape[1], 1 / SR)
    e = [P[(f >= a) & (f < b)].sum() for a, b in [(0, 120), (120, 500), (500, 2000), (2000, 5000), (5000, 22050)]]
    return " ".join(f"{10*np.log10(v/sum(e)+1e-12):4.0f}" for v in e)


print("name        length    LUFS   LRA   TP    DC       bands dB <120 <500 <2k <5k >5k")
for n in [f"music-{k}" for k in music.PIECES] + list(sfx.SFX):
    p = f"{D}/{n}.mp3"
    x = decode(p)
    I, lra, tp = ebu(p)
    s = f"{n:12s}{x.shape[1]/SR:8.3f} {I:6.1f} {lra:5.1f} {tp:5.1f} {np.abs(x.mean(1)).max():.0e}  {bands(x)}"
    k = n[6:]
    if n.startswith("music") and k != "end":
        i = music.PIECES[k][2]
        want = round(i["bars"] * 240 / i["bpm"] * SR)
        j = np.concatenate([x[:, -2205:], x[:, :2205]], 1)          # 50 ms either side of the seam
        step = np.abs(np.diff(j, axis=1)).max(0)
        d2 = np.abs(np.diff(x, 2, axis=1)).max(0)
        w = np.abs(np.diff(j, 2, axis=1)).max(0)[2195:2215].max()
        rms = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
        s += (f"\n    loop: samples-expected={x.shape[1]-want}  jump at seam={step[2204]:.4f} (99.9% of file's steps < "
              f"{np.quantile(np.abs(np.diff(x,axis=1)).max(0), .999):.4f}); curvature {w:.4f} (99.9%: {np.quantile(d2,.999):.4f}); "
              f"level last/first 50 ms {rms(x[:,-2205:]):.1f}/{rms(x[:,:2205]):.1f} dB")
    if n.startswith("music"):
        q = SR // 2
        r = [20 * np.log10(np.sqrt((x[:, a:a + q] ** 2).mean()) + 1e-9) for a in range(0, x.shape[1] - q, q)]
        s += f"\n    0.5 s RMS: min {min(r):.1f}  median {np.median(r):.1f}  max {max(r):.1f}; per 8th of file: " + \
             " ".join(f"{20*np.log10(np.sqrt((c**2).mean())):.1f}" for c in np.array_split(x, 8, axis=1))
    else:
        a = np.abs(x).max(0)
        s += f"  onset(-30dB) {np.argmax(a > a.max()*.0316)/SR*1000:4.1f} ms  end {20*np.log10(a[-64:].max()/a.max()+1e-9):.0f} dB"
    print(s)
