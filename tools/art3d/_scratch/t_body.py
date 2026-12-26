import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
which = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'rest'
begin('vael'); base('blade')
rig = Rig('blade')
if which == 'pose':
    rig.stance(feet={'L': (.5, -.45, 20), 'R': (-.45, .45, -40)}, crouch=.25, yaw=-15, lean=6)
    rig.torso(spine=(6, 0, 8), chest=(4, 0, 12), neck=(0, 0, 0), head=(-4, 0, -20))
    rig.arm('L', swing=(50, 60), bend=75)
    G = rig.at('chest', (-1.5, -1.3, -.1))
    rig.grip('R', G, (0.15, -.35, 1), r=.08)
    tube([G - V((0.15, -.35, 1)).normalized() * .35, G + V((0.15, -.35, 1)).normalized() * 2.2], .08 * rig.hu, 'wood', 8)
elif which == 'rest':
    rig.arm('L', swing=(36, 0), bend=0); rig.arm('R', swing=(36, 0), bend=0)
body(rig, {'torso': 'cloth', 'hips': 'leather', 'thigh': 'leather', 'shin': 'leather', 'uparm': 'skin', 'forearm': 'skin', 'neck': 'skin'}, hand_mat='skin')
boots(rig, cuff=.03)
head(rig)
print('TRIS', tri_count())
quicklook(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'body_%s.png' % which), views=((0, 8), (-38, 14), (90, 5), (148, 14)))
