import { Color, ShaderMaterial, Vector2 } from "three";
import type { Theme } from "@/lib/theme";
import { DITHER_GLSL } from "./pool";
import { ACCENT, SET } from "./studio";

/**
 * One full screen layer between the rack and the lifted item. It dims the rack
 * and paints the spotlight: a beam from above, a halo and a pool on the floor.
 */
const fragmentShader = /* glsl */ `
uniform vec2 uAt;
uniform float uReach;
uniform float uDim;
uniform float uGlow;
uniform float uPale;
uniform vec3 uVeil;
uniform vec3 uAccent;
${DITHER_GLSL}

void main() {
  vec2 d = (gl_FragCoord.xy - uAt) / uReach;

  vec2 h = d * mix(vec2(0.66, 0.84), vec2(0.72, 0.92), uPale);
  float halo = exp(-dot(h, h) * mix(1.25, 1.7, uPale));

  float width = mix(1.5, 0.3, smoothstep(-1.7, 3.6, d.y));
  float across = d.x / width;
  float beam = exp(-across * across * 1.7) * smoothstep(-1.75, -0.7, d.y);
  beam *= mix(0.45, 1.0, smoothstep(-1.0, 3.4, d.y));

  vec2 f = vec2(d.x / 1.25, (d.y + 1.62) / 0.25);
  float floorLight = exp(-dot(f, f));
  vec2 g = vec2(d.x / 0.66, (d.y + 1.62) / 0.12);
  float under = exp(-dot(g, g));

  // On pale grey the light sits close to the item, on black it fills the room
  vec3 share = mix(vec3(0.5, 0.32, 0.42), vec3(0.9, 0.2, 0.16), uPale);
  float light = halo * share.x + beam * share.y + floorLight * share.z * (1.0 - 0.7 * under);
  light = clamp(light, 0.0, 1.0) * uGlow;

  // Falls off through deep red in the dark and through warm peach in the light, never pink
  vec3 far = mix(uAccent * vec3(0.62, 0.3, 0.2), vec3(1.0, 0.72, 0.56), uPale);
  vec3 warm = mix(far, uAccent, smoothstep(mix(0.05, 0.15, uPale), mix(0.7, 0.95, uPale), light));
  vec3 colour = mix(uVeil, warm, light * mix(0.92, 0.88, uPale));
  colour *= 1.0 - under * 0.14 * uPale * uGlow;

  gl_FragColor = vec4(colour * uDim, uDim);
  gl_FragColor.rgb += dither() * uDim;
}
`;

export class BackdropMaterial extends ShaderMaterial {
  constructor() {
    super({
      vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }",
      fragmentShader,
      transparent: true,
      premultipliedAlpha: true,
      depthTest: false,
      depthWrite: false,
      uniforms: {
        uAt: { value: new Vector2() },
        uReach: { value: 1 },
        uDim: { value: 0 },
        uGlow: { value: 0 },
        uPale: { value: 0 },
        uVeil: { value: new Color() },
        uAccent: { value: new Color().set(ACCENT).convertLinearToSRGB() },
      },
    });
  }

  setTheme(theme: Theme) {
    // Mixed in display colour, the way a designer would paint a gradient
    this.uniforms.uVeil.value.set(SET[theme].veil).convertLinearToSRGB();
    this.uniforms.uPale.value = theme === "light" ? 1 : 0;
  }
}
