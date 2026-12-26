// Solgrave footage — the seven provinces, one slow low move past each, with pieces of a house standing there
// (world.html: the real world and figures, no panels). The island is built to be seen from the south, so every camera
// stands south of its province and looks north.
import { CLEAN } from './world.mjs';
import { STAGE } from './anim.mjs';
const G2 = 'Group 2: the provinces';
const CAM = 'Camera placed and moved by the capture tool, lower than the game\'s own views. Staged in world.html (the real world and figures, no game running); the pieces were put on the province\'s seats for the shot. Where trees or rocks stand in front of a piece, the game shows the hidden part of it through them in the house\'s colour (its own way of never hiding a piece); from this low it shows at some pieces\' feet, most of all among the firs of Vigil Spires.';

// who stands where: [house, kind, seat]
const shot = (order, id, name, pieces, rig, what) => ({
  order, group: G2, seconds: 7, still: 3.5,
  url: 'world.html?age=0&pieces=0',
  about: `${name}: a slow, low move past the province and its landmark. ${what}`,
  caveat: CAM,
  async run(t) {
    await t.eval(`${CLEAN} ${STAGE} ${pieces.map(([h, k, s]) => `put('${h}', '${k}', '${id}', ${s});`).join(' ')} DEV.sync(); 1`);
    await t.run(3);
    await t.begin({ lead: 0.5, rig });
    await t.run(7);
  },
});

export default {
  'world-sunwell': shot(130, 'sunwell', 'The Sunwell (the centre)', [['morrow', 'champion', 1], ['vael', 'champion', 0], ['thorne', 'champion', 6], ['ilex', 'champion', 5]],
    `s => ({ x: 0, y: 6.5, z: 0.5, dist: 38 - 0.4 * s, yaw: 0.3 + 0.04 * s, pitch: 0.3 - 0.006 * s })`,
    'The four Champions stand on its stone ring on either side of the shaft of light: Morrow and Vael on the left, Thorne and Ilex on the right.'),
  'world-glasswaste': shot(131, 'glasswaste', 'Glasswaste (north)', [['vael', 'champion', 1], ['vael', 'blade', 0], ['vael', 'blade', 3]],
    `s => ({ x: 0, y: 6, z: -33, dist: 50 - 0.4 * s, yaw: 0.6 - 0.026 * s, pitch: 0.26 })`,
    'A Vael Champion and two Blades stand among the crystals; seen from over the Sunwell.'),
  'world-cinderreach': shot(132, 'cinderreach', 'Cinderreach (north-east)', [['thorne', 'champion', 1], ['thorne', 'blade', 0], ['thorne', 'blade', 3]],
    `s => ({ x: 30, y: 6, z: -16, dist: 50 - 0.4 * s, yaw: -0.5 + 0.03 * s, pitch: 0.25 })`,
    'A Thorne Champion and two Blades stand below the volcano.'),
  'world-orchards': shot(133, 'orchards', 'The Pale Orchards (south-east)', [['ilex', 'champion', 3], ['ilex', 'blade', 0], ['ilex', 'blade', 2]],
    `s => ({ x: 28, y: 5, z: 17, dist: 46 - 0.4 * s, yaw: -0.34 + 0.026 * s, pitch: 0.26 })`,
    'An Ilex Champion and two Blades stand among the pale trees.'),
  'world-hollowmere': shot(134, 'hollowmere', 'Hollowmere (south)', [['morrow', 'champion', 0], ['morrow', 'blade', 1], ['morrow', 'blade', 2]],
    `s => ({ x: 0, y: 4, z: 29, dist: 46 - 0.4 * s, yaw: 0.34 - 0.026 * s, pitch: 0.26 })`,
    'A Morrow Champion and two Blades stand by the lake, the Sunwell\'s light behind them.'),
  'world-spires': shot(135, 'spires', 'Vigil Spires (south-west)', [['vael', 'champion', 2], ['vael', 'blade', 0], ['vael', 'blade', 3]],
    `s => ({ x: -26, y: 6, z: 15, dist: 46 - 0.4 * s, yaw: 0.14 - 0.03 * s, pitch: 0.31 })`,
    'A Vael Champion and two Blades stand among the dark firs.'),
  'world-saltgrave': shot(136, 'saltgrave', 'Saltgrave (north-west)', [['ilex', 'champion', 0], ['ilex', 'blade', 1], ['ilex', 'blade', 2]],
    `s => ({ x: -29, y: 6, z: -17, dist: 50 - 0.4 * s, yaw: 0.42 - 0.03 * s, pitch: 0.33 })`,
    'An Ilex Champion and two Blades stand on the salt flats.'),
};
