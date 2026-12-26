# Solgrave films: the shared brief

Read this whole page first. It is the same for everyone making a film or footage for Solgrave.

## Why these films exist

The owner built Solgrave in one evening by directing Claude Code, and wants to share it on LinkedIn and GitHub.
So the films must look excellent, be honest, and say only things that are true. Four pieces of work:

| Folder | What | Length | Made by |
|---|---|---|---|
| `promo/footage/` | real moving pictures of the game, shared by all films | clips | footage maker |
| `promo/teaser/` | LinkedIn teaser: what Solgrave is, and that it was made from nothing in one evening | 60–75 s, 16:9 and 4:5 | teaser maker |
| `promo/howto/` | How to play: the story, a turn, a raid, Nightfall, how you win | 2.5–3.5 min, 16:9 | how-to maker |
| `promo/making/` | How it was made: figures, scenery, world, sound, tests | 3–4.5 min, 16:9 | making-of maker |

## Rules for every film

1. **A complete draft first** (the whole film, with sound, low quality), then full quality. Never a pile of shots.
   Append one line per milestone to `promo/progress.log` (`date '+%Y-%m-%d %H:%M'` then your film's name and what happened).
2. **Show the real game.** Game pictures in a film are real captures (`promo/footage/`, `test/shots/`) or real
   renders of the real model files. Never redraw the game's screen by hand as an imitation of it.
3. **Facts only from this page or the files it names.** If a number is not here, read it from the source or leave it out.
4. **Solgrave is its own game.** Never name, show or allude to any other game, publisher or film.
5. **Voice-over on every film** (the owner asked for it), with burned-in captions and an `.srt`. Use the Kokoro voice
   `bm_george` in all films so they sound like one series (check it exists with `voice.py voices`; if it does not,
   use the closest calm British male voice and say so in your report). A Kokoro model is already on this Mac
   (`kokoro-v1.0.onnx`, `voices-v1.0.bin`): use it (point the skill's `kokoro_dir` setting at it; do not move or
   change those files) and download nothing that is already there.
   Say on the end card: "Narration: a computer voice (Kokoro)".
6. **Music and sounds are the game's own** (`assets/audio/`, made by `tools/audio/`): five pieces on one theme, "The
   Last Light" (`music-title`, `music-play`, `music-battle`, `music-dusk3`, `music-end`) and 18 effects. Use them as
   the score and for sound effects. Keep the voice clearly in front (duck the music under speech).
7. **Tone:** dusk, gold on deep violet, calm and grave; not jokey. The title font is Cinzel, text is Cormorant Garamond
   (`assets/fonts/`, SIL Open Font License). House colours: Vael `#f0b23c`, Morrow `#9a7bff`, Thorne `#e5484d`, Ilex `#2fc6a4`.
8. **Deliver** the final files to `~/Movies/Solgrave/` with the names given in your task, and keep your sources in
   your own folder under `promo/`. Put big throw-away files (frames, caches) in a subfolder named `build/` or `_work/`.
9. **Limits.** Write only in your own `promo/<name>/` folder, `~/Movies/Solgrave/` and `promo/progress.log`. Do not
   change the game (`js/`, `css/`, `index.html`, `assets/`, `test/`, `tools/`, `README.md`). Do not run git, do not
   post or upload anything anywhere, and send nothing about the owner or the project to any outside service.
   Stop every program you start (servers, browsers, Blender) when you are done with it, and only those.
   Other makers render at the same time on the same graphics chip: keep stills and drafts light.
10. **Say plainly** in your report what you checked (contact sheets, loudness, lengths), and that you cannot hear the
    sound or watch motion, so the owner must.

## The game (source: the game's own rules text in `js/ui.js` lines 886–905, and `js/engine.js`)

*Title line:* "Four houses. Three dusks. One dying sun."

The sun is dying. Four houses fight for its last **Light** over three **Dusks**. The house with the most Light at
the end wins. One player against three computer-played houses, in a web browser. (Do NOT say "nothing to install" or "nothing is
installed": to play, a person downloads the project and needs Python 3 for its small server.)

1. **The draft.** Each Dusk you are dealt six cards. Keep one, pass the rest on; repeat until you hold five.
   *Clash* cards add strength in a raid. *Vows* are secret goals scored at Nightfall. *Rites* cost Flame and give
   lasting powers or summon an *Eidolon* (a great creature).
2. **Your move.** Houses take one action at a time until all have passed: **Muster** (pay a piece's Flame to place
   it in any province with room: Blade 1, Champion 2), **March** (pay 1 Flame to move pieces to a neighbouring
   province), **Play a card** (a Rite or Vow), **Raid** (free: pick an unraided province where you have a piece),
   **Pass** (you are out until Nightfall).
3. **Raids.** Every house with pieces in the province fights. Each may commit one Clash card face down. Highest total
   strength wins the province's prize and Light equal to its Renown. All losing pieces go to the **Pyre**. A tie for
   first destroys everyone. Each province can be raided once per Dusk.
4. **Nightfall.** Vows are checked. Then the **Umbra** swallows the doomed province for good: every piece there is
   taken, and its house gains 2 / 3 / 4 Light per piece (by Dusk). Every piece on the Pyre then earns 1 Light and
   returns to its reserve.

*Tracks:* **Flame** (what you can spend each Dusk), **Renown** (Light per raid won), **Host** (how many pieces you
may have on the map). Raise them with raid prizes and kept vows. At the end, high tracks pay 4 / 9 / 15 Light.

*Houses:* **Vael**, the Sunforged (gold; its Champion has +1 strength). **Morrow**, the Mourners (violet; +1 Light for
each of its pieces on the Pyre at Nightfall). **Thorne**, the Reavers (red; +1 strength in raids it declares).
**Ilex**, the Wayfarers (teal; its marches cost no Flame). Each house has one Champion (strength 3) and Blades (strength 1).

*Provinces (7):* The Sunwell (centre), Glasswaste, Cinderreach, The Pale Orchards, Hollowmere, Vigil Spires, Saltgrave.

*Eidolons (6, summoned by Rites, tinted to the summoner's colour):* Cinder Hound, Glass Seraph, Umbral Stag, Pyre
Wyrm, Solar Colossus, Eclipse Moth.

*Looking around:* drag to move, scroll to zoom, right-drag or Shift-drag to turn; `M`, `R`, `A` muster, march, raid.

## How it was made (sources in brackets)

- **One evening, 25 December 2026.** First message 19:28. The first version was a flat board on a table; at 20:37 the
  owner said it looked like a piece of board, not a living world, and asked for a real 3D world. It was rebuilt as a
  real-time 3D island; the last checks passed at about 23:40. So: a little over four hours from the first message to
  a playable 3D game. [the owner's chat record; `README.md` "What was measured"]. Say "one evening"; do not round
  it into anything shorter. Tell the change of course kindly: "the first version was a flat board. It was not good
  enough. So it was rebuilt as a living island."
- **Who made it:** one person directing Claude Code (Anthropic's coding agent). Claude agents wrote every script: a
  coordinator built the world, the rules and the tests; one lead with four helpers sculpted the 14 figures; another
  lead with three helpers made the 63 pieces of scenery. In all, two leads and seven helpers made the models. Nothing was downloaded except the 3D library and two fonts. [`README.md`;
  `tools/art3d/_preview/progress-figures.log`, `progress-props.log`]
- **Rules first:** `js/engine.js` holds the rules with no drawing in them (460 lines), `js/ai.js` the computer players
  (150 lines). All the game's JavaScript is about 4,000 lines. The rules are kept apart from the drawing and are
  checked by playing 500 whole games with every rule checked after every step: Vael won 113, Morrow 143, Thorne 132,
  Ilex 112. Do NOT say the games were simulated before anything was drawn: the art was being made alongside.
  [`test/sim.js`; `test/shots/logs/rules-simulation.log`]
- **Figures:** every figure is built by a Blender Python script (Blender 5.3) and saved as a `.glb`; no sculpting by
  hand, no downloaded models. The kit `tools/art3d/figkit.py` (about 2,500 lines) makes a posed human skeleton 7.5
  heads tall, grows a fused body over it, adds armour, cloth with folds and weapons, and "paints" by computing light
  and shadow for every corner of the mesh (32 rays per corner, then a top light and worn edges) and storing it as
  colour. A checker (`tools/art3d/glb.mjs`) refuses any figure that is too heavy, too tall or uses a wrong material.
  14 figures: 8 house pieces and 6 creatures, 10,000 to 31,000 triangles each, each with a lighter copy of about
  9,000 for when it is small on screen. [`tools/art3d/README.md`, `figkit.py`, `README.md`]
  Pictures: `tools/art3d/_preview/lineup-units.png`, `lineup-eidolons.png`, `lineup-eidolons-tinted.png`,
  `NAME.png` (four views of each figure), `_quick_fig_*.png` (the same figures as unpainted clay).
  The rejected first pieces (flat pictures of hooded cones): `assets/units/vael-champion-hero.png`,
  `assets/units/thorne-blade-hero.png`; the first flat board: `assets/board/`, `assets/title.jpg`.
- **Scenery:** 63 pieces (trees, rocks, crystals, ruins, huts, wells, six landmarks), also Blender scripts
  (`tools/art3d/prop*.py`), scattered over the island by rule, not by hand (`js/world/props.js`).
  Pictures: `tools/art3d/_preview/` (`lm-*.png`, `tree-*.png`, `_sheet-trees.png` and others), `test/shots/looks/`.
- **The world:** three.js r188 (`vendor/three/`, MIT). `js/world/`: the island's shape, terrain, sky and sun and
  eclipse and water and mist, the scenery, the figures and their animations (a shaft of light and a drop when
  mustered, a leap when marching, a charge and three blows in a fight, a fall, a sink into the dark when the Umbra
  takes a province), the camera. [`README.md`]
- **Sound:** 23 files, all computed from sines and noise: "No samples, no presets" (`tools/audio/synth.py`, 557
  lines). Five pieces of music on one theme, "The Last Light", in D Phrygian (`tools/audio/music.py`), and 18 effects
  tuned to the same key (`tools/audio/sfx.py`); every file is measured for length, loudness and peaks
  (`tools/audio/verify.py`). [those files]
- **Tests:** whole games played by real mouse clicks in a hidden browser at four screen sizes without an error; 58 to
  60 frames a second at default quality at a 16-inch MacBook Pro's screen size (44 to 48 at high quality); each frame
  about 490 drawing commands and 3.4 million triangles. [`README.md` "What was measured"]
- **Honest limits** [`README.md` "What was not tested"]: nobody had listened to the sound; only one Mac; nobody has
  judged how hard the computer players are to beat.

## Real pictures and clips you can use

- `promo/footage/` : moving clips of the real game and `MANIFEST.md` listing them (being made now; it grows).
  Until a clip you need is there, use stills, then swap the clip in for the final.
- `test/shots/big/` (1920×1080) and `test/shots/huge/` (2560×1440): a whole game as stills, in order:
  `01-title`, `02-title-house-chosen`, `03-rules`, `04-draft`, `05-draft-third-pick`, `06-my-turn`,
  `07-muster-targets`, `07b-mustered`, `08-summon-targets`, `10-raid-targets`, `11-pass-armed`,
  `12-battle-choose-card`, `13-battle-result`, `14-raise-track`, `15-nightfall-ledger-1..3`, `16-end`.
- `test/shots/world-*.png` (each province and the overview, no panels), `test/shots/looks/` (landmarks, settlements,
  creatures, standing figures), `test/shots/motion/` (animation strips), `preview.png` (four moments).
- The model files: `assets/models/units/*.glb`, `assets/models/eidolons/*.glb`, `assets/models/props/*.glb`.
  To render one in Blender exactly as painted, import it and multiply its `Color` attribute into the base colour;
  `tools/art3d/figkit.py` has this ready (`_preview_scene(path)`, `_cycles(samples)`, `_shot(...)`; see
  `tools/art3d/fig_lineup.py` for a short example, including how the white `house` material of a creature is tinted).
- To capture more yourself: `node tools/drive.mjs SCRIPT.mjs OUTDIR` drives a hidden Chrome (`W`, `H`, `DPR` set the
  size; see `test/world-shots.mjs`, `test/world-motion.mjs`, `test/browser-human.mjs` for examples). It needs the
  game's server: `SOLGRAVE_IDLE=1500 SOLGRAVE_GRACE=600 python3 tools/serve.py --no-open` prints the address and
  stops by itself when idle. `world.html?age=0..2&pieces=N&q=high` is the world without panels; `window.World`
  has `overview()`, `playView()`, `titleView()`, `focus(provinceId, dist, yaw)` and `view.flyTo({...})`.
  Address additions for the game itself: `seed=7`, `house=0..3`, `q=high`, `auto`, `fast`, `lod=0`.

## Added 02:40 (a label, not a clock time): share the graphics chip, and the owner's game window

- **The owner is playing the game right now** in their own browser window, served by the launcher's server on port
  8770. Heavy rendering makes their game stutter. So: stills, contact sheets and drafts stay light, and **only one
  long job runs at a time**. Before any long render or capture (more than about two minutes of the graphics chip),
  take the lock with `mkdir promo/render.lock` (it fails if someone else holds it; then wait and try again every
  30 seconds), write your film's name into `promo/render.lock/who`, and remove the folder with
  `rm -r promo/render.lock` the moment your job ends or fails. Split a very long render into parts of at most about
  ten minutes and give the lock up between parts, so everyone gets a turn. Never remove a lock you do not hold,
  unless its `who` file is more than 30 minutes old.
- **The server on port 8770 is the owner's.** `python3 tools/serve.py --no-open` prints that address and exits when
  a server is already running: then use it, and never stop it. Stop a server only if you started it yourself.
- **Claims about browsers:** every automated check ran in a hidden Chrome. Say "runs in a web browser"; name no
  browser and promise nothing about phones or other computers.

## Added 02:50 (a label, not a clock time): some test pictures are OLD and show stand-in pawns. Check the time of every still you use

The sculpted figures were finished at 23:16 on 25 December. Any picture in `test/shots/` taken before about 23:20
shows plain stand-in pawns (coloured cones) instead of the figures, and must not appear in a film or on GitHub.
Check with `stat -f '%Sm %N' -t '%H:%M' FILE`.

- **Safe (taken after the final figures):** `test/shots/big/*` (1920×1080, 23:26), the numbered stills directly in
  `test/shots/` (`01-title.png` … `16-end.png`, 1440×900, 23:39), `title-a.png`, `title-b.png`, `world-overview.png`,
  `world-play.png`, `world-well.png`, `auto-early.png`, `auto-end.png`, `speed-*.png`, `march/*`, `lowq/*`, `small/*`,
  and `preview.png` in the project folder.
- **Do NOT use:** `world-cinder`, `world-glass`, `world-low`, `world-mere`, `world-orchards`, `world-salt`,
  `world-spires`, `world-title`, `mid-age1..3`, `swallow-pair`, `dbg-play` (all before 22:36), and any file in
  `huge/` or `motion/` older than 23:20 (both folders are mixed: check each file).
- `test/shots/looks/` was taken 23:08 to 23:38: fine for scenery; for figures prefer a newer picture or a fresh capture.
- If you need a still that is not in the safe list, capture it fresh (the footage maker's tool, or `node tools/drive.mjs`).

## Corrections from a fact-check (these replace anything above or in your task text that says otherwise)

1. `tools/art3d/figkit.py` is 2,495 lines: say "about 2,500".
2. The models were made by two lead agents and seven helper agents (the figure lead had four helpers, the scenery
   lead had three). Say that, or leave the numbers out.
3. Never say that the 500 games were simulated "before anything was drawn" or "before a single picture": the rules
   and the first pictures were made at the same time. Say: "the rules are kept apart from the drawing, and are checked
   by playing 500 whole games".
4. Read the clock (`date`) for any time you write down; never guess one.
5. Never say "nothing to install", "nothing is installed" or "no download": to play, a person downloads the project
   from GitHub and needs Python 3 for its small server. Say "in a web browser" and stop there.

## Added at 03:28 by the clock: take turns with the render lock

One maker held the lock almost without a gap for a quarter of an hour, and another waited all that time. So:

- **After you give the lock back, wait at least 60 seconds before you take it again.** Others try for it every 10
  seconds, so that gap is what lets them in. Use the minute for work that needs no graphics chip.
- Keep each turn to ten minutes or less, as before.
- If you have waited more than 15 minutes, write one line in `promo/progress.log` saying so.

## Added at 03:35 by the clock: two locks, so that filming the game does not wait for Blender

Three makers queued for one lock and the footage maker waited over a quarter of an hour. Filming the game in the
hidden browser is exact whatever else runs (the tools hold the page's clock), so it may run beside a Blender render:

- **Blender renders** (teaser, making-of, and the how-to film's Blender renders): `promo/render.lock`, as before.
- **Filming the game in the hidden browser** (footage maker, and the how-to maker's own captures):
  `promo/capture.lock`, used the same way (`mkdir`, a `who` file, `rm -r` when done).
- One of each may run at the same time. Never two Blender renders together, never two browser captures together.
- The other rules stay: ten minutes a turn at most, then 60 seconds before you take the same lock again.
