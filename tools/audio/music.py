"""Solgrave score: five original pieces built on one theme ("The Last Light").

Key centre D, Phrygian (D Eb F G A Bb C) with Dorian/major light (B, E, F#) let in rarely.
Loop pieces start PREROLL seconds before beat 1, so bar lines line up between loops.
"""
import itertools
import numpy as np
from synth import *

PREROLL = .05

# ---- the theme: (beat, length, note). 16 bars of 4/4 ------------------------
THEME = {
    "A1": [(0, 1.5, "D4"), (1.5, .5, "G4"), (2, 1, "F4"), (3, 1, "A4"),
           (4, 2.5, "Bb4"), (6.5, .5, "A4"), (7, 1, "G4"),
           (8, 1, "A4"), (9, 1, "F4"), (10, 2, "Eb4"), (12, 3, "D4")],
    "A2": [(0, 1.5, "D4"), (1.5, .5, "G4"), (2, 1, "F4"), (3, 1, "C5"),
           (4, 2.5, "D5"), (6.5, .5, "C5"), (7, 1, "Bb4"),
           (8, 1, "C5"), (9, 1, "A4"), (10, 2, "G4"), (12, 3, "A4")],
    "B": [(0, 1.5, "D5"), (1.5, .5, "Eb5"), (2, 1, "D5"), (3, 1, "Bb4"),
          (4, 2, "C5"), (6, 1, "A4"), (7, 1, "F4"),
          (8, 1.5, "Bb4"), (9.5, .5, "C5"), (10, 1, "Bb4"), (11, 1, "G4"), (12, 3, "A4")],
    "A3": [(0, 1.5, "D4"), (1.5, .5, "G4"), (2, 1, "F4"), (3, 1, "A4"),
           (4, 2, "Bb4"), (6, 1, "G4"), (7, 1, "Eb4"),
           (8, 1.5, "F4"), (9.5, .5, "D4"), (10, 2, "Eb4"), (12, 3.5, "D4")],
}
HARM = {  # (beats, bass, chord) under each phrase
    "A1": [(4, "D2", "Dm"), (4, "G2", "Gm"), (2, "F2", "F"), (2, "Eb2", "Eb"), (4, "D2", "D5")],
    "A2": [(4, "D2", "Dm"), (4, "Bb1", "Bb"), (2, "F2", "F"), (2, "C2", "Cm"), (4, "D2", "Dm")],
    "B": [(4, "G2", "Gm"), (4, "F2", "F"), (4, "Eb2", "Eb"), (4, "D2", "Dm")],
    "A3": [(4, "D2", "Dm"), (4, "Eb2", "Eb"), (2, "Bb1", "Bb"), (2, "C2", "Cm"), (4, "D2", "D5")],
}
CH = dict(Dm=(2, 5, 9), Gm=(7, 10, 2), F=(5, 9, 0), Eb=(3, 7, 10), Bb=(10, 2, 5), Cm=(0, 3, 7),
          D5=(2, 9), G=(7, 11, 2), D=(2, 6, 9), C=(0, 4, 7), Am=(9, 0, 4),
          Dsus=(2, 7, 9), Ebmaj=(3, 7, 10, 2), Gm7=(7, 10, 2, 5), Bbadd=(10, 2, 5, 0), Phr=(2, 3, 9))


def phrase(name, at, oct=0, vel=.8, rng=None, grace=False):
    """Theme phrase placed at a beat, with an arch of dynamics and optional grace notes."""
    src = THEME[name]
    out = []
    for i, (b, d, p) in enumerate(src):
        arch = .82 + .25 * np.sin(np.pi * min(b / 13, 1))
        v = vel * arch * (1 if rng is None else rng.uniform(.95, 1.05))
        m = midi(p) + 12 * oct
        if grace and i in (4, 9 if name == "A1" else 8):
            up = {2: 1, 10: 2, 0: 2, 3: 2, 5: 2, 9: 1, 7: 1}.get(m % 12, 2)
            out += [(at + b, .22, m, v * .9), (at + b + .22, .2, m + up, v * .85),
                    (at + b + .42, d - .42, m, v)]
        else:
            out.append((at + b, d, m, v))
    return out


def voices(chords, center=57, span=14, n=4):
    """Voice-leading: for each chord pick the voicing that moves least from the last one."""
    prev, res = None, []
    for c in chords:
        pcs = CH[c]
        pool = [m for m in range(center - span, center + span + 1) if m % 12 in pcs]
        best, cost = None, 1e9
        for v in itertools.combinations(pool, n):
            if len({m % 12 for m in v}) < min(len(pcs), n):
                continue
            gaps = np.diff(v)
            k = 4.0 * (gaps < 3).sum() + 1.5 * (gaps > 9).sum() + .25 * abs(np.mean(v) - center)
            if prev:
                mv = np.array(v) - np.array(prev)
                k += np.abs(mv).sum() + .5 * np.abs(mv).max()
                if abs(np.sign(mv).sum()) == n:       # all voices marching in parallel
                    k += 4
            if k < cost:
                best, cost = v, k
        res.append(best)
        prev = best
    return res


