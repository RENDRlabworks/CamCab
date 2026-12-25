import {
  GLSL3,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  NearestFilter,
  OrthographicCamera,
  PlaneGeometry,
  RawShaderMaterial,
  RepeatWrapping,
  Vector2,
  WebGLArrayRenderTarget,
  WebGLRenderTarget,
  type Texture,
  type WebGLRenderer,
} from "three";
import { GRAINS, type Grain } from "./surfaces";

/**
 * Surface patterns, drawn once on the graphics chip into one layered texture, so
 * nothing has to be downloaded. Red and green hold the slope, blue how much
 * light reaches the bottom of folds and pits, and alpha a slow variation used for smudges and uneven sheen.
 */

/** Texels across one repeat, about 15 per millimetre. A lifted camera shows 6 to 9 pixels per millimetre. */
const SIZE = 512;
/** Reach of the slope filter in texels. */
const REACH = 2;

interface Recipe {
  /** Pads across and down one repeat. */
  cells: [number, number];
  /** 0 is a regular grid, 1 is fully random. */
  jitter: number;
  /** How far the pads are pulled out of shape. */
  warp: number;
  /** The fold between two pads: how sharp it is, and how deep as a share of the full height. */
  sharp: number;
  fold: number;
  /** How much each pad swells toward its middle. */
  swell: number;
  /** How many folds fade out, so that neighbours run into each other. */
  merge: number;
  /** From 0 to 1, how much weaker the folds are that run across the grain. Hides are stretched one way. */
  lying: number;
  /** Which way the grain runs, in degrees from level, rising to the right. Level if left out. */
  lean?: number;
  /** How much longer the pads are along the grain, 1 if left out. */
  stretch?: number;
  /** How high the pads lie, 0.86 if left out. Low pads with a raised fold (below zero) make a net of light ridges. */
  level?: number;
  /** How far the folds break up into short strokes. */
  broken: number;
  /** Fine wrinkles on top of the pads. */
  wrinkle: number;
  /** Full height as a share of the width of a pad. */
  relief: number;
  /** How far the slope is smoothed, in 1024ths of a repeat. */
  soft: number;
  /** Pin holes where folds meet. */
  holes?: number;
  /** Open pores in the middle of the pads, how dark. */
  pores?: number;
  /** Slanted oval dents in the middle of the pads: how deep as a share of the full height, and how dark. */
  dents?: number;
  deep?: number;
  /** Every other row lies half a pad further, like bricks. Needs an even number of rows. */
  bricks?: boolean;
  /** How dark low places are, 1 if left out. */
  dark?: number;
  /** Extra darkness right in the fold. */
  line?: number;
  /** Tiny dark pits, as metal gets with age. */
  pits?: number;
  /** Dark specks all over, as between the threads of a woven ground. */
  speck?: number;
  /** Hairlines all over, as metal and paint get with use. */
  hairs?: number;
  /** Not pads at all but cloth: threads both ways, with a small four-sided pit on every crossing of the grid. */
  cloth?: boolean;
}

