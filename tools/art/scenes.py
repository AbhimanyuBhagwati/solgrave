"""Table, card art, card back and title. blender -b -P scenes.py -- [name,name|all] [samples] [scale%]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

A = args() + ['all', '128', '100'][len(args()):]
SM, SC = int(A[1]), int(A[2]) / 100
rgb = lambda h: np.array(lin(h))
RED, GREEN, BLUE, VIO = lin('#ff4a22'), lin('#7fc46a'), lin('#4f86ff'), lin('#b04dff')

# ---------------------------------------------------------------- shared set pieces
def ground(col, col2=None, r=9, rel=.10, seed=1, fade=(3.2, 7.5), dip=None, rough=.85):
    """Rocky floor that dissolves into the backdrop with distance."""
    X, Y = grid(2 * r, 700); q = np.hypot(X, Y)
    Z = rel * fbm(X * .9, Y * .9, 7, seed, .5, True) + rel * 1.4 * fbm(X * .35, Y * .35, 4, seed + 5) - rel * .5
    if dip: Z = dip(X, Y, Z)
    col2 = col2 if col2 is not None else [c * 2.4 for c in col]
    c = cmix(smooth(-.3, .7, fbm(X * 1.1, Y * 1.1, 7, seed + 9)), col, col2)
    n = Nodes('floor')
    b = n('BsdfPrincipled', {'Base Color': n.acol('col'), 'Roughness': rough, 'Normal': n.bump(n.noise(16, 8, .65, n.pos()), .5, .03)})
    n.finish(n('MixShader', {0: n.attr('a'), 1: n('BsdfTransparent'), 2: b}))
    terrain(X, Y, Z, n.m, {'a': 1 - smooth(*fade, q)}, {'col': c})
    k = 699 / (2 * r); return lambda x, y: float(Z[int((y + r) * k), int((x + r) * k)])

def backdrop(w, h, col, cx=.5, cy=.5, power=.5, size=.8, seed=1, smoke=.6, base=INK):
    r, a, x, y = radial(w, h, cx, cy)
    f = fbm(x * 1.3 + .4 * fbm(x * 2, y * 2, 4, seed + 3), y * 1.7, 6, seed)
    g = np.exp(-(r / size) ** 1.5) * power * (1 + smoke * 1.6 * f)
    return np.maximum(np.array(base) * .8 + g[..., None] * np.array(col), 0), r, a, x, y

def flame(h, w, mat, M, seed=0, seg=20):
    rnd = random.Random(seed); p1, p2 = rnd.uniform(0, TAU), rnd.uniform(0, TAU)
    prof = []
    for t in np.linspace(0, 1, 26): prof.append((max(.002, w * (math.sin(math.pi * min(1, t * 1.0) ** .55) ** 1.15) * (1 - t * .25)), t * h))
    def warp(x, y, z, t): return (x + .55 * w * t * math.sin(t * 5.2 + p1), y + .4 * w * t * math.sin(t * 4.4 + p2), z)
    return lathe(prof, mat, seg, fold=(.10, 5, p1), warp=warp, smooth=True, cap=False, M=M)

def fire(at, h, w, mat, n=9, seed=1, core=None):
    rnd = random.Random(seed)
    for i in range(n):
        a = TAU * i / n + rnd.uniform(-.3, .3); q = 0 if i == 0 else w * rnd.uniform(.35, .75)
        flame(h * (1 if i == 0 else rnd.uniform(.38, .75)), w * (.62 if i == 0 else rnd.uniform(.26, .42)), mat, T(at[0] + q * math.cos(a), at[1] + q * math.sin(a), at[2]) @ R(rnd.uniform(-9, 9), 'Y'), seed * 31 + i)
    if core: flame(h * .55, w * .42, core, T(*at), seed + 77)

def glaive(M, edge, steel, haft, gold, big=1.0):
    with Group() as g:
        tube([(0, 0, -2.2), (0, 0, 1.0)], .042, haft, 10)
        for z in (-2.2, -.9, -.5, .75, .92): lathe([(.058, z), (.068, z + .03), (.058, z + .08)], gold, 14)
        tube([(.049 * math.cos(t), .049 * math.sin(t), -.85 + t * .011) for t in np.linspace(0, 30, 160)], .009, gold, 5)
        t = np.linspace(0, 1, 15)
        e = [(-.06 - .33 * math.sin(min(1, u * 1.15) * math.pi * .62) ** 1.1 + .52 * u ** 2.6, 1.30 * u) for u in t]
        s = [(.065 - .085 * math.sin(u * math.pi * .8) + .20 * u ** 3.4, 1.30 * u) for u in t]; e[-1] = s[-1]
        keen([(x * big, z * big) for x, z in e], [(x * big, z * big) for x, z in s], .10, steel, T(0, 0, .98))
        tube([(x * big, 0, z * big + .98) for x, z in e], [.004 + .011 * math.sin(math.pi * u) for u in t], edge, 6)
        keen([(.05, .10), (.16, .20), (.36, .17)], [(.05, .0), (.18, .06), (.36, .17)], .07, gold, T(0, 0, .98))
    return g.move(M)

def standing(x, y, z, h, w, s, rnd, ang, lean=5):
    v = []
    for zz, q in ((-.3, 1.08), (h * .5, 1.0), (h * .86, .84), (h, .5)):
        v += [(sx * w * q + rnd.uniform(-.03, .03), sy * w * .5 * q + rnd.uniform(-.02, .02), zz + rnd.uniform(-.04, .04)) for sx, sy in ((-1, -1), (0, -1.25), (1, -1), (1, 1), (0, 1.25), (-1, 1))]
    F = [(j * 6 + k, j * 6 + (k + 1) % 6, j * 6 + 6 + (k + 1) % 6, j * 6 + 6 + k) for j in range(3) for k in range(6)] + [tuple(range(18, 24))]
    return bevel(mesh('menhir', v, F, s, M=T(x, y, z) @ R(rnd.uniform(-lean, lean), 'X') @ R(rnd.uniform(-lean, lean), 'Y') @ R(ang, 'Z')), .025, 2)

def card(amb=(.10, .09, .16), s=.5):
    w, h = int(768 * SC), int(512 * SC); reset(w, h, SM, amb, s); return w, h

# ---------------------------------------------------------------- cards
def strike():
    w, h = card()
    camera((0, -7.2, .35), (0, 0, .05), 62)
    st, go, ha = metal('steel', (.74, .72, .78), .22), metal(), stone('haft', (.03, .022, .026), .4, bump=.1)
    ed = glow('edge', (1, .26, .06), 9)
    glaive(T(.10, 0, -.18) @ R(-40, 'Y') @ S(1.02), ed, st, ha, go)
    glaive(T(-.10, -.16, -.18) @ R(40, 'Y') @ R(180, 'Z') @ S(1.02), ed, st, ha, go)
    c = (0, -.25, -.18); ico(.075, glow('hit', (1, .74, .40), 40), 1, c, jitter=.3)
    rnd = random.Random(5); sp = glow('spark', (1, .46, .12), 16)
    for i in range(95):                                                # sparks thrown out along curved paths
        a = rnd.uniform(0, TAU); v = rnd.uniform(.5, 2.0) ** 1.0; q = rnd.uniform(.12, .75); L = rnd.uniform(.05, .16)
        P = lambda t: (c[0] + math.cos(a) * v * t, c[1] - .2 * t, c[2] + math.sin(a) * v * t - .45 * t * t)
        tube([P(q), P(q + L / 2), P(q + L)], [.002, .009 * rnd.uniform(.5, 1.2), .003], sp, 4)
    point((0, -.7, -.15), 60, (1, .45, .16), .15)
    area((-3, -4, 4), (0, 0, .5), 1.6, 260, (1, .82, .66)); area((3.5, 2.5, 2), (0, 0, .3), 1.5, 420, (1, .30, .14)); area((-3.5, 2.5, 1), (0, 0, .3), 1.5, 260, (.65, .45, 1))
    bg, *_ = backdrop(w, h, (.55, .075, .02), .5, .47, .55, .72, 3)
    return dict(bg=bg, exposure=1.0, glowing=.8)

def feint():
    w, h = card()
    camera((0, -6.4, 4.1), (0, .55, .15), 50)
    G = ground((.030, .022, .028), (.085, .06, .062), rel=.09, seed=4, fade=(2.8, 6.8))
    # banner: a long cloth crumpled over the ground, still on its pole
    nx, ny = 150, 260; u, v = np.meshgrid(np.linspace(-.72, .72, nx), np.linspace(0, 1, ny))
    L = 2.7; tail = v * L * (1 - .16 * (1 - np.abs(np.abs(u) / .72)) * smooth(.86, 1, v))       # swallow-tail end
    fold = fbm(u * 2.0 + 3, tail * 1.25, 5, 8); ripple = np.sin(tail * 5.2 + 2.2 * u + 3 * fold)
    X = u * (1 - .10 * v) + .16 * np.sin(tail * 1.6) + .05 * fold; Yb = -tail * .93; Zc = .15 + .10 * ripple * smooth(0, .15, v) + .15 * fold + .02
    au = np.abs(u) / .72; stripe = smooth(.80, .82, au) * smooth(.93, .91, au)
    rr = np.hypot(u, tail - 1.05); sunm = np.maximum(smooth(.34, .325, rr) * smooth(.0, .015, np.hypot(u - .10, tail - .97) - .27), smooth(.022, .012, np.abs(rr - .42)))
    ang = np.arctan2(tail - 1.05, u); sunm = np.maximum(sunm, smooth(.05, 0, np.abs((ang / TAU * 12) % 1 - .5) - .16 * (1 - (rr - .47) / .13)) * (rr > .47) * (rr < .60))
    g = np.maximum(stripe, sunm); col = cmix(g, rgb('#a01c16'), rgb('#e8b04a'))
    n = Nodes('banner'); n.finish(n('BsdfPrincipled', {'Base Color': n.acol('col'), 'Roughness': .7, 'Normal': n.bump(n.noise(60), .12, .01)}))
    with Group() as gr:
        terrain(X, Yb, Zc, n.m, None, {'col': col})
        tube([(-1.25, 0, .16), (1.35, 0, .16)], .045, stone('pole', (.05, .035, .03), .5), 10)
        for s in (-1, 1): crystal(.36, .085, metal(), 6, .3, aim((-1.25 if s < 0 else 1.35, 0, .16), (s, 0, 0)))
    gr.move(T(-.42, .35, .06) @ R(24, 'Z'))
    em = [glow(f'fp{i}', (1, .30 - i * .022, .05), 5.5 * .74 ** i) for i in range(8)]
    for i in range(8):                                                # smouldering footprints walking away
        y = .55 + i * .56; x = .55 + .55 * math.sin(i * .42) + (.17 if i % 2 else -.17); s = 1
        sole = [(.085 * math.cos(t) * (1 + .15 * math.sin(t)), .15 * math.sin(t) + .05) for t in np.linspace(0, TAU, 15)[:-1]]
        heel = [(.062 * math.cos(t), .065 * math.sin(t) - .20) for t in np.linspace(0, TAU, 11)[:-1]]
        for o in (sole, heel): mesh('fp', [(a, b, 0) for a, b in o], [tuple(range(len(o)))], em[i], M=T(x, y, G(x, y) + .035) @ R(-8 if i % 2 else 8, 'Z') @ S(1.15))
        point((x, y, G(x, y) + .22), 4.5 * .78 ** i, (1, .33, .08), .08)
    embers(120, lambda r: ((.55 + r.gauss(0, .55), r.uniform(.2, 4.6), r.uniform(.05, 1.4) ** 1.2), r.uniform(.006, .017)), glow('em', (1, .36, .08), 12), 3)
    area((-3.4, -2.6, 4.2), (0, -.4, 0), 1.2, 430, (1, .80, .62)); area((3.5, 3.8, 2.4), (0, 0, 0), 1.4, 330, (1, .32, .16))
    bg, *_ = backdrop(w, h, (.45, .07, .025), .56, .86, .5, .75, 5)
    return dict(bg=bg, exposure=1.1, glowing=.7)

def martyr():
    w, h = card(); camera((0, -7, 1.25), (0, 0, 1.12), 58)
    G = ground((.030, .022, .024), (.09, .06, .055), rel=.10, seed=7, fade=(2.4, 6.0), dip=lambda X, Y, Z: Z + .28 * np.exp(-(np.hypot(X, Y) / .75) ** 2))
    st, go = metal('steel', (.78, .74, .74), .25), metal()
    prof = [(.255, 0), (.25, .8), (.235, 1.42)]                          # hilt-down greatsword, snapped off
    v = [];
    for a, z in prof: v += [(-a, 0, z), (-a * .35, -.055, z), (a * .35, -.055, z), (a, 0, z), (a * .35, .055, z), (-a * .35, .055, z)]
    k = len(v); v += [(-.235, 0, 1.62), (-.12, -.05, 1.50), (.04, -.05, 1.86), (.232, 0, 1.70), (.04, .05, 1.86), (-.12, .05, 1.50)]
    f = [(j * 6 + i, j * 6 + (i + 1) % 6, j * 6 + 6 + (i + 1) % 6, j * 6 + 6 + i) for j in range(3) for i in range(6)] + [(k + 0, k + 1, k + 5), (k + 1, k + 2, k + 4, k + 5), (k + 2, k + 3, k + 4)]
    M = T(0, 0, .72) @ R(4, 'Y') @ T(0, 0, -.35)
    mesh('blade', v, f, st, M=M)
    plate([(-.022, .12), (.022, .12), (.022, 1.38), (-.022, 1.38)], .125, glow('rune', (1, .42, .10), 6), 0, M)
    plate([(-.70, .0), (-.58, -.12), (.58, -.12), (.70, .0), (.60, .06), (.12, .02), (-.12, .02), (-.60, .06)], .16, go, .02, M)
    lathe([(.13, -.03), (.13, .03)], glow('gem', (1, .20, .08), 5), 6, M=M @ T(0, -.10, -.04) @ R(90, 'X'))
    tube([(0, 0, -.1), (0, 0, -.6)], .06, stone('grip', (.05, .02, .02)), 10)
    for o in bpy.data.objects[-1:]: o.matrix_world = M
    for i, (x, z, r) in enumerate(((.55, .0, 24), (-.75, -.15, -50), (.95, -.5, 80))):    # fallen splinters
        crystal(.42, .075, st, 4, .3, T(x, z - .3, G(x, z - .3) + .05) @ R(r, 'Z') @ R(82, 'X') @ S(1, .4, 1), i)
    torus(1.02, .018, glow('halo', (1, .62, .24), 16), T(0, .55, 1.72) @ R(90, 'X'), 128, 8)
    torus(1.14, .006, glow('halo2', (1, .45, .14), 8), T(0, .55, 1.72) @ R(90, 'X'), 128, 6)
    for i in range(24): a = TAU * i / 24; crystal(.20 if i % 2 else .34, .016, glow('ray', (1, .55, .18), 7) if i == 0 else bpy.data.materials['ray'], 4, .5, aim((1.36 * math.cos(a), .55, 1.72 + 1.36 * math.sin(a)), (math.cos(a), 0, math.sin(a))))
    point((0, 1.0, 1.75), 160, (1, .55, .22), .5); point((0, -.6, .55), 10, (1, .35, .12), .2)
    embers(80, lambda r: ((r.gauss(0, .9), r.uniform(-.8, .5), r.uniform(.1, 2.6)), r.uniform(.005, .013)), glow('em', (1, .45, .12), 12), 8)
    area((-3, -4, 3.4), (0, 0, 1), 1.5, 260, (1, .82, .68)); area((3.2, 1.6, 2.6), (0, 0, 1), 1.2, 260, (1, .40, .2))
    bg, r, a, x, y = backdrop(w, h, (.60, .17, .05), .5, .66, .55, .62, 7)
    ray = np.clip(fbm(np.cos(a) * 5, np.sin(a) * 5, 4, 12) + .15, 0, 1) * np.exp(-r / .7) * smooth(.3, .6, r); bg += ray[..., None] * np.array((1, .42, .12)) * .5
    return dict(bg=bg, exposure=1.0, glowing=.75)

def vow():
    w, h = card(); camera((0, -7.4, 3.0), (0, 0, .62), 56)
    G = ground((.030, .034, .024), (.075, .085, .055), rel=.07, seed=12, fade=(2.6, 6.2))
    rnd = random.Random(3); s = stone('menhir', (.10, .105, .095), .75, 2.0, 5, .6)
    for i in range(9):
        a = TAU * (i + .5) / 9 - math.pi / 2; x, y = 1.72 * math.cos(a), 1.55 * math.sin(a)
        standing(x, y, G(x, y), rnd.uniform(.95, 1.4) * (1 if y > -.6 else .62), rnd.uniform(.20, .27), s, rnd, math.degrees(a) + 90)
    wax = Nodes('wax'); wax.finish(wax('BsdfPrincipled', {'Base Color': (.80, .70, .50), 'Roughness': .45, 'Emission Color': (1, .55, .18), 'Emission Strength': .28}))
    z = G(0, 0); lathe([(.44, -.05), (.44, .05), (.36, .08), (.34, .14), (.01, .14)], stone('dais', (.09, .09, .08), .6), 24, M=T(0, 0, z))
    torus(.40, .014, metal(), T(0, 0, z + .062), 64, 6)
    lathe([(.17, .14), (.145, .20), (.135, .70), (.15, .78), (.13, .80), (.09, .765), (.01, .76)], wax.m, 28, fold=(.05, 7), M=T(0, 0, z), smooth=True)
    for a, l in ((.3, .22), (1.7, .34), (3.0, .16), (4.4, .30), (5.4, .2)): tube([(.135 * math.cos(a), .135 * math.sin(a), z + .79), (.158 * math.cos(a), .158 * math.sin(a), z + .72), (.15 * math.cos(a), .15 * math.sin(a), z + .78 - l)], [.02, .026, .034], wax.m, 8, True)
    tube([(0, 0, z + .75), (.01, 0, z + .90)], .012, stone('wick', (.01, .01, .01)), 5)
    flame(.62, .135, flame_mat('fl', (1, .86, .46), (1, .56, .12), (.55, .60, .08), z + .84, z + 1.46, 11), T(0, 0, z + .84), 4)
    point((0, -.02, z + 1.12), 95, (1, .66, .26), .10); point((0, 0, z + 2.0), 22, (.45, 1, .35), .5)
    embers(60, lambda r: ((r.gauss(0, 1.0), r.gauss(0, .8), r.uniform(.4, 2.5)), r.uniform(.005, .011)), glow('mote', (.62, 1, .30), 9), 2)
    area((3.4, 3.4, 3.0), (0, 0, .5), 1.5, 260, (.45, 1, .42)); area((-3.4, 3.0, 2.6), (0, 0, .5), 1.4, 170, (.45, .85, .6)); area((-2, -5, 3), (0, 0, .4), 2, 45, (.9, .95, .8))
    bg, *_ = backdrop(w, h, (.10, .20, .045), .5, .66, .55, .75, 9)
    return dict(bg=bg, exposure=1.1, glowing=.75)

def bowl(M, scale, mat, trim, legs=3):
    with Group() as g:
        lathe([(.12, 0), (.34, .08), (.60, .28), (.74, .52), (.80, .56), (.80, .62), (.72, .62), (.66, .52), (.50, .34), (.01, .28)], mat, 32)
        torus(.80, .035, trim, T(0, 0, .59)); torus(.52, .018, trim, T(0, 0, .215))
        for i in range(16):
            a = TAU * i / 16; crystal(.17, .035, trim, 4, .5, aim((.70 * math.cos(a), .70 * math.sin(a), .40), (math.cos(a) * .6, math.sin(a) * .6, 1)))
        for i in range(legs):
            a = TAU * i / legs - math.pi / 2 + (TAU / legs / 2)
            c, s = math.cos(a), math.sin(a); tube([(.55 * c, .55 * s, .26), (.86 * c, .86 * s, .02), (.62 * c, .62 * s, -.42), (.84 * c, .84 * s, -.82), (.98 * c, .98 * s, -.80)], [.05, .065, .045, .055, .02], mat, 8)
    return g.move(M @ S(scale))

def coals(at, r, n, seed, hot=(1, .28, .05), cold=.4):
    rnd = random.Random(seed); m1 = glow('coal', hot, 3.5); m2 = stone('char', (.02, .018, .02), .8)
    for i in range(n):
        a = rnd.uniform(0, TAU); q = r * math.sqrt(rnd.random()); ico(rnd.uniform(.05, .11), m2 if rnd.random() < cold else m1, 1, (at[0] + q * math.cos(a), at[1] + q * math.sin(a), at[2] + rnd.uniform(-.02, .07)), jitter=.3, seed=i)

def ash():
    w, h = card(); camera((0, -7.4, 2.0), (0, 0, 1.28), 54)
    G = ground((.032, .036, .032), (.10, .11, .10), rel=.08, seed=21, fade=(2.4, 6.0))
    dk = stone('iron', (.035, .042, .040), .45, 2.0); tr = metal('verdigris', (.42, .56, .38), .38)
    lathe([(1.25, -.1), (1.25, .10), (1.10, .10), (1.10, .20), (.01, .20)], stone('dais', (.075, .082, .078), .7), 8)
    bowl(T(0, 0, .98), .95, dk, tr)
    coals((0, 0, 1.46), .56, 70, 5, (.95, .40, .10), .55)
    fire((0, 0, 1.44), .95, .42, flame_mat('fl', (1, .80, .42), (.80, .46, .10), (.22, .34, .10), 1.44, 2.35, 5.5), 7, 6)
    embers(170, lambda r: ((lambda z: (r.gauss(.12 * z, .16 + .22 * z), r.gauss(0, .3), 1.6 + z))(r.uniform(0, 1.9)), r.uniform(.006, .017)), glow('em', (1, .60, .20), 12), 3)
    embers(110, lambda r: ((r.gauss(.1, .95), r.gauss(0, .7), r.uniform(.4, 3.2)), r.uniform(.007, .018)), stone('ashfleck', (.42, .45, .42), .9), 13)
    point((0, 0, 2.0), 130, (1, .66, .30), .3)
    area((-3.4, -3.6, 3.6), (0, 0, 1), 1.6, 170, (.85, 1, .85)); area((3.4, 2.4, 3.0), (0, 0, 1), 1.5, 330, (.50, .95, .55)); area((-3.4, 2.6, 2.4), (0, 0, 1), 1.4, 260, (.7, .85, .8))
    bg, r, a, x, y = backdrop(w, h, (.13, .175, .115), .5, .66, .62, .80, 14, 1.0)
    return dict(bg=bg, exposure=1.05, glowing=.7)

def rite():
    w, h = card((.08, .11, .22), .6); camera((0, -7.4, 1.75), (0, 0, 1.30), 54)
    ground((.022, .026, .042), (.06, .07, .11), rel=.05, seed=31, fade=(2.4, 6.0))
    s, go = stone('altar', (.055, .062, .095), .5, 2.0, 5), metal()
    def box(x, y, z0, z1, b=.03): o = mesh('b', *_cube(x, y, z0, z1), s); bevel(o, b, 2)
    box(3.0, 2.0, -.1, .14); box(2.4, 1.5, .14, .28); box(1.5, .85, .28, .78); box(1.85, 1.1, .78, .94)
    for z in (.80, .92): tube([(-.935, -.56, z), (.935, -.56, z)], .012, go, 6)
    for i in range(-3, 4): torus(.075, .010, glow('sig', (.30, .55, 1), 6) if i == -3 else bpy.data.materials['sig'], T(i * .20, -.437, .53) @ R(90, 'X'), 24, 6)
    with Group() as g:                                                 # the relic
        lathe([(.44, -.05), (.48, -.03), (.48, .03), (.44, .05), (.40, .025), (.26, .025), (.23, .07), (.01, .10)], go, 64, M=R(90, 'X'))
        torus(.34, .014, glow('core', (1, .66, .24), 7), T(0, -.03, 0) @ R(90, 'X'), 64, 6); ico(.12, bpy.data.materials['core'], 2, (0, -.09, 0), scale=(1, .5, 1))
        for i in range(16):
            l = .30 if i % 2 == 0 else .17; plate([(-.07, 0), (.07, 0), (.018, l * .8), (0, l), (-.018, l * .8)], .045, go, .008, R(i * 22.5, 'Y') @ T(0, 0, .50))
        torus(.92, .013, go, R(90, 'X') @ R(12, 'X'), 96, 6)
        for i in range(8): a = TAU * i / 8 + .2; crystal(.16, .035, crystal_mat('bl', BLUE, 1.6) if i == 0 else bpy.data.materials['bl'], 5, .5, aim((.92 * math.cos(a), 0, .92 * math.sin(a)), (math.cos(a), 0, math.sin(a))))
    g.move(T(0, 0, 2.02) @ R(14, 'Z') @ R(-6, 'X'))
    point((0, -.5, 1.5), 45, (1, .66, .30), .25); point((0, .9, 2.0), 90, (.35, .55, 1), .5)
    embers(90, lambda r: ((r.gauss(0, .55), r.gauss(0, .3), r.uniform(.96, 3.0)), r.uniform(.005, .012)), glow('mote', (.45, .68, 1), 10), 2)
    area((-3.2, -4, 4), (0, 0, 1.6), 1.7, 330, (1, .86, .66)); area((3.4, 2.2, 2.8), (0, 0, 1.2), 1.5, 420, (.32, .50, 1)); area((-3.4, 2.2, 2.4), (0, 0, 1.2), 1.4, 300, (.38, .55, 1))
    bg, r, a, x, y = backdrop(w, h, (.045, .105, .36), .5, .70, .62, .72, 17)
    ray = np.clip(fbm(np.cos(a) * 6, np.sin(a) * 6, 3, 4) + .12, 0, 1) * np.exp(-r / .55); bg += ray[..., None] * np.array((.18, .32, .9)) * .5
    return dict(bg=bg, exposure=1.05, glowing=.65)

def _cube(x, y, z0, z1):
    v = [(a * x / 2, b * y / 2, z) for z in (z0, z1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

def kindling():
    w, h = card(); camera((0, -6.6, 1.75), (0, 0, 1.0), 56)
    ground((.032, .022, .022), (.09, .055, .045), rel=.06, seed=41, fade=(2.2, 5.6))
    bowl(T(0, 0, .16) , 1.22, stone('bowl', (.03, .024, .03), .38, 2.2, bump=.15), metal(), 0)
    lathe([(.42, -.1), (.36, .06), (.24, .17)], metal(), 24)
    coals((0, 0, .72), .72, 90, 2, (1, .30, .05), .3)
    wd = stone('log', (.05, .028, .02), .8)
    for i in range(6): a = TAU * i / 6 + .3; tube([(.62 * math.cos(a), .62 * math.sin(a), .74), (.05 * math.cos(a), .05 * math.sin(a), 1.22)], [.065, .05], wd, 7)
    fire((0, 0, .76), 1.75, .74, flame_mat('fl', (1, .74, .24), (1, .27, .03), (.72, .045, .008), .76, 2.35, 8), 12, 5, flame_mat('co', (1, .90, .55), (1, .62, .16), (1, .35, .05), .8, 1.8, 9))
    embers(130, lambda r: ((lambda z: (r.gauss(0, .25 + .24 * z), r.gauss(0, .3), 1.2 + z))(r.uniform(0, 1.7)), r.uniform(.006, .017)), glow('em', (1, .42, .08), 13), 5)
    point((0, -.1, 1.7), 170, (1, .50, .16), .35)
    area((-3.2, -3.6, 2.4), (0, 0, .6), 1.5, 170, (1, .8, .62)); area((3.2, 2, 1.8), (0, 0, .7), 1.2, 260, (1, .45, .2)); area((-3.2, 2, 1.8), (0, 0, .7), 1.2, 200, (.65, .45, 1))
    bg, *_ = backdrop(w, h, (.58, .16, .03), .5, .58, .6, .70, 19)
    return dict(bg=bg, exposure=.95, glowing=.65)

def eidolon():
    w, h = card((.13, .08, .20), .5); camera((0, -7.6, 1.0), (0, 0, 1.45), 54)
    ground((.022, .016, .034), (.07, .045, .10), rel=.09, seed=51, fade=(2.2, 5.6))
    cr, cr2, dk = crystal_mat('crys', (.50, .09, .95), 1.5), crystal_mat('mag', (.95, .08, .52), 1.5), stone('obsidian', (.014, .010, .022), .16, bump=.05)
    H = 1.55; ico(.27, crystal_mat('core', (1, .30, .85), 6), 1, (0, 0, H), scale=(1, 1, 1.25))
    for i in range(8):
        a = TAU * i / 8 + .2; tube([(.44 * math.cos(b) * math.cos(a), .44 * math.cos(b) * math.sin(a), H + .56 * math.sin(b)) for b in np.linspace(-1.3, .95, 8)], [.010, .035, .055, .06, .055, .042, .025, .005], dk, 5)
    rnd = random.Random(8)
    with Group() as g:
        for i in range(14):
            a = TAU * i / 14; b = i % 2 == 0; r = .98 if b else .86
            crystal(.92 if b else .5, .125 if b else .08, cr if i % 4 else cr2, 6, .35, aim((r * math.cos(a), r * math.sin(a), 0), (math.cos(a), math.sin(a), .35 if b else -.3)), i)
        torus(.74, .014, metal(), None, 96, 6)
    g.move(T(0, 0, H) @ R(26, 'X') @ R(12, 'Y'))
    for i, (x, l, t) in enumerate(((-.36, .85, -20), (0, 1.15, 0), (.36, .85, 20), (-.62, .5, -40), (.62, .5, 40))): crystal(l, .13 * l ** .5, cr if i != 1 else cr2, 6, .25, T(x, .15, H + .78 - abs(x) * .45) @ R(t, 'Y'), i + 40)
    for i in range(9): crystal(.34 - i * .028, .085 - i * .007, cr if i % 2 else cr2, 5, .5, T(.10 * math.sin(i * 1.7), .1 * math.cos(i * 2), H - .62 - i * .11), i + 60)
    for i in range(16): a = rnd.uniform(0, TAU); q = rnd.uniform(1.0, 2.6); crystal(rnd.uniform(.3, .8), rnd.uniform(.06, .12), dk if i % 3 else cr, 5, .15, aim((q * math.cos(a), q * math.sin(a) + .4, .02), (rnd.uniform(-.4, .4), rnd.uniform(-.3, .3), 1)), i)
    embers(120, lambda r: ((r.gauss(0, 1.1), r.gauss(0, .7), r.uniform(.1, 3.1)), r.uniform(.005, .014)), glow('mote', (.85, .35, 1), 10), 2)
    point((0, -.75, H), 40, (.95, .35, .95), .2); point((0, 0, .45), 30, (.7, .25, 1), .3)
    area((-3.2, -3.6, 4), (0, 0, 1.5), 1.6, 210, (.95, .82, 1)); area((3.4, 2.2, 2.8), (0, 0, 1.3), 1.5, 330, (1, .25, .75)); area((-3.4, 2.2, 2.8), (0, 0, 1.3), 1.5, 330, (.45, .30, 1))
    bg, *_ = backdrop(w, h, (.30, .05, .42), .5, .55, .55, .72, 23, .9)
    return dict(bg=bg, exposure=1.0, glowing=.65)

# ---------------------------------------------------------------- card back
def back():
    w, h = int(500 * SC), int(710 * SC); reset(w, h, SM, (.12, .12, .22), 1.0); camera((0, 0, 20), (0, 0, 0), ortho=7.1)
    X, Y = np.meshgrid(np.linspace(-2.6, 2.6, 900), np.linspace(-3.65, 3.65, 1264)); r = np.hypot(X, Y); a = np.arctan2(Y, X)
    d = np.minimum(2.5 - np.abs(X), 3.55 - np.abs(Y))
    rays = smooth(.10, .02, np.abs((a / TAU * 48) % 1 - .5)) * (r > 1.62) * smooth(.30, .42, d)
    arcs = sum(smooth(.018, .008, np.abs(r - q)) for q in (2.05, 2.5, 2.95, 3.4)) * smooth(.30, .42, d)
    Z = .010 * fbm(X * 3, Y * 3, 6, 2) - .030 * np.clip(rays + arcs, 0, 1)
    col = cmix(np.clip(r / 3.6, 0, 1), rgb('#2c2552'), rgb('#100d20')); col = cmix(np.clip(rays + arcs, 0, 1) * .55, col, rgb('#5a4a78'))
    n = Nodes('hide'); n.finish(n('BsdfPrincipled', {'Base Color': n.acol('col'), 'Roughness': .5, 'Normal': n.bump(n.noise(30, 5, .6, n.pos()), .15, .02)})); terrain(X, Y, Z, n.m, None, {'col': col})
    go = metal('gold', (.92, .58, .22), .32)
    def frame(x, y, t, c=0):
        p = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
        for i in range(8): u, v = p[i], p[(i + 1) % 8]; tube([(*u, .02), (*v, .02)], t, go, 8); ico(t, go, 1, (*u, .02))
    frame(2.33, 3.38, .030, .26); frame(2.19, 3.24, .012, .26)
    for sx in (-1, 1):
        for sy in (-1, 1): crystal(.34, .06, go, 4, .5, aim((sx * 2.22, sy * 3.27, .03), (sx, sy, 0))); torus(.10, .014, go, T(sx * 1.88, sy * 2.93, .02), 32, 6); ico(.035, go, 1, (sx * 1.88, sy * 2.93, .03))
    # emblem: gold sun, dark moon sliding across it
    for i in range(24):
        l = (.46, .20, .30, .20)[i % 4]; plate([(-.062, 0), (.062, 0), (0, l)], .07, go, .008, R(i * 15, 'Z') @ T(0, 1.24, .05) @ R(-90, 'X'))
    lathe([(1.18, 0), (1.18, .06), (1.12, .10), (.01, .10)], go, 128); torus(1.18, .022, go, T(0, 0, .08), 128, 8)
    mx, my = .20, .17
    lathe([(1.0, .06), (1.0, .17), (.96, .20), (.01, .215)], stone('moon', (.012, .010, .022), .35, 1.6, 3, .12), 128, M=T(mx, my, 0), smooth=False)
    torus(1.005, .016, glow('corona', (1, .72, .34), 9), T(mx, my, .18), 160, 6)
    for i in range(5): crystal(.13 - .015 * abs(i - 2), .03, go, 4, .5, T((i - 2) * .24, -2.35 + .07 * abs(i - 2), .03) @ R(90, 'X')); crystal(.13 - .015 * abs(i - 2), .03, go, 4, .5, T((i - 2) * .24, 2.35 - .07 * abs(i - 2), .03) @ R(90, 'X'))
    area((-4, 5, 5), (0, 0, 0), 2.5, 800, (1, .86, .68)); area((4, -5, 5), (0, 0, 0), 2.5, 260, (.55, .5, 1))
    return dict(path='cards/back.png', exposure=1.0, glowing=.9, thresh=1.6, vig=.35)

# ---------------------------------------------------------------- table
def table():
    p = int(2000 * SC); reset(p, p, SM, (.10, .10, .16), .8); camera((0, 0, 30), (0, 0, 0), ortho=10)
    X, Y = grid(10.2, 2100); r = np.hypot(X, Y); a = np.arctan2(Y, X)
    ringc = lambda q, w: smooth(w, w * .6, np.abs(r - q))
    def tick(n, wd, lo, hi): return smooth(wd, wd * .5, np.abs((a / TAU * n) % 1 - .5) / n * TAU * r) * (r > lo) * (r < hi)
    disc = smooth(4.86, 4.80, r)
    cut = np.maximum.reduce([tick(144, .008, 4.38, 4.46), tick(36, .012, 4.32, 4.46), tick(6, .022, 4.24, 4.46), ringc(4.30, .010) * .8])
    faint = np.maximum.reduce([ringc(q, .010) for q in (1.2, 2.2, 3.2)] + [tick(6, .010, 1.2, 4.24), tick(12, .007, 3.2, 4.24)]) * .5
    gold = np.maximum(ringc(4.60, .022), tick(6, .020, 4.24, 4.46) * .9)
    f = fbm(X * .9, Y * .9, 7, 5)
    cloth = .010 * np.sin(X * 95) * np.sin(Y * 95) + .16 * fbm(X * .7, Y * .7, 3, 8)
    Z = np.where(r < 4.86, .30 * disc - .03 * cut - .014 * faint + .008 * f + .02 * ringc(4.60, .03) - .03 * smooth(4.70, 4.82, r), 0) + np.where(r >= 4.86, cloth - .12, 0)
    col = cmix(smooth(-.5, .6, f), rgb('#17151d'), rgb('#25222c')); col = cmix(np.maximum(cut, faint) * .7, col, rgb('#0b0a10')); col = cmix(gold, col, rgb('#eab04e')); col = np.where((r >= 4.86)[..., None], rgb('#0f0c19'), col)
    n = Nodes('table'); n.finish(n('BsdfPrincipled', {'Base Color': n.acol('col'), 'Metallic': n.attr('gol'), 'Roughness': n.attr('rgh'), 'Normal': n.bump(n.noise(14, 8, .65, n.pos()), .22, .02)}))
    terrain(X, Y, Z, n.m, {'gol': gold * .9, 'rgh': np.where(r < 4.86, .62 - .30 * gold, .95)}, {'col': col})
    e = math.radians(32); d = math.radians(-40); sun((math.cos(d) * math.cos(e), math.sin(d) * math.cos(e), -math.sin(e)), 3.0, (1, .80, .58), .05)
    return dict(path='board/table.jpg', exposure=1.0, glowing=.25, vig=.45)

# ---------------------------------------------------------------- title
def title():
    w, h = int(2400 * SC), int(1350 * SC); reset(w, h, SM, (.045, .035, .09), .8)
    cam = camera((0, -70, 11.5), (0, 0, 21.5), 34); cam.data.sensor_width = 36
    # ground: fine rows near the camera, coarse rows far away
    v = np.linspace(0, 1, 1500); yy = -68 + 300 * v ** 2.1; u = np.linspace(-1, 1, 1700)
    U, Yg = np.meshgrid(u, yy); X = U * (26 + (Yg + 70) * .72); Y = Yg
    q = np.hypot(X, (Y - 70) * 1.0); ringw = fbm(X * .035, Y * .035, 6, 3, .5, True); jag = fbm(X * .10, Y * .10, 7, 9, .52, True)
    mount = np.exp(-((q - 108) / 15) ** 2) * (Y > 40) * (13 + 9 * ringw + 6 * jag) * (.62 + .5 * smooth(20, 80, np.abs(X)))   # far rim of the world-ring
    side = smooth(40, 95, np.abs(X) - (Y + 70) * .12) * (7 + 9 * jag)
    plain = .8 * fbm(X * .06, Y * .06, 6, 5) + .35 * np.cos(np.clip(q, 0, 92) * .42) * smooth(92, 80, q)                      # carved concentric terraces
    ridge_y = -41 + 2.2 * np.sin(X * .11); prof = 7.0 - .0040 * X ** 2 + 1.3 * fbm(X * .13, X * 0 + 2, 5, 6) + .7 * fbm(X * .7, X * 0, 5, 7, .5, True)
    fr = np.where(Y < ridge_y, np.exp(-((Y - ridge_y) / 17) ** 2), np.exp(-((Y - ridge_y) / 4.5) ** 2)); near = prof * fr + .45 * fbm(X * .5, Y * .5, 7, 12, .5, True) * fr
    Z = np.maximum(plain + mount + side * (Y > -30), near - .2 * (1 - fr))
    m = Nodes('land'); dist = m('CameraData').outputs['View Distance']
    base = m('BsdfPrincipled', {'Base Color': m.mix(m.noise(.35, 8, .6, m.pos()), (.022, .017, .032), (.070, .048, .062)), 'Roughness': .68, 'Normal': m.bump(m.noise(1.3, 9, .65, m.pos()), .6, .5)})
    hz = m('MapRange', {0: dist, 1: 45, 2: 215}).outputs[0]; zz = m('SeparateXYZ', {0: m.pos()}).outputs[2]
    low = m('MapRange', {0: zz, 1: 26, 2: -2}).outputs[0]
    m.finish(m('MixShader', {0: m.math('MULTIPLY', m.math('POWER', hz, .8), m.math('ADD', m.math('MULTIPLY', low, .75), .10), True), 1: base, 2: m('Emission', {'Color': (.36, .135, .075), 'Strength': .60})}))
    terrain(X, Y, Z, m.m)
    ygrid = yy; 
    def hgt(x):                                                        # crest of the near ridge
        j = np.array([np.interp(x, X[i], Z[i]) for i in range(len(yy)) if yy[i] < -30]); k = int(j.argmax()); return float(yy[k]), float(j[k])
    dark = stone('figure', (.012, .010, .018), .7)
    rnd = random.Random(4)
    for x, hs in ((-11.5, 'vael'), (-4.4, 'morrow'), (4.0, 'thorne'), (11.0, 'ilex')):
        y, z = hgt(x)
        with Group() as g:
            lathe([(.62, -.25), (.50, .5), (.34, 1.25), (.36, 1.55), (.20, 1.75)], dark, 20, fold=(.14, 7))
            lathe([(.23, 1.62), (.25, 1.85), (.20, 2.08), (.08, 2.24), (.01, 2.28)], dark, 10)
            tube([(.25, 0, 1.45), (.55, -.05, 1.35), (.66, 0, 1.55)], [.13, .10, .07], dark, 7); tube([(.68, 0, -.3), (.68, 0, 4.5)], .042, dark, 6); crystal(.42, .09, dark, 4, .3, T(.68, 0, 4.6))
            c = lin(HOUSES[hs]); b = Nodes('ban' + hs); b.finish(b('BsdfPrincipled', {'Base Color': c, 'Roughness': .7, 'Emission Color': c, 'Emission Strength': .32}))
            uu, vv = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 60)); wave = .16 * np.sin(uu * 5.5 + vv * 2 + x) * uu
            terrain(.70 + uu * 1.15, wave, 4.35 - vv * (2.15 - .35 * (1 - np.abs(uu - .5) * 2)) - .22 * uu ** 1.5, b.m)
        g.move(T(x, y, z - .05) @ S(.88 * (1 if x < 0 else 1)))
    # light: the eclipsed sun is behind everything, low and warm; cold sky above
    sun((0.05, -1, -.20), 5.0, (1, .55, .26), .06); sun((.7, .5, -.6), .10, (.5, .5, 1), .5)
    zc = float(Z[np.abs(yy - 68).argmin(), 850]); ico(1.1, glow('well', (1, .60, .18), 22), 2, (0, 68, zc + .3), scale=(1.8, 1.8, .35)); point((0, 66, zc + 5), 9000, (1, .6, .22), 1.5)
    # sky, painted in screen space so the corona is exact
    cy = .635; r, a, x, y = radial(w, h, .5, cy); RR = .50
    o = np.maximum(r - RR, 0); st = fbm(np.cos(a) * 3.2, np.sin(a) * 3.2 + o * .35, 5, 6); fine = fbm(np.cos(a) * 13, np.sin(a) * 13 + o * .8, 4, 16)
    warm, white, vio = np.array((1, .40, .10)), np.array((1, .82, .58)), np.array((.20, .09, .42))
    edge = smooth(RR - .004, RR + .004, r)[..., None]
    sky = np.array((.0052, .0042, .0115)) + np.exp(-o / .62)[..., None] * vio * .085
    sky = sky + (np.exp(-o / .030) * 3.6)[..., None] * white + (np.exp(-o / (.13 * (1 + .9 * st))) * (.62 + .55 * st + .45 * fine))[..., None] * warm * .95
    sky = sky + (np.exp(-o / .42) * np.clip(.35 + .9 * st + .3 * fine, 0, 2))[..., None] * warm * .10
    hy = (np.mgrid[0:h, 0:w][0] + .5) / h
    band = np.exp(-((hy - .27) / .10) ** 2); cl = fbm(x * .9, y * 7, 6, 41)
    sky = sky + (band * (.62 + .5 * cl) * np.exp(-(x / 1.5) ** 2))[..., None] * np.array((.42, .15, .07)) * .8
    rs = np.random.default_rng(3); stars = np.zeros((h, w)); k = int(520 * SC); stars[rs.integers(int(h * .45), h, k), rs.integers(0, w, k)] = rs.random(k) ** 3 * 1.3
    stars = blur(stars[..., None], .75 * SC + .1)[..., 0] * 2.4 * smooth(.25, .7, o); sky = sky + stars[..., None] * np.array((.8, .8, 1))
    disc = np.array((.0040, .0032, .0085)) * (1 + .5 * fbm(x * 3, y * 3, 5, 77))[..., None]
    sky = sky * edge + disc * (1 - edge)
    bead = np.hypot(x - RR * math.cos(-2.45 + math.pi), y - RR * math.sin(-2.45 + math.pi)); sky = sky + (np.exp(-(bead / .020) ** 2) * 14)[..., None] * white
    return dict(path='title.jpg', bg=np.maximum(sky, 0), exposure=1.08, glowing=.42, thresh=1.2, vig=.40, sizes=(.003, .012, .035), quality=90)

ALL = ['strike', 'feint', 'martyr', 'vow', 'ash', 'rite', 'kindling', 'eidolon', 'back', 'table', 'title']
for t in ALL if A[0] == 'all' else A[0].split(','):
    kw = globals()[t](); finish(kw.pop('path', f'cards/{t}.jpg'), render(), **kw)
