# Solgrave footage

Real moving pictures of the real game, for the three films. The shot list the films asked for is complete
(31 clips, 26 December 2026). This page is rebuilt by the tool after every clip, so a clip added later appears
here too.

**Every clip:** 1920×1080, 60 frames a second, H.264 in `.mp4` (yuv420p, BT.709, crf 14: visually lossless; a
keyframe every half second, so an editor finds any frame quickly), no sound. How close a file is to the pictures
it was made from was measured on two test takes encoded as these clips are: 47.1 and 48.6 dB (PSNR of the
brightness, mean over the frames; `_work/encoder-test.json`).
The game was drawn at its best: `q=high`, every figure's full sculpt (`lod=0`), and the 3D world at 3840×2160, twice
the size of the clip in each direction, then brought down to 1920×1080.

Two ways of bringing it down were used, and the last table says which for each clip:

- **hero** (`world-title`, `world-overview`): the whole page on a double-density screen, each picture taken at
  3840×2160 without loss (PNG) and scaled down by ffmpeg (Lanczos). About 0.24 to 0.45 s a frame.
- **fast** (every other clip): the page at 1920×1080 with its 3D world still drawn at 3840×2160; the browser
  averages every four dots into one, and the picture is taken as a top-quality JPEG. 0.07 to 0.17 s a frame
  (0.12 on average over these clips; it depends on what else the computer is doing).
  The same frame of `anim-fight` made three ways was compared (pictures at 3840×2160 without loss, at 3840×2160
  as JPEG, and the fast way): the same average colour to within one step in 255, and no difference in sharpness
  that could be seen in an enlarged side-by-side (`_work/compare-fight.jpg`; the drifting motes differ, because
  each is a take of its own). The panels' letters are drawn directly at 1920×1080.

**Files for a clip `NAME`, all in `clips/`:**

| File | What it is |
|---|---|
| `NAME.mp4` | the clip: one continuous take |
| `NAME.jpg` | one good still from it (1920×1080) |
| `NAME.strip.jpg` | 16 frames spread along the clip, to find a moment without playing it |
| `NAME.cursor.json` | only for clips where a pointer moves: where it is in every frame (`x`, `y`, and `hand`: 1 when the page shows a hand), and every click with its time. A hidden browser draws no pointer, so draw one from this. |
| `NAME.events.json` | when it has something to say: which of the game's sound effects plays when (`assets/audio/NAME.mp3`), when the music changes, and named moments (`marks`) such as "the last blow" |
| `NAME.meta.json` | facts and the smoothness check for the clip |

Times in the `.json` files are seconds from the first frame; frame `i` is at `i/60` s.

**The rest of this folder:** `capture.mjs` (the capture tool) with `clock.js` (what it puts into the page);
`shots/*.mjs` (the shots); `find-game.cjs` and `find-end.cjs` (how the two games of the `game-*` clips were found:
they play the game in Node with its own rules); `encoder-test.py`; `manifest-head.md` (the top of this page);
`_work/` (the records of the tests named below, the logs of the runs, and what the tool needs while it works).

## Why the clips are even, and how that was proven

The clips were not filmed off a running game. The capture tool takes the page's clock away from the browser:
`performance.now`, `Date.now`, `requestAnimationFrame`, `setTimeout` and `setInterval` (the five clock calls the game
uses, read from `js/` on 26 December 2026) answer to the tool, and every CSS animation and transition of the panels is
held and moved by hand. For each frame the tool moves the page's time on by exactly 1/60 s, the game draws once, and
the picture is taken (`Page.captureScreenshot`). So the speed of the graphics chip, and whatever else was running,
cannot show in a clip.

Four proofs:

1. **The tool's self-test** (`node promo/footage/capture.mjs --selftest`, result in `_work/selftest.json`; run
   again at 05:15 on 26 December with the tool as it is now): in 60 steps the page got exactly 60 animation frames
   16.667 ms apart, a 100 ms timer fired at exactly 100 ms and a 50 ms timer 20 times, `Date.now` and
   `performance.now` moved exactly 1000 ms, the game drew exactly 60 frames and its own clock moved exactly 1 s;
   a one-second CSS fade stood exactly half-way 31 frames after it was set off (it starts with the next frame)
   and did not move during a real pause; and a frame in which the world was hidden came out black in exactly the
   picture taken after it (the picture shows the frame just drawn, not the one before).
