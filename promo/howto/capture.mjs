#!/usr/bin/env node
// Solgrave footage — frame-accurate clips of the real game, from a hidden Chrome.
// THIS IS A COPY of promo/footage/capture.mjs (26 Dec 2026, 02:33) for the how-to film: it writes into promo/howto/
// (clips/, build/caps/, _work/), takes promo/capture.lock as "howto", writes no manifest and no progress line, and has one
// more mode, --stills: a shot calls t.picture(NAME) and gets a double-density PNG plus where everything is on the page.
//
//   node promo/footage/capture.mjs NAME [NAME ...]     capture clips (see --list); each lands in promo/footage/clips/
//   node promo/footage/capture.mjs --list              the shots that exist (promo/footage/shots/*.mjs)
//   node promo/footage/capture.mjs NAME --preview      no video: a sheet of small stills along the take, in _work/preview/
//   node promo/footage/capture.mjs --selftest          proves the clock takeover (timers, frames, CSS, picture in step)
//   node promo/footage/capture.mjs --manifest          rebuild MANIFEST.md from clips/*.meta.json
//   node promo/footage/capture.mjs --check NAME        run the smoothness check on an existing clip again
//
// How it works: clock.js is put into the page before the game's own scripts, and replaces the clock calls the game
// uses (performance.now, Date.now, requestAnimationFrame, setTimeout, setInterval) and holds every CSS animation
// and transition. For each frame the page's time is advanced by exactly 1/60 s, the game draws once, and the
// picture is taken with Page.captureScreenshot. Nothing depends on how fast the graphics chip is.
// The browser is 1920x1080 at double density, so q=high draws 3840x2160; ffmpeg scales each frame down to
// 1920x1080 (lanczos) and encodes H.264 crf 14, yuv420p, BT.709, 60 frames a second, no sound.
// Frames go straight from Chrome into ffmpeg: no raw frames are left on disk.
//
// Needs Node 22+, Google Chrome, ffmpeg, and the game's server (it uses a running one, or starts tools/serve.py).
// Before recording it takes promo/capture.lock (see promo/BRIEF.md, "two locks") and gives it back when the clip is done.
import { spawn, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const CLIPS = path.join(HERE, 'clips'), WORK = path.join(HERE, '_work'), SHOTS = path.join(HERE, 'shots');
// filming the game in the hidden browser has its own lock (BRIEF.md, "two locks"); promo/render.lock is for Blender renders only
const LOCK = path.join(ROOT, 'promo', 'capture.lock'), LOG = path.join(ROOT, 'promo', 'progress.log');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const FPS = 60, W = 1920, H = 1080, DPR = +process.env.DPR || 2, WARM = 3;
const LOW_PR = 0.5;                       // the 3D world is drawn small while fast-forwarding to the moment of a take
// (howto, 26 Dec 03:35) clips are taken the footage maker's faster way (its line of 03:08 in promo/progress.log): the page is a plain
// 1920x1080 screen whose 3D world is still drawn at 3840x2160 and averaged down by the browser; each picture leaves the browser as a
// top-quality JPEG. Stills (--stills) stay double-density PNGs.
const CLIP_FMT = process.env.FMT === 'png' ? 'png' : 'jpeg';
const CLIP_SHOT = CLIP_FMT === 'png' ? { format: 'png', optimizeForSpeed: true } : { format: 'jpeg', quality: 100, optimizeForSpeed: true };
const HOLD_LOCK_MS = 9 * 60000;           // a turn with the lock never lasts longer: a take that is still running gives it up (the clock stands still meanwhile)
const KEEP_LOCK_MS = 6.5 * 60000;         // a turn younger than this goes straight on to the next clip of the same pass
const REST_MS = 62000;                    // after giving the lock back it is left free at least this long (BRIEF.md, "take turns with the render lock", "two locks")
const sleep = ms => new Promise(r => setTimeout(r, ms));
const stamp = () => { const d = new Date(), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; };
const say = s => console.log(`[${new Date().toTimeString().slice(0, 8)}] ${s}`);
const progressLog = s => {};
const STILLS = path.join(HERE, 'build', 'caps');
for (const d of [CLIPS, WORK, STILLS]) fs.mkdirSync(d, { recursive: true });

// ---------- arguments ----------
const argv = process.argv.slice(2);
const flag = n => argv.includes('--' + n);
const opt = (n, d) => { const a = argv.find(x => x.startsWith('--' + n + '=')); return a ? a.slice(n.length + 3) : d; };
const names = argv.filter(a => !a.startsWith('--'));

// ---------- the lock everyone shares (promo/BRIEF.md, "Added 02:40") ----------
const RELEASED = path.join(WORK, 'capture-lock-released');      // when I last gave the lock back (a later run reads it too; so does render.py)
const lock = {
  since: 0, released: 0,
  lastReleased() { let f = 0; try { f = fs.statSync(RELEASED).mtimeMs; } catch (e) {} return Math.max(lock.released, f); },
  async take() {
    if (lock.since) return;
    const rest = lock.lastReleased() + REST_MS - Date.now();
    if (rest > 0) { say(`  leaving the capture lock free for ${Math.ceil(rest / 1000)} s more (others get their turn)`); await sleep(rest); }
    for (let waited = 0; ; waited += 10) {
      try { fs.mkdirSync(LOCK); fs.writeFileSync(path.join(LOCK, 'who'), 'howto\n'); lock.since = Date.now(); if (waited) say('got the capture lock after ' + waited + ' s'); return; }
      catch (e) {
        if (e.code !== 'EEXIST') throw e;
        let who = '?', age = 0;
        try { who = fs.readFileSync(path.join(LOCK, 'who'), 'utf8').trim(); age = (Date.now() - fs.statSync(path.join(LOCK, 'who')).mtimeMs) / 60000; } catch (x) { try { age = (Date.now() - fs.statSync(LOCK).mtimeMs) / 60000; } catch (y) {} }
        if (age > 30) { say(`the capture lock is ${Math.round(age)} minutes old (held by "${who}"): removing it, as the brief allows`); fs.rmSync(LOCK, { recursive: true, force: true }); continue; }
        if (waited % 120 === 0) say(`waiting for the capture lock (held by "${who}")`);
        if (waited === 900) { try { fs.appendFileSync(LOG, `${stamp()} howto: has now waited 15 minutes for the capture lock (held by "${who}")\n`); } catch (x) {} }
        await sleep(10000);
      }
    }
  },
  release() {
    if (!lock.since) return;
    try { if (fs.readFileSync(path.join(LOCK, 'who'), 'utf8').trim() === 'howto') fs.rmSync(LOCK, { recursive: true, force: true }); } catch (e) {}
    const held = Math.round((Date.now() - lock.since) / 1000);
    lock.since = 0; lock.released = Date.now();
    try { fs.writeFileSync(RELEASED, new Date().toISOString() + '\n'); } catch (e) {}
    say(`  gave the capture lock back (this turn: ${held} s)`);
  },
  // a clip is finished: the lock goes back, unless another clip of this pass follows and the turn is still young
  endOfClip(more) {
    if (more && lock.since && Date.now() - lock.since < KEEP_LOCK_MS) { say(`  keeping the capture lock for the next clip (this turn: ${Math.round((Date.now() - lock.since) / 1000)} s so far)`); return; }
    lock.release();
  },
};

// ---------- the game's server ----------
let server = null, BASE = null;
async function answers(port) { try { const r = await fetch(`http://127.0.0.1:${port}/__solgrave`, { signal: AbortSignal.timeout(700) }); return (await r.text()) === 'solgrave'; } catch (e) { return false; } }
async function ensureServer() {
  if (BASE && await answers(+BASE.split(':').pop())) return BASE;
  for (let p = 8770; p < 8790; p++) if (await answers(p)) { BASE = 'http://127.0.0.1:' + p; return BASE; }
  // none is running: start our own, as the brief says (it stops by itself when idle; we stop it when we finish)
  say('no Solgrave server is running: starting tools/serve.py');
  server = spawn('python3', [path.join(ROOT, 'tools', 'serve.py'), '--no-open'], { cwd: ROOT, env: { ...process.env, SOLGRAVE_IDLE: '1500', SOLGRAVE_GRACE: '600' }, stdio: ['ignore', 'pipe', 'ignore'] });
  const url = await new Promise((res, rej) => { let s = ''; server.stdout.on('data', d => { s += d; const m = s.match(/http:\/\/127\.0\.0\.1:(\d+)/); if (m) res(m[0]); }); server.on('exit', () => rej(new Error('serve.py stopped at once'))); setTimeout(() => rej(new Error('serve.py printed no address')), 8000); });
  BASE = url;
  fs.writeFileSync(path.join(WORK, 'server.pid'), String(server.pid));
  return BASE;
}
const alive = setInterval(() => { if (BASE) fetch(BASE + '/__solgrave', { signal: AbortSignal.timeout(2000) }).catch(() => {}); }, 20000);
alive.unref();

// ---------- a hidden Chrome over the DevTools protocol (after tools/drive.mjs) ----------
let chrome = null, ws = null, msgId = 0, profile = null;
const pending = new Map(), pageErrors = [];
async function launch() {
  const port = 9700 + Math.floor(Math.random() * 250);
  profile = fs.mkdtempSync(path.join(WORK, 'chrome-'));
  chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=' + port, '--user-data-dir=' + profile, `--window-size=${W},${H}`, '--hide-scrollbars',
    '--autoplay-policy=no-user-gesture-required', '--mute-audio', '--force-color-profile=srgb', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
    '--disable-backgrounding-occluded-windows', '--no-first-run', '--no-default-browser-check',
    '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', 'about:blank'], { stdio: 'ignore' });
  for (let i = 0; i < 60 && !ws; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
      const t = list.find(x => x.type === 'page');
      if (t) ws = new WebSocket(t.webSocketDebuggerUrl);
    } catch (e) {}
    if (!ws) await sleep(200);
  }
  if (!ws) throw new Error('Chrome did not start');
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error('could not reach Chrome')); });
  ws.onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) { const p = pending.get(d.id); pending.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); }
    if (d.method === 'Runtime.exceptionThrown') pageErrors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text);
    if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') pageErrors.push('console.error: ' + d.params.args.map(a => a.value || a.description).join(' '));
    if (d.method === 'Network.loadingFailed' && !d.params.canceled) pageErrors.push('network: ' + d.params.errorText);
    if (d.method === 'Network.responseReceived' && d.params.response.status >= 400) pageErrors.push('network: ' + d.params.response.status + ' ' + d.params.response.url);
  };
  ws.onclose = () => { for (const p of pending.values()) p.rej(new Error('Chrome went away')); pending.clear(); };
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: DPR, mobile: false });
  await send('Page.addScriptToEvaluateOnNewDocument', { source: fs.readFileSync(path.join(HERE, 'clock.js'), 'utf8') });
}
function send(method, params) { return new Promise((res, rej) => { const i = ++msgId; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params: params || {} })); }); }
async function evalIn(expr) {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error('page: ' + (r.exceptionDetails.exception?.description || r.exceptionDetails.text) + '\n  in: ' + expr.slice(0, 300));
  return r.result.value;
}
function quit() {
  clearInterval(alive);
  lock.release();
  try { ws && ws.close(); } catch (e) {}
  try { chrome && chrome.kill(); } catch (e) {}
  try { server && server.kill(); } catch (e) {}
  if (server) try { fs.rmSync(path.join(WORK, 'server.pid'), { force: true }); } catch (e) {}
  if (profile) setTimeout(() => { try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {} }, 300).unref();
}
for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => { quit(); if (profile) try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {} process.exit(130); });

