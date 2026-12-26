// Solgrave — the shape of the Last Lit Lands: provinces, borders, heights, and where pieces stand.
// Pure maths with no three.js, so the same file runs in the browser and in Node for the checks.

export const PROV_IDS = ['sunwell', 'glasswaste', 'cinderreach', 'orchards', 'hollowmere', 'spires', 'saltgrave'];
export const CAPS = { sunwell: 7, glasswaste: 4, cinderreach: 5, orchards: 4, hollowmere: 5, spires: 4, saltgrave: 5 };
export const R_WELL = 15;      // the Sunwell's caldera reaches this far from the centre
export const WATER = 1.0;      // level of Hollowmere's lake
export const MIST = -4.0;      // level of the Umbra's mist around the land
export const HALF = 80;        // the data grids cover -HALF..HALF in x and z
export const FIG = 1.9;        // figures are drawn this much larger than their model files

const rad = d => (d * Math.PI) / 180;
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// ---------- noise ----------
export function hash2(ix, iz, seed) {
  let h = Math.imul(ix, 374761393) ^ Math.imul(iz, 668265263) ^ Math.imul(seed | 0, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export function vnoise(x, z, seed = 0) {
  const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz;
  const u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz);
  const a = hash2(ix, iz, seed), b = hash2(ix + 1, iz, seed), c = hash2(ix, iz + 1, seed), d = hash2(ix + 1, iz + 1, seed);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export function fbm(x, z, oct = 4, seed = 0) {
  let s = 0, a = 0.5, f = 1, n = 0;
  for (let i = 0; i < oct; i++) { s += a * vnoise(x * f, z * f, seed + i * 17); n += a; a *= 0.5; f *= 2.03; }
  return s / n;
}
export function ridged(x, z, oct = 4, seed = 0) {
  let s = 0, a = 0.5, f = 1, n = 0;
  for (let i = 0; i < oct; i++) { const v = 1 - Math.abs(vnoise(x * f, z * f, seed + i * 31) * 2 - 1); s += a * v * v; n += a; a *= 0.5; f *= 2.07; }
  return s / n;
}
export function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// ---------- provinces ----------
// Outer province i (1..6) is centred on the angle -90 + 60*(i-1) degrees: 1 north, then clockwise as seen from above
// (east is +x, south is +z, and the camera looks from the south).
export const axisDeg = i => -90 + 60 * (i - 1);
export const polar = (r, deg) => [r * Math.cos(rad(deg)), r * Math.sin(rad(deg))];
function warp(x, z) {
  return [x + 6.4 * (vnoise(x * 0.045 + 31.7, z * 0.045 + 12.3, 5) - 0.5) + 1.5 * (vnoise(x * 0.17 + 3.3, z * 0.17 + 8.1, 6) - 0.5),
    z + 6.4 * (vnoise(x * 0.045 - 17.1, z * 0.045 + 44.9, 9) - 0.5) + 1.5 * (vnoise(x * 0.17 - 9.4, z * 0.17 + 1.7, 8) - 0.5)];
}
// 1 toward the north (the far side from the camera's usual place), 0 from due east and west round the south
export const northness = (x, z) => smooth(0.05, 0.75, -z / (Math.hypot(x, z) + 1e-6));
// Cinderreach's volcano stands in the high country behind the province
export const VOLCANO = { r: 51.5, deg: -23, radius: 10, x: 0, z: 0 };
[VOLCANO.x, VOLCANO.z] = [VOLCANO.r * Math.cos(rad(VOLCANO.deg)), VOLCANO.r * Math.sin(rad(VOLCANO.deg))];
// how far the land reaches in a direction: bays cut in where two provinces meet, and behind the northern
// provinces the land runs on into mountains
function coastR(th) {
  const c = Math.cos(th), s = Math.sin(th), north = smooth(0.05, 0.75, -s);
  const bay = Math.pow(0.5 - 0.5 * Math.cos(6 * (th + Math.PI / 2)), 5);
  let dv = th - rad(VOLCANO.deg); dv = Math.atan2(Math.sin(dv), Math.cos(dv));
  return 48.6 + 9 * north - 6.5 * bay * (1 - 0.5 * north) + 6.5 * Math.exp(-(dv / 0.2) * (dv / 0.2)) +
    4.0 * (vnoise(c * 1.9 + 7.3, s * 1.9 + 3.1, 77) - 0.5) + 2.2 * (vnoise(c * 6 + 1.3, s * 6 + 5.1, 78) - 0.5) + 1.0 * (vnoise(c * 17 + 4.3, s * 17 + 2.1, 79) - 0.5);
}
function rawProv(x, z) {
  const [wx, wz] = warp(x, z), r = Math.hypot(wx, wz);
  if (Math.hypot(x, z) < R_WELL + 0.9 * (vnoise(x * 0.3, z * 0.3, 3) - 0.5)) return 0;
  const th = Math.atan2(wz, wx);
  if (r > coastR(th)) return -1;
  let d = ((th * 180) / Math.PI + 120) % 360;
  if (d < 0) d += 360;
  return 1 + Math.floor(d / 60);
}

// which province's direction a point lies in, even beyond the coast (the cliffs belong to the province above them)
export function sectorAt(x, z) {
  if (Math.hypot(x, z) < R_WELL) return 0;
  const [wx, wz] = warp(x, z);
  let d = ((Math.atan2(wz, wx) * 180) / Math.PI + 120) % 360;
  if (d < 0) d += 360;
  return 1 + Math.floor(d / 60);
}

// ---------- data grids ----------
export const GN = 1024;                 // province grid resolution
const CELL = (2 * HALF) / GN;
export const ids = new Int8Array(GN * GN);            // province under each cell, -1 = outside the land
export const borderD = new Float32Array(GN * GN);     // distance to the nearest province border
export const edgeD = new Float32Array(GN * GN);       // distance to the coast: positive on land, negative outside

// distance (in cells) from every cell to the nearest cell where mask is 1: two-pass chamfer
function distanceTo(mask) {
  const N = GN, d = new Float32Array(N * N), BIG = 1e9, D1 = 1, D2 = Math.SQRT2;
  for (let i = 0; i < d.length; i++) d[i] = mask[i] ? 0 : BIG;
  for (let z = 0; z < N; z++) for (let x = 0; x < N; x++) {
    const i = z * N + x; let v = d[i];
    if (x > 0) v = Math.min(v, d[i - 1] + D1);
    if (z > 0) { v = Math.min(v, d[i - N] + D1); if (x > 0) v = Math.min(v, d[i - N - 1] + D2); if (x < N - 1) v = Math.min(v, d[i - N + 1] + D2); }
    d[i] = v;
  }
  for (let z = N - 1; z >= 0; z--) for (let x = N - 1; x >= 0; x--) {
    const i = z * N + x; let v = d[i];
    if (x < N - 1) v = Math.min(v, d[i + 1] + D1);
    if (z < N - 1) { v = Math.min(v, d[i + N] + D1); if (x < N - 1) v = Math.min(v, d[i + N + 1] + D2); if (x > 0) v = Math.min(v, d[i + N - 1] + D2); }
    d[i] = v;
  }
  return d;
}
function buildGrids() {
  const N = GN;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) ids[j * N + i] = rawProv(-HALF + (i + 0.5) * CELL, -HALF + (j + 0.5) * CELL);
  const border = new Uint8Array(N * N), sea = new Uint8Array(N * N), land = new Uint8Array(N * N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const k = j * N + i, id = ids[k];
    if (id < 0) { sea[k] = 1; continue; }
    land[k] = 1;
    if ((i > 0 && ids[k - 1] >= 0 && ids[k - 1] !== id) || (i < N - 1 && ids[k + 1] >= 0 && ids[k + 1] !== id) ||
      (j > 0 && ids[k - N] >= 0 && ids[k - N] !== id) || (j < N - 1 && ids[k + N] >= 0 && ids[k + N] !== id)) border[k] = 1;
  }
  const b = distanceTo(border), inD = distanceTo(sea), outD = distanceTo(land);
  for (let k = 0; k < N * N; k++) { borderD[k] = b[k] * CELL; edgeD[k] = land[k] ? inD[k] * CELL : -outD[k] * CELL; }
}
function bilinear(grid, x, z) {
  const fx = clamp((x + HALF) / CELL - 0.5, 0, GN - 1.001), fz = clamp((z + HALF) / CELL - 0.5, 0, GN - 1.001);
  const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, k = j * GN + i;
  return grid[k] * (1 - u) * (1 - v) + grid[k + 1] * u * (1 - v) + grid[k + GN] * (1 - u) * v + grid[k + GN + 1] * u * v;
}
export function provAt(x, z) {   // province index under a point: 0 Sunwell, 1..6 outer, -1 outside the land
  const i = Math.floor((x + HALF) / CELL), j = Math.floor((z + HALF) / CELL);
  return i < 0 || j < 0 || i >= GN || j >= GN ? -1 : ids[j * GN + i];
}
export const borderDist = (x, z) => bilinear(borderD, x, z);
export const edgeDist = (x, z) => bilinear(edgeD, x, z);

// ---------- where things stand ----------
// Each outer province, in its own (distance from centre, degrees off its axis) terms. Fill order = slot number.
const SEATS4 = [[22.5, -10.5], [22.5, 10.5], [34, -15], [34, 15]];
const SEATS5 = [[22.5, -10.5], [22.5, 10.5], [34, -15], [34, 15], [40.5, -8]];
export const HUB = [29.2, 0];                     // free spot at the heart of each province (its name plate floats here)
export const sites = {};                          // id -> [{x, z, y}]
export const landmarks = {};                      // id -> {x, z, y, rot}
export const hubs = {};                           // id -> {x, z, y}
export const PAD = 3.4;                           // radius of the level ground kept clear round each seat
export const LM_SCALE = 0.86;                      // landmarks are drawn a little smaller than their model files
const LM_R = 5 * LM_SCALE;

function layout() {
  sites.sunwell = [];
  for (let s = 0; s < 7; s++) { const [x, z] = polar(10, 90 + (s * 360) / 7); sites.sunwell.push({ x, z, y: 0 }); }
  hubs.sunwell = { x: 0, z: 0, y: 0 };
  for (let i = 1; i <= 6; i++) {
    const id = PROV_IDS[i], a = axisDeg(i);
    sites[id] = (CAPS[id] === 4 ? SEATS4 : SEATS5).map(([r, da]) => { const [x, z] = polar(r, a + da); return { x, z, y: 0 }; });
    const [hx, hz] = polar(HUB[0], a + HUB[1]);
    hubs[id] = { x: hx, z: hz, y: 0 };
  }
  // Landmarks are tall. Put each where it hides no seat from the camera (which looks north from the south):
  // nothing tall may stand just south of a seat. Pick the best spot per province from a fan of candidates.
  const all = Object.values(sites).flat();
  for (let i = 1; i <= 6; i++) {
    const id = PROV_IDS[i], a = axisDeg(i);
    let best = null;
    for (let r = 27; r <= 42; r += 0.5) for (let da = -22; da <= 22; da += 1) {
      const [x, z] = polar(r, a + da);
      if (provAt(x, z) !== i || borderDist(x, z) < LM_R + 1 || edgeDist(x, z) < LM_R + 1.5) continue;
      if (i === 4 && lakeField(x, z) < 0.3) continue;                 // Hollowmere's drowned belfry stands in the lake
      let near = 1e9, hides = 0;
      for (const s of all) {
        near = Math.min(near, Math.hypot(s.x - x, s.z - z));
        if (Math.abs(s.x - x) < LM_R + 1.6 && s.z < z && z - s.z < 10) hides++;
      }
      near = Math.min(near, Math.hypot(hubs[id].x - x, hubs[id].z - z) + 1.5);
      if (near < LM_R + PAD + 0.2) continue;
      const score = -hides * 100 + Math.min(near, 12) + r * 0.25 - Math.abs(da) * 0.05;
      if (!best || score > best.score) best = { x, z, score, hides };
    }
    if (!best) { const [x, z] = polar(41, a); best = { x, z, hides: -1 }; }
    // each landmark turns its front (the model's +Z side) to where the player first sees the island from: the south, above z = 83
    landmarks[id] = { x: best.x, z: best.z, y: 0, rot: Math.atan2(-best.x, 83 - best.z), hides: best.hides };
  }
}

// ---------- heights ----------
// Hollowmere's lake: a few overlapping pools. Province 4 points south, so u runs outward (+z) and v across.
const LAKE = [[30, 0, 7.5, 12], [38.5, 1.5, 5.5, 6], [25.5, 0, 3.5, 5]];
export function lakeField(x, z) {     // above 0 inside the lake, rising toward its middle
  const u = z + 3.4 * (vnoise(x * 0.16 + 4.1, z * 0.16 + 9.3, 131) - 0.5), v = -x + 3.4 * (vnoise(x * 0.16 + 14.6, z * 0.16 + 2.2, 132) - 0.5);
  let f = -9;
  for (const [cu, cv, ru, rv] of LAKE) f = Math.max(f, 1 - ((u - cu) / ru) * ((u - cu) / ru) - ((v - cv) / rv) * ((v - cv) / rv));
  return f;
}
// the lava river that runs from the volcano's crater down into Cinderreach: 1 on the river, 0 away from it
const FLOW = [[51.5, -23], [47.5, -25.5], [44.6, -23], [42.2, -19.5], [39.8, -21.5]].map(([r, d]) => polar(r, d));
export function lavaFlow(x, z) {
  let best = 1e9;
  for (let i = 0; i < FLOW.length - 1; i++) {
    const [ax, az] = FLOW[i], [bx, bz] = FLOW[i + 1], dx = bx - ax, dz = bz - az;
    const t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1);
    best = Math.min(best, Math.hypot(x - ax - dx * t, z - az - dz * t) - (i === FLOW.length - 2 ? 1.1 * t : 0));   // widens into a pool at its end
  }
  best += 0.5 * (vnoise(x * 0.5, z * 0.5, 141) - 0.5);
  const d = Math.hypot(x - VOLCANO.x, z - VOLCANO.z);
  return Math.max(smooth(0.95, 0.45, best), smooth(2.6, 1.9, d));       // the crater itself is molten too
}
function feature(id, x, z) {
  switch (id) {
    case 1: return 1.5 * ridged(x * 0.05 + 3.1, z * 0.10 + 8.7, 3, 21) + 0.5 * fbm(x * 0.09, z * 0.09, 3, 23) - 0.3;        // glass dunes
    case 2: return 0.5 + 3.4 * Math.pow(ridged(x * 0.085 + 1.3, z * 0.085 + 5.9, 4, 31), 1.5);                             // lava ridges
    case 3: return 2.3 * fbm(x * 0.05 + 9.9, z * 0.05 + 2.2, 3, 41) - 0.4;                                                 // orchard hills
    case 4: return 0;                                                                                                      // the mere: see rawHeight
    case 5: return 0.9 + 3.0 * Math.pow(ridged(x * 0.07 + 4.4, z * 0.07 + 6.6, 4, 61), 1.3);                               // rugged highland
    case 6: return -0.55 + 0.3 * fbm(x * 0.08, z * 0.08, 3, 71);                                                           // salt pan
    default: return 0;
  }
}
function wellProfile(r) {   // the caldera: pool bed, a flat terrace where pieces stand, a raised rim
  if (r < 6.5) return 0.55 - 1.7 * (1 - (r / 6.5) * (r / 6.5));
  if (r < 8) return mix(0.55, 1.4, smooth(6.5, 8, r));
  if (r < 12.3) return 1.4;
  if (r < 13.9) return mix(1.4, 3.1, smooth(12.3, 13.9, r));
  return mix(3.1, 2.0, smooth(13.9, 17.5, r));
}
function rawHeight(x, z) {
  const e = edgeDist(x, z), id = provAt(x, z), r = Math.hypot(x, z);
  let h = 2.0 + 1.0 * (fbm(x * 0.035 + 5.5, z * 0.035 + 9.1, 3, 11) - 0.5) * 2;
  const sec = id >= 0 ? id : sectorAt(x, z), bd = id >= 0 ? borderDist(x, z) : 0;
  if (id > 0) h += smooth(0.8, 6.5, Math.min(bd, e)) * feature(id, x, z);
  if (id === 4) {             // marsh, and the lake set into it
    h = mix(h, WATER + 0.4 + 1.0 * fbm(x * 0.11 + 2.7, z * 0.11 + 6.1, 3, 51), smooth(0.8, 5, Math.min(bd, e)));
    const f = lakeField(x, z);
    if (f > -0.3) h = mix(h, WATER - 0.3 - 1.9 * smooth(0, 0.55, f), smooth(-0.3, 0.1, f));
  }
  if (id > 0) {               // ground beside a border or the coast never lies below the water
    const lim = WATER + 0.75 - 6 * smooth(1.4, 2.6, Math.min(bd, e));
    if (h < lim) h = lim;
  }
  // the high country behind the northern provinces
  const nn = northness(x, z);
  if (nn > 0 && r > 42 && e > 0) {
    const band = smooth(43.5, 50.5, r) * smooth(0.4, 6.5, e);
    const m = Math.pow(ridged(x * 0.05 + 2.2, z * 0.05 + 7.7, 4, 201), 1.5);
    let mt = 2.2 + 15 * m;
    if (sec === 1) mt += 4.5 * m * Math.pow(ridged(x * 0.17 + 1.1, z * 0.17 + 3.9, 3, 203), 2);            // Glasswaste: splintered teeth
    if (sec === 6) { const t = mt / 2.7, k = Math.floor(t); mt = mix(mt, (k + smooth(0.72, 1, t - k)) * 2.7, smooth(0.5, 3, bd)); }   // Saltgrave: stepped mesas
    const dv = Math.hypot(x - VOLCANO.x, z - VOLCANO.z), cone = smooth(VOLCANO.radius, 2.4, dv);
    mt *= 1 - 0.85 * smooth(VOLCANO.radius + 5, 3, dv);
    h += nn * band * mt;
    if (cone > 0) h += smooth(0.4, 5, e) * (13.5 * Math.pow(cone, 1.3) - 4.6 * smooth(3.1, 0.8, dv));       // the volcano and its crater
  }
  if (sec === 2) h -= 0.55 * lavaFlow(x, z) * smooth(2.4, 3.4, Math.hypot(x - VOLCANO.x, z - VOLCANO.z));  // the river has cut a bed
  const w = smooth(17.5, 14.2, r);
  if (w > 0) h = mix(h, wellProfile(r), w);
  if (e < 2.5) {             // the coast: a lip, then cliffs falling into the mist
    const t = smooth(2.5, -7, e);
    const cliff = -20 + 5 * ridged(x * 0.13, z * 0.13, 3, 91) + 2 * Math.max(e, -8);
    h = mix(h - 0.6 * smooth(2.5, 0, e), cliff, t * t);
    h += 1.6 * smooth(1.2, -1.5, e) * smooth(-6, -1.5, e) * (ridged(x * 0.35, z * 0.35, 3, 93) - 0.4);
  }
  return h;
}