2. **In every clip** the game's own frame counter went up by exactly one, and its clock by exactly 1/60 s, between
   every two pictures; no picture was byte-for-byte the same as the one before; and the finished file was read back
   frame by frame for black frames, for a frozen frame (steady change before and after, next to none between) and
   for jumps. The numbers are in the last table below. A "jump" is not a fault: it is a frame that differs much
   from the one before, as when a panel opens or a blow flashes. (`game-auto` is a time-lapse: there the game ran
   10 frames for every picture, and that is what was checked.)
3. **One clip recorded twice, and its pictures measured before encoding** (`game-draft`; the numbers are in
   `_work/keyframe-test.json`). Its first take failed the frozen-frame test at four frames (299, 449, 599, 749).
   Each is the frame just before a keyframe of the video encoder (it writes one frame in 30 whole), in a passage
   where the picture stands almost still. So the clip was recorded again with a new measurement: how much each
   picture differs from the one before, taken from the pictures themselves, before the encoder has them.
   - Before encoding, those four pictures changed by 0.065 to 0.069 (of 255), the same as the two pictures on
     either side of each (0.064 to 0.069): steady. In the finished file the same frames show 0.018 to 0.019, and the keyframe after
     them 0.31 to 0.32. Over all 35 keyframes of the clip, the frame before a keyframe changes 1.06 times as much
     as its neighbours before encoding, and 0.84 times as much in the file. So it is the encoder: it gives the
     frame before a keyframe few bytes, and the finest changes of that one frame arrive with the keyframe. In
     this passage the size of it is about 0.05 of one brightness step in 255, on average over the picture.
   - The same trait of the encoder shows in the files of clips with a moving camera: in `creature-cinder-hound`
     the frame before each keyframe changes 0.07 to 0.17 less than its neighbours (which change 0.35 to 0.83) and
     the keyframe 0.16 to 0.28 more; the faster the picture moves, the smaller the shortfall. All 31 clips were
     encoded the same way, so expect it in each, one frame in 30. Whether it can be seen at all is for someone
     who can watch.
   - Its cause was then tested on two more takes whose pictures were kept (`_work/encoder-test.json`; the test
     is `encoder-test.py`). The pictures themselves are steady at those frames (1.00 times their neighbours'
     change). Encoded as the 31 clips are, the frame before a keyframe changes 0.79 times as much as its
     neighbours in one take and 0.69 times in the other. With one option of the encoder turned off (x264's
     "mbtree") it changes 1.01 and 1.12 times as much, in files 5 % and 16 % larger. The tool now encodes that
     way, and one more take made with it was checked: 1.01. A keyframe itself still differs more from the frame
     before it than other frames do (1.26 times in that take): that belongs to keyframes as such.
   - The 31 clips were not recorded again with the new setting: the films were being made from them at the
     time. `node promo/footage/capture.mjs --made` records every clip again (the takes themselves took 47
     minutes in all; with the run-up to each take and the turns of the lock, over an hour).
   - The two takes match frame for frame: at the eight fastest moments of the clip (where one frame differs from
     the next by 16 to 24) the two takes differ by 0.5 to 2.2 at the same frame number.
   - The test of the finished file now knows where the keyframes are, and the tool tests the pictures before
     encoding in every clip it records from now on ("Frozen pictures before encoding" in the last table). The 30
     clips made before 04:40 on 26 December have the test of the finished file only; all 31 files were read back
     once more with the test as it is now, and pass. (The three test takes had both tests, and passed both.)
   - The frozen-frame test was corrected twice on the way, each time after a false alarm that was looked into:
     once for a picture that stands still behind a panel and then changes all at once (`game-nightfall`), once
     for the encoder's keyframes (`game-draft`).
4. **A contact strip** of each clip (`NAME.strip.jpg`) was looked at, and shows what the clip's description says.

Nobody has watched the clips play: the maker of this footage cannot see motion. Please play them.

## What you will see in the clips, so that it does not surprise you

- **No pointer.** A hidden browser draws none. In the clips of the game with its panels the pointer's path and
  every click are in `NAME.cursor.json`; a button lights up under the pointer exactly as in the game.
