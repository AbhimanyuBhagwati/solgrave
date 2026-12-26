// Solgrave — the living world behind the game: builds the scene, runs the frame loop, and offers the game a small set of commands
// (window.World). The rules know nothing about any of this; the interface tells the world what to show.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import * as L from './land.js';
import { buildTerrain } from './terrain.js';
import { buildAtmosphere } from './atmo.js';
import { buildView } from './view.js';
import { buildProps } from './props.js';
import { buildFigures, HOUSE_COL, modelKey, CLASH_END } from './figures.js';

const Q = new URLSearchParams(location.search);
const QUALITY = { low: { pr: 1, shadow: 2048, msaa: 0, grass: 0.45 }, med: { pr: 1.5, shadow: 4096, msaa: 4, grass: 1 }, high: { pr: 2, shadow: 4096, msaa: 4, grass: 1 } }[Q.get('q') || 'med'];
const World = { ready: null, built: false };
window.World = World;

World.ready = (async function init() {
  const canvas = document.getElementById('world');
  const t0 = performance.now();
  L.build();
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, QUALITY.pr));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(34, 1, 1, 6000);
  const view = buildView(camera, canvas);

  const terrain = buildTerrain();
  scene.add(terrain.mesh);
  const atmo = buildAtmosphere(scene, terrain.distTex);
  atmo.sun.shadow.mapSize.set(QUALITY.shadow, QUALITY.shadow);
  const shared = { uSink: terrain.uniforms.uSink, uTime: terrain.uniforms.uTime };
  const props = buildProps(scene, shared);

  // ----- sparks, motes and dust -----
  const PN = 1400, pPos = new Float32Array(PN * 3), pCol = new Float32Array(PN * 4), pSize = new Float32Array(PN), pVel = new Float32Array(PN * 3), pLife = new Float32Array(PN * 2), pDrag = new Float32Array(PN);
  let pNext = 0;
  const pGeo = new THREE.BufferGeometry();
  pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
  pGeo.setAttribute('aCol', new THREE.BufferAttribute(pCol, 4));
  pGeo.setAttribute('aSize', new THREE.BufferAttribute(pSize, 1));
  const points = new THREE.Points(pGeo, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: { uScale: { value: 600 } },
    vertexShader: `attribute vec4 aCol; attribute float aSize; uniform float uScale; varying vec4 vCol;
      void main(){ vCol = aCol; vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv; gl_PointSize = aSize * uScale / -mv.z; }`,
    fragmentShader: `varying vec4 vCol; void main(){ float d = length(gl_PointCoord - .5); float a = smoothstep(.5, .0, d); gl_FragColor = vec4(vCol.rgb * a * a * vCol.a, 1.); }`,
  }));
  points.frustumCulled = false; points.renderOrder = 40;
  scene.add(points);
  const tc = new THREE.Color();
  function spark(x, y, z, vx, vy, vz, color, size, life, drag = 0.6, bright = 1) {
    const i = pNext; pNext = (pNext + 1) % PN;
    pPos[i * 3] = x; pPos[i * 3 + 1] = y; pPos[i * 3 + 2] = z;
    pVel[i * 3] = vx; pVel[i * 3 + 1] = vy; pVel[i * 3 + 2] = vz;
    tc.set(color);
    pCol[i * 4] = tc.r * bright; pCol[i * 4 + 1] = tc.g * bright; pCol[i * 4 + 2] = tc.b * bright; pCol[i * 4 + 3] = 1;
    pSize[i] = size; pLife[i * 2] = life; pLife[i * 2 + 1] = life; pDrag[i] = drag;
  }
  function burst(p, color, n = 40, speed = 9, size = 0.55, up = 6) {
    for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, e = Math.random() * 1.2, s = speed * (0.35 + Math.random() * 0.65);
      spark(p.x, p.y + 1.2, p.z, Math.cos(a) * Math.cos(e) * s, Math.sin(e) * s + up * Math.random(), Math.sin(a) * Math.cos(e) * s, color, size * (0.5 + Math.random()), 0.6 + Math.random() * 0.9, 1.8, 2.2); }
  }
  function dust(p, color = '#cbb89a', n = 22) {
    for (let i = 0; i < n; i++) { const a = (i / n) * 6.283 + Math.random() * 0.3; spark(p.x + Math.cos(a) * 1.2, p.y + 0.2, p.z + Math.sin(a) * 1.2, Math.cos(a) * 6, 0.8 + Math.random() * 1.4, Math.sin(a) * 6, color, 0.9, 0.5 + Math.random() * 0.4, 4.5, 0.5); }
  }
  let doomProv = 0;
  const craterY = L.heightAt(L.VOLCANO.x, L.VOLCANO.z);
  const provPoint = (i, out) => { for (let k = 0; k < 12; k++) { const [x, z] = L.polar(17 + Math.sqrt(Math.random()) * 33, L.axisDeg(i) + (Math.random() - 0.5) * 58); if (L.provAt(x, z) === i) return out.set(x, L.heightAt(x, z), z); } return null; };
  const pv = new THREE.Vector3();
  function ambient(dt) {
    const sink = shared.uSink.value;
    let n = dt * 34 * atmo.cur.well;                    // motes rising from the Sunwell
    while (n > Math.random()) { n--; const a = Math.random() * 6.283, r = Math.sqrt(Math.random()) * 6.2; spark(Math.cos(a) * r, 1, Math.sin(a) * r, (Math.random() - 0.5) * 0.6, 2.5 + Math.random() * 5, (Math.random() - 0.5) * 0.6, '#ffd27a', 0.3 + Math.random() * 0.45, 2.5 + Math.random() * 3, 0.1, 1.6); }
    if (sink[2] < 0.05) { n = dt * 16; while (n > Math.random()) { n--; if (provPoint(2, pv)) spark(pv.x, pv.y + 0.3, pv.z, (Math.random() - 0.5) * 1.2, 1.5 + Math.random() * 3.5, (Math.random() - 0.5) * 1.2, '#ff7a2a', 0.22 + Math.random() * 0.3, 1.6 + Math.random() * 2, 0.2, 2.4); } }
    if (sink[2] < 0.05) { n = dt * 30; while (n > Math.random()) { n--; const a = Math.random() * 6.283, r = Math.random() * 2.2;
      spark(L.VOLCANO.x + Math.cos(a) * r, craterY + 0.5, L.VOLCANO.z + Math.sin(a) * r, (Math.random() - 0.5) * 2 + 0.8, 3 + Math.random() * 7, (Math.random() - 0.5) * 2, Math.random() < 0.3 ? '#ffc04d' : '#ff5a1a', 0.3 + Math.random() * 0.5, 2 + Math.random() * 3, 0.25, 2.2); } }
    if (sink[3] < 0.05) { n = dt * 7; while (n > Math.random()) { n--; if (provPoint(3, pv)) spark(pv.x, pv.y + 2 + Math.random() * 4, pv.z, 1.2 + Math.random(), -0.5 - Math.random() * 0.5, 0.6, '#ffe6ee', 0.28, 3 + Math.random() * 2, 0.05, 0.55); } }
    if (sink[1] < 0.05) { n = dt * 22; while (n > Math.random()) { n--; if (provPoint(1, pv) && pv.y > 3.2) spark(pv.x, pv.y + 0.1, pv.z, 0, 0.15, 0, Math.random() < 0.5 ? '#dff1ff' : '#b9a8ff', 0.5 + Math.random() * 0.7, 0.35 + Math.random() * 0.5, 0.1, 2.6); } }      // glints on the glass
    for (const i of [4, 5]) if (sink[i] < 0.05) { n = dt * 5; while (n > Math.random()) { n--; if (provPoint(i, pv) && pv.y > L.WATER - 0.4) spark(pv.x, Math.max(pv.y, L.WATER) + 0.6 + Math.random() * 2.2, pv.z, (Math.random() - 0.5) * 0.9, (Math.random() - 0.5) * 0.5, (Math.random() - 0.5) * 0.9, i === 4 ? '#bfe9ff' : '#d9f58a', 0.2 + Math.random() * 0.16, 3 + Math.random() * 3, 0.02, 1.9); } }   // fireflies
    if (sink[6] < 0.05) { n = dt * 9; while (n > Math.random()) { n--; if (provPoint(6, pv)) spark(pv.x, pv.y + 0.3, pv.z, 2.6 + Math.random() * 2, 0.25 + Math.random() * 0.5, 1 + Math.random(), '#f1e6d6', 0.5 + Math.random() * 0.7, 1.6 + Math.random() * 1.6, 0.15, 0.22); } }         // salt dust on the wind
    if (doomProv > 0 && sink[doomProv] < 0.05) { n = dt * 26; while (n > Math.random()) { n--; if (provPoint(doomProv, pv) && L.edgeDist(pv.x, pv.z) < 16) spark(pv.x, pv.y + 0.2, pv.z, (Math.random() - 0.5) * 0.8, 1 + Math.random() * 2.6, (Math.random() - 0.5) * 0.8, '#8a4dff', 0.4 + Math.random() * 0.6, 2 + Math.random() * 2.4, 0.1, 1.1); } }
  }
  function stepParticles(dt) {
    for (let i = 0; i < PN; i++) {
      if (pLife[i * 2] <= 0) { if (pCol[i * 4 + 3] !== 0) { pCol[i * 4 + 3] = 0; pSize[i] = 0; } continue; }
      pLife[i * 2] -= dt;
      const d = Math.exp(-pDrag[i] * dt);
      pVel[i * 3] *= d; pVel[i * 3 + 1] = pVel[i * 3 + 1] * d - (pDrag[i] > 1 ? 9 * dt : 0); pVel[i * 3 + 2] *= d;
      pPos[i * 3] += pVel[i * 3] * dt; pPos[i * 3 + 1] += pVel[i * 3 + 1] * dt; pPos[i * 3 + 2] += pVel[i * 3 + 2] * dt;
      const k = Math.max(0, pLife[i * 2] / pLife[i * 2 + 1]);
      pCol[i * 4 + 3] = Math.min(1, k * 2.5) * Math.min(1, (1 - k) * 8 + 0.15);
    }
    pGeo.attributes.position.needsUpdate = pGeo.attributes.aCol.needsUpdate = pGeo.attributes.aSize.needsUpdate = true;
  }

  // ----- smoke from the volcano: soft dark puffs (the sparks above are light; these are not) -----
  const SN = 96, sPos = new Float32Array(SN * 3), sInfo = new Float32Array(SN * 2).fill(1), sAge = new Float32Array(SN).fill(9), sLife = new Float32Array(SN).fill(1), sVel = new Float32Array(SN * 3);
  const sGeo = new THREE.BufferGeometry();
  sGeo.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
  sGeo.setAttribute('aInfo', new THREE.BufferAttribute(sInfo, 2));        // x: how far through its life, y: a random number
  const smoke = new THREE.Points(sGeo, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, fog: false, uniforms: { uScale: points.material.uniforms.uScale, uHot: { value: new THREE.Color('#ff6a2a') }, uCol: { value: new THREE.Color('#2b222c') } },
    vertexShader: `attribute vec2 aInfo; uniform float uScale; varying vec2 vI;
      void main(){ vI = aInfo; vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv; gl_PointSize = (2.4 + 9. * aInfo.x) * (.75 + .5 * aInfo.y) * uScale / -mv.z; }`,
    fragmentShader: `uniform vec3 uHot, uCol; varying vec2 vI;
      void main(){ float d = length(gl_PointCoord - .5) * 2.; float a = smoothstep(1., .2, d) * smoothstep(0., .07, vI.x) * (1. - vI.x) * .6;
        gl_FragColor = vec4(mix(uHot * 1.5, uCol, smoothstep(0., .2, vI.x)), a); }`,
  }));
  smoke.frustumCulled = false; smoke.renderOrder = 39;
  scene.add(smoke);
  let sNext = 0, sAcc = 0;
  function stepSmoke(dt) {
    const on = shared.uSink.value[2] < 0.05;
    sAcc = on ? sAcc + dt * 8 : 0;
    while (sAcc > 1) {
      sAcc--;
      const i = sNext, a = Math.random() * 6.283, r = Math.random() * 1.7; sNext = (sNext + 1) % SN;
      sPos[i * 3] = L.VOLCANO.x + Math.cos(a) * r; sPos[i * 3 + 1] = craterY + 0.3; sPos[i * 3 + 2] = L.VOLCANO.z + Math.sin(a) * r;
      sVel[i * 3] = 1.1 + Math.random() * 1.3; sVel[i * 3 + 1] = 3 + Math.random() * 2.2; sVel[i * 3 + 2] = -0.7 + Math.random() * 0.9;
      sAge[i] = 0; sLife[i] = 6 + Math.random() * 4; sInfo[i * 2 + 1] = Math.random();
    }
    for (let i = 0; i < SN; i++) {
      if (sAge[i] >= sLife[i]) { sInfo[i * 2] = 1; continue; }
      sAge[i] += dt;
      const k = Math.min(1, sAge[i] / sLife[i]);
      sPos[i * 3] += sVel[i * 3] * dt * (0.5 + 1.2 * k); sPos[i * 3 + 1] += sVel[i * 3 + 1] * dt * (1 - k * 0.5); sPos[i * 3 + 2] += sVel[i * 3 + 2] * dt;
      sInfo[i * 2] = k;
    }
    sGeo.attributes.position.needsUpdate = sGeo.attributes.aInfo.needsUpdate = true;
  }

  // ----- birds: two small flocks wheeling over the land -----
  const birdU = { uTime: shared.uTime, uLight: { value: 1 } };
  (function birds() {
    const N = 24, g = new THREE.InstancedBufferGeometry(), R = L.rng(5);
    // one bird, seen from above: a thin body and two swept wings; aWing says how far along the wing a corner is (the tips beat most)
    g.setAttribute('position', new THREE.Float32BufferAttribute([
      0, 0, 0.5, 0.09, 0, -0.5, -0.09, 0, -0.5,                                        // body
      0, 0, 0.3, -0.75, 0, 0.12, -0.05, 0, -0.12,   -0.75, 0, 0.12, -1.5, 0, -0.34, -0.05, 0, -0.12,   // left wing: inner, outer
      0, 0, 0.3, 0.05, 0, -0.12, 0.75, 0, 0.12,     0.75, 0, 0.12, 0.05, 0, -0.12, 1.5, 0, -0.34], 3));
    g.setAttribute('aWing', new THREE.Float32BufferAttribute([0, 0, 0, 0, 0.5, 0, 0.5, 1, 0, 0, 0, 0.5, 0.5, 0, 1], 1));
    const a = new Float32Array(N * 4), b = new Float32Array(N * 4);
    const homes = [[-33, 18, 19, 1], [6, 34, 22, 0], [30, -22, 30, 1]];        // x, z, height, dark (ravens) or pale
    for (let i = 0; i < N; i++) {
      const h = homes[i % 3];
      a.set([h[0] + (R() - 0.5) * 7, h[2] + R() * 8, h[1] + (R() - 0.5) * 7, 7 + R() * 13], i * 4);                        // the point it circles, and how wide
      b.set([R() * 6.283, (0.2 + R() * 0.18) * (i % 3 === 1 ? -1 : 1), 0.5 + R() * 0.3, h[3]], i * 4);                     // where on the circle, turn speed, size, colour
    }
    g.setAttribute('aHome', new THREE.InstancedBufferAttribute(a, 4));
    g.setAttribute('aFly', new THREE.InstancedBufferAttribute(b, 4));
    g.instanceCount = N;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: birdU,
      vertexShader: `attribute float aWing; attribute vec4 aHome, aFly; uniform float uTime; varying float vDark; varying float vW;
        void main(){
          float th = aFly.x + uTime * aFly.y, dir = sign(aFly.y);
          vec3 c = aHome.xyz + vec3(cos(th) * aHome.w, sin(uTime * .31 + aFly.x * 3.) * 1.6, sin(th) * aHome.w);
          vec2 fwd = vec2(-sin(th), cos(th)) * dir;
          vec3 p = position * aFly.z;
          p.y += aWing * aWing * sin(uTime * (6. + aFly.z * 4.) + aFly.x * 9.) * .8 * aFly.z + aWing * .12;      // the wing tips beat
          vec3 w = c + vec3(fwd.y * p.x + fwd.x * p.z, p.y, -fwd.x * p.x + fwd.y * p.z);
          vDark = aFly.w; vW = aWing;
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
        }`,
      fragmentShader: `uniform float uLight; varying float vDark; varying float vW;
        void main(){ vec3 c = mix(vec3(.46, .44, .5), vec3(.04, .035, .05), vDark) * (.7 + .3 * vW) * uLight; gl_FragColor = vec4(c, 1.); }`,
    }));
    m.frustumCulled = false;
    scene.add(m);
  })();

  // ----- short-lived effects: shafts of light, rings spreading over the ground, a flash that lights the land -----
  const fx = [];
  const effect = (dur, step, done) => fx.push({ t: 0, dur, step, done });
  function stepFx(dt) { for (let i = fx.length - 1; i >= 0; i--) { const e = fx[i]; e.t += dt; const k = Math.min(1, e.t / e.dur); e.step(k); if (k >= 1) { e.done && e.done(); fx.splice(i, 1); } } }
  const shaftGeo = new THREE.CylinderGeometry(1, 1, 1, 28, 1, true).translate(0, 0.5, 0), shaftPool = [];
  function shaft(p, color, radius = 1.7, height = 46, life = 0.85, power = 1.3) {
    const m = shaftPool.pop() || new THREE.Mesh(shaftGeo, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false, uniforms: { uCol: { value: new THREE.Color() }, uA: { value: 0 } },
      vertexShader: `varying vec2 vUv; varying vec3 vN, vV; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.); vN = normalMatrix * normal; vV = -mv.xyz; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `uniform vec3 uCol; uniform float uA; varying vec2 vUv; varying vec3 vN, vV;
        void main(){ float f = abs(dot(normalize(vN), normalize(vV)));         // bright down the middle, fading to nothing at the sides: a column of light, not a tube
          gl_FragColor = vec4(uCol * pow(1. - vUv.y, 1.6) * f * f * f * uA, 1.); }`,
    }));
    m.frustumCulled = false; m.renderOrder = 41;
    m.material.uniforms.uCol.value.set(color);
    m.position.copy(p); m.scale.set(radius, height, radius);
    scene.add(m);
    effect(life, k => { m.material.uniforms.uA.value = Math.sin(Math.min(1, k * 5) * 1.5708) * (1 - k) * power; const w = radius * (1 - 0.6 * k); m.scale.set(w, height, w); }, () => { scene.remove(m); shaftPool.push(m); });
  }
  // a ring of light spreading over the ground: a thin bright line with soft edges, the same width however far it has spread
  const waveGeo = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), wavePool = [];
  function wave(p, color, reach = 9, life = 0.6, width = 1.1) {
    const m = wavePool.pop() || new THREE.Mesh(waveGeo, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false, uniforms: { uCol: { value: new THREE.Color() }, uA: { value: 0 }, uW: { value: 0.1 } },
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
      fragmentShader: `uniform vec3 uCol; uniform float uA, uW; varying vec2 vUv;
        void main(){ float r = length(vUv - .5) * 2.; float band = smoothstep(1. - uW * 2., 1. - uW, r) * (1. - smoothstep(1. - uW, 1., r));
          gl_FragColor = vec4(uCol * (band + .1 * (1. - smoothstep(0., 1. - uW, r)) * step(r, 1.)) * uA, 1.); }`,
    }));
    m.renderOrder = 41;
    const u = m.material.uniforms;
    u.uCol.value.set(color); m.position.set(p.x, p.y + 0.45, p.z); m.scale.setScalar(0.5);
    scene.add(m);
    effect(life, k => { const sc = 0.5 + (reach - 0.5) * (1 - (1 - k) * (1 - k)); m.scale.setScalar(sc); u.uW.value = Math.min(0.45, width / sc); u.uA.value = (1 - k) * 1.2; }, () => { scene.remove(m); wavePool.push(m); });
  }
  const flashL = new THREE.PointLight('#ffe2b0', 0, 70, 2);
  scene.add(flashL);
  function flash(p, color, power = 420) { flashL.color.set(color); flashL.position.set(p.x, p.y + 3.5, p.z); effect(0.5, k => { flashL.intensity = power * (1 - k) * (1 - k); }, () => { flashL.intensity = 0; }); }
  // a piece's light leaving it: motes rising from where it fell
  function rise(p, color, n = 44) { for (let i = 0; i < n; i++) spark(p.x + (Math.random() - 0.5) * 2.6, p.y + Math.random() * 2, p.z + (Math.random() - 0.5) * 2.6, (Math.random() - 0.5) * 0.9, 4 + Math.random() * 8, (Math.random() - 0.5) * 0.9, Math.random() < 0.3 ? '#ffffff' : color, 0.35 + Math.random() * 0.45, 1 + Math.random() * 1.2, 0.3, 2); }

  const figures = buildFigures(scene, {
    // a shaft of light where a piece is about to land; a creature gets a wider one
    arriving: (rec, p) => { const big = rec.u.kind === 'eidolon', r = big ? 2.6 : rec.u.kind === 'champion' ? 1.7 : 1.3, life = big ? 1.2 : 0.9;
      shaft(p, HOUSE_COL[rec.u.house], r, 52, life, big ? 1.5 : 1.1); shaft(p, '#fff4dc', r * 0.3, 52, life, 1.6); },      // a soft column in the house's colour round a thin bright core
    landed: (rec, p, soft) => {
      const big = rec.u.kind === 'eidolon', mid = rec.u.kind === 'champion';
      dust(p, '#d8c4a2', soft ? 12 : big ? 44 : 26);
      if (soft) return;
      burst(p, HOUSE_COL[rec.u.house], big ? 80 : mid ? 44 : 26, big ? 12 : 7, 0.5, big ? 9 : 5);
      wave(p, HOUSE_COL[rec.u.house], big ? 11 : mid ? 7.5 : 5.5, big ? 0.7 : 0.5);
      if (big) flash(p, HOUSE_COL[rec.u.house], 520);
      shake(big ? 0.8 : mid ? 0.4 : 0.25);
    },
    struck: (rec, p) => { burst(p, '#ffffff', 16, 7, 0.4, 5); burst(p, HOUSE_COL[rec.u.house], 22, 8, 0.5, 6); },
    died: (rec, p, how) => {
      if (how === 'sink') { burst(p, '#7a3dff', 46, 9, 0.7, 4); return; }
      shaft(p, HOUSE_COL[rec.u.house], 1.2, 40, 1.0, 1.1); shaft(p, '#ffffff', 0.3, 40, 1.0, 1.3); rise(p, HOUSE_COL[rec.u.house]); dust(p, '#cbb89a', 14);
    },
  });

  // ----- grass -----
  (function grass() {
    const R = L.rng(77), blades = [];
    for (let b = 0; b < 7; b++) {
      const a = R() * 6.283, r = R() * 0.4, h = 0.3 + R() * 0.34, w = 0.055, bx = Math.cos(a) * r, bz = Math.sin(a) * r, d = R() * 3.14, lx = Math.cos(d) * w, lz = Math.sin(d) * w, tip = (R() - 0.5) * 0.3;
      blades.push(bx - lx, 0, bz - lz, bx + lx, 0, bz + lz, bx + tip, h, bz + tip * 0.6);
    }
    const g = new THREE.BufferGeometry(), n = blades.length / 3, nor = new Float32Array(n * 3), c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { nor[i * 3 + 1] = 1; const k = blades[i * 3 + 1] > 0 ? 1.25 : 0.5; c[i * 3] = c[i * 3 + 1] = c[i * 3 + 2] = k; }
    g.setAttribute('position', new THREE.Float32BufferAttribute(blades, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    g.setAttribute('color', new THREE.BufferAttribute(c, 3));
    const spec = [[3, 26000, ['#7d9a52', '#a9bb82', '#b9b072']], [5, 13000, ['#56753f', '#6c8a4c']], [4, 11000, ['#3f5c36', '#587544']]];
    const total = Math.round(spec.reduce((s, x) => s + x[1], 0) * QUALITY.grass);
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.9 });
    mat.onBeforeCompile = sh => {
      sh.uniforms.uSink = shared.uSink; sh.uniforms.uTime = shared.uTime;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aProv; attribute float aSeed; uniform float uSink[7]; uniform float uTime;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          float sk = uSink[int(aProv + .5)]; float fall = clamp((sk - aSeed * .4) / .6, 0., 1.);
          transformed.y -= fall * fall * 52. / length(instanceMatrix[1].xyz);
          float wv = sin(uTime * 1.7 + instanceMatrix[3].x * .35 + instanceMatrix[3].z * .28) + .5 * sin(uTime * 2.9 + aSeed * 30.);
          transformed.x += wv * position.y * position.y * .16; transformed.z += wv * position.y * position.y * .09;`);
    };
    const im = new THREE.InstancedMesh(g, mat, total), prov = new Float32Array(total), seed = new Float32Array(total);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), s = new THREE.Vector3(), col = new THREE.Color(), c2 = new THREE.Color();
    let k = 0;
    for (const [pi, count, cols] of spec) {
      const want = Math.round(count * QUALITY.grass);
      for (let made = 0, tries = 0; made < want && tries < want * 30; tries++) {
        const [x, z] = L.polar(Math.sqrt(240 + R() * 2300), L.axisDeg(pi) + (R() - 0.5) * 66);
        if (L.provAt(x, z) !== pi || L.borderDist(x, z) < 0.5 || L.edgeDist(x, z) < 1.0) continue;
        const h = L.heightAt(x, z);
        if (h < L.WATER + 0.25 || 1 - L.normalAt(x, z)[1] > 0.22) continue;
        if (L.fbm(x * 0.16, z * 0.16, 2, 301) < 0.33 || !L.clearOfSeats(x, z, 0.1, 0)) continue;
        const sc = 0.75 + R() * 0.7;
        im.setMatrixAt(k, m4.compose(v.set(x, h - 0.03, z), q.setFromEuler(e.set(0, R() * 6.283, 0)), s.set(sc, sc * (0.8 + R() * 0.6), sc)));
        im.setColorAt(k, col.set(cols[Math.floor(R() * cols.length)]).lerp(c2.set(cols[0]), R() * 0.5).multiplyScalar(0.8 + R() * 0.4));
        prov[k] = pi; seed[k] = R(); k++; made++;
      }
    }
    im.count = k;
    g.setAttribute('aProv', new THREE.InstancedBufferAttribute(prov, 1));
    g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seed, 1));
    im.receiveShadow = true; im.frustumCulled = false; im.name = 'grass';
    scene.add(im);
  })();

  // ----- post-processing -----
  const size = new THREE.Vector2(1, 1);
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: QUALITY.msaa, stencilBuffer: true });
  const composer = new EffectComposer(renderer, target);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(size.clone(), 0.3, 0.55, 1.1);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  // what shiny things reflect: the sky itself
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  let envRT = null, envAt = -1, ageAt = 0, envDue = [];       // envDue: the moments (world time) at which the reflection is to be rebuilt
  function refreshEnv() {
    const copy = new THREE.Mesh(atmo.sky.geometry, atmo.sky.material);
    envScene.add(copy);
    const rt = pmrem.fromScene(envScene, 0, 1, 4000);
    envScene.remove(copy);
    if (envRT) envRT.dispose();
    envRT = rt; scene.environment = rt.texture; scene.environmentIntensity = 0.5;
  }

  function resize() {
    const w = canvas.clientWidth || window.innerWidth, h = canvas.clientHeight || window.innerHeight;
    renderer.setSize(w, h, false);
    composer.setPixelRatio(renderer.getPixelRatio());
    composer.setSize(w, h);
    view.resize(w, h);
    size.set(w, h);
    points.material.uniforms.uScale.value = h * renderer.getPixelRatio() * 0.9;
  }
  window.addEventListener('resize', resize);

  // ----- labels drawn over the world: one plate per province, one strength badge per piece -----
  const labels = document.getElementById('wlabels');
  const plates = {}, badges = new Map();
  for (const id of L.PROV_IDS) { const e = document.createElement('div'); e.className = 'plate'; e.dataset.id = id; labels.appendChild(e); plates[id] = e; }
  const pr = new THREE.Vector3(), right = new THREE.Vector3();
  function toScreen(x, y, z) { pr.set(x, y, z).project(camera); return pr.z > 1 ? null : [(pr.x * 0.5 + 0.5) * size.x, (-pr.y * 0.5 + 0.5) * size.y]; }
  function layoutLabels() {
    const sc = L.clamp(150 / view.cur.dist, 0.78, 1.3).toFixed(3);
    for (const id of L.PROV_IDS) {
      const h = L.hubs[id], e = plates[id], i = L.PROV_IDS.indexOf(id);
      const p = shared.uSink.value[i] > 0.02 ? null : toScreen(h.x, (id === 'sunwell' ? 2.2 : h.y + 0.8), h.z);
      if (!p) { e.style.display = 'none'; continue; }
      e.style.display = ''; e.style.transform = 'translate(' + p[0].toFixed(1) + 'px,' + p[1].toFixed(1) + 'px) translate(-50%,-100%) scale(' + sc + ')';     // the plate sits above its spot, clear of a piece standing in front
    }
    for (const [id, e] of badges) {
      const rec = figures.units.get(id);
      if (!rec || rec.dying) { e.remove(); badges.delete(id); continue; }
      const br = (rec.u.kind === 'blade' ? 1.5 : rec.u.kind === 'champion' ? 1.9 : 2.1) * L.FIG * 0.8;
      right.setFromMatrixColumn(camera.matrixWorld, 0);
      const p = toScreen(rec.g.position.x + right.x * br, rec.g.position.y + 0.5, rec.g.position.z + right.z * br);
      if (!p) { e.style.display = 'none'; continue; }
      e.style.display = ''; e.style.transform = 'translate(' + p[0].toFixed(1) + 'px,' + p[1].toFixed(1) + 'px) translate(-50%,-50%) scale(' + sc + ')';
    }
  }

  // ----- province states, eased toward what the game last asked for -----
  const stateGoal = Array.from({ length: 7 }, () => [0, 0, 0, 0]);       // target glow, raided, umbra, hover
  const sinkGoal = new Float32Array(7);
  let targets = new Set(), hoverProv = -1, hoverUnit = null, shakeAmt = 0;
  const shake = a => { shakeAmt = Math.max(shakeAmt, a); };
  const handlers = { prov: null, unit: null, hover: null, blow: null };
  function easeStates(dt) {
    const st = terrain.uniforms.uState.value, sink = shared.uSink.value;
    for (let i = 0; i < 7; i++) {
      const g = stateGoal[i], s = st[i];
      s.x += (g[0] - s.x) * Math.min(1, dt * 9); s.y += (g[1] - s.y) * Math.min(1, dt * 2.5); s.z += (g[2] - s.z) * Math.min(1, dt * 0.9);
      s.w += ((hoverProv === i ? (targets.has(L.PROV_IDS[i]) ? 1 : 0.45) : g[3]) - s.w) * Math.min(1, dt * 10);
      if (sink[i] < sinkGoal[i]) sink[i] = Math.min(sinkGoal[i], sink[i] + dt / 2.6);
    }
    atmo.waterU.uSink.value = L.clamp((sink[4] - 0.15) / 0.6, 0, 1);
  }

  // ----- pointer: which province or piece is under it -----
  const hit = new THREE.Vector3();
  function under(ray) {
    const fu = figures.pick(ray), g = view.groundHit(ray, hit);
    const gd = g ? g.distanceTo(ray.origin) : 1e9;
    const i = g ? L.provAt(g.x, g.z) : -1, ground = i >= 0 && shared.uSink.value[i] < 0.02 ? L.PROV_IDS[i] : null;
    if (fu && fu[1] < gd + 0.5) return { unit: fu[0].id, prov: fu[0].loc, ground };      // a piece, and the ground seen behind it
    return ground ? { prov: ground, ground } : {};
  }
  let lastHover = '';
  view.on('hover', (x, y, ray) => {
    const u = under(ray), key = (u.unit || '') + '|' + (u.prov || '');
    if (key === lastHover) return;
    lastHover = key;
    hoverProv = u.prov ? L.PROV_IDS.indexOf(u.prov) : -1; hoverUnit = u.unit || null;
    figures.setHover(hoverUnit);
    const rec = hoverUnit && figures.units.get(hoverUnit);
    canvas.style.cursor = (u.prov && targets.has(u.prov)) || (rec && rec.mark) ? 'pointer' : '';
    handlers.hover && handlers.hover(u.prov || null, u.unit || null);
  });
  canvas.addEventListener('pointerleave', () => { hoverProv = -1; lastHover = ''; figures.setHover(null); handlers.hover && handlers.hover(null, null); });
  view.on('click', (x, y, ray) => {
    const u = under(ray);
    if (u.unit && handlers.unit) return handlers.unit(u.unit, u.ground);
    if (u.prov && handlers.prov) handlers.prov(u.prov);
  });

  // ----- the frame loop -----
  let last = performance.now(), time = 0, frames = 0, running = true;
  const camOff = new THREE.Vector3();
  function frame(now) {
    requestAnimationFrame(frame);
    if (!running || document.hidden) { last = now; return; }
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now; time += dt; frames++;
    view.update(dt);
    if (shakeAmt > 0.002) { camOff.set((Math.random() - 0.5), (Math.random() - 0.5), (Math.random() - 0.5)).multiplyScalar(shakeAmt * view.cur.dist * 0.02); camera.position.add(camOff); shakeAmt *= Math.exp(-dt * 7); }
    const a = atmo.update(dt, time);
    terrain.uniforms.uMistCol.value.copy(atmo.mistCol);
    atmo.forge.visible = shared.uSink.value[2] < 0.3;
    renderer.toneMappingExposure = a.expo;
    terrain.uniforms.uTime.value = time;
    terrain.uniforms.uLava.value = 1;
    easeStates(dt);
    props.update(shared.uSink.value);
    figures.shared.right.setFromMatrixColumn(camera.matrixWorld, 0); figures.shared.eye.copy(camera.position);
    figures.shared.focal = renderer.domElement.height / (2 * Math.tan(camera.fov * Math.PI / 360));
    figures.update(dt, time);
    ambient(dt); stepParticles(dt); stepSmoke(dt); stepFx(dt);
    birdU.uLight.value = 0.35 + 0.65 * Math.min(1, atmo.cur.sunI / 3.7);
    if (envAt < 0 || (envDue.length && time >= envDue[0])) { refreshEnv(); envAt = time; envDue.shift(); }
    composer.render(dt);
    layoutLabels();
  }

  // ----- sculpted models: load whatever the list says exists -----
  const loader = new GLTFLoader();
  async function loadModels() {
    let index = null;
    try { const r = await fetch('assets/models/index.json', { cache: 'no-store' }); if (r.ok) index = await r.json(); } catch (e) {}
    if (!index) return 0;
    const keys = Object.keys(index);
    let n = 0;
    await Promise.all(keys.map(key => new Promise(res => loader.load('assets/models/' + key + '.glb', g => {
      try {
        if (key.startsWith('props/')) {
          const name = key.slice(6);
          props.setModel(name, g.scene);
          if (name === 'sunwell-ring') seatWell();
        } else if (key.startsWith('lod/')) figures.setModel(key.slice(4), g.scene, true);
        else figures.setModel(key, g.scene);
        n++;
      } catch (e) { console.warn('model ' + key + ' could not be used: ' + e.message); }
      res();
    }, undefined, () => res()))));
    return n;
  }
  // pieces on the Sunwell stand on its stone ring: find the height of that ring's top
  function seatWell() {
    const ring = props.singles['sunwell-ring'], rc = new THREE.Raycaster();
    ring.updateMatrixWorld(true);
    const s = L.sites.sunwell[0];
    rc.set(new THREE.Vector3(s.x, 30, s.z), new THREE.Vector3(0, -1, 0));
    const h = rc.intersectObject(ring, true)[0];
    figures.shared.wellTop = h ? h.point.y - s.y : 0.3;
    figures.reseat();
  }

  resize();
  view.flyTo({ x: 0, z: 3, dist: view.fitDist(45), yaw: 0, pitch: null }, true);
  atmo.setAge(0, true);
  requestAnimationFrame(frame);
  World.built = true;
  World.loadTime = performance.now() - t0;
  if (Q.get('lod') === '0') figures.shared.fullPx = 0;          // ?lod=0: always the full sculpts, for comparing
  else if (Q.get('lod')) figures.shared.fullPx = +Q.get('lod') || 230;
  World.modelsLoaded = loadModels();

  // ----- what the game can ask of the world -----
  let game = null;
  const hubV = new THREE.Vector3();
  // ----- portraits: a small picture of a piece's figure, for the panels -----
  let studio = null;
  const shots = new Map();
  function portrait(u, mode = 'bust') {
    const ck = modelKey(u) + '|' + u.house + '|' + mode;
    if (shots.has(ck)) return shots.get(ck);
    const obj = figures.portraitRoot(u);
    if (!obj) return '';                                   // its model has not loaded (yet): no picture
    if (!studio) {
      const r = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true });
      r.setPixelRatio(1); r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.1; r.setClearColor(0x000000, 0);
      const sc = new THREE.Scene();
      sc.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture; sc.environmentIntensity = 0.5;
      const key = new THREE.DirectionalLight('#ffe6c4', 3.2); key.position.set(-4, 7, 6); sc.add(key);
      const rim = new THREE.DirectionalLight('#a998ff', 2.4); rim.position.set(5, 4, -6); sc.add(rim);
      sc.add(new THREE.HemisphereLight('#ffffff', '#2a2233', 0.45));
      studio = { r, sc, cam: new THREE.PerspectiveCamera(24, 1, 0.1, 400) };
    }
    const { r, sc, cam } = studio, full = mode === 'full', w = full ? 400 : 256, h = full ? 520 : 256;
    r.setSize(w, h, false); cam.aspect = w / h;
    sc.add(obj); obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const ty = full ? c.y : box.min.y + size.y * 0.66, hh = full ? size.y * 0.53 : size.y * 0.36, hw = full ? Math.max(size.x, size.z) * 0.55 : hh;
    const d = Math.max(hh, hw / cam.aspect) / Math.tan(cam.fov * Math.PI / 360);
    cam.position.set(c.x - d * 0.36, ty + d * 0.14, c.z + d * 0.92); cam.lookAt(c.x, ty, c.z); cam.updateProjectionMatrix();
    r.render(sc, cam);
    const url = r.domElement.toDataURL('image/png');
    sc.remove(obj);
    shots.set(ck, url);
    return url;
  }

  Object.assign(World, {
    L, view, atmo, figures, props, scene, camera, renderer, burst, dust, shake, portrait, shaft, wave, flash,
    pause(b) { running = !b; },
    on(what, f) { handlers[what] = f; },
    attach(g) { game = g; },
    // make the world match the game: pieces on their seats, provinces raided, doomed or gone
    sync() {
      if (!game) return;
      const list = game.allUnits().filter(u => L.sites[u.loc]).map(u => ({ id: u.id, kind: u.kind, name: u.name, base: u.base, owner: u.owner, house: game.houses[u.owner].id, loc: u.loc, slot: u.slot, str: game.unitStr(u) }));
      figures.sync(list, World.swallowing ? 'sink' : 'fall');
      for (const u of list) {
        let e = badges.get(u.id);
        if (!e) { e = document.createElement('div'); e.className = 'ubadge'; e.style.setProperty('--hc', HOUSE_COL[u.house]); labels.appendChild(e); badges.set(u.id, e); }
        if (e.textContent !== String(u.str)) e.textContent = u.str;
        e.classList.toggle('plain', u.kind === 'blade' && u.str === 1);
      }
      doomProv = 0;
      L.PROV_IDS.forEach((id, i) => {
        const P = game.prov[id], g = stateGoal[i];
        g[1] = P.raided && !P.gone ? 1 : 0;
        const doomed = !P.gone && game.doomed === id, next = !P.gone && game.doom[game.age + 1] === id;
        if (g[2] < 1.2) g[2] = doomed ? 0.52 : next ? 0.2 : 0;
        if (doomed) { doomProv = i; const [x, z] = L.polar(1, L.axisDeg(i)); atmo.setDoom(x, z, 1); }
        if (P.gone && sinkGoal[i] < 1) { sinkGoal[i] = 1; if (!World.swallowing) shared.uSink.value[i] = 1; }
        plates[id].classList.toggle('gone', !!P.gone);
      });
      if (!doomProv) atmo.setDoom(0, -1, 0);
    },
    setPlate(id, html, cls) { const e = plates[id]; if (e.dataset.h !== html) { e.innerHTML = html; e.dataset.h = html; } e.className = 'plate ' + (cls || ''); },
    setTargets(ids) { targets = new Set(ids || []); L.PROV_IDS.forEach((id, i) => { stateGoal[i][0] = targets.has(id) ? 1 : 0; }); labels.classList.toggle('targeting', targets.size > 0); },
    setFrom(id) { L.PROV_IDS.forEach((p, i) => { stateGoal[i][3] = p === id ? 0.8 : 0; }); },
    setMarks(fn) { figures.setMarks(fn || (() => '')); },
    setAge(n, instant) { atmo.setAge(n, instant); ageAt = time; envDue = instant ? [time + 0.2] : [time + 2.6, time + 6.5]; },
    // the Umbra takes a province: darkness floods it (mid() runs when it is covered), then the land falls away
    async swallow(id, mid) {
      const i = L.PROV_IDS.indexOf(id);
      World.swallowing = true;
      stateGoal[i][2] = 1.9;
      const wait = ms => new Promise(r => setTimeout(r, ms * (World.speed || 1)));
      for (let k = 0; k < 8; k++) { shake(0.12 + k * 0.03); await wait(210); }
      if (mid) await mid();
      sinkGoal[i] = 1; shake(1.1);
      const h = L.hubs[id];
      wave(h, '#a070ff', 34, 1.6, 1.6); flash(h, '#8a4dff', 700);
      for (let k = 0; k < 9; k++) { burst(hubV.set(h.x + (Math.random() - 0.5) * 22, h.y, h.z + (Math.random() - 0.5) * 22), '#7a3dff', 46, 14, 0.9, 12); shake(0.5); await wait(240); }
      await wait(700);
      World.swallowing = false;
    },
    // camera
    overview(quick) { view.flyTo({ x: 0, z: -6, dist: view.fitDist(64), yaw: 0, pitch: null, speed: 2.2 }, quick); },
    playView(quick) { view.flyTo({ x: 0, z: 2, dist: view.fitDist(42), yaw: 0, pitch: null, speed: 2.2 }, quick); },
    focus(id, dist, yaw) { const h = L.hubs[id]; view.flyTo({ x: h.x * 0.92, z: h.z * 0.92 + 1, dist: dist || 62, yaw: yaw || 0, pitch: null, speed: 2.4 }); },
    // remember where the camera is, to come back after a fight
    saveView() { return { x: view.goal.x, z: view.goal.z, dist: view.goal.dist, yaw: view.goal.yaw, pitch: view.goal.pitch }; },
    restoreView(v) { if (v) view.flyTo(Object.assign({ speed: 2.4 }, v)); },
    titleView() { view.flyTo({ x: 0, z: -4, dist: 158, yaw: 1.9, pitch: 0.085, orbit: 0.012 }, true); },
    setInsets(i) { view.setInsets(i); },
    // a fight: the pieces in the province charge the point between them and trade three blows, each with sparks, a ring and a flash.
    // The promise resolves as the last blow lands (the moment the losers should fall).
    clash(id) {
      const recs = [...figures.units.values()].filter(r => r.loc === id && !r.dying);
      if (!recs.length) return Promise.resolve();
      const c = new THREE.Vector3();
      for (const r of recs) c.add(r.g.position);
      c.multiplyScalar(1 / recs.length);
      const cols = [...new Set(recs.map(r => HOUSE_COL[r.u.house]))];
      return new Promise(done => figures.clash(recs.map(r => r.id), c.x, c.z, (n, last) => {
        const col = cols[n % cols.length];
        hubV.set(c.x + (Math.random() - 0.5) * 2.2, c.y + 2.4, c.z + (Math.random() - 0.5) * 2.2);
        burst(hubV, '#ffe2a8', last ? 110 : 46, last ? 15 : 10, 0.75, last ? 11 : 7); burst(hubV, col, last ? 60 : 26, 9, 0.6, 6); burst(hubV, '#ffffff', last ? 40 : 14, 7, 0.45, 5);
        wave(c, last ? '#fff0c8' : col, last ? 14 : 7.5, last ? 0.75 : 0.45);
        flash(hubV, last ? '#fff0d0' : col, last ? 900 : 380);
        dust(c, '#d8c4a2', last ? 30 : 12);
        shake(last ? 1.0 : 0.4);
        handlers.blow && handlers.blow(n, last);
        if (last) done();
      }));
    },
    // the pieces left in a province jump for joy (victors, or raiders nobody stood against)
    cheer(id) { figures.cheer([...figures.units.values()].filter(r => r.loc === id && !r.dying).map(r => r.id)); },
    clashTime: CLASH_END,
    atEase() { figures.atEase(); },
    // a ring of light over a province, in a house's colour
    pulse(id, color) { const h = L.hubs[id]; for (let k = 0; k < 60; k++) { const a = (k / 60) * 6.283; spark(h.x + Math.cos(a) * 3, h.y + 1, h.z + Math.sin(a) * 3, Math.cos(a) * 9, 2.5, Math.sin(a) * 9, color, 0.8, 0.9, 2.2, 2); } },
    showLabels(b) { labels.style.display = b ? '' : 'none'; },
    // where on the screen a province's free centre spot, or a piece, is (for floating text and for the tests)
    provScreen(id) { const h = L.hubs[id]; return toScreen(h.x, id === 'sunwell' ? 1.5 : h.y + 0.1, h.z); },
    unitScreen(id) { const r = figures.units.get(id); return r ? toScreen(r.g.position.x, r.g.position.y + 2.5 * L.FIG, r.g.position.z) : null; },
    settled() { return !figures.busy(); },
  });
  Object.defineProperties(World, { frames: { get: () => frames }, time: { get: () => time } });
  window.dispatchEvent(new Event('world-ready'));
  return World;
})();
World.ready.catch(e => { World.failed = String(e && e.message || e); console.error(e); window.dispatchEvent(new Event('world-failed')); });
