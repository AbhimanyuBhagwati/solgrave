"""Solgrave synthesis toolkit: every sound is computed here from sines and noise.

No samples, no presets. Needs numpy + scipy; ffmpeg only for MP3 encoding.
Convention: instruments return mono float arrays at SR; Mix places them in stereo.
"""
import os, re, subprocess, tempfile, wave
import numpy as np
from scipy import fft as sfft
from scipy.signal import lfilter, butter, sosfilt, resample_poly

SR = 44100
TAU = 2 * np.pi
HOP = 64  # control-rate hop for expressive lines

# ------------------------------------------------------------------ pitch
_PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def midi(n):
    """'Eb4' -> 63 (C4 = 60). Numbers pass through."""
    if not isinstance(n, str):
        return n
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", n)
    return _PC[m[1]] + {"": 0, "#": 1, "b": -1}[m[2]] + 12 * (int(m[3]) + 1)


def hz(n):
    return 440.0 * 2 ** ((midi(n) - 69) / 12)


def db(x):
    return 10 ** (x / 20)


# ------------------------------------------------------------------ basics
def tline(dur):
    return np.arange(int(dur * SR)) / SR


def adsr(n, a, d, s, r):
    """n samples in total, release included, raised-cosine edges (no clicks)."""
    a, d, r = (max(1, int(x * SR)) for x in (a, d, r))
    env = np.full(n, float(s))
    a = min(a, n)
    env[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    m = min(d, n - a)
    if m > 0:
        env[a:a + m] = s + (1 - s) * np.exp(-4.0 * np.arange(m) / d)
    r = min(r, n)
    env[n - r:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(r) / r)
    return env


def fade(x, a=0.0, r=0.01):
    x = x.copy()
    na, nr = int(a * SR), min(int(r * SR), x.shape[-1])
    if na:
        x[..., :na] *= np.linspace(0, 1, na)
    if nr:
        x[..., -nr:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, nr + 1) / nr)
    return x


def filt(x, kind, fc, order=2):
    return sosfilt(butter(order, np.asarray(fc) / (SR / 2), kind, output="sos"), x)


def noise(rng, dur):
    return rng.standard_normal(int(dur * SR))


def sat(x, drive=1.0):
    return np.tanh(x * drive) / drive


def smooth_random(rng, n, rate):
    """Slow random curve, ~unit range, `rate` new targets per second."""
    k = max(4, int(n / SR * rate) + 4)
    pts = rng.uniform(-1, 1, k)
    pos = np.linspace(0, k - 1.001, n)
    i = pos.astype(int)
    f = 0.5 - 0.5 * np.cos(np.pi * (pos - i))
    return pts[i] * (1 - f) + pts[np.minimum(i + 1, k - 1)] * f


# ------------------------------------------------------------------ expressive solo lines
BODIES = {
    # (centre Hz, relative width, gain) resonances laid over a gentle rolloff
    "viol": dict(res=[(290, .35, .9), (480, .25, .8), (1150, .3, .5), (2300, .25, .22)],
                 tilt=1.25, lp=3400, nh=22, noise=.018, vib=.0042, vrate=5.1),
    "cello": dict(res=[(120, .4, .8), (240, .3, .9), (430, .3, .6), (900, .3, .35)],
                  tilt=1.3, lp=2300, nh=26, noise=.02, vib=.0036, vrate=4.7),
    "ney": dict(res=[(520, .6, .5)], tilt=2.1, lp=3200, nh=8, noise=.075, vib=.0050, vrate=4.6),
    "horn": dict(res=[(340, .5, .9), (700, .4, .5)], tilt=1.15, lp=1500, nh=18, noise=.006,
                 vib=.0015, vrate=4.4),
}


