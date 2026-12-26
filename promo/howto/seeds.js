/* Chooses the seed of the game that is filmed. Plays the game in Node exactly in the order js/ui.js does
   (so the computer houses draw the same random numbers as in the browser), with the human house played by policy.js.
     node promo/howto/seeds.js FROM TO        scores the seeds FROM..TO and lists the best
     node promo/howto/seeds.js SEED           prints the whole story of one seed                                  */
const path = require('path');
const G = path.resolve(__dirname, '..', '..');
require(G + '/js/engine.js');
require(G + '/js/ai.js');
require('./policy.js');
const { Game, AI, PROV, TRACKS, HOUSES } = globalThis.SG, HOWTO = globalThis.HOWTO;
const ME = +(process.env.HOUSE || 1);
const nm = id => PROV[id] ? PROV[id].name : id;

function play(seed) {
  const g = new Game({ seed, human: ME });
  const m = HOWTO.memory(), S = [], say = s => S.push(s);
  const F = { seed, mine: [], fights: [], vows: [], firstPack: null };
  const tag = i => HOUSES[i].short + (i === ME ? '*' : '');
  const chooseTrack = (hIdx) => {
    const h = g.houses[hIdx];
    if (!g.openTracks(h).length) return;
    const t = hIdx === ME ? HOWTO.track(g, ME) : AI.track(g, hIdx);
    if (t && g.raiseTrack(hIdx, t)) say(`    ${tag(hIdx)} raises ${t} to ${TRACKS[t][h.tracks[t]]}`);
  };
  for (let a = 0; a < 3; a++) {
    g.startAge();
    say(`== Dusk ${a + 1}: doomed ${nm(g.doomed)}; first to move ${tag(g.turn)}`);
    for (let r = 0; r < 5; r++) {
      const aiPicks = g.houses.map((h, i) => (i === ME ? null : AI.draft(g, i, g.packs[i])));
      if (a === 0 && r === 0) F.firstPack = g.packs[ME].map(c => ({ type: c.type, name: c.name, effect: c.effect, kind: c.kind, prov: c.prov, cost: c.cost }));
      if (a === 0) say(`  pack ${r + 1}: ` + g.packs[ME].map(c => c.name + '(' + c.type[0] + ')').join(', '));
      const pick = HOWTO.draft(g, ME, g.packs[ME], r, m);
      g.houses.forEach((h, i) => { if (i !== ME) g.draftPick(i, aiPicks[i]); });
      g.draftPick(ME, typeof pick === 'string' ? pick : pick.id);
      g.rotatePacks();
    }
    g.endDraft();
    say('  hand: ' + g.houses[ME].hand.map(c => c.name + (c.type === 'rite' ? ' [' + c.cost + ']' : '')).join(', '));
    while (true) {
      const h = g.houses[g.turn];
      if (!h.passed) {
        let act;
        if (!g.canAct(h)) act = { type: 'pass', forced: true };
        else if (h.idx === ME) act = HOWTO.action(g, ME, m);
        else act = AI.action(g, h.idx);
        const mine = h.idx === ME;
        if (act.type === 'muster') { const r = g.muster(h.idx, act.unit, act.prov); say(`  ${tag(h.idx)} musters ${r.unit.kind} in ${nm(act.prov)}`); }
        else if (act.type === 'march') { const r = g.march(h.idx, act.units, act.to); say(`  ${tag(h.idx)} marches ${r.units.length} from ${nm(r.from)} to ${nm(r.to)}`); }
        else if (act.type === 'rite') { const c = h.hand.find(x => x.id === act.card); g.playRite(h.idx, act.card, act.prov); say(`  ${tag(h.idx)} invokes ${c.name}` + (act.prov ? ' in ' + nm(act.prov) : '')); }
        else if (act.type === 'vow') { const c = g.commitVow(h.idx, act.card); say(`  ${tag(h.idx)} swears a vow` + (mine ? ' (' + c.name + ')' : '')); }
        else if (act.type === 'raid') {
          const setup = g.battleSetup(act.prov, h.idx);
          if (setup.sides.length === 1) {
            const res = g.resolveBattle(setup, {});
            say(`  ${tag(h.idx)} raids ${nm(act.prov)} unopposed` + (res.rewardTrack ? ' (+1 ' + res.rewardTrack + ')' : ''));
            if (mine) F.fights.push({ age: a, prov: act.prov, mine: true, raider: true, unopposed: true, step: m.step });
            if (res.pendingTrack != null) chooseTrack(res.pendingTrack);
          } else {
            const inIt = setup.sides.some(s => s.h === ME);
            const picks = {};
            for (const s of setup.sides) if (!(s.h === ME)) picks[s.h] = AI.clash(g, s.h, setup);
            let opts = null;
            if (inIt) { opts = HOWTO.outcomes(g, ME, setup).map(x => (x.id ? x.power : 'none') + ':' + x.result).join(' '); picks[ME] = HOWTO.clash(g, ME, setup, m); }
            const res = g.resolveBattle(setup, picks);
            if (inIt) { m.raids++; if (res.winner === ME) m.won++; if (res.tie) m.tie++; }
            const gained = {}; res.gains.forEach(x => (gained[x.h] = (gained[x.h] || 0) + x.n));
            say(`  ${tag(h.idx)} raids ${nm(act.prov)}: ` + res.sides.map(s => `${tag(s.h)} ${s.units.length}pc ${s.base}${s.card ? '+' + s.card.power + ' ' + s.card.name : ''}=${s.total}`).join(' | ') +
              ` -> ${res.tie ? 'TIE' : tag(res.winner) + ' wins'}` + (res.rewardTrack ? ' +1 ' + res.rewardTrack : '') + ` light ${JSON.stringify(gained)} lost ${res.destroyed.length}` + (opts ? `   [my options ${opts}]` : ''));
            if (inIt) F.fights.push({ age: a, prov: act.prov, mine: true, raider: h.idx === ME, sides: res.sides.length, card: !!res.sides.find(s => s.h === ME).card, foeCard: res.sides.some(s => s.h !== ME && s.card),
              won: res.winner === ME, tie: res.tie, lost: res.destroyed.length, light: gained[ME] || 0, reward: res.rewardTrack, step: m.step, pending: res.pendingTrack });
            if (res.pendingTrack != null) chooseTrack(res.pendingTrack);
          }
        } else { g.pass(h.idx); say(`  ${tag(h.idx)} passes` + (act.forced ? ' (nothing left)' : '')); }
        if (mine) F.mine.push(a + ':' + act.type);
      }
      if (!g.advance()) break;
    }
    const before = g.houses.map(h => h.light);
    const hold = g.scoreVows('hold');
    const sw = g.swallow();
    const ash = g.scoreVows('ash');
    const pyre = g.releasePyre();
    say(`  NIGHTFALL: ${nm(sw.prov)} swallowed, ${sw.victims.length} taken (${sw.victims.map(u => tag(u.owner)).join(' ')}); vows ` +
      hold.concat(ash).map(v => tag(v.h) + ' ' + v.card.name + (v.ok ? ' kept +' + v.light : ' failed')).join(', ') + '; pyre ' + pyre.map(x => tag(x.h) + ' ' + x.n + '→+' + x.light).join(', ') +
      '; this night ' + g.houses.map((h, i) => tag(i) + ' +' + (h.light - before[i])).join(' '));
    F.vows.push(hold.concat(ash).filter(v => v.h === ME).map(v => ({ ok: v.ok, name: v.card.name })));
    F['night' + a] = { taken: sw.victims.filter(u => u.owner === ME).length, takenAll: sw.victims.length, pyre: pyre.find(x => x.h === ME).n, pyreOthers: pyre.filter(x => x.h !== ME && x.n > 0).length, keptAny: hold.concat(ash).some(v => v.ok) };
    for (const v of hold.concat(ash)) if (v.ok) chooseTrack(v.h);
    g.endAge();
    say('  light: ' + g.houses.map((h, i) => tag(i) + ' ' + h.light).join('  ') + '   tracks* ' + JSON.stringify(g.houses[ME].tracks));
  }
  const scores = g.finalScores();
  say('FINAL: ' + scores.map(s => `${tag(s.h)} ${s.base}+${s.bonus}=${s.total}`).join('  '));
  F.rank = scores.findIndex(s => s.h === ME) + 1; F.scores = scores; F.A = m.A; F.B = m.B; F.doom = g.doom.slice();
  return { F, S };
}

