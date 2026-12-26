// Takes pictures of the 3D world on its own (world.html), from several camera positions.
// Usage: node tools/drive.mjs test/world-shots.mjs test/shots         (SHOTS=play,overview,... to choose; AGE=0..2)
const VIEWS = {
  play: `World.playView(true)`,
  overview: `World.overview(true)`,
  title: `World.setAge(3, true); World.showLabels(false); World.titleView()`,
  well: `World.view.flyTo({ x: 0, z: 2, dist: 46, yaw: 0, pitch: null }, true)`,
  glass: `World.focus('glasswaste', 58); World.view.flyTo({}, true)`,
  cinder: `World.focus('cinderreach', 58); World.view.flyTo({}, true)`,
  orchards: `World.focus('orchards', 58); World.view.flyTo({}, true)`,
  mere: `World.focus('hollowmere', 58); World.view.flyTo({}, true)`,
  spires: `World.focus('spires', 58); World.view.flyTo({}, true)`,
  salt: `World.focus('saltgrave', 58); World.view.flyTo({}, true)`,
  low: `World.view.flyTo({ x: 6, z: 14, dist: 40, yaw: 0.5, pitch: 0.3 }, true)`,
};
export default async page => {
  const age = process.env.AGE || '0', which = (process.env.SHOTS || 'play,overview,well').split(',');
  await page.goto((process.env.URL || 'http://127.0.0.1:8770') + '/world.html?age=' + age + '&pieces=' + (process.env.PIECES || 16) + (process.env.Q ? '&q=' + process.env.Q : ''));
  try { await page.until('window.__worldReady === true || !!window.__worldError', 30000); } catch (e) { console.log('world did not become ready'); }
  const err = await page.eval('window.__worldError || ""');
  if (err) { console.log('WORLD ERROR: ' + err); return; }
  console.log('built in ' + Math.round(await page.eval('World.loadTime')) + ' ms; models loaded: ' + await page.eval('World.modelsLoaded.then(n => n)'));
  await page.wait(2500);
  for (const v of which) {
    if (!VIEWS[v]) { console.log('no such view: ' + v); continue; }
    await page.eval(VIEWS[v] + '; 1');
    await page.wait(1300);
    console.log(v + ' -> ' + await page.shot('world-' + v + (age !== '0' ? '-age' + age : '')));
  }
  console.log('frames a second: ' + Math.round(await page.eval('window.__fps || 0')));
};
