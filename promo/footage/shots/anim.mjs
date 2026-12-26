// Solgrave footage — the figures' animations, close (world.html: the real world and figures, no panels).
// Staged the way test/world-motion.mjs stages them: pieces are set on seats in the rules object and the world is told to match it.
import { CLEAN } from './world.mjs';
const G1 = 'Group 1: the world and its animations';
const CAM = 'Camera placed by the capture tool, closer than the game\'s own views. Staged in world.html (the real world and figures, no game running): the moment is the shot\'s, not a game\'s. The sound cues in the events file are where the game plays those effects.';

// page-side helpers: put(house, kind, province, seat) takes a piece from that house's reserve and stands it on a seat;
// move(id, province, seat) marches one; kill(id) sends one to the Pyre; doom(province) names the province the Umbra has marked;
// summon(house, name, strength, province, seat) adds a creature the way the rules do when a Rite summons one
export const STAGE = `
  window.put = (hid, kind, prov, slot) => { const g = DEV.game, h = g.houses.find(x => x.id === hid), u = h.units.find(x => x.loc === 'reserve' && x.kind === kind); u.loc = prov; u.slot = slot; return u.id; };
  window.unit = id => DEV.game.allUnits().find(u => u.id === id);
  window.move = (id, prov, slot) => { const u = unit(id); u.loc = prov; u.slot = slot; };
  window.kill = id => { const u = unit(id); u.loc = 'pyre'; u.slot = -1; };
  window.doom = id => { DEV.game.doom[DEV.game.age] = id; };
  window.summon = (hid, name, str, prov, slot) => { const g = DEV.game, h = g.houses.find(x => x.id === hid), u = { id: h.id + '-e' + ++h.eidolons, owner: h.idx, kind: 'eidolon', name, base: str, cost: 2, deathLight: 0, loc: prov, slot }; h.units.push(u); return u.id; };
  World.on('blow', (n, last) => __cap.mark(last ? 'the last blow lands' : 'blow ' + (n + 1) + ' lands', { sound: 'clash', vol: last ? 1 : 0.5 }));
`;

