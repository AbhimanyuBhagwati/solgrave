/* Solgrave footage — who wins the whole game? Plays all three Dusks in Node with the game's own rules and computer brain
   (js/engine.js, js/ai.js, unchanged), in the order js/ui.js calls them. The player's house follows the plan of the game clips
   in the first Dusk (when `scripted`) and the computer brain's advice afterwards, which is how the clip game-end is played.
   Run: node promo/footage/find-end.cjs [seed] [house] [scripted 0|1] */
const path = require('path');
require(path.join(__dirname, '../../js/engine.js'));
require(path.join(__dirname, '../../js/ai.js'));
const { Game, AI } = globalThis.SG;
const DRAFT = ['False Retreat', 'Cinder Hound', 'Skirmish', 'Vow of Ash', 'Vow of Ash'];

function whole(seed, ME, scripted) {
  const game = new Game({ human: ME, seed }), me = game.houses[ME], log = [];
  const track = h => { const t = AI.track(game, h); if (t) game.raiseTrack(h, t); };
  for (let a = 0; a < 3; a++) {
    game.startAge();
    for (let r = 0; r < 5; r++) {
      const aiPicks = game.houses.map((h, i) => (i === ME ? null : AI.draft(game, i, game.packs[i])));
      let pick;
      if (scripted && a === 0) { const c = game.packs[ME].find(c => c.name === DRAFT[r]); if (!c) throw new Error('draft differs'); pick = c.id; }
      else pick = AI.draft(game, ME, game.packs[ME]);
      game.houses.forEach((h, i) => { if (i !== ME) game.draftPick(i, aiPicks[i]); });
      game.draftPick(ME, pick);
      game.rotatePacks();
    }
    game.endDraft();
    let myMove = 0, guard = 0;
    while (guard++ < 600) {
      const h = game.houses[game.turn];
      if (!h.passed) {
        let act;
        if (!game.canAct(h)) act = { type: 'pass', forced: true };
        else if (h.idx === ME && scripted && a === 0) {
          myMove++;
          const champ = me.units.find(u => u.kind === 'champion'), blade = me.units.find(u => u.kind === 'blade' && u.loc === 'reserve'), card = n => me.hand.find(c => c.name === n);
          act = myMove === 1 ? { type: 'muster', unit: champ.id, prov: 'sunwell' } : myMove === 2 ? { type: 'muster', unit: blade.id, prov: 'sunwell' }
            : myMove === 3 ? { type: 'march', units: game.unitsAt('sunwell', ME).map(u => u.id), to: 'cinderreach' } : myMove === 4 ? { type: 'rite', card: card('Cinder Hound').id, prov: 'cinderreach' }
            : myMove === 5 ? { type: 'raid', prov: 'cinderreach', clash: 'Skirmish' } : { type: 'vow', card: card('Vow of Ash').id };
        } else act = AI.action(game, h.idx);
        if (act.type === 'muster') game.muster(h.idx, act.unit, act.prov);
        else if (act.type === 'march') game.march(h.idx, act.units, act.to);
        else if (act.type === 'rite') game.playRite(h.idx, act.card, act.prov);
        else if (act.type === 'vow') game.commitVow(h.idx, act.card);
        else if (act.type === 'raid') {
          const setup = game.battleSetup(act.prov, h.idx), picks = {};
          if (setup.sides.length > 1) for (const s of setup.sides) picks[s.h] = s.h === ME && act.clash ? me.hand.find(c => c.name === act.clash).id : AI.clash(game, s.h, setup);
          const res = game.resolveBattle(setup, picks);
          if (setup.sides.length > 1) log.push(`Dusk ${a + 1}: ${game.houses[h.idx].short} raids ${act.prov}: ${res.sides.map(s => game.houses[s.h].short + ' ' + s.total).join(' · ')}${setup.sides.some(s => s.h === ME) ? '  <- the player is in it' : ''}`);
          if (res.pendingTrack != null) track(res.pendingTrack);
        } else game.pass(h.idx);
        if (h.idx === ME) log.push(`Dusk ${a + 1}: player ${act.type}${act.prov ? ' ' + act.prov : ''}${act.to ? ' to ' + act.to : ''}${act.forced ? ' (forced)' : ''}`);
      }
      if (!game.advance()) break;
    }
    const hold = game.scoreVows('hold');
    game.swallow();
    const ash = game.scoreVows('ash');
    game.releasePyre();
    for (const v of hold.concat(ash)) if (v.ok) track(v.h);
    game.endAge();
  }
  const scores = game.finalScores();
  return { seed, ME, scores: scores.map(s => game.houses[s.h].short + ' ' + s.total), winner: scores[0].h, margin: scores[0].total - scores[1].total, log };
}
if (require.main === module) {
  const a = process.argv.slice(2);
  if (a.length) { const r = whole(+a[0], +(a[1] || 0), a[2] === '1'); console.log(r.scores.join(', '), '| winner', r.winner, 'margin', r.margin); console.log(r.log.join('\n')); }
  else for (let seed = 1; seed <= 40; seed++) { const r = whole(seed, 0, false); if (r.winner === 0) console.log('seed', seed, r.scores.join(', '), 'margin', r.margin); }
}
module.exports = { whole };
