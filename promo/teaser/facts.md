# Solgrave teaser: every claim and where it comes from

Paths are from the game's folder (`~/Projects/Solgrave`). "BRIEF" is `promo/BRIEF.md`.

## Spoken (film.VOICE), also in the .srt

| Words | Source |
|---|---|
| The sun is dying. Four houses fight for its last light. | BRIEF, "The game", line 50; the game's own rules text (`js/ui.js` line 887): "The sun is dying. Four houses fight for its last Light over three Dusks." |
| Vael, the Sunforged. Morrow, the Mourners. Thorne, the Reavers. Ilex, the Wayfarers. | `js/engine.js` lines 22–28 (`short`, `epithet`) |
| They summon great creatures. | BRIEF line 56: Rites "summon an *Eidolon* (a great creature)". The picture under it is a real game in which a Rite summons one |
| They raid. | BRIEF, "Raids"; `js/engine.js` |
| And at every nightfall, the dark swallows a province, for good. | BRIEF line 64, "Nightfall": "the **Umbra** swallows the doomed province for good"; `js/engine.js`: three doomed provinces, one each Dusk |
| Everything in this game was made from scratch, in one evening. | "From scratch": `README.md` ("What is in this folder", "How the art is made", "How the sound is made", "Licence"): every model is built by a Blender script, the card pictures by `tools/art/`, every sound computed by `tools/audio/`; two things were made by others. "One evening": BRIEF, "How it was made" (25 December 2026, first message 19:28, last checks about 23:40). "In this game", and not "you just saw" as in the first final cut: the stage and light around the figures and the desk with the laptop were made for the film on 26 December |
| Every figure was sculpted by a Blender script. | BRIEF, "Figures": every figure is built by a Blender Python script, no sculpting by hand, no downloaded models; `tools/art3d/fig_*.py` |
| Every sound was computed from sines and noise. | `tools/audio/synth.py`, first line: "every sound is computed here from sines and noise"; "No samples, no presets." |
| The rules are checked by playing five hundred whole games. | `test/sim.js`; `test/shots/logs/rules-simulation.log`: "500 games completed with no rule violations." (BRIEF, correction 3) |
| One person, directing Claude Code. | BRIEF, "Who made it" |
| Solgrave. An original game, open source. The link is in the post. | `LICENSE` (MIT). The repository was private when the film was made: true once the owner makes it public and posts the link |

## Shown as words (film.CARDS)

| Words | Source |
|---|---|
| Solgrave. Four houses. Three dusks. One dying sun. | the game's title screen (`js/ui.js` line 931); BRIEF line 48 |
| Vael, The Sunforged (and the three others) | `js/engine.js` lines 22–28; colours from the same lines, made lighter for the names so that they can be read |
| Eidolon: Cinder Hound. Eidolon: Pyre Wyrm | BRIEF, "Eidolons"; `assets/models/eidolons/cinder-hound.glb`, `pyre-wyrm.glb` |
| Everything in this game was made from scratch, in one evening. | as spoken |
| Every model, picture and sound was made for it. Only a 3D library and two fonts came from elsewhere. | `README.md`, "Licence": the licence "covers everything in this repository that was made for Solgrave: the game's code, the Blender scripts, the models, the card pictures, the music and the sounds. Two things here were made by others…: three.js… and the fonts Cinzel and Cormorant Garamond". The producer's wording (03:36) |
| 14 figures. Each one built by a Blender script. None sculpted by hand. | BRIEF, "Figures": 8 house pieces and 6 creatures; 14 files in `assets/models/units` and `eidolons`; `README.md`, "See it": "The fourteen figures, each built by a Blender script" |
| 23 sounds. Five pieces of music, 18 effects. No samples. | 23 files in `assets/audio` (5 named `music-*`); `README.md`, "How the sound is made": "five pieces of music on one theme and eighteen effects, with no recordings and no samples"; `tools/audio/synth.py` |
| 500 whole games, played by the computer to check the rules | `test/sim.js`; the log above |
| One evening. 25 December 2026 | BRIEF, "How it was made" |
| An original game. Code, models and sound are open source (MIT) on GitHub. Link in the post. | `LICENSE`; see the note on the last spoken line |
| Made with Claude Code and Blender. Narration: a computer voice (Kokoro). | the voice is Kokoro `bm_george`, made on this computer by `voice.py` |

Not said or shown anywhere: any other game, publisher or film; any browser's name; anything about installing or
downloading the game; any web address.

## Shown as pictures

| Picture | What it really is |
|---|---|
| The dying sun over the island (hook) | `promo/footage/clips/world-title.mp4`: the game's title view, the game's own slow orbit |
| The island from above | `world-overview.mp4`: the game's world with 24 pieces placed on it; the camera was moved by the capture tool |
| The four Champions, the Cinder Hound, the Pyre Wyrm, the end group | the game's own model files (`assets/models/units/*-champion.glb`, `eidolons/*.glb`), unchanged, path traced in Blender. The creatures' white `house` parts are tinted to a house's colour as the game tints them. Stage, light, ring and embers are the film's |
| The game's whole screen: a card is played, light falls, a creature stands there | `game-turn.mp4`, 22.05 s in: a real game (seed 1, the player is House Vael) played by real clicks; the Rite "Cinder Hound" summons that creature into Cinderreach. The figure shown next is the same creature in the same house's gold |
| A fight | `anim-fight.mp4`: the game's fight animation in the game's world, staged by the capture tool (no game running); camera closer than the game's own views |
| The word NIGHTFALL over the island | `game-nightfall.mp4`: the same real game, the banner the game itself shows when the last house has passed |
| A province falls into the dark | `anim-swallow.mp4`: the game's own Nightfall animation (`World.swallow`) on the Pale Orchards, staged by the capture tool (no game running); camera closer than the game's own views |
| Figure as wires, clay, paint | the same `vael-champion.glb`: its triangles, one grey material, its stored colours. Behind it lines 1–46 of `tools/art3d/fig_vael_champion.py`, the script that builds it, read from the file |
| Ring of bars | the loudness of 40 bands of frequencies (55 Hz to 7 kHz) of `assets/audio/music-title.mp3` at the moment it plays in the film, the same on both sides (`stage.spectrum`). Behind it lines 1–46 of `tools/audio/synth.py` |
| Glass pane with text | the command from `test/run-all.sh` (`node test/sim.js`) and the first five lines of `test/shots/logs/rules-simulation.log`, read from the files (`text.py` stops if they change) |
| 500 lights behind the pane | one for each game, in the colour of the house that won it: 113, 143, 132, 112 (the log). The log keeps no order of the games, so the lights are shuffled. The pane stands in front of some of them, and the 4:5 cut shows only the middle of the wall |
| Laptop on a desk | the desk, room and laptop are the film kit's props; the screen plays `game-turn.mp4` from 1.8 s (the same real game) |

The clips were captured at 60 pictures a second and are shown at their real speed; each of the film's 24 pictures a
second is two neighbouring captured pictures laid over each other.

## Sound

Music: `assets/audio/music-title.mp3`, `music-battle.mp3`, `music-end.mp3` (the stretches are in film.SCORE).
Effects: `horn`, `muster`, `rite`, `clash`, `nightfall`, `swallow`, `turn`, `gain` from `assets/audio` (film.CUES).
Nothing else, except the voice.