export default {
  'anim-muster': {
    order: 110, group: G1, seconds: 5, still: 1.75,
    url: 'world.html?age=0&pieces=0',
    about: 'Muster, close: a Vael Champion arrives in a shaft of gold light on a seat in Glasswaste, drops, and lands with dust and a ring of light; a second and a half later a Vael Blade lands behind it to the right. A second of calm before and after. Seen from the Sunwell, between two of its gold posts.',
    caveat: CAM,
    async run(t) {
      await t.eval(`${CLEAN} ${STAGE} 1`);
      await t.run(2);
      await t.begin({ lead: 0.5, rig: `s => ({ x: 2.5, y: 8, z: -22.1, dist: 30 - 0.5 * s, yaw: 0.12 + 0.008 * s, pitch: 0.11 })` });
      await t.run(1);
      await t.mark('the Champion is mustered: the shaft of light', 'muster');
      await t.eval(`put('vael', 'champion', 'glasswaste', 1); DEV.sync(); 1`);
      await t.run(0.52); await t.mark('the Champion lands');
      await t.run(1.08);
      await t.mark('a Blade is mustered: the shaft of light', 'muster');
      await t.eval(`put('vael', 'blade', 'glasswaste', 3); DEV.sync(); 1`);
      await t.run(0.52); await t.mark('the Blade lands');
      await t.run(1.88);
    },
  },
  'anim-march': {
    order: 111, group: G1, seconds: 4.7, still: 1.55,
    url: 'world.html?age=0&pieces=0',
    about: 'March: three Ilex pieces (a Champion and two Blades) leap from the Sunwell to Hollowmere, toward the viewer, and land round the lake with puffs of dust; the camera tilts down and draws back with them. A second of calm before and after.',
    caveat: CAM,
    async run(t) {
      await t.eval(`${CLEAN} ${STAGE} window.ids = [put('ilex', 'champion', 'sunwell', 0), put('ilex', 'blade', 'sunwell', 1), put('ilex', 'blade', 'sunwell', 6)]; DEV.sync(); 1`);
      await t.run(3);
      await t.begin({ lead: 0.5, rig: `s => { const R = __rig, k = R.ss(0.9, 2.5, s); return R.look(R.mix(3, 0, k), R.mix(15, 21, k), R.mix(44, 64.5, k) - 0.3 * s, R.mix(0, 0, k), R.mix(5.5, 4.6, k), R.mix(9, 27, k)); }` });
      await t.run(1);
      await t.mark('the march begins', 'march');
      await t.eval(`move(ids[0], 'hollowmere', 0); move(ids[1], 'hollowmere', 3); move(ids[2], 'hollowmere', 2); DEV.sync(); 1`);
      await t.until(`World.settled()`, 4);
      await t.mark('the last piece has landed');
      await t.run(2.6);
    },
  },
  'anim-fight': {
    order: 112, group: G1, seconds: 6.5, still: 2.33,
    url: 'world.html?age=0&pieces=0',
    about: 'A fight on the Sunwell, both sides in view: Vael (gold, left: Champion and Blade) and Thorne (red, right: Champion and Blade) turn on each other, draw back, charge, and trade three blows with sparks, rings and flashes; at the last blow the Vael pieces are struck down and their light rises, and the Thorne pieces step back and cheer. Run in the order the game runs a raid (World.clash, the losers fall at the last blow, World.cheer 1.1 s later). The camera shakes at each blow, as it does in the game.',
    caveat: CAM,
    async run(t) {
      await t.eval(`${CLEAN} ${STAGE} window.lose = [put('vael', 'champion', 'sunwell', 0), put('vael', 'blade', 'sunwell', 1)]; put('thorne', 'champion', 'sunwell', 6); put('thorne', 'blade', 'sunwell', 5); DEV.sync(); 1`);
      await t.run(3);
      await t.begin({ lead: 0.5, rig: `s => ({ x: 0.3, y: 5.6, z: 1.5, dist: 37.5 - 0.35 * s, yaw: 0.425 + 0.008 * s, pitch: 0.38 })` });
      await t.run(1);
      await t.mark('the fight begins: they turn, draw back and charge');
      await t.eval(`window.fought = false; World.clash('sunwell').then(() => { lose.forEach(kill); DEV.sync(); __cap.mark('the losers are struck down'); setTimeout(() => { World.cheer('sunwell'); __cap.mark('the victors cheer'); }, 1100); setTimeout(() => { World.atEase(); window.fought = true; }, 2300); }); 1`);
      await t.until(`window.fought`, 8);
      await t.run(1.4);
    },
  },
  'anim-fall': {
    order: 113, group: G1, seconds: 6.5, still: 3.3,
    url: 'world.html?age=0&pieces=0',
    about: 'Pieces struck down, close: three Morrow pieces (purple: a Champion between two Blades) fight two Ilex pieces on the Sunwell; at the third blow each Morrow piece topples over the edge of its base, lies a moment, and its light rises in a shaft. A second of calm before, and the empty seats after. The camera shakes at each blow, as it does in the game.',
    caveat: CAM,
    async run(t) {
      await t.eval(`${CLEAN} ${STAGE} window.lose = [put('morrow', 'champion', 'sunwell', 6), put('morrow', 'blade', 'sunwell', 0), put('morrow', 'blade', 'sunwell', 5)]; put('ilex', 'champion', 'sunwell', 2); put('ilex', 'blade', 'sunwell', 4); DEV.sync(); 1`);
      await t.run(3);
      await t.begin({ lead: 0.5, rig: `s => ({ x: 3, y: 6.2, z: 2, dist: 36 - 0.25 * s, yaw: 0.6 - 0.008 * s, pitch: 0.38 })` });
      await t.run(1);
      await t.mark('the fight begins');
      await t.eval(`window.fought = false; World.clash('sunwell').then(() => { lose.forEach(kill); DEV.sync(); __cap.mark('the pieces are struck down'); setTimeout(() => { World.atEase(); window.fought = true; }, 1700); }); 1`);
      await t.until(`window.fought`, 8);
      await t.run(1);
    },
  },
  'anim-swallow': {
    order: 114, group: G1, seconds: 8.5, still: 4.2,
    url: 'world.html?age=0&pieces=0',
    about: 'The Umbra swallows a province: darkness floods the Pale Orchards, the ground shakes, and the land falls away into the mist with its trees, its colonnade and the four pieces standing on it (a Thorne Champion and Blade, a Morrow Blade, a Vael Blade); violet bursts, then the gap where the province was. Three pieces in other provinces stay where they are. Run as the game runs Nightfall (World.swallow).',
    caveat: CAM,
    async run(t) {
      await t.eval(`${CLEAN} ${STAGE} doom('orchards'); put('thorne', 'champion', 'orchards', 0); put('thorne', 'blade', 'orchards', 1); put('morrow', 'blade', 'orchards', 2); put('vael', 'blade', 'orchards', 3); put('ilex', 'champion', 'sunwell', 6); put('ilex', 'blade', 'hollowmere', 0); put('vael', 'champion', 'cinderreach', 1); DEV.sync(); 1`);
      await t.run(3);
      await t.begin({ lead: 0.5, rig: `s => ({ x: 23, y: 2.5, z: 13, dist: 69 + 0.8 * s, yaw: 0.36 + 0.012 * s, pitch: 0.43 })` });
      await t.run(1);
      await t.mark('the Umbra takes the province', 'swallow');
      await t.eval(`window.gone = false; World.swallow('orchards', () => { DEV.game.swallow(); DEV.sync(); __cap.mark('the pieces sink and the land falls'); }).then(() => { window.gone = true; }); 1`);
      await t.until(`window.gone`, 10);
      await t.run(2);
    },
  },
};
