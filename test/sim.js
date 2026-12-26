/* Plays whole games with four computer houses and checks the rules hold together.
   Run: node test/sim.js [games] */
require('../js/engine.js');
require('../js/ai.js');
const { Game, AI, PROVINCES, PROV, TRACKS } = globalThis.SG;

function check(game, where) {
  for (const p of PROVINCES) {
    const us = game.unitsAt(p.id);
    if (us.length > p.cap) throw new Error(where + ': over capacity in ' + p.id);
    if (game.prov[p.id].gone && us.length) throw new Error(where + ': units in a swallowed province');
    if (new Set(us.map(u => u.slot)).size !== us.length) throw new Error(where + ': two units share a slot in ' + p.id);
  }
  for (const h of game.houses) {
    if (h.flame < 0) throw new Error(where + ': negative Flame');
    if (game.boardCount(h) > game.hostCap(h)) throw new Error(where + ': ' + h.id + ' over Host cap');
    if (h.light < 0 || !Number.isFinite(h.light)) throw new Error(where + ': bad Light');
  }
}

function play(seed) {
  const g = new Game({ seed });
  const stats = { raids: 0, contested: 0, ties: 0, actions: 0 };
  for (let a = 0; a < 3; a++) {
    g.startAge();
    if (g.packs.some(p => p.length !== 6)) throw new Error('bad deal');
    for (let r = 0; r < 5; r++) {
      const picks = g.houses.map((h, i) => AI.draft(g, i, g.packs[i]));
      picks.forEach((id, i) => g.draftPick(i, id));
      g.rotatePacks();
    }
    g.endDraft();
    if (g.houses.some(h => h.hand.length !== 5)) throw new Error('bad draft');
    let guard = 0;
    while (true) {
      const h = g.houses[g.turn];
      if (!h.passed) {
        if (++guard > 2000) throw new Error('action phase did not end');
        const act = g.canAct(h) ? AI.action(g, h.idx) : { type: 'pass' };
        stats.actions++;
        if (act.type === 'muster') g.muster(h.idx, act.unit, act.prov);
        else if (act.type === 'march') g.march(h.idx, act.units, act.to);
        else if (act.type === 'rite') g.playRite(h.idx, act.card, act.prov);
        else if (act.type === 'vow') g.commitVow(h.idx, act.card);
        else if (act.type === 'raid') {
          const setup = g.battleSetup(act.prov, h.idx);
          const picks = {};
          if (setup.sides.length > 1) setup.sides.forEach(s => (picks[s.h] = AI.clash(g, s.h, setup)));
          const res = g.resolveBattle(setup, picks);
          stats.raids++; if (setup.sides.length > 1) stats.contested++; if (res.tie) stats.ties++;
          if (res.pendingTrack != null) g.raiseTrack(res.pendingTrack, AI.track(g, res.pendingTrack));
        } else g.pass(h.idx);
        check(g, 'age ' + a + ' ' + act.type);
      }
      if (!g.advance()) break;
    }
    const track = v => { if (v.ok) { const t = AI.track(g, v.h); if (t) g.raiseTrack(v.h, t); } };
    g.scoreVows('hold').forEach(track);
    g.swallow();
    g.scoreVows('ash').forEach(track);
    g.releasePyre();
    if (g.allUnits().some(u => u.loc === 'pyre')) throw new Error('pyre not emptied');
    g.endAge();
    check(g, 'end of age ' + a);
  }
  const scores = g.finalScores();
  if (PROVINCES.filter(p => g.prov[p.id].gone).length !== 3) throw new Error('three provinces should be gone');
  return { scores, stats, g };
}

const N = +process.argv[2] || 500;
const wins = [0, 0, 0, 0], total = [0, 0, 0, 0];
const agg = { raids: 0, contested: 0, ties: 0, actions: 0 };
let lo = Infinity, hi = -Infinity;
for (let s = 1; s <= N; s++) {
  const { scores, stats, g } = play(s * 7919);
  wins[scores[0].h]++;
  scores.forEach(x => { total[x.h] += x.total; lo = Math.min(lo, x.total); hi = Math.max(hi, x.total); });
  for (const k in agg) agg[k] += stats[k];
  // same seed must give the same game
  if (s <= 5) {
    const again = play(s * 7919).scores.map(x => x.total).join();
    if (again !== scores.map(x => x.total).join()) throw new Error('not deterministic');
  }
}
console.log(N + ' games completed with no rule violations.');
globalThis.SG.HOUSES.forEach((h, i) =>
  console.log(h.short.padEnd(7), 'wins', String(wins[i]).padStart(4), ' avg Light', (total[i] / N).toFixed(1)));
console.log('score range', lo, '–', hi);
console.log('per game: actions', (agg.actions / N).toFixed(1), ' raids', (agg.raids / N).toFixed(1),
  ' contested', (agg.contested / N).toFixed(1), ' ties', (agg.ties / N).toFixed(2));
