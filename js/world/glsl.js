// Shader snippets shared by the world's materials.
export const NOISE = /* glsl */`
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3. - 2. * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), u.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), u.x), u.y); }
float fbm(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = p * 2.03 + vec2(17.3, 9.1); a *= .5; } return s / .9375; }
float fbm2(vec2 p){ return .667 * vnoise(p) + .333 * vnoise(p * 2.07 + vec2(5.2, 1.3)); }
float ridge(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 3; i++) { float v = 1. - abs(vnoise(p) * 2. - 1.); s += a * v * v; p = p * 2.07 + vec2(3.1, 7.7); a *= .5; } return s / .875; }
vec2 voro(vec2 p){ vec2 n = floor(p), f = fract(p); float f1 = 8., f2 = 8.;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 g = vec2(float(i), float(j)); float d = length(g + hash22(n + g) - f);
    if (d < f1) { f2 = f1; f1 = d; } else if (d < f2) { f2 = d; } }
  return vec2(f1, f2); }
`;
