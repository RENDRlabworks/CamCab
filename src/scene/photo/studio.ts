import { BackSide, Color, Mesh, PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, Vector3, Vector4, type Texture, type WebGLRenderer } from "three";

/**
 * A photographer's studio, drawn once into a reflection map. Every light is a softbox:
 * bright in the middle, fading toward soft edges, the way metal and glass show them.
 */

export interface Softbox {
  /** Where it stands, in metres around the item. +z is toward the viewer, +y is up. */
  at: [number, number, number];
  /** Half width and half height in metres. */
  size: [number, number];
  /** How wide the edge fades, as a share of the size. */
  soft: number;
  colour: string;
  /** Brightness. From 0 down to -1 it is a black card that swallows light instead. */
  power: number;
  /** Panes across and up, for daylight through a window. */
  panes?: [number, number];
  /** A round dish with a hot centre instead of a box. */
  round?: boolean;
}

export interface Studio {
  /** Light from above, from the horizon and from the table. */
  top: string;
  horizon: string;
  table: string;
  /** Brightness of those three, 1 if left out. */
  power?: number;
  boxes: Softbox[];
  /** How dark it is around the camera, 0 to 1. This part moves with the viewer. */
  gap?: number;
  /** How far the camera looks down on the table, in degrees. Directions in the studio are level with the table. */
  above?: number;
}

const MAX = 12;

const fragmentShader = /* glsl */ `
varying vec3 vDir;
uniform vec3 uTop, uHorizon, uTable;
uniform float uAbove;
uniform int uCount;
uniform vec3 uAt[${MAX}];
uniform vec4 uSize[${MAX}]; // half width, half height, softness, panes across + 16 * panes up or -1 for a dish
uniform vec3 uColour[${MAX}];

void main() {
  vec3 d = normalize(vDir);
  d.yz = vec2(cos(uAbove) * d.y + sin(uAbove) * d.z, cos(uAbove) * d.z - sin(uAbove) * d.y);
  float up = d.y;
  vec3 c = mix(uHorizon, uTop, smoothstep(0.0, 0.9, up));
  // The table ends at the horizon and is lit unevenly, brighter in front
  vec3 table = uTable * (0.75 + 0.5 * clamp(d.z * 0.5 + 0.5, 0.0, 1.0));
  c = mix(c, table, smoothstep(0.012, -0.04, up));
  for (int i = 0; i < ${MAX}; i++) {
    if (i >= uCount) break;
    vec3 n = normalize(-uAt[i]);
    float facing = dot(d, -n);
    if (facing <= 0.02) continue;
    vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0001), n));
    vec3 above = cross(n, right);
    vec3 hit = d * (length(uAt[i]) / facing);
    vec2 q = abs(vec2(dot(hit, right), dot(hit, above))) / uSize[i].xy;
    float s = uSize[i].z;
    vec2 edge = 1.0 - smoothstep(vec2(1.0 - s), vec2(1.0 + s), q);
    // Brighter where the lamp sits behind the cloth
    float lamp = mix(0.62, 1.0, exp(-1.6 * dot(q, q)));
    float on = edge.x * edge.y;
    if (uSize[i].w < -0.5) {
      float r = length(q);
      on = 1.0 - smoothstep(1.0 - s, 1.0 + s, r);
      lamp = mix(0.5, 1.0, exp(-5.0 * r * r));
    }
    if (uSize[i].w > 0.5) {
      vec2 panes = vec2(mod(uSize[i].w, 16.0), floor(uSize[i].w / 16.0));
      vec2 p = vec2(dot(hit, right), dot(hit, above)) / uSize[i].xy * 0.5 + 0.5;
      vec2 bar = abs(fract(p * panes) - 0.5) * 2.0;
      on *= mix(1.0, 0.12, max(smoothstep(0.9, 0.93, bar.x), smoothstep(0.93, 0.95, bar.y)));
    }
    if (uColour[i].r < 0.0) c *= 1.0 + uColour[i] * on;
    else c += uColour[i] * on * lamp;
  }
  gl_FragColor = vec4(c, 1.0);
}
`;

export function buildStudio(renderer: WebGLRenderer, studio: Studio, size = 256): { texture: Texture; top: number; gap: number; dispose: () => void } {
  const pad = <T>(make: () => T, given: T[]) => [...given, ...Array.from({ length: MAX - given.length }, make)];
  const room = studio.power ?? 1;
  const material = new ShaderMaterial({
    side: BackSide,
    depthWrite: false,
    toneMapped: false,
    vertexShader: "varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader,
    uniforms: {
      uTop: { value: new Color(studio.top).multiplyScalar(room) },
      uHorizon: { value: new Color(studio.horizon).multiplyScalar(room) },
      uTable: { value: new Color(studio.table).multiplyScalar(room) },
      uAbove: { value: ((studio.above ?? 0) * Math.PI) / 180 },
      uCount: { value: studio.boxes.length },
      uAt: { value: pad(() => new Vector3(0, 1, 0), studio.boxes.map((b) => new Vector3(...b.at))) },
      uSize: { value: pad(() => new Vector4(1, 1, 0.1, 0), studio.boxes.map((b) => new Vector4(...b.size, b.soft, b.round ? -1 : b.panes ? b.panes[0] + 16 * b.panes[1] : 0))) },
      uColour: { value: pad(() => new Vector3(), studio.boxes.map((b) => (b.power < 0 ? new Vector3(b.power, b.power, b.power) : new Vector3().setFromColor(new Color(b.colour)).multiplyScalar(b.power)))) },
    },
  });
  const scene = new Scene();
  const dome = new Mesh(new SphereGeometry(20, 32, 16), material);
  scene.add(dome);
  const generator = new PMREMGenerator(renderer);
  const target = generator.fromScene(scene, 0, 0.1, 100, { size });
  generator.dispose();
  dome.geometry.dispose();
  material.dispose();
  return { texture: target.texture, top: target.texture.mipmaps.length - 1, gap: studio.gap ?? 0, dispose: () => target.dispose() };
}

