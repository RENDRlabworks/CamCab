import { BackSide, Color, Data3DTexture, DataTexture, ShaderMaterial, Texture, Vector3, Vector4 } from "three";
import { DITHER_GLSL, pool, POOL_GLSL } from "../pool";
import { INSIDE, REACH } from "./field";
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
  wide?: number;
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
/** Nothing in the way anywhere. */
const EMPTY = new Data3DTexture(new Uint8Array([255, 0, 0, 0]), 1, 1, 1);
EMPTY.needsUpdate = true;

/** How far away the studio is, in mm. Being finite, it draws gradients across flat faces. */
const ROOM = 700;

/** Magnifies the picture of the lifted item: how much, and how far it is shifted, in halves of the screen. */
const CLOSER_GLSL = /* glsl */ `
uniform vec3 uCloser;
vec4 magnify(vec4 p) { return vec4(p.xy * uCloser.x + uCloser.yz * p.w, p.zw); }
`;

const vertexShader = /* glsl */ `
in vec4 _zone;
in vec4 _turn;
uniform vec4 uA[${MAX_ZONES}];
uniform vec4 uB[${MAX_ZONES}];
uniform vec4 uC[${MAX_ZONES}];
#ifdef HERO
${CLOSER_GLSL}
#endif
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
#ifdef HERO
  gl_Position = magnify(gl_Position);
#endif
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
flat in vec4 fB; // metal (below zero: none, and how much it shines), coat, coat roughness, wear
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
uniform float uCard;
uniform sampler3D uField; // the item itself: distance to the nearest part, its zone, how open it lies
uniform vec4 uFieldAt;    // lowest corner, cells per mm
uniform vec3 uFieldSize;
uniform vec4 uA[${MAX_ZONES}];
uniform vec4 uB[${MAX_ZONES}];
#endif
uniform sampler2DArray uGrain;
uniform float uGrounded;
#include <common>
${POOL_GLSL}
${DITHER_GLSL}

// Patterns are read a little out of focus. Sharper than any lens, they would look drawn
#define SOFT 1.74
/** The same for coverings, set so that their detail is as strong as in photos. */
#ifdef HERO
#define SOFT_SKIN 1.9
#else
#define SOFT_SKIN 2.2
#endif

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

#ifdef HERO
/**
 * Facing the viewer squarely, metal would mirror nothing but the dark room they stand in. For a shot like
 * that a photographer holds a white card around the lens.
 */
vec3 mirrored(vec3 dir, float rough, float metal) {
  vec3 light = radiance(dir, rough), d = dir + vRoom;
  if (uCard * metal * d.z < 0.001) return light;
  vec2 at = d.xy / max(d.z, 0.15), size = vec2(0.9, 0.44);
  float soft = 0.08 + 0.9 * rough;
  vec2 on = 1.0 - smoothstep(size - soft, size + soft, abs(at));
  return light + uCard * metal * on.x * on.y * (0.72 + 0.55 * at.y);
}
#endif

/** How much of a reflection escapes, given the cone of open sky around \`bent\`. */
float escape(vec3 r, vec3 bent, float open, float rough) {
  float cone = acos(sqrt(clamp(1.0 - open, 0.0, 1.0)));
  float lobe = mix(0.12, 0.95, rough);
  float off = acos(clamp(dot(r, bent), -1.0, 1.0));
  float seen = smoothstep(cone + lobe, cone - lobe, off);
  return mix(seen, 1.0, smoothstep(0.82, 0.985, open));
}

#ifdef HERO
float distanceAt(vec3 cell) { return textureLod(uField, cell / uFieldSize, 0.0).r * ${(INSIDE + REACH).toFixed(1)} - ${INSIDE.toFixed(1)}; }

/**
 * Follows a reflection past the other parts of the item. Returns how much of it gets out and
 * the light of what it meets. "sure" is low where other parts are too close for these cells.
 */
float past(vec3 r, vec3 flatModel, float rough, out vec3 met, out float sure) {
  vec3 dir = r * spin;
  vec3 start = (vModel - uFieldAt.xyz) * uFieldAt.w, from = start + flatModel * 1.2;
  // Satin metal blurs what stands beside it, so there the cells must not show: it hands over to the baked light
  // more slowly and looks through a wider cone
  float satin = smoothstep(0.12, 0.26, rough);
  vec3 above = clamp(start + flatModel * mix(2.2, 5.0, satin), vec3(0.5), uFieldSize - 0.5);
  sure = smoothstep(mix(0.5, 0.22, satin), mix(0.86, 0.92, satin), distanceAt(above) / max(dot(above - start, flatModel), 0.5));
  float rise = max(dot(dir, flatModel), 0.0), wide = 0.01 + 2.0 * rough * rough;
  float t = 0.4, clear = 1.0, before = 1e3;
  vec3 hit = from;
  met = vec3(0.0);
  for (int i = 0; i < 24; i++) {
    vec3 cell = from + dir * t;
    if (any(lessThan(cell, vec3(0.5))) || any(greaterThan(cell, uFieldSize - 0.5))) break;
    float gap = distanceAt(cell);
    // It may have come closest a little before this step
    float back = gap > 0.0 ? min(gap * gap / (2.0 * before), t) : 0.0, far = t - back;
    // The surface it starts from is not in its own way, so the cone stays above it
    float now = 0.5 + 0.5 * (gap > 0.0 ? sqrt(max(gap * gap - back * back, 0.0)) : gap) / min(0.22 + 0.9 * satin + wide * far, 0.75 * (1.2 + rise * far));
    if (now < clear) {
      clear = now;
      hit = cell - dir * back;
    }
    if (now <= 0.0) break;
    before = max(gap, 0.4);
    t += before;
  }
  clear = smoothstep(0.0, 1.0, clear);
  if (clear > 0.99) return 1.0;
  const vec2 o = vec2(0.8, -0.8);
  vec3 n = spin * (o.xyy * distanceAt(hit + o.xyy) + o.yxy * distanceAt(hit + o.yxy) + o.yyx * distanceAt(hit + o.yyx) + o.xxx * distanceAt(hit + o.xxx));
  n = normalize(n + 1e-4 * look);
  // What stands there, over a few cells, so that single ones do not show
  for (int i = 0; i < 4; i++) {
    vec3 aside = i == 0 ? o.xyy : i == 1 ? o.yxy : i == 2 ? o.yyx : o.xxx;
    vec4 there = texelFetch(uField, ivec3(clamp(hit + 1.6 * aside, vec3(0.0), uFieldSize - 1.0)), 0);
    int zone = int(there.g * 255.0 + 0.5);
    met += (uA[zone].rgb + (uB[zone].x > 0.0 ? 0.0 : 0.03)) * there.b * 0.25;
  }
  met *= irradiance(n);
  return clear;
}
#endif

/** Share of light a rough surface returns, as a scale and an offset for its base reflection. */
vec2 returned(float rough, float nv) {
  vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
  return vec2(-1.04, 1.04) * a + r.zw;
}

vec3 stepX, stepY; // how far the next pixel is on the model
/** Reads a covering where this point lies on the sheet it was cut from, see forge/unroll.py. */
vec4 pressed(vec3 n, out vec3 slope) {
  vec2 sheet = vec2(dot(vTurn.xy, vec2(65280.0, 255.0)), dot(vTurn.zw, vec2(65280.0, 255.0))) / (128.0 * fC.y);
  vec3 v = normalize(cross(n, length(n.xz) < 0.25 ? vec3(1.0, 0.0, 0.0) : vec3(n.z, 0.0, -n.x)));
  vec3 u = cross(v, n), dx = stepX * SOFT_SKIN / fC.y, dy = stepY * SOFT_SKIN / fC.y;
  vec2 du = vec2(dot(dx, u), dot(dx, v)), dv = vec2(dot(dy, u), dot(dy, v));
#ifdef HERO
  // Four reads on a tilted square. A single one out of focus shows the straight steps of its texels
  float texel = sqrt(max(dot(du, du), dot(dv, dv)));
  vec2 a = vec2(0.375, 0.125) * texel, b = vec2(-a.y, a.x);
  vec4 g = 0.25 * (textureGrad(uGrain, vec3(sheet + a, fC.x), du, dv) + textureGrad(uGrain, vec3(sheet - a, fC.x), du, dv)
    + textureGrad(uGrain, vec3(sheet + b, fC.x), du, dv) + textureGrad(uGrain, vec3(sheet - b, fC.x), du, dv));
#else
  vec4 g = textureGrad(uGrain, vec3(sheet, fC.x), du, dv);
#endif
  slope = (u * (g.x - 0.5) + v * (g.y - 0.5)) * 4.0;
  return g;
}

/** Reads the grain of metal on one of six planes: three sides, three slopes. Neighbouring pixels may read another one. */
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

#define USED ${GRAINS.indexOf("used")}.0

#ifdef HERO
#define KEY 1.6
#define HAIR_PAINT 0.13
#define HAIR_METAL 0.14
#define TARNISH 0.015
#define DUST 0.05
#define FILM 0.004
#define GRIME 0.5
/** Marks that years of use leave on paint and metal. */
vec4 used(out vec3 slope) {
  vec3 a = abs(vNormal), u = vec3(1.0, 0.0, 0.0), v = vec3(0.0, 1.0, 0.0);
  if (a.x > max(a.y, a.z)) u = vec3(0.0, 0.0, 1.0);
  if (a.y > max(a.x, a.z)) v = vec3(0.0, 0.0, 1.0);
  vec3 q = vModel / 43.0, dx = stepX * SOFT / 43.0, dy = stepY * SOFT / 43.0;
  vec4 g = textureGrad(uGrain, vec3(dot(q, u) + 0.31 * u.z, dot(q, v) + 0.57 * v.z, USED), vec2(dot(dx, u), dot(dx, v)), vec2(dot(dy, u), dot(dy, v)));
  slope = (u * (g.x - 0.5) + v * (g.y - 0.5)) * 4.0;
  return g;
}
#endif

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
  float metal = max(fB.x, 0.0);
  float shine = fB.x < 0.0 ? -fB.x : 1.0;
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

  vec3 flatModel = nModel, calm = nModel;
  float slow = 0.5;
  if (fC.x > -0.5) {
    vec3 slope;
    vec4 g;
    if (metal < 0.5) {
      g = pressed(normalize(vNormal), slope);
    } else {
      // The grain of metal lies on the sides of the model and on the slopes halfway between them
      vec3 a = abs(nModel);
      float faces[6] = float[6](a.x, a.y, a.z, (a.y + a.z) * 0.7071, (a.x + a.z) * 0.7071, (a.x + a.y) * 0.7071);
      int first = 0, second = -1;
      for (int i = 1; i < 6; i++) if (faces[i] > faces[first]) first = i;
      g = pattern(first, slope);
#ifdef HERO
      // Between two of them there is a quick hand-over. On the shelf nobody sees the seam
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
    }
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
  float worn = abs(fB.w);
#ifdef HERO
  float haze = 0.0;
  if (fC.w < 0.5) {
    // Signs of use: hairlines, dust, and smudges from hands
    vec3 slope;
    vec4 mark = used(slope);
    bool cover = fC.x > -0.5 && metal < 0.5;
    slope -= nModel * dot(slope, nModel);
    if (!cover) {
      nModel = normalize(nModel - slope * mix(HAIR_PAINT, HAIR_METAL, metal));
      flatModel = normalize(flatModel - slope * HAIR_PAINT);
      slow = mark.w;
    }
    float smudge = slow - 0.5;
    rough = clamp(rough + smudge * mix(0.13, 0.03, metal), 0.03, 1.0);
    coatRough = clamp(coatRough + smudge * 0.12, 0.02, 1.0);
    colour *= 1.0 - TARNISH * metal * smoothstep(0.42, 0.8, slow);
    haze = DUST * (1.0 - mark.z) + FILM * smoothstep(0.45, 0.85, slow) * coat;
    // Dirt stays where no cloth gets to
    float grime = GRIME * smoothstep(0.5, 0.08, open) * (0.4 + slow);
    colour = mix(colour, vec3(0.05, 0.043, 0.034), grime * metal);
    rough = mix(rough, 0.55, grime * metal);
  }
#endif
  vec3 bx = dFdx(vNormal), by = dFdy(vNormal);
  if (worn > 0.0) {
    // Paint goes first along the crest of an edge that is touched: a thin line that comes and goes, wider at corners
    float chips = textureLod(uGrain, vec3(vModel.xy / 11.0 + vModel.z / 8.0, USED), 1.0).w - 0.5;
    float gone = 0.5 * worn + 0.65 * (slow - 0.5) + 0.4 * chips, bare;
    if (vTurn.z + vTurn.w < 0.1) {
      float crest = vTurn.x - abs(vTurn.y * 255.0 - 128.0) / 127.0;
      bare = clamp((crest - 1.0 + gone) / max(fwidth(crest), 0.03) + 0.5, 0.0, 1.0) * smoothstep(0.28, 0.36, vTurn.x);
    } else {
      // No crest is stored for this finish, so it is found from the curl of the metal
      float curl = (dot(bx, stepX) + dot(by, stepY)) / max(dot(stepX, stepX) + dot(stepY, stepY), 1e-9);
      bare = smoothstep(0.0, 0.025, 0.16 * smoothstep(0.1, 0.5, curl) + 0.35 * baked.y + 0.2 * gone - 0.32);
    }
    bare *= min(worn * 1.7, 1.0) * smoothstep(0.5, 0.75, open);
    colour = mix(colour, fB.w > 0.0 ? vec3(0.84, 0.62, 0.38) : vec3(0.66, 0.67, 0.69), bare);
    metal = mix(metal, 1.0, bare);
    rough = mix(rough, 0.3, bare);
    coat *= 1.0 - bare;
  }

  // A tight bend inside one pixel shows many directions at once, so it looks rougher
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
    vec3 f0 = mix(vec3(mix(fC.x > -0.5 ? 0.05 : 0.04, 0.004, coat) * shine), colour, metal);
    vec2 fab = returned(rough, nv);
    vec3 spec = f0 * fab.x + fab.y * mix(shine, 1.0, metal);
    // Light that bounces more than once between the facets of rough metal
    spec *= 1.0 + f0 * (1.0 / max(fab.x + fab.y, 0.05) - 1.0) * metal;
    // Whether the studio is in sight is a matter of the part, not of each bump on it
    float seen = escape(normalize(r + 1.5 * reflect(-toEye, flatN)), bent, open, rough) * horizon * horizon;
    // Where a part is in the way, it is seen instead of the studio
    vec3 near = irradiance(normalize(n + bent)) * bounce * open;
#ifdef HERO
    // Polished parts show it as it is
    vec3 met = vec3(0.0);
    float free = 1.0, sure = 0.0, polished = coat > 0.0 ? smoothstep(0.3, 0.18, coatRough) : metal > 0.5 ? smoothstep(0.8, 0.65, rough) : smoothstep(0.24, 0.14, rough);
    float turned = (vTurn.w * 255.0 - 128.0) / 127.0;
    if (metal > 0.05 && coat < 0.01) polished *= smoothstep(0.5, 0.2, turned);
    if (polished > 0.0) {
      // Scratches glint, but the shapes in a mirror stay whole
      vec3 still = normalize(mix(normalize(spin * calm), coat > 0.0 ? flatN : n, 0.25));
      free = past(reflect(-toEye, still), calm, coat > 0.0 ? coatRough : rough, met, sure);
      polished *= sure;
    }
    float traced = coat > 0.0 ? 0.0 : polished;
    // Satin metal shows that something is there, not what it is
    vec3 inWay = mix(near, met, traced * smoothstep(0.3, 0.18, rough));
    vec3 image = mix(inWay, mirrored(r, rough, metal), mix(seen, free * horizon, traced));
#else
    vec3 image = mix(near, radiance(r, rough), seen);
#endif
#ifdef HERO
    if (turned > 0.02 && metal > 0.05) {
      // A lathe leaves fine rings. Their walls tilt both ways, which smears reflections across them
      vec3 along = normalize(spin * (vTurn.xyz * 2.0 - 1.0));
      vec3 across = normalize(cross(along, n)) * turned;
      float wide = min(rough + 0.16 * turned, 0.6);
      image *= 0.34;
      for (int i = 0; i < 4; i++) {
        float t = i < 2 ? (i == 0 ? -0.13 : 0.13) : (i == 2 ? -0.32 : 0.32);
        vec3 ri = reflect(-toEye, normalize(n + across * t));
        image += mix(inWay, mirrored(ri, wide, metal), mix(escape(ri, bent, open, wide), free * horizon, traced)) * (i < 2 ? 0.21 : 0.12);
      }
    }
#endif
    vec3 mirror = image * spec * shut;
#ifdef HERO
    // The main light hangs above, so the upper side of every pad is brighter than the lower one. Leather does not glint
    if (fC.x > -0.5 && metal < 0.5) {
      float up = KEY * dot(n - flatN, vec3(-0.33, 0.94, 0.0));
      mirror *= up > 0.0 ? 1.0 + up / (1.0 + 5.0 * up) : max(1.0 + up, 0.3);
    }
#endif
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
      vec3 gloss = radiance(rc, coatRough);
#ifdef HERO
      gloss = mix(gloss * seenCoat, mix(met, gloss, free), polished);
      seenCoat = mix(seenCoat, free, polished);
#else
      gloss *= seenCoat;
#endif
#ifdef HERO
      if (uGlow > 0.001) gloss += textureLod(uGel, rc, lodOf(coatRough, uGelTop)).rgb * uGlow * seenCoat;
#endif
      outLight = outLight * (1.0 - fresnel) + gloss * fresnel;
    }
#ifdef HERO
    outLight += irradiance(flatN) * open * haze;
#endif
    if (fC.w > 0.5) {
      // Seen through a pane: its two faces reflect the studio, the inner one tinted by a coating
      vec3 eye = transpose(spin) * toEye;
      vec3 pane = spin * (fC.w > 1.5 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, eye.z > 0.0 ? 1.0 : -1.0));
      float across = clamp(dot(pane, toEye), 0.0, 1.0);
      // The panes of finders are coated, those over dials are not
      float bare = fC.w < 1.5 ? 0.017 : 0.04, share = bare + (1.0 - bare) * pow5(1.0 - across);
      vec3 first = radiance(reflect(-toEye, pane), 0.04);
      vec3 bow = vec3(0.02, 0.03, 0.02);
#ifdef HERO
      if (fC.w < 1.5 && fA.w < 0.35) {
        // Behind an eyepiece lie lenses and a prism: soft patches that shift as the camera turns, and faces that are not quite flat
        vec2 deep = vModel.xy + eye.xy / max(abs(eye.z), 0.3) * 7.0;
        vec4 inside = textureLod(uGrain, vec3(deep / 52.0, USED), 3.5), face = textureLod(uGrain, vec3(vModel.yx / 64.0 + 0.37, USED), 3.5);
        float lit = smoothstep(0.3, 0.7, inside.w);
        outLight *= mix(0.5, 1.55, lit);
        bow.xy += (vec2(face.w, inside.w) - 0.5) * 0.5;
      }
#endif
      vec3 second = radiance(reflect(-toEye, normalize(pane + spin * bow)), 0.05);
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
  const shine = s.shine ?? 1;
  row.b.set(s.metal || -shine, (s.coat ?? 0) * shine, s.coatRough ?? 0.2, s.wear ?? 0);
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
export type Dressed = Pick<CameraModel, "zones" | "glass" | "bent" | "shade" | "low" | "high" | "field">;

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
        uCloser: { value: new Vector3(1, 0, 0) },
        uGlow: { value: 0 },
        uCard: { value: 0 },
        uField: { value: EMPTY },
        uFieldAt: { value: new Vector4(0, 0, 0, 1) },
        uFieldSize: { value: new Vector3(1, 1, 1) },
        /** 1 while standing on a shelf: lit by the pool of light there, darker toward the base. */
        uGrounded: { value: 1 },
        uGlassA: { value: Array.from({ length: MAX_GLASS }, () => new Vector4()) },
        uGlassB: { value: Array.from({ length: MAX_GLASS }, () => new Vector4()) },
        uCoats: { value: Array.from({ length: MAX_GLASS * 3 }, () => new Vector4()) },
        uWide: { value: Array.from({ length: MAX_GLASS }, () => 1) },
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
      u.uWide.value[i] = g.wide ?? 1;
      for (let k = 0; k < 3; k++) {
        const c = scratch.set(g.coats[k] ?? "#7a72a8");
        u.uCoats.value[i * 3 + k].set(c.r, c.g, c.b, g.strength);
      }
    });
    u.uBent.value = model.bent;
    u.uShade.value = model.shade;
    u.uMiddle.value.set(...model.low).add(corner.set(...model.high)).multiplyScalar(0.5);
    const { field } = model;
    u.uField.value = field?.texture ?? EMPTY;
    u.uFieldAt.value.set(field?.low.x ?? 0, field?.low.y ?? 0, field?.low.z ?? 0, 1 / (field?.cell ?? 1));
    u.uFieldSize.value.copy(field?.size ?? ONE);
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

  /** How much of a white card is held up around the viewer, 0 to 1. */
  set card(value: number) {
    this.uniforms.uCard.value = value;
  }
}

/** Lettering lies on a surface as a mere sheet: nobody looks at it from behind. */
const isSheet = (zone: string) => /^(ink|mark)/.test(zone);

/**
 * The far walls of a camera as seen through a gap or the slit of a door. Next to no light gets in there, where
 * the photo material alone would let the backdrop shine through.
 */
export class InsideMaterial extends ShaderMaterial {
  constructor() {
    super({
      side: BackSide,
      uniforms: { uSolid: { value: new Array<number>(MAX_ZONES).fill(1) }, uCloser: { value: new Vector3(1, 0, 0) } },
      vertexShader: /* glsl */ `