// ---------- one take ----------
class Take {
  constructor(name, shot, mode) {
    this.name = name; this.shot = shot; this.mode = mode;                 // mode: 'clip' | 'preview' | 'test'
    this.recording = false; this.count = 0; this.mouse = { x: Math.round(W * 0.56), y: Math.round(H * 0.66) }; this.down = false;
    this.cursor = []; this.clicks = []; this.log = []; this.dups = 0; this.lastHash = null; this.st = null;
    this.expect = Math.round((shot.seconds || 0) * FPS); this.t0 = Date.now(); this.ff = null; this.still = null; this.prevFrames = [];
    this.stillFrame = Math.round((shot.still != null ? shot.still : (shot.seconds || 4) * 0.4) * FPS);
    this.every = Math.max(1, Math.round(FPS * (+opt('every', 0) || Math.max(0.25, (shot.seconds || 10) / 24))));
  }
  eval(expr) { return evalIn(expr); }
  get time() { return this.count / FPS; }                                   // seconds recorded so far
  // advance the page: n frames. While recording each one is captured; otherwise they run as fast as they will go.
  async frames(n) {
    n = Math.max(0, Math.round(n));
    if (!this.recording) { for (let left = n; left > 0; left -= 20) this.st = await evalIn(`__clk.step(${Math.min(20, left)})`); return; }
    for (let i = 0; i < n; i++) {
      if (this.mode === 'clip' && lock.since && Date.now() - lock.since > HOLD_LOCK_MS) { say('  this turn with the capture lock is over; the take goes on when the lock comes back (the page stands still meanwhile)'); lock.release(); await lock.take(); }
      this.st = await evalIn(`__clk.step(1, ${this.mouse.x}, ${this.mouse.y})`);
      const i0 = this.count++;
      this.log.push([this.st.wf, this.st.wt]);
      this.cursor.push([Math.round(this.mouse.x * 10) / 10, Math.round(this.mouse.y * 10) / 10, /pointer|grab/.test(this.st.cur || '') ? 1 : 0]);
      if (this.mode === 'preview') { if (!this.shot.manual && i0 % this.every === 0) await this.snap(); continue; }
      if (this.mode !== 'clip') continue;
      const r = await send('Page.captureScreenshot', CLIP_SHOT);
      const buf = Buffer.from(r.data, 'base64');
      const h = createHash('md5').update(buf).digest('hex');
      if (h === this.lastHash) this.dups++;
      this.lastHash = h;
      if (i0 === this.stillFrame) { this.still = path.join(WORK, this.name + '-still.' + (CLIP_FMT === 'png' ? 'png' : 'jpg')); fs.writeFileSync(this.still, buf); }
      if (!this.ff.stdin.write(buf)) await new Promise(res => this.ff.stdin.once('drain', res));
      if (this.count % 30 === 0) {
        const el = (Date.now() - this.t0) / 1000, line = `${this.name}: frame ${this.count}${this.expect ? ' of about ' + this.expect : ''} (${(this.count / FPS).toFixed(1)} s of clip, ${(el / this.count).toFixed(2)} s a frame)`;
        fs.writeFileSync(path.join(WORK, 'status.txt'), stamp() + ' ' + line + '\n');
        if (this.count % 120 === 0) say('  ' + line);
      }
    }
  }
  run(seconds) { return this.frames(seconds * FPS); }
  // in a preview: keep a small picture of this moment (a shot marked `manual` keeps only these)
  async snap() {
    if (this.mode !== 'preview' || !this.pdir) return;
    const r = await send('Page.captureScreenshot', { format: 'jpeg', quality: 88 });
    fs.writeFileSync(path.join(this.pdir, 'f-' + String(this.prevFrames.length).padStart(3, '0') + '.jpg'), Buffer.from(r.data, 'base64'));
    this.prevFrames.push(this.count);
  }
  // run until something is true in the page (checked every frame while recording, every 3 otherwise)
  async until(expr, maxSeconds = 30) {
    const k = this.recording ? 1 : 3;
    for (let f = 0; f < maxSeconds * FPS; f += k) { if (await evalIn(`!!(${expr})`)) return f / FPS; await this.frames(k); }
    throw new Error(`"${expr.slice(0, 120)}" did not come true within ${maxSeconds} s of game time`);
  }
  // start recording. rig: source of a function s => ({x, y, z, dist, yaw, pitch}) that moves the camera (the game's own camera otherwise);
  // lead: seconds to run first (unrecorded) so that whatever is moving is already moving in the first frame
  async begin({ rig, lead = 0, name } = {}) {
    if (this.mode === 'stills') return;
    if (name) { this.name = name; this.count = 0; this.cursor = []; this.clicks = []; this.log = []; this.dups = 0; this.lastHash = null; this.still = null; this.stillFrame = 90; }      // (howto) the next clip of one pass
    const leadFrames = Math.round(lead * FPS);
    if (rig) await evalIn(`__rig.on(${rig}, ${leadFrames + WARM})`);
    await this.frames(leadFrames);
    if (this.mode === 'clip') {
      await lock.take();
      await evalIn(`__cap.pr(${DPR})`);
      this.tmp = path.join(WORK, this.name + '.encoding.mp4');
      this.ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', CLIP_FMT === 'png' ? 'png' : 'mjpeg', '-i', '-',
        '-vf', `scale=${W}:${H}:flags=lanczos+accurate_rnd+full_chroma_int${CLIP_FMT === 'png' ? '' : ':in_color_matrix=bt601:in_range=pc'}:out_color_matrix=bt709:out_range=tv,format=yuv420p`,
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-g', '30', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
        '-r', String(FPS), '-an', '-movflags', '+faststart', this.tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
      this.ffDone = new Promise(res => this.ff.on('exit', code => res(code)));
      this.ff.stdin.on('error', () => {});
    } else if (this.mode === 'preview') {
      await evalIn(`__cap.pr(1)`);
      this.pdir = path.join(WORK, 'preview', this.name); fs.rmSync(this.pdir, { recursive: true, force: true }); fs.mkdirSync(this.pdir, { recursive: true });
    }
    await this.frames(WARM);
    const s = await evalIn(`(__cap.hookSound(), __clk.state())`);
    this.startMs = s.t * 1000 + 1000 / FPS;          // the page's time at the first recorded frame
    this.startWf = s.wf; this.startWt = s.wt;
    this.recording = true; this.t0 = Date.now();
  }
  // where a clip-time event falls: `ms` is the page's time when it happened
  clipTime(ms) { return Math.max(0, Math.round((ms - this.startMs) / 1000 * 1000) / 1000); }

