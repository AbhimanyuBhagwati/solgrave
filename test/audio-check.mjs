// Checks every sound and music file: it must load, decode, last a sensible time and not be silent.
// (A machine cannot say whether it SOUNDS good; this only proves the files play.)
// Usage: node tools/drive.mjs test/audio-check.mjs test/shots
const BASE = process.env.URL || 'http://127.0.0.1:8765';
export default async page => {
  await page.goto(BASE + '/index.html?seed=3');
  await page.until('window.FX && FX.Snd', 20000);
  await page.click(720, 300);                                 // the first click switches sound on, as for a person
  await page.until('FX.Snd.ctx && Object.keys(FX.Snd.buf).length >= 23', 30000).catch(() => {});
  const rows = await page.eval(`(() => {
    const want = ['click','hover','card','draft','muster','march','rite','vow','horn','clash','gain','track','pass','turn','nightfall','swallow','victory','defeat',
      'music-title','music-play','music-dusk3','music-battle','music-end'];
    return want.map(n => { const b = FX.Snd.buf[n]; if (!b) return [n, null];
      let peak = 0, sum = 0, cnt = 0;
      for (let c = 0; c < b.numberOfChannels; c++) { const d = b.getChannelData(c); for (let i = 0; i < d.length; i += 7) { const v = Math.abs(d[i]); if (v > peak) peak = v; sum += v * v; cnt++; } }
      return [n, +b.duration.toFixed(2), b.numberOfChannels, +peak.toFixed(3), +Math.sqrt(sum / cnt).toFixed(4)]; });
  })()`);
  const bad = [];
  for (const [n, dur, ch, peak, rms] of rows) {
    if (dur == null) { bad.push(n + ' did not load'); console.log('FAIL ' + n.padEnd(14) + 'did not load or decode'); continue; }
    const music = n.startsWith('music-'), okDur = music ? dur >= 20 : dur >= 0.05 && dur <= 12, okLevel = peak > 0.05 && peak <= 1.0001 && rms > 0.002;
    if (!okDur) bad.push(n + ' has an odd length (' + dur + ' s)');
    if (!okLevel) bad.push(n + ' is silent or clipped (peak ' + peak + ')');
    console.log((okDur && okLevel ? 'ok   ' : 'FAIL ') + n.padEnd(14) + String(dur).padStart(7) + ' s  ' + ch + ' ch  peak ' + peak + '  average level ' + rms);
  }
  console.log('sound switched on by the first click: ' + await page.eval('FX.Snd.ctx.state'));
  console.log('music playing on the title screen: ' + await page.eval('FX.Snd.curName'));
  if (bad.length) throw new Error(bad.join('; '));
  console.log('all ' + rows.length + ' sound files load, decode and are not silent');
};