def line(rng, notes, spb, voice="viol", glide=0.055, legato=True):
    """One continuous performance of [(beat, dur_beats, note, vel)], legato inside a phrase.

    The pitch glides between touching notes and the bow/breath dips rather than restarting,
    so a melody sounds played by one instrument, not triggered note by note.
    """
    b = BODIES[voice]
    t0 = notes[0][0]
    end = max(n[0] + n[1] for n in notes) - t0
    n = int((end * spb + 1.0) * SR)
    nc = n // HOP + 2
    tc = np.arange(nc) * HOP / SR
    lf, amp, since = np.zeros(nc), np.zeros(nc), np.zeros(nc)
    prev = None
    for i, (bt, d, p, v) in enumerate(notes):
        s = (bt - t0) * spb + (0 if i == 0 else rng.normal(0, .007))
        e = (bt - t0 + d) * spb
        a, z = np.searchsorted(tc, [s, e])
        L = np.log2(hz(p))
        touch = i and abs(notes[i - 1][0] + notes[i - 1][1] - bt) < 1e-6
        lf[a:] = L
        k = np.arange(nc - a) * HOP / SR
        if touch and legato:
            lf[a:] = L + (prev - L) * np.exp(-k / glide)
        elif voice in ("ney", "horn"):                      # scoop into the note
            lf[a:] = L - .035 * np.exp(-k / .05)
        since[a:] = k
        dur = max(z - a, 1)
        x = np.arange(dur) / dur
        shape = .82 + .18 * np.sin(np.pi * np.minimum(x * 1.15, 1))   # swell and relax
        amp[a:z] = v * shape
        prev = L
        nxt = notes[i + 1][0] if i + 1 < len(notes) else 1e9
        if nxt - (bt + d) > 1e-6:                            # breath: let it fall away
            zz = min(z, nc)
            tail = np.arange(nc - zz) * HOP / SR
            amp[zz:] = (amp[zz - 1] if zz else 0) * np.exp(-tail / .16)
    # attack/transition smoothing
    w = max(3, int({"viol": .13, "cello": .14, "ney": .09, "horn": .07}[voice] * SR / HOP)) | 1
    ker = np.hanning(w + 2)
    ker /= ker.sum()
    amp = np.convolve(amp, ker, "same")
    amp *= np.clip(tc / .05, 0, 1) * np.clip((tc[-1] - .02 - tc) / .15, 0, 1)
    von = np.clip((since - .28) / .5, 0, 1)
    wob = 1 + .12 * np.interp(tc, np.linspace(0, tc[-1], 40), rng.uniform(-1, 1, 40))
    vph = TAU * np.cumsum(b["vrate"] * wob) * HOP / SR
    f = 2 ** lf * (1 + b["vib"] * von * np.sin(vph))
    f *= 1 + .0009 * np.interp(tc, np.linspace(0, tc[-1], 60), rng.uniform(-1, 1, 60))
    amp *= 1 + .09 * von * np.sin(vph + .8)
    ts = np.arange(n) / SR
    ph = TAU * np.cumsum(np.interp(ts, tc, f)) / SR
    bright = b["lp"] * (.55 + .75 * np.clip(amp, 0, 1.2))
    out = np.zeros(n)
    parts = []
    for k in range(1, b["nh"] + 1):
        fk = f * k
        g = k ** -b["tilt"] / (1 + (fk / bright) ** 4) * (fk < 11000)
        g = g * (.35 + sum(G / (1 + ((fk - c) / (c * w_)) ** 2) for c, w_, G in b["res"]))
        parts.append(g)
    # the body colours each note but must not make some notes jump out: even the loudness
    P = sum((g / (1 + (110 / (f * k)) ** 2)) ** 2 for k, g in enumerate(parts, 1))
    even = P ** -.44
    for k, g in enumerate(parts, 1):
        out += np.interp(ts, tc, g * even * amp) * np.sin(k * ph + k * k * .7)
    fm = float(np.median(2 ** lf))
    br = rng.standard_normal(n)
    br = filt(br, "bandpass", [max(150, fm * .9), min(6500, fm * 5)], 1)
    out += b["noise"] * br * np.interp(ts, tc, amp)
    return out


# ------------------------------------------------------------------ sustained ensemble
VOWELS = {"oo": [(320, 90, 1.), (780, 120, .25), (2300, 250, .04)],
          "ah": [(640, 140, 1.), (1080, 160, .55), (2550, 300, .10)],
          "oh": [(450, 110, 1.), (820, 130, .5), (2450, 280, .06)]}


