"""Solgrave - how to play: the film.

Every picture of the game is a real capture: stills of one whole game played by real clicks (build/caps: seed 256, as
House Morrow), my clips of that game's First Dusk (clips/), and the clips of the world alone from promo/footage
(promo/footage/clips). stage.py puts them on the stage; the spoken lines and their sources are in script.py.
Where a clip of mine is not made yet, a still of the same moment stands in.
"""
import sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from stage import *

VAEL, MORROW, THORNE, ILEX = 'f0b23c', '9a7bff', 'e5484d', '2fc6a4'
HOUSE = (VAEL, MORROW, THORNE, ILEX)


def from_dark(t1):
    o = plate(hud, -80, -80, 2080, 1240, '05040a', z=1.2, blend=True, name='from dark')
    show(o, 0, t1)
    fade(o, .2, t1, 0.)


def path(d, c0, key, a=0., b=1e9):
    """Where a piece is on the screen while a clip plays: [(film time, x, y)]."""
    return [(c0 + tt, w[key][0], w[key][1]) for tt, w in d['where'] if a <= tt <= b and len(w.get(key) or ()) == 2]


# ═════ 1 · The dying sun ═════════════════════════════════════════════════════
chapter(0, 0, card=False)
music(0, 'music-play')
from_dark(1.1)
push(0, 3.5, FULL, (960, 505, 1800))
play('title', 0, fallback='title', pointer=False)
t = line('sun', 1.15)
t = max(t, 3.5)

cut(t, *FULL)
foot('world-overview', t)
t = line('four', t + .2)

H8 = J('d1-t8')['houses']
cut(t, *around(union(*[h['box'] for h in H8]), 1240, up=.1))
still('d1-t8', t)
t = line('most', t + .2)
for i, h in enumerate(H8):
    mark(at('most', .3) + i * .1, at('most', 1) + .22, h['light'], pad=6)

view(t - .1, t + 1.0, *WIDE)
t = line('solgrave', t + .15)
mark(at('solgrave', .32), at('solgrave', .62), H8[0]['box'], pad=5)
for i in (1, 2, 3):
    mark(at('solgrave', .63) + (i - 1) * .12, at('solgrave', 1) + .3, H8[i]['box'], pad=4, col=HOUSE[H8[i]['h']])

# ═════ 2 · The four houses ═══════════════════════════════════════════════════
tc = t
HT = {k: J(k)['thouses'] for k in ('title', 'title-morrow', 'title-thorne', 'title-ilex')}
V2 = around(union(*[union(h['box'], h['fig']) for h in HT['title']]), 1180, up=.44)
cut(tc + .3, *V2)
still('title', tc + .3)
t = chapter(tc, 1)
ptr(t - .3, t - .3, 1490, 880)
t_seen = t - .3
t = line('houses', t)
for i, (k, name) in enumerate((('vael', 'title'), ('morrow', 'title-morrow'), ('thorne', 'title-thorne'), ('ilex', 'title-ilex'))):
    if i:                                                   # the hand chooses the next house, as on the real title screen
        b = HT['title'][i]['box']
        ptr(t - .6, t - .14, b[0] + b[2] * .8, b[1] + 22)     # beside the house's emblem, clear of its name
        tap(t - .1)
        still(name, t - .07, fade=.14)
    t = line(k, t, tint=HOUSE[i])
    mark(at(k, .36), at(k, 1) + .2, HT[name][i]['perk'], pad=8, col=HOUSE[i])
seen(t_seen, t - .25)

# the real figures: my Champion and two Blades in Vigil Spires
tp = t
cut(tp, *FULL)
cl, c0 = run('closeups', tp, tp, until=tp + 5.6, fallback='d1-figures', pointer=False)
t = line('pieces', tp + .3)
if c0 is not None and cl['where']:
    ids = sorted(cl['where'][0][1])
    champ = [k for k in ids if k.endswith('-c')]
    blades = sorted([k for k in ids if '-b' in k], key=lambda k: -cl['where'][0][1][k][0])
    if champ:
        label(at('pieces', .2), tp + 5.5, path(cl, c0, champ[0], 0, 5.6), 'Champion · strength 3', side=-1)
    if blades:
        label(at('pieces', .62), tp + 5.5, path(cl, c0, blades[0], 0, 5.6), 'Blade · strength 1', side=1)
