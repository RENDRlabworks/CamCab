import { Color, DataTexture, ShaderMaterial, Texture, Vector3, Vector4 } from "three";
import { DITHER_GLSL, pool, POOL_GLSL } from "../pool";
import { GLASS_GLSL } from "./glass";
import type { CameraModel } from "./load";
import { GRAINS, surface, type Surface, type SurfaceName } from "./surfaces";

/** Most zones and lenses one model can have. The shader sizes its tables by these. */
export const MAX_ZONES = 40;
export const MAX_GLASS = 4;

/** A round lens as the model file describes it, in millimetres. */
export interface GlassSpec {
  at: [number, number, number];
  radius: number;
  axis: "z" | "y";
  bulge: number;
  depth: number;
  iris: number;
  blades: number;
  coats: string[];
  strength: number;
}

/** The light an item is seen in. One object is shared by every material on stage. */
export const light = {
  uEnv: { value: null as Texture | null },
  uEnvTop: { value: 5 },
  uEnvPower: { value: 1 },
  /** How dark the studio is around the camera, 0 to 1. */
  uGap: { value: 0 },
  /** Reflections of the two accent lights behind a lifted item. */
  uGel: { value: null as Texture | null },
  uGelTop: { value: 4 },
  uGrain: { value: null as Texture | null },
};

const blank = (r: number, g: number, b: number, a: number) => {
  const t = new DataTexture(new Uint8Array([r, g, b, a]), 1, 1);
  t.needsUpdate = true;
  return t;
};
const OPEN = blank(128, 128, 255, 255);
const LIT = blank(255, 0, 80, 255);

/** How far away the studio is, in mm. Being finite, it draws gradients across flat faces. */
const ROOM = 700;

const vertexShader = /* glsl */ `
in vec4 _zone;
in vec4 _turn;
uniform vec4 uA[${MAX_ZONES}];
uniform vec4 uB[${MAX_ZONES}];
uniform vec4 uC[${MAX_ZONES}];
out vec3 vModel;
out vec3 vNormal;
out vec3 vWorld;
out vec4 vTurn;
out vec2 vUv;
centroid out vec2 vOpen; // at the rim of a triangle it must not run past the values at its corners
flat out vec4 fA;
flat out vec4 fB;
flat out vec4 fC;

void main() {
  int zone = int(_zone.x * 255.0 + 0.5);
  fA = uA[zone];
  fB = uB[zone];
  fC = uC[zone];
  vOpen = _zone.yz;
  vUv = uv;
  vModel = position;
  vNormal = normal;
  vTurn = _turn;
  vec4 world = modelMatrix * vec4(position, 1.0);
  vWorld = world.xyz;
  gl_Position = projectionMatrix * viewMatrix * world;
  // Lettering that is left out folds into a point
  if (fC.w < -0.5) gl_Position = vec4(0.0, 0.0, -2.0, 1.0);
}
`;

