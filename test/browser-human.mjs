// Plays a whole game the way a person does: every move of the human house is made with real mouse clicks
// on the page (cards, reserve pieces, provinces and pieces in the 3D land, buttons). The computer brain only decides WHAT to click.
// Run: node tools/drive.mjs test/browser-human.mjs <shots-folder>      (the game must be served, see README)
// Env: URL (default http://127.0.0.1:8765), HOUSE (0-3, default 2), SEED (default 11), SLOW=1 for real speed,
//      MARCH=1 to make the human gather two pieces and march with one left behind (the computer brain seldom does), Q=low|med|high.
const BASE = process.env.URL || 'http://127.0.0.1:8765';
const HOUSE = +(process.env.HOUSE ?? 2);
const SEED = +(process.env.SEED ?? 11);
const FAST = process.env.SLOW ? '' : '&fast';
const QUAL = process.env.Q ? '&q=' + process.env.Q : '';
const WANT_MARCH = !!process.env.MARCH;

const STATE = `(() => {
  const o = document.querySelector('#overlay'), g = window.__solgrave;
  if (window.__solgraveError) return { s: 'error', e: window.__solgraveError };
  if (o.querySelector('.endbox')) return { s: 'done' };
  if (!g) return { s: 'wait' };
  if (o.classList.contains('draft')) return { s: o.querySelector('.d-pack:not(.done) .card.draftable') ? 'draft' : 'wait', n: g.houses.find(h => h.human).hand.length };
  if (o.classList.contains('battle')) return { s: o.querySelector('.b-picks') ? 'pick' : o.querySelector('.b-foot .btn') ? 'continue' : 'wait' };
  if (o.querySelector('.track-pick')) return { s: 'track' };
  if (o.querySelector('.ledger')) return { s: 'ledger' };
  if (o.classList.contains('show')) return { s: 'wait' };
  if (document.querySelector('#app.myturn')) return { s: 'turn' };
  return { s: 'wait' };
})()`;

// things a person would see as broken: a panel or card hanging out of the window, or panels on top of each other
const LAYOUT = `(() => {
  const bad = [], W = innerWidth, H = innerHeight;
  const box = s => { const e = document.querySelector(s); return e && e.getBoundingClientRect(); };
  for (const s of ['#top', '#houses', '#age', '.top-btns', '#left', '#right', '#prompt']) {
    const r = box(s); if (!r || !r.width) continue;
    if (r.left < -1 || r.right > W + 1 || r.top < -1 || r.bottom > H + 1) bad.push(s + ' leaves the window');
  }
  document.querySelectorAll('.house').forEach((e, i) => { if (e.scrollWidth > e.clientWidth + 1) bad.push('house plaque ' + i + ' is too narrow for its text'); });
  const hit = (a, b) => a && b && a.width && b.width && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  const pairs = [['#age', '#houses'], ['#houses', '.top-btns'], ['#left', '#right'], ['#prompt', '#left'], ['#prompt', '#right']];
  for (const [a, b] of pairs) if (hit(box(a), box(b))) bad.push(a + ' overlaps ' + b);
  const L = box('#left'), R = box('#right');
  document.querySelectorAll('#hand .card').forEach((e, i) => { const r = e.getBoundingClientRect();
    if (r.left < L.right - 1 || r.right > R.left + 1) bad.push('hand card ' + i + ' runs under a side panel'); });
  return bad;
})()`;

