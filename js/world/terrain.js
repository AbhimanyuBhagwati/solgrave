// Solgrave — the ground: one mesh for the whole land, coloured per province, with borders, lava, salt and glass drawn in its shader.
import * as THREE from 'three';
import * as L from './land.js';
import { NOISE } from './glsl.js';

const C = hex => { const c = new THREE.Color(hex); return [c.r, c.g, c.b]; };
const lerp3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const PAL = {
  path: C('#6f5b46'), cliff: C('#5a4f48'),
  glassA: C('#9cc3d6'), glassB: C('#dcedf5'), sand: C('#c8b38f'),
  basalt: C('#242123'), ash: C('#4d4648'), ashHi: C('#6e6463'),
  grassA: C('#74904f'), grassB: C('#a2b481'), grassDry: C('#b3a86e'),
  mud: C('#3a3b2e'), moss: C('#4c683b'), marsh: C('#3b5535'),
  slate: C('#6a6478'), spMoss: C('#577044'), spGrass: C('#5c7949'),
  saltA: C('#ece8de'), saltB: C('#c4bdb2'), rust: C('#a0603f'),
  wellStone: C('#473f4e'), wellDark: C('#2e2834'), scorch: C('#5d4833'),
};
// the rock each province's cliffs are made of
const ROCK = [C('#3c3542'), C('#7d9dae'), C('#1d1a1c'), C('#6b6053'), C('#48443a'), C('#595365'), C('#d0cabe')];

// the ground's colour and surface kind at a point: [r, g, b, glass, salt, lava, wet]
function ground(id, x, z, h) {
  const n = L.fbm(x * 0.075 + 1.7, z * 0.075 + 4.2, 3, 101), m = L.fbm(x * 0.21 + 8.8, z * 0.21 + 3.3, 2, 103);
  let c, glass = 0, salt = 0, lava = 0, wet = 0;
  if (id === 1) {
    const t = Math.max(L.smooth(0.36, 0.6, n), L.smooth(4.5, 8, h));                 // the peaks are all glass
    c = lerp3(PAL.sand, lerp3(PAL.glassA, PAL.glassB, m), t); glass = t;
  } else if (id === 2) {
    c = lerp3(PAL.basalt, PAL.ash, L.smooth(0.3, 0.75, m));
    c = lerp3(c, PAL.ashHi, L.smooth(7, 15, h) * 0.6);                               // pale ash high on the volcano
    lava = 1 + L.lavaFlow(x, z);                                                      // above 1: molten rock, not just cracks
  } else if (id === 3) {
    c = lerp3(lerp3(PAL.grassA, PAL.grassB, n), PAL.grassDry, L.smooth(0.62, 0.8, m) * 0.6);
  } else if (id === 4) {
    wet = L.smooth(L.WATER + 0.75, L.WATER + 0.05, h);
    c = lerp3(lerp3(PAL.marsh, PAL.moss, n), PAL.mud, wet);
  } else if (id === 5) {
    const r = L.ridged(x * 0.07 + 4.4, z * 0.07 + 6.6, 4, 61);
    c = lerp3(lerp3(PAL.spGrass, PAL.spMoss, m), PAL.slate, L.smooth(0.42, 0.7, r));
  } else if (id === 6) {
    c = lerp3(lerp3(PAL.saltA, PAL.saltB, L.smooth(0.3, 0.7, n)), PAL.rust, L.smooth(0.8, 0.95, m) * 0.5); salt = 1;
    if (h > 4) c = lerp3(c, PAL.rust, 0.28 * (0.5 + 0.5 * Math.sin(h * 2.3)) * L.smooth(4, 6, h));   // banded mesas
  } else {
    const r = Math.hypot(x, z);
    c = lerp3(PAL.wellStone, PAL.wellDark, 0.5 + 0.5 * Math.sin(r * 2.1));
    c = lerp3(c, PAL.scorch, L.smooth(12.5, 15.5, r));
  }
  return [c[0], c[1], c[2], glass, salt, lava, wet];
}