  // ----- the pointer (a hidden Chrome draws none: its path is written to NAME.cursor.json) -----
  async place(x, y) { this.mouse = { x, y }; await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y, buttons: this.down ? 1 : 0, button: this.down ? 'left' : 'none' }); }
  // glide to a point the way a hand does: quick in the middle, gentle at both ends, on a slight curve
  async moveTo(x, y, seconds) {
    const x0 = this.mouse.x, y0 = this.mouse.y, d = Math.hypot(x - x0, y - y0);
    if (!this.recording) { await this.place(x, y); await this.frames(2); return; }
    const n = Math.max(2, Math.round(FPS * (seconds || Math.min(1.1, 0.32 + d / 1500))));
    const bow = d * 0.06 * (x > x0 ? 1 : -1), nx = d ? -(y - y0) / d : 0, ny = d ? (x - x0) / d : 0;
    for (let i = 1; i <= n; i++) {
      const u = i / n, e = u * u * u * (10 - 15 * u + 6 * u * u), b = Math.sin(Math.PI * e) * bow;
      await this.place(x0 + (x - x0) * e + nx * b, y0 + (y - y0) * e + ny * b);
      await this.frames(1);
    }
  }
  async click(what, hold = 5) {
    const { x, y } = this.mouse;
    if (this.recording) this.clicks.push({ t: Math.round(this.count / FPS * 1000) / 1000, frame: this.count, x: Math.round(x), y: Math.round(y), what: what || '' });
    this.down = true;
    await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', buttons: 1, clickCount: 1 });
    await this.frames(this.recording ? hold : 2);
    this.down = false;
    await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', buttons: 0, clickCount: 1 });
  }
  // the middle of the first element matching a CSS selector (dx, dy: how far from its middle, as a share of its size)
  async at(sel, dx = 0, dy = 0) {
    const p = await evalIn(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width * (0.5 + ${dx}), r.top + r.height * (0.5 + ${dy})]; })()`);
    if (!p) throw new Error('no element: ' + sel);
    return p;
  }
  async moveSel(sel, o = {}) { const p = await this.at(sel, o.dx, o.dy); await this.moveTo(p[0], p[1], o.seconds); return p; }
  // move to something, rest a moment as a person does, and click it
  async clickSel(sel, what, o = {}) { await this.moveSel(sel, o); await this.run(o.rest != null ? o.rest : 0.22); await this.click(what || sel); }
  async clickAt(expr, what, o = {}) {
    const p = await evalIn(`(() => { const p = ${expr}; if (!p) return null; const e = document.elementFromPoint(p[0], p[1]); return [p[0], p[1], e ? (e.id || e.className || e.tagName) : 'nothing']; })()`);
    if (!p) throw new Error(what + ' is not on the screen');
    if (p[2] !== 'world') throw new Error(what + ' is covered by "' + p[2] + '" at ' + Math.round(p[0]) + ',' + Math.round(p[1]));
    await this.moveTo(p[0], p[1], o.seconds); await this.run(o.rest != null ? o.rest : 0.25); await this.click(what);
  }
  clickProv(id, o) { return this.clickAt(`window.SGUI.provClient('${id}')`, 'province ' + id, o); }
  clickUnit(id, o) { return this.clickAt(`window.SGUI.unitClient('${id}')`, 'piece ' + id, o); }
  // (howto) a still of this moment at double density, and where everything is on the page (NAME.png, NAME.json in build/caps)
  async picture(name, more) {
    if (this.mode !== 'stills') return;
    await evalIn(`__cap.pr(${DPR})`);
    await this.frames(2);
    const r = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(STILLS, name + '.png'), Buffer.from(r.data, 'base64'));
    const boxes = await evalIn(this.shot.boxes || '({})');
    fs.writeFileSync(path.join(STILLS, name + '.json'), JSON.stringify({ name, t: this.st ? this.st.t : 0, ...boxes, ...(more || {}) }));
    await evalIn(`__cap.pr(${LOW_PR})`);
    this.stills = (this.stills || 0) + 1;
    fs.writeFileSync(path.join(WORK, 'status.txt'), stamp() + ` ${this.name}: ${this.stills} stills, the last is ${name} (game time ${(this.st ? this.st.t : 0).toFixed(1)} s)\n`);
    say('  still ' + name);
  }
  send(method, params) { return send(method, params); }
  // (howto) one pass, many clips: finish the clip that is being recorded and go on with the game unrecorded
  async endClip(more) {
    if (!this.recording) return null;
    this.recording = false;
    if (this.mode !== 'clip') return null;
    this.more = !!more;                                  // another clip of this pass follows soon: the lock may be kept for it
    const meta = await finish(this);
    this.more = false;
    (this.made = this.made || []).push(meta);
    this.ff = null; this.tmp = null; this.still = null;
    await evalIn(`__cap.pr(${LOW_PR})`);
    return meta;
  }
  // a note for the film makers: something happens now (label), and the game sound that belongs to it, if any
  async mark(label, sound, vol) { await evalIn(`__cap.mark(${JSON.stringify(label)}, ${JSON.stringify(sound ? { sound, vol: vol || 0.8 } : {})})`); }
}

// ---------- after a take: the file, the still, the strip, the checks ----------
function probe(file) {
  const j = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_read_frames,color_space:format=duration,size', '-of', 'json', file], { encoding: 'utf8' }));
  const s = j.streams[0];
  return { codec: s.codec_name, width: s.width, height: s.height, pix_fmt: s.pix_fmt, fps: s.r_frame_rate, frames: +s.nb_read_frames, color: s.color_space, seconds: +(+j.format.duration).toFixed(3), bytes: +j.format.size };
}
// every frame of the finished file, small and grey: how bright it is and how much it differs from the one before
function analyse(file) {
  return new Promise((res, rej) => {
    const w = 320, h = 180, size = w * h;
    const p = spawn('ffmpeg', ['-v', 'error', '-i', file, '-vf', `scale=${w}:${h}:flags=area,format=gray`, '-f', 'rawvideo', '-'], { stdio: ['ignore', 'pipe', 'inherit'] });
    let have = Buffer.alloc(0), prev = null;
    const mean = [], diff = [];
    p.stdout.on('data', d => {
      have = have.length ? Buffer.concat([have, d]) : d;
      while (have.length >= size) {
        const f = have.subarray(0, size); have = have.subarray(size);
        let s = 0, ds = 0;
        for (let i = 0; i < size; i++) s += f[i];
        if (prev) { for (let i = 0; i < size; i++) ds += Math.abs(f[i] - prev[i]); diff.push(ds / size); }
        mean.push(s / size);
        prev = Buffer.from(f);
      }
    });
    p.on('exit', code => {
      if (code) return rej(new Error('ffmpeg could not read ' + file));
      const sorted = diff.slice().sort((a, b) => a - b), med = sorted[Math.floor(sorted.length / 2)] || 0;
      const local = i => { const a = []; for (let k = Math.max(0, i - 4); k <= Math.min(diff.length - 1, i + 4); k++) if (k !== i) a.push(diff[k]); a.sort((x, y) => x - y); return a[Math.floor(a.length / 2)] || 0; };
      let freezes = 0, jumps = 0, still = 0; const where = [];
      diff.forEach((d, i) => {
        const m = local(i);
        if (d < 0.004) still++;                                                     // the picture did not change at all
        if (m > 0.08 && d < m * 0.3) { freezes++; where.push('freeze@' + (i + 1)); }      // steady change, then one frame without: a dropped or repeated frame
        if (m > 0.02 && d > m * 4 && d > 1.2) { jumps++; if (where.length < 12) where.push('jump@' + (i + 1)); }
      });
      res({ frames: mean.length, black: mean.filter(m => m < 2.5).length, darkest: +Math.min(...mean).toFixed(1), brightest: +Math.max(...mean).toFixed(1),
        change: { least: +sorted[0].toFixed(3), middle: +med.toFixed(3), most: +sorted[sorted.length - 1].toFixed(3) }, unchanged: still, freezes, jumps, where: where.slice(0, 12) });
    });
  });
}
function strip(file, out, frames) {
  const cells = Math.min(16, frames), idx = [...new Set(Array.from({ length: cells }, (_, k) => Math.round(k * (frames - 1) / Math.max(1, cells - 1))))];
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', file, '-vf', `select=${idx.map(i => 'eq(n\\,' + i + ')').join('+')},scale=480:270:flags=area,tile=4x${Math.ceil(idx.length / 4)}`, '-fps_mode', 'passthrough', '-frames:v', '1', '-q:v', '3', out]);
}
async function finish(t) {
  const { name, shot } = t;
  t.ff.stdin.end();
  const code = await t.ffDone;
  lock.endOfClip(!!t.more);
  if (code) throw new Error('ffmpeg failed while encoding ' + name);
  const mp4 = path.join(CLIPS, name + '.mp4');
  fs.renameSync(t.tmp, mp4);
  const jpg = path.join(CLIPS, name + '.jpg');
  if (t.still) { execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', t.still, '-vf', `scale=${W}:${H}:flags=lanczos`, '-q:v', '2', jpg]); fs.rmSync(t.still, { force: true }); }
  else execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-ss', String(t.count / FPS / 2), '-i', mp4, '-frames:v', '1', '-q:v', '2', jpg]);
  const stripFile = path.join(CLIPS, name + '.strip.jpg');
  const info = probe(mp4);
  strip(mp4, stripFile, info.frames);
  const a = await analyse(mp4);
  // the game's own count: it must have drawn exactly one frame, 1/60 s on, for every picture taken
  let drawnOk = true, dtOk = true;
  for (let i = 0; i < t.log.length; i++) {
    const [wf, wt] = t.log[i], pf = i ? t.log[i - 1][0] : t.startWf, pt = i ? t.log[i - 1][1] : t.startWt;
    if (wf - pf !== 1) drawnOk = false;
    if (Math.abs(wt - pt - 1 / FPS) > 1e-9) dtOk = false;
  }
  const cap = await evalIn(`({ marks: __cap.marks, sounds: __cap.sounds, music: __cap.music })`);
  const inClip = ms => ms > t.startMs - 1000 / FPS - 1e-6;
  const marks = cap.marks.filter(m => inClip(m.ms)).map(m => ({ t: t.clipTime(m.ms), label: m.label, ...(m.sound ? { sound: m.sound, vol: m.vol } : {}) }));
  const sounds = cap.sounds.filter(s => inClip(s.ms)).map(s => ({ t: t.clipTime(s.ms), sound: s.name, vol: s.vol }));
  const music = cap.music.filter(m => inClip(m.ms)).map(m => ({ t: t.clipTime(m.ms), music: m.name }));
  const before = cap.music.filter(m => !inClip(m.ms)).pop();
  const moved = t.cursor.some(c => c[0] !== t.cursor[0][0] || c[1] !== t.cursor[0][1]) || t.clicks.length > 0;
  const files = [name + '.mp4', name + '.jpg', name + '.strip.jpg'];
  if (moved) {
    fs.writeFileSync(path.join(CLIPS, name + '.cursor.json'), JSON.stringify({ clip: name + '.mp4', fps: FPS, width: W, height: H,
      about: 'Where the pointer is in every frame (x, y in picture dots from the top left; frame i is at i/60 s), whether the page shows a hand there (1) or an arrow (0), and every click. A hidden browser draws no pointer: draw one from this.',
      clicks: t.clicks, x: t.cursor.map(c => c[0]), y: t.cursor.map(c => c[1]), hand: t.cursor.map(c => c[2]) }));
    files.push(name + '.cursor.json');
  } else fs.rmSync(path.join(CLIPS, name + '.cursor.json'), { force: true });
  if (marks.length || sounds.length || music.length || before) {
    fs.writeFileSync(path.join(CLIPS, name + '.events.json'), JSON.stringify({ clip: name + '.mp4', fps: FPS,
      about: 'Times are seconds from the first frame. sounds: the effects the game asks js/fx.js to play (file assets/audio/NAME.mp3; vol is the level the game gives it, before its own 0.8 effects bus). music: when the game asks for a new piece (it cross-fades over 2.2 s, at 0.55). marks: moments named by the shot; a mark with "sound" is where the game would play that effect (clips of the world alone have no sound code running).',
      music_before_clip: before ? before.name : null, music, sounds, marks }, null, 1));
    files.push(name + '.events.json');
  } else fs.rmSync(path.join(CLIPS, name + '.events.json'), { force: true });
  const errs = [...new Set(pageErrors)];
  const meta = { name, order: shot.order || 999, group: shot.group || '', seconds: +(info.frames / FPS).toFixed(2), frames: info.frames, about: shot.about || '', caveat: shot.caveat || '', url: t.url,
    made: stamp(), took_s: Math.round((Date.now() - t.t0) / 1000), video: info, files,
    checks: { pictures_taken: t.count, frames_in_file: info.frames, game_drew_one_frame_per_picture: drawnOk, game_time_step_exactly_one_sixtieth: dtOk, identical_pictures_in_a_row: t.dups,
      black_frames: a.black, darkest: a.darkest, brightest: a.brightest, change_between_frames: a.change, frames_without_any_change: a.unchanged, freezes: a.freezes, jumps: a.jumps, where: a.where },
    page_errors: errs };
  meta.ok = info.frames === t.count && drawnOk && dtOk && t.dups === 0 && a.black === 0 && a.freezes === 0 && errs.length === 0 && info.width === W && info.height === H && info.pix_fmt === 'yuv420p';
  fs.writeFileSync(path.join(CLIPS, name + '.meta.json'), JSON.stringify(meta, null, 1));
  writeManifest();
  say(`${name}: ${meta.seconds} s, ${info.frames} frames, ${(info.bytes / 1e6).toFixed(1)} MB; one game frame per picture: ${drawnOk && dtOk ? 'yes' : 'NO'}; identical in a row: ${t.dups}; black: ${a.black}; freezes: ${a.freezes}; jumps: ${a.jumps}; change least/middle/most ${a.change.least}/${a.change.middle}/${a.change.most}${errs.length ? '; PAGE ERRORS: ' + errs.join(' | ') : ''}`);
  return meta;
}

// ---------- the manifest ----------
function writeManifest() { return;
  const metas = fs.readdirSync(CLIPS).filter(f => f.endsWith('.meta.json')).map(f => JSON.parse(fs.readFileSync(path.join(CLIPS, f), 'utf8'))).sort((a, b) => a.order - b.order || a.name.localeCompare(b.name));
  const head = fs.existsSync(path.join(HERE, 'manifest-head.md')) ? fs.readFileSync(path.join(HERE, 'manifest-head.md'), 'utf8') : '# Solgrave footage\n\n';
  const esc = s => String(s || '').replace(/\|/g, '/').replace(/\n/g, ' ');
  let out = head.trimEnd() + '\n\n## The clips\n\n' + `Last change: ${stamp()}. ${metas.length} clips, ${metas.reduce((s, m) => s + m.seconds, 0).toFixed(0)} s in all.\n\n`;
  let group = null;
  for (const m of metas) {
    if (m.group !== group) { group = m.group; out += `\n### ${group || 'Other'}\n\n| Clip (in \`clips/\`) | Seconds | What it shows | Extra files | Caveat |\n|---|---|---|---|---|\n`; }
    const extra = m.files.filter(f => /cursor|events/.test(f)).map(f => '`' + f.replace(m.name, '') + '`').join(' ');
    out += `| \`${m.name}.mp4\` | ${m.seconds.toFixed(1)} | ${esc(m.about)} | ${extra || '—'} | ${esc(m.caveat) || '—'}${m.ok ? '' : ' **Check failed: see the table below.**'} |\n`;
  }
  out += '\n## The smoothness check, clip by clip\n\n' +
    'Read from the finished file and from the game itself. "One game frame a picture": the game\'s own frame counter went up by exactly one, and its clock by exactly 1/60 s, between every two pictures. ' +
    '"Same twice": pictures byte-for-byte equal to the one before (a repeated frame). "Freezes": a frame that changes far less than its neighbours (a dropped frame shows like this). ' +
    '"Jumps": a frame that changes far more than its neighbours (a flash or a cut in the game does this; a camera move must have none). ' +
    '"Change": how much the picture differs from the frame before, on a scale of 0 to 255, least / middle / most.\n\n' +
    '| Clip | Frames | One game frame a picture | Same twice | Black | Freezes | Jumps | Change least / middle / most | Passed |\n|---|---|---|---|---|---|---|---|---|\n';
  for (const m of metas) { const c = m.checks; out += `| ${m.name} | ${m.frames} | ${c.game_drew_one_frame_per_picture && c.game_time_step_exactly_one_sixtieth ? 'yes' : '**no**'} | ${c.identical_pictures_in_a_row} | ${c.black_frames} | ${c.freezes} | ${c.jumps} | ${c.change_between_frames.least} / ${c.change_between_frames.middle} / ${c.change_between_frames.most} | ${m.ok ? 'yes' : '**no**'}${m.page_errors.length ? ' (page errors)' : ''} |\n`; }
  fs.writeFileSync(path.join(HERE, 'MANIFEST.md'), out);
}

