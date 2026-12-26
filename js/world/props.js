// Solgrave — everything that stands on the land: trees, rocks, crystals, rock towers, ruins, the seats pieces stand on, landmarks.
// Where each thing goes is decided here once, from a fixed seed. Each kind is drawn "instanced" (one draw call for all its copies).
// Until a model file exists for a kind, a simple stand-in shape built here is shown in its place.
import * as THREE from 'three';
import * as L from './land.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const col = h => new THREE.Color(h);
const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), S = new THREE.Vector3(), E = new THREE.Euler();

// ---------- stand-in shapes ----------
function part(geo, o = {}) {
  if (o.rough) {
    const p = geo.attributes.position, seed = o.seed || 1;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const h = k => L.hash2(Math.round(x * 53) + k * 7, Math.round(y * 59) + Math.round(z * 61), seed + k) - 0.5;
      p.setXYZ(i, x + h(1) * o.rough, y + h(2) * o.rough, z + h(3) * o.rough);
    }
  }
  const s = o.s || [1, 1, 1], r = o.r || [0, 0, 0], t = o.t || [0, 0, 0];
  geo.applyMatrix4(M4.compose(V.set(t[0], t[1], t[2]), Q.setFromEuler(E.set(r[0], r[1], r[2])), S.set(s[0], s[1], s[2])));
  if (geo.index) geo = geo.toNonIndexed();
  geo.deleteAttribute('uv');
  geo.computeVertexNormals();
  geo.computeBoundingBox();
  const p = geo.attributes.position, y0 = geo.boundingBox.min.y, y1 = Math.max(geo.boundingBox.max.y, y0 + 1e-3);
  const a = col(o.c || '#888'), b = col(o.c2 || o.c || '#888'), c = new Float32Array(p.count * 3), tc = new THREE.Color();
  for (let i = 0; i < p.count; i++) { tc.copy(a).lerp(b, (p.getY(i) - y0) / (y1 - y0)); c[i * 3] = tc.r; c[i * 3 + 1] = tc.g; c[i * 3 + 2] = tc.b; }
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
  return geo;
}
const ico = (r, d = 1) => new THREE.IcosahedronGeometry(r, d);
const cyl = (rt, rb, h, n = 6) => new THREE.CylinderGeometry(rt, rb, h, n);
const cone = (r, h, n = 6) => new THREE.ConeGeometry(r, h, n);
const join = list => mergeGeometries(list, false);
const STANDIN = {
  'tree-orchard': s => join([part(cyl(0.16, 0.3, 2.8), { t: [0, 1.4, 0], c: '#4f3f35', c2: '#6b5648' }),
    part(ico(1), { rough: 0.3, seed: s, s: [2.0, 1.5, 2.0], t: [0, 4.1, 0], c: '#c79fb0', c2: '#fdf1f5' }),
    part(ico(1), { rough: 0.3, seed: s + 1, s: [1.35, 1.1, 1.35], t: [1.15, 3.4, 0.35], c: '#c79fb0', c2: '#f7e4ec' }),
    part(ico(1), { rough: 0.3, seed: s + 2, s: [1.25, 1.0, 1.25], t: [-0.95, 3.6, -0.6], c: '#c79fb0', c2: '#f7e4ec' })]),
  'tree-dusk': s => join([part(cyl(0.14, 0.26, 2.2, 5), { t: [0, 1.1, 0], c: '#33271f', c2: '#4a3a2e' }),
    part(cone(1.35, 3.3, 7), { rough: 0.12, seed: s, t: [0, 3.2, 0], c: '#17302d', c2: '#35604f' }),
    part(cone(1.05, 2.9, 7), { rough: 0.12, seed: s + 1, t: [0, 4.9, 0], c: '#1b3833', c2: '#3d6c58' }),
    part(cone(0.68, 2.3, 7), { rough: 0.1, seed: s + 2, t: [0, 6.4, 0], c: '#204039', c2: '#4a7c63' })]),
  'tree-dead': s => join([part(cyl(0.08, 0.28, 4.8, 5), { rough: 0.1, seed: s, t: [0, 2.4, 0], c: '#3d342d', c2: '#5e5246' }),
    part(cyl(0.04, 0.1, 2.2, 4), { t: [0.7, 3.6, 0], r: [0, 0, -0.9], c: '#5a4e43' }), part(cyl(0.04, 0.1, 1.9, 4), { t: [-0.6, 4.2, 0.2], r: [0.2, 0, 0.8], c: '#5a4e43' }),
    part(cyl(0.03, 0.08, 1.6, 4), { t: [0.1, 4.9, -0.5], r: [-0.7, 0, 0.1], c: '#5a4e43' })]),
  'tree-ember': s => join([part(cyl(0.08, 0.3, 4.4, 5), { rough: 0.1, seed: s, t: [0, 2.2, 0], c: '#120f0e', c2: '#2b2422' }),
    part(cyl(0.04, 0.1, 2.0, 4), { t: [0.65, 3.4, 0], r: [0, 0, -0.9], c: '#2b2422' }), part(cyl(0.04, 0.1, 1.8, 4), { t: [-0.55, 3.9, 0.2], r: [0.2, 0, 0.8], c: '#2b2422' }),
    part(ico(0.2, 0), { t: [1.45, 4.05, 0], c: '#ff9a3d' }), part(ico(0.2, 0), { t: [-1.2, 4.5, 0.4], c: '#ff7a2a' }), part(ico(0.18, 0), { t: [0, 4.6, 0], c: '#ffb04d' })]),
  bush: s => part(ico(1), { rough: 0.35, seed: s, s: [1, 0.7, 1], t: [0, 0.55, 0], c: '#33502c', c2: '#6c884c' }),
  reed: s => join([0, 1, 2, 3, 4, 5, 6].map(i => part(cone(0.05, 2.0 + (i % 3) * 0.3, 4), { t: [Math.cos(i * 0.9 + s) * 0.35, 1.0 + (i % 3) * 0.15, Math.sin(i * 0.9 + s) * 0.35],
    r: [Math.sin(i * 2.1) * 0.12, 0, Math.cos(i * 1.7) * 0.12], c: '#4f5c33', c2: '#b9ac72' }))),
  rock: s => part(ico(1), { rough: 0.38, seed: s, s: [1, 0.72, 0.9], t: [0, 0.45, 0], c: '#5d5852', c2: '#8d877f' }),
  crystal: s => join([0, 1, 2, 3].map(i => part(cone(0.42 - i * 0.06, 3.4 - i * 0.6, 6), { t: [Math.cos(i * 1.9 + s) * 0.5 * (i > 0), 1.6 - i * 0.25, Math.sin(i * 1.9 + s) * 0.5 * (i > 0)],
    r: [Math.sin(i * 2.3 + s) * 0.3 * (i > 0), 0, Math.cos(i * 1.3 + s) * 0.3 * (i > 0)], c: '#7fb2cc', c2: '#eaf7fc' }))),
  spire: s => join([part(cyl(2.0, 2.9, 5.2, 9), { rough: 0.5, seed: s, t: [0, 2.6, 0], c: '#443e55', c2: '#5d576e' }),
    part(cyl(1.5, 2.1, 5, 9), { rough: 0.45, seed: s + 1, t: [0.2, 7.4, 0.1], c: '#514b62', c2: '#6c667d' }),
    part(cyl(1.0, 1.6, 4.4, 8), { rough: 0.4, seed: s + 2, t: [-0.1, 11.8, -0.2], c: '#5a546b', c2: '#7a748b' }),
    part(cyl(0.45, 1.05, 3.4, 7), { rough: 0.3, seed: s + 3, t: [0.1, 15.4, 0], c: '#655f76', c2: '#8a849b' }),
    part(cyl(1.15, 1.2, 0.3, 8), { rough: 0.15, seed: s + 4, t: [0, 9.95, 0], c: '#4d6a3f' }), part(cyl(0.5, 0.52, 0.25, 7), { t: [0.1, 17.2, 0], c: '#5b7a48' })]),
  salt: s => join([0, 1, 2].map(i => part(cyl(0.12, 0.6 - i * 0.12, 2.6 - i * 0.7, 6), { rough: 0.18, seed: s + i, t: [Math.cos(i * 2.2 + s) * 0.6 * (i > 0), 1.3 - i * 0.35, Math.sin(i * 2.2 + s) * 0.6 * (i > 0)],
    c: '#cfc8bc', c2: '#fbf9f4' }))),
  basalt: s => join([0, 1, 2, 3, 4].map(i => part(cyl(0.5, 0.5, 1.4 + ((i * 7 + s) % 5) * 0.75, 6), { t: [Math.cos(i * 1.257) * 0.82 * (i > 0), 0.7 + ((i * 7 + s) % 5) * 0.375, Math.sin(i * 1.257) * 0.82 * (i > 0)],
    c: '#121012', c2: '#3b3739' }))),
  bones: s => join([0, 1, 2, 3].map(i => part(new THREE.TorusGeometry(2.6 - i * 0.25, 0.2, 5, 14, Math.PI), { t: [0, -0.2, -3.6 + i * 2.4], c: '#bfb8a8', c2: '#f1ecdf' }))),
  site: () => join([part(cyl(2.3, 2.42, 0.18, 28), { t: [0, 0.09, 0], c: '#3f3a47', c2: '#5a5463' }),
    part(new THREE.TorusGeometry(1.75, 0.07, 4, 32), { r: [Math.PI / 2, 0, 0], s: [1, 1, 0.5], t: [0, 0.185, 0], c: '#e0ad4c' })]),
  landmark: s => join([part(cyl(1.7, 2.6, 8, 8), { rough: 0.25, seed: s, t: [0, 4, 0], c: '#3d3745', c2: '#6a6472' }), part(cone(2.5, 3.6, 8), { t: [0, 9.8, 0], c: '#5a3f38', c2: '#8a6a52' }),
    part(ico(0.5, 0), { t: [0, 11.9, 0], c: '#ffc266' })]),
  'sunwell-ring': () => {
    const prof = [[7.0, 0], [7.0, 0.5], [7.7, 0.5], [7.7, 0.3], [12.0, 0.3], [12.0, 0.0]].map(p => new THREE.Vector2(p[0], p[1]));
    const g = [part(new THREE.LatheGeometry(prof, 64), { c: '#352f3d', c2: '#4b4454' })];
    const hs = [2.0, 5.6, 10.2, 10.8, 10.2, 5.6, 2.0];     // from the near side round the back: stumps, mid, tall
    for (let k = 0; k < 7; k++) {
      const a = (64.3 + k * 51.43 + 0) * Math.PI / 180, ang = [64.3, 12.9, 321.4, 270, 218.6, 167.1, 115.7][k] * Math.PI / 180, h = hs[k];
      g.push(part(new THREE.BoxGeometry(1.5, h, 1.1), { rough: 0.12, seed: k + 3, t: [Math.cos(ang) * 13.3, h / 2, Math.sin(ang) * 13.3], r: [0, -ang + Math.PI / 2, 0], c: '#2c2734', c2: '#5e566a' }));
      if (h > 3) g.push(part(new THREE.BoxGeometry(1.6, 0.22, 1.2), { t: [Math.cos(ang) * 13.3, h * 0.72, Math.sin(ang) * 13.3], r: [0, -ang + Math.PI / 2, 0], c: '#e2b052' }));
      void a;
    }
    return join(g);
  },
};
const standinFor = key => {
  const base = key.replace(/-[a-e]$/, ''), v = key.charCodeAt(key.length - 1) - 96;
  const f = STANDIN[base] || (base.startsWith('lm-') ? STANDIN.landmark : STANDIN.rock);
  return f(v > 0 && v < 6 ? v : 1);
};

