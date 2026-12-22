/**
 * Looks into a lens. A ray is bent at the front element and followed down the barrel
 * past a few coated elements to the iris. Each element adds its own coloured, warped
 * reflection of the studio, and those drift against each other as the camera turns,
 * which is what makes real glass look deep.
 *
 * Inside the lens the axis is +z, the front vertex is the origin and the radius is 1.
 */
export const GLASS_GLSL = /* glsl */ `
uniform vec4 uGlassA[4]; // position, radius
uniform vec4 uGlassB[4]; // bulge, depth, iris, blades (negative when the axis is +y)
uniform vec4 uCoats[12]; // colour, strength

vec3 lookInside(int which, vec3 nModel, vec3 nWorld, vec3 toEye) {
  vec4 a = uGlassA[which];
  vec4 b = uGlassB[which];
  bool upright = b.w < 0.0;
  // Rows take a model direction into the lens, columns take it back
  mat3 lens = upright ? mat3(1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, -1.0, 0.0) : mat3(1.0);
  mat3 toModel = uSpin * transpose(lens);
  vec3 p = lens * (vModel - a.xyz) / a.w;
  vec3 eye = normalize(transpose(uSpin) * toEye);
  vec3 v = lens * -eye;
  vec3 n = normalize(lens * nModel);

  vec3 d = refract(v, n, 1.0 / 1.55);
  float nv = clamp(dot(nWorld, toEye), 0.0, 1.0);

  // The front surface itself. A coating leaves about one percent, tinted
  vec3 r = reflect(-toEye, nWorld);
  float fresnel = pow5(1.0 - nv);
  vec4 c0 = uCoats[which * 3];
  vec3 share = mix(c0.rgb * 0.02 * c0.a, vec3(0.85), fresnel);
  vec3 light = radiance(r, 0.02) * share;
#ifdef HERO
  if (uGlow > 0.001) light += textureLod(uGel, r, 0.4).rgb * uGlow * (share + 0.012);
#endif

  // Down the barrel: position, bend and clear radius of each element
  float depth = b.y;
  vec4 stack[5];
  stack[0] = vec4(0.10, -0.42, 0.95, 0.0);
  stack[1] = vec4(0.24, 0.72, 0.86, 1.0);
  stack[2] = vec4(0.40, -0.95, 0.78, 2.0);
  stack[3] = vec4(0.70, 0.85, 0.66, 0.0);
  stack[4] = vec4(0.88, -0.62, 0.62, 1.0);
  const float irisAt = 0.52;
  vec3 through = vec3(0.0);
  vec3 seen = vec3(1.0);
  bool stopped = false;
  float down = max(-d.z, 0.05);
  for (int i = 0; i < 6; i++) {
    bool atIris = i == 3;
    int k = i > 3 ? i - 1 : i;
    vec4 e = atIris ? vec4(irisAt, 0.0, 0.76, 0.0) : stack[k];
    float z = -e.x * depth;
    float t = (p.z - z) / down;
    vec2 q = p.xy + d.xy * t;
    float rr = length(q);
    if (rr > e.z) {
      // The wall of the barrel: blackened rings, and the thin bright line of a retaining ring
      float far = rr - e.z;
      float ribs = 0.5 + 0.5 * sin(rr * 110.0);
      vec3 inward = toModel * normalize(vec3(-q / max(rr, 1e-3), 0.9));
      vec3 edgeOn = toModel * normalize(vec3(q / max(rr, 1e-3) * 0.55, 1.0));
      float rim = smoothstep(0.0, 0.008, far) * smoothstep(0.03, 0.016, far);
      through += seen * exp(-1.4 * e.x) * (radiance(inward, 0.45) * (0.006 + 0.012 * ribs) + radiance(edgeOn, 0.25) * 0.09 * rim);
      stopped = true;
      break;
    }
    if (atIris) {
      // A ring of thin curved blades, each lying over the next. Their edges are arcs that touch
      // the opening and run out to the barrel
      float count = abs(b.w);
      float ang = atan(q.y, q.x);
      float seg = PI2 / count;
      const float bend = 0.74;
      float off = bend - b.z;
      float side = mod(ang + 0.5 * seg, seg) - 0.5 * seg;
      float edge = sqrt(bend * bend - off * off * sin(side) * sin(side)) - off * cos(side);
      if (rr > edge) {
        float swing = acos(clamp((bend * bend - rr * rr - off * off) / (2.0 * rr * off), -1.0, 1.0));
        float turn = (ang - swing) / seg;
        float blade = fract(turn);
        float own = fract(sin(floor(mod(turn, count)) * 12.9898) * 43758.5453);
        // Rolled steel, brushed along the blade, tilted a little up onto its neighbour
        float dir = ang + 1.2;
        vec3 nb = normalize(vec3(cos(dir), sin(dir), 0.0) * (0.16 + 0.08 * own) + vec3(0.0, 0.0, 1.0));
        vec3 rb = reflect(d, nb);
        vec3 sheen = radiance(toModel * normalize(vec3(rb.xy * 1.45, max(rb.z, 0.05))), 0.42);
        vec3 flatOn = irradiance(toModel * vec3(0.0, 0.0, 1.0));
        float line = smoothstep(0.0, 0.05, blade) * (1.0 - 0.55 * smoothstep(0.93, 1.0, blade));
        float lip = smoothstep(0.02, 0.0, rr - edge);
        through += seen * (sheen * 0.05 + flatOn * 0.012) * (0.72 + 0.5 * blade) * mix(0.35, 1.0, line) * (1.0 + 1.6 * lip);
        stopped = true;
        break;
      }
      continue;
    }
    vec3 ne = normalize(vec3(q * e.y, 1.0));
    vec3 back = reflect(d, ne);
    // Leaves through the front again, spreading as it goes
    vec3 leave = toModel * normalize(vec3(back.xy * 1.45, max(back.z, 0.05)));
    vec4 c = uCoats[which * 3 + int(e.w)];
    float fade = smoothstep(e.z, e.z * 0.94, rr);
    vec3 ghost = radiance(leave, 0.02 + 0.015 * float(k)) * c.rgb * c.a * (0.014 - 0.0015 * float(k));
#ifdef HERO
    if (uGlow > 0.001) ghost += textureLod(uGel, leave, 0.6).rgb * c.rgb * uGlow * 0.012;
#endif
    through += seen * ghost * fade;
    seen *= 0.95;
  }
  return light + through * (1.0 - fresnel);
}
`;
