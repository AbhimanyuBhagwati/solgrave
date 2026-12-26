// Solgrave — sky, light, the Umbra's sea of dark cloud around the land, the lake, and the Sunwell's pool and pillar of light.
import * as THREE from 'three';
import * as L from './land.js';
import { NOISE } from './glsl.js';

const col = h => new THREE.Color(h);
// The look of each Dusk. The sun sinks and the eclipse closes as the game goes on.
const AGES = [
  { elev: 28, sun: '#ffd9ae', sunI: 3.7, skyL: '#8f8ad8', gndL: '#5a4334', hemiI: 0.7, top: '#161b4e', mid: '#6a5596', hor: '#ffb277', fogD: 0.0024,
    cover: 0.30, stars: 0.12, well: 1.0, expo: 1.0, fill: 0.35 },
  { elev: 17, sun: '#ff9f66', sunI: 3.3, skyL: '#6f62c4', gndL: '#47291f', hemiI: 0.62, top: '#110e36', mid: '#59306e', hor: '#ff7c4d', fogD: 0.0028,
    cover: 0.60, stars: 0.45, well: 0.85, expo: 1.0, fill: 0.4 },
  { elev: 10, sun: '#c9a2ff', sunI: 1.5, skyL: '#4d49ac', gndL: '#201733', hemiI: 0.75, top: '#06061c', mid: '#22144a', hor: '#7c3c90', fogD: 0.0032,
    cover: 0.94, stars: 1.0, well: 0.7, expo: 1.15, fill: 0.75 },
  // the title screen: the sun low on the horizon, all but covered
  { elev: 9.5, sun: '#ffb27a', sunI: 3.2, skyL: '#7468c8', gndL: '#4a2d24', hemiI: 0.7, top: '#0e0d38', mid: '#5b3a78', hor: '#ff9a5e', fogD: 0.0026,
    cover: 0.86, stars: 0.6, well: 1.0, expo: 1.05, fill: 0.45 },
];
const NUM = ['elev', 'sunI', 'hemiI', 'fogD', 'cover', 'stars', 'well', 'expo', 'fill'], COL = ['sun', 'skyL', 'gndL', 'top', 'mid', 'hor'];
// The sun stands low in the west-south-west: to the left of the usual view and a little toward the viewer,
// so the sides of things that face the camera are lit and shadows fall away to the right.
const sunDir = (elevDeg, out) => { const e = elevDeg * Math.PI / 180; return out.set(-0.87 * Math.cos(e), Math.sin(e), 0.5 * Math.cos(e)); };

// the sky's colour in a direction (no sun disc or stars): shared by the sky and by the far cloud sea, so they meet without a seam
const SKY = `
  uniform vec3 uTop, uMid, uHor, uSunDir, uSunCol; uniform float uCover;
  vec3 skyGrad(vec3 d) {
    float h = d.y;
    vec3 c = mix(uHor, uMid, smoothstep(-.03, .22, h));
    c = mix(c, uTop, smoothstep(.15, .75, h));
    float sd = max(dot(d, uSunDir), 0.);
    c += uSunCol * (pow(sd, 6.) * .20 + pow(sd, 48.) * .42) * (1. - uCover * .55);
    float away = 1. - smoothstep(-.7, .75, dot(normalize(d.xz + 1e-5), normalize(uSunDir.xz)));
    return mix(c, c * vec3(.36, .36, .60), away * smoothstep(.4, -.02, h) * .8);       // the horizon is dim and cool away from the sun
  }`;

