// Checks the model files the game draws: every figure and every kind of scenery the world places has its file,
// the list the game loads from (assets/models/index.json) matches the files, and every figure has a lighter copy
// for far views that was made from the figure as it is now. That last point is decided by checksum, not by file
// time (assets/models/lod/made-from.json, kept by tools/art3d/make-lods.sh), so it holds in a fresh download too.
// Run: node test/models-check.mjs
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { readRecord, state } from '../tools/art3d/lod-record.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const MODELS = join(ROOT, 'assets/models');
const bad = [], notes = [];
const index = JSON.parse(readFileSync(join(MODELS, 'index.json'), 'utf8'));

// 1. the list and the files agree
const onDisk = [];
(function walk(dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p);
    else if (name.endsWith('.glb')) onDisk.push(relative(MODELS, p).replace(/\\/g, '/').replace(/\.glb$/, ''));
  }
})(MODELS);
for (const k of onDisk) if (!index[k]) bad.push(k + '.glb is not in the list (run: node tools/art3d/glb.mjs index)');
for (const k of Object.keys(index)) if (!onDisk.includes(k)) bad.push('the list names ' + k + ' but there is no such file');

// 2. the figures the rules can put on the map
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const engine = readFileSync(join(ROOT, 'js/engine.js'), 'utf8');
const figures = [];
for (const house of ['vael', 'morrow', 'thorne', 'ilex']) for (const kind of ['blade', 'champion']) figures.push('units/' + house + '-' + kind);
for (const m of engine.matchAll(/\beidolon\('([^']+)'/g)) figures.push('eidolons/' + slug(m[1]));
const madeFrom = readRecord();
for (const k of figures) {
  if (!index[k]) { bad.push('no model for the figure ' + k); continue; }
  const lod = index['lod/' + k];
  if (!lod) { bad.push('no lighter copy of ' + k + ' (run: bash tools/art3d/make-lods.sh)'); continue; }
  const full = index[k];
  if (lod.tris > Math.max(full.tris * 0.6, 10000)) bad.push('the lighter copy of ' + k + ' is not light: ' + lod.tris + ' of ' + full.tris + ' triangles (it should be under 10,000, or 60% of a small figure)');
  if (Math.abs(lod.h - full.h) > full.h * 0.03) bad.push('the lighter copy of ' + k + ' has another height: ' + lod.h + ' against ' + full.h);
  const why = state(k, madeFrom);
  if (why === 'not recorded') bad.push('nothing records which file the lighter copy of ' + k + ' was made from (run: bash tools/art3d/make-lods.sh)');
  else if (why === 'figure changed') bad.push(k + ' was changed after its lighter copy was made (run: bash tools/art3d/make-lods.sh)');
  else if (why === 'copy changed') bad.push('the lighter copy of ' + k + ' is not the file make-lods.sh made (run: bash tools/art3d/make-lods.sh)');
}
for (const k of Object.keys(index)) if (k.startsWith('lod/') && !figures.includes(k.slice(4))) notes.push('a lighter copy with no figure: ' + k);

// 3. the scenery the world places (read from the table in js/world/props.js)
const props = readFileSync(join(ROOT, 'js/world/props.js'), 'utf8');
const table = props.match(/const VARIANTS = (\{[\s\S]*?\});/);
if (!table) bad.push('could not read the table of scenery kinds in js/world/props.js');
else {
  const kinds = new Function('return ' + table[1])();
  for (const [base, letters] of Object.entries(kinds)) {
    const keys = letters ? [...letters].map(l => 'props/' + base + '-' + l) : ['props/' + base];
    for (const k of keys) if (!index[k]) bad.push('no model for the scenery ' + k);
  }
}
for (const k of ['site', 'sunwell-ring', 'lm-glasswaste', 'lm-cinderreach', 'lm-orchards', 'lm-hollowmere', 'lm-spires', 'lm-saltgrave']) if (!index['props/' + k]) bad.push('no model for props/' + k);

const n = Object.keys(index).length, lods = Object.keys(index).filter(k => k.startsWith('lod/')).length;
for (const t of notes) console.log('note: ' + t);
for (const t of bad) console.log('FAIL ' + t);
console.log(bad.length ? bad.length + ' model problem(s)' : 'PASS  ' + (n - lods) + ' models (' + figures.length + ' figures, each with a lighter copy; ' + (n - lods - figures.length) + ' pieces of scenery)');
process.exit(bad.length ? 1 : 0);