- **Coloured shapes over scenery.** Where a tree or rock stands between the camera and a piece, the game itself
  shows the hidden part of the piece through it in its house's colour. From the game's own high camera this is rare;
  from the low cameras of the province clips it shows at some pieces' feet (most among the firs of Vigil Spires),
  and in the creature clips as coloured wedges at the front of the creature's base.
- **Close-ups cut the feet.** In the four `house-*` clips the pieces fill the picture: the nearer Blade is cut
  off at the knees and the Champion at the ankles.
- **One time-lapse.** `game-auto` runs 10 times faster than the game; every other clip is at the game's own speed.
- **Two games.** `game-title`, `game-draft`, `game-turn`, `game-raid` and `game-nightfall` are one game (seed 1,
  the player is House Vael and does not win it). `game-end` and `game-auto` are another (seed 7; House Vael holds
  the last Light, 73 to 57, 50 and 36).
- **Staged clips** (`world-*`, `anim-*`, `house-*`, `creature-*`) are the real world and figures in `world.html`,
  with no game running: pieces were put on seats for the shot, and the camera is placed by the tool, lower and closer
  than the game's own views. **Game clips** (`game-*`) are the real page with its panels, played by real clicks.

## To capture one more clip

```
cd ~/Projects/Solgrave
node promo/footage/capture.mjs --list                 # the shots that exist
node promo/footage/capture.mjs NAME --preview         # quick sheet of small stills -> promo/footage/_work/preview/NAME.jpg
node promo/footage/capture.mjs NAME                   # the clip -> promo/footage/clips/NAME.mp4 (and .jpg, .strip.jpg, .json)
node promo/footage/capture.mjs NAME1 NAME2 NAME3      # several, one after another
```

A shot is a few lines in `promo/footage/shots/*.mjs`: the page to open, what to stage, and what to record. Copy the
nearest one, give it a new name, change it, preview it, and run the command. The tool uses the Solgrave server that
is running (or starts `tools/serve.py` and stops it again). It takes `promo/capture.lock` when it begins to record;
goes straight on to the next clip of the same run while its turn is younger than six and a half minutes; never
holds the lock longer than nine (a take still running then stands still, gives the lock back, and goes on when it
has it again: the page's clock is the tool's, so nothing shows); and after giving it back leaves it free for 60 s
(promo/BRIEF.md, "two locks" and "take turns"). It prints how far it has got (also in
`promo/footage/_work/status.txt`). A frame takes about 0.12 s, so a 10 s clip takes a little over a minute, plus
the time to reach the moment where the take begins (a game clip is played up to it, unrecorded).

Not tried so far: a take long enough to reach the nine-minute pause (the longest turn with the lock was six
minutes), and a whole `--made` run (the list it would record was looked at: the 31 clips).

Other things the tool does:

```
SIZE=hero node promo/footage/capture.mjs NAME         # take the pictures at 3840x2160 (slower; see above)
FMT=png node promo/footage/capture.mjs NAME           # take them without loss
node promo/footage/capture.mjs --made                 # record every clip that exists once more (over an hour)
node promo/footage/capture.mjs --check [NAME...]      # read finished clips back and redo their checks
node promo/footage/capture.mjs --manifest             # rebuild this page
node promo/footage/capture.mjs --selftest             # prove the clock (result in _work/selftest.json)
PROBE_CAMS='[[x,y,z,dist,yaw,pitch]]' node promo/footage/capture.mjs probe --preview    # single stills, to find a framing (shots/probe.mjs)
node promo/footage/capture.mjs sizes --preview        # the size of every figure as the game draws it
KEEP_PICTURES=1 node promo/footage/capture.mjs NAME   # also keep every picture, in _work/pictures/NAME/ (about 1.3 MB each: delete them after)
python3 promo/footage/encoder-test.py PICTURES OUT    # encode kept pictures several ways and compare each file with them
```

## The clips

Last change: 2026-12-26 05:17. 31 clips, 307 s in all.


### Group 1: the world and its animations

