// Solgrave footage — the world on its own (world.html: the real 3D world, the real figures, no panels).
// Each shot: url, seconds, about (for MANIFEST.md), and run(t), which stages the world and records one continuous take.
const G1 = 'Group 1: the world and its animations';

// what every world shot does first: no frames-a-second line, no name plates
export const CLEAN = `document.getElementById('stat').style.display = 'none'; World.showLabels(false);`;

export default {
  'world-title': { size: 'hero',
    order: 101, group: G1, seconds: 12, still: 3,
    url: 'world.html?age=0&pieces=0',
    about: 'The title view of the world, set exactly as the game\'s title screen sets it (World.titleView, the title screen\'s light and its framing with room at the top): the island against the dying, eclipsed sun, the Sunwell\'s pillar of light, birds, the sea of mist; the game\'s own slow orbit. No pieces, as on the title screen.',
    async run(t) {
      await t.eval(`${CLEAN} World.setAge(3, true); World.setInsets({ top: Math.round(innerHeight * 0.2), bottom: 0, left: 0, right: 0 }); World.titleView(); 1`);
      await t.run(2);
      await t.begin({ lead: 0.5 });
      await t.run(12);
    },
  },
  'world-overview': { size: 'hero',
    order: 102, group: G1, seconds: 12, still: 6,
    url: 'world.html?age=0&pieces=24',
    about: 'The whole island from above in the light of the First Dusk, 24 pieces of the four houses standing on it; a slow, steady turn of 30 degrees.',
    caveat: 'Camera moved by the capture tool (a player can reach this view with the ◎ button and a right-drag). The pieces are placed by world.html, not by a game.',
    async run(t) {
      await t.eval(`${CLEAN} 1`);
      await t.run(2);
      await t.begin({ lead: 0.5, rig: `s => ({ x: 0, y: 1.5, z: -1.5, dist: 146, yaw: -0.262 + 0.524 * s / 12, pitch: 0.78 })` });
      await t.run(12);
    },
  },
};
