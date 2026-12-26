# The Solgrave teaser

A 73-second film for the LinkedIn post, in two shapes. Made on 26 December 2026 with the `blender-product-film`
kit, changed for this film. The rules it follows are in `promo/BRIEF.md`.

## The finished files (`~/Movies/Solgrave/`)

| File | What |
|---|---|
| `Solgrave - teaser (16x9).mp4` | 1920 x 1080, 24 pictures a second, 1 min 13 s, −14.0 LUFS |
| `Solgrave - teaser (4x5).mp4` | 1080 x 1350 for the feed, the same film and sound |
| the two `.srt` files | the spoken words, 15 lines |
| `Solgrave - teaser poster.jpg` | the title over the dying sun (the 16:9 film at 3.65 s) |
| `drafts/teaser-draft*.mp4`, `drafts/teaser-*-sheet.jpg` | the half-size draft, and contact sheets of the draft and of the finished films |

## What is in this folder

| File | What |
|---|---|
| `film.py` | the whole plan on one page: shots and their lengths, the game clips used, words on screen, spoken lines, music and effects, framing of each shape, full-quality settings |
| `facts.md` | every claim the film speaks or shows, and where it comes from |
| `shots.py`, `stage.py` | the path-traced shots (the game's own model files on a stage) |
| `text.py` | pictures of real source text and real test output, read from the game's files |
| `cards.py` | the words on screen, drawn for each shape |
| `sound.py` | the game's own music and effects, and the voice, mixed |
| `edit.py` | cuts the film for each shape |
| `make.py` | every command (see its first lines) |
| `studio.py`, `props.py`, `filmtools.py`, `synth.py`, `voice.py`, `kit.py`, `parts.py`, `screens.py`, `turntable.py` | the kit |
| `voice/` | the spoken lines (Kokoro, voice `bm_george`) and what a listening program heard in them |
| `build/` | everything that can be made again (14 GB): the path-traced pictures, the clips cut to size, logs, trials in `build/try/` |

## Making it again

In this folder, with any Python 3.9 or newer; Blender 5 and ffmpeg are needed:

    python3 make.py draft            the whole film at half size, both shapes
    python3 make.py film --detach    full quality; `tail -3 film.log` shows how far it is
    python3 make.py deliver film     copies the films, subtitles and poster to ~/Movies/Solgrave

Only shots whose code or length changed are path traced again; words, sound and the game clips are quick. A
change of words or timing alone needs no path tracing: a few minutes for both shapes (on 26 December the sound, the
edit of both shapes and their checks took under five minutes). The path tracing takes
the shared lock `promo/render.lock` in turns, as the brief asks. The full-quality settings, and the measurements
behind them, are in `film.py` under `FULL` (the whole render took 56.5 minutes of rendering on 26 December).

## Known limits

Its maker could not hear the sound or watch the motion: both were only measured, and looked at as still pictures.
The list of what is weak is in the maker's report of 26 December; the claims' sources are in `facts.md`.
