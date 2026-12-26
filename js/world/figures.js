// Solgrave — the playing pieces as figures standing in the world: placing, moving, dying, and being picked with the pointer.
// Until a sculpted model file exists for a figure, a simple stand-in built here is shown.
import * as THREE from 'three';
import * as L from './land.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const HOUSE_COL = { vael: '#f0b23c', morrow: '#9a7bff', thorne: '#e5484d', ilex: '#2fc6a4' };
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
export const modelKey = u => (u.kind === 'eidolon' ? 'eidolons/' + slug(u.name) : 'units/' + u.house + '-' + u.kind);
const BASE_R = { blade: 1.5, champion: 1.9, eidolon: 2.1 };
const TALL = { blade: 4.6, champion: 6.2, eidolon: 6.5 };
export const BLOWS = [0.78, 1.28, 1.78], CLASH_END = 1.78;        // a fight: when its three blows land, in seconds from its start
// creatures that are long rather than tall stand a little side-on to the viewer, so that their shape shows from above (the round base hides the turn)
const TURN = { 'eidolons/cinder-hound': 0.8, 'eidolons/umbral-stag': 0.55, 'eidolons/pyre-wyrm': 0.3 };

export function buildFigures(scene, hooks) {
  const units = new Map();          // unit id -> record
  const models = new Map();         // model key -> { root, lod, sil } once its files have loaded (lod: the lighter copy shown from far off)
  const tweens = [], clock = { busy: 0 };       // clock: a stand-in "piece" for timed things that belong to no one piece
  const mats = {};
  const shared = { wellTop: 0.3, seatTop: 0.18 * 1.25 + 0.02, right: new THREE.Vector3(1, 0, 0), eye: new THREE.Vector3(0, 60, 80), focal: 1500, fullPx: 230 };
  // right, eye, focal: the viewer's right-hand direction, position and lens (screen dots per unit of slope), kept up to date by the world;
  // fullPx: a figure drawn taller than this many screen dots is shown in full detail, a smaller one as its lighter copy (the eye cannot tell them apart at that size)
  const houseMats = id => mats[id] || (mats[id] = {
    house: stencil(new THREE.MeshStandardMaterial({ color: HOUSE_COL[id], roughness: 0.55, metalness: 0.1, emissive: HOUSE_COL[id], emissiveIntensity: 0.32 })),
    dark: stencil(new THREE.MeshStandardMaterial({ color: '#1b1820', roughness: 0.45, metalness: 0.6 })),
    stone: stencil(new THREE.MeshStandardMaterial({ color: '#3b3742', roughness: 0.85 })),
    steel: stencil(new THREE.MeshStandardMaterial({ color: '#b9bcc4', roughness: 0.35, metalness: 0.9 })),
    sil: new THREE.MeshBasicMaterial({ color: new THREE.Color(HOUSE_COL[id]), transparent: true, opacity: 0.4, depthWrite: false, depthFunc: THREE.GreaterDepth,
      stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc, stencilFail: THREE.KeepStencilOp, stencilZFail: THREE.KeepStencilOp, stencilZPass: THREE.KeepStencilOp, fog: false }),
    ring: new THREE.MeshBasicMaterial({ color: HOUSE_COL[id], transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false }),
  });
  // a figure marks the pixels it covers, so its "seen through things" outline is drawn only where something hides it
  function stencil(m) { m.stencilWrite = true; m.stencilRef = 1; m.stencilFunc = THREE.AlwaysStencilFunc; m.stencilZPass = THREE.ReplaceStencilOp; return m; }

  // ----- stand-in figures -----
  const G = {
    base: r => new THREE.CylinderGeometry(r, r * 1.04, 0.25, 30).translate(0, 0.125, 0),
    rim: r => new THREE.TorusGeometry(r * 0.97, 0.1, 6, 36).rotateX(Math.PI / 2).translate(0, 0.24, 0),
  };
  function standin(kind, house) {
    const m = houseMats(house), g = new THREE.Group(), r = BASE_R[kind], k = kind === 'champion' ? 1.3 : 1;
    const add = (geo, mat) => { const o = new THREE.Mesh(geo, mat); o.castShadow = true; o.receiveShadow = true; o.renderOrder = 10; g.add(o); return o; };
    add(G.base(r), m.stone); add(G.rim(r), m.house);
    if (kind === 'eidolon') {
      add(new THREE.OctahedronGeometry(1.25, 0).scale(1, 1.6, 1).translate(0, 3.3, 0), m.house);
      add(new THREE.TorusGeometry(1.7, 0.08, 6, 40).rotateX(Math.PI / 2.4).translate(0, 3.3, 0), m.steel);
      add(new THREE.ConeGeometry(0.5, 1.2, 6).translate(0, 0.85, 0), m.dark);
      return g;
    }
    const body = new THREE.Group(); body.scale.setScalar(k); g.add(body);
    const addB = (geo, mat) => { const o = new THREE.Mesh(geo, mat); o.castShadow = true; o.renderOrder = 10; body.add(o); return o; };
    addB(new THREE.CapsuleGeometry(0.2, 1.15, 3, 8).translate(-0.3, 1.05, 0), m.dark);
    addB(new THREE.CapsuleGeometry(0.2, 1.15, 3, 8).translate(0.3, 1.05, 0.12), m.dark);
    addB(new THREE.CapsuleGeometry(0.5, 0.85, 4, 10).scale(1.12, 1, 0.8).translate(0, 2.55, 0), m.house);
    addB(new THREE.SphereGeometry(0.34, 12, 10).translate(0, 3.62, 0), m.steel);
    addB(new THREE.CapsuleGeometry(0.15, 1.0, 3, 6).rotateZ(0.5).translate(-0.82, 2.55, 0.1), m.dark);
    addB(new THREE.CapsuleGeometry(0.15, 1.0, 3, 6).rotateZ(-0.9).translate(0.86, 2.75, 0.2), m.dark);
    addB(new THREE.ConeGeometry(0.95, 2.5, 10, 1, true, Math.PI * 0.75, Math.PI * 1.5).translate(0, 2.05, -0.2), m.house);
    addB(new THREE.CylinderGeometry(0.05, 0.05, 3.6, 6).translate(1.25, 2.4, 0.35), m.dark);
    addB(new THREE.ConeGeometry(0.16, 0.8, 4).translate(1.25, 4.55, 0.35), m.steel);
    if (kind === 'champion') addB(new THREE.TorusGeometry(0.62, 0.06, 6, 28).translate(0, 3.75, -0.25), m.steel);
    return g;
  }
  function mergedGeo(root) {
    root.updateMatrixWorld(true);
    const list = [];
    root.traverse(o => { if (o.isMesh) { let g = o.geometry.clone().applyMatrix4(o.matrixWorld); for (const n of Object.keys(g.attributes)) if (n !== 'position') g.deleteAttribute(n); list.push(g.index ? g.toNonIndexed() : g); } });
    return mergeGeometries(list, false);
  }
  // a copy of a loaded model wearing the game's materials (one shared set per model and house)
  function dressed(src, u, key) {
    const root = src.clone(true);
    root.traverse(o => {
      if (!o.isMesh) return;
      const name = o.material.name || '', ck = key + '|' + name + '|' + (u.kind === 'eidolon' ? u.house : '');
      if (!mats[ck]) {
        const c = stencil(o.material.clone());
        if (u.kind === 'eidolon' && (name === 'house' || name === 'house_dark')) c.color.set(HOUSE_COL[u.house]).multiplyScalar(name === 'house' ? 1 : 0.4);
        if (name === 'glow') c.emissiveIntensity = Math.max(c.emissiveIntensity, 2.5);
        // pieces carry a little light of their own, so they stand out from the land in any Dusk; a house's colour most of all
        if (name !== 'glow') { c.emissive.copy(c.color); c.emissiveIntensity = name === 'house' ? 0.32 : 0.15; }
        mats[ck] = c;
      }
      o.material = mats[ck]; o.castShadow = false; o.receiveShadow = true; o.renderOrder = 10;      // the shadow is cast by the outline shape: one drawing command instead of one per part
    });
    return root;
  }
  // the model for a unit: the sculpted one if it has loaded (with its lighter copy for far views), else the stand-in
  function makeModel(u) {
    const key = modelKey(u), m = models.get(key), hm = houseMats(u.house);
    const holder = new THREE.Group();
    let root, lod = null;
    if (m && m.root) {
      root = dressed(m.root, u, key);
      if (m.lod) { lod = dressed(m.lod, u, key); lod.visible = false; holder.add(lod); }
    } else if (m) root = dressed(m.lod, u, key);          // only the lighter copy has arrived so far
    else root = standin(u.kind, u.house);
    holder.add(root);
    holder.userData.full = root; holder.userData.lod = lod; holder.userData.h = (m && m.h) || 5.5;
    const sil = new THREE.Mesh(m ? m.sil : mergedGeo(root), hm.sil);
    sil.renderOrder = 30; sil.castShadow = !!m;
    holder.add(sil);
    if (m && TURN[key]) for (const c of holder.children) c.rotation.y = TURN[key];
    const sc = L.FIG * (u.kind === 'eidolon' ? 0.8 + 0.03 * Math.min(8, u.base || 3) : 1);
    holder.scale.setScalar(sc);
    return holder;
  }

  const seatPos = (loc, slot, out) => { const s = L.sites[loc][slot]; return out.set(s.x, s.y + (loc === 'sunwell' ? shared.wellTop : shared.seatTop), s.z); };
  const facing = (x, z) => { const l = Math.hypot(x, z) || 1; return Math.atan2(-x / l * 0.55, 1 - z / l * 0.55); };   // toward the camera's side, a little toward the Sunwell
  const tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const ringGeo = new THREE.RingGeometry(0.92, 1.12, 48).rotateX(-Math.PI / 2);

  function create(u) {
    const g = new THREE.Group();
    const rec = { id: u.id, u, g, model: makeModel(u), key: modelKey(u), loc: u.loc, slot: u.slot, busy: 0, mark: '', ringA: 0 };
    { let h = 7; for (const c of String(u.id)) h = (h * 31 + c.charCodeAt(0)) % 9973; rec.ph = h / 9973 * Math.PI * 2; }      // each piece keeps its own time, so no two move together
    rec.sc = rec.model.scale.x;
    g.add(rec.model);
    rec.ring = new THREE.Mesh(ringGeo, houseMats(u.house).ring.clone());
    rec.ring.scale.setScalar(BASE_R[u.kind] * L.FIG * 1.25); rec.ring.position.y = 0.06; rec.ring.renderOrder = 8;
    g.add(rec.ring);
    seatPos(u.loc, u.slot, g.position);
    g.rotation.y = facing(g.position.x, g.position.z);
    scene.add(g);
    units.set(u.id, rec);
    return rec;
  }
  const ease = k => k * k * (3 - 2 * k);
  const nearAngle = (a, ref) => a + Math.round((ref - a) / 6.2831853) * 6.2831853;      // the same direction, written so that turning to it from ref goes the short way
  function tween(rec, dur, step, done) { rec.busy++; tweens.push({ rec, t: 0, dur, step, done }); }
  // a piece given a new order finishes at once whatever it was doing (it arrives where it was going);
  // with freeze, it simply stops where it is
  function cancel(rec, freeze) {
    for (let i = tweens.length - 1; i >= 0; i--) if (tweens[i].rec === rec) { const tw = tweens[i]; tweens.splice(i, 1); rec.busy--; if (!freeze) { tw.step(1); tw.done && tw.done(); } }
    rec.model.rotation.x = 0; rec.model.scale.setScalar(rec.sc);
  }
  const remove = rec => { scene.remove(rec.g); units.delete(rec.id); };
  // a piece is lost. Struck down in a fight it topples backward where it stands, lies a moment, and its light rises;
  // taken by the Umbra it sinks into the dark with the land.
  function die(rec, how) {
    rec.dying = true;
    cancel(rec, true);
    const sc = rec.sc, r = BASE_R[rec.u.kind] * sc, y0 = rec.g.position.y;
    if (how === 'sink') {
      hooks.died && hooks.died(rec, rec.g.position, how);
      tween(rec, 1.0, k => { const e = k * k; rec.g.position.y = y0 - e * 11; rec.model.rotation.z = e * 0.6; rec.model.scale.setScalar(sc * (1 - 0.55 * e)); }, () => remove(rec));
      return;
    }
    const wait = Math.random() * 0.16, DUR = 1.3 + wait, y1 = Math.min(y0, seatPos(rec.loc, rec.slot, tmp).y);      // caught in mid-leap, it comes down first
    // it falls across the view (so the viewer sees it lying on its side, not the underside of its base), away from the fight
    const rt = shared.right, from = rec.foe, side = (from ? (rec.g.position.x - from.x) * rt.x + (rec.g.position.z - from.z) * rt.z >= 0 : units.size % 2) ? 1 : -1;
    const wl = Math.hypot(rt.x, rt.z) || 1, wx = rt.x / wl * side, wz = rt.z / wl * side, ry = rec.g.rotation.y;
    const dx = wx * Math.cos(ry) - wz * Math.sin(ry), dz = wx * Math.sin(ry) + wz * Math.cos(ry);          // that direction as the piece itself sees it
    const axis = new THREE.Vector3(dz, 0, -dx), q0 = rec.model.quaternion.clone();       // q0: how it stood at that moment (pieces look about)
    let struck = false, rising = false;
    tween(rec, DUR, k => {
      const t = k * DUR - wait;                                       // seconds since the blow
      if (t < 0) return;
      rec.g.position.y = L.mix(y0, y1, Math.min(1, t / 0.15));
      if (!struck) { struck = true; hooks.struck && hooks.struck(rec, rec.g.position); }
      const f = Math.min(1, t / 0.42), th = 1.34 * f * f - (t > 0.42 && t < 0.64 ? Math.sin((t - 0.42) / 0.22 * Math.PI) * 0.1 : 0);      // toppling, with one small bounce
      rec.model.quaternion.setFromAxisAngle(axis, th).multiply(q0);   // turning on the edge of its base
      rec.model.position.set(dx * r * (1 - Math.cos(th)), r * Math.sin(th), dz * r * (1 - Math.cos(th)));
      if (t > 0.74) {
        if (!rising) { rising = true; hooks.died && hooks.died(rec, tmp.set(rec.g.position.x + wx * r * 1.3, rec.g.position.y, rec.g.position.z + wz * r * 1.3), how); }
        const e = ease(Math.min(1, (t - 0.74) / 0.5));
        rec.model.scale.setScalar(sc * (1 - 0.97 * e)); rec.model.position.y += e * 1.4;
      }
    }, () => remove(rec));
  }

  // how: the way pieces missing from the list leave ('fall' struck down, 'sink' taken by the Umbra)
  function sync(list, how = 'fall') {
    const seen = new Set();
    for (const u of list) {
      seen.add(u.id);
      let rec = units.get(u.id);
      if (!rec) {
        rec = create(u);
        const to = rec.g.position.clone();                    // a shaft of light marks the seat, then the piece drops into it and lands with a thump
        rec.g.position.y += 30;
        const sc = rec.sc;
        let down = false;
        hooks.arriving && hooks.arriving(rec, to);
        tween(rec, 0.8, k => {
          const d = L.clamp((k - 0.22) / 0.42, 0, 1), f = d * d;
          rec.g.position.y = to.y + 30 * (1 - f);
          const q = k < 0.64 ? 0 : Math.sin(((k - 0.64) / 0.36) * Math.PI);
          rec.model.scale.set(sc * (1 + 0.16 * q), sc * (1 - 0.22 * q), sc * (1 + 0.16 * q));
          if (k >= 0.64 && !down) { down = true; hooks.landed && hooks.landed(rec, to); }
        }, () => { rec.model.scale.setScalar(sc); rec.g.position.copy(to); });
      } else if (rec.loc !== u.loc || rec.slot !== u.slot) {
        cancel(rec);
        const from = rec.g.position.clone(), to = seatPos(u.loc, u.slot, new THREE.Vector3()), dist = from.distanceTo(to);
        const r0 = rec.g.rotation.y, r1 = nearAngle(Math.atan2(to.x - from.x, to.z - from.z), r0), r2 = nearAngle(facing(to.x, to.z), r1);
        rec.loc = u.loc; rec.slot = u.slot;
        tween(rec, 0.5 + Math.min(0.7, dist * 0.02), k => {
          const e = ease(k);
          rec.g.position.lerpVectors(from, to, e); rec.g.position.y += Math.sin(Math.PI * e) * (3 + dist * 0.16);
          rec.g.rotation.y = k < 0.25 ? L.mix(r0, r1, k / 0.25) : k > 0.75 ? L.mix(r1, r2, (k - 0.75) / 0.25) : r1;
          rec.model.rotation.x = Math.sin(Math.PI * e) * 0.22;
        }, () => { rec.g.position.copy(to); rec.g.rotation.y = r2; rec.model.rotation.x = 0; hooks.landed && hooks.landed(rec, to, true); });
      }
      rec.u = u;
    }
    for (const [id, rec] of units) if (!seen.has(id) && !rec.dying) die(rec, how);
  }
  function update(dt, t) {
    for (let i = tweens.length - 1; i >= 0; i--) {
      const w = tweens[i];
      w.t += dt;
      const k = Math.min(1, w.t / w.dur);
      w.step(k);
      if (k >= 1) { w.done && w.done(); w.rec.busy--; tweens.splice(i, 1); }
    }
    const pulse = 0.5 + 0.5 * Math.sin(t * 5);
    for (const rec of units.values()) {
      const want = rec.mark === 'sel' ? 0.95 : rec.mark === 'pick' ? 0.35 + 0.4 * pulse : rec.mark === 'unsel' ? 0.25 : rec.hover ? 0.6 : 0;
      rec.ringA += (want - rec.ringA) * Math.min(1, dt * 12);
      rec.ring.material.opacity = rec.ringA; rec.ring.visible = rec.ringA > 0.01;
      rec.ring.material.color.set(rec.mark === 'sel' || rec.mark === 'pick' ? '#fff3c8' : HOUSE_COL[rec.u.house]);
      // full detail close to the viewer, the lighter copy farther off (with a margin, so a piece at the edge does not flicker between them)
      const ud = rec.model.userData;
      if (ud.lod) { const px = ud.h * rec.sc * shared.focal / Math.max(1, shared.eye.distanceTo(rec.g.position)), near = px > shared.fullPx * (ud.near ? 0.92 : 1);
        if (near !== ud.near) { ud.near = near; ud.full.visible = near; ud.lod.visible = !near; } }
      if (rec.mark === 'sel' && !rec.busy) rec.model.position.y = (0.25 + 0.25 * Math.sin(t * 6)) / L.FIG; else if (!rec.busy) rec.model.position.y *= 0.8;
      // a standing piece is never quite still: it breathes, and looks slowly about (the round base hides the turn)
      if (!rec.busy && !rec.dying) {
        const b = 0.011 * Math.sin(t * 1.9 + rec.ph);
        rec.model.scale.set(rec.sc * (1 - b * 0.5), rec.sc * (1 + b), rec.sc * (1 - b * 0.5));
        rec.model.rotation.y = 0.075 * Math.sin(t * 0.55 + rec.ph * 1.7) + 0.025 * Math.sin(t * 1.3 + rec.ph);
      }
    }
  }
  // which figure a ray from the eye hits first: [record, distance]
  function pick(ray) {
    let best = null, bt = 1e9;
    for (const rec of units.values()) {
      if (rec.dying) continue;
      const r = BASE_R[rec.u.kind] * L.FIG * 0.85, h = TALL[rec.u.kind] * L.FIG, p = rec.g.position;
      // closest approach between the ray and the figure's upright axis
      const ox = ray.origin.x - p.x, oy = ray.origin.y - p.y, oz = ray.origin.z - p.z, d = ray.direction;
      const a = d.x * d.x + d.z * d.z, b = ox * d.x + oz * d.z, c = ox * ox + oz * oz - r * r;
      if (a < 1e-9) continue;
      const disc = b * b - a * c;
      if (disc < 0) continue;
      const t0 = (-b - Math.sqrt(disc)) / a, t1 = (-b + Math.sqrt(disc)) / a;
      for (const tt of [t0, t1]) { const y = oy + d.y * tt; if (tt > 0 && y >= -0.1 && y <= h && tt < bt) { bt = tt; best = rec; break; } }
      const ty = d.y !== 0 ? (h - oy) / d.y : -1;                                   // or through the top
      if (ty > 0 && ty < bt && Math.hypot(ox + d.x * ty, oz + d.z * ty) < r) { bt = ty; best = rec; }
    }
    return best ? [best, bt] : null;
  }
  return {
    units, shared, sync, update, pick,
    busy: () => tweens.length > 0,
    posOf(id, out) { const r = units.get(id); return r ? out.copy(r.g.position) : null; },
    setMarks(fn) { for (const rec of units.values()) rec.mark = fn(rec.u) || ''; },
    setHover(id) { for (const rec of units.values()) rec.hover = rec.id === id; },
    // a sculpted model has arrived (lod: it is the lighter copy for far views): use it for every unit of that kind, now and later.
    // The outline shape, which also casts the shadow, is made from the lighter copy when there is one.
    setModel(key, root, lod) {
      root.traverse(o => { if (o.isMesh && !o.geometry.attributes.normal) o.geometry.computeVertexNormals(); });
      const m = models.get(key) || {};
      if (lod) m.lod = root; else { m.root = root; for (const k of Object.keys(mats)) if (k.startsWith(key + '|')) delete mats[k]; }      // materials come from the full model
      if (lod || !m.lod) { m.sil = mergedGeo(root); m.sil.computeBoundingBox(); m.h = m.sil.boundingBox.max.y; }
      models.set(key, m);
      for (const rec of units.values()) if (rec.key === key) { cancel(rec); rec.g.remove(rec.model); rec.model = makeModel(rec.u); rec.sc = rec.model.scale.x; rec.g.add(rec.model); }
    },
    reseat() { for (const rec of units.values()) if (!rec.busy) seatPos(rec.loc, rec.slot, rec.g.position); },
    // a fight: the pieces turn on a point, draw back, charge it and trade three blows, then step back to their seats.
    // blow(n, last) is called as each blow lands (see BLOWS for when).
    clash(ids, cx, cz, blow) {
      const DUR = CLASH_END + 0.5;
      ids.forEach((id, n) => {
        const rec = units.get(id);
        if (!rec || rec.dying) return;
        cancel(rec);
        rec.foe = { x: cx, z: cz };
        const p0 = rec.g.position.clone(), y0 = rec.g.rotation.y, d = Math.hypot(cx - p0.x, cz - p0.z) || 1, ux = (cx - p0.x) / d, uz = (cz - p0.z) / d;
        const y1 = nearAngle(Math.atan2(ux, uz), y0), y2 = nearAngle(facing(p0.x, p0.z), y1);
        const reach = Math.max(0.5, Math.min(d - BASE_R[rec.u.kind] * L.FIG * 0.95, d * 0.62, 4.5)), lag = (n % 3) * 0.05, B0 = BLOWS[0];
        tween(rec, DUR, k => {
          const t = Math.max(0, k * DUR - lag);
          let f = 0, lean = 0, hop = 0;                               // how far toward the point (0..1), forward lean, height off the ground
          if (t < 0.3) { /* turning */ }
          else if (t < 0.5) { const q = ease((t - 0.3) / 0.2); f = -0.14 * q; lean = -0.22 * q; }                                             // draws back
          else if (t < B0) { const q = (t - 0.5) / (B0 - 0.5); f = -0.14 + 1.14 * q * q; lean = -0.22 + 0.62 * q; hop = Math.sin(q * Math.PI) * 1.0; }      // charges
          else if (t < CLASH_END) { const q = ((t - B0) % 0.5) / 0.5, back = Math.sin(Math.min(1, q / 0.5) * Math.PI * 0.5), again = q > 0.5 ? (q - 0.5) / 0.5 : 0;
            f = 1 - 0.34 * back + 0.34 * again * again; lean = 0.4 - 0.55 * back + 0.55 * again * again; hop = Math.sin(q * Math.PI) * 0.4; }     // recoils and strikes again
          else { const q = Math.min(1, (t - CLASH_END) / 0.45); f = 1 - ease(q); lean = 0.4 * (1 - q); hop = Math.sin(q * Math.PI) * 0.8; }       // steps back
          rec.g.rotation.y = t < CLASH_END ? L.mix(y0, y1, ease(Math.min(1, t / 0.3))) : L.mix(y1, y2, ease(Math.min(1, (t - CLASH_END) / 0.45)));
          rec.g.position.set(p0.x + ux * reach * f, p0.y + hop, p0.z + uz * reach * f);
          rec.model.rotation.x = lean;
        }, () => { rec.g.position.copy(p0); rec.model.rotation.x = 0; rec.g.rotation.y = y2; });
      });
      let n = 0;
      tween(clock, CLASH_END + 0.02, k => { const t = k * (CLASH_END + 0.02); while (n < BLOWS.length && t >= BLOWS[n]) { blow && blow(n, n === BLOWS.length - 1); n++; } });
    },
    // the victors of a fight, or raiders with no one to fight: two short jumps on the spot
    cheer(ids) {
      ids.forEach((id, n) => {
        const rec = units.get(id);
        if (!rec || rec.dying || rec.busy) return;
        const y0 = rec.g.position.y, lag = (n % 4) * 0.07, DUR = 0.95 + lag;
        tween(rec, DUR, k => { const t = k * DUR - lag; if (t < 0) return; const q = Math.min(1, t / 0.95);
          rec.g.position.y = y0 + Math.abs(Math.sin(q * Math.PI * 2)) * 1.5 * (1 - q * 0.35); rec.model.rotation.x = -0.12 * Math.sin(q * Math.PI * 2); },
          () => { rec.g.position.y = y0; rec.model.rotation.x = 0; });
      });
    },
    // a fresh copy of a piece's figure, for a portrait (null while only the stand-in exists)
    portraitRoot(u) { const m = models.get(modelKey(u)); if (!m || !m.root) return null; const h = makeModel(u); h.traverse(o => { if (o.isMesh && o.renderOrder === 30) o.visible = false; }); return h; },
    // after a fight the survivors face the viewer again
    atEase() { for (const rec of units.values()) if (!rec.busy && !rec.dying) rec.g.rotation.y = facing(rec.g.position.x, rec.g.position.z); },
    tmp, tmp2,
  };
}
