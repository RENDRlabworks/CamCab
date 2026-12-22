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
 * nothing has to be downloaded. Red and green hold the slope, blue the height and
 * alpha a slow variation used for smudges and uneven sheen.
 */

const SIZE = 1024;

interface Recipe {
  /** Cells across and down one repeat. */
  cells: [number, number];
  /** 0 is a regular grid, 1 is fully random. */
  jitter: number;
  /** How far the cells are pulled out of shape. */
  warp: number;
  /** 2 makes round domes, larger numbers make flat islands with steep sides. */
  plateau: number;
  /** How much of the height is folds and wrinkles on top of the cells. */
  wrinkle: number;
  /** Height of a cell as a share of its width. */
  relief: number;
  /** How far apart the samples for the slope lie, in texels. More is softer. */
  soft: number;
  /** Tiny dark pits, as metal gets with age. */
  pits?: number;
}

const RECIPES: Record<Grain, Recipe> = {
  // Leitz vulcanite: swollen, slightly shiny pebbles with soft valleys
  pebble: { cells: [23, 26], jitter: 0.8, warp: 0.55, plateau: 3.1, wrinkle: 0.13, relief: 0.31, soft: 2 },
  // Real leather: flat, irregular islands with a net of thin creases
  hide: { cells: [30, 34], jitter: 1, warp: 0.9, plateau: 7, wrinkle: 0.2, relief: 0.16, soft: 1.5 },
  // Moulded leatherette of Japanese SLRs: small and even
  fine: { cells: [34, 38], jitter: 0.95, warp: 0.7, plateau: 4, wrinkle: 0.14, relief: 0.24, soft: 1.5 },
  // Texture of a moulded plastic shell
  cast: { cells: [84, 84], jitter: 1, warp: 0.5, plateau: 2, wrinkle: 0.3, relief: 0.2, soft: 1 },
  // Bead blasted metal before plating
  satin: { cells: [150, 150], jitter: 1, warp: 0.8, plateau: 2, wrinkle: 0.6, relief: 0.12, soft: 1, pits: 1 },
};

const COMMON = /* glsl */ `
precision highp float;
precision highp int;
`;

const heightShader = /* glsl */ `${COMMON}
in vec2 vUv;
out vec4 outColor;
uniform vec2 uCells;
uniform float uJitter, uWarp, uPlateau, uWrinkle, uSeed, uPits;

uint mixBits(uint h) {
  h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; h ^= h >> 16;
  return h;
}
vec2 rnd(ivec2 c, ivec2 period, int salt) {
  c = ((c % period) + period) % period;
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
/** Distance to the own centre as a share of the distance to the neighbours: 0 in the middle, 1 at the border. */
float cells(vec2 p, ivec2 period, int salt, out float size) {
  ivec2 i = ivec2(floor(p));
  vec2 f = fract(p);
  float d[25];
  float near = 9.0;
  int own = 0;
  for (int k = 0; k < 25; k++) {
    ivec2 g = ivec2(k % 5 - 2, k / 5 - 2);
    vec2 r = vec2(g) + 0.5 + (rnd(i + g, period, salt) - 0.5) * uJitter - f;
    d[k] = length(r);
    if (d[k] < near) { near = d[k]; own = k; }
  }
  size = rnd(i + ivec2(own % 5 - 2, own / 5 - 2), period, salt + 1).x;
  // A soft minimum over the neighbours, so cells swell evenly instead of showing facets
  float sum = 0.0;
  for (int k = 0; k < 25; k++) if (k != own) sum += exp(-11.0 * (d[k] - near));
  return near / max(near - log(max(sum, 1e-6)) / 11.0, near + 1e-3);
}
void main() {
  vec2 p = vUv * uCells;
  ivec2 period = ivec2(uCells);
  vec2 w = vec2(noise(p, period, 11), noise(p, period, 12)) - 0.5;
  w += 0.5 * (vec2(noise(p * 2.0, period * 2, 13), noise(p * 2.0, period * 2, 14)) - 0.5);
  float size;
  float border = clamp(cells(p + w * uWarp, period, 1, size), 0.0, 1.0);
  float h = (1.0 - pow(border, uPlateau)) * mix(0.78, 1.0, size);
  h = h * (1.0 - uWrinkle) + uWrinkle * (0.6 * noise(p * 3.0, period * 3, 21) + 0.4 * noise(p * 7.0, period * 7, 22));
  float slow = noise(vUv * 5.0, ivec2(5), 31) * 0.5 + noise(vUv * 11.0, ivec2(11), 32) * 0.3 + noise(vUv * 27.0, ivec2(27), 33) * 0.2;
  float pit = 0.0;
  if (uPits > 0.0) {
    // Specks gather in loose clouds
    float cloud = smoothstep(0.55, 0.85, noise(vUv * 6.0, ivec2(6), 41));
    ivec2 grid = ivec2(170);
    vec2 q = vUv * vec2(grid);
    ivec2 c = ivec2(floor(q));
    for (int k = 0; k < 9; k++) {
      ivec2 g = c + ivec2(k % 3 - 1, k / 3 - 1);
      vec2 r = rnd(g, grid, 42), s = rnd(g, grid, 43);
      float there = step(0.988 - 0.13 * cloud, s.x);
      pit = max(pit, there * smoothstep(0.75, 0.35, length(q - vec2(g) - r) / mix(0.3, 0.95, s.y * s.y * s.y)));
    }
  }
  // Height in 16 bits, spread over two channels
  float v = clamp(h, 0.0, 1.0) * 65535.0;
  outColor = vec4(floor(v / 256.0) / 255.0, mod(v, 256.0) / 255.0, slow, pit);
}
`;