in vec4 _zone;
uniform float uSolid[${MAX_ZONES}];
${CLOSER_GLSL}

void main() {
  // A hair smaller and 2 mm further back than it is, so that walls lying flush with the outside stay out of
  // sight, and so does the far side of every tooth of a grip
  vec4 world = modelMatrix * vec4(position - normal * 0.12, 1.0);
  world.xyz += normalize(world.xyz - cameraPosition) * length(modelMatrix[0].xyz) * 2.0;
  gl_Position = magnify(projectionMatrix * viewMatrix * world);
  if (uSolid[int(_zone.x * 255.0 + 0.5)] < 0.5) gl_Position = vec4(0.0, 0.0, -2.0, 1.0);
}
`,
      fragmentShader: /* glsl */ `
void main() {
  gl_FragColor = vec4(vec3(0.0015), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`,
    });
  }

  dress(model: Dressed) {
    model.zones.forEach((zone, i) => (this.uniforms.uSolid.value[i] = isSheet(zone) ? 0 : 1));
  }
}

const corner = new Vector3();
const ONE = new Vector3(1, 1, 1);
const far = (p: Vector4, q: Vector4) => Math.abs(p.x - q.x) + Math.abs(p.y - q.y) + Math.abs(p.z - q.z) + Math.abs(p.w - q.w);