export function buildTerrain() {
  const N = L.TN, H = L.heights, step = (2 * L.TH) / (N - 1);
  const pos = new Float32Array(N * N * 3), nor = new Float32Array(N * N * 3), col = new Float32Array(N * N * 3),
    mat = new Float32Array(N * N * 4), prov = new Float32Array(N * N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const k = j * N + i, x = -L.TH + i * step, z = -L.TH + j * step, h = H[k];
    pos[k * 3] = x; pos[k * 3 + 1] = h; pos[k * 3 + 2] = z;
    const hl = H[k - (i > 0 ? 1 : 0)], hr = H[k + (i < N - 1 ? 1 : 0)], hu = H[k - (j > 0 ? N : 0)], hd = H[k + (j < N - 1 ? N : 0)];
    const nx = hl - hr, nz = hu - hd, ny = 2 * step, l = Math.hypot(nx, ny, nz);
    nor[k * 3] = nx / l; nor[k * 3 + 1] = ny / l; nor[k * 3 + 2] = nz / l;
    const id = L.provAt(x, z), e = L.edgeDist(x, z), sec = id >= 0 ? id : L.sectorAt(x, z);
    let g = ground(sec, x, z, h);
    if (id >= 0) {
      const w = id === 0 ? 1 : L.smooth(0.1, 1.5, L.borderDist(x, z));        // a worn track follows every border
      const path = lerp3(PAL.path, g, 0.5);
      g = [...lerp3(path, g, w), g[3] * w, g[4] * w, g[5] * w, g[6]];
    }
    const cw = L.smooth(1.4, -0.6, e);                                          // the coast turns to bare rock
    if (cw > 0) { const r = lerp3(ROCK[sec], PAL.cliff, 0.35); g = [...lerp3(g, r, cw), g[3] * (1 - cw), g[4] * (1 - cw), g[5] * (1 - cw * 0.6), g[6]]; }
    col[k * 3] = g[0]; col[k * 3 + 1] = g[1]; col[k * 3 + 2] = g[2];
    mat[k * 4] = g[3]; mat[k * 4 + 1] = g[4]; mat[k * 4 + 2] = g[5]; mat[k * 4 + 3] = g[6];
    prov[k] = sec;
  }
  const idx = [];
  const R2 = (L.TH - 1) * (L.TH - 1);
  for (let j = 0; j < N - 1; j++) for (let i = 0; i < N - 1; i++) {
    const x = -L.TH + (i + 0.5) * step, z = -L.TH + (j + 0.5) * step;
    if (x * x + z * z > R2) continue;
    const a = j * N + i, b = a + 1, c = a + N, d = c + 1;
    if (H[a] < -12 && H[b] < -12 && H[c] < -12 && H[d] < -12) continue;       // deep under the mist: never seen
    if ((i + j) & 1) idx.push(a, c, b, b, c, d); else idx.push(a, c, d, a, d, b);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setAttribute('aMat', new THREE.BufferAttribute(mat, 4));
  geo.setAttribute('aProv', new THREE.BufferAttribute(prov, 1));
  geo.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1));
  geo.computeBoundingSphere();

  // province map for the shader: which province a point is in, how far the nearest border and the coast are
  const G = L.GN, idData = new Uint8Array(G * G), dData = new Uint8Array(G * G * 2);
  for (let k = 0; k < G * G; k++) {
    idData[k] = L.ids[k] < 0 ? 255 : L.ids[k];
    dData[k * 2] = Math.round(L.clamp(L.borderD[k] / 4, 0, 1) * 255);
    dData[k * 2 + 1] = Math.round(L.clamp((L.edgeD[k] + 4) / 36, 0, 1) * 255);    // coast distance, -4 .. 32
  }
  const idTex = new THREE.DataTexture(idData, G, G, THREE.RedFormat, THREE.UnsignedByteType);
  idTex.magFilter = idTex.minFilter = THREE.NearestFilter; idTex.needsUpdate = true;
  const distTex = new THREE.DataTexture(dData, G, G, THREE.RGFormat, THREE.UnsignedByteType);
  distTex.magFilter = distTex.minFilter = THREE.LinearFilter; distTex.needsUpdate = true;

  const uniforms = {
    uTime: { value: 0 },
    uIdTex: { value: idTex }, uDistTex: { value: distTex },
    uState: { value: Array.from({ length: 7 }, () => new THREE.Vector4()) },   // per province: target glow, raided, umbra, hover
    uSink: { value: new Float32Array(7) },                                      // per province: 0 standing .. 1 swallowed
    uBorder: { value: new THREE.Color('#ffc566') },
    uLava: { value: 1 },
    uMistCol: { value: new THREE.Color(0.1, 0.07, 0.2) },
  };
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 });
  material.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec4 aMat; attribute float aProv;
        uniform float uSink[7];
        varying vec4 vMat; varying vec3 vWP; varying vec3 vWN; varying float vSunk;
        float vhash(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        float sk = uSink[int(aProv + .5)];
        float fall = clamp((sk - vhash(floor(position.xz * .35)) * .4) / .6, 0., 1.);
        transformed.y -= fall * fall * 52.;
        vSunk = fall; vMat = aMat; vWP = transformed; vWN = normal;`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uTime; uniform sampler2D uIdTex; uniform sampler2D uDistTex; uniform vec4 uState[7]; uniform vec3 uBorder; uniform float uLava; uniform vec3 uMistCol;
        varying vec4 vMat; varying vec3 vWP; varying vec3 vWN; varying float vSunk;
        float tRough; vec3 tGlow; vec2 tBump;
        ${NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          vec2 P = vWP.xz;
          vec2 uv = (P + ${L.HALF.toFixed(1)}) / ${(2 * L.HALF).toFixed(1)};
          float idv = floor(texture2D(uIdTex, uv).r * 255. + .5);
          vec2 dd = texture2D(uDistTex, uv).rg;
          float bd = dd.r * 4., ed = dd.g * 36. - 4.;
          float land = step(idv, 6.5);
          vec4 st = land > .5 ? uState[int(idv)] : vec4(0.);
          float n1 = fbm(P * .55), n2 = fbm2(P * 3.1 + 11.), n3 = vnoise(P * 13.);
          vec3 alb = diffuseColor.rgb * (.74 + .5 * n1) * (.86 + .28 * n2) * (.94 + .12 * n3);
          tRough = .93; tGlow = vec3(0.); tBump = vec2(n2 - .5, fbm2(P * 3.1 + 47.) - .5) * .5;
          // bare rock on steep ground
          float slope = 1. - normalize(vWN).y;
          float rock = smoothstep(.16, .36, slope + (n2 - .5) * .14);
          vec3 rockCol = mix(alb * .55, vec3(.30, .27, .26) * (.6 + .7 * n1), .55);
          rockCol = mix(rockCol, vec3(.42, .62, .76) * (.5 + .8 * n2), vMat.x * .9);        // glass country: blue faces
          rockCol = mix(rockCol, vec3(.78, .73, .66) * (.7 + .45 * n1), vMat.y * .85);      // salt country: pale faces
          float strata = .82 + .36 * vnoise(vec2(vWP.y * 2.3 + n1 * 2., P.x * .15 + P.y * .15));
          alb = mix(alb, rockCol * strata, rock);
          tRough = mix(tRough, .28, rock * vMat.x);
          // glass: fused plates with dark seams, very smooth
          if (vMat.x > .01) {
            vec2 c = voro(P * .30 + n1 * .6);
            float seam = smoothstep(.07, .0, c.y - c.x);
            float plate = vMat.x * (1. - rock);
            alb = mix(alb, alb * mix(1.12, .42, seam), plate);
            tRough = mix(tRough, mix(.14, .5, seam), plate);
            tGlow += vec3(.5, .8, 1.) * pow(vnoise(P * 21.), 14.) * plate * .9;
          }
          // salt: a crust broken into polygons with raised pale rims
          if (vMat.y > .01) {
            vec2 c = voro(P * .62 + n1 * .5);
            float e2 = c.y - c.x;
            float crack = smoothstep(.06, .0, e2), rim = smoothstep(.22, .06, e2) * (1. - crack);
            alb = mix(alb, alb * (1. - .42 * crack + .16 * rim), vMat.y);
            tRough = mix(tRough, .62, vMat.y);
          }
          // lava: glowing cracks in the basalt
          if (vMat.z > .01) {
            float lv = min(vMat.z, 1.), molten = smoothstep(1.25, 1.7, vMat.z);
            float l = ridge(P * .21 + vec2(1.3, 5.9));
            float crack = smoothstep(.62, .80, l) * smoothstep(.45, .1, slope) * lv;
            float pulse = .75 + .25 * sin(uTime * 1.1 + n1 * 14.);
            alb = mix(alb, vec3(.02, .008, .004), smoothstep(.5, .8, l) * lv * .8);
            tGlow += vec3(1., .30, .04) * crack * 2.1 * pulse * uLava;
            tGlow += vec3(1., .75, .25) * smoothstep(.78, .92, l) * lv * 1.7 * pulse * uLava * smoothstep(.45, .1, slope);
            // molten rock: the river and the crater. A dark crust drifts on it.
            float fl = fbm(P * .55 + vec2(uTime * .05, uTime * .11)) ;
            float crust = smoothstep(.56, .40, fl);
            vec3 hot = mix(vec3(1., .16, .01), vec3(1., .72, .22), smoothstep(.45, .85, fl));
            alb = mix(alb, vec3(.03, .012, .008), molten);
            tGlow = mix(tGlow, hot * (1. - crust * .86) * 4.2 * uLava, molten);
            tRough = mix(tRough, .45, molten);
          }
          // wet ground near the water
          alb *= mix(1., .62, vMat.w); tRough = mix(tRough, .22, vMat.w * .9);
          // a province that has been raided this Dusk lies spent
          float grey = dot(alb, vec3(.3, .59, .11));
          alb = mix(alb, vec3(grey) * vec3(.80, .78, .90), st.y * .5);        // paler, not darker: the pieces standing on it must stay easy to see
          // the Umbra creeps in from the coast over the doomed province
          if (st.z > .001) {
            float front = st.z * 34. - 6.;
            float d = ed + (n1 - .5) * 9. + (n2 - .5) * 2.;
            float dark = smoothstep(front + 1.5, front - 4., d);
            alb = mix(alb, vec3(.014, .008, .034), dark * .95);
            // the ground it has reached splits, and violet light shows in the cracks
            float uc = ridge(P * .26 + vec2(7.1, 2.3));
            float crackU = smoothstep(.66, .82, uc) * smoothstep(.5, .15, slope) * (.65 + .35 * sin(uTime * 1.6 + n1 * 18.));
            tGlow *= 1. - dark * .85;
            tGlow += vec3(.40, .16, 1.) * dark * crackU * 1.5;
            tRough = mix(tRough, .5, dark);
          }
          // borders, and the glow of provinces you can choose
          float pulse = .5 + .5 * sin(uTime * 3.2);
          float line = smoothstep(.26, .07, bd) * land, halo = smoothstep(2.6, .0, bd) * land;
          float sel = st.x * (.55 + .45 * pulse) + st.w * .7;
          vec3 bcol = mix(uBorder, vec3(.62, .36, 1.), clamp(st.z * 1.6, 0., 1.) * (1. - st.x));
          alb *= 1. - .35 * smoothstep(.7, .2, bd) * land;
          tGlow += bcol * (line * (.85 + 1.7 * sel) * (.8 + .2 * sin(uTime * 1.3 + P.x * .4 + P.y * .3)) + halo * halo * sel * .55);
          alb = mix(alb, alb * 1.25 + vec3(.20, .13, .03), st.x * (.30 + .22 * pulse));
          alb = mix(alb, alb * 1.18 + vec3(.06), st.w * .5);
          // what is left where a province fell away: a face of broken rock, going dark as it goes down
          float wall = smoothstep(.0, .02, vSunk);
          alb = mix(alb, vec3(.17, .14, .16) * strata * (.5 + .8 * n2), wall);
          alb = mix(alb, vec3(.035, .03, .045) * (.6 + n2), smoothstep(.06, .34, vSunk));
          tGlow *= 1. - wall;
          tRough = mix(tRough, .96, wall);
          // the cliffs go down into the Umbra's mist
          float inMist = smoothstep(${(L.MIST + 9).toFixed(1)}, ${(L.MIST - 0.5).toFixed(1)}, vWP.y);
          alb = mix(alb, vec3(.02, .014, .04), inMist * .92);
          tGlow += uMistCol * inMist * inMist * .55;
          diffuseColor.rgb = alb;
        }`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = tRough;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        normal = normalize(normal + mat3(viewMatrix) * vec3(tBump.x, 0., tBump.y) * .55);
        if (vSunk > .004) normal = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)));      // the torn face is lit as the wall it is`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        totalEmissiveRadiance += tGlow;`);
  };
  material.customProgramCacheKey = () => 'solgrave-terrain';
  const mesh = new THREE.Mesh(geo, material);
  mesh.receiveShadow = true;
  mesh.castShadow = true;
  mesh.name = 'terrain';
  return { mesh, material, uniforms, idTex, distTex };
}