const slopeShader = /* glsl */ `${COMMON}
precision highp sampler2D;
in vec2 vUv;
out vec4 outColor;
uniform sampler2D uHeight;
uniform vec2 uScale;
uniform float uSoft, uPits;
float at(ivec2 p) {
  vec2 c = texelFetch(uHeight, (p + ${SIZE}) % ${SIZE}, 0).rg;
  return (floor(c.r * 255.0 + 0.5) * 256.0 + c.g * 255.0) / 65535.0;
}
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  vec2 slope = vec2(0.0);
  float mean = 0.0, total = 0.0, weight = 0.0;
  for (int y = -4; y <= 4; y++) for (int x = -4; x <= 4; x++) {
    vec2 d = vec2(x, y);
    float g = exp(-dot(d, d) / (2.0 * uSoft * uSoft));
    float h = at(p + ivec2(x, y));
    slope += d * g * h;
    weight += d.x * d.x * g;
    mean += h * g;
    total += g;
  }
  vec4 own = texelFetch(uHeight, p, 0);
  slope = clamp(slope / weight * uScale, -2.0, 2.0);
  // Pits show as dark specks, so they lower the height that the metal reads as brightness
  outColor = vec4(slope * 0.25 + 0.5, uPits > 0.0 ? 1.0 - own.a : mean / total, own.b);
}
`;

export function buildGrain(renderer: WebGLRenderer): { texture: Texture; dispose: () => void } {
  const target = new WebGLArrayRenderTarget(SIZE, SIZE, GRAINS.length, { depthBuffer: false });
  const { texture } = target;
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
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
  const first = draw(heightShader, { uCells: new Vector2(), uJitter: 0, uWarp: 0, uPlateau: 0, uWrinkle: 0, uSeed: 0, uPits: 0 });
  const second = draw(slopeShader, { uHeight: height.texture, uScale: new Vector2(), uSoft: 1, uPits: 0 });
  const quad = new Mesh(new PlaneGeometry(2, 2), first);
  quad.frustumCulled = false;
  const camera = new OrthographicCamera();
  const before = renderer.getRenderTarget();
  GRAINS.forEach((name, layer) => {
    const r = RECIPES[name];
    const a = first.uniforms;
    a.uCells.value.set(...r.cells);
    a.uJitter.value = r.jitter;
    a.uWarp.value = r.warp;
    a.uPlateau.value = r.plateau;
    a.uWrinkle.value = r.wrinkle;
    a.uSeed.value = layer + 1;
    a.uPits.value = r.pits ?? 0;
    quad.material = first;
    renderer.setRenderTarget(height);
    renderer.render(quad, camera);
    const b = second.uniforms;
    // From height per texel to height per width of a cell
    b.uScale.value.set((r.relief * SIZE) / r.cells[0], (r.relief * SIZE) / r.cells[1]);
    b.uSoft.value = r.soft;
    b.uPits.value = r.pits ?? 0;
    quad.material = second;
    renderer.setRenderTarget(target, layer);
    renderer.render(quad, camera);
  });
  renderer.setRenderTarget(before);
  quad.geometry.dispose();
  first.dispose();
  second.dispose();
  height.dispose();
  return { texture, dispose: () => target.dispose() };
}