const RECIPES: Record<Grain, Recipe> = {
  // Leitz vulcanite: a fine, crumpled net of thin raised lines
  shark: { cells: [26, 24], jitter: 0.8, warp: 1, sharp: 6.5, fold: -0.7, swell: -0.3, level: 0.02, merge: 0.5, lying: 0.1, lean: 60, stretch: 1.15, broken: 0.4, wrinkle: 0.8, relief: 0.2, soft: 0.9, dark: 1.4 },
  // Swollen upright pebbles, as on the twin lens reflexes
  pebble: { cells: [36, 26], jitter: 0.85, warp: 0.82, sharp: 3.8, fold: 0.27, swell: 0.7, merge: 0.31, lying: 0, broken: 0.15, wrinkle: 0.07, relief: 0.28, soft: 1.5, holes: 0.6, line: 0.07, pores: 0.2, dark: 1.7 },
  // Coarse hide: domed lumps with deep, short folds that lean
  hide: { cells: [11, 17], jitter: 0.95, warp: 0.95, sharp: 3, fold: 1, swell: 0.3, level: 0.85, merge: 0.4, lying: 0.35, lean: 18, stretch: 1.35, broken: 0.22, wrinkle: 0.32, relief: 0.36, soft: 1.8, holes: 0.1, line: 0.1, dark: 1.1 },
  // Moulded leatherette of Japanese SLRs: small pads close together, all stretched the same way
  fine: { cells: [21, 23], jitter: 0.72, warp: 0.57, sharp: 4.1, fold: 1.05, swell: 0.2, level: 0.81, merge: 0.42, lying: 0.35, lean: 54, stretch: 1.6, broken: 0.18, wrinkle: 0.06, relief: 0.22, soft: 1.45, holes: 0.03, line: 0.14, dark: 1.2 },
  // Smooth leatherette with small dark dents in staggered rows
  dimple: { cells: [26, 26], jitter: 0.5, warp: 0.45, sharp: 3, fold: 0, swell: 0, merge: 0, lying: 0, broken: 0, wrinkle: 0.06, relief: 0.2, soft: 1.8, dents: 0.78, deep: 0.8, bricks: true, dark: 0.4 },
  // Leatherette of the Canonet: level rows of small upright pads
  bark: { cells: [32, 21], jitter: 0.75, warp: 0.55, sharp: 2.8, fold: 0.9, swell: 0.2, merge: 0.3, lying: 0.35, lean: 0, broken: 0.2, wrinkle: 0.12, relief: 0.24, soft: 2.2, holes: 0.05, line: 0.12, dark: 1.3 },
  // Upright cords cut across into small pads, crackled and speckled
  cord: { cells: [15, 13], jitter: 0.3, warp: 0.4, sharp: 2.8, fold: 0.35, swell: 0.2, merge: 0.3, lying: -0.4, broken: 0.35, wrinkle: 1.2, relief: 0.17, soft: 1.05, line: 0.35, dark: 0.5, speck: 0.25 },
  // Soft leather of later cameras: a net of low, rounded veins with fine wrinkles between them
  crease: { cells: [17, 26], jitter: 0.88, warp: 1.1, sharp: 5, fold: -0.7, swell: -0.05, level: 0.2, merge: 0.5, lying: 0, lean: 30, stretch: 1.05, broken: 0.12, wrinkle: 1.1, relief: 0.14, soft: 2.4, dark: 2 },
  // Moulded covering of the CLE: short crumpled ridges that rise to the right
  crumple: { cells: [19, 28], jitter: 0.88, warp: 0.9, sharp: 2.6, fold: -0.75, swell: -0.05, level: 0.2, merge: 0.65, lying: 0.5, lean: 30, stretch: 1.8, broken: 0.45, wrinkle: 0.35, relief: 0.24, soft: 2.4, holes: 0.6, line: 0.05, dark: 1.5 },
  // Coarse leatherette of the Autocord: upright lumps that lean, with long folds between them
  lump: { cells: [16, 11], jitter: 0.9, warp: 0.9, sharp: 3, fold: 1, swell: 0.35, level: 0.84, merge: 0.35, lying: 0.35, lean: 104, stretch: 1.4, broken: 0.15, wrinkle: 0.3, relief: 0.32, soft: 2, holes: 0.05, line: 0.12, dark: 1.3 },
  // Rough covering of the SR-T: flat beads in loose, level rows
  bead: { cells: [26, 46], jitter: 0.95, warp: 0.3, sharp: 2.6, fold: 0.8, swell: 0.7, merge: 0.5, lying: 0.5, lean: 0, stretch: 1.8, broken: 0.2, wrinkle: 0.3, relief: 0.6, soft: 0.9, holes: 0.1, line: 0.1, dark: 1.4 },
  weave: { cells: [12, 11], jitter: 0, warp: 0, sharp: 1, fold: 0, swell: 0, merge: 0, lying: 0, broken: 0, wrinkle: 0, relief: 0.5, soft: 1.5, cloth: true },
  // Texture of a moulded plastic shell
  cast: { cells: [84, 84], jitter: 1, warp: 0.5, sharp: 3, fold: 0, swell: 0.7, merge: 0.2, lying: 0, broken: 0, wrinkle: 0.3, relief: 0.2, soft: 1 },
  // Bead blasted metal before plating
  satin: { cells: [150, 150], jitter: 1, warp: 0.8, sharp: 3, fold: 0, swell: 0.4, merge: 0, lying: 0, broken: 0, wrinkle: 0.6, relief: 0.12, soft: 1, pits: 1 },
  // Signs of use on paint and metal: hairlines, dust and smudges
  used: { cells: [40, 40], jitter: 0, warp: 0, sharp: 1, fold: 0, swell: 0, merge: 0, lying: 0, broken: 0, wrinkle: 0, relief: 0.08, soft: 1.4, pits: 1, hairs: 90 },
  // Film door of the M3: flat pads that lean, with thin sharp creases between them
  quilt: { cells: [21, 18], jitter: 0.95, warp: 0.6, sharp: 7, fold: 0.9, swell: 0.2, level: 0.82, merge: 0.5, lying: 0.4, lean: 118, stretch: 1.5, broken: 0.25, wrinkle: 0.3, relief: 0.2, soft: 1.15, line: 0.25, dark: 1.2 },
};

