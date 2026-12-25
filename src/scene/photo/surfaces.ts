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
  /** Scales every reflection of a surface that is not metal. 1 if left out. */
  shine?: number;
  /** How far the paint is gone from exposed edges, 0 to 1. Below zero the metal under it is pale instead of brass. */
  wear?: number;
  /**
   * "glass" looks into a lens. "behind" lies behind a flat pane that faces the front or
   * the back of the camera, "under" lies below one that faces up. Both show the
   * reflection of the pane.
   */
  kind?: "glass" | "behind" | "under";
}

/** Layers of the pattern texture. */
export const GRAINS = ["shark", "pebble", "hide", "fine", "dimple", "cast", "satin", "bark", "crease", "lump", "bead", "weave", "cord", "used", "crumple", "quilt"] as const;
export type Grain = (typeof GRAINS)[number];

export const SURFACES = {
  // Plated and polished metal
  /** Satin chrome with a pit here and there, as on a camera that has been used. */
  chrome: { colour: "#dedfe4", rough: 0.31, metal: 1, grain: "satin", tile: 34, bump: 0.14},
  /** Satin chrome without a mark on it, also plated plastic. */
  "chrome-clean": { colour: "#d3d4d9", rough: 0.29, metal: 1 },
  "chrome-bright": { colour: "#d6d8db", rough: 0.1, metal: 1 },
  "chrome-turned": { colour: "#d9dade", rough: 0.24, metal: 1 },
  steel: { colour: "#b4b2ad", rough: 0.26, metal: 1 },
  nickel: { colour: "#cfc8ba", rough: 0.22, metal: 1 },
  aluminium: { colour: "#d6d7d8", rough: 0.36, metal: 1 },
  titanium: { colour: "#b3a893", rough: 0.36, metal: 1, grain: "satin", tile: 30, bump: 0.14},
  brass: { colour: "#d9b46a", rough: 0.3, metal: 1 },
  gunmetal: { colour: "#6d6d70", rough: 0.3, metal: 1 },
  /** Metallic paint on plastic. */
  "silver-paint": { colour: "#a9a9a6", rough: 0.42, metal: 0.8, coat: 0.5, coatRough: 0.3 },
  "champagne-paint": { colour: "#a99d86", rough: 0.42, metal: 0.8, coat: 0.5, coatRough: 0.28 },

  // Black finishes
  /** Black lacquer over brass, worn on the edges. */
  enamel: { colour: "#08080a", rough: 0.5, coat: 1, coatRough: 0.15, wear: 0.5 },
  /** Deep black lacquer of the sixties, which shines less than later paint. The ground below it gives nothing back. */
  "enamel-deep": { colour: "#0a0a0b", rough: 0.5, metal: 1, coat: 0.46, coatRough: 0.12 },
  /** The same on a camera that has been carried for decades: brass along every edge. */
  "enamel-worn": { colour: "#0a0a0b", rough: 0.5, metal: 1, coat: 0.46, coatRough: 0.12, wear: 0.9 },
  /** Black lacquer in new condition. */
  "enamel-new": { colour: "#08080a", rough: 0.5, coat: 1, coatRough: 0.2},
  /** Baked satin paint, on doors and hinges. */
  "satin-black": { colour: "#08080a", rough: 0.5, coat: 1, coatRough: 0.27},
  "black-chrome": { colour: "#444447", rough: 0.31, metal: 0.85, grain: "satin", tile: 34, bump: 0.14 },
  /** Lens barrels and rings. */
  anodised: { colour: "#111114", rough: 0.45, coat: 0.75, coatRough: 0.3, wear: -0.08 },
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
  vulcanite: { colour: "#101215", rough: 0.34, grain: "shark", tile: 34, bump: 0.95 },
  /** Flat leaning pads, as on the film door of the Leica M3. */
  quilted: { colour: "#141517", rough: 0.34, grain: "quilt", tile: 34, bump: 0.95 },
  /** Swollen pebbles, as on the twin lens reflexes. */
  pebbled: { colour: "#121316", rough: 0.38, grain: "pebble", tile: 36, bump: 1 },
  /** Coarse hide with deep folds, as on the Mamiya C330. */
  leather: { colour: "#111214", rough: 0.38, grain: "hide", tile: 21, bump: 1 },
  /** Moulded leatherette, small and even. */
  leatherette: { colour: "#111214", rough: 0.335, grain: "fine", tile: 21, bump: 1 },
  /** Older leatherette, smooth with open pores. */
  dimpled: { colour: "#060607", rough: 0.27, metal: 0.22, grain: "dimple", tile: 24, bump: 1 },
  /** Rough leatherette in level folds, as on the Canonet. */
  bark: { colour: "#121416", rough: 0.34, grain: "bark", tile: 25, bump: 1.1 },
  /** Rough leatherette with upright furrows, as on Pentax. */
  corded: { colour: "#1f2524", rough: 0.34, grain: "cord", tile: 25, bump: 1.1 },
  /** Soft leather with a net of low veins, as on later Leicas. */
  creased: { colour: "#131417", rough: 0.3, grain: "crease", tile: 27, bump: 1.1 },
  /** Short crumpled ridges, as on the Minolta CLE. */
  crumpled: { colour: "#131417", rough: 0.3, grain: "crumple", tile: 27, bump: 1.1 },
  /** Coarse leatherette with leaning lumps, as on the Autocord. */
  lumped: { colour: "#302b30", rough: 0.36, grain: "lump", tile: 18.8, bump: 1 },
  /** Small beads in level rows, as on the Minolta SR-T. */
  beaded: { colour: "#0a0a0e", rough: 0.34, grain: "bead", tile: 36, bump: 1 },
  /** Cloth pattern with rows of small pits, as on the Olympus Trip. */
  woven: { colour: "#2f2f33", rough: 0.36, grain: "weave", tile: 22.2, bump: 1.1 },

  // Glass
  glass: { colour: "#050507", rough: 0.03, coat: 1, coatRough: 0.02, kind: "glass" },
  window: { colour: "#0b0d10", rough: 0.4, kind: "behind" },
  "window-frame": { colour: "#2c2c26", rough: 0.5, kind: "behind" },
  "window-eye": { colour: "#aab6c1", rough: 0.6, kind: "behind" },
  "window-gold": { colour: "#6b4a20", rough: 0.4, kind: "behind" },
  "window-blue": { colour: "#162a3e", rough: 0.3, kind: "behind" },
  "window-green": { colour: "#0f2a20", rough: 0.3, kind: "behind" },
  frosted: { colour: "#3d4247", rough: 0.5, kind: "behind" },
  /** Moulded with a coarse grain that glitters, as the window that lights the frame lines of a rangefinder. */
  "frosted-coarse": { colour: "#3d4247", rough: 0.5, kind: "behind", grain: "fine", tile: 5, bump: 1 },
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
 * "leather@1.4" a larger pattern, "leather*0.5" a flatter one and "leather~0.7" less shine.
 * Several go together in the order @ * ~ #.
 */
export type SurfaceName = Named | `${Named}${"@" | "*" | "~" | "#"}${string}`;

const known = new Map<string, Surface>();

export function surface(name: SurfaceName): Surface {
  let found = known.get(name);
  if (!found) {
    const [, base, size, depth, shine, colour] = /^([\w-]+)(?:@([\d.]+))?(?:\*([\d.]+))?(?:~([\d.]+))?(#\w+)?$/.exec(name)!;
    found = { ...(SURFACES[base as Named] as Surface) };
    if (size && found.tile) found.tile *= Number(size);
    if (depth && found.bump) found.bump *= Number(depth);
    if (shine) found.shine = Number(shine);
    if (colour) found.colour = colour;
    known.set(name, found);
  }
  return found;
}
