/* Solgrave — rules engine. Pure logic, no DOM. Runs in the browser and in Node. */
(function (root) {
  'use strict';
  const SG = (root.SG = root.SG || {});

  // ---------- static data ----------
  const TRACKS = {
    flame: [6, 7, 8, 9, 10, 11],   // Flame kindled at the start of each Dusk
    renown: [2, 3, 4, 6, 8, 10],   // Light for each raid won
    host: [4, 5, 6, 7, 8, 9],      // units allowed on the map
  };
  const TRACK_BONUS = [0, 0, 0, 4, 9, 15]; // end-of-game Light by track level
  const TRACK_INFO = {
    flame: { name: 'Flame', desc: 'Flame you kindle at the start of each Dusk' },
    renown: { name: 'Renown', desc: 'Light you gain for each raid you win' },
    host: { name: 'Host', desc: 'Pieces you may keep on the map' },
  };
  const AGE_NAMES = ['The First Dusk', 'The Second Dusk', 'The Last Night'];
  const UMBRA_LIGHT = [2, 3, 4]; // Light per unit swallowed by the Umbra, by age

  const HOUSES = [
    { id: 'vael', name: 'House Vael', short: 'Vael', epithet: 'The Sunforged', color: '#f0b23c',
      perk: 'Your Champion has +1 strength.' },
    { id: 'morrow', name: 'House Morrow', short: 'Morrow', epithet: 'The Mourners', color: '#9a7bff',
      perk: '+1 Light for each of your pieces on the Pyre at Nightfall.' },
    { id: 'thorne', name: 'House Thorne', short: 'Thorne', epithet: 'The Reavers', color: '#e5484d',
      perk: '+1 strength in raids you declare.' },
    { id: 'ilex', name: 'House Ilex', short: 'Ilex', epithet: 'The Wayfarers', color: '#2fc6a4',
      perk: 'Your marches cost no Flame.' },
  ];

  const PROVINCES = [
    { id: 'sunwell', name: 'The Sunwell', cap: 7, reward: 'any', center: true, art: 'sunwell' },
    { id: 'glasswaste', name: 'Glasswaste', cap: 4, reward: 'flame', art: 'glasswaste' },
    { id: 'cinderreach', name: 'Cinderreach', cap: 5, reward: 'renown', art: 'cinderreach' },
    { id: 'orchards', name: 'The Pale Orchards', cap: 4, reward: 'host', art: 'orchards' },
    { id: 'hollowmere', name: 'Hollowmere', cap: 5, reward: 'flame', art: 'hollowmere' },
    { id: 'spires', name: 'Vigil Spires', cap: 4, reward: 'renown', art: 'spires' },
    { id: 'saltgrave', name: 'Saltgrave', cap: 5, reward: 'host', art: 'saltgrave' },
  ];
  const OUTER = PROVINCES.filter(p => !p.center).map(p => p.id);
  const PROV = {};
  PROVINCES.forEach(p => (PROV[p.id] = p));

  function adjacent(id) {
    if (id === 'sunwell') return OUTER.slice();
    const i = OUTER.indexOf(id);
    return [OUTER[(i + 5) % 6], OUTER[(i + 1) % 6], 'sunwell'];
  }

  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function shuffle(arr, rng) {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }

  // ---------- cards ----------
  const STRIKE_NAMES = { 2: 'Skirmish', 3: 'Onslaught', 4: 'Sunder', 5: 'Cataclysm', 6: 'Noonfire' };

  function buildDeck(age, alive, rng) {
    const cards = [];
    let n = 0;
    const add = c => { c.id = 'a' + age + 'c' + n++; c.age = age; cards.push(c); };
    const strike = p => add({ type: 'clash', art: 'strike', name: STRIKE_NAMES[p], power: p,
      text: 'Add ' + p + ' strength in a raid.' });
    const feint = () => add({ type: 'clash', art: 'feint', name: 'False Retreat', power: age + 1, effect: 'feint', value: 3 + age,
      text: '+' + (age + 1) + ' strength. If you lose the raid, gain ' + (3 + age) + ' Light.' });
    const martyr = () => add({ type: 'clash', art: 'martyr', name: 'Glorious End', power: age + 1, effect: 'martyr', value: 2,
      text: '+' + (age + 1) + ' strength. Gain 2 Light for each of your pieces destroyed in this raid.' });
    const P = [2, 3, 4][age];
    strike(P); strike(P); strike(P); strike(P + 1); strike(P + 1);
    feint(); if (age === 2) strike(P + 2); else feint();
    martyr(); martyr();

    // vows
    const holdLight = [5, 7, 9][age];
    const pool = shuffle(alive.slice(), rng);
    for (let i = 0; i < 5; i++) {
      const p = PROV[pool[i % pool.length]];
      add({ type: 'vow', art: 'vow', kind: 'hold', prov: p.id, light: holdLight, name: 'Vow of ' + p.name.replace(/^The /, ''),
        text: 'Be stronger than every rival in ' + p.name + ' at Nightfall: gain ' + holdLight + ' Light and raise a track.' });
    }
    const need = [3, 4, 4][age], ashLight = [6, 8, 10][age];
    for (let i = 0; i < 2; i++)
      add({ type: 'vow', art: 'ash', kind: 'ash', need, light: ashLight, name: 'Vow of Ash',
        text: 'Have ' + need + ' or more pieces on the Pyre at Nightfall: gain ' + ashLight + ' Light and raise a track.' });

    // rites
    const rite = (name, cost, effect, value, text, extra) =>
      add(Object.assign({ type: 'rite', art: effect === 'kindling' ? 'kindling' : 'rite', name, cost, effect, value, text }, extra || {}));
    const eidolon = (name, cost, str, text, deathLight) =>
      add({ type: 'rite', art: 'eidolon', name, cost, effect: 'eidolon', value: str,
        eidolon: { name, str, deathLight: deathLight || 0 },
        text: 'Summon an Eidolon of strength ' + str + ' into any province.' + (text ? ' ' + text : '') });
    if (age === 0) {
      rite('Gilded Mantle', 2, 'champ', 2, 'Your Champion has +2 strength.');
      rite('Blade Oath', 3, 'blades', 1, 'Each of your Blades has +1 strength.');
      rite('Tithe of Dawn', 1, 'tithe', 1, 'Gain 1 Light each time you muster a piece.');
      rite('Ashen Harvest', 1, 'harvest', 2, 'Gain 2 Light each time one of your pieces is destroyed in a raid.');
      rite('Pilgrim Roads', 1, 'roads', 1, 'Your marches cost no Flame.');
      rite('War Drums', 2, 'drums', 1, '+1 strength in raids you declare.');
      eidolon('Cinder Hound', 2, 2);
      eidolon('Glass Seraph', 3, 3);
    } else if (age === 1) {
      rite('Sunsteel Mantle', 3, 'champ', 3, 'Your Champion has +3 strength.');
      rite('Reliquary', 2, 'reliquary', 3, 'Gain 3 extra Light each time you win a raid.');
      rite('Mourning Bells', 2, 'bells', 1, '+1 Light for each of your pieces on the Pyre at Nightfall.');
      rite('Kindling', 0, 'kindling', 3, 'Gain 3 Flame now.');
      rite('Tithe of Dawn', 1, 'tithe', 1, 'Gain 1 Light each time you muster a piece.');
      rite('Thunder Drums', 2, 'drums', 2, '+2 strength in raids you declare.');
      eidolon('Umbral Stag', 3, 4);
      eidolon('Pyre Wyrm', 4, 5);
    } else {
      eidolon('Solar Colossus', 5, 7);
      eidolon('Eclipse Moth', 2, 2, 'When it is destroyed, gain 5 Light.', 5);
      rite('Last Rites', 2, 'lastrites', 3, 'Gain 3 extra Light for each of your pieces swallowed by the Umbra.');
      rite('Crown of Noon', 3, 'crown', 2, '+2 strength in every raid.');
      rite('Great Kindling', 0, 'kindling', 4, 'Gain 4 Flame now.');
      rite('Grand Reliquary', 2, 'reliquary', 4, 'Gain 4 extra Light each time you win a raid.');
      rite('Sunsteel Mantle', 3, 'champ', 3, 'Your Champion has +3 strength.');
      rite('Blade Oath', 3, 'blades', 1, 'Each of your Blades has +1 strength.');
    }
    return shuffle(cards, rng);
  }

  // ---------- game ----------
  class Game {
    constructor(opts) {
      opts = opts || {};
      this.seed = opts.seed != null ? opts.seed : (Date.now() & 0x7fffffff);
      this.rng = mulberry32(this.seed);
      const human = opts.human != null ? opts.human : -1;
      this.houses = HOUSES.map((d, i) => {
        const h = Object.assign({}, d, {
          idx: i, human: i === human, light: 0, flame: 0,
          tracks: { flame: 0, renown: 0, host: 0 },
          hand: [], vows: [], rites: [], units: [], passed: false, marches: 0, eidolons: 0,
        });
        h.units.push({ id: h.id + '-c', owner: i, kind: 'champion', name: 'Champion', base: 3, cost: 2, loc: 'reserve', slot: -1 });
        for (let b = 1; b <= 6; b++)
          h.units.push({ id: h.id + '-b' + b, owner: i, kind: 'blade', name: 'Blade', base: 1, cost: 1, loc: 'reserve', slot: -1 });
        return h;
      });
      this.prov = {};
      PROVINCES.forEach(p => (this.prov[p.id] = { raided: false, gone: false, winner: null }));
      this.doom = shuffle(OUTER.slice(), this.rng).slice(0, 3);
      this.age = -1;
      this.first = Math.floor(this.rng() * 4);
      this.turn = this.first;
      this.phase = 'setup';
      this.packs = null;
    }

    get doomed() { return this.doom[this.age]; }

    // ----- queries -----
    riteSum(h, effect) { return h.rites.reduce((s, r) => s + (r.effect === effect ? r.value || 0 : 0), 0); }
    unitStr(u) {
      const h = this.houses[u.owner];
      let s = u.base;
      if (u.kind === 'champion') s += this.riteSum(h, 'champ') + (h.id === 'vael' ? 1 : 0);
      if (u.kind === 'blade') s += this.riteSum(h, 'blades');
      return s;
    }
    allUnits() { return this.houses.reduce((a, h) => a.concat(h.units), []); }
    unitsAt(provId, hIdx) {
      const out = [];
      for (const h of this.houses) {
        if (hIdx != null && h.idx !== hIdx) continue;
        for (const u of h.units) if (u.loc === provId) out.push(u);
      }
      return out;
    }
    strAt(hIdx, provId) { return this.unitsAt(provId, hIdx).reduce((s, u) => s + this.unitStr(u), 0); }
    boardCount(h) { return h.units.filter(u => u.loc !== 'reserve' && u.loc !== 'pyre').length; }
    hostCap(h) { return TRACKS.host[h.tracks.host]; }
    freeSlots(provId) { return this.prov[provId].gone ? 0 : PROV[provId].cap - this.unitsAt(provId).length; }
    _place(u, provId) {
      const used = new Set(this.unitsAt(provId).map(x => x.slot));
      let s = 0; while (used.has(s)) s++;
      u.loc = provId; u.slot = s;
    }
    marchCost(h) { return h.id === 'ilex' || this.riteSum(h, 'roads') > 0 ? 0 : 1; }
    _gain(h, n, why, gains) { if (n <= 0) return; h.light += n; if (gains) gains.push({ h: h.idx, n, why }); }

    // ----- age flow -----
    startAge() {
      this.age++;
      this.phase = 'draft';
      for (const h of this.houses) {
        h.flame = TRACKS.flame[h.tracks.flame];
        h.passed = false; h.marches = 0; h.hand = []; h.vows = [];
      }
      for (const id in this.prov) { this.prov[id].raided = false; this.prov[id].winner = null; }
      const alive = PROVINCES.filter(p => !this.prov[p.id].gone).map(p => p.id);
      const deck = buildDeck(this.age, alive, this.rng);
      this.packs = this.houses.map((h, i) => deck.slice(i * 6, i * 6 + 6));
      this.turn = this.first;
    }
    draftPick(hIdx, cardId) {
      const pack = this.packs[hIdx];
      const i = pack.findIndex(c => c.id === cardId);
      if (i < 0) throw new Error('card not in pack');
      this.houses[hIdx].hand.push(pack.splice(i, 1)[0]);
    }
    rotatePacks() { this.packs.unshift(this.packs.pop()); }
    endDraft() { this.packs = null; this.phase = 'action'; }

    advance() {
      for (let k = 1; k <= 4; k++) {
        const t = (this.turn + k) % 4;
        if (!this.houses[t].passed) { this.turn = t; return true; }
      }
      return false;
    }

    // ----- legal actions -----
    musterOptions(h) {
      if (this.boardCount(h) >= this.hostCap(h)) return null;
      const units = h.units.filter(u => u.loc === 'reserve' && u.cost <= h.flame);
      const provs = PROVINCES.filter(p => this.freeSlots(p.id) > 0).map(p => p.id);
      if (!units.length || !provs.length) return null;
      return { units, provs };
    }
    raidTargets(h) {
      return PROVINCES.filter(p => !this.prov[p.id].gone && !this.prov[p.id].raided && this.unitsAt(p.id, h.idx).length)
        .map(p => p.id);
    }
    marchOptions(h) {
      if (h.flame < this.marchCost(h)) return [];
      const out = [];
      for (const p of PROVINCES) {
        if (!this.unitsAt(p.id, h.idx).length) continue;
        const to = adjacent(p.id).filter(q => this.freeSlots(q) > 0);
        if (to.length) out.push({ from: p.id, to });
      }
      return out;
    }
    canPlayRite(h, c) {
      if (c.type !== 'rite' || c.cost > h.flame) return false;
      if (c.effect === 'eidolon')
        return this.boardCount(h) < this.hostCap(h) && PROVINCES.some(p => this.freeSlots(p.id) > 0);
      return true;
    }
    canAct(h) {
      if (h.hand.some(c => c.type === 'vow')) return true;
      if (h.hand.some(c => this.canPlayRite(h, c))) return true;
      if (this.raidTargets(h).length) return true;
      if (this.musterOptions(h)) return true;
      return this.marchOptions(h).length > 0;
    }

    // ----- actions -----
    muster(hIdx, unitId, provId) {
      const h = this.houses[hIdx], u = h.units.find(x => x.id === unitId);
      if (!u || u.loc !== 'reserve') throw new Error('unit not in reserve');
      if (u.cost > h.flame) throw new Error('not enough Flame');
      if (this.boardCount(h) >= this.hostCap(h)) throw new Error('Host is full');
      if (this.freeSlots(provId) <= 0) throw new Error('province full');
      h.flame -= u.cost;
      this._place(u, provId);
      const gains = [];
      this._gain(h, this.riteSum(h, 'tithe'), 'Tithe of Dawn', gains);
      return { unit: u, gains };
    }
    march(hIdx, unitIds, to) {
      const h = this.houses[hIdx];
      const units = unitIds.map(id => h.units.find(u => u.id === id));
      if (!units.length || units.some(u => !u)) throw new Error('bad units');
      const from = units[0].loc;
      if (units.some(u => u.loc !== from) || !PROV[from]) throw new Error('units must share a province');
      if (!adjacent(from).includes(to)) throw new Error('not adjacent');
      if (this.freeSlots(to) < units.length) throw new Error('not enough room');
      const cost = this.marchCost(h);
      if (h.flame < cost) throw new Error('not enough Flame');
      h.flame -= cost; h.marches++;
      units.forEach(u => this._place(u, to));
      return { from, to, units };
    }
    playRite(hIdx, cardId, provId) {
      const h = this.houses[hIdx];
      const i = h.hand.findIndex(c => c.id === cardId);
      if (i < 0) throw new Error('card not in hand');
      const c = h.hand[i];
      if (!this.canPlayRite(h, c)) throw new Error('cannot play rite');
      let unit = null;
      if (c.effect === 'eidolon') {
        if (!provId || this.freeSlots(provId) <= 0) throw new Error('province full');
        unit = { id: h.id + '-e' + ++h.eidolons, owner: hIdx, kind: 'eidolon', name: c.eidolon.name,
          base: c.eidolon.str, cost: 2, deathLight: c.eidolon.deathLight, loc: 'reserve', slot: -1 };
        h.units.push(unit);
        this._place(unit, provId);
      } else if (c.effect === 'kindling') {
        h.flame += c.value;
      } else {
        h.rites.push(c);
      }
      h.hand.splice(i, 1);
      h.flame -= c.cost;
      return { card: c, unit };
    }
    commitVow(hIdx, cardId) {
      const h = this.houses[hIdx];
      const i = h.hand.findIndex(c => c.id === cardId && c.type === 'vow');
      if (i < 0) throw new Error('vow not in hand');
      const c = h.hand.splice(i, 1)[0];
      h.vows.push(c);
      return c;
    }
    pass(hIdx) { this.houses[hIdx].passed = true; }

    raiseTrack(hIdx, track) {
      const h = this.houses[hIdx];
      if (h.tracks[track] >= 5) return false;
      h.tracks[track]++;
      return true;
    }
    openTracks(h) { return ['flame', 'renown', 'host'].filter(t => h.tracks[t] < 5); }

    // ----- raids -----
    staticBonus(h, isRaider) {
      let b = this.riteSum(h, 'crown');
      if (isRaider) b += this.riteSum(h, 'drums') + (h.id === 'thorne' ? 1 : 0);
      return b;
    }
    battleSetup(provId, raiderIdx) {
      const sides = [];
      for (let k = 0; k < 4; k++) {
        const h = this.houses[(raiderIdx + k) % 4];
        const units = this.unitsAt(provId, h.idx);
        if (!units.length) continue;
        const unitStr = units.reduce((s, u) => s + this.unitStr(u), 0);
        const bonus = this.staticBonus(h, h.idx === raiderIdx);
        sides.push({ h: h.idx, units, unitStr, bonus, base: unitStr + bonus, card: null, total: 0 });
      }
      return { prov: provId, raider: raiderIdx, sides };
    }
    resolveBattle(setup, picks) {
      picks = picks || {};
      const gains = [];
      const P = this.prov[setup.prov], def = PROV[setup.prov];
      for (const s of setup.sides) {
        const h = this.houses[s.h];
        const id = picks[s.h];
        if (id && setup.sides.length > 1) {
          const i = h.hand.findIndex(c => c.id === id && c.type === 'clash');
          if (i >= 0) s.card = h.hand.splice(i, 1)[0];
        }
        s.total = s.base + (s.card ? s.card.power : 0);
      }
      const max = Math.max.apply(null, setup.sides.map(s => s.total));
      const top = setup.sides.filter(s => s.total === max);
      const winner = top.length === 1 ? top[0].h : null;
      P.raided = true; P.winner = winner;
      const destroyed = [];
      for (const s of setup.sides) {
        if (s.h === winner) continue;
        const h = this.houses[s.h];
        for (const u of s.units) { this._kill(u, 'battle', gains); destroyed.push(u); }
        if (s.card && s.card.effect === 'feint') this._gain(h, s.card.value, 'False Retreat', gains);
        if (s.card && s.card.effect === 'martyr') this._gain(h, s.card.value * s.units.length, 'Glorious End', gains);
      }
      let pendingTrack = null, rewardTrack = null, rewardMaxed = false;
      if (winner != null) {
        const h = this.houses[winner];
        this._gain(h, TRACKS.renown[h.tracks.renown], 'Renown', gains);
        this._gain(h, this.riteSum(h, 'reliquary'), 'Reliquary', gains);
        if (def.reward === 'any') {
          this._gain(h, 4, 'The Sunwell', gains);
          if (this.openTracks(h).length) pendingTrack = winner;
        } else {
          rewardTrack = def.reward;
          if (!this.raiseTrack(winner, def.reward)) { rewardMaxed = true; this._gain(h, 3, 'Track at its peak', gains); }
        }
      }
      return { prov: setup.prov, raider: setup.raider, sides: setup.sides, winner, tie: winner == null,
        destroyed, gains, pendingTrack, rewardTrack, rewardMaxed };
    }
    _kill(u, cause, gains) {
      const h = this.houses[u.owner];
      u.loc = 'pyre'; u.slot = -1;
      if (cause === 'battle') this._gain(h, this.riteSum(h, 'harvest'), 'Ashen Harvest', gains);
      if (cause === 'umbra') {
        this._gain(h, UMBRA_LIGHT[this.age], 'Taken by the Umbra', gains);
        this._gain(h, this.riteSum(h, 'lastrites'), 'Last Rites', gains);
      }
      if (u.deathLight) this._gain(h, u.deathLight, u.name, gains);
    }

    // ----- nightfall -----
    scoreVows(kind) {
      const out = [];
      for (const h of this.houses) {
        for (const v of h.vows) {
          if (v.kind !== kind) continue;
          let ok = false;
          if (kind === 'hold') {
            const mine = this.strAt(h.idx, v.prov);
            ok = mine > 0 && this.houses.every(o => o.idx === h.idx || this.strAt(o.idx, v.prov) < mine);
          } else {
            ok = h.units.filter(u => u.loc === 'pyre').length >= v.need;
          }
          if (ok) h.light += v.light;
          out.push({ h: h.idx, card: v, ok, light: ok ? v.light : 0 });
        }
      }
      return out;
    }
    swallow() {
      const id = this.doomed, gains = [];
      const victims = this.unitsAt(id);
      victims.forEach(u => this._kill(u, 'umbra', gains));
      this.prov[id].gone = true;
      return { prov: id, victims, gains };
    }
    releasePyre() {
      const out = [];
      for (const h of this.houses) {
        const dead = h.units.filter(u => u.loc === 'pyre');
        const n = dead.length;
        const light = n * (1 + this.riteSum(h, 'bells') + (h.id === 'morrow' ? 1 : 0));
        h.light += light;
        dead.forEach(u => (u.loc = 'reserve'));
        out.push({ h: h.idx, n, light });
      }
      return out;
    }
    endAge() {
      for (const h of this.houses) { h.hand = []; h.vows = []; }
      this.first = (this.first + 1) % 4;
      if (this.age >= 2) this.phase = 'end';
    }
    finalScores() {
      if (!this._final) {
        this._final = this.houses.map(h => {
          const parts = {};
          let bonus = 0;
          for (const t in h.tracks) { parts[t] = TRACK_BONUS[h.tracks[t]]; bonus += parts[t]; }
          const base = h.light;
          h.light += bonus;
          return { h: h.idx, base, bonus, parts, total: h.light };
        }).sort((a, b) => b.total - a.total || b.base - a.base);
      }
      return this._final;
    }
  }

  Object.assign(SG, { Game, TRACKS, TRACK_BONUS, TRACK_INFO, AGE_NAMES, UMBRA_LIGHT, HOUSES, PROVINCES, PROV, OUTER,
    adjacent, mulberry32, shuffle, buildDeck });
})(typeof globalThis !== 'undefined' ? globalThis : window);
