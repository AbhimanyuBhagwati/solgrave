#!/usr/bin/env python3
"""Builds "Start here.html" in ~/Movies/Solgrave: one page to click.

The page shows what is really there when it is built: every film that exists (or its first draft, marked as a
draft) with its length, size and loudness measured now; the pictures made for GitHub; the text for LinkedIn with a
button that copies it; whether the GitHub repository is private or public, asked from GitHub now; and what was
checked and what was not (promo/checked.json).

    python3 promo/startpage.py           build the page
    python3 promo/startpage.py --open    build it and open it in the browser

It writes only into ~/Movies/Solgrave (the page, and small pictures in pictures/). Nothing is sent anywhere except
the one question to GitHub about the repository, through the `gh` tool that is already signed in.
"""
import base64
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path.home() / 'Movies' / 'Solgrave'
PICS = OUT / 'pictures'
CLIPS_FROM = ROOT / 'promo' / 'footage' / 'clips'      # the clips of the real game, made for the films

FILMS = [
    dict(key='teaser', file='Solgrave - teaser (16x9).mp4', draft='drafts/teaser-draft.mp4', name='The teaser',
         use='The short one, for the post itself. This is the wide shape.'),
    dict(key='teaser45', file='Solgrave - teaser (4x5).mp4', draft='drafts/teaser-draft-4x5.mp4', name='The teaser, tall',
         use='The same film in the shape that fills a phone screen on LinkedIn.'),
    dict(key='howto', file='Solgrave - how to play.mp4', draft='drafts/howto-draft.mp4', name='How to play',
         use='The story, the draft, your move, a raid, Nightfall and how you win.'),
    dict(key='making', file='Solgrave - how it was made.mp4', draft='drafts/making-draft.mp4', name='How it was made',
         use='The figures, the island, the music and the tests, step by step.'),
    dict(key='sound', file='Solgrave - the sound.mp4', draft=None, name='The sound',
         use='The chapter about the music and the 18 effects, cut out of “How it was made” as a short film of its own.'),
]

# pictures copied beside the page: (file in the project, name beside the page, what it shows)
PICTURES = [
    ('docs/screenshots/01-title.jpg', 'title.jpg', 'The title screen'),
    ('docs/screenshots/03-your-move.jpg', 'your-move.jpg', 'Your move'),
    ('docs/screenshots/05-raid.jpg', 'raid.jpg', 'A raid'),
    ('docs/screenshots/09-the-sunwell.jpg', 'the-sunwell.jpg', 'The Sunwell'),
    ('docs/figures/lineup-units.jpg', 'figures.jpg', 'The eight house pieces'),
    ('docs/figures/lineup-eidolons-in-house-colours.jpg', 'creatures.jpg', 'The six creatures'),
    ('docs/screenshots/social-preview.jpg', 'social-preview.jpg', 'The picture for the GitHub link card'),
]


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(p):
    r = run(['ffprobe', '-v', 'error', '-show_entries',
             'format=duration,size:stream=codec_type,width,height,r_frame_rate', '-of', 'json', str(p)])
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return None
    v = next((s for s in j.get('streams', []) if s.get('codec_type') == 'video'), None)
    a = any(s.get('codec_type') == 'audio' for s in j.get('streams', []))
    if not v:
        return None
    num, den = (v.get('r_frame_rate') or '0/1').split('/')
    return dict(seconds=float(j['format']['duration']), bytes=int(j['format']['size']), w=v['width'], h=v['height'],
                fps=round(float(num) / float(den or 1)), sound=a)


def loudness(p):
    """Integrated loudness (LUFS) and true peak (dBFS) of the film's sound, measured by ffmpeg."""
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(p), '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    tail = r.stderr.split('Summary:')[-1]
    i = re.search(r'I:\s+(-?[\d.]+) LUFS', tail)
    pk = re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail)
    return (float(i.group(1)) if i else None, float(pk.group(1)) if pk else None)


def poster(film, seconds, name):
    out = PICS / name
    run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{seconds * .3:.2f}', '-i', str(film), '-frames:v', '1',
         '-vf', 'scale=960:-2', '-q:v', '3', str(out)])
    return out.exists()


def clock(s):
    s = int(round(s))
    return f'{s // 60}:{s % 60:02d}'


def url(rel):
    return urllib.parse.quote(rel)


def e(s):
    return html.escape(str(s), quote=True)


