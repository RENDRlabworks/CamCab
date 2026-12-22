import { Vector2 } from "three";

/**
 * The room is lit by one soft pool that stays with the viewer while the rack
 * scrolls past. The rack and everything on it share these uniforms.
 */
export const pool = {
  uScreen: { value: new Vector2(1, 1) },
  /** Rack width in device pixels. */
  uSpan: { value: 1 },
  uEdge: { value: 0.4 },
};

export const POOL_GLSL = /* glsl */ `
uniform vec2 uScreen;
uniform float uSpan;
uniform float uEdge;

float poolLight() {
  vec2 p = gl_FragCoord.xy - uScreen * vec2(0.5, 0.57);
  float d = length(vec2(p.x / uSpan * 0.42, p.y / uScreen.y * 1.25));
  return mix(uEdge, 1.0, smoothstep(0.66, 0.08, d));
}
`;

export const DITHER_GLSL = /* glsl */ `
float dither() {
  vec3 p = fract(vec3(gl_FragCoord.xyx) * 0.1031);
  p += dot(p, p.yzx + 33.33);
  return (fract((p.x + p.y) * p.z) - 0.5) / 170.0;
}
`;
