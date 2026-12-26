// Drives a headless Chrome over the DevTools protocol, with no dependencies (Node 22+).
// Usage: node tools/drive.mjs <script.mjs> [outDir]
// The script default-exports async (page) => {...}; page has goto, eval, click, move, key, shot, wait, errors.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const port = 9300 + Math.floor(Math.random() * 400);
const out = resolve(process.argv[3] || '.');
mkdirSync(out, { recursive: true });
const W = +process.env.W || 1440, H = +process.env.H || 900;
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=' + port, '--user-data-dir=' + mkdtempSync(join(tmpdir(), 'sg-')),
  '--window-size=' + W + ',' + H, '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', '--mute-audio',
  // the 3D world needs WebGL: use the Mac's own graphics chip (set GPU=0 to fall back to software drawing)
  ...(process.env.GPU === '0' ? ['--enable-unsafe-swiftshader'] : ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist']),
  'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

let ws, id = 0;
const pending = new Map(), errors = [];
async function connect() {
  for (let i = 0; i < 50; i++) {
    try {
      const list = await (await fetch('http://127.0.0.1:' + port + '/json')).json();
      const t = list.find(x => x.type === 'page');
      if (t) { ws = new WebSocket(t.webSocketDebuggerUrl); break; }
    } catch (e) {}
    await sleep(200);
  }
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); }
    if (d.method === 'Runtime.exceptionThrown') errors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text);
    if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') errors.push('console.error: ' + d.params.args.map(a => a.value || a.description).join(' '));
    if (d.method === 'Network.loadingFailed' || (d.method === 'Network.responseReceived' && d.params.response.status >= 400))
      errors.push('network: ' + (d.params.response?.url || d.params.errorText));
  };
}
function send(method, params) {
  return new Promise(res => { const i = ++id; pending.set(i, res); ws.send(JSON.stringify({ id: i, method, params: params || {} })); });
}
const page = {
  errors,
  async goto(url) { await send('Page.navigate', { url }); await sleep(800); },
  async eval(expr) {
    const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || 'eval failed');
    return r.result.result.value;
  },
  async move(x, y) { await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y }); },
  async click(x, y) {
    await this.move(x, y);
    await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
    await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 });
  },
  // click the centre of the first element matching a CSS selector
  async clickSel(sel) {
    const p = await this.eval(`(()=>{const e=document.querySelector(${JSON.stringify(sel)});if(!e)return null;const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()`);
    if (!p) throw new Error('no element: ' + sel);
    await this.click(p[0], p[1]);
    return p;
  },
  async key(key) { await send('Input.dispatchKeyEvent', { type: 'keyDown', key }); await send('Input.dispatchKeyEvent', { type: 'keyUp', key }); },
  // any DevTools command, for the few scripts that need more (a see-through background, for one)
  send,
  async shot(name) {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    const f = join(out, name + '.png');
    writeFileSync(f, Buffer.from(r.result.data, 'base64'));
    return f;
  },
  wait: sleep,
  async until(expr, ms = 20000) {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { if (await this.eval(expr)) return true; await sleep(150); }
    throw new Error('timed out waiting for: ' + expr);
  },
};

try {
  await connect();
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  // DPR=2 draws like a Retina screen (twice the pixels each way), to measure speed as on a MacBook's own display
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: +process.env.DPR || 1, mobile: false });
  const mod = await import(pathToFileURL(resolve(process.argv[2])).href);
  await mod.default(page);
  console.log(errors.length ? 'PAGE ERRORS:\n' + [...new Set(errors)].join('\n') : 'no page errors');
  if (errors.length) process.exitCode = 1;
} catch (e) {
  console.error('DRIVER FAILED:', e.message);
  if (errors.length) console.error([...new Set(errors)].join('\n'));
  process.exitCode = 1;
} finally {
  ws && ws.close();
  chrome.kill();
}
