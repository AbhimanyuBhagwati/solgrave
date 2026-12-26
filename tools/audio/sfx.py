"""Solgrave sound effects, tuned to the music's key centre (D)."""
import numpy as np
from scipy.signal import fftconvolve
from synth import *


def place(total, *parts):
    """parts = (time, signal, gain, pan) -> stereo"""
    n = int(total * SR)
    out = np.zeros((2, n))
    for t, s, g, p in parts:
        if s.ndim == 1:
            a = (p + 1) * np.pi / 4
            s = np.stack([s * np.cos(a), s * np.sin(a)])
        i = int(t * SR)
        m = min(n - i, s.shape[1])
        out[:, i:i + m] += s[:, :m] * g
    return out


def room(x, rng, rt=1.0, wet=.25, pre=.008, dark=.4):
    ir = reverb_ir(rng, rt, pre, dark)
    w = np.stack([fftconvolve(x[c], ir[c]) for c in (0, 1)])[:, :x.shape[1]]
    return x + wet * w


def sweep_noise(rng, dur, f0, f1, width=.5, order=1):
    """Noise through a moving band: overlap-added short filtered grains."""
    n = int(dur * SR)
    g = 2048
    x = rng.standard_normal(n + 2 * g)
    out = np.zeros(n + 2 * g)
    w = np.hanning(g + 1)[:g]
    fr = np.fft.rfftfreq(g, 1 / SR)
    for i in range(0, n + g, g // 4):
        u = min(i / n, 1)
        c = f0 * (f1 / f0) ** u
        H = np.exp(-.5 * (np.log2(np.maximum(fr, 1) / c) / width) ** 2)
        out[i:i + g] += np.fft.irfft(np.fft.rfft(x[i:i + g] * w) * H) * w
    y = out[g // 2:g // 2 + n]
    return y / (y.std() + 1e-9) * .25


def hump(dur, peak=.3, p=1.0):
    """Smooth rise and fall, peak position as a fraction."""
    u = np.arange(int(dur * SR)) / int(dur * SR)
    return np.where(u < peak, np.sin(np.pi / 2 * u / peak), np.cos(np.pi / 2 * (u - peak) / (1 - peak))) ** p


def tone(f, dur, a=.01, r=.1, h=((1, 1), (2, .3), (3, .1))):
    t = tline(dur)
    return sum(g * np.sin(TAU * f * k * t) for k, g in h) * adsr(len(t), a, .1, .8, r)


def click(r):
    t = tline(.085)
    y = np.sin(TAU * 1175 * t) * np.exp(-t / .010) + .6 * np.sin(TAU * 587 * t) * np.exp(-t / .018)
    y += .35 * filt(noise(r, .085), "bandpass", [1500, 5000], 1) * np.exp(-t / .003)
    return place(.085, (0, y, 1, 0))


def hover(r):
    t = tline(.055)
    y = np.sin(TAU * 880 * t) * np.exp(-t / .009) * np.minimum(t / .002, 1)
    return place(.055, (0, y, 1, 0))


def card(r):
    s = sweep_noise(r, .20, 900, 3200, .7) * hump(.20, .55)
    snap = filt(noise(r, .06), "bandpass", [900, 4200], 1) * np.exp(-tline(.06) / .009)
    th = drum(r, 170, .09, .6, .2, .2, .03)
    return place(.27, (0, s, .9, -.2), (.155, snap, .55, .15), (.155, th, .5, .1))


def draft(r):
    p = [(i * .035, glass(r, n, .5, .5, .004), .5, -.4 + .2 * i) for i, n in enumerate(["D5", "A5", "D6", "F6", "A6"])]
    return room(place(.56, (0, sweep_noise(r, .3, 1500, 4200, .6) * hump(.3, .3), .16, 0), *p), r, .8, .3)


def muster(r):
    t = tline(.2)
    knock = sum(g * np.sin(TAU * f * t) * np.exp(-t / d) for f, g, d in [(196, 1, .028), (430, .7, .018), (910, .4, .010), (1630, .2, .006)])
    knock += .5 * filt(noise(r, .2), "bandpass", [700, 3500], 1) * np.exp(-t / .004)
    return room(place(.44, (0, knock, 1, 0), (.004, bell(r, "D5", .42, .5, strike=0), .55, .1),
                      (.052, knock * np.exp(-t / .03), .28, .1)), r, .6, .2)


def march(r):
    parts = []
    for i, at in enumerate([0, .15, .30, .44]):
        s = sweep_noise(r, .16, 1100, 420, .8) * hump(.16, .16, 1.4)
        grit = filt(noise(r, .16), "bandpass", [1800, 4200], 1) * (r.random(int(.16 * SR)) > .97) * hump(.16, .2) * 2.0
        parts += [(at, s, .8 * (1 - .13 * i), (-1) ** i * .3), (at, grit, .35, (-1) ** i * .3),
                  (at, drum(r, 82, .15, .55, .05, .2, .05), .55 * (1 - .1 * i), 0)]
    return place(.64, *parts)


def rite(r):
    parts = [(i * .075, glass(r, n, 1.1 - i * .07, .6, .012), .5, -.5 + .2 * i)
             for i, n in enumerate(["D4", "A4", "D5", "Eb5", "G5", "A5"])]
    parts.append((0, sweep_noise(r, .9, 500, 3400, .5) * hump(.9, .6), .14, 0))
    return room(place(1.15, *parts), r, 1.6, .4)


def vow(r):
    w = sweep_noise(r, .75, 2600, 1300, .55) * hump(.75, .35)
    w *= .55 + .45 * np.sin(TAU * 7.3 * tline(.75) + 1.2)            # breathy syllables
    return room(place(.98, (0, bell(r, "D3", 1.1, .8, strike=.01), 1, 0), (0, bell(r, "Eb4", .8, .4, strike=0), .22, .3),
                      (.05, w, .40, -.35), (.13, w[::-1], .26, .4)), r, 1.3, .3)


def horn(r):
    n = [(0, .22, "D3", .85), (.22, .14, "G3", .9), (.36, .95, "A3", 1.0)]
    lo = [(0, .36, "D3", .8), (.36, .95, "D3", .9)]
    a = line(r, n, 1, "horn", .03)
    b = line(r, lo, 1, "horn", .03)
    c = line(r, [(q, d, midi(p) + 12, v * .5) for q, d, p, v in n], 1, "horn", .03)
    # drop the slow breath-in so that the call speaks at once
    k = int(.035 * SR)
    return room(place(1.62, (0, a[k:], 1, -.15), (0, b[k:], .7, .25), (0, c[k:], .35, 0)), r, 1.6, .35)


def clash(r):
    t = tline(1.1)
    met = np.zeros(len(t))
    for f in [523, 811, 1187, 1642, 2093, 2741, 3320, 4170]:
        f *= r.uniform(.98, 1.02)
        met += (600 / f) ** .5 * np.exp(-t / (.32 * (900 / f) ** .6)) * (np.sin(TAU * f * t) + np.sin(TAU * f * 1.006 * t)) * .5
    hit = filt(noise(r, 1.1), "bandpass", [900, 5200], 1) * np.exp(-t / .02)
    return room(place(1.3, (0, met, .40, .15), (0, hit, .7, -.1), (.045, met, .18, -.4),
                      (0, drum(r, 55, 1.1, 1, .15, .9, .30), 1.1, 0), (.05, drum(r, 41, 1.1, .8, 0, .4, .32), .6, 0)), r, 1.2, .22)


def gain(r):
    return room(place(.6, (0, bell(r, "A4", .5, .6, GLASS, .02), .8, -.15), (.11, bell(r, "D5", .5, .75, GLASS, .02), 1, .15),
                      (.11, bell(r, "A5", .45, .4, GLASS, 0), .3, .3)), r, .8, .28)


def track(r):
    return room(place(.78, *[(i * .12, pluck(r, n, .62, .75, .55), .8, -.2 + .2 * i) for i, n in enumerate(["D4", "F4", "A4"])],
                      *[(i * .12, bell(r, n, .5, .4, GLASS, 0), .35, .2 - .2 * i) for i, n in enumerate(["D4", "F4", "A4"])]), r, .8, .25)


def pass_(r):
    b = sweep_noise(r, .46, 900, 380, .7) * hump(.46, .3, 1.3)
    return room(place(.56, (0, drum(r, 62, .4, .8, .04, .3, .09), 1, 0), (.03, b, .42, 0)), r, .6, .15)


def turn(r):
    return room(place(.74, (0, bell(r, "A4", .9, .6, strike=.008), 1, 0), (0, bell(r, "D4", .8, .4, strike=0), .35, 0)), r, 1.0, .3)


def nightfall(r):
    y = place(4.4, (0, gong(r, 55, 4.4, 1, .5), 1, 0), (.01, gong(r, 73.4, 4, .6, .7), .4, .4), (0, gong(r, 146.8, 4.2, .8, .4), .55, -.3),
              (0, drum(r, 45, 1.4, .8, .04, .4, .4), .6, 0), (0, sweep_noise(r, 3.6, 700, 160, .6) * hump(3.6, .15, 1.6), .16, -.2),
              (.25, choir(r, "D3", 1.2, "oo", 1.0, 2.6), .16, 0), (.25, choir(r, "Eb3", 1.0, "oo", 1.2, 2.4), .09, 0))
    return room(y, r, 3.5, .35, dark=.25)


def swallow(r):
    D = 3.7
    t = tline(D)
    f = 30 + 80 * np.exp(-t / 1.0)
    ph = TAU * np.cumsum(f) / SR
    e = hump(D, .14, 1.2)
    sub = sat((np.sin(ph) + .5 * np.sin(2 * ph + .4) + .3 * np.sin(3.01 * ph)) * (1 + .35 * smooth_random(r, len(t), 14)), 1.6) * e
    parts = [(0, sub, .75, 0), (0, sweep_noise(r, D, 900, 70, .9) * e, 1.0, -.35), (0, sweep_noise(r, D, 700, 60, .9) * e, 1.0, .35),
             (0, drum(r, 48, 1.5, 1, .2, 1., .4), .8, 0)]
    for _ in range(85):                                              # stones breaking away, larger and lower with time
        at = r.beta(1.6, 2.2) * 3.0
        u = at / 3
        fr = 900 * (.16 ** u) * r.uniform(.6, 1.7)
        L = .05 + .13 * u
        tt = tline(L)
        k = np.sin(TAU * fr * tt * (1 - .3 * tt / L)) * np.exp(-tt / (L * .22))
        k += .9 * filt(noise(r, L), "bandpass", [max(80, fr * .7), fr * 2.2 + 200], 1) * np.exp(-tt / (L * .16))
        parts.append((at, fade(k, .001, .01), r.uniform(.12, .42) * (1 - .55 * u), r.uniform(-.8, .8)))
    # the theme's falling close (F-Eb-D), nearly buried
    parts += [(.35 + i * .55, bell(r, n, 2.0, .5, strike=0), .16, .2) for i, n in enumerate(["F3", "Eb3", "D3"])]
    return room(place(D, *parts), r, 2.4, .25, dark=.25)


def victory(r):
    # head motif in the light: D G F# A -> D major
    n = [(0, .42, "D4", .9), (.42, .16, "G4", .9), (.58, .30, "F#4", .9), (.88, 2.3, "A4", 1.0)]
    parts = [(0, line(r, n, 1, "horn", .03)[int(.03 * SR):], .75, .1), (0, line(r, [(b, d, midi(p) - 12, v) for b, d, p, v in n], 1, "horn", .03)[int(.03 * SR):], .6, -.2)]
    parts += [(.88, strings(r, p, 1.9, .10, 1.1), .16, 0) for p in ("D3", "A3", "D4", "F#4", "D5")]
    parts += [(.88, choir(r, p, 1.7, "ah", .25, 1.3), .10, 0) for p in ("D4", "F#4", "A4")]
    parts += [(0, drum(r, 55, 1, .8), .5, 0), (.42, drum(r, 73, .6, .5), .4, 0), (.88, drum(r, 49, 1.6, 1, .1, .5, .45), .65, 0)]
    parts += [(.88 + .11 * i, bell(r, p, 2.6, .5), .28, -.4 + .2 * i) for i, p in enumerate(["D4", "A4", "D5", "F#5", "A5"])]
    parts += [(0, pluck(r, "D3", 1.5, .8), .4, 0), (.88, pluck(r, "D2", 3, .9), .5, 0)]
    return room(place(4.3, *parts), r, 2.6, .32)


def defeat(r):
    n = [(0, .55, "F3", .9), (.55, .55, "Eb3", .85), (1.1, 1.3, "D3", .8)]
    parts = [(0, line(r, n, 1, "cello", .06)[int(.05 * SR):], .9, 0), (0, bell(r, "D3", 3, .6, strike=.01), .55, .1),
             (0, drum(r, 49, 1.4, .7, .05, .4, .4), .55, 0), (1.1, drum(r, 45, 1.4, .8, .05, .4, .4), .6, 0)]
    parts += [(0, strings(r, p, .5, .1, .4), .15, 0) for p in ("Bb2", "D3")]
    parts += [(.52, strings(r, p, .5, .12, .4), .15, 0) for p in ("G2", "Bb2")]
    parts += [(1.06, strings(r, p, .9, .15, 1.2), .16, 0) for p in ("D2", "A2", "D3")]
    return room(place(3.3, *parts), r, 2.4, .32)


# name: (function, peak dBFS, what it is)
SFX = {
    "click": (click, -3, "UI click"),
    "hover": (hover, -14, "very soft tick (kept quiet on purpose)"),
    "card": (card, -3, "card slides, then lands"),
    "draft": (draft, -3, "card chosen: soft glass shimmer"),
    "muster": (muster, -3, "piece set on stone, small ring"),
    "march": (march, -3, "four steps in sand"),
    "rite": (rite, -3, "ritual: rising glass chord"),
    "vow": (vow, -3, "secret vow: low bell and whispers"),
    "horn": (horn, -3, "raid declared: D-G-A horn call"),
    "clash": (clash, -3, "metal clash and boom"),
    "gain": (gain, -3, "Light gained: A-D chime"),
    "track": (track, -3, "stat rises: D-F-A plucked"),
    "pass": (pass_, -3, "player withdraws: thud and breath"),
    "turn": (turn, -3, "your turn: one bell"),
    "nightfall": (nightfall, -3, "age ends: deep gong"),
    "swallow": (swallow, -3, "province swallowed: falling rumble, crumbling stone"),
    "victory": (victory, -3, "the theme's head in D major"),
    "defeat": (defeat, -3, "the theme's falling close F-Eb-D"),
}


def render(name):
    fn, pk, desc = SFX[name]
    x = fn(np.random.default_rng(abs(sum(ord(c) * 31 ** i for i, c in enumerate(name))) % 2 ** 32))
    x = np.stack([filt(c, "highpass", 28, 2) for c in x]) if name != "hover" else x
    x = np.stack([filt(c, "lowpass", 9500, 1) for c in x])
    a = np.abs(x).max(0)
    x = x[:, int(np.argmax(a > a.max() * .01)):]                     # start on the sound itself
    n = x.shape[1]
    x = fade(x, .0007, min(.35 * n / SR, 1.4))
    return x / true_peak(x) * db(pk), desc