| Clip (in `clips/`) | Seconds | What it shows | Extra files | Caveat |
|---|---|---|---|---|
| `world-title.mp4` | 12.0 | The title view of the world, set exactly as the game's title screen sets it (World.titleView, the title screen's light and its framing with room at the top): the island against the dying, eclipsed sun, the Sunwell's pillar of light, birds, the sea of mist; the game's own slow orbit. No pieces, as on the title screen. | — | — |
| `world-overview.mp4` | 12.0 | The whole island from above in the light of the First Dusk, 24 pieces of the four houses standing on it; a slow, steady turn of 30 degrees. | — | Camera moved by the capture tool (a player can reach this view with the ◎ button and a right-drag). The pieces are placed by world.html, not by a game. |
| `anim-muster.mp4` | 5.0 | Muster, close: a Vael Champion arrives in a shaft of gold light on a seat in Glasswaste, drops, and lands with dust and a ring of light; a second and a half later a Vael Blade lands behind it to the right. A second of calm before and after. Seen from the Sunwell, between two of its gold posts. | `.events.json` | Camera placed by the capture tool, closer than the game's own views. Staged in world.html (the real world and figures, no game running): the moment is the shot's, not a game's. The sound cues in the events file are where the game plays those effects. |
| `anim-march.mp4` | 4.6 | March: three Ilex pieces (a Champion and two Blades) leap from the Sunwell to Hollowmere, toward the viewer, and land round the lake with puffs of dust; the camera tilts down and draws back with them. A second of calm before and after. | `.events.json` | Camera placed by the capture tool, closer than the game's own views. Staged in world.html (the real world and figures, no game running): the moment is the shot's, not a game's. The sound cues in the events file are where the game plays those effects. |
| `anim-fight.mp4` | 6.5 | A fight on the Sunwell, both sides in view: Vael (gold, left: Champion and Blade) and Thorne (red, right: Champion and Blade) turn on each other, draw back, charge, and trade three blows with sparks, rings and flashes; at the last blow the Vael pieces are struck down and their light rises, and the Thorne pieces step back and cheer. Run in the order the game runs a raid (World.clash, the losers fall at the last blow, World.cheer 1.1 s later). The camera shakes at each blow, as it does in the game. | `.events.json` | Camera placed by the capture tool, closer than the game's own views. Staged in world.html (the real world and figures, no game running): the moment is the shot's, not a game's. The sound cues in the events file are where the game plays those effects. |
| `anim-fall.mp4` | 5.5 | Pieces struck down, close: three Morrow pieces (purple: a Champion between two Blades) fight two Ilex pieces on the Sunwell; at the third blow each Morrow piece topples over the edge of its base, lies a moment, and its light rises in a shaft. A second of calm before, and the empty seats after. The camera shakes at each blow, as it does in the game. | `.events.json` | Camera placed by the capture tool, closer than the game's own views. Staged in world.html (the real world and figures, no game running): the moment is the shot's, not a game's. The sound cues in the events file are where the game plays those effects. |
| `anim-swallow.mp4` | 7.5 | The Umbra swallows a province: darkness floods the Pale Orchards, the ground shakes, and the land falls away into the mist with its trees, its colonnade and the four pieces standing on it (a Thorne Champion and Blade, a Morrow Blade, a Vael Blade); violet bursts, then the gap where the province was. Three pieces in other provinces stay where they are. Run as the game runs Nightfall (World.swallow). | `.events.json` | Camera placed by the capture tool, closer than the game's own views. Staged in world.html (the real world and figures, no game running): the moment is the shot's, not a game's. The sound cues in the events file are where the game plays those effects. |

### Group 1: the game with its panels, played by clicks

| Clip (in `clips/`) | Seconds | What it shows | Extra files | Caveat |
|---|---|---|---|---|
| `game-turn.mp4` | 26.3 | Three moves of the player in the first Dusk, with the computer houses' moves in between. (1) Muster: the player clicks a Blade in the reserve, then the Sunwell, and the Blade arrives beside the Champion in a shaft of light. (2) March: the March button, the Sunwell, then Cinderreach, and both pieces leap there. (3) A Rite: the Cinder Hound card in the hand, then Cinderreach, and the creature arrives. | `.cursor.json` `.events.json` | A real game (seed 1, the player is House Vael), every move of the player made by a real click on the page at a person's pace; the three computer houses play their own moves. The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent). |
| `game-raid.mp4` | 19.2 | A raid from the click that declares it to its result: the player clicks Raid, then Cinderreach; the horn, the camera goes down to the province and the sheet lays out both sides; the player commits a Clash card face down; the cards turn, the totals count up, the pieces charge and trade three blows, the losers are struck down, the result is written and the player clicks Continue. | `.cursor.json` `.events.json` | A real game (seed 1, the player is House Vael), every move of the player made by a real click on the page at a person's pace; the three computer houses play their own moves. The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent). |
| `game-nightfall.mp4` | 15.9 | Nightfall of the first Dusk, from the moment the last house passes: the Nightfall banner, the camera goes to the doomed province, the Umbra swallows it with the piece standing on it, then the Night's Ledger (vows, pieces taken, the Pyre, Light gained), and the player clicks Onward. | `.cursor.json` `.events.json` | A real game (seed 1, the player is House Vael), every move of the player made by a real click on the page at a person's pace; the three computer houses play their own moves. The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent). |

