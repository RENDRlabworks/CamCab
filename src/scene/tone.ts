import { CustomToneMapping, ShaderChunk } from "three";

/**
 * Leaves dark and mid tones exactly as authored and only rolls off highlights.
 * The stock curves lift or crush the blacks, and this rack is mostly blacks.
 */
const STUB = "vec3 CustomToneMapping( vec3 color ) { return color; }";
const CURVE = /* glsl */ `
vec3 CustomToneMapping( vec3 color ) {
  color *= toneMappingExposure;
  float peak = max(color.r, max(color.g, color.b));
  if (peak < 0.7) return color;
  float rolled = 1.0 - 0.09 / (peak - 0.4);
  color *= rolled / peak;
  float fade = 1.0 - 1.0 / (0.18 * (peak - rolled) + 1.0);
  return mix(color, vec3(rolled), fade);
}`;

ShaderChunk.tonemapping_pars_fragment = ShaderChunk.tonemapping_pars_fragment.replace(STUB, CURVE);

export const TONE_MAPPING = CustomToneMapping;