def post_text(which):
    f = OUT / 'LinkedIn post.txt'
    if not f.exists():
        return ''
    t = f.read_text()
    m = re.search(r'\n-{20,}\n' + re.escape(which) + r'\n-{20,}\n(.*?)(?=\n-{20,}\n|\Z)', t, re.S)
    return m.group(1).strip() if m else ''


def repository():
    r = run(['gh', 'repo', 'view', '--json', 'url,visibility,nameWithOwner'], cwd=ROOT)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def release():
    """The newest release of the repository: where the finished films are on GitHub."""
    r = run(['gh', 'release', 'list', '--limit', '1', '--json', 'tagName,isDraft,name'], cwd=ROOT)
    try:
        first = json.loads(r.stdout)[0]
        r = run(['gh', 'release', 'view', first['tagName'], '--json', 'url,isDraft,name,assets'], cwd=ROOT)
        return json.loads(r.stdout)
    except (ValueError, IndexError, KeyError):
        return None


def clip_title(about):
    """The first few words of a clip's description: up to the first colon or full stop, else the first comma."""
    about = re.sub(r'\s*\([^)]*\)', '', about)                 # asides in brackets are not part of a title
    cut = min((i for i in (about.find(':'), about.find('. ')) if i > 0), default=len(about))
    title = about[:cut].strip()
    if len(title) > 78 and ',' in title:
        title = title[:title.index(',')]
    return title.rstrip('.')


def clips():
    """Copies the game clips and a small still of each beside the page; returns them in groups, in order."""
    groups = {}
    if not CLIPS_FROM.exists():
        return groups
    (OUT / 'clips').mkdir(exist_ok=True)
    (PICS / 'clips').mkdir(parents=True, exist_ok=True)
    found = []
    for meta in CLIPS_FROM.glob('*.meta.json'):
        try:
            m = json.loads(meta.read_text())
        except ValueError:
            continue
        name = m.get('name') or meta.name[:-len('.meta.json')]
        src = CLIPS_FROM / (name + '.mp4')
        if not src.exists():
            continue
        dst = OUT / 'clips' / (name + '.mp4')
        if not dst.exists() or dst.stat().st_size != src.stat().st_size or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy2(src, dst)
        still, small = CLIPS_FROM / (name + '.jpg'), PICS / 'clips' / (name + '.jpg')
        if still.exists() and (not small.exists() or small.stat().st_mtime < still.stat().st_mtime):
            run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(still), '-vf', 'scale=640:-2', '-q:v', '4', str(small)])
        group = re.sub(r'^Group \d+:\s*', '', m.get('group') or 'other clips')
        if 'game with its panels' in group:
            group = 'the game with its panels'
        caveat = m.get('caveat') or ''
        real = caveat.startswith('A real game') or caveat.startswith('The real title screen') or not caveat
        found.append((m.get('order', 999), group, dict(
            name=name, title=clip_title(m.get('about') or name), seconds=float(m.get('seconds') or 0),
            real=real, still=small.exists())))
    for _, group, c in sorted(found, key=lambda x: (x[0], x[2]['name'])):
        groups.setdefault(group, []).append(c)
    # the game itself first
    return dict(sorted(groups.items(), key=lambda kv: 0 if kv[0] == 'the game with its panels' else 1))


def working_files():
    """How much room the films' working files take (frames, voices, mixes): they can go once the films are liked."""
    total, parts = 0, []
    for d in sorted((ROOT / 'promo').glob('*/build')) + sorted((ROOT / 'promo').glob('*/_work')):
        r = run(['du', '-sk', str(d)])
        try:
            kb = int(r.stdout.split()[0])
        except (ValueError, IndexError):
            continue
        total += kb
        if kb > 200_000:
            parts.append(f'{d.relative_to(ROOT)} {kb / 1e6:.1f} GB')
    return total / 1e6, parts


def font(name):
    f = ROOT / 'assets' / 'fonts' / name
    return base64.b64encode(f.read_bytes()).decode() if f.exists() else ''


