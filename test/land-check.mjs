// Checks the generated land: provinces exist, seats are clear of each other, borders and the coast, landmarks hide no seat.
import * as L from '../js/world/land.js';
const t0 = performance.now();
L.build();
const ms = performance.now() - t0;
const area = new Array(8).fill(0);
for (let k = 0; k < L.ids.length; k++) area[L.ids[k] + 1]++;
const cell = (2 * L.HALF / L.GN) ** 2;
console.log('built in ' + ms.toFixed(0) + ' ms; area per province (square units): ' + L.PROV_IDS.map((id, i) => id + ' ' + (area[i + 1] * cell).toFixed(0)).join(', '));
let bad = 0;
const all = [];
for (const id of L.PROV_IDS) {
  const i = L.PROV_IDS.indexOf(id);
  if (L.sites[id].length !== L.CAPS[id]) { console.log('FAIL seat count', id); bad++; }
  for (const s of L.sites[id]) {
    all.push({ id, ...s });
    const p = L.provAt(s.x, s.z), b = L.borderDist(s.x, s.z), e = L.edgeDist(s.x, s.z);
    if (p !== i) { console.log('FAIL seat outside its province', id, s, p); bad++; }
    if (b < L.PAD + 0.8) { console.log('FAIL seat near border', id, b.toFixed(2)); bad++; }
    if (e < L.PAD + 2) { console.log('FAIL seat near coast', id, e.toFixed(2)); bad++; }
    const hc = L.heightAt(s.x, s.z), hr = L.heightAt(s.x + L.PAD * 0.9, s.z), hl = L.heightAt(s.x, s.z - L.PAD * 0.9);
    if (Math.abs(hc - s.y) > 0.05 || Math.abs(hr - s.y) > 0.08 || Math.abs(hl - s.y) > 0.08) { console.log('FAIL seat not level', id, hc.toFixed(2), hr.toFixed(2), hl.toFixed(2), s.y.toFixed(2)); bad++; }
    if (id === 'hollowmere' && s.y < L.WATER + 0.3) { console.log('FAIL seat under water', id, s.y); bad++; }
  }
}
let minSep = 1e9;
for (let a = 0; a < all.length; a++) for (let b = a + 1; b < all.length; b++) minSep = Math.min(minSep, Math.hypot(all[a].x - all[b].x, all[a].z - all[b].z));
console.log('closest two seats: ' + minSep.toFixed(2) + ' (seat radius ' + L.PAD.toFixed(2) + ')');
if (minSep < 2 * L.PAD + 0.6) { console.log('FAIL seats too close'); bad++; }
for (const id of L.PROV_IDS.slice(1)) {
  const m = L.landmarks[id];
  console.log('landmark ' + id.padEnd(12) + ' at x ' + m.x.toFixed(1) + ', z ' + m.z.toFixed(1) + ', ground ' + m.y.toFixed(2) + ', hides ' + m.hides + ' seat(s); border ' +
    L.borderDist(m.x, m.z).toFixed(1) + ', coast ' + L.edgeDist(m.x, m.z).toFixed(1));
  if (m.hides < 0) { console.log('FAIL no room for landmark', id); bad++; }
}
let lo = 1e9, hi = -1e9;
for (let k = 0; k < L.heights.length; k++) { lo = Math.min(lo, L.heights[k]); hi = Math.max(hi, L.heights[k]); }
console.log('heights from ' + lo.toFixed(1) + ' to ' + hi.toFixed(1) + '; lake bed at hollowmere hub ' + L.heightAt(L.hubs.hollowmere.x, L.hubs.hollowmere.z).toFixed(2) + ' (water ' + L.WATER + ')');
// a small picture of the province map, to eyeball the borders
let pic = '';
for (let j = 0; j < 44; j++) { for (let i = 0; i < 100; i++) { const p = L.provAt(-62 + i * 1.24, -62 + j * 2.82); pic += p < 0 ? ' ' : '0123456'[p]; } pic += '\n'; }
console.log(pic);
console.log(bad ? 'FAIL (' + bad + ')' : 'PASS');
process.exit(bad ? 1 : 0);
