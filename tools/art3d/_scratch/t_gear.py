import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import *
begin('thorne')
x = -5.5
def nxt(d=1.0):
    global x; x += d; return T(x, 0, 1.5)
spear(nxt()); glaive(nxt(), barbs=2); scythe(nxt()); scythe(nxt(1.2), war=False); axe(nxt(1.6)); axe(nxt(1.2), double=True)
staff(nxt()); staff(nxt(.9), top='crook'); bow(nxt(.9)); buckler(nxt(1.0) @ T(0, 0, .5), spikes=7); lantern(nxt(.9) @ T(0, 0, 1)); bell(nxt(.8) @ T(0, 0, .8), handle=.3)
flail(nxt(.9)); sword(nxt(1.2)); kite_shield(nxt(1.3)); cone(nxt(1.0), .1, .5, bend=.3); crystal(nxt(.5), .8, .15); flame(nxt(.5)); leaf(nxt(.5))
torus(nxt(.8), .3, .04); chain([(x + .5, 0, 3), (x + .9, 0, 1.5)])
quicklook(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gear.png'), views=((0, 5),), size=(1500, 520))
print('TRIS', tri_count())
