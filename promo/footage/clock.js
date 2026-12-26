// Solgrave footage — the page's clock, taken over.
// capture.mjs injects this file before any of the page's own scripts run (Page.addScriptToEvaluateOnNewDocument),
// so every clock call the game makes lands here. Time then moves only when capture.mjs asks: one call of
// __clk.step() is exactly 1/60 s. That is what makes a clip perfectly even however busy the graphics chip is.
//
// What the game really uses (read from js/ and world.html, 26 Dec 2026), and so what is replaced here:
//   performance.now          world.js (frame loop start, load time), fx.js, ui.js countTo, view.js (click length)
//   requestAnimationFrame    world.js frame loop, fx.js sparks, ui.js countTo
//   setTimeout               ui.js sleep() (all turn sequencing), floats, Pass button, end bursts; world.js swallow()
//   setInterval              ui.js "still alive" ping (?app=1); world.html frames-a-second line
//   Date.now                 ui.js Pass button (engine.js only when no seed is given)
//   CSS animations and transitions (css/style.css: cards dealt, panels rising, banners, floats, hover...)
//     these run on the browser's own animation clock, so each one is paused and moved by hand through the
//     Web Animations interface (document.getAnimations()), again by exactly 1/60 s a frame.
(() => {
  'use strict';
  if (window.__clk) return;
  const FRAME = 1000 / 60;
  const real = {
    setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
    clearInterval: window.clearInterval.bind(window), caf: window.cancelAnimationFrame.bind(window),
    perfNow: performance.now.bind(performance), dateNow: Date.now.bind(Date),
  };
  const epoch = real.dateNow();
  let n = 0;                 // frames stepped since the page began
  let vnow = 0;              // the page's time in milliseconds: always n * FRAME between steps
  let lastId = 1000000, seq = 0;
  const timers = [];         // { id, due, fn, args, every, seq }
  let rafs = [];             // { id, fn }
  const fail = e => { try { console.error('footage clock: a page callback threw: ' + (e && e.stack || e)); } catch (x) {} };

  performance.now = () => vnow;
  Date.now = () => Math.floor(epoch + vnow);
  function addTimer(fn, ms, args, repeat) {
    if (typeof fn !== 'function') { const src = String(fn); fn = () => (0, eval)(src); }
    ms = +ms || 0; if (ms < 0) ms = 0;
    const id = ++lastId;
    timers.push({ id, due: vnow + ms, fn, args, every: repeat ? Math.max(ms, 1) : 0, seq: ++seq });
    return id;
  }
  function dropTimer(id) {
    const i = timers.findIndex(t => t.id === id);
    if (i >= 0) timers.splice(i, 1); else { real.clearTimeout(id); real.clearInterval(id); }
  }
  window.setTimeout = (fn, ms, ...args) => addTimer(fn, ms, args, false);
  window.setInterval = (fn, ms, ...args) => addTimer(fn, ms, args, true);
  window.clearTimeout = dropTimer;
  window.clearInterval = dropTimer;
  window.requestAnimationFrame = fn => { const id = ++lastId; rafs.push({ id, fn }); return id; };
  window.cancelAnimationFrame = id => { const i = rafs.findIndex(r => r.id === id); if (i >= 0) rafs.splice(i, 1); else real.caf(id); };

  // let everything the last callback set going (promise continuations, and whatever they start) run before the next one
  const ch = new MessageChannel();
  let hopDone = null;
  ch.port1.onmessage = () => { const r = hopDone; hopDone = null; if (r) r(); };
  const hop = () => new Promise(r => { hopDone = r; ch.port2.postMessage(0); });

  // CSS animations and transitions: found, paused, and from then on moved 1/60 s a frame
  const anims = new WeakMap();
  let animCount = 0;
  function stepAnims(ms) {
    let list;
    try { list = document.getAnimations(); } catch (e) { return; }
    animCount = 0;
    for (const a of list) {
      let s = anims.get(a);
      if (!s) {                                   // new since the last frame: it starts now, at nought
        s = { t: 0, done: a.playState === 'finished' };
        anims.set(a, s);
        if (!s.done) { try { a.pause(); a.currentTime = 0; } catch (e) {} animCount++; }
        continue;
      }
      if (s.done) continue;
      s.t += ms;
      let end = Infinity;
      try { end = a.effect.getComputedTiming().endTime; } catch (e) {}
      if (s.t >= end - 1e-6) { s.done = true; try { a.finish(); } catch (e) {} }      // its end events fire as they would
      else { try { a.currentTime = s.t; } catch (e) {} animCount++; }
    }
  }

  let busy = false;
  // advance the page by `count` frames of 1/60 s; px, py: where the pointer is (to report what cursor the page shows there)
  async function step(count, px, py) {
    if (busy) throw new Error('footage clock: step() called while a step is running');
    busy = true;
    try {
      for (let c = 0; c < (count || 1); c++) {
        const target = (n + 1) * FRAME;
        for (let guard = 0; guard < 20000; guard++) {       // timers that fall due before this frame, in order
          let best = null;
          for (const t of timers) if (t.due <= target && (!best || t.due < best.due || (t.due === best.due && t.seq < best.seq))) best = t;
          if (!best) break;
          if (best.due > vnow) vnow = best.due;
          if (best.every) { best.due += best.every; best.seq = ++seq; } else timers.splice(timers.indexOf(best), 1);
          try { best.fn.apply(window, best.args); } catch (e) { fail(e); }
          await hop();
        }
        n++; vnow = n * FRAME;
        const list = rafs; rafs = [];                      // then the frame itself
        for (const r of list) { try { r.fn(vnow); } catch (e) { fail(e); } }
        await hop();
        stepAnims(FRAME);
      }
    } finally { busy = false; }
    return state(px, py);
  }
  function state(px, py) {
    const W = window.World, o = { n, t: vnow / 1000, anims: animCount, timers: timers.length };
    if (W && W.built && W.view) { o.wf = W.frames; o.wt = W.time; }
    if (px != null) { const e = document.elementFromPoint(px, py); o.cur = e ? getComputedStyle(e).cursor : ''; }
    return o;
  }
  window.__clk = { step, state, real, FRAME, get n() { return n; }, get now() { return vnow; } };

  // ---------- helpers for the shots (none of this changes a file of the game) ----------
  const cap = (window.__cap = { marks: [], sounds: [], music: [] });
  // draw the 3D world at a pixel ratio (2 = the game's q=high on a double-density screen; lower while fast-forwarding)
  cap.pr = v => { const W = window.World; if (!W || !W.renderer) return 0; if (W.renderer.getPixelRatio() !== v) { W.renderer.setPixelRatio(v); window.dispatchEvent(new Event('resize')); } return W.renderer.getPixelRatio(); };
  // note which game sound is asked for when (js/fx.js plays them; a hidden Chrome is muted)
  const VOL = { hover: 0.25, click: 0.5, card: 0.6, gain: 0.6, turn: 0.5 };
  cap.hookSound = () => {
    const S = window.FX && window.FX.Snd;
    if (!S || S.__hooked) return !!S;
    S.__hooked = true;
    const play = S.play, music = S.music;
    if (S.wantMusic) cap.music.push({ ms: 0, name: S.wantMusic });
    S.play = function (name, vol) { if (S.on) cap.sounds.push({ ms: vnow, name, vol: vol != null ? vol : VOL[name] || 0.8 }); return play.apply(this, arguments); };
    S.music = function (name) { const last = cap.music[cap.music.length - 1]; if (name && (!last || last.name !== name)) cap.music.push({ ms: vnow, name }); return music.apply(this, arguments); };
    return true;
  };
  cap.mark = (label, extra) => { cap.marks.push(Object.assign({ ms: vnow, label }, extra || {})); };
  // a time-lapse: the game runs `count` frames for every picture, and only the last of them is drawn
  // (while drawing is off the game still moves everything; only the work of the graphics chip is left out)
  cap.draw = on => {
    const W = window.World, r = W && W.renderer;
    if (!r) return false;
    if (!cap.render) cap.render = r.render;
    r.render = on ? cap.render : function (scene, camera) {
      if (scene && scene.isScene && scene.matrixWorldAutoUpdate !== false) scene.updateMatrixWorld();
      if (camera && camera.parent === null && camera.matrixWorldAutoUpdate !== false) camera.updateMatrixWorld();
    };
    return true;
  };
  cap.lapse = async (count, px, py) => {
    if (count > 1) { cap.draw(false); try { await window.__clk.step(count - 1); } finally { cap.draw(true); } }
    return window.__clk.step(1, px, py);
  };

  // a camera the shot moves itself: f(s) gives { x, y, z, dist, yaw, pitch } (what the camera looks at, from how far,
  // turned and tilted how) at s seconds; s is 0 at the first recorded frame when `lead` frames are run before it
  const rig = (window.__rig = {
    // for paths: ss(a, b, s) goes 0 -> 1 between s = a and s = b, starting and stopping gently (no jerk at either end);
    // mix(p, q, k) blends two numbers; look(cx, cy, cz, tx, ty, tz) is the view from a camera at c looking at t
    ss(a, b, s) { const k = Math.min(1, Math.max(0, (s - a) / (b - a))); return k * k * k * (k * (k * 6 - 15) + 10); },
    mix(p, q, k) { return p + (q - p) * k; },
    look(cx, cy, cz, tx, ty, tz) { const dx = cx - tx, dy = cy - ty, dz = cz - tz, dist = Math.hypot(dx, dy, dz); return { x: tx, y: ty, z: tz, dist, yaw: Math.atan2(dx, dz), pitch: Math.asin(dy / dist) }; },
    on(f, lead) {
      const W = window.World, v = W.view;
      if (!rig.orig) rig.orig = v.update;
      rig.f = f; rig.t0 = W.time + ((lead || 0) + 1) / 60;
      v.update = () => rig.place(W.time - rig.t0);
      rig.place(-((lead || 0) + 1) / 60);
    },
    place(s) {
      const W = window.World, v = W.view, cam = W.camera, p = rig.f(s);
      const cp = Math.cos(p.pitch), sp = Math.sin(p.pitch);
      cam.position.set(p.x + p.dist * Math.sin(p.yaw) * cp, p.y + p.dist * sp, p.z + p.dist * Math.cos(p.yaw) * cp);
      cam.lookAt(p.x, p.y, p.z);
      v.cur.x = v.goal.x = p.x; v.cur.z = v.goal.z = p.z; v.cur.dist = v.goal.dist = p.dist; v.cur.yaw = v.goal.yaw = p.yaw; v.cur.pitch = p.pitch; v.cur.y = p.y;
      rig.s = s;
    },
    off() { if (rig.orig) { window.World.view.update = rig.orig; rig.orig = null; } },
  });
})();
