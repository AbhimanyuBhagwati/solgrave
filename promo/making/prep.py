#!/usr/bin/env python3
"""Gets the real material ready for the film. Everything it makes goes to build/ (throw-away, can be made again).

    python3 prep.py facts            facts.json: every number the film shows, read from the project's own files
    python3 prep.py sound            build/sound/NAME.json (waveform) and NAME.png (spectrum) for all 23 sound files
    python3 prep.py clip NAME FILE [START SECONDS]   cuts a film clip into pictures: build/clips/NAME/0001.jpg …
    python3 prep.py flip NAME PICTURE …              the same from single pictures (an animation strip)

It reads the game's files and changes none of them. Needs ffmpeg; `sound` needs numpy and skia (it moves itself
into the Python that has them, like make.py).
"""
import json
import os
import pathlib
import re
import subprocess as sp
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BUILD = HERE / 'build'
AUDIO = ROOT / 'assets' / 'audio'
SR = 44100                                        # the sound files' own rate

MUSIC = ['title', 'play', 'dusk3', 'battle', 'end']
SFX = ['click', 'hover', 'card', 'draft', 'muster', 'march', 'rite', 'vow', 'horn', 'clash', 'gain', 'track', 'pass', 'turn',
       'nightfall', 'swallow', 'victory', 'defeat']


def into_skia():
    try:
        import skia  # noqa: F401
        import numpy  # noqa: F401
        return
    except ImportError:
        pass
    sys.path.insert(0, str(HERE))
    import filmtools as ft
    s = ft.settings()
    py = os.path.expanduser(s.get('lesson_python') or s.get('kokoro_python') or '~/.local/share/blender-video/kokoro/bin/python')
    os.execv(py, [py, __file__] + sys.argv[1:])


# ── facts ────────────────────────────────────────────────────────────────────
def count(path):
    return len((ROOT / path).read_text().split('\n')) - 1