### Group 2: the game with its panels

| Clip (in `clips/`) | Seconds | What it shows | Extra files | Caveat |
|---|---|---|---|---|
| `game-title.mp4` | 10.9 | The title screen: SOLGRAVE over the dying sun and the island, and the four houses with their Champions. The pointer passes over the houses, picks House Thorne, then House Vael, and presses Begin; the title lifts and the First Dusk is announced. | `.cursor.json` `.events.json` | The real title screen, with real clicks at a person's pace. The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent). |
| `game-draft.mp4` | 17.6 | The draft of the first Dusk: five times a pack of cards is dealt and the player keeps one (False Retreat, Cinder Hound, Skirmish, Vow of Ash, Vow of Ash) while the rest pass on; then the land comes back and the first computer house plays a Rite. | `.cursor.json` `.events.json` | A real game (seed 1, the player is House Vael), every move of the player made by a real click on the page at a person's pace; the three computer houses play their own moves. The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent). |
| `game-end.mp4` | 13.8 | The end of a whole game: the last Night's Ledger, the click on "See who holds the Light", one last "Raise a track" choice, and the last screen, "House Vael holds the last Light", with every house's final Light (Vael, the player, 73; Morrow 57; Ilex 50; Thorne 36) and sparks. | `.cursor.json` `.events.json` | A real game played from the title to the end (seed 7, the player is House Vael): every move of the player was made by a real click on the page; what to click was chosen by the game's own computer brain, as in the game's test. Only the end is in the clip. It is another game than the one in game-turn, game-raid and game-nightfall (those are seed 1, where the player does not win), and the same game as the time-lapse game-auto. Most of the picture is dark: by then the Umbra has swallowed three provinces and the last screen dims the rest. The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent). |

### Group 2: the provinces

| Clip (in `clips/`) | Seconds | What it shows | Extra files | Caveat |
|---|---|---|---|---|
| `world-sunwell.mp4` | 7.0 | The Sunwell (the centre): a slow, low move past the province and its landmark. The four Champions stand on its stone ring on either side of the shaft of light: Morrow and Vael on the left, Thorne and Ilex on the right. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |
| `world-glasswaste.mp4` | 7.0 | Glasswaste (north): a slow, low move past the province and its landmark. A Vael Champion and two Blades stand among the crystals; seen from over the Sunwell. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |
| `world-cinderreach.mp4` | 7.0 | Cinderreach (north-east): a slow, low move past the province and its landmark. A Thorne Champion and two Blades stand below the volcano. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |
| `world-orchards.mp4` | 7.0 | The Pale Orchards (south-east): a slow, low move past the province and its landmark. An Ilex Champion and two Blades stand among the pale trees. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |
| `world-hollowmere.mp4` | 7.0 | Hollowmere (south): a slow, low move past the province and its landmark. A Morrow Champion and two Blades stand by the lake, the Sunwell's light behind them. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |
| `world-spires.mp4` | 7.0 | Vigil Spires (south-west): a slow, low move past the province and its landmark. A Vael Champion and two Blades stand among the dark firs. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |
| `world-saltgrave.mp4` | 7.0 | Saltgrave (north-west): a slow, low move past the province and its landmark. An Ilex Champion and two Blades stand on the salt flats. | — | Camera placed and moved by the capture tool, lower than the game's own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province's seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house's colour (its own way of never hiding a piece); from this low it shows at some pieces' feet, most of all among the firs of Vigil Spires. |

### Group 3: the figures close