t = max(t, tp + 5.5)

# ═════ 3 · The draft ═════════════════════════════════════════════════════════
tc = t
P = J('d1-draft-1')['pack']
V3 = (960, 585, 1420)
cut(tc + .3, *V3)
t = chapter(tc, 2)
dr, c0 = run('draft', tc + .3, t - .15, until=t + 2.75, fallback='d1-draft-1', pointer=False)      # the six cards are dealt as the line begins
t = line('dealt', t)
mark(at('dealt', .5), at('dealt', 1) + .25, union(*[c['box'] for c in P]), pad=12)

still('d1-draft-1', t - .1)                                # the same moment, sharp enough to go close
view(t - .1, t + .75, *around(P[1]['box'], 800))
t = line('clash', t + .15)
mark(at('clash', .16), at('clash', 1) + .2, P[1]['box'], pad=6, r=12)

view(t - .2, t + .6, *around(P[0]['box'], 800))
t = line('vows', t + .1)
mark(at('vows', .12), at('vows', 1) + .2, P[0]['box'], pad=6, r=12)

view(t - .2, t + .75, *around(union(P[4]['box'], P[5]['box']), 940))
t = line('rites', t + .15)
mark(at('rites', .03), at('rites', .30), P[4]['gem'], pad=5, r=28)
mark(at('rites', .31), at('rites', .56), P[4]['body'], pad=4)
mark(at('rites', .57), at('rites', .84), P[5]['box'], pad=6, r=12)
ts = at('rites', .83)                                      # "a great creature": the Glass Seraph a rival summoned into Glasswaste
t = at('rites', 1) + 1.0
cut(ts, *FULL)
cl = info('closeups')
if cl['ok']:
    s0 = cl['the Glass Seraph in view'] + .25
    play('closeups', ts, src=s0, dur=t - ts, pointer=False)
    p = path(cl, ts - s0, 'eidolon', s0 - .3, s0 + t - ts + .3)
    if p:
        label(ts + .3, t - .05, p, 'Eidolon · Glass Seraph', side=-1)
else:
    still('d1-seraph-b', ts)

tk = t                                                     # keep one, pass the rest on
cut(tk, *V3)
if dr['ok']:
    s0 = dr['picks'] - .2
    a_end = dr['kept 2'] + .8                              # the first two picks as they happen ...
    b0 = dr['kept 5'] - .55                                # ... then on to the fifth, and the hand of five
    play('draft', tk, src=s0, dur=a_end - s0)
    tb = tk + a_end - s0
    play('draft', tb, src=b0, fade=.25, quiet_after=dr['kept 5'] + 1.0)
    t = line('keep', tk + (dr['kept 1'] - s0) - .55)
    th = tb + (dr['kept 5'] - b0) + 1.25                   # the sheet has closed
    hand = union(*[c['box'] for c in J('d1-t1')['hand']])
    view(th - .5, th + .4, *around(hand, 1500, up=.66, low=200))
    mark(th + .3, th + 1.5, [hand[0], hand[1], hand[2], 1080 - hand[1]], pad=8)
    t = max(t, th + 1.55)
else:
    seen(tk - .1, tk + 5.6)
    ptr(tk - .1, tk - .1, 1570, 800)
    t = line('keep', tk + .15)
    for n in range(1, 6):
        a, b = J('d1-draft-%d' % n), J('d1-draft-%d-kept' % n)
        kept = next(c for c in b['pack'] if 'chosen' in c['cls'])['id']
        x, y = mid(next(c for c in a['pack'] if c['id'] == kept)['box'])
        tn = tk + .7 + (n - 1) * .95
        if n > 1:
            still('d1-draft-%d' % n, tn - .5, fade=.15)
        ptr(tn - .42, tn - .08, x + 20, y + 40)
        tap(tn, 'draft', .8)
        sfx(tn + .45, 'card', .6)
        still('d1-draft-%d-kept' % n, tn + .05, fade=.1)
    still('d1-t1', tn + .65, fade=.3)
    hand = union(*[c['box'] for c in J('d1-t1')['hand']])
    view(tn + .5, tn + 1.3, *around(hand, 1500, up=.66, low=200))
    mark(tn + 1.2, tn + 2.3, [hand[0], hand[1], hand[2], 1080 - hand[1]], pad=8)
    t = max(t, tn + 2.35)