def facts():
    """Every number in the film, with the file it was read from. Nothing here is typed in by hand except the three
    times that only the brief knows (marked 'promo/BRIEF.md')."""
    F = {}

    def put(key, value, source):
        F[key] = {'value': value, 'from': source}

    sim = (ROOT / 'test/shots/logs/rules-simulation.log').read_text()
    put('games', int(re.search(r'(\d+) games completed with no rule violations', sim)[1]), 'test/shots/logs/rules-simulation.log, line 1')
    put('wins', {m[1]: int(m[2]) for m in re.finditer(r'^(\w+)\s+wins\s+(\d+)', sim, re.M)}, 'test/shots/logs/rules-simulation.log')
    put('sim_line', sim.split('\n')[0], 'test/shots/logs/rules-simulation.log, line 1')
    for key, path in (('engine_lines', 'js/engine.js'), ('ai_lines', 'js/ai.js'), ('figkit_lines', 'tools/art3d/figkit.py'),
                      ('synth_lines', 'tools/audio/synth.py'), ('music_lines', 'tools/audio/music.py'), ('sfx_lines', 'tools/audio/sfx.py'),
                      ('knight_lines', 'tools/art3d/fig_vael_blade.py')):
        put(key, count(path), 'line count of ' + path)
    put('js_lines', sum(count(str(p.relative_to(ROOT))) for p in [*ROOT.glob('js/*.js'), *ROOT.glob('js/world/*.js')]), 'line count of js/*.js and js/world/*.js')
    index = json.loads((ROOT / 'assets/models/index.json').read_text())
    figs = {k: v for k, v in index.items() if k.startswith(('units/', 'eidolons/'))}
    lods = {k: v for k, v in index.items() if k.startswith('lod/')}
    props = {k: v for k, v in index.items() if k.startswith('props/')}
    put('figures', len(figs), 'assets/models/index.json (units/ and eidolons/)')
    put('figure_tris', [min(v['tris'] for v in figs.values()), max(v['tris'] for v in figs.values())], 'assets/models/index.json')
    put('lod_tris', [min(v['tris'] for v in lods.values()), max(v['tris'] for v in lods.values())], 'assets/models/index.json (lod/)')
    put('props', len(props), 'assets/models/index.json (props/)')
    put('tris', {k.split('/')[1]: v['tris'] for k, v in figs.items()}, 'assets/models/index.json')
    put('heights', {k.split('/')[1]: v['h'] for k, v in figs.items()}, 'assets/models/index.json')
    put('sounds', len(list(AUDIO.glob('*.mp3'))), 'files in assets/audio')
    speed = (ROOT / 'test/shots/logs/speed-retina-size.log').read_text()
    m = re.search(r'each frame: (\d+) drawing commands, ([\d.]+) million triangles', speed)
    put('draws', int(m[1]), 'test/shots/logs/speed-retina-size.log')
    put('million_tris', float(m[2]), 'test/shots/logs/speed-retina-size.log')
    readme = (ROOT / 'README.md').read_text()
    m = re.search(r'(\d+) to (\d+) frames a second at default quality', readme)
    put('fps', [int(m[1]), int(m[2])], 'README.md, "What was measured"')
    put('real_click_games', 6 if 'Six whole games in which every move of the human house was a real mouse click' in readme else None, 'README.md, "What was measured"')
    logs = (ROOT / 'tools/art3d/_preview/progress-figures.log').read_text().split('\n')
    find = lambda words: next(ln for ln in logs if words in ln)
    put('log_start', find('figures: started')[:16], 'tools/art3d/_preview/progress-figures.log')
    put('log_first', find('vael-blade first PASS'), 'tools/art3d/_preview/progress-figures.log')
    put('log_helpers', find('helpers started'), 'tools/art3d/_preview/progress-figures.log')
    put('log_review', find('reviews sent to the four helpers'), 'tools/art3d/_preview/progress-figures.log')
    put('log_hound', find('cinder-hound: reworked as the lead asked'), 'tools/art3d/_preview/progress-figures.log')
    put('log_thorne', find("thorne-blade: final"), 'tools/art3d/_preview/progress-figures.log')
    put('log_morrow', find("morrow-champion: final"), 'tools/art3d/_preview/progress-figures.log')
    put('log_final', find('lead: FINAL'), 'tools/art3d/_preview/progress-figures.log')
    props_log = (ROOT / 'tools/art3d/_preview/progress-props.log').read_text().split('\n')
    put('props_helpers', next(ln for ln in props_log if 'three helpers started' in ln), 'tools/art3d/_preview/progress-props.log')
    put('props_done', next(ln for ln in props_log if ln[6:].startswith('DONE')), 'tools/art3d/_preview/progress-props.log')
    put('first_message', '19:28', 'promo/BRIEF.md (the owner\'s chat record)')
    put('change_of_course', '20:37', 'promo/BRIEF.md (the owner\'s chat record)')
    put('last_checks', '23:40', 'promo/BRIEF.md; README.md "What was measured"')
    verify = HERE / '_work' / 'verify-output.txt'
    if verify.exists():
        rows = {}
        for ln in verify.read_text().split('\n'):
            m = re.match(r'(music-\w+|\w+)\s+([\d.]+)\s+(-?[\d.]+)\s+([\d.]+)\s+(-?[\d.]+)', ln)
            if m and not ln.startswith(' '):
                rows[m[1]] = dict(seconds=float(m[2]), lufs=float(m[3]), peak=float(m[5]))
        put('measured', rows, 'output of tools/audio/verify.py, run 26 December 2026 (kept in _work/verify-output.txt)')
    # the sound: read from the code that makes it (as text: nothing of the project is run or imported)
    music = (ROOT / 'tools/audio/music.py').read_text()
    block = music[music.index('"A1": ['):music.index('"A2": [')]
    put('theme', [[float(b), float(d), n] for b, d, n in re.findall(r'\(([\d.]+), ([\d.]+), "(\w+)"\)', block)], 'tools/audio/music.py, THEME["A1"]: (beat, length, note)')
    put('pieces', {k: dict(title=t, bpm=int(bpm), bars=int(bars)) for k, t, bpm, bars in
                   re.findall(r'"(\w+)": \(\w+, "([^"]+)", dict\(bpm=(\d+), bars=(\d+)\)\)', music)}, 'tools/audio/music.py, PIECES')
    put('preroll', float(re.search(r'^PREROLL = ([\d.]+)', music, re.M)[1]), 'tools/audio/music.py, PREROLL')
    put('key', re.search(r'Key centre (D, Phrygian \([^)]+\))', music)[1], 'tools/audio/music.py, first lines')
    put('end_close', [[float(b), float(d), n] for b, d, n in re.findall(r'\(([\d.]+), ([\d.]+), "([A-G]#?b?\d)", [\d.]+\)',
                                                                       music[music.index('fin = ['):music.index('solo(m, fin')])], 'tools/audio/music.py, end(): fin')
    sfx = (ROOT / 'tools/audio/sfx.py').read_text()
    put('sfx', [[n, int(pk), d] for n, pk, d in re.findall(r'"(\w+)": \(\w+, (-?\d+), "([^"]+)"\)', sfx)], 'tools/audio/sfx.py, SFX: (name, peak in dB, what it is)')
    put('synth_words', (ROOT / 'tools/audio/synth.py').read_text().split('\n')[0].strip('"') + ' ' + (ROOT / 'tools/audio/synth.py').read_text().split('\n')[2].split('.')[0] + '.',
        'tools/audio/synth.py, lines 1 and 3')
    # the knight, rebuilt here stage by stage from its own script (stages.py)
    probe = BUILD / 'turn' / 'probe' / 'info.json'
    if probe.exists():
        d = json.loads(probe.read_text())
        put('knight_tris_rebuilt', d['tris'], 'promo/making/stages.py: the knight rebuilt from tools/art3d/fig_vael_blade.py with the kit (build/turn/probe/info.json)')
        put('head_unit', d['ruler']['hu'], 'the kit\'s Rig for a blade: body height / 7.5 (build/turn/probe/info.json)')
        put('base_top', d['ruler']['ground'], 'the kit\'s KINDS["blade"]["base"]: the top of the base (build/turn/probe/info.json)')
    rays = BUILD / 'turn' / 'rays.json'
    if rays.exists():
        d = json.loads(rays.read_text())
        put('knight_corners', d['corners'], 'the kit\'s own paint() on the rebuilt knight: "PAINT 8730 verts" (build/turn/rays.log)')
        put('rays', d['count'], 'tools/art3d/figkit.py: def paint(o, rays=32, …)')
        put('ray_reach', d['dist'], 'tools/art3d/figkit.py: KINDS["blade"]["ao"]')
    check = HERE / 'glb-check.txt'                    # what `node tools/art3d/glb.mjs check FILE --kind …` printed for the 14 figures
    if check.exists():
        rows = re.findall(r'^([\w-]+)\.glb\s+(\d+) tris\s+([\d.]+) MB\s+height ([\d.]+).*\n(PASS|FAIL)', check.read_text(), re.M)
        put('checked', [[n, int(t), float(mb), float(h), ok] for n, t, mb, h, ok in rows], 'output of node tools/art3d/glb.mjs check, run 26 December 2026 (kept in promo/making/glb-check.txt)')
    sim_rows = re.search(r'per game: actions\s+([\d.]+)\s+raids\s+([\d.]+)', sim)
    put('actions_per_game', float(sim_rows[1]), 'test/shots/logs/rules-simulation.log, last line')
    (HERE / 'facts.json').write_text(json.dumps(F, indent=1, ensure_ascii=False))
    for k, v in F.items():
        print('%-18s %s' % (k, str(v['value'])[:110]))