// ---------- where things go ----------
const HEIGHT = { 'tree-orchard': 6.6, 'tree-dusk': 7.6, 'tree-dead': 5.6, 'tree-ember': 5.4, bush: 1.3, reed: 2.3, rock: 1.2, crystal: 4, spire: 17, salt: 3.4, basalt: 4, bones: 3.2,
  'ruin-arch': 4.5, 'ruin-column': 6, 'ruin-wall': 3.6, 'standing-stone': 5.2, hut: 4.2, tent: 3.2, well: 3.1, 'shrine-small': 3.4, brazier: 1.9, 'lantern-post': 3.4, fence: 1.3 };
const RADIUS = { 'tree-orchard': 1.5, 'tree-dusk': 1.1, 'tree-dead': 0.7, 'tree-ember': 0.7, bush: 0.9, reed: 0.4, rock: 1.0, crystal: 0.9, spire: 3.0, salt: 0.8, basalt: 1.2, bones: 3.6,
  'ruin-arch': 2.9, 'ruin-column': 2.3, 'ruin-wall': 3.0, 'standing-stone': 1.9, hut: 2.6, tent: 2.2, well: 1.9, 'shrine-small': 1.6, brazier: 0.8, 'lantern-post': 0.8, fence: 2.0 };
const VARIANTS = { 'tree-orchard': 'abc', 'tree-dusk': 'abc', 'tree-dead': 'ab', 'tree-ember': 'ab', bush: 'ab', reed: 'ab', rock: 'abcde', crystal: 'abcd', spire: 'abcd', salt: 'abc', basalt: 'abc', bones: 'ab',
  'ruin-arch': 'ab', 'ruin-column': 'abc', 'ruin-wall': 'ab', 'standing-stone': 'abc', hut: 'abc', tent: 'ab', well: '', 'shrine-small': '', brazier: '', 'lantern-post': '', fence: '' };
