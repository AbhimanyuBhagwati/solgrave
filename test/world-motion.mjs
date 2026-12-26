// Films the world's animations as strips of pictures (world.html): a piece arriving, a march, a fight, pieces dying,
// and the Umbra swallowing a province. Usage: node tools/drive.mjs test/world-motion.mjs test/shots   (ONLY=arrive,march,fight,die,swallow)
import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';
const out = resolve(process.argv[3] || '.');
const sheet = (name, n) => { try {
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-start_number', '0', '-i', `${out}/m-${name}-%02d.png`, '-vf', `scale=480:-1,tile=4x${Math.ceil(n / 4)}`, '-frames:v', '1', `${out}/motion-${name}.png`]);
  console.log(name + ' -> ' + out + '/motion-' + name + '.png (' + n + ' frames)');
} catch (e) { console.log('no sheet for ' + name + ': ' + e.message); } };

export default async page => {
  const only = (process.env.ONLY || 'arrive,march,fight,die,swallow').split(',');
  await page.goto((process.env.URL || 'http://127.0.0.1:8765') + '/world.html?age=0&pieces=14');
  await page.until('window.__worldReady === true || !!window.__worldError', 30000);
  const err = await page.eval('window.__worldError || ""');
  if (err) { console.log('WORLD ERROR: ' + err); return; }
  await page.eval('World.modelsLoaded.then(n => n)');
  await page.wait(1500);
  const film = async (name, start, frames, gap = 130) => {
    await page.eval(start + '; 1');
    for (let i = 0; i < frames; i++) { await page.shot(`m-${name}-${String(i).padStart(2, '0')}`); await page.wait(gap); }
    sheet(name, frames);
  };
  if (only.includes('arrive')) {
    await page.eval(`World.focus('orchards', 56); World.view.flyTo({}, true); 1`);
    await page.wait(600);
    await film('arrive', `(() => { const g = DEV.game; for (const h of g.houses) { const u = h.units.find(x => x.loc === 'reserve' && x.kind === (h.idx % 2 ? 'champion' : 'blade')); if (u && g.freeSlots('orchards') > 0) g._place(u, 'orchards'); } DEV.sync(); })()`, 12, 110);
  }
  if (only.includes('march')) {
    await page.eval(`World.view.flyTo({ x: 16, z: 22, dist: 78, yaw: 0, pitch: null }, true); 1`);
    await page.wait(600);
    await film('march', `(() => { const g = DEV.game; const us = g.allUnits().filter(u => u.loc === 'orchards').slice(0, 3); for (const u of us) if (g.freeSlots('hollowmere') > 0) g._place(u, 'hollowmere'); DEV.sync(); })()`, 12, 130);
  }
  if (only.includes('fight')) {
    await page.eval(`World.focus('hollowmere', 56); World.view.flyTo({}, true); 1`);
    await page.wait(600);
    await film('fight', `World.clash('hollowmere')`, 16, 60);
  }
  if (only.includes('die')) {
    await film('die', `(() => { const g = DEV.game; g.allUnits().filter(u => u.loc === 'hollowmere').slice(0, 3).forEach(u => { u.loc = 'pyre'; }); DEV.sync(); })()`, 12, 60);
  }
  if (only.includes('swallow')) {
    await page.eval(`World.focus(DEV.game.doomed, 104); World.view.flyTo({}, true); 1`);
    await page.wait(700);
    await film('swallow', `window.__sw = World.swallow(DEV.game.doomed, () => { DEV.game.swallow(); DEV.sync(); })`, 20, 330);
  }
  console.log('frames a second: ' + Math.round(await page.eval('window.__fps || 0')));
};