def choir(rng, note, dur, vowel="oh", att=1.4, rel=2.2, voices=4):
    """Distant voices: detuned singers through a vowel; returns stereo."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    f0 = hz(note)
    env = adsr(n, att, .5, 1, rel)
    for v in range(voices):
        det = 2 ** ((rng.normal(0, 5)) / 1200)
        vr = rng.uniform(4.3, 5.6)
        j = smooth_random(rng, n, 1.5) * 1.1 + .20 * np.sin(TAU * vr * t + rng.uniform(0, 6)) * f0 / 200
        ph = TAU * f0 * det * t + j * .5 + rng.uniform(0, 6)
        s = np.zeros(n)
        for k in range(1, 15):
            fk = f0 * k
            if fk > 5000:
                break
            g = sum(G / (1 + ((fk - c) / w) ** 2) for c, w, G in VOWELS[vowel]) + .05
            s += g * k ** -.75 * np.sin(k * ph + rng.uniform(0, 6))
        s *= 1 + .18 * smooth_random(rng, n, .8)
        p = (v + .5) / voices * 1.5 - .75
        out[0] += s * np.cos((p + 1) * np.pi / 4)
        out[1] += s * np.sin((p + 1) * np.pi / 4)
    air = filt(rng.standard_normal((2, n)), "bandpass", [700, 3000], 1) * .012
    return (out / voices + air) * env


def strings(rng, note, dur, att=.7, rel=1.4, lp=1900, voices=3):
    """Soft bowed section (additive, detuned); returns stereo."""
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    f0 = hz(note)
    out = np.zeros((2, n))
    for v in range(voices):
        ph = TAU * f0 * 2 ** (rng.normal(0, 4.5) / 1200) * t + smooth_random(rng, n, 2) * .5
        s = np.zeros(n)
        for k in range(1, 19):
            fk = f0 * k
            if fk > 7000:
                break
            s += k ** -1.1 / (1 + (fk / lp) ** 3) * np.sin(k * ph + rng.uniform(0, 6))
        s *= 1 + .12 * smooth_random(rng, n, 1.5)
        p = (v + .5) / voices * 1.3 - .65
        out[0] += s * np.cos((p + 1) * np.pi / 4)
        out[1] += s * np.sin((p + 1) * np.pi / 4)
    return out / voices * adsr(n, att, .4, .9, rel)


def ostinato_note(rng, note, dur, vel=1.0):
    """Short, dark bowed stroke for pulse figures."""
    n = int((dur + .16) * SR)
    t = np.arange(n) / SR
    f0 = hz(note)
    ph = TAU * f0 * 2 ** (rng.normal(0, 3) / 1200) * t
    s = np.zeros(n)
    lp = 900 + 1500 * vel
    for k in range(1, 20):
        s += k ** -.95 / (1 + (f0 * k / lp) ** 3) * np.sin(k * ph + k * k * .5)
    grit = filt(rng.standard_normal(n), "bandpass", [300, 1800], 1) * .16 * np.exp(-t / .03)
    return (s + grit) * vel * np.exp(-t / (dur * .9)) * adsr(n, .014, .1, 1, .12)


# ------------------------------------------------------------------ struck and plucked
def pluck(rng, note, dur=3.0, vel=.8, bright=.5, pos=.18):
    """Karplus-Strong string (lyre/oud colour), tuned with a 3rd-order Lagrange delay."""
    f0 = hz(note)
    n = int(dur * SR)
    damp = .5 * (1 - bright) * .5                       # 3-tap loop lowpass [d, 1-2d, d]
    lp = np.array([damp, 1 - 2 * damp, damp])
    period = SR / f0 - 1                                # lp has one sample of delay
    N = int(period) - 1
    d = period - N
    lag = np.array([np.prod([(d - m) / (k - m) for m in range(4) if m != k]) for k in range(4)])
    t60 = np.clip(5.5 * (110 / f0) ** .45, 1.0, 7.0)
    fb = np.convolve(lp, lag) * 10 ** (-3 / (f0 * t60))
    P = int(SR / f0)
    exc = rng.uniform(-1, 1, P)
    exc = lfilter([.35 + .5 * vel], [1, -(.65 - .5 * vel)], exc)   # softer when quiet
    exc -= exc.mean()
    x = np.zeros(n)
    x[:P] = exc
    q = max(1, int(P * pos))
    x[q:q + P] -= .8 * exc                                       # plucking position comb
    a = np.zeros(N + len(fb))
    a[0] = 1
    a[N:N + len(fb)] -= fb
    y = lfilter([1], a, x)
    y = filt(y, "highpass", max(40, f0 * .6), 1)
    y += .25 * filt(y, "bandpass", [180, 420], 1)                 # wooden body
    y /= np.abs(y).max() + 1e-9
    return fade(y * vel, .0008, min(.4, dur * .3))


BELL = [(.5, .35, 1.4), (1, 1, 1.), (1.19, .38, .75), (1.5, .2, .6), (2.0, .55, .55),
        (2.52, .22, .38), (2.98, .2, .3), (4.1, .10, .18), (5.4, .05, .12)]
GLASS = [(1, 1, 1.), (2.003, .16, .7), (2.76, .20, .42), (5.40, .05, .16)]


def bell(rng, note, dur=4.0, vel=.7, table=BELL, strike=.03, att=.002):
    f0 = hz(note)
    t = tline(dur)
    y = np.zeros(len(t))
    for r, g, d in table:
        if f0 * r > 9000:
            continue
        for s in (-1, 1):                                          # beating pairs
            y += g * .5 * vel ** (.5 + .5 * r ** .5) * np.exp(-t * 4.6 / (dur * d)) * \
                np.sin(TAU * f0 * r * (1 + s * .0007) * t + rng.uniform(0, 6) * (r != 1))
    y += strike * vel * filt(noise(rng, dur), "bandpass", [1500, 5000], 1) * np.exp(-t / .006)
    return fade(y * .5, att, min(.5, dur * .3))


def glass(rng, note, dur=4.0, vel=.5, att=.02):
    """Rubbed/struck glass: nearly pure, soft onset."""
    return bell(rng, note, dur, vel, GLASS, 0, att)


def drum(rng, f0=72, dur=.9, vel=.8, slap=.25, drop=.35, decay=.28):
    """Frame drum: circular-membrane modes, a falling pitch and a finger noise."""
    t = tline(dur)
    y = np.zeros(len(t))
    bend = 1 + drop * vel * np.exp(-t / .028)
    ph = TAU * f0 * np.cumsum(bend) / SR
    for r, g, d in [(1, 1, 1), (1.594, .45, .6), (2.136, .3, .45), (2.296, .2, .4),
                    (2.653, .16, .35), (2.918, .1, .3), (3.5, .07, .25)]:
        y += g * np.exp(-t / (decay * d)) * np.sin(r * ph)
    sl = filt(noise(rng, dur), "bandpass", [500, 2600], 1) * np.exp(-t / .014)
    return fade((y * .6 + sl * slap) * vel, .0012, .08)


def tek(rng, vel=.5, f0=330):
    """Rim stroke."""
    t = tline(.22)
    y = sum(g * np.sin(TAU * f0 * r * t) * np.exp(-t / d)
            for r, g, d in [(1, .7, .045), (1.6, .5, .03), (2.4, .35, .02), (3.3, .2, .015)])
    y += .5 * filt(noise(rng, .22), "bandpass", [1200, 4200], 1) * np.exp(-t / .012)
    return fade(y * vel * .6, .001, .05)


def shaker(rng, vel=.3, dur=.12):
    """Seed rattle, kept dark so that it does not hiss."""
    t = tline(dur)
    y = filt(noise(rng, dur), "bandpass", [2600, 6000], 1)
    return y * vel * .5 * (np.minimum(t / .018, 1) * np.exp(-t / (dur * .28)))


def gong(rng, f0=55, dur=6.0, vel=.8, bloom=.35):
    """Low gong: dense inharmonic partials, the upper ones blooming after the stroke."""
    t = tline(dur)
    y = np.zeros(len(t))
    for i in range(46):
        r = 1 + (i ** 1.18) * .31 + (rng.uniform(-.05, .05) if i else 0)
        f = f0 * r
        g = (1 + i) ** -.72
        up = 1 - np.exp(-t / (bloom * (.05 + i / 46)))
        y += g * up * np.exp(-t / (dur * .30 / (1 + i * .10))) * np.sin(TAU * f * t + rng.uniform(0, 6))
    y += .8 * np.sin(TAU * f0 * t) * np.exp(-t / (dur * .28))
    return fade(y * vel * .28, .003, min(1.2, dur * .35))


# ------------------------------------------------------------------ mixing
def reverb_ir(rng, rt=3.6, pre=.022, dark=.45, dur=None):
    """Synthetic hall: early taps + noise whose highs die sooner than its lows; stereo."""
    dur = dur or rt * 1.25
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for ch in range(2):
        for lo, hi, mul, g in [(60, 250, .95, .8), (250, 900, 1.0, 1.0), (900, 2600, .8, .7),
                               (2600, 6500, dark, .32)]:
            band = filt(rng.standard_normal(n), "bandpass", [lo, hi], 2)
            band /= np.sqrt(np.mean(band ** 2))
            out[ch] += band * g * np.exp(-6.9 * t / (rt * mul))
        build = 1 - np.exp(-t / .018)
        out[ch] *= build
        for k in range(9):
            i = int((.004 + .055 * rng.random()) * SR)
            out[ch, i] += rng.choice([-1, 1]) * 9 * (1 - k / 12)
    p = int(pre * SR)
    out = np.concatenate([np.zeros((2, p)), out], 1)
    return fade(out / np.sqrt((out ** 2).sum(1).mean()), 0, .3)


class Mix:
    """Stereo buses on a beat grid. With loop=True every tail wraps to the head, and all
    filtering is circular (FFT over the exact loop length), so the seam is continuous."""

    def __init__(self, bpm, beats, loop=True, tail=0.0, seed=1):
        self.spb = 60 / bpm
        self.n = int(round((beats * self.spb + tail) * SR))
        self.loop, self.beats = loop, beats
        self.rng = np.random.default_rng(seed)
        self.bus = {}
        self.cfg = {}

    def config(self, name, send=.3, gain=1.0, hp=None, lp=None):
        self.cfg[name] = dict(send=send, gain=gain, hp=hp, lp=lp)

    def add(self, bus, sig, beat, gain=1.0, pan=0.0, human=.0):
        if bus not in self.bus:
            self.bus[bus] = np.zeros((2, self.n))
            self.cfg.setdefault(bus, dict(send=.3, gain=1., hp=None, lp=None))
        if sig.ndim == 1:
            a = (pan + 1) * np.pi / 4
            sig = np.stack([sig * np.cos(a), sig * np.sin(a)])
        s = int((beat * self.spb + (self.rng.normal(0, human) if human else 0)) * SR)
        buf = self.bus[bus]
        if self.loop:
            s %= self.n
            i = 0
            while i < sig.shape[1]:
                m = min(sig.shape[1] - i, self.n - s)
                buf[:, s:s + m] += sig[:, i:i + m] * gain
                i += m
                s = 0
        else:
            s = max(s, 0)
            m = min(sig.shape[1], self.n - s)
            if m > 0:
                buf[:, s:s + m] += sig[:, :m] * gain

    def _spec(self, x):
        return sfft.rfft(x, self.nfft, workers=2)

    def render(self, ir):
        self.nfft = self.n if self.loop else sfft.next_fast_len(self.n + ir.shape[1])
        f = sfft.rfftfreq(self.nfft, 1 / SR)
        if self.loop and ir.shape[1] > self.n:
            ir = ir[:, :self.n]
        H = self._spec(ir)
        dry = np.zeros((2, len(f)), complex)
        wet = np.zeros((2, len(f)), complex)
        for name, buf in self.bus.items():
            c = self.cfg[name]
            X = self._spec(buf) * c["gain"]
            if c["hp"]:
                X *= 1 / (1 + (c["hp"] / np.maximum(f, 1e-3)) ** 4)
            if c["lp"]:
                X *= 1 / (1 + (f / c["lp"]) ** 4)
            dry += X
            # a little cross-feed widens mono sources inside the room
            wet += c["send"] * (X * .8 + X[::-1] * .2)
        Y = dry + wet * H
        # master tone: remove DC/subsonics, soften highs
        Y *= 1 / (1 + (30 / np.maximum(f, 1e-3)) ** 6) / np.sqrt(1 + (f / 9000) ** 4)
        return sfft.irfft(Y, self.nfft, workers=2)[:, :self.n]


# ------------------------------------------------------------------ mastering
def k_weight(x):
    """ITU-R BS.1770 pre-filter at 44.1 kHz."""
    def shelf():
        f0, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196
        K = np.tan(np.pi * f0 / SR); Vh = 10 ** (G / 20); Vb = Vh ** .4996667741545416
        a0 = 1 + K / Q + K * K
        return ([(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0],
                [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])

    def high():
        f0, Q = 38.13547087602444, .5003270373238773
        K = np.tan(np.pi * f0 / SR); a0 = 1 + K / Q + K * K
        return [1, -2, 1], [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    b, a = shelf()
    y = lfilter(b, a, x)
    b, a = high()
    return lfilter(b, a, y)


def lufs(x):
    y = k_weight(x)
    w, h = int(.4 * SR), int(.1 * SR)
    if y.shape[1] < w:
        return -99.
    c = np.cumsum(np.concatenate([np.zeros((2, 1)), y ** 2], 1), 1)
    st = np.arange(0, y.shape[1] - w + 1, h)
    p = ((c[:, st + w] - c[:, st]) / w).sum(0)
    L = -.691 + 10 * np.log10(p + 1e-12)
    g = L > -70
    rel = -.691 + 10 * np.log10(p[g].mean()) - 10
    return -.691 + 10 * np.log10(p[g & (L > rel)].mean())


def true_peak(x):
    return np.abs(resample_poly(x, 4, 1, axis=1)).max()


def limit(x, ceil=db(-2.0), loop=True):
    """Look-ahead limiter with a smooth (hann) gain curve; circular when looping."""
    from scipy.ndimage import maximum_filter1d
    up = np.abs(resample_poly(x, 4, 1, axis=1)).max(0).reshape(-1, 4).max(1)
    mode = "wrap" if loop else "nearest"
    w = int(.012 * SR) | 1
    pk = maximum_filter1d(up, 2 * w + 1, mode=mode)
    g = np.minimum(1, ceil / np.maximum(pk, 1e-9))
    ker = np.hanning(2 * w + 1); ker /= ker.sum()
    pad = np.concatenate([g[-w:], g, g[:w]]) if loop else np.pad(g, w, mode="edge")
    from scipy.signal import fftconvolve
    return x * fftconvolve(pad, ker, "valid")


def level(x, target, loop=True, depth=.35):
    """Slow leveller: rides 3-second loudness toward its mean so quiet sections stay audible."""
    e = (x ** 2).sum(0)
    n = x.shape[1]
    f = sfft.rfftfreq(n, 1 / SR)
    E = sfft.irfft(sfft.rfft(e) * np.exp(-.5 * (f * 3.0 * 2) ** 2), n)
    E = np.maximum(E, e.mean() * 1e-3)
    return x * np.clip((e.mean() / E) ** (.5 * depth), .5, 2.2)


def master_music(x, target=-17.0, loop=True, depth=.35):
    x = x - x.mean(1, keepdims=True)
    if loop:
        x = level(x, target, loop, depth)
    for _ in range(3):
        x = x * db(target - lufs(x))
        x = limit(sat(x, .35), loop=loop)
    return x


# ------------------------------------------------------------------ output
def write_wav(path, x):
    r = np.random.default_rng(0)
    d = r.random(x.shape) - r.random(x.shape)                     # TPDF dither
    s = np.clip(np.round(x * 32767 + d * .5), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(s.T.tobytes())


def _lame(tmp, path, kbps, title):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:a", "libmp3lame",
                    "-b:a", f"{kbps}k", "-ar", "44100", "-ac", "2",
                    "-metadata", f"title={title}", "-metadata", "album=Solgrave", path], check=True)


def _crc16(data):
    c = 0
    for x in data:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def retag_gapless(path, lead, trail):
    """Move the LAME tag's start/end trim inward by `lead`/`trail` samples."""
    d = bytearray(open(path, "rb").read())
    x = max(d.find(b"Xing"), d.find(b"Info"))
    assert x > 0 and d[x + 7] == 15, "no complete LAME info tag"
    p = x + 141
    v = int.from_bytes(d[p:p + 3], "big")
    a, z = (v >> 12) + lead, (v & 4095) + trail
    assert a < 4096 and z < 4096
    d[p:p + 3] = (a << 12 | z).to_bytes(3, "big")
    fr = d.rfind(b"\xff\xfb", 0, x)                                # start of the tag's own frame
    d[x + 154:x + 156] = _crc16(d[fr:x + 154]).to_bytes(2, "big")
    open(path, "wb").write(d)


CONTEXT = 1152


def encode(path, x, kbps, title, loop=False):
    """MP3 with gapless info. For loops the encoder also sees the audio beyond both ends
    (the loop wrapped round), and the tag tells decoders to trim it again: no codec
    ringing at the seam, and the decoded length is exactly the loop length."""
    x = x / .95                                                    # libmp3lame scales by 0.95
    fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    try:
        write_wav(tmp, np.concatenate([x[:, -CONTEXT:], x, x[:, :CONTEXT]], 1) if loop else x)
        _lame(tmp, path, kbps, title)
        if loop:
            retag_gapless(path, CONTEXT, CONTEXT)
    finally:
        os.remove(tmp)


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(SR),
                          "-ac", "2", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, 2).T.astype(float)
