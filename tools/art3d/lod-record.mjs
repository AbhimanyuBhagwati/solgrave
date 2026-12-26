// Remembers which figure file each lighter copy was made from, as checksums in assets/models/lod/made-from.json.
// "Is this copy up to date?" then never depends on file times, which a fresh download of the project does not keep
// (every file gets the time of the download). Used by tools/art3d/make-lods.sh and by test/models-check.mjs.
//
//   node tools/art3d/lod-record.mjs status        one line for every figure; fails if any copy cannot be trusted
//   node tools/art3d/lod-record.mjs stale         the figures whose copy must be made again, one per line
//   node tools/art3d/lod-record.mjs figures       every figure, one per line
//   node tools/art3d/lod-record.mjs made KEY...   record that the copy of KEY (for example units/vael-blade) was just
//                                                 made from the figure file as it is now (make-lods.sh does this)
//   node tools/art3d/lod-record.mjs prune         forget the copies whose figure or file is gone
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, existsSync, readdirSync, realpathSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const MODELS = join(dirname(fileURLToPath(import.meta.url)), '../../assets/models');
export const RECORD = join(MODELS, 'lod/made-from.json');
const ABOUT = 'Written by tools/art3d/make-lods.sh. For every figure: the SHA-256 checksum of the figure file its lighter ' +
  'copy was made from ("from") and of the lighter copy itself ("copy"). test/models-check.mjs compares both with the ' +
  'files, so the check does not depend on file times.';

const sum = file => createHash('sha256').update(readFileSync(file)).digest('hex');
const full = key => join(MODELS, key + '.glb');
const copy = key => join(MODELS, 'lod', key + '.glb');

// every figure that has a file: units/NAME and eidolons/NAME
export function figures() {
  const keys = [];
  for (const dir of ['units', 'eidolons']) {
    const d = join(MODELS, dir);
    if (existsSync(d)) for (const name of readdirSync(d).sort()) if (name.endsWith('.glb')) keys.push(dir + '/' + name.slice(0, -4));
  }
  return keys;
}

export function readRecord() {
  if (!existsSync(RECORD)) return {};
  return JSON.parse(readFileSync(RECORD, 'utf8')).copies || {};
}

function writeRecord(copies) {
  const sorted = {};
  for (const k of Object.keys(copies).sort()) sorted[k] = copies[k];
  const text = JSON.stringify({ about: ABOUT, copies: sorted }, null, 1) + '\n';
  if (!existsSync(RECORD) || readFileSync(RECORD, 'utf8') !== text) writeFileSync(RECORD, text);      // an unchanged record is left untouched
}

// 'ok', or why the lighter copy of this figure cannot be trusted
export function state(key, copies = readRecord()) {
  if (!existsSync(full(key))) return 'no figure';
  if (!existsSync(copy(key))) return 'no copy';
  const rec = copies[key];
  if (!rec) return 'not recorded';
  if (rec.from !== sum(full(key))) return 'figure changed';
  if (rec.copy !== sum(copy(key))) return 'copy changed';
  return 'ok';
}

// run as a command (not when imported); realpath, because Node resolves links in its own path (/tmp on a Mac is one)
if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  const [cmd, ...keys] = process.argv.slice(2);
  if (cmd === 'figures') {
    for (const k of figures()) console.log(k);
  } else if (cmd === 'stale') {
    const copies = readRecord();
    for (const k of figures()) if (state(k, copies) !== 'ok') console.log(k);
  } else if (cmd === 'status') {
    const copies = readRecord();
    let bad = 0;
    for (const k of figures()) {
      const s = state(k, copies);
      if (s !== 'ok') bad++;
      console.log(s === 'ok' ? 'ok     ' + k : 'STALE  ' + k + ': ' + s);
    }
    process.exit(bad ? 1 : 0);
  } else if (cmd === 'made' && keys.length) {
    const copies = readRecord();
    for (const k of keys) {
      if (!existsSync(full(k)) || !existsSync(copy(k))) { console.error('lod-record: ' + k + ' needs both its figure file and its lighter copy'); process.exit(1); }
      copies[k] = { from: sum(full(k)), copy: sum(copy(k)) };
    }
    writeRecord(copies);
  } else if (cmd === 'prune') {
    const copies = readRecord();
    let gone = 0;
    for (const k of Object.keys(copies)) if (!existsSync(full(k)) || !existsSync(copy(k))) { delete copies[k]; gone++; console.log('forgot ' + k + ' (its figure or its copy is gone)'); }
    if (gone) writeRecord(copies);
  } else {
    console.log('usage: lod-record.mjs status | stale | figures | made KEY... | prune');
    process.exit(2);
  }
}
