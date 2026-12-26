# The films

Three short films about Solgrave and a fourth cut from one of them, and the tools that made them. The finished films are attached to the
repository's [release](../../../releases); this folder holds the scripts, not the films.

| Film | What it shows | Made in |
|---|---|---|
| **The teaser**, wide (16:9) and tall (4:5), a little over a minute | the world, the four houses, a raid, Nightfall, then how it was all made | `teaser/` |
| **How to play**, about three and a half minutes | the story, the draft, your move, a raid, the three tracks, Nightfall, how you win | `howto/` |
| **How it was made**, four and a half minutes | the first flat version, the rules and the 500 games, a knight built from its script, the team of agents, the scenery, the world, the music and sounds, the tests and their limits | `making/` |
| **The sound**, a minute and a half | the five pieces of music and the 18 effects, each with its picture: the sound chapter of "How it was made" and its end card, cut out as a film of its own | `soundfilm.py` |

Every film has a spoken story, captions in the picture, and an `.srt` file with the same words. The voice is a
computer voice (Kokoro); its model is not in this repository. The music and the sound effects are the game's own
files from `assets/audio/`.

## How they were made

- **Everything shown of the game is the real game.** `footage/capture.mjs` films it in a hidden Chrome, picture by
  picture: it takes the page's clock away from the browser (`footage/clock.js`), moves time on by exactly one
  sixtieth of a second, lets the game draw once, and takes the picture. So a clip is even whatever else the
  computer is doing. `footage/shots/` holds one small script for each clip, and `footage/MANIFEST.md` lists the
  clips and how each was checked. The clips themselves are not kept here; the tool makes them again.
- **The teaser** (`teaser/`): the figures' own `.glb` files, path-traced in Blender in front of rings in their
  houses' colours, cut together with the real clips. `python3 make.py` in that folder lists its steps.
- **How to play** (`howto/`): one whole game played as House Morrow in a hidden Chrome and filmed (`capture.mjs`,
  `seeds.js`, `policy.js`), then laid out on a stage in Blender with captions and a drawn pointer. The spoken lines
  are in `script.py`, each beside the place in the game's code that it comes from.
- **How it was made** (`making/`): drawn diagrams, real code, real logs, and Blender renders of the knight at each
  stage of its script (`stages.py`). Every number in it is read from the project by `prep.py` into `facts.json`,
  with its source beside it.
- `BRIEF.md` is the brief that all four makers worked from: the facts, the rules, and the corrections made along
  the way. `progress.log` is their log of the night.
- `soundfilm.py` cuts "The sound" out of the finished "How it was made", on whole pictures, and sets its loudness.
- `posters.py` makes the pictures that stand for the films in the main README (`docs/films/`).
- `startpage.py` builds a page on the maker's own computer with the films and what to do with them.

The general film tools in these folders (`kit.py`, `parts.py`, `filmtools.py`, `synth.py`, `voice.py`, `lesson.py`)
were not written for Solgrave: they come from the same author's Blender video skills, also under the MIT licence.

## What was checked, and what was not

For each film, its length, picture size and loudness were measured, sheets of still frames from start to end were
looked at, and every spoken line was read against its source. The agents that made the films could not listen to
them or watch them move; that was left to a person. The full list, with what was not checked, is
[`checked.json`](checked.json).
