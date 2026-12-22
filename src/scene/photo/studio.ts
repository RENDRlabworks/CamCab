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
}

export interface Studio {
  /** Light from above, from the horizon and from the table. */
  top: string;
  horizon: string;
  table: string;
  boxes: Softbox[];
}

const MAX = 12;

const fragmentShader = /* glsl */ `
varying vec3 vDir;
uniform vec3 uTop, uHorizon, uTable;
uniform int uCount;
uniform vec3 uAt[${MAX}];
uniform vec4 uSize[${MAX}]; // half width, half height, softness, panes across + 16 * panes up
uniform vec3 uColour[${MAX}];

void main() {
  vec3 d = normalize(vDir);
  float up = d.y;
  vec3 c = mix(uHorizon, uTop, smoothstep(0.0, 0.9, up));
  // The table starts just below the horizon and is lit unevenly, brighter in front
  vec3 table = uTable * (0.75 + 0.5 * clamp(d.z * 0.5 + 0.5, 0.0, 1.0));
  c = mix(c, table, smoothstep(0.02, -0.14, up));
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

export function buildStudio(renderer: WebGLRenderer, studio: Studio, size = 256): { texture: Texture; top: number; dispose: () => void } {
  const pad = <T>(make: () => T, given: T[]) => [...given, ...Array.from({ length: MAX - given.length }, make)];
  const material = new ShaderMaterial({
    side: BackSide,
    depthWrite: false,
    toneMapped: false,
    vertexShader: "varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader,
    uniforms: {
      uTop: { value: new Color(studio.top) },
      uHorizon: { value: new Color(studio.horizon) },
      uTable: { value: new Color(studio.table) },
      uCount: { value: studio.boxes.length },
      uAt: { value: pad(() => new Vector3(0, 1, 0), studio.boxes.map((b) => new Vector3(...b.at))) },
      uSize: { value: pad(() => new Vector4(1, 1, 0.1, 0), studio.boxes.map((b) => new Vector4(...b.size, b.soft, b.panes ? b.panes[0] + 16 * b.panes[1] : 0))) },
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
  return { texture: target.texture, top: target.texture.mipmaps.length - 1, dispose: () => target.dispose() };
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
    { at: [-0.7, 2.7, 2.0], size: [1.9, 1.15], soft: 0.22, colour: "#fffaf4", power: 3.4 },
    // Tall strip on the left, close to the item's side
    { at: [-3.2, 0.9, 1.1], size: [0.5, 2.0], soft: 0.3, colour: "#f1f5ff", power: 5.2 },
    // Softer strip on the right
    { at: [3.3, 0.8, 0.7], size: [0.42, 1.9], soft: 0.35, colour: "#fff6ec", power: 3.6 },
    // Card low in front, uneven so flat metal shows a gradient
    { at: [-0.9, -0.55, 3.6], size: [1.7, 1.15], soft: 0.7, colour: "#f4f7ff", power: 1.45 },
    // Small bright window for a crisp glint in glass
    { at: [-1.15, 1.0, 3.0], size: [0.4, 0.3], soft: 0.05, colour: "#f3f7ff", power: 11, panes: [2, 1] },
    // Hair light from behind
    { at: [0.4, 2.8, -2.4], size: [2.2, 0.7], soft: 0.4, colour: "#ffffff", power: 2.2 },
  ],
};

/** Pale gallery: bright sweep all around, black flags at the sides keep the edges readable. */
export const LIGHT_STUDIO: Studio = {
  top: "#b4b8bc",
  horizon: "#8b8e91",
  table: "#a7aaac",
  boxes: [
    { at: [-0.7, 2.8, 2.0], size: [2.2, 1.3], soft: 0.25, colour: "#fffdf9", power: 2.6 },
    { at: [-3.2, 1.0, 1.2], size: [0.6, 2.0], soft: 0.35, colour: "#f6f8ff", power: 3.0 },
    { at: [3.3, 1.0, 0.8], size: [0.55, 1.9], soft: 0.4, colour: "#fffaf4", power: 1.6 },
    { at: [-0.9, -0.5, 3.6], size: [1.9, 1.3], soft: 0.7, colour: "#f7faff", power: 0.85 },
    { at: [-1.15, 1.0, 3.0], size: [0.42, 0.32], soft: 0.05, colour: "#eef4ff", power: 13, panes: [2, 1] },
    { at: [0.4, 2.8, -2.4], size: [2.4, 0.8], soft: 0.4, colour: "#ffffff", power: 1.4 },
    // Black flags beside the item, so round metal has dark edges
    { at: [-2.6, 0.3, -1.2], size: [0.7, 1.8], soft: 0.4, colour: "#000", power: -0.8 },
    { at: [2.4, 0.3, 2.2], size: [0.45, 1.8], soft: 0.5, colour: "#000", power: -0.7 },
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