// ---------- shots ----------
async function loadShots() {
  const all = {};
  for (const f of fs.readdirSync(SHOTS).filter(f => f.endsWith('.mjs')).sort()) Object.assign(all, (await import(pathToFileURL(path.join(SHOTS, f)).href)).default);
  return all;
}
async function open(t) {
  const base = await ensureServer();
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: t.mode === 'stills' ? DPR : 1, mobile: false });     // stills at double density; clips as a plain screen (the world is still drawn double)
  let url = t.shot.url;
  if (!/[?&]q=/.test(url)) url += (url.includes('?') ? '&' : '?') + 'q=high';
  if (!/[?&]lod=/.test(url)) url += '&lod=0';
  t.url = url;
  await send('Page.navigate', { url: base + '/' + url });
  // the page's time only moves when we step it: keep it going while the page loads
  const t0 = Date.now();
  let ready = false, low = false, fatal = null;
  while (!ready) {
    if (Date.now() - t0 > 90000) throw new Error('the page did not get ready: ' + url);
    await sleep(25);
    try {
      await evalIn(`window.__clk ? __clk.step(2) : 0`);
      if (!low) low = await evalIn(`window.__cap && window.World && World.built ? (__cap.pr(${LOW_PR}), true) : false`);
      const r = await evalIn(`({ err: String(window.__worldError || window.__solgraveError || (window.World && World.failed) || ''), ok: document.readyState === 'complete' && (!/world\\.html/.test(location.pathname) || window.__worldReady === true) })`);
      if (r.err) fatal = new Error('the page reports: ' + r.err);
      ready = low && r.ok;
    } catch (e) {}
    if (fatal) throw fatal;
  }
  const n = await evalIn(`Promise.all([World.modelsLoaded, document.fonts.ready]).then(a => a[0])`);
  await evalIn(`__cap.hookSound()`);
  await t.frames(30);
  return n;
}
async function runShot(name, shot, mode) {
  const t = new Take(name, shot, mode);
  pageErrors.length = 0;
  say(`${name}: ${mode === 'preview' ? 'preview' : 'capturing'}${shot.seconds ? ' (about ' + shot.seconds + ' s)' : ''}`);
  try {
    if (mode === 'stills') await lock.take();
    await open(t);
    await shot.run(t);
    if (mode === 'clip') {
      if (!t.recording && !(t.made && t.made.length)) throw new Error('the shot never called begin()');
      if (t.recording) (t.made = t.made || []).push(await finish(t));
      return Object.assign({}, t.made[t.made.length - 1], { ok: t.made.every(m => m.ok), seconds: +t.made.reduce((a, m) => a + m.seconds, 0).toFixed(2) });
    }
    if (mode === 'preview' && t.prevFrames.length) {
      const n = t.prevFrames.length, cols = n > 12 ? 6 : 4, cw = cols === 6 ? 320 : 480, out = path.join(WORK, 'preview', name + '.jpg');
      execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '1', '-i', path.join(t.pdir, 'f-%03d.jpg'), '-vf', `scale=${cw}:-1:flags=area,tile=${cols}x${Math.ceil(n / cols)}`, '-frames:v', '1', '-q:v', '3', out]);
      fs.rmSync(t.pdir, { recursive: true, force: true });
      const errs = [...new Set(pageErrors)];
      say(`${name}: preview of ${(t.count / FPS).toFixed(2)} s, one picture every ${(t.every / FPS).toFixed(2)} s -> ${out}${errs.length ? '\n  PAGE ERRORS: ' + errs.join(' | ') : ''}`);
    }
    return { name, seconds: t.count / FPS };
  } finally {
    lock.release();
    if (t.ff && t.ff.exitCode == null) { try { t.ff.stdin.destroy(); t.ff.kill(); } catch (e) {} }
    if (t.tmp) fs.rmSync(t.tmp, { force: true });
    if (t.still) fs.rmSync(t.still, { force: true });
  }
}

