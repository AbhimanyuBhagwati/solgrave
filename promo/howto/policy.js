/* The human house's choices in the game that is filmed for "How to play".
   It only decides WHAT to click; in the browser every choice is then made with real clicks on the real game.
   No randomness of its own, so the same seed gives the same game in Node (seeds.js, to choose a seed) and in the page.

   The First Dusk follows the order the film teaches: muster a Blade, muster the Champion, march, swear a vow,
   invoke a rite, raid, pass. After that the house plays as the game's own computer brain would (SG.AI).   */
(function (root) {
  'use strict';
  const SG = root.SG, { PROV, PROVINCES, adjacent, AI } = SG;

  const HOWTO = {
    memory() { return { step: 0, A: null, B: null, raids: 0, won: 0, tie: 0, log: [] }; },

    // ----- the draft -----
    draft(g, me, pack, round, m) {
      const h = g.houses[me];
      if (g.age > 0) return bestBy(pack, c => later(g, h, c));
      const have = t => h.hand.filter(c => c.type === t).length;
      const holdVow = h.hand.some(c => c.kind === 'hold');
      return bestBy(pack, c => {
        if (c.type === 'clash') return (have('clash') < 2 ? 6 : 2) + c.power * 0.3 - (c.effect ? 0.2 : 0);
        if (c.type === 'vow') {
          if (c.kind !== 'hold') return 0.5;
          if (holdVow) return 1;
          return c.prov === g.doomed ? 1.5 : c.prov === 'sunwell' ? 4 : 7;
        }
        if (have('rite')) return 1.2;
        if (c.effect === 'eidolon') return c.cost <= 2 ? 6.5 : 4.5;
        return c.cost <= 1 ? 5 : c.cost <= 2 ? 4.2 : 2;
      });
    },

    // ----- one action -----
    action(g, me, m) {
      const h = g.houses[me];
      if (g.age > 0 || m.step >= 9) return AI.action(g, me);
      const blade = () => h.units.find(u => u.loc === 'reserve' && u.kind === 'blade' && u.cost <= h.flame);
      const champ = () => h.units.find(u => u.loc === 'reserve' && u.kind === 'champion' && u.cost <= h.flame);
      const room = id => g.freeSlots(id);
      const canMuster = () => !!g.musterOptions(h);
      for (;;) {
        const s = m.step;
        if (s === 0) {                       // a Blade into the province of my vow (or the best free one that is not doomed)
          m.step++;
          const vow = h.hand.find(c => c.kind === 'hold' && c.prov !== g.doomed && room(c.prov) >= 2);
          m.A = vow ? vow.prov : bestBy(PROVINCES.filter(p => !p.center && p.id !== g.doomed && room(p.id) >= 2).map(p => p.id), id => room(id) - g.unitsAt(id).length * 2);
          const u = blade();
          if (u && canMuster() && m.A) return { type: 'muster', unit: u.id, prov: m.A };
        } else if (s === 1) {                // the Champion beside it
          m.step++;
          const u = champ();
          if (u && canMuster() && room(m.A) >= 1) return { type: 'muster', unit: u.id, prov: m.A };
        } else if (s === 2) {                // a second Blade, so that one can march and the Champion keeps the province
          m.step++;
          const u = blade();
          if (u && canMuster() && room(m.A) >= 1) return { type: 'muster', unit: u.id, prov: m.A };
        } else if (s === 3) {                // march one Blade to a neighbour: where a rival stands that can be beaten, else a quiet one
          m.step++;
          const mine = g.unitsAt(m.A, me).filter(u => u.kind === 'blade');
          const opts = adjacent(m.A).filter(q => room(q) >= 1 && !g.prov[q].raided);
          if (mine.length && opts.length && h.flame >= g.marchCost(h)) {
            m.B = bestBy(opts, q => {
              const foes = g.houses.filter(o => o.idx !== me).map(o => g.strAt(o.idx, q));
              const top = Math.max.apply(null, foes), n = foes.filter(x => x > 0).length;
              return (n === 1 && top <= 3 ? 6 - top : n === 0 ? 2 : 0) + (q === g.doomed ? 0.5 : 0) + (q === 'sunwell' ? -1 : 0);
            });
            return { type: 'march', units: [mine[mine.length - 1].id], to: m.B };
          }
        } else if (s === 4) {                // swear the vow
          m.step++;
          const vow = h.hand.find(c => c.type === 'vow');
          if (vow) return { type: 'vow', card: vow.id };
        } else if (s === 5) {                // invoke a rite, if the Flame allows
          m.step++;
          const rite = h.hand.filter(c => g.canPlayRite(h, c)).sort((a, b) => (b.effect === 'eidolon') - (a.effect === 'eidolon') || a.cost - b.cost)[0];
          if (rite && h.flame - rite.cost >= 0) {
            if (rite.effect !== 'eidolon') return { type: 'rite', card: rite.id };
            const p = [m.B, m.A].find(id => id && room(id) >= 1);
            if (p) return { type: 'rite', card: rite.id, prov: p };
          }
        } else if (s === 6) {                // raid: a fight I can win, else any raid
          m.step++;
          const r = bestRaid(g, me);
          if (r) return { type: 'raid', prov: r };
        } else if (s === 7) {                // a second raid if there is one
          m.step++;
          const r = bestRaid(g, me);
          if (r) return { type: 'raid', prov: r };
        } else { m.step = 9; return { type: 'pass' }; }
      }
    },

    // ----- which Clash card in a fight (the rivals' cards are already chosen by then, as in the game) -----
    clash(g, me, setup, m) {
      const o = outcomes(g, me, setup);
      const wins = o.filter(x => x.result === 'win').sort((a, b) => a.power - b.power);
      const win = wins[0], shown = wins.find(x => x.id);
      const tie = o.filter(x => x.result === 'tie').sort((a, b) => a.power - b.power)[0];
      if (!m.won && win) return (shown || win).id;            // the first fight is won, with a card laid down if one of mine wins it
      if (m.won && !m.tie && tie) return tie.id;              // once: a dead heat, for the film
      if (win) return win.id;
      const lost = o.filter(x => x.result === 'lose' && x.effect).sort((a, b) => a.power - b.power)[0];
      return lost ? lost.id : null;
    },

    track(g, me) { return AI.track(g, me); },
    outcomes,
  };

  function bestBy(list, f) { let best = null, bs = -1e9; for (const x of list) { const s = f(x); if (s > bs) { bs = s; best = x; } } return best; }

  function later(g, h, c) {                // the Second Dusk and the Last Night: a plain, steady taste
    const have = t => h.hand.filter(x => x.type === t).length;
    if (c.type === 'clash') return (c.power * 1.1 + (c.effect ? 1 : 0)) * (have('clash') >= 2 ? 0.6 : 1) + 1.5;
    if (c.type === 'vow') {
      if (c.kind !== 'hold') return have('vow') ? 1 : 2.5;
      const mine = g.strAt(h.idx, c.prov), foe = Math.max.apply(null, g.houses.filter(o => o !== h).map(o => g.strAt(o.idx, c.prov)));
      return (4.5 + (mine > foe ? 2.5 : mine > 0 ? 1 : 0) - (c.prov === g.doomed ? 1 : 0)) * (have('vow') >= 2 ? 0.6 : 1);
    }
    return (c.effect === 'eidolon' ? c.value * 1.1 + 1.5 : 3.5) * (have('rite') >= 2 ? 0.75 : 1);
  }

  // what each of my choices in this fight would bring: [{ id, power, effect, result: 'win' | 'tie' | 'lose' }], "no card" included
  function outcomes(g, me, setup) {
    const h = g.houses[me];
    const mine = setup.sides.find(s => s.h === me);
    let top = -1;
    for (const s of setup.sides) {
      if (s.h === me) continue;
      const id = AI.clash(g, s.h, setup), c = id && g.houses[s.h].hand.find(x => x.id === id);
      top = Math.max(top, s.base + (c ? c.power : 0));
    }
    const out = [{ id: null, power: 0, effect: null }].concat(h.hand.filter(c => c.type === 'clash').map(c => ({ id: c.id, power: c.power, effect: c.effect || null })));
    for (const x of out) { const t = mine.base + x.power; x.total = t; x.result = t > top ? 'win' : t === top ? 'tie' : 'lose'; }
    return out;
  }

  // a raid worth declaring: a contested one I win, else an unopposed one
  function bestRaid(g, me) {
    let best = null, bs = -1e9;
    for (const p of g.raidTargets(g.houses[me])) {
      const setup = g.battleSetup(p, me);
      let s;
      if (setup.sides.length === 1) s = 1 + (PROV[p].reward === 'any' ? 0.5 : 0);
      else s = outcomes(g, me, setup).some(x => x.result === 'win') ? 10 - setup.sides.length : -5;
      if (s > bs) { bs = s; best = p; }
    }
    return bs > 0 ? best : null;
  }

  root.HOWTO = HOWTO;
})(typeof globalThis !== 'undefined' ? globalThis : window);
