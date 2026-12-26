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