# ---- layers ------------------------------------------------------------------
def drone(m, notes, gain, bus="drone", tilt=1.5, lfo=(2, 9)):
    """Endless drone: partials and swells fitted to whole cycles of the loop."""
    T = m.n / SR
    t = np.arange(m.n) / SR
    for note, g in notes:
        for k in range(1, 9):
            for ch in range(2):
                f = round(hz(note) * k * (1 + m.rng.normal(0, .0006)) * T) / T
                sw = 1 + .55 * np.sin(TAU * m.rng.integers(*lfo) / T * t + m.rng.uniform(0, 6))
                y = g * gain * k ** -tilt / (1 + (f / 620) ** 2) * sw * np.sin(TAU * f * t + m.rng.uniform(0, 6))
                m.bus.setdefault(bus, np.zeros((2, m.n)))[ch] += y
    m.cfg.setdefault(bus, dict(send=.12, gain=1., hp=None, lp=None))


def wind(m, gain, lo=220, hi=900, bus="wind"):
    """Desert air: noise shaped in the frequency domain, so it is circular too."""
    T = m.n / SR
    t = np.arange(m.n) / SR
    f = sfft.rfftfreq(m.n, 1 / SR)
    buf = np.zeros((2, m.n))
    for ch in range(2):
        for c, w, g in [(lo, 80, 1), (440, 130, .7), (hi, 260, .35)]:
            X = sfft.rfft(m.rng.standard_normal(m.n)) * np.exp(-.5 * ((f - c) / w) ** 2)
            y = sfft.irfft(X, m.n)
            y /= y.std()
            a = sum(np.sin(TAU * int(k) / T * t + m.rng.uniform(0, 6)) for k in m.rng.integers(3, 17, 3)) / 3
            buf[ch] += g * y * (.25 + .75 * np.clip(.5 + .7 * a, 0, 1.2) ** 2)
    m.bus[bus] = buf * gain
    m.cfg[bus] = dict(send=.15, gain=1., hp=120, lp=2500)


def pads(m, prog, at, gain, kind="choir", center=57, bass=True, vowel="oh", n=4, att=None, swell=None):
    """prog = [(beats, bass, chord)]; swell = function of progress 0..1 giving loudness."""
    vs = voices([c for _, _, c in prog], center, n=n)
    b = at
    tot = sum(p[0] for p in prog)
    for i, ((d, bs, c), v) in enumerate(zip(prog, vs)):
        s = swell((b - at) / tot) if swell else 1
        sec = d * m.spb
        for j, note in enumerate(v):
            a = att or min(1.5, sec * .45)
            sig = choir(m.rng, note, sec, vowel, a, 2.0) if kind == "choir" \
                else strings(m.rng, note, sec, a * .7, 1.3)
            m.add(kind, sig, b - .15, gain * s * (1.05 if j in (0, n - 1) else .8))
        if bass:
            m.add("bass", strings(m.rng, bs, sec, .5, 1.1, lp=700, voices=2), b - .08, gain * 1.5 * s)
        b += d


def solo(m, notes, voice, gain, pan=0., bus=None):
    """Split into breaths at rests; each breath is one continuous line."""
    grp = [[notes[0]]]
    for a, b in zip(notes, notes[1:]):
        if b[0] - (a[0] + a[1]) > .01:
            grp.append([])
        grp[-1].append(b)
    for g in grp:
        m.add(bus or voice, line(m.rng, g, m.spb, voice), g[0][0], gain, pan, .008)


def plk(m, beat, note, vel, gain=1., pan=0., bright=.5, dur=3.2, bus="pluck"):
    m.add(bus, pluck(m.rng, note, dur, float(np.clip(vel * m.rng.uniform(.88, 1.1), .1, 1)), bright), beat, gain, pan, .009)