const fragmentShader = /* glsl */ `
precision highp float;
precision highp int;
precision highp sampler2DArray;
in vec3 vModel;
in vec3 vNormal;
in vec3 vWorld;
in vec4 vTurn;
in vec2 vUv;
centroid in vec2 vOpen;
flat in vec4 fA; // colour, roughness
flat in vec4 fB; // metal, coat, coat roughness, wear
flat in vec4 fC; // pattern layer, repeat in mm, bump, kind
uniform samplerCube uEnv;
uniform float uEnvTop;
uniform float uGap;
uniform float uEnvPower;
uniform mat4 modelMatrix;
uniform sampler2D uBent;  // direction of open sky
uniform sampler2D uShade; // how open it is, how exposed the edges are, how bright the parts around it
uniform vec3 uMiddle;
#ifdef HERO
uniform samplerCube uGel;
uniform float uGelTop;
uniform float uGlow;
#endif
uniform sampler2DArray uGrain;
uniform float uGrounded;
#include <common>
${POOL_GLSL}
${DITHER_GLSL}

// Patterns are read a little out of focus. Sharper than any lens, they would look drawn
#define SOFT 1.74

mat3 spin; // from the item to the world, without its size

float pow5(float x) { float y = x * x; return y * y * x; }
float lodOf(float rough, float top) { return top * rough * (2.0 - rough); }

vec3 vRoom; // where this point stands in the studio
vec3 look; // toward the camera
vec3 radiance(vec3 dir, float rough) {
  // Whoever takes the photo stands in a dark gap between the lights, and it moves along with them
  float gap = uGap * (1.0 - 0.8 * smoothstep(0.08, 0.42, rough)) * smoothstep(0.80 - 0.3 * rough, 0.99, dot(dir, look));
  return textureLod(uEnv, dir + vRoom, lodOf(rough, uEnvTop)).rgb * (uEnvPower * (1.0 - gap));
}
vec3 irradiance(vec3 n) { return textureLod(uEnv, n, uEnvTop).rgb * uEnvPower; }

/** How much of a reflection escapes, given the cone of open sky around \`bent\`. */
float escape(vec3 r, vec3 bent, float open, float rough) {
  float cone = acos(sqrt(clamp(1.0 - open, 0.0, 1.0)));
  float lobe = mix(0.12, 0.95, rough);
  float off = acos(clamp(dot(r, bent), -1.0, 1.0));
  float seen = smoothstep(cone + lobe, cone - lobe, off);
  return mix(seen, 1.0, smoothstep(0.82, 0.985, open));
}

/** Share of light a rough surface returns, as a scale and an offset for its base reflection. */
vec2 returned(float rough, float nv) {
  vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
  return vec2(-1.04, 1.04) * a + r.zw;
}

vec3 stepX, stepY; // how far the next pixel is on the model
/** Reads the covering on one of six planes: three sides, three slopes. Neighbouring pixels may read another one. */
vec4 pattern(int face, out vec3 slope) {
  vec3 s = sign(vNormal), u = vec3(1.0, 0.0, 0.0), v = vec3(0.0, 1.0, 0.0);
  if (face == 0 || face == 5) u = vec3(0.0, 0.0, 1.0);
  if (face == 1) v = vec3(0.0, 0.0, 1.0);
  if (face == 3) v = vec3(0.0, 0.7071, -0.7071 * s.y * s.z);
  if (face == 4) u = vec3(0.7071, 0.0, -0.7071 * s.x * s.z);
  if (face == 5) v = vec3(-0.7071 * s.x * s.y, 0.7071, 0.0);
  vec3 q = vModel / fC.y, dx = stepX * SOFT / fC.y, dy = stepY * SOFT / fC.y;
  vec4 g = textureGrad(uGrain, vec3(dot(q, u), dot(q, v), fC.x), vec2(dot(dx, u), dot(dx, v)), vec2(dot(dy, u), dot(dy, v)));
  slope = (u * (g.x - 0.5) + v * (g.y - 0.5)) * 4.0;
  return g;
}

${GLASS_GLSL}

void main() {
  spin = mat3(modelMatrix) / length(modelMatrix[0].xyz);
  vec3 nModel = normalize(vNormal) * (gl_FrontFacing ? 1.0 : -1.0);
#ifdef HERO
  if (fC.w < 9.5) {
    // Pressed metal and moulded shells are never quite flat, so reflections in them bend a little
    vec3 dent = sin(vModel.yzx * vec3(0.19, 0.23, 0.17) + 1.9 * sin(vModel.zxy * vec3(0.083, 0.071, 0.097)));
    nModel = normalize(nModel + 0.007 * dent);
  }
#endif
  vec3 toEye = normalize(cameraPosition - vWorld);
  look = toEye;
  stepX = dFdx(vModel);
  stepY = dFdy(vModel);
  vec3 colour = fA.rgb;
  float rough = fA.a;
  float metal = fB.x;
  float coat = fB.y;
  float coatRough = fB.z;

  vRoom = spin * (vModel - uMiddle) / ${ROOM.toFixed(1)};

  vec3 baked = texture(uShade, vUv).rgb;
  vec3 bentModel = normalize(texture(uBent, vUv).xyz * 2.0 - 1.0 + nModel * 0.001);
  if (vOpen.x < 0.999) {
    // Small parts have no place in the pictures and carry their light at the corners
    baked = vec3(vOpen.x, 0.0, vOpen.y);
    bentModel = nModel;
  }
  float open = baked.x;
  float bounce = baked.z;
  float shut = 1.0;

  vec3 flatModel = nModel;
  float slow = 0.5;
  if (fC.x > -0.5) {
    // The pattern lies on the sides of the model and on the slopes halfway between them
    vec3 a = abs(nModel);
    float faces[6] = float[6](a.x, a.y, a.z, (a.y + a.z) * 0.7071, (a.x + a.z) * 0.7071, (a.x + a.y) * 0.7071);
    int first = 0, second = -1;
    for (int i = 1; i < 6; i++) if (faces[i] > faces[first]) first = i;
    vec3 slope;
    vec4 g = pattern(first, slope);
#ifdef HERO
    // Between two of them there is a quick hand-over. On the shelf a pebble is two pixels wide and nobody sees the seam
    for (int i = 0; i < 6; i++) if (i != first && (second < 0 || faces[i] > faces[second])) second = i;
    float other = pow(faces[second] / faces[first], 30.0);
    if (other > 0.02) {
      vec3 slope2;
      vec4 g2 = pattern(second, slope2);
      other /= 1.0 + other;
      slope = mix(slope, slope2, other);
      g = mix(g, g2, other);
    }
#endif
    float high = g.z;
    slow = g.w;
    slope -= nModel * dot(slope, nModel);
    nModel = normalize(nModel - slope * fC.z);
    if (metal < 0.5) {
      // Folds hold less light and stay matt, raised parts are rubbed a little shinier
      shut = mix(1.0, high, min(fC.z, 1.0));
      rough = clamp(rough + (0.8 - high) * 0.2, 0.05, 1.0);
    } else {
      colour *= mix(0.66, 1.0, high);
    }
  }
#ifdef HERO
  else {
    vec3 q = vModel / 41.0;
    slow = texture(uGrain, vec3(q.xy + q.z, 2.0)).w;
  }
  // Handling: a slow, uneven sheen, stronger on paint and glass than on metal
  float smudge = slow - 0.5;
  rough = clamp(rough + smudge * mix(0.13, 0.035, metal), 0.03, 1.0);
  coatRough = clamp(coatRough + smudge * 0.12, 0.02, 1.0);

  if (fB.w > 0.0) {
    // Paint goes first on edges that are touched
    float edge = baked.y;
    float nick = texture(uGrain, vec3(vModel.xy / 17.0 + vModel.z / 13.0, 2.0)).w * 0.7 + slow * 0.5;
    float bare = smoothstep(0.62, 0.86, edge + (nick - 0.6) * 0.9) * fB.w;
    colour = mix(colour, vec3(0.62, 0.46, 0.24), bare);
    metal = mix(metal, 1.0, bare);
    rough = mix(rough, 0.34, bare);
    coat *= 1.0 - bare;
  }
#endif

  // A tight bend inside one pixel shows many directions at once, so it looks rougher
  vec3 bx = dFdx(vNormal), by = dFdy(vNormal);
  float bend = min(0.5 * (dot(bx, bx) + dot(by, by)), 0.2);
  rough = sqrt(sqrt(min(rough * rough * rough * rough + bend, 1.0)));
  coatRough = sqrt(sqrt(min(coatRough * coatRough * coatRough * coatRough + bend, 1.0)));

  vec3 n = normalize(spin * nModel);
  vec3 flatN = normalize(spin * flatModel);
  vec3 bent = normalize(spin * bentModel);
  float nv = clamp(dot(n, toEye), 0.02, 1.0);
  vec3 outLight;

  if (fC.w > 9.5) {
    outLight = lookInside(int(fC.w - 9.5), flatModel, flatN, toEye);
  } else {
    vec3 r = reflect(-toEye, n);
    r = normalize(mix(r, n, pow4(rough)));
    // Bumps must not reflect what lies behind the surface
    float horizon = clamp(1.0 + 1.4 * dot(r, flatN), 0.0, 1.0);
    if (fC.x > -0.5 && metal < 0.5) {
      // The steep side of a pad faces its neighbour across the fold instead of the studio
      float aside = smoothstep(-0.3, 0.9, dot(r, flatN) / max(dot(toEye, flatN), 0.25));
      horizon *= mix(0.5, 1.0, aside);
    }
    // Coverings are waxed and shine more than bare plastic. Under a clear coat next to nothing is left
    vec3 f0 = mix(vec3(mix(fC.x > -0.5 ? 0.05 : 0.04, 0.004, coat)), colour, metal);
    vec2 fab = returned(rough, nv);
    vec3 spec = f0 * fab.x + fab.y;
    // Light that bounces more than once between the facets of rough metal
    spec *= 1.0 + f0 * (1.0 / max(fab.x + fab.y, 0.05) - 1.0) * metal;
    // Whether the studio is in sight is a matter of the part, not of each bump on it
    float seen = escape(normalize(r + 1.5 * reflect(-toEye, flatN)), bent, open, rough) * horizon * horizon;
    // Where a part is in the way, it is seen instead of the studio
    vec3 near = irradiance(normalize(n + bent)) * bounce * open;
    vec3 image = mix(near, radiance(r, rough), seen);
#ifdef HERO
    float turned = (vTurn.w * 255.0 - 128.0) / 127.0;
    if (turned > 0.02 && metal > 0.05) {
      // A lathe leaves fine rings. Their walls tilt both ways, which smears reflections across them
      vec3 along = normalize(spin * (vTurn.xyz * 2.0 - 1.0));
      vec3 across = normalize(cross(along, n)) * turned;
      float wide = min(rough + 0.16 * turned, 0.6);
      image *= 0.34;
      for (int i = 0; i < 4; i++) {
        float t = i < 2 ? (i == 0 ? -0.13 : 0.13) : (i == 2 ? -0.32 : 0.32);
        vec3 ri = reflect(-toEye, normalize(n + across * t));
        image += mix(near, radiance(ri, wide), escape(ri, bent, open, wide)) * (i < 2 ? 0.21 : 0.12);
      }
    }
#endif
    vec3 mirror = image * spec * shut;
    vec3 body = (irradiance(normalize(mix(n, bent, 0.6))) * open + near * (1.0 - open)) * colour * (1.0 - metal) * shut;
#ifdef HERO
    if (uGlow > 0.001) {
      mirror += textureLod(uGel, r, lodOf(rough, uGelTop)).rgb * spec * seen * uGlow;
      body += textureLod(uGel, n, uGelTop).rgb * colour * (1.0 - metal) * open * uGlow;
    }
#endif
    outLight = body + mirror;
    if (coat > 0.0) {
      vec3 rc = reflect(-toEye, flatN);
      float nvc = clamp(dot(flatN, toEye), 0.0, 1.0);
      float fresnel = (0.058 + 0.942 * pow5(1.0 - nvc)) * coat;
      float seenCoat = mix(0.04, 1.0, escape(rc, bent, open, coatRough));
      vec3 gloss = radiance(rc, coatRough) * seenCoat;
#ifdef HERO
      if (uGlow > 0.001) gloss += textureLod(uGel, rc, lodOf(coatRough, uGelTop)).rgb * uGlow * seenCoat;
#endif
      outLight = outLight * (1.0 - fresnel) + gloss * fresnel;
    }
    if (fC.w > 0.5) {
      // Seen through a pane: its two faces reflect the studio, the inner one tinted by a coating
      vec3 eye = transpose(spin) * toEye;
      vec3 pane = spin * (fC.w > 1.5 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, eye.z > 0.0 ? 1.0 : -1.0));
      float across = clamp(dot(pane, toEye), 0.0, 1.0);
      float share = 0.04 + 0.96 * pow5(1.0 - across);
      vec3 first = radiance(reflect(-toEye, pane), 0.04);
      vec3 second = radiance(reflect(-toEye, normalize(pane + spin * vec3(0.02, 0.03, 0.02))), 0.05);
      outLight = outLight * (1.0 - share) + first * share + second * vec3(0.014, 0.011, 0.018);
    }
  }

  // Deep tones in product photos lean toward blue, bright silver does not
  outLight *= mix(vec3(0.99, 1.0, 1.13), vec3(1.0), smoothstep(0.0, 0.6, dot(outLight, vec3(0.2126, 0.7152, 0.0722))));

  float contact = mix(0.5, 1.0, smoothstep(-2.0, 26.0, vModel.y));
  outLight *= mix(1.0, contact * poolLight(), uGrounded);
  gl_FragColor = vec4(outLight, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
#ifdef HERO
  gl_FragColor.rgb += dither() * 2.0;
#endif
}

`;

