import { Color, MeshStandardMaterial, Vector3 } from "three";
import type { Finish } from "@/lib/catalogue";
import { PALETTES } from "./finishes";
import { SLOT, SLOT_COUNT, type Slot } from "./models/kit";
import { pool, POOL_GLSL } from "./pool";
import { ACCENT } from "./studio";

const SLOTS = Object.entries(SLOT) as [Slot, number][];

/**
 * One physically based material that reads its colour and surface from a small
 * per finish table, indexed by the slot stored on each vertex. A whole camera
 * draws in one call, and a finish change is just a change of table.
 *
 * The hero version adds leather grain, depth inside the glass and two accent
 * lights behind the item.
 */
export class SlotMaterial extends MeshStandardMaterial {
  private readonly tint = Array.from({ length: SLOT_COUNT }, () => new Color());
  private readonly surface = Array.from({ length: SLOT_COUNT }, () => new Vector3());
  private readonly shared = {
    ...pool,
    uTint: { value: this.tint },
    uSurface: { value: this.surface },
    /** 1 while standing on a shelf: darkens toward the base. */
    uGrounded: { value: 1 },
    uGlow: { value: 0 },
    uGlowColor: { value: new Color(ACCENT) },
  };

  constructor(finish: Finish, private readonly hero = false) {
    super({ color: "#ffffff" });
    this.setFinish(finish);

    this.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, this.shared);
      shader.vertexShader = shader.vertexShader
        .replace(
          "#include <common>",
          /* glsl */ `#include <common>
          attribute float slot;
          attribute vec2 disc;
          uniform vec3 uTint[${SLOT_COUNT}];
          uniform vec3 uSurface[${SLOT_COUNT}];
          varying vec3 vTint;
          varying vec3 vSurface;
          varying vec3 vModel;
          varying vec3 vModelNormal;
          varying vec2 vDisc;`,
        )
        .replace(
          "#include <begin_vertex>",
          /* glsl */ `#include <begin_vertex>
          int zone = int(slot + 0.5);
          vTint = uTint[zone];
          vSurface = uSurface[zone];
          vModel = position;
          vModelNormal = normal;
          vDisc = disc;`,
        );

      shader.fragmentShader = shader.fragmentShader
        .replace(
          "#include <common>",
          /* glsl */ `#include <common>
          uniform float uGrounded;
          varying vec3 vTint;
          varying vec3 vSurface;
          varying vec3 vModel;
          varying vec3 vModelNormal;
          varying vec2 vDisc;
          ${POOL_GLSL}
          ${hero ? HERO_HEAD : ""}`,
        )
        .replace("#include <color_fragment>", "diffuseColor.rgb = vTint;")
        .replace("#include <roughnessmap_fragment>", "float roughnessFactor = vSurface.x;")
        .replace("#include <metalnessmap_fragment>", "float metalnessFactor = vSurface.y;")
        .replace(
          "#include <normal_fragment_maps>",
          /* glsl */ `
          ${hero ? HERO_GRAIN : ""}
          float inside = 0.0;
          float glint = 0.0;
          if (vSurface.z < -0.5) {
            ${hero ? HERO_GLASS : RACK_GLASS}
          }`,
        )
        .replace(
          "#include <lights_fragment_begin>",
          /* glsl */ `#include <lights_fragment_begin>
          ${hero ? HERO_GELS : ""}`,
        )
        .replace(
          "#include <opaque_fragment>",
          /* glsl */ `
          outgoingLight += vTint * inside + glint;
          float contact = mix(0.55, 1.0, smoothstep(-0.02, 0.28, vModel.y));
          outgoingLight *= mix(1.0, contact * poolLight(), uGrounded);
          #include <opaque_fragment>`,
        );
    };
    this.customProgramCacheKey = () => (this.hero ? "slot-hero" : "slot-rack");
  }

  setFinish(finish: Finish) {
    for (const [slot, i] of SLOTS) {
      const [colour, roughness, metalness, grain = 0] = PALETTES[finish][slot];
      this.tint[i].set(colour);
      this.surface[i].set(roughness, metalness, grain);
    }
  }

  /** Eases toward a finish. Returns true while there is still a visible difference. */
  approachFinish(finish: Finish, amount: number): boolean {
    let moving = false;
    for (const [slot, i] of SLOTS) {
      const [colour, roughness, metalness, grain = 0] = PALETTES[finish][slot];
      target.set(colour);
      goal.set(roughness, metalness, grain);
      const gap =
        Math.abs(this.tint[i].r - target.r) +
        Math.abs(this.tint[i].g - target.g) +
        Math.abs(this.tint[i].b - target.b) +
        this.surface[i].distanceTo(goal);
      if (gap > 0.004) {
        moving = true;
        this.tint[i].lerp(target, amount);
        this.surface[i].lerp(goal, amount);
      } else {
        this.tint[i].copy(target);
        this.surface[i].copy(goal);
      }
    }
    return moving;
  }

  set grounded(value: number) {
    this.shared.uGrounded.value = value;
  }

  set glow(value: number) {
    this.shared.uGlow.value = value;
  }
}

