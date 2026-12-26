#!/usr/bin/env node
// Solgrave footage — frame-accurate clips of the real game, from a hidden Chrome.
//
//   node promo/footage/capture.mjs NAME [NAME ...]     capture clips (see --list); each lands in promo/footage/clips/
//   node promo/footage/capture.mjs --list              the shots that exist (promo/footage/shots/*.mjs)
//   node promo/footage/capture.mjs --made              record every clip that exists once more (about an hour for the 31 of the shot list)
//   node promo/footage/capture.mjs NAME --preview      no video: a sheet of small stills along the take, in _work/preview/
//   node promo/footage/capture.mjs --selftest          proves the clock takeover (timers, frames, CSS, picture in step)
//   node promo/footage/capture.mjs --manifest          rebuild MANIFEST.md from clips/*.meta.json
//   node promo/footage/capture.mjs --check [NAME ...]  read finished clips back and run the check of the file again (all clips if none is named)
//
// How it works: clock.js is put into the page before the game's own scripts, and replaces the clock calls the game
// uses (performance.now, Date.now, requestAnimationFrame, setTimeout, setInterval) and holds every CSS animation
// and transition. For each frame the page's time is advanced by exactly 1/60 s, the game draws once, and the
// picture is taken with Page.captureScreenshot. Nothing depends on how fast the graphics chip is.
// The 3D world is always drawn at 3840x2160 (q=high at pixel ratio 2) and brought down to 1920x1080: by the browser
// ('fast', the default) or by ffmpeg from 3840x2160 pictures ('hero'); see sizeOf() below. ffmpeg encodes H.264
// crf 14, yuv420p, BT.709, 60 frames a second, no sound (see X264 below).
// Frames go straight from Chrome into ffmpeg: no raw frames are left on disk.
//
// The check of every clip (finish() and analyse() below; the results are in NAME.meta.json and MANIFEST.md):
//   - the game's own frame counter and clock moved by exactly one frame (1/60 s) for every picture;
//   - no picture is byte-for-byte the same as the one before;
//   - the pictures as taken (before encoding), and the finished file read back: no black frame, no frozen frame;
//   - a contact strip (NAME.strip.jpg) to look at.
//
// Needs Node 22+, Google Chrome, ffmpeg, and the game's server (it uses a running one, or starts tools/serve.py).
// Before recording it takes promo/capture.lock (see promo/BRIEF.md, "two locks") and gives it back when the clip is done;
// several short clips of one run share a turn of at most nine minutes, and after a turn the lock is left free for 60 s.
import { spawn, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const CLIPS = path.join(HERE, 'clips'), WORK = path.join(HERE, '_work'), SHOTS = path.join(HERE, 'shots');
// filming the game in the hidden browser has its own lock (BRIEF.md, "two locks"): promo/capture.lock. Blender renders use promo/render.lock, which this tool never touches.
const LOCK = path.join(ROOT, 'promo', 'capture.lock'), LOG = path.join(ROOT, 'promo', 'progress.log');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const FPS = 60, W = 1920, H = 1080, WARM = 3;
// The size each picture is taken at. The 3D world is always drawn at 3840x2160 (the game's q=high on a double-density screen).
//   'hero' : the page is a double-density screen, pictures are 3840x2160 and are scaled down to 1920x1080 (Lanczos) when encoding.
//            Panels and text are drawn double size too. About 0.26 s a frame on a busy picture.
//   'fast' : the page is a plain 1920x1080 screen whose 3D world is still drawn at 3840x2160; the browser averages each 2x2 block
//            into one dot of the canvas (the game on a normal screen at "render scale 2"), panels and text are drawn at 1920x1080.
// A shot says `size: 'hero'`; the default is 'fast'. SIZE=hero|fast on the command line overrides both.
const WORLD_PR = 2;
const sizeOf = shot => { const s = process.env.SIZE || shot.size || 'fast'; return s === 'hero' ? { name: 'hero', dpr: 2 } : { name: 'fast', dpr: 1 }; };
// how each picture leaves the browser: 'jpeg' (quality 100, the default: a 3840x2160 picture then takes a fraction of the time, and
// halving it to 1920x1080 leaves nothing of the JPEG to see) or 'png' (lossless; measured about four times slower on a busy picture)
const FMT = process.env.FMT === 'png' ? 'png' : 'jpeg';
const SHOT = FMT === 'png' ? { format: 'png', optimizeForSpeed: true } : { format: 'jpeg', quality: 100, optimizeForSpeed: true };
// The encoder: H.264, visually lossless (crf 14), a keyframe every half second so that an editor finds any frame quickly.
// mbtree off: with it on, the frame just before each keyframe gets very few bytes and comes out as a near-copy of the frame
// before it (measured 26 December 2026, _work/encoder-test.json: that frame then changes 0.69 to 0.79 times as much as its
// neighbours; with mbtree off 1.0 to 1.1 times, for files 5 to 16 % larger). The 31 clips of the shot list were made with it on.
const X264 = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-g', '30', '-x264-params', 'mbtree=0'];
const KEEP_PICTURES = process.env.KEEP_PICTURES === '1';   // a testing aid: also keep every picture as taken, in _work/pictures/NAME/ (about 1.3 MB each: delete them after use)
const LOW_PR = 0.5;                       // the 3D world is drawn small while fast-forwarding to the moment of a take
const HOLD_LOCK_MS = 9 * 60000;           // a turn with the lock never lasts longer: a take that is still running gives it up (the clock stands still meanwhile)
const KEEP_LOCK_MS = 6.5 * 60000;         // a turn younger than this goes straight on to the next clip of the same run
const REST_MS = 60000;                    // after giving the lock back it is left free at least this long (BRIEF.md, "take turns with the capture lock")
const sleep = ms => new Promise(r => setTimeout(r, ms));
const stamp = () => { const d = new Date(), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; };
const say = s => console.log(`[${new Date().toTimeString().slice(0, 8)}] ${s}`);
const progressLog = s => fs.appendFileSync(LOG, `${stamp()} footage: ${s}\n`);
for (const d of [CLIPS, WORK]) fs.mkdirSync(d, { recursive: true });

// ---------- arguments ----------
const argv = process.argv.slice(2);
const flag = n => argv.includes('--' + n);
const opt = (n, d) => { const a = argv.find(x => x.startsWith('--' + n + '=')); return a ? a.slice(n.length + 3) : d; };
const names = argv.filter(a => !a.startsWith('--'));

// ---------- the lock everyone shares (promo/BRIEF.md, "Added 02:40") ----------
const RELEASED = path.join(WORK, 'lock-released');      // when this tool last gave the lock back (a later run of the tool reads it too)
const lock = {
  since: 0, released: 0,
  lastReleased() { let f = 0; try { f = fs.statSync(RELEASED).mtimeMs; } catch (e) {} return Math.max(lock.released, f); },
  async take() {
    if (lock.since) return;
    const rest = lock.lastReleased() + REST_MS - Date.now();
    if (rest > 0) { say(`  leaving the capture lock free for ${Math.ceil(rest / 1000)} s more (others get their turn)`); await sleep(rest); }
    for (let waited = 0; ; waited += 10) {      // tries every 10 s, as BRIEF.md says the makers do
      try { fs.mkdirSync(LOCK); fs.writeFileSync(path.join(LOCK, 'who'), 'footage\n'); lock.since = Date.now(); if (waited) say('got the capture lock after ' + waited + ' s'); return; }
      catch (e) {
        if (e.code !== 'EEXIST') throw e;
        let who = '?', age = 0;
        try { who = fs.readFileSync(path.join(LOCK, 'who'), 'utf8').trim(); age = (Date.now() - fs.statSync(path.join(LOCK, 'who')).mtimeMs) / 60000; } catch (x) { try { age = (Date.now() - fs.statSync(LOCK).mtimeMs) / 60000; } catch (y) {} }
        if (age > 30) { say(`the capture lock is ${Math.round(age)} minutes old (held by "${who}"): removing it, as the brief allows`); fs.rmSync(LOCK, { recursive: true, force: true }); continue; }
        if (waited % 120 === 0) say(`waiting for the capture lock (held by "${who}")`);
        if (waited === 900) progressLog(`have now waited 15 minutes for the capture lock (held by "${who}")`);
        await sleep(10000);
      }
    }
  },
  release() {
    if (!lock.since) return;
    try { if (fs.readFileSync(path.join(LOCK, 'who'), 'utf8').trim() === 'footage') fs.rmSync(LOCK, { recursive: true, force: true }); } catch (e) {}
    const held = Math.round((Date.now() - lock.since) / 1000);
    lock.since = 0; lock.released = Date.now();
    try { fs.writeFileSync(RELEASED, new Date().toISOString() + '\n'); } catch (e) {}
    say(`  gave the capture lock back (this turn: ${held} s)`);
  },
  // a clip is finished: the lock goes back, unless another clip of this run follows and the turn is still young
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
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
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
    this.cursor = []; this.clicks = []; this.log = []; this.pageMs = []; this.dups = 0; this.lastHash = null; this.st = null;
    this.per = Math.max(1, Math.round(shot.lapse || 1));                  // game frames for every picture (more than 1: a time-lapse)
    this.cost = { step: 0, shot: 0, pipe: 0, bytes: 0 };                    // where the time of a recorded frame goes, in ms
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
      const c0 = performance.now();
      this.st = await evalIn(this.per > 1 ? `__cap.lapse(${this.per}, ${this.mouse.x}, ${this.mouse.y})` : `__clk.step(1, ${this.mouse.x}, ${this.mouse.y})`);
      const c1 = performance.now(); this.cost.step += c1 - c0;
      const i0 = this.count++;
      this.log.push([this.st.wf, this.st.wt, this.per]); this.pageMs.push(this.st.t * 1000);
      this.cursor.push([Math.round(this.mouse.x * 10) / 10, Math.round(this.mouse.y * 10) / 10, /pointer|grab/.test(this.st.cur || '') ? 1 : 0]);
      if (this.mode === 'preview') { if (!this.shot.manual && i0 % this.every === 0) await this.snap(); continue; }
      if (this.mode !== 'clip') continue;
      const r = await send('Page.captureScreenshot', SHOT);
      const c2 = performance.now(); this.cost.shot += c2 - c1;
      const buf = Buffer.from(r.data, 'base64');
      const h = createHash('md5').update(buf).digest('hex');
      if (h === this.lastHash) this.dups++;
      this.lastHash = h;
      if (i0 === this.stillFrame) { this.still = path.join(WORK, this.name + '-still.' + (FMT === 'png' ? 'png' : 'jpg')); fs.writeFileSync(this.still, buf); }
      if (KEEP_PICTURES) fs.writeFileSync(path.join(this.keepDir, 'f-' + String(i0).padStart(5, '0') + (FMT === 'png' ? '.png' : '.jpg')), buf);
      if (!this.ff.stdin.write(buf)) await new Promise(res => this.ff.stdin.once('drain', res));
      this.cost.pipe += performance.now() - c2; this.cost.bytes += buf.length;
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
  async begin({ rig, lead = 0 } = {}) {
    const leadFrames = Math.round(lead * FPS);
    if (rig) await evalIn(`__rig.on(${rig}, ${leadFrames + WARM})`);
    await this.frames(leadFrames);
    if (this.mode === 'clip') {
      await lock.take();
      await evalIn(`__cap.pr(${WORLD_PR})`);
      this.tmp = path.join(WORK, this.name + '.encoding.mp4');
      this.small = path.join(WORK, this.name + '.pictures.gray');       // every picture as it was taken, small and grey, for the check before encoding
      if (KEEP_PICTURES) { this.keepDir = path.join(WORK, 'pictures', this.name); fs.rmSync(this.keepDir, { recursive: true, force: true }); fs.mkdirSync(this.keepDir, { recursive: true }); }
      this.ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', FMT === 'png' ? 'png' : 'mjpeg', '-i', '-',
        '-filter_complex', `[0:v]split=2[big][small];[big]scale=${W}:${H}:flags=lanczos+accurate_rnd+full_chroma_int${FMT === 'png' ? '' : ':in_color_matrix=bt601:in_range=pc'}:out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[small]scale=${SMALL_W}:${SMALL_H}:flags=area,format=gray[g]`,
        '-map', '[v]', ...X264, '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
        '-r', String(FPS), '-an', '-movflags', '+faststart', this.tmp,
        '-map', '[g]', '-fps_mode', 'passthrough', '-f', 'rawvideo', this.small], { stdio: ['pipe', 'inherit', 'inherit'] });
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
  clipTime(ms) {                                                            // (in a time-lapse the clip runs faster than the game: go by the pictures)
    const p = this.pageMs; let k = 0;
    while (k < p.length - 1 && p[k] < ms - 1e-6) k++;
    const prev = k ? p[k - 1] : p[0] - 1000 / FPS, span = Math.max(1e-6, p[k] - prev);
    return Math.max(0, Math.round((k - Math.min(1, Math.max(0, (p[k] - ms) / span))) / FPS * 1000) / 1000);
  }
  // from here on every picture stands for n frames of the game (1: real speed)
  lapse(n) { this.per = Math.max(1, Math.round(n)); }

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
  // a note for the film makers: something happens now (label), and the game sound that belongs to it, if any
  async mark(label, sound, vol) { await evalIn(`__cap.mark(${JSON.stringify(label)}, ${JSON.stringify(sound ? { sound, vol: vol || 0.8 } : {})})`); }
}

// ---------- after a take: the file, the still, the strip, the checks ----------
function probe(file) {
  const j = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_read_frames,color_space:format=duration,size', '-of', 'json', file], { encoding: 'utf8' }));
  const s = j.streams[0];
  return { codec: s.codec_name, width: s.width, height: s.height, pix_fmt: s.pix_fmt, fps: s.r_frame_rate, frames: +s.nb_read_frames, color: s.color_space, seconds: +(+j.format.duration).toFixed(3), bytes: +j.format.size };
}
// ----- how steadily the pictures change -----
// Every frame small and grey (320x180): how bright it is (mean) and how much it differs from the one before (diff[i]: frame i+1 against frame i).
const SMALL_W = 320, SMALL_H = 180;
class Series {
  constructor() { this.size = SMALL_W * SMALL_H; this.have = Buffer.alloc(0); this.prev = null; this.mean = []; this.diff = []; }
  add(d) {
    const size = this.size;
    this.have = this.have.length ? Buffer.concat([this.have, d]) : d;
    while (this.have.length >= size) {
      const f = this.have.subarray(0, size); this.have = this.have.subarray(size);
      let s = 0, ds = 0; const prev = this.prev;
      for (let i = 0; i < size; i++) s += f[i];
      if (prev) { for (let i = 0; i < size; i++) ds += Math.abs(f[i] - prev[i]); this.diff.push(ds / size); }
      this.mean.push(s / size);
      this.prev = Buffer.from(f);
    }
  }
}
// key: the frames the encoder wrote whole (keyframes), when the series was read from a finished file
function judge({ mean, diff }, key) {
  const sorted = diff.slice().sort((a, b) => a - b), med = sorted[Math.floor(sorted.length / 2)] || 0;
  const local = i => { const a = []; for (let k = Math.max(0, i - 4); k <= Math.min(diff.length - 1, i + 4); k++) if (k !== i) a.push(diff[k]); a.sort((x, y) => x - y); return a[Math.floor(a.length / 2)] || 0; };
  const side = (i, from, to) => { const a = []; for (let k = Math.max(0, i + from); k <= Math.min(diff.length - 1, i + to); k++) a.push(diff[k]); a.sort((x, y) => x - y); return a.length ? a[Math.floor(a.length / 2)] : 0; };
  let freezes = 0, jumps = 0, still = 0; const where = [];
  diff.forEach((d, i) => {
    const m = local(i);
    if (d < 0.004) still++;                                                     // the picture did not change at all
    const both = Math.min(side(i, -4, -1), side(i, 1, 4));                      // the usual change just before, and just after
    const floor = key && key.has(i + 2) ? 0.15 : 0.08;                          // diff[i] is frame i+1 against frame i; frame i+2 a keyframe: see analyse()
    if (both > floor && d < both * 0.3 && d < 0.03) { freezes++; where.push('freeze@' + (i + 1)); }   // steady change on both sides and one frame with next to none between: a repeated frame
    if (m > 0.02 && d > m * 4 && d > 1.2) { jumps++; if (where.length < 12) where.push('jump@' + (i + 1)); }
  });
  return { frames: mean.length, black: mean.filter(m => m < 2.5).length, darkest: +Math.min(...mean).toFixed(1), brightest: +Math.max(...mean).toFixed(1),
    change: { least: +(sorted[0] || 0).toFixed(3), middle: +med.toFixed(3), most: +(sorted[sorted.length - 1] || 0).toFixed(3) }, unchanged: still, freezes, jumps, where: where.slice(0, 12) };
}
// the finished file, read back frame by frame
function analyse(file) {
  // Which frames the encoder wrote whole (keyframes, one in 30). The frame just before one gets very few bytes (nothing after it
  // is built on it), so the finest changes of that one frame are left out, and the keyframe then carries them: measured on
  // game-draft, that frame shows 0.04 to 0.09 less change than its neighbours (once 0.16) and the keyframe 0.2 to 0.3 more,
  // whatever the picture does. In a picture that stands almost still (change under 0.15) this looks like a frozen frame and is
  // not one, so there the test asks for more. The pictures themselves are tested before encoding: see finish().
  const key = new Set();
  execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'frame=key_frame', '-of', 'csv=p=0', file], { encoding: 'utf8', maxBuffer: 1 << 26 })
    .split('\n').map(l => l.trim()).filter(Boolean).forEach((l, i) => { if (l[0] === '1') key.add(i); });
  return new Promise((res, rej) => {
    const p = spawn('ffmpeg', ['-v', 'error', '-i', file, '-vf', `scale=${SMALL_W}:${SMALL_H}:flags=area,format=gray`, '-f', 'rawvideo', '-'], { stdio: ['ignore', 'pipe', 'inherit'] });
    const se = new Series();
    p.stdout.on('data', d => se.add(d));
    p.on('exit', code => code ? rej(new Error('ffmpeg could not read ' + file)) : res(judge(se, key)));
  });
}
// the pictures as they were taken, before encoding (the small grey copy the encoder wrote beside the clip)
function analysePictures(file) {
  const se = new Series(), fd = fs.openSync(file, 'r'), buf = Buffer.alloc(se.size * 64);
  for (let n; (n = fs.readSync(fd, buf, 0, buf.length, null)) > 0;) se.add(Buffer.from(buf.subarray(0, n)));
  fs.closeSync(fd);
  return { ...judge(se, null), series: se.diff.map(d => +d.toFixed(4)) };
}
function strip(file, out, frames) {
  const cells = Math.min(16, frames), idx = [...new Set(Array.from({ length: cells }, (_, k) => Math.round(k * (frames - 1) / Math.max(1, cells - 1))))];
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', file, '-vf', `select=${idx.map(i => 'eq(n\\,' + i + ')').join('+')},scale=480:270:flags=area,tile=4x${Math.ceil(idx.length / 4)}`, '-fps_mode', 'passthrough', '-frames:v', '1', '-q:v', '3', out]);
}
async function finish(t) {
  const { name, shot } = t;
  t.ff.stdin.end();
  const code = await t.ffDone;
  if (code) lock.release(); else lock.endOfClip(t.more);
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
  // the pictures themselves, before encoding
  const pre = analysePictures(t.small);
  fs.writeFileSync(path.join(WORK, name + '.pictures-change.json'), JSON.stringify({ clip: name, about: 'How much each picture differed from the one before, as taken (before encoding), 0 to 255, small and grey; entry i is frame i+1 against frame i.', change: pre.series }));
  fs.rmSync(t.small, { force: true });
  // the game's own count: it must have drawn exactly one frame, 1/60 s on, for every picture taken
  let drawnOk = true, dtOk = true;
  for (let i = 0; i < t.log.length; i++) {
    const [wf, wt] = t.log[i], pf = i ? t.log[i - 1][0] : t.startWf, pt = i ? t.log[i - 1][1] : t.startWt;
    const per = t.log[i][2];
    if (wf - pf !== per) drawnOk = false;
    if (Math.abs(wt - pt - per / FPS) > 1e-9 * per) dtOk = false;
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
  const meta = { name, order: shot.order || 999, group: shot.group || '', seconds: +(info.frames / FPS).toFixed(2), frames: info.frames, about: shot.about || '', caveat: shot.caveat || '', url: t.url, game_frames_per_picture: Math.max(...t.log.map(l => l[2])),
    made: stamp(), took_s: Math.round((Date.now() - t.t0) / 1000), encoder: X264.join(' '), size: t.size.name, picture_format: FMT + ' ' + W * t.size.dpr + 'x' + H * t.size.dpr, ms_per_frame: { draw: Math.round(t.cost.step / t.count), screenshot: Math.round(t.cost.shot / t.count), hand_to_encoder: Math.round(t.cost.pipe / t.count), picture_megabytes: +(t.cost.bytes / t.count / 1e6).toFixed(1) }, video: info, files,
    checks: { pictures_taken: t.count, frames_in_file: info.frames, game_drew_one_frame_per_picture: drawnOk, game_time_step_exactly_one_sixtieth: dtOk, identical_pictures_in_a_row: t.dups,
      black_frames: a.black, darkest: a.darkest, brightest: a.brightest, change_between_frames: a.change, frames_without_any_change: a.unchanged, freezes: a.freezes, jumps: a.jumps, where: a.where,
      before_encoding: { pictures: pre.frames, black: pre.black, change_between_pictures: pre.change, pictures_without_any_change: pre.unchanged, freezes: pre.freezes, jumps: pre.jumps, where: pre.where } },
    page_errors: errs };
  meta.ok = info.frames === t.count && drawnOk && dtOk && t.dups === 0 && a.black === 0 && a.freezes === 0 && pre.frames === t.count && pre.black === 0 && pre.freezes === 0 && errs.length === 0 && info.width === W && info.height === H && info.pix_fmt === 'yuv420p';
  fs.writeFileSync(path.join(CLIPS, name + '.meta.json'), JSON.stringify(meta, null, 1));
  writeManifest();
  say(`${name}: ${meta.seconds} s, ${info.frames} frames, ${(info.bytes / 1e6).toFixed(1)} MB; one game frame per picture: ${drawnOk && dtOk ? 'yes' : 'NO'}; identical in a row: ${t.dups}; black: ${a.black}; freezes: ${a.freezes} in the file, ${pre.freezes} in the pictures before encoding; jumps: ${a.jumps}; change least/middle/most ${a.change.least}/${a.change.middle}/${a.change.most}; a frame took ${meta.ms_per_frame.draw} ms to draw + ${meta.ms_per_frame.screenshot} ms to photograph + ${meta.ms_per_frame.hand_to_encoder} ms to hand on${errs.length ? '; PAGE ERRORS: ' + errs.join(' | ') : ''}`);
  return meta;
}

// ---------- the manifest ----------
// shots (optional): the shots as they are written now; a clip's description, caveat and group are then brought up to date from its shot
function writeManifest(shots) {
  const metas = fs.readdirSync(CLIPS).filter(f => f.endsWith('.meta.json')).map(f => JSON.parse(fs.readFileSync(path.join(CLIPS, f), 'utf8')));
  if (shots) for (const m of metas) {
    const sh = shots[m.name]; if (!sh) continue;
    const now = { about: sh.about || '', caveat: sh.caveat || '', group: sh.group || 'Other', order: sh.order || 999 };
    if (Object.keys(now).some(k => m[k] !== now[k])) { Object.assign(m, now); fs.writeFileSync(path.join(CLIPS, m.name + '.meta.json'), JSON.stringify(m, null, 1)); }
  }
  metas.sort((a, b) => a.order - b.order || a.name.localeCompare(b.name));
  const taken = m => (m.size === 'fast' ? '1920×1080' : '3840×2160') + ' ' + (m.picture_format ? (/png/.test(m.picture_format) ? 'PNG' : 'JPEG') : 'PNG') + (m.size === 'fast' ? ' (fast)' : ' (hero)');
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
    '"Pictures taken": the size and kind of the pictures the clip was made from (see the top of this page). ' +
    '"Frozen pictures before encoding": the frozen-frame test on the pictures as they were taken, before the encoder had them; the tool measures this since 04:40 on 26 December 2026, so clips made before say "not measured".\n\n' +
    '| Clip | Frames | Pictures taken | One game frame a picture | Same twice | Black | Freezes | Frozen pictures before encoding | Jumps | Change least / middle / most | Passed |\n|---|---|---|---|---|---|---|---|---|---|---|\n';
  for (const m of metas) { const c = m.checks; out += `| ${m.name} | ${m.frames} | ${taken(m)} | ${c.game_drew_one_frame_per_picture && c.game_time_step_exactly_one_sixtieth ? (m.game_frames_per_picture > 1 ? 'yes, ' + m.game_frames_per_picture + ' a picture (time-lapse)' : 'yes') : '**no**'} | ${c.identical_pictures_in_a_row} | ${c.black_frames} | ${c.freezes} | ${c.before_encoding ? c.before_encoding.freezes : 'not measured'} | ${c.jumps} | ${c.change_between_frames.least} / ${c.change_between_frames.middle} / ${c.change_between_frames.most} | ${m.ok ? 'yes' : '**no**'}${m.page_errors.length ? ' (page errors)' : ''} |\n`; }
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
  let url = t.shot.url;
  if (!/[?&]q=/.test(url)) url += (url.includes('?') ? '&' : '?') + 'q=high';
  if (!/[?&]lod=/.test(url)) url += '&lod=0';
  t.url = url;
  t.size = sizeOf(t.shot);
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: t.mode === 'clip' ? t.size.dpr : 1, mobile: false });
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
async function runShot(name, shot, mode, more) {
  const t = new Take(name, shot, mode);
  t.more = !!more;                      // another clip of this run follows (the lock may then be kept for it)
  let made = false;
  pageErrors.length = 0;
  say(`${name}: ${mode === 'preview' ? 'preview' : 'capturing'}${shot.seconds ? ' (about ' + shot.seconds + ' s)' : ''}`);
  try {
    await open(t);
    await shot.run(t);
    if (mode === 'clip') {
      if (!t.recording) throw new Error('the shot never called begin()');
      const m = await finish(t); made = true;
      return m;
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
    if (!made) lock.release();          // a failed or stopped take gives the lock back at once
    if (t.ff && t.ff.exitCode == null) { try { t.ff.stdin.destroy(); t.ff.kill(); } catch (e) {} }
    if (t.tmp) fs.rmSync(t.tmp, { force: true });
    if (t.small) fs.rmSync(t.small, { force: true });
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
  if (flag('manifest')) { writeManifest(await loadShots()); say('MANIFEST.md rebuilt'); }
  else if (flag('check')) {
    // read the finished files again and bring their results (and the manifest) up to date
    for (const n of names.length ? names : fs.readdirSync(CLIPS).filter(f => f.endsWith('.meta.json')).map(f => f.replace('.meta.json', ''))) {
      const a = await analyse(path.join(CLIPS, n + '.mp4')), mf = path.join(CLIPS, n + '.meta.json'), m = JSON.parse(fs.readFileSync(mf, 'utf8')), c = m.checks, info = probe(path.join(CLIPS, n + '.mp4'));
      Object.assign(c, { frames_in_file: info.frames, black_frames: a.black, darkest: a.darkest, brightest: a.brightest, change_between_frames: a.change, frames_without_any_change: a.unchanged, freezes: a.freezes, jumps: a.jumps, where: a.where });
      m.ok = info.frames === c.pictures_taken && c.game_drew_one_frame_per_picture && c.game_time_step_exactly_one_sixtieth && c.identical_pictures_in_a_row === 0 && a.black === 0 && a.freezes === 0 && (!c.before_encoding || (c.before_encoding.pictures === c.pictures_taken && c.before_encoding.black === 0 && c.before_encoding.freezes === 0)) && m.page_errors.length === 0 && info.width === W && info.height === H && info.pix_fmt === 'yuv420p';
      fs.writeFileSync(mf, JSON.stringify(m, null, 1));
      console.log(n, m.ok ? 'passed' : 'FAILED', JSON.stringify(a));
    }
    writeManifest(await loadShots());
  }
  else {
    const shots = await loadShots();
    const made = n => fs.existsSync(path.join(CLIPS, n + '.mp4'));
    if (flag('made')) for (const [n] of Object.entries(shots).sort((a, b) => (a[1].order || 999) - (b[1].order || 999))) if (made(n) && !names.includes(n)) names.push(n);
    if (flag('list') || (!names.length && !flag('selftest'))) { for (const [n, s] of Object.entries(shots).sort((a, b) => (a[1].order || 999) - (b[1].order || 999))) if (!flag('made') || made(n)) console.log(n.padEnd(26) + String(s.seconds || '?').padStart(5) + ' s  ' + (fs.existsSync(path.join(CLIPS, n + '.mp4')) ? '[made] ' : '       ') + (s.about || '')); }
    else {
      await launch();
      if (flag('selftest')) { if (!(await selftest())) { failed++; say('SELF-TEST FAILED'); } else say('self-test passed'); }
      const todo = names.filter(n => !(flag('skip-made') && fs.existsSync(path.join(CLIPS, n + '.mp4'))));
      for (let i = 0; i < names.length; i++) {
        const n = names[i];
        if (!shots[n]) { say('no such shot: ' + n); failed++; continue; }
        if (flag('skip-made') && fs.existsSync(path.join(CLIPS, n + '.mp4'))) { say(n + ': already made, skipped'); continue; }
        try {
          const m = await runShot(n, shots[n], flag('preview') ? 'preview' : 'clip', todo.indexOf(n) < todo.length - 1);
          if (!flag('preview')) progressLog(`clip ${n} made (${m.seconds} s${m.ok ? ', smoothness check passed' : ', CHECK FAILED'}); ${fs.readdirSync(CLIPS).filter(f => f.endsWith('.mp4')).length} clips now in promo/footage/clips, listed in MANIFEST.md`);
          if (!flag('preview') && !m.ok) failed++;
        } catch (e) { failed++; say(`${n}: FAILED: ${e.message}`); const errs = [...new Set(pageErrors)]; if (errs.length) say('  page errors: ' + errs.join(' | ')); }
      }
    }
  }
} catch (e) { failed++; console.error('capture failed:', e.stack || e.message); }
quit();
if (profile) { await sleep(400); try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {} }
process.exit(failed ? 1 : 0);