const COMMON = /* glsl */ `
precision highp float;
precision highp int;
#define PI2 6.283185307179586
`;

const heightShader = /* glsl */ `${COMMON}
in vec2 vUv;
out vec4 outColor;
uniform vec2 uCells;
uniform float uJitter, uWarp, uSharp, uFold, uSwell, uMerge, uLying, uBroken, uWrinkle, uSeed, uHoles, uPores, uDents, uDeep, uSpeck, uBricks, uDark, uLine, uPits, uHairs, uCloth, uLevel, uStretch;
uniform vec2 uAlong;

uint mixBits(uint h) {
  h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; h ^= h >> 16;
  return h;
}
// Points lie at most one repeat outside, and phones divide whole numbers slowly
ivec2 wrap(ivec2 c, ivec2 period) {
  return c + period * (ivec2(lessThan(c, ivec2(0))) - ivec2(greaterThanEqual(c, period)));
}
vec2 rnd(ivec2 c, ivec2 period, int salt) {
  c = wrap(c, period);
  uint h = mixBits(uint(c.x) + uint(c.y) * 4096u + uint(salt) * 16777619u + uint(uSeed) * 7919u);
  return vec2(float(h & 0xffffu), float(h >> 16)) / 65535.0;
}
float noise(vec2 p, ivec2 period, int salt) {
  ivec2 i = ivec2(floor(p));
  vec2 f = fract(p);
  f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float a = rnd(i, period, salt).x, b = rnd(i + ivec2(1, 0), period, salt).x;
  float c = rnd(i + ivec2(0, 1), period, salt).x, d = rnd(i + ivec2(1, 1), period, salt).x;
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
/**
 * Every pad pulls on a point, the near ones most. Where two pull equally hard lies the fold
 * between them, and each fold has a depth of its own. x is the sharp crease, y the broad
 * valley around it, z the height of the pad, w how close three pads meet.
 */
float middle; // how far it is to the middle of the pad
float slit; // the same for a slanted oval in its middle
vec4 pads(vec2 p, ivec2 period) {
  ivec2 i = ivec2(floor(p - 0.5));
  vec2 f = p - vec2(i);
  float d[5];
  ivec2 id[5];
  vec2 at[5];
  for (int k = 0; k < 5; k++) d[k] = 9.0;
  for (int k = 0; k < 16; k++) {
    ivec2 g = ivec2(k % 4 - 1, k / 4 - 1);
    vec2 c = vec2(g) + 0.5 + (rnd(i + g, period, 1) - 0.5) * uJitter;
    c.x += uBricks * (float((i.y + g.y) & 1) - 0.5) * 0.5;
    vec2 reach = c - f;
    float r = length(reach - uAlong * dot(reach, uAlong) * uStretch);
    // Keep the five nearest, in order
    ivec2 own = wrap(i + g, period);
    for (int j = 0; j < 5; j++) {
      if (r < d[j]) {
        float r2 = d[j]; ivec2 o2 = id[j]; vec2 c2 = at[j];
        d[j] = r; id[j] = own; at[j] = c;
        r = r2; own = o2; c = c2;
      }
    }
  }
  float a[5], b[5];
  float sa = 0.0, sb = 0.0;
  for (int k = 0; k < 5; k++) {
    a[k] = exp(-uSharp * 2.0 * (d[k] - d[0]));
    b[k] = exp(-4.5 * (d[k] - d[0]));
    sa += a[k];
    sb += b[k];
  }
  vec4 o = vec4(0.0);
  for (int k = 0; k < 5; k++) {
    o.z += b[k] / sb * rnd(id[k], period, 2).x;
    for (int j = 0; j < k; j++) {
      ivec2 pair = id[k] + id[j];
      float deep = rnd((pair + id[k] * id[j]) % 4093, ivec2(4093), 3).x;
      deep = mix(1.0, smoothstep(0.05, 0.85, deep), uMerge);
      vec2 e = normalize(at[k] - at[j]);
      deep *= mix(1.0 - uLying, 1.0, abs(e.y * uAlong.x - e.x * uAlong.y));
      o.x += 4.0 * deep * a[k] * a[j] / (sa * sa);
      o.y += 4.0 * mix(0.35, 1.0, deep) * b[k] * b[j] / (sb * sb);
    }
  }
  o.w = 27.0 * a[0] * a[1] * a[2] / (sa * sa * sa);
  middle = d[0] / mix(0.7, 1.25, rnd(id[0], period, 4).x);
  vec2 own = rnd(id[0], period, 5);
  float lean = 0.75 + 0.7 * (own.x - 0.5);
  vec2 off = mat2(cos(lean), sin(lean), -sin(lean), cos(lean)) * (f - at[0]);
  slit = length(off * vec2(1.5, mix(0.65, 1.1, own.y))) / mix(0.75, 1.2, rnd(id[0], period, 4).x);
  return o;
}
void main() {
  vec2 p = vUv * uCells;
  ivec2 period = ivec2(uCells);
  vec2 w = vec2(noise(p, period, 11), noise(p, period, 12)) - 0.5;
  w += 0.5 * (vec2(noise(p * 2.0, period * 2, 13), noise(p * 2.0, period * 2, 14)) - 0.5);
  vec4 pad = pads(p + w * uWarp, period);
  float ripple = 0.42 * noise(p * 3.0, period * 3, 21) + 0.32 * noise(p * 6.0, period * 6, 22) + 0.26 * noise(p * 13.0, period * 13, 23);
  // Folds come and go along their length, and turn into pin holes where three meet
  float there = mix(1.0, smoothstep(0.36, 0.66, 0.7 * noise(p * vec2(1.0, 2.0), period * ivec2(1, 2), 25) + 0.3 * noise(p * 3.0, period * 3, 26)), uBroken);
  float hole = uHoles * smoothstep(0.3, 0.95, pad.w) * smoothstep(0.35, 0.6, noise(p * 1.0, period, 24));
  float fold = pad.x * there;
  float pore = smoothstep(0.32, 0.12, middle);
  float dent = smoothstep(0.4, 0.1, slit);
  float h = uLevel - uDents * dent - uFold * fold - uSwell * pad.y * mix(0.6, 1.0, there) + 0.14 * (pad.z - 0.5) + uWrinkle * (ripple - 0.5) - 0.7 * hole - 0.3 * uPores * pore;
  float speck = smoothstep(0.56, 0.28, 0.5 * noise(p * 5.0, period * 5, 27) + 0.5 * noise(p * 9.0, period * 9, 28));
  // The deeper, the less light gets there
  float shade = min(0.42 * uDark * smoothstep(0.4, -0.6, h) + uLine * fold + uPores * pore + uDeep * dent + uSpeck * speck, 0.9);
  float slow = noise(vUv * 5.0, ivec2(5), 31) * 0.5 + noise(vUv * 11.0, ivec2(11), 32) * 0.3 + noise(vUv * 27.0, ivec2(27), 33) * 0.2;
  if (uPits > 0.0) {
    // Specks gather in loose clouds
    shade = 0.0;
    float cloud = smoothstep(0.55, 0.85, noise(vUv * 6.0, ivec2(6), 41));
    ivec2 grid = ivec2(170);
    vec2 q = vUv * vec2(grid);
    ivec2 c = ivec2(floor(q));
    for (int k = 0; k < 9; k++) {
      ivec2 g = c + ivec2(k % 3 - 1, k / 3 - 1);
      vec2 r = rnd(g, grid, 42), s = rnd(g, grid, 43);
      float there = step(0.9994 - 0.008 * cloud, s.x);
      shade = max(shade, there * smoothstep(0.75, 0.35, length(q - vec2(g) - r) / mix(0.3, 0.95, s.y * s.y * s.y)));
    }
  }
  if (uHairs > 0.5) {
    h = 0.5;
    for (int k = 0; k < int(uHairs); k++) {
      vec2 from = rnd(ivec2(k, 1), ivec2(4093), 51), way = rnd(ivec2(k, 2), ivec2(4093), 52), kind = rnd(ivec2(k, 3), ivec2(4093), 53);
      float turn = (way.x - 0.5) * (way.y > 0.65 ? 3.1 : 0.8);
      vec2 t = vec2(cos(turn), sin(turn)), d = fract(vUv - from + 0.5) - 0.5;
      float reach = mix(0.015, 0.15, kind.x * kind.x), along = dot(d, t);
      float off = dot(d, vec2(-t.y, t.x)) + (kind.y - 0.5) * along * along * 1.6;
      h -= mix(0.1, 0.4, kind.y * kind.y) * smoothstep(2.0, 0.2, abs(off) * ${SIZE}.0) * smoothstep(reach, reach * 0.5, abs(along));
    }
  }
  if (uCloth > 0.5) {
    vec2 c = abs(fract(p) - 0.5);
    // No thread is as thick as the next
    vec2 worn = vec2(noise(p * vec2(8.0, 1.0), period * ivec2(8, 1), 61), noise(p * vec2(1.0, 8.0), period * ivec2(1, 8), 62));
    vec2 thread = (0.5 + 0.5 * cos(PI2 * p * 8.0)) * (0.55 + 0.45 * worn);
    vec2 own = rnd(ivec2(floor(p)), period, 63), q = fract(p) - 0.5;
    float pit = clamp(1.0 - max(c.x, c.y) / mix(0.19, 0.25, own.x), 0.0, 1.0);
    // Two of the eight threads lie lower and draw a wider check
    vec2 low = smoothstep(0.1, 0.2, abs(abs(fract(p + 0.5) - 0.5) - 0.24));
    h = 0.62 + 0.03 * (thread.x + thread.y) + 0.02 * (low.x + low.y) - mix(0.42, 0.6, own.y) * pit + 0.08 * (ripple - 0.5);
    // Light falls into the pits from above and only reaches the lower wall
    float lit = smoothstep(-0.03, 0.03, -q.y - abs(q.x)), inside = smoothstep(0.0, 0.25, pit);
    shade = (0.2 + 0.24 * (1.0 - max(thread.x, thread.y)) + 0.07 * (2.0 - low.x - low.y)) * (1.0 - inside) + mix(0.58, 0.0, lit) * inside;
  }
  // Height from -1 to 1.5 in 16 bits, spread over two channels
  float v = clamp((h + 1.0) / 2.5, 0.0, 1.0) * 65535.0;
  outColor = vec4(floor(v / 256.0) / 255.0, mod(v, 256.0) / 255.0, slow, shade);
}
`;