/** One row of each table: what a zone is made of. */
interface Row {
  a: Vector4;
  b: Vector4;
  c: Vector4;
}

const HIDDEN = -1;

/** Lenses are numbered in the order their zones appear. */
function rowOf(name: SurfaceName, index: number, all: SurfaceName[], row: Row): Row {
  const s: Surface = surface(name);
  const c = scratch.set(s.colour);
  row.a.set(c.r, c.g, c.b, s.rough);
  row.b.set(s.metal ?? 0, s.coat ?? 0, s.coatRough ?? 0.2, s.wear ?? 0);
  const kind =
    s.kind === "glass"
      ? 10 + all.slice(0, index).filter((n) => surface(n).kind === "glass").length
      : s.kind === "behind" ? 1 : s.kind === "under" ? 2 : 0;
  row.c.set(s.grain ? GRAINS.indexOf(s.grain) : -1, s.tile ?? 20, s.bump ?? 0, kind);
  return row;
}

const scratch = new Color();
const goal: Row = { a: new Vector4(), b: new Vector4(), c: new Vector4() };

/** What a model needs from its file to be drawn. */
export type Dressed = Pick<CameraModel, "zones" | "glass" | "bent" | "shade" | "low" | "high">;

/**
 * One material for a whole camera. Every vertex carries the number of its zone, and
 * three small tables say what each zone is made of, so a model draws in one call and
 * a new finish is only a new table.
 *
 * It is lit by reflections alone, the way a product is lit by softboxes. Baked
 * directions of open sky give soft shadows that stay right while the item turns.
 */
