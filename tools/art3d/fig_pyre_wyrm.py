"""Pyre Wyrm (eidolon): a serpent-dragon coiled on its base and risen in an S, looking down at the board; a crest
of flames runs from its head down its spine.   /opt/homebrew/bin/blender -b -P tools/art3d/fig_pyre_wyrm.py [-- quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figx_eidolons import *
QUICK = 'quick' in sys.argv

begin(eidolon=True)
base('eidolon'); g = G
rnd = random.Random(21); Zv = V((0, 0, 1))
HIDE = (.60, .56, .58)                                      # the skin between the scales
SC_M = ('stone', 'stone', 'skin', 'skin', 'skin')           # scales: charcoal along the spine, ember-rust down the flanks
SC_T = ((.80, .76, .80), (1.10, 1.0, .98), (.40, .25, .19), (.54, .33, .245), (.66, .43, .31))

# ---------------------------------------------------------------- the body: a flat spiral, a second loop riding on the first, then an upright S
TH0 = 175.0                                                 # where the tail tip lies (degrees round the base; -90 = front)
def spiral(u, r, z): a = math.radians(TH0 + 360 * u); return (r * math.cos(a), r * math.sin(a), z + g)
def sec(rad): return (rad, rad * .92, rad * .88)
SUB = 3; ctrl = []
for u, r, rad, z in ((0, 1.90, .05, .86), (.028, 1.875, .07, .52), (.07, 1.83, .10, .22), (.13, 1.77, .14, None), (.20, 1.71, .185, None),
                     (.28, 1.65, .23, None), (.37, 1.59, .275, None), (.47, 1.53, .32, None), (.58, 1.48, .355, None), (.69, 1.44, .385, None),
                     (.80, 1.41, .405, None), (.91, 1.38, .425, None), (1.01, 1.32, .44, None), (1.10, 1.19, .445, None), (1.20, 1.02, .455, None),
                     (1.30, .88, .46, None), (1.40, .84, .47, .47), (1.50, .84, .47, .66), (1.60, .84, .47, .80), (1.70, .84, .47, .90), (1.80, .83, .465, .98)):
    ctrl.append((spiral(u, r, rad * .88 - .012 if z is None else z), sec(rad), Zv))
N_COIL = len(ctrl)
ctrl += [(spiral(1.90, .76, 1.22), sec(.46), (0, .3, 1)), (spiral(2.00, .66, 1.56), sec(.455), (-.2, .6, .8)),          # the rise: an S both ways,
         ((-.74, -.34, 1.90 + g), sec(.45), (-.5, 1, .4)), ((-.62, -.60, 2.32 + g), sec(.445), (-.6, 1, .2)),                 # so it shows from the front
         ((-.30, -.56, 2.76 + g), sec(.455), (-.3, 1, 0)), ((.10, -.26, 3.18 + g), sec(.45), (.1, 1, 0)),                     # and from the side; the back
         ((.42, .18, 3.58 + g), sec(.41), (.5, 1, .1)), ((.50, .50, 3.98 + g), sec(.37), (.6, 1, .3)),                        # rolls outward on each bend
         ((.38, .46, 4.34 + g), sec(.34), (.4, .8, .6)), ((.22, .06, 4.53 + g), sec(.32), (.1, .3, 1)), ((.12, -.40, 4.51 + g), sec(.305), (0, .1, 1)),
         ((.08, -.72, 4.41 + g), sec(.30), (0, 0, 1))]
sw = Sweep(ctrl, sub=SUB, seg=16, pw=(2, 3.0), round0=1.0, round1=.6)
def s_ctrl(k): return sw.s[k * SUB]                         # distance along the body at control point k
S1 = s_ctrl(12); S2 = s_ctrl(N_COIL - 1)                    # the end of the outer loop; where the body leaves the coil
body = sw.mesh('stone', 'body', tone=HIDE)
print('LEN %.2f  loop1 %.2f  coil %.2f  BODY %d' % (sw.len, S1, S2, tri_count([body])))
T2 = sw.t_at(S2)
belly_bands(sw, .035, T2, step=.22, half=58, lift=.04, mat='bone', nu=4, tone=(.98, .86, .68))
belly_bands(sw, T2, .995, step=.22, half=60, lift=.045, mat='bone', nu=8, tone=(.98, .86, .68))
STEP = .20
def sc_group(j, k, a, r):
    """a diamond-back: charcoal saddles along the spine, ember-rust flanks that lighten toward the belly"""
    x = ((.012 * sw.len + (j + .5) * STEP) / 1.7) % 1.0; thr = 30 + 40 * (1 - abs(2 * x - 1)); q = abs(a)
    if q < thr: return 0 if q < thr - 20 else 1
    return 2 if q < thr + 14 else 3 if q < 104 else 4
scale_rows(sw, .012, .995, step=STEP, width=.21, arc=126, lift=.034, mats=SC_M, tones=SC_T, group=sc_group)
print('SKIN', tri_count() - tri_count([body]))

# ---------------------------------------------------------------- the crest of flames, from the neck down the spine to the tail
n0 = tri_count()
def fire(p, up, bk, tg, h, w, big, glow=True, lean=.28, thick=.42, name='crest'):
    """one flame of the crest: a main tongue, and for the big ones a shorter tongue before and behind it"""
    ph = rnd.random(); p = V(p)
    flame_blade(p - up * .05, up, bk, h, w, 'house', thick=thick if big else .34, lean=lean, wave=.11, phase=ph, seg=6 if big or h > .6 else 4, name=name)
    if big:
        flame_blade(p - up * .05 - tg * (.20 * h), (up - tg * .30).normalized(), bk, h * .62, w * .72, 'house', thick=thick, lean=lean + .06, wave=.12,
                    phase=ph + .45, seg=6, name=name)
        flame_blade(p - up * .05 + tg * (.18 * h), (up + tg * .34).normalized(), bk, h * .46, w * .60, 'house', thick=thick, lean=lean, wave=.10,
                    phase=ph + .7, seg=4, name=name)
    if glow: flame_blade(p - up * .03, up, bk, h * .25, w * .40, 'glow', thick=1.0, lean=.2, wave=0, seg=4, name='ember')
def crest_h(d): return float(np.interp(d, [0, .4, 1.2, 3.4, 6.2, 8, 11, 15, sw.len - 1.6, sw.len], [.78, 1.0, 1.12, .98, .78, .54, .48, .40, .27, .20]))
d = .30; i = 0
while d < sw.len - 1.1:
    s_ = sw.len - d; t = sw.t_at(s_); hb = crest_h(d); rise = s_ > S2 - .6; tall = rise or i % 3 == 0
    h = hb * (rnd.uniform(.9, 1.12) if rise else rnd.uniform(1.4, 1.75) if tall else rnd.uniform(.60, .95))
    p, n = sw.at(t, -14 if s_ < S1 else 0); c, (tg, up_, sd) = sw.centre(t)
    upf = (n + Zv * .8).normalized(); bk = Zv - tg * (.7 * (1 - abs(tg.z)))
    fire(p, upf, bk, tg, h, hb * (.46 if rise else .58), big=rise, glow=tall, lean=.28 if rise else rnd.uniform(.05, .30))
    d += hb * (.52 if rise else .46); i += 1
tip = V(ctrl[0][0]); tdir = (tip - V(ctrl[1][0])).normalized()                  # the tail curls up and ends in a flame
out_ = V((tip.x, tip.y, 0)).normalized()
fire(tip - tdir * .03, (tdir * .4 + Zv).normalized(), out_ * .6 + Zv * .3, out_.cross(Zv), 1.45, .66, True, thick=.62, name='tail_flame')
print('FIRE', tri_count() - n0)

HORN = (.92, .80, .64)
# ---------------------------------------------------------------- two small forelimbs, held up under the chest
t_arm = min((k / 400 for k in range(280, 400)), key=lambda t: abs(sw.centre(t)[0].z - (3.04 + g)))
def arm(sx):
    S0 = sw.pt(t_arm, sx * 104, -.10); E = S0 + V((sx * .36, -.36, -.44)); W = E + V((-sx * .10, -.62, .24))
    Sweep([(S0, .22), (S0.lerp(E, .5), .205), (E, .155)], up=(0, -1, 0), sub=3, seg=10).mesh('skin', 'arm', tone=SC_T[2])
    Sweep([(E, .155), (E.lerp(W, .40), .15), (W, .105)], up=(0, 0, 1), sub=3, seg=10).mesh('skin', 'forearm', tone=SC_T[3])
    blob(W + V((0, -.05, -.01)), (.135, .155, .105), 'skin', name='hand', tone=SC_T[2])
    fang(E, (sx * .25, .75, -.45), .36, .08, 'bone', bend=.2, toward=(0, 0, -1), name='spur', tone=HORN)
    for dx, dz, L in ((-.60, -.28, .40), (0, -.46, .46), (.60, -.28, .40)):
        dd = V((sx * dx * .6 - sx * .05, -.85, dz)).normalized()
        Sweep([(W, .078), (W + dd * .22, .064)], up=(0, 0, 1), sub=2, seg=6, round1=.5).mesh('stone', 'finger', tone=SC_T[0])
        fang(W + dd * .22, dd + V((0, 0, -.35)), L, .064, 'bone', bend=.35, toward=(0, 0, -1), name='claw', tone=HORN)
for sx in (-1, 1): arm(sx)

# ---------------------------------------------------------------- the head (built at the origin, then set on the neck)
def wyrm_head():
    hd = [blob((0, 0, 0), (.30, .36, .245))]
    for sx in (-1, 1):
        hd.append(blob((sx * .20, -.04, -.10), (.14, .25, .17)))                        # jaw muscles
        hd.append(blob((sx * .18, -.27, .135), (.10, .21, .08), M_=R(sx * 12, 'Z')))    # brow ridges
        hd.append(blob((sx * .08, -1.03, -.02), (.055, .09, .055)))                     # nostrils
    hd.append(Sweep([((0, -.18, -.01), (.27, .20, .17)), ((0, -.50, -.045), (.215, .155, .13)), ((0, -.80, -.085), (.175, .125, .11)),
                     ((0, -1.02, -.105), (.16, .12, .10)), ((0, -1.13, -.115), (.125, .085, .085))], sub=4, seg=12, pw=(2, 3.5)).mesh())
    head = fuse(hd, voxel=.04, smooth=2, dec=.5, name='head', tone=HIDE)
    out = [head]; sh_ = Surf([head]); eyes = []
    for sx in (-1, 1):
        h = sh_.toward((sx * .7, -.50, .10), (0, -.34, .0))                             # eyes: embers under the brow
        if h:
            eyes.append(h[0])
            out.append(blob(h[0] - h[1] * .03, (.09, .10, .07), 'dark', name='socket'))
            out.append(ball(h[0] + h[1] * .016, .058, 'glow', 8, 5, name='eye'))
        for (x, y, z), dv, L, r, bd in (((.16, .20, .14), (.34, .80, .50), .86, .10, .20),       # crown horns
                                         ((.26, .14, .02), (.72, .68, .12), .58, .08, .16)):      # temple spines
            out.append(fang((sx * x, y, z), (sx * dv[0], dv[1], dv[2]), L, r, 'bone', bend=bd, seg=7, toward=(0, 0, 1), name='horn', tone=HORN))
        for (x, y, z), h_, ph in (((.25, .05, -.06), .50, .1), ((.23, -.02, -.19), .38, .6)):      # cheek frills: fire behind the jaw
            out.append(flame_blade((sx * x, y, z), (sx * .80, .55, .10), (0, .6, .5), h_, h_ * .50, 'house', thick=.42, lean=.34, wave=.10, phase=ph, seg=6,
                                   name='frill'))
    out.append(fang((0, -.97, .0), (0, -.2, 1), .24, .055, 'bone', bend=.3, toward=(0, 1, 0), name='nose_horn', tone=HORN))
    def clear(p): return p.y > -1.08 and all((p - e).length > .11 for e in eyes)
    pts = surface_points([head], .17, seed=12, keep=lambda p, n: n.z > -.15 and clear(p))
    out += plating(sh_, pts, gap=.022, thick=.04, mats=('stone', 'stone', 'skin', 'skin'), tones=(SC_T[0], SC_T[1], SC_T[2], SC_T[3]), seed=12, sink=.03,
                   bevel=.03, crown=.012, tiltdeg=6, name='head_plate', pick=lambda p, n, r: r.randrange(2) if n.z > .42 else 2 + r.randrange(2))
    def tooth(x, y, L, r, lean=0.0):
        h = sh_.ray((x, y, -1.2), (0, 0, 1))
        if h: out.append(fang(h[0] + V((0, 0, .02)), (lean * (1 if x > 0 else -1), -.10, -1), L, r, toward=(0, 1, 0), bend=.14, name='tooth'))
    for sx in (-1, 1):
        tooth(sx * .095, -1.03, .22, .042)
        for y, L in ((-.90, .11), (-.76, .15), (-.62, .11), (-.48, .12), (-.34, .09)):
            tooth(sx * float(np.interp(y, [-1.0, -.80, -.50, -.20], [.105, .13, .17, .21])), y, L, .034, .10)
    # the lower jaw, a little open
    Mj = T(0, .02, -.215) @ R(15, 'X')
    jw = Sweep([((0, .06, 0), (.255, .09, .12)), ((0, -.42, -.025), (.195, .075, .095)), ((0, -.82, -.025), (.15, .065, .08)),
                ((0, -1.02, .0), (.11, .055, .065))], sub=4, seg=12, pw=(3.5, 2)).mesh('bone', 'jaw')
    def jaw_col(p):                                                                     # gums dark, sides rust, the underside pale like the belly
        a = smoothstep(-.085, -.045, p.z); b = smoothstep(.0, .035, p.z)
        c = V((.98, .86, .68)).lerp(V((.44, .24, .16)), a).lerp(V((.20, .17, .17)), b)
        return tuple(c)
    tint(jw, jaw_col)
    sj = Surf([jw]); jo = [jw]
    def ltooth(x, y, L, r, lean=0.0):
        h = sj.ray((x, y, 1.0), (0, 0, -1))
        if h: jo.append(fang(h[0] - V((0, 0, .02)), (lean * (1 if x > 0 else -1), -.08, 1), L, r, toward=(0, 1, 0), bend=.14, name='tooth'))
    for sx in (-1, 1):
        ltooth(sx * .085, -.955, .20, .04)
        for y, L in ((-.83, .09), (-.69, .12), (-.55, .09), (-.41, .09)):
            ltooth(sx * float(np.interp(y, [-.95, -.82, -.42, .06], [.085, .115, .16, .21])), y, L, .03, .08)
        jo.append(fang((sx * .10, -.62, -.07), (sx * .3, .55, -.8), .26, .045, 'bone', bend=.25, toward=(0, 1, 0), name='chin', tone=HORN))
    place(jo, Mj); out += jo
    out.append(blob((0, -.26, -.235), (.17, .20, .07), 'dark', name='gullet'))
    out.append(blob((0, -.38, -.25), (.085, .10, .035), 'glow', name='throat'))
    for y, z, h in ((-.22, .225, .50), (.0, .235, .70), (.22, .20, .84)):                # the crest begins between the horns
        out.append(flame_blade((0, y, z - .04), (0, .25, 1), (0, 1, 0), h, h * .46, 'house', thick=.42, lean=.32, wave=.09, phase=y, seg=6, name='crest'))
        out.append(flame_blade((0, y, z - .01), (0, .25, 1), (0, 1, 0), h * .25, h * .18, 'glow', thick=1.0, lean=.2, wave=0, name='ember'))
    return out
Mh = T(.07, -.78, 4.37 + g) @ R(-9, 'Z') @ R(30, 'X') @ S(1.36)
n0 = tri_count(); head = wyrm_head(); place(head, Mh); print('HEAD', tri_count() - n0)

if QUICK:
    qlook('', ((-90, 4), (0, 8), (-38, 14)), size=(560, 640), clay=True)
    qlook('b', ((148, 14), (12, 45), (90, 60)), size=(560, 640), clay=False)
print('TRIS', tri_count())
if not QUICK: finish('pyre-wyrm', 'eidolon')
