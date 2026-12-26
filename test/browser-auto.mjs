// Lets the computer play a whole game in the real page (all four houses), fast, and reports any page error.
export default async function (page) {
  await page.goto((process.env.URL || 'http://127.0.0.1:8770') + '/index.html?auto&fast&seed=' + (process.env.SEED || 42) + (process.env.Q ? '&q=' + process.env.Q : ''));
  await page.wait(1500);
  await page.shot('auto-early');
  await page.until('window.__solgraveDone || window.__solgraveError', 120000);
  const err = await page.eval('window.__solgraveError || ""');
  if (err) throw new Error('game error: ' + err);
  await page.wait(1200);
  await page.shot('auto-end');
  console.log('final:', await page.eval('JSON.stringify(window.__solgrave.finalScores().map(s=>[SG.HOUSES[s.h].short,s.total]))'));
}