# ═════ 4 · Your move ═════════════════════════════════════════════════════════
tc = t
cut(tc + .3, *WIDE)
t = chapter(tc, 3)
t0 = t                                                     # where the first line begins
tm = t0 + length('turns') + .32                            # where "You can muster" begins: the hand sets off then
d, c0 = run('muster', tc + .3, tm + .05, 'go', fallback='d1-t1', quiet_after=info('muster').get('placed', 0) + 1.0)
t = line('turns', t0)
mark(at('turns', .08), at('turns', .6), box('d1-t1', '#prompt'), pad=5)
mark(at('turns', .62), at('turns', 1) + .2, box('d1-t1', '#actions'), pad=5)
t = line('muster', tm)
if c0 is None:                                             # stills of the same move
    still('d1-t1-muster-targets', at('muster', .3), fade=.2)
    still('d1-t1-muster-light', at('muster', .72), fade=.15)
    sfx(at('muster', .72), 'muster', .8)
    still('d1-t1-muster-landed', at('muster', .9), fade=.25)
else:
    t = max(t, c0 + d['placed'] + 1.5)

CH = J('d1-t2')['chips']
cut(t - .05, *around(box('d1-t2', '#reserve'), 820, up=.42))
still('d1-t2', t - .05)
t = line('cost', t + .15)
mark(at('cost', .02), at('cost', .5), next(c for c in CH if 'blade' in c['cls'])['box'], pad=4, r=26)
mark(at('cost', .53), at('cost', 1) + .2, next(c for c in CH if 'champion' in c['cls'])['box'], pad=4, r=26)

cut(t - .05, *WIDE)
d, c0 = run('march', t - .05, t + .1, 'go', fallback='d1-t4-march-pick')
t = line('march', t + .1)
if c0 is None:
    still('d1-t4-marching', at('march', .7), fade=.2)
    sfx(at('march', .7), 'march', .8)
else:
    t = max(t, c0 + d['to'] + 1.0)

d, c0 = run('cards', t - .05, t + .1, 'go', fallback='d1-t5-vow-hover', quiet_after=info('cards').get('sworn', 0) + .3)
t = line('card', t + .1)
if c0 is None:
    still('d1-t5-vow', at('card', .62), fade=.2)
    sfx(at('card', .62), 'vow', .8)
else:
    t = max(t, c0 + d['sworn'] + 1.3)

d, c0 = run('raidfree', t - .05, t + .1, 'go', fallback='d1-t7-raid-targets')
t = line('raid', t + .1)
if c0 is None:
    still('d1-t7-raid-free', at('raid', .8), fade=.2)
    sfx(at('raid', .8), 'horn', .8)
else:
    t = max(t, c0 + d['province'] + 1.3)                     # before a rival's horn sounds

cut(t - .05, *around(box('d1-t8', '#actions'), 820, up=.5))
still('d1-t8', t - .05)
t = line('passing', t + .15)
mark(at('passing', .08), at('passing', 1) + .25, box('d1-t8', '#actPass'), pad=4)

# ═════ 5 · A raid ════════════════════════════════════════════════════════════
tc = t
music(tc, 'music-battle')
cut(tc + .3, *WIDE)
t = chapter(tc, 4)
ba = info('battle')
ba, c0 = run('battle', tc + .3, t + .2, 'raid', fallback='d1-fight-1-pick', pointer_to=ba.get('committed', 0) + .6)
F = lambda m: c0 + ba[m]
SP, SS, SR = (J('d1-fight-1-' + k)['sides'] for k in ('pick', 'shown', 'result'))
VB = (960, 854, 1100)                                      # close on the battle sheet: its lowest line stands just above the caption
t = line('fights', t)
if c0 is None:
    for s in SP:
        mark(at('fights', .45), at('fights', 1) + .2, s['box'], pad=4)
    t = line('commit', t)
    mark(at('commit', .2), at('commit', 1) + .1, box('d1-fight-1-pick', '.b-picks'), pad=6)
    still('d1-fight-1-down', t - .15, fade=.15)
    sfx(t - .15, 'card', .6)
    t = line('highest', t + .2)
    still('d1-fight-1-shown', at('highest', .1), fade=.15)
    for s in SS:
        mark(at('highest', .16), at('highest', .5), s['total'], pad=5)
    still('d1-fight-1-result', at('highest', .56), fade=.2)
    sfx(at('highest', .5), 'clash', 1.)
    mark(at('highest', .62), at('highest', 1) + .2, box('d1-fight-1-result', '.b-result'), pad=6)
    t = line('pyre', t)
    mark(at('pyre', .1), at('pyre', 1) + .25, box('d1-fight-1-result', '.b-result'), pad=6)
