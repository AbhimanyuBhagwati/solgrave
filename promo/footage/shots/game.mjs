// Solgrave footage — the real game with its panels (index.html), played by real clicks on the page.
// One game is used for all of these clips: seed 1, the player is House Vael, and the player's moves are the same every time
// (the computer houses then answer the same way every time, so each clip can start at its own moment of that one game).
// promo/footage/find-game.cjs is how that game was found: it plays the first Dusk in Node with the game's own rules.
const G1 = 'Group 1: the game with its panels, played by clicks';
const G2 = 'Group 2: the game with its panels';
export const SEED = 1, ME = 0;
export const URL = `index.html?app=1&seed=${SEED}&house=${ME}`;
const REAL = 'A real game (seed 1, the player is House Vael), every move of the player made by a real click on the page at a person\'s pace; the three computer houses play their own moves. ' +
  'The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent).';
// the cards the player keeps in the draft, in order (what the rest of the plan needs)
const DRAFT = ['False Retreat', 'Cinder Hound', 'Skirmish', 'Vow of Ash', 'Vow of Ash'];

// what the game is waiting for (the same test the game's own test/browser-human.mjs uses)
export const STATE = `(() => {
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
const is = s => `(st => st.s === 'error' || st.s === '${s}')(${STATE})`;
async function wait(t, s, max = 90) {
  await t.until(is(s), max);
  const e = await t.eval(`window.__solgraveError || null`);
  if (e) throw new Error('the game stopped: ' + e);
}
const myTurn = (t, max) => wait(t, 'turn', max);
const cardId = (t, where, name) => t.eval(`(() => { const g = window.__solgrave, c = (${where}).find(c => c.name === ${JSON.stringify(name)}); return c ? c.id : null; })()`);

// ----- the player's moves, each made the way a person makes it -----
export async function title(t) {                 // choose the house, press Begin
  await t.clickSel(`.t-house:nth-child(${ME + 1})`, 'House Vael');
  await t.run(0.5);
  await t.clickSel('#tBegin', 'Begin');
}
export async function draftPick(t, r, o = {}) {   // keep the planned card from pack r
  await t.until(`(st => st.s === 'error' || (st.s === 'draft' && st.n === ${r}))(${STATE})`, 40);
  await t.run(o.look != null ? o.look : 1.1);                                            // the cards fly in
  const id = await cardId(t, `g.packs[${ME}]`, DRAFT[r]);
  if (!id) throw new Error(`the draft is not the planned one: no ${DRAFT[r]} in pack ${r + 1}`);
  await t.clickSel(`.d-pack .card[data-id="${id}"]`, 'keep ' + DRAFT[r], o);
}
export async function draft(t) { for (let r = 0; r < 5; r++) await draftPick(t, r); }
export async function muster(t, kind, prov) {
  await t.clickSel(`#reserve .res-chip.${kind}`, 'reserve: ' + kind);
  await t.run(0.3);
  await t.clickProv(prov);
}
export async function march(t, from, to) {
  await t.clickSel('#actMarch', 'March');
  await t.run(0.25);
  await t.clickProv(from);
  await t.run(0.35);
  await t.clickProv(to);
}
export async function playCard(t, name, prov) {
  const id = await cardId(t, `g.houses[${ME}].hand`, name);
  if (!id) throw new Error('not in the hand: ' + name);
  await t.clickSel(`#hand .card[data-id="${id}"]`, 'card: ' + name);
  if (prov) { await t.run(0.35); await t.clickProv(prov); }
}
export async function raid(t, prov) {
  await t.clickSel('#actRaid', 'Raid');
  await t.run(0.3);
  await t.clickProv(prov);
}
export async function pass(t) {
  await t.clickSel('#actPass', 'Pass');
  await t.run(0.3);
  if (await t.eval(`document.querySelector('#actPass').classList.contains('armed')`)) await t.clickSel('#actPass', 'Pass (again, to confirm)');
}
// the game's own log, to compare with the plan
export const gameLog = t => t.eval(`[...document.querySelectorAll('#log > *')].map(e => e.textContent)`);
async function report(t) { if (t.mode === 'preview') console.log(t.name + ' — the game\'s log:\n  ' + (await gameLog(t)).join('\n  ')); }

