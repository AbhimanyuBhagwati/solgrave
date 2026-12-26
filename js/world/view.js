// Solgrave — the camera: drag to move across the land, wheel to zoom, right-drag (or Shift-drag) to turn, and smooth flights to places.
import * as THREE from 'three';
import * as L from './land.js';

const rad = d => (d * Math.PI) / 180;
export function buildView(camera, dom) {
  const goal = { x: 0, z: 4, dist: 120, yaw: 0, pitch: null };      // pitch null = follow the zoom
  const cur = { x: 0, z: 4, dist: 120, yaw: 0, pitch: rad(52), y: 2 };
  const inset = { left: 0, right: 0, top: 0, bottom: 0 };
  let speed = 5, orbit = 0, enabled = true, W = 1, H = 1;
  const autoPitch = d => rad(L.mix(29, 45, L.smooth(24, 170, d)));
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), v = new THREE.Vector3();
  const listeners = { click: [], hover: [] };

  function setRay(px, py) {
    const r = dom.getBoundingClientRect();
    ndc.set(((px - r.left) / r.width) * 2 - 1, -((py - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    return ray.ray;
  }
  // where a ray from the eye meets the ground
  function groundHit(r, out = new THREE.Vector3()) {
    let t = 0;
    for (let i = 0; i < 500 && t < 900; i++) {
      out.copy(r.origin).addScaledVector(r.direction, t);
      const h = Math.max(L.heightAt(out.x, out.z), L.MIST - 1);
      if (out.y <= h) {
        let a = Math.max(0, t - 1.2), b = t;
        for (let k = 0; k < 12; k++) { const m = (a + b) / 2; out.copy(r.origin).addScaledVector(r.direction, m); if (out.y <= Math.max(L.heightAt(out.x, out.z), L.MIST - 1)) b = m; else a = m; }
        return out;
      }
      t += Math.max(0.35, (out.y - h) * 0.5);
    }
    return null;
  }
  function planeHit(r, y, out = new THREE.Vector3()) {
    if (Math.abs(r.direction.y) < 1e-4) return null;
    const t = (y - r.origin.y) / r.direction.y;
    return t > 0 ? out.copy(r.origin).addScaledVector(r.direction, t) : null;
  }
  function clampGoal() {
    goal.dist = L.clamp(goal.dist, 20, 260);
    const r = Math.hypot(goal.x, goal.z), m = 58;
    if (r > m) { goal.x *= m / r; goal.z *= m / r; }
    if (goal.pitch != null) goal.pitch = L.clamp(goal.pitch, rad(2), rad(78));
  }
  function place() {
    const cp = Math.cos(cur.pitch), sp = Math.sin(cur.pitch);
    camera.position.set(cur.x + cur.dist * Math.sin(cur.yaw) * cp, cur.y + cur.dist * sp, cur.z + cur.dist * Math.cos(cur.yaw) * cp);
    camera.lookAt(cur.x, cur.y, cur.z);
  }
  function update(dt) {
    if (orbit) goal.yaw += orbit * dt;
    const s = 1 - Math.exp(-dt * speed);
    cur.x += (goal.x - cur.x) * s; cur.z += (goal.z - cur.z) * s; cur.dist += (goal.dist - cur.dist) * s; cur.yaw += (goal.yaw - cur.yaw) * s;
    cur.pitch += ((goal.pitch != null ? goal.pitch : autoPitch(goal.dist)) - cur.pitch) * s;
    cur.y += (Math.max(L.heightAt(cur.x, cur.z), L.WATER) + 1 - cur.y) * (1 - Math.exp(-dt * 3));
    place();
  }
  function resize(w, h) {
    W = w; H = h;
    camera.aspect = w / h;
    const dx = (inset.left - inset.right) / 2, dy = (inset.top - inset.bottom) / 2;
    if (dx || dy) camera.setViewOffset(w, h, -dx, -dy, w, h); else camera.clearViewOffset();
    camera.updateProjectionMatrix();
  }
  // distance from which a circle of the given radius on the ground fills the free part of the window
  function fitDist(radius) {
    const fw = Math.max(200, W - inset.left - inset.right), fh = Math.max(200, H - inset.top - inset.bottom), t = Math.tan(rad(camera.fov) / 2);
    let d = 120;
    for (let i = 0; i < 4; i++) { const p = goal.pitch != null ? goal.pitch : autoPitch(d); d = Math.max(radius / (t * fw / H), (radius * Math.sin(p) + 5) / (t * fh / H)) * 1.02; }
    return d;
  }

  // ----- pointer -----
  const ptr = new Map();
  let drag = null;
  dom.addEventListener('contextmenu', e => e.preventDefault());
  dom.addEventListener('pointerdown', e => {
    if (!enabled) return;
    dom.setPointerCapture(e.pointerId);
    ptr.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const turn = e.button === 2 || e.shiftKey;
    const g = planeHit(setRay(e.clientX, e.clientY), cur.y);
    drag = { x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, moved: 0, t0: performance.now(), turn, grab: g ? g.clone() : null, button: e.button,
      pinch: ptr.size === 2 ? pinchState() : null };
  });
  const pinchState = () => { const [a, b] = [...ptr.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), dist: goal.dist }; };
  dom.addEventListener('pointermove', e => {
    if (ptr.has(e.pointerId)) ptr.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (!drag || !ptr.has(e.pointerId)) { for (const f of listeners.hover) f(e.clientX, e.clientY, setRay(e.clientX, e.clientY)); return; }
    if (ptr.size === 2 && drag.pinch) { const p = pinchState(); goal.dist = drag.pinch.dist * (drag.pinch.d / Math.max(20, p.d)); clampGoal(); drag.moved = 99; return; }
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    drag.x = e.clientX; drag.y = e.clientY;
    drag.moved = Math.max(drag.moved, Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0));
    if (drag.moved < 5) return;
    orbit = 0;
    if (drag.turn) {
      goal.yaw -= dx * 0.0055; cur.yaw = goal.yaw;
      goal.pitch = L.clamp((goal.pitch != null ? goal.pitch : cur.pitch) + dy * 0.004, rad(16), rad(78)); cur.pitch = goal.pitch;
    } else if (drag.grab) {
      const g = planeHit(setRay(e.clientX, e.clientY), cur.y, v);
      if (g) { goal.x += drag.grab.x - g.x; goal.z += drag.grab.z - g.z; clampGoal(); cur.x = goal.x; cur.z = goal.z; }
    }
    place();
  });
  const up = e => {
    if (!ptr.has(e.pointerId)) return;
    ptr.delete(e.pointerId);
    const d = drag; drag = ptr.size ? drag : null;
    if (d && d.moved < 6 && performance.now() - d.t0 < 700 && d.button === 0 && !d.pinch)
      for (const f of listeners.click) f(e.clientX, e.clientY, setRay(e.clientX, e.clientY));
  };
  dom.addEventListener('pointerup', up);
  dom.addEventListener('pointercancel', e => { ptr.delete(e.pointerId); drag = null; });
  dom.addEventListener('wheel', e => {
    if (!enabled) return;
    e.preventDefault();
    orbit = 0;
    const before = goal.dist;
    goal.dist *= Math.exp(L.clamp(e.deltaY, -120, 120) * (e.ctrlKey ? 0.012 : 0.0016));
    clampGoal();
    const g = groundHit(setRay(e.clientX, e.clientY), v);     // zoom toward what the pointer is on
    if (g) { const k = 1 - goal.dist / before; goal.x += (g.x - goal.x) * k; goal.z += (g.z - goal.z) * k; clampGoal(); }
  }, { passive: false });

  return {
    cur, goal, inset, update, resize, groundHit, setRay, fitDist,
    on(what, f) { listeners[what].push(f); },
    set enabled(b) { enabled = b; }, get enabled() { return enabled; },
    get dragging() { return !!drag && drag.moved >= 5; },
    setInsets(i) { Object.assign(inset, i); resize(W, H); },
    // fly somewhere; anything left out keeps its value
    flyTo(o, quick) {
      orbit = o.orbit || 0;
      if (o.x != null) goal.x = o.x; if (o.z != null) goal.z = o.z;
      if (o.dist != null) goal.dist = o.dist;
      if (o.yaw != null) { goal.yaw = o.yaw; cur.yaw -= Math.round((cur.yaw - o.yaw) / (2 * Math.PI)) * 2 * Math.PI; }     // turn the short way round
      if ('pitch' in o) goal.pitch = o.pitch;
      speed = o.speed || 2.6;
      clampGoal();
      if (quick) { cur.x = goal.x; cur.z = goal.z; cur.dist = goal.dist; cur.yaw = goal.yaw; cur.pitch = goal.pitch != null ? goal.pitch : autoPitch(goal.dist); cur.y = Math.max(L.heightAt(cur.x, cur.z), L.WATER) + 1; place(); }
    },
    pan(dx, dz) { const c = Math.cos(cur.yaw), s = Math.sin(cur.yaw); goal.x += dx * c + dz * s; goal.z += -dx * s + dz * c; orbit = 0; speed = 6; clampGoal(); },
    zoom(f) { goal.dist *= f; orbit = 0; speed = 6; clampGoal(); },
    turn(a) { goal.yaw += a; orbit = 0; speed = 6; },
  };
}