else:
    view(F('sheet') + .25, F('sheet') + 1.15, *VB)           # who fights: the two sides on the sheet
    for s in SP:
        mark(F('sheet') + .5, F('sheet') + 1.75, s['box'], pad=4)
    t = line('commit', max(t, F('sheet') + .75))
    mark(at('commit', .3), F('committed') + .05, box('d1-fight-1-pick', '.b-picks'), pad=6)
    t = line('highest', max(t, F('committed') + .4))
    for s in SS:
        mark(F('turned') + .3, F('turned') + 1.2, s['total'], pad=5)
    view(F('turned') + 1.1, F('turned') + 2.0, *WIDE)        # back, to see the pieces fight
    view(F('result') + .25, F('result') + 1.15, *VB)         # and close again: what the winner gets
    mark(F('result') + 1.2, F('result') + 3.75, box('d1-fight-1-result', '.b-result'), pad=6)
    t = line('pyre', max(t, F('result') + 1.2))
    t = max(t, F('result') + 3.8)

cut(t - .05, *(VB if c0 is not None else WIDE))
still('d3-fight-3-result', t - .05)                        # a tie, from the Third Dusk of the same game
t = line('tie', t + .15)
for s in J('d3-fight-3-result')['sides']:
    mark(at('tie', .12), at('tie', 1) + .25, s['total'], pad=5)
mark(at('tie', .5), at('tie', 1) + .25, box('d3-fight-3-result', '.b-result'), pad=6)

cut(t - .05, *WIDE)
still('d1-fight-1-after', t - .05)
t = line('once', t + .15)
for i, p in enumerate([p for p in J('d1-fight-1-after')['plates'] if p['tag']][:5]):
    mark(at('once', .28) + i * .1, at('once', 1) + .25, p['tag'], pad=5)

# ═════ 6 · The three tracks ══════════════════════════════════════════════════
tc = t
music(tc, 'music-play')
TP = J('d1-track')['tp']
V6 = around(box('d1-track', '.track-pick'), 1080, up=.44)
cut(tc + .3, *V6)
still('d1-track', tc + .3)
t = chapter(tc, 5)
for i, k in enumerate(('flame', 'renown', 'host')):
    t = line(k, t)
    mark(at(k, 0) - .02, at(k, 1) + .2, TP[i]['box'], pad=3)

KEPT = [846, 464, 228, 24]                                 # "Your Vow of Vigil Spires was kept." in the dialog (measured on the still)
PL = [p for p in J('d1-t1')['plates'] if p['prize']]
cut(t - .05, 960, 540, 1560)                               # raid prizes: what each province gives its raider
still('d1-t1', t - .05)
t = line('raise_', t + .12)
for i, p in enumerate(PL):
    mark(at('raise_', .12) + i * .07, at('raise_', .56), p['prize'], pad=4)
tv = at('raise_', .58)                                      # ... and kept vows
cut(tv, *V6)
still('d1-track', tv)
mark(tv + .2, at('raise_', 1) + .3, KEPT, pad=6)

E = J('end')['end']
cut(t - .05, 960, 645, 820)
still('end', t - .05)
t = line('pay', t + .15)
mark(at('pay', .32), at('pay', 1) + .3, E[0]['cells'][2], pad=6)
mark(at('pay', .46), at('pay', 1) + .3, E[1]['cells'][2], pad=6)

