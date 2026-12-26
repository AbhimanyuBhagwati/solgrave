"""Province tiles and the Sunwell (flat, top-down; the game's fallback board).
blender -b -P terrain.py -- [name,name|all] [samples] [pixels] [folder under assets/, default board]
The tilted 3D board is made by board3d.py, which borrows the designs, materials and props from here.
Low warm sun always comes from the upper left of the picture; shadows fall to the lower right."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

N = 1500; W = 13.5            # grid points and world width (the picture shows 10 units)
rgb = lambda h: np.array(lin(h))

def tmat(rough=.8, coat=0., bump=.4, bscale=9, ember=None, spec=.5):
    """Vertex-painted ground: col (colour), rgh (roughness multiplier), emi (glow)."""
    n = Nodes('ground')
    v = n.noise(bscale, 7, .6, n.pos())
    c = n.mix(n.math('MULTIPLY', v, .55), n.acol('col'), (0.0, 0.0, 0.0))
    ins = {'Base Color': c, 'Roughness': n.math('MULTIPLY', n.attr('rgh'), rough), 'Coat Weight': coat, 'Coat Roughness': .08,
           'Specular IOR Level': spec, 'Normal': n.bump(n.noise(bscale * 2.5, 8, .65, n.pos()), bump, .05)}
    if ember:
        e = n.attr('emi'); ins['Emission Color'] = n.ramp(e, ember); ins['Emission Strength'] = n.math('MULTIPLY', n.math('POWER', e, 1.6), 9)
    return n.finish(n('BsdfPrincipled', ins))

def sky(amount):
    """Patchy overhead sky so glossy ground has something to reflect."""
    t = bpy.context.scene.world.node_tree; bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
    no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 3.5; co = t.nodes.new('ShaderNodeTexCoord'); t.links.new(co.outputs['Generated'], no.inputs[0])
    ra = t.nodes.new('ShaderNodeValToRGB'); t.links.new(no.outputs[0], ra.inputs[0]); e = ra.color_ramp.elements; c = bg.inputs[0].default_value[:3]
    e[0].position = .40; e[0].color = (*[x * (1 - amount) for x in c], 1); e[1].position = .62; e[1].color = (*[x * (1 + 2 * amount) for x in c], 1)
    t.links.new(ra.outputs[0], bg.inputs[0])

class Ground:
    def __init__(s, X, Y, Z): s.X, s.Y, s.Z = X, Y, Z
    def at(s, x, y):
        k = (N - 1) / W; return float(s.Z[int(np.clip((y + W / 2) * k, 0, N - 1)), int(np.clip((x + W / 2) * k, 0, N - 1))])

def setup(samples, px, sunpow=5.5, elev=27, amb=(.10, .10, .20), ambs=1.1, tilt=24, suncol=(1, .74, .46)):
    reset(px, px, samples, amb, ambs)
    t = math.radians(tilt); camera((0, -40 * math.sin(t), 40 * math.cos(t)), (0, 0, 0), ortho=10)
    e = math.radians(elev); a = math.radians(-40)             # heading of the light: toward lower right
    sun((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), -math.sin(e)), sunpow, suncol, .03)
    return grid(W, N)

def scatter(n, seed, rmin, ok=lambda x, y: True, half=6.3):
    rnd = random.Random(seed); out = []; tries = 0
    while len(out) < n and tries < n * 60:
        tries += 1; x, y = rnd.uniform(-half, half), rnd.uniform(-half, half)
        if ok(x, y) and all((x - a) ** 2 + (y - b) ** 2 > rmin ** 2 for a, b in out): out.append((x, y))
    return out

def glasswaste(sm, px):
    X, Y = setup(sm, px, 5.2, 24, (.20, .24, .32), 1.5); sky(.9)
    wx, wy = X + .35 * fbm(X * .5, Y * .5, 4, 3), Y + .35 * fbm(X * .5, Y * .5, 4, 9)
    e, _, cid = voronoi(wx * .62, wy * .62, 5); e2, _, c2 = voronoi(wx * 1.9 + 7, wy * 1.9, 21)
    tilt = np.cos(cid * TAU) * (X - np.round(X)) * .0
    up = smooth(.3, .9, fbm(X * .28, Y * .28, 3, 40) + .45 + cid * .5)      # which plates have heaved
    slope = (np.cos(cid * 40) * wx + np.sin(cid * 40) * wy) % 1.6 / 1.6
    Z = .18 * fbm(X * .22, Y * .22, 4, 1) + (.08 + .24 * cid * up) * smooth(0, .035, e) + .34 * (.35 + up) * slope * smooth(0, .06, e)
    Z = Z - .06 * (1 - smooth(0, .035, e2)) * smooth(.25, .75, c2) + tilt + .012 * fbm(X * 3, Y * 3, 4, 2)
    crack = 1 - smooth(0, .034, e); hair = (1 - smooth(0, .03, e2)) * smooth(.25, .75, c2)
    band = fbm(wx * .8 + cid * 9, wy * 2.2, 5, 33)
    col = cmix(smooth(-.5, .6, band), rgb('#4c5a6a'), rgb('#9fb0ba')); col = cmix(cid * .45, col, rgb('#66708a'))
    col = cmix(hair * .7, col, rgb('#c9dfe8')); col = cmix(crack * .92, col, rgb('#0a0e1c'))
    m = tmat(1, .7, .07, 3, [(0, (0, 0, 0)), (1, (.10, .42, .62))])
    terrain(X, Y, Z, m, {'rgh': np.clip(.20 + .25 * fbm(X * 2, Y * 2, 4, 8) + crack * .5, .08, 1), 'emi': crack * smooth(.05, .5, fbm(X * .35, Y * .35, 3, 71)) * .34}, {'col': col})
    G = Ground(X, Y, Z); rnd = random.Random(3)
    g = crystal_mat('shard', lin('#8fc3d8'), .16)
    for x, y in scatter(11, 8, 1.5):
        for i in range(rnd.randint(4, 8)):
            q = rnd.uniform(0, .34); a = rnd.uniform(0, TAU); px_, py_ = x + q * math.cos(a), y + q * math.sin(a)
            crystal(rnd.uniform(.35, 1.0) * (1.25 - q), rnd.uniform(.06, .12), g, 5, .1, aim((px_, py_, G.at(px_, py_)), (math.cos(a) * q * 1.6 + .1, math.sin(a) * q * 1.6, 1)), i)
    return dict(exposure=1.0, glowing=.45, vig=.55)

def cinderreach(sm, px):
    X, Y = setup(sm, px, 6.5, 27, (.15, .11, .16), 1.0)
    wx, wy = X + .8 * fbm(X * .45, Y * .45, 5, 3), Y + .8 * fbm(X * .45, Y * .45, 5, 19)
    e, _, cid = voronoi(wx * .42, wy * .42, 14); e2, _, _ = voronoi(wx * 1.25, wy * 1.25, 4)
    r = fbm(X * .5, Y * .5, 7, 5, .45, True)
    Z = .55 * r + .35 * cid + .10 * fbm(X * 3, Y * 3, 5, 6, .5, True)
    d = np.zeros_like(X)                                          # cones with lit craters
    for cx, cy, R0, h in ((-2.1, 1.9, 1.7, 1.25), (2.6, -1.7, 1.35, .95), (2.9, 3.3, .9, .6)):
        q = np.hypot(X - cx, Y - cy) * (1 + .12 * fbm(np.arctan2(Y - cy, X - cx) * 2.2, Z * 0 + cx, 3, 8))
        cone = h * np.clip(1 - q / R0, 0, 1) ** .9; rim = h * .70
        flut = .07 * np.cos(np.arctan2(Y - cy, X - cx) * 17 + fbm(X * 2, Y * 2, 3, 2) * 3) * smooth(0, .4, cone) * smooth(0, .3, q / R0)
        pit = smooth(.30 * R0, .20 * R0, q)
        Z = np.maximum(Z * smooth(.2 * R0, 1.2 * R0, q) + cone + flut, Z * .2) * (1 - pit) + pit * (rim * .62); d = np.maximum(d, pit)
    hot = smooth(-.12, .50, fbm(X * .3 + 5, Y * .3, 3, 50))
    fis = (1 - smooth(.0, .055, e)) * hot; fine = (1 - smooth(0, .035, e2)) * smooth(.45, .85, hot) * .55
    glowm = np.clip(np.maximum(np.maximum(fis, fine) * (1 - d), d * (.72 + .5 * fbm(X * 4, Y * 4, 4, 9))), 0, 1)
    heat = np.clip((1 - smooth(0, .24, e)) * hot, 0, 1)
    Z = Z - .30 * (1 - smooth(0, .10, e)) - .07 * fine
    col = cmix(smooth(-.2, .8, r), rgb('#2a262e'), rgb('#6a6068')); col = cmix(heat * .5, col, rgb('#5a2413'))
    m = tmat(.72, 0, .8, 7, [(0, (0, 0, 0)), (.25, (.55, .02, .003)), (.6, (1, .13, .012)), (1, (1, .36, .06))])
    next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].links[0].from_node.inputs[1].default_value = 3.6
    terrain(X, Y, Z, m, {'rgh': X * 0 + 1, 'emi': glowm}, {'col': col})
    rnd = random.Random(2); s = stone('clinker', (.035, .03, .036), .6); G = Ground(X, Y, Z)
    for i, (x, y) in enumerate(scatter(90, 12, .35)): r0 = rnd.uniform(.04, .13); ico(r0, s, 1, (x, y, G.at(x, y) + r0 * .3), jitter=.3, seed=i)
    return dict(exposure=1.05, glowing=.5, thresh=1.4, vig=.55)

def tree(seed, bark, leaf, leaf2):
    """Pale wind-thinned tree: visible limbs under an open cloud of small faceted leaf clumps."""
    rnd = random.Random(seed); h = rnd.uniform(.40, .52)
    tube([(0, 0, -.1), (rnd.uniform(-.04, .04), 0, h * .5), (0, 0, h)], [.06, .04, .03], bark, 6)
    for i in range(7):
        a = TAU * i / 7 + rnd.uniform(-.3, .3); q = rnd.uniform(.24, .34); z = h + rnd.uniform(.05, .20)
        p = (q * math.cos(a), q * math.sin(a), z); tube([(0, 0, h * .65), (p[0] * .5, p[1] * .5, h * .98), p], [.028, .020, .008], bark, 5)
        for k in range(8):
            w = (p[0] * rnd.uniform(.45, 1.1) + rnd.uniform(-.08, .08), p[1] * rnd.uniform(.45, 1.1) + rnd.uniform(-.08, .08), z + rnd.uniform(-.05, .17))
            ico(rnd.uniform(.030, .070), leaf if k % 3 else leaf2, 1, w, scale=(1, 1, .7), jitter=.25, seed=seed * 99 + i * 9 + k)

def orchards(sm, px):
    X, Y = setup(sm, px, 6.2, 30, (.14, .15, .22), 1.4)
    path = Y - (.9 * np.sin(X * .55 + .6) - .25)
    bend = lambda x, y: y + .35 * math.sin(x * .5) if not isinstance(x, np.ndarray) else y + .35 * np.sin(x * .5)
    hill = .55 * fbm(X * .2, Y * .2, 4, 6)
    fur = np.cos(bend(X, Y) * TAU / .30)
    pm = 1 - smooth(.18, .34, np.abs(path) + .08 * fbm(X * 2, Y * 2, 4, 3))
    f = fbm(X * .8, Y * .8, 6, 11)
    Z = hill + .028 * fur * (1 - pm) * smooth(-.4, .2, f) + .05 * fbm(X * 2.5, Y * 2.5, 5, 12) - .07 * pm
    col = cmix(smooth(-.5, .5, f), rgb('#43452a'), rgb('#7a784c')); col = cmix(smooth(.15, .6, fbm(X * .5 + 9, Y * .5, 5, 60)) * .7, col, rgb('#8b8160'))
    col = cmix(np.clip(-fur, 0, 1) * .35 * (1 - pm), col, rgb('#26261a')); col = cmix(pm * .85, col, rgb('#9b8c6c'))
    terrain(X, Y, Z, tmat(.95, 0, .6, 10, spec=.2), {'rgh': X * 0 + 1}, {'col': col})
    G = Ground(X, Y, Z); rnd = random.Random(5)
    bark = stone('bark', (.30, .27, .24), .8); leaf = stone('leaf', (.46, .47, .38), .75, 1.4, 9, .3); leaf2 = stone('leaf2', (.30, .33, .24), .8, 1.4, 9, .3)
    spots = []
    for j in range(-8, 9):
        for i in range(-9, 10):
            x = i * .82 + (j % 2) * .41 + rnd.uniform(-.07, .07); y0 = j * .90; y = y0 - .35 * math.sin(x * .5) + rnd.uniform(-.05, .05)
            if abs(y - (.9 * math.sin(x * .55 + .6) - .25)) < .62 or rnd.random() < .10 or math.hypot(x - 2.6, y + 2.4) < 1.05: continue
            if max(abs(x), abs(y)) < 6.4: spots.append((x, y))
    for v in range(4):
        with Group() as g: tree(v + 1, bark, leaf, leaf2)
        instances(g.objs, [T(x, y, G.at(x, y)) @ R(rnd.uniform(0, 360), 'Z') @ S(rnd.uniform(.95, 1.25)) for x, y in spots[v::4]])
    st = stone('shrine', (.22, .20, .18), .7)                          # little round shrine in the clearing
    z = G.at(2.6, -2.4); lathe([(.62, -.1), (.62, .06), (.50, .06), (.50, .12), (.01, .12)], st, 24, M=T(2.6, -2.4, z))
    for i in range(6): a = TAU * i / 6; lathe([(.07, 0), (.055, .42), (.08, .46)], st, 8, M=T(2.6 + .42 * math.cos(a), -2.4 + .42 * math.sin(a), z + .06))
    ico(.10, glow('ember', (1, .62, .22), 9), 1, (2.6, -2.4, z + .25)); point((2.6, -2.4, z + .45), 14, (1, .6, .25), .1)
    return dict(exposure=1.0, glowing=.45, vig=.5)

def hollowmere(sm, px):
    X, Y = setup(sm, px, 5.0, 25, (.09, .17, .22), 1.4)
    f = fbm(X * .42 + 3.3, Y * .42 + 1.7, 7, 23, .5); shore = smooth(4.2, 6.6, np.hypot(X, Y) + .9 * fbm(X * .5, Y * .5, 4, 8))
    H = f * 1.5 - .42 + .75 * shore
    Z = np.where(H > 0, .75 * (1 - np.exp(-H * 1.5)), H) + .05 * fbm(X * 3, Y * 3, 5, 4) * smooth(-.05, .2, H)
    g = smooth(.02, .35, H + .1 * fbm(X * 3, Y * 3, 4, 77))
    col = cmix(g, rgb('#6b5f42'), rgb('#3f5a3c')); col = cmix(smooth(.35, .8, H) * .8, col, rgb('#7d8a5a'))
    terrain(X, Y, Z, tmat(.9, 0, .7, 9, spec=.25), {'rgh': X * 0 + 1}, {'col': col})
    ring = np.zeros_like(X)
    for cx, cy, k in ((-1.2, -.6, 1), (2.0, 1.4, .8), (.6, -3.1, .7), (-3.0, 2.5, .6)):
        q = np.hypot(X - cx, Y - cy); ring += k * np.sin(q * 17) * np.exp(-q * 1.05) * smooth(0, .15, q)
    near = np.sin(np.clip(-H, 0, 1) * 85) * np.exp(-np.clip(-H, 0, 1) * 9)      # wavelets echoing the shore
    wz = .017 * ring + .007 * near + .020 * fbm(X * 1.7, Y * 3.2, 5, 91)
    dep = smooth(0, .55, -H); wc = cmix(dep, rgb('#2f7f78'), rgb('#07303a'))
    wc = cmix(np.clip(1 - np.abs(H + .012) / .035, 0, 1) * .5, wc, rgb('#b6d6c8'))
    terrain(X, Y, wz, tmat(1, .5, .04, 3), {'rgh': X * 0 + .16}, {'col': wc})
    G = Ground(X, Y, Z); rnd = random.Random(6); reed = paint('reed', lin('#a7a468'), .8, 0, -.1, .5, .5); hh = Ground(X, Y, H)
    for x, y in scatter(150, 31, .22, lambda x, y: -.10 < hh.at(x, y) < .05):
        for i in range(6):
            a = rnd.uniform(0, TAU); q = rnd.uniform(0, .09); l = rnd.uniform(.22, .42)
            tube([(x + q * math.cos(a), y + q * math.sin(a), -.05), (x + q * 2 * math.cos(a), y + q * 2 * math.sin(a), l)], [.013, .003], reed, 4)
    pad = paint('pad', lin('#5f8f5a'), .5, 0, -1, 0, .8)
    for i, (x, y) in enumerate(scatter(60, 77, .22, lambda x, y: -.34 < hh.at(x, y) < -.10)):
        r = rnd.uniform(.07, .14); mesh('pad', [(0, 0, 0)] + [(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(.35, TAU, 12)], [(0, k, k + 1) for k in range(1, 12)], pad, M=T(x, y, .045) @ R(rnd.uniform(0, 360), 'Z'))
    wood = stone('dead', (.14, .12, .11), .8)
    for i, (x, y) in enumerate(scatter(9, 5, 1.3, lambda x, y: .10 < hh.at(x, y))):
        z = G.at(x, y); tube([(x, y, z - .1), (x + .05, y, z + .4), (x - .04, y + .05, z + .8)], [.07, .045, .01], wood, 6)
        for k in range(5): a = TAU * k / 5 + i; tube([(x + .03, y, z + .3 + k * .08), (x + .25 * math.cos(a), y + .25 * math.sin(a), z + .55 + k * .09)], [.03, .006], wood, 5)
    lamp = glow('wisp', (.35, 1, .75), 7)
    for x, y in scatter(7, 15, 1.8, lambda x, y: hh.at(x, y) < -.12, 4.5): ico(.045, lamp, 1, (x, y, .28)); point((x, y, .28), 3.5, (.35, 1, .75), .05)
    return dict(exposure=1.05, glowing=.5, vig=.5)

def spires(sm, px):
    X, Y = setup(sm, px, 6.4, 24, (.15, .14, .22), 1.2)
    f = fbm(X * .24, Y * .24, 3, 44) + .05 * fbm(X * 1.6, Y * 1.6, 4, 45); st = (f * 1.1 + .6) * 6; t = np.floor(st) + smooth(.62, .95, st % 1)   # terraces
    r = fbm(X * .9, Y * .9, 5, 5, .42, True)
    Z = t * .17 + .05 * r + .010 * fbm(X * 5, Y * 5, 4, 7)
    edge = smooth(.55, .75, st % 1) * (1 - smooth(.90, 1, st % 1))
    col = cmix(smooth(-.2, .8, r), rgb('#474456'), rgb('#726e80')); col = cmix(edge * .6, col, rgb('#292338')); col = cmix(smooth(.1, .5, fbm(X * .6, Y * .6, 4, 90)) * .35, col, rgb('#8d7484'))
    terrain(X, Y, Z, tmat(.85, 0, .35, 6, spec=.3), {'rgh': X * 0 + 1}, {'col': col})
    G = Ground(X, Y, Z); rnd = random.Random(9); s = stone('needle', (.44, .41, .52), .45, 1.5, 5, .3); s2 = stone('needle2', (.22, .18, .31), .45, 1.7, 5, .3)
    tip = glow('tip', (1, .70, .32), 8); k = 0
    for ci, (x, y) in enumerate(scatter(26, 23, 1.5)):
        big = rnd.uniform(1.7, 2.7) if ci % 4 else 3.3
        for i in range(rnd.randint(7, 12)):
            q = 0 if i == 0 else rnd.uniform(.22, .62); a = rnd.uniform(0, TAU); h = big * (1 if i == 0 else rnd.uniform(.25, .7)); r0 = .075 + h * .042
            px_, py_ = x + q * math.cos(a), y + q * math.sin(a); z = G.at(px_, py_)
            lathe([(r0 * 1.25, -.2), (r0, .12 * h), (r0 * .72, .42 * h), (r0 * .60, .45 * h), (r0 * .34, .82 * h), (.006, h)], s if i % 2 == 0 else s2, rnd.choice((5, 6, 7)),
                  M=T(px_, py_, z) @ (R(0, 'X') if i == 0 else R(rnd.uniform(-4, 4), 'X') @ R(rnd.uniform(-4, 4), 'Y')) @ R(rnd.uniform(0, 90), 'Z')); k += 1
            if i == 0 and ci % 4 == 0:                                  # a vigil lamp burns on the tallest
                torus(r0 * .80, .025, metal(), T(px_, py_, z + .45 * h)); ico(.055, tip, 1, (px_, py_, z + h)); point((px_, py_ - .1, z + h + .05), 6, (1, .65, .3), .05)
    for i, (x, y) in enumerate(scatter(110, 3, .3)): r0 = rnd.uniform(.03, .11); ico(r0, s2, 1, (x, y, G.at(x, y) + r0 * .3), jitter=.3, seed=i)
    return dict(exposure=1.1, glowing=.45, vig=.5)

def saltgrave(sm, px):
    X, Y = setup(sm, px, 4.6, 24, (.22, .22, .32), 1.2)
    wx, wy = X + .16 * fbm(X * 1.2, Y * 1.2, 4, 3), Y + .16 * fbm(X * 1.2, Y * 1.2, 4, 9)
    e, f1, cid = voronoi(wx * 1.05, wy * 1.05, 8); e2, _, _ = voronoi(wx * 3.2, wy * 3.2, 31)
    rim = np.exp(-((e - .075) / .045) ** 2); crack = 1 - smooth(.0, .022, e)
    fine = (1 - smooth(0, .035, e2)) * smooth(0, .4, fbm(X * .5, Y * .5, 3, 65))
    Z = .22 * fbm(X * .22, Y * .22, 4, 6) + .085 * rim - .07 * crack - .02 * fine + .05 * cid + .018 * fbm(X * 4, Y * 4, 6, 7)
    col = cmix(smooth(-.5, .5, fbm(X * .7, Y * .7, 6, 12)), rgb('#d6cebf'), rgb('#f3eee4')); col = cmix(rim * .6, col, rgb('#f6f0e4')); col = cmix(crack * .85, col, rgb('#6b5b56')); col = cmix(fine * .4, col, rgb('#8a7a6c'))
    col = cmix(smooth(.2, .55, fbm(X * .33 + 4, Y * .33, 4, 70)) * .45, col, rgb('#9a93a8'))
    terrain(X, Y, Z, tmat(.8, 0, .45, 9, spec=.4), {'rgh': X * 0 + 1}, {'col': col})
    G = Ground(X, Y, Z); rnd = random.Random(12); s = stone('menhir', (.10, .09, .115), .75, 2.2, 5, .6)
    P = [(1.9 * math.cos(a) - .9, 1.9 * math.sin(a) + .7) for a in np.linspace(.3, TAU + .1, 10)[:-1]]
    P += [(2.9, -2.9), (3.5, -2.2), (2.3, -3.5), (3.6, 2.9), (-4.0, -3.0), (-3.3, -3.6), (3.9, .2), (-4.2, 3.9), (.2, 4.4)]
    for i, (x, y) in enumerate(P):
        h = rnd.uniform(.75, 1.35); w = rnd.uniform(.20, .30); d = w * .55; v = []
        for z, q in ((-.4, 1.1), (h * .5, 1.0), (h * .88, .82), (h, .45)):
            v += [(sx * w * q + rnd.uniform(-.03, .03), sy * d * q + rnd.uniform(-.03, .03), z + rnd.uniform(-.05, .05)) for sx, sy in ((-1, -1), (0, -1.3), (1, -1), (1, 1), (0, 1.3), (-1, 1))]
        F = [(j * 6 + k, j * 6 + (k + 1) % 6, j * 6 + 6 + (k + 1) % 6, j * 6 + 6 + k) for j in range(3) for k in range(6)] + [tuple(range(18, 24))]
        a = math.degrees(math.atan2(y - .7, x + .9)) + 90 if i < 9 else rnd.uniform(0, 180)
        bevel(mesh('menhir', v, F, s, M=T(x, y, G.at(x, y)) @ R(rnd.uniform(-22, 22), 'X') @ R(rnd.uniform(-20, 20), 'Y') @ R(a, 'Z')), .03, 2)
        q = np.linspace(0, TAU, 9)[:-1]                                  # drifted salt at the foot
        lathe([(w * 1.9, -.05), (w * 1.5, .015), (w * .9, .06)], tmatsalt(), 14, M=T(x, y, G.at(x, y)), smooth=True)
    for i, (x, y) in enumerate(scatter(50, 4, .4)): r0 = rnd.uniform(.03, .08); ico(r0, s, 1, (x, y, G.at(x, y)), jitter=.3, seed=i)
    return dict(exposure=.95, glowing=.25, vig=.5)

def tmatsalt():
    return bpy.data.materials.get('salt') or stone('salt', (.74, .71, .63), .8, 1.15, 8, .3)

def sunwell(sm, px):
    X, Y = setup(sm, px, 3.0, 28, (.12, .10, .20), .9, tilt=0)
    r = np.hypot(X, Y); a = np.arctan2(Y, X); Z = np.full_like(X, .0); gold = np.zeros_like(X); cut = np.zeros_like(X)
    steps = [(1.62, .30), (2.10, .42), (2.75, .56), (3.40, .72), (4.15, .90), (4.62, .82), (4.93, -.5)]   # outer edge of pool, then terraces
    Z = np.where(r < 1.62, -.25, Z)
    for i in range(len(steps) - 1): Z = np.where(r >= steps[i][0], steps[i][1], Z)
    Z = np.where(r > 4.93, -.6, Z)
    def ringc(r0, w): return smooth(w, w * .6, np.abs(r - r0))
    def seg(n, w, lo, hi, off=0.):
        d = np.abs((a / TAU * n + off) % 1 - .5) / n * TAU * r; return smooth(w, w * .5, d) * (r > lo) * (r < hi)
    for n, lo, hi, o in ((12, 1.62, 2.10, 0), (24, 2.10, 2.75, .5), (18, 2.75, 3.40, 0), (36, 3.40, 4.15, .5), (48, 4.15, 4.62, 0)): cut = np.maximum(cut, seg(n, .022, lo, hi, o))
    # carved sun-rays on the third step, crescents and dots on the broad one
    tri = np.abs((a / TAU * 36) % 1 - .5) * 2; ray = smooth(.05, -.05, tri - (1 - (r - 2.86) / .43)) * (r > 2.86) * (r < 3.29)
    k = 18; b = (np.floor(a / TAU * k) + .5) / k * TAU; cx, cy = 3.77 * np.cos(b), 3.77 * np.sin(b); q = np.hypot(X - cx, Y - cy); q2 = np.hypot(X - cx * 1.028, Y - cy * 1.028)
    odd = np.floor(a / TAU * k) % 2 == 0
    moon = np.where(odd, smooth(.23, .215, q) * smooth(.165, .18, q2), np.maximum(smooth(.10, .085, q), ringrel(q, .19, .022)))
    glyph = np.maximum(ray, moon); Z = Z - .06 * glyph - .07 * cut
    gold = np.maximum.reduce([ringc(1.70, .045), ringc(2.68, .030), ringc(3.33, .022), ringc(4.09, .026), ringc(4.72, .05), moon * .95])
    Z = Z + .03 * np.maximum.reduce([ringc(1.70, .05), ringc(4.72, .055)])
    wear = fbm(X * 1.4, Y * 1.4, 7, 9); Z = Z + .018 * wear * (r > 1.62) - .05 * smooth(.32, .6, fbm(X * .9, Y * .9, 6, 88))
    col = cmix(smooth(-.5, .5, wear), rgb('#322d3a'), rgb('#5d5561')); col = cmix(np.maximum(cut, ray) * .8, col, rgb('#120f18')); col = cmix(gold, col, rgb('#f0bb5c'))
    # molten light: spiral convection
    ang = a + 1.6 * np.log(np.maximum(r, .05)); sw = fbm(np.cos(ang) * 2.2 + r * 1.2, np.sin(ang) * 2.2, 6, 17); e, _, _ = voronoi(X * 2.1 + sw * .9, Y * 2.1 + sw * .9, 6)
    mol = np.clip(.42 + .70 * sw + .34 * (1 - smooth(0, .16, e)) + .55 * np.exp(-(r / .75) ** 2), .12, 1) * smooth(1.63, 1.58, r)
    col = np.where((r > 4.93)[..., None], rgb('#0b0912'), col)
    n = tmat(.62, 0, .35, 8, [(0, (0, 0, 0)), (.15, (.65, .10, .01)), (.5, (1, .33, .03)), (1, (1, .66, .20))])
    nt = n.node_tree; pr = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'gol'; nt.links.new(at.outputs['Fac'], pr.inputs['Metallic'])
    mu = pr.inputs['Emission Strength'].links[0].from_node; mu.inputs[1].default_value = 1.9
    terrain(X, Y, Z, n, {'rgh': 1 - .45 * gold, 'emi': mol, 'gol': gold * .85}, {'col': col})
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: o.data.energy = 4.2
    point((0, 0, 1.5), 330, (1, .60, .24), .9)
    return dict(exposure=1.05, glowing=.45, thresh=1.3, vig=.35)

def ringrel(q, r0, w): return smooth(w, w * .5, np.abs(q - r0))

ALL = ['glasswaste', 'cinderreach', 'orchards', 'hollowmere', 'spires', 'saltgrave', 'sunwell']
if __name__ == '__main__':            # board3d.py imports this file for its materials and props
    a = args() + ['all', '96', '1024', 'board'][len(args()):]   # 4th: folder under assets/ (use another one to try things out)
    for t in ALL if a[0] == 'all' else a[0].split(','):
        kw = globals()[t](int(a[1]), int(a[2])); finish(f'{a[3]}/{t}.jpg', render(), **kw)
