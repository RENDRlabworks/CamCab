import type { Finish } from "@/lib/catalogue";
import type { Slot } from "./models/kit";

/** Colour, roughness, metalness, leather grain. */
export type Surface = readonly [colour: string, roughness: number, metalness: number, grain?: number];

const PAINT: Surface = ["#26272b", 0.38, 0.3];
const PAINT_SOFT: Surface = ["#1e1f22", 0.44, 0.25];
const SATIN: Surface = ["#d3d5d8", 0.33, 1];
const BRIGHT: Surface = ["#e6e7e9", 0.2, 1];
const GUNMETAL: Surface = ["#7b7d84", 0.3, 0.95];
const BLACK_SKIN: Surface = ["#1b1c1e", 0.74, 0, 1];

/** Grain of -1 marks coated glass. */
const shared = {
  sleeve: ["#191a1c", 0.7, 0],
  rubber: ["#151618", 0.78, 0],
  glass: ["#191338", 0.06, 0.88, -1],
  window: ["#161c24", 0.08, 0.7],
  mark: ["#d9d6cd", 0.6, 0],
  signal: ["#f2430f", 0.45, 0],
} satisfies Partial<Record<Slot, Surface>>;

type Palette = Record<Slot, Surface>;

const black: Palette = {
  ...shared,
  plate: PAINT,
  base: PAINT,
  skin: BLACK_SKIN,
  barrel: PAINT_SOFT,
  ring: GUNMETAL,
  trim: GUNMETAL,
};

const chrome: Palette = {
  ...shared,
  plate: SATIN,
  base: SATIN,
  skin: ["#1f2022", 0.74, 0, 1],
  barrel: SATIN,
  ring: PAINT_SOFT,
  trim: BRIGHT,
};

const twoTone: Palette = {
  ...shared,
  plate: SATIN,
  base: PAINT,
  skin: BLACK_SKIN,
  barrel: PAINT_SOFT,
  ring: SATIN,
  trim: BRIGHT,
};

const leather = (colour: string): Palette => ({
  ...twoTone,
  base: SATIN,
  skin: [colour, 0.72, 0, 1],
  sleeve: [colour, 0.62, 0],
});

export const PALETTES: Record<Finish, Palette> = {
  black,
  chrome,
  "two-tone": twoTone,
  tan: leather("#8f5729"),
  oxblood: leather("#6b1f28"),
  forest: leather("#23493a"),
  navy: leather("#223f6d"),
};

/** Swatch colours for the form: [upper half, lower half]. */
export const SWATCH: Record<Finish, readonly [string, string]> = {
  black: ["#2c2d31", "#1b1c1e"],
  chrome: ["#dcdee0", "#b4b7bb"],
  "two-tone": ["#dcdee0", "#1f2022"],
  tan: ["#dcdee0", "#9a6233"],
  oxblood: ["#dcdee0", "#7a2831"],
  forest: ["#dcdee0", "#2c5745"],
  navy: ["#dcdee0", "#2b4b7e"],
};