// built things have no stand-in shape: until their model has loaded, nothing is drawn in their place
const MODEL_ONLY = /^(ruin-|standing-stone|hut|tent|well|shrine-small|brazier|lantern-post|fence)/;

function place() {
  let R = L.rng(20261225);
  const out = {}, taken = [];
  let last = null;
  const add = (base, x, z, s, o = {}) => {
    const v = VARIANTS[base], key = v ? base + '-' + v[Math.floor(R() * v.length)] : base;
    (out[key] = out[key] || []).push({ x, z, y: o.atY != null ? o.atY : L.heightAt(x, z) + (o.y || 0), rot: R() * Math.PI * 2, s, prov: o.prov != null ? o.prov : Math.max(0, L.sectorAt(x, z)),
      tint: o.tint || null, seed: R() });
    taken.push({ x, z, r: RADIUS[base] * s });
  };
  // may a thing of this kind and size stand at (x, z)? Not on a border, the island's edge or a slope, not where it would hide a seat, not in another thing
  const fits = (base, x, z, s, ok, o) => {
    const rad = RADIUS[base] * s;
    const info = { h: L.heightAt(x, z), bd: L.borderDist(x, z), ed: L.edgeDist(x, z), slope: 1 - L.normalAt(x, z)[1], r: Math.hypot(x, z) };
    if (info.bd < (o.bd != null ? o.bd : 1.2) + rad * 0.5 || info.ed < (o.ed != null ? o.ed : 2.0) || info.slope > (o.slope || 0.3)) return false;
    if (!ok(x, z, info) || !L.clearOfSeats(x, z, rad, HEIGHT[base] * s)) return false;
    for (const t of taken) if (Math.hypot(t.x - x, t.z - z) < (t.r + rad) * (o.gap || 0.8)) return false;
    return true;
  };
  // a small settlement: looks for the roomiest free spot in a province and sets the listed things down close together there
  const hamlet = (prov, list, ok, o = {}) => {
    const a0 = L.axisDeg(prov), spread = o.spread || 11;
    let best = null;
    for (let i = 0; i < 500; i++) {
      const [cx, cz] = L.polar(Math.sqrt(17 * 17 + R() * (46 * 46 - 17 * 17)), a0 + (R() - 0.5) * 64);
      if (L.provAt(cx, cz) !== prov) continue;
      let n = 0;
      for (let j = 0; j < 24; j++) { const a = j * 2.399963, d = 0.6 + Math.sqrt(j / 24) * spread * 0.5, x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d; if (L.provAt(x, z) === prov && fits(list[0], x, z, 1, ok, o)) n++; }
      if (!best || n > best.n) best = { cx, cz, n };
    }
    let made = 0;
    if (!best || !best.n) return made;
    const from = taken.length;
    for (const base of list) {
      for (let t = 0; t < 600; t++) {
        const sp = spread * (t < 250 ? 1 : 1.8);          // close together first; if there is no room left, a little farther out
        const x = best.cx + (R() - 0.5) * sp, z = best.cz + (R() - 0.5) * sp, sc = (o.s ? o.s[0] + R() * (o.s[1] - o.s[0]) : 1);
        if (L.provAt(x, z) !== prov || !fits(base, x, z, sc, ok, o)) continue;
        add(base, x, z, sc, o); made++; break;
      }
    }
    for (let i = from; i < taken.length; i++) taken[i].r += o.clear != null ? o.clear : 2.4;      // a little clearing round each, so the woods do not grow over the roofs
    return made;
  };
  // try to put `count` things of one kind in a province; ok(x, z, info) decides whether a spot suits it
  const sow = (base, prov, count, ok, o = {}) => {
    const a0 = L.axisDeg(prov), smin = o.s ? o.s[0] : 0.85, smax = o.s ? o.s[1] : 1.2, r0 = o.r ? o.r[0] : 15.5, r1 = o.r ? o.r[1] : 47;
    let made = 0;
    for (let tries = 0; tries < count * (o.tries || 40) && made < count; tries++) {
      let [x, z] = L.polar(Math.sqrt(r0 * r0 + R() * (r1 * r1 - r0 * r0)), a0 + (R() - 0.5) * 68);
      if (o.cluster && made % o.cluster !== 0 && last) { x = last.x + (R() - 0.5) * o.spread; z = last.z + (R() - 0.5) * o.spread; }
      if (L.provAt(x, z) !== prov) continue;
      const s = smin + R() * (smax - smin);
      if (!fits(base, x, z, s, ok, o)) continue;
      add(base, x, z, s, o);
      if (!o.cluster || made % o.cluster === 0) last = { x, z };
      made++;
    }
    return made;
  };
  const any = () => true, dry = (x, z, i) => i.h > L.WATER + 0.5, HI = [44, 66], high = (x, z, i) => i.r > 44;
  // first, what an older people left behind: a few broken arches, columns and walls, and stones set upright, in every province.
  // They go down before the woods so that the trees grow round them (with numbers of their own, so the rest of the land stays as it was).
  { const R0 = R; R = L.rng(4242);
    sow('bones', 6, 4, any, { bd: 4, ed: 4, s: [0.9, 1.3], gap: 1, tries: 600 });         // Saltgrave: the ribs of something vast
    // signs of life, set down first because they need the most room: a few huts round a well, a camp of tents, a wayside shrine
    const life = { slope: 0.2, bd: 1.6, ed: 3, gap: 1.02, s: [0.95, 1.1], spread: 12 };
    hamlet(3, ['hut', 'hut', 'hut', 'well', 'fence', 'fence'], any, life);       // Orchards: a farmstead
    hamlet(4, ['hut', 'hut', 'well'], dry, life);                                // Hollowmere: fishers' huts
    hamlet(5, ['hut', 'hut', 'shrine-small'], any, life);                        // Spires: woodcutters
    hamlet(6, ['tent', 'tent', 'tent', 'shrine-small'], any, life);              // Saltgrave: a salt-gatherers' camp
    hamlet(2, ['tent', 'tent', 'tent'], any, life);                              // Cinderreach: a camp
    hamlet(1, ['tent', 'tent', 'shrine-small'], any, life);                      // Glasswaste: pilgrims
    const flat = { slope: 0.22, bd: 2.2, ed: 3, gap: 1.1, s: [0.85, 1.2], tries: 400 };
    sow('ruin-column', 3, 4, any, flat); sow('ruin-wall', 3, 2, any, flat); sow('ruin-arch', 3, 1, any, flat);
    sow('ruin-wall', 4, 2, dry, flat); sow('ruin-column', 4, 2, dry, flat); sow('standing-stone', 4, 2, dry, flat);
    sow('standing-stone', 5, 5, any, flat); sow('ruin-arch', 5, 1, any, flat);
    sow('standing-stone', 6, 3, any, { ...flat, tint: '#e6dfd2' }); sow('ruin-column', 6, 2, any, { ...flat, tint: '#e6dfd2' });
    sow('standing-stone', 1, 3, any, { ...flat, tint: '#bcd3e0' }); sow('ruin-arch', 1, 1, any, { ...flat, tint: '#bcd3e0' });
    sow('ruin-wall', 2, 2, any, { ...flat, tint: '#5a5052' }); sow('ruin-column', 2, 2, any, { ...flat, tint: '#5a5052' });
    // lantern posts where each province meets the Sunwell and along the ways, and braziers
    const small = { ...life, gap: 1.15, tries: 500 };
    for (let i = 1; i <= 6; i++) { sow('lantern-post', i, 2, any, { ...small, r: [16.4, 19.5], bd: 0.9 }); sow('lantern-post', i, 2, any, { ...small, r: [26, 44], bd: 0.5 }); sow('brazier', i, 2, i === 4 ? dry : any, { ...small, r: [20, 40] }); }
    R = R0; }
  // 1 Glasswaste: fields of crystal, and splinters all over the glass peaks behind
  sow('crystal', 1, 90, any, { cluster: 4, spread: 4.5, s: [0.45, 1.3], gap: 0.55 });
  sow('crystal', 1, 70, high, { r: HI, cluster: 3, spread: 5, s: [1.0, 2.6], slope: 0.75, gap: 0.6 });
  sow('rock', 1, 26, any, { tint: '#9fc0d0', s: [0.6, 1.5] });
  sow('tree-dead', 1, 10, any, { s: [0.6, 0.9] });
  // 2 Cinderreach: basalt columns, burnt trees with embers still in them, the volcano's scree
  sow('basalt', 2, 44, any, { cluster: 3, spread: 4, s: [0.6, 1.3], slope: 0.5, gap: 0.6 });
  sow('basalt', 2, 14, high, { r: HI, cluster: 3, spread: 5, s: [1.0, 1.9], slope: 0.8, gap: 0.6 });
  sow('tree-ember', 2, 60, any, { slope: 0.4, s: [0.55, 0.9] });
  sow('rock', 2, 60, any, { r: [15.5, 66], tint: '#3a3436', s: [0.6, 2.2], slope: 0.8 });
  // 3 The Pale Orchards: blossom trees in rows, wild wood toward the coast
  { const a0 = L.axisDeg(3) * Math.PI / 180, ux = Math.cos(a0), uz = Math.sin(a0), vx = -uz, vz = ux;
    for (let i = 0; i < 11; i++) for (let j = -8; j <= 8; j++) {
      const x = ux * (18.5 + i * 3.0) + vx * (j * 3.4 + (i % 2) * 1.7) + (R() - 0.5) * 1.1, z = uz * (18.5 + i * 3.0) + vz * (j * 3.4 + (i % 2) * 1.7) + (R() - 0.5) * 1.1;
      const s = 0.52 + R() * 0.28;
      if (L.provAt(x, z) !== 3 || L.borderDist(x, z) < 2.2 || L.edgeDist(x, z) < 2.6 || !L.clearOfSeats(x, z, 1.5 * s, 6.6 * s) || R() < 0.1) continue;
      add('tree-orchard', x, z, s);
    } }
  sow('bush', 3, 70, any, { s: [0.6, 1.0] }); sow('rock', 3, 16, any, { tint: '#b8ad98', s: [0.5, 1.1] }); sow('tree-dusk', 3, 36, (x, z, i) => i.ed < 9, { s: [0.45, 0.75] });
  // 4 Hollowmere: reeds round the lake, drowned trees, dark wood on the dry ground
  sow('reed', 4, 220, (x, z, i) => i.h > L.WATER - 0.45 && i.h < L.WATER + 0.35, { bd: 1, ed: 1.5, s: [0.7, 1.3], gap: 0.45, tries: 200 });
  sow('tree-dead', 4, 26, (x, z, i) => i.h > L.WATER - 0.6 && i.h < L.WATER + 0.9, { bd: 1.5, s: [0.6, 1.0] });
  sow('tree-dusk', 4, 70, dry, { s: [0.45, 0.8] }); sow('bush', 4, 50, dry, { s: [0.6, 1.0] }); sow('rock', 4, 14, any, { tint: '#55574a', s: [0.5, 1.2] });
  // 5 Vigil Spires: rock towers standing out of deep forest
  sow('spire', 5, 12, any, { bd: 3.5, ed: 3.5, s: [0.5, 0.8], slope: 0.6, gap: 1.0 });        // none taller than the watchtower (17 as it stands)
  sow('tree-dusk', 5, 330, any, { slope: 0.45, s: [0.42, 0.82], gap: 0.62 }); sow('rock', 5, 40, any, { tint: '#6d6878', s: [0.6, 1.9], slope: 0.6 }); sow('bush', 5, 40, any, { s: [0.6, 1.0] });
  // 6 Saltgrave: salt pillars, the ribs of something vast, bare mesas behind
  sow('salt', 6, 80, any, { cluster: 3, spread: 3.5, s: [0.5, 1.5], gap: 0.6 });
  sow('salt', 6, 40, high, { r: HI, cluster: 3, spread: 5, s: [1.0, 2.4], slope: 0.6, gap: 0.6 });
  sow('rock', 6, 24, any, { r: [15.5, 66], tint: '#d8d2c6', s: [0.5, 1.6], slope: 0.7 }); sow('tree-dead', 6, 10, any, { s: [0.6, 0.9] });
  // out in the Umbra: stacks of rock still standing where the land has already gone
  for (let n = 0, tries = 0; n < 26 && tries < 2000; tries++) {
    const a = R() * 360, [x, z] = L.polar(64 + R() * 58, a);
    if (L.edgeDist(x, z) > -9 && Math.abs(x) < L.HALF - 1 && Math.abs(z) < L.HALF - 1) continue;      // clear of the cliffs
    if (taken.some(t => Math.hypot(t.x - x, t.z - z) < 14)) continue;
    add('spire', x, z, 0.7 + R() * 0.9, { atY: L.MIST - 5 - R() * 5, prov: 0 });
    n++;
  }
  return out;
}

