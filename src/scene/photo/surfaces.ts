/**
 * What the parts of a camera are made of. The values are physical: metals reflect
 * the colour of the real metal, and paint is a dark base under a clear coat.
 */

export interface Surface {
  /** sRGB. For a metal this is the tint of its reflection. */
  colour: string;
  rough: number;
  metal?: number;
  /** Clear layer on top: lacquer, enamel, polished plastic. */
  coat?: number;
  coatRough?: number;
  /** Pattern pressed into the surface, see grain.ts, and the size of one repeat in mm. */
  grain?: Grain;
  tile?: number;
  bump?: number;
  /** How much of the metal below shows on exposed edges. */
  wear?: number;
  /**
   * "glass" looks into a lens. "behind" lies behind a flat pane that faces the front or
   * the back of the camera, "under" lies below one that faces up. Both show the
   * reflection of the pane.
   */
  kind?: "glass" | "behind" | "under";
}

/** Layers of the pattern texture. */
export const GRAINS = ["shark", "pebble", "hide", "fine", "dimple", "cast", "satin", "bark", "crease", "stroke", "weave"] as const;
export type Grain = (typeof GRAINS)[number];

export const SURFACES = {
  // Plated and polished metal
  /** Satin chrome with a few pits, as on a camera that has been used. */
  chrome: { colour: "#ced1d5", rough: 0.31, metal: 1, grain: "satin", tile: 34, bump: 0.3 },
  /** Satin chrome without a mark on it, also plated plastic. */
  "chrome-clean": { colour: "#cfd2d6", rough: 0.29, metal: 1 },
  "chrome-bright": { colour: "#d6d8db", rough: 0.1, metal: 1 },
  "chrome-turned": { colour: "#cfd2d6", rough: 0.24, metal: 1 },
  steel: { colour: "#b4b2ad", rough: 0.26, metal: 1 },
  nickel: { colour: "#cfc8ba", rough: 0.22, metal: 1 },
  aluminium: { colour: "#d6d7d8", rough: 0.36, metal: 1 },
  titanium: { colour: "#b3a893", rough: 0.36, metal: 1, grain: "satin", tile: 30, bump: 0.2 },
  brass: { colour: "#d9b46a", rough: 0.3, metal: 1 },
  gunmetal: { colour: "#6d6d70", rough: 0.3, metal: 1 },
  /** Metallic paint on plastic. */
  "silver-paint": { colour: "#a9a9a6", rough: 0.42, metal: 0.8, coat: 0.5, coatRough: 0.3 },
  "champagne-paint": { colour: "#a99d86", rough: 0.42, metal: 0.8, coat: 0.5, coatRough: 0.28 },

  // Black finishes
  /** Black lacquer over brass, worn on the edges. */
  enamel: { colour: "#0f0f12", rough: 0.5, coat: 1, coatRough: 0.17, wear: 0.5 },
  /** Black lacquer in new condition. */
  "enamel-new": { colour: "#0f0f12", rough: 0.5, coat: 1, coatRough: 0.19 },
  /** Baked satin paint, on doors and hinges. */
  "satin-black": { colour: "#0f0f12", rough: 0.5, coat: 1, coatRough: 0.34 },
  "black-chrome": { colour: "#48484b", rough: 0.36, metal: 0.85, grain: "satin", tile: 34, bump: 0.25, wear: 0.12 },
  /** Lens barrels and rings. */
  anodised: { colour: "#111114", rough: 0.45, coat: 0.75, coatRough: 0.3, wear: 0.08 },
  "matte-black": { colour: "#0f0f12", rough: 0.6, coat: 0.3, coatRough: 0.5 },
  "gloss-black": { colour: "#0a0a0c", rough: 0.4, coat: 1, coatRough: 0.06 },
  plastic: { colour: "#121214", rough: 0.46, coat: 0.55, coatRough: 0.38, grain: "cast", tile: 14, bump: 0.35 },
  "plastic-smooth": { colour: "#101012", rough: 0.36, coat: 0.8, coatRough: 0.2 },
  "plastic-grey": { colour: "#54555a", rough: 0.42, coat: 0.5, coatRough: 0.3 },
  /** Inside of a lens mount: deep black with a dull shine. */
  "lens-black": { colour: "#060607", rough: 0.42 },
  rubber: { colour: "#141415", rough: 0.72, coat: 0.25, coatRough: 0.5 },
  void: { colour: "#030303", rough: 0.9 },

  // Coverings
  /** Leica: hard rubber with swollen pebbles. */
  vulcanite: { colour: "#141517", rough: 0.45, grain: "shark", tile: 34, bump: 1.1 },
  /** Swollen pebbles, as on the twin lens reflexes. */
  pebbled: { colour: "#17181b", rough: 0.52, grain: "pebble", tile: 32, bump: 1.1 },
  /** Real leather with a net of fine creases. */
  leather: { colour: "#17191b", rough: 0.52, grain: "hide", tile: 28, bump: 1 },
  /** Moulded leatherette, small and even. */
  leatherette: { colour: "#17191c", rough: 0.52, grain: "fine", tile: 22, bump: 1 },
  /** Older leatherette with low bumps and pin holes. */
  dimpled: { colour: "#17181b", rough: 0.52, grain: "dimple", tile: 24, bump: 1 },
  /** Rough leatherette with upright furrows, as on Pentax. */
  bark: { colour: "#1c1f21", rough: 0.5, grain: "bark", tile: 26, bump: 1.1 },
  /** Flat covering with thin creases both ways, as on later Leicas and the Minolta SR-T. */
  creased: { colour: "#212326", rough: 0.5, grain: "crease", tile: 34, bump: 1.1 },
  /** Fine upright strokes, nearly smooth from a distance. */
  stroked: { colour: "#212226", rough: 0.5, grain: "stroke", tile: 21, bump: 1 },
  /** Cloth pattern with rows of small pyramids, as on the Olympus Trip. */
  woven: { colour: "#2f2f33", rough: 0.48, grain: "weave", tile: 22.2, bump: 1.1 },

  // Glass
  glass: { colour: "#050507", rough: 0.03, coat: 1, coatRough: 0.02, kind: "glass" },
  window: { colour: "#0b0d10", rough: 0.4, kind: "behind" },
  "window-frame": { colour: "#2c2c26", rough: 0.5, kind: "behind" },
  "window-eye": { colour: "#b9beb6", rough: 0.6, kind: "behind" },
  "window-gold": { colour: "#6b4a20", rough: 0.4, kind: "behind" },
  "window-blue": { colour: "#101c33", rough: 0.3, kind: "behind" },
  "window-green": { colour: "#0f2a20", rough: 0.3, kind: "behind" },
  frosted: { colour: "#666c73", rough: 0.5, kind: "behind" },
  /** White reflector or diffuser behind a clear cover, as in a flash. */
  flash: { colour: "#c9cccb", rough: 0.32, metal: 0.25, kind: "behind" },
  "dial-white": { colour: "#d9d7cf", rough: 0.6, kind: "under" },
  "dial-black": { colour: "#121213", rough: 0.6, kind: "under" },
  lcd: { colour: "#8d978a", rough: 0.5, kind: "under" },
  /** Honeycomb over a selenium cell. */
  cell: { colour: "#38220f", rough: 0.35, metal: 0.4, coat: 1, coatRough: 0.07 },
  "lamp-red": { colour: "#7c0d0a", rough: 0.2, coat: 1, coatRough: 0.04 },
  "lamp-amber": { colour: "#a4550c", rough: 0.2, coat: 1, coatRough: 0.04 },

  // Paint in engravings, and printed marks
  "ink-black": { colour: "#0d0d0e", rough: 0.6 },
  "ink-white": { colour: "#e9e7e0", rough: 0.6 },
  "ink-grey": { colour: "#8d8c89", rough: 0.6 },
  "ink-red": { colour: "#c3271b", rough: 0.55 },
  "ink-orange": { colour: "#e0691b", rough: 0.55 },
  "ink-yellow": { colour: "#e2b32a", rough: 0.55 },
  "ink-green": { colour: "#3f8f4a", rough: 0.55 },
  "ink-blue": { colour: "#2f6fb0", rough: 0.55 },
  "ink-magenta": { colour: "#b0306a", rough: 0.55 },
  "ink-gold": { colour: "#c9a65a", rough: 0.4, metal: 0.8 },
  "enamel-red": { colour: "#c20f1c", rough: 0.4, coat: 1, coatRough: 0.1 },
  "enamel-white": { colour: "#e8e6df", rough: 0.4, coat: 1, coatRough: 0.12 },
} satisfies Record<string, Surface>;

type Named = keyof typeof SURFACES;
/**
 * A surface from the table, or a variation of it: "leather#8f5729" has another colour,
 * "leather@1.4" a larger pattern and "leather*0.5" a flatter one. In this order, if there are several.
 */
export type SurfaceName = Named | `${Named}${"@" | "*" | "#"}${string}`;

const known = new Map<string, Surface>();

export function surface(name: SurfaceName): Surface {
  let found = known.get(name);
  if (!found) {
    const [, base, size, depth, colour] = /^([\w-]+)(?:@([\d.]+))?(?:\*([\d.]+))?(#\w+)?$/.exec(name)!;
    found = { ...(SURFACES[base as Named] as Surface) };
    if (size && found.tile) found.tile *= Number(size);
    if (depth && found.bump) found.bump *= Number(depth);
    if (colour) found.colour = colour;
    known.set(name, found);
  }
  return found;
}