# ═════ 7 · Nightfall ═════════════════════════════════════════════════════════
tc = t
music(tc, 'music-dusk3')
cut(tc + .3, *FULL)
t = chapter(tc, 6)
nf, c0 = run('nightfall', tc + .3, t - .2, fallback='d1-night-banner')
LG = J('d1-ledger')['lg']
VL = around(box('d1-ledger', '.ledger'), 1240, up=.44)
t = line('night', t)
if c0 is None:
    still('d1-swallow-0', t - .1, fade=.3)
    sfx(t + .6, 'swallow', .8)
    t = line('umbra', t)
    for i in (1, 2, 3, 4):
        still('d1-swallow-%d' % i, at('umbra', .2 + .22 * i), fade=.3)
    t = line('taken', t + .5)
    tl = at('taken', .42)
else:
    t = line('umbra', max(t, c0 + nf['swallow'] - 1.0))
    t = line('taken', max(t, c0 + nf['swallow'] + 3.3))
    tl = max(c0 + nf['ledger'] + .6, at('taken', .4))
cut(tl, *VL)
still('d1-ledger', tl)
mark(tl + .25, at('taken', 1) + .25, LG[0]['cells'][2], pad=5)
mark(tl + .5, at('taken', 1) + .25, LG[3]['cells'][2], pad=5)
t = max(t, tl + 1.6)

t = line('returns', t)
mark(at('returns', .08), at('returns', 1) + .25, LG[0]['cells'][3], pad=5)
for i in (2, 3, 4):
    mark(at('returns', .3) + (i - 2) * .12, at('returns', 1) + .25, LG[i]['cells'][3], pad=5)

cut(t - .05, *FULL)
still('d1-overview', t - .05)
t = line('smaller', t + .15)
still('d2-overview', at('smaller', .25), fade=.55)
still('d3-overview', at('smaller', .72), fade=.55)
t = max(t, at('smaller', .72) + 1.3)

DOOM = next(p for p in J('d1-t1')['plates'] if p['doom'])
cut(t - .05, 530, 300, 1100)
still('d1-t1', t - .05)
t = line('shown', t + .15)
mark(at('shown', .27), at('shown', 1) + .3, box('d1-t1', '.age-doom'), pad=7)
mark(at('shown', .58), at('shown', 1) + .3, union(DOOM['name'], DOOM['doom']), pad=7)

# ═════ 8 · How you win ═══════════════════════════════════════════════════════
tc = t
music(tc, 'music-end')
cut(tc + .3, *around(box('end', '.endbox'), 1300, up=.45))
still('end', tc + .3)
t = chapter(tc, 7)
sfx(t - .35, 'victory', .4)
t = line('win', t)
mark(at('win', .46), at('win', 1) + .3, E[0]['box'], pad=4)

cut(t - .05, *FULL)
lk, c0 = run('look', t - .05, t + .1, until=None, fallback='d1-overview')
t = line('look', t + .1)
if c0 is not None:
    m = lambda k: c0 + lk[k]
    hint(m('drag: the land moves') - .15, m('scroll: closer') - .1, 'drag: move')
    hint(m('scroll: closer'), m('right-drag: the view turns') - .1, 'scroll: zoom')
    hint(m('right-drag: the view turns'), m('H: the whole board comes back') - .1, 'right-drag or Shift-drag: turn')
    hint(m('H: the whole board comes back'), m('H: the whole board comes back') + 2.0, 'the whole board again', cap='H')
    t = max(t, m('H: the whole board comes back') + 2.05)

A = {k: box('d1-t4', k) for k in ('#actMuster', '#actMarch', '#actRaid')}      # a turn on which all three are open to me
cut(t - .05, *around(box('d1-t4', '#actions'), 760, up=.5))
still('d1-t4', t - .05)
t = line('keys', t + .15)
mark(at('keys', .1), at('keys', .42), A['#actMuster'], pad=3)
mark(at('keys', .45), at('keys', .7), A['#actMarch'], pad=3)
mark(at('keys', .73), at('keys', 1) + .3, A['#actRaid'], pad=3)

# ═════ the end card ══════════════════════════════════════════════════════════
te = t + .1
cut(te, *FULL)
foot('world-title', te)
end = end_card(te, hold=8.0)
line('end', te + 1.2, cap=False)
CHAPS.append((round(te, 3), 'Solgrave'))

done(end, 'Solgrave - how to play')
