# Solgrave footage

Real moving pictures of the real game, for the three films. This page is rebuilt after every clip, so it grows:
look again when you need a clip that is not here yet.

**Every clip:** 1920×1080, 60 frames a second, H.264 in `.mp4` (yuv420p, BT.709, crf 14: visually lossless), no sound.
The game was drawn at its best: `q=high`, every figure's full sculpt (`lod=0`), and the 3D world at 3840×2160, twice
the size of the clip in each direction, then brought down to 1920×1080.

Two ways of bringing it down were used, and the last table says which for each clip:

- **hero** (`world-title`, `world-overview`): the whole page on a double-density screen, each picture taken at
  3840×2160 without loss (PNG) and scaled down by ffmpeg (Lanczos). About 0.24 to 0.45 s a frame.
- **fast** (every other clip): the page at 1920×1080 with its 3D world still drawn at 3840×2160; the browser
  averages every four dots into one, and the picture is taken as a top-quality JPEG. About 0.11 s a frame.
  The same frame of `anim-fight` made both ways was compared: the same average colour to within one step in 255,
  and no difference in sharpness that could be seen in an enlarged side-by-side. The panels' letters are drawn
  directly at 1920×1080.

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

## Why the clips are even, and how that was proven

The clips were not filmed off a running game. The capture tool takes the page's clock away from the browser:
`performance.now`, `Date.now`, `requestAnimationFrame`, `setTimeout` and `setInterval` (the five clock calls the game
uses, read from `js/` on 26 December 2026) answer to the tool, and every CSS animation and transition of the panels is
held and moved by hand. For each frame the tool moves the page's time on by exactly 1/60 s, the game draws once, and
the picture is taken (`Page.captureScreenshot`). So the speed of the graphics chip, and whatever else was running,
cannot show in a clip.

Three proofs:

1. **The tool's self-test** (`node promo/footage/capture.mjs --selftest`, result in `_work/selftest.json`): in 60
   steps the page got exactly 60 animation frames 16.667 ms apart, a 100 ms timer fired at exactly 100 ms,
   `Date.now` and `performance.now` moved exactly 1000 ms, the game drew exactly 60 frames and its own clock moved
   exactly 1 s; a one-second CSS fade stood exactly half-way after 30 frames and did not move during a real pause;
   and a frame in which the world was hidden came out black in exactly the picture taken after it (the picture
   shows the frame just drawn, not the one before).
2. **In every clip** the game's own frame counter went up by exactly one, and its clock by exactly 1/60 s, between
   every two pictures; no picture was byte-for-byte the same as the one before; and the finished file was read back
   frame by frame for black frames, for a frozen frame (steady change before and after, next to none between) and
   for jumps. The numbers are in the second table below. A "jump" is not a fault: it is a frame that differs much
   from the one before, as when a panel opens or a blow flashes. (`game-auto` is a time-lapse: there the game ran
   14 frames for every picture, and that is what was checked.)
3. **A contact strip** of each clip (`NAME.strip.jpg`) was looked at.

Nobody has watched the clips play: the maker of this footage cannot see motion. Please play them.

## What you will see in the clips, so that it does not surprise you

- **No pointer.** A hidden browser draws none. In the clips of the game with its panels the pointer's path and
  every click are in `NAME.cursor.json`; a button lights up under the pointer exactly as in the game.
- **Coloured shapes over scenery.** Where a tree or rock stands between the camera and a piece, the game itself
  shows the hidden part of the piece through it in its house's colour. From the game's own high camera this is rare;
  from the low cameras of the province clips it shows at some pieces' feet.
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
is running (or starts `tools/serve.py` and stops it again); takes `promo/capture.lock` while it records, keeps it
for the next clip of the same run for up to about nine minutes, gives it back, and then leaves it free for 60 s
(promo/BRIEF.md, "two locks" and "take turns"); and prints how far it has got (also in
`promo/footage/_work/status.txt`). A frame takes about 0.11 s, so a 10 s clip takes a little over a minute, plus
the time to reach the moment where the take begins (a game clip is fast-forwarded to it, unrecorded).

Other things the tool does:

```
SIZE=hero node promo/footage/capture.mjs NAME         # take the pictures at 3840x2160 (slower; see above)
FMT=png node promo/footage/capture.mjs NAME           # take them without loss
node promo/footage/capture.mjs --check [NAME...]      # read finished clips back and redo their checks
node promo/footage/capture.mjs --manifest             # rebuild this page
node promo/footage/capture.mjs --selftest             # prove the clock (result in _work/selftest.json)
PROBE_CAMS='[[x,y,z,dist,yaw,pitch]]' node promo/footage/capture.mjs probe --preview    # single stills, to find a framing (shots/probe.mjs)
node promo/footage/capture.mjs sizes --preview        # the size of every figure as the game draws it
```
