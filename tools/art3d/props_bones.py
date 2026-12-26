"""The ribs of something vast, half buried in the salt: bones-a/b.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_bones.py -- bones-a        (add  dry  to try it; no name: both)

The same bone and salt as Saltgrave's landmark (lm-saltgrave): old tan bone, white salt on what faces the sky and
creeping up from the ground, salt hanging from the undersides. Both lie along X.
a = a creature on its back: pairs of ribs rise either side of a buried backbone and lean in, smaller toward the tail.
b = one on its side: the backbone along the ground, one row of great ribs arching over it.
They stay low (under 4.2) so that they never hide a piece standing behind them.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *
from props_lm_saltgrave import sweep, world, BARE

def salted(o, amount=1., reach=1.0):
    """As in the landmark, on flat ground: bare bone tinted to tan, salt on what faces up and up from the ground."""
    co, nr = world(o); ns = fbm3(co * .85, 3, 7)
    up = smooth(.30, .78, nr[:, 2] + .40 * ns); low = 1 - smooth(.1, reach, co[:, 2] + .4 * ns)
    s = np.clip(np.maximum(up * .92, low), 0, 1)[:, None] * amount
    set_tint(o, np.array(BARE)[None, :] * (1 - s) + s); return o

def start(name):
    rnd = begin(name); palette('bone', '#efe8dc'); recipe('bone', mottle=.07, ground=.0, edge=.26)
    palette('salt', '#f0f2f5'); recipe('salt', strata=.07, top=.12, shadow=(.78, .86, 1.), light=(1., 1., 1.))
    return rnd

def arc(x, side, a, b, c, t0, t1, n=9, lean=-.22, y0=0.):
    """Points of a rib in the plane across X: an ellipse (a wide, b high) whose middle lies c under the ground, from
    angle t0 to t1 (degrees from straight up, toward `side`); it leans along X as it rises."""
    pts = []
    for i in range(n + 1):
        t = math.radians(lerp(t0, t1, i / n)); z = -c + b * math.cos(t); pts.append(Vector((x + lean * z, y0 + side * a * math.sin(t), z)))
    return pts

def rib(rnd, pts, w0=.15, h0=.36, tip=True, drips=None, every=3):
    n = len(pts) - 1; wid = [lerp(w0, w0 * .6, i / n) for i in range(n + 1)]; hgt = [lerp(h0, h0 * .5, i / n) for i in range(n + 1)]
    if tip: wid[-1] = 0; wid[-2] *= .72; hgt[-2] *= .72
    salted(cut(sweep(pts, wid, hgt, 'bone', up=(1, 0, 0), name='rib'), (0, 0, 0), (0, 0, -1)))        # it starts under the ground and is cut off there
    if drips is not None:
        for i in range(2, n - 1, every):
            d = pts[i + 1] - pts[i - 1]
            if abs(d.z) < abs(d.y) * 1.6 and rnd.random() < .8: drips.append((pts[i] - Vector((0, 0, wid[i] * .8)), rnd.uniform(.25, .7), rnd.uniform(.06, .09)))

def vertebra(rnd, x, y, r, turn=0.):
    salted(lathe([(0, 0), (r, 0), (r * 1.08, r * .32), (r * .8, r * .78), (0, r * .9)], 'bone', 7, sx=1.25, sy=1., phase=rnd.random(), M=T(x, y, 0) @ R(turn + rnd.uniform(-8, 8)), name='vertebra'), reach=.7)

def crust(rnd, spots):
    """Salt against the bones: small six-sided pillars and low lumps."""
    for x, y, h in spots:
        r = h * rnd.uniform(.32, .45) + .1
        lathe([(0, 0), (r, 0), (r * rnd.uniform(.75, .9), h * .5), (r * rnd.uniform(.35, .5), h * .93), (0, h)], 'salt', 5, shade='flat', phase=rnd.random(), rough=.14, seed=rnd.randrange(999),
              M=T(x, y, 0) @ R(rnd.uniform(0, 360)), tint=(rnd.uniform(.9, 1.), rnd.uniform(.88, .97), rnd.uniform(.86, .96)))

def hang(drips):
    if drips: tubes([([p, p - Vector((0, 0, min(L, p.z - .05)))], [r, 0], 5) for p, L, r in drips if p.z > .4], 'salt', shade='flat', name='drips')

def bones_a():
    rnd = start('bones-a'); drips = []
    xs = [-3.3, -1.45, .35, 2.0, 3.45]; ks = [1.0, .97, .88, .75, .6]
    for i, (x, k) in enumerate(zip(xs, ks)):
        for side in (-1, 1):
            t1 = {(2, -1): 48., (4, 1): 66., (1, 1): 30.}.get((i, side), 15.)             # some are broken off
            rib(rnd, arc(x, side, 2.0 * k, 4.6 * k, 1.0 * k, 81., t1, n=9 if t1 < 40 else 5), .15 * (.7 + .3 * k), .36 * (.7 + .3 * k), tip=t1 == 15., drips=drips)
    for j, x in enumerate([-4.45, -3.8, -2.4, -.55, 1.2, 2.75, 3.95, 4.5]): vertebra(rnd, x, rnd.uniform(-.06, .06), lerp(.48, .3, j / 7) * (.8 if j == 0 else 1.))
    crust(rnd, [(-3.5, -2.35, 1.0), (-1.2, 2.3, .8), (.6, -2.1, .65), (2.3, 1.85, .55), (-2.5, .7, .4), (.5, .5, .35), (3.3, -1.5, .45)])
    for i, (x, y, r) in enumerate(((-1.7, -2.2, .7), (1.9, -1.85, .55))): clump((x, y, .1), (r, r * .8, r * .45), 'salt', seed=60 + i, sub=2, lump=.34, flat=.7, shade='flat')
    hang(drips)
    return finish()

def bones_b():
    rnd = start('bones-b'); drips = []; yb = -1.75                                        # the backbone lies along this line
    xs = [-2.9, -.95, .95, 2.65]; ks = [1.0, .94, .82, .66]
    for i, (x, k) in enumerate(zip(xs, ks)):
        t1 = {2: 20.}.get(i, -38.)
        rib(rnd, arc(x, 1, -2.25 * k, 4.9 * k, 1.15 * k, 80., t1, n=12 if t1 < 0 else 7, lean=-.16, y0=yb + 2.25 * k * .97 + .12), .17 * (.7 + .3 * k), .40 * (.7 + .3 * k), tip=t1 < 0, drips=drips, every=2)
    for j, x in enumerate([-4.15, -3.5, -2.9, -1.9, -.95, 0., .95, 1.8, 2.65, 3.4, 3.95]): vertebra(rnd, x, yb + rnd.uniform(-.05, .05) - .1 * (j > 8) * (j - 8), lerp(.55, .3, j / 10), 90)
    salted(cut(sweep(arc(3.55, 1, -1.5, 2.9, .9, 77, 18, n=6, lean=.1, y0=yb + 1.6), [.13, .12, .11, .1, .09, .08, .07], [.3, .28, .26, .24, .22, .2, .18], 'bone', up=(1, 0, 0), name='rib'), (0, 0, 0), (0, 0, -1)))   # a short one near the tail, broken
    crust(rnd, [(-3.2, yb - .65, 1.1), (-1.3, yb - .6, .7), (1.4, yb - .55, .8), (.2, 1.3, .5), (-2.0, 1.0, .4), (3.0, .9, .45), (-3.9, .2, .5)])
    for i, (x, y, r) in enumerate(((.1, yb - .5, .75), (-2.3, yb + .7, .6))): clump((x, y, .1), (r, r * .8, r * .45), 'salt', seed=70 + i, sub=2, lump=.34, flat=.7, shade='flat')
    hang(drips)
    return finish()

MODELS = {'bones-a': bones_a, 'bones-b': bones_b}
if __name__ == '__main__': run(MODELS)
