"""The narration of "Solgrave - how to play", line by line.

Every rule is the game's own: the rules text the game shows (js/ui.js, lines 886 to 905), the numbers in
js/engine.js, and promo/BRIEF.md. The source of each line is beside it.

A line is written as the caption shows it; {shown|spoken} gives the voice other words for the same thing.
tour.py places the lines in time; `python3 script.py` prints them as a list for voice.py.
"""

CHAPTERS = [
    ('story', 'The dying sun'),
    ('houses', 'The four houses'),
    ('draft', 'The draft'),
    ('move', 'Your move'),
    ('raid', 'A raid'),
    ('tracks', 'The three tracks'),
    ('night', 'Nightfall'),
    ('win', 'How you win'),
]

L = dict(
    # ── 1. the story ── ui.js 887 (the lead of the rules), BRIEF "The game"
    sun="The sun is dying.",
    four="Four houses fight for its last Light, over three Dusks.",
    most="The house with the most Light at the end wins.",
    solgrave="This is Solgrave: one player against three computer-played houses.",

    # ── 2. the four houses ── engine.js 21-30 (HOUSES: epithet, perk), 149-151 (one Champion of 3, six Blades of 1)
    houses="Each house has one rule of its own.",
    vael="Vael, the Sunforged: its Champion has {+1|plus one} strength.",
    morrow="Morrow, the Mourners: {+1|plus one} Light for each of its pieces on the Pyre at Nightfall.",
    thorne="Thorne, the Reavers: {+1|plus one} strength in raids it declares.",
    ilex="Ilex, the Wayfarers: its marches cost no Flame.",
    pieces="Every house has one Champion, strength {3|three}, and six Blades, strength {1|one}.",

    # ── 3. the draft ── ui.js 889-890
    dealt="Each Dusk, you are dealt six cards.",
    keep="Keep one, pass the rest on, and repeat until you hold five.",
    clash="Clash cards add strength in a raid.",
    vows="Vows are secret goals, scored at Nightfall.",
    rites="Rites cost Flame, and give lasting powers, or summon an Eidolon: a great creature.",

    # ── 4. your move ── ui.js 891-896
    turns="Then houses take one action at a time, until all have passed.",
    muster="You can muster: pay a piece's Flame to place it in any province with room.",
    cost="A Blade costs {1|one} Flame. A Champion costs {2|two}.",
    march="March: pay {1|one} Flame to move pieces to a neighbouring province.",
    card="Play a card: a Rite or a Vow from your hand.",
    raid="Raid: it is free. Pick an unraided province where you have a piece.",
    passing="Or pass: you are out until Nightfall.",

    # ── 5. a raid ── ui.js 897-898; engine.js 376 (the Light is the winner's own Renown)
    fights="In a raid, every house with pieces in the province fights.",
    commit="Each may commit one Clash card, face down.",
    highest="The highest total strength wins the province's prize, and Light equal to its Renown.",
    pyre="All losing pieces go to the Pyre.",
    tie="A tie for first destroys everyone.",
    once="Each province can be raided once per Dusk.",

    # ── 6. the three tracks ── ui.js 900-901; engine.js 7-12
    flame="Flame: what you can spend each Dusk.",
    renown="Renown: Light for each raid you win.",
    host="Host: how many pieces you may have on the map.",
    raise_="Raise them with raid prizes and kept vows.",
    pay="At the end, high tracks pay {4, 9 or 15|four, nine or fifteen} Light.",

    # ── 7. Nightfall ── ui.js 899; engine.js 19 (2, 3, 4), 156 and 164 (the doomed province is fixed from the start),
    #    ui.js 203-204 (the top left always reads "Nightfall takes X, then Y")
    night="When all have passed, Nightfall. Vows are checked.",
    umbra="Then the Umbra swallows the doomed province, for good.",
    taken="Every piece there is taken, and its house gains {2, 3 or 4|two, three or four} Light per piece, by Dusk.",
    returns="Every piece on the Pyre then earns {1|one} Light, and returns to its reserve.",
    smaller="Every Nightfall, the map grows smaller.",
    shown="But never by surprise. The game always shows which province is doomed, and which is next.",

    # ── 8. how you win, and looking around ── ui.js 887, 902 and 488-491 (the keys); BRIEF "Looking around"
    win="After the third Nightfall, the house with the most Light wins the game.",
    look="To look around: drag to move, scroll to zoom, right-drag or Shift-drag to turn.",
    keys="Press M to muster, R to march, and A to raid.",

    # ── the end ──
    # BRIEF, correction 5: to play, a person gets the project from GitHub; it then runs in a web browser
    end="Solgrave. Get it on GitHub, and play it in your browser.",
)

if __name__ == '__main__':
    import json
    import sys
    json.dump(list(L.values()), open(sys.argv[1], 'w') if len(sys.argv) > 1 else sys.stdout, indent=0, ensure_ascii=False)