| Clip (in `clips/`) | Seconds | What it shows | Extra files | Caveat |
|---|---|---|---|---|
| `house-vael.mp4` | 8.0 | The pieces of House Vael (gold) close, from low down: a Blade, then the Champion, then the Sunwell's pillar of light with a second Blade beyond it, as the camera travels slowly from left to right along the Sunwell's rim. They stand and breathe; the crystals of Glasswaste and the Sunwell's gold posts are behind them. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The pieces fill the picture: the first Blade is nearer than the Champion and is cut off at the knees, the Champion at the ankles. |
| `house-morrow.mp4` | 8.0 | The pieces of House Morrow (violet) close, from low down: a Blade, then the Champion, then the Sunwell's pillar of light with a second Blade beyond it, as the camera travels slowly from left to right along the Sunwell's rim. They stand and breathe; the crystals of Glasswaste and the Sunwell's gold posts are behind them. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The pieces fill the picture: the first Blade is nearer than the Champion and is cut off at the knees, the Champion at the ankles. |
| `house-thorne.mp4` | 8.0 | The pieces of House Thorne (red) close, from low down: a Blade, then the Champion, then the Sunwell's pillar of light with a second Blade beyond it, as the camera travels slowly from left to right along the Sunwell's rim. They stand and breathe; the crystals of Glasswaste and the Sunwell's gold posts are behind them. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The pieces fill the picture: the first Blade is nearer than the Champion and is cut off at the knees, the Champion at the ankles. |
| `house-ilex.mp4` | 8.0 | The pieces of House Ilex (teal) close, from low down: a Blade, then the Champion, then the Sunwell's pillar of light with a second Blade beyond it, as the camera travels slowly from left to right along the Sunwell's rim. They stand and breathe; the crystals of Glasswaste and the Sunwell's gold posts are behind them. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The pieces fill the picture: the first Blade is nearer than the Champion and is cut off at the knees, the Champion at the ankles. |
| `creature-cinder-hound.mp4` | 7.0 | The Cinder Hound, close: the creature a Rite summons (strength 2), in the colour of House Vael, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The coloured wedges at the front of its base are the game's own: where a rock stands in front of a piece, the game shows the hidden part through it in the house's colour. |
| `creature-glass-seraph.mp4` | 7.0 | The Glass Seraph, close: the creature a Rite summons (strength 3), in the colour of House Ilex, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The coloured wedges at the front of its base are the game's own: where a rock stands in front of a piece, the game shows the hidden part through it in the house's colour. |
| `creature-umbral-stag.mp4` | 7.0 | The Umbral Stag, close: the creature a Rite summons (strength 4), in the colour of House Morrow, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The coloured wedges at the front of its base are the game's own: where a rock stands in front of a piece, the game shows the hidden part through it in the house's colour. |
| `creature-pyre-wyrm.mp4` | 7.0 | The Pyre Wyrm, close: the creature a Rite summons (strength 5), in the colour of House Thorne, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The coloured wedges at the front of its base are the game's own: where a rock stands in front of a piece, the game shows the hidden part through it in the house's colour. |
| `creature-solar-colossus.mp4` | 7.0 | The Solar Colossus, close: the creature a Rite summons (strength 7), in the colour of House Vael, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it, between two of the Sunwell's gold posts. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The coloured wedges at the front of its base are the game's own: where a rock stands in front of a piece, the game shows the hidden part through it in the house's colour. The glow at the left edge is the Sunwell's pillar of light. |
| `creature-eclipse-moth.mp4` | 7.0 | The Eclipse Moth, close: the creature a Rite summons (strength 2), in the colour of House Morrow, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it. | — | Camera placed and moved by the capture tool, far closer and lower than the game's own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0). The coloured wedges at the front of its base are the game's own: where a rock stands in front of a piece, the game shows the hidden part through it in the house's colour. |

### Group 3: a whole game

| Clip (in `clips/`) | Seconds | What it shows | Extra files | Caveat |
|---|---|---|---|---|
| `game-auto.mp4` | 26.8 | A whole game played by the computer (the "auto" address addition, seed 7), all four houses, from the First Dusk to the last screen, as a time-lapse: every picture stands for 10 frames of the game, so it runs 10 times faster than the game (the game takes about 3 minutes 43 seconds); the last seconds, on the final screen, run at the game's own speed. It is the same game as in game-end: House Vael holds the last Light, 73 to 57, 50 and 36. | `.events.json` | A time-lapse of the real page: the game ran every one of its frames and one in 10 was photographed, so movement is 10 times faster and fast effects flicker; this is the only clip that is not at the game's own speed. In "auto" the draft has no window. The sounds in the events file are placed where they fall in the faster clip. |