// ---------- drawing ----------
function sinkable(mat, shared, sway) {
  mat.onBeforeCompile = sh => {
    sh.uniforms.uSink = shared.uSink; sh.uniforms.uTime = shared.uTime;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aProv; attribute float aSeed; uniform float uSink[7]; uniform float uTime;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        #ifdef USE_INSTANCING
          float sk = uSink[int(aProv + .5)];
          float fall = clamp((sk - aSeed * .4) / .6, 0., 1.);
          transformed.y -= fall * fall * 52. / length(instanceMatrix[1].xyz);
          ${sway ? 'float bend = max(position.y - .4, 0.); transformed.x += sin(uTime * 1.25 + aSeed * 40. + position.y * .5) * bend * ' + sway.toFixed(3) +
            '; transformed.z += cos(uTime * .95 + aSeed * 31.) * bend * ' + (sway * 0.6).toFixed(3) + ';' : ''}
        #endif`);
  };
  mat.customProgramCacheKey = () => 'sgprop' + (sway || 0);
  return mat;
}
export const SEAT = 1.25;         // the stone seats are drawn this much larger than their model (radius 2.3), so a Blade's base just covers one
const SWAY = key => (key.startsWith('tree-orchard') || key.startsWith('tree-dusk') ? 0.012 : key.startsWith('reed') ? 0.05 : key.startsWith('bush') ? 0.015 : 0);