function score(F) {
  let s = 0; const why = [];
  const d1 = F.mine.filter(x => x.startsWith('0:')).map(x => x.slice(2)).join(',');
  const types = new Set(F.firstPack.map(c => c.type));
  if (types.size === 3) { s += 3; why.push('pack has all three kinds'); }
  if (F.firstPack.some(c => c.effect === 'eidolon')) { s += 1; why.push('eidolon in first pack'); }
  if (/^muster,muster,(muster,)?march,vow,rite,raid/.test(d1)) { s += 6; why.push('full teaching order'); }
  else if (/^muster,muster,(muster,)?march,vow,raid/.test(d1)) { s += 4; why.push('teaching order without rite'); }
  const f1 = F.fights.filter(f => f.age === 0);
  const show = f1.find(f => f.raider && !f.unopposed);
  if (show && show.won && show.card) { s += 6; why.push('my contested raid won with a card'); if (show.foeCard) { s += 1; why.push('rival laid a card too'); } if (show.lost) { s += 1; why.push('losers to the Pyre'); } if (show.sides === 2) s += 0.5; }
  if (F.fights.some(f => f.tie)) { s += 3; why.push('a dead heat (dusk ' + (F.fights.find(f => f.tie).age + 1) + ')'); }
  if (F.vows[0] && F.vows[0].some(v => v.ok)) { s += 3; why.push('my vow kept at the first Nightfall'); }
  if (F.night0.takenAll) { s += 1.5; why.push(F.night0.takenAll + ' taken by the Umbra at the first Nightfall'); }
  if (F.night0.pyreOthers) { s += 1; why.push('others on the Pyre'); }
  if (F.rank === 1) { s += 4; why.push('I win'); } else if (F.rank === 2) s += 1;
  if (F.doom[0] !== F.A && F.doom[0] !== F.B) s += 0.5;
  return { s, why, d1 };
}

const a = process.argv.slice(2).map(Number);
if (a.length === 1) { const { F, S } = play(a[0]); console.log(S.join('\n')); const sc = score(F); console.log('\nscore', sc.s, sc.why.join('; '), '\nA', F.A, 'B', F.B, 'doom', F.doom.join(' > ')); }
else {
  const out = [];
  for (let seed = a[0] || 1; seed <= (a[1] || 300); seed++) { try { const { F } = play(seed); const sc = score(F); out.push({ seed, ...sc, F }); } catch (e) { out.push({ seed, s: -1, why: ['error ' + e.message], d1: '' }); } }
  out.sort((x, y) => y.s - x.s);
  for (const o of out.slice(0, 14)) console.log(String(o.seed).padStart(5), o.s.toFixed(1), o.d1, '|', o.why.join('; '), o.F ? '| A ' + o.F.A + ' B ' + o.F.B + ' doom ' + o.F.doom.join('>') + ' | final ' + o.F.scores.map(s => HOUSES[s.h].short + ' ' + s.total).join(' ') : '');
  console.log('errors:', out.filter(o => o.s < 0).length, out.filter(o => o.s < 0).slice(0, 3).map(o => o.seed + ' ' + o.why[0]).join(' / '));
}
