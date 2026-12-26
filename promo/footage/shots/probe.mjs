// Solgrave footage — a framing aid, not a clip: single pictures of the world from a list of camera places.
//   PROBE_CAMS='[[x,y,z,dist,yaw,pitch],...]' [PROBE_URL=world.html?age=0&pieces=24] [PROBE_SETUP='js'] [PROBE_WAIT=2]
//   node promo/footage/capture.mjs probe --preview      -> promo/footage/_work/preview/probe.jpg
// PROBE_SETUP may use the staging helpers of shots/anim.mjs: put(house, kind, province, seat), summon(...), DEV.sync()
import { CLEAN } from './world.mjs';
import { STAGE } from './anim.mjs';
// the size of every kind of figure as the game draws it (a preview-only aid): node promo/footage/capture.mjs sizes --preview
const BOX = `(id => { const r = World.figures.units.get(id); if (!r) return null; r.g.updateMatrixWorld(true); let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  r.model.traverse(o => { if (!o.isMesh || !o.visible || o.renderOrder === 30) return; o.geometry.computeBoundingBox(); const b = o.geometry.boundingBox;
    for (let k = 0; k < 8; k++) { const v = b.min.clone(); if (k & 1) v.x = b.max.x; if (k & 2) v.y = b.max.y; if (k & 4) v.z = b.max.z; v.applyMatrix4(o.matrixWorld);
      lo = [Math.min(lo[0], v.x), Math.min(lo[1], v.y), Math.min(lo[2], v.z)]; hi = [Math.max(hi[0], v.x), Math.max(hi[1], v.y), Math.max(hi[2], v.z)]; } });
  const p = r.g.position; return { foot: +p.y.toFixed(2), top: +(hi[1] - p.y).toFixed(1), wide: +(hi[0] - lo[0]).toFixed(1), deep: +(hi[2] - lo[2]).toFixed(1), left: +(lo[0] - p.x).toFixed(1), right: +(hi[0] - p.x).toFixed(1), turn: +r.g.rotation.y.toFixed(2) }; })`;
const KINDS = [['vael', 'champion'], ['vael', 'blade'], ['morrow', 'champion'], ['morrow', 'blade'], ['thorne', 'champion'], ['thorne', 'blade'], ['ilex', 'champion'], ['ilex', 'blade'],
  ['vael', 'Cinder Hound', 2], ['ilex', 'Glass Seraph', 3], ['morrow', 'Umbral Stag', 4], ['thorne', 'Pyre Wyrm', 5], ['vael', 'Solar Colossus', 7], ['morrow', 'Eclipse Moth', 2]];
export default {
  sizes: {
    order: 9998, seconds: 1, manual: true, url: 'world.html?age=0&pieces=0',
    about: 'measuring aid (preview only): the size of each figure',
    async run(t) {
      for (const [h, k, str] of KINDS) {
        const id = await t.eval(`${CLEAN} ${STAGE} DEV.game.houses.forEach(x => { x.units = x.units.filter(u => u.kind !== 'eidolon'); x.units.forEach(u => { u.loc = 'reserve'; }); }); ${str ? `summon('${h}', ${JSON.stringify(k)}, ${str}, 'sunwell', 4)` : `put('${h}', '${k}', 'sunwell', 4)`}`);
        await t.eval(`DEV.sync(); 1`);
        await t.run(1.2);
        console.log(`${(h + ' ' + k).padEnd(22)} ${JSON.stringify(await t.eval(`${BOX}(${JSON.stringify(id)})`))}`);
      }
      await t.begin(); await t.frames(1); await t.snap();
    },
  },
  probe: {
    order: 9999, seconds: 1, manual: true, url: process.env.PROBE_URL || 'world.html?age=0&pieces=24',
    about: 'framing aid (preview only)',
    async run(t) {
      await t.eval(`${CLEAN} ${STAGE} ${process.env.PROBE_SETUP || ''}; 1`);
      await t.run(+(process.env.PROBE_WAIT || 2));
      await t.begin();
      for (const c of JSON.parse(process.env.PROBE_CAMS || (process.env.PROBE_LOOK ? '[]' : '[[0,1.5,-3,172,0,0.8]]'))) {
        await t.eval(`__rig.on(s => ({ x: ${c[0]}, y: ${c[1]}, z: ${c[2]}, dist: ${c[3]}, yaw: ${c[4]}, pitch: ${c[5]} }), 0)`);
        await t.frames(2);
        await t.snap();
      }
      // PROBE_LOOK='[[camera x,y,z, target x,y,z],...]': the same, given as where the camera stands and what it looks at
      for (const c of JSON.parse(process.env.PROBE_LOOK || '[]')) {
        await t.eval(`__rig.on(s => __rig.look(${c.join(',')}), 0)`);
        await t.frames(2);
        await t.snap();
      }
    },
  },
};