const slopeShader = /* glsl */ `${COMMON}
precision highp sampler2D;
in vec2 vUv;
out vec4 outColor;
uniform sampler2D uHeight;
uniform vec2 uScale;
uniform float uSoft;
float at(ivec2 p) {
  vec2 c = texelFetch(uHeight, (p + ${SIZE}) % ${SIZE}, 0).rg;
  return (floor(c.r * 255.0 + 0.5) * 256.0 + c.g * 255.0) / 65535.0;
}
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  vec2 slope = vec2(0.0);
  float weight = 0.0;
  for (int y = -${REACH}; y <= ${REACH}; y++) for (int x = -${REACH}; x <= ${REACH}; x++) {
    vec2 d = vec2(x, y);
    float g = exp(-dot(d, d) / (2.0 * uSoft * uSoft));
    float h = at(p + ivec2(x, y));
    slope += d * g * h;
    weight += d.x * d.x * g;
  }
  vec4 own = texelFetch(uHeight, p, 0);
  slope = clamp(slope / weight * uScale, -2.0, 2.0);
  outColor = vec4(slope * 0.25 + 0.5, 1.0 - own.a, own.b);
}
`;

const plainShader = /* glsl */ `${COMMON}
out vec4 outColor;
void main() { outColor = vec4(0.5, 0.5, 1.0, 0.5); }
`;

