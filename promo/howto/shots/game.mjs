// The game that is filmed for "How to play": seed 256, the player is House Morrow (see ../seeds.js for why this seed).
// Every move of the player is a real click on the real page; ../policy.js only decides what to click.
//
//   node promo/howto/capture.mjs game --stills        one pass through the whole game: double-density stills of every
//                                                      moment the film shows, each with where its panels are (build/caps/)
//   node promo/howto/capture.mjs muster               one continuous take of one part (clips/muster.mp4 and its .json files)
//   node promo/howto/capture.mjs NAME --preview       small pictures along that take, without recording it
//   node promo/howto/capture.mjs d1                   every part of the First Dusk in one pass through the game
//
// The parts: title, muster, closeups, march, cards, look, raidfree, battle, nightfall.
// For a move, the view is brought closer with the game's own camera (World.focus), as a player does with the wheel; the clip shows it.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const POLICY = fs.readFileSync(path.join(HERE, '..', 'policy.js'), 'utf8');
const SEED = +(process.env.SEED || 256), ME = 1;
const SERAPH = (process.env.SERAPH || '46,0.3,-0.06').split(',').map(Number);      // the view of the Eidolon in Glasswaste: distance, yaw, orbit
const G = 'The game with its panels (seed ' + SEED + ', the player is House Morrow)';

