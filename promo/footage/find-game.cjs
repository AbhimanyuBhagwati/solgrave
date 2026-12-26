/* Solgrave footage — finds a seed for the clips of the game with its panels (game-turn, game-raid, game-nightfall).
   It plays the first Dusk in Node with the game's own rules and computer brain (js/engine.js, js/ai.js, loaded unchanged),
   in the same order js/ui.js calls them, with the human house following the plan the clips are filmed with:
     move 1  muster the Champion in P            (before the clip game-turn)
     move 2  muster a Blade in P                 (game-turn)
     move 3  march both from P to Q              (game-turn)
     move 4  play the Rite that summons a creature, into Q   (game-turn)
     move 5  raid Q                              (game-raid)
     then    swear any Vow in hand, and pass     (game-nightfall starts when the last house passes)
   It prints the seeds where every step is allowed, the computer houses' moves in between are short, the human wins
   the raid against someone, and pieces stand on the doomed province at Nightfall.
   Run: node promo/footage/find-game.cjs [last-seed] [house 0-3, or -1 for all] */
const path = require('path');
require(path.join(__dirname, '../../js/engine.js'));
require(path.join(__dirname, '../../js/ai.js'));
const { Game, AI, PROVINCES, PROV, adjacent } = globalThis.SG;

function play(seed, ME, P, Q, opt = {}) {
  const game = new Game({ human: ME, seed });
  game.startAge();
  const me = game.houses[ME];
  const picks = [];
  // ----- the draft, as js/ui.js draftPhase does it: the computer houses choose first, then the human
  for (let r = 0; r < 5; r++) {
    const aiPicks = game.houses.map((h, i) => (i === ME ? null : AI.draft(game, i, game.packs[i])));
    const pack = game.packs[ME], have = t => me.hand.filter(c => c.type === t).length;
    const budget = 6 - 2 - 1 - game.marchCost(me);
    const score = c => c.effect === 'eidolon' ? (me.hand.some(x => x.effect === 'eidolon') || c.cost > budget ? -5 : 100 - c.cost)
      : c.type === 'clash' ? (have('clash') >= 3 ? 5 : 40) + c.power - (c.effect ? 1.5 : 0)
      : c.type === 'vow' ? (c.kind === 'hold' && c.prov === Q && !have('vow') ? 30 : 2)
      : 1;
    const pick = pack.slice().sort((a, b) => score(b) - score(a))[0];
    picks.push(pick.name);
    game.houses.forEach((h, i) => { if (i !== ME) game.draftPick(i, aiPicks[i]); });
    game.draftPick(ME, pick.id);
    game.rotatePacks();
  }
  game.endDraft();
  const eid = me.hand.find(c => c.effect === 'eidolon');
  if (!eid) return { fail: 'no creature card' };

  // ----- the moves
  const log = [];            // every move, in order: { h, type, ..., sec }
  let myMove = 0, fail = null, raid = null;
  const doRaid = (h, prov) => {
    const setup = game.battleSetup(prov, h.idx);
    if (setup.sides.length === 1) { const res = game.resolveBattle(setup, {}); if (res.pendingTrack != null) track(res.pendingTrack); return { sec: 0.7, sides: 1 }; }
    const mine = setup.sides.some(s => s.h === ME);
    const cp = {};
    for (const s of setup.sides) if (!(s.h === ME)) cp[s.h] = AI.clash(game, s.h, setup);
    let card = null;
    if (mine) {
      // the human commits the weakest plain Clash card that wins against what the others lay down (they chose already), else the strongest
      const foes = setup.sides.filter(s => s.h !== ME).map(s => s.base + (cp[s.h] ? game.houses[s.h].hand.find(c => c.id === cp[s.h]).power : 0));
      const my = setup.sides.find(s => s.h === ME), cl = me.hand.filter(c => c.type === 'clash').sort((a, b) => a.power - b.power);
      card = cl.find(c => my.base + c.power > Math.max(...foes)) || cl[cl.length - 1] || null;
      cp[ME] = card ? card.id : null;
    }
    const n = setup.sides.length, laid = setup.sides.filter(s => cp[s.h]).length;
    const res = game.resolveBattle(setup, cp);
    if (res.pendingTrack != null) track(res.pendingTrack);
    return { sec: 1 + 0.26 * laid + 0.5 + 0.42 * laid + 0.9 + 2.4 + 1.1 + (mine ? 2.5 : 2.6) + 0.8, sides: n, mine, winner: res.winner, card: card && card.name, cardId: card && card.id,
      totals: res.sides.map(s => game.houses[s.h].short + ' ' + s.total).join(' · '), lost: res.destroyed.length, reward: res.rewardTrack, pendingTrack: res.pendingTrack,
      sideHouses: res.sides.map(s => s.h), aiCards: Object.keys(cp).filter(k => +k !== ME && cp[k]).length };
  };
  const track = hIdx => { const t = hIdx === ME ? 'renown' : AI.track(game, hIdx); if (t) game.raiseTrack(hIdx, t); };
  const perform = (h, act) => {
    const e = { h: h.idx, type: act.type };
    if (act.type === 'muster') { const r = game.muster(h.idx, act.unit, act.prov); e.prov = act.prov; e.unit = r.unit.kind; e.sec = 0.62; }
    else if (act.type === 'march') { const r = game.march(h.idx, act.units, act.to); e.from = r.from; e.to = r.to; e.n = r.units.length; e.sec = 0.9; }
    else if (act.type === 'rite') { const card = h.hand.find(c => c.id === act.card); const r = game.playRite(h.idx, act.card, act.prov); e.card = card.name; e.prov = act.prov; e.sec = (h.idx === ME ? 0 : 1.75) + (r.unit ? 0.7 : 0.35); }
    else if (act.type === 'vow') { const c = game.commitVow(h.idx, act.card); e.card = c.name; e.sec = 0.45; }
    else if (act.type === 'raid') { const r = doRaid(h, act.prov); Object.assign(e, r, { prov: act.prov }); if (h.idx === ME) raid = e; }
    else { game.pass(h.idx); e.sec = 0.35; e.forced = !!act.forced; }
    if (h.idx !== ME && act.type !== 'pass') e.sec += 0.65;
    if (h.idx !== ME && act.type === 'pass' && !act.forced) e.sec += 0.65;
    log.push(e);
  };
  const human = () => {
    myMove++;
    const champ = me.units.find(u => u.kind === 'champion'), blade = me.units.find(u => u.kind === 'blade' && u.loc === 'reserve');
    try {
      if (myMove === 1) { if (game.freeSlots(P) < 1) throw new Error('P is full at move 1'); return { type: 'muster', unit: champ.id, prov: P }; }
      if (myMove === 2) { if (game.freeSlots(P) < 1) throw new Error('P is full at move 2'); return { type: 'muster', unit: blade.id, prov: P }; }
      if (myMove === 3) { const us = game.unitsAt(P, ME); if (us.length !== 2) throw new Error('my pieces are not both in P'); if (game.freeSlots(Q) < 2) throw new Error('no room in Q for the march');
        if (game.prov[P].raided && opt.strict) throw new Error('P was raided'); return { type: 'march', units: us.map(u => u.id), to: Q }; }
      if (myMove === 4) { if (!game.canPlayRite(me, eid) || game.freeSlots(Q) < 1) throw new Error('cannot summon into Q'); return { type: 'rite', card: eid.id, prov: Q }; }
      if (myMove === 5) { if (!game.raidTargets(me).includes(Q)) throw new Error('cannot raid Q'); if (game.unitsAt(Q).every(u => u.owner === ME)) throw new Error('nobody to fight in Q'); return { type: 'raid', prov: Q }; }
      const vow = me.hand.find(c => c.type === 'vow');
      if (vow) return { type: 'vow', card: vow.id };
      return { type: 'pass' };
    } catch (e) { fail = e.message; return { type: 'pass' }; }
  };
  let guard = 0;
  while (guard++ < 400) {
    const h = game.houses[game.turn];
    if (!h.passed) {
      let act;
      if (!game.canAct(h)) act = { type: 'pass', forced: true };
      else if (h.human) act = human();
      else act = AI.action(game, h.idx);
      try { perform(h, act); } catch (e) { if (h.human) { fail = fail || 'not allowed: ' + e.message; game.pass(h.idx); } else game.pass(h.idx); }
      if (fail) return { fail };
    }
    if (!game.advance()) break;
  }
  if (!raid) return { fail: 'no raid' };
  // ----- what the clips would hold
  const idx = n => { let k = 0; for (let i = 0; i < log.length; i++) if (log[i].h === ME && ++k === n) return i; return -1; };
  const i2 = idx(2), i4 = idx(4), i5 = idx(5);
  const between = log.slice(i2 + 1, i4).filter(e => e.h !== ME);
  const turnSec = between.reduce((s, e) => s + e.sec, 0);
  const afterPass = log.slice(log.findIndex(e => e.h === ME && e.type === 'pass') + 1);
  const doomed = game.doomed, onDoomed = game.unitsAt(doomed);
  const hold = game.scoreVows('hold');
  return { seed, ME, P, Q, picks, eid: eid.name, first: log[0].h, doomed, onDoomed: onDoomed.map(u => game.houses[u.owner].short + ' ' + u.kind + (u.kind === 'eidolon' ? ' (' + u.name + ')' : '')),
    turnSec: +turnSec.toFixed(1), between: between.map(e => game.houses[e.h].short + ':' + e.type + (e.card ? '(' + e.card + ')' : '') + (e.prov ? '@' + e.prov : e.to ? '>' + e.to : '') + (e.sides > 1 ? '!' : '')),
    busy: between.some(e => e.type === 'raid' && e.sides > 1), raid, gapToRaid: log.slice(i4 + 1, i5).filter(e => e.h !== ME).map(e => game.houses[e.h].short + ':' + e.type + (e.sides > 1 ? '!' : '') + (e.prov ? '@' + e.prov : '')),
    afterPass: afterPass.map(e => game.houses[e.h].short + ':' + e.type + (e.sides > 1 ? '!' : '') + (e.prov ? '@' + e.prov : '')), afterPassSec: +afterPass.reduce((s, e) => s + e.sec, 0).toFixed(1),
    vows: hold.map(v => game.houses[v.h].short + ' ' + v.card.name + (v.ok ? ' kept' : ' broken')), light: game.houses.map(h => h.short + ' ' + h.light), moves: log.length, log };
}

