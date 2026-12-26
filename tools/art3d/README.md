# Solgrave 3D models: what the game expects

The game draws its world in real time in the browser (three.js). Every figure, tree, rock and building is a
`.glb` file made by a Blender script in this folder. This page is the contract between those scripts and the game.

Check a model with `node tools/art3d/glb.mjs check FILE.glb --kind KIND` (kinds: `blade`, `champion`, `eidolon`,
`prop`, `structure`). A model is done only when the checker prints `PASS` and its preview pictures look right.
`node tools/art3d/glb.mjs index` rewrites `assets/models/index.json`, the list the game loads from.

## Rules for every model

- **Blender**: `/opt/homebrew/bin/blender -b -P tools/art3d/SCRIPT.py -- ARGS` (Blender 5.3.1, headless).
- **Scale**: 1 Blender unit = 1 game unit. Sizes are given per model below.
- **Axes**: build with Z up, the front of the model facing **−Y**. The origin is the centre of the footprint,
  on the ground (the lowest point of the model is at Z = 0). Export with Y up (the exporter's default).
- **One file per model**, format GLB, modifiers applied, no cameras, lights, armatures or animations.
- **No image textures and no procedural shader nodes** (they do not survive the export). Every material is a plain
  Principled BSDF using only Base Color, Metallic, Roughness, and Emission Color + Strength.
- **Material names** come from the lists below, lower case. The game finds materials by name
  (for example it recolours `house` and makes `glow` bloom).
- **Vertex colours are required** (exported as `COLOR_0`, float, linear). They are multiplied with the material
  colour in the game and carry the "paint job": ambient occlusion in the creases, a soft top-down highlight,
  lighter worn edges, and small colour variation. Keep them between about 0.3 and 1.0, flat open areas near 0.85.
- **Normals**: smooth by angle (about 35°), so hard edges stay crisp and round forms stay smooth.
- **Size limits** (triangles / file size): blade 30k / 2 MB; champion 40k / 2.5 MB; eidolon 45k / 3 MB;
  scattered props 300–5k depending on the prop (see below); structures up to 30k / 2 MB.
- Write a preview picture for every model: `tools/art3d/_preview/NAME.png`, four views side by side
  (front, three-quarter, back three-quarter, and from 45° above as the game camera sees it).

## Material names

Figures: `house` (the house's main colour), `house_dark` (its dark shade), `trim` (gold or brass), `steel`,
`dark` (blackened metal or lacquer), `leather`, `cloth` (undyed), `skin`, `bone`, `wood`, `stone` (the base),
`glow` (emissive: eyes, lanterns, embers, runes).

Props and structures: `rock`, `stone`, `stone_dark`, `wood`, `bark`, `leaf`, `blossom`, `moss`, `reed`, `glass`,
`salt`, `basalt`, `bone`, `bronze`, `trim`, `roof`, `plaster`, `cloth`, `dark`, `glow`.

Emissive parts use `glow` (emission strength 3–8). Use it sparingly: it blooms brightly in the game.

## Figures

Each stands on a round base like a tabletop miniature. The base is `stone` with a rim ring in `house`
(the rim is how players tell whose piece it is from above), top surface slightly textured.

| Kind | File | Height to top of head | Tallest point allowed | Base radius × height | Reach from centre |
|---|---|---|---|---|---|
| Blade | `assets/models/units/HOUSE-blade.glb` | 4.0 ± 0.2 | 5.6 | 1.5 × 0.25 | ≤ 3.2 |
| Champion | `assets/models/units/HOUSE-champion.glb` | 5.2 ± 0.2 | 7.4 | 1.9 × 0.30 | ≤ 4.0 |
| Eidolon | `assets/models/eidolons/NAME.glb` | 3–9 (see below) | 9.5 | 2.1 × 0.30 | ≤ 4.5 |

Houses: `vael` (gold `#f0b23c`), `morrow` (violet `#9a7bff`), `thorne` (red `#e5484d`), `ilex` (teal `#2fc6a4`).

Eidolons are summoned by any house, so their accent parts (base rim, sashes, eyes or markings) use the `house`
material with a **white** base colour; the game tints it to the summoner's colour.
Names: `cinder-hound`, `glass-seraph`, `umbral-stag`, `pyre-wyrm`, `solar-colossus`, `eclipse-moth`.

**Lighter copies.** After a figure is delivered or changed, run `bash tools/art3d/make-lods.sh`. It writes a copy
of every new or changed figure, cut down to 9,000 to 10,000 triangles with the base left exactly as it is, into
`assets/models/lod/` (`tools/art3d/lod.py` does one), and rebuilds the index. The game shows that copy while the
figure is small on screen, and always uses it for the shadow and the see-through outline. Never edit a file in
`lod/` by hand. `assets/models/lod/made-from.json` records, as checksums, which figure file each copy was made from
(`tools/art3d/lod-record.mjs` keeps it; `make-lods.sh` calls it). `node test/models-check.mjs` fails when a figure or
a copy no longer matches that record, so it gives the same answer in a fresh download, where file times mean nothing.

**In the game** (`js/world/figures.js`): the long creatures (`cinder-hound`, `umbral-stag`, `pyre-wyrm`) are stood a
little side-on on their bases so their shape shows from above; every figure faces the viewer's side of the map.

## Props (scattered many times, so keep them light and use at most three materials each)

Files go in `assets/models/props/`. Sizes are height (H) and footprint radius (R) in game units.

| Name | What | Size | Triangles |
|---|---|---|---|
| `tree-orchard-a/b/c` | pale blossom trees of the Pale Orchards | H 5.5–7, R 2–2.6 | ≤ 5k |
| `tree-dusk-a/b/c` | tall dark cypress-like trees | H 6–9, R 1.2–2 | ≤ 4k |
| `tree-dead-a/b` | bare twisted trees | H 5–7 | ≤ 2.5k |
| `tree-ember-a/b` | charred trees with glowing ember tips | H 5–6 | ≤ 2.5k |
| `bush-a/b` | shrubs | H 1–1.6 | ≤ 900 |
| `reed-a/b` | marsh reed clumps | H 2–2.6 | ≤ 700 |
| `rock-a/b/c/d/e` | boulders | R 0.6–2.2 | ≤ 500 |
| `crystal-a/b/c/d` | glass shard clusters of the Glasswaste | H 1.5–6 | ≤ 500 |
| `spire-a/b/c/d` | tall rock towers of the Vigil Spires | H 12–22, R 2–4 | ≤ 3k |
| `salt-a/b/c` | salt pillars and crusts | H 1.5–5 | ≤ 800 |
| `basalt-a/b/c` | basalt column clusters with lava seams | H 2–6 | ≤ 1.2k |
| `bones-a/b` | giant rib arcs half buried in salt | length 8–14 | ≤ 2k |

## Structures (placed once or a few times)

Files go in `assets/models/props/` too.

| Name | What | Size |
|---|---|---|
| `site` | the dais a piece stands on: stone disc with an inlaid ring of sun rays | R 2.3, H 0.18, ≤ 700 tris |
| `sunwell-ring` | the great ring around the Sunwell: seven tall pylons leaning inward on a stepped stone ring; the pool itself is drawn by the game (leave radius < 6.5 empty and the ring between radius 8.5 and 11.5 flat, pieces stand there) | outer R 14.5, H 9–11, ≤ 30k |
| `lm-glasswaste` | landmark: a shattered glass obelisk with shards hanging in the air | R ≤ 5, H 10–14, ≤ 15k |
| `lm-cinderreach` | landmark: a ruined forge gate on a volcanic vent, lava running | same |
| `lm-orchards` | landmark: a pale stone rotunda shrine with a tree growing through it | same |
| `lm-hollowmere` | landmark: a drowned, leaning bell tower with a great bronze bell | same |
| `lm-spires` | landmark: a watchtower built on a rock spire, beacon fire on top | same, H up to 20 |
| `lm-saltgrave` | landmark: a colossal skull and ribs crusted in salt, a tomb door in the brow | same |
| `ruin-arch-a/b`, `ruin-column-a/b/c`, `ruin-wall-a/b`, `standing-stone-a/b/c` | old ruins | H 2–7, ≤ 1.5k |
| `hut-a/b/c`, `tent-a/b`, `well`, `brazier`, `lantern-post`, `fence`, `shrine-small` | signs of life | H 1–5, ≤ 2k |

A landmark's front (−Y in Blender, +Z in the file) is turned by the game to face where the player first sees the
island from, the south (`js/world/land.js`). A province's tint colours only a model's stone (`stone*`, `rock`,
`salt`, `basalt`, `bone`, `plaster`); gold marks, moss, wood and cloth keep their own colours.

## Making a model again

Run from the project folder. Blender is `/opt/homebrew/bin/blender` (5.3.1).

| What | Command |
|---|---|
| one figure (20 to 40 s) | `blender -b -P tools/art3d/fig_vael_blade.py` (add `-- quick` for a clay picture and no file) |
| all figures, or some | `tools/art3d/fig_all.sh` or `tools/art3d/fig_all.sh vael_blade glass_seraph`; prints PASS or FAIL for each |
| the figure line-ups | `blender -b -P tools/art3d/fig_lineup.py` (`-- tint` shows the creatures in house colours) |
| one piece of scenery | `blender -b -P tools/art3d/SCRIPT.py -- NAME` (add `dry` to try without delivering) |
| check every scenery file | `python3 tools/art3d/propcheck.py` |
| a mock of the whole map, or of a village | `blender -b -P tools/art3d/propscene.py -- map` or `-- hamlet` |
| after any figure changed | `bash tools/art3d/make-lods.sh`, then `node test/models-check.mjs` |

Figure scripts are `fig_HOUSE_KIND.py` and `fig_NAME.py` on the kit `figkit.py` (extras in `figx_*.py`).
Scenery scripts are `props_*.py` on the kit `propkit.py`: `props_site`, `props_sunwell`, `props_trees` (orchard
trees), `props_flora` (other trees, bushes, reeds), `props_minerals` (rocks, crystals, salt, basalt),
`props_spires`, `props_bones`, `props_lm_PROVINCE` (landmarks), `props_ruins`, `props_life_huts`, `props_life`
(well, shrine, brazier, lantern post, fence), `props_tents`. Pictures of every model are in `_preview/`.

**Two scripts that must only be run with `dry`:** `props_life_camp.py` holds alternative tents that were never
reviewed and would overwrite the delivered ones; `props_test.py` is the scenery kit's self-test.

## Known weak spots (25 December 2026)

Recorded by the people who made the models, so that the next pass starts from them.

- **Kit faults still open** (worked round in single figure scripts): a part that goes below the base lifts the
  whole model and the checker still passes (`_scratch/t_basecheck.py` catches it); cloth can cut through a garment
  under it; a shade setting can only darken a material; straps and cloaks ignore the wider-body setting; vertex
  colours cannot go below 0.30, so deep darks come only from the `dark` material.
- **Figures:** the Morrow Blade's mantle is one flat violet area; the Thorne pieces are dark and busy; the Ilex
  Blade's hat brim hides its face from above; the Glass Seraph has no real transparency and reads grey; the Cinder
  Hound's head and tail reach past its base; the Solar Colossus has plain mitten fists.
- **Scenery:** `lm-glasswaste` is the plainest landmark and is shorter than the tallest crystals behind it; the
  rock spires are regular stacks; tents and fence are simple shapes made last; rocks have little painted detail;
  undersides were never looked at, so the flat foot of a rock may show on a steep slope.
- **None of the models was looked at in the game by its maker.** The game-side look was checked separately, from
  screenshots (`test/shots/`).