// ---------- what runs in the page ----------
const PAGE = `${POLICY}
window.ME = ${ME};
window.__m = HOWTO.memory();
// how many of my moves are over: the game takes "myturn" off the page when a move of mine has been carried out
window.__movesDone = 0;
(() => { const app = document.querySelector('#app'); let was = app.classList.contains('myturn');
  new MutationObserver(() => { const on = app.classList.contains('myturn'); if (was && !on) window.__movesDone++; was = on; }).observe(app, { attributes: true, attributeFilter: ['class'] }); })();
window.__state = () => {
  const o = document.querySelector('#overlay'), g = window.__solgrave, out = { s: 'wait' };
  const spot = document.querySelector('#spot'), ban = document.querySelector('#banner');
  out.spot = spot && spot.classList.contains('show') ? spot.textContent.replace(/\\s+/g, ' ').trim().slice(0, 90) : '';
  out.banner = ban && ban.classList.contains('show') ? ban.textContent.replace(/\\s+/g, ' ').trim().slice(0, 90) : '';
  out.ns = window.__cap ? __cap.sounds.length : 0;
  if (window.__solgraveError) { out.s = 'error'; out.e = window.__solgraveError; return out; }
  if (o.querySelector('.endbox')) { out.s = 'done'; return out; }
  if (!g) return out;
  out.age = g.age; out.passed = g.houses.filter(h => h.passed).length; out.phase = g.phase;
  if (o.classList.contains('draft')) { out.s = o.querySelector('.d-pack:not(.done) .card.draftable') ? 'draft' : 'wait'; out.n = g.houses[ME].hand.length; return out; }
  if (o.classList.contains('battle')) { out.mine = !!o.querySelector('.b-name em'); out.s = o.querySelector('.b-picks') ? 'pick' : o.querySelector('.b-foot .btn') ? 'continue' : 'battle'; return out; }
  if (o.querySelector('.track-pick')) { out.s = 'track'; return out; }
  if (o.querySelector('.ledger')) { out.s = 'ledger'; return out; }
  if (o.classList.contains('show')) return out;
  if (document.querySelector('#app.myturn')) out.s = 'turn';
  return out;
};
// the fight on the sheet: which province, who raids (the first column is the raider's)
window.__fight = () => {
  const name = document.querySelector('.b-title h2').textContent.trim();
  const prov = SG.PROVINCES.find(p => p.name === name).id;
  const first = document.querySelector('.b-side .b-name').textContent.replace('(you)', '').trim();
  return { prov, raider: SG.HOUSES.findIndex(h => h.short === first) };
};
window.__boxes = () => {
  const R = e => { if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left * 10) / 10, Math.round(r.top * 10) / 10, Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10]; };
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const txt = e => (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 140);
  const all = (sel, f) => [...document.querySelectorAll(sel)].filter(vis).map(e => Object.assign({ box: R(e) }, f ? f(e) : { cls: e.className, text: txt(e) }));
  const g = window.__solgrave, out = { w: innerWidth, h: innerHeight, one: {} };
  for (const s of ['#age', '.age-name', '.age-doom', '.dials', '#prompt', '#houses', '#left', '#reserve', '#actions', '#pledges', '#right', '#log', '#hand', '.top-btns', '#btnView', '#btnRules', '#actMuster', '#actMarch', '#actRaid', '#actPass',
    '#banner .bn-in', '#spot .card', '#spot .spot-cap', '.t-logo', '.t-tag', '.t-houses', '#tBegin', '#tRules', '.d-head', '.d-head h2', '.d-head p', '.d-pack', '.d-mine', '.d-mine-row', '.b-title', '.b-title h2', '.b-prize', '.battle-box', '.b-sides', '.b-foot', '.b-ask', '.b-picks', '.b-result', '.b-foot .btn',
    '.track-pick', '.tp-row', '.ledger', '.lg-table', '.ledger .btn', '.endbox', '.endbox h2', '.end-table', '.rulebox', '.pyre-note']) { const e = document.querySelector(s); out.one[s] = e && vis(e) ? R(e) : null; }
  out.houses = all('#houses .house', e => ({ h: +e.dataset.h, cls: e.className, text: txt(e), sig: R(e.querySelector('.h-sig')), name: R(e.querySelector('.h-name')), flame: R(e.querySelector('.h-flame')), light: R(e.querySelector('.h-light')),
    tracks: [...e.querySelectorAll('.trk')].map(R), foot: [...e.querySelectorAll('.h-foot span')].map(R) }));
  out.chips = all('#reserve .res-chip', e => ({ cls: e.className, text: txt(e), cost: R(e.querySelector('.rc-txt i')) }));
  out.hand = all('#hand .card', e => ({ id: e.dataset.id, cls: e.className, text: txt(e) }));
  out.vows = all('#pledges .vow-chip');
  out.pack = all('.d-pack .card', e => ({ id: e.dataset.id, cls: e.className, text: txt(e), gem: R(e.querySelector('.c-gem')), body: R(e.querySelector('.c-body')) }));
  out.mine = all('.d-mine-row > *');
  out.thouses = all('.t-house', e => ({ cls: e.className, text: txt(e), fig: R(e.querySelector('.th-fig')), perk: R(e.querySelector('span')) }));
  out.sides = all('.b-side', e => ({ cls: e.className, text: txt(e), head: R(e.querySelector('.b-head')), base: R(e.querySelector('.b-base')), units: R(e.querySelector('.b-units')), card: R(e.querySelector('.b-card')), total: R(e.querySelector('.b-total')) }));
  out.picks = all('.b-picks > *', e => ({ cls: e.className, id: e.dataset.id || null, text: txt(e) }));
  out.tp = all('.tp-btn', e => ({ text: txt(e), disabled: e.disabled }));
  out.lg = all('.lg-row', e => ({ text: txt(e), cells: [...e.children].map(R) }));
  out.end = all('.end-row', e => ({ text: txt(e), cells: [...e.children].map(R) }));
  out.plates = all('#wlabels .plate', e => ({ cls: e.className, text: txt(e), name: R(e.querySelector('.pl-name')), doom: R(e.querySelector('.pl-tag.doom')), tag: R(e.querySelector('.pl-tag:not(.doom)')), prize: R(e.querySelector('.pl-prize')), chips: [...e.querySelectorAll('.pchip')].map(R) }));
  out.floats = all('#floats .float');
  out.rules = all('.rulebox section', e => ({ text: txt(e).slice(0, 40) }));
  if (g && window.SGUI) {
    out.prov = {}; for (const p of SG.PROVINCES) out.prov[p.id] = g.prov[p.id].gone ? null : SGUI.provClient(p.id);
    out.units = {}; for (const u of g.allUnits()) if (SG.PROV[u.loc]) { const c = SGUI.unitClient(u.id); out.units[u.id] = c ? [Math.round(c[0]), Math.round(c[1]), u.loc] : null; }
    out.game = { age: g.age, turn: g.turn, doomed: g.doomed, doom: g.doom, light: g.houses.map(h => h.light), flame: g.houses.map(h => h.flame), tracks: g.houses.map(h => h.tracks), passed: g.houses.map(h => h.passed),
      raided: Object.keys(g.prov).filter(k => g.prov[k].raided), gone: Object.keys(g.prov).filter(k => g.prov[k].gone), hand: g.houses[ME].hand.map(c => c.name), prompt: txt(document.querySelector('#prompt')),
      log: [...document.querySelectorAll('#log .log-line')].slice(-5).map(txt) };
  }
  return out;
};
1`;

