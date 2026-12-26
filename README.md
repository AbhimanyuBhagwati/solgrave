# Solgrave

![Solgrave's title screen: the four houses' champions stand before the dying sun](docs/screenshots/01-title.jpg)

An original digital board game for one player against three computer-played houses. You draft cards, muster and
march pieces over a living 3D island, raid its provinces, and watch the map be swallowed province by province
as the sun dies. It runs in a web browser, served from this folder by a small Python script; there is no build
step, and Python 3 is the only thing it needs besides the browser.

`preview.png` in this folder shows four moments: the title, a first turn, a fight, and the second Dusk with a
province already swallowed.

Solgrave is its own game: its world, houses, cards, rules text, figures, pictures, music and sounds were all made
for it by the scripts in this folder. It belongs to the same family of games as other "draft cards, fight over
areas, lose the map over three ages" board games, and copies none of them.

## See it

![Four moments: the island before the dying sun, the whole island with pieces of all four houses, a fight at the Sunwell, and a province swallowed by the dark](docs/screenshots/preview.gif)

Pictures of the real game, taken by its own tests (1920×1080):

| | |
|---|---|
| ![The draft: choosing a card to keep](docs/screenshots/02-draft.jpg) | ![Your move: the island, your reserve and your hand](docs/screenshots/03-your-move.jpg) |
| ![A raid on Hollowmere: choosing a Clash card](docs/screenshots/05-raid.jpg) | ![The raid's result](docs/screenshots/06-raid-result.jpg) |
| ![The Sunwell, close, with pieces of all four houses](docs/screenshots/09-the-sunwell.jpg) | ![The end of a game: the house that holds the last Light](docs/screenshots/08-the-last-light.jpg) |
| ![The Umbra swallows The Pale Orchards, with every piece standing on it](docs/screenshots/11-a-province-is-swallowed.jpg) | ![Afterwards: the province is gone for good](docs/screenshots/12-after-nightfall.jpg) |

The whole island, with 24 pieces of the four houses set out:

![The whole island from above](docs/screenshots/10-the-island-from-above.jpg)

(The pictures with panels and cards in them are moments of real games. The others, that is the moving picture, the
Sunwell close up, the swallowed province and the island from above, are the same world and figures drawn by
`world.html`, the world on its own, with pieces set out for the picture.)

The fourteen figures, each built by a Blender script. A sheet of four views of every one is in
[`docs/figures/`](docs/figures/), and the scenery is in [`docs/scenery/`](docs/scenery/). (Each script also writes
a full-size preview into `tools/art3d/_preview/` when it runs; those are not kept in the repository.)

![The eight house pieces: a Blade and a Champion for Vael, Morrow, Thorne and Ilex](docs/figures/lineup-units.jpg)

![The six summoned creatures, each in the colour of a house that could summon it](docs/figures/lineup-eidolons-in-house-colours.jpg)

## Films

Four short films about Solgrave. Each has a spoken story (a computer voice), the game's own music and sounds, and
captions in the picture. A click on a picture downloads that film from the [release](../../releases/latest), where
the captions are also kept as `.srt` files.

![The four houses' Champions as the teaser shows them: Vael the Sunforged, Morrow the Mourners, Thorne the Reavers and Ilex the Wayfarers](docs/films/the-four-champions.jpg)

(Four frames of the teaser: the game's own model files, path traced in Blender.)

| | |
|---|---|
| [![The teaser: download the film](docs/films/teaser.jpg)](../../releases/latest/download/solgrave-teaser-16x9.mp4) | [![How to play: download the film](docs/films/how-to-play.jpg)](../../releases/latest/download/solgrave-how-to-play.mp4) |
| **The teaser.** What Solgrave is and how it was made, in a little over a minute. There is also a [tall cut](../../releases/latest/download/solgrave-teaser-4x5.mp4) for phones. | **How to play.** The story, the draft, your move, a raid, Nightfall, and how you win. |
| [![How it was made: download the film](docs/films/how-it-was-made.jpg)](../../releases/latest/download/solgrave-how-it-was-made.mp4) | [![The sound: download the film](docs/films/the-sound.jpg)](../../releases/latest/download/solgrave-the-sound.mp4) |
| **How it was made.** The first flat version, the rules and the 500 games, a knight built from its script, the island, the music and the tests. | **The sound.** The five pieces of music and the 18 effects, each with its picture: a chapter of "How it was made" as a film of its own. |

The scripts that made the films, and what was and was not checked in them, are in [`promo/`](promo/README.md).

## Open it

Double-click **`Solgrave.app`** in this folder.

If you got this from GitHub: download or clone the repository, then do the same in the folder you got, or type
`python3 tools/serve.py` inside it. It needs a Mac with Python 3 and a web browser, and nothing else. (A fresh copy
from GitHub was checked on 26 December 2026: all eleven checks of `QUICK=1 bash test/run-all.sh` passed in it, in
a hidden Chrome. The app in a fresh copy was then started the way macOS starts a double-clicked app, without
opening a browser window: its own server came up and served that copy's files. Not tried: a real double-click, and
a copy downloaded as a zip through a browser. macOS marks such a download and can refuse an app that is not signed;
if it does, use `python3 tools/serve.py`.)

It starts a small web server that only this Mac can reach, opens the game in your usual browser, and the server
stops by itself about two and a half minutes after the last Solgrave tab is closed. Opening the app again while
it runs just opens another tab.

Why a server at all: the game loads its 3D code and models as separate files, and browsers refuse to do that for a
page opened straight from disk. If you open `index.html` by double-click, the page says so instead of staying black.

By hand, the same thing, from any folder: `open PATH/Solgrave.app`, or `python3 PATH/tools/serve.py` (add
`--no-open` to only print the address), where `PATH` is where this folder is, for example `~/Projects/Solgrave`.
Typed without a path, `python3 tools/serve.py` only works inside this folder. Wherever it is started from, the
server serves this folder and nothing else.

Things you can add to the address, after a `?` and joined with `&`:

| Addition | What it does |
|---|---|
| `seed=7` | the same deal and the same computer moves every time |
| `house=0` … `house=3` | start as Vael, Morrow, Thorne or Ilex |
| `q=low`, `q=med`, `q=high` | drawing quality (default `med`) |
| `auto` | the computer plays your house too, so you can watch a whole game |
| `fast` | no waiting between moves (used by the tests) |
| `lod=0` | always draw the full sculpt of every figure (see "How the art is made") |

## Playing

The sun is dying. Four houses fight for its last Light over three Dusks; the most Light at the end wins.
The **?** button (or "How to play" on the title screen) shows the full rules. In short:

1. **The draft.** Each Dusk you are dealt six cards: keep one, pass the rest on, until you hold five.
   Clash cards add strength in a raid, Vows are secret goals, Rites cost Flame and give powers or summon a creature.
2. **Your move.** One action at a time: muster a piece, march, play a card, raid a province, or pass.
3. **Raids.** Every house with pieces in the province fights; each may commit one Clash card face down.
   The strongest takes the prize; the losers' pieces go to the Pyre.
4. **Nightfall.** Vows are checked, then the Umbra swallows the doomed province for good, with everything on it.

The houses: **Vael** (the Champion has +1 strength), **Morrow** (+1 Light for each piece on the Pyre at Nightfall),
**Thorne** (+1 strength in raids it declares), **Ilex** (marches cost no Flame).

### Looking around and keys

| Do this | To |
|---|---|
| drag | move across the land |
| scroll | zoom |
| right-drag, or Shift-drag | turn the view |
| arrow keys, `+`, `-` | move and zoom from the keyboard |
| `H` or Home | bring the whole board back |
| the ◎ button | switch between the whole island and the playing view |
| `M`, `R`, `A` | muster, march, raid |
| Esc | cancel what you were choosing; close the rules |

A piece hidden behind a tree or a tower shows through it in its house's colour. Pointing at a piece or a province
shows what it is.

## What is in this folder

| Path | What it is |
|---|---|
| `Solgrave.app` | the launcher (built by `tools/launcher/build.sh`) |
| `index.html`, `css/style.css` | the page and its panels |
| `js/engine.js` | the rules, with no drawing in them (`SG.Game`) |
| `js/ai.js` | the computer players |
| `js/ui.js` | the panels, cards, turn flow and what a click means |
| `js/fx.js` | sparks over the panels, and all sound |
| `js/world/` | the 3D world: `land.js` (the island's shape), `terrain.js`, `atmo.js` (sky, sun, eclipse, water, mist), `props.js` (trees, rocks, landmarks), `figures.js` (the pieces and their animations), `view.js` (camera), `world.js` (ties it together, `window.World`) |
| `world.html` | the world on its own, for looking at it without a game |
| `assets/models/` | the sculpted figures (`units/`, `eidolons/`), their lighter copies (`lod/`, with `made-from.json`: which figure file each was made from) and the scenery (`props/`: trees, rocks, ruins, huts, landmarks), all `.glb`, listed in `index.json` |
| `assets/cards/`, `assets/audio/`, `assets/fonts/` | card pictures, sounds and music, fonts |
| `vendor/three/` | three.js r188, the 3D library (MIT licence, in `vendor/three/LICENSE`) |
| `tools/art3d/` | the Blender scripts that make every model, and `README.md`, the contract they follow |
| `tools/art/`, `tools/audio/` | the scripts that made the card pictures, the sounds and the music |
| `tools/serve.py`, `tools/launcher/` | the launcher's server, and how the app and its icon are built |
| `tools/drive.mjs`, `test/` | the tests and the browser driver they use |
| `docs/` | the pictures on this page (`screenshots/`, `figures/`, `scenery/`, `films/`), and [`sounds.md`](docs/sounds.md): every piece of music and every effect |
| `promo/` | the scripts that made the films about Solgrave ([`promo/README.md`](promo/README.md)) |

`assets/board/`, `assets/units/` and `assets/title.jpg` belong to the first, flat-board version of the game.
The game no longer uses them; they were left in place.

Fonts: Cinzel and Cormorant Garamond, under the SIL Open Font License (texts in `assets/fonts/`).

## How the art is made

Every figure, tree, rock and building is built by a Blender script and saved as a `.glb` file; nothing was
downloaded. The rules for those files (size, axes, material names, vertex colours) are in `tools/art3d/README.md`.

- Check a model: `node tools/art3d/glb.mjs check FILE.glb --kind blade|champion|eidolon|prop|structure`
- Rebuild the list the game loads from: `node tools/art3d/glb.mjs index`
- After a figure changes, rebuild its lighter copy (this also rebuilds the list): `bash tools/art3d/make-lods.sh`
- Check that nothing the game draws is missing or out of date: `node test/models-check.mjs`

The game shows a model only if `assets/models/index.json` lists it. For anything not listed, it draws a simple
stand-in (a plain pawn for a piece, a cone for a tree), so the game always runs. Built things (ruins, huts, wells,
lanterns) have no stand-in: without their file, nothing is drawn in their place.

**Lighter copies.** A figure has 10,000 to 30,000 triangles. When it is drawn smaller than about 230 screen dots
tall, the game shows a copy of the same sculpt cut down to 9,000 to 10,000 triangles (the base is kept exactly), and
switches to the full sculpt when you zoom in. Shadows and the see-through outline always use the lighter copy.
`tools/art3d/lod.py` makes one copy; `make-lods.sh` makes all that are missing or out of date. It tells by checksum,
not by file time: `assets/models/lod/made-from.json` records which figure file each copy was made from, so a fresh
download of the project rebuilds nothing.

The figures are solid sculpts without skeletons, like painted miniatures. They move as whole pieces: a shaft of
light and a drop when mustered, a leap when marching, a charge and three blows in a fight, a fall when struck
down, a sink into the dark when the Umbra takes their province. Standing, they breathe and look slowly about.

The scenery is scattered by rule, not by hand (`js/world/props.js`): woods, rocks and crystals by province, a few
ruins and standing stones, and in each province a small settlement set down in its roomiest free spot. The rules
keep everything off the seats and from standing where it would hide a piece.

## How the sound is made

Every sound is computed from sine waves and noise by the Python scripts in `tools/audio/`: five pieces of music on
one theme and eighteen effects, with no recordings and no samples. [`docs/sounds.md`](docs/sounds.md) lists every
file, what it is, when the game plays it and how to make it again.

## Tests

`bash test/run-all.sh` runs everything and prints one line per check (about a quarter of an hour;
`QUICK=1 bash test/run-all.sh` leaves out the extra full games). It needs Node, Python 3 and Google Chrome.
The browser tests drive a hidden Chrome that draws with this Mac's graphics chip. `run-all.sh` starts this folder's
own server for them and reuses a running one only if it serves this same folder, so a second copy of the project
is always tested against its own files.

To run one check by itself, start the server in a second Terminal window (`python3 tools/serve.py --no-open`; it
prints its address), then for example `node tools/drive.mjs test/title-shot.mjs test/shots`. A check looks for the
game at `http://127.0.0.1:8770`; if the server printed another address, put `URL=that-address` in front.

| Check | What it proves |
|---|---|
| `test/sim.js` | 500 whole games between four computer houses, with the rules checked after every step (no province over its limit, and so on); prints wins per house |
| `test/land-check.mjs` | the generated island: every province exists, seats are clear of each other, of borders and of the coast, and no landmark hides a seat |
| `test/models-check.mjs` | every figure the rules can summon and every kind of scenery the world places has its model file; the list matches the files; every figure's lighter copy is under 10,000 triangles, the same height, and made from the figure file as it is now (compared by checksum, so this holds in a fresh download too) |
| `test/audio-check.mjs` | all 23 sound and music files load, decode and are not silent |
| `test/controls.mjs` | drag, scroll, right-drag, Shift-drag and the keys move the view; clicks reach provinces and pieces |
| `test/browser-auto.mjs` | the computer plays a whole game on the real page with no error |
| `test/browser-human.mjs` | a whole game in which every move of the human house is made with real mouse clicks; also checks that no panel or card leaves the window or covers another. `MARCH=1` adds a march that leaves a piece behind |
| `test/title-shot.mjs`, `test/world-shots.mjs`, `test/world-motion.mjs` | pictures of the title, the land, and the animations frame by frame, for looking at |
| `test/speed.mjs` | frames a second at a chosen screen size, on a well-filled board held still between two moves; fails under 30 |

The pictures land in `test/shots/` (about 380 MB after a full run; the tests make the folder again, so it can be
deleted). `test/shots/looks/` holds six pictures kept from judging the look by eye: the six landmarks, the
settlements, the summoned creatures, a lighter copy beside a full sculpt, and standing figures over four seconds.

### What was measured (25 December 2026, late evening, on the MacBook this was built on)

Every line is from the last run of the checks on the finished models, with nothing else drawing on the graphics chip.

- `QUICK=1 bash test/run-all.sh`: all checks passed.
- Six whole games in which every move of the human house was a real mouse click finished without a page error:
  at 1280×720, 1440×900 (three: default quality, low quality, and one with a march), 1920×1080 and 2560×1440 (high
  quality), as Thorne, Ilex, Vael and Morrow. Frames a second at the end of each: 60.
- The march by real clicks: two pieces in a province, one clicked to stay; one went and one stayed.
- At a 16-inch MacBook Pro's own screen size (1728×1117 at double density), with the game held still in its second
  Dusk on a board of 10 to 13 pieces: 58 to 60 frames a second at default quality, 60 at `q=low`, 44 to 48 at
  `q=high`. Each frame is about 490 drawing commands and 3.4 million triangles. The test browser cannot show more
  than 60.
- The models: 14 figures, each with a lighter copy, and 63 pieces of scenery, all listed and present.
- The launcher (measured earlier the same day, not changed since): started the way a double-click starts it, its
  server answered, served only to this Mac, refused folder listings, and stopped by itself when idle.

### What was not tested

- **How it sounds.** The checks show that the files play and are not silent. They cannot judge how they sound.
- **A real double-click and a real browser window.** Everything above ran in a hidden Chrome. The game has not been
  seen in an ordinary window of Safari, Chrome or any other browser, so its speed and look there are unmeasured.
  The game's motion is timed by the clock, not by counting frames, so a 120 Hz screen should not speed it up; that
  is read from the code, not measured.
- **Other Macs, Windows, phones and touch screens.**
- **Whether the computer players are a good match** for a person. They finish games and score in the same range as
  each other; nobody has judged how hard they are to beat.

## Licence

MIT: see [`LICENSE`](LICENSE). It covers everything in this repository that was made for Solgrave: the game's code,
the Blender scripts, the models, the card pictures, the music, the sounds, and the scripts of the films. The
films themselves, kept in the release, are under the same licence.

Two things here were made by others and keep their own licences: three.js in `vendor/three/` (MIT, text in
`vendor/three/LICENSE`), and the fonts Cinzel and Cormorant Garamond in `assets/fonts/` (SIL Open Font License,
texts beside them).
