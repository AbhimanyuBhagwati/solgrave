// Checks that the map can be moved with the mouse and keys the way the rules page says:
// drag to move, scroll to zoom, right-drag (or Shift-drag) to turn, H to come back, clicks reach provinces and pieces.
// Usage: node tools/drive.mjs test/controls.mjs test/shots
const BASE = process.env.URL || 'http://127.0.0.1:8770';
export default async page => {
  const fails = [];
  const ok = (name, pass, detail) => { console.log((pass ? 'ok   ' : 'FAIL ') + name + (detail ? '  (' + detail + ')' : '')); if (!pass) fails.push(name); };
  const view = () => page.eval(`(() => { const g = World.view.goal; return { x: g.x, z: g.z, dist: g.dist, yaw: g.yaw }; })()`);
  const mouse = (type, x, y, extra = {}) => page.send('Input.dispatchMouseEvent', { type, x, y, button: 'none', ...extra });
  const drag = async (x0, y0, x1, y1, button = 'left', modifiers = 0) => {
    await mouse('mouseMoved', x0, y0, { modifiers });
    await mouse('mousePressed', x0, y0, { button, buttons: button === 'right' ? 2 : 1, clickCount: 1, modifiers });
    for (let i = 1; i <= 8; i++) { await mouse('mouseMoved', x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * i / 8, { button, buttons: button === 'right' ? 2 : 1, modifiers }); await page.wait(16); }
    await mouse('mouseReleased', x1, y1, { button, clickCount: 1, modifiers });
    await page.wait(120);
  };

  // ----- the world on its own -----
  await page.goto(BASE + '/world.html?pieces=14');
  await page.until('window.__worldReady === true || !!window.__worldError', 30000);
  await page.eval('World.modelsLoaded.then(n => n)');
  await page.eval(`World.playView(true); window.__got = []; World.on('prov', id => __got.push('prov:' + id)); World.on('unit', id => __got.push('unit:' + id)); World.on('hover', (p, u) => { window.__hover = [p, u]; }); 1`);
  await page.wait(400);
  let a = await view();
  await mouse('mouseWheel', 720, 450, { deltaX: 0, deltaY: -240 });
  await page.wait(200);
  let b = await view();
  ok('scrolling up zooms in', b.dist < a.dist - 1, a.dist.toFixed(0) + ' -> ' + b.dist.toFixed(0));
  await mouse('mouseWheel', 720, 450, { deltaX: 0, deltaY: 480 });
  await page.wait(200);
  a = await view();
  ok('scrolling down zooms out', a.dist > b.dist + 1, b.dist.toFixed(0) + ' -> ' + a.dist.toFixed(0));
  await page.eval('World.playView(true); 1'); await page.wait(200);
  a = await view();
  await drag(720, 450, 560, 380);
  b = await view();
  ok('dragging moves the map', Math.hypot(b.x - a.x, b.z - a.z) > 3 && Math.abs(b.yaw - a.yaw) < 1e-6, 'moved ' + Math.hypot(b.x - a.x, b.z - a.z).toFixed(1));
  ok('a drag is not taken for a click', (await page.eval('__got.length')) === 0);
  a = b;
  await drag(720, 450, 600, 450, 'right');
  b = await view();
  ok('right-dragging turns the view', Math.abs(b.yaw - a.yaw) > 0.2, 'turned ' + (b.yaw - a.yaw).toFixed(2));
  a = b;
  await drag(720, 450, 820, 450, 'left', 8);          // 8 = Shift
  b = await view();
  ok('Shift-dragging turns the view', Math.abs(b.yaw - a.yaw) > 0.2, 'turned ' + (b.yaw - a.yaw).toFixed(2));
  await page.eval('World.playView(true); 1'); await page.wait(300);
  for (const id of ['sunwell', 'glasswaste', 'cinderreach', 'orchards', 'hollowmere', 'spires', 'saltgrave']) {
    const p = await page.eval(`World.provScreen('${id}')`);
    await page.eval('__got.length = 0; 1');
    await page.click(p[0], p[1]);
    await page.wait(60);
    const got = await page.eval('__got.join(",")');
    // a piece standing in front of the middle counts, when it is one of that province's own
    const viaPiece = got.startsWith('unit:') && (await page.eval(`DEV.game.allUnits().find(u => u.id === '${got.slice(5)}').loc`)) === id;
    ok('a click in the middle of ' + id + ' reaches it', got === 'prov:' + id || viaPiece, got || 'nothing');
  }
  const unit = await page.eval(`(() => { const u = DEV.game.allUnits().find(u => SG.PROV[u.loc]); return [u.id, u.loc].concat(World.unitScreen(u.id)); })()`);
  await page.eval('__got.length = 0; 1');
  await page.move(unit[2], unit[3]); await page.wait(80);
  const hov = await page.eval('JSON.stringify(window.__hover)');
  ok('pointing at a piece is noticed', hov === JSON.stringify([unit[1], unit[0]]), hov);
  await page.click(unit[2], unit[3]); await page.wait(60);
  ok('a click on a piece reaches that piece', (await page.eval('__got.join(",")')) === 'unit:' + unit[0], await page.eval('__got.join(",")'));

  // ----- the keys, in the game itself -----
  await page.goto(BASE + '/index.html?auto&seed=3');
  await page.until('window.__solgrave && window.World && World.built', 30000);
  await page.wait(1200);
  a = await view();
  await page.key('ArrowRight'); await page.wait(150);
  b = await view();
  ok('the arrow keys move the map', Math.hypot(b.x - a.x, b.z - a.z) > 2);
  await page.key('='); await page.wait(150);
  ok('+ zooms in', (await view()).dist < b.dist - 1);
  await page.key('h'); await page.wait(150);
  const c = await view();
  ok('H brings the whole board back', Math.abs(c.x) < 0.01 && Math.abs(c.yaw) < 0.01);
  if (fails.length) throw new Error(fails.length + ' control check(s) failed: ' + fails.join('; '));
  console.log('all control checks passed');
};