// what the player does this turn (asked once a turn: the computer brain draws random numbers when it is asked)
const ACT = `JSON.stringify((() => { const g = __solgrave, h = g.houses[ME];
  const a = HOWTO.action(g, ME, __m);
  if (a.type === 'muster') a.kind = h.units.find(u => u.id === a.unit).kind;
  if (a.type === 'march') { a.from = h.units.find(u => u.id === a.units[0]).loc; a.stay = g.unitsAt(a.from, ME).map(u => u.id).filter(id => !a.units.includes(id)); }
  if (a.type === 'rite') { const c = h.hand.find(c => c.id === a.card); a.eidolon = c.effect === 'eidolon'; a.name = c.name; }
  if (a.type === 'raid') a.contested = g.battleSetup(a.prov, ME).sides.length > 1;
  return a; })())`;

class Done extends Error {}

function session(segs) {
  const want = [].concat(segs || []), multi = want.length > 1;
  return async function run(t) {
    const stills = t.mode === 'stills';
    const left = new Set(want);
    let age = -1, cur = null, moved = false;
    const has = name => !stills && left.has(name);
    // after the First Dusk only the moments the film needs are kept
    const S = (name, more) => (age > 0 && /-(muster|march|raid-targets|raid-free|rite|vow|spot|draft-[2-5]|draft-1-kept)/.test(name) ? null : t.picture(name, more));
    const rec = async (name, o) => { if (has(name) && !t.recording) { cur = name; await t.begin(Object.assign(multi ? { name } : {}, o || {})); } };
    const cut = async (name, tail) => {
      if (cur !== name || !t.recording) return;
      if (tail) await t.run(tail);
      left.delete(name); cur = null;
      if (!multi || !left.size) throw new Done();
      await t.endClip(true);                                 // one pass, many clips: this one is finished, the game goes on unrecorded
    };
    const M = async label => { if (t.recording) await t.mark(label); };                             // a named moment in the clip's .events.json
    const away = async (x, y, seconds) => { if (!stills) await t.moveTo(x, y, seconds || 0.5); };      // the hand leaves what it clicked
    const rest = async (x, y) => { await t.place(x, y); await t.frames(2); };                       // where the pointer lies before a take
    const home = async () => { if (moved) { moved = false; await t.eval(`World.playView(); 1`); await t.run(2.0); } };
    const st = () => t.eval('__state()');
    const settle = async () => { try { await t.until('window.World && World.settled()', 8); } catch (e) {} };
    // stills: the pointer rests in the corner, over nothing, and what it hovered over has time to settle (the page's own transitions take 0.3 s)
    const park = async () => { if (stills) { await t.place(1905, 1072); await t.run(0.45); } };
    const think = s => (stills ? Promise.resolve() : t.run(s));                                    // clips: a person looks before they move
    const mouse = (type, x, y, extra) => t.send('Input.dispatchMouseEvent', Object.assign({ type, x, y, button: 'none' }, extra || {}));
    const log = [];

    try {
      await t.eval(PAGE);
      // ---------- the title screen ----------
      await t.run(1.2);
      if (has('title')) { await rest(1500, 560); await rec('title'); await t.run(6.6); await cut('title'); }
      await t.run(1.0);
      await park(); await S('title');                      // House Vael is chosen when the page opens
      if (stills) for (const [k, h] of [[2, 'morrow'], [3, 'thorne'], [4, 'ilex']]) { await t.clickSel('.t-house:nth-child(' + k + ')', 'House ' + h); await t.run(0.8); await park(); await S('title-' + h); }
      await t.clickSel('.t-house:nth-child(' + (ME + 1) + ')', 'House Morrow');
      await t.run(0.8);
      if (stills) { await t.clickSel('#tRules', 'How to play'); await t.run(1.0); await park(); await S('rules'); await t.clickSel('.rulebox .btn', 'Close'); await t.run(0.6); }
      await t.clickSel('#tBegin', 'Begin');

      let turn = 0, pack = 0, fight = 0, other = 0, picks = 0, spots = 0, idle = 0, lastBanner = '', lastSpot = '', allPassed = false;
      for (;;) {
        const s = await st();
        if (s.s === 'error') throw new Error('game error: ' + s.e);
        if (s.s === 'done') break;
        if (s.age != null && s.age !== age) { age = s.age; turn = 0; pack = 0; allPassed = false; }
        const D = 'd' + (age + 1) + '-';

        // ----- things that pass by themselves: banners, a rival's rite shown large, the last pass before Nightfall -----
        if (age === 0 && s.passed === 4 && !allPassed) { allPassed = true; if (has('nightfall')) await rest(1560, 380); await rec('nightfall'); }
        if (s.banner && s.banner !== lastBanner) {
          lastBanner = s.banner;
          if (/^Nightfall/.test(s.banner)) {
            await park(); await t.run(0.65); await S(D + 'night-banner');
            const n0 = s.ns;
            await t.until(`__cap.sounds.slice(${n0}).some(x => x.name === 'swallow')`, 12);       // the Umbra begins to take the province
            await M('swallow');
            await S(D + 'swallow-0');
            await t.run(0.9); await S(D + 'swallow-1');
            await t.run(0.9); await S(D + 'swallow-2');
            await t.run(1.1); await S(D + 'swallow-3');
            await t.run(1.4); await S(D + 'swallow-4');
          } else {
            await t.run(1.2); await S(D + 'banner');
          }
          continue;
        }
        if (!s.banner) lastBanner = '';
        if (s.spot && s.spot !== lastSpot && stills && age === 0) {
          lastSpot = s.spot; spots++;
          await park(); await t.run(0.25); await S(D + 'spot-' + spots, { spot: s.spot });
          await t.until(`!document.querySelector('#spot').classList.contains('show')`, 6);
          await t.run(0.9); await S(D + 'spot-' + spots + '-after', { spot: s.spot });
          continue;
        }
        if (!s.spot) lastSpot = '';
        if (s.s === 'wait' || s.s === 'battle') {
          if (++idle > 6000) throw new Error('stuck waiting (age ' + age + ', turn ' + turn + ')');
          await t.frames(4);
          continue;
        }
        idle = 0;

        if (s.s === 'draft') {
          // ----- the draft: keep one card of the pack -----
          pack++;
          // the clip begins as the first six cards are dealt, waits while the film looks at them, then keeps one card of each pack
          const filmed = age === 0 && has('draft');
          if (filmed && pack === 1) { await rest(1570, 800); await rec('draft'); await t.run(2.8); await M('picks'); }
          else await t.run(filmed ? 0.95 : 1.25);             // the cards finish flying in
          await park(); await S(D + 'draft-' + pack);
          const id = await t.eval(`HOWTO.draft(__solgrave, ME, __solgrave.packs[ME], ${pack - 1}, __m).id`);
          log.push(D + 'draft ' + pack + ': ' + await t.eval(`__solgrave.packs[ME].find(c => c.id === '${id}').name`));
          await t.clickSel(`.d-pack .card[data-id="${id}"]`, 'keep this card', filmed ? { seconds: 0.45, rest: 0.2 } : { rest: 0.3 });
          if (filmed) await M('kept ' + pack);
          await t.run(0.3); await S(D + 'draft-' + pack + '-kept');
          await t.until(`(__state()).n !== ${s.n} || !document.querySelector('#overlay').classList.contains('draft')`, 15);
          if (filmed && pack === 5) { await away(1500, 620, 0.5); await cut('draft', 2.0); }      // the sheet closes: five cards in my hand
        } else if (s.s === 'turn') {
          // ----- my move -----
          turn++;
          const K = D + 't' + turn;
          await settle(); await t.run(0.7);
          await park(); await S(K);
          if (stills && turn === 1) {                          // the whole land, as the game's own ◎ button shows it
            await t.clickSel('#btnView', 'the whole land'); await t.run(2.6); await park(); await S(D + 'overview');
            await t.clickSel('#btnView', 'back to the play view'); await t.run(2.0); await settle();
          }
          if (age === 0 && turn === 4 && stills) {
            // closer looks with the game's own camera: my three pieces in Vigil Spires, and the rival's Eidolon in Glasswaste
            await t.eval(`World.focus('spires', 40, -0.35); 1`); await t.run(2.6); await S('d1-figures');
            await t.eval(`World.focus('glasswaste', 46, 0.3); 1`); await t.run(2.6); await S('d1-seraph');
            for (const [k, yaw, dist] of [['a', -1.3, 40], ['b', -0.6, 40], ['c', 1.0, 40], ['d', 1.7, 40], ['e', 2.6, 44], ['f', -2.2, 44]]) { await t.eval(`World.focus('glasswaste', ${dist}, ${yaw}); 1`); await t.run(2.4); await S('d1-seraph-' + k); }
            await t.eval(`World.playView(); 1`); await t.run(2.2); await settle();
          }
          if (age === 0 && turn === 4 && has('closeups')) {
            await rest(1890, 300);
            await t.eval(`World.focus('spires', 48, -0.35); World.view.flyTo({ orbit: 0.06, speed: 2.4 }); 1`); await t.run(2.6);
            const where = async () => { if (t.recording) await t.mark('where ' + await t.eval(`JSON.stringify(Object.fromEntries(__solgrave.allUnits().filter(u => u.loc === 'spires' || u.kind === 'eidolon').map(u => [u.kind === 'eidolon' ? 'eidolon' : u.id, (SGUI.unitClient(u.id) || []).slice(0, 2).map(Math.round)])))`)); };
            await rec('closeups');
            for (let i = 0; i < 11; i++) { await where(); await t.run(0.5); }
            await where();
            await t.mark('the camera leaves for Glasswaste');
            await t.eval(`World.focus('glasswaste', ${SERAPH[0]}, ${SERAPH[1]}); World.view.flyTo({ orbit: ${SERAPH[2]}, speed: 2.0 }); 1`); await t.run(2.6);
            await t.mark('the Glass Seraph in view');
            for (let i = 0; i < 9; i++) { await where(); await t.run(0.5); }
            await where();
            await cut('closeups');
            await t.eval(`World.playView(); 1`); await t.run(2.2); await settle();
          }
          if (age === 0 && turn === 7 && has('look')) {
            // looking around: drag to move, scroll to zoom, right-drag to turn, H to come back
            await rest(1250, 600);
            await rec('look'); await t.run(0.5);
            const drag = async (x1, y1, seconds, button) => {
              const { x: x0, y: y0 } = t.mouse, b = button === 'right' ? 2 : 1, n = Math.round(seconds * 60);
              t.clicks.push({ t: Math.round(t.count / 60 * 1000) / 1000, frame: t.count, x: Math.round(x0), y: Math.round(y0), what: button + ' button down' });
              await mouse('mousePressed', x0, y0, { button, buttons: b, clickCount: 1 });
              for (let i = 1; i <= n; i++) { const u = i / n, e = u * u * (3 - 2 * u); t.mouse = { x: x0 + (x1 - x0) * e, y: y0 + (y1 - y0) * e }; await mouse('mouseMoved', t.mouse.x, t.mouse.y, { button, buttons: b }); await t.frames(1); }
              await mouse('mouseReleased', x1, y1, { button, clickCount: 1 });
              t.clicks.push({ t: Math.round(t.count / 60 * 1000) / 1000, frame: t.count, x: Math.round(x1), y: Math.round(y1), what: button + ' button up' });
            };
            await t.moveTo(1120, 560, 0.5); await t.run(0.15);
            await t.mark('drag: the land moves');
            await drag(860, 470, 1.2, 'left'); await t.run(0.45);
            await t.mark('scroll: closer');
            for (let i = 0; i < 7; i++) { await mouse('mouseWheel', t.mouse.x, t.mouse.y, { deltaX: 0, deltaY: -70 }); await t.frames(5); }
            await t.run(0.7);
            await t.mark('right-drag: the view turns');
            await drag(1130, 470, 1.5, 'right'); await t.run(0.7);
            await t.mark('H: the whole board comes back');
            await t.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'h', code: 'KeyH', windowsVirtualKeyCode: 72 }); await t.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'h', code: 'KeyH', windowsVirtualKeyCode: 72 });
            await t.run(3.4);
            await cut('look');
            await settle();
          }
          const act = JSON.parse(await t.eval(ACT));
          const movesBefore = await t.eval(`__movesDone`);
          log.push(K + ': ' + JSON.stringify(act));
          const part = age !== 0 ? '' : act.type === 'muster' && turn === 1 ? 'muster' : act.type === 'march' ? 'march' : act.type === 'vow' ? 'cards' : act.type === 'raid' ? (act.contested ? 'battle' : 'raidfree') : '';
          if (part && has(part)) {
            // the view a player would choose for this move
            const view = part === 'muster' ? `World.focus('${act.prov}', 66)` : part === 'raidfree' ? `World.focus('${act.prov}', 80)` : part === 'march' ?
              `(() => { World.focus('${act.from}', 74); const p = Object.assign({}, World.view.goal); World.focus('${act.to}', 74); const q = World.view.goal; World.view.flyTo({ x: (p.x + q.x) / 2, z: (p.z + q.z) / 2, dist: 74, yaw: 0, pitch: null, speed: 2.4 }); })()` : '';
            await rest(...({ muster: [1775, 640], march: [1250, 640], cards: [1180, 600], raidfree: [1250, 560], battle: [1200, 620] })[part]);      // muster: over the sky, so that the prompt reads "Your move"
            await rec(part);
            // the quiet game before the hand moves: the film's chapter card and first words lie over it
            if (t.recording) await t.run(({ muster: 5.9, battle: 1.4 })[part] || 0.35);
            await M('go');
            // the camera sets off (the game's own, as a player turns the wheel) and the hand follows at once; it has arrived
            // long before a province is clicked (the game's camera closes 2.4 of the way every second)
            if (view) { await t.eval(view + '; 1'); moved = true; await think(part === 'march' ? 0.5 : 0.9); }
            else await think(part === 'battle' ? 0.2 : 0.3);
          }
          if (act.type === 'vow') {
            if (stills) { await t.moveSel(`#hand .card[data-id="${act.card}"]`); await t.run(0.5); await S(K + '-vow-hover'); }     // the card lifts under the pointer
            await t.clickSel(`#hand .card[data-id="${act.card}"]`, 'swear this vow', { rest: 0.45 });
            await M('sworn');
            await t.run(0.45); await S(K + '-vow');
            await away(1180, 640, 0.55);
            await cut('cards', 2.2);
          } else if (act.type === 'rite') {
            if (stills) { await t.moveSel(`#hand .card[data-id="${act.card}"]`); await t.run(0.5); await S(K + '-rite-hover'); }
            await t.clickSel(`#hand .card[data-id="${act.card}"]`, 'invoke ' + act.name, { rest: 0.35 });
            if (act.eidolon) { await t.run(0.4); await S(K + '-summon-targets'); await think(0.3); await t.clickProv(act.prov); await t.run(0.35); await S(K + '-summon-light'); await t.run(0.9); await S(K + '-summoned'); }
            else { await t.run(0.4); await S(K + '-rite'); }
          } else if (act.type === 'muster') {
            await t.clickSel(`#reserve .res-chip.${act.kind}`, 'the ' + act.kind + ' in my reserve', { rest: 0.3 });
            await M('chosen');
            await t.run(0.4); await S(K + '-muster-targets');
            await think(0.45);
            await t.clickProv(act.prov, { rest: 0.3 });
            await M('placed');
            await t.run(0.25); await S(K + '-muster-light');
            await t.run(0.4); await S(K + '-muster-landed');
            await cut('muster', 2.4); await home();
            await t.run(0.5); await S(K + '-mustered');
          } else if (act.type === 'march') {
            const quick = t.recording ? { seconds: 0.5, rest: 0.18 } : { rest: 0.3 };
            await t.clickSel('#actMarch', 'March', quick);
            await M('march');
            await t.run(0.35); await S(K + '-march-from');
            await t.clickProv(act.from, t.recording ? { seconds: 0.45, rest: 0.18 } : { rest: 0.25 });
            await M('from');
            await t.run(0.35); await S(K + '-march-pick');
            for (const id of act.stay) { await t.clickUnit(id, t.recording ? { seconds: 0.32, rest: 0.12 } : { rest: 0.18 }); await M('stays'); await t.run(0.12); }
            await S(K + '-march-stay');
            await t.clickProv(act.to, t.recording ? { seconds: 0.45, rest: 0.2 } : { rest: 0.3 });
            await M('to');
            await t.run(0.45); await S(K + '-marching');
            await cut('march', 1.5); await home();
            await t.run(0.6); await S(K + '-marched');
          } else if (act.type === 'raid') {
            await t.clickSel('#actRaid', 'Raid', { rest: 0.3 });
            await M('raid');
            await t.run(0.4); await S(K + '-raid-targets');
            await think(0.45);
            await t.clickProv(act.prov, { rest: 0.3 });
            await M('province');
            if (!act.contested) { await t.run(0.5); await S(K + '-raid-free'); await cut('raidfree', 2.6); await home(); await t.run(0.9); await S(K + '-raid-free-after'); }
          } else {
            await t.clickSel('#actPass', 'Pass', { rest: 0.3 });
            await t.run(0.25);
            if (await t.eval(`document.querySelector('#actPass').classList.contains('armed')`)) { await S(K + '-pass-armed'); await think(0.5); await t.clickSel('#actPass', 'Really pass', { rest: 0.2 }); }
          }
          await t.until(`__movesDone > ${movesBefore} || window.__solgraveError`, 15);       // (a clip's tail may already have run into my next move)
        } else if (s.s === 'pick') {
          // ----- a fight I am in: my Clash card, face down -----
          fight++; picks++;
          const F = D + 'fight-' + fight;
          await M('sheet');
          await t.run(0.9);
          await park(); await S(F + '-pick');
          const pick = JSON.parse(await t.eval(`JSON.stringify((() => { const f = __fight(), g = __solgrave, setup = g.battleSetup(f.prov, f.raider); window.__f = f;
            const opts = HOWTO.outcomes(g, ME, setup).map(x => (x.id ? '+' + x.power : 'none') + ':' + x.result).join(' '); return { id: HOWTO.clash(g, ME, setup, __m), opts, prov: f.prov, raider: f.raider }; })())`));
          log.push(F + ': ' + JSON.stringify(pick));
          await think(1.3);
          await t.clickSel(pick.id ? `.b-picks .card[data-id="${pick.id}"]` : '.b-picks .btn', pick.id ? 'commit this card, face down' : 'commit no card', { rest: 0.35 });
          await M('committed');
          await t.run(0.75); await S(F + '-down');
          await t.until(`(__state()).s !== 'pick' && document.querySelectorAll('.b-card.flipped').length === document.querySelectorAll('.b-card.has').length`, 15);
          await M('turned');
          await t.run(0.75); await S(F + '-shown');
          await t.run(1.5); await S(F + '-clash');
        } else if (s.s === 'continue') {
          if (s.mine) {
            const F = D + 'fight-' + (picks ? fight : ++fight);
            picks = 0;
            await t.eval(`(() => { const f = __fight(), w = __solgrave.prov[f.prov].winner; __m.raids++; if (w === ME) __m.won++; if (w == null) __m.tie++; })()`);
            await M('result');
            await t.run(0.7);
            await park(); await S(F + '-result');
            await think(4.4);
            await t.clickSel('.b-foot .btn', 'Continue', { rest: 0.3 });
            await M('continue');
            await away(1210, 600, 0.5);
            await t.until(`(__state()).s !== 'continue'`, 15);
            await park(); await t.run(1.25); await S(F + '-after');
            await cut('battle', 1.0);
          } else {
            other++;
            await t.run(0.5); await S(D + 'others-' + other + '-result');
            await t.until(`(__state()).s !== 'continue'`, 15);
          }
        } else if (s.s === 'track') {
          const k = await t.eval(`HOWTO.track(__solgrave, ME)`);
          await t.run(0.6);
          await park(); await S(D + 'track');
          await think(0.8);
          const before = await t.eval(`(() => { const x = __solgrave.houses[ME].tracks; return x.flame + x.renown + x.host; })()`);
          await t.clickSel('.tp-btn:nth-child(' + (['flame', 'renown', 'host'].indexOf(k) + 1) + ')', 'raise ' + k, { rest: 0.3 });
          await t.until(`(() => { const x = __solgrave.houses[ME].tracks; return x.flame + x.renown + x.host; })() > ${before}`, 15);
          await t.run(0.5); await S(D + 'track-raised');
        } else if (s.s === 'ledger') {
          await M('ledger');
          await t.run(0.8);
          await park(); await S(D + 'ledger');
          await cut('nightfall', 2.4);
          await think(1.0);
          await t.clickSel('.ledger .btn', 'Onward', { rest: 0.3 });
          await t.until(`!document.querySelector('.ledger')`, 15);
          await t.run(0.3);
        }
      }
      // ---------- the end ----------
      await t.run(2.6);
      await park();
      await S('end', { log: await t.eval(`[...document.querySelectorAll('#log .log-line')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())`), did: log,
        sounds: await t.eval(`__cap.sounds.map(x => [Math.round(x.ms) / 1000, x.name])`), final: await t.eval(`__solgrave.finalScores().map(s => [SG.HOUSES[s.h].short, s.base, s.bonus, s.total])`) });
    } catch (e) { if (!(e instanceof Done)) throw e; }
  };
}

