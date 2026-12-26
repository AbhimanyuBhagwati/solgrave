# The film "How Solgrave was made"

This folder holds everything that makes the making-of film: its words, its pictures and its sound mix.
The film is written as a script (`making.py`). The words are spoken first and measured, and every picture
is then drawn in time with the line it belongs to.

## What is here

| File | What it does |
|---|---|
| `making.py` | The film itself: each scene, the lines spoken in it, and what it draws while they are spoken. |
| `facts.json` | Every number the film shows, each with the file it was read from. Written by `prep.py facts`. |
| `glb-check.txt` | What the game's own model checker printed for the 14 figures on 26 December 2026 (`node tools/art3d/glb.mjs check FILE.glb --kind …`). The checker scene shows five of these lines. |
| `prep.py` | Reads those facts from the project, draws every sound's waveform and spectrum from its file, and cuts footage into pictures. |
| `clips.sh` | The six cuts of real footage the film plays (from `promo/footage/clips/`). |
| `stages.py` | Runs in Blender: rebuilds the Vael knight with the game's own kit (`tools/art3d/figkit.py`), stopped after each stage, for the chapter "Sculpting by script". |
| `sound.py` | The mix: the voice in front, the game's own music quietly under it, and in the chapter "The sound" the game's sounds as themselves. |
| `check_sound.py` | Reads a finished film and checks that every spoken line and every game sound sits where the plan put it. |
| `lesson.py`, `make.py`, `filmtools.py`, `synth.py`, `voice.py` | The drawing and film engine, from the `blender-lesson-video` kit, changed for this film. |
| `locked.sh` | Runs one long job while holding the shared render lock (`promo/BRIEF.md`). |

`build/`, `_work/`, `out/` and `voice/` are made by these scripts and are not kept in the repository.

## To make the film again

It needs ffmpeg, Blender 5, a Python with `skia-python` and `numpy`, and for the voice `kokoro_onnx` with the
Kokoro voice model and a Whisper model to listen with (the file `~/.config/blender-video/settings.json` says where
that Python and the voice model are; the top of `voice.py` says more). The footage in `promo/footage/clips/` must
be there first; `promo/footage/MANIFEST.md` says how it is captured.

```
cd promo/making
blender -b -P stages.py -- probe           # a small picture of every stage of the knight, and its own numbers
blender -b -P stages.py -- turn stand,pose,body,armour,full,paint,final 360 720x900
blender -b -P stages.py -- rays 1200x1500  # the kit's own 32 rays for three corners of the knight
python3 prep.py facts                      # facts.json, read from the project's own files and the two steps above
python3 prep.py sound                      # a waveform and a spectrum for each of the 23 sound files
sh clips.sh                                # the six cuts of real footage
python3 make.py voice making.py            # speaks every line, then checks each one by listening to it
python3 make.py sheet making.py            # pictures all through every scene, to look at
python3 make.py film making.py draft       # the whole film, small and quick
python3 make.py film making.py             # full quality: out/making.mp4, out/making.srt
python3 check_sound.py out/making.mp4
```

The film is drawn on the processor only (skia and x264). Nothing here changes the game: the scripts read the
project's files and write only inside this folder.

## What the scripts check, and what they cannot

- `make.py voice` listens to every spoken line with speech recognition and lists the words it heard differently.
- `make.py film` measures the finished file: its length, loudness and peaks, and looks for silence, black
  frames and a picture that stands still.
- `check_sound.py` finds each spoken line and each game sound in the finished file and says how far it is from
  its planned time.
- `prep.py clip` refuses footage that is not in the colour form it expects. `making.py` stops if the sentence it
  quotes from `js/engine.js`, or a composer's note it quotes from `tools/audio/music.py`, is no longer in that file.
  The other code panels show lines by their numbers, so look at them again if those files change.

None of these can hear whether the film sounds good or see whether it moves well. A person has to play it.
