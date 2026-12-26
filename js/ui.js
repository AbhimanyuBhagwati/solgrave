/* Solgrave — interface and game flow. The land itself is drawn in 3D by js/world (window.World); this file
   draws the panels that float over it and runs the game. */
(function () {
  'use strict';
  const { Game, AI, PROVINCES, PROV, TRACKS, TRACK_INFO, HOUSES, AGE_NAMES, UMBRA_LIGHT, adjacent, mulberry32 } = SG;
  const Snd = FX.Snd;
  const Q = new URLSearchParams(location.search);
  const AUTO = Q.has('auto');
  const SPEED = Q.has('fast') ? 0.08 : 1;
  const $ = s => document.querySelector(s);
  const sleep = ms => new Promise(r => setTimeout(r, ms * SPEED));
  function el(tag, cls, html) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  const store = {
    get(k, d) { try { const v = localStorage.getItem('solgrave-' + k); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem('solgrave-' + k, v); } catch (e) {} },
  };

  // ---------- icons ----------
  const PATH = {
    flame: 'M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4c0 2 1 3 2 3c1-3-1-6 1-10z',
    renown: 'M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8L12 17.2 5.9 20.6l1.4-6.8L2.2 9.1l6.9-.8z',
    host: 'M12 2l8 3v6c0 5-3.5 9-8 11c-4.5-2-8-6-8-11V5z',
    light: 'M12 7a5 5 0 1 0 0 10a5 5 0 0 0 0-10zM11 1h2v4h-2zM11 19h2v4h-2zM1 11h4v2H1zM19 11h4v2h-4zM4.2 5.6l1.4-1.4 2.8 2.8L7 8.4zM15.6 17l1.4-1.4 2.8 2.8-1.4 1.4zM4.2 18.4L7 15.6 8.4 17l-2.8 2.8zM15.6 7l2.8-2.8 1.4 1.4L17 8.4z',
    blade: 'M12 1.5l2 12.5 3 1v2h-3.5v4.5h-3V17H7v-2l3-1z',
    champion: 'M3 19V8l5 5 4-8 4 8 5-5v11z',
    eidolon: 'M12 1l2.5 8.5L23 12l-8.5 2.5L12 23l-2.5-8.5L1 12l8.5-2.5z',
    any: 'M12 2l3 7 7 3-7 3-3 7-3-7-7-3 7-3z',
    hand: 'M5 3h9a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zm13 3.5l2.5.9a2 2 0 0 1 1.2 2.6l-3.7 10z',
    vow: 'M12 2l7 3v2H5V5zM7 9h10l-1.5 9.5L12 22l-3.5-3.5z',
    pyre: 'M12 2c1 3 4 4.500 4 8a4 4 0 0 1-8 0c0-1.500.800-2.300 1.500-3c0 1.500.700 2.300 1.500 2.300c.800-2.300-.700-4.500 1-7.300zM3 19l18-3v2L3 21zM3 16l18 3v2L3 18z',
  };
  const SIGIL = {
    vael: 'M12 7.5a4.5 4.5 0 1 0 0 9a4.5 4.5 0 0 0 0-9zM12 1l1.3 4h-2.6zM12 23l-1.3-4h2.6zM1 12l4-1.3v2.6zM23 12l-4 1.3v-2.6zM4.2 4.2l3.8 1.9-1.9 1.9zM19.8 19.8l-3.8-1.9 1.9-1.9zM4.2 19.8l1.9-3.8 1.9 1.9zM19.8 4.2l-1.9 3.8-1.9-1.9z',
    morrow: 'M16 3.5A9.5 9.5 0 1 0 16 20.5A10 10 0 0 1 16 3.5zM19.5 8.6l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z',
    thorne: 'M12 1l2.2 6.5L20 4l-2.6 6L23 12l-5.6 2L20 20l-5.8-3.5L12 23l-2.2-6.5L4 20l2.6-6L1 12l5.6-2L4 4l5.8 3.5z',
    ilex: 'M12 1C5 6 4 13 12 23C20 13 19 6 12 1zM12 5.5c3.5 3.5 3.6 7.6 0 13c-3.6-5.4-3.5-9.5 0-13z',
  };
  const ico = (name, cls) => '<svg class="ico ' + (cls || '') + '" viewBox="0 0 24 24"><path d="' + PATH[name] + '"/></svg>';
  const sigil = id => '<svg class="sig" viewBox="0 0 24 24"><path fill-rule="evenodd" d="' + SIGIL[id] + '"/></svg>';
  const LIGHT = ico('light', 'lt');

  // ---------- state ----------
  let game = null, ME = 0;
  const ui = { mode: 'wait', resolve: null, targets: [], unit: null, card: null, from: null, sel: null, active: -1, promptText: '' };
  let prevLight = [0, 0, 0, 0];
  const me = () => game.houses[ME];
  const pname = id => PROV[id].name;
  // what each house calls its pieces (the rules only know Blades and Champions)
  const TITLES = {
    vael: { blade: 'Sunblade', champion: 'Sun Marshal' }, morrow: { blade: 'Mourner', champion: 'Bell-Warden' },
    thorne: { blade: 'Reaver', champion: 'Briar King' }, ilex: { blade: 'Wayfarer', champion: 'Pathwarden' },
  };
  const KIND = { blade: 'Blade', champion: 'Champion', eidolon: 'Eidolon' };
  const unitTitle = u => (u.kind === 'eidolon' ? u.name : TITLES[game.houses[u.owner].id][u.kind]);
  // a small picture of the piece's 3D figure ('' until its model has loaded)
  const face = (u, mode) => (W ? W.portrait({ kind: u.kind, house: game.houses[u.owner].id, name: u.name, base: u.base }, mode) : '');
  const tag = h => '<b class="hn" style="color:' + h.color + '">' + h.short + '</b>';
  function hashStr(s) { let x = 2166136261; for (let i = 0; i < s.length; i++) x = Math.imul(x ^ s.charCodeAt(i), 16777619); return x >>> 0; }

  // ---------- the world ----------
  let W = null;      // window.World, once the 3D land is ready
  const worldReady = new Promise((res, rej) => {
    const ok = () => { W = window.World; res(W); };
    if (window.World && window.World.sync) return ok();
    window.addEventListener('world-ready', ok, { once: true });
    window.addEventListener('world-failed', () => rej(new Error((window.World && window.World.failed) || 'the 3D view could not start')), { once: true });
    if (location.protocol === 'file:') rej(new Error('opened as a file'));
  });
  worldReady.catch(() => {});
  // how much of the window the panels cover at the top and bottom, so the camera frames the land in what is left
  function hudSize() {
    const h = $('#houses').getBoundingClientRect(), hand = $('#hand').getBoundingClientRect();
    return { top: Math.round(h.bottom + 6), bottom: Math.round(Math.max(60, window.innerHeight - hand.top) * 0.78) };
  }
  let insetNow = null;      // what a battle or another sheet asked for, kept so a window resize can repeat it
  function insets(bottom, top) {
    if (!W) return;
    insetNow = bottom != null ? { bottom, top } : null;
    const h = hudSize();
    W.setInsets({ top: top != null ? top : h.top, bottom: bottom != null ? bottom : h.bottom, left: 0, right: 0 });
  }
  window.addEventListener('resize', () => { if (game && !insetNow) insets(); });
  let viewWide = false;
  function homeView(quick) { viewWide = false; if (W) W.playView(quick); }

  // the name plate that floats over each province: its prize, who stands there and how strong
  function plateHTML(p) {
    const P = game.prov[p.id];
    const parts = game.houses.map(h => ({ h, s: game.strAt(h.idx, p.id) })).filter(x => x.s > 0).sort((a, b) => b.s - a.s || a.h.idx - b.h.idx);
    const lead = parts.length && (parts.length === 1 || parts[0].s > parts[1].s) ? parts[0].h.idx : -1;
    const chips = parts.map(x => '<span class="pchip' + (x.h.idx === lead ? ' lead' : '') + '" style="--hc:' + x.h.color + '">' + x.s + '</span>').join('');
    const prize = p.reward === 'any' ? LIGHT + '<span>4 + a track</span>' : ico(p.reward) + '<span>+1 ' + TRACK_INFO[p.reward].name + '</span>';
    const tags = (game.doomed === p.id ? '<span class="pl-tag doom">Doomed</span>' : '') +
      (P.raided ? '<span class="pl-tag">Raided' + (P.winner != null ? ' · ' + game.houses[P.winner].short : '') + '</span>' : '<span class="pl-prize">' + prize + '</span>');
    return '<div class="pl-name">' + p.name + '</div><div class="pl-row">' + tags + chips + '</div>';
  }
  function syncWorld() {
    if (!W || !game) return;
    W.sync();
    for (const p of PROVINCES) {
      const P = game.prov[p.id];
      if (P.gone) continue;
      W.setPlate(p.id, plateHTML(p), (P.raided ? 'raided ' : '') + (game.doomed === p.id ? 'doomed ' : '') + (ui.targets.includes(p.id) ? 'target' : ''));
    }
    W.setTargets(ui.targets);
    W.setFrom(ui.mode === 'marchTo' ? ui.from : null);
    const picking = ui.mode === 'marchTo';
    W.setMarks(u => (picking && u.loc === ui.from && u.owner === ME ? (ui.sel.has(u.id) ? 'sel' : 'unsel') : ''));
  }

  // ---------- cards ----------
  const TYPE_LABEL = { clash: 'Clash', vow: 'Vow', rite: 'Rite' };
  function mandala(c) {
    const col = c.effect === 'eidolon' ? '#f0b0ff' : { clash: '#ffb08a', vow: '#a8f0c8', rite: '#b4ccff' }[c.type];
    const rnd = mulberry32(hashStr(c.name));
    const n = [5, 6, 7, 8, 9, 12][Math.floor(rnd() * 6)];
    let out = '<svg class="mandala" viewBox="-50 -50 100 100" preserveAspectRatio="xMidYMid slice">';
    for (let k = 0; k < 4; k++) {
      const r1 = 44 - k * 9, r2 = r1 * (0.45 + rnd() * 0.4), rot = rnd() * Math.PI;
      const pts = [];
      for (let i = 0; i < n * 2; i++) {
        const r = i % 2 ? r2 : r1, a = (i * Math.PI) / n + rot;
        pts.push((r * Math.cos(a)).toFixed(1) + ',' + (r * Math.sin(a)).toFixed(1));
      }
      out += '<polygon points="' + pts.join(' ') + '" fill="none" stroke="' + col + '" stroke-width="' + (0.5 + k * 0.12) + '" opacity="' + (0.3 + k * 0.12) + '"/>';
    }
    out += '<circle r="46" fill="none" stroke="' + col + '" stroke-width=".5" opacity=".5"/></svg>';
    return out;
  }
  function gemOf(c) {
    if (c.type === 'clash') return '<span class="gem-n">+' + c.power + '</span>';
    if (c.type === 'rite') return '<span class="gem-n">' + c.cost + '</span>' + ico('flame');
    return '<span class="gem-n">' + c.light + '</span>' + LIGHT;
  }
  function cardHTML(c) {
    const kind = c.effect === 'eidolon' ? 'eidolon' : c.type;
    return '<div class="card-in"><div class="c-art" style="background-image:url(assets/cards/' + c.art + '.jpg)">' + mandala(c) + '</div>' +
      '<div class="c-gem">' + gemOf(c) + '</div>' +
      '<div class="c-body"><div class="c-name' + (c.name.length > 13 ? ' two' : '') + '">' + c.name + '</div><div class="c-type">' + (kind === 'eidolon' ? 'Rite · Eidolon' : TYPE_LABEL[c.type]) +
      '</div><div class="c-text' + (c.text.length > 76 ? ' long' : '') + '">' + c.text + '</div></div><div class="c-foil"></div></div>';
  }
  function cardEl(c, cls) {
    const e = el('div', 'card ' + (c.effect === 'eidolon' ? 'eidolon ' : '') + c.type + ' ' + (cls || ''), cardHTML(c));
    e.dataset.id = c.id;
    e.addEventListener('pointermove', ev => {
      const r = e.getBoundingClientRect();
      e.style.setProperty('--mx', (ev.clientX - r.left) / r.width); e.style.setProperty('--my', (ev.clientY - r.top) / r.height);
    });
    e.addEventListener('pointerleave', () => { e.style.setProperty('--mx', 0.5); e.style.setProperty('--my', 0.5); });
    e.addEventListener('mouseenter', () => Snd.play('hover'));
    return e;
  }

  // ---------- panels ----------
  function renderHouses() {
    const box = $('#houses');
    const order = [0, 1, 2, 3].map(k => (ME + k) % 4);
    box.innerHTML = '';
    for (const i of order) {
      const h = game.houses[i];
      const cap = TRACKS.flame[h.tracks.flame];
      let pips = '';
      for (let k = 0; k < Math.max(cap, h.flame); k++) pips += '<i class="' + (k < h.flame ? 'on' : '') + '"></i>';
      let tr = '';
      for (const t of ['flame', 'renown', 'host']) {
        const val = t === 'host' ? game.boardCount(h) + '/' + TRACKS.host[h.tracks.host] : TRACKS[t][h.tracks[t]];
        tr += '<span class="trk" title="' + TRACK_INFO[t].name + ' (level ' + (h.tracks[t] + 1) + ' of 6): ' + TRACK_INFO[t].desc + '">' + ico(t) + '<b>' + val + '</b></span>';
      }
      const res = h.units.filter(u => u.loc === 'reserve').length, pyre = h.units.filter(u => u.loc === 'pyre').length;
      const p = el('div', 'house' + (ui.active === i ? ' active' : '') + (h.passed ? ' passed' : '') + (i === ME ? ' me' : ''),
        '<div class="h-sig">' + sigil(h.id) + '</div>' +
        '<div class="h-id"><div class="h-name">' + h.short + (i === ME ? '<em>you</em>' : '') + (h.passed ? '<em class="h-passed">passed</em>' : '') + '</div>' +
        '<div class="h-flame" title="Flame left this Dusk: ' + h.flame + '">' + ico('flame') + '<span class="pips">' + pips + '</span></div></div>' +
        '<div class="h-light" title="Light (score)"><span class="n">' + prevLight[i] + '</span>' + LIGHT + '</div>' +
        '<div class="h-tracks">' + tr + '</div>' +
        '<div class="h-foot"><span title="Cards in hand">' + ico('hand') + h.hand.length + '</span><span title="Vows sworn">' + ico('vow') + h.vows.length +
        '</span><span title="Pieces on the Pyre">' + ico('pyre') + pyre + '</span><span title="Pieces in reserve">' + ico('blade') + res + '</span></div>');
      p.style.setProperty('--hc', h.color);
      p.dataset.h = i;
      p.title = h.name + ', ' + h.epithet + ' — ' + h.perk + (h.rites.length ? '\nRites: ' + h.rites.map(r => r.name).join(', ') : '');
      box.appendChild(p);
      if (prevLight[i] !== h.light) { countTo(p.querySelector('.h-light .n'), prevLight[i], h.light); prevLight[i] = h.light; }
    }
  }
  function countTo(node, from, to) {
    const t0 = performance.now(), dur = 700;
    node.parentNode.classList.add('bump');
    (function step(now) {
      const k = Math.min(1, (now - t0) / dur);
      node.textContent = Math.round(from + (to - from) * (1 - Math.pow(1 - k, 3)));
      if (k < 1 && node.isConnected) requestAnimationFrame(step); else node.textContent = to;
    })(t0);
  }
  function renderTop() {
    let dial = '';
    for (let i = 0; i < 3; i++) dial += '<span class="dial ' + (i < game.age ? 'spent' : i === game.age ? 'now' : '') + '"><i style="--cover:' + [70, 40, 8][i] + '%"></i></span>';
    const next = game.doom[game.age + 1];
    $('#age').innerHTML = '<div class="dials">' + dial + '</div><div class="age-txt"><div class="age-name">' + AGE_NAMES[game.age] + '</div><div class="age-doom">Nightfall takes <b>' +
      pname(game.doomed) + '</b>' + (next ? ', then ' + pname(next) : '') + '</div></div>';
  }
  function renderHand() {
    const box = $('#hand');
    box.innerHTML = '';
    const h = me(), n = h.hand.length;
    const myTurn = !!ui.resolve;
    h.hand.forEach((c, i) => {
      const e = cardEl(c, 'in-hand');
      const off = i - (n - 1) / 2;
      e.style.setProperty('--rot', off * 2.4 + 'deg');
      e.style.setProperty('--dy', off * off * 2.4 + 'px');
      e.style.zIndex = 10 + i;
      const playable = myTurn && (c.type === 'vow' || (c.type === 'rite' && game.canPlayRite(h, c)));
      e.classList.toggle('playable', playable);
      e.classList.toggle('picked', ui.card === c.id);
      e.addEventListener('click', () => onHandCard(c));
      box.appendChild(e);
    });
  }
  function renderTray() {
    const h = me();
    const mo = ui.resolve ? game.musterOptions(h) : null;
    const res = $('#reserve');
    res.innerHTML = '<div class="hud-title">Your reserve<span>Host ' + game.boardCount(h) + '/' + game.hostCap(h) + '</span></div>';
    const row = el('div', 'res-row');
    const groups = {};
    h.units.filter(u => u.loc === 'reserve').forEach(u => { (groups[u.kind + u.name] = groups[u.kind + u.name] || []).push(u); });
    for (const k in groups) {
      const u = groups[k][0], ok = mo && mo.units.includes(u);
      const pic = face(u);
      const chip = el('button', 'res-chip ' + u.kind + (ok ? ' ok' : '') + (ui.unit === u.id ? ' on' : ''),
        '<span class="rc-tok' + (pic ? ' pic' : '') + '" style="--hc:' + h.color + '">' + (pic ? '<img src="' + pic + '" alt="">' : ico(u.kind)) + '</span>' +
        '<span class="rc-txt"><b>' + unitTitle(u) + (groups[k].length > 1 ? ' <em>×' + groups[k].length + '</em>' : '') + '</b><i>' + KIND[u.kind] + ' · strength ' + game.unitStr(u) + ' · ' + u.cost + ico('flame') + '</i></span>');
      chip.title = unitTitle(u) + ' (' + KIND[u.kind] + '): strength ' + game.unitStr(u) + ', costs ' + u.cost + ' Flame to muster';
      chip.addEventListener('click', () => onReserve(u));
      row.appendChild(chip);
    }
    if (!Object.keys(groups).length) row.innerHTML = '<div class="empty">All your pieces are in play</div>';
    res.appendChild(row);
    const pyre = h.units.filter(u => u.loc === 'pyre').length;
    if (pyre) res.appendChild(el('div', 'pyre-note', 'On the Pyre: <b>' + pyre + '</b>'));

    const pl = $('#pledges');
    pl.innerHTML = '';
    if (h.vows.length) {
      pl.appendChild(el('div', 'hud-title', 'Your vows'));
      h.vows.forEach(v => { const c = el('div', 'vow-chip', '<b>' + v.name + '</b><i>' + v.light + LIGHT + '</i>'); c.title = v.text; pl.appendChild(c); });
    }
    if (h.rites.length) {
      pl.appendChild(el('div', 'hud-title', 'Your rites'));
      h.rites.forEach(r => { const c = el('div', 'vow-chip rite', '<b>' + r.name + '</b>'); c.title = r.text; pl.appendChild(c); });
    }
    pl.classList.toggle('none', !h.vows.length && !h.rites.length);
  }
  function renderButtons() {
    const h = me(), on = !!ui.resolve;
    $('#actMuster').disabled = !on || !game.musterOptions(h);
    $('#actMarch').disabled = !on || !game.marchOptions(h).length;
    $('#actRaid').disabled = !on || !game.raidTargets(h).length;
    $('#actPass').disabled = !on;
    $('#actMuster').classList.toggle('on', ui.mode === 'muster' || ui.mode === 'musterPick');
    $('#actMarch').classList.toggle('on', ui.mode === 'marchFrom' || ui.mode === 'marchTo');
    $('#actRaid').classList.toggle('on', ui.mode === 'raid');
    $('#app').classList.toggle('myturn', on);
  }
  function renderAll() { renderTop(); renderHouses(); syncWorld(); renderHand(); renderTray(); renderButtons(); }

  // ---------- messages ----------
  function log(html, cls) {
    const box = $('#log');
    const e = el('div', 'log-line ' + (cls || ''), html);
    box.appendChild(e);
    while (box.children.length > 120) box.firstChild.remove();
    box.scrollTop = box.scrollHeight;
  }
  function setPrompt(html, keep) {
    if (!keep) ui.promptText = html;
    $('#prompt').innerHTML = html || '';
  }
  function provTip(id) {
    if (!game) return;
    const p = PROV[id], P = game.prov[id];
    if (P.gone) return setPrompt('<b>' + p.name + '</b> — swallowed by the Umbra.', true);
    const prize = p.reward === 'any' ? '4 Light and a track of your choice' : '+1 ' + TRACK_INFO[p.reward].name;
    let s = '<b>' + p.name + '</b> · prize: ' + prize + (P.raided ? ' <em>(already raided this Dusk)</em>' : '') + '<br>';
    const parts = game.houses.map(h => ({ h, s: game.strAt(h.idx, id) })).filter(x => x.s > 0);
    s += parts.length ? parts.map(x => tag(x.h) + ' ' + x.s).join(' · ') : 'Empty';
    s += ' · ' + game.freeSlots(id) + ' free';
    if (game.doomed === id) s += '<br><em class="doomtxt">Doomed: every piece here at Nightfall is taken (+' + UMBRA_LIGHT[game.age] + ' Light each).</em>';
    setPrompt(s, true);
  }
  function unitTip(id) {
    const u = game && game.allUnits().find(x => x.id === id);
    if (!u || !PROV[u.loc]) return;
    const h = game.houses[u.owner];
    setPrompt('<b>' + unitTitle(u) + '</b> · ' + KIND[u.kind] + ' of ' + tag(h) + ' · strength <b>' + game.unitStr(u) + '</b> · in ' + pname(u.loc) +
      (game.doomed === u.loc ? '<br><em class="doomtxt">Standing on doomed ground: the Umbra takes it at Nightfall (+' + UMBRA_LIGHT[game.age] + ' Light).</em>' : ''), true);
  }
  function centerOf(e) {
    const r = e.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }
  // a short word that rises and fades: over a panel (give the element) or over the land (give [x, y] on the screen)
  function floatAt(at, text, cls) {
    if (!at) return;
    const c = Array.isArray(at) ? { x: at[0], y: at[1] } : centerOf(at);
    const f = el('div', 'float ' + (cls || ''), text);
    f.style.left = c.x + 'px'; f.style.top = c.y + 'px';
    $('#floats').appendChild(f);
    setTimeout(() => f.remove(), 1700);
  }
  function showGains(gains) {
    if (!gains || !gains.length) { renderHouses(); return; }
    const by = {};
    gains.forEach(g => (by[g.h] = (by[g.h] || 0) + g.n));
    renderHouses();
    for (const i in by) {
      const node = $('.house[data-h="' + i + '"] .h-light');
      floatAt(node, '+' + by[i], 'gain');
      const c = centerOf(node);
      FX.rise(c.x, c.y, '#ffd978', 12);
    }
    Snd.play('gain');
  }
  async function banner(title, sub, ms, cls) {
    const b = $('#banner');
    b.className = 'show ' + (cls || '');
    b.innerHTML = '<div class="bn-in"><div class="bn-rule"></div><h1>' + title + '</h1>' + (sub ? '<p>' + sub + '</p>' : '') + '<div class="bn-rule"></div></div>';
    await sleep(ms || 1800);
    b.classList.add('out');
    await sleep(450);
    b.className = ''; b.innerHTML = '';
  }
  async function spotlight(card, h, verb) {
    const s = $('#spot');
    s.innerHTML = '';
    s.appendChild(el('div', 'spot-cap', tag(h) + ' ' + verb));
    s.appendChild(cardEl(card, 'big'));
    s.className = 'show';
    await sleep(1500);
    s.className = '';
    await sleep(250);
    s.innerHTML = '';
  }
  function shake(amount) { if (W) W.shake(amount || 0.8); }

  // ---------- overlays ----------
  function openOverlay(cls) {
    const o = $('#overlay');
    o.className = 'show ' + cls; o.innerHTML = '';
    $('#floats').innerHTML = '';
    return o;
  }
  function closeOverlay() { const o = $('#overlay'); o.className = ''; o.innerHTML = ''; }

  // ---------- human input ----------
  function humanAction() {
    return new Promise(res => {
      ui.resolve = res;
      Snd.play('turn');
      setMode('idle');
    });
  }
  function finish(action) {
    const r = ui.resolve;
    ui.resolve = null;
    setMode('wait');
    r(action);
  }
  function setMode(mode, o) {
    o = o || {};
    ui.mode = mode;
    ui.targets = []; ui.unit = null; ui.card = null;
    if (mode !== 'marchTo') { ui.from = null; ui.sel = null; }
    const h = me();
    if (mode === 'wait') setPrompt('');
    else if (mode === 'idle') {
      setPrompt('<b>Your move.</b> You have <b>' + h.flame + '</b> Flame. Muster a piece, play a card from your hand, march, raid, or pass.');
    } else if (mode === 'musterPick') {
      setPrompt('<b>Muster:</b> choose a piece from your reserve (bottom left).');
    } else if (mode === 'muster') {
      ui.unit = o.unit.id; ui.targets = game.musterOptions(h).provs;
      setPrompt('<b>Muster the ' + unitTitle(o.unit) + '</b> (' + KIND[o.unit.kind] + ', ' + o.unit.cost + ' Flame): choose a glowing province. <em>Esc to cancel.</em>');
    } else if (mode === 'eidolon') {
      ui.card = o.card.id; ui.targets = PROVINCES.filter(p => game.freeSlots(p.id) > 0).map(p => p.id);
      setPrompt('<b>Summon ' + o.card.name + '</b>: choose a glowing province for it. <em>Esc to cancel.</em>');
    } else if (mode === 'raid') {
      ui.targets = game.raidTargets(h);
      setPrompt('<b>Raid:</b> choose a glowing province where you have pieces. Everyone there fights for its prize. <em>Esc to cancel.</em>');
    } else if (mode === 'marchFrom') {
      ui.targets = game.marchOptions(h).map(m => m.from);
      setPrompt('<b>March</b> (' + game.marchCost(h) + ' Flame): choose the province to leave. <em>Esc to cancel.</em>');
    } else if (mode === 'marchTo') {
      ui.from = o.from; ui.sel = new Set(game.unitsAt(o.from, ME).map(u => u.id));
      ui.targets = adjacent(o.from).filter(q => game.freeSlots(q) > 0);
      setPrompt('<b>March from ' + pname(o.from) + ':</b> click your pieces to leave any behind, then choose a neighbouring province. <em>Esc to cancel.</em>');
    }
    if (game) { syncWorld(); renderHand(); renderTray(); renderButtons(); }
  }
  function onProv(id) {
    if (!ui.resolve) return;
    const m = ui.mode;
    if (!ui.targets.includes(id)) {
      if (m === 'idle') provTip(id);
      return;
    }
    Snd.play('click');
    if (m === 'muster') finish({ type: 'muster', unit: ui.unit, prov: id });
    else if (m === 'eidolon') finish({ type: 'rite', card: ui.card, prov: id });
    else if (m === 'raid') finish({ type: 'raid', prov: id });
    else if (m === 'marchFrom') setMode('marchTo', { from: id });
    else if (m === 'marchTo') {
      if (!ui.sel.size) return setPrompt('Select at least one piece to march.', true);
      if (game.freeSlots(id) < ui.sel.size) return setPrompt('Not enough room in ' + pname(id) + ' for ' + ui.sel.size + ' pieces. Leave some behind.', true);
      finish({ type: 'march', units: Array.from(ui.sel), to: id });
    }
  }
  // a click on a piece: in a march it picks who goes; otherwise it stands for the piece's province
  // (or, when that one cannot be chosen, for the province whose ground shows behind the piece)
  function onUnit(u, behind) {
    if (!u) return;
    if (ui.resolve && ui.mode === 'marchTo' && u.loc === ui.from && u.owner === ME) {
      if (ui.sel.has(u.id)) ui.sel.delete(u.id); else ui.sel.add(u.id);
      Snd.play('click');
      syncWorld();
      return;
    }
    if (behind && behind !== u.loc && ui.targets.includes(behind) && !ui.targets.includes(u.loc)) return onProv(behind);
    if (PROV[u.loc]) onProv(u.loc);
  }
  function onReserve(u) {
    if (!ui.resolve) return;
    const mo = game.musterOptions(me());
    if (!mo) return setPrompt(game.boardCount(me()) >= game.hostCap(me()) ? 'Your Host is full — raise your Host track to field more pieces.' : 'You cannot muster right now.', true);
    const pick = mo.units.find(x => x.kind === u.kind && x.name === u.name);
    if (!pick) return setPrompt('Not enough Flame for that piece.', true);
    Snd.play('click');
    setMode('muster', { unit: pick });
  }
  function onHandCard(c) {
    if (!ui.resolve) return;
    const h = me();
    if (c.type === 'clash') return setPrompt('<b>' + c.name + '</b> is a Clash card — you play it during a raid.', true);
    Snd.play('click');
    if (c.type === 'vow') return finish({ type: 'vow', card: c.id });
    if (!game.canPlayRite(h, c)) return setPrompt(c.cost > h.flame ? 'Not enough Flame for ' + c.name + '.' : 'No room to summon — your Host is full.', true);
    if (c.effect === 'eidolon') return setMode('eidolon', { card: c });
    finish({ type: 'rite', card: c.id });
  }
  let passArmed = 0;
  function bindControls() {
    const act = mode => () => { if (ui.resolve && !$('#' + { musterPick: 'actMuster', marchFrom: 'actMarch', raid: 'actRaid' }[mode]).disabled) { Snd.play('click'); setMode(mode); } };
    $('#actMuster').onclick = act('musterPick');
    $('#actMarch').onclick = act('marchFrom');
    $('#actRaid').onclick = act('raid');
    $('#actPass').onclick = () => {
      if (!ui.resolve) return;
      const b = $('#actPass');
      if (me().flame > 0 && Date.now() - passArmed > 3000) {
        passArmed = Date.now();
        b.classList.add('armed'); b.querySelector('b').textContent = 'Really pass?';
        setTimeout(() => { b.classList.remove('armed'); b.querySelector('b').textContent = 'Pass'; }, 3000);
        return;
      }
      passArmed = 0; b.classList.remove('armed'); b.querySelector('b').textContent = 'Pass';
      finish({ type: 'pass' });
    };
    document.addEventListener('keydown', e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === 'Escape' && $('#rules').classList.contains('show')) return closeRules();
      if (e.key === 'Escape' && ui.resolve && ui.mode !== 'idle') return setMode('idle');
      if ($('#rules').classList.contains('show') || !game || !W) return;
      // moving the view works at any time
      const step = W.view.cur.dist * 0.12;
      if (e.key === 'ArrowLeft') return W.view.pan(-step, 0);
      if (e.key === 'ArrowRight') return W.view.pan(step, 0);
      if (e.key === 'ArrowUp') return W.view.pan(0, -step);
      if (e.key === 'ArrowDown') return W.view.pan(0, step);
      if (e.key === '+' || e.key === '=') return W.view.zoom(0.85);
      if (e.key === '-' || e.key === '_') return W.view.zoom(1 / 0.85);
      if (e.key === 'Home' || e.key.toLowerCase() === 'h') return homeView();
      if ($('#overlay').classList.contains('show') || !ui.resolve) return;
      const k = e.key.toLowerCase();
      if (k === 'm') $('#actMuster').click();
      else if (k === 'r') $('#actMarch').click();
      else if (k === 'a') $('#actRaid').click();
    });
    const applySound = () => {
      $('#btnSound').classList.toggle('off', !Snd.on);
      $('#btnMusic').classList.toggle('off', !Snd.musicOn);
      if (Snd.master) Snd.master.gain.value = Snd.on ? 1 : 0;
      if (Snd.musicBus) Snd.musicBus.gain.value = Snd.musicOn ? 0.55 : 0;
    };
    Snd.on = store.get('sound', '1') === '1';
    Snd.musicOn = store.get('music', '1') === '1';
    applySound();
    $('#btnSound').onclick = () => { Snd.init(); Snd.on = !Snd.on; store.set('sound', Snd.on ? '1' : '0'); applySound(); };
    $('#btnMusic').onclick = () => { Snd.init(); Snd.musicOn = !Snd.musicOn; store.set('music', Snd.musicOn ? '1' : '0'); applySound(); };
    $('#btnRules').onclick = showRules;
    $('#btnNew').onclick = () => location.reload();
    $('#btnView').onclick = () => { if (!W) return; viewWide = !viewWide; if (viewWide) W.overview(); else W.playView(); };
    document.addEventListener('pointerdown', () => Snd.init(), { once: true });
    worldReady.then(w => {
      w.on('prov', id => onProv(id));
      w.on('unit', (id, behind) => onUnit(game && game.allUnits().find(u => u.id === id), behind));
      w.on('blow', (n, last) => Snd.play('clash', last ? 1 : 0.5));
      w.on('hover', (prov, unit) => { if (!game || $('#overlay').classList.contains('show')) return; if (unit) unitTip(unit); else if (prov) provTip(prov); else setPrompt(ui.promptText, true); });
      w.modelsLoaded.then(() => { if (game) renderTray(); });
    }, () => {});
  }

  // ---------- performing actions ----------
  async function perform(h, act) {
    if (act.type === 'muster') {
      const r = game.muster(h.idx, act.unit, act.prov);
      Snd.play('muster');
      log(tag(h) + ' musters a ' + r.unit.name + ' in ' + pname(act.prov) + '.');
      renderAll(); showGains(r.gains);
      await sleep(620);
    } else if (act.type === 'march') {
      const r = game.march(h.idx, act.units, act.to);
      Snd.play('march');
      log(tag(h) + ' marches ' + r.units.length + (r.units.length > 1 ? ' pieces' : ' piece') + ' from ' + pname(r.from) + ' to ' + pname(r.to) + '.');
      renderAll();
      await sleep(900);
    } else if (act.type === 'rite') {
      const card = h.hand.find(c => c.id === act.card);
      const r = game.playRite(h.idx, act.card, act.prov);
      Snd.play('rite');
      log(tag(h) + ' invokes <i>' + card.name + '</i>' + (r.unit ? ' in ' + pname(act.prov) : '') + '.');
      if (!(h.human && !AUTO)) await spotlight(card, h, 'invokes a rite');
      renderAll();
      await sleep(r.unit ? 700 : 350);
    } else if (act.type === 'vow') {
      game.commitVow(h.idx, act.card);
      Snd.play('vow');
      log(tag(h) + ' swears a secret vow.');
      renderAll();
      floatAt($('.house[data-h="' + h.idx + '"] .h-foot'), 'Vow sworn', 'note');
      await sleep(450);
    } else if (act.type === 'raid') {
      await doBattle(h, act.prov);
    } else {
      game.pass(h.idx);
      Snd.play('pass');
      log(tag(h) + (act.forced ? ' has nothing left to do and withdraws.' : ' passes.'), 'dim');
      renderAll();
      await sleep(350);
    }
  }

  async function chooseTrack(hIdx, why) {
    const h = game.houses[hIdx];
    const open = game.openTracks(h);
    if (!open.length) return;
    let t;
    if (h.human && !AUTO) {
      t = await new Promise(res => {
        const o = openOverlay('modal');
        const box = el('div', 'panel track-pick', '<h2>Raise a track</h2><p>' + why + '</p>');
        const row = el('div', 'tp-row');
        for (const k of ['flame', 'renown', 'host']) {
          const lv = h.tracks[k], maxed = lv >= 5;
          const b = el('button', 'tp-btn', ico(k) + '<b>' + TRACK_INFO[k].name + '</b><span>' + TRACKS[k][lv] + (maxed ? ' (peak)' : ' → ' + TRACKS[k][lv + 1]) + '</span><i>' + TRACK_INFO[k].desc + '</i>');
          b.disabled = maxed;
          b.onclick = () => { Snd.play('click'); closeOverlay(); res(k); };
          row.appendChild(b);
        }
        box.appendChild(row); o.appendChild(box);
      });
    } else t = AI.track(game, hIdx);
    if (t && game.raiseTrack(hIdx, t)) {
      Snd.play('track');
      log(tag(h) + ' raises ' + TRACK_INFO[t].name + ' to ' + TRACKS[t][h.tracks[t]] + '.');
      renderAll();
      floatAt($('.house[data-h="' + hIdx + '"] .h-tracks'), TRACK_INFO[t].name + ' ▲', 'note');
      if (h.human && !AUTO) await sleep(420);
    }
  }

  function prizeText(id) {
    const r = PROV[id].reward;
    return r === 'any' ? '4 Light and a track of the victor\'s choice' : '+1 ' + TRACK_INFO[r].name;
  }
  async function doBattle(h, provId) {
    const setup = game.battleSetup(provId, h.idx);
    const mine = setup.sides.some(s => s.h === ME) && !AUTO;
    if (setup.sides.length === 1) {
      const res = game.resolveBattle(setup, {});
      Snd.play('horn');
      W.pulse(provId, h.color);
      W.cheer(provId);
      const at = W.provScreen(provId); floatAt(at && [at[0], at[1] - 44], 'Raided', 'note');
      log(tag(h) + ' raids ' + pname(provId) + ' unopposed and takes ' + (res.rewardTrack ? '+1 ' + TRACK_INFO[res.rewardTrack].name : 'its prize') + '.', 'strong');
      renderAll(); showGains(res.gains);
      await sleep(700);
      if (res.pendingTrack != null) await chooseTrack(res.pendingTrack, 'The Sunwell answers the victor.');
      return;
    }

    // a contested raid: the camera goes down to the province, and the fight is laid out on a sheet below it
    Snd.play('horn');
    const prevMusic = Snd.wantMusic;
    Snd.music('music-battle');
    const back = W.saveView();
    document.body.classList.add('cine');
    const o = openOverlay('battle');
    o.appendChild(el('div', 'b-title', '<small>' + tag(h) + ' raids</small><h2>' + pname(provId) + '</h2><div class="b-prize">Prize: ' + prizeText(provId) + '</div>'));
    const box = el('div', 'battle-box');
    const sidesEl = el('div', 'b-sides n' + setup.sides.length);
    const colEls = {};
    setup.sides.forEach((s, i) => {
      const hs = game.houses[s.h];
      const col = el('div', 'b-side',
        '<div class="b-head"><div class="b-sig">' + sigil(hs.id) + '</div><div><div class="b-name">' + hs.short + (s.h === ME ? ' <em>(you)</em>' : '') + '</div>' +
        '<div class="b-role">' + (s.h === setup.raider ? 'Raider' : 'Defender') + '</div>' +
        '<div class="b-base">' + s.units.length + (s.units.length > 1 ? ' pieces' : ' piece') + ' · <b>' + s.unitStr + '</b>' + (s.bonus ? ' <span>+' + s.bonus + ' bonus</span>' : '') + '</div></div></div>' +
        '<div class="b-units">' + s.units.slice().sort((a, b) => game.unitStr(b) - game.unitStr(a)).slice(0, 7).map(u => { const pic = face(u);
          return '<span class="b-unit ' + u.kind + '" title="' + unitTitle(u) + ' · strength ' + game.unitStr(u) + '">' + (pic ? '<img src="' + pic + '" alt="">' : ico(u.kind)) + '<b>' + game.unitStr(u) + '</b></span>'; }).join('') + '</div>' +
        '<div class="b-card"><div class="flip"><div class="f-back"></div><div class="f-front"></div></div></div>' +
        '<div class="b-total">' + s.base + '</div>');
      col.style.setProperty('--hc', hs.color);
      col.style.animationDelay = i * 0.12 + 's';
      colEls[s.h] = col;
      sidesEl.appendChild(col);
    });
    box.appendChild(sidesEl);
    const foot = el('div', 'b-foot');
    box.appendChild(foot);
    o.appendChild(box);
    const frame = () => { insets(Math.round(box.getBoundingClientRect().height * 0.9), Math.round(o.querySelector('.b-title').getBoundingClientRect().height * 0.8)); };
    frame();
    W.setTargets([]);
    W.focus(provId, 60);
    await sleep(1000);

    const picks = {};
    for (const s of setup.sides) if (!(s.h === ME && mine)) picks[s.h] = AI.clash(game, s.h, setup);
    if (mine) {
      const clash = me().hand.filter(c => c.type === 'clash');
      foot.innerHTML = '<div class="b-ask">' + (clash.length ? 'Commit a Clash card, face down — or hold your hand.' : 'You hold no Clash cards.') + '</div>';
      const row = el('div', 'b-picks');
      picks[ME] = await new Promise(res => {
        clash.forEach(c => { const e = cardEl(c, 'pick'); e.onclick = () => res(c.id); row.appendChild(e); });
        const none = el('button', 'btn ghost', clash.length ? 'Commit no card' : 'Fight without a card');
        none.onclick = () => res(null);
        row.appendChild(none);
        foot.appendChild(row);
        frame();
      });
      Snd.play('card');
      foot.innerHTML = '';
      frame();
    }
    // lay cards face down, then reveal
    for (const s of setup.sides) {
      const slot = colEls[s.h].querySelector('.b-card');
      if (picks[s.h]) { slot.classList.add('has'); Snd.play('card'); await sleep(260); } else slot.classList.add('none');
    }
    await sleep(500);
    const res = game.resolveBattle(setup, picks);
    for (const s of res.sides) {
      const col = colEls[s.h];
      if (s.card) {
        col.querySelector('.f-front').appendChild(cardEl(s.card, 'mini'));
        col.querySelector('.b-card').classList.add('flipped');
        Snd.play('card');
        await sleep(420);
      }
      countTo(col.querySelector('.b-total'), s.base, s.total);
    }
    await sleep(900);
    // the fight: the pieces charge and trade three blows; as the last one lands the losers are struck down
    await Promise.race([W.clash(provId), sleep(W.clashTime * 1000 + 600)]);
    box.classList.add('resolved');
    for (const s of res.sides) colEls[s.h].classList.add(s.h === res.winner ? 'won' : 'lost');
    syncWorld();
    await sleep(1100);
    if (res.winner != null) W.cheer(provId);
    const w = res.winner != null ? game.houses[res.winner] : null;
    const gained = {};
    res.gains.forEach(g => (gained[g.h] = (gained[g.h] || 0) + g.n));
    let txt = w ? tag(w) + ' takes ' + pname(provId) + ' — ' + (res.rewardTrack ? (res.rewardMaxed ? 'track at its peak, ' : '+1 ' + TRACK_INFO[res.rewardTrack].name + ', ') : '') + '+' + (gained[w.idx] || 0) + ' Light.'
      : 'A dead heat — every force is destroyed and the prize is lost.';
    const lost = res.destroyed.length;
    if (w && lost) txt += ' ' + lost + (lost > 1 ? ' pieces go' : ' piece goes') + ' to the Pyre.';
    foot.innerHTML = '<div class="b-result">' + txt + '</div>';
    const btn = el('button', 'btn', 'Continue');
    foot.appendChild(btn);
    frame();
    await Promise.race([new Promise(r => (btn.onclick = r)), mine ? new Promise(() => {}) : sleep(2600)]);
    closeOverlay();
    document.body.classList.remove('cine');
    insets();
    W.atEase();
    W.restoreView(back);
    Snd.music(prevMusic);
    log(w ? tag(w) + ' wins the raid on ' + pname(provId) + ' (' + res.sides.map(s => game.houses[s.h].short + ' ' + s.total).join(' · ') + ').'
      : 'The raid on ' + pname(provId) + ' ends in mutual ruin (' + res.sides.map(s => game.houses[s.h].short + ' ' + s.total).join(' · ') + ').', 'strong');
    renderAll(); showGains(res.gains);
    await sleep(800);
    if (res.pendingTrack != null) await chooseTrack(res.pendingTrack, 'The Sunwell answers the victor.');
  }

  // ---------- phases ----------
  async function ageIntro() {
    FX.mood = [0.15, 0.55, 1][game.age];
    document.body.dataset.age = game.age;
    Snd.music(game.age === 2 ? 'music-dusk3' : 'music-play');
    log('<span class="age-line">' + AGE_NAMES[game.age] + '</span>', 'age');
    W.setAge(game.age, AUTO);
    W.focus(game.doomed, 92);                    // look at the province the Umbra has marked
    await banner(AGE_NAMES[game.age], 'The Umbra turns toward <b>' + pname(game.doomed) + '</b>', 2600, 'age');
  }

  async function draftPhase() {
    setPrompt('');
    const o = AUTO ? null : openOverlay('draft');
    if (o) { document.body.classList.add('drafting'); W.view.flyTo({ x: 0, z: -4, dist: W.view.fitDist(62), yaw: 0, pitch: null, speed: 1.2, orbit: 0.008 }); }
    for (let r = 0; r < 5; r++) {
      const aiPicks = game.houses.map((h, i) => (i === ME ? null : AI.draft(game, i, game.packs[i])));
      let pick;
      if (AUTO) pick = AI.draft(game, ME, game.packs[ME]);
      else pick = await showPack(o, game.packs[ME], r);
      game.houses.forEach((h, i) => { if (i !== ME) game.draftPick(i, aiPicks[i]); });
      game.draftPick(ME, pick);
      game.rotatePacks();
    }
    game.endDraft();
    if (o) { closeOverlay(); document.body.classList.remove('drafting'); }
    log('Each house has drafted five cards.', 'dim');
    homeView(AUTO);
    renderAll();
  }
  function showPack(o, pack, r) {
    return new Promise(res => {
      o.innerHTML = '';
      const band = el('div', 'd-band');
      const next = game.houses[(ME + 1) % 4];
      band.appendChild(el('div', 'd-head', '<small>' + AGE_NAMES[game.age] + ' · the draft · pick ' + (r + 1) + ' of 5</small><h2>Choose a card to keep</h2><p>The rest pass to ' + tag(next) +
        '. At Nightfall the Umbra takes <b>' + pname(game.doomed) + '</b>.</p>'));
      const row = el('div', 'd-pack');
      pack.forEach((c, i) => {
        const e = cardEl(c, 'draftable');
        e.style.animationDelay = i * 0.07 + 's';
        e.onclick = async () => {
          if (row.classList.contains('done')) return;
          row.classList.add('done');
          e.classList.add('chosen');
          Snd.play('draft');
          const cc = centerOf(e); FX.burst(cc.x, cc.y, '#ffd978', 26, 4);
          await sleep(620);
          res(c.id);
        };
        row.appendChild(e);
      });
      band.appendChild(row);
      const mine = el('div', 'd-mine', '<div class="d-mine-t">Your picks</div>');
      const mr = el('div', 'd-mine-row');
      me().hand.forEach(c => mr.appendChild(cardEl(c, 'tiny')));
      for (let k = me().hand.length; k < 5; k++) mr.appendChild(el('div', 'card-ghost'));
      mine.appendChild(mr);
      const help = el('button', 'btn ghost d-help', 'How to play');
      help.onclick = showRules;
      mine.appendChild(help);
      band.appendChild(mine);
      o.appendChild(band);
      Snd.play('card');
    });
  }

  async function actionPhase() {
    while (true) {
      while (window.__solgraveHold) await new Promise(r => setTimeout(r, 100));      // a test may hold the game still between two moves (test/speed.mjs measures then)
      const h = game.houses[game.turn];
      if (!h.passed) {
        ui.active = h.idx;
        renderHouses();
        let act;
        if (!game.canAct(h)) act = { type: 'pass', forced: true };
        else if (h.human && !AUTO) act = await humanAction();
        else { setPrompt(tag(h) + ' is deciding…'); await sleep(650); act = AI.action(game, h.idx); }
        try { await perform(h, act); }
        catch (e) { console.error(e); setPrompt('That move is not allowed: ' + e.message); if (!(h.human && !AUTO)) game.pass(h.idx); continue; }
      }
      if (!game.advance()) break;
    }
    ui.active = -1;
  }

  async function nightfall() {
    Snd.play('nightfall');
    setPrompt('');
    await banner('Nightfall', 'Vows are weighed. The Umbra takes its due.', 2200, 'night');
    const before = game.houses.map(h => h.light);
    const hold = game.scoreVows('hold');
    const doomedId = game.doomed;
    // watch the province go
    W.focus(doomedId, 104);
    await sleep(900);
    Snd.play('swallow');
    let sw;
    await W.swallow(doomedId, () => { sw = game.swallow(); syncWorld(); });
    log('The Umbra swallows <b>' + pname(doomedId) + '</b>' + (sw.victims.length ? ', taking ' + sw.victims.length + (sw.victims.length > 1 ? ' pieces' : ' piece') + ' with it.' : '.'), 'strong');
    const ash = game.scoreVows('ash');
    const pyre = game.releasePyre();
    renderAll();
    await sleep(900);
    homeView();

    // the ledger
    const vows = hold.concat(ash);
    const o = openOverlay('modal');
    const box = el('div', 'panel ledger', '<small>' + AGE_NAMES[game.age] + '</small><h2>The Night\'s Ledger</h2>');
    const tbl = el('div', 'lg-table');
    tbl.innerHTML = '<div class="lg-row lg-head"><span></span><span>Vows</span><span>Taken by the Umbra</span><span>The Pyre</span><span>This night</span></div>';
    const order = [0, 1, 2, 3].map(k => (ME + k) % 4);
    for (const i of order) {
      const h = game.houses[i];
      const vs = vows.filter(v => v.h === i).map(v => '<span class="lg-vow ' + (v.ok ? 'ok' : 'no') + '">' + (v.ok ? '✓' : '✗') + ' ' + v.card.name + (v.ok ? ' +' + v.light : '') + '</span>').join('') || '<span class="lg-none">—</span>';
      const um = sw.gains.filter(x => x.h === i).reduce((s, x) => s + x.n, 0);
      const vict = sw.victims.filter(u => u.owner === i).length;
      const py = pyre.find(x => x.h === i);
      const row = el('div', 'lg-row', '<span class="lg-h">' + sigil(h.id) + h.short + '</span><span>' + vs + '</span><span>' + (vict ? vict + ' taken · +' + um : '—') +
        '</span><span>' + (py.n ? py.n + ' honoured · +' + py.light : '—') + '</span><span class="lg-total">+' + (h.light - before[i]) + LIGHT + '</span>');
      row.style.setProperty('--hc', h.color);
      tbl.appendChild(row);
    }
    box.appendChild(tbl);
    const btn = el('button', 'btn', game.age < 2 ? 'Onward' : 'See who holds the Light');
    box.appendChild(btn);
    o.appendChild(box);
    Snd.play('gain');
    await Promise.race([new Promise(r => (btn.onclick = r)), AUTO ? sleep(1500) : new Promise(() => {})]);
    closeOverlay();
    renderHouses();
    for (const v of vows) if (v.ok) await chooseTrack(v.h, 'Your <i>' + v.card.name + '</i> was kept.');
    game.endAge();
    renderAll();
  }

  async function endScreen() {
    const scores = game.finalScores();
    renderHouses();
    setPrompt('');
    const win = scores[0].h === ME;
    Snd.music('music-end');
    Snd.play(win ? 'victory' : 'defeat');
    W.view.flyTo({ x: 0, z: -4, dist: W.view.fitDist(66), yaw: 0.3, pitch: 0.5, speed: 0.8, orbit: 0.02 });
    const o = openOverlay('modal end');
    const w = game.houses[scores[0].h];
    const box = el('div', 'panel endbox', '<small>The sun is gone</small><h2>' + w.name + ' holds the last Light</h2><p>' +
      (win ? 'Your house will be remembered when the dark is whole.' : 'Your house fades into the Umbra — this time.') + '</p>');
    box.style.setProperty('--hc', w.color);
    const tbl = el('div', 'end-table');
    scores.forEach((s, k) => {
      const h = game.houses[s.h];
      const row = el('div', 'end-row' + (k === 0 ? ' first' : ''), '<span class="e-rank">' + (k + 1) + '</span><span class="e-h">' + sigil(h.id) + h.name + (s.h === ME ? ' <em>(you)</em>' : '') +
        '</span><span class="e-parts">' + s.base + ' Light + ' + s.bonus + ' from tracks</span><span class="e-total">' + s.total + LIGHT + '</span>');
      row.style.setProperty('--hc', h.color);
      row.style.animationDelay = 0.3 + k * 0.25 + 's';
      tbl.appendChild(row);
    });
    box.appendChild(tbl);
    const btn = el('button', 'btn', 'Play again');
    btn.onclick = () => location.reload();
    box.appendChild(btn);
    o.appendChild(box);
    const burst = () => FX.burst(window.innerWidth * (0.2 + Math.random() * 0.6), window.innerHeight * (0.2 + Math.random() * 0.4), w.color, 60, 7);
    for (let i = 0; i < 6; i++) setTimeout(burst, i * 350);
    window.__solgraveDone = true;
  }

  // the rules have their own layer, so they open from the title and over a draft or a battle without disturbing it
  function showRules() {
    const o = $('#rules');
    if (o.classList.contains('show')) return closeRules();
    Snd.play('click');
    o.innerHTML = '';
    o.className = 'show';
    const box = el('div', 'panel rulebox',
      '<h2>How to play Solgrave</h2>' +
      '<p class="lead">The sun is dying. Four houses fight for its last <b>Light</b> over three Dusks. The house with the most Light at the end wins.</p>' +
      '<div class="rules-grid">' +
      '<section><h3>1 · The draft</h3><p>Each Dusk you are dealt six cards. Keep one, pass the rest on; repeat until you hold five.</p>' +
      '<p><b class="t-clash">Clash</b> cards add strength in a raid. <b class="t-vow">Vows</b> are secret goals scored at Nightfall. <b class="t-rite">Rites</b> cost Flame and give lasting powers or summon an Eidolon.</p></section>' +
      '<section><h3>2 · Your move</h3><p>Houses take one action at a time until all have passed:</p><ul>' +
      '<li><b>Muster</b> — pay a piece\'s Flame to place it in any province with room (Blade 1, Champion 2).</li>' +
      '<li><b>March</b> — pay 1 Flame to move pieces to a neighbouring province.</li>' +
      '<li><b>Play a card</b> — click a Rite or Vow in your hand.</li>' +
      '<li><b>Raid</b> — free. Pick an unraided province where you have a piece.</li>' +
      '<li><b>Pass</b> — you are out until Nightfall.</li></ul></section>' +
      '<section><h3>3 · Raids</h3><p>Every house with pieces in the province fights. Each may commit one Clash card face down. Highest total strength wins the province\'s prize and Light equal to its Renown. All losing pieces go to the Pyre. A tie for first destroys everyone.</p>' +
      '<p>Each province can be raided once per Dusk. The shields under a province\'s name show each house\'s strength there.</p></section>' +
      '<section><h3>4 · Nightfall</h3><p>Vows are checked. Then the Umbra swallows the doomed province for good: every piece there is taken, and its house gains 2 / 3 / 4 Light per piece (by Dusk). Every piece on the Pyre then earns 1 Light and returns to its reserve.</p></section>' +
      '<section><h3>Tracks</h3><p>' + ico('flame') + ' <b>Flame</b> — what you can spend each Dusk.<br>' + ico('renown') + ' <b>Renown</b> — Light per raid won.<br>' + ico('host') +
      ' <b>Host</b> — how many pieces you may have on the map.</p><p>Raise them with raid prizes and kept vows. At the end, high tracks pay 4 / 9 / 15 Light.</p></section>' +
      '<section><h3>Looking around</h3><p><b>Drag</b> to move across the land, <b>scroll</b> to zoom, <b>right-drag</b> (or Shift-drag) to turn the view. <b>H</b> brings the whole board back. ' +
      'A piece hidden behind a tree or a tower shows through it in its house\'s colour.</p></section>' +
      '<section class="wide"><h3>The houses</h3>' + HOUSES.map(h => '<p><b style="color:' + h.color + '">' + h.name + '</b> — ' + h.perk + '</p>').join('') + '</section>' +
      '</div>');
    const btn = el('button', 'btn', 'Close');
    btn.onclick = closeRules;
    box.appendChild(btn);
    o.appendChild(box);
    o.onclick = e => { if (e.target === o) closeRules(); };
  }
  function closeRules() {
    const o = $('#rules');
    if (!o.classList.contains('show')) return;
    Snd.play('click');
    o.className = ''; o.innerHTML = '';
  }

  // ---------- title ----------
  function worldProblem(e) {
    const why = String(e && e.message || e);
    const o = $('#overlay'), box = el('div', 'panel t-problem', why === 'opened as a file'
      ? '<h2>Open Solgrave with its launcher</h2><p>The game was opened straight from a file. It needs the small local server that the <b>Solgrave</b> app in this folder starts for you. Double-click <b>Solgrave</b>, or see the README.</p>'
      : '<h2>The 3D view could not start</h2><p>Solgrave draws its world with WebGL 2, which this browser or computer did not provide (' + why + '). Try a current Chrome, Edge, Safari or Firefox.</p>');
    o.appendChild(box);
  }
  function titleScreen() {
    const o = openOverlay('title');
    let pick = +store.get('house', 0) || 0;
    o.innerHTML = '<div class="t-shade"></div>' +
      '<div class="t-in"><h1 class="t-logo">SOLGRAVE</h1><div class="t-tag">Four houses. Three dusks. One dying sun.</div>' +
      '<div class="t-houses"></div><div class="t-btns"><button class="btn big" id="tBegin">Begin</button><button class="btn ghost" id="tRules">How to play</button></div></div>';
    const row = o.querySelector('.t-houses');
    HOUSES.forEach((h, i) => {
      const c = el('button', 't-house' + (i === pick ? ' on' : ''), '<div class="th-fig"></div><div class="th-sig">' + sigil(h.id) + '</div><b>' + h.name + '</b><i>' + h.epithet + '</i><span>' + h.perk + '</span>');
      c.style.setProperty('--hc', h.color);
      c.onclick = () => { pick = i; store.set('house', i); Snd.init(); Snd.music('music-title'); Snd.play('click'); row.querySelectorAll('.t-house').forEach((x, k) => x.classList.toggle('on', k === i)); };
      row.appendChild(c);
    });
    o.querySelector('#tBegin').onclick = () => { Snd.init(); Snd.play('draft'); store.set('house', pick); start(pick); };
    o.querySelector('#tRules').onclick = () => { Snd.init(); showRules(); };
    Snd.music('music-title');
    worldReady.then(w => {
      w.showLabels(false); w.setAge(3, true); w.setInsets({ top: Math.round(window.innerHeight * 0.2), bottom: 0, left: 0, right: 0 }); w.titleView(); document.body.classList.add('world-on');
      // each house's champion stands on its card, once the figures have loaded
      w.modelsLoaded.then(() => HOUSES.forEach((h, i) => {
        const pic = w.portrait({ kind: 'champion', house: h.id, name: 'Champion', base: 3 }, 'full'), slot = row.children[i] && row.children[i].querySelector('.th-fig');
        if (pic && slot) { slot.innerHTML = '<img src="' + pic + '" alt="">'; slot.classList.add('in'); }
      }));
    }, worldProblem);
  }

  async function start(human) {
    try { await worldReady; } catch (e) { return; }
    ME = human;
    const seed = Q.has('seed') ? +Q.get('seed') : undefined;
    game = new Game({ human, seed });
    prevLight = [0, 0, 0, 0];
    window.__solgrave = game;
    closeOverlay();
    $('#log').innerHTML = '';
    W.attach(game);
    W.speed = SPEED;
    W.showLabels(true);
    document.body.classList.add('playing', 'world-on');
    insets();
    try {
      for (let a = 0; a < 3; a++) {
        game.startAge();
        renderAll();
        await ageIntro();
        await draftPhase();
        await actionPhase();
        await nightfall();
      }
      await endScreen();
    } catch (e) {
      console.error(e);
      window.__solgraveError = String(e && e.stack || e);
      setPrompt('Something went wrong: ' + e.message);
    }
  }

  // for the tests: where to click on the screen for a province (its open middle) or for a piece
  window.SGUI = {
    provClient: id => W && W.provScreen(id),
    unitClient: id => W && W.unitScreen(id),
    ready: worldReady,
  };

  // opened by Solgrave.app: tell its small server that a window is still open (it stops itself when none is)
  if (Q.has('app')) setInterval(() => fetch('/__solgrave?alive', { cache: 'no-store' }).catch(() => {}), 20000);

  bindControls();
  if (AUTO) start(Q.has('house') ? +Q.get('house') : 0); else titleScreen();
})();