def arp(m, at, bars, prog, pattern, vel, gain=1., center=57, pan=-.25, skip=0.):
    """Plucked figure through a progression; pattern = [(beat, voice index, accent)]."""
    vs = voices([c for _, _, c in prog], center)
    b = 0
    ends = []
    for (d, bs, c), v in zip(prog, vs):
        ends.append((b, b + d, bs, v)); b += d
    for bar in range(bars):
        for bt, ix, ac in pattern[bar % len(pattern)]:
            x = bar * 4 + bt
            if m.rng.random() < skip and bt:
                continue
            s = next(e for e in ends if e[0] <= x < e[1])
            note = midi(s[2]) + 12 if ix == "b" else s[3][ix % 4] + 12 * (ix // 4)
            plk(m, at + x, note, vel * ac, gain, pan + m.rng.normal(0, .05))


def groove(m, at, bars, patterns, gain=1., f0=73.4):
    """Hand percussion. Patterns: strings per 16th; D low, d soft low, t rim, s shaker, B big."""
    for bar in range(bars):
        for lane in patterns[bar % len(patterns)]:
            step = 4 / len(lane)
            for i, ch in enumerate(lane):
                b = at + bar * 4 + i * step
                r = m.rng
                v = r.uniform(.86, 1.08)
                if ch == "D":
                    m.add("drum", drum(r, f0 * r.uniform(.99, 1.01), .9, .8 * v), b, gain, -.08, .007)
                elif ch == "d":
                    m.add("drum", drum(r, f0 * 1.335, .6, .42 * v, .3, .2, .16), b, gain, .15, .009)
                elif ch == "t":
                    m.add("drum", tek(r, .42 * v, 330 * r.uniform(.97, 1.03)), b, gain, .3, .009)
                elif ch == "s":
                    m.add("shaker", shaker(r, .34 * v), b, gain, -.4, .008)
                elif ch == "B":
                    m.add("bigdrum", drum(r, 49, 1.6, 1. * v, .12, .5, .45), b, gain, 0, .004)


def bells(m, seq, gain=1., kind="bell", dur=5., pan=.35):
    for i, (b, p, v) in enumerate(seq):
        s = bell(m.rng, p, dur, v) if kind == "bell" else glass(m.rng, p, dur, v)
        m.add(kind, s, b, gain, pan * (-1) ** i, .01)


def setup(m):
    m.config("choir", send=.42, hp=110)
    m.config("strings", send=.34, hp=95)
    m.config("bass", send=.14, lp=900)
    m.config("viol", send=.36, hp=150)
    m.config("cello", send=.30, hp=60)
    m.config("ney", send=.46, hp=200)
    m.config("horn", send=.42, hp=90)
    m.config("pluck", send=.30, hp=60, lp=5200)
    m.config("bell", send=.42, hp=180, lp=5200)
    m.config("glass", send=.5, hp=250, lp=5000)
    m.config("drum", send=.20, lp=5200)
    m.config("bigdrum", send=.16, lp=1600)
    m.config("shaker", send=.18, hp=1500)
    m.config("gong", send=.25, lp=2400)
    m.config("ost", send=.18, hp=70, lp=4800)


# Mix balance: gated loudness of each bus relative to the solo voices, in LU.
BALANCE = dict(viol=0, cello=0, ney=0, horn=-.5, pluck=-3.5, choir=-6, strings=-7.5, bass=-7, drone=-11,
               ost=-6, drum=-5.5, bigdrum=-7, bell=-7, glass=-5, gong=-10, shaker=-19, wind=-20)


def balance(m, over):
    """Set bus gains so that the loudness of each layer is what BALANCE asks for."""
    for k, buf in m.bus.items():
        want = -20 + {**BALANCE, **over}[k]
        m.cfg[k]["gain"] = db(want - lufs(buf))


MIX = dict(title=dict(pluck=-3, drone=-10), play=dict(viol=-1, ney=-1, cello=-1.5),
           dusk3=dict(pluck=-5, ost=-5, drone=-9, bigdrum=-5, gong=-7),
           battle=dict(ost=-1.5, drum=-1, bigdrum=-4, shaker=-14, horn=0), end=dict(horn=-5))


def bars(n):
    return n * 4


# ---- 1. title ------------------------------------------------------------------
def title():
    m = Mix(60, 18 * 4, seed=11)
    setup(m)
    drone(m, [("D2", .10), ("A2", .05), ("D3", .025)], 1.0)
    wind(m, .008)
    bells(m, [(0, "D4", .6), (3, "A4", .3), (6, "Eb4", .28)], .30)
    m.add("gong", gong(m.rng, 73.4, 8, .5), 0, .35)
    # bars 3-18: the theme, one statement
    solo(m, phrase("A1", 8, 0, .8, m.rng, True), "ney", .30, -.12)
    for b, p, v in [(8, "D2", .5), (12, "G2", .45), (16, "F2", .4), (18, "Eb2", .4), (20, "D2", .5), (21, "A2", .3), (22, "D3", .3)]:
        plk(m, b, p, v, .42, -.2)
    solo(m, phrase("A2", 24, 0, .8, m.rng), "viol", .27, .12)
    pads(m, HARM["A2"], 24, .050, "choir", swell=lambda x: .5 + .5 * x)
    arp(m, 24, 4, HARM["A2"], [[(0, "b", 1), (1, 1, .6), (2, 2, .7), (3, 3, .6)],
                                [(0, "b", 1), (1.5, 2, .6), (2.5, 3, .65)]], .5, .30)
    solo(m, phrase("B", 40, 0, .88, m.rng, True), "viol", .27, .12)
    solo(m, [(40, 4, "Bb3", .6), (44, 2, "A3", .6), (46, 2, "C4", .6), (48, 2, "G3", .6),
             (50, 2, "Bb3", .6), (52, 3, "F3", .55)], "cello", .22, -.25)
    pads(m, HARM["B"], 40, .062, "choir", vowel="ah", swell=lambda x: .9 + .25 * np.sin(np.pi * x))
    arp(m, 40, 4, HARM["B"], [[(0, "b", 1), (.5, 0, .5), (1, 1, .6), (2, 2, .7), (3, 3, .6), (3.5, 2, .5)]], .52, .30)
    for b in (40, 44, 48, 52):
        m.add("bigdrum", drum(m.rng, 49, 1.6, .55, .08, .4, .5), b, .28)
    bells(m, [(40, "G4", .4), (44, "C5", .32), (48, "Bb4", .32), (52, "D5", .35), (54, "A4", .3)], .24)
    solo(m, phrase("A3", 56, 0, .7, m.rng, True), "ney", .28, -.12)
    solo(m, [(56, 4, "D3", .6), (60, 4, "Eb3", .6), (64, 2, "D3", .55), (66, 2, "C3", .55), (68, 3.5, "D3", .5)], "cello", .24, .2)
    pads(m, HARM["A3"], 56, .045, "strings", swell=lambda x: 1 - .5 * x)
    for b, p, v in [(56, "D2", .5), (60, "Eb2", .45), (64, "Bb1", .45), (66, "C2", .4), (68, "D2", .5), (69, "A2", .35), (70, "D3", .35), (71, "A3", .3)]:
        plk(m, b, p, v, .42, -.2)
    bells(m, [(68, "D5", .3), (70.5, "A4", .25)], .22, "glass")
    return m, -17.5


# ---- 2. gameplay bed -------------------------------------------------------------
def play():
    m = Mix(72, 56 * 4, seed=23)
    setup(m)
    r = m.rng
    drone(m, [("D2", .095), ("A2", .045), ("D3", .02)], 1.0, lfo=(5, 17))
    wind(m, .007)
    B = bars

    # I (1-8) dusk: air, distant voices, the lyre remembers the first four notes
    P1 = [(8, "D2", "D5"), (8, "D2", "Phr"), (8, "G2", "Gm"), (8, "D2", "Dm")]
    pads(m, P1, 0, .040, "choir", vowel="oo", bass=False)
    for at, tr, v in [(4, 0, .5), (12, 0, .42), (20, 5, .45), (27, -5, .4)]:
        for (o, p) in zip((0, 1.5, 2, 3), (62, 67, 65, 69)):
            plk(m, at + o, p + tr, v, .42, -.2)
    for b in range(0, 32, 4):
        plk(m, b, "D2" if b not in (16, 20) else "G2", .4, .36, .1)
    bells(m, [(0, "D4", .35), (9, "Eb5", .2), (17.5, "Bb4", .25), (30, "A4", .22)], .20, "glass", 6)
    groove(m, B(4), 4, [["D...............", "............d..."], ["D...............", "..........d....."]], .20)

    # II (9-16) the caravan: lyre figure + frame drum, ney answers with phrase A1
    P2 = [(4, "D2", "Dm"), (4, "D2", "Dsus"), (4, "Bb1", "Bb"), (4, "C2", "Cm")] + HARM["A1"][:2] + [(4, "Eb2", "Ebmaj"), (4, "D2", "D5")]
    lyre = [[(0, "b", 1), (1, 1, .55), (1.5, 2, .65), (2.5, 3, .7), (3, 1, .5), (3.5, 2, .55)],
            [(0, "b", 1), (.5, 1, .5), (1.5, 3, .7), (2, 2, .55), (3, 0, .6)]]
    arp(m, B(8), 8, P2, lyre, .5, .36, skip=.08)
    pads(m, P2, B(8), .030, "strings", bass=True)
    g1 = [["D.....d...D.....", "....t.......t..."], ["D.....d...D..d..", "....t.......t.t."]]
    groove(m, B(8), 8, g1, .22)
    solo(m, phrase("A1", B(12), 0, .72, r, True), "ney", .235, .15)

    # III (17-24) first light: voices swell, viol sings the high phrase over a cello line
    P3 = HARM["B"] + [(4, "Bb1", "Bbadd"), (4, "C2", "Cm"), (4, "Eb2", "Ebmaj"), (4, "D2", "D5")]
    pads(m, P3, B(16), .046, "choir", vowel="ah", swell=lambda x: .65 + .5 * np.sin(np.pi * x))
    arp(m, B(16), 8, P3, [[(0, "b", 1), (.5, 0, .5), (1, 1, .55), (1.5, 2, .6), (2, 3, .75), (2.5, 2, .5), (3, 1, .55), (3.5, 2, .5)],
                           [(0, "b", 1), (1, 2, .6), (1.5, 3, .65), (2.5, 1, .55), (3, 2, .6)]], .45, .34, skip=.12)
    groove(m, B(16), 8, [["D.....d...D.....", "....t.......t...", "..s...s...s...s."], ["D..d......D.d...", "....t.......t.t.", "..s...s...s..ss."]], .20)
    solo(m, phrase("B", B(16), 0, .78, r), "viol", .225, .15)
    solo(m, [(B(16), 4, "G3", .6), (B(17), 4, "A3", .6), (B(18), 2, "Bb3", .6), (B(18) + 2, 2, "G3", .6), (B(19), 3, "F3", .6),
             (B(20), 1.5, "D3", .65), (B(20) + 1.5, .5, "G3", .65), (B(20) + 2, 1, "F3", .65), (B(20) + 3, 1, "A3", .7),
             (B(21), 3, "G3", .65), (B(21) + 3, 1, "F3", .6), (B(22), 4, "Eb3", .6), (B(23), 3, "D3", .55)], "cello", .235, -.22)
    bells(m, [(B(16), "D5", .3), (B(18), "Bb4", .28), (B(20), "F4", .3), (B(22), "D5", .25)], .20)

    # IV (25-32) memory of the sun: drums stop, Dorian light (B natural, E natural), glass
    P4 = [(8, "D2", "Dm"), (8, "G2", "G"), (8, "C2", "C"), (4, "A1", "Am"), (4, "D2", "Dsus")]
    pads(m, P4, B(24), .044, "strings", center=60)
    for i, (b, p) in enumerate([(0, "A4"), (1.5, "D5"), (2, "C5"), (3, "E5"), (8, "B4"), (9.5, "E5"), (10, "D5"), (11, "G5"),
                                (16, "G4"), (17.5, "C5"), (18, "B4"), (19, "E5"), (24, "E5"), (25, "C5"), (26, "A4"), (28, "G4"), (30, "A4")]):
        bells(m, [(B(24) + b, p, .42 if i % 4 == 0 else .32)], .25, "glass", 5, .3)
    arp(m, B(24), 8, P4, [[(0, "b", 1), (2, 1, .5), (3, 2, .5)], [(0, 0, .6), (1, 2, .55), (2, 3, .6)]], .42, .32, pan=.2)
    solo(m, [(B(25), 1.5, "A3", .6), (B(25) + 1.5, .5, "D4", .6), (B(25) + 2, 1, "C4", .6), (B(25) + 3, 1, "E4", .65),
             (B(26), 3, "D4", .65), (B(26) + 3, 1, "B3", .6), (B(27), 3, "G3", .55),
             (B(28), 1.5, "G3", .6), (B(28) + 1.5, .5, "C4", .6), (B(28) + 2, 1, "B3", .6), (B(28) + 3, 1, "D4", .65),
             (B(29), 3, "E4", .65), (B(29) + 3, 1, "D4", .6), (B(30), 2, "C4", .6), (B(30) + 2, 2, "E4", .6), (B(31), 3.5, "D4", .55)], "cello", .235, -.15)

    # V (33-40) the shadow moves: pulse returns, theme in the low strings
    P5 = HARM["A1"] + HARM["A2"]
    solo(m, phrase("A1", B(32), -1, .8, r) + phrase("A2", B(36), -1, .85, r), "cello", .30, -.1)
    oud = [[(0, "b", 1), (.75, "b", .5), (1.5, 1, .65), (2, 0, .55), (2.75, 1, .5), (3.5, 2, .55)],
           [(0, "b", 1), (.75, "b", .5), (1.5, 2, .65), (2.5, 1, .55), (3, 0, .5)]]
    arp(m, B(32), 8, P5, oud, .5, .36, center=55, pan=.22, skip=.06)
    pads(m, P5, B(32), .036, "choir", vowel="oo", center=60, bass=False, swell=lambda x: .6 + .5 * x)
    groove(m, B(32), 8, [["D..d..D...d.....", "....t..t....t...", "s.s.s.s.s.s.s.s."], ["D..d..D...D..d..", "....t..t....t.tt", "s.s.s.s.s.s.s.s."]], .215)
    for b in range(0, 8, 2):
        m.add("bigdrum", drum(r, 49, 1.6, .6, .08, .4, .45), B(32 + b), .24)

    # VI (41-48) the four houses: fullest scoring, viol and ney in dialogue
    P6 = HARM["B"] + HARM["A3"]
    pads(m, P6, B(40), .050, "choir", vowel="ah", swell=lambda x: 1.1 - .4 * x)
    pads(m, P6, B(40), .024, "strings", center=52, bass=False)
    arp(m, B(40), 8, P6, lyre, .5, .34, skip=.05)
    groove(m, B(40), 8, [["D.....d...D..d..", "....t.......t.t.", "..s...s...s...s."], ["D..d..d...D.....", "....t.......t...", "..s...s...s..ss."]], .215)
    solo(m, phrase("B", B(40), 0, .85, r, True), "viol", .235, .18)
    solo(m, [(B(41) + 2, .5, "C5", .5), (B(41) + 2.5, .5, "D5", .5), (B(41) + 3, .8, "C5", .5),
             (B(43), 1, "F4", .5), (B(43) + 1, 1, "G4", .5), (B(43) + 2, 1.8, "A4", .55)], "ney", .18, -.3)
    solo(m, phrase("A3", B(44), 0, .75, r, True), "ney", .235, -.2)
    solo(m, [(B(44), 4, "F3", .6), (B(45), 4, "G3", .6), (B(46), 2, "D3", .6), (B(46) + 2, 2, "C3", .55), (B(47), 3.5, "D3", .55)], "viol", .21, .2)
    bells(m, [(B(40), "G4", .35), (B(41), "C5", .28), (B(42), "Bb4", .3), (B(44), "D5", .3), (B(46), "F4", .28)], .20)

    # VII (49-56) embers: layers leave; the falling close F-Eb-D echoes and hands back to I
    P7 = [(8, "D2", "D5"), (8, "Eb2", "Ebmaj"), (8, "C2", "Cm"), (8, "D2", "D5")]
    pads(m, P7, B(48), .040, "strings", swell=lambda x: 1 - .45 * x)
    arp(m, B(48), 5, P7, [[(0, "b", 1), (1.5, 2, .55), (2.5, 3, .55)], [(0, "b", .9), (2, 1, .5)]], .42, .32)
    groove(m, B(48), 4, [["D.....d.........", "............t..."], ["D.........d.....", "............t..."]], .19)
    for at, o, v in [(B(49) + 2, 0, .38), (B(51) + 2, 12, .3), (B(53) + 2, 0, .26)]:
        for k, p in enumerate((65, 63, 62)):
            bells(m, [(at + k * 1.5, p + o, v)], .24, "bell" if o == 0 else "glass", 5, .25)
    solo(m, [(B(50), 2, "Bb3", .5), (B(50) + 2, 2, "G3", .5), (B(51), 3.5, "F3", .5), (B(52), 2, "G3", .5), (B(52) + 2, 2, "Eb3", .5), (B(53), 2, "C3", .45), (B(53) + 2, 2.5, "D3", .4)], "cello", .21, -.2)
    m.add("gong", gong(r, 73.4, 8, .4), B(48), .25)
    for b, p in [(B(54), "D2"), (B(54) + 2, "A2"), (B(55), "D3"), (B(55) + 2, "A2")]:
        plk(m, b, p, .36, .34, .1)
    return m, -17.5


def ost(m, at, nbars, cells, gain, pan=0.):
    """Bowed eighth-note figure; cells = per-bar list of 8 (note, accent) or None."""
    for i in range(nbars):
        for k, c in enumerate(cells[i % len(cells)]):
            if c:
                m.add("ost", ostinato_note(m.rng, c[0], m.spb * .42, float(c[1] * m.rng.uniform(.9, 1.08))),
                      at + i * 4 + k * .5, gain, pan + .12 * (-1) ** k, .005)


def cell(notes, acc="x..x..x."):
    return [(n, .95 if a == "x" else .55) if n else None for n, a in zip(notes, acc)]


# ---- 3. final age ---------------------------------------------------------------
def dusk3():
    m = Mix(72, 44 * 4, seed=37)
    setup(m)
    r, B = m.rng, bars
    drone(m, [("D2", .10), ("A1", .05), ("Eb3", .010), ("D3", .022)], 1.0, lfo=(5, 19))
    wind(m, .011, 180, 760)
    d1 = cell(["D3", "D3", "D3", "Eb3", "D3", "D3", "C3", "D3"])
    d2 = cell(["D3", "D3", "D3", "F3", "Eb3", "D3", "C3", "D3"])
    bb = cell(["Bb2", "Bb2", "Bb2", "D3", "Bb2", "Bb2", "F3", "D3"])
    eb = cell(["Eb3", "Eb3", "Eb3", "G3", "Eb3", "Eb3", "Bb2", "Eb3"])
    gm = cell(["G2", "G2", "D3", "G3", "D3", "G2", "Bb2", "D3"])
    fm = cell(["F2", "F2", "C3", "F3", "C3", "F2", "A2", "C3"])
    cm = cell(["C3", "C3", "C3", "Eb3", "C3", "C3", "G2", "C3"])
    f_eb = cell(["F2", "F2", "C3", "F3", "Eb3", "Eb3", "Bb2", "Eb3"], "x..xx.x.")
    f_c = cell(["F2", "F2", "C3", "F3", "C3", "C3", "Eb3", "C3"], "x..xx.x.")
    b_c = cell(["Bb2", "Bb2", "D3", "F3", "C3", "C3", "Eb3", "C3"], "x..xx.x.")
    heart = [["B..B............", "..........d....."]]
    drive = [["B..d..D...D..d..", "....t.......t...", "s.s.s.s.s.s.s.s."], ["B..d..D.d.D..d.d", "....t..t....t...", "s.s.s.s.s.s.s.s."]]

    # I (1-8) heartbeat and pulse
    m.add("gong", gong(r, 55, 9, .8), 0, .42)
    ost(m, 0, 8, [d1, d1, d1, d2], .105)
    groove(m, 0, 8, heart, .24, 65)
    pads(m, [(16, "D2", "Phr"), (8, "Eb2", "Ebmaj"), (8, "D2", "D5")], 0, .044, "choir", center=52, vowel="oo", bass=False)
    solo(m, [(B(2), 1.5, "D3", .7), (B(2) + 1.5, .5, "G3", .7), (B(2) + 2, 1, "F3", .7), (B(2) + 3, 3, "A3", .7),
             (B(6), 1.5, "F3", .65), (B(6) + 1.5, .5, "D3", .65), (B(6) + 2, 2, "Eb3", .65), (B(7), 3, "D3", .6)], "cello", .25, -.1)
    bells(m, [(B(4), "D4", .4), (B(5) + 2, "Eb4", .3)], .22)

    # II (9-16) theme, an octave down, in cellos with horn shadowing
    P = HARM["A1"] + HARM["A2"]
    solo(m, phrase("A1", B(8), -1, .85, r) + phrase("A2", B(12), -1, .9, r), "cello", .32, -.12)
    solo(m, phrase("A2", B(12), -1, .55, r), "horn", .16, .25)
    pads(m, P, B(8), .040, "choir", center=57, swell=lambda x: .6 + .5 * x)
    ost(m, B(8), 8, [d1, gm, f_eb, d2, d1, bb, f_c, d1], .095)
    groove(m, B(8), 8, drive, .22, 65)

    oud = [[(0, "b", 1), (1.5, "b", .6), (2, 1, .6), (3, 2, .65), (3.5, 1, .5)], [(0, "b", 1), (.5, "b", .5), (1.5, 1, .65), (3, 0, .6)]]
    arp(m, B(8), 8, P, oud, .55, .4, center=55, pan=.3, skip=.06)

    # III (17-24) the high cry over falling harmony
    P = HARM["B"] + [(4, "Bb1", "Bb"), (4, "C2", "Cm"), (4, "Eb2", "Ebmaj"), (4, "D2", "Phr")]
    solo(m, phrase("B", B(16), 0, .85, r, True), "ney", .23, .15)
    solo(m, phrase("B", B(16), -1, .7, r), "viol", .20, -.2)
    solo(m, [(B(20), 2, "F4", .75), (B(20) + 2, 2, "D4", .75), (B(21), 3, "Eb4", .75), (B(21) + 3, 1, "C4", .7),
             (B(22), 2, "D4", .7), (B(22) + 2, 2, "Bb3", .7), (B(23), 3.5, "A3", .65)], "viol", .24, -.1)
    pads(m, P, B(16), .052, "choir", vowel="ah", swell=lambda x: .8 + .3 * np.sin(np.pi * x))
    ost(m, B(16), 8, [gm, fm, eb, d2, bb, cm, eb, d1], .095)
    groove(m, B(16), 8, drive, .23, 65)
    bells(m, [(B(16), "G4", .4), (B(18), "Eb4", .35), (B(20), "F4", .35), (B(22), "G4", .3)], .22)

    arp(m, B(16), 8, P, oud[::-1], .55, .4, center=57, pan=-.3, skip=.1)

    # IV (25-32) totality: the pulse falls away; gong, glass, the theme upside down
    m.add("gong", gong(r, 49, 10, .9), B(24), .50)
    groove(m, B(24), 8, heart, .25, 65)
    pads(m, [(8, "D2", "Phr"), (8, "Bb1", "Bbadd"), (8, "Eb2", "Ebmaj"), (8, "D2", "D5")], B(24), .055, "choir", center=54, vowel="oh")
    for i, (b, p) in enumerate([(2, "A4"), (3.5, "Eb4"), (4, "G4"), (5, "D4"), (10, "D5"), (11.5, "A4"), (12, "C5"), (13, "F4"),
                                (18, "Bb4"), (19.5, "F4"), (20, "G4"), (21, "Eb4"), (26, "D4"), (28, "A4")]):
        bells(m, [(B(24) + b, p, .42)], .26, "glass", 5, .3)
    solo(m, [(B(26), 4, "F3", .7), (B(27), 4, "D3", .7), (B(28), 4, "G3", .7), (B(29), 4, "Eb3", .7), (B(30), 6, "D3", .65)], "cello", .30, 0)
    ost(m, B(30), 2, [cell(["D3", None, None, "D3", None, None, "D3", None]), d1], .085)

    # V (33-44) last stand: whole theme low, everything pulls together, then recedes
    P = HARM["A1"] + HARM["B"] + HARM["A3"]
    solo(m, phrase("A1", B(32), -1, .9, r), "horn", .25, .12)
    solo(m, phrase("A1", B(32), -1, .85, r), "cello", .27, -.15)
    solo(m, phrase("B", B(36), -1, .95, r), "horn", .25, .12)
    solo(m, phrase("B", B(36), 0, .8, r), "viol", .21, -.2)
    solo(m, phrase("A3", B(40), -1, .8, r), "cello", .31, -.1)
    pads(m, P, B(32), .054, "choir", vowel="ah", swell=lambda x: .75 + .45 * np.sin(np.pi * x))
    arp(m, B(32), 11, P, oud, .6, .4, center=55, pan=.3, skip=.05)
    ost(m, B(32), 10, [d1, gm, f_eb, d2, gm, fm, eb, d1, d2, eb], .10)
    ost(m, B(42), 2, [b_c, d1], .085)
    groove(m, B(32), 10, drive, .24, 65)
    groove(m, B(42), 2, heart, .24, 65)
    bells(m, [(B(36), "G4", .4), (B(38), "Bb4", .35), (B(40), "D4", .4), (B(43), "D4", .35)], .22)
    return m, -17.0


# ---- 4. battle --------------------------------------------------------------------
def battle():
    m = Mix(144, 24 * 4, seed=41)
    setup(m)
    r, B = m.rng, bars
    for k in ("ost", "drum", "bigdrum"):
        m.cfg[k]["send"] *= .7
    drone(m, [("D2", .10), ("A2", .04), ("Eb3", .008)], 1.0, lfo=(1, 5))
    x1 = cell(["D3", "D3", "Eb3", "D3", "D3", "F3", "D3", "C3"], "x..x..x.")
    x2 = cell(["D3", "D3", "Eb3", "D3", "G3", "F3", "Eb3", "C3"], "x..x..x.")
    gm = cell(["G2", "G2", "Bb2", "G2", "G2", "D3", "Bb2", "G2"])
    eb = cell(["Eb3", "Eb3", "F3", "Eb3", "Eb3", "G3", "Eb3", "D3"])
    fm = cell(["F2", "F2", "A2", "F2", "F2", "C3", "A2", "F2"])
    cm = cell(["C3", "C3", "D3", "C3", "C3", "Eb3", "C3", "Bb2"])
    g = [["B.....B.....B...", "D..d..D..d..D.d.", "....t.......t..t"],
         ["B.....B...B.....", "D..d..D..d..D.dd", "....t.......t...", ]]
    sh = [["s.s.s.s.s.s.s.s."]]
    fill = [["B.....B.....B.B.", "D.dDd.D.dDd.DdDd", "....t...t...t.t."]]
    # A (1-8) ostinato establishes
    ost(m, 0, 8, [x1, x1, x1, x2, x1, x1, eb, x2], .15)
    groove(m, 0, 7, g, .26); groove(m, B(7), 1, fill, .26)
    pads(m, [(16, "D2", "D5"), (8, "D2", "Phr"), (4, "Eb2", "Eb"), (4, "D2", "D5")], 0, .040, "strings", center=60, bass=False)
    for at in (B(3), B(5)):                              # the head motif as a war call
        solo(m, [(at, 1.5, "D3", .6), (at + 1.5, .5, "G3", .65), (at + 2, 1, "F3", .65), (at + 3, 3.5, "A3", .7)], "horn", .25, .3)
    # B (9-16) theme at half speed = the gameplay tempo, in horns
    aug = lambda ph: [(B(8) + (b - B(8)) * 2, d * 2, p, v) for b, d, p, v in ph]
    solo(m, aug(phrase("A1", B(8), -1, .9, r)), "horn", .32, .12)
    ost(m, B(8), 8, [x1, x1, gm, gm, fm, eb, x1, x2], .14)
    groove(m, B(8), 8, g, .27); groove(m, B(8), 8, sh, .22)
    pads(m, [(2 * d, b, c) for d, b, c in HARM["A1"]], B(8), .048, "choir", vowel="ah", bass=False)
    # C (17-24) the high phrase, pushed; last bar leads back
    aug2 = [(B(16) + (b - B(16)) * 2, d * 2, p, v) for b, d, p, v in phrase("B", B(16), 0, .85, r)]
    aug2[-1] = (B(22), 5, "A4", .8)
    solo(m, aug2, "viol", .25, -.15)
    solo(m, [(b, d, midi(p) - 12, v * .8) for b, d, p, v in aug2], "horn", .24, .15)
    ost(m, B(16), 8, [gm, gm, fm, fm, eb, cm, x2, x2], .15)
    groove(m, B(16), 7, g, .28); groove(m, B(23), 1, fill, .28); groove(m, B(16), 8, sh, .22)
    pads(m, [(2 * d, b, c) for d, b, c in HARM["B"]], B(16), .055, "choir", vowel="ah", bass=False)
    for b in (0, B(8), B(16)):
        m.add("gong", gong(r, 73.4, 5, .7), b, .22)
    return m, -16.0


# ---- 5. ending ---------------------------------------------------------------------
def end():
    m = Mix(66, 9 * 4, loop=False, tail=4.5, seed=53)
    setup(m)
    r = m.rng
    plk(m, 0, "D2", .55, .42); plk(m, 0, "A2", .4, .3)
    solo(m, phrase("A1", 0, 0, .75, r, True)[:-1] + [(12, 3.8, 62, .75)], "ney", .26, -.1)
    pads(m, HARM["A1"][:-1] + [(4, "D2", "Dm")], 0, .045, "strings", swell=lambda x: .6 + .4 * x)
    arp(m, 0, 4, HARM["A1"], [[(0, "b", 1), (1, 1, .55), (1.5, 2, .6), (2.5, 3, .65), (3, 1, .5)]], .48, .32)
    # the close: F becomes F#, Eb becomes E - the shadow lifts
    fin = [(16, 1.5, "D4", .85), (17.5, .5, "G4", .85), (18, 1, "F#4", .85), (19, 1, "A4", .9),
           (20, 2.5, "B4", .95), (22.5, .5, "A4", .9), (23, 1, "G4", .85),
           (24, 1.5, "A4", .85), (25.5, .5, "F#4", .8), (26, 2, "E4", .8), (28, 6.5, "D4", .8)]
    solo(m, fin, "viol", .27, .12)
    solo(m, [(16, 4, "D3", .7), (20, 4, "G3", .7), (24, 2, "D3", .7), (26, 2, "A2", .7), (28, 6.5, "D3", .7)], "cello", .27, -.2)
    solo(m, [(b, d, midi(p) - 12, v * .7) for b, d, p, v in fin[4:]], "horn", .15, .25)
    P = [(4, "D2", "D"), (4, "G2", "G"), (2, "D2", "D"), (2, "A1", "Am"), (8, "D2", "D")]
    pads(m, P, 16, .062, "choir", vowel="ah", swell=lambda x: .85 + .25 * np.sin(np.pi * x))
    arp(m, 16, 3, P, [[(0, "b", 1), (.5, 0, .55), (1, 1, .6), (1.5, 2, .65), (2, 3, .7), (2.5, 2, .55), (3, 1, .55), (3.5, 2, .55)]], .5, .32)
    for i, p in enumerate(["D3", "A3", "D4", "F#4", "A4", "D5"]):
        plk(m, 28 + i * .5, p, .5 - .03 * i, .34, -.2 + .08 * i)
    bells(m, [(16, "D5", .4), (20, "G4", .4), (24, "A4", .35), (28, "D5", .4), (31, "A5", .22), (32, "D4", .35)], .24, dur=6)
    for b, v in [(0, .4), (16, .6), (20, .55), (24, .5), (28, .7)]:
        m.add("bigdrum", drum(r, 49, 1.8, v, .08, .4, .5), b, .30)
    m.add("gong", gong(r, 73.4, 8, .45), 28, .32)
    return m, -16.5


PIECES = {
    "title": (title, "Title - The Last Light", dict(bpm=60, bars=18)),
    "play": (play, "Gameplay - Four Houses", dict(bpm=72, bars=56)),
    "dusk3": (dusk3, "Final Age - Totality", dict(bpm=72, bars=44)),
    "battle": (battle, "Raid - Blades at Dusk", dict(bpm=144, bars=24)),
    "end": (end, "Scoreboard - The Shadow Lifts", dict(bpm=66, bars=9)),
}


def render(name):
    fn, ttl, _ = PIECES[name]
    m, target = fn()
    balance(m, MIX[name])
    ir = reverb_ir(np.random.default_rng(5), 2.2 if name == "battle" else 3.8)
    x = m.render(ir)
    stems = {k: 20 * np.log10(np.sqrt(np.mean((v * m.cfg[k]["gain"]) ** 2)) + 1e-9) for k, v in m.bus.items()}
    if m.loop:
        x = master_music(x, target)
        x = np.roll(x, int(PREROLL * SR), axis=1)
    else:
        n = x.shape[1]
        x = x - x.mean(1, keepdims=True)
        x = fade(x, .004, 4.0)
        x = fade(master_music(x, target, False), .004, .5)
    return x, ttl, stems