// the player's moves of the first Dusk, in order; play(t, n) makes the first n of them, each when the player's turn comes
// (after the seventh the player has no Flame and nothing left to do, and the game withdraws the house by itself)
const MOVES = [
  t => muster(t, 'champion', 'sunwell'),
  t => muster(t, 'blade', 'sunwell'),
  t => march(t, 'sunwell', 'cinderreach'),
  t => playCard(t, 'Cinder Hound', 'cinderreach'),
  async t => { await raid(t, 'cinderreach'); await wait(t, 'pick'); await t.run(0.5); await t.clickSel(`.b-picks .card[data-id="${await cardId(t, `g.houses[${ME}].hand`, 'Skirmish')}"]`, 'commit Skirmish'); await wait(t, 'continue'); await t.run(0.5); await t.clickSel('.b-foot .btn', 'Continue'); },
  t => playCard(t, 'Vow of Ash'),
  t => playCard(t, 'Vow of Ash'),
];
async function play(t, n) {
  await title(t);
  await draft(t);
  for (let k = 0; k < n; k++) { await myTurn(t); await t.run(0.6); await MOVES[k](t); }
}

// ----- a whole game in which the game's own computer brain says what the player does, and the tool clicks it -----
// (the same idea as the game's test/browser-human.mjs; the brain is asked once per decision, as the game itself would ask it)
const HOOK = `(() => { const g = window.__solgrave; if (g && !g.__capHook) { const f = g.battleSetup.bind(g); g.battleSetup = (p, r) => (window.__setup = f(p, r)); g.__capHook = true; } return 1; })()`;
const TRACKSUM = `(() => { const k = window.__solgrave.houses[${ME}].tracks; return k.flame + k.renown + k.host; })()`;
export async function brainStep(t, st) {
  if (st.s === 'draft') {
    await t.run(1.15);                                                    // the cards finish flying in
    const id = await t.eval(`SG.AI.draft(window.__solgrave, ${ME}, window.__solgrave.packs[${ME}])`);
    await t.clickSel(`.d-pack .card[data-id="${id}"]`, 'keep a card');
    await t.until(`(st => st.s !== 'draft' || st.n !== ${st.n})(${STATE})`, 20);
  } else if (st.s === 'turn') {
    await t.until(`World.settled()`, 8).catch(() => {});
    await t.run(0.7);                                                     // the camera comes back from wherever it was
    const act = await t.eval(`(() => { const g = window.__solgrave, h = g.houses[${ME}], a = g.canAct(h) ? SG.AI.action(g, h.idx) : { type: 'pass' };
      if (a.type === 'muster') a.kind = h.units.find(u => u.id === a.unit).kind;
      if (a.type === 'march') { a.from = h.units.find(u => u.id === a.units[0]).loc; a.stay = g.unitsAt(a.from, h.idx).map(u => u.id).filter(id => !a.units.includes(id)); }
      if (a.type === 'rite') a.eidolon = h.hand.find(c => c.id === a.card).effect === 'eidolon';
      return a; })()`);
    if (act.type === 'vow') await t.clickSel(`#hand .card[data-id="${act.card}"]`, 'a Vow');
    else if (act.type === 'rite') { await t.clickSel(`#hand .card[data-id="${act.card}"]`, 'a Rite'); if (act.eidolon) { await t.run(0.25); await t.clickProv(act.prov); } }
    else if (act.type === 'muster') { await t.clickSel(`#reserve .res-chip.${act.kind}`, 'reserve: ' + act.kind); await t.run(0.25); await t.clickProv(act.prov); }
    else if (act.type === 'march') {
      await t.clickSel('#actMarch', 'March'); await t.run(0.2); await t.clickProv(act.from); await t.run(0.25);
      for (const id of act.stay) { await t.clickUnit(id); await t.run(0.12); }           // a piece clicked stays behind
      await t.clickProv(act.to);
    }
    else if (act.type === 'raid') { await t.clickSel('#actRaid', 'Raid'); await t.run(0.25); await t.clickProv(act.prov); }
    else await pass(t);
    await t.until(`(st => st.s !== 'turn')(${STATE})`, 15);
  } else if (st.s === 'pick') {
    await t.run(0.9);
    const id = await t.eval(`SG.AI.clash(window.__solgrave, ${ME}, window.__setup)`);
    await t.clickSel(id ? `.b-picks .card[data-id="${id}"]` : '.b-picks .btn', id ? 'commit a Clash card' : 'commit no card');
    await t.until(`(st => st.s !== 'pick')(${STATE})`, 15);
  } else if (st.s === 'continue') {
    if (await t.eval(`!!document.querySelector('#overlay .b-name em')`)) { await t.run(0.4); await t.clickSel('.b-foot .btn', 'Continue'); }
    await t.until(`(st => st.s !== 'continue')(${STATE})`, 15);          // a fight between other houses closes by itself
  } else if (st.s === 'track') {
    const k = await t.eval(`SG.AI.track(window.__solgrave, ${ME})`), before = await t.eval(TRACKSUM);
    await t.run(0.5);
    await t.clickSel(`.tp-btn:nth-child(${['flame', 'renown', 'host'].indexOf(k) + 1})`, 'raise ' + k);
    await t.until(`${TRACKSUM} > ${before}`, 15);
    await t.run(0.3);
  } else if (st.s === 'ledger') {
    await t.run(0.5);
    await t.clickSel('.ledger .btn', 'Onward');
    await t.until(`!document.querySelector('.ledger')`, 15);
  }
}
// play until stop(st) says so (before acting on that state), or to the last screen
export async function brainGame(t, stop) {
  let idle = 0;
  for (let step = 0; step < 20000; step++) {
    await t.eval(HOOK);
    const st = await t.eval(STATE);
    if (st.s === 'error') throw new Error('the game stopped: ' + st.e);
    if (st.s === 'done' || (stop && await stop(st))) return st;
    if (st.s === 'wait') { if (++idle > 4000) throw new Error('the game is stuck'); await t.frames(t.recording ? 1 : 6); continue; }
    idle = 0;
    await brainStep(t, st);
  }
  throw new Error('the game did not end');
}