/**
 * Every surface starts out plain. Each call of next draws one more pattern, until it returns
 * false, so that the first pictures on a slow phone do not have to wait for all of them.
 */
export function buildGrain(renderer: WebGLRenderer): { texture: Texture; next: () => boolean; dispose: () => void } {
  const target = new WebGLArrayRenderTarget(SIZE, SIZE, GRAINS.length, { depthBuffer: false });
  const { texture } = target;
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());

  const height = new WebGLRenderTarget(SIZE, SIZE, { depthBuffer: false, minFilter: NearestFilter, magFilter: NearestFilter, generateMipmaps: false });
  const vertexShader = "in vec3 position; out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }";
  const draw = (fragmentShader: string, uniforms: Record<string, unknown>) =>
    new RawShaderMaterial({
      glslVersion: GLSL3,
      vertexShader,
      fragmentShader,
      depthTest: false,
      depthWrite: false,
      uniforms: Object.fromEntries(Object.entries(uniforms).map(([name, value]) => [name, { value }])),
    });
  const first = draw(heightShader, { uCells: new Vector2(), uJitter: 0, uWarp: 0, uSharp: 0, uFold: 0, uSwell: 0, uMerge: 0, uLying: 0, uBroken: 0, uWrinkle: 0, uSeed: 0, uHoles: 0, uPores: 0, uDents: 0, uDeep: 0, uBricks: 0, uDark: 1, uLine: 0, uPits: 0, uHairs: 0, uSpeck: 0, uCloth: 0, uLevel: 0, uStretch: 0, uAlong: new Vector2() });
  const second = draw(slopeShader, { uHeight: height.texture, uScale: new Vector2(), uSoft: 1 });
  const plain = draw(plainShader, {});
  const quad = new Mesh(new PlaneGeometry(2, 2), plain);
  quad.frustumCulled = false;
  const camera = new OrthographicCamera();
  const tools = [quad.geometry, plain, first, second, height];
  const clean = () => {
    for (const tool of tools.splice(0)) tool.dispose();
  };

  const before = renderer.getRenderTarget();
  GRAINS.forEach((_, layer) => {
    // The smaller copies are made once, after the last layer
    texture.generateMipmaps = layer === GRAINS.length - 1;
    renderer.setRenderTarget(target, layer);
    renderer.render(quad, camera);
  });
  renderer.setRenderTarget(before);

  let layer = 0;
  const next = () => {
    if (!tools.length) return false;
    const r = RECIPES[GRAINS[layer]];
    const a = first.uniforms;
    a.uCells.value.set(...r.cells);
    a.uJitter.value = r.jitter;
    a.uWarp.value = r.warp;
    a.uSharp.value = r.sharp;
    a.uFold.value = r.fold;
    a.uSwell.value = r.swell;
    a.uMerge.value = r.merge;
    a.uLying.value = r.lying;
    a.uBroken.value = r.broken;
    a.uHoles.value = r.holes ?? 0;
    a.uPores.value = r.pores ?? 0;
    a.uDents.value = r.dents ?? 0;
    a.uDeep.value = r.deep ?? 0;
    a.uBricks.value = r.bricks ? 1 : 0;
    a.uDark.value = r.dark ?? 1;
    a.uLine.value = r.line ?? 0;
    a.uWrinkle.value = r.wrinkle;
    a.uSeed.value = layer + 1;
    a.uPits.value = r.pits ?? 0;
    a.uHairs.value = r.hairs ?? 0;
    a.uSpeck.value = r.speck ?? 0;
    a.uCloth.value = r.cloth ? 1 : 0;
    a.uLevel.value = r.level ?? 0.86;
    a.uStretch.value = 1 - 1 / (r.stretch ?? 1);
    a.uAlong.value.set(Math.cos(((r.lean ?? 0) * Math.PI) / 180), Math.sin(((r.lean ?? 0) * Math.PI) / 180));
    const before = renderer.getRenderTarget();
    quad.material = first;
    renderer.setRenderTarget(height);
    renderer.render(quad, camera);
    const b = second.uniforms;
    // From height per texel to height per width of a cell
    b.uScale.value.set((2.5 * r.relief * SIZE) / r.cells[0], (2.5 * r.relief * SIZE) / r.cells[1]);
    b.uSoft.value = (r.soft * SIZE) / 1024;
    quad.material = second;
    renderer.setRenderTarget(target, layer);
    renderer.render(quad, camera);
    renderer.setRenderTarget(before);
    layer++;
    if (layer === GRAINS.length) clean();
    return layer < GRAINS.length;
  };
  const dispose = () => {
    clean();
    target.dispose();
  };
  return { texture, next, dispose };
}