# ── sound ────────────────────────────────────────────────────────────────────
def decode(path, rate=SR):
    import numpy as np
    raw = sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(rate), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').reshape(-1, 2).T.astype(float)


PALETTE = [(0., (7, 4, 13)), (.25, (38, 22, 74)), (.5, (104, 72, 190)), (.72, (214, 120, 72)), (.88, (240, 178, 60)), (1., (255, 246, 222))]


def spectrum_picture(x, out, width=720, height=200, lo=45., hi=9500., floor=-66.):
    """The loudness of every pitch over time, low notes at the bottom, as a picture. x: mono samples."""
    import numpy as np
    import skia
    n = len(x)
    win = int(min(4096, max(256, 2 ** round(np.log2(max(n / 24, 256))))))
    nfft = max(4096, win)
    centres = np.linspace(0, n - 1, width).astype(int)
    pad = np.concatenate([np.zeros(win // 2), x, np.zeros(win // 2)])
    hann = np.hanning(win)
    freqs = np.geomspace(lo, hi, height)
    bins = freqs * nfft / SR
    S = np.empty((height, width))
    for j, c in enumerate(centres):
        m = np.abs(np.fft.rfft(pad[c:c + win] * hann, nfft)) / (hann.sum() / 2)
        S[:, j] = np.interp(bins, np.arange(len(m)), m)
    db = 20 * np.log10(S + 1e-9)
    v = np.clip((db - db.max() - floor) / (-floor - 4), 0, 1)[::-1]            # 0 dark … 1 bright; high notes on top
    stops, cols = np.array([p for p, _ in PALETTE]), np.array([c for _, c in PALETTE], float)
    rgb = np.stack([np.interp(v, stops, cols[:, k]) for k in range(3)], axis=-1)
    px = np.dstack([rgb, np.full(v.shape, 255.)]).astype(np.uint8)
    skia.Image.fromarray(np.ascontiguousarray(px), colorType=skia.kRGBA_8888_ColorType).save(str(out))


def sound():
    import numpy as np
    out = BUILD / 'sound'
    out.mkdir(parents=True, exist_ok=True)
    for name in ['music-' + m for m in MUSIC] + SFX:
        x = decode(AUDIO / (name + '.mp3'))
        mono = np.abs(x).max(axis=0)
        seconds = x.shape[1] / SR
        n = int(seconds * 100) if name.startswith('music') else 480           # slices: 100 a second for music, 480 in all for an effect
        edges = np.linspace(0, len(mono), n + 1).astype(int)
        env = [float(mono[a:max(b, a + 1)].max()) for a, b in zip(edges, edges[1:])]
        peak = max(env)
        (out / (name + '.json')).write_text(json.dumps(dict(seconds=round(seconds, 3), peak=round(peak, 4), env=[round(v / peak, 4) for v in env])))
        if not name.startswith('music'):
            spectrum_picture(x.mean(axis=0), out / (name + '.png'))
        print('%-13s %7.3f s  peak %.2f' % (name, seconds, peak), flush=True)


def excerpt(name, start, seconds, width=1500, height=260):
    """The spectrum of a part of a piece of music: build/sound/NAME.png (called from the film's own list)."""
    x = decode(AUDIO / (name + '.mp3')).mean(axis=0)
    spectrum_picture(x[int(start * SR):int((start + seconds) * SR)], BUILD / 'sound' / (name + '.png'), width, height)


# ── clips of real footage ────────────────────────────────────────────────────
def clip(name, film, start=None, seconds=None, fps=30, size='1920:1080'):
    folder = BUILD / 'clips' / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob('*.jpg'):
        old.unlink()
    cut = (['-ss', str(start)] if start else []) + (['-t', str(seconds)] if seconds else [])
    # A JPEG picture is read back with the older colour sums (BT.601, full range); the footage is BT.709, narrow
    # range. Without this exact change of sums the reds came out darker and the greens yellower (measured: up to
    # 10 steps of 255). Full colour detail (4:4:4), so that nothing more is lost on the way.
    said = sp.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_space,color_range', '-of', 'default=nw=1', str(film)],
                  capture_output=True, text=True, check=True).stdout
    said = dict(line.split('=', 1) for line in said.split() if '=' in line)
    assert said.get('color_space') == 'bt709' and said.get('color_range') == 'tv', 'this footage is not narrow-range BT.709: %s says %r' % (film, said)
    sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', *cut, '-i', str(film), '-vf',
            'fps=%d,scale=%s:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp'
            ':in_color_matrix=bt709:out_color_matrix=bt601:in_range=tv:out_range=pc,crop=%s,format=yuvj444p' % (fps, size, size),
            '-q:v', '2', str(folder / '%04d.jpg')], check=True)
    n = len(list(folder.glob('*.jpg')))
    (BUILD / 'clips' / (name + '.json')).write_text(json.dumps(dict(frames=n, fps=fps, source=str(film), start=start or 0)))
    print('%s: %d pictures from %s' % (name, n, film))


