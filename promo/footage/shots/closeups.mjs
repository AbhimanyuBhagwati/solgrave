// Solgrave footage — the figures close: the pieces of each house, and each of the six summoned creatures
// (world.html: the real world and figures, no panels). They stand and breathe; the camera passes slowly.
//
// Where the camera can stand: the game shows a piece's shape, in its house's colour, through any scenery that stands in
// front of it, so a low camera among the trees draws coloured shapes over the figures' feet. Two places are clear:
//   - the Sunwell's own stone ring: figures on its northern seats, camera on its southern rim, about 22 units away;
//   - the first seats of Glasswaste, seen from the ring between two of its gold posts, 21 to 33 units away.
// Sizes (measured with `capture.mjs sizes --preview`): a Blade stands 10 units tall, a Champion 12 to 14, the creatures
// 5 (the Hound, 12 long) to 17 (the Colossus); the picture came out about 0.54 units tall for every unit of distance.
import { CLEAN } from './world.mjs';
import { STAGE } from './anim.mjs';
const G3 = 'Group 3: the figures close';
const CAM = 'Camera placed and moved by the capture tool, far closer and lower than the game\'s own views. Staged in world.html (the real world and figures, no game running); the figures were put on their seats for the shot. Drawn with the full sculpt of every figure (lod=0).';
const HOUSES = { vael: 'Vael (gold)', morrow: 'Morrow (violet)', thorne: 'Thorne (red)', ilex: 'Ilex (teal)' };

// a house: a Blade, the Champion and a second Blade on the Sunwell's northern seats; the camera travels along the southern rim, looking up at them
const house = (order, id) => ({
  order, group: G3, seconds: 8, still: 3.4,
  url: 'world.html?age=0&pieces=0',
  about: `The pieces of House ${HOUSES[id]} close, from low down: a Blade, then the Champion, then the Sunwell's pillar of light with a second Blade beyond it, as the camera travels slowly from left to right along the Sunwell's rim. They stand and breathe; the crystals of Glasswaste and the Sunwell's gold posts are behind them.`,
  caveat: CAM + ' The pieces fill the picture: the first Blade is nearer than the Champion and is cut off at the knees, the Champion at the ankles.',
  async run(t) {
    await t.eval(`${CLEAN} ${STAGE} put('${id}', 'blade', 'sunwell', 2); put('${id}', 'champion', 'sunwell', 3); put('${id}', 'blade', 'sunwell', 4); DEV.sync(); 1`);
    await t.run(3);
    await t.begin({ lead: 0.5, rig: `s => { const R = __rig, k = R.ss(-1.2, 9.2, s); return R.look(R.mix(-6.3, -1.3, k), 5.2, R.mix(13.4, 13.6, k), R.mix(-8.0, 0.4, k), 9.5, -9); }` });
    await t.run(8);
  },
});
// a creature: alone on the first seat of Glasswaste, seen from the Sunwell's ring; the camera rises slowly in front of it
//   h: its height; far: true for the tallest, seen from the far side of the ring between two gold posts; near: for the lowest
const creature = (order, name, str, id, h, o = {}) => ({
  order, group: G3, seconds: 7, still: 3.5,
  url: 'world.html?age=0&pieces=0',
  about: `The ${name}, close: the creature a Rite summons (strength ${str}), in the colour of House ${HOUSES[id].split(' ')[0]}, standing and breathing among the crystals of Glasswaste as the camera rises slowly in front of it${o.far ? ', between two of the Sunwell\'s gold posts' : ''}.`,
  caveat: CAM + ' The coloured wedges at the front of its base are the game\'s own: where a rock stands in front of a piece, the game shows the hidden part through it in the house\'s colour.' + (o.far ? ' The glow at the left edge is the Sunwell\'s pillar of light.' : ''),
  async run(t) {
    await t.eval(`${CLEAN} ${STAGE} summon('${id}', ${JSON.stringify(name)}, ${str}, 'glasswaste', 1); DEV.sync(); 1`);
    await t.run(3);
    const [cx0, cx1, cz0, cz1, up0, up1] = o.far ? [8.8, 8.4, 12.3, 11.9, 3.0, 6.2] : o.near ? [8.3, 7.8, -2.4, -3.4, 2.4, 4.8] : [8.5, 8.0, 3.4, 2.4, 3.0, 6.6];
    await t.begin({ lead: 0.5, rig: `s => { const R = __rig, k = R.ss(-1.2, 8.2, s), y0 = World.L.sites.glasswaste[1].y; return R.look(R.mix(${cx0}, ${cx1}, k), y0 + R.mix(${up0}, ${up1}, k), R.mix(${cz0}, ${cz1}, k), ${o.far ? 5.0 : 4.1}, y0 + ${(h * (o.aim || 0.5)).toFixed(2)}, -22.1); }` });
    await t.run(7);
  },
});

export default {
  'house-vael': house(140, 'vael'),
  'house-morrow': house(141, 'morrow'),
  'house-thorne': house(142, 'thorne'),
  'house-ilex': house(143, 'ilex'),
  'creature-cinder-hound': creature(150, 'Cinder Hound', 2, 'vael', 5.3, { near: true, aim: 0.62 }),
  'creature-glass-seraph': creature(151, 'Glass Seraph', 3, 'ilex', 10.7),
  'creature-umbral-stag': creature(152, 'Umbral Stag', 4, 'morrow', 10.6, { aim: 0.56 }),
  'creature-pyre-wyrm': creature(153, 'Pyre Wyrm', 5, 'thorne', 11.1),
  'creature-solar-colossus': creature(154, 'Solar Colossus', 7, 'vael', 16.6, { far: true }),
  'creature-eclipse-moth': creature(155, 'Eclipse Moth', 2, 'morrow', 9.1, { aim: 0.53 }),
};
