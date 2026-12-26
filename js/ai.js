/* Solgrave — computer opponents. Heuristic, uses only public information plus its own hand. */
(function (root) {
  'use strict';
  const SG = root.SG;
  const { PROVINCES, PROV, adjacent } = SG;

  const RITE_VALUE = { champ: 4, blades: 5, tithe: 3, harvest: 2.5, roads: 1.5, drums: 3.5, reliquary: 4.5,
    bells: 2.5, kindling: 4.5, lastrites: 2.5, crown: 5 };

  function riteVal(c) { return c.effect === 'eidolon' ? c.value * 1.1 + 1.5 : RITE_VALUE[c.effect] || 2; }

  function cardValue(game, h, c) {
    const have = t => h.hand.filter(x => x.type === t).length;
    if (c.type === 'clash') return (c.power * 1.1 + (c.effect ? 1 : 0)) * (have('clash') >= 2 ? 0.6 : 1) + 1.5;
    if (c.type === 'vow') {
      let v = c.kind === 'hold' ? 4.5 : 3;
      if (c.kind === 'hold') {
        const mine = game.strAt(h.idx, c.prov);
        const foe = Math.max.apply(null, game.houses.filter(o => o !== h).map(o => game.strAt(o.idx, c.prov)));
        v += mine > foe ? 2.5 : mine > 0 ? 1 : 0;
        if (game.freeSlots(c.prov) === 0 && mine === 0) v -= 3;
      }
      return v * (have('vow') >= 2 ? 0.6 : 1);
    }
    let v = riteVal(c);
    if (c.effect === 'roads' && h.id === 'ilex') v = 0;
    if (h.rites.some(r => r.effect === c.effect) && c.effect !== 'champ' && c.effect !== 'blades') v *= 0.7;
    return v * (have('rite') >= 2 ? 0.75 : 1);
  }

  function provScore(game, h, id) {
    const P = game.prov[id];
    let s = 0;
    const vow = h.vows.some(v => v.kind === 'hold' && v.prov === id) || h.hand.some(v => v.kind === 'hold' && v.prov === id);
    if (!P.raided) {
      s += 3;
      const r = PROV[id].reward;
      if (r === 'any') s += 2; else s += (5 - h.tracks[r]) * 0.4;
    } else s -= 4;
    if (vow) s += 5;
    if (id === game.doomed) s += 1 + game.age * 0.8;
    const mine = game.strAt(h.idx, id);
    const foe = Math.max.apply(null, game.houses.filter(o => o !== h).map(o => game.strAt(o.idx, id)));
    if (mine > 0) s += 1.5;
    s -= Math.max(0, foe - mine) * 0.6;
    return s + game.rng() * 1.5;
  }
  function bestProv(game, h) {
    let best = null, bs = -2;
    for (const p of PROVINCES) {
      if (game.freeSlots(p.id) <= 0) continue;
      const s = provScore(game, h, p.id);
      if (s > bs) { bs = s; best = p.id; }
    }
    return best;
  }
  function bestClash(h) { return h.hand.filter(c => c.type === 'clash').reduce((m, c) => Math.max(m, c.power), 0); }

  const AI = {
    draft(game, hIdx, pack) {
      const h = game.houses[hIdx];
      let best = pack[0], bs = -1e9;
      for (const c of pack) {
        const s = cardValue(game, h, c) + game.rng() * 2;
        if (s > bs) { bs = s; best = c; }
      }
      return best.id;
    },

    action(game, hIdx) {
      const h = game.houses[hIdx];
      const vow = h.hand.find(c => c.type === 'vow');
      if (vow) return { type: 'vow', card: vow.id };

      const rites = h.hand.filter(c => game.canPlayRite(h, c)).sort((a, b) => riteVal(b) - riteVal(a));
      for (const c of rites) {
        if (c.effect === 'eidolon') {
          const p = bestProv(game, h);
          if (p) return { type: 'rite', card: c.id, prov: p };
        } else return { type: 'rite', card: c.id };
      }

      const canReinforce = !!game.musterOptions(h);
      const card = bestClash(h);
      let best = null, bs = -1e9, gamble = null, gs = -1e9;
      for (const p of game.raidTargets(h)) {
        const setup = game.battleSetup(p, hIdx);
        const me = setup.sides.find(s => s.h === hIdx);
        const foes = setup.sides.filter(s => s.h !== hIdx);
        if (!foes.length) { const s = 100 + (PROV[p].reward === 'any' ? 2 : 0) + game.rng(); if (s > bs) { bs = s; best = p; } continue; }
        const foeMax = Math.max.apply(null, foes.map(f => f.base));
        const guess = foes.some(f => game.houses[f.h].hand.length > 0) ? 2 + game.age : 0;
        const margin = me.base + card - (foeMax + guess);
        if (margin >= 0) { const s = 50 + margin + game.rng(); if (s > bs) { bs = s; best = p; } }
        else if (me.base + card >= foeMax) { const s = me.base + card - foeMax + game.rng(); if (s > gs) { gs = s; gamble = p; } }
      }
      if (best) return { type: 'raid', prov: best };

      const mo = game.musterOptions(h);
      if (mo) {
        const prov = bestProv(game, h);
        if (prov) {
          const u = mo.units.slice().sort((a, b) => game.unitStr(b) / b.cost - game.unitStr(a) / a.cost || b.cost - a.cost)[0];
          return { type: 'muster', unit: u.id, prov };
        }
      }

      if (h.marches < 2) {
        for (const o of game.marchOptions(h)) {
          if (!game.prov[o.from].raided || o.from === game.doomed) continue;
          if (h.vows.some(v => v.kind === 'hold' && v.prov === o.from)) continue;
          const units = game.unitsAt(o.from, hIdx);
          const to = o.to.filter(q => !game.prov[q].raided && game.freeSlots(q) >= units.length)
            .sort((a, b) => provScore(game, h, b) - provScore(game, h, a))[0];
          if (to) return { type: 'march', units: units.map(u => u.id), to };
        }
      }

      if (gamble && !canReinforce) return { type: 'raid', prov: gamble };
      return { type: 'pass' };
    },

    clash(game, hIdx, setup) {
      const h = game.houses[hIdx];
      const cards = h.hand.filter(c => c.type === 'clash').sort((a, b) => a.power - b.power);
      if (!cards.length) return null;
      const me = setup.sides.find(s => s.h === hIdx);
      const foes = setup.sides.filter(s => s.h !== hIdx);
      const foeMax = Math.max.apply(null, foes.map(f => f.base));
      const guess = foes.some(f => game.houses[f.h].hand.length > 0) ? 2 + game.age : 0;
      const top = cards[cards.length - 1];
      if (me.base + top.power < foeMax) {
        const consolation = cards.find(c => c.effect);
        return consolation ? consolation.id : null;
      }
      const enough = cards.find(c => me.base + c.power > foeMax + guess);
      return (enough || top).id;
    },

    track(game, hIdx) {
      const h = game.houses[hIdx];
      const open = game.openTracks(h);
      if (!open.length) return null;
      const order = game.age >= 2 ? ['renown', 'host', 'flame'] : ['renown', 'flame', 'host'];
      return open.sort((a, b) => h.tracks[a] - h.tracks[b] || order.indexOf(a) - order.indexOf(b))[0];
    },
  };

  SG.AI = AI;
})(typeof globalThis !== 'undefined' ? globalThis : window);