if (require.main === module) {
  const last = +process.argv[2] || 200, only = process.argv[3] != null ? +process.argv[3] : -1;
  const found = [];
  for (let seed = 1; seed <= last; seed++) for (let ME = 0; ME < 4; ME++) {
    if (only >= 0 && ME !== only) continue;
    for (const p of PROVINCES) for (const Q of adjacent(p.id)) {
      const r = play(seed, ME, p.id, Q);
      if (r.fail) continue;
      if (r.busy || r.turnSec > 13) continue;                          // the computer houses' moves inside game-turn must be short
      if (r.raid.winner !== ME || !r.raid.card) continue;              // the human wins, with a Clash card on the table
      if (r.raid.sides > 3) continue;
      if (!r.onDoomed.length) continue;                                // something stands on the doomed province at Nightfall
      if (r.gapToRaid.some(x => x.includes('!'))) continue;            // no other fight between the summoning and the raid
      found.push(r);
    }
  }
  found.sort((a, b) => a.turnSec - b.turnSec);
  for (const r of found.slice(0, 40)) console.log(`seed ${r.seed} house ${r.ME} ${r.P}>${r.Q} first ${r.first} | ${r.eid} | turn ${r.turnSec}s [${r.between.join(' ')}] | to raid [${r.gapToRaid.join(' ')}] | raid ${r.raid.totals} card ${r.raid.card} foes' cards ${r.raid.aiCards} ${r.raid.reward || 'track choice'} | doomed ${r.doomed}: ${r.onDoomed.join(', ')} | after my pass ${r.afterPassSec}s (${r.afterPass.length} moves) | vows ${r.vows.join(', ')}`);
  console.log(found.length + ' found');
}
module.exports = { play };