def flip(name, pictures, fps=8, size='1920:1080'):
    """An animation strip (single pictures) as a clip that plays at `fps` pictures a second."""
    folder = BUILD / 'clips' / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob('*.jpg'):
        old.unlink()
    for i, p in enumerate(pictures, 1):
        sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(p), '-vf',
                'scale=%s:force_original_aspect_ratio=increase:flags=lanczos,crop=%s' % (size, size), '-q:v', '2', '-frames:v', '1', '-update', '1',
                str(folder / ('%04d.jpg' % i))], check=True)
    (BUILD / 'clips' / (name + '.json')).write_text(json.dumps(dict(frames=len(pictures), fps=fps, source=[str(p) for p in pictures], start=0)))
    print('%s: %d pictures' % (name, len(pictures)))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['facts']:
        facts()
    elif a[:1] == ['sound']:
        into_skia()
        sound()
    elif a[:1] == ['clip'] and len(a) >= 3:
        clip(a[1], a[2], *(float(v) for v in a[3:5]))
    elif a[:1] == ['flip'] and len(a) >= 3:
        rate = [float(v[4:]) for v in a[2:] if v.startswith('fps=')]
        flip(a[1], [v for v in a[2:] if not v.startswith('fps=')], *rate)
    else:
        sys.exit(__doc__)
