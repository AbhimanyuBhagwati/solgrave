/* Solgrave — sparks over the panels, and sound. */
(function () {
  'use strict';
  const FX = (window.FX = {});

  // ---------- sparks drawn over the panels (the world itself is drawn in 3D by js/world) ----------
  const top = document.getElementById('fx');
  const tctx = top.getContext('2d');
  let W = 0, H = 0, DPR = 1, running = false;
  const parts = [];
  FX.mood = 0; // 0 dusk .. 1 deep night

  function resize() {
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    top.width = W * DPR; top.height = H * DPR; top.style.width = W + 'px'; top.style.height = H + 'px';
    tctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }
  let last = performance.now();
  function frame(now) {
    const dt = Math.min(50, now - last) / 16.67; last = now;
    tctx.clearRect(0, 0, W, H);
    tctx.globalCompositeOperation = 'lighter';
    for (let i = parts.length - 1; i >= 0; i--) {
      const p = parts[i];
      p.life -= dt / p.max;
      if (p.life <= 0) { parts.splice(i, 1); continue; }
      p.vy += p.g * dt; p.vx *= 0.985; p.vy *= 0.985;
      p.x += p.vx * dt; p.y += p.vy * dt;
      tctx.globalAlpha = Math.min(1, p.life * 1.6);
      tctx.fillStyle = p.c;
      tctx.beginPath(); tctx.arc(p.x, p.y, p.r * (0.4 + p.life * 0.6), 0, 6.28); tctx.fill();
    }
    tctx.globalAlpha = 1; tctx.globalCompositeOperation = 'source-over';
    if (parts.length) requestAnimationFrame(frame); else running = false;     // nothing to draw: stop until the next burst
  }
  const wake = () => { if (!running) { running = true; last = performance.now(); requestAnimationFrame(frame); } };
  FX.burst = function (x, y, color, n, power, gravity) {
    n = n || 24; power = power || 4;
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.28, v = power * (0.3 + Math.random());
      parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: gravity == null ? 0.05 : gravity,
        r: 1.5 + Math.random() * 3, c: color, life: 1, max: 30 + Math.random() * 40 });
    }
    wake();
  };
  FX.rise = function (x, y, color, n) {
    for (let i = 0; i < (n || 14); i++)
      parts.push({ x: x + (Math.random() - 0.5) * 30, y: y + (Math.random() - 0.5) * 10, vx: (Math.random() - 0.5) * 1.2,
        vy: -(1 + Math.random() * 2.5), g: -0.01, r: 1.2 + Math.random() * 2.4, c: color, life: 1, max: 40 + Math.random() * 40 });
    wake();
  };
  window.addEventListener('resize', resize);
  resize();

  // ---------- sound ----------
  const Snd = (FX.Snd = { on: true, musicOn: true, ctx: null, buf: {}, cur: null, curName: null });
  const SFX = ['click', 'hover', 'card', 'draft', 'muster', 'march', 'rite', 'vow', 'horn', 'clash', 'gain', 'track',
    'pass', 'turn', 'nightfall', 'swallow', 'victory', 'defeat'];
  const MUSIC = ['music-title', 'music-play', 'music-dusk3', 'music-battle', 'music-end'];
  const VOL = { hover: 0.25, click: 0.5, card: 0.6, gain: 0.6, turn: 0.5 };

  Snd.init = function () {
    if (Snd.ctx) { if (Snd.ctx.state === 'suspended') Snd.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    const ctx = (Snd.ctx = new AC());
    Snd.master = ctx.createGain(); Snd.master.gain.value = Snd.on ? 1 : 0; Snd.master.connect(ctx.destination);
    Snd.sfxBus = ctx.createGain(); Snd.sfxBus.gain.value = 0.8; Snd.sfxBus.connect(Snd.master);
    Snd.musicBus = ctx.createGain(); Snd.musicBus.gain.value = Snd.musicOn ? 0.55 : 0; Snd.musicBus.connect(Snd.master);
    for (const n of SFX.concat(MUSIC)) load(n);
  };
  function load(name) {
    return fetch('assets/audio/' + name + '.mp3').then(r => { if (!r.ok) throw 0; return r.arrayBuffer(); })
      .then(b => Snd.ctx.decodeAudioData(b)).then(buf => {
        Snd.buf[name] = buf;
        if (Snd.wantMusic === name) Snd.music(name);
      }).catch(() => {});
  }
  Snd.play = function (name, vol) {
    if (!Snd.ctx || !Snd.on) return;
    const ctx = Snd.ctx, b = Snd.buf[name];
    if (b) {
      const s = ctx.createBufferSource(), g = ctx.createGain();
      s.buffer = b; g.gain.value = vol != null ? vol : VOL[name] || 0.8;
      s.connect(g); g.connect(Snd.sfxBus); s.start();
    } else synth(name);
  };
  Snd.music = function (name) {
    Snd.wantMusic = name;
    if (!Snd.ctx || Snd.curName === name) return;
    const ctx = Snd.ctx, b = Snd.buf[name];
    if (!b) return;
    const t = ctx.currentTime;
    if (Snd.cur) {
      const old = Snd.cur;
      old.g.gain.cancelScheduledValues(t); old.g.gain.setValueAtTime(old.g.gain.value, t);
      old.g.gain.linearRampToValueAtTime(0, t + 2.2);
      old.s.stop(t + 2.3);
    }
    const s = ctx.createBufferSource(), g = ctx.createGain();
    s.buffer = b; s.loop = name !== 'music-end';
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(1, t + 2.2);
    s.connect(g); g.connect(Snd.musicBus); s.start();
    Snd.cur = { s, g }; Snd.curName = name;
  };
  Snd.toggle = function () {
    Snd.on = !Snd.on;
    if (Snd.ctx) Snd.master.gain.value = Snd.on ? 1 : 0;
    return Snd.on;
  };

  // Small built-in synth, used only when a sound file is missing.
  function tone(f, d, type, v, when, f2) {
    const ctx = Snd.ctx, t = ctx.currentTime + (when || 0);
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type || 'sine'; o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v || 0.2, t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(g); g.connect(Snd.sfxBus); o.start(t); o.stop(t + d + 0.05);
  }
  function noise(d, v, freq, when) {
    const ctx = Snd.ctx, t = ctx.currentTime + (when || 0);
    const b = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * d), ctx.sampleRate), data = b.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / data.length);
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = b; f.type = 'lowpass'; f.frequency.value = freq || 1200; g.gain.value = v || 0.2;
    s.connect(f); f.connect(g); g.connect(Snd.sfxBus); s.start(t);
  }
  function synth(n) {
    switch (n) {
      case 'click': tone(660, 0.06, 'triangle', 0.12); break;
      case 'hover': tone(1200, 0.03, 'sine', 0.03); break;
      case 'card': noise(0.18, 0.18, 3000); break;
      case 'draft': tone(880, 0.3, 'sine', 0.12); tone(1320, 0.35, 'sine', 0.08, 0.06); break;
      case 'muster': tone(120, 0.18, 'sine', 0.4, 0, 60); noise(0.08, 0.2, 900); break;
      case 'march': noise(0.4, 0.15, 700); break;
      case 'rite': [392, 494, 587, 784].forEach((f, i) => tone(f, 0.7, 'sine', 0.09, i * 0.08)); break;
      case 'vow': tone(196, 0.9, 'sine', 0.2); noise(0.6, 0.05, 2500); break;
      case 'horn': tone(147, 1.2, 'sawtooth', 0.1, 0, 196); tone(220, 1.0, 'triangle', 0.1, 0.25); break;
      case 'clash': noise(0.5, 0.5, 5000); tone(70, 0.9, 'sine', 0.6, 0, 35); break;
      case 'gain': tone(784, 0.25, 'sine', 0.12); tone(1175, 0.4, 'sine', 0.12, 0.09); break;
      case 'track': [523, 659, 784].forEach((f, i) => tone(f, 0.4, 'triangle', 0.12, i * 0.1)); break;
      case 'pass': tone(110, 0.4, 'sine', 0.25, 0, 70); break;
      case 'turn': tone(988, 0.6, 'sine', 0.1); break;
      case 'nightfall': tone(65, 3.5, 'sine', 0.5); tone(98, 3, 'sine', 0.2); noise(2, 0.08, 400); break;
      case 'swallow': tone(160, 3, 'sawtooth', 0.25, 0, 28); noise(3, 0.4, 300); break;
      case 'victory': [392, 523, 659, 784, 1047].forEach((f, i) => tone(f, 1.2, 'triangle', 0.14, i * 0.16)); break;
      case 'defeat': [392, 349, 294, 262].forEach((f, i) => tone(f, 1.2, 'sine', 0.14, i * 0.3)); break;
    }
  }
})();