export class PhotoMaterial extends ShaderMaterial {
  private readonly rows: Row[];

  constructor(readonly detail: "hero" | "shelf") {
    const rows = Array.from({ length: MAX_ZONES }, (): Row => ({ a: new Vector4(), b: new Vector4(), c: new Vector4() }));
    super({
      vertexShader,
      fragmentShader,
      defines: detail === "hero" ? { HERO: "" } : {},
      uniforms: {
        ...light,
        ...pool,
        uA: { value: rows.map((r) => r.a) },
        uB: { value: rows.map((r) => r.b) },
        uC: { value: rows.map((r) => r.c) },
        uBent: { value: OPEN },
        uShade: { value: LIT },
        uMiddle: { value: new Vector3() },
        uGlow: { value: 0 },
        /** 1 while standing on a shelf: lit by the pool of light there, darker toward the base. */
        uGrounded: { value: 1 },
        uGlassA: { value: Array.from({ length: MAX_GLASS }, () => new Vector4()) },
        uGlassB: { value: Array.from({ length: MAX_GLASS }, () => new Vector4()) },
        uCoats: { value: Array.from({ length: MAX_GLASS * 3 }, () => new Vector4()) },
      },
    });
    this.rows = rows;
  }

  /** Points the material at one model. Zones picked by `hidden` are not drawn. */
  dress(model: Dressed, surfaces: SurfaceName[], hidden: (zone: string) => boolean = () => false) {
    const u = this.uniforms;
    surfaces.forEach((name, i) => {
      rowOf(name, i, surfaces, this.rows[i]);
      if (hidden(model.zones[i])) this.rows[i].c.w = HIDDEN;
    });
    model.glass.slice(0, MAX_GLASS).forEach((g, i) => {
      u.uGlassA.value[i].set(...g.at, g.radius);
      u.uGlassB.value[i].set(g.bulge / g.radius, g.depth / g.radius, g.iris / g.radius, g.axis === "y" ? -g.blades : g.blades);
      for (let k = 0; k < 3; k++) {
        const c = scratch.set(g.coats[k] ?? "#7a72a8");
        u.uCoats.value[i * 3 + k].set(c.r, c.g, c.b, g.strength);
      }
    });
    u.uBent.value = model.bent;
    u.uShade.value = model.shade;
    u.uMiddle.value.set(...model.low).add(corner.set(...model.high)).multiplyScalar(0.5);
  }

  /** Eases toward other surfaces. Returns true while there is still a visible difference. */
  approach(surfaces: SurfaceName[], amount: number): boolean {
    let moving = false;
    surfaces.forEach((name, i) => {
      const row = this.rows[i];
      rowOf(name, i, surfaces, goal);
      if (row.c.w !== HIDDEN) row.c.copy(goal.c);
      const near = far(row.a, goal.a) + far(row.b, goal.b) < 0.006;
      row.a.lerp(goal.a, near ? 1 : amount);
      row.b.lerp(goal.b, near ? 1 : amount);
      if (!near) moving = true;
    });
    return moving;
  }

  set grounded(value: number) {
    this.uniforms.uGrounded.value = value;
  }

  set glow(value: number) {
    this.uniforms.uGlow.value = value;
  }
}

const corner = new Vector3();
const far = (p: Vector4, q: Vector4) => Math.abs(p.x - q.x) + Math.abs(p.y - q.y) + Math.abs(p.z - q.z) + Math.abs(p.w - q.w);
