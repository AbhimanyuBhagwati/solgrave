// Checks Solgrave .glb models against tools/art3d/README.md, and writes the list the game loads from.
//   node tools/art3d/glb.mjs check FILE.glb [--kind blade|champion|eidolon|prop|structure]
//   node tools/art3d/glb.mjs index          -> assets/models/index.json
import { readFileSync, writeFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, dirname, basename, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const MODELS = join(ROOT, 'assets', 'models');

const FIGURE_MATS = ['house', 'house_dark', 'trim', 'steel', 'dark', 'leather', 'cloth', 'skin', 'bone', 'wood', 'stone', 'glow'];
const PROP_MATS = ['rock', 'stone', 'stone_dark', 'wood', 'bark', 'leaf', 'blossom', 'moss', 'reed', 'glass', 'salt', 'basalt', 'bone',
  'bronze', 'trim', 'roof', 'plaster', 'cloth', 'dark', 'glow'];
const LIMITS = {
  blade: { tris: 30000, mb: 2, top: [3.6, 5.6], reach: 3.2, mats: FIGURE_MATS, need: ['house', 'stone'] },
  champion: { tris: 40000, mb: 2.5, top: [4.8, 7.4], reach: 4.0, mats: FIGURE_MATS, need: ['house', 'stone'] },
  eidolon: { tris: 45000, mb: 3, top: [2.6, 9.5], reach: 4.5, mats: FIGURE_MATS, need: ['house', 'stone'] },
  prop: { tris: 5000, mb: 0.6, mats: PROP_MATS, maxMats: 3 },
  structure: { tris: 30000, mb: 2, mats: PROP_MATS },
};

function parse(file) {
  const buf = readFileSync(file);
  if (buf.toString('latin1', 0, 4) !== 'glTF') throw new Error('not a GLB file');
  const jsonLen = buf.readUInt32LE(12);
  if (buf.toString('latin1', 16, 20) !== 'JSON') throw new Error('first chunk is not JSON');
  return { json: JSON.parse(buf.toString('utf8', 20, 20 + jsonLen)), bytes: buf.length };
}

// column-major 4x4 helpers
const ident = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
function mul(a, b) {
  const o = new Array(16).fill(0);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
  return o;
}
function trs(n) {
  if (n.matrix) return n.matrix.slice();
  const [x, y, z, w] = n.rotation || [0, 0, 0, 1], [sx, sy, sz] = n.scale || [1, 1, 1], [tx, ty, tz] = n.translation || [0, 0, 0];
  return [
    (1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0,
    tx, ty, tz, 1];
}
const apply = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];

export function inspect(file) {
  const { json, bytes } = parse(file);
  const out = { file, bytes, tris: 0, materials: [], noColor: 0, prims: 0, images: (json.images || []).length,
    min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity], reach: 0,
    extras: [(json.cameras || []).length && 'cameras', (json.skins || []).length && 'skins', (json.animations || []).length && 'animations'].filter(Boolean) };
  const mats = new Set();
  const visit = (idx, parent) => {
    const n = json.nodes[idx], m = mul(parent, trs(n));
    if (n.mesh != null) for (const p of json.meshes[n.mesh].primitives) {
      out.prims++;
      const pos = json.accessors[p.attributes.POSITION];
      const count = p.indices != null ? json.accessors[p.indices].count : pos.count;
      out.tris += Math.floor(count / 3);
      if (p.attributes.COLOR_0 == null) out.noColor++;
      mats.add(p.material != null ? (json.materials[p.material].name || '(unnamed)') : '(none)');
      if (pos.min && pos.max) for (let i = 0; i < 8; i++) {
        const q = apply(m, [i & 1 ? pos.max[0] : pos.min[0], i & 2 ? pos.max[1] : pos.min[1], i & 4 ? pos.max[2] : pos.min[2]]);
        for (let k = 0; k < 3; k++) { out.min[k] = Math.min(out.min[k], q[k]); out.max[k] = Math.max(out.max[k], q[k]); }
        out.reach = Math.max(out.reach, Math.hypot(q[0], q[2]));
      }
    }
    for (const c of n.children || []) visit(c, m);
  };
  for (const s of json.scenes || []) for (const r of s.nodes || []) visit(r, ident());
  out.materials = [...mats].sort();
  out.emissive = (json.materials || []).filter(m => (m.emissiveFactor || [0, 0, 0]).some(v => v > 0)).map(m => m.name);
  return out;
}

