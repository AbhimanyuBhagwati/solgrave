// Measures how fast the game draws: frames a second over five seconds, with the whole board in view, in a game the
// computer has played until the board is well filled and that is then held still between two moves (pieces standing, world alive).
// Usage: W=1728 H=1117 DPR=2 node tools/drive.mjs test/speed.mjs test/shots      (a 16-inch MacBook Pro's default screen)
// Env: Q=low|med|high (default: the game's own default), SEED, PIECES (how many pieces must stand before measuring).
const BASE = process.env.URL || 'http://127.0.0.1:8765';
export default async page => {
  const q = process.env.Q ? '&q=' + process.env.Q : '';
  await page.goto(`${BASE}/index.html?auto&fast&seed=${process.env.SEED || 3}${q}`);       // the computer plays all four houses, quickly, so the board fills
  await page.until('window.__solgrave && window.World && World.built', 30000);
  await page.eval('World.modelsLoaded.then(n => n)');
  // let the computer play until the board is well filled (PIECES of them, 14 by default: all seven provinces still stand then),
  // then hold the game still between two moves, so that the same full board is measured every time
  await page.until('World.figures.units.size >= ' + (+process.env.PIECES || 14) + ' || window.__solgraveDone', 240000).catch(() => {});
  await page.eval('window.__solgraveHold = true; 1');
  await page.until('World.settled()', 30000).catch(() => {});
  if (await page.eval('!!window.__solgraveDone')) throw new Error('the game ended before it could be held: nothing to measure');
  await page.eval('World.playView(true); 1');
  await page.wait(8000);          // the sky's reflection is rebuilt twice in the seconds after a Dusk begins; measure after that
  const r = await page.eval(`new Promise(res => { const inf = World.renderer.info, f0 = World.frames, t0 = performance.now(); inf.autoReset = false; inf.reset(); setTimeout(() => {
    const c = World.renderer.domElement, n = World.frames - f0; inf.autoReset = true;
    res({ fps: n * 1000 / (performance.now() - t0), w: c.width, h: c.height, dpr: devicePixelRatio, win: innerWidth + 'x' + innerHeight,
      pieces: World.figures.units.size, calls: inf.render.calls / n, tris: inf.render.triangles / n }); }, 5000); })`);
  console.log(`window ${r.win}, screen scale ${r.dpr}, picture drawn at ${r.w}x${r.h} (${(r.w * r.h / 1e6).toFixed(1)} million pixels), quality ${process.env.Q || 'default'}`);
  console.log(`pieces on the board: ${r.pieces}; each frame: ${Math.round(r.calls)} drawing commands, ${(r.tris / 1e6).toFixed(1)} million triangles`);
  await page.shot('speed-' + (process.env.Q || 'default'));
  console.log('measured in ' + ['the first', 'the second', 'the last'][await page.eval('window.__solgrave.age')] + ' Dusk, with the game held still between two moves');
  if (r.fps < 30) throw new Error('too slow: ' + r.fps.toFixed(1) + ' frames a second');
  console.log('frames a second: ' + r.fps.toFixed(1) + '  (the test browser cannot go above 60)');
};
