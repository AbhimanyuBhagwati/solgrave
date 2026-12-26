"""Cinderreach's landmark (`lm-cinderreach`): a ruined forge gate on a volcanic vent, lava running.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_lm_cinderreach.py -- lm-cinderreach        (add  dry  to try it)

Two stepped towers of charcoal stone stand either side of a vent on a mound of basalt. The right one is whole and
carries a black sun in bronze; the left one is broken off above its first stage. A bronze beam between them holds
a tilted crucible that still pours into the pool below, and the lava runs out of the gate down the middle of the
stairs at the front and the back. Half of the great arch above still reaches out from the whole tower.
The front is -Y; the gate is looked through along Y.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

MR, PLAT, PZ = 4.85, 2.0, 1.55                 # the mound: radius, radius of its flat top, height
FL = 1.95                                      # the gateway's floor
STEPS, RUN, RISE = 6, .45, .26
LAVA = []                                      # points of open lava, for the warm light painted on what is near

def mound_z(x, y):
    r = math.hypot(x, y)
    if r <= PLAT: return PZ
    t = min(1., (r - PLAT) / (MR - PLAT)); z = PZ * (1 - t); a = math.atan2(y, x)
    k = smooth(1.3, 2.3, abs(x))                                            # no bumps where the stairs run
    n = float(fbm3(np.array([[math.cos(a) * 1.7, math.sin(a) * 1.7, r * .9]]), 3, 4)[0])
    z += k * math.sin(math.pi * t) * (.30 * n + .12 * math.sin(a * 7 + r * 2.1))
    zt = round(z / .42) * .42; z += k * .55 * (zt - z)                      # ledges, like cooled flows
    return max(z, 0.) if t < 1 else 0.

def mound(rnd):
    """A polar grid; a few narrow columns of it are cracks that glow part of the way down."""
    radii = [1.2, 2.0, 2.4, 2.8, 3.2, 3.6, 4.0, 4.35, 4.65, MR]
    cracks = [(33, 2, 8), (62, 4, 9), (118, 3, 8), (150, 2, 7), (207, 3, 9), (242, 4, 8), (298, 3, 9), (331, 2, 7)]   # angle, first and last lit ring
    bounds = []                                                             # (nominal angle, crack id or -1, side)
    for d in range(0, 360, 12):
        if all(abs((d - c[0] + 180) % 360 - 180) > 5 for c in cracks): bounds.append((d, -1, 0))
    for i, c in enumerate(cracks): bounds += [(c[0], i, -1), (c[0], i, 1)]
    bounds.sort(key=lambda b: (b[0], b[2]))
    wob = {}
    def angle(k, j):
        d, ci, side = bounds[k]; key = (ci, j) if ci >= 0 else (-1 - k, j)
        if key not in wob: wob[key] = rnd.uniform(-4, 4) if ci >= 0 else rnd.uniform(-1.6, 1.6)
        r = radii[j]; hw = math.degrees((.05 + .05 * (j % 3 == 1)) / r) if ci >= 0 else 0
        return math.radians(d + wob[key] * (0 if j == len(radii) - 1 and ci < 0 else 1) + side * hw)
    def pt(k, j, lift=0.):
        a = angle(k, j); r = radii[j]; x, y = r * math.cos(a), r * math.sin(a); return (x, y, mound_z(x, y) + lift)
    nb = len(bounds); BV, BF, GV, GF = [], [], [], []
    for j in range(len(radii)):
        for k in range(nb): BV.append(pt(k, j))
    for j in range(len(radii) - 1):
        for k in range(nb):
            k2 = (k + 1) % nb; ci = bounds[k][1]
            if ci >= 0 and bounds[k][2] < 0 and cracks[ci][1] <= j < cracks[ci][2]:
                i = len(GV); GV += [pt(k, j), pt(k, j + 1), pt(k2, j + 1), pt(k2, j)]; GF.append((i, i + 1, i + 2, i + 3))
                p = pt(k, j); LAVA.append((p[0], p[1], p[2], 1.1))
            else: BF.append((j * nb + k, (j + 1) * nb + k, (j + 1) * nb + k2, j * nb + k2))
    mesh(BV, BF, 'basalt', 'flat', name='mound'); mesh(GV, GF, 'glow', 'flat', name='cracks')

def tier(xc, z0, h, sx, sy, rows, cols, seed, top=True):
    """One stage of a tower: four faces of big coursed blocks and a top."""
    return wall((xc, -sy / 2, z0), (xc, sy / 2, z0), h, sx, rows, cols, 'stone_dark', top=top, seed=seed, gap=.04, depth=.055, bulge=.03, tintvar=.16)

def band(xc, z, sx, sy, h=.17):
    return box(sx + .16, sy + .16, h, 'bronze', bevel=.03, M=T(xc, 0, z - h * .45))

def vent(M, w=.2, h=.85):
    """A furnace slit in a bronze frame, lying against a wall; local -Y is the way it faces."""
    box(w, .06, h, 'glow', M=M @ T(0, -.01, 0))
    for q in (-1, 1): box(.07, .11, h + .14, 'bronze', M=M @ T(q * (w / 2 + .035), -.02, -.07))
    for z in (-.07, h): box(w + .14, .11, .07, 'bronze', M=M @ T(0, -.02, z))
    p = M @ Vector((0, -.2, h / 2)); LAVA.append((p.x, p.y, p.z, 1.3))

def tower(xc, whole, rnd):
    q = 1 if xc > 0 else -1                                                 # +1: the outer face looks toward +X
    tier(xc, .4, 4.8, 2.0, 2.4, 8, 3, 11 if whole else 31); band(xc, 5.2, 2.0, 2.4)
    for sy in (-1, 1): vent(T(xc, sy * 1.2, 2.6) @ R(0 if sy < 0 else 180))
    vent(T(xc + q * 1.0, -.55, 2.9) @ R(90 * q)); vent(T(xc + q * 1.0, .55, 2.9) @ R(90 * q))
    if whole:
        tier(xc, 5.2, 3.0, 1.6, 2.0, 5, 3, 12); band(xc, 8.2, 1.6, 2.0)
        tier(xc, 8.2, 2.2, 1.25, 1.6, 4, 2, 13); band(xc, 10.4, 1.25, 1.6, .2)
        for sy in (-1, 1): vent(T(xc, sy * 1.0, 6.3) @ R(0 if sy < 0 else 180), .18, .7)
        vent(T(xc + q * .8, 0, 6.3) @ R(90 * q), .18, .7)
        # the black sun: a bronze disc with rays, its heart dark, standing across the gate
        C = T(xc, 0, 11.22); box(.9, .5, .3, 'bronze', bevel=.04, M=T(xc, 0, 10.42))
        lathe([(0, -.08), (.66, -.08), (.72, -.03), (.72, .03), (.66, .08), (0, .08)], 'bronze', 18, M=C @ R(90, 'X'))
        lathe([(0, -.11), (.40, -.11), (.44, -.07), (.44, .07), (.40, .11), (0, .11)], 'dark', 14, M=C @ R(90, 'X'))
        for i in range(9):
            a = -30 + i * 30; box(.2, .13, .44, 'bronze', taper=.12, M=C @ R(a - 90, 'Y') @ T(0, 0, .74))
    else:
        tier(xc, 5.2, 1.2, 1.6, 2.0, 2, 3, 32)                              # what is left of the second stage
        for (dx, dy, sx, sy, h, yaw) in ((-.38, -.5, .8, .95, .9, 3), (.3, .55, .9, .85, .55, -4), (-.42, .58, .7, .8, .34, 8), (.36, -.62, .75, .7, .3, -6)):
            box(sx, sy, h, 'stone_dark', bevel=.05, M=T(xc + dx * q * -1, dy, 6.4) @ R(yaw), tint=(rnd.uniform(.85, 1.),) * 3)

def gate(rnd):
    tone = lambda: (rnd.uniform(.86, 1.02),) * 3
    # the floor, its channel, the pool and its kerb
    for sx in (-1, 1):
        for sy in (-1, 1): box(1.465, 1.99, .55, 'stone_dark', bevel=.035, M=T(sx * .8675, sy * 1.0, FL - .55), tint=tone())
    disc = [(rr * math.cos(TAU * i / 14), rr * math.sin(TAU * i / 14), FL + .04) for i in range(14) for rr in [rnd.uniform(.78, .98)]]
    mesh([(0, 0, FL + .04)] + disc, [(0, 1 + i, 1 + (i + 1) % 14) for i in range(14)], 'glow', 'flat', name='pool')
    LAVA.append((0, 0, FL, 3.4))
    for a in (18, 54, 126, 162, 198, 234, 306, 342):
        box(.64, .36, .34, 'basalt', bevel=.035, M=T(1.14 * math.cos(math.radians(a)), 1.14 * math.sin(math.radians(a)), FL - .14) @ R(a + 90), tint=tone())
    for i, (x, y, rr) in enumerate(((.62, .42, .30), (-.66, -.30, .27), (.42, -.62, .2), (-.45, .62, .24), (.72, -.1, .16), (-.12, .1, .13))):
        rock(rr, 'basalt', seed=20 + i, sub=1, squash=(1, 1, .3), amp=.3, cuts=1, sink=.3, M=T(x, y, FL + .03))
    for sg in (-1, 1):
        box(.27, 1.12, .3, 'glow', M=T(0, sg * 1.46, FL - .36))
        # the stairs, the lava running down their middle, low walls at their sides
        for i in range(STEPS):
            y = PLAT + RUN * (i + .5); zt = FL - RISE * (i + 1)
            zb = max(zt - .5, 0.)                                           # nothing reaches below the ground
            for sx in (-1, 1): box(1.065, RUN - .01, zt - zb, 'stone_dark', bevel=.03, M=T(sx * .6675, sg * y, zb), tint=tone())
            box(.27, RUN + .02, zt - .06 - zb, 'glow', M=T(0, sg * y, zb)); LAVA.append((0, sg * y, zt, 1.5))
            if (i + (sg > 0)) % 3 == 1: rock(.15, 'basalt', seed=40 + i, sub=1, squash=(1, 1.5, .3), amp=.3, cuts=1, sink=.3, M=T(rnd.uniform(-.04, .04), sg * (y + .05), zt - .075))
        for p in range(3):
            y = PLAT + RUN * (2 * p + 1); z0 = max(FL - RISE * (2 * p + 2) - .5, 0.); z1 = FL - RISE * (2 * p + 1) + .34
            for sx in (-1, 1): box(.36, 2 * RUN - .01, z1 - z0, 'stone_dark', bevel=.04, M=T(sx * 1.41, sg * y, z0), tint=tone())
    # the beam, the chains, the crucible and what it pours
    yb = .3; beam((-1.95, yb, 5.42), (1.95, yb, 5.42), .36, .42, 'bronze', bevel=.04)
    for sx in (-1, 1):
        box(.5, .5, .5, 'bronze', bevel=.04, M=T(sx * 1.72, yb, 5.18))
        for k in range(5): box(.06, .15, .27, 'dark', M=T(sx * .72, yb, 5.2 - .25 * (k + 1)) @ R(90 * (k % 2)))
    Mc = T(0, yb, 3.02) @ R(15, 'X'); s = .8
    lathe([(0, 0), (.5 * s, .05 * s), (.85 * s, .4 * s), (.98 * s, .95 * s), (.9 * s, 1.0 * s), (.84 * s, .95 * s), (.72 * s, .6 * s), (0, .6 * s)], 'bronze', 16, M=Mc)
    for sx in (-1, 1): box(.2, .18, .2, 'bronze', bevel=.03, M=Mc @ T(sx * .84, 0, .78 * s))
    ring_ = [(.76 * s * math.cos(TAU * i / 14), .76 * s * math.sin(TAU * i / 14), .84 * s) for i in range(14)]
    mesh([(0, 0, .84 * s)] + ring_, [(0, 1 + i, 1 + (i + 1) % 14) for i in range(14)], 'glow', 'flat', Mc, 'melt')
    lip = Mc @ Vector((0, -.9 * s, .93 * s)); LAVA.append((0, yb, 3.8, 2.2))
    box(.12, .1, lip.z - FL, 'glow', M=T(lip.x, lip.y - .02, FL + .02))
    # the arch: it springs from the whole tower, passes the crown and stops in the air; a stub is left on the broken side
    arch(1.6, .85, 1.5, n=11, keep=(0, 1, 2, 3, 4, 5, 6, 10), mat='stone_dark', bevel=.045, tintvar=.16, seed=5, M=T(0, 0, 6.45))
    for (x, y, yaw, tilt) in ((-2.9, -2.6, 25, 14), (-1.9, 3.3, -40, -12), (-3.6, 1.7, 80, 9)):      # stones of it lie on the slope
        box(.85, 1.3, .7, 'stone_dark', bevel=.05, taper=.85, M=T(x, y, max(mound_z(x, y) - .05, .2)) @ R(yaw) @ R(tilt, 'X'), tint=tone())

def columns(rnd):
    """Clusters of basalt columns round the foot of the mound."""
    for a0, n in ((20, 6), (75, 4), (135, 7), (168, 5), (222, 6), (285, 4), (318, 7)):
        for i in range(n):
            a = math.radians(a0 + rnd.uniform(-9, 9)); r = rnd.uniform(3.55, 4.38); x, y = r * math.cos(a), r * math.sin(a)
            rr = rnd.uniform(.24, .36); h = rnd.uniform(.7, 2.5) * (1.25 if i == 0 else 1); z0 = max(mound_z(x, y) - .35, .06); h += mound_z(x, y) - z0
            lathe([(0, 0), (rr, 0), (rr, h), (rr * .55, h + rr * .12), (0, h + rr * .12)], 'basalt', 6, shade='flat', phase=rnd.random(),
                  M=T(x, y, z0) @ R(rnd.uniform(0, 60)) @ R(rnd.uniform(-7, 7), 'X') @ R(rnd.uniform(-7, 7), 'Y'), tint=(rnd.uniform(.85, 1.08),) * 3)

def warm(strength=.5):
    """Paint the warm light of the lava on everything near it (the game's glow gives no light of its own)."""
    src = np.array(LAVA)
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or not o.data.materials or o.data.materials[0].name == 'glow': continue
        co = get_co(o) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        d = np.linalg.norm(co[:, None, :] - src[None, :, :3], axis=2); w = np.clip(1 - d / src[None, :, 3], 0, 1) ** 2
        w = np.clip(w.max(1) + .35 * w.sum(1), 0, 1) * strength
        set_tint(o, np.stack([1 + 1.1 * w, 1 + .28 * w, 1 - .45 * w], 1))

def lm_cinderreach():
    rnd = begin('lm-cinderreach')
    palette('stone_dark', '#4a454d'); palette('basalt', '#39353c'); palette('glow', '#ff8a3c', emit='#ff5a1c', strength=5.5)
    recipe('basalt', edge=.42, mottle=.10); recipe('stone_dark', edge=.34)
    mound(rnd); tower(2.6, True, rnd); tower(-2.6, False, rnd); gate(rnd); columns(rnd)
    bpy.context.view_layer.update(); warm()
    return finish()

if __name__ == '__main__': run({'lm-cinderreach': lm_cinderreach})
