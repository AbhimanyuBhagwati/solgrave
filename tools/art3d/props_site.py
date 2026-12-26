"""The dais a piece stands on (`site`): a dark stone disc with an inlaid sun in gold.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_site.py -- site

The top is exactly flat at Z = 0.18 (the game seats pieces at that height). The inlay is cut into the top, not laid
over it: stone and gold share their borders vertex for vertex, so nothing can flicker.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

def zipper(A, B):
    """Triangles between two closed rings of (index, angle) seen from above: A inside, B outside, both anticlockwise."""
    f = []; na, nb = len(A), len(B); i = j = 0
    ang = lambda L, k: L[k % len(L)][1] + (TAU if k >= len(L) else 0)
    while i < na or j < nb:
        if j >= nb or (i < na and ang(A, i + 1) <= ang(B, j + 1)):
            f.append((A[i % na][0], B[j % nb][0], A[(i + 1) % na][0])); i += 1
        else:
            f.append((A[i % na][0], B[j % nb][0], B[(j + 1) % nb][0])); j += 1
    return f

def site():
    rnd = begin('site')
    H = .18; RAYS = 10; A0 = math.radians(18)                # a long ray points straight to the front (-Y) and to the back
    R_STAR_IN, R_STAR, R_RING0, R_RING1, R_SHORT, R_LONG, R_TOP, R_CHAM, R_FOOT = .25, .56, 1.50, 1.585, 1.88, 2.06, 2.19, 2.275, 2.30
    W = math.radians(3.3)                                    # half width of a ray at its foot
    step = TAU / RAYS
    sv, sf, tv, tf = [], [], [], []                          # stone and trim: vertices and faces
    def P(r, a, z=H): return (r * math.cos(a), r * math.sin(a), z)
    def S_(r, a, z=H): sv.append(P(r, a, z)); return len(sv) - 1
    def T_(r, a, z=H): tv.append(P(r, a, z)); return len(tv) - 1

    # the sun at the centre: a ten-pointed star
    c = T_(0, 0); star = [T_(R_STAR if k % 2 == 0 else R_STAR_IN, A0 + k * step / 2) for k in range(2 * RAYS)]
    tf += [(c, star[k], star[(k + 1) % len(star)]) for k in range(len(star))]
    # stone between the star and the ring
    ring_angles = sorted(A0 + k * step / 2 + s * W for k in range(2 * RAYS) for s in (-1, 1))      # the feet of the 20 rays
    A = [(S_(R_STAR if k % 2 == 0 else R_STAR_IN, A0 + k * step / 2), A0 + k * step / 2) for k in range(2 * RAYS)]
    B = [(S_(R_RING0, a), a) for a in ring_angles]
    sf += zipper(A, B)
    # the gold ring
    r0 = [T_(R_RING0, a) for a in ring_angles]; r1 = [T_(R_RING1, a) for a in ring_angles]; n = len(r0)
    tf += [(r0[k], r1[k], r1[(k + 1) % n], r0[(k + 1) % n]) for k in range(n)]
    # rays (long and short in turn) and the stone between them
    outer = [S_(R_LONG, A0 + k * step / 4) for k in range(4 * RAYS)]                                 # every 9 degrees
    for k in range(2 * RAYS):
        a = A0 + k * step / 2; long = k % 2 == 0; ra = R_LONG if long else R_SHORT
        tf.append((T_(R_RING1, a - W), T_(ra, a), T_(R_RING1, a + W)))
        an = a + step / 2; rn = R_SHORT if long else R_LONG                                         # the next ray
        poly = [S_(R_RING1, a + W), S_(R_RING1, an - W)]
        if not long: poly += [outer[(2 * k + 2) % len(outer)], outer[(2 * k + 1) % len(outer)], outer[(2 * k) % len(outer)], S_(ra, a)]
        else: poly += [S_(rn, an), outer[(2 * k + 2) % len(outer)], outer[(2 * k + 1) % len(outer)], outer[(2 * k) % len(outer)]]
        sf.append(tuple(reversed(poly)))
    # rim: margin, a worn chamfer, the wall
    N = 4 * RAYS; wear = [rnd.uniform(-.012, .012) for _ in range(N)]
    for k in (3, 17, 30): wear[k] -= .035                                                           # three small chips
    rows = [outer,
            [S_(R_TOP + wear[k] * .6, A0 + k * step / 4) for k in range(N)],
            [S_(R_CHAM + wear[k] * .3, A0 + k * step / 4, H - .062 + wear[k] * .4) for k in range(N)],
            [S_(R_FOOT, A0 + k * step / 4, 0) for k in range(N)]]
    for a_, b_ in zip(rows, rows[1:]): sf += [(a_[k], b_[k], b_[(k + 1) % N], a_[(k + 1) % N]) for k in range(N)]
    tint = np.ones((len(sv), 3))                              # the rim: a pale worn edge, a darker wall
    tint[rows[1]] = 1.13; tint[rows[2]] = .93; tint[rows[3]] = .78
    mesh(sv, sf, 'stone_dark', 'auto', name='dais', tint=tint)
    mesh(tv, tf, 'trim', 'auto', name='inlay')
    return finish()

run({'site': site})
