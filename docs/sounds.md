# The sound of Solgrave

Every sound in the game is computed by the Python scripts in [`tools/audio/`](../tools/audio/) from sine waves and
noise. There are no recordings, no samples and no presets. The finished files are the 23 MP3s in
[`assets/audio/`](../assets/audio/): five pieces of music and eighteen effects.

Click a name below to open the file. The lengths were measured from the finished files.

## The music: five pieces on one theme, "The Last Light"

Key centre D, Phrygian (D E♭ F G A B♭ C), with brighter notes (B, E, F♯) let in rarely
(`tools/audio/music.py`). The four looping pieces are cut so that the bar lines meet when a loop comes round.

| File | Its name in the score | Tempo and length | When the game plays it |
|---|---|---|---|
| [`music-title.mp3`](../assets/audio/music-title.mp3) | Title – The Last Light | 60 beats a minute, 18 bars, 72.0 s | the title screen |
| [`music-play.mp3`](../assets/audio/music-play.mp3) | Gameplay – Four Houses | 72 beats a minute, 56 bars, 186.7 s | the first two ages |
| [`music-dusk3.mp3`](../assets/audio/music-dusk3.mp3) | Final Age – Totality | 72 beats a minute, 44 bars, 146.7 s | the third and last age |
| [`music-battle.mp3`](../assets/audio/music-battle.mp3) | Raid – Blades at Dusk | 144 beats a minute, 24 bars, 40.0 s | during a raid, then the age's music returns |
| [`music-end.mp3`](../assets/audio/music-end.mp3) | Scoreboard – The Shadow Lifts | 66 beats a minute, 9 bars, 37.2 s | the end of the game; played once, not looped |

## The eighteen effects, tuned to the same D

The descriptions are the ones written beside each effect in `tools/audio/sfx.py`.

| File | What it is | Length |
|---|---|---|
| [`click.mp3`](../assets/audio/click.mp3) | a button click | 0.1 s |
| [`hover.mp3`](../assets/audio/hover.mp3) | a very soft tick, kept quiet on purpose | 0.1 s |
| [`card.mp3`](../assets/audio/card.mp3) | a card slides, then lands | 0.3 s |
| [`draft.mp3`](../assets/audio/draft.mp3) | a card is chosen: a soft glass shimmer | 0.6 s |
| [`muster.mp3`](../assets/audio/muster.mp3) | a piece set on stone, with a small ring | 0.4 s |
| [`march.mp3`](../assets/audio/march.mp3) | four steps in sand | 0.6 s |
| [`rite.mp3`](../assets/audio/rite.mp3) | a ritual: a rising glass chord | 1.1 s |
| [`vow.mp3`](../assets/audio/vow.mp3) | a secret vow: a low bell and whispers | 1.0 s |
| [`horn.mp3`](../assets/audio/horn.mp3) | a raid is declared: a horn call on D, G, A | 1.6 s |
| [`clash.mp3`](../assets/audio/clash.mp3) | a metal clash and a boom | 1.3 s |
| [`gain.mp3`](../assets/audio/gain.mp3) | Light gained: a chime on A and D | 0.6 s |
| [`track.mp3`](../assets/audio/track.mp3) | a track rises: D, F, A plucked | 0.8 s |
| [`pass.mp3`](../assets/audio/pass.mp3) | a player withdraws: a thud and a breath | 0.6 s |
| [`turn.mp3`](../assets/audio/turn.mp3) | your turn: one bell | 0.7 s |
| [`nightfall.mp3`](../assets/audio/nightfall.mp3) | an age ends: a deep gong | 4.4 s |
| [`swallow.mp3`](../assets/audio/swallow.mp3) | a province is swallowed: a falling rumble and crumbling stone | 3.7 s |
| [`victory.mp3`](../assets/audio/victory.mp3) | the head of the theme, in D major | 4.3 s |
| [`defeat.mp3`](../assets/audio/defeat.mp3) | the theme's falling close: F, E♭, D | 3.3 s |

## How they are made

- **`tools/audio/synth.py`** is the instrument maker. Each instrument is a function that returns numbers: four
  solo voices (a viol, a cello, a ney, which is a reed flute, and a horn), a choir, strings, a plucked string,
  bells, glass, hand drums, a shaker, a gong, and the room they sound in (the echo is computed too).
- **`tools/audio/music.py`** is the score: the theme, the chords under it, and the five pieces built from them.
- **`tools/audio/sfx.py`** holds the eighteen effects.
- **`tools/audio/build.py`** renders everything and writes the MP3s; ffmpeg is used only to make the MP3 files.
  Each piece of music is brought to a set loudness (targets between −17.5 and −16 LUFS, the raid music the
  loudest); the effects peak 3 dB below full scale, except the hover tick, which is 14 dB below.
- **`tools/audio/verify.py`** measures the finished files: length, loudness, peaks, the join where a loop comes
  round, gaps, tone balance and pitch.

To make them again (needs Python with numpy and scipy, and ffmpeg):

```
python3 tools/audio/build.py            # everything
python3 tools/audio/build.py title horn # only the pieces or effects you name
python3 tools/audio/verify.py           # measure the finished files
```

One of the game's tests (`test/audio-check.mjs`) loads all 23 files in the browser and checks that each one
decodes and is not silent. The sounds were checked by measurement; whether they sound good is for a
listener to judge.