export function buildAtmosphere(scene, distTex) {
  const cur = {}; for (const f of NUM) cur[f] = AGES[0][f]; for (const f of COL) cur[f] = col(AGES[0][f]);
  let goal = AGES[0];
  const time = { value: 0 };

  // ----- lights -----
  const sun = new THREE.DirectionalLight(0xffffff, 3);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  const sc = sun.shadow.camera; sc.left = -88; sc.right = 88; sc.top = 88; sc.bottom = -88; sc.near = 20; sc.far = 460;
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.14;
  scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight(0xffffff, 0x000000, 0.8);
  scene.add(hemi);
  const fill = new THREE.DirectionalLight(0x93a4ff, 0.4);       // cool light from the right, so the shadowed sides never go black
  fill.position.set(80, 55, 45);
  scene.add(fill);
  const wellLight = new THREE.PointLight(0xffc37a, 50, 64, 1.6);
  wellLight.position.set(0, 5.5, 0);
  scene.add(wellLight);
  const forge = new THREE.PointLight(0xff6a22, 160, 46, 1.7);    // the glow of the volcano's crater
  forge.position.set(L.VOLCANO.x, L.heightAt(L.VOLCANO.x, L.VOLCANO.z) + 4.5, L.VOLCANO.z);
  scene.add(forge);
  scene.fog = new THREE.FogExp2(0x000000, 0.003);

  // ----- sky dome -----
  const skyU = { uTop: { value: cur.top }, uMid: { value: cur.mid }, uHor: { value: cur.hor }, uSunDir: { value: new THREE.Vector3() }, uSunCol: { value: cur.sun },
    uCover: { value: 0.3 }, uStars: { value: 0.1 }, uTime: time };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1500, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
    vertexShader: `varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position = p.xyww; }`,
    fragmentShader: `
      uniform float uStars, uTime; varying vec3 vDir;
      ${SKY}
      ${NOISE}
      void main(){
        vec3 d = normalize(vDir); float h = d.y;
        vec3 c = skyGrad(d);
        float sd = dot(d, uSunDir);
        // stars
        if (h > .02) { vec2 g = d.xz / (h + .35) * 70.; vec2 cell = floor(g); float r = hash12(cell);
          float tw = .6 + .4 * sin(uTime * (1. + r * 3.) + r * 40.);
          c += vec3(.9, .9, 1.) * step(.972, r) * smoothstep(.45, .0, length(fract(g) - .5)) * uStars * tw * smoothstep(.02, .3, h) * 1.6; }
        // thin high cloud, lit from the sun's side
        if (h > -.02) {
          vec2 cp = d.xz / (h + .2) * 1.15;
          float cl = fbm(cp + vec2(uTime * .004, 0.) + fbm(cp * 2.1 + 3.) * .7);
          float cov = smoothstep(.46, .8, cl) * smoothstep(-.02, .1, h) * (1. - smoothstep(.45, .9, h));
          vec3 cc = mix(uMid * .5, uSunCol * (.45 + 1.2 * pow(max(sd, 0.), 3.)), smoothstep(.55, .95, cl));
          c = mix(c, cc, cov * .75);
        }
        // the sun's disc, and the dark body sliding across it
        float sa = acos(clamp(sd, -1., 1.));
        vec3 mdir = normalize(uSunDir + vec3(.085, .05, 0.) * (1. - uCover));
        float ma = acos(clamp(dot(d, mdir), -1., 1.));
        float moon = smoothstep(.0600, .0575, ma);
        float disc = smoothstep(.0585, .0555, sa);
        float corona = pow(clamp(1. - (sa - .055) / .22, 0., 1.), 3.) * (.35 + .65 * fbm(vec2(atan(d.x - uSunDir.x, d.y - uSunDir.y) * 5., uTime * .05)));
        c += uSunCol * corona * (.25 + 1.0 * uCover);
        c = mix(c, c * .05, moon);
        c += uSunCol * 7. * disc * (1. - moon);
        c = mix(c, c * .25, smoothstep(-.05, -.3, h));        // far below the horizon
        gl_FragColor = vec4(c, 1.);
      }`,
  }));
  sky.renderOrder = -10; sky.frustumCulled = false;
  scene.add(sky);

  const fogU = () => THREE.UniformsUtils.clone(THREE.UniformsLib.fog);
  // ----- the Umbra: a sea of dark cloud all around the land, slowly turning -----
  const seaU = { uTime: time, uTop: skyU.uTop, uMid: skyU.uMid, uHor: skyU.uHor, uSunDir: skyU.uSunDir, uSunCol: skyU.uSunCol, uCover: skyU.uCover,
    uDoomDir: { value: new THREE.Vector2(0, -1) }, uDoom: { value: 0 } };
  const sea = new THREE.Mesh(new THREE.CircleGeometry(3000, 96), new THREE.ShaderMaterial({
    fog: false, uniforms: seaU,
    vertexShader: `varying vec3 vWP; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vWP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float uTime, uDoom; uniform vec2 uDoomDir; varying vec3 vWP;
      ${SKY}
      ${NOISE}
      float billow(vec2 p, float t) {
        vec2 q = vec2(fbm(p * 1.3 + t), fbm(p * 1.3 + vec2(5.2, 1.3) - t));
        return fbm(p * 1.9 + q * 1.6 + vec2(t * .7, -t * .5));
      }
      void main(){
        vec3 toEye = cameraPosition - vWP; float dist = length(toEye); vec3 V = toEye / dist;
        float r = length(vWP.xz);
        vec2 p = vWP.xz * .0125; float t = uTime * .011;
        float h0 = billow(p, t), e = .03 + dist * .00012;
        float hx = billow(p + vec2(e, 0.), t), hz = billow(p + vec2(0., e), t);
        vec3 N = normalize(vec3((h0 - hx) / e * .85, 1., (h0 - hz) / e * .85));
        float lit = smoothstep(.38, 1., dot(N, uSunDir));
        vec3 c = mix(vec3(.0035, .0028, .011), vec3(.020, .013, .046), smoothstep(.2, .85, h0));
        c += uSunCol * vec3(1., .60, .52) * lit * (.012 + .13 * smoothstep(.3, .8, h0)) * (1. - uCover * .5);            // the last sunlight on the crests
        c += vec3(.10, .04, .25) * pow(smoothstep(.6, .95, h0), 2.) * .3;                                               // a violet glow from inside
        float ang = dot(normalize(vWP.xz + 1e-4), uDoomDir);
        c += vec3(.30, .10, .70) * uDoom * smoothstep(.72, 1., ang) * smoothstep(140., 50., r) * (.1 + .6 * smoothstep(.5, .9, h0));
        // toward the horizon it melts into the sky
        vec3 hz3 = skyGrad(normalize(vec3(-V.x, .012, -V.z)));
        c = mix(c, hz3 * .7, pow(1. - clamp(V.y, 0., 1.), 9.));
        gl_FragColor = vec4(c, 1.);
      }`,
  }));
  sea.rotation.x = -Math.PI / 2; sea.position.y = L.MIST - 1.2;
  scene.add(sea);
  // a thinner layer of mist that clings to the cliffs
  const mistU = Object.assign(fogU(), { uTime: time, uDist: { value: distTex }, uSunCol: skyU.uSunCol });
  const mist = new THREE.Mesh(new THREE.PlaneGeometry(250, 250, 1, 1), new THREE.ShaderMaterial({
    fog: true, transparent: true, depthWrite: false, uniforms: mistU,
    vertexShader: `varying vec3 vWP;
      #include <fog_pars_vertex>
      void main(){ vec4 w = modelMatrix * vec4(position, 1.); vWP = w.xyz; vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
      }`,
    fragmentShader: `uniform float uTime; uniform sampler2D uDist; uniform vec3 uSunCol; varying vec3 vWP;
      #include <fog_pars_fragment>
      ${NOISE}
      void main(){
        vec2 P = vWP.xz; vec2 uv = (P + ${L.HALF.toFixed(1)}) / ${(2 * L.HALF).toFixed(1)};
        float ed = uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1. ? -4. : texture2D(uDist, uv).g * 36. - 4.;
        float t = uTime * .03;
        float n = fbm(P * .045 + vec2(t, -t * .6) + fbm(P * .02 - t) * 1.5);
        float r = length(P);
        float a = smoothstep(-.3, -3.4, ed) * (.3 + .7 * n) * smoothstep(118., 66., r);
        vec3 c = mix(vec3(.016, .012, .038), vec3(.075, .055, .135), n * n) + uSunCol * .02 * n;
        gl_FragColor = vec4(c, a * .62);
        #include <fog_fragment>
      }`,
  }));
  mist.rotation.x = -Math.PI / 2; mist.position.y = L.MIST + 1.5; mist.renderOrder = 2;
  scene.add(mist);

  // ----- Hollowmere's lake -----
  const WN = 120, wx0 = -19, wz0 = 15, wsx = 38 / (WN - 1), wsz = 34 / (WN - 1), wp = [], wd = [], wf = [], wi = [];
  for (let j = 0; j < WN; j++) for (let i = 0; i < WN; i++) {
    const x = wx0 + i * wsx, z = wz0 + j * wsz;
    wp.push(x, L.WATER, z); wd.push(L.WATER - L.heightAt(x, z)); wf.push(L.lakeField(x, z));
  }
  for (let j = 0; j < WN - 1; j++) for (let i = 0; i < WN - 1; i++) {
    const a = j * WN + i, b = a + 1, c = a + WN, d = c + 1;
    if (Math.max(wf[a], wf[b], wf[c], wf[d]) < -0.45) continue;            // only the lake's own hollow: low ground elsewhere stays dry
    wi.push(a, c, b, b, c, d);
  }
  const wgeo = new THREE.BufferGeometry();
  wgeo.setAttribute('position', new THREE.Float32BufferAttribute(wp, 3));
  wgeo.setAttribute('aDepth', new THREE.Float32BufferAttribute(wd, 1));
  wgeo.setIndex(wi);
  const waterU = Object.assign(fogU(), { uTime: time, uSunDir: skyU.uSunDir, uSunCol: skyU.uSunCol, uSky: skyU.uMid, uHor: skyU.uHor, uSink: { value: 0 } });
  const water = new THREE.Mesh(wgeo, new THREE.ShaderMaterial({
    fog: true, transparent: true, depthWrite: false, uniforms: waterU,
    vertexShader: `attribute float aDepth; uniform float uSink; varying vec3 vWP; varying float vDepth;
      #include <fog_pars_vertex>
      void main(){ vec3 p = position; p.y -= uSink * uSink * 52.; vec4 w = modelMatrix * vec4(p, 1.); vWP = w.xyz; vDepth = aDepth;
        vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
      }`,
    fragmentShader: `uniform float uTime; uniform vec3 uSunDir, uSunCol, uSky, uHor; varying vec3 vWP; varying float vDepth;
      #include <fog_pars_fragment>
      ${NOISE}
      void main(){
        vec2 p = vWP.xz; float t = uTime;
        float a1 = vnoise(p * .8 + vec2(t * .22, t * .15)), a2 = vnoise(p * .8 + vec2(4.1, 9.2) - vec2(t * .18, t * .2));
        float b1 = vnoise(p * 2.6 - vec2(t * .3, t * .25)), b2 = vnoise(p * 2.6 + vec2(7.7, 2.2) + vec2(t * .27, -t * .2));
        vec3 N = normalize(vec3((a1 - .5) * .22 + (b1 - .5) * .12, 1., (a2 - .5) * .22 + (b2 - .5) * .12));
        vec3 V = normalize(cameraPosition - vWP);
        float fres = pow(1. - max(dot(N, V), 0.), 4.);
        vec3 c = mix(vec3(.10, .24, .22), vec3(.012, .05, .06), smoothstep(.0, 1.5, vDepth));
        c = mix(c, mix(uHor, uSky, .55) * .8, .12 + fres * .75);
        c += uSunCol * pow(max(dot(N, normalize(V + uSunDir)), 0.), 220.) * 3.;
        float shore = smoothstep(.16, .0, vDepth) * (.5 + .5 * sin(vDepth * 60. - t * 1.6));
        c += vec3(.5, .6, .55) * shore * .22;
        gl_FragColor = vec4(c, smoothstep(-.02, .22, vDepth) * .93);
        #include <fog_fragment>
      }`,
  }));
  water.renderOrder = 1;
  scene.add(water);

  // ----- the Sunwell: a pool of the last sunlight, and the pillar it throws into the sky -----
  const poolU = { uTime: time, uPower: { value: 1 } };
  const pool = new THREE.Mesh(new THREE.CircleGeometry(6.9, 72), new THREE.ShaderMaterial({
    uniforms: poolU,
    vertexShader: `varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    fragmentShader: `uniform float uTime, uPower; varying vec2 vP;
      ${NOISE}
      void main(){
        float r = length(vP) / 6.9; float a = atan(vP.y, vP.x);
        vec2 sw = vP * .35 + vec2(cos(a + uTime * .12), sin(a + uTime * .12)) * r * 1.2;
        float n = fbm(sw + fbm(vP * .5 - uTime * .05) * 1.5);
        vec3 c = mix(vec3(1., .40, .05), vec3(1., .84, .42), n);
        c = mix(c, vec3(1., .96, .82), smoothstep(.5, .0, r) * .75);
        c *= (.75 + 1.5 * n * n + 1.5 * smoothstep(.55, .0, r)) * uPower;
        c *= smoothstep(1., .9, r) * .6 + .4;
        gl_FragColor = vec4(c, 1.);
      }`,
  }));
  pool.rotation.x = -Math.PI / 2; pool.position.y = 0.62;
  scene.add(pool);
  const beamMat = (inner) => new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: false,
    uniforms: { uTime: time, uPower: poolU.uPower, uInner: { value: inner } },
    vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
      gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform float uTime, uPower, uInner; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      ${NOISE}
      void main(){
        float edge = pow(abs(dot(normalize(vN), normalize(vV))), mix(1.8, 2.6, uInner));
        float streak = .55 + .45 * fbm(vec2(vUv.x * 26., vUv.y * 2.5 - uTime * .35));
        float up = pow(1. - vUv.y, mix(2.6, 3.4, uInner));
        vec3 c = mix(vec3(1., .62, .22), vec3(1., .93, .72), uInner);
        gl_FragColor = vec4(c * edge * streak * up * uPower * mix(.26, .95, uInner), 1.);
      }`,
  });
  const beamOuter = new THREE.Mesh(new THREE.CylinderGeometry(3.6, 2.4, 170, 40, 1, true), beamMat(0));
  const beamInner = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 0.7, 170, 32, 1, true), beamMat(1));
  beamOuter.position.y = beamInner.position.y = 85.6;
  beamOuter.renderOrder = 5; beamInner.renderOrder = 6;
  scene.add(beamOuter, beamInner);

  const k = (a, b, t) => a + (b - a) * t, tmpC = new THREE.Color();
  const mistCol = new THREE.Color(0.1, 0.07, 0.2);
  function update(dt, t) {
    time.value = t;
    const s = 1 - Math.exp(-dt * 0.9);          // how fast one Dusk's light gives way to the next
    for (const f of NUM) cur[f] = k(cur[f], goal[f], s);
    for (const f of COL) cur[f].lerp(tmpC.set(goal[f]), s);
    sunDir(cur.elev, skyU.uSunDir.value);
    sun.color.copy(cur.sun); sun.intensity = cur.sunI;
    sun.target.position.set(0, 0, 0);
    sun.position.copy(sun.target.position).addScaledVector(skyU.uSunDir.value, 240);
    hemi.color.copy(cur.skyL); hemi.groundColor.copy(cur.gndL); hemi.intensity = cur.hemiI;
    fill.intensity = cur.fill;
    scene.fog.color.copy(cur.hor).lerp(cur.mid, 0.6).multiplyScalar(0.5); scene.fog.density = cur.fogD;
    skyU.uCover.value = cur.cover; skyU.uStars.value = cur.stars;
    poolU.uPower.value = cur.well * (0.94 + 0.06 * Math.sin(t * 1.7));
    wellLight.intensity = 50 * cur.well * (0.95 + 0.05 * Math.sin(t * 2.3));
    forge.intensity = 160 * (0.85 + 0.15 * Math.sin(t * 3.1) * Math.sin(t * 1.3));
    return cur;
  }
  return {
    update, sun, cur, sea, water, waterU, seaU, skyU, sky, forge, mistCol,
    setAge(age, instant) {
      goal = AGES[Math.max(0, Math.min(3, age))];
      if (instant) { for (const f of NUM) cur[f] = goal[f]; for (const f of COL) cur[f].set(goal[f]); }
    },
    setDoom(dirX, dirZ, amount) { seaU.uDoomDir.value.set(dirX, dirZ).normalize(); seaU.uDoom.value = amount; },
    forgeOff() { scene.remove(forge); },
  };
}