// turn a loaded model into parts the instancer can draw: one merged geometry per material
export function partsOf(root) {
  root.updateMatrixWorld(true);
  const by = new Map();
  root.traverse(o => {
    if (!o.isMesh) return;
    const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
    for (const n of Object.keys(g.attributes)) if (!['position', 'normal', 'color'].includes(n)) g.deleteAttribute(n);
    if (!g.attributes.color) { const c = new Float32Array(g.attributes.position.count * 3).fill(1); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); }
    else if (g.attributes.color.itemSize === 4) { const s = g.attributes.color, c = new Float32Array(s.count * 3); for (let i = 0; i < s.count; i++) { c[i * 3] = s.getX(i); c[i * 3 + 1] = s.getY(i); c[i * 3 + 2] = s.getZ(i); } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); }
    const k = o.material.uuid;
    if (!by.has(k)) by.set(k, { material: o.material, list: [] });
    by.get(k).list.push(g.index ? g.toNonIndexed() : g);
  });
  return [...by.values()].map(e => ({ geometry: e.list.length > 1 ? mergeGeometries(e.list, false) : e.list[0], material: e.material }));
}

export function buildProps(scene, shared) {
  const placements = place();
  const standMat = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.86, metalness: 0 });
  const drawn = {};     // key -> [InstancedMesh]
  const tmpC = new THREE.Color();
  function draw(key, parts, isModel) {
    for (const m of drawn[key] || []) { scene.remove(m); m.geometry.dispose(); }
    const list = placements[key] || [];
    drawn[key] = [];
    if (!list.length) return;
    for (const p of parts) {
      const geo = p.geometry.clone();
      const prov = new Float32Array(list.length), seed = new Float32Array(list.length);
      const mat = sinkable(isModel ? p.material.clone() : standMat.clone(), shared, SWAY(key));
      if (isModel) { mat.vertexColors = true; mat.side = /leaf|blossom|reed/.test(p.material.name || '') ? THREE.DoubleSide : THREE.FrontSide; if (mat.name === 'glow') mat.emissiveIntensity = Math.max(mat.emissiveIntensity, 2.5); }
      const im = new THREE.InstancedMesh(geo, mat, list.length);
      const stony = isModel && /^(stone|rock|salt|basalt|bone|plaster)/.test(p.material.name || '');      // a province's tint colours the stone of a thing, not its gold marks, moss or wood
      list.forEach((q, i) => {
        im.setMatrixAt(i, M4.compose(V.set(q.x, q.y - 0.06, q.z), Q.setFromEuler(E.set(0, q.rot, 0)), S.setScalar(q.s)));
        im.setColorAt(i, q.tint && !isModel ? tmpC.set(q.tint).multiplyScalar(1.6) : tmpC.set(q.tint && stony ? q.tint : '#ffffff').lerp(WHITE, stony && q.tint ? 0.45 : 0));
        prov[i] = q.prov; seed[i] = q.seed;
      });
      geo.setAttribute('aProv', new THREE.InstancedBufferAttribute(prov, 1));
      geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seed, 1));
      im.castShadow = !key.startsWith('reed'); im.receiveShadow = true; im.frustumCulled = false;
      im.name = 'prop:' + key;
      scene.add(im);
      drawn[key].push(im);
    }
  }
  const WHITE = new THREE.Color('#ffffff');
  for (const key of Object.keys(placements)) if (!MODEL_ONLY.test(key)) draw(key, [{ geometry: standinFor(key) }], false);

  // the seats pieces stand on
  placements.site = [];
  for (const id of L.PROV_IDS) for (const s of L.sites[id]) if (id !== 'sunwell') placements.site.push({ x: s.x, z: s.z, y: s.y + 0.02, rot: 0, s: SEAT, prov: L.PROV_IDS.indexOf(id), seed: 0.5 });
  draw('site', [{ geometry: standinFor('site') }], false);

  // one-off things: the Sunwell's ring and each province's landmark
  const singles = {};
  function single(key, x, y, z, rot, scale, prov) {
    const g = new THREE.Group();
    g.position.set(x, y, z); g.rotation.y = rot; g.scale.setScalar(scale);
    g.userData = { baseY: y, prov };
    const m = new THREE.Mesh(standinFor(key), standMat);
    m.castShadow = m.receiveShadow = true;
    g.add(m);
    scene.add(g);
    singles[key] = g;
  }
  single('sunwell-ring', 0, 1.39, 0, 0, 1, 0);
  for (let i = 1; i <= 6; i++) { const id = L.PROV_IDS[i], m = L.landmarks[id]; single('lm-' + id, m.x, m.y - 0.05, m.z, m.rot, L.LM_SCALE, i); }

  return {
    placements, singles, drawn,
    // a model file has arrived: show it instead of the stand-in
    setModel(key, root) {
      if (singles[key]) {
        const g = singles[key];
        while (g.children.length) g.remove(g.children[0]);
        root.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (o.material.name === 'glow') o.material.emissiveIntensity = Math.max(o.material.emissiveIntensity, 2.5); } });
        g.add(root);
        return 'single';
      }
      if (placements[key]) { draw(key, partsOf(root), true); return 'instanced'; }
      return null;
    },
    // landmarks fall with their province
    update(sink) { for (const k in singles) { const g = singles[k], f = L.clamp((sink[g.userData.prov] - 0.2) / 0.6, 0, 1); g.position.y = g.userData.baseY - f * f * 52; g.visible = f < 0.999; } },
  };
}
