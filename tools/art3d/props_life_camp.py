"""Signs of life, the camp: tent-a (a traveller's tent) and tent-b (a small pavilion).

  /opt/homebrew/bin/blender -b -P tools/art3d/props_life_camp.py -- tent-a      (or tent-b; add  dry  to try; no name: both)

Undyed cloth, wood, a dark inside (tent-a), a little bronze (tent-b). The front is -Y; both read from every side.
Cloth is drawn from its front only, so every sheet that can be seen from behind has a second layer facing the other
way (back=...), and the inside of tent-a is a dark lining that faces inward.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

ROPE = (.78, .68, .55)          # `cloth` times this is rope

def sheet(P, us, vs, mat='cloth', tint=(1, 1, 1), back=None, gap=.025, name='sheet', **style):
    """A cloth surface as a grid of faces: P(u, v) -> point, u running to the right and v upward when seen from
    outside. A row or column that closes to one point makes triangles. tint: a colour, or a function of the point.
    back: the tint of a second layer that faces the other way; it lies `gap` behind the first, because the picture
    draws a face seen from behind black, so the back layer must never stand in front."""
    V = [Vector(P(u, v)) for v in vs for u in us]; nu = len(us); F = []
    for j in range(len(vs) - 1):
        for i in range(nu - 1):
            ids = []
            for a in (j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i):
                if all((V[a] - V[b]).length > 1e-5 for b in ids): ids.append(a)
            if len(ids) >= 3: F.append(ids)
    used = sorted({a for f in F for a in f}); m = {a: k for k, a in enumerate(used)}; V = [V[a] for a in used]; F = [[m[a] for a in f] for f in F]
    col = lambda t: np.array([tuple(t(p)) for p in V]) if callable(t) else t
    out = [mesh(V, F, mat, 'auto', None, name, tint=col(tint), **style)]
    if back is not None:
        N = [Vector((0, 0, 0)) for _ in V]
        for f in F:
            n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]])
            for a in f: N[a] += n
        tb = col(back); V = [q - (n.normalized() if n.length > 1e-9 else n) * gap for q, n in zip(V, N)]
        out.append(mesh(V, [f[::-1] for f in F], mat, 'auto', None, name + '-inside', tint=tb, **style))
    return out

def rope(p0, p1, sag=.05, r=.02):
    p0, p1 = Vector(p0), Vector(p1)
    return tube([p0, (p0 + p1) / 2 - Vector((0, 0, sag)), p1], r, 'cloth', 4, tint=ROPE, name='rope')

def peg(p, away, h=.34):
    """A stake in the ground at p, leaning toward `away`."""
    a = Vector((away[0], away[1], 0)); a = a.normalized() if a.length > 1e-6 else Vector((1, 0, 0)); p = Vector((p[0], p[1], 0))
    return tube([p, p + a * .12 + Vector((0, 0, h))], [.03, .05], 'wood', 5, shade='flat', name='peg')

# ---------------------------------------------------------------- tent-a
def tent_a():
    rnd = begin('tent-a'); palette('wood', '#7a5a40'); palette('dark', '#2b2724', rough=.95, metal=0.)
    Y0, Y1, W0, W1, Z0, Z1 = -1.3, 1.3, 1.55, 1.4, 2.85, 2.68             # front and back: where, half the width, the ridge height
    ridge = lambda u: Vector((0, lerp(Y0, Y1, u), lerp(Z0, Z1, u)))
    wear = lambda t: (lambda p: Vector(t) * (.86 + .16 * p.z / Z0))        # darker at the hem, bleached at the ridge
    def side(s, u, v):
        """A point of a side panel (s = 1 right, -1 left): u front to back, v hem to ridge. It sags between its pegs."""
        bay = math.sin(math.pi * ((u * 3) % 1.)) ** 2; env = min(1., 5 * u, 5 * (1 - u)); w = lerp(W0, W1, u); r = ridge(u)
        n = Vector((s * r.z, 0, w)).normalized()
        p = Vector((s * w * (1 - .035 * bay * (1 - v)), r.y, 0)).lerp(r, v)
        return p - n * (.10 * math.sin(math.pi * v) ** .8 * (.3 + .7 * bay) * env)
    TONE = [(1, 1, 1), (.93, .92, .89), (.98, .96, .92)]                    # three breadths of cloth a side, sewn together
    for s in (1, -1):
        for b in range(3):
            us = [(b + i / 4) / 3 for i in range(5)]
            sheet(lambda u, v: side(s, u, v), us if s > 0 else us[::-1], [0, .3, .64, 1], tint=wear(TONE[(b + (s < 0)) % 3]), name='panel')
    def flap(c0, c1, apex, out, billow, tone):
        c0, c1, apex, out = Vector(c0), Vector(c1), Vector(apex), Vector(out)
        P = lambda u, v: c0.lerp(c1, u).lerp(apex, v) + out * (billow * math.sin(math.pi * u) * math.sin(math.pi * min(v * 1.25, 1.)))
        return sheet(P, [0, .5, 1], [0, .34, .68, 1], tint=wear(tone), name='flap')
    flap((-W0, Y0, 0), (0, Y0, 0), ridge(0), (0, -1, 0), .05, (.96, .95, .93))                                   # the front: the left flap hangs shut
    flap((W1, Y1, 0), (-.05, Y1, 0), ridge(1), (0, 1, 0), .04, (.94, .92, .89))                                  # the back: two flaps tied shut
    flap((.05, Y1 + .02, 0), (-W1, Y1, 0), ridge(1) + Vector((0, .02, 0)), (0, 1, 0), .05, (1, .99, .96))
    for z in (.5, 1.1, 1.7): box(.1, .05, .05, 'cloth', M=T(.03, Y1 + .02, z), tint=ROPE, name='knot')
    # the dark inside: a lining that faces inward, and a ground sheet
    # (it meets the cloth at the door and stands .14 inside it everywhere else, clear of the sagging panels)
    k = .985; yn, yb = Y0 + .15, Y1 - .1; wn, wb = lerp(W0, W1, .06) - .17, W1 - .17
    V = [(-W0 * k, Y0, .03), (W0 * k, Y0, .03), (0, Y0, Z0 * k), (-wn, yn, .03), (wn, yn, .03), (0, yn, lerp(Z0, Z1, .06) - .3), (-wb, yb, .03), (wb, yb, .03), (0, yb, Z1 - .3)]
    mesh(V, [(0, 1, 4, 3), (3, 4, 7, 6), (4, 1, 2, 5), (7, 4, 5, 8), (0, 3, 5, 2), (3, 6, 8, 5), (6, 7, 8)], 'dark', 'flat', None, 'inside', fixed=1., occlude=False,
         tint=np.array([[q] * 3 for q in (.95, .95, .8, .85, .85, .7, .5, .5, .42)]))
    # one centre pole (its pin stands through the ridge) carries the ridge pole
    zc = lerp(Z0, Z1, .5)
    tube([(0, 0, .03), (0, 0, zc - .2)], .06, 'wood', 6, tint=(.6, .6, .6), name='pole')
    tube([(0, 0, zc - .06), (0, 0, zc + .1), (0, 0, zc + .27)], [.05, .04, 0], 'wood', 6, name='pin')
    tube([(0, Y0 - .28, Z0 - .15), (0, Y1 + .28, Z1 - .15)], .055, 'wood', 6, name='ridge-pole')
    # the right flap of the door, drawn aside and tied back: a soft bunch of cloth down the edge of the opening
    A, C = ridge(0), Vector((W0, Y0, 0)); t = (A - C).normalized(); e1 = Vector((-t.z, 0, t.x)); e2 = t.cross(e1); rings = []
    for i, (sv, a) in enumerate([(1., .17), (.9, .21), (.78, .19), (.67, .10), (.56, .20), (.42, .21), (.25, .14), (.1, .06), (.03, .015)]):
        b = max(.035, a * .55); c = A.lerp(C, sv) + e1 * (a * .75) + e2 * (b * .6 + .01); ring = []
        for q in range(8):
            th = TAU * q / 8; f = 1 + (.14 * math.cos(3 * th + i) if sv > .5 else .06 * math.cos(2 * th))
            p = c + e1 * (a * f * math.cos(th)) + e2 * (b * f * math.sin(th)); p.z = max(p.z, 0.); ring.append(p)
        rings.append(ring)
    loft(rings, 'cloth', cap=(True, True), tint=(.9, .88, .84), name='tied-flap')
    c = A.lerp(C, .67) + e1 * .075 + e2 * .043
    loft([[c + t * dz + e1 * (.128 * math.cos(TAU * q / 8)) + e2 * (.08 * math.sin(TAU * q / 8)) for q in range(8)] for dz in (-.035, .035)],
         'cloth', cap=(True, True), tint=(.6, .48, .36), name='tie')
    # four guy ropes from the ends of the ridge pole to pegs
    for sy, yp, zp, w in ((-1, Y0 - .26, Z0 - .15, W0), (1, Y1 + .26, Z1 - .15, W1)):
        for sx in (-1, 1):
            g = Vector((sx * (w + .1), yp - sy * .25, 0)); peg(g, g - Vector((0, yp, 0))); rope((0, yp, zp), g + Vector((0, 0, .2)), .06)
        tube([(0, yp - .05, zp), (0, yp + .05, zp)], .068, 'cloth', 6, tint=ROPE, name='lashing')
    # a bedroll and a pack beside it
    M = T(-1.84, -.2, .205) @ R(10) @ R(90, 'X')
    lathe([(0, -.42), (.15, -.42), (.19, -.38), (.19, .38), (.15, .42), (0, .42)], 'cloth', 8, M=M, tint=(.50, .45, .42), name='bedroll')
    for dz in (-.2, .2): lathe([(.19, dz - .035), (.205, dz - .035), (.205, dz + .035), (.19, dz + .035)], 'wood', 8, cap=(False, False), M=M, tint=(.8, .7, .6), name='strap')
    box(.44, .32, .46, 'wood', bevel=.05, taper=.84, M=T(-1.8, .52, 0) @ R(-18), tint=(.95, .78, .62), name='pack')
    box(.46, .34, .1, 'wood', bevel=.03, M=T(-1.8, .52, .43) @ R(-18), tint=(.72, .58, .46), name='pack-flap')
    return finish()

# ---------------------------------------------------------------- tent-b
def tent_b():
    rnd = begin('tent-b'); palette('wood', '#7a5a40')
    A, E, ZE, ZP, DIP = 1.25, 1.36, 1.95, 2.8, .08                        # poles, eaves, eave height, peak, how far an eave dips
    eave = lambda u: Vector((lerp(-E, E, u), -E, ZE - DIP * math.sin(math.pi * u)))
    peak = Vector((0, 0, ZP)); n_out = Vector((0, -(ZP - ZE), E)).normalized()
    TONE = [Vector((1, 1, 1)), Vector((.86, .83, .78))]                    # the gores of the roof, in two undyed tones
    def turn(k, f): M = R(90 * k); return lambda u, v: M @ Vector(f(u, v))
    roof = lambda u, v: eave(u).lerp(peak, v) - n_out * (.09 * math.sin(math.pi * u) * math.sin(math.pi * v) ** .8)
    def val(u, v):                                                         # the valance: six round scallops a side
        f = (u * 6) % 1.; d = .14 + .2 * math.sqrt(max(0., 1 - (2 * f - 1) ** 2)); e = eave(u)
        return Vector((e.x, e.y - .03 * (1 - v), e.z - d * (1 - v)))
    def wall(u, v):                                                        # a wall let down: it hangs in soft folds
        y = -A + .05 * math.sin(math.pi * u) * math.sin(math.pi * v) - .04 * (1 - v) * math.cos(TAU * 4 * u + 1.)
        return Vector((lerp(-A, A, u), y, (eave(u).z - .03) * v))
    for k in range(4):
        for g in range(3):
            t = TONE[(3 * k + g) % 2]
            sheet(turn(k, roof), [(g + i / 2) / 3 for i in range(3)], [0, .34, .68, 1], tint=t, back=(.58, .56, .54), gap=.03, name='roof')
            sheet(turn(k, val), [(g + i / 8) / 3 for i in range(9)], [0, 1], tint=t * .96, back=t * .6, gap=.02, name='valance')
    for k in (1, 3):                                                       # left and right: the walls are down
        sheet(turn(k, wall), [i / 8 for i in range(9)], [0, .33, .66, 1], tint=lambda p: Vector((.95, .93, .9)) * (.84 + .16 * p.z / ZE), back=(.6, .58, .56), name='wall')
    for k in (0, 2):                                                       # front and back: the walls are rolled up and tied
        ts = [0, 1 / 12, 1 / 6, 1 / 3, 1 / 2, 2 / 3, 5 / 6, 11 / 12, 1]; rr = [.085, .115, .075, .12, .075, .12, .075, .115, .085]
        at = lambda q: Vector((lerp(-A + .1, A - .1, q), -A, 1.5 - .07 * math.sin(math.pi * q)))
        move(tube([at(q) for q in ts], rr, 'cloth', 6, tint=(.9, .87, .82), name='rolled-wall'), R(90 * k))
        for q in (1 / 6, 1 / 2, 5 / 6):
            p = at(q)
            move(tube([p - Vector((.035, 0, 0)), p + Vector((.035, 0, 0))], .092, 'cloth', 6, tint=ROPE, name='tie'), R(90 * k))
            move(tube([p + Vector((0, 0, .08)), Vector((p.x, -A - .03, eave(q).z - .05))], .014, 'cloth', 3, tint=ROPE, name='cord'), R(90 * k))
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube([(sx * A, sy * A, 0), (sx * A, sy * A, ZE + .04), (sx * A, sy * A, ZE + .2)], [.075, .062, 0], 'wood', 6, name='pole')
            beam((sx * (A - .04), sy * (A - .04), ZE - .1), (0, 0, ZP - .14), .055, .055, 'wood', tint=(.7, .7, .7), name='rafter')
    # the peak: a turned finial and a small plain pennant
    lathe([(0, ZP - .08), (.12, ZP - .08), (.075, ZP + .03), (.09, ZP + .1), (0, ZP + .17)], 'wood', 8, name='finial')
    tube([(0, 0, ZP + .1), (0, 0, ZP + .46)], .016, 'wood', 4, name='staff')
    d = Vector((math.cos(.5), math.sin(.5), 0)); s = Vector((-d.y, d.x, 0))
    pen = lambda u, v: Vector((0, 0, lerp(ZP + .2, ZP + .44, lerp(v, .5, u)))) + d * (.5 * u + .016) + s * (.045 * math.sin(4.2 * u))
    sheet(pen, [0, .34, .67, 1], [0, 1], tint=(.74, .62, .5), back=(.66, .55, .45), gap=.012, name='pennant')
    # inside: a table with a jug and a bowl, on a rug
    box(1.3, .7, .06, 'wood', bevel=.012, M=T(0, .12, .76), tint=(.8, .8, .8), name='table')
    for sx in (-1, 1):
        for sy in (-1, 1): box(.07, .07, .76, 'wood', M=T(sx * .55, .12 + sy * .26, 0), tint=(.68, .68, .68), name='leg')
    lathe([(0, 0), (.09, 0), (.135, .12), (.1, .27), (.06, .33), (.085, .39), (0, .39)], 'bronze', 8, M=T(-.28, .12, .82), name='jug')
    lathe([(0, 0), (.08, 0), (.2, .1), (.17, .1), (.07, .035), (0, .035)], 'bronze', 8, M=T(.28, .06, .82), name='bowl')
    mesh([(-1.05, -1.12, .02), (1.05, -1.12, .02), (1.05, 1.12, .02), (-1.05, 1.12, .02)], [(0, 1, 2, 3)], 'cloth', 'flat', tint=(.46, .40, .36), name='rug')
    return finish()

MODELS = {'tent-a': tent_a, 'tent-b': tent_b}
if __name__ == '__main__': run(MODELS)