/**
 * Dark studio: black surroundings, a big light overhead, strips that draw the edges and a
 * wide card low in front. A lifted item leans toward the viewer, so that card is what its
 * front reflects.
 */
export const DARK_STUDIO: Studio = {
  top: "#1b1c1f",
  horizon: "#141416",
  table: "#0c0c0e",
  boxes: [
    // Large softbox above and in front: the main light
    { at: [-0.7, 2.7, 2.0], size: [2.1, 1.25], soft: 0.3, colour: "#fffaf4", power: 2.5 },
    // Tall strip on the left, close to the item's side
    { at: [-3.2, 0.9, 1.1], size: [0.5, 2.0], soft: 0.3, colour: "#f8f9ff", power: 5.2 },
    // Softer strip on the right
    { at: [3.3, 0.8, 0.7], size: [0.42, 1.9], soft: 0.35, colour: "#fff6ec", power: 3.6 },
    // Card low in front, uneven so flat metal shows a gradient
    { at: [-0.9, -0.55, 3.6], size: [1.7, 1.15], soft: 0.7, colour: "#fdfcfb", power: 1.45 },
    // Its neighbour to the left lights the fronts of items turned on the shelf
    { at: [-2.7, -0.2, 2.6], size: [0.9, 1.3], soft: 0.75, colour: "#fcfcfd", power: 1.3 },
    // A weaker one to the right, so a front turned the other way does not go black
    { at: [2.7, -0.3, 2.6], size: [0.9, 1.2], soft: 0.75, colour: "#fdfcfa", power: 0.8 },
    // Round dish near the camera, which draws one crisp disc on every glass in a lens
    { at: [-1.2, 1.05, 3.0], size: [0.5, 0.5], soft: 0.16, colour: "#f8faff", power: 7.5, round: true },
    // Card straight above, uneven like the one in front. It joins the main light to the one behind, or a sloping roof goes black
    { at: [-0.3, 3.0, -0.45], size: [2.0, 0.85], soft: 0.75, colour: "#fefcfa", power: 1.5 },
    // Hair light from behind
    { at: [0.4, 2.8, -2.4], size: [2.2, 0.7], soft: 0.4, colour: "#ffffff", power: 2.2 },
  ],
};

/**
 * The studio of a camera shop, worked out from 35 of its product photos: how bright silver,
 * leather and black paint are there tells how bright every direction is. White paper that
 * curves up behind the item, a softbox on either side, and above the front edge of the table
 * the dark room where the photographer stands. Polished metal and glass show its crisp outline.
 */
export const LIGHT_STUDIO: Studio = {
  top: "#cdcdcd",
  horizon: "#ffffff",
  table: "#cbcbcc",
  power: 1.7,
  above: 19,
  boxes: [
    // Low on the back wall there is shade, so tops seen from a flat angle are darker than fronts
    { at: [0, 0.83, -2.88], size: [2.0, 0.66], soft: 0.6, colour: "#000", power: -0.42 },
    // Right under the item the paper is so bright that it burns out in photos
    { at: [0, -3, 0.2], size: [2.4, 2.1], soft: 0.7, colour: "#ffffff", power: 0.75 },
    { at: [-2.71, 1.2, 0.49], size: [1.37, 1.18], soft: 0.16, colour: "#fdfeff", power: 1.53 },
    { at: [2.54, 1.01, 1.24], size: [3.04, 1.42], soft: 0.16, colour: "#fffefd", power: 1.31 },
    { at: [0, 2.95, 0.52], size: [1.66, 1.09], soft: 0.25, colour: "#ffffff", power: 0.28 },
    // The table lies in the shade of whoever takes the photo
    { at: [0, -0.42, 2.97], size: [5.2, 1.28], soft: 0.75, colour: "#000", power: -0.5 },
    { at: [-0.1, 1.17, 2.76], size: [2.41, 1.28], soft: 0.08, colour: "#000", power: -0.94 },
  ],
};

/** Two lights in the accent colour behind a lifted item. Added on top while it is lifted. */
export const GEL_STUDIO: Studio = {
  top: "#000000",
  horizon: "#000000",
  table: "#000000",
  boxes: [
    { at: [-3.0, 0.4, -2.2], size: [0.7, 1.7], soft: 0.4, colour: "#ff4b1f", power: 3.4 },
    { at: [3.0, 0.2, -2.4], size: [0.6, 1.6], soft: 0.4, colour: "#ff4b1f", power: 2.6 },
  ],
};
