"""Kit self-test: one of every helper in a row. Run it dry; it is not a model of the game.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_test.py -- kit-test-a dry     (also kit-test-b)
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import *

def test_a():
    """Stonework and building parts."""
    rnd = begin('kit-test-a')
    box(1.2, .8, .6, 'stone', bevel=.04, M=T(-7, 0, 0))
    box(.9, .9, 1.4, 'stone_dark', bevel=.05, taper=.7, M=T(-7, 0, .6))
    move(column(.35, 3.2, 'stone'), T(-5, 0, 0))
    move(column(.3, 2.4, 'stone', flutes=0, capital=False), T(-5, -1.6, 0))
    move(arch(1.1, .45, .7, n=9), T(-2.2, 0, 1.6))
    box(.5, .7, 1.6, 'stone', bevel=.03, M=T(-3.55, 0, 0)); box(.5, .7, 1.6, 'stone', bevel=.03, M=T(-.85, 0, 0))
    wall((.6, 0, 0), (3.6, 0, 0), 2.0, .5, 6, 5, seed=1)
    masonry(round_fn(1.0, .9, 2.6, centre=(5.5, 0)), 8, 9, wrap=True, useg=2, seed=2)
    plates(cone_fn(1.25, 1.3, 2.6, centre=(5.5, 0)), 5, [14, 12, 10, 8, 5], seed=3, wrap=True)
    plates(slope_fn((.5, -.4, 2.0), (3.7, -.4, 2.0), (0, .7, .9)), 5, 9, seed=4, thick=.03)
    beam((.6, -.45, 0), (.6, -.45, 2.1), .16, .16, bevel=.015)
    move(bell(.5, .7), T(8, 0, 2.2)); beam((7.2, 0, 2.3), (8.8, 0, 2.3), .14, .14)
    move(flame(.25, .7, seed=1), T(8, -1.5, .5)); lathe([(0, 0), (.4, 0), (.45, .3), (.3, .5), (0, .5)], 'dark', 10, M=T(8, -1.5, 0))
    return finish()

def test_b():
    """Nature parts."""
    rnd = begin('kit-test-b')
    rock(1.0, seed=2, M=T(-6, 0, 0)); rock(.6, seed=5, M=T(-4.6, -.8, 0))
    for i in range(5):
        a = i * 1.3; crystal(1.2 + i * .5, .22 + i * .03, seed=i, lean=.1 * math.sin(a), M=T(-2.5 + .5 * math.cos(a), .5 * math.sin(a), 0) @ R(12 * math.cos(a), 'X') @ R(12 * math.sin(a), 'Y'))
    rings = [ring(9, 1.1 - .12 * j + .15 * math.sin(j * 2.1), j * .7, phase=.2 * j, centre=(.6, 0)) for j in range(7)]
    loft(rings, 'rock', shade='flat')
    sk = skeleton(3, dict(len=2.0, r0=.3, r1=.2, n=5, bend=.1), [
        dict(count=(4, 4), at=(.7, 1.), len=(1.4, 1.9), ratio=.62, taper=.5, angle=(40, 60), n=4, bend=.15, pull=(0, 0, .1)),
        dict(count=(2, 2), at=(.5, 1.), len=(.7, 1.0), ratio=.6, taper=.4, angle=(30, 50), n=3, bend=.2)], origin=(4.5, 0, 0))
    limbs_mesh(sk, 'bark')
    for k, (p, d) in enumerate(limb_tips(sk, 1)): clump(p + Vector((0, 0, .25)), (1.0, 1.0, .6), 'blossom', seed=k)
    clump((8, 0, .6), (.9, .8, .6), 'leaf', seed=9); clump((8.6, .3, .45), (.6, .6, .45), 'leaf', seed=10)
    tube([(8, -1.5, 0), (8.1, -1.5, .8), (8.4, -1.5, 1.5)], [.12, .08, 0], 'bark', 5)
    return finish()

run({'kit-test-a': test_a, 'kit-test-b': test_b})