export default async function (page) {
  const seen = {}, counts = {}, layout = new Set();
  const shot = async (name, once = true) => { if (once && seen[name]) return; seen[name] = 1; await page.wait(350); await page.shot(name); };
  // where a province is on the screen right now; it must be in the open, not under a panel
  const clickAt = async (expr, what) => {
    const p = await page.eval(`(() => { const p = ${expr}; if (!p) return null; const e = document.elementFromPoint(p[0], p[1]); return [p[0], p[1], e ? (e.id || e.className || e.tagName) : 'nothing']; })()`);
    if (!p) throw new Error(what + ' is not on the screen');
    if (p[2] !== 'world') throw new Error(what + ' is covered by "' + p[2] + '" at ' + Math.round(p[0]) + ',' + Math.round(p[1]));
    await page.click(p[0], p[1]);
  };
  const clickProv = id => clickAt(`window.SGUI.provClient('${id}')`, 'province ' + id);
  const clickUnit = id => clickAt(`window.SGUI.unitClient('${id}')`, 'piece ' + id);
  const me = `window.__solgrave.houses.find(h => h.human).idx`;
  const settle = () => page.until(`window.World && window.World.settled()`, 8000).catch(() => {});

  await page.goto(`${BASE}/index.html?seed=${SEED}${FAST}${QUAL}`);
  await page.until(`window.World && window.World.built`, 30000);
  await page.wait(1500);
  await shot('01-title');
  await page.clickSel(`.t-house:nth-child(${HOUSE + 1})`);
  await page.wait(500);
  await shot('02-title-house-chosen');
  await page.clickSel('#tRules');
  await page.wait(900);
  await shot('03-rules');
  await page.clickSel('.rulebox .btn');
  await page.wait(600);
  const kept = await page.eval(`[...document.querySelectorAll('.t-house')].findIndex(e => e.classList.contains('on'))`);
  if (kept !== HOUSE) throw new Error('the chosen house was forgotten after closing the rules (now ' + kept + ')');
  await page.clickSel('#tBegin');

  let idle = 0, last = '';
  for (let step = 0; step < 4000; step++) {
    const st = await page.eval(STATE);
    if (st.s === 'error') throw new Error('game error: ' + st.e);
    if (st.s === 'done') break;
    if (st.s === 'wait') { if (++idle > 400) { await page.shot('stuck'); throw new Error('stuck waiting after: ' + last); } await page.wait(150); continue; }
    idle = 0; last = st.s;
    counts[st.s] = (counts[st.s] || 0) + 1;

    if (st.s === 'draft') {
      await page.wait(1100);            // let the cards finish flying in, as a person would
      await shot('04-draft');
      const id = await page.eval(`SG.AI.draft(window.__solgrave, ${me}, window.__solgrave.packs[${me}])`);
      await page.clickSel(`.d-pack .card[data-id="${id}"]`);
      await page.until(`(${STATE}).n !== ${st.n} || !document.querySelector('#overlay').classList.contains('draft')`, 15000);
      if (st.n === 2) await shot('05-draft-third-pick');
    } else if (st.s === 'turn') {
      await settle();
      await page.wait(700);             // the camera comes back from wherever it was
      await shot('06-my-turn');
      for (const b of await page.eval(LAYOUT)) layout.add(b);
      const act = await page.eval(`(() => { const g = window.__solgrave, h = g.houses[${me}];
        let a = null;
        if (${WANT_MARCH} && !window.__marched) {
          // a march that leaves a piece behind needs two of my pieces in one province and room next door; until then, gather them
          for (const o of g.marchOptions(h)) { const mine = g.unitsAt(o.from, h.idx); if (mine.length >= 2) { a = { type: 'march', units: mine.slice(1).map(u => u.id), to: o.to[0], forced: true }; break; } }
          const m = !a && g.musterOptions(h);
          if (m) { const home = m.provs.find(p => g.unitsAt(p, h.idx).length === 1) || m.provs.find(p => p !== g.doomed && g.freeSlots(p) >= 2) || m.provs[0];
            a = { type: 'muster', unit: (m.units.find(u => u.kind === 'blade') || m.units[0]).id, prov: home }; }
        }
        if (!a) a = g.canAct(h) ? SG.AI.action(g, h.idx) : { type: 'pass' };
        if (a.type === 'muster') a.kind = h.units.find(u => u.id === a.unit).kind;
        if (a.type === 'march') { a.from = h.units.find(u => u.id === a.units[0]).loc; a.stay = g.unitsAt(a.from, h.idx).map(u => u.id).filter(id => !a.units.includes(id)); }
        if (a.type === 'rite') a.eidolon = h.hand.find(c => c.id === a.card).effect === 'eidolon';
        return a; })()`);
      counts['act:' + act.type] = (counts['act:' + act.type] || 0) + 1;
      if (act.type === 'vow') {
        await page.clickSel(`#hand .card[data-id="${act.card}"]`);
      } else if (act.type === 'rite') {
        await page.clickSel(`#hand .card[data-id="${act.card}"]`);
        if (act.eidolon) { await page.wait(250); await shot('08-summon-targets'); await clickProv(act.prov); }
      } else if (act.type === 'muster') {
        await page.clickSel(`#reserve .res-chip.${act.kind}`);
        await page.wait(250);
        await shot('07-muster-targets');
        await clickProv(act.prov);
      } else if (act.type === 'march') {
        await page.clickSel('#actMarch');
        await page.wait(200);
        await clickProv(act.from);
        await page.wait(250);
        for (const id of act.stay) { await clickUnit(id); await page.wait(120); counts['piece left behind'] = (counts['piece left behind'] || 0) + 1; }
        await shot(act.stay.length ? '09-march-some-stay' : '09-march-choose');
        await clickProv(act.to);
      } else if (act.type === 'raid') {
        await page.clickSel('#actRaid');
        await page.wait(250);
        await shot('10-raid-targets');
        await clickProv(act.prov);
      } else {
        await page.clickSel('#actPass');
        await page.wait(200);
        if (await page.eval(`document.querySelector('#actPass').classList.contains('armed')`)) { await shot('11-pass-armed'); await page.clickSel('#actPass'); }
      }
      await page.until(`(${STATE}).s !== 'turn' || window.__solgraveError`, 15000).catch(async e => {
        await page.shot('stuck-' + act.type);
        throw new Error('nothing happened after my ' + act.type + ' ' + JSON.stringify(act) + ' — prompt: ' + await page.eval(`document.querySelector('#prompt').textContent`));
      });
      if (act.type === 'muster') { await settle(); await shot('07b-mustered'); }
      if (act.type === 'march') { await page.wait(500); await shot('09b-marching'); }
      if (act.forced) {
        // the pieces clicked to stay must still be there, and the rest must have gone
        const where = await page.eval(`(() => { const g = window.__solgrave; window.__marched = true; const at = id => g.allUnits().find(u => u.id === id).loc;
          return { went: ${JSON.stringify(act.units)}.map(at), stayed: ${JSON.stringify(act.stay)}.map(at) }; })()`);
        if (where.went.some(l => l !== act.to) || where.stayed.some(l => l !== act.from)) throw new Error('the march went wrong: ' + JSON.stringify({ act, where }));
        counts['march checked: ' + act.units.length + ' went, ' + act.stay.length + ' stayed'] = 1;
      }
    } else if (st.s === 'pick') {
      await page.wait(900);
      await shot('12-battle-choose-card');
      const has = await page.eval(`!!document.querySelector('.b-picks .card.pick')`);
      await page.clickSel(has ? '.b-picks .card.pick' : '.b-picks .btn');
      await page.until(`(${STATE}).s !== 'pick'`, 15000);
    } else if (st.s === 'continue') {
      // a fight the human is in waits for Continue; a fight between other houses closes by itself, so it is only watched
      const mine = await page.eval(`!!document.querySelector('#overlay .b-name em')`);
      if (mine) { await shot('13-battle-result'); await page.clickSel('.b-foot .btn'); }
      else { await shot('13b-battle-of-others'); counts.continue--; counts['fight watched'] = (counts['fight watched'] || 0) + 1; }
      await page.until(`(${STATE}).s !== 'continue'`, 15000);
    } else if (st.s === 'track') {
      await shot('14-raise-track');
      // two kept vows give two of these windows in a row, so wait for the track itself to rise
      const sum = `(() => { const t = window.__solgrave.houses[${me}].tracks; return t.flame + t.renown + t.host; })()`;
      const before = await page.eval(sum);
      await page.wait(600);
      await page.clickSel('.tp-btn:not(:disabled)');
      await page.until(`${sum} > ${before}`, 15000);
      await page.wait(300);
    } else if (st.s === 'ledger') {
      await shot('15-nightfall-ledger-' + counts.ledger, false);
      await page.clickSel('.ledger .btn');
      await page.until(`!document.querySelector('.ledger')`, 15000);
      await page.wait(300);
    }
  }
  await page.wait(1500);
  await page.shot('16-end');
  const final = await page.eval('JSON.stringify(window.__solgrave.finalScores().map(s => [SG.HOUSES[s.h].short, s.total]))');
  console.log('human-played game finished. final:', final);
  console.log('what the test did:', JSON.stringify(counts));
  console.log('frames a second at the end:', await page.eval(`new Promise(r => { const f0 = World.frames, t0 = performance.now(); setTimeout(() => r(Math.round((World.frames - f0) / (performance.now() - t0) * 1000)), 2000); })`));
  if (layout.size) throw new Error('layout problems: ' + [...layout].join('; '));
  console.log('layout: every panel and card stayed inside the window and clear of the others');
}