// ---------- the proof that the clock is really ours ----------
async function selftest() {
  const out = {}, t = new Take('selftest', { url: 'world.html?age=0&pieces=14', seconds: 1 }, 'test');
  await open(t);
  await evalIn(`__cap.pr(1)`);
  // 1. timers, frames and Date.now move only with our steps, by exactly 1/60 s
  await evalIn(`(() => { window.__st = { raf: [], t100: null, iv: 0, d0: Date.now(), p0: performance.now(), wf0: World.frames, wt0: World.time };
    const f = now => { __st.raf.push(now); requestAnimationFrame(f); }; requestAnimationFrame(f);
    setTimeout(() => { __st.t100 = performance.now() - __st.p0; }, 100); setInterval(() => { __st.iv++; }, 50);
    const d = document.createElement('div'); d.id = 'tst'; d.style.cssText = 'position:fixed;left:0;top:0;width:8px;height:8px;opacity:1;transition:opacity 1s linear';
    document.body.appendChild(d); getComputedStyle(d).opacity; d.style.opacity = '0'; d.addEventListener('transitionend', () => { __st.ended = performance.now() - __st.p0; }); })()`);
  await t.frames(31);
  out.css_transition_halfway_after_31_frames = +(await evalIn(`getComputedStyle(document.getElementById('tst')).opacity`));
  await sleep(700);                                       // real time passes; the page must not notice
  out.css_transition_after_a_real_pause = +(await evalIn(`getComputedStyle(document.getElementById('tst')).opacity`));
  await t.frames(29);
  const s = await evalIn(`({ raf: __st.raf.length, rafStep: Math.max(...__st.raf.slice(1).map((v, i) => Math.abs(v - __st.raf[i] - 1000 / 60))), t100: __st.t100, iv: __st.iv,
    date: Date.now() - __st.d0, perf: performance.now() - __st.p0, wf: World.frames - __st.wf0, wt: World.time - __st.wt0 })`);
  Object.assign(out, { frames_stepped: 60, animation_frames_the_page_got: s.raf, largest_error_in_their_spacing_ms: s.rafStep, a_100ms_timer_fired_at_ms: s.t100, a_50ms_interval_fired: s.iv,
    Date_now_moved_ms: s.date, performance_now_moved_ms: s.perf, frames_the_game_drew: s.wf, game_time_moved_s: s.wt });
  await t.frames(2);
  // 2. the picture taken after a step is the frame drawn in that step (not the one before)
  const lum = [];
  for (let i = 0; i < 6; i++) {
    await evalIn(`World.scene.visible = ${i === 3 ? 'false' : 'true'}`);
    await t.frames(1);
    const r = await send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
    const f = path.join(WORK, 'selftest.png'); fs.writeFileSync(f, Buffer.from(r.data, 'base64'));
    const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', f, '-vf', 'scale=64:36:flags=area,format=gray', '-f', 'rawvideo', '-'], { maxBuffer: 1 << 24 });
    lum.push(+(raw.reduce((a, b) => a + b, 0) / raw.length).toFixed(1)); fs.rmSync(f);
  }
  out.brightness_of_six_pictures_with_the_world_hidden_in_the_fourth = lum;
  out.css_transition_end_event_fired = await evalIn(`__st.ended != null`);
  out.passed = Math.abs(out.css_transition_halfway_after_31_frames - 0.5) < 0.01 && out.css_transition_after_a_real_pause === out.css_transition_halfway_after_31_frames && s.raf === 60 && s.rafStep < 1e-6 &&
    Math.abs(s.t100 - 100) < 1e-6 && (s.iv === 20 || s.iv === 19) && Math.abs(s.date - 1000) <= 1 && Math.abs(s.perf - 1000) < 1e-6 && s.wf === 60 && Math.abs(s.wt - 1) < 1e-9 &&
    lum[3] < 3 && lum[2] > 15 && lum[4] > 15 && out.css_transition_end_event_fired === true;
  out.page_errors = [...new Set(pageErrors)];
  out.when = stamp();
  fs.writeFileSync(path.join(WORK, 'selftest.json'), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1));
  return out.passed;
}