## The smoothness check, clip by clip

Read from the finished file and from the game itself. "One game frame a picture": the game's own frame counter went up by exactly one, and its clock by exactly 1/60 s, between every two pictures. "Same twice": pictures byte-for-byte equal to the one before (a repeated frame). "Freezes": a frame that changes far less than its neighbours (a dropped frame shows like this). "Jumps": a frame that changes far more than its neighbours (a flash or a cut in the game does this; a camera move must have none). "Change": how much the picture differs from the frame before, on a scale of 0 to 255, least / middle / most.

"Pictures taken": the size and kind of the pictures the clip was made from (see the top of this page). "Frozen pictures before encoding": the frozen-frame test on the pictures as they were taken, before the encoder had them; the tool measures this since 04:40 on 26 December 2026, so clips made before say "not measured".

| Clip | Frames | Pictures taken | One game frame a picture | Same twice | Black | Freezes | Frozen pictures before encoding | Jumps | Change least / middle / most | Passed |
|---|---|---|---|---|---|---|---|---|---|---|
| world-title | 720 | 3840×2160 PNG (hero) | yes | 0 | 0 | 0 | not measured | 0 | 0.08 / 0.198 / 0.383 | yes |
| world-overview | 720 | 3840×2160 PNG (hero) | yes | 0 | 0 | 0 | not measured | 0 | 0.731 / 0.818 / 1.008 | yes |
| anim-muster | 300 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.69 / 1.089 / 13.931 | yes |
| anim-march | 278 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.133 / 0.455 / 21.021 | yes |
| anim-fight | 389 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.453 / 2.358 / 40.73 | yes |
| anim-fall | 329 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.367 / 1.582 / 43.884 | yes |
| anim-swallow | 453 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.279 / 1.568 / 26.195 | yes |
| game-turn | 1580 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 6 | 0.024 / 0.155 / 20.394 | yes |
| game-raid | 1152 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 3 | 0.037 / 0.343 / 51.485 | yes |
| game-nightfall | 955 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 1 | 0.011 / 0.662 / 38.951 | yes |
| game-title | 656 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.047 / 0.16 / 57.822 | yes |
| game-draft | 1056 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | 0 | 6 | 0.018 / 0.322 / 24.012 | yes |
| game-end | 827 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 2 | 0.004 / 0.049 / 18.002 | yes |
| world-sunwell | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.527 / 1.632 / 1.813 | yes |
| world-glasswaste | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.812 / 0.993 / 1.245 | yes |
| world-cinderreach | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.926 / 1.054 / 1.272 | yes |
| world-orchards | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.098 / 1.251 / 1.482 | yes |
| world-hollowmere | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.025 / 1.139 / 1.367 | yes |
| world-spires | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.144 / 1.319 / 1.563 | yes |
| world-saltgrave | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.886 / 1.04 / 1.336 | yes |
| house-vael | 480 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.119 / 2.796 / 3.659 | yes |
| house-morrow | 480 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.256 / 3.018 / 3.789 | yes |
| house-thorne | 480 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.16 / 3.106 / 4.268 | yes |
| house-ilex | 480 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 1.129 / 2.695 / 3.756 | yes |
| creature-cinder-hound | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.108 / 0.657 / 1.008 | yes |
| creature-glass-seraph | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.136 / 0.697 / 0.985 | yes |
| creature-umbral-stag | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.183 / 0.847 / 1.388 | yes |
| creature-pyre-wyrm | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.14 / 0.766 / 1.295 | yes |
| creature-solar-colossus | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.415 / 0.712 / 1.122 | yes |
| creature-eclipse-moth | 420 | 1920×1080 JPEG (fast) | yes | 0 | 0 | 0 | not measured | 0 | 0.278 / 0.778 / 1.211 | yes |
| game-auto | 1607 | 1920×1080 JPEG (fast) | yes, 10 a picture (time-lapse) | 0 | 0 | 0 | not measured | 101 | 0.028 / 0.81 / 51.324 | yes |