export const TN = 560;                 // terrain grid: TN x TN points over -TH..TH
export const TH = 78;
export const heights = new Float32Array(TN * TN);
const TCELL = (2 * TH) / (TN - 1);
function buildHeights() {
  // seats and landmarks get level ground
  const pads = [], seats = [];
  for (const id of PROV_IDS) {
    const h = hubs[id];
    h.y = id === 'sunwell' ? 0.6 : Math.max(rawHeight(h.x, h.z), WATER);
    const L = landmarks[id];
    if (L && id !== 'hollowmere') { L.y = rawHeight(L.x, L.z); pads.push({ x: L.x, z: L.z, y: L.y, r0: LM_R, r1: LM_R + 3.5 }); }
    else if (L) L.y = Math.min(rawHeight(L.x, L.z), WATER - 0.9);          // the drowned belfry stands on the lake bed
  }
  for (const id of PROV_IDS) for (const s of sites[id]) {
    s.y = id === 'sunwell' ? 1.4 : Math.max(rawHeight(s.x, s.z), id === 'hollowmere' ? WATER + 0.55 : -99);
    pads.push({ x: s.x, z: s.z, y: s.y, r0: PAD + 0.5, r1: PAD + 3.2 });
    seats.push({ x: s.x, z: s.z, y: s.y, r0: PAD + 0.4, r1: PAD + 1.2 });   // second pass: a seat's own ground always wins
  }
  pads.push(...seats);
  for (let j = 0; j < TN; j++) for (let i = 0; i < TN; i++) {
    const x = -TH + i * TCELL, z = -TH + j * TCELL;
    let h = rawHeight(x, z);
    for (const p of pads) {
      const dx = x - p.x, dz = z - p.z;
      if (Math.abs(dx) > p.r1 || Math.abs(dz) > p.r1) continue;
      h = mix(h, p.y, smooth(p.r1, p.r0, Math.hypot(dx, dz)));
    }
    heights[j * TN + i] = h;
  }
}
export function heightAt(x, z) {
  const fx = clamp((x + TH) / TCELL, 0, TN - 1.001), fz = clamp((z + TH) / TCELL, 0, TN - 1.001);
  const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, k = j * TN + i;
  return heights[k] * (1 - u) * (1 - v) + heights[k + 1] * u * (1 - v) + heights[k + TN] * (1 - u) * v + heights[k + TN + 1] * u * v;
}
export function normalAt(x, z, d = 0.45) {
  const nx = heightAt(x - d, z) - heightAt(x + d, z), nz = heightAt(x, z - d) - heightAt(x, z + d), ny = 2 * d;
  const l = Math.hypot(nx, ny, nz);
  return [nx / l, ny / l, nz / l];
}

let built = false;
export function build() {
  if (built) return;
  buildGrids();
  layout();
  buildHeights();
  built = true;
}

// Is a tall thing at (x, z) of height h allowed? Not on a seat, and not standing just south of one where it would hide the piece.
export function clearOfSeats(x, z, radius, h) {
  for (const id of PROV_IDS) {
    for (const s of sites[id]) {
      const dx = Math.abs(s.x - x), dz = z - s.z;
      if (Math.hypot(dx, dz) < PAD + radius + 0.6) return false;
      if (h > 1.6 && dx < radius + PAD * 0.8 && dz > 0 && dz < h * 0.95 + 1) return false;
    }
    const hb = hubs[id];
    if (Math.hypot(hb.x - x, hb.z - z) < radius + 2.2) return false;
    const L = landmarks[id];
    if (L && Math.hypot(L.x - x, L.z - z) < LM_R + radius + 0.5) return false;
  }
  return true;
}