export default {
  'game-turn': {
    order: 120, group: G1, seconds: 27, still: 12,
    url: URL,
    about: 'Three moves of the player in the first Dusk, with the computer houses\' moves in between. (1) Muster: the player clicks a Blade in the reserve, then the Sunwell, and the Blade arrives beside the Champion in a shaft of light. ' +
      '(2) March: the March button, the Sunwell, then Cinderreach, and both pieces leap there. (3) A Rite: the Cinder Hound card in the hand, then Cinderreach, and the creature arrives.',
    caveat: REAL,
    async run(t) {
      await play(t, 1);
      await myTurn(t);
      await t.begin();
      await t.run(1.2);
      await t.mark('move 1: muster a Blade');
      await muster(t, 'blade', 'sunwell');
      await myTurn(t); await t.run(0.7);
      await t.mark('move 2: march');
      await march(t, 'sunwell', 'cinderreach');
      await myTurn(t); await t.run(0.7);
      await t.mark('move 3: the Rite that summons the Cinder Hound');
      await playCard(t, 'Cinder Hound', 'cinderreach');
      await t.run(2.6);
      await report(t);
    },
  },
  'game-raid': {
    order: 121, group: G1, seconds: 17, still: 9.5,
    url: URL,
    about: 'A raid from the click that declares it to its result: the player clicks Raid, then Cinderreach; the horn, the camera goes down to the province and the sheet lays out both sides; the player commits a Clash card face down; ' +
      'the cards turn, the totals count up, the pieces charge and trade three blows, the losers are struck down, the result is written and the player clicks Continue.',
    caveat: REAL,
    async run(t) {
      await play(t, 4);
      await myTurn(t);
      await t.begin();
      await t.run(1.0);
      await t.mark('the raid is declared');
      await raid(t, 'cinderreach');
      await wait(t, 'pick');
      await t.run(1.3);
      await t.clickSel(`.b-picks .card[data-id="${await cardId(t, `g.houses[${ME}].hand`, 'Skirmish')}"]`, 'commit Skirmish, face down');
      await wait(t, 'continue');
      await t.mark('the result');
      await t.run(2.6);
      await t.clickSel('.b-foot .btn', 'Continue');
      await t.run(0.25);
      await t.moveTo(1010, 560, 0.9);                        // off the hand of cards, back over the land
      await t.run(1.6);
      await report(t);
    },
  },
  'game-nightfall': {
    order: 122, group: G1, seconds: 18, still: 7,
    url: URL,
    about: 'Nightfall of the first Dusk, from the moment the last house passes: the Nightfall banner, the camera goes to the doomed province, the Umbra swallows it with the piece standing on it, then the Night\'s Ledger (vows, pieces taken, the Pyre, Light gained), and the player clicks Onward.',
    caveat: REAL,
    async run(t) {
      await play(t, 7);
      await t.until(`window.__solgraveError || window.__solgrave.houses.every(h => h.passed)`, 120);
      await t.begin();
      await wait(t, 'ledger', 40);
      await t.mark('the ledger');
      await t.run(3.2);
      await t.clickSel('.ledger .btn', 'Onward');
      await t.run(2.6);
      await report(t);
    },
  },
  'game-title': {
    order: 123, group: G2, seconds: 11, still: 1.2,
    url: `index.html?app=1&seed=${SEED}`,
    about: 'The title screen: SOLGRAVE over the dying sun and the island, and the four houses with their Champions. The pointer passes over the houses, picks House Thorne, then House Vael, and presses Begin; the title lifts and the First Dusk is announced.',
    caveat: REAL.replace('A real game (seed 1, the player is House Vael), every move of the player made by a real click on the page at a person\'s pace; the three computer houses play their own moves. ', 'The real title screen, with real clicks at a person\'s pace. '),
    async run(t) {
      await t.until(`document.querySelectorAll('.th-fig.in').length === 4`, 40);
      await t.place(1760, 420); await t.run(2.5);
      await t.begin();
      await t.run(1.5);
      await t.moveSel('.t-house:nth-child(4)', { dy: -0.12 }); await t.run(0.5);
      await t.moveSel('.t-house:nth-child(3)', { dy: -0.1 }); await t.run(0.35);
      await t.click('House Thorne'); await t.run(0.9);
      await t.moveSel('.t-house:nth-child(2)', { dy: -0.12 }); await t.run(0.45);
      await t.clickSel('.t-house:nth-child(1)', 'House Vael', { dy: -0.1 });
      await t.run(1.3);
      await t.clickSel('#tBegin', 'Begin');
      await t.run(2.6);
    },
  },
  'game-draft': {
    order: 124, group: G2, seconds: 20, still: 2.4,
    url: URL,
    about: 'The draft of the first Dusk: five times a pack of cards is dealt and the player keeps one (False Retreat, Cinder Hound, Skirmish, Vow of Ash, Vow of Ash) while the rest pass on; then the land comes back and the first computer house plays a Rite.',
    caveat: REAL,
    async run(t) {
      await title(t);
      await t.until(`document.querySelector('#banner').classList.contains('out')`, 30);        // the First Dusk banner is leaving
      await t.begin();
      for (let r = 0; r < 5; r++) await draftPick(t, r, { look: r ? 1.25 : 1.7 });
      await t.until(`!document.querySelector('#overlay').classList.contains('draft')`, 10);
      await t.moveTo(1040, 600, 0.9);
      await t.run(2.6);
      await report(t);
    },
  },
  'game-end': {
    order: 125, group: G2, seconds: 13, still: 9,
    url: `index.html?app=1&seed=7&house=${ME}`,
    about: 'The end of a whole game: the last Night\'s Ledger, the click on "See who holds the Light", one last "Raise a track" choice, and the last screen, "House Vael holds the last Light", with every house\'s final Light (Vael, the player, 73; Morrow 57; Ilex 50; Thorne 36) and sparks.',
    caveat: 'A real game played from the title to the end (seed 7, the player is House Vael): every move of the player was made by a real click on the page; what to click was chosen by the game\'s own computer brain, as in the game\'s test. Only the end is in the clip. It is another game than the one in game-turn, game-raid and game-nightfall (those are seed 1, where the player does not win), and the same game as the time-lapse game-auto. Most of the picture is dark: by then the Umbra has swallowed three provinces and the last screen dims the rest. ' +
      'The hidden browser draws no pointer: its path and clicks are in the cursor file. The sounds the game played are in the events file (the clip itself is silent).',
    async run(t) {
      await title(t);
      await brainGame(t, async st => st.s === 'ledger' && (await t.eval(`window.__solgrave.age`)) === 2);
      await t.run(1.2);
      await t.begin();
      await t.run(2.4);
      await t.clickSel('.ledger .btn', 'See who holds the Light');
      await brainGame(t);                                   // any track the player may still raise, then the last screen
      await t.mark('the last screen');
      await t.moveTo(1500, 880, 1.0);
      await t.run(7.5);
      if (t.mode === 'preview') console.log('game-end — final Light: ' + JSON.stringify(await t.eval(`window.__solgrave.finalScores().map(s => [SG.HOUSES[s.h].short, s.total])`)));
      await report(t);
    },
  },
  'game-auto': {
    order: 160, group: 'Group 3: a whole game', seconds: 27, still: 12, lapse: 10,
    url: `index.html?app=1&seed=7&house=${ME}&auto`,
    about: 'A whole game played by the computer (the "auto" address addition, seed 7), all four houses, from the First Dusk to the last screen, as a time-lapse: every picture stands for 10 frames of the game, so it runs 10 times faster than the game (the game takes about 3 minutes 43 seconds); the last seconds, on the final screen, run at the game\'s own speed. It is the same game as in game-end: House Vael holds the last Light, 73 to 57, 50 and 36.',
    caveat: 'A time-lapse of the real page: the game ran every one of its frames and one in 10 was photographed, so movement is 10 times faster and fast effects flicker; this is the only clip that is not at the game\'s own speed. In "auto" the draft has no window. The sounds in the events file are placed where they fall in the faster clip.',
    async run(t) {
      await t.begin();
      await t.until(`!!document.querySelector('#overlay .endbox') || !!window.__solgraveError`, 90);
      const e = await t.eval(`window.__solgraveError || null`); if (e) throw new Error('the game stopped: ' + e);
      await t.mark('the last screen');
      t.lapse(1);
      await t.run(4.5);
      if (t.mode === 'preview') console.log('game-auto — final Light: ' + JSON.stringify(await t.eval(`window.__solgrave.finalScores().map(s => [SG.HOUSES[s.h].short, s.total])`)), 'pictures:', t.count);
    },
  },
};