function check(file, kind) {
  const L = LIMITS[kind];
  if (!L) throw new Error('unknown kind ' + kind);
  const r = inspect(file), bad = [], warn = [];
  const f2 = v => v.toFixed(2);
  if (r.tris > L.tris) bad.push('too many triangles: ' + r.tris + ' > ' + L.tris);
  if (r.bytes > L.mb * 1048576) bad.push('file too large: ' + f2(r.bytes / 1048576) + ' MB > ' + L.mb + ' MB');
  if (r.images) bad.push('contains ' + r.images + ' image texture(s); none are allowed');
  if (r.noColor) bad.push(r.noColor + ' of ' + r.prims + ' mesh parts have no vertex colours (COLOR_0)');
  if (r.extras.length) bad.push('contains ' + r.extras.join(', ') + '; export only meshes');
  if (r.min[1] < -0.03 || r.min[1] > 0.06) bad.push('lowest point is at height ' + f2(r.min[1]) + '; it must sit on the ground (0)');
  const unknown = r.materials.filter(m => !L.mats.includes(m));
  if (unknown.length) bad.push('material names not in the README list: ' + unknown.join(', '));
  for (const m of L.need || []) if (!r.materials.includes(m)) bad.push('missing required material "' + m + '"');
  if (L.maxMats && r.materials.length > L.maxMats) warn.push(r.materials.length + ' materials; scattered props should use at most ' + L.maxMats);
  if (L.top && (r.max[1] < L.top[0] || r.max[1] > L.top[1])) bad.push('tallest point ' + f2(r.max[1]) + ' is outside ' + L.top[0] + '–' + L.top[1]);
  if (L.reach && r.reach > L.reach * 1.42) bad.push('reaches ' + f2(r.reach) + ' from the centre (corner of its box); limit ' + f2(L.reach * 1.42));
  if (r.materials.includes('glow') && !r.emissive.includes('glow')) warn.push('"glow" material has no emission');
  console.log(basename(file) + '  ' + r.tris + ' tris  ' + f2(r.bytes / 1048576) + ' MB  height ' + f2(r.max[1]) + '  box x ' + f2(r.min[0]) + '..' + f2(r.max[0]) +
    '  z ' + f2(r.min[2]) + '..' + f2(r.max[2]) + '  materials: ' + r.materials.join(', '));
  for (const w of warn) console.log('  note: ' + w);
  for (const b of bad) console.log('  FAIL: ' + b);
  console.log(bad.length ? 'FAIL' : 'PASS');
  return !bad.length;
}

function index() {
  const list = {};
  const walk = dir => {
    for (const name of readdirSync(dir).sort()) {
      const p = join(dir, name);
      if (statSync(p).isDirectory()) walk(p);
      else if (name.endsWith('.glb')) {
        try {
          const r = inspect(p);
          list[relative(MODELS, p).replace(/\\/g, '/').replace(/\.glb$/, '')] = { tris: r.tris, kb: Math.round(r.bytes / 1024),
            h: +r.max[1].toFixed(2), r: +r.reach.toFixed(2), min: r.min.map(v => +v.toFixed(2)), max: r.max.map(v => +v.toFixed(2)), mats: r.materials };
        } catch (e) { console.log('skipped ' + name + ': ' + e.message); }
      }
    }
  };
  if (existsSync(MODELS)) walk(MODELS);
  writeFileSync(join(MODELS, 'index.json'), JSON.stringify(list, null, 1));
  console.log(Object.keys(list).length + ' models listed in assets/models/index.json');
}

const [cmd, ...rest] = process.argv.slice(2);
if (cmd === 'check') {
  const k = rest.indexOf('--kind');
  const kind = k >= 0 ? rest[k + 1] : 'prop';
  const files = rest.filter((a, i) => k < 0 || (i !== k && i !== k + 1));      // without --kind every argument is a file
  let ok = true;
  for (const f of files) ok = check(f, kind) && ok;
  process.exit(ok ? 0 : 1);
} else if (cmd === 'index') index();
else if (import.meta.url === 'file://' + process.argv[1]) { console.log('usage: glb.mjs check FILE.glb --kind KIND | glb.mjs index'); process.exit(2); }