def build():
    PICS.mkdir(parents=True, exist_ok=True)
    for src, name, _ in PICTURES:
        s = ROOT / src
        if s.exists():
            shutil.copyfile(s, PICS / name)

    cards, drafts, missing = [], 0, []
    for f in FILMS:
        final, draft = OUT / f['file'], (OUT / f['draft'] if f['draft'] else None)
        path, is_draft = (final, False) if final.exists() else ((draft, True) if draft and draft.exists() else (None, False))
        if not path:
            missing.append(f['name'])
            continue
        p = probe(path)
        if not p:
            missing.append(f['name'])
            continue
        lufs, peak = loudness(path) if p['sound'] else (None, None)
        has_poster = poster(path, p['seconds'], f'poster-{f["key"]}.jpg')
        rel = str(path.relative_to(OUT))
        facts = [clock(p['seconds']) + ' long', f'{p["w"]}×{p["h"]}', f'{p["fps"]} pictures a second',
                 f'{p["bytes"] / 1e6:.0f} MB']        # as the Finder counts them
        facts.append(f'sound {lufs:.1f} LUFS, peak {peak:.1f} dB' if lufs is not None else 'NO SOUND in this file')
        srt = path.with_suffix('.srt')
        if srt.exists():
            facts.append('captions also as ' + srt.name)
        drafts += is_draft
        cards.append(f'''
      <article class="film{' tall' if p['h'] > p['w'] else ''}">
        <h3>{e(f['name'])}{' <span class="tag">first draft</span>' if is_draft else ''}</h3>
        <p class="use">{e(f['use'])}</p>
        <video controls preload="metadata"{f' poster="pictures/poster-{f["key"]}.jpg"' if has_poster else ''} src="{url(rel)}"></video>
        <p class="facts">{' · '.join(e(x) for x in facts)}</p>
        <p class="where">The file: <b>{e(rel)}</b></p>
      </article>''')

    repo = repository()
    if repo:
        private = repo['visibility'] != 'PUBLIC'
        gh_state = (f'<p>It is <b class="warn">private</b> now: only you can see it. '
                    f'<a href="{e(repo["url"])}">{e(repo["url"])}</a></p>' if private else
                    f'<p>It is <b class="good">public</b>: anyone can see it. <a href="{e(repo["url"])}">{e(repo["url"])}</a></p>')
        public_steps = f'''
        <h3>To make it public</h3>
        <ol>
          <li>The easiest: tell Claude <q>make the Solgrave repository public</q>.</li>
          <li>Or on the website: open the link above, then <b>Settings</b>, scroll to the bottom to <b>Danger Zone</b>,
              <b>Change visibility</b>, <b>Change to public</b>.</li>
          <li>Or in the Terminal:<br><code class="cmd">gh repo edit {e(repo["nameWithOwner"])} --visibility public --accept-visibility-change-consequences</code></li>
        </ol>''' if private else ''
    else:
        private, gh_state, public_steps = True, '<p>GitHub did not answer when this page was built.</p>', ''

    checked = dict(checked=[], not_checked=[])
    cj = ROOT / 'promo' / 'checked.json'
    if cj.exists():
        checked = json.loads(cj.read_text())

    link = repo['url'] if repo else '[LINK]'
    main_post, short_post, second_post, third_post = (
        post_text(name).replace('[LINK]', link)
        for name in ('THE POST', 'A SHORTER ONE', 'SECOND POST: HOW TO PLAY', 'THIRD POST: HOW IT WAS MADE'))
    sound_post = post_text('A SHORT POST: THE SOUND').replace('[LINK]', link)
    rel = release()
    if rel and rel.get('assets'):
        films_on_github = ('<h3>The films on GitHub</h3><p>The finished films are attached to a release of the '
                           f'repository: <a href="{e(rel["url"])}">{e(rel["name"])}</a> ('
                           + e(', '.join(a['name'] for a in rel['assets'])) + ').'
                           + (' It is still a <b class="warn">draft</b>: only you can see it.' if rel.get('isDraft') else
                              ' People see it when the repository is public.' if private else '') + '</p>')
    else:
        films_on_github = ''
    pics = ''.join(f'<figure><a href="pictures/{e(n)}"><img loading="lazy" src="pictures/{e(n)}" alt="{e(c)}"></a>'
                   f'<figcaption>{e(c)}</figcaption></figure>' for _, n, c in PICTURES if (PICS / n).exists())
    clip_groups = clips()
    n_clips = sum(len(v) for v in clip_groups.values())
    clip_html = ''
    for group, items in clip_groups.items():
        clip_html += f'<h3>{e(group[:1].upper() + group[1:])}</h3><div class="clips">'
        for c in items:
            poster_attr = f' poster="pictures/clips/{e(c["name"])}.jpg"' if c['still'] else ''
            clip_html += (f'<figure><video controls muted preload="none"{poster_attr} src="clips/{e(c["name"])}.mp4"></video>'
                          f'<figcaption><b>{e(c["title"])}</b><br>{c["seconds"]:.0f} s · {e(c["name"])}.mp4</figcaption></figure>')
        clip_html += '</div>'
    clips_section = (f'''
<h2>Short clips of the game</h2>
<p class="lead">{n_clips} clips without sound, 1920×1080, 60 pictures a second, filmed from the real game for the
films; each can be a post of its own. They are in the folder <b>clips</b> beside this page.</p>
<p class="lead">The clips of the game with its panels are real games in which every move of the player is a real
click. “A whole game” is a game the computer plays by itself, shown ten times faster. The others are the same world
and figures, set out for the picture, with the camera placed closer than the game's own views.</p>
{clip_html}''' if n_clips else '')
    gb, parts = working_files()
    housekeeping = (f'''
<h2>Room on the disk</h2>
<p>The films' working files (every rendered picture, the voice takes, the sound mixes) take about <b>{gb:.0f} GB</b>
in the project folder: {e("; ".join(parts))}. They are kept so that a small change to a film needs only a short
render. Once you are happy with the films they can go; the scripts make them again. The easiest way: tell Claude
<q>delete the working files of the Solgrave films</q>. They are not on GitHub.</p>''' if gb >= 1 else '')
    old_drafts = sorted((OUT / 'drafts').glob('*-draft*.mp4')) if (OUT / 'drafts').is_dir() else []
    if old_drafts:
        housekeeping = (housekeeping or '\n<h2>Room on the disk</h2>') + f'''
<p>The folder <b>drafts</b> beside this page holds {len(old_drafts)} half-size first drafts of the films
({sum(f.stat().st_size for f in old_drafts) / 1e6:.0f} MB) and the sheets of still frames that were looked at. The
drafts are older than the films above and some of their words were changed afterwards, so do not post them. They
can go as well.</p>'''
    old_words = sorted((OUT / 'drafts').glob('*old wording*.mp4')) if (OUT / 'drafts').is_dir() else []
    if old_words:
        housekeeping += f'''
<p>It also holds the teaser as it was before one spoken line was corrected ({len(old_words)} files,
{sum(f.stat().st_size for f in old_words) / 1e6:.0f} MB), in case you want the old words back.</p>'''
    banner = ''
    if drafts:
        banner += ('<p class="banner">Some films below are <b>first drafts</b>: complete from start to end, '
                   'not yet at full quality.</p>')
    if missing:
        banner += f'<p class="banner">Not made yet: {e(", ".join(missing))}.</p>'

    page = TEMPLATE
    for k, v in dict(
        CINZEL=font('Cinzel-latin.woff2'), BANNER=banner, FILMS=''.join(cards) or '<p>No film has been made yet.</p>',
        POST=e(main_post), SHORT=e(short_post), SECOND=e(second_post), THIRD=e(third_post), SOUND=e(sound_post),
        GH_STATE=gh_state, PUBLIC_STEPS=public_steps, PICS=pics, FILMS_ON_GITHUB=films_on_github,
        LINK_STEP=('The GitHub link is already in the words.' if repo else
                   'Put the GitHub link where it says [LINK].'),
        FIRST_STEP=('<li>Make the repository public first (see <a href="#github">GitHub</a> below): the films say '
                    '<q>open source on GitHub</q>.</li>' if private else ''),
        CHECKED=''.join(f'<li>{e(x)}</li>' for x in checked.get('checked', [])) or '<li>Nothing is listed yet.</li>',
        NOT_CHECKED=''.join(f'<li>{e(x)}</li>' for x in checked.get('not_checked', [])) or '<li>Nothing is listed yet.</li>',
        CLIPS=clips_section, HOUSEKEEPING=housekeeping,
        BUILT=subprocess.run(['date', '+%-d %B %Y, %H:%M'], capture_output=True, text=True).stdout.strip(),
    ).items():
        page = page.replace('%%' + k + '%%', v)
    out = OUT / 'Start here.html'
    out.write_text(page)
    return out, len(cards), drafts, missing


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Solgrave: films, pictures and what to do next</title>
<style>
@font-face { font-family: 'Cinzel'; src: url(data:font/woff2;base64,%%CINZEL%%) format('woff2'); font-weight: 400 900; }
:root { --bg: #05040a; --ink: #efe6d2; --dim: #a49bb0; --gold: #e9c46a; --gold2: #ffdf9a; --umbra: #8a5cff;
        --line: rgba(233, 196, 106, .24); --panel: rgba(22, 17, 35, .9); }
