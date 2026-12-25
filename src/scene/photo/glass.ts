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
uniform vec4 uGlassB[4]; // bulge, depth, iris, blades (negative when the axis is +y, and half a blade more for straight ones)
uniform vec4 uCoats[12]; // colour, strength
uniform float uWide[4]; // how much of the barrel the iris fills, 1 for most lenses

// Blades mirror what lies in front of the lens, as far as its barrel does not hide it
float outAgain(vec2 q, vec3 r, float depth) {
  return smoothstep(1.1, 0.75, length(q + r.xy / max(r.z, 0.2) * depth));
}

vec3 lookInside(int which, vec3 nModel, vec3 nWorld, vec3 toEye) {
  vec4 a = uGlassA[which];
  vec4 b = uGlassB[which];
  bool upright = b.w < 0.0;
  // Rows take a model direction into the lens, columns take it back
  mat3 lens = upright ? mat3(1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, -1.0, 0.0) : mat3(1.0);
  mat3 toModel = spin * transpose(lens);
  vec3 p = lens * (vModel - a.xyz) / a.w;
  vec3 eye = normalize(transpose(spin) * toEye);
  vec3 v = lens * -eye;
  vec3 n = normalize(lens * nModel);

  vec3 d = refract(v, n, 1.0 / 1.55);
  float nv = clamp(dot(nWorld, toEye), 0.0, 1.0);

  // The front surface itself. A coating leaves about two percent, tinted
  vec3 r = reflect(-toEye, nWorld);
  float fresnel = pow5(1.0 - nv);
  vec4 c0 = uCoats[which * 3];
  vec3 share = mix(c0.rgb * 0.026 * c0.a, vec3(0.85), fresnel);
  vec3 light = radiance(r, 0.02) * share;
#ifdef HERO
  if (uGlow > 0.001) light += textureLod(uGel, r, 0.4).rgb * uGlow * (share + 0.012);
#endif

  // Down the barrel: position, bend and clear radius of each element
  float depth = b.y;
  vec4 stack[5];
  stack[0] = vec4(0.10, -0.30, 0.95, 0.0);
  stack[1] = vec4(0.20, 0.62, 0.90, 1.0);
  stack[2] = vec4(0.54, 1.18, 0.62, 2.0);
  stack[3] = vec4(0.72, -1.05, 0.56, 1.0);
  stack[4] = vec4(0.94, -0.55, 0.52, 0.0);
  const float irisAt = 0.60;
  vec3 through = vec3(0.0);
  vec3 seen = vec3(1.0);
  bool stopped = false;
  float down = max(-d.z, 0.05);
  // Blades right behind the front glass: they show more of their steel, and less glass lies in front of them
  bool filled = uWide[which] > 1.0;
  float steel = filled ? 3.6 : 1.0;
  for (int i = 0; i < 6; i++) {
    bool atIris = i == 3;
    int k = i > 3 ? i - 1 : i;
    vec4 e = atIris ? vec4(irisAt, 0.0, 0.7, 0.0) : stack[k];
    if (i > 1) e.z *= uWide[which];
    float z = -e.x * depth;
    float t = (p.z - z) / down;
    vec2 q = p.xy + d.xy * t;
    float rr = length(q);
    if (i == 2) {
      // The edges of the glasses in between, as steps in the same tint
      float half1 = length(p.xy + d.xy * (p.z + 0.31 * depth) / down);
      float half2 = length(p.xy + d.xy * (p.z + 0.43 * depth) / down);
      through *= 1.0 + 0.4 * smoothstep(0.83, 0.815, half1) + 0.35 * smoothstep(0.73, 0.715, half2);
    }
    if (rr > e.z) {
      // The wall of the barrel: blackened rings, and the thin bright line of a retaining ring
      float far = rr - e.z;
      float ribs = 0.5 + 0.5 * sin(rr * 110.0);
      vec3 inward = toModel * normalize(vec3(-q / max(rr, 1e-3), 0.9));
      vec3 edgeOn = toModel * normalize(vec3(q / max(rr, 1e-3) * 0.55, 1.0));
      float rim = smoothstep(0.0, 0.008, far) * smoothstep(0.03, 0.016, far);
      through += seen * exp(-1.4 * e.x) * (radiance(inward, 0.45) * (0.006 + 0.012 * ribs) + radiance(edgeOn, 0.25) * 0.045 * rim);
      stopped = true;
      break;
    }
    if (atIris) {
      // A ring of thin curved blades, each lying over the next. Their edges are arcs that touch
      // the opening and run out to the barrel
      float count = floor(abs(b.w) + 0.25);
      float ang = atan(q.y, q.x);
      float seg = PI2 / count;
      if (abs(b.w) - count > 0.25) {
        // A shutter with straight blades, nearly closed. Each ends in a rounded corner that lies on the next
        float past = ang - floor(ang / seg) * seg;
        float near = b.z * cos(0.5 * seg), tip = near * 2.5, turnIn = near * 0.45;
        vec2 here = rr * vec2(sin(past), cos(past)), next = rr * vec2(sin(past - seg), cos(past - seg));
        vec2 e1 = vec2(here.x - tip, near - here.y) + turnIn, e2 = vec2(next.x - tip, near - next.y) + turnIn;
        float d1 = length(max(e1, 0.0)) + min(max(e1.x, e1.y), 0.0) - turnIn;
        float d2 = length(max(e2, 0.0)) + min(max(e2.x, e2.y), 0.0) - turnIn;
        if (min(d1, d2) < 0.0) {
          float mine = d1 < 0.0 ? 0.0 : 1.0;
          float dir = (floor(ang / seg) + mine) * seg;
          float wide = max(fwidth(rr), 0.002);
          float line = smoothstep(0.0, 1.6 * wide, abs(d1 < 0.0 ? d1 : min(d1, -d2)));
          float shade = (d1 < 0.0 ? 1.0 : mix(0.8, 1.0, smoothstep(0.0, 0.05, d1))) * 0.75;
          vec3 nb = normalize(vec3(cos(dir), sin(dir), 0.0) * 0.05 + vec3(0.0, 0.0, 1.0));
          vec3 rb = reflect(d, nb);
          vec3 sheen = radiance(toModel * normalize(vec3(rb.xy * 1.45, max(rb.z, 0.05))), 0.5);
          sheen *= steel * outAgain(q, vec3(d.xy, -d.z), irisAt * depth);
          through += seen * (sheen * 0.025 + irradiance(toModel * vec3(0.0, 0.0, 1.0)) * 0.018) * shade * mix(0.3, 1.0, line);
          stopped = true;
          break;
        }
        continue;
      }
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
        vec3 sheen = radiance(toModel * normalize(vec3(rb.xy * 1.45, max(rb.z, 0.05))), 0.42) * steel * outAgain(q, vec3(d.xy, -d.z), irisAt * depth);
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
    // The strongly curved surface before the iris. Seen from the side it turns into a mirror for
    // the bright studio: the white crescent at the near edge of the middle disc. From further
    // round it shows the dark barrel instead. Red turns a little earlier than blue
    float turnedAway = clamp(dot(-d, ne), 0.0, 1.0);
    vec3 white = vec3(0.5 * pow5(1.0 - turnedAway));
    if (k == 2) {
      vec3 x = clamp((vec3(0.94, 0.93, 0.925) - turnedAway) / 0.52, 0.0, 1.0);
      // Weaker on lenses with better coatings, whose inner reflection is darker
      float strong = 0.6 + 4.2 * min(dot(c.rgb, vec3(0.2126, 0.7152, 0.0722)), 0.3);
      white = min(strong * x * x * x * x, 1.5) * mix(vec3(1.0, 0.95, 0.95), vec3(0.95, 1.0, 1.08), x) * (1.0 - 0.85 * smoothstep(vec3(0.5), vec3(0.36), vec3(turnedAway) + vec3(-0.012, 0.0, 0.012)));
    }
    vec3 share = c.rgb * c.a * (0.06 - 0.006 * float(k)) + white;
    vec3 ghost = radiance(leave, 0.03 + 0.015 * float(k)) * share;
#ifdef HERO
    if (uGlow > 0.001) ghost += textureLod(uGel, leave, 0.6).rgb * uGlow * (c.rgb * 0.02 + 0.5 * white);
#endif
    if (filled) ghost *= 0.4 * outAgain(q, back, e.x * depth);
    through += seen * ghost * smoothstep(e.z, e.z * 0.985, rr);
    seen *= max(0.95 - white, 0.0);
  }
  return light + through * (1.0 - fresnel);
}
`;
