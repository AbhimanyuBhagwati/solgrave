#!/bin/sh
# Cuts the real footage (promo/footage/clips/, made by promo/footage/capture.mjs) into the pictures the film plays:
# build/clips/NAME/0001.jpg … at 30 pictures a second, colours kept exact (see prep.py).   sh clips.sh
cd "$(dirname "$0")" || exit 1
C=../footage/clips
nice -n 8 python3 prep.py clip world-title "$C/world-title.mp4" || exit 1      # the title view: the island against the eclipsed sun
nice -n 8 python3 prep.py clip island "$C/world-overview.mp4" || exit 1        # the whole island, turning slowly
nice -n 8 python3 prep.py clip fight "$C/anim-fight.mp4" || exit 1             # a charge and three blows
nice -n 8 python3 prep.py clip turn "$C/game-turn.mp4" || exit 1               # a real game: muster, march, a rite, by real clicks
nice -n 8 python3 prep.py clip swallow "$C/anim-swallow.mp4" || exit 1         # the Umbra takes a province
nice -n 8 python3 prep.py clip raid "$C/game-raid.mp4" 8.8 6.4 || exit 1       # a real raid: the cards turn, 9 against 8, the fight
echo "all cut $(date '+%H:%M:%S')"