* { box-sizing: border-box; }
html { background: var(--bg); }
body { margin: 0; color: var(--ink); font: 17px/1.55 -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif;
       background: radial-gradient(1200px 700px at 50% -10%, #3a2350 0%, #171024 45%, var(--bg) 100%) no-repeat; }
main { max-width: 1120px; margin: 0 auto; padding: 0 28px 90px; }
header { text-align: center; padding: 64px 0 28px; }
h1 { font: 700 64px/1 'Cinzel', 'Cochin', serif; letter-spacing: .22em; margin: 0 0 14px; padding-left: .22em;
     background: linear-gradient(180deg, #fff3cf, var(--gold) 55%, #a8772a); -webkit-background-clip: text;
     background-clip: text; color: transparent; }
header p { color: var(--dim); margin: 0; font-style: italic; font-size: 20px; }
h2 { font: 600 26px/1.2 'Cinzel', 'Cochin', serif; letter-spacing: .12em; color: var(--gold2); margin: 64px 0 6px;
     padding-top: 26px; border-top: 1px solid var(--line); }
h3 { font: 600 18px/1.3 'Cinzel', 'Cochin', serif; letter-spacing: .08em; color: var(--gold); margin: 26px 0 6px; }
a { color: var(--gold2); }
p { margin: 8px 0; }
.lead { color: var(--dim); max-width: 70ch; }
.banner { background: rgba(138, 92, 255, .16); border: 1px solid rgba(138, 92, 255, .5); border-radius: 10px;
          padding: 12px 16px; }
.films { display: grid; grid-template-columns: 1fr 1fr; gap: 26px; margin-top: 18px; }
.film { background: var(--panel); border: 1px solid var(--line); border-radius: 14px; padding: 18px 18px 14px; }
.film h3 { margin-top: 0; }
.film video { width: 100%; border-radius: 8px; background: #000; display: block; margin: 10px 0; }
.film.tall video { width: 62%; margin-left: auto; margin-right: auto; }
.use { color: var(--dim); min-height: 3.1em; }
.facts { font-size: 14px; color: var(--dim); }
.where { font-size: 14px; }
.tag { font: 600 11px/1 -apple-system, sans-serif; letter-spacing: .08em; text-transform: uppercase; color: #fff;
       background: var(--umbra); border-radius: 20px; padding: 4px 9px; margin-left: 8px; vertical-align: middle; }
ol, ul { padding-left: 1.3em; max-width: 78ch; }
li { margin: 6px 0; }
textarea { width: 100%; height: 560px; background: #0d0a16; color: var(--ink); border: 1px solid var(--line);
           border-radius: 10px; padding: 14px 16px; font: 15px/1.5 -apple-system, sans-serif; resize: vertical; }
textarea.short { height: 330px; }
button { font: 600 14px/1 'Cinzel', serif; letter-spacing: .12em; color: #1a1206; cursor: pointer; border: 0;
         background: linear-gradient(180deg, var(--gold2), var(--gold)); border-radius: 30px; padding: 12px 22px;
         margin: 8px 0 4px; }
button:active { transform: translateY(1px); }
code { background: #0d0a16; border: 1px solid var(--line); border-radius: 6px; padding: 2px 7px; font-size: 14px;
       overflow-wrap: anywhere; -webkit-box-decoration-break: clone; box-decoration-break: clone; }
code.cmd { white-space: nowrap; font-size: 13px; }                /* one line: a command is copied whole */
.pics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 14px; align-items: start; }
.clips { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 10px; align-items: start; }
.clips video { width: 100%; border-radius: 8px; border: 1px solid var(--line); background: #000; display: block; }
figure { margin: 0; }
figure img { width: 100%; border-radius: 8px; border: 1px solid var(--line); display: block; }
figcaption { font-size: 13px; color: var(--dim); margin-top: 4px; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 30px; }
.warn { color: #ffb86b; } .good { color: #7fe0b0; }
footer { margin-top: 70px; color: var(--dim); font-size: 14px; border-top: 1px solid var(--line); padding-top: 18px; }
@media (max-width: 860px) { .films, .two { grid-template-columns: 1fr; } .pics, .clips { grid-template-columns: 1fr 1fr; }
                            h1 { font-size: 40px; } }
</style>
</head>
<body>
<main>
<header>
  <h1>SOLGRAVE</h1>
  <p>The films, the pictures, and what to do next</p>
</header>

%%BANNER%%

<h2>The films</h2>
<p class="lead">Press play. Every film has a spoken story (a computer voice), the game's own music and sounds, and
captions in the picture.</p>
<div class="films">%%FILMS%%
</div>

<h2>Post it on LinkedIn</h2>
<p class="lead">Nothing has been posted. These are the steps and the words, for you to change as you like.</p>
<ol>
  %%FIRST_STEP%%
  <li>On LinkedIn, start a post and add a <b>video</b>: choose <b>Solgrave - teaser (4x5).mp4</b> from this folder
      (or the wide one). Upload the film itself, not a link to it, so that it plays in the post.</li>
  <li>The captions are already in the picture, so do not add a captions file.</li>
  <li>Copy the words below into the post. %%LINK_STEP%%</li>
  <li>The two longer films are posts of their own, for the days after; their words are further down. They cannot go
      in the comments: LinkedIn's help shows how to add an emoji, a GIF or a photo to a comment, and no way to add
      a film.</li>
</ol>
<h3>The post</h3>
<textarea id="post" spellcheck="false">%%POST%%</textarea>
<button onclick="copyText('post', this)">Copy the post</button>
<h3>A shorter one</h3>
<textarea id="short" class="short" spellcheck="false">%%SHORT%%</textarea>
<button onclick="copyText('short', this)">Copy the shorter one</button>
<h3>Second post, with the film "Solgrave - how to play.mp4"</h3>
<textarea id="second" class="short" spellcheck="false">%%SECOND%%</textarea>
<button onclick="copyText('second', this)">Copy the second post</button>
<h3>Third post, with the film "Solgrave - how it was made.mp4"</h3>
<textarea id="third" class="short" spellcheck="false">%%THIRD%%</textarea>
<button onclick="copyText('third', this)">Copy the third post</button>
<h3>A short post, with the film "Solgrave - the sound.mp4"</h3>
<textarea id="sound" class="short" spellcheck="false">%%SOUND%%</textarea>
<button onclick="copyText('sound', this)">Copy the post about the sound</button>

<h2 id="github">GitHub</h2>
<p class="lead">The game's code, every Blender script, every model and every sound are in one repository, under
the MIT licence.</p>
%%GH_STATE%%
%%PUBLIC_STEPS%%
%%FILMS_ON_GITHUB%%
<h3>The picture that shows when the link is shared</h3>
<p>GitHub only lets the owner set it, by hand: on the repository's page, <b>Settings</b>, then under
<b>Social preview</b> press <b>Edit</b>, <b>Upload an image</b>, and choose <b>pictures/social-preview.jpg</b> from
this folder.</p>

<h2>Pictures</h2>
<p class="lead">The game's pictures were taken from the real game by its own tests; the two rows of figures are
Blender renders of the model files. The same pictures are on the GitHub page. Click one to see it full size. They
are in the folder <b>pictures</b> beside this page.</p>
<div class="pics">%%PICS%%</div>

%%CLIPS%%

<h2>What was checked, and what was not</h2>
<div class="two">
  <div><h3>Checked</h3><ul>%%CHECKED%%</ul></div>
  <div><h3>Not checked</h3><ul>%%NOT_CHECKED%%</ul></div>
</div>

%%HOUSEKEEPING%%

<footer>This page was built on %%BUILT%% from the files in this folder. To build it again:
<code>python3 ~/Projects/Solgrave/promo/startpage.py --open</code></footer>
</main>
<script>
function copyText(id, btn) {
  const t = document.getElementById(id), was = btn.textContent;
  const done = ok => { btn.textContent = ok ? 'Copied' : 'Select the words and press ⌘C'; setTimeout(() => btn.textContent = was, 2400); };
  t.focus(); t.select();
  let ok = false;
  try { ok = document.execCommand('copy'); } catch (e) {}
  if (ok) return done(true);
  if (navigator.clipboard) navigator.clipboard.writeText(t.value).then(() => done(true), () => done(false));
  else done(false);
}
</script>
</body>
</html>
'''

if __name__ == '__main__':
    out, n, drafts, missing = build()
    print(f'{out}: {n} film(s) shown, {drafts} of them drafts' + (f'; not made yet: {", ".join(missing)}' if missing else ''))
    if '--open' in sys.argv:
        subprocess.run(['open', str(out)])