const target = new Color();
const goal = new Vector3();

/** On the shelf: a dark coated disc with one inner ring. */
const RACK_GLASS = /* glsl */ `
  float r = length(vDisc);
  inside = smoothstep(0.2, 0.62, r) * smoothstep(0.98, 0.66, r) * 0.7;
  // A softbox caught in the coating
  vec2 g = (vDisc - vec2(-0.3, 0.42)) * vec2(1.0, 1.7);
  glint = smoothstep(0.34, 0.16, length(g)) * 0.34;
`;

const HERO_HEAD = /* glsl */ `
uniform mat3 normalMatrix;
uniform float uGlow;
uniform vec3 uGlowColor;

vec2 grainHash(vec2 p) {
  p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
  return fract(sin(p) * 43758.5453);
}

// Pebbled leatherette: rounded cells with soft creases between them.
float grainHeight(vec2 p) {
  p += 0.22 * sin(p.yx * 1.7 + vec2(0.0, 1.3));
  vec2 cell = floor(p);
  vec2 f = fract(p);
  float a = 8.0;
  float b = 8.0;
  for (int y = -1; y <= 1; y++) {
    for (int x = -1; x <= 1; x++) {
      vec2 g = vec2(float(x), float(y));
      vec2 r = g + grainHash(cell + g) - f;
      float d = dot(r, r);
      if (d < a) { b = a; a = d; } else if (d < b) { b = d; }
    }
  }
  return smoothstep(0.0, 0.42, sqrt(b) - sqrt(a));
}
`;

const HERO_GRAIN = /* glsl */ `
if (vSurface.z > 0.01) {
  vec3 side = abs(vModelNormal);
  vec3 u = side.x > max(side.y, side.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
  vec3 v = side.y > max(side.x, side.z) ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
  vec2 q = vec2(dot(vModel, u), dot(vModel, v)) * 36.0;
  // Fades out before the cells get smaller than a couple of pixels
  float fine = 1.0 - smoothstep(0.4, 0.95, length(fwidth(q)));
  if (fine > 0.0) {
    float h = grainHeight(q);
    vec2 slope = vec2(grainHeight(q + vec2(0.12, 0.0)) - h, grainHeight(q + vec2(0.0, 0.12)) - h);
    normal = normalize(normal - normalMatrix * (u * slope.x + v * slope.y) * 1.15 * vSurface.z * fine);
  }
}
`;

/**
 * Looks into the lens: the same disc is read again at two depths, shifted by the
 * viewing angle, so the inner elements slide behind the front one as it turns.
 */
const HERO_GLASS = /* glsl */ `
  vec3 eye = normalize(vViewPosition);
  vec3 dp1 = dFdx(-vViewPosition);
  vec3 dp2 = dFdy(-vViewPosition);
  vec2 du1 = dFdx(vDisc);
  vec2 du2 = dFdy(vDisc);
  vec3 p2 = cross(dp2, normal);
  vec3 p1 = cross(normal, dp1);
  vec3 tx = p2 * du1.x + p1 * du2.x;
  vec3 ty = p2 * du1.y + p1 * du2.y;
  float unit = inversesqrt(max(max(dot(tx, tx), dot(ty, ty)), 1e-12));
  vec2 lean = vec2(dot(eye, tx), dot(eye, ty)) * unit;

  float rNear = length(vDisc - lean * 0.38);
  float rFar = length(vDisc - lean * 0.85);
  float barrel = smoothstep(0.86, 0.8, rNear);
  float second = smoothstep(0.5, 0.76, rNear) * barrel;
  float iris = smoothstep(0.3, 0.34, rFar) * smoothstep(0.5, 0.36, rFar) * barrel;
  inside = second * 0.75 + iris * 0.9;

  // Coating drifts from violet to amber toward the edge
  float edge = 1.0 - saturate(dot(normal, eye));
  diffuseColor.rgb = mix(vTint, vec3(0.36, 0.17, 0.07), smoothstep(0.12, 0.6, edge));
`;

const HERO_GELS = /* glsl */ `
if (uGlow > 0.001) {
  IncidentLight gel;
  gel.visible = true;
  gel.color = uGlowColor * uGlow * 6.5;
  gel.direction = normalize(vec3(-0.6, 0.55, -0.85));
  RE_Direct(gel, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
  gel.color = uGlowColor * uGlow * 4.5;
  gel.direction = normalize(vec3(0.62, 0.22, -0.9));
  RE_Direct(gel, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
}
`;