// ---------- main ----------
let failed = 0;
try {
  if (flag('manifest')) { writeManifest(); say('MANIFEST.md rebuilt'); }
  else if (flag('check')) { for (const n of names) console.log(n, JSON.stringify(await analyse(path.join(CLIPS, n + '.mp4')))); }
  else {
    const shots = await loadShots();
    if (flag('list') || (!names.length && !flag('selftest'))) { for (const [n, s] of Object.entries(shots).sort((a, b) => (a[1].order || 999) - (b[1].order || 999))) console.log(n.padEnd(26) + String(s.seconds || '?').padStart(5) + ' s  ' + (fs.existsSync(path.join(CLIPS, n + '.mp4')) ? '[made] ' : '       ') + (s.about || '')); }
    else {
      await launch();
      if (flag('selftest')) { if (!(await selftest())) { failed++; say('SELF-TEST FAILED'); } else say('self-test passed'); }
      const gap = +opt('gap', 40);
      for (let i = 0; i < names.length; i++) {
        const n = names[i];
        if (!shots[n]) { say('no such shot: ' + n); failed++; continue; }
        if (flag('skip-made') && fs.existsSync(path.join(CLIPS, n + '.mp4'))) { say(n + ': already made, skipped'); continue; }
        try {
          const m = await runShot(n, shots[n], flag('preview') ? 'preview' : flag('stills') ? 'stills' : 'clip');
          if (!flag('preview')) progressLog(`clip ${n} made (${m.seconds} s${m.ok ? ', smoothness check passed' : ', CHECK FAILED'}); ${fs.readdirSync(CLIPS).filter(f => f.endsWith('.mp4')).length} clips now in promo/footage/clips, listed in MANIFEST.md`);
          if (!flag('preview') && !flag('stills') && !m.ok) failed++;
        } catch (e) { failed++; say(`${n}: FAILED: ${e.message}`); const errs = [...new Set(pageErrors)]; if (errs.length) say('  page errors: ' + errs.join(' | ')); }
        if (!flag('preview') && !flag('stills') && i < names.length - 1) { say(`  leaving the capture lock free for ${gap} s`); await sleep(gap * 1000); }
      }
    }
  }
} catch (e) { failed++; console.error('capture failed:', e.stack || e.message); }
quit();
if (profile) { await sleep(400); try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {} }
process.exit(failed ? 1 : 0);
