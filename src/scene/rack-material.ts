import { Color, ShaderMaterial, Vector3 } from "three";
import type { Theme } from "@/lib/theme";
import { BAY, ITEM_Z, PITCH, POST, RACK_WIDTH, SHELF_DEPTH } from "./layout";
import { DITHER_GLSL, pool, POOL_GLSL } from "./pool";
import { PART } from "./rack-geometry";
import { KEY, SET } from "./studio";

const f = (n: number) => n.toFixed(4);

const vertexShader = /* glsl */ `
attribute float part;
/** Height of the shelf in the world, and where its uprights end. */
attribute vec2 shelf;
attribute vec4 wide;
attribute vec4 tall;
attribute vec4 solid;
varying vec3 vAt;
varying vec3 vFace;
varying float vPart;
varying vec4 vWide;
varying vec4 vTall;
varying vec4 vSolid;

void main() {
  vAt = position;
  if (part < ${f(PART.wall - 0.5)}) vAt.y = min(vAt.y, shelf.y);
  vFace = normal;
  vPart = part;
  vWide = wide;
  vTall = tall;
  vSolid = solid;
  gl_Position = projectionMatrix * viewMatrix * vec4(vAt.x, vAt.y + shelf.x, vAt.z, 1.0);
}
`;

/**
 * Matte powder coat and a plain wall. Item shadows are soft boxes worked out
 * from the four bays of a shelf, so there are no shadow maps to render.
 */
const fragmentShader = /* glsl */ `
uniform vec3 uWall;
uniform vec3 uMetal;
uniform vec3 uRail;
uniform vec3 uKey;
uniform float uShade;
varying vec3 vAt;
varying vec3 vFace;
varying float vPart;
varying vec4 vWide;
varying vec4 vTall;
varying vec4 vSolid;
${POOL_GLSL}
${DITHER_GLSL}

const float INNER = ${f(RACK_WIDTH / 2 - POST)};
const float BAY = ${f(BAY)};
const float PITCH = ${f(PITCH)};

float softBox(vec2 p, vec2 half_, float r) {
  vec2 q = abs(p) - half_ + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float bayCentre(float column) {
  return -INNER + BAY * (column + 0.5);
}

/** Shadow on the wall, down and to the right of each item. */
float thrown(vec2 p) {
  float column = floor((p.x + INNER) / BAY);
  float s = 0.0;
  for (int k = -1; k <= 0; k++) {
    float c = column + float(k);
    if (c < 0.0 || c > 3.0) continue;
    int i = int(c);
    float h = vTall[i];
    vec2 centre = vec2(bayCentre(c) + 0.2, h * 0.5 - 0.12);
    float d = softBox(p - centre, vec2(vWide[i] * 0.92, h * 0.5), 0.2);
    s = max(s, smoothstep(0.42, -0.3, d) * vSolid[i]);
  }
  return s;
}

/** Darkening right under an item. */
float contact(vec2 p) {
  float c = clamp(floor((p.x + INNER) / BAY), 0.0, 3.0);
  int i = int(c);
  float d = softBox(p - vec2(bayCentre(c) + 0.03, ${f(ITEM_Z + 0.03)}), vec2(vWide[i], 0.26), 0.12);
  return smoothstep(0.34, -0.12, d) * vSolid[i];
}

void main() {
  vec3 colour;
  float storey = fract(vAt.y / PITCH);

  if (vPart > ${f(PART.wall - 0.5)}) {
    float inRack = smoothstep(0.5, 0.0, abs(vAt.x) - INNER);
    // Each shelf shades the wall just below it
    float wash = mix(1.0, 0.62 + 0.38 * pow(sin(3.14159 * clamp(storey * 1.12 - 0.02, 0.0, 1.0)), 0.8), inRack);
    colour = uWall * wash * (1.0 - thrown(vAt.xy) * uShade * 0.8);
  } else {
    vec3 n = normalize(vFace);
    float light = 0.34 + 0.2 * n.y + 0.62 * max(dot(n, uKey), 0.0);
    // Deeper parts of the rack get less light
    light *= mix(0.6, 1.0, smoothstep(${f(-SHELF_DEPTH - 0.1)}, -0.1, vAt.z));

    vec3 base = uMetal;
    if (vPart > ${f(PART.rail - 0.5)}) {
      base = uRail;
      light = 0.9 - 0.35 * smoothstep(-0.16, 0.0, vAt.y);
    } else if (vPart > ${f(PART.post - 0.5)} && n.z > 0.5) {
      // Slots punched along the front posts
      vec2 slot = vec2(abs(vAt.x) - ${f(RACK_WIDTH / 2 - POST / 2)}, mod(vAt.y, 0.236) - 0.118);
      float cut = softBox(slot, vec2(0.017, 0.05), 0.017);
      float soft = fwidth(cut);
      light *= mix(0.42, 1.0, smoothstep(-soft, soft, cut));
    }
    if (vAt.y < 0.02 && vAt.z < -0.06 && vAt.y > -0.13) light *= 1.0 - contact(vAt.xz) * (0.35 + uShade * 0.6);
    if (vAt.z < ${f(-SHELF_DEPTH + 0.05)} && vAt.y > 0.0) light *= 1.0 - thrown(vAt.xy) * uShade * 0.6;
    colour = base * light;
  }

  gl_FragColor = vec4(colour * poolLight(), 1.0);
  #include <colorspace_fragment>
  gl_FragColor.rgb += dither();
}
`;

export class RackMaterial extends ShaderMaterial {
  constructor() {
    super({
      vertexShader,
      fragmentShader,
      uniforms: {
        ...pool,
        uWall: { value: new Color() },
        uMetal: { value: new Color() },
        uRail: { value: new Color() },
        uKey: { value: new Vector3() },
        uShade: { value: 0.6 },
      },
    });
  }

  setTheme(theme: Theme) {
    const set = SET[theme];
    this.uniforms.uWall.value.set(set.wall);
    this.uniforms.uMetal.value.set(set.metal);
    this.uniforms.uRail.value.set(set.rail);
    this.uniforms.uKey.value.set(...KEY[theme].from).normalize();
    this.uniforms.uShade.value = set.shade;
    pool.uEdge.value = set.edge;
  }
}