const boxes = '__boxes()', url = 'index.html?seed=' + SEED;
const shot = (seg, seconds, about, order) => ({ order, group: G, seconds, url, boxes, about, run: session(seg) });
const PARTS = (process.env.PARTS || 'title,draft,muster,closeups,march,cards,look,raidfree,battle,nightfall').split(',');      // in the order the game reaches them
export default {
  game: shot(null, 0, 'stills of the whole game (use --stills)', 200),
  d1: shot(PARTS, 84, 'every part below, in one pass through the First Dusk', 199),
  title: shot('title', 6.6, 'The title screen as the game opens it.', 201),
  draft: shot('draft', 14, 'The first draft: six cards are dealt; one is kept from each of five packs and the rest pass on; then the hand of five.', 201.5),
  muster: shot('muster', 7, 'My first move: a Blade is taken from the reserve and placed in Vigil Spires; it arrives in its shaft of light.', 202),
  closeups: shot('closeups', 12.8, 'Close views with the game\'s own camera: my Champion and two Blades in Vigil Spires, then the Glass Seraph a rival summoned into Glasswaste.', 203),
  march: shot('march', 7, 'A march: one Blade leaves Vigil Spires for Hollowmere, the others stay.', 204),
  cards: shot('cards', 4.5, 'A vow is sworn from the hand.', 205),
  look: shot('look', 9.5, 'Looking around: drag, scroll, right-drag, H.', 206),
  raidfree: shot('raidfree', 6, 'A raid nobody contests: Hollowmere.', 207),
  battle: shot('battle', 19, 'A contested raid on Vigil Spires: both sides lay a Clash card face down, the cards turn, the pieces fight, the result.', 208),
  nightfall: shot('nightfall', 14, 'The first Nightfall: the banner, the Umbra swallows Glasswaste, the ledger.', 209),
};
